# Genera la web estática (web/) y el WXR (datos/hachisapaleao-wxr.xml) a partir de datos/posts.json
# Uso: python -I 04_web.py <carpeta Recuperado Wayback>
import json, os, re, sys, html, shutil, urllib.parse
from collections import defaultdict, OrderedDict
from datetime import datetime
from xml.sax.saxutils import escape as xesc

ROOT = sys.argv[1]
DATOS = os.path.join(ROOT, 'datos')
WEB = os.path.join(ROOT, 'web')
posts = json.load(open(os.path.join(DATOS, 'posts.json'), encoding='utf-8'))
imgmap = {}
if os.path.exists(os.path.join(DATOS, 'imagenes.json')):
    imgmap = json.load(open(os.path.join(DATOS, 'imagenes.json'), encoding='utf-8'))

for d in ('entradas', 'categorias', 'etiquetas', 'archivo', 'discos'):
    p = os.path.join(WEB, d)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)

SITE = 'http://hachisapaleao.crilax.com'
HOST = re.compile(r'^https?://(www\.)?hachisapaleao\.crilax\.com(:80)?', re.I)
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
         'octubre', 'noviembre', 'diciembre']
e = html.escape
DESTACADA = 2262  # entrada que sale en la ficha al abrir la portada


def slugify(s):
    s = urllib.parse.unquote(s or '').lower()
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s or 'x'


def fecha_larga(d):
    if not d:
        return 'sin fecha'
    y, m, dd = d.split('-')
    return f'{int(dd)} de {MESES[int(m) - 1]} de {y}'


def clean_name(n):
    return re.sub(r'^[\s·•»\u00b7\ufffd]+', '', html.unescape(n or '')).strip()


# --- índices ---
for p in posts:
    p['file'] = f'{p["id"]:05d}-{slugify(p["slug"] or p["title"])[:60]}.html'
by_link = {}
for p in posts:
    if p['link']:
        by_link[urllib.parse.unquote(p['link']).rstrip('/').lower()] = p
by_id = {p['id']: p for p in posts}

cats = {}   # slug -> {name, parent, posts}
tags = {}
for p in posts:
    p['_cats'], p['_tags'] = [], []
    for c in p['categories']:
        segs = [s for s in (c['url'] or '').split('/') if s][1:] if c['url'] else []
        if c['url'] and c['url'].startswith('/category/') and segs:
            slug = urllib.parse.unquote(segs[-1])
            parent = urllib.parse.unquote(segs[-2]) if len(segs) > 1 else ''
        else:
            continue
        ent = cats.setdefault(slug, {'name': clean_name(c['name']), 'parent': parent, 'posts': []})
        if p not in ent['posts']:
            ent['posts'].append(p)
            p['_cats'].append(slug)
    for t in p['tags']:
        if t['url'] and t['url'].startswith('/tag/'):
            slug = urllib.parse.unquote(t['url'].strip('/').split('/')[-1])
            ent = tags.setdefault(slug, {'name': clean_name(t['name']), 'posts': []})
            if p not in ent['posts']:
                ent['posts'].append(p)
                p['_tags'].append(slug)

# fusionar categorías con el mismo nombre (p.ej. /category/90/ y /category/bass-music/)
alias = {}
byname = {}
for s, v in sorted(cats.items(), key=lambda kv: -len(kv[1]['posts'])):
    k = v['name'].lower()
    if k in byname:
        canon = byname[k]
        alias[s] = canon
        for p in v['posts']:
            if p not in cats[canon]['posts']:
                cats[canon]['posts'].append(p)
            p['_cats'] = [canon if c == s else c for c in p['_cats']]
            p['_cats'] = list(dict.fromkeys(p['_cats']))
    else:
        byname[k] = s
for s in alias:
    del cats[s]
for v in cats.values():
    if v['parent'] in alias:
        v['parent'] = alias[v['parent']]

entries = [p for p in posts if p['type'] == 'post']
pages = [p for p in posts if p['type'] == 'page']
entries.sort(key=lambda p: (p['date'] or '0000', p['id']))


# --- reproductores: Flash antiguo -> iframes actuales (según datos/embeds.json) ---
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from medios import ref_from_url, refs_in_block, block_host, OBJ_RE, IFRAME_RE, LINK_RE
embeds = {}
if os.path.exists(os.path.join(DATOS, 'embeds.json')):
    embeds = json.load(open(os.path.join(DATOS, 'embeds.json'), encoding='utf-8'))
NOMBRE = {'youtube': 'YouTube', 'soundcloud': 'SoundCloud', 'mixcloud': 'Mixcloud', 'vimeo': 'Vimeo'}
media_stats = {'convertidos': 0, 'no_disponibles': 0, 'flash_otros': 0, 'añadidos_por_enlace': 0, 'resubidas': 0, 'descargas': 0}
# Resubidas aprobadas a mano (ver 08_resubidas.py y web/revision-resubidas.html): clave -> candidato elegido
aprobadas = {}
if os.path.exists(os.path.join(DATOS, 'resubidas_aprobadas.json')):
    aprobadas = json.load(open(os.path.join(DATOS, 'resubidas_aprobadas.json'), encoding='utf-8'))


# Lo que enlazaban las descargas retiradas, localizado en otra parte (ver 10_buscar_descargas.py): id de entrada -> lista
descargas = {}
if os.path.exists(os.path.join(DATOS, 'descargas_aprobadas.json')):
    descargas = json.load(open(os.path.join(DATOS, 'descargas_aprobadas.json'), encoding='utf-8'))


