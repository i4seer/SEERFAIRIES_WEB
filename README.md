# Seer Fairies website

The three published cases — The Púca, The Sluagh and The Each-Uisge — use the painted editions from C:/SeerPress/SEERFAIRIES. Each book has an exact full-size KDP front JPEG, a lightweight web cover, a scene and a thumbnail. The homepage features Hollow Creek. Each of the three case pages includes the current jacket text, links to its Kindle and paperback editions, and a full-size cover.

The public catalog follows the publication status in data/books.json. The retained case pages for Books 4–22 use their earlier artwork until new print exports are available. Books 21–22 still show labeled illustration previews.

## Build and preview

    python scripts/build_site.py
    python -m http.server 8771

The first command rebuilds the pages from the saved data. The second serves them at http://127.0.0.1:8771/. The site uses directory routes, local fonts, a shared Seer Press navigation bar and the existing fairies.i4seer.com domain.

## Refresh from the book project

    python scripts/build_site.py --source
    python scripts/build_site.py --source --book 2

The source option defaults to C:/SeerPress/SEERFAIRIES. You can pass a different directory after the option. The artwork sync uses Pillow to export the web versions. Each published source folder supplies kdp-export/<slug>-cover-front.jpg, images-print/background.png and images-print/cover-copy.txt. The sync reads the cover and painting fingerprints into data/fairies-artwork.json and retains the existing publication status and purchase links.

## 2026-10-26 artwork refresh

October 31: refreshed Book 3, The Each-Uisge, from its current cover wrap and background master. To update one book without touching the others, use `python scripts/build_site.py --source C:/SEERFAIRIES --book 3`. SEERWEB and the shared series previews now feature this Book 3 artwork.

Refreshed all 20 finished covers and illustrations for all 22 cases. Replaced the old photographic hero with the current engraved artwork, applied the cover typography and palette across the site, and added book-specific artwork banners. Published listings, edition links, contact details, and the existing hosting configuration are retained. The Books page has no search or filter capability. The update is local; deployment remains separate.

Canonical URLs, social previews, Book structured data, sitemap, robots file, local favicon, and a web manifest are generated. Keep `CNAME` aligned with `data/site.json` if the domain changes. Assets receive content hashes for cache refreshes. No analytics, signup, checkout, or contact-form backend is included; contact addresses use existing publisher email links.

The existing Git repository and CNAME were preserved. No hosting deployment was performed as part of creating the local site.

## Domain links prepared October 31, 2026

This local project targets `https://fairies.i4seer.com/`. Website links, metadata and page generators use the i4seer.com collection subdomains. The publisher bar links to i4Seer Home and all six collections, with a compact Collections menu on smaller screens. Family links open in the same tab; Amazon links remain unchanged. Local CNAME files are prepared for the target addresses. Deployment, GitHub Pages settings, DNS, redirects and validation are handled by the site owner. No deployment or validation is performed by this update. Historical verification records in docs retain their original addresses and dates.


## Current cover refresh — December 29, 2026

Books now live under `C:/SeerPress`; this website is in `C:/SeerPress_Web/SEERFAIRIES_WEB`. Run `python scripts/refresh_covers.py` (Pillow required) to import the current KDP front JPEGs and `images-print/background.png` paintings. This artwork-only command keeps reader copy, publication status, Amazon links, navigation and the existing theme. It records exact source paths, hashes and retained editions in `data/cover-refresh.json`; books without new exports retain their earlier artwork. The new command supersedes the older source-refresh paths below. A normal page build still uses saved local artwork. No Git or deployment actions.

## Shared author section

The About author section matches https://i4seer.com/about/#author, including its scarecrow image, caption, four-paragraph note, typography and responsive layout. Local artwork, font and stylesheet copies are in `assets/author-note/`; the content snapshot is `data/author-note.json`. `scripts/author_section.py` refreshes only this section. The available page builders call the renderer and refresh helper automatically.
