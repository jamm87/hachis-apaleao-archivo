# Comprueba con oEmbed qué vídeos/pistas de las entradas siguen existiendo -> datos/embeds.json (caché reanudable)
# Uso: python -I 06_embeds.py <carpeta Recuperado Wayback>
import json, os, sys, time, urllib.request, urllib.error, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from medios import ref_from_url, refs_in_block, OBJ_RE, IFRAME_RE, LINK_RE

ROOT = sys.argv[1]
D = os.path.join(ROOT, 'datos')
CACHE = os.path.join(D, 'embeds.json')
posts = json.load(open(os.path.join(D, 'posts.json'), encoding='utf-8'))
cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}

refs = {}  # clave -> {'service', 'origen': set}
for p in posts:
    c = p['content'] or ''
    for m in list(OBJ_RE.finditer(c)) + list(IFRAME_RE.finditer(c)):
        r = refs_in_block(m.group(0))
        if r:
            refs.setdefault(r[1], {'service': r[0], 'origen': set()})['origen'].add('embed')
    for m in LINK_RE.finditer(c):
        r = ref_from_url(m.group(1))
        if r:
            refs.setdefault(r[1], {'service': r[0], 'origen': set()})['origen'].add('enlace')

OEMBED = {
    'youtube': 'https://www.youtube.com/oembed?format=json&url=',
    'soundcloud': 'https://soundcloud.com/oembed?format=json&maxheight=166&url=',
    'mixcloud': 'https://www.mixcloud.com/oembed/?format=json&maxheight=120&url=',
    'vimeo': 'https://vimeo.com/api/oembed.json?url=',
}


def check(service, key):
    url = OEMBED[service] + urllib.parse.quote(key, safe='')
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (archive-recovery)'})
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode('utf-8', 'replace'))
            return {'estado': 'ok', 'title': j.get('title'), 'author': j.get('author_name'), 'html': j.get('html')}
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 400):
                return {'estado': 'no-existe', 'http': e.code}
            if e.code in (401, 403):
                return {'estado': 'privado-o-no-embebible', 'http': e.code}
            if e.code == 429:
                time.sleep(60 * (attempt + 1)); continue
            time.sleep(10 * (attempt + 1))
        except Exception as e:
            time.sleep(10 * (attempt + 1))
    return {'estado': 'error-red'}


todo = [(k, v) for k, v in sorted(refs.items()) if cache.get(k, {}).get('estado') in (None, 'error-red')]
print(len(refs), 'referencias,', len(todo), 'por comprobar', flush=True)
for i, (k, v) in enumerate(todo):
    res = check(v['service'], k)
    res.update(service=v['service'], origen=sorted(v['origen']))
    cache[k] = res
    if i % 20 == 0:
        json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(i, '/', len(todo), k, res['estado'], flush=True)
    time.sleep(1.0)
for k, v in refs.items():  # actualizar origen en caché
    if k in cache:
        cache[k]['origen'] = sorted(set(cache[k].get('origen', [])) | v['origen'])
json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print('FIN', Counter((v['service'], v['estado']) for v in cache.values()), flush=True)
