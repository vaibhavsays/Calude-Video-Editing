# Swasthya Bima Salahkar: demo website

**The whole site is one file: `index.html`.** It holds all 23 pages (home, 4 services, 16 plans, claims, contact) with working navigation between them. Open it in a browser, or upload that single file to any host (Netlify Drop, Hostinger, GitHub Pages).

- **Phone / WhatsApp number:** set `PHONE` at the top of `assets/site.js`, then rebuild.
- **Content:** all text lives in `src/content.mjs`. Edit it, then run `node src/build.mjs` to regenerate `index.html`.
- **To add before launch:** IRDAI registration number (footer, in `src/build.mjs`), real customer reviews, office address.
