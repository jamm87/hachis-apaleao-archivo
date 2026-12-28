# Lista los vídeos/audios perdidos (según datos/embeds.json) y los reproductores Flash de otros servicios,
# con el contexto de la entrada donde aparecen -> datos/medios_perdidos.json
# Uso: python -I 07_perdidos.py <carpeta Recuperado Wayback>
import json, os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from medios import ref_from_url, refs_in_block, block_host, OBJ_RE, IFRAME_RE, LINK_RE, _u

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'datos')
posts = json.load(open(os.path.join(D, 'posts.json'), encoding='utf-8'))
embeds = json.load(open(os.path.join(D, 'embeds.json'), encoding='utf-8'))
BLOCK_RE = re.compile(OBJ_RE.pattern + '|' + IFRAME_RE.pattern, re.I | re.S)


def plain(h):
    h = re.sub(r'<(script|style)\b.*?</\1>', ' ', h or '', flags=re.I | re.S)
    h = re.sub(r'<br\s*/?>|</p>|</div>|</h\d>|</li>', '\n', h, flags=re.I)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    return re.sub(r'[ \t\r\f\v]+', ' ', re.sub(r'\n\s*\n+', '\n', t)).strip()


def antes(content, pos, n=300):
    t = plain(content[max(0, pos - 2500):pos])
    return t[-n:].strip()


items = {}  # clave -> registro


def add(key, service, kind, p, ctx, extra=None):
    r = items.setdefault(key, {'clave': key, 'servicio': service, 'tipo': kind,
                               'estado': (embeds.get(key) or {}).get('estado', 'sin-comprobar'),
                               'entradas': [], 'contexto': [], **(extra or {})})
    if p['id'] not in [x['id'] for x in r['entradas']]:
        r['entradas'].append({'id': p['id'], 'titulo': p['title'], 'fecha': p['date'], 'link': p['link']})
    if ctx and ctx not in r['contexto']:
        r['contexto'].append(ctx)


for p in posts:
    c = p['content'] or ''
    for m in BLOCK_RE.finditer(c):
        blk = m.group(0)
        r = refs_in_block(blk)
        if r:
            if (embeds.get(r[1]) or {}).get('estado') != 'ok':
                add(r[1], r[0], 'embed', p, antes(c, m.start()))
            continue
        if blk.lower().startswith('<iframe'):
            continue
        host = block_host(blk) or 'desconocido'
        urls = [_u(v) for v in re.findall(r'(?:src|data|value|movie|flashvars)\s*=\s*["\']([^"\']+)["\']', blk, re.I)]
        urls = [u for u in dict.fromkeys(urls) if len(u) > 8 and not re.fullmatch(r'(true|false|always|high|transparent|window|opaque|\d+)', u, re.I)]
        key = f'flash:{p["id"]}:{m.start()}'
        add(key, host, 'flash-otro', p, antes(c, m.start()), {'urls_bloque': urls[:6]})
    for m in LINK_RE.finditer(c):
        r = ref_from_url(m.group(1))
        if not r or (embeds.get(r[1]) or {}).get('estado') == 'ok':
            continue
        end = c.find('</a>', m.end())
        anchor = plain(c[m.end():end]) if end > 0 else ''
        add(r[1], r[0], 'enlace' if r[1] not in items else items[r[1]]['tipo'], p,
            (anchor + ' || ' + antes(c, m.start(), 200)) if anchor else antes(c, m.start(), 200))

out = sorted(items.values(), key=lambda x: (x['entradas'][0]['fecha'] or '', x['clave']))
json.dump(out, open(os.path.join(D, 'medios_perdidos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(out), 'elementos perdidos')
print(Counter((x['servicio'] if x['tipo'] != 'flash-otro' else 'flash:' + x['servicio'], x['tipo']) for x in out).most_common())
