# Shared collection discovery — December 15, 2026

The “More stories from B. Carter” section uses one publisher-hosted cover collage and a link to the complete directory at `https://i4seer.com/series/`. Both the image and button open that directory in the same tab. Site themes and top navigation remain local.

- Desktop image: `https://i4seer.com/images/series/collections-collage.webp`
- Phone image: `https://i4seer.com/images/series/collections-collage-mobile.webp`
- Images are generated from every entry in `C:/SeerPress_Web/I4SEER_WEB/data/series.json`.
- Footer discovery links use the same central directory; `/other-series/` is a noindex redirect for old bookmarks, excluded from sitemaps.

Add or refresh a collection on I4SEER_WEB, run `python scripts/build_site.py` and `python scripts/verify_site.py`, then deploy the hub. Existing series sites automatically request the updated collage after image caches refresh. No sibling-site refresh is required just to add a collection to the collage. Deploy the hub first for the initial rollout, then the series sites.

`python scripts/update_collections.py` refreshes a series site's installed section and redirects. Native builders run it automatically. The local `data/seer-discovery.json` supplies the theme and placement; older collection snapshots and image-card assets are retained for compatibility with artwork tools and are no longer used for discovery. The feature works without JavaScript; if the remote image is unavailable, its text button and image alt text still link to the directory.

The all-series navigation bar at the top is separate. Adding a link there still requires updating its local navigation data/templates. These changes do not publish a website or modify Git, GitHub or DNS.

## Refreshing the shared cover images

The desktop and phone collages use the latest first-book covers in the publisher registry. The publisher build records a content revision in `docs/collection-collage.json`. The shared-section installer copies that revision to `data/seer-discovery.json`; the image requests add `?v=REVISION` to help bypass an older cached image during a refresh. The image filenames stay stable. Existing revision queries still refer to those same files, so future publisher replacements remain available after caches expire without editing every series site.

These are images hosted on **i4seer.com**, including when previewing a series on a local web server. Publish the updated publisher collage assets first, then the updated series pages for this refresh. Updating only a series website does not replace the image hosted on i4Seer. No Git or deployment actions are performed by the refresh scripts.
