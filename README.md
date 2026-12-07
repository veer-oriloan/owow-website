# O'WOW website

The homepage and "Our story" page for **O'WOW**, the data and deployment layer for Physical AI.
Tagline: *From demonstration to deployment.*

All imagery is rendered in Blender from our own 3D scenes. It is illustrative, not capture footage, and
the site contains no customer logos, metrics or testimonials.

## For reviewers

### Live preview

**<https://veer-oriloan.github.io/owow-website/>** — open it in any browser, no setup needed.
It updates by itself a few minutes after every change to `web/` is pushed to `main`
(see the **Actions** tab; the workflow is `.github/workflows/pages.yml`). The preview is hidden from search engines.

### Run it on your own computer

You need [Node.js](https://nodejs.org) 20 or newer.

```bash
git clone https://github.com/veer-oriloan/owow-website.git
cd owow-website/web
npm install
npm run dev
```

Open <http://localhost:3000> for the homepage and <http://localhost:3000/about> for "Our story".

Please look at the site on a laptop and on a phone (or a phone-width window — the layout changes below 1024 px).

### What's on the homepage (top to bottom)

| # | Section | What it does | Code |
|---|---------|--------------|------|
| — | Hero | Scroll-scrubbed film: a technician works at the bench, then a robot does the same task | `web/src/components/HeroFilm.tsx` |
| — | Why we exist | One-line statement | `web/src/components/Statement.tsx` |
| 01 | See what the hands see | Head-camera view; tracking boxes, hand keypoints and wrist sensors appear as you scroll | `web/src/components/PovHud.tsx` |
| 02 | How it works | Demonstration → Data → Deployment, pinned while you scroll | `web/src/components/LayerStack.tsx` |
| 03 | Four senses, one fused signal | Pinned walk through Sound, Sight, Motion, Touch, Fused | `web/src/components/SensesFilm.tsx` |
| 04 | Real places. Real work. | Six industries in a sideways reel | `web/src/components/IndustryReel.tsx` |
| 05 | Partners | AI & robotics teams / collection partners, then the closing call to action | `web/src/app/page.tsx` |

Most of the copy lives in `web/src/lib/content.ts`; the rendered images are in `web/public/renders/`.

### Leaving feedback

- **Open an issue** at <https://github.com/veer-oriloan/owow-website/issues/new>: one point per issue, say
  which section and whether it was on desktop or phone, and attach a screenshot if you can.
- **Comment on a specific line**: open any commit on GitHub (for example from the commit history), hover a
  line in the diff and click the **+** to leave a comment.
- **Suggest a change**: fork the repository, make the edit and open a pull request.

### Repository map

- `web/` — the current site (V4 "Night Shift", Next.js 16 + Tailwind 4)
- `versions/` — earlier design rounds, kept for comparison (see **Versions** below)
- `blender/` — scripts that build and render the 3D scenes; `blender/real/` is the current pipeline

## Versions

- **V4 (current)** — `web/`, port 3000. "Night Shift": cinematic Cycles renders of detailed Blender scenes (`blender/real/`, outputs in `web/public/renders/`), scroll-scrubbed hero film (person → robot at the same bench), viewfinder HUD overlays, Archivo + JetBrains Mono. Pages: `/` and `/about`.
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
