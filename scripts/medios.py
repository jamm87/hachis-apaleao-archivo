# Utilidades compartidas: detectar referencias a YouTube / SoundCloud / Mixcloud / Vimeo en HTML antiguo
import re, html, urllib.parse

SC_RESERVED = {'groups', 'tags', 'search', 'pages', 'you', 'stream', 'upload', 'people', 'tracks', 'sets'}
MC_RESERVED = {'categories', 'tag', 'tags', 'search', 'upload', 'discover', 'select', 'api', 'player',
               'widget', 'media', 'static', 'about', 'developers', 'myaccount', 'dashboard'}


def _u(s):
    s = html.unescape(s or '').strip()
    for _ in range(2):
        if '%3A' in s or '%2F' in s:
            s = urllib.parse.unquote(s)
    return s


def ref_from_url(raw):
    """Devuelve (servicio, clave canónica) o None. La clave es la URL pública que entiende oEmbed."""
    u = _u(raw)
    if not u:
        return None
    if u.startswith('//'):
        u = 'http:' + u
    # YouTube
    m = (re.search(r'youtube(?:-nocookie)?\.com/(?:v/|embed/|watch\?(?:.*?&)?v=|watch#!v=)([A-Za-z0-9_-]{11})', u)
         or re.search(r'youtu\.be/([A-Za-z0-9_-]{11})', u))
    if m:
        return ('youtube', 'https://www.youtube.com/watch?v=' + m.group(1))
    # SoundCloud (reproductor flash con ?url=..., widget, API o página pública)
    if 'soundcloud.com' in u:
        m = re.search(r'[?&]url=([^&]+)', u)
        if m and 'soundcloud.com' in _u(m.group(1)) and ('player.swf' in u or 'w.soundcloud.com' in u or 'player.soundcloud.com' in u):
            return ref_from_url(m.group(1))
        m = re.search(r'api\.soundcloud\.com/(tracks|playlists|users)/(\d+)', u)
        if m:
            return ('soundcloud', f'https://api.soundcloud.com/{m.group(1)}/{m.group(2)}')
        m = re.match(r'https?://(?:www\.|m\.)?soundcloud\.com/([^/?#]+)/([^?#]+?)/?(?:[?#].*)?$', u)
        if m and m.group(1).lower() not in SC_RESERVED:
            path = m.group(2)
            if path.split('/')[0] in ('likes', 'tracks', 'sets', 'followers', 'following', 'favorites',
                                      'groups', 'albums', 'reposts', 'comments', 'popular-tracks') and '/' not in path:
                return None
            return ('soundcloud', f'https://soundcloud.com/{m.group(1)}/{path}')
        return None
    # Mixcloud (feed=... de los reproductores antiguos, API vieja o página pública)
    if 'mixcloud.com' in u:
        m = re.search(r'[?&]feed=([^&]+)', u)
        if m:
            return ref_from_url(m.group(1))
        m = re.search(r'mixcloud\.com/api/\d+/cloudcast/([^/]+)/([^/.?]+)(?:\.json)?', u)
        if m:
            return ('mixcloud', f'https://www.mixcloud.com/{m.group(1)}/{m.group(2)}/')
        m = re.match(r'https?://(?:www\.|api\.|m\.)?mixcloud\.com/([^/?#]+)/([^/?#]+)/?(?:[?#].*)?$', u)
        if m and m.group(1).lower() not in MC_RESERVED and m.group(2).lower() not in (
                'favorites', 'listens', 'followers', 'following', 'uploads', 'playlists', 'stream', 'activity'):
            return ('mixcloud', f'https://www.mixcloud.com/{m.group(1)}/{m.group(2)}/')
        return None
    # Vimeo
    if 'vimeo.com' in u:
        m = (re.search(r'clip_id=(\d+)', u) or re.search(r'player\.vimeo\.com/video/(\d+)', u)
             or re.match(r'https?://(?:www\.)?vimeo\.com/(?:m/)?(\d+)(?:[/?#].*)?$', u))
        if m:
            return ('vimeo', 'https://vimeo.com/' + m.group(1))
    return None


def refs_in_block(block_html):
    """Busca una referencia multimedia en un bloque <object>/<embed>/<iframe> (src, data, value, flashvars)."""
    for val in re.findall(r'(?:src|data|value|movie|flashvars)\s*=\s*["\']([^"\']+)["\']', block_html, re.I):
        r = ref_from_url(val)
        if r:
            return r
        # flashvars tipo "file=...&url=..."
        for part in re.split(r'[&;]', _u(val)):
            if '=' in part:
                r = ref_from_url(part.split('=', 1)[1])
                if r:
                    return r
    return None


def block_host(block_html):
    m = re.search(r'(?:src|data|value)\s*=\s*["\'](?:https?:)?//(?:www\.)?([^/"\']+)', block_html, re.I)
    return m.group(1).lower() if m else None


OBJ_RE = re.compile(r'<object\b.*?</object>|<embed\b[^>]*?(?:/>|>(?:\s*</embed>)?)', re.I | re.S)
IFRAME_RE = re.compile(r'<iframe\b[^>]*>.*?</iframe>|<iframe\b[^>]*/>', re.I | re.S)
LINK_RE = re.compile(r'<a\b[^>]*?href=["\']([^"\']+)["\'][^>]*>', re.I)