def reproductor_copia(c):
    """iframe para una copia de YouTube, Mixcloud, SoundCloud, archive.org o RTVE; None si es de otro sitio."""
    url = c['url']
    m = re.search(r'[?&]v=([A-Za-z0-9_-]{11})', url)
    if m:
        pl = (f'<div class="embed video"><iframe src="https://www.youtube-nocookie.com/embed/{m.group(1)}" title="{e(c.get("titulo") or "")}" '
              f'loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>')
    elif 'mixcloud.com' in url:
        feed = urllib.parse.quote(urllib.parse.urlparse(url).path, safe='')
        pl = (f'<div class="embed audio"><iframe src="https://www.mixcloud.com/widget/iframe/?hide_cover=1&amp;feed={feed}" '
              f'height="120" title="{e(c.get("titulo") or "")}" loading="lazy" allow="autoplay"></iframe></div>')
    elif '//soundcloud.com/' in url:
        pl = (f'<div class="embed audio"><iframe src="https://w.soundcloud.com/player/?url={urllib.parse.quote(url, safe="")}" '
              f'height="{300 if "/sets/" in url else 166}" title="{e(c.get("titulo") or "")}" loading="lazy" allow="autoplay"></iframe></div>')
    elif '//archive.org/details/' in url:
        pl = (f'<div class="embed audio"><iframe src="https://archive.org/embed/{e(url.split("/details/")[1])}" '
              f'height="30" title="{e(c.get("titulo") or "")}" loading="lazy" allowfullscreen></iframe></div>')
    elif re.search(r'//www\.rtve\.es/play/audios/.*/(\d+)/$', url):
        pl = (f'<div class="embed audio"><iframe src="https://secure-embed.rtve.es/drmn/embed/audio/{url.split("/")[-2]}/" '
              f'height="250" title="{e(c.get("titulo") or "")}" loading="lazy" allow="autoplay; fullscreen" allowfullscreen></iframe></div>')
    else:
        return None
    return pl


def resubida(c, orig=None):
    url = c['url']
    pl = reproductor_copia(c)
    if pl is None:
        return None
    media_stats['resubidas'] += 1
    quien = f' por {e(c["canal"])}' if c.get('canal') else ''
    return (f'<figure class="resubida">{pl}<figcaption>El original ya no existe. Esta es una copia subida{quien}: '
            f'<a href="{e(url)}">{e(c.get("titulo") or url)}</a> (añadida al recuperar el archivo).'
            + (f' <a href="{e(orig)}">Dirección original en SoundCloud</a>.' if orig else '') + '</figcaption></figure>')


HUECO = '<span class="descarga-retirada">[aquí había un enlace de descarga]</span>'
FIN_LINEA = re.compile(r'<br\b|</?(?:p|div|li|ul|ol|h[1-6]|blockquote|table|tr|td)\b', re.I)


def poner_descargas(pid, contenido, ya):
    """Lo localizado para una entrada. Con «hueco» (nº de enlace retirado, desde 0) va bajo su línea; el resto, al final."""
    en_linea, figs, vistos = [], [], set(ya)
    huecos = [m.end() for m in re.finditer(re.escape(HUECO), contenido)]
    varios = sum('hueco' in c for c in descargas.get(str(pid), [])) > 8  # listas largas: plegados
    for c in descargas.get(str(pid), []):
        pl = '' if c.get('solo_enlace') else reproductor_copia(c)
        if c['url'] in vistos or (pl and re.search(r'src="([^"]+)"', pl).group(1) in contenido):
            continue
        vistos.add(c['url'])
        datos = [f'<a href="{e(c["url"])}">{e(c["titulo"])}</a>']
        if c.get('canal'):
            datos.append(f'subido por {e(c["canal"])}')
        if c.get('duracion'):
            datos.append(e(c['duracion']))
        if c.get('solo_enlace'):
            datos.append('solo se puede abrir en su página')
        pie = ' · '.join(datos) + (f'<br>Ojo: {e(c["nota"])}.' if c.get('nota') else '')
        media_stats['descargas'] += 1
        if 'hueco' not in c:
            figs.append(f'<figure class="resubida">{pl}<figcaption>{pie}</figcaption></figure>')
            continue
        # <span> y no <figure>: la línea suele estar dentro de un <p>
        pl = pl.replace('<div', '<span').replace('</div>', '</span>')
        if varios:
            bloque = (f'<details class="en-hueco"><summary>Escuchar: {e(c["titulo"])}</summary>{pl}'
                      f'<span class="pie">Añadido: {pie}</span></details>')
        else:
            bloque = f'<span class="en-hueco">{pl}<span class="pie">Añadido al recuperar el archivo: {pie}</span></span>'
        fin = FIN_LINEA.search(contenido, huecos[c['hueco']])
        en_linea.append((fin.start() if fin else len(contenido), c['hueco'], bloque))
    for pos, _, bloque in reversed(sorted(en_linea, key=lambda x: x[:2])):
        contenido = contenido[:pos] + bloque + contenido[pos:]
    if figs:
        contenido += ('<section class="reproductores"><h3>Para escuchar hoy</h3>'
                      '<p class="nota">Localizado y añadido al recuperar el archivo; no estaba en la entrada original. '
                      'Son copias que siguen en línea, no los ficheros que se enlazaban entonces.</p>' + ''.join(figs) + '</section>')
    return contenido


def _src_from_oembed(h):
    m = re.search(r'src=["\']([^"\']+)["\']', h or '')
    return html.unescape(m.group(1)) if m else None


