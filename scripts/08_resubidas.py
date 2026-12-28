# Busca posibles resubidas de los vídeos/audios perdidos (datos/medios_perdidos.json).
#  1. Título original: Wayback Machine (YouTube/Vimeo) o la propia URL (SoundCloud/Mixcloud).
#  2. Consulta de búsqueda: título original o, si no, título de la entrada / texto del enlace.
#  3. Busca en YouTube (página de resultados) y, si es audio, en Mixcloud (API pública).
# Resultado: datos/resubidas.json (caché reanudable; no decide nada: son candidatos para revisar a mano).
# Uso: python -I 08_resubidas.py <carpeta Recuperado Wayback> [--solo-consultas]
import json, os, re, sys, time, html, unicodedata, urllib.request, urllib.parse, urllib.error

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'datos')
OUT = os.path.join(D, 'resubidas.json')
perdidos = json.load(open(os.path.join(D, 'medios_perdidos.json'), encoding='utf-8'))
cache = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
SOLO_CONSULTAS = '--solo-consultas' in sys.argv
# Correcciones a mano de la consulta: clave -> consulta (o None para no buscar)
MANUAL_F = os.path.join(D, 'resubidas_consultas_manual.json')
manual = json.load(open(MANUAL_F, encoding='utf-8')) if os.path.exists(MANUAL_F) else {}

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'


def get(url, headers=None, tries=4):
    for a in range(tries):
        try:
            h = {'User-Agent': UA, 'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8'}
            h.update(headers or {})
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 400, 403):
                return None
            time.sleep(15 * (a + 1) if e.code == 429 else 5 * (a + 1))
        except Exception:
            time.sleep(5 * (a + 1))
    return None


def save():
    tmp = OUT + '.tmp'
    json.dump(cache, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)


# ---------- 1. título original ----------
def titulo_wayback(url):
    q = urllib.parse.quote(url.replace('https://www.', ''), safe='')
    cdx = get(f'http://web.archive.org/cdx/search/cdx?url={q}&output=json&filter=statuscode:200&limit=3&fl=timestamp,original')
    time.sleep(1.5)
    try:
        rows = json.loads(cdx)[1:] if cdx else []
    except ValueError:
        rows = []
    for ts, orig in rows:
        h = get(f'https://web.archive.org/web/{ts}id_/{orig}', tries=2)
        time.sleep(1.5)
        if not h:
            continue
        m = (re.search(r'<meta\s+name="title"\s+content="([^"]+)"', h) or re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', h)
             or re.search(r'<title>\s*(.*?)\s*</title>', h, re.S))
        if m:
            t = html.unescape(m.group(1)).strip()
            t = re.sub(r'\s*[-–]\s*YouTube\s*$|^YouTube\s*[-–]\s*|\s+on Vimeo\s*$', '', t).strip()
            if t and t.lower() not in ('youtube', 'vimeo', 'broadcast yourself.'):
                return t
    return None


def titulo_desde_url(it):
    k = it['clave']
    m = re.match(r'https://(?:soundcloud|www\.mixcloud)\.com/([^/]+)/(.+?)/?$', k)
    if m and not k.startswith('https://api.'):
        user, path = m.group(1), m.group(2).split('/')[-1]
        return f'{user.replace("-", " ")} {path.replace("-", " ").replace("_", " ")}'
    for u in it.get('urls_bloque', []):  # p. ej. reproductor Flash de SoundCloud con la URL de la pista
        mm = re.search(r'soundcloud\.com/([^/?&%]+)/([^/?&%]+)', urllib.parse.unquote(urllib.parse.unquote(u)))
        if mm:
            return f'{mm.group(1)} {mm.group(2).replace("-", " ")}'
    return None


