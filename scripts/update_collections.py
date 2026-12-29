"""Use the publisher's shared collage instead of copied collection catalogs.

Run locally as scripts/update_collections.py. No network, Git or deployment.
"""
from pathlib import Path
import hashlib
import html
import importlib.util
import json
import os
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

DIRECTORY_URL = 'https://i4seer.com/series/'
DESKTOP_IMAGE = 'https://i4seer.com/images/series/collections-collage.webp'
PHONE_IMAGE = 'https://i4seer.com/images/series/collections-collage-mobile.webp'
START = '<!-- seer-collections:start -->'
END = '<!-- seer-collections:end -->'
MARKERS = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)
e = lambda value: html.escape(str(value), quote=True)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding='utf-8') != value:
        path.write_text(value, encoding='utf-8', newline='\n')


def collage_urls(config):
    revision = str(config.get('collage_revision', ''))
    if revision and not re.fullmatch(r'[0-9a-f]{12}', revision):
        raise ValueError('Invalid publisher collage revision')
    suffix = '?v=' + revision if revision else ''
    return DESKTOP_IMAGE + suffix, PHONE_IMAGE + suffix


def render_promotion(root, config=None):
    root = Path(root)
    config = config or json.loads((root / 'data/seer-discovery.json').read_text(encoding='utf-8'))
    desktop_image, phone_image = collage_urls(config)
    return START + f'''<section class="seer-discovery sc-collage sc-theme-{e(config['current'])}" aria-labelledby="sc-discovery-title"><div class="sc-shell"><div class="sc-collage-copy"><p class="sc-eyebrow">The Seer Press collection</p><h2 class="sc-heading" id="sc-discovery-title">More stories from B. Carter</h2><p class="sc-intro">Explore the full collection of worlds, adventures, mysteries and darker stories at i4Seer.</p><a class="sc-all" href="{DIRECTORY_URL}">Explore all Seer Press series</a></div><a class="sc-collage-link" href="{DIRECTORY_URL}" aria-label="Explore all Seer Press series"><picture><source media="(max-width:560px)" srcset="{phone_image}"><img src="{desktop_image}" width="1600" alt="Explore the Seer Press series by B. Carter" loading="lazy" decoding="async"></picture></a></div></section>''' + END


