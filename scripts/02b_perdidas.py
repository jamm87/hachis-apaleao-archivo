# Lista entradas enlazadas desde las capturas que NO se han podido recuperar -> datos/entradas_perdidas.json
import json, os, re, sys, html, urllib.parse
ROOT = sys.argv[1]
CAP = os.path.join(ROOT, 'raw', 'capturas')
posts = json.load(open(os.path.join(ROOT, 'datos', 'posts.json'), encoding='utf-8'))
have = {urllib.parse.unquote(p['link'] or '').rstrip('/').lower() for p in posts}
have_slug = {(p['slug'] or '').lower() for p in posts}
rx = re.compile(r'<a[^>]+href=["\'](?:https?://(?:www\.)?hachisapaleao\.crilax\.com(?::80)?)?(/\d{4}/\d{2}/\d{2}/[^/"\'#?]+)/?[^"\']*["\'][^>]*>(.*?)</a>', re.I | re.S)
found = {}
for fn in os.listdir(CAP):
    if not fn.endswith('.html'):
        continue
    t = open(os.path.join(CAP, fn), encoding='utf-8', errors='replace').read()
    for m in rx.finditer(t):
        path = urllib.parse.unquote(m.group(1)).rstrip('/').lower()
        text = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        if path in have or path.split('/')[-1] in have_slug:
            continue
        if not text or text.lower() in ('seguir leyendo', 'read more', 'permalink', '#', 'comments'):
            text = found.get(path, '')
        if path not in found or len(text) > len(found[path]):
            found[path] = text
out = [{'url': 'http://hachisapaleao.crilax.com' + p + '/', 'fecha': '-'.join(p.split('/')[1:4]), 'titulo_enlace': t}
       for p, t in sorted(found.items())]
json.dump(out, open(os.path.join(ROOT, 'datos', 'entradas_perdidas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'entradas enlazadas pero no recuperadas')
for o in out[:15]:
    print(o['fecha'], o['titulo_enlace'][:60])
