# Baja el catálogo de Hachís Apaleao en Bandcamp -> datos/bandcamp.json y portadas en web/media/bandcamp/
# Títulos, artistas, fechas, notas, créditos y etiquetas se guardan tal como salen en Bandcamp, salvo correos y
# móviles de terceros, que se ocultan igual que en 02c_censura.py. 04_web.py lo usa en la página «H.A. Recs.»
# Uso: python -I 06b_bandcamp.py <carpeta Recuperado Wayback>
import json, os, re, sys, html, time, urllib.request
from email.utils import parsedate_to_datetime

ROOT = sys.argv[1]
BASE = 'https://hachisapaleao.bandcamp.com'
MEDIA = os.path.join(ROOT, 'web', 'media', 'bandcamp')
os.makedirs(MEDIA, exist_ok=True)


# mismo criterio que 02c_censura.py (los correos del propio blog se dejan)
MOVIL = re.compile(r'(?<![\w/.=&%-])(?:\+?34[ .-]?)?[67]\d{2}(?:[ .-]?\d{3}[ .-]?\d{3}|(?:[ .-]?\d{2}){3})(?![\w/%-])')
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+(?:@|%40)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
PROPIOS = ('@hachisapaleao.crilax.com', 'hachisapaleao@crilax.com')


URL = re.compile(r'(?:https?://|www\.)\S+')
FICHERO = re.compile(r'\.(mp3|zip|rar|7z|wav|flac|m4a|ogg|aac|wma)(?:[?#)]|$)', re.I)


def sin_descargas(t):
    # se retira la dirección si es un fichero o si ella o la línea de antes anuncian una descarga (YouTube se deja)
    anterior, out = '', []
    for linea in t.split('\n'):
        anuncia = re.search(r'descarg|download', anterior + ' ' + URL.sub('', linea), re.I)
        out.append(URL.sub(lambda m: m.group(0) if 'youtu' in m.group(0) or not (anuncia or FICHERO.search(m.group(0)))
                           else '[aquí había un enlace de descarga]', linea))
        if linea.strip():
            anterior = linea
    return '\n'.join(out)


def censura(t):
    t = EMAIL.sub(lambda m: m.group(0) if m.group(0).lower().endswith(PROPIOS) else 'xxxx@xxx.com', t)
    return MOVIL.sub('xxx xxx xxx', t)


def texto(t):
    return censura(sin_descargas((t or '').replace('\r\n', '\n').replace('\r', '\n').strip()))


def baja(url):
    time.sleep(1)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=60).read()


portada = baja(BASE + '/music').decode('utf-8')
rutas = re.findall(r'href="(/(?:album|track)/[^"?#]+)"', portada)
# Bandcamp solo pinta las 16 primeras en el HTML: el resto viene en el atributo data-client-items
resto = re.search(r'data-client-items="([^"]*)"', portada)
if resto:
    rutas += [x['page_url'] for x in json.loads(html.unescape(resto.group(1)))]
rutas = list(dict.fromkeys(rutas))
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
    etiquetas = {}
    for x in re.findall(r'<a class="tag"[^>]*>([^<]+)</a>', t):
        etiquetas.setdefault(html.unescape(x).strip().lower(), html.unescape(x).strip())
    refs.append({'url': BASE + r, 'id': d['id'], 'tipo': d['item_type'], 'titulo': ' '.join(c['title'].split()), 'artista': ' '.join(d['artist'].split()),
                 'fecha': parsedate_to_datetime(c['release_date'] or c['publish_date']).strftime('%Y-%m-%d'),
                 'temas': [' '.join(x['title'].split()) for x in d['trackinfo']], 'portada': f'media/bandcamp/{img}',
                 'notas': texto(c.get('about')), 'creditos': texto(c.get('credits')), 'etiquetas': list(etiquetas.values())})
refs.sort(key=lambda x: x['fecha'], reverse=True)
json.dump({'url': BASE + '/', 'referencias': refs}, open(os.path.join(ROOT, 'datos', 'bandcamp.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(len(refs), 'referencias')
