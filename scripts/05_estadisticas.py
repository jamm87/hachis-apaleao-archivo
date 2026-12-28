# Imprime estadísticas para el LEEME (y guarda datos/estadisticas.json)
import json, os, sys, re
from collections import Counter
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'datos')
posts = json.load(open(os.path.join(D, 'posts.json'), encoding='utf-8'))
img = json.load(open(os.path.join(D, 'imagenes.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'imagenes.json')) else {}
man = [json.loads(l) for l in open(os.path.join(ROOT, 'raw', 'manifest.jsonl'), encoding='utf-8')]
e = [p for p in posts if p['type'] == 'post']
ds = sorted(p['date'] for p in e if p['date'])
ids = sorted(p['id'] for p in e)
st = dict(
    capturas_descargadas=sum(1 for m in man if m['ok']), capturas_fallidas=sum(1 for m in man if not m['ok']),
    entradas=len(e), paginas=len(posts) - len(e), desde=ds[0] if ds else None, hasta=ds[-1] if ds else None,
    por_estado=Counter(p['content_status'] for p in e), por_anyo=dict(sorted(Counter(d[:4] for d in ds).items())),
    por_mes=dict(sorted(Counter(d[:7] for d in ds).items())),
    sin_autor=sum(1 for p in e if not p['author']), comentarios=sum(len(p['comments']) for p in posts),
    con_comentarios=sum(1 for p in posts if p['comments']),
    id_max=max(ids) if ids else None,
    imagenes=dict(total=len(img), locales=sum(1 for v in img.values() if v.get('source') == 'backup-local'),
                  wayback=sum(1 for v in img.values() if v.get('source') == 'wayback'),
                  img_sin_recuperar=sum(1 for v in img.values() if not v.get('path') and v['kind'] == 'img'),
                  enlaces_externos_sin_tocar=sum(1 for v in img.values() if not v.get('path') and v['kind'] == 'link')),
    extractos=[(p['date'], p['title']) for p in e if p['content_status'] != 'completo'],
)
json.dump(st, open(os.path.join(D, 'estadisticas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(st, ensure_ascii=False, indent=1))
