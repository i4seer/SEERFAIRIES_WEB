"""Refresh website artwork from C:/SeerPress without rebuilding books or changing reader copy.

Run python scripts/refresh_covers.py. Requires Pillow. Optional --source overrides
the book folder. Existing artwork is retained when no new source export exists.
"""
from pathlib import Path
from urllib.parse import urlsplit, unquote
from datetime import datetime
import argparse, hashlib, json, re, shutil
from PIL import Image, ImageOps

PROJECTS={
 'SEERWORLDS_WEB':('SEERWORLDS','data/worlds-artwork.json','seer-worlds'),
 'SEERJOURNEYS_WEB':('SEERJOURNEY','data/journey-artwork.json','journey'),
 'SEERFRIGHTS_WEB':('SEERFRIGHTS','data/frights-artwork.json','seer-frights'),
 'SEERFAIRIES_WEB':('SEERFAIRIES','data/books.json','seer-fairies'),
 'SEERTheSeries_WEB':('SEERSTORIES','data/books.json','seer-stories'),
 'SEERWARNS_WEB':('SEERWARNS','publication-sources.json','seer-warns'),
 'SEERAFTERDARK_WEB':('SEERAFTERDARK','data/books.json','seer-after-dark'),
 'SEERLETITIN_WEB':('LETITIN','data/books.json','let-it-in')}
ASSET_KEYS={'cover','full_cover','webp','jpeg','artwork','artwork_thumb','scene','thumb','thumbnail'}
IMAGE_EXTENSIONS={'.webp','.jpg','.jpeg','.png'}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def local(root,url):
    p=urlsplit(url)
    return root/unquote(p.path.lstrip('/'))

def find_front(folder):
    candidates=sorted((folder/'kdp-export').glob('*-cover-front.jpg'))
    if not candidates:return None
    metadata=folder/'metadata.yaml'
    match=re.search(r'^slug:\s*[\"\']?([^\s\"\']+)',metadata.read_text(encoding='utf-8-sig'),re.M) if metadata.exists() else None
    if match:
        exact=folder/'kdp-export'/(match[1]+'-cover-front.jpg')
        if exact in candidates:return exact
    # A newer export wins over retained filenames from the previous slug format.
    return max(candidates,key=lambda p:p.stat().st_mtime_ns)

