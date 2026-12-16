"""Build the public runtime ZIP from an explicit, versioned allowlist."""
import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SKILLS = (
    "bitmap-typography", "device-research", "image-reconstruction",
    "pixel-art", "visual-qa", "wap-development",
)
PAYLOAD = tuple(sorted((
    "plugin.json", ".codex-plugin/plugin.json", "README.md",
    "requirements.txt", "requirements-browser.txt",
    "assets/icon.svg", "assets/references/README.md", "assets/templates/index.wml",
    "docs/architecture.md", "docs/build.md", "docs/roadmap.md",
    "references/devices/nokia-6610i.json", "references/element-map.example.json",
    "references/pixel-art.md", "references/quality-contract.md",
    "references/reconstruction.md", "references/sources.md",
    "references/tooling.md", "references/wap.md", "references/studio-workflow.md", "scripts/studio_study.py",
    "scripts/retro.py", "scripts/grid.py", "references/grid-analysis.md",
    "scripts/historical_sources.py", "references/historical/sources.json",
    "scripts/historical_atlas.py", "assets/historical/silk-1-3.json",
    "references/historical/atlas.md", "references/historical/collections.json",
    "references/historical/library.md", "scripts/reference_library.py", "scripts/extended_references.py", "scripts/mobile_research.py", "scripts/mobile_pictograms.py", "scripts/nokia_firmware_scan.py", "scripts/rm37_ppm.py", "scripts/rm37_font.py", "scripts/rm37_anim_color.py", "scripts/rm37_anim_blocks.py", "scripts/rm37_display.py", "scripts/rm37_timeline.py", "scripts/graphics_analysis.py", "scripts/geometry_analysis.py", "scripts/reconstruct_component.py", "scripts/structured_reconstruction.py", "scripts/iterative_refinement.py", "scripts/structure_fitting.py", "scripts/structural_evidence.py", "scripts/spatial_regions.py", "scripts/spatial_refinement.py", "scripts/reconstruction_benchmark.py", "scripts/adaptive_reconstruction.py", "scripts/degradation_analysis.py", "scripts/inverse_rendering.py", "scripts/joint_optimization.py", "scripts/palette_detail_recovery.py", "scripts/unified_reconstruction.py", "scripts/spatial_adaptive_reconstruction.py", "scripts/agent_decision_protocol.py", "scripts/agent_reconstruction_loop.py", "references/agent-reconstruction-loop.md", "references/agent-decision-protocol.md", "scripts/spatial_adaptive_benchmark.py", "references/historical/spatial-adaptive-reconstruction.md", "scripts/unified_reconstruction_benchmark.py", "references/historical/unified-reconstruction.md", "scripts/palette_detail_benchmark.py", "references/historical/palette-detail-recovery.md", "scripts/joint_optimization_benchmark.py", "references/historical/joint-optimization.md", "scripts/inverse_rendering_benchmark.py", "references/historical/inverse-rendering.md", "references/historical/degradation-analysis.md", "references/historical/adaptive-reconstruction.md", "references/historical/reconstruction-benchmark.md", "references/historical/spatial-refinement.md", "references/historical/spatial-regions.md", "references/historical/structural-evidence.md", "references/historical/structure-fitting.md", "references/historical/iterative-refinement.md", "references/historical/structured-reconstruction.md", "references/historical/structured-reconstruction.example.json", "references/historical/component-reconstruction.md", "references/historical/geometry-analysis.md", "references/historical/graphics-analysis.md", "references/historical/nokia-rm37.md",
    "references/historical/mobile-pictograms.json", "references/historical/mobile-pictograms.md",
    "references/historical/mobile-research.json", "references/historical/mobile-research.md",
    "references/historical/extended-collections.json", "references/historical/extended-library.md",
    "references/historical/techniques.md", "references/historical/reconstruct-mini-icon.md",
    "scripts/digitize_reference.py", "scripts/render_page.py",
    "references/reference-digitization.md", "references/digitization.example.json",
    "references/page-layout.example.json",
    *(f"skills/{name}/SKILL.md" for name in SKILLS),
    *(f"skills/{name}/research-notes.md" for name in ("pixel-art","image-reconstruction","bitmap-typography","visual-qa")),
)))

def read_public(root, relative):
    p = PurePosixPath(relative)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"Unsafe path: {relative}")
    path = root
    for part in p.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symlink rejected: {relative}")
    if not path.is_file():
        raise ValueError(f"Missing regular file: {relative}")
    return path.read_bytes()


