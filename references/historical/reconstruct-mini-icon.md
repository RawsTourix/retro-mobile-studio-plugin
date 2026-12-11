# Reconstruct a miniature icon

Load technique cards HIST-ICON-01, HIST-ICON-02, HIST-COLOR-01 and HIST-QA-01.
1. Record the exact crop and source evidence class. Measure occupied bounds and landmarks; choose the target size from the layout. Freeze size and aspect policy before drawing. Any change needs a logged reason and review.
2. Select up to three historical analogues with compatible category, dimensions and era, if lawful local examples exist. Use `python scripts/historical_atlas.py --category folder --size 14 12 --out-dir work/folder-study` (substitute measured category and dimensions). Inspect original PNG and atlas before drawing; lack of examples must be reported. Use them to study technique, not to replace the user-provided object's identity.
3. Create a silhouette candidate on the target grid; compare with the crop at equal visual scale and integer zoom. Review before interior detail.
4. Author contour and fill, then semantic landmarks, then intentional highlights/shadows. Store pixel-map JSON. Use the existing pixel-map and GIF commands; no global bolding or dilation.
5. Compare isolated source and candidate side by side. Check occupied width/height, proportions, orientation, feature count, contour character and native legibility. If any required landmark is wrong, revise only that region; record remaining ambiguity. Do not mark reviewed merely because the file passes technical tests.
6. Export native PNG and GIF; record size, palette, transparency and provenance. Compose only approved elements into final layout; keep drafts labelled. Validate WML separately.

Historical analogues are optional evidence, not permission to copy images or an excuse to invent missing details. The initial atlas supplies six Silk web icons. See atlas.md for scope and attribution. Geometric acceptance tooling remains later work.