def directory_redirect():
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>All Seer Press series</title><meta name="theme-color" content="#12221d"><link rel="stylesheet" href="/assets/site.css"><meta name="robots" content="noindex,follow"><link rel="canonical" href="{DIRECTORY_URL}"><meta http-equiv="refresh" content="0;url={DIRECTORY_URL}"></head><body><main class="lost"><div class="shell"><h1>All Seer Press series</h1><p><a href="{DIRECTORY_URL}">Explore the full collection at i4Seer</a></p></div></main></body></html>\n'''


def _footer(raw):
    match = re.search(r'<footer\b.*?</footer>', raw, re.S)
    if not match:
        return raw
    footer = match[0]
    group = re.compile(r'<div\b[^>]*>\s*<h([2345])\b[^>]*>\s*(?:Other series|More stories|More Seer|Other collections|Other Seer collections)\s*</h\1>.*?</div>', re.S | re.I)

    def replace(found):
        level = found[1]
        return f'<div class="sc-footer-links"><h{level}>More stories</h{level}><a href="{DIRECTORY_URL}">All Seer Press series</a></div>'

    footer, count = group.subn(replace, footer)
    if not count and DIRECTORY_URL not in footer:
        footer = footer.replace('</footer>', f'<div class="sc-footer-central"><a href="{DIRECTORY_URL}">All Seer Press series</a></div></footer>')
    return raw[:match.start()] + footer + raw[match.end():]


def _remove_directory_route(root):
    sitemap = root / 'sitemap.xml'
    if sitemap.exists():
        tree = ET.fromstring(sitemap.read_text(encoding='utf-8'))
        changed = False
        for item in list(tree):
            location = next((node for node in item if node.tag.endswith('loc')), None)
            if location is not None and urlsplit(location.text or '').path.rstrip('/') == '/other-series':
                tree.remove(item)
                changed = True
        if changed:
            ET.register_namespace('', 'http://www.sitemaps.org/schemas/sitemap/0.9')
            write(sitemap, '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(tree, encoding='unicode') + '\n')
    routes = root / 'routes.json'
    if routes.exists():
        values = json.loads(routes.read_text(encoding='utf-8'))
        if isinstance(values, list):
            cleaned = [route for route in values if not isinstance(route, str) or route.rstrip('/') != '/other-series']
            if cleaned != values:
                write(routes, json.dumps(cleaned, indent=2) + '\n')
    settings = root / 'staticwebapp.config.json'
    if settings.exists():
        data = json.loads(settings.read_text(encoding='utf-8'))
        old = data.get('routes', [])
        desired = [{'route': route, 'redirect': DIRECTORY_URL, 'statusCode': 301} for route in ['/other-series', '/other-series/']]
        new = [item for item in old if item.get('route', '').rstrip('/') != '/other-series'] + desired
        if new != old:
            data['routes'] = new
            write(settings, json.dumps(data, indent=2) + '\n')


def update(root=None):
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    config_path = root / 'data/seer-discovery.json'
    if not config_path.exists():
        raise FileNotFoundError('Shared discovery requires ' + str(config_path))
    config = json.loads(config_path.read_text(encoding='utf-8'))
    preview = render_promotion(root, config)
    css = '/assets/seer-collections/collections.css'
    version = hashlib.sha256((root / css.lstrip('/')).read_bytes().replace(b'\r\n',b'\n')).hexdigest()[:12]
    css_tag = f'<link rel="stylesheet" data-seer-collections href="{css}?v={version}">'
    processed = promoted = 0
    for directory, folders, names in os.walk(root):
        folders[:] = [name for name in folders if not name.startswith('.') and name not in {'__pycache__', 'node_modules'}]
        for name in names:
            if not name.endswith('.html'):
                continue
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if relative == 'other-series/index.html':
                continue
            original = path.read_text(encoding='utf-8')
            # Plain redirect pages have no site header and carry no discovery section.
            if not re.search(r'<header\b[^>]*\bclass=["\'][^"\']*(?:site-header|masthead)', original):
                continue
            had_preview = bool(MARKERS.search(original))
            raw = MARKERS.sub('', original)
            raw = re.sub(r'<link\b[^>]*data-seer-collections[^>]*>', '', raw)

            def legacy_section(found):
                nonlocal had_preview
                block = found[0]
                is_old = 'sc-preview' in block or ('collection-grid' in block and 'More from Seer Press' in block) or (re.search(r'cross-grid|series-grid', block) and len(set(re.findall(r'https://[a-z]+\.i4seer\.com/', block))) >= 2)
                if is_old:
                    had_preview = True
                    return ''
                return block

            raw = re.sub(r'<section\b[^>]*>.*?</section>', legacy_section, raw, flags=re.S)
            raw, asides = re.subn(r'<aside\b[^>]*class="more-series"[^>]*>.*?</aside>', '', raw, flags=re.S)
            had_preview = had_preview or bool(asides)
            is_book = relative.startswith('books/') and relative.count('/') >= 2 and relative.endswith('/index.html')
            show = had_preview or relative == 'index.html' or is_book or config.get('placement') == 'all'
            if show and '</main>' in raw:
                raw = raw.replace('</main>', preview + '</main>', 1)
                promoted += 1
            raw = _footer(raw)
            if show or '<footer' in raw:
                raw = raw.replace('</head>', css_tag + '</head>', 1)
            write(path, raw)
            processed += 1
    write(root / 'other-series/index.html', directory_redirect())
    _remove_directory_route(root)
    # The six original generators rely on this existing helper to restore their bar.
    family = root / 'scripts/family_navigation.py'
    if family.is_file():
        spec = importlib.util.spec_from_file_location('_local_seer_family', family)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.update_family_navigation(root)
    print(f'{root.name}: {promoted} shared collages, {processed} pages; directory and footer links use i4Seer.')


if __name__ == '__main__':
    update()
