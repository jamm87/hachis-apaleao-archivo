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

for d in ('entradas', 'categorias', 'etiquetas', 'archivo'):
    p = os.path.join(WEB, d)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)

SITE = 'http://hachisapaleao.crilax.com'
HOST = re.compile(r'^https?://(www\.)?hachisapaleao\.crilax\.com(:80)?', re.I)
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
         'octubre', 'noviembre', 'diciembre']
e = html.escape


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
media_stats = {'convertidos': 0, 'no_disponibles': 0, 'flash_otros': 0, 'añadidos_por_enlace': 0, 'resubidas': 0}
# Resubidas aprobadas a mano (ver 08_resubidas.py y web/revision-resubidas.html): clave -> candidato elegido
aprobadas = {}
if os.path.exists(os.path.join(DATOS, 'resubidas_aprobadas.json')):
    aprobadas = json.load(open(os.path.join(DATOS, 'resubidas_aprobadas.json'), encoding='utf-8'))


def resubida(c, orig=None):
    url = c['url']
    m = re.search(r'[?&]v=([A-Za-z0-9_-]{11})', url)
    if m:
        pl = (f'<div class="embed video"><iframe src="https://www.youtube-nocookie.com/embed/{m.group(1)}" title="{e(c.get("titulo") or "")}" '
              f'loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>')
    elif 'mixcloud.com' in url:
        feed = urllib.parse.quote(urllib.parse.urlparse(url).path, safe='')
        pl = (f'<div class="embed audio"><iframe src="https://www.mixcloud.com/widget/iframe/?hide_cover=1&amp;feed={feed}" '
              f'height="120" title="{e(c.get("titulo") or "")}" loading="lazy" allow="autoplay"></iframe></div>')
    else:
        return None
    media_stats['resubidas'] += 1
    quien = f' por {e(c["canal"])}' if c.get('canal') else ''
    return (f'<figure class="resubida">{pl}<figcaption>El original ya no existe. Esta es una copia subida{quien}: '
            f'<a href="{e(url)}">{e(c.get("titulo") or url)}</a> (añadida al recuperar el archivo).'
            + (f' <a href="{e(orig)}">Dirección original en SoundCloud</a>.' if orig else '') + '</figcaption></figure>')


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
    return content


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


