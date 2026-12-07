# OWOW website — homepage prototype

## Run it
```
cd web
npm run dev
```
Then open http://localhost:3000

## What's where
- `web/src/lib/story.ts` — the scroll story: every stop's scene, camera, labels (edit copy/framing here)
- `web/src/components/sections/` — the page sections (Story, Senses, Field, Closing)
- `web/src/lib/shapes.ts` — turns 3D models into particles
- `web/src/lib/stage.ts` — the WebGL particle engine
- `web/src/lib/director.ts` — ties scroll position to particles, text, callouts, overlays
- `web/public/models/` — 3D models exported from Blender
- `blender/` — scripts that build every 3D model (re-run `export_all.py` in Blender to regenerate)

## Placeholders to replace before launch
- Logo: `web/src/components/Logo.tsx`
- All 3D scenes are illustrative reconstructions, not capture footage

## Versions

- **V4 (current)** — `web/`, port 3000. "Night Shift": cinematic Cycles renders of the Blender models (`blender/render_v4.py`, outputs in `web/public/renders/`), scroll-scrubbed hero film (person → robot at the same bench), viewfinder HUD overlays, Archivo + JetBrains Mono. Pages: `/` and `/about`.
- **V4 before the detail pass** — `versions/v4-before-detail/` (port 3004, `owow-v4-before-detail` preview). Same site with the earlier clay-style renders.
- **V3** — `versions/v3/` (port 3003, `owow-v3` preview). Line drawings on dark.

- **V3 (as built)** — now in `versions/v3/`. No particles: technical line drawings traced from the Blender models (`blender/make_drawings.sh`), orange #FF5A1F, tagline “From demonstration to deployment.” Pages: `/` and `/about`.
- **V2** — `versions/v2/` (port 3002, `owow-v2` preview). Particle site with fly-through transitions.

- **V2 (as built)** — now in `versions/v2/`; was `web/`, run with the `owow-web` preview (port 3000). Charcoal atmosphere instead of near-black; model-to-model "fly-through" transitions; detailed particle engine (2026-11-28): lit particles (key/fill/rim from surface normals), feature-edge lines, depth of field, floating motes, 140k points desktop / 60k mobile, sampling in a Web Worker, adaptive pixel ratio; all Blender models rebuilt with far more detail.
- **V2 before the detail pass** — `versions/v2-before-detail/` (charcoal + fly-through, original models).
- **V1 (saved 2026-11-28)** — `versions/v1/` (site) and `versions/v1-blender/` (model scripts). Run with the `owow-v1` preview (port 3001), or `npm --prefix versions/v1 run dev -- --port 3001`.

## Rebuilding the 3D models

Blender does not need to be open. From the project root:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python blender/export_all.py
```

Preview a single model as a PNG (camera xyz, target xyz, lens):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python blender/preview_cli.py -- robot_arm RobotArm blender/previews/arm.png 4.2 -4.0 2.4 0.6 0 1.1 45
```

## Rendering the V4 imagery (detailed pipeline, `blender/real/`)

The V4 renders are built from photoscanned Poly Haven props (CC0), a MakeHuman (MPFB) technician and a posable,
fully detailed 6-axis arm (`robot6.py`) with procedural paint/metal/cloth materials (`mats.py`). Assets live in
`blender/real/vendor/` (MakeHuman data, MPFB, Poly Haven) — nothing is downloaded at render time.
That folder (~530 MB of third-party assets) is not in this repository: populate it with the MakeHuman system assets
(`vendor/makehuman/data`), the MPFB add-on source (`vendor/mpfb/src`) and the CC0 Poly Haven models/HDRI listed in
`vendor/polyhaven/` (cardboard_box_01, plastic_crate_01, steel_frame_shelves_02, bench_vice_01, … studio_small_09_2k).

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b --factory-startup --python blender/real/v4_scenes.py -- hero human     # 48 frames -> web/public/renders/hero/human_NN.webp
$B -b --factory-startup --python blender/real/v4_scenes.py -- hero robot     # 48 frames -> robot_NN.webp
$B -b --factory-startup --python blender/real/v4_scenes.py -- pov            # pov.webp + pov.json (HUD anchors)
$B -b --factory-startup --python blender/real/v4_scenes.py -- hand           # hand.webp + hand.json
$B -b --factory-startup --python blender/real/envs_real.py -- all            # six industry scenes -> renders/env/*.webp
$B -b --factory-startup --python blender/resize_frames.py                    # hero-sm/ (800 px copies for mobile)
```

Look-dev: `v4_scenes.py -- still human 0,0.5,1 out_{t}.png 960 32` renders single hero frames;
`PREVIEW=1 ... envs_real.py -- retail 800 1 out_{k}.png` renders a fast Workbench layout check.
The old clay pipeline (`blender/render_v4.py`) is kept for reference.
