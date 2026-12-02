# Hontrix Pay marketing site
Next.js 14 (App Router), TypeScript, Tailwind, React Three Fiber + drei, GSAP ScrollTrigger, Lenis, Framer Motion.
## Run
`npm install && npm run dev` then open http://localhost:3000
## Form (pick one, set in Vercel env vars)
- `RESEND_API_KEY` (+ optional `RESEND_FROM` for a verified domain, `CONTACT_EMAIL`)
- or `FORMSPREE_ID`
Without either, the form shows a fallback asking visitors to email directly.
## Deploy
`vercel` (or import the repo). Set `NEXT_PUBLIC_SITE_URL` for OG tags.
## Notes
- Hero: `components/Hero3D.tsx`. Scroll progress comes from `components/Smooth.tsx` (`prog.p`, `--hp`). Reduced motion, low-power and no-WebGL devices get a static SVG.
- All copy is from the brief. Findings are labelled illustrative. No certifications, customers or integrations are claimed.
- Not yet done: screenshot review at 375/768/1440, Lighthouse and WCAG audit. Run `npx lighthouse` after deploy.

## Live demo (V0 engine merged)
`engine/` is the Gap Check V0 engine (Python). The site's **Live demo** section replays a real engine run on the bundled synthetic data, using `public/demo/gapcheck.json` plus the real PDF and XLSX it produced. No Python runs on Vercel and visitors cannot upload files; the demo is clearly labelled synthetic.
Regenerate after changing the engine: `pip install -r engine/requirements.txt && python engine/export_demo.py`
Run the engine's own local UI for real client files: `cd engine && python -m hontrix ui`.
