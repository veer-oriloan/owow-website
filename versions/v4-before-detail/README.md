# O'WOW — website (V2)

Homepage prototype for O'WOW (owowlabs.ai): a scroll-told story rendered as one
WebGL particle scene (three.js), with 3D models built in Blender.

## Run locally

```bash
npm install
npm run dev
```

Then open http://localhost:3000.

## Deploy to Vercel

This folder is a standard Next.js app — Vercel detects it automatically.
No environment variables are needed.

- Framework preset: **Next.js** (auto-detected)
- Build command: `next build` (default)
- Output: default
- Node.js: 22 or newer (Vercel's default is fine)

See `DEPLOY.md` for click-by-click steps.

## Where things are

- `src/app/` — page, layout, global styles, tab icon
- `src/components/` — sections (Story, Senses, Field, Closing), nav, logo, 3D layer
- `src/lib/` — particle engine (`stage.ts`), scroll director, story/camera setup, shape sampling (runs in a Web Worker)
- `public/models/` — the nine 3D models (GLB) exported from Blender

The Blender source scripts live outside this folder (`../blender/`) and are not
needed to host the site.
