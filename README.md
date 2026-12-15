# korlogg.com

Static site for Körlogg (plain HTML/CSS, no cookies; the only scripts are the device class in the head, `assets/stats.js` and the redirect on `/download/`). Served by GitHub Pages from `main` (repo root).

- Edit copy: `tools/content.py`, guides `src/guides/`, legal texts `src/legal/<lang>/`.
- Körlogg 2.0 wording: set `KORLOGG_2_0_RELEASED = True` in `tools/config.py` when 2.0 is released.
- Rebuild: `python3 tools/build.py` (writes the HTML into the repo root), then `python3 tools/check.py --external`.
- Scheduled guides: `<!-- publish: YYYY-MM-DD -->`; deployed by `.github/workflows/publish.yml` (push + Tue/Fri 05:00 UTC). See `docs/CONTENT_QUEUE.md`.
- Help/FAQ comes from the app: `python3 tools/extract_help.py <git-ref>`; images: `python3 tools/images.py`.
- Screenshots of the home pages: serve with `python3 -m http.server 8766 --bind 127.0.0.1`, then `python3 tools/screens.py`.
- Search engines: Google Search Console (alagic.se@gmail.com, domain property) and Bing Webmaster Tools (meta tag msvalidate.01) have the sitemap. IndexNow (`tools/indexnow.py`, key file in the root) pings Bing after every deploy: changed pages on push, new guides on their publish day. `--all` resubmits everything.
- Rules for every text here are in `~/repo/Korlogg/CLAUDE.md` ("Public texts sell Körlogg"). Since 2026-12-03 (Amir: "Yes, write it"): in a page title and H1 and in the text of a link from another site, "Körlogg" comes with its word ("Körlogg Fahrtenbuch", "Körlogg körjournal", "Körlogg mileage log" …), because Google answers the bare name with the jewellery house Korloff or with "Menade du: körjournal".
- Körlogg's own YouTube channels and Facebook pages are listed in `tools/config.py` (`PROFILES`); the home pages name them in the app's JSON-LD (`sameAs`), the English root page all of them. Add a new channel or page there.
- E-Rechnung (the invoice app for Germany, e-rechnung-mobil.de) has a section on `/de/` and a card in the German guides whose head has `<!-- sister: erechnung -->`; texts in `erechnung_section()` and `erechnung_card()` in `tools/build.py`, link in `tools/config.py`.
