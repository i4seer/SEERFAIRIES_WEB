"""Export the current Dark Folklore artwork without rebuilding the source books."""
from pathlib import Path
import hashlib
import json
import re
import shutil

from PIL import Image, ImageOps
from datetime import date

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refresh_collection_preview(books, book_numbers):
    """Keep this site's saved series preview aligned with its selected book."""
    registry = ROOT / 'data/seer-collections.json'
    if not registry.is_file():
        return
    data = json.loads(registry.read_text(encoding='utf-8'))
    current = next(b for b in data['collections'] if b['slug'] == 'seer-fairies')
    selected = next((b for b in books if b['title'] == current.get('cover_title')), None)
    if selected is None or (book_numbers is not None and selected['number'] not in book_numbers):
        return
    scene = ROOT / selected['artwork'].lstrip('/')
    shutil.copyfile(scene, ROOT / current['image'].lstrip('/'))
    with Image.open(scene) as image:
        current['width'], current['height'] = image.size
    if selected.get('full_cover') and selected['slug'] == 'the-each-uisge':
        current['alt'] = 'A black horse stands beside a lamplit dock and rowboat at the misty Carvell Reservoir.'
    if selected['cover'] and current.get('cover'):
        with Image.open(ROOT / selected['cover'].lstrip('/')) as image:
            size = (400, round(image.height * 400 / image.width))
            image.resize(size, Image.Resampling.LANCZOS).save(
                ROOT / current['cover'].lstrip('/'), quality=90, method=6)
        current['cover_width'], current['cover_height'] = size
    registry.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def _jacket(path, genre):
    text = path.read_text(encoding='utf-8-sig')
    parts = re.split(r'^(?:# ([A-Z][A-Z ]*)|([A-Z][A-Z_]*):)[ \t]*', text, flags=re.M)
    fields = {(parts[i] or parts[i+1]): parts[i+2].strip() for i in range(1,len(parts),3)}
    mapping = {'FRONT TAGLINE':'TAGLINE','BACK HOOK':'HOOK','BACK KICKER':'SUBHEAD',
               'BACK BLURB':'BODY','BACK CLOSING':'CLOSING'}
    missing = [source for source in mapping.values() if not fields.get(source)]
    if missing:
        raise ValueError(f'{path}: missing {", ".join(missing)}')
    return {'BOOK TYPE':genre, **{key:fields[source] for key,source in mapping.items()}}


def refresh(source, books, book_numbers=None):
    if not source.is_dir():
        raise FileNotFoundError(source)
    if (source / 'cover-concepts/dark-folklore-designs.json').is_file() and not any(source.glob('book*/kdp-export/*-cover-front.jpg')):
        return _refresh_legacy(source, books, book_numbers)

    manifest = ROOT / 'data/fairies-artwork.json'
    data = json.loads(manifest.read_text(encoding='utf-8'))
    records = {item['number']: item for item in data['books']}
    inputs = []
    for book in books:
        number = book['number']
        if book_numbers is not None and number not in book_numbers:
            continue
        folder = source / f'book{number:02}'
        front = folder / 'kdp-export' / (book['slug']+'-cover-front.jpg')
        painting = folder / 'images-print/background.png'
        jacket = folder / 'images-print/cover-copy.txt'
        if book_numbers is None and book['status'] != 'published' and not front.exists() and not painting.exists():
            continue
        if not front.is_file() or not painting.is_file():
            raise FileNotFoundError(f'{folder}: expected a KDP front JPEG and images-print/background.png')
        inputs.append((book, front, painting, jacket, _jacket(jacket,book['copy']['BOOK TYPE'])))
    for book, front, painting, jacket, copy in inputs:
        number, slug = book['number'], book['slug']
        base = ROOT / 'assets/covers' / slug
        shutil.copyfile(front, base.with_suffix('.jpg'))
        with Image.open(front) as image:
            size = [900, round(900 * image.height / image.width)]
            image.convert('RGB').resize(size,Image.Resampling.LANCZOS).save(base.with_suffix('.webp'),quality=90,method=5)
        scene_path = ROOT / f'assets/scenes/{slug}.webp'
        thumb_path = scene_path.with_name(slug+'-thumb.webp')
        with Image.open(painting) as image:
            scene = image.convert('RGB')
            for target, dimensions in ((scene_path,(1600,900)),(thumb_path,(480,300))):
                ImageOps.fit(scene,dimensions,Image.Resampling.LANCZOS,centering=(.5,.72)).save(target,quality=88,method=5)
            if number == 1:
                hero = ImageOps.fit(scene,(1920,1080),Image.Resampling.LANCZOS,centering=(.5,.72))
                hero.save(ROOT/'assets/hero-crossroads.webp',quality=90,method=5)
                hero.save(ROOT/'assets/hero-crossroads.png',optimize=True)
                for alias in ('seer-fairies-20261022.webp','seer-fairies-20261026.webp'):
                    shutil.copyfile(ROOT/'assets/hero-crossroads.webp', ROOT/'assets/seer-collections'/alias)
        book.setdefault('setting',book['copy']['BACK KICKER'])
        book.pop('source_crop',None)
        book.update(size=size, copy=copy, cover=f'/assets/covers/{slug}.webp',
                    full_cover=f'/assets/covers/{slug}.jpg', artwork=f'/assets/scenes/{slug}.webp',
                    artwork_thumb=f'/assets/scenes/{slug}-thumb.webp', copy_kind='approved cover text',
                    source_copy=jacket.relative_to(source).as_posix(),source_art=front.relative_to(source).as_posix(),
                    source_art_sha256=fingerprint(front),source_scene=painting.relative_to(source).as_posix())
        records[number] = {key:book[key] for key in ('number','title','source_art','source_art_sha256','source_scene',
                                                    'cover','full_cover','artwork','accent')}
        records[number].update(cover_kind='KDP front cover',source_scene_sha256=fingerprint(painting))
        print(f'Updated case {number:02}: {book["title"]}',flush=True)
    refresh_collection_preview(books, {book['number'] for book,*_ in inputs})
    updated = [records[b['number']] for b in books]
    if data['books'] != updated:
        data.update(books=updated, refreshed_on=date.today().isoformat())
        manifest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
    return books


