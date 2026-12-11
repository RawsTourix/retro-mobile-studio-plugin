"""Analyze RM-37 commands and produce explicitly hypothetical local previews.

No claims about device timing, repeat semantics, clipping or compositing.
Consumes the integrated raster CLI report and native RGBA rasters.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MAX_STEPS = 2048


def inspect(record):
    commands = record['commands']
    refs = {r['command_offset']: r for r in record['references']}
    if not commands or commands[-1][1] != 2:
        raise ValueError('Missing terminal command')
    first = refs.get(0)
    backdrop = None
    positions = []
    pairs = []
    unknown = []
    stack = []
    for i, (p, op, t, a, b) in enumerate(commands):
        if p != i * 12:
            raise ValueError('Invalid command offset')
        if op == 4:
            ref = refs.get(p)
            if (i == 1 and t == 0 and first and ref and
                    first['raster_id'] == ref['raster_id'] and b == 3):
                backdrop = ref['raster_id']
            else:
                unknown.append(p)
        elif op == 1 and a == 1 and t == 0:
            stack.append((i, b))
        elif op == 1 and a == 2 and t == 0 and b == 0:
            if not stack:
                raise ValueError('Unbalanced repeat-like command')
            j, count = stack.pop()
            pairs.append({'start': j, 'end': i, 'raw_count': count})
        elif op == 1 and a == 4:
            positions.append({'command': i, 'y_raw': t, 'x_raw': b})
        elif op == 1 or op not in (2, 3, 4):
            unknown.append(p)
    if stack:
        raise ValueError('Unbalanced repeat-like command')
    return {'id': record['id'], 'backdrop_raster_candidate': backdrop,
            'position_candidates': positions, 'repeat_pairs': pairs,
            'unknown_command_offsets': unknown,
            'terminal_reference': refs.get(commands[-1][0]),
            'sentinel_frame_commands': [p for p, op, t, a, b in commands if op == 3 and a == b == 3]}


def schedule(record, *, repeat_policy='one-body'):
    """Return a bounded candidate schedule, not an emulation of the player.

    0/65535 counts are shown as one body. Other counts may optionally be
    interpreted as total passes, not additional repetitions. Opcode 2 and
    opcode 4 do not contribute timed frames; no dynamic opcode 1/6 support.
    """
    info = inspect(record)
    if info['unknown_command_offsets']:
        raise ValueError('Unknown command semantics; preview withheld')
    if repeat_policy not in ('one-body', 'count-as-total'):
        raise ValueError('Unknown repeat policy')
    commands = record['commands']
    refs = {r['command_offset']: r for r in record['references']}
    pairs = {r['start']: r for r in info['repeat_pairs']}
    frames = []
    pos = (0, 0)

    def walk(start, end, depth=0):
        nonlocal pos
        if depth > 8:
            raise ValueError('Loop nesting budget')
        i = start
        while i < end:
            p, op, t, a, b = commands[i]
            if i in pairs:
                pair = pairs[i]
                count = pair['raw_count']
                n = count if repeat_policy == 'count-as-total' and 0 < count < 65535 else 1
                if n > 64:
                    raise ValueError('Repeat budget')
                for _ in range(n):
                    walk(i+1, pair['end'], depth+1)
                i = pair['end'] + 1
                continue
            if op == 1 and a == 4:
                pos = (b, t)
            if op == 3:
                if not 0 < t <= 65535 or (p not in refs and (a, b) != (3, 3)):
                    raise ValueError('Invalid timed frame')
                ref = refs.get(p)
                if ref and ref['status'] != 'decoded':
                    raise ValueError('Undecoded raster')
                frames.append({'command_offset': p, 'duration_raw': t, 'xy': list(pos),
                               'raster_id': ref['raster_id'] if ref else None})
                if len(frames) > MAX_STEPS:
                    raise ValueError('Frame budget')
            i += 1
    walk(0, len(commands)-1)
    return info, frames


def compose(frames, info, raster_dir):
    cache = {}
    def get(i):
        if i not in cache:
            with Image.open(Path(raster_dir)/f'{i:04d}.png') as im:
                cache[i] = im.convert('RGBA')
        return cache[i]
    bg = info['backdrop_raster_candidate']
    if bg is not None:
        backdrop = get(bg)
        w, h = backdrop.size
    else:
        sizes = [get(f['raster_id']).size for f in frames if f['raster_id'] is not None]
        if not sizes:
            raise ValueError('No visible frames')
        w, h = max(s[0] for s in sizes), max(s[1] for s in sizes)
        backdrop = Image.new('RGBA', (w, h), (255,255,255,0))
    out = []
    clipped = 0
    for f in frames:
        im = backdrop.copy()
        if f['raster_id'] is not None:
            sprite = get(f['raster_id'])
            x,y = f['xy']
            if x < 0 or y < 0 or x+sprite.width > w or y+sprite.height > h:
                clipped += 1
            im.alpha_composite(sprite, (x,y))
        out.append(im)
    return out, clipped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--display', type=Path, required=True)
    p.add_argument('--out-dir', type=Path, required=True)
    p.add_argument('--preview-record', type=int, action='append', default=[])
    p.add_argument('--repeat-policy', choices=['one-body','count-as-total'], default='one-body')
    a = p.parse_args()
    out = a.out_dir.resolve()
    if out.exists(): raise FileExistsError('Choose new output directory')
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/'work'):
        raise ValueError('Keep research outputs local')
    raw = (a.display/'report.json').read_bytes()
    report = json.loads(raw)
    if report['unsupported_references'] or not report['mask_hypothesis_applied']:
        raise ValueError('Need complete explicit-mask display export')
    records = report['records']
    infos = [inspect(r) for r in records]
    by_id = {r['id']:r for r in records}
    if any(i not in by_id for i in a.preview_record): raise ValueError('Unknown record')
    out.mkdir(parents=True)
    previews = []
    for i in dict.fromkeys(a.preview_record):
        info, frames = schedule(by_id[i], repeat_policy=a.repeat_policy)
        if not frames: raise ValueError('No timed frames')
        images, clipped = compose(frames, info, a.display/'rasters')
        dest = out/f'{i:03d}';dest.mkdir()
        for j,im in enumerate(images): im.save(dest/f'{j:04d}.png')
        previews.append({'id':i,'frames':frames,'size':list(images[0].size),'clipped_frames':clipped})
    result = {'source_report_sha256':hashlib.sha256(raw).hexdigest(), 'records':infos,
              'previews':previews, 'repeat_policy':a.repeat_policy,
              'notice':'Candidate Y/X placement, static backdrop reset per frame, sentinel=empty overlay, no terminal frame, raw duration not verified. 0/65535 counts limited to one body; unknown commands withheld. No device playback claimed.'}
    (out/'timeline.json').write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'records':len(infos),'preview_records':len(previews),'unknown_records':sum(bool(r['unknown_command_offsets']) for r in infos)}))

if __name__ == '__main__': main()