def player(service, key, info):
    st = (info or {}).get('estado', 'sin-comprobar')
    title = (info or {}).get('title') or ''
    if st == 'no-existe' and service != 'soundcloud':  # el oEmbed de SoundCloud da 404 también con pistas vivas
        return None
    if st == 'privado-o-no-embebible':
        return (f'<div class="embed-aviso">{NOMBRE[service]}: no se puede incrustar · '
                f'<a href="{e(key)}">abrir en {NOMBRE[service]}</a></div>')
    tattr = e(title or NOMBRE[service])
    if service == 'youtube':
        vid = key.split('v=')[1]
        return (f'<div class="embed video"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" title="{tattr}" '
                f'loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>')
    if service == 'vimeo':
        vid = key.rstrip('/').split('/')[-1]
        return (f'<div class="embed video"><iframe src="https://player.vimeo.com/video/{vid}" title="{tattr}" '
                f'loading="lazy" allow="fullscreen; picture-in-picture" allowfullscreen></iframe></div>')
    src = _src_from_oembed((info or {}).get('html'))
    if service == 'soundcloud':
        src = src or 'https://w.soundcloud.com/player/?url=' + urllib.parse.quote(key, safe='')
        alto = 300 if ('/sets/' in key or '/playlists/' in key) else 166
        return f'<div class="embed audio"><iframe src="{e(src)}" height="{alto}" title="{tattr}" loading="lazy" allow="autoplay"></iframe></div>'
    if service == 'mixcloud':
        src = src or ('https://www.mixcloud.com/widget/iframe/?hide_cover=1&feed=' +
                      urllib.parse.quote(key.replace('https://www.mixcloud.com', ''), safe=''))
        return f'<div class="embed audio"><iframe src="{e(src)}" height="120" title="{tattr}" loading="lazy" allow="autoplay"></iframe></div>'
    return None


def perdido(service, key):
    return (f'<div class="embed-aviso">Este {"vídeo" if service in ("youtube", "vimeo") else "audio"} de '
            f'{NOMBRE[service]} ya no está disponible · <a href="{e(key)}">dirección original</a></div>')


def transform_media(content, pid=None):
    usados = set()
    ya = set()  # URLs de resubidas ya puestas en esta entrada (no repetir la misma copia)
    original = content or ''

    def poner(c, orig=None):
        if c['url'] in ya:
            return ''
        rs = resubida(c, orig)
        if rs:
            ya.add(c['url'])
        return rs

    def repl_obj(m):
        blk = m.group(0)
        r = refs_in_block(blk)
        if r:
            usados.add(r[1])
            if r[1] in aprobadas and (embeds.get(r[1]) or {}).get('estado') != 'ok':
                rs = poner(aprobadas[r[1]], r[1] if r[0] == 'soundcloud' else None)
                if rs is not None and (rs or aprobadas[r[1]]['url'] in ya):
                    return rs
            pl = player(r[0], r[1], embeds.get(r[1]))
            if pl:
                media_stats['convertidos'] += 1
                return pl
            media_stats['no_disponibles'] += 1
            return perdido(r[0], r[1])
        if blk.lower().startswith('<iframe'):
            return blk  # iframes de otros servicios: se dejan tal cual
        if f'flash:{pid}:{m.start()}' in aprobadas:
            rs = poner(aprobadas[f'flash:{pid}:{m.start()}'])
            if rs is not None and (rs or aprobadas[f'flash:{pid}:{m.start()}']['url'] in ya):
                return rs
        media_stats['flash_otros'] += 1
        host = block_host(blk) or 'otro servicio'
        return f'<div class="embed-aviso">Aquí había un reproductor Flash de {e(host)}, que ya no funciona.</div>'

    content = re.compile(OBJ_RE.pattern + '|' + IFRAME_RE.pattern, re.I | re.S).sub(repl_obj, content or '')
    extra, extra_rs = [], []
    for m in LINK_RE.finditer(original):
        r = ref_from_url(m.group(1))
        if not r or r[1] in usados:
            continue
        usados.add(r[1])
        info = embeds.get(r[1])
        if (not info or info.get('estado') != 'ok') and r[1] in aprobadas:
            rs = poner(aprobadas[r[1]])
            if rs:
                extra_rs.append(rs)
            continue
        if not info or info.get('estado') != 'ok':
            continue
        pl = player(r[0], r[1], info)
        if pl and len(extra) < 10:
            cap = e(info.get('title') or '')
            extra.append(f'<figure class="desde-enlace">{pl}' + (f'<figcaption>{cap}</figcaption>' if cap else '') + '</figure>')
            media_stats['añadidos_por_enlace'] += 1
    extra += extra_rs
    if extra:
        content += ('<section class="reproductores"><h3>Reproductores de los enlaces de esta entrada</h3>'
                    '<p class="nota">Añadidos al recuperar el archivo; no estaban en la entrada original.</p>'
                    + ''.join(extra) + '</section>')
    return poner_descargas(pid, content, ya)


def rewrite(content, depth='..'):
    def repl_attr(m):
        attr, q, url = m.group(1), m.group(2), m.group(3)
        raw = html.unescape(url)
        if raw in imgmap and imgmap[raw].get('path'):
            return f'{attr}={q}{depth}/{imgmap[raw]["path"]}{q}'
        u = HOST.sub('', raw) if HOST.match(raw) else (raw if raw.startswith('/') and not raw.startswith('//') else None)
        if u is not None:
            path = urllib.parse.unquote(u.split('#')[0].split('?utm_')[0]).rstrip('/').lower()
            mp = re.search(r'[?&]p=(\d+)', u)
            if path in by_link:
                return f'{attr}={q}{depth}/entradas/{by_link[path]["file"]}{q}'
            if mp and int(mp.group(1)) in by_id:
                return f'{attr}={q}{depth}/entradas/{by_id[int(mp.group(1))]["file"]}{q}'
            mc = re.match(r'/category/(?:.+/)?([^/]+)$', path)
            if mc and alias.get(mc.group(1), mc.group(1)) in cats:
                return f'{attr}={q}{depth}/categorias/{slugify(alias.get(mc.group(1), mc.group(1)))}.html{q}'
            mt = re.match(r'/tag/([^/]+)$', path)
            if mt and mt.group(1) in tags:
                return f'{attr}={q}{depth}/etiquetas/{slugify(mt.group(1))}.html{q}'
            # resto: a la Wayback Machine
            return f'{attr}={q}https://web.archive.org/web/2011/{SITE}{e(u)}{q}'
        return m.group(0)
    return re.sub(r'\b(src|href)=(["\'])(.*?)\2', repl_attr, content or '', flags=re.I | re.S)