# ---------- 2. consulta ----------
def limpia(t):
    t = re.sub(r'\((?:v[ií]deo|video ?clip|mp3|descarga|free download|\+.*?)\)|\+.*$|\bvia\b.*$', ' ', t or '', flags=re.I)
    t = re.sub(r'H\.A\.\s*(Classics|Extra|Mix)\s*#?\d*:?', ' ', t)
    t = re.sub(r'[“”"«»!¡?¿#|]+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip(' -–:·')


def consulta(it, titulo_orig, fuente=None):
    if titulo_orig and fuente == 'wayback':  # el título real del vídeo manda
        return limpia(titulo_orig)
    if it['clave'] in manual:
        return manual[it['clave']]
    if titulo_orig:
        return limpia(titulo_orig)
    post = it['entradas'][0]['titulo'] or ''
    artista = post.split(' – ')[0].strip() if ' – ' in post else ''
    if it['tipo'] == 'enlace' and it['contexto']:
        anchor = it['contexto'][0].split(' || ')[0].strip()
        if anchor and not re.search(r'https?://|www\.|youtube|^aqu[ií]$|^aqu[ií] |^link|^enlace|^v[ií]deo$', anchor, re.I) and len(anchor) < 90:
            if artista and artista.lower() not in anchor.lower():
                anchor = f'{artista} {anchor}'
            return limpia(anchor)
    return limpia(post)


# ---------- 3. búsquedas ----------
def buscar_youtube(q):
    h = get('https://www.youtube.com/results?hl=es&search_query=' + urllib.parse.quote(q), {'Cookie': 'CONSENT=YES+1; SOCS=CAI'})
    time.sleep(2)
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
                            'duracion': (v.get('lengthText') or {}).get('simpleText'),
                            'publicado': (v.get('publishedTimeText') or {}).get('simpleText')})
                return
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(json.loads(m.group(1)))
    return out[:6]


def buscar_mixcloud(q):
    h = get('https://api.mixcloud.com/search/?type=cloudcast&limit=5&q=' + urllib.parse.quote(q))
    time.sleep(1.5)
    try:
        data = json.loads(h)['data'] if h else []
    except (ValueError, KeyError):
        return None
    return [{'servicio': 'mixcloud', 'url': x['url'], 'titulo': x['name'], 'canal': x['user']['name'],
             'duracion': f'{x["audio_length"] // 60}:{x["audio_length"] % 60:02d}' if x.get('audio_length') else None}
            for x in data]


def norm(s):
    s = unicodedata.normalize('NFKD', (s or '').lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return set(w for w in re.findall(r'[a-z0-9]+', s) if len(w) > 1 and w not in {
        'the', 'de', 'la', 'el', 'en', 'feat', 'ft', 'video', 'official', 'oficial', 'hd', 'and', 'by', 'mix', 'remix', 'y', 'los', 'las', 'del'})


def puntua(q, cand):
    a, b = norm(q), norm(cand['titulo'] + ' ' + cand.get('canal', ''))
    return round(len(a & b) / len(a), 2) if a else 0


AUDIO = ('soundcloud', 'mixcloud', 'goear.com', 'meltingpot.podomatic.com', 'lads.myspace.com', 'mediaservices.myspace.com', 'player.', 'cdn.topspin.net')
NO_BUSCAR = ('twitter.com', 'megaupload.com')

for i, it in enumerate(perdidos):
    k = it['clave']
    r = cache.setdefault(k, {})
    r.update(servicio=it['servicio'], tipo=it['tipo'], estado=it['estado'], entradas=it['entradas'])
    if it['servicio'] in NO_BUSCAR:
        r['consulta'] = None
        continue
    if 'titulo_original' not in r:
        t = None
        if it['servicio'] in ('youtube', 'vimeo') and not SOLO_CONSULTAS:
            t = titulo_wayback(k)
            r['titulo_original_fuente'] = 'wayback' if t else None
        if not t:
            t = titulo_desde_url(it)
            if t:
                r['titulo_original_fuente'] = 'url'
        if t or not SOLO_CONSULTAS:
            r['titulo_original'] = t
    if k.startswith('https://soundcloud.com/') and 'sc_pagina' not in r and not SOLO_CONSULTAS:
        # el oEmbed de SoundCloud falla con pistas vivas: se mira también la página pública
        h = get(k, tries=2)
        r['sc_pagina'] = 'existe' if h and 'og:title' in h else 'no-existe'  # sin og:title es la portada genérica
        time.sleep(1.5)
    q = consulta(it, r.get('titulo_original'), r.get('titulo_original_fuente'))
    if r.get('consulta') != q:
        r.pop('candidatos', None)
    r['consulta'] = q
    if SOLO_CONSULTAS or not q or 'candidatos' in r:
        continue
    cands = buscar_youtube(q)
    if cands is None:
        print('  YouTube no respondió para', q, flush=True)
        continue
    if it['servicio'] in AUDIO:
        cands += buscar_mixcloud(q) or []
    for c in cands:
        c['parecido'] = puntua(q, c)
    cands.sort(key=lambda c: -c['parecido'])
    r['candidatos'] = cands
    best = cands[0] if cands else None
    print(f'{i + 1}/{len(perdidos)} {q[:60]!r} -> {best["parecido"] if best else "-"} {best["titulo"][:60] if best else ""}', flush=True)
    save()
save()
print('hecho', sum(1 for v in cache.values() if v.get('candidatos')), 'con candidatos')
