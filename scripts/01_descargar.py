# Descarga (reanudable) de todas las capturas 200 de texto/imagen listadas en la CDX.
# Uso: python -I 01_descargar.py <carpeta Recuperado Wayback>
import json, os, sys, time, re, hashlib, urllib.request, urllib.error

ROOT = sys.argv[1]
RAW = os.path.join(ROOT, 'raw')
OUT = os.path.join(RAW, 'capturas')
os.makedirs(OUT, exist_ok=True)
MANIFEST = os.path.join(RAW, 'manifest.jsonl')

rows = []
for fn in os.listdir(os.path.join(RAW, 'cdx')):
    if not fn.endswith('.json'):
        continue
    try:
        d = json.load(open(os.path.join(RAW, 'cdx', fn), encoding='utf-8'))
    except Exception:
        continue
    rows += d[1:]

seen_digest = set()
todo = []
for ts, orig, mime, status, digest, length in sorted(rows):
    if status != '200':
        continue
    if not (mime.startswith('text/') or 'xml' in mime or mime.startswith('image/')):
        continue
    if digest in seen_digest:
        continue
    seen_digest.add(digest)
    todo.append((ts, orig, mime, digest))

done = set()
if os.path.exists(MANIFEST):
    for line in open(MANIFEST, encoding='utf-8'):
        try:
            j = json.loads(line)
            if j.get('ok'):
                done.add(j['digest'])
        except Exception:
            pass

print(f'{len(todo)} capturas únicas, {len(done)} ya hechas', flush=True)

def fname(ts, orig, mime):
    u = re.sub(r'^https?://(www\.)?hachisapaleao\.crilax\.com(:80)?', '', orig)
    safe = re.sub(r'[^A-Za-z0-9._-]+', '_', u).strip('_')[:120] or 'home'
    h = hashlib.md5(orig.encode()).hexdigest()[:6]
    ext = '.img' if mime.startswith('image/') else '.html'
    return f'{ts}_{safe}_{h}{ext}'

for i, (ts, orig, mime, digest) in enumerate(todo):
    if digest in done:
        continue
    url = f'https://web.archive.org/web/{ts}id_/{orig}'
    fn = fname(ts, orig, mime)
    ok = False
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'archive-recovery/1.0 (personal blog restore)'})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            open(os.path.join(OUT, fn), 'wb').write(data)
            ok = True
            break
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 410):
                print('  sin datos', e.code, url, flush=True)
                break
            wait = 30 * (attempt + 1)
            print(f'  HTTP {e.code}, espero {wait}s', flush=True)
            time.sleep(wait)
        except Exception as e:
            wait = 20 * (attempt + 1)
            print(f'  error {e!r}, espero {wait}s', flush=True)
            time.sleep(wait)
    rec = dict(ts=ts, original=orig, mime=mime, digest=digest, file=fn if ok else None, ok=ok)
    with open(MANIFEST, 'a', encoding='utf-8') as m:
        m.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if i % 25 == 0:
        print(f'{i}/{len(todo)} {orig}', flush=True)
    time.sleep(1.3)
print('FIN', flush=True)