CSS = """
:root{--fg:#1d1d1f;--muted:#6b6b70;--bg:#faf9f6;--card:#fff;--acc:#b3261e;--line:#e4e2dc}
*{box-sizing:border-box}body{margin:0;font:17px/1.6 Georgia,'Times New Roman',serif;color:var(--fg);background:var(--bg)}
a{color:var(--acc)}header.site{border-bottom:3px solid var(--fg);background:#fff}
header.site .in,main,footer.site .in{max-width:860px;margin:0 auto;padding:0 20px}
header.site .in{display:flex;align-items:baseline;gap:24px;flex-wrap:wrap;padding-top:18px;padding-bottom:12px}
header.site h1{margin:0;font:700 30px/1.1 Helvetica,Arial,sans-serif;letter-spacing:-.5px}
header.site h1 a{color:var(--fg);text-decoration:none}
header.site nav a{font:14px Helvetica,Arial,sans-serif;margin-right:14px;color:var(--fg)}
.tag-archivo{font:12px Helvetica,Arial,sans-serif;color:var(--muted)}
main{padding-top:24px;padding-bottom:40px}
h2.mes{font:700 15px Helvetica,Arial,sans-serif;text-transform:uppercase;letter-spacing:1px;border-bottom:1px solid var(--line);padding-bottom:4px;margin-top:28px}
h2.anyo{font:700 26px Helvetica,Arial,sans-serif;margin:36px 0 0}
ul.lista{list-style:none;padding:0;margin:0}ul.lista li{padding:5px 0;display:flex;gap:12px}
ul.lista .f{font:13px Helvetica,Arial,sans-serif;color:var(--muted);min-width:52px;padding-top:3px}
.badge{font:11px Helvetica,Arial,sans-serif;background:#eee;border-radius:3px;padding:1px 5px;color:#555;margin-left:6px;white-space:nowrap}
article.post{background:var(--card);border:1px solid var(--line);padding:28px 32px}
article.post h1{font:700 30px/1.2 Helvetica,Arial,sans-serif;margin:0 0 6px}
.meta{font:14px Helvetica,Arial,sans-serif;color:var(--muted);margin-bottom:18px}
.meta a{color:var(--muted)}
.contenido img{max-width:100%;height:auto}.contenido iframe,.contenido embed,.contenido object{max-width:100%}
.aviso{font:13px Helvetica,Arial,sans-serif;background:#fff6dd;border:1px solid #ecd9a0;padding:8px 12px;margin:14px 0}
.fuente{font:12px Helvetica,Arial,sans-serif;color:var(--muted);margin-top:26px;border-top:1px solid var(--line);padding-top:10px}
.comentarios{margin-top:26px}.comentario{border-left:3px solid var(--line);padding:4px 14px;margin:12px 0}
.comentario .q{font:13px Helvetica,Arial,sans-serif;color:var(--muted)}
.navpost{display:flex;justify-content:space-between;gap:20px;font:14px Helvetica,Arial,sans-serif;margin-top:18px}
#buscar{width:100%;font:16px Helvetica,Arial,sans-serif;padding:9px 12px;border:1px solid var(--line);margin:8px 0 4px}
.nube a{display:inline-block;margin:3px 10px 3px 0;font:14px Helvetica,Arial,sans-serif}
.nube .n{color:var(--muted);font-size:12px}
footer.site{border-top:1px solid var(--line);font:12px Helvetica,Arial,sans-serif;color:var(--muted);padding:18px 0 30px}
.alignleft{float:left;margin:0 14px 10px 0}.alignright{float:right;margin:0 0 10px 14px}.aligncenter{display:block;margin:0 auto}
.contenido:after{content:"";display:block;clear:both}
.embed{margin:16px 0;clear:both}.embed iframe{width:100%;border:0;display:block}
.embed.video{position:relative;aspect-ratio:16/9;background:#111}.embed.video iframe{position:absolute;inset:0;height:100%}
.embed-aviso{font:13px Helvetica,Arial,sans-serif;color:var(--muted);background:#f3f2ee;border:1px dashed #cfccc3;padding:10px 12px;margin:14px 0;clear:both}
.reproductores{margin-top:28px;border-top:1px solid var(--line);padding-top:8px}
.reproductores h3{font:700 15px Helvetica,Arial,sans-serif;margin:10px 0 2px}
.reproductores .nota{font:12px Helvetica,Arial,sans-serif;color:var(--muted);margin:0 0 8px}
.descarga-retirada{font:12px Helvetica,Arial,sans-serif;color:var(--muted);font-style:italic}
figure.resubida{margin:16px 0}figure.resubida figcaption{font:12px Helvetica,Arial,sans-serif;color:var(--muted);margin-top:4px}
figure.desde-enlace{margin:14px 0}figure.desde-enlace figcaption{font:12px Helvetica,Arial,sans-serif;color:var(--muted)}
"""
open(os.path.join(WEB, 'estilo.css'), 'w', encoding='utf-8').write(CSS)