# --- imágenes que no se conservan: equivalente elegido a mano (datos/imagenes_equivalentes.json) o hueco a la vista ---
equivalentes = {}
if os.path.exists(os.path.join(DATOS, 'imagenes_equivalentes.json')):
    equivalentes = json.load(open(os.path.join(DATOS, 'imagenes_equivalentes.json'), encoding='utf-8'))
IMG_ENLAZADA = re.compile(r'(<a\b[^>]*>\s*)?(<img\b[^>]*?\bsrc=(["\'])(.*?)\3[^>]*>)(\s*</a>)?', re.I | re.S)
img_stats = {'equivalentes': 0, 'sin_conservar': 0}


def sustituir_perdidas(contenido, pid):
    def repl(m):
        url = html.unescape(m.group(4))
        if (imgmap.get(url) or {}).get('path'):
            return m.group(0)
        solo = bool(m.group(1)) == bool(m.group(5))  # si no, el enlace abarca algo más que la imagen y no se toca
        antes, despues = ('', '') if solo else (m.group(1) or '', m.group(5) or '')
        if '/smilies/' in url:
            alt = re.search(r'\balt=["\']([^"\']*)', m.group(2))
            return antes + (alt.group(1) if alt else '') + despues
        if url.endswith('/spacer.gif'):
            return antes + despues
        q = equivalentes.get(f'{pid}|{url}')
        if not q:
            img_stats['sin_conservar'] += 1
            return f'{antes}<span class="img-perdida">[aquí había una imagen que no se conserva]</span>{despues}'
        img_stats['equivalentes'] += 1
        enl = (lambda u, t: f'<a href="{e(u)}">{e(t)}</a>') if solo else (lambda u, t: e(t))
        cred = [('Autoría: ' + e(q['autor'])) if q.get('autor') else '',
                (enl(q['licencia_url'], q['licencia']) if q.get('licencia_url') else e(q.get('licencia') or '')),
                'Fuente: ' + (enl(q['url'], q['fuente']) if q.get('url') else e(q['fuente']))]
        return (f'{antes}<span class="img-equivalente"><img src="../{e(q["path"])}" alt="{e(q["pie"])}" loading="lazy">'
                f'<span class="pie">No es la imagen original, que no se conserva. En su lugar: {e(q["pie"])}. '
                f'{" · ".join(c for c in cred if c)}.</span></span>{despues}')
    return IMG_ENLAZADA.sub(repl, contenido or '')


# --- plantilla: estilo, script, tipografías y tramas (scripts/plantilla/ -> web/) ---
PLANTILLA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plantilla')
shutil.copytree(PLANTILLA, WEB, dirs_exist_ok=True)
open(os.path.join(WEB, 'entradas.js'), 'w', encoding='utf-8').write(
    '// Lista de entradas para el botón «Entrada al azar»\nvar ENTRADAS = '
    + json.dumps([p['file'] for p in entries], separators=(',', ':')) + ';\n')


