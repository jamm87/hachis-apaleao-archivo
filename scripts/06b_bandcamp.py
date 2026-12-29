# Baja el catálogo de Hachís Apaleao en Bandcamp -> datos/bandcamp.json y portadas en web/media/bandcamp/
# Títulos, artistas y fechas se guardan tal como salen en Bandcamp. 04_web.py lo usa en la página «H.A. Recs.»
# Uso: python -I 06b_bandcamp.py <carpeta Recuperado Wayback>
import json, os, re, sys, html, time, urllib.request
from email.utils import parsedate_to_datetime

ROOT = sys.argv[1]
BASE = 'https://hachisapaleao.bandcamp.com'
MEDIA = os.path.join(ROOT, 'web', 'media', 'bandcamp')
os.makedirs(MEDIA, exist_ok=True)


def baja(url):
    time.sleep(1)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=60).read()


portada = baja(BASE + '/music').decode('utf-8')
rutas = list(dict.fromkeys(re.findall(r'href="(/(?:album|track)/[^"?#]+)"', portada)))
if not rutas:
    sys.exit('No se ha encontrado ninguna referencia: ¿ha cambiado Bandcamp?')
refs = []
for r in rutas:
    t = baja(BASE + r).decode('utf-8')
    d = json.loads(html.unescape(re.search(r'data-tralbum="([^"]*)"', t).group(1)))
    c = d['current']
    img = f'{r.split("/")[-1]}.jpg'
    if not os.path.exists(os.path.join(MEDIA, img)):
        datos = baja(f'https://f4.bcbits.com/img/a{d["art_id"]:010d}_2.jpg')  # 350 px
        open(os.path.join(MEDIA, img), 'wb').write(datos)
    refs.append({'url': BASE + r, 'titulo': ' '.join(c['title'].split()), 'artista': ' '.join(d['artist'].split()),
                 'fecha': parsedate_to_datetime(c['release_date'] or c['publish_date']).strftime('%Y-%m-%d'),
                 'temas': [' '.join(x['title'].split()) for x in d['trackinfo']], 'portada': f'media/bandcamp/{img}'})
refs.sort(key=lambda x: x['fecha'], reverse=True)
json.dump({'url': BASE + '/', 'referencias': refs}, open(os.path.join(ROOT, 'datos', 'bandcamp.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(len(refs), 'referencias')
