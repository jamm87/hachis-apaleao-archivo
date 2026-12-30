# Busca en SoundCloud, YouTube, Mixcloud y archive.org lo que se perdió con los enlaces de descarga retirados,
# los reproductores sin sustituto y los enlaces a webs que ya no existen.
# Entrada: datos/descargas_consultas.txt, una línea por pieza: "id de entrada | consulta | consulta alternativa…"
# Salida:  datos/descargas_candidatos.json (caché reanudable: no decide nada, son candidatos para revisar a mano).
# Lo elegido se apunta en datos/descargas_aprobadas.json, que es lo que aplica 04_web.py.
# Uso: python -I 10_buscar_descargas.py <carpeta Recuperado Wayback>
import html, json, os, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

D = os.path.join(sys.argv[1], 'datos')
OUT = os.path.join(D, 'descargas_candidatos.json')
cache = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
POR_SERVICIO = 3  # peticiones simultáneas a cada web
MAX = 8


def get(url, headers=None):
    for a in range(3):
        try:
            h = {'User-Agent': UA, 'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8', **(headers or {})}
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404, 410):
                return None
            time.sleep(5 * (a + 1))
        except Exception:
            time.sleep(2 * (a + 1))
    return None


def dur(s):
    s = int(s)
    return f'{s // 60}:{s % 60:02d}'


def soundcloud(q):  # la página de búsqueda lleva los resultados en <noscript>
    h = get('https://soundcloud.com/search/sounds?q=' + urllib.parse.quote(q))
    if h is None:
        return None
    return [{'servicio': 'soundcloud', 'url': 'https://soundcloud.com' + u, 'titulo': html.unescape(t), 'canal': u.split('/')[1]}
            for u, t in re.findall(r'<li><h2><a href="(/[^"/]+/[^"]+)">(.*?)</a></h2></li>', h)][:MAX]


def mixcloud(q):
    h = get('https://api.mixcloud.com/search/?type=cloudcast&limit=8&q=' + urllib.parse.quote(q))
    if h is None:
        return None
    return [{'servicio': 'mixcloud', 'url': x['url'], 'titulo': x['name'], 'canal': x['user']['name'], 'duracion': dur(x.get('audio_length') or 0)}
            for x in json.loads(h).get('data', [])][:MAX]


def archive(q):
    h = get('https://archive.org/advancedsearch.php?output=json&rows=6&fl[]=identifier&fl[]=title&fl[]=creator&q='
            + urllib.parse.quote(f'({q}) AND mediatype:(audio OR etree OR movies)'))
    if h is None:
        return None
    try:
        return [{'servicio': 'archive', 'url': 'https://archive.org/details/' + x['identifier'], 'titulo': str(x.get('title')), 'canal': str(x.get('creator') or '')}
                for x in json.loads(h)['response']['docs']]
    except (ValueError, KeyError):
        return None


def youtube(q):
    h = get('https://www.youtube.com/results?hl=es&search_query=' + urllib.parse.quote(q), {'Cookie': 'CONSENT=YES+1; SOCS=CAI'})
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', h or '', re.S)
    if not m:
        return None
    out = []

    def walk(o):
        if isinstance(o, dict):
            if 'videoRenderer' in o:
                v = o['videoRenderer']
                out.append({'servicio': 'youtube', 'url': 'https://www.youtube.com/watch?v=' + v.get('videoId', ''),
                            'titulo': ''.join(r.get('text', '') for r in v.get('title', {}).get('runs', [])),
                            'canal': ''.join(r.get('text', '') for r in v.get('ownerText', {}).get('runs', [])),
                            'duracion': (v.get('lengthText') or {}).get('simpleText')})
                return
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(json.loads(m.group(1)))
    return out[:MAX]


BUSCADORES = {'soundcloud': soundcloud, 'youtube': youtube, 'mixcloud': mixcloud, 'archive': archive}
lock = threading.Lock()


def tarea(srv, q):
    r = BUSCADORES[srv](q)
    if r is None:
        print('  sin respuesta:', srv, q, flush=True)
        return
    with lock:
        cache.setdefault(q, {})[srv] = r


qs = []
for l in open(os.path.join(D, 'descargas_consultas.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        qs += [q.strip() for q in l.split('|')[1:]]
qs = list(dict.fromkeys(qs))
pools = {s: ThreadPoolExecutor(POR_SERVICIO) for s in BUSCADORES}
fs = [pools[s].submit(tarea, s, q) for q in qs for s in BUSCADORES if s not in cache.get(q, {})]
for f in fs:
    f.result()
json.dump(cache, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(fs)} búsquedas; {len(cache)} consultas en caché')
