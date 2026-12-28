# Resuelve imágenes de las entradas: primero copia local de Back UP, luego Wayback.
# Uso: python -I 03_imagenes.py <carpeta Recuperado Wayback> <carpeta uploads local> [--sin-red]
# Resultado: web/media/... + datos/imagenes.json (url original -> ruta local relativa a web/)
import json, os, re, sys, time, shutil, hashlib, urllib.request, urllib.error, urllib.parse, html

ROOT, UPLOADS = sys.argv[1], sys.argv[2]
OFFLINE = '--sin-red' in sys.argv
DATOS = os.path.join(ROOT, 'datos')
WEB = os.path.join(ROOT, 'web')
MEDIA = os.path.join(WEB, 'media')
RAWIMG = os.path.join(ROOT, 'raw', 'imagenes')
os.makedirs(MEDIA, exist_ok=True)
os.makedirs(RAWIMG, exist_ok=True)
MAPF = os.path.join(DATOS, 'imagenes.json')
mapping = json.load(open(MAPF, encoding='utf-8')) if os.path.exists(MAPF) else {}

posts = json.load(open(os.path.join(DATOS, 'posts.json'), encoding='utf-8'))
IMG_EXT = re.compile(r'\.(jpe?g|png|gif|bmp|webp)$', re.I)
HOST = re.compile(r'^https?://(www\.)?hachisapaleao\.crilax\.com(:80)?', re.I)

urls = {}  # url -> 'img' | 'link'
for p in posts:
    c = p['content'] or ''
    for m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', c, re.I):
        urls[html.unescape(m.group(1))] = 'img'
    for m in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\']', c, re.I):
        u = html.unescape(m.group(1))
        if IMG_EXT.search(u.split('?')[0]):
            urls.setdefault(u, 'link')

# índice de ficheros locales por nombre (para casos con ruta distinta)
local_by_rel = {}
local_by_name = {}
for dp, dn, fn in os.walk(UPLOADS):
    for f in fn:
        full = os.path.join(dp, f)
        rel = os.path.relpath(full, UPLOADS).replace('\\', '/')
        local_by_rel[rel.lower()] = full
        local_by_name.setdefault(f.lower(), []).append(full)


def wayback_get(u, dest):
    wb = f'https://web.archive.org/web/2011id_/{u}'
    for attempt in range(4):
        try:
            req = urllib.request.Request(wb, headers={'User-Agent': 'archive-recovery/1.0 (personal blog restore)'})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                ctype = r.headers.get('Content-Type', '')
            if not ctype.startswith('image/') or len(data) < 100:
                return False, f'no-imagen ({ctype})'
            open(dest, 'wb').write(data)
            return True, 'ok'
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 410, 400):
                return False, f'HTTP {e.code}'
            time.sleep(30 * (attempt + 1))
        except Exception as e:
            time.sleep(15 * (attempt + 1))
            last = repr(e)
    return False, 'error de red'


stats = {'local': 0, 'wayback': 0, 'fallo': 0, 'ya': 0}
items = sorted(urls.items())
for i, (u, kind) in enumerate(items):
    prev = mapping.get(u, {})
    if prev.get('path') or (prev.get('tried') and (OFFLINE or str(prev.get('error', '')).startswith(('HTTP', 'no-imagen')))):
        stats['ya'] += 1
        continue
    rec = {'kind': kind}
    path_part = urllib.parse.unquote(urllib.parse.urlsplit(u).path)
    is_own = bool(HOST.match(u)) or u.startswith('/wp-content/')
    m = re.search(r'/wp-content/uploads/(.+)$', path_part)
    if is_own and m:
        rel = m.group(1)
        src = local_by_rel.get(rel.lower())
        if not src:
            cands = local_by_name.get(os.path.basename(rel).lower(), [])
            src = cands[0] if len(cands) == 1 else None
        if src:
            dest_rel = 'media/uploads/' + rel
            dest = os.path.join(WEB, dest_rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if not os.path.exists(dest):
                shutil.copy2(src, dest)
            rec.update(path=dest_rel, source='backup-local')
            mapping[u] = rec
            stats['local'] += 1
            continue
    if OFFLINE or kind == 'link' and not is_own:
        # enlaces a imágenes externas: solo se intentan si son <img>; enlaces se dejan tal cual
        rec['tried'] = True
        mapping[u] = mapping.get(u, rec)
        continue
    if not u.lower().startswith('http'):
        if u.startswith('/'):
            u_full = 'http://hachisapaleao.crilax.com' + u
        else:
            mapping[u] = {'kind': kind, 'tried': True, 'error': 'url relativa'}
            continue
    else:
        u_full = u
    h = hashlib.md5(u.encode()).hexdigest()[:10]
    base = re.sub(r'[^A-Za-z0-9._-]+', '_', os.path.basename(path_part))[-60:] or 'img'
    if not IMG_EXT.search(base):
        base += '.jpg'
    sub = 'uploads-wayback' if is_own else 'externas'
    dest_rel = f'media/{sub}/{h}_{base}'
    dest = os.path.join(WEB, dest_rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    ok, why = wayback_get(u_full, dest)
    if ok:
        shutil.copy2(dest, os.path.join(RAWIMG, os.path.basename(dest)))
        rec.update(path=dest_rel, source='wayback')
        stats['wayback'] += 1
    else:
        rec.update(tried=True, error=why)
        stats['fallo'] += 1
    mapping[u] = rec
    if i % 10 == 0:
        json.dump(mapping, open(MAPF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{i}/{len(items)} {stats}', flush=True)
    time.sleep(1.5)

json.dump(mapping, open(MAPF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FIN', len(items), stats, flush=True)