def layout(title, body, depth='..', actual=''):
    nav = ''.join(f'<a href="{depth}/{h}"{" aria-current=" + chr(34) + "page" + chr(34) if h == actual else ""}>{t}</a>' for t, h in (
        ('Entradas', 'index.html'), ('Categorías', 'categorias/index.html'), ('Etiquetas', 'etiquetas/index.html'),
        ('H.A. Recs.', f'entradas/{by_id[1721]["file"]}'), ('Somos…', f'entradas/{by_id[2]["file"]}')))
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><link rel="stylesheet" href="{depth}/estilo.css"><script>document.documentElement.className='js'</script></head>
<body><div class="campo" aria-hidden="true"><canvas></canvas></div>
<header class="site"><div class="in"><a class="logo" href="{depth}/index.html"><img src="{depth}/ui/logo.png" width="190" height="125" alt="Hachís Apaleao"></a>
<div class="menu"><nav>{nav}</nav><button type="button" class="boton sombra" data-azar hidden><span>Entrada al azar</span></button></div></div></header>
<main>{body}</main>
<footer class="site"><div class="in"><p>Archivo recuperado de la Wayback Machine · 2006–2012. Copia reconstruida a partir de capturas de web.archive.org de hachisapaleao.crilax.com.
Los enlaces externos y vídeos embebidos necesitan conexión y muchos ya no existen. <a href="{depth}/paginas.html">Páginas del blog</a></p></div></footer>
<script src="{depth}/entradas.js"></script><script src="{depth}/blog.js"></script></body></html>"""


def badge(p):
    if p['content_status'] == 'extracto':
        return '<span class="badge">extracto</span>'
    if p['content_status'] == 'sin texto':
        return '<span class="badge">sin texto</span>'
    return ''


def fecha_corta(d, anyo=True):
    if not d:
        return '—'
    return f'{int(d[8:10])} {MESES[int(d[5:7]) - 1][:3]}' + (f' {d[:4]}' if anyo else '')


IMG_RE = re.compile(r'<img\b[^>]*?\bsrc=(["\'])(.*?)\1[^>]*>', re.I | re.S)


def imagen_local(tag_src):
    return (imgmap.get(html.unescape(tag_src)) or {}).get('path')


def imagen(p):
    """Primera imagen conservada de la entrada (se salta iconos y botones)."""
    for m in IMG_RE.finditer(p['content'] or ''):
        lado = re.search(r'\bwidth=["\']?(\d+)', m.group(0))
        if imagen_local(m.group(2)) and not (lado and int(lado.group(1)) < 100):
            return imagen_local(m.group(2))
    return None


# Imagen que abre la entrada, sola o con su pie de foto: pasa a la columna izquierda. Si antes hay texto, se queda en su sitio.
CARTEL_RE = re.compile(r'^((?:\s|&nbsp;|<br\s*/?>|<(?:p|div|span|strong)\b[^>]*>)*?)'
                       r'(<div\b[^>]*class="[^"]*wp-caption[^>]*>(?:(?!</?div).)*</div>|(?:<a\b[^>]*>\s*)?<img\b[^>]*>(?:\s*</a>)?)', re.I | re.S)


def separar_cartel(contenido):
    m = CARTEL_RE.match(contenido or '')
    img = IMG_RE.search(m.group(2)) if m else None
    if not img or not imagen_local(img.group(2)):
        return '', contenido
    if m.group(2).lower().startswith('<a') and not m.group(2).lower().endswith('</a>'):
        return '', contenido  # el enlace abarca algo más que la imagen: no se parte
    lado = re.search(r'\bwidth=["\']?(\d+)', img.group(0))
    if lado and int(lado.group(1)) < 180:
        return '', contenido
    return m.group(2), contenido[:m.start(2)] + contenido[m.end(2):]


def tabla(ps, depth='..', attrs=''):
    out = [f'<table class="lista con-anyo"{attrs}><thead><tr><th scope="col" class="cf">Fecha</th><th scope="col">Título</th>'
           '<th scope="col" class="ca">Autor</th><th scope="col" class="cc">Categorías</th></tr></thead><tbody>']
    for p in sorted(ps, key=lambda p: (p['date'] or '0000', p['id']), reverse=True):
        extra = ''
        if attrs:
            img = imagen(p)
            extra = f' data-f="{p["date"] or ""}"' + (f' data-img="{depth}/{e(img)}"' if img else '') + (' data-destacada="1"' if p['id'] == DESTACADA else '')
        out.append(f'<tr{extra}><td class="cf">{fecha_corta(p["date"])}</td>'
                   f'<th scope="row"><a href="{depth}/entradas/{p["file"]}">{e(p["title"] or "(sin título)")}{badge(p)}</a></th>'
                   f'<td class="ca">{e(p["author"] or "—")}</td>'
                   f'<td class="cc">{e(", ".join(n for n in (cats[s]["name"] for s in p["_cats"]) if n.lower() != "sin categoria") or "—")}</td></tr>')
    out.append('</tbody></table>')
    return '\n'.join(out)


def n_entradas(n):
    return f'{n} entrada' + ('' if n == 1 else 's')


# --- página «H.A. Recs.»: referencias de 2011 + catálogo de Bandcamp (datos/bandcamp.json, ver 06b_bandcamp.py) ---
RECS = 1721
bandcamp = None
if os.path.exists(os.path.join(DATOS, 'bandcamp.json')):
    bandcamp = json.load(open(os.path.join(DATOS, 'bandcamp.json'), encoding='utf-8'))
# Las tres referencias de la página original. Los dos SWEATcast van a su entrada del blog, que tiene el reproductor.
RECS_2011 = (('HATP-001 – TP Familia – Demo 2011', 1706, 'media/uploads/2011/04/TP-Familia-front1.jpg'),
             ('SWEATcast #1 – Bomba Lapa', 1726, None),  # la portada estaba en Mixcloud y no se conserva
             ('SWEATcast #2 – JMontero', 1745, 'media/uploads/2011/04/SweatCast2.jpg'))


def disco(href, titulo, datos, img, tesela=''):
    port = (f'<img src="../{e(img)}" width="350" height="350" alt="" loading="lazy">' if img
            else f'<span class="tesela" aria-hidden="true"><span>{e(tesela)}</span></span>')
    return f'<li><a href="{e(href)}">{port}<strong>{e(titulo)}</strong>' + ''.join(f'<span>{e(d)}</span>' for d in datos) + '</a></li>'


def texto_bc(t):
    """Texto plano de Bandcamp -> párrafos con las direcciones enlazadas."""
    def linea(l):
        return ''.join(f'<a href="{e(x if x.startswith("http") else "http://" + x)}">{e(x)}</a>' if i % 2 else e(x)
                       for i, x in enumerate(re.split(r'((?:https?://|www\.)[^\s<>"]+)', l.strip())))
    return ''.join('<p>' + '<br>'.join(linea(l) for l in b.split('\n') if l.strip()) + '</p>'
                   for b in re.split(r'\n\s*\n', t) if b.strip())


def fichero_bc(r):
    return r['url'].rstrip('/').split('/')[-1] + '.html'


def pagina_disco(r, anterior, siguiente):
    """Una referencia de Bandcamp maquetada como una entrada: portada a un lado, reproductor e información al otro."""
    album = r['tipo'] == 'album'
    n = len(r['temas'])
    src = (f'https://bandcamp.com/EmbeddedPlayer/{r["tipo"]}={r["id"]}/size=large/bgcol=333333/linkcol=ff7f5c/'
           f'artwork=none/tracklist={"true" if album else "false"}/transparent=true/')
    alto = 142 + 33 * n if album else 120
    nav = lambda x, t: f'<a href="{fichero_bc(x)}">{t.format(e(x["titulo"]))}</a>' if x else ''
    return (f'<article class="post"><h1 class="titulo">{e(r["titulo"])}</h1><div class="dos">'
            f'<div class="cartel"><div class="sombra"><img src="../{e(r["portada"])}" width="350" height="350" alt="Portada de {e(r["titulo"])}"></div></div>'
            f'<div class="cuerpo"><div class="meta">{e(r["artista"])} · {fecha_larga(r["fecha"])} · {n} tema{"" if n == 1 else "s"}'
            + (f'<br>Etiquetas: {e(", ".join(r["etiquetas"]))}' if r['etiquetas'] else '') + '</div>'
            f'<div class="contenido disco"><iframe src="{e(src)}" height="{alto}" title="{e(r["titulo"])} — {e(r["artista"])}"></iframe>'
            + texto_bc(r['notas'])
            + (f'<h2>Créditos</h2>{texto_bc(r["creditos"])}' if r['creditos'] else '')
            + f'<a class="boton sombra" href="{e(r["url"])}"><span>Ver en Bandcamp</span></a></div></div></div>'
            f'<div class="fuente">Añadido al recuperar el archivo, con la información de <a href="{e(r["url"])}">{e(r["url"])}</a>.</div></article>'
            f'<div class="navpost"><span>{nav(anterior, "← {}")}</span><span>{nav(siguiente, "{} →")}</span></div>')


def pagina_recs():
    refs = bandcamp['referencias']
    bc = ''.join(disco(f'../discos/{fichero_bc(r)}', r['titulo'], (r['artista'], f'{fecha_corta(r["fecha"])} · {len(r["temas"])} tema' + ('' if len(r['temas']) == 1 else 's')),
                       r['portada']) for r in refs)
    blog = ''.join(disco(by_id[i]['file'], t, (fecha_corta(by_id[i]['date']),), img, '#1') for t, i, img in RECS_2011)
    return ('<div class="recs"><div class="recs-cab"><img src="../media/uploads/2011/04/Hash-TagPNG600.png" width="600" height="355" alt="Hachís Apaleao Recs.">'
            f'<a class="boton sombra" href="{e(bandcamp["url"])}"><span>Escuchar en Bandcamp</span></a></div>'
            f'<h2>En Bandcamp</h2><p class="nota">{len(refs)} referencias, de {refs[-1]["fecha"][:4]} a {refs[0]["fecha"][:4]}. '
            'Añadidas al recuperar el archivo; no estaban en la página original.</p>'
            f'<ul class="discos">{bc}</ul><h2>En el blog, 2011</h2><p class="nota">Las referencias de la página original, con fecha del '
            f'{fecha_larga(by_id[RECS]["date"])}. Los SWEATcast enlazan a su entrada del archivo, donde se pueden escuchar.</p>'
            f'<ul class="discos">{blog}</ul></div>')


# --- página «somos…»: lista de miembros actualizada; el contacto y lo que sigue salen del original ---
ABOUT = 2


def enlace(url, texto):
    return f'<a href="{e(url)}" target="_blank">{e(texto)}</a>'


MIEMBROS = (
    '<p>Hachís Apaleao está formado por:</p><ul>'
    '<li>E150 aka Malaria - Admin y redacción<br>'
    f'Twitter: @{enlace("http://twitter.com/BombaLapa", "BombaLapa")}<br>Myspace: /{enlace("http://myspace.com/mdema", "Mdema")}</li>'
    '<li>Raytrax - Desarrollo web (Aunque el front que él construyó, murió al cerrar el blog, era el Crisona de Wordpress '
    f'tuneado por Raytrax), todo hosteado en su servidor {enlace("http://www.crilax.com/", "Crilax")}<br>'
    f'Twitter: @{enlace("http://twitter.com/raytrax", "raytrax")}</li>'
    '<li>Colaboradores especiales:<ul>'
    '<li>Rapatita aka Savannah</li>'
    f'<li>Eseneka<br>Twitter: {enlace("http://twitter.com/eseneka", "@Eseneka")}<br>'
    f'Facebook: {enlace("http://www.facebook.com/#!/profile.php?id=1556514120", "Jose")}</li>'
    '<li>Yapo</li></ul></li></ul>')


# --- páginas de entrada ---
for i, p in enumerate(entries + pages):
    cat_links = ', '.join(f'<a href="../categorias/{slugify(s)}.html">{e(cats[s]["name"])}</a>' for s in p['_cats'])
    tag_links = ', '.join(f'<a href="../etiquetas/{slugify(s)}.html">{e(tags[s]["name"])}</a>' for s in p['_tags'])
    meta = [fecha_larga(p['date'])]
    if p['author']:
        meta.append('por ' + e(p['author']))
    if cat_links:
        meta.append('en ' + cat_links)
    cartel = separar_cartel(p['content'])[0] if p['type'] == 'post' else ''
    # Los índices de los Flash perdidos dependen de la posición en el HTML original: se transforma entero y luego se separa
    contenido = transform_media(p['content'], p['id'])
    if cartel:
        contenido = contenido.replace(cartel, '', 1)
    contenido = sustituir_perdidas(contenido, p['id'])
    if p['id'] == ABOUT:
        contenido = MIEMBROS + contenido[contenido.index('<p>Contacto:</p>'):]
    body = [f'<article class="post"><h1 class="titulo">{e(clean_name(p["title"]) or "(sin título)")}</h1>']
    if p['type'] == 'post':
        if cartel:
            cartel = re.sub(r'(<div\b[^>]*?) style="[^"]*"', r'\1', cartel, count=1)
            cartel = re.sub(r'((?:<a\b[^>]*>\s*)?<img\b[^>]*>(?:\s*</a>)?)', r'<div class="sombra">\1</div>', cartel, count=1, flags=re.I | re.S)
            body.append(f'<div class="dos"><div class="cartel">{rewrite(cartel)}</div><div class="cuerpo">')
        else:
            body.append(f'<div class="dos sin-cartel"><div class="cartel" aria-hidden="true"><div class="tesela"><span>{fecha_corta(p["date"])}</span></div></div><div class="cuerpo">')
    else:
        body.append('<div class="una"><div class="cuerpo">')
    body += [f'<div class="meta">{" · ".join(meta)}'
            + (f'<br>Etiquetas: {tag_links}' if tag_links else '') + '</div>']
    if p['content_status'] == 'extracto':
        body.append('<div class="aviso">Solo se ha conservado un extracto de esta entrada (no hay captura de la página completa).</div>')
    if p['content_status'] == 'sin texto':
        body.append('<div class="aviso">No se ha conservado el texto de esta entrada.</div>')
    if p['id'] == RECS and bandcamp:
        body[1:] = [pagina_recs()]  # sustituye todo lo que va tras el título
    else:
        body.append(f'<div class="contenido">{rewrite(contenido)}</div></div></div>')
    if p['comments']:
        body.append(f'<section class="comentarios"><h2>{len(p["comments"])} comentario{"" if len(p["comments"]) == 1 else "s"}</h2>')
        for c in p['comments']:
            body.append(f'<div class="comentario"><div class="q"><strong>{e(c["author"] or "Anónimo")}</strong>'
                        f'{" · " + e(c["date_text"]) if c["date_text"] else ""}</div>{rewrite(sustituir_perdidas(c["html"], p["id"]))}</div>')
        body.append('</section>')
    src = p['content_source']
    orig = SITE + (p['link'] or '/')
    body.append(f'<div class="fuente">URL original: {e(orig)} · Texto tomado de la captura '
                f'<a href="https://web.archive.org/web/{src["ts"]}/{e(orig)}">{src["ts"]}</a>'
                f' ({"feed RSS" if src["kind"] == "feed" else ("página de la entrada" if src["single"] else "página de listado/archivo")}).'
                f' ID WordPress: {p["id"]}.'
                + (' La lista de miembros se ha actualizado al recuperar el archivo.' if p['id'] == ABOUT else '')
                + '</div></article>')
    if p['type'] == 'post':
        idx = entries.index(p)
        prev_p = entries[idx - 1] if idx > 0 else None
        next_p = entries[idx + 1] if idx + 1 < len(entries) else None
        body.append('<div class="navpost"><span>' + (f'<a href="{prev_p["file"]}">← {e(prev_p["title"] or "(sin título)")}</a>' if prev_p else '')
                    + '</span><span>' + (f'<a href="{next_p["file"]}">{e(next_p["title"] or "(sin título)")} →</a>' if next_p else '') + '</span></div>')
    open(os.path.join(WEB, 'entradas', p['file']), 'w', encoding='utf-8').write(
        layout(f'{p["title"] or "(sin título)"} — Hachís Apaleao', '\n'.join(body), actual='entradas/' + p['file']))

# --- una página por referencia de Bandcamp (van de la más nueva a la más antigua) ---
refs = bandcamp['referencias'] if bandcamp else []
for i, r in enumerate(refs):
    cuerpo = pagina_disco(r, refs[i + 1] if i + 1 < len(refs) else None, refs[i - 1] if i else None)
    open(os.path.join(WEB, 'discos', fichero_bc(r)), 'w', encoding='utf-8').write(
        layout(f'{r["titulo"]} — {r["artista"]} — Hachís Apaleao', cuerpo, actual=f'entradas/{by_id[RECS]["file"]}'))

# --- portada ---
por_mes = defaultdict(int)
for p in entries:
    por_mes[(p['date'] or '')[:7]] += 1
primero, ultimo = min(k for k in por_mes if k), max(por_mes)
alto = max(por_mes.values()) * 10
graf = []
for y in range(int(primero[:4]), int(ultimo[:4]) + 1):
    desde = int(primero[5:]) if y == int(primero[:4]) else 1
    barras = ''
    for m in range(desde, 13):
        k, n = f'{y}-{m:02d}', por_mes[f'{y}-{m:02d}']
        et = f'{MESES[m - 1]} de {y}: {n_entradas(n)}'
        barras += (f'<button type="button" data-filtro="{k}" aria-label="{et}" title="{et}" style="height:{n * 10}px"'
                   + ('' if n else ' disabled') + '></button>')
    graf.append(f'<div class="anyo" style="flex:{13 - desde} 1 0"><div class="meses" style="height:{alto}px">{barras}</div>'
                f'<button type="button" data-filtro="{y}">{y}</button></div>')
portada = (f'<div class="grafica"><div class="anyos">{"".join(graf)}</div></div>'
           '<div class="explorar"><div class="izq"><div class="barra-lista">'
           f'<h1 id="cabecera" aria-live="polite">{n_entradas(len(entries))}</h1>'
           f'<input id="buscar" type="search" aria-label="Buscar en las {len(entries)} entradas" placeholder="Buscar en las {len(entries)} entradas" autocomplete="off" hidden></div>'
           '<div class="ventana">' + tabla(entries, '.', f' id="entradas" data-inicio="{ultimo[:4]}"')
           + '<p class="vacio" id="vacio" hidden>Ninguna entrada con ese texto.</p></div></div>'
           '<aside class="ficha" id="ficha" hidden><div class="medio"></div><h2></h2><p></p>'
           '<a class="boton sombra" href="#"><span>Abrir entrada</span></a></aside></div>')
open(os.path.join(WEB, 'index.html'), 'w', encoding='utf-8').write(
    layout('Hachís Apaleao — archivo', portada, '.', 'index.html'))

pag_html = '<h1 class="titulo">Páginas</h1><ul class="paginas">' + ''.join(
    f'<li><a href="entradas/{pg["file"]}">{e(clean_name(pg["title"]) or pg["slug"] or "")}</a></li>' for pg in pages) + '</ul>'
open(os.path.join(WEB, 'paginas.html'), 'w', encoding='utf-8').write(layout('Páginas — Hachís Apaleao', pag_html, '.', 'paginas.html'))

# --- categorías y etiquetas ---
def nube(d, carpeta):
    items = sorted(d.items(), key=lambda kv: (-len(kv[1]['posts']), kv[1]['name'].lower()))
    return '<ul class="indice">' + ''.join(
        f'<li><a href="{slugify(s)}.html"><span>{e(v["name"])}</span><b><i style="--n:{len(v["posts"])}"></i>{len(v["posts"])}</b></a></li>'
        for s, v in items) + '</ul>'

open(os.path.join(WEB, 'categorias', 'index.html'), 'w', encoding='utf-8').write(
    layout('Categorías — Hachís Apaleao', '<h1 class="titulo">Categorías</h1>' + nube(cats, 'categorias'), actual='categorias/index.html'))
open(os.path.join(WEB, 'etiquetas', 'index.html'), 'w', encoding='utf-8').write(
    layout('Etiquetas — Hachís Apaleao', '<h1 class="titulo">Etiquetas</h1>' + nube(tags, 'etiquetas'), actual='etiquetas/index.html'))
for s, v in cats.items():
    open(os.path.join(WEB, 'categorias', slugify(s) + '.html'), 'w', encoding='utf-8').write(
        layout(f'{v["name"]} — Hachís Apaleao', f'<h1 class="titulo">{e(v["name"])}</h1><p class="cuenta">Categoría · {n_entradas(len(v["posts"]))}</p>' + tabla(v['posts'])))
for s, v in tags.items():
    open(os.path.join(WEB, 'etiquetas', slugify(s) + '.html'), 'w', encoding='utf-8').write(
        layout(f'{v["name"]} — Hachís Apaleao', f'<h1 class="titulo">{e(v["name"])}</h1><p class="cuenta">Etiqueta · {n_entradas(len(v["posts"]))}</p>' + tabla(v['posts'])))
os.rmdir(os.path.join(WEB, 'archivo')) if not os.listdir(os.path.join(WEB, 'archivo')) else None

# --- WXR ---
def cdata(s):
    return '<![CDATA[' + (s or '').replace(']]>', ']]]]><![CDATA[>') + ']]>'

authors = sorted({p['author'] for p in posts if p['author']})
x = ['<?xml version="1.0" encoding="UTF-8" ?>',
     '<rss version="2.0" xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/" '
     'xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:wfw="http://wellformedweb.org/CommentAPI/" '
     'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:wp="http://wordpress.org/export/1.2/">',
     '<channel><title>Hachís Apaleao</title><link>http://hachisapaleao.crilax.com</link>',
     '<description>Archivo recuperado de la Wayback Machine</description><language>es</language>',
     '<wp:wxr_version>1.2</wp:wxr_version><wp:base_site_url>http://hachisapaleao.crilax.com</wp:base_site_url>',
     '<wp:base_blog_url>http://hachisapaleao.crilax.com</wp:base_blog_url>']
for i, a in enumerate(authors, 1):
    x.append(f'<wp:author><wp:author_id>{i}</wp:author_id><wp:author_login>{cdata(a)}</wp:author_login>'
             f'<wp:author_display_name>{cdata(a)}</wp:author_display_name></wp:author>')
for s, v in sorted(cats.items()):
    x.append(f'<wp:category><wp:category_nicename>{cdata(s)}</wp:category_nicename>'
             f'<wp:category_parent>{cdata(v["parent"])}</wp:category_parent><wp:cat_name>{cdata(v["name"])}</wp:cat_name></wp:category>')
for s, v in sorted(tags.items()):
    x.append(f'<wp:tag><wp:tag_slug>{cdata(s)}</wp:tag_slug><wp:tag_name>{cdata(v["name"])}</wp:tag_name></wp:tag>')
for p in posts:
    dt = p['date'] or '2000-01-01'
    t = '12:00:00'
    if p['datetime'] and re.search(r'T\d{2}:\d{2}:\d{2}', p['datetime']):
        t = re.search(r'T(\d{2}:\d{2}:\d{2})', p['datetime']).group(1)
    d = datetime.strptime(dt + ' ' + t, '%Y-%m-%d %H:%M:%S')
    x.append('<item>')
    x.append(f'<title>{cdata(p["title"])}</title><link>{xesc(SITE + (p["link"] or "/"))}</link>')
    x.append(f'<pubDate>{d.strftime("%a, %d %b %Y %H:%M:%S +0000")}</pubDate><dc:creator>{cdata(p["author"] or "")}</dc:creator>')
    x.append(f'<guid isPermaLink="false">{SITE}/?p={p["id"]}</guid><description></description>')
    x.append(f'<content:encoded>{cdata(p["content"])}</content:encoded><excerpt:encoded>{cdata("")}</excerpt:encoded>')
    x.append(f'<wp:post_id>{p["id"]}</wp:post_id><wp:post_date>{cdata(d.strftime("%Y-%m-%d %H:%M:%S"))}</wp:post_date>')
    x.append(f'<wp:post_date_gmt>{cdata(d.strftime("%Y-%m-%d %H:%M:%S"))}</wp:post_date_gmt>')
    x.append(f'<wp:comment_status>{cdata("closed")}</wp:comment_status><wp:ping_status>{cdata("closed")}</wp:ping_status>')
    x.append(f'<wp:post_name>{cdata(urllib.parse.unquote(p["slug"] or ""))}</wp:post_name><wp:status>{cdata("publish")}</wp:status>')
    x.append(f'<wp:post_parent>0</wp:post_parent><wp:menu_order>0</wp:menu_order><wp:post_type>{cdata(p["type"])}</wp:post_type>')
    x.append(f'<wp:post_password>{cdata("")}</wp:post_password><wp:is_sticky>0</wp:is_sticky>')
    for s in p['_cats']:
        x.append(f'<category domain="category" nicename="{xesc(s)}">{cdata(cats[s]["name"])}</category>')
    for s in p['_tags']:
        x.append(f'<category domain="post_tag" nicename="{xesc(s)}">{cdata(tags[s]["name"])}</category>')
    for c in p['comments']:
        cd = (c['date'] or dt) + ' 12:00:00'
        x.append(f'<wp:comment><wp:comment_id>{c["id"]}</wp:comment_id><wp:comment_author>{cdata(c["author"])}</wp:comment_author>'
                 f'<wp:comment_author_email></wp:comment_author_email><wp:comment_author_url></wp:comment_author_url>'
                 f'<wp:comment_author_IP></wp:comment_author_IP><wp:comment_date>{cdata(cd)}</wp:comment_date>'
                 f'<wp:comment_date_gmt>{cdata(cd)}</wp:comment_date_gmt><wp:comment_content>{cdata(c["html"])}</wp:comment_content>'
                 f'<wp:comment_approved>{cdata("1")}</wp:comment_approved><wp:comment_type>{cdata("")}</wp:comment_type>'
                 f'<wp:comment_parent>0</wp:comment_parent><wp:comment_user_id>0</wp:comment_user_id></wp:comment>')
    x.append('</item>')
x.append('</channel></rss>')
open(os.path.join(DATOS, 'hachisapaleao-wxr.xml'), 'w', encoding='utf-8').write('\n'.join(x))
print('reproductores:', media_stats)
print('imágenes:', img_stats)
print('web:', len(entries), 'entradas,', len(pages), 'páginas,', len(cats), 'categorías,', len(tags), 'etiquetas')