def _refresh_legacy(source, books, book_numbers=None):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    designs = {b['number']: b for b in json.loads((source / 'cover-concepts/dark-folklore-designs.json').read_text(encoding='utf-8'))}
    covers = ROOT / 'assets/covers'
    scenes = ROOT / 'assets/scenes'
    covers.mkdir(exist_ok=True)
    scenes.mkdir(exist_ok=True)
    previous = {}
    if book_numbers is not None:
        previous = {b['number']: b for b in json.loads((ROOT / 'data/fairies-artwork.json').read_text(encoding='utf-8'))['books']}
    records = []
    for b in books:
        if book_numbers is not None and b['number'] not in book_numbers:
            records.append(previous[b['number']])
            continue
        b.pop('setting', None)
        b.pop('full_cover', None)
        directory = source / f'book{b["number"]:02}'
        master = directory / 'images-print/background-dark-folklore-master.png'
        if not master.is_file():
            raise FileNotFoundError(master)
        front_art = directory / 'images-print/cover-front.png'
        wrap_art = directory / 'images-print/cover-print-ready-no-barcode.png'
        metadata = directory / 'build-metadata.json'
        design = designs[b['number']]
        b['accent'] = '#' + ''.join(f'{v:02x}' for v in design['accent'])
        if front_art.is_file() or (wrap_art.is_file() and metadata.is_file()):
            if front_art.is_file():
                art = front_art
                front = Image.open(art).convert('RGB')
                b.pop('source_crop', None)
            else:
                art = wrap_art
                front, crop = extract_front(art, metadata)
                b['source_crop'] = crop
            size = [900, round(front.height * 900 / front.width)]
            b['cover'] = f'/assets/covers/{b["slug"]}.webp'
            front.resize(tuple(size), Image.Resampling.LANCZOS).save(ROOT / b['cover'].lstrip('/'), quality=89, method=6)
            front.save(covers / f'{b["slug"]}.jpg', quality=93, optimize=True)
            b.update(size=size, source_art=art.relative_to(source).as_posix(), source_art_sha256=fingerprint(art))
            cover_kind = 'finished print cover'
        else:
            # New illustrations can be shown before print geometry exists, but
            # must not be presented as completed covers or publication evidence.
            b['cover'] = None
            b['size'] = [900, 1389]
            b['source_art'] = master.relative_to(source).as_posix()
            b.pop('source_crop', None)
            b['source_art_sha256'] = fingerprint(master)
            cover_kind = 'illustration preview; finished cover forthcoming'
        scene = Image.open(master).convert('RGB')
        b['artwork'] = f'/assets/scenes/{b["slug"]}.webp'
        b['artwork_thumb'] = f'/assets/scenes/{b["slug"]}-thumb.webp'
        b['source_scene'] = master.relative_to(source).as_posix()
        ImageOps.fit(scene, (1600, 900), Image.Resampling.LANCZOS, centering=(.65, .58)).save(ROOT / b['artwork'].lstrip('/'), quality=87, method=6)
        ImageOps.fit(scene, (480, 300), Image.Resampling.LANCZOS, centering=(.68, .58)).save(ROOT / b['artwork_thumb'].lstrip('/'), quality=86, method=6)
        if b['number'] == 1:
            hero = ImageOps.fit(scene, (1920, 1080), Image.Resampling.LANCZOS, centering=(.65, .58))
            hero.save(ROOT / 'assets/hero-crossroads.webp', quality=90, method=6)
            hero.save(ROOT / 'assets/hero-crossroads.png', optimize=True)
            hero.save(ROOT / 'assets/seer-collections/seer-fairies-20261022.webp', quality=90, method=6)
        copy_path = directory / 'images-print/cover-copy.txt'
        parts = re.split(r'(?m)^## ([A-Z][A-Z ]*)[ \t]*$', copy_path.read_text(encoding='utf-8-sig'))
        jacket = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}
        required = ('FRONT TAGLINE', 'BOOK TYPE', 'BACK HOOK', 'BACK KICKER', 'BACK BLURB', 'BACK CLOSING')
        assert all(jacket.get(key) for key in required), copy_path
        b['copy'] = {key: jacket[key] for key in required}
        b['source_copy'] = copy_path.relative_to(source).as_posix()
        b['copy_kind'] = 'approved cover text'
        records.append({'number': b['number'], 'title': b['title'], 'cover_kind': cover_kind, 'source_art': b['source_art'], 'source_art_sha256': b['source_art_sha256'], 'source_scene': b['source_scene'], 'source_scene_sha256': fingerprint(master), 'cover': b['cover'], 'artwork': b['artwork'], 'accent': b['accent']})
        print(f'Synced case {b["number"]:02}: {b["title"]} ({cover_kind})', flush=True)
    refresh_collection_preview(books, book_numbers)
    if book_numbers is not None:
        (ROOT / 'data/fairies-artwork.json').write_text(json.dumps({'source': 'SEERFAIRIES', 'refreshed_on': '2026-11-30', 'books': records}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        return books
    fonts = ROOT / 'assets/fonts'
    for name in ('AlegreyaSC-Black', 'Charter-Regular', 'Charter-Italic', 'Charter-Bold'):
        font = TTFont(source / 'fonts' / f'{name}.ttf')
        options = subset.Options()
        options.flavor = 'woff'
        worker = subset.Subsetter(options=options)
        worker.populate(unicodes=list(range(0x250)) + list(range(0x2010, 0x2028)) + list(range(0x2190, 0x219A)))
        worker.subset(font)
        font.flavor = 'woff'
        font.save(fonts / f'{name}.woff')
    for name in ('AlegreyaSC-OFL.txt', 'Charter-LICENSE.txt'):
        shutil.copyfile(source / 'fonts' / name, fonts / name)
    for name in ('author', 'logo'):
        image = Image.open(source / 'assets' / f'{name}.png').convert('RGB')
        image.thumbnail((900, 900), Image.Resampling.LANCZOS)
        image.save(ROOT / 'assets' / f'{name}.webp', quality=90, method=6)
    (ROOT / 'data/fairies-artwork.json').write_text(json.dumps({'source': 'SEERFAIRIES', 'refreshed_on': '2026-11-30', 'books': records}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return books


def extract_front(art, metadata):
    """Fallback for source books that supply a wrap rather than a front export."""
    geometry = json.loads(metadata.read_text(encoding='utf-8'))['print']
    wrap = Image.open(art).convert('RGB')
    assert wrap.size == (geometry['cover_width_px'], geometry['cover_height_px']), art
    dpi = geometry['dpi']
    left = wrap.width - round((geometry['trim_width_in'] + geometry['bleed_in']) * dpi)
    top = round(geometry['bleed_in'] * dpi)
    crop = [left, top, left + round(geometry['trim_width_in'] * dpi), top + round(geometry['trim_height_in'] * dpi)]
    return wrap.crop(crop), crop