def refresh(root,source=None):
    root=Path(root);folder,primary,series=PROJECTS[root.name]
    source=Path(source) if source else Path('C:/SeerPress')/folder
    documents={p:load(p) for p in [*sorted((root/'data').glob('*.json')),*sorted((root/'docs').glob('*.json'))] if p.name!='cover-refresh.json'}
    if (root/'publication-sources.json').exists():documents[root/'publication-sources.json']=load(root/'publication-sources.json')
    catalog=documents[root/primary];books=catalog if isinstance(catalog,list) else catalog['books']
    by_number={b['number']:b for b in books}
    inputs={};retained=[]
    for number,book in by_number.items():
        directory=source/f'book{number:02}';front=find_front(directory);scene=directory/'images-print/background.png'
        if not front and not scene.exists():retained.append(number);continue
        if not front or not scene.is_file():raise ValueError(f'{directory}: incomplete cover/background export')
        with Image.open(front) as image:image.verify()
        with Image.open(scene) as image:image.verify()
        inputs[number]=(front,scene)

    targets={}
    def add(number,url,kind):
        if number not in inputs or not isinstance(url,str):return
        path=local(root,url)
        if path.suffix.lower() not in IMAGE_EXTENSIONS:return
        if not path.resolve().is_relative_to(root.resolve()):raise ValueError(url)
        targets[path]=(number,kind)
    def walk(value,number=None):
        if isinstance(value,list):
            for item in value:walk(item,number)
        elif isinstance(value,dict):
            number=value.get('number',number)
            for key,item in value.items():
                if key in ASSET_KEYS and number in by_number:
                    add(number,item,'cover' if key in {'cover','full_cover','webp','jpeg'} else 'scene')
                elif isinstance(item,(list,dict)):walk(item,number)
    for value in documents.values():walk(value)

    for n,book in by_number.items():
        cover=book.get('cover') or book.get('webp')
        if cover:
            base=local(root,cover)
            for suffix in ['.png','.jpg','.jpeg']:
                if base.with_suffix(suffix).exists():add(n,'/'+base.with_suffix(suffix).relative_to(root).as_posix(),'cover')
        placeholder=root/f'assets/placeholders/book-{n}.webp'
        if placeholder.exists():add(n,'/'+placeholder.relative_to(root).as_posix(),'cover')

    # Saved collection badges remain consistent with the selected local book.
    registry=root/'data/seer-collections.json'
    identity=None;selected=1
    if registry in documents:
        identity=next((x for x in documents[registry]['collections'] if x['slug']==series),None)
        if identity:
            selected=next((n for n,b in by_number.items() if b.get('title')==identity.get('cover_title')),1)
            add(selected,identity.get('cover'),'cover');add(selected,identity.get('image'),'scene')
            for alias in (root/'assets/seer-collections').glob(series+'-*.webp'):
                add(selected,'/'+alias.relative_to(root).as_posix(),'scene')
    globals={
      'seer-worlds':['assets/seer-worlds-river-hero.webp',*[p.relative_to(root).as_posix() for p in root.glob('assets/hero-*.webp')],*[p.relative_to(root).as_posix() for p in root.glob('assets/seer-worlds-cinematic-hero*.webp')]],
      'journey':['assets/hero-road.webp'],
      'seer-frights':['images/seer-frights-series-hero.webp','images/seer-frights-series-hero.jpg'],
      'seer-fairies':['assets/hero-crossroads.webp','assets/hero-crossroads.png'],
      'seer-stories':['assets/hero-river.webp']}
    for name in globals.get(series,[]):
        if (root/name).exists():add(1,'/'+name,'scene')
    if series=='seer-warns':
        for record in documents.get(root/'data/warns-artwork.json',{}).get('images',[]):
            match=re.search(r'book(\d+)',record.get('source',''))
            if match:add(int(match[1]),record['asset'],'scene')

    outputs=[];sizes={}
    for target,(number,kind) in sorted(targets.items(),key=lambda item:str(item[0])):
        original=inputs[number][kind=='scene']
        with Image.open(original) as opened:
            image=ImageOps.exif_transpose(opened).convert('RGB')
            if target.exists():
                with Image.open(target) as previous:bounds=previous.size
            else:bounds=(1280,2048) if kind=='cover' else (1600,1000)
            target.parent.mkdir(parents=True,exist_ok=True)
            if kind=='cover' and target.suffix.lower() in {'.jpg','.jpeg'}:
                shutil.copyfile(original,target);dimensions=image.size
            else:
                if kind=='cover':image.thumbnail(bounds,Image.Resampling.LANCZOS)
                else:
                    center=(.5,.69) if series=='seer-worlds' else (.5,.72) if series=='seer-fairies' else (.5,.63) if series=='seer-warns' else (.5,.5)
                    image=ImageOps.fit(image,bounds,Image.Resampling.LANCZOS,centering=center)
                dimensions=image.size
                if target.suffix.lower()=='.png':image.save(target,optimize=True)
                elif target.suffix.lower() in {'.jpg','.jpeg'}:image.save(target,quality=90,optimize=True)
                else:image.save(target,'WEBP',quality=90,method=5)
        sizes[target]=list(dimensions)
        outputs.append({'book':number,'kind':kind,'source':str(original),'source_sha256':sha(original),'asset':target.relative_to(root).as_posix(),'sha256':sha(target),'size':list(dimensions)})
    if series=='seer-frights' and 1 in inputs:
        target=root/'images/seer-frights-share.jpg'
        if target.exists():
            with Image.open(inputs[1][1]) as scene,Image.open(inputs[1][0]) as cover:
                card=ImageOps.fit(scene.convert('RGB'),(1200,630),Image.Resampling.LANCZOS)
                poster=cover.convert('RGB');poster.thumbnail((356,550),Image.Resampling.LANCZOS);card.paste(poster,(75,40));card.save(target,quality=90,optimize=True)
            outputs.append({'book':1,'kind':'social','source':str(inputs[1][0]),'source_sha256':sha(inputs[1][0]),'asset':target.relative_to(root).as_posix(),'sha256':sha(target),'size':[1200,630]})

    def metadata(value,number=None):
        if isinstance(value,list):
            for item in value:metadata(item,number)
        elif isinstance(value,dict):
            number=value.get('number',number)
            if number is None:
                match=re.search(r'book(\d+)',str(value.get('source','')))
                if match:number=int(match[1])
            if number in inputs:
                front,scene=inputs[number]
                for key in ['source_cover','source_scene','source_art','source']:
                    old=value.get(key)
                    if isinstance(old,str) and re.search(r'book\d+/',old) and 'cover-copy' not in old:
                        chosen=scene if key=='source_scene' or ('background' in old and key!='source_cover') else front
                        value[key]=chosen.relative_to(source).as_posix()
                        hashkey=key+'_sha256'
                        if hashkey in value:value[hashkey]=sha(chosen)
                cover=value.get('cover') or value.get('webp')
                if isinstance(cover,str) and local(root,cover) in sizes:
                    size=sizes[local(root,cover)]
                    for key in ['size','cover_size','web_cover_size']:
                        if key in value:value[key]=size
                    if 'width' in value and 'height' in value:value['width'],value['height']=size
                for key in ASSET_KEYS:
                    url=value.get(key)
                    if isinstance(url,str) and local(root,url) in sizes and key+'_size' in value:value[key+'_size']=sizes[local(root,url)]
            url=value.get('output') or value.get('asset')
            if isinstance(url,str) and local(root,url) in targets:
                target=local(root,url);n,kind=targets[target];original=inputs[n][kind=='scene']
                if 'source' in value:value['source']=original.relative_to(source).as_posix()
                for key in ['source_sha256']:
                    if key in value:value[key]=sha(original)
                for key in ['output_sha256','sha256']:
                    if key in value:value[key]=sha(target)
                for key in ['dimensions','size']:
                    if key in value:value[key]=sizes[target]
            for item in value.values():
                if isinstance(item,(dict,list)):metadata(item,number)
    for path,value in documents.items():
        old=path.read_text(encoding='utf-8');metadata(value)
        if isinstance(value,dict):
            for key in ['source_project','source']:
                if key in value and isinstance(value[key],str) and ('books' in value or 'assets' in value):value[key]=str(source)
        if value!=json.loads(old):save(path,value)
    if identity:
        for key,prefix in [('cover','cover_'),('image','')]:
            if identity.get(key) and local(root,identity[key]) in sizes:identity[prefix+'width'],identity[prefix+'height']=sizes[local(root,identity[key])]
        save(registry,documents[registry])

    # Refresh only file versions and image geometry. Reader copy, links and page layout stay intact.
    pattern=re.compile(r'(?P<path>/(?:assets|images)/[^\s\"\'<>?(),]+\.(?:webp|jpg|jpeg|png|css|js|svg|woff2?|ttf)|/style\.css|/site\.js|/site\.webmanifest)(?:\?v=[A-Za-z0-9_-]+)?')
    def version(match):
        asset=root/match['path'].lstrip('/')
        if not asset.is_file():return match[0]
        raw=asset.read_bytes()
        if asset.suffix in {'.css','.js','.svg','.webmanifest'}:raw=raw.replace(b'\r\n',b'\n')
        return match['path']+'?v='+hashlib.sha256(raw).hexdigest()[:12]
    for path in [*root.rglob('*.css'),*root.glob('*.webmanifest'),*root.rglob('*.html')]:
        if any(p.startswith('.') for p in path.relative_to(root).parts):continue
        old=path.read_text(encoding='utf-8');text=pattern.sub(version,old)
        if path.suffix=='.html':
            def dimensions(found):
                tag=found[0];match=re.search(r'\bsrc=["\']([^"\']+)',tag)
                if not match:return tag
                target=local(root,match[1])
                if target not in sizes:return tag
                for key,val in zip(['width','height'],sizes[target]):
                    attr=re.compile(r'\b'+key+r'=["\'][^"\']*["\']')
                    if attr.search(tag):tag=attr.sub(f'{key}="{val}"',tag)
                    else:tag=tag[:-1]+f' {key}="{val}">'
                return tag
            text=re.sub(r'<img\b[^>]*>',dimensions,text)
        if text!=old:path.write_text(text,encoding='utf-8',newline='\n')
    # Saved Frights URLs carry cache versions; keep those data URLs consistent too.
    for path in documents:
        old=path.read_text(encoding='utf-8');new=pattern.sub(lambda m:version(m) if '?v=' in m[0] else m[0],old)
        if new!=old:path.write_text(new,encoding='utf-8',newline='\n')
    report={'refreshed_at':datetime.now().astimezone().isoformat(),'source':str(source),'series':series,
            'updated_books':sorted(inputs),'retained_books_without_new_exports':retained,'assets':outputs}
    save(root/'data/cover-refresh.json',report)
    for item in outputs:assert sha(root/item['asset'])==item['sha256']
    print(f'{root.name}: refreshed {len(inputs)} books and {len(outputs)} image exports; retained {len(retained)} books without new source exports.',flush=True)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',type=Path)
    refresh(Path(__file__).resolve().parents[1],parser.parse_args().source)