def layout(title, body, depth='..'):
    nav = (f'<a href="{depth}/index.html">Entradas</a><a href="{depth}/categorias/index.html">Categorías</a>'
           f'<a href="{depth}/etiquetas/index.html">Etiquetas</a><a href="{depth}/paginas.html">Páginas</a>')
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><link rel="stylesheet" href="{depth}/estilo.css"></head>
<body><header class="site"><div class="in"><h1><a href="{depth}/index.html">Hachís Apaleao</a></h1>
<nav>{nav}</nav><span class="tag-archivo">Archivo recuperado de la Wayback Machine · 2006–2012</span></div></header>
<main>{body}</main>
<footer class="site"><div class="in">Copia de archivo reconstruida a partir de capturas de web.archive.org de hachisapaleao.crilax.com.
Los enlaces externos y vídeos embebidos necesitan conexión y muchos ya no existen.</div></footer></body></html>"""


def badge(p):
    if p['content_status'] == 'extracto':
        return '<span class="badge">extracto</span>'
    if p['content_status'] == 'sin texto':
        return '<span class="badge">sin texto</span>'
    return ''


def lista(ps, depth='..'):
    out = ['<ul class="lista">']
    for p in ps:
        d = p['date'] or ''
        f = f'{int(d[8:10])} {MESES[int(d[5:7]) - 1][:3]}' if d else '—'
        out.append(f'<li data-t="{e((p["title"] or "").lower())}"><span class="f">{f}</span>'
                   f'<span><a href="{depth}/entradas/{p["file"]}">{e(p["title"] or "(sin título)")}</a>{badge(p)}</span></li>')
    out.append('</ul>')
    return '\n'.join(out)


def agrupado(ps, depth='..'):
    out, ylast, mlast = [], None, None
    buf = []
    def flush():
        if buf:
            out.append(lista(buf, depth)); buf.clear()
    for p in sorted(ps, key=lambda p: (p['date'] or '0000', p['id']), reverse=True):
        y, m = (p['date'] or '0000-00')[:4], (p['date'] or '0000-00')[5:7]
        if y != ylast:
            flush(); out.append(f'<h2 class="anyo">{y}</h2>'); ylast = y; mlast = None
        if m != mlast:
            flush(); out.append(f'<h2 class="mes">{MESES[int(m) - 1] if m != "00" else "sin fecha"} {y}</h2>'); mlast = m
        buf.append(p)
    flush()
    return '\n'.join(out)


# --- páginas de entrada ---
for i, p in enumerate(entries + pages):
    cat_links = ', '.join(f'<a href="../categorias/{slugify(s)}.html">{e(cats[s]["name"])}</a>' for s in p['_cats'])
    tag_links = ', '.join(f'<a href="../etiquetas/{slugify(s)}.html">{e(tags[s]["name"])}</a>' for s in p['_tags'])
    meta = [fecha_larga(p['date'])]
    if p['author']:
        meta.append('por ' + e(p['author']))
    if cat_links:
        meta.append('en ' + cat_links)
    body = [f'<article class="post"><h1>{e(p["title"] or "(sin título)")}</h1><div class="meta">{" · ".join(meta)}'
            + (f'<br>Etiquetas: {tag_links}' if tag_links else '') + '</div>']
    if p['content_status'] == 'extracto':
        body.append('<div class="aviso">Solo se ha conservado un extracto de esta entrada (no hay captura de la página completa).</div>')
    if p['content_status'] == 'sin texto':
        body.append('<div class="aviso">No se ha conservado el texto de esta entrada.</div>')
    body.append(f'<div class="contenido">{rewrite(transform_media(p["content"], p["id"]))}</div>')
    if p['comments']:
        body.append(f'<section class="comentarios"><h2>{len(p["comments"])} comentario(s)</h2>')
        for c in p['comments']:
            body.append(f'<div class="comentario"><div class="q"><strong>{e(c["author"] or "Anónimo")}</strong>'
                        f'{" · " + e(c["date_text"]) if c["date_text"] else ""}</div>{rewrite(c["html"])}</div>')
        body.append('</section>')
    src = p['content_source']
    orig = SITE + (p['link'] or '/')
    body.append(f'<div class="fuente">URL original: {e(orig)} · Texto tomado de la captura '
                f'<a href="https://web.archive.org/web/{src["ts"]}/{e(orig)}">{src["ts"]}</a>'
                f' ({"feed RSS" if src["kind"] == "feed" else ("página de la entrada" if src["single"] else "página de listado/archivo")}).'
                f' ID WordPress: {p["id"]}.</div></article>')
    if p['type'] == 'post':
        idx = entries.index(p)
        prev_p = entries[idx - 1] if idx > 0 else None
        next_p = entries[idx + 1] if idx + 1 < len(entries) else None
        body.append('<div class="navpost"><span>' + (f'« <a href="{prev_p["file"]}">{e(prev_p["title"] or "")}</a>' if prev_p else '')
                    + '</span><span>' + (f'<a href="{next_p["file"]}">{e(next_p["title"] or "")}</a> »' if next_p else '') + '</span></div>')
    open(os.path.join(WEB, 'entradas', p['file']), 'w', encoding='utf-8').write(
        layout(f'{p["title"]} — Hachís Apaleao', '\n'.join(body)))

# --- portada ---
ds = [p['date'] for p in entries if p['date']]
intro = (f'<p>{len(entries)} entradas recuperadas ({ds[0][:4] if ds else ""}–{ds[-1][:4] if ds else ""}). '
         f'Ordenadas de la más reciente a la más antigua.</p>'
         '<input id="buscar" placeholder="Filtrar por título…" autocomplete="off">')
script = """<script>document.getElementById('buscar').addEventListener('input',function(){var q=this.value.toLowerCase();
document.querySelectorAll('ul.lista li').forEach(function(li){li.style.display=li.dataset.t.indexOf(q)>=0?'':'none'});
document.querySelectorAll('h2.mes,h2.anyo').forEach(function(h){h.style.display=q?'none':''});});</script>"""
idx_html = layout('Hachís Apaleao — archivo', intro + agrupado(entries, '.') + script, '.')
open(os.path.join(WEB, 'index.html'), 'w', encoding='utf-8').write(idx_html)

pag_html = '<h1>Páginas</h1><ul class="lista">' + ''.join(
    f'<li><a href="entradas/{pg["file"]}">{e(clean_name(pg["title"]) or pg["slug"] or "")}</a></li>' for pg in pages) + '</ul>'
open(os.path.join(WEB, 'paginas.html'), 'w', encoding='utf-8').write(layout('Páginas — Hachís Apaleao', pag_html, '.'))

# --- categorías y etiquetas ---
def nube(d, carpeta):
    items = sorted(d.items(), key=lambda kv: kv[1]['name'].lower())
    return '<div class="nube">' + ''.join(
        f'<a href="{slugify(s)}.html">{e(v["name"])}</a><span class="n">({len(v["posts"])})</span> ' for s, v in items) + '</div>'

open(os.path.join(WEB, 'categorias', 'index.html'), 'w', encoding='utf-8').write(
    layout('Categorías — Hachís Apaleao', '<h1>Categorías</h1>' + nube(cats, 'categorias')))
open(os.path.join(WEB, 'etiquetas', 'index.html'), 'w', encoding='utf-8').write(
    layout('Etiquetas — Hachís Apaleao', '<h1>Etiquetas</h1>' + nube(tags, 'etiquetas')))
for s, v in cats.items():
    open(os.path.join(WEB, 'categorias', slugify(s) + '.html'), 'w', encoding='utf-8').write(
        layout(f'{v["name"]} — Hachís Apaleao', f'<h1>Categoría: {e(v["name"])}</h1>' + agrupado(v['posts'])))
for s, v in tags.items():
    open(os.path.join(WEB, 'etiquetas', slugify(s) + '.html'), 'w', encoding='utf-8').write(
        layout(f'{v["name"]} — Hachís Apaleao', f'<h1>Etiqueta: {e(v["name"])}</h1>' + agrupado(v['posts'])))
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
print('web:', len(entries), 'entradas,', len(pages), 'páginas,', len(cats), 'categorías,', len(tags), 'etiquetas')
