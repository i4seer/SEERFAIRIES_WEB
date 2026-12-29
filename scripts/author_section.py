"""Render the locally bundled i4Seer author section; no network or deployment."""
from pathlib import Path
import hashlib
import html
import json
import re

START = '<!-- seer-author:start -->'
END = '<!-- seer-author:end -->'
BLOCK = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)


def version(root, path):
    return path + '?v=' + hashlib.sha256((Path(root) / path.lstrip('/')).read_bytes()).hexdigest()[:12]


def render_author_note(root):
    root = Path(root)
    data = json.loads((root / 'data/author-note.json').read_text(encoding='utf-8'))
    e = lambda value: html.escape(str(value), quote=True)
    image = data['image']
    full = version(root, image['full'])
    small = version(root, image['small'])
    paragraphs = ''.join('<p' + (' class="sp-author-lede"' if index == 0 else '') + '>' + e(text) + '</p>' for index, text in enumerate(data['paragraphs']))
    return START + f'''<section class="sp-author" id="{e(data['section_id'])}" aria-labelledby="{e(data['heading_id'])}"><div class="sp-author-inner"><figure class="sp-author-figure"><img src="{full}" srcset="{small} 640w, {full} 1600w" sizes="(max-width:760px) 100vw, 50vw" width="{image['width']}" height="{image['height']}" alt="{e(image['alt'])}" loading="lazy" decoding="async"><figcaption>{e(data['caption'])}</figcaption></figure><article class="sp-author-note"><p class="sp-author-kicker">{e(data['eyebrow'])}</p><h2 id="{e(data['heading_id'])}">{e(data['name'])}</h2>{paragraphs}<p class="sp-author-signature">{e(data['signature'])}</p></article></div></section>''' + END


def update_author_sections(root):
    root = Path(root)
    data = json.loads((root / 'data/author-note.json').read_text(encoding='utf-8'))
    path = root / data['page']
    before = path.read_bytes().decode('utf-8')
    text, count = BLOCK.subn(lambda match: render_author_note(root), before)
    if count != 1:
        raise ValueError(f'{path}: expected one shared author section, found {count}')
    link = '<link rel="stylesheet" data-seer-author href="' + version(root, '/assets/author-note/author-note.css') + '">'
    pattern = re.compile(r'<link\b(?=[^>]*\bdata-seer-author\b)[^>]*>', re.S)
    if pattern.search(text):
        text = pattern.sub(lambda match: link, text)
    else:
        if text.count('</head>') != 1:
            raise ValueError(f'{path}: expected one document head')
        text = text.replace('</head>', link + '</head>', 1)
    if text != before:
        path.write_bytes(text.encode('utf-8'))
    print(f'{root.name}: refreshed the shared author image, note, and stylesheet.')


if __name__ == '__main__':
    update_author_sections(Path(__file__).resolve().parents[1])