# Pinned, reviewed public indexes are the data allowlist. No recursive
# traversal of library/; in particular research-only and private data
# can never enter this bundle through discovery.
LIBRARY = "library/historical/"
PUBLIC_META = {
    "index.json": "5f8fdc059c882e55e56f1c4f2f9eaafa9c11203d",
    "extended-index.json": "c8a75b670709f51c07e596ee603f1e341aa4a383",
    "ATTRIBUTION.txt": "518a7d1a42cf7af67f9ec9e1fd3e99c2ad65d2df",
    "licenses/silk.txt": "07340493414d73becb95120d4c69a6709aeede3d",
    "licenses/mini.txt": "66eafa9178af3f0d829f7ac77bf9f6bfe31d6e17",
}

def public_library(root):
    payload={}
    for name,expected in PUBLIC_META.items():
        raw=read_public(root,LIBRARY+name)
        git_sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if git_sha!=expected:
            raise ValueError("Unreviewed library metadata: "+name)
        payload[LIBRARY+name]=raw
    entries=json.loads(payload[LIBRARY+"index.json"])["assets"]
    extra=json.loads(payload[LIBRARY+"extended-index.json"])["assets"]
    if len(entries)!=1144 or len(extra)!=8:
        raise ValueError("Unexpected reviewed library inventory")
    for e in entries+extra:
        rel=e["file"]
        if not re.fullmatch(r"(originals/silk/[A-Za-z0-9_-]+\.png|originals/mini/[A-Za-z0-9_-]+\.gif|fonts/x11-misc-fixed/[0-9]+x[0-9]+\.bdf|tiles/surt-2009/(town|forest)_tiles\.png)",rel):
            raise ValueError("Unapproved historical path: "+rel)
        path=LIBRARY+rel
        if path in payload:
            raise ValueError("Duplicate historical path: "+rel)
        raw=read_public(root,path)
        if len(raw)!=e["bytes"] or hashlib.sha256(raw).hexdigest()!=e["sha256"]:
            raise ValueError("Historical source byte mismatch: "+rel)
        payload[path]=raw
    return payload

def validate(payload):
    portable = json.loads(payload["plugin.json"])
    compat = json.loads(payload[".codex-plugin/plugin.json"])
    for key in ("name", "version", "description", "author", "keywords"):
        if portable.get(key) != compat.get(key) or not portable.get(key):
            raise ValueError(f"Manifest mismatch: {key}")
    if portable["name"] != "retro-mobile-studio":
        raise ValueError("Unexpected plugin name")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", portable["version"]):
        raise ValueError("Expected numeric release version")
    ui = portable["extensions"]["com.openai"]["interface"]
    if ui != compat["interface"]:
        raise ValueError("Interface manifests differ")
    if compat.get("skills") != "./skills":
        raise ValueError("Unexpected skill directory")
    for key in ("logo", "composerIcon"):
        value = ui.get(key, "")
        if not value.startswith("./") or value[2:] not in payload:
            raise ValueError(f"Missing manifest asset: {key}")
    if "email" in portable["author"] or "email" in compat["author"]:
        raise ValueError("Personal author email is not part of public manifest")
    for name in SKILLS:
        text = payload[f"skills/{name}/SKILL.md"].decode("utf-8")
        parts = text.split("---", 2)
        if len(parts) != 3 or parts[0].strip():
            raise ValueError(f"Missing skill frontmatter: {name}")
        fields = parts[1].splitlines()
        if f"name: {name}" not in fields or not any(
            line.startswith("description: ") and line[13:].strip() for line in fields
        ):
            raise ValueError(f"Missing or mismatched skill metadata: {name}")
    return portable["version"]

def build(root, output):
    root = Path(root).resolve()
    output = Path(output)
    payload = {p: read_public(root, p) for p in PAYLOAD}
    payload.update(public_library(root))
    payload=dict(sorted(payload.items()))
    version = validate(payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects previous builds. ZIP_STORED avoids zlib variance.
    with output.open("xb") as handle:
        with zipfile.ZipFile(handle, "w", compression=zipfile.ZIP_STORED) as archive:
            for path, content in payload.items():
                info = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                info.compress_type = zipfile.ZIP_STORED
                archive.writestr(info, content)
    data = output.read_bytes()
    return {"version": version, "files": len(payload), "library_assets": 1152, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "archive": str(output)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(ROOT, args.output), indent=2))

if __name__ == "__main__":
    main()
