# Deploying the O'WOW site to Vercel

The site is a standard Next.js app. It needs no database, no API keys and no
environment variables, so either route below works with all defaults.

---

## Route A — GitHub + Vercel (recommended)

Every future change you push redeploys automatically.

1. **Create a GitHub repository**
   - Go to https://github.com/new
   - Name it e.g. `owow-site`, set it to **Private**, and do **not** add a README,
     .gitignore or licence (this folder already has them). Click **Create repository**.

2. **Upload the code**
   - Easiest (no terminal): on the new empty repo page click
     **"uploading an existing file"**, then drag in everything from the unzipped
     `owow-site` folder (all files and folders, including `src`, `public`,
     `package.json`, `package-lock.json`, `next.config.ts`, etc.).
     Click **Commit changes**.
   - Or with a terminal, inside the unzipped folder:
     ```bash
     git init
     git add .
     git commit -m "O'WOW site V2"
     git branch -M main
     git remote add origin https://github.com/<your-username>/owow-site.git
     git push -u origin main
     ```

3. **Import into Vercel**
   - Go to https://vercel.com/new and sign in (you can sign in with GitHub).
   - Under **Import Git Repository**, pick `owow-site` (grant Vercel access to it
     if asked).
   - Vercel detects **Next.js** automatically. Leave every setting as it is
     (Root Directory: `./`, Build Command: default, no environment variables).
   - Click **Deploy**. In about 1–2 minutes you get a live link like
     `owow-site.vercel.app`.

4. **(Optional) Use your own domain**
   - In the Vercel project: **Settings → Domains → Add**, enter e.g.
     `owowlabs.ai` or `new.owowlabs.ai`, and follow the DNS instructions Vercel
     shows (usually one record at your domain provider).
   - Tip: test on a subdomain like `new.owowlabs.ai` first so the current site
     stays live until the founder signs off.

---

## Route B — Vercel CLI (straight from your Mac)

1. Install Node.js 22 or newer if you don't have it (https://nodejs.org).
2. In Terminal, go into the unzipped folder:
   ```bash
   cd ~/Downloads/owow-site
   ```
3. Install the Vercel CLI and log in:
   ```bash
   npm i -g vercel
   ```
   ```bash
   vercel login
   ```
4. Deploy a preview (answer the prompts with the defaults):
   ```bash
   vercel
   ```
5. When the preview looks right, publish to production:
   ```bash
   vercel --prod
   ```

---

## Check it locally first (optional)

```bash
npm install
npm run build
npm run start
```

Then open http://localhost:3000.

## Notes

- `node_modules` and `.next` are deliberately not included — Vercel installs and
  builds everything itself.
- The 3D models are in `public/models/` (about 3.5 MB, ~0.75 MB compressed);
  they must be uploaded along with the code.
- Placeholder content still to replace before a public launch: the logo is a
  vector redraw of the supplied mark (swap in the original file when available),
  and all 3D scenes are marked "illustrative".
