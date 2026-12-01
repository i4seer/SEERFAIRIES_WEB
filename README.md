# Seer Fairies

Independent static website for B. Carter’s Seer Fairies collection. Host name: `fairies.i4seer.com` (existing CNAME retained).

The site includes a homepage, a catalog of published books, 22 retained case pages, The Seer, About, News, Contact, other series, and a custom 404 page. The Books page has no search or filter controls or behavior. All fonts, artwork, styles, and scripts are local. No JavaScript framework or external build dependencies are required to serve it.

The public Books page and homepage shelves show published titles only: currently The Púca, The Sluagh, and The Each-Uisge. A single “More books in development” notice represents planned work. Unpublished source records and case pages remain ready for future releases; they are excluded from public shelves, related-book navigation, and the sitemap. Publication status is maintained in `data/books.json`.

## Build and preview

With Python installed, run `python scripts/build_site.py`. Preview using `python -m http.server 8771` from this folder, then open `http://127.0.0.1:8771/`. Directory-based routes need a static host that serves `index.html`. GitHub Pages supports this layout. Publish the repository root; deployment is separate from the local build.

## Maintain the books

- `data/books.json`: titles, routes, copy, cover provenance, publication status, and edition URLs.
- `data/site.json`: branding, canonical host, and browsing groups.
- `scripts/build_site.py`: page layouts and editorial content.
- `assets/site.css` and `assets/site.js`: theme, responsive behavior, catalog filters, and mobile menu.

To refresh current print art and approved jacket text, install Pillow and fonttools in your chosen Python environment and run `python scripts/build_site.py --source C:/SEERFAIRIES`. The script uses the latest `images-print/cover-front.png`, falling back to extracting a front from `cover-print-ready-no-barcode.png` with `build-metadata.json` geometry when necessary, and reads the current `images-print/cover-copy.txt` sections. It also exports the text-free `background-dark-folklore-master.png` illustrations, local web fonts, source author/logo assets, and the homepage hero. It preserves edition links and publication status.

Books 1–20 currently have finished print covers. Books 21–22 have updated illustrations and approved jacket copy, but no finished cover wraps or print geometry. Those two cases show their actual source illustrations in clearly labeled preview panels. Future source refreshes will pick up finished print covers when available.

Published editions verified November 30, 2026: The Púca, The Sluagh, and The Each-Uisge, each in Kindle and paperback. Both supplied Amazon series views list three books; the Kindle view has purchase controls and the selected paperback view has an Add to cart button for each title. All six edition links remain unchanged. Evidence and edition URLs are in `docs/amazon-editions.json`. Book 4 is in review and Book 5 is in writing, as updated by the author on October 26, 2026. Keep other unreleased books forthcoming until release is verified. Do not import production status conventions from other collections without checking them.

## November 30, 2026 refresh

Refreshed all 20 finished covers from production front exports and refreshed the illustrations for all 22 cases. Books 21–22 still have no finished cover exports and remain clearly labeled illustration previews. The local Each-Uisge series preview and cover thumbnail are refreshed from Book 3 while retaining the correct image description and dimensions. Books and homepage shelves retain only the three published titles and a development placeholder. News includes the current Amazon check and preserves the author's Book 4 review and Book 5 writing update. The existing cover-inspired theme and collection navigation are retained. All edits are local; GitHub, deployment and validation remain with the site owner.

## Visual assets

The current book covers are extracted from the author’s supplied Dark Folklore print-ready artwork. The homepage hero uses the actual text-free Púca illustration. Each book banner uses its own scene; the homepage’s four browsing groups use corresponding illustrations from the collection. `data/fairies-artwork.json` records source fingerprints for all 22 cases.

The theme follows the covers: soot-black and forest surfaces, bone cream (`#f5ebd1`), autumn amber (`#ecad52`), and the individual accent palette of each book. Titles use the same Alegreya SC Black as the covers, with Charter for reading. Web fonts and their licenses are local in `assets/fonts/`. Historical hero art direction is retained in `docs/hero-art-direction.txt`.

## 2026-10-26 artwork refresh

October 31: refreshed Book 3, The Each-Uisge, from its current cover wrap and background master. To update one book without touching the others, use `python scripts/build_site.py --source C:/SEERFAIRIES --book 3`. SEERWEB and the shared series previews now feature this Book 3 artwork.

Refreshed all 20 finished covers and illustrations for all 22 cases. Replaced the old photographic hero with the current engraved artwork, applied the cover typography and palette across the site, and added book-specific artwork banners. Published listings, edition links, contact details, and the existing hosting configuration are retained. The Books page has no search or filter capability. The update is local; deployment remains separate.

Canonical URLs, social previews, Book structured data, sitemap, robots file, local favicon, and a web manifest are generated. Keep `CNAME` aligned with `data/site.json` if the domain changes. Assets receive content hashes for cache refreshes. No analytics, signup, checkout, or contact-form backend is included; contact addresses use existing publisher email links.

The existing Git repository and CNAME were preserved. No hosting deployment was performed as part of creating the local site.

## Domain links prepared October 31, 2026

This local project targets `https://fairies.i4seer.com/`. Website links, metadata and page generators use the i4seer.com collection subdomains. The publisher bar links to i4Seer Home and all six collections, with a compact Collections menu on smaller screens. Family links open in the same tab; Amazon links remain unchanged. Local CNAME files are prepared for the target addresses. Deployment, GitHub Pages settings, DNS, redirects and validation are handled by the site owner. No deployment or validation is performed by this update. Historical verification records in docs retain their original addresses and dates.
