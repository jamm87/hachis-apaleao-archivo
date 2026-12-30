# Prepara los datos para publicarlos: oculta correos de terceros y retira los enlaces de descarga.
#  - Correos (salvo los del propio blog) -> xxxx@xxx.com
#    También los escritos con %40 dentro de una dirección.
#  - Teléfonos móviles -> xxx xxx xxx
#  - Entradas con contenido personal (EXCLUIDAS) y calendarios de Google incrustados: se quitan enteros.
#  - Enlaces de descarga (servicios de ficheros tipo Megaupload/Rapidshare, ficheros .mp3/.zip/.rar…,
#    o enlaces cuyo texto dice "descarga/download") -> "[aquí había un enlace de descarga]"
#  - Los enlaces a YouTube/SoundCloud/Mixcloud/Vimeo se dejan (son reproductores, no descargas).
# Guarda una copia sin censurar en raw/posts_sin_censura.json (raw/ no se publica) y actualiza las claves
# de los reproductores Flash (flash:<id>:<posición>) en los ficheros de resubidas.
# Uso: python -I 02c_censura.py <carpeta Recuperado Wayback>   (ejecutar justo después de 02_extraer.py)
import json, os, re, sys, html, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from medios import ref_from_url, OBJ_RE, IFRAME_RE

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'datos')
POSTS = os.path.join(D, 'posts.json')
BACKUP = os.path.join(ROOT, 'raw', 'posts_sin_censura.json')
posts = json.load(open(POSTS, encoding='utf-8'))
if not os.path.exists(BACKUP):
    shutil.copyfile(POSTS, BACKUP)
BLOCK_RE = re.compile(OBJ_RE.pattern + '|' + IFRAME_RE.pattern, re.I | re.S)

EXCLUIDAS = {182}  # contenido personal: no se publican
posts = [p for p in posts if p['id'] not in EXCLUIDAS]
CALENDARIO = re.compile(r'<iframe\b[^>]*google\.com/calendar[^>]*>.*?</iframe>|<a\b[^>]*google\.com/calendar[^>]*>.*?</a>', re.I | re.S)
MOVIL = re.compile(r'(?<![\w/.=&%-])(?:\+?34[ .-]?)?[67]\d{2}(?:[ .-]?\d{3}[ .-]?\d{3}|(?:[ .-]?\d{2}){3})(?![\w/%-])')
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+(?:@|%40)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
PROPIOS = ('@hachisapaleao.crilax.com', 'hachisapaleao@crilax.com')
HOSTS = ('megaupload', 'rapidshare', 'mediafire', 'zshare', 'sendspace', 'badongo', 'depositfiles', '4shared',
         'hotfile', 'filefactory', 'easy-share', 'megashares', 'yousendit', 'divshare', 'uploaded.to', 'fileserve',
         'filesonic', 'wupload', 'zippyshare', 'sharebee', 'filelodge', 'turboupload', 'multiupload', 'netload',
         'gigasize', 'filestube', 'mega.co', 'rapidgator', 'torrent')
FICHERO = re.compile(r'\.(mp3|zip|rar|7z|wav|flac|m4a|ogg|aac|wma)(?:[?#]|$)', re.I)
TEXTO = re.compile(r'descarg|download|bajar|\bdl\b', re.I)
A_RE = re.compile(r'<a\b[^>]*?href\s*=\s*(["\'])(.*?)\1[^>]*>(.*?)</a>', re.I | re.S)
AVISO = '<span class="descarga-retirada">[aquí había un enlace de descarga]</span>'
n = {'correos': 0, 'descargas': 0, 'moviles': 0}


def correo(m):
    s = m.group(0)
    if s.lower().endswith(PROPIOS) or re.search(r'\.(mp3|jpg|png|gif|html?)$', s, re.I):
        return s
    n['correos'] += 1
    return 'xxxx@xxx.com'


def movil(m):
    n['moviles'] += 1
    return 'xxx xxx xxx'


def es_descarga(url, texto):
    u = html.unescape(url).lower()
    if ref_from_url(u):
        return False
    return any(h in u for h in HOSTS) or bool(FICHERO.search(u.split('#')[0])) or bool(TEXTO.search(texto))


def enlace(m):
    url, inner = m.group(2), m.group(3)
    texto = html.unescape(re.sub(r'<[^>]+>', '', inner)).strip()
    tag = m.group(0)[:m.group(0).find('>') + 1]
    if not (es_descarga(url, texto) or (re.search(r'onclick', tag, re.I) and es_descarga(tag, ''))):
        return m.group(0)
    n['descargas'] += 1
    if '<img' in inner.lower():   # una imagen enlazada a la descarga: se deja la imagen
        return inner + ' ' + AVISO
    if not texto or TEXTO.search(texto) or re.fullmatch(r'(aqu[ií]|here|link|enlace|click|pincha.*|mp3|zip|rar)\W*', texto, re.I) \
            or any(h in texto.lower() for h in HOSTS):
        return AVISO
    return inner + ' ' + AVISO


URL_TEXTO = re.compile(r'(?<![="\'/\w])(?:https?://|www\.)[^\s<>"\']+', re.I)


def url_suelta(m):
    u = m.group(0)
    if es_descarga(u, ''):
        n['descargas'] += 1
        return AVISO
    return u


def fuera_de_etiquetas(h, f):
    # aplica f solo al texto (no dentro de <...>)
    return re.sub(r'(<[^>]*>)|([^<]+)', lambda m: m.group(1) or f(m.group(2)), h)


def limpia(h):
    if not h:
        return h
    h = CALENDARIO.sub('', h)
    h = A_RE.sub(enlace, h)
    h = fuera_de_etiquetas(h, lambda t: URL_TEXTO.sub(url_suelta, t))
    h = fuera_de_etiquetas(h, lambda t: MOVIL.sub(movil, t))
    return EMAIL.sub(correo, h)


renombrar = {}
for p in posts:
    antes = [m.start() for m in BLOCK_RE.finditer(p['content'] or '')]
    p['content'] = limpia(p['content'])
    despues = [m.start() for m in BLOCK_RE.finditer(p['content'] or '')]
    if antes != despues and len(antes) == len(despues):
        for a, b in zip(antes, despues):
            renombrar[f'flash:{p["id"]}:{a}'] = f'flash:{p["id"]}:{b}'
    for c in p['comments']:
        c['html'] = limpia(c['html'])
        c['author'] = EMAIL.sub(correo, c['author'] or '') or c['author']
    p['title'] = EMAIL.sub(correo, p['title'] or '') or p['title']
    if re.fullmatch(r'\w+ Montero', p['author'] or ''):   # firma con alias, no con el nombre real
        p['author'] = 'E150 aka Malaria'

json.dump(posts, open(POSTS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for f in glob.glob(os.path.join(D, 'entradas', '*.json')):
    os.remove(f)
for p in posts:
    json.dump(p, open(os.path.join(D, 'entradas', f'{int(p["id"]):05d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# claves de los reproductores Flash que se han desplazado
for name in ('resubidas.json', 'resubidas_aprobadas.json', 'resubidas_consultas_manual.json'):
    f = os.path.join(D, name)
    if renombrar and os.path.exists(f):
        d = json.load(open(f, encoding='utf-8'))
        d = {renombrar.get(k, k): v for k, v in d.items()}
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(n, 'claves Flash movidas:', len(renombrar))
