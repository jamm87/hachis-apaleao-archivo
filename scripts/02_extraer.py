# Extrae entradas de las capturas descargadas -> datos/posts.json (+ datos/entradas/*.json)
# Uso: python -I 02_extraer.py <carpeta Recuperado Wayback>
import json, os, re, sys, html
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup, Comment

ROOT = sys.argv[1]
RAW = os.path.join(ROOT, 'raw')
CAP = os.path.join(RAW, 'capturas')
DATOS = os.path.join(ROOT, 'datos')
os.makedirs(os.path.join(DATOS, 'entradas'), exist_ok=True)

HOST_RE = re.compile(r'^https?://(www\.)?hachisapaleao\.crilax\.com(:80)?', re.I)
POST_URL_RE = re.compile(r'/(\d{4})/(\d{2})/(\d{2})/([^/?#]+)')
MESES = {m: i + 1 for i, m in enumerate(
    'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split())}
MESES.update({'setiembre': 9})
MESES_EN = {m: i + 1 for i, m in enumerate(
    'january february march april may june july august september october november december'.split())}


def norm_url(u):
    if not u:
        return u
    u = HOST_RE.sub('', u.strip())
    u = re.sub(r'^https?://web\.archive\.org/web/\d+[a-z_]*/', '', u)
    u = HOST_RE.sub('', u)
    u = u.split('?utm_')[0].split('#')[0]
    return u


def parse_date_text(t):
    if not t:
        return None
    t = t.lower().strip()
    t = re.sub(r'\s+', ' ', t)
    # "Diciembre 22, 2009" / "22 abril, 2012" / "22 de abril de 2012" / "April 22, 2010"
    for table in (MESES, MESES_EN):
        for name, num in table.items():
            m = re.search(name + r'\s+(\d{1,2}),?\s+(\d{4})', t)
            if m:
                return f'{m.group(2)}-{num:02d}-{int(m.group(1)):02d}'
            m = re.search(r'(\d{1,2})\s+(?:de\s+)?' + name + r',?\s+(?:de\s+)?(\d{4})', t)
            if m:
                return f'{m.group(2)}-{num:02d}-{int(m.group(1)):02d}'
    m = re.search(r'(\d{4})-(\d{2})-(\d{2})', t)
    if m:
        return m.group(0)
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', t)
    if m:
        return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}'
    return None


def clean_content(el):
    for c in el.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    for s in el.find_all('script'):
        s.decompose()
    for d in el.select('.linkwithin_hook, .sociable, .addtoany_share_save_container, .wp_rp_wrap, .sharedaddy, .fb-like'):
        d.decompose()
    for a in el.find_all('a', href=re.compile(r'linkwithin\.com')):
        a.decompose()
    for a in el.find_all(attrs={'onclick': True}):
        if 'pageTracker' in a['onclick'] or '_gaq' in a['onclick']:
            del a['onclick']
    h = el.decode_contents().strip()
    return h


posts = {}   # clave -> registro con variantes
log = []


def add_variant(key, v):
    p = posts.setdefault(key, {'variants': []})
    p['variants'].append(v)


def text_len(h):
    return len(re.sub(r'<[^>]+>', '', h or ''))


def process_html(path, page_url, ts):
    raw = open(path, 'rb').read()
    soup = BeautifulSoup(raw, 'lxml')
    page_norm = norm_url(page_url)
    single = bool(re.fullmatch(r'/\d{4}/\d{2}/\d{2}/[^/]+/?(comment-page-\d+/?)?', page_norm or ''))
    is_page = False
    found = 0
    for el in soup.find_all(id=re.compile(r'^post-\d+$')):
        pid = int(el['id'].split('-')[1])
        found += 1
        title_el = el.find(class_=re.compile(r'(entry-)?title|post-title')) or el.find(['h1', 'h2', 'h3'])
        title = title_el.get_text(' ', strip=True) if title_el else ''
        link = None
        if title_el:
            a = title_el.find('a', href=True) if title_el.name != 'a' else title_el
            if a:
                link = norm_url(a['href'])
        if not link:
            a = el.find('a', rel=lambda r: r and 'bookmark' in r, href=True)
            if a:
                link = norm_url(a['href'])
        if not link and single:
            link = page_norm.split('comment-page')[0]
        if not link and (len(soup.find_all(id=re.compile(r'^post-\d+$'))) == 1):
            link = page_norm  # página estática (about, aviso-legal...)
        content_el = None
        for cls in ('entry-content', 'post-content', 'entry', 'storycontent', 'postentry', 'content'):
            content_el = el.find(class_=re.compile(r'(^|\s)' + cls + r'(\s|$)'))
            if content_el:
                break
        content = clean_content(content_el) if content_el else ''
        # autor
        author = None
        for au in el.find_all(class_=re.compile(r'^(author|vcard|fn)$')):
            a_txt = re.sub(r'^(escrito por|por|by|posted by)\s*', '', au.get_text(' ', strip=True), flags=re.I).strip(' -|')
            if a_txt:
                author = a_txt
                break
        # fecha
        date = None
        ab = el.find('abbr', title=re.compile(r'\d{4}-\d{2}-\d{2}'))
        if ab:
            date = ab['title'][:10]
            datetime_full = ab['title']
        else:
            datetime_full = None
        if not date:
            for cand in el.find_all(class_=re.compile(r'date|time|posted|meta|postmetadata')):
                date = parse_date_text(cand.get_text(' ', strip=True))
                if date:
                    break
        if link:
            m = POST_URL_RE.search(link)
            if m and not date:
                date = f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
        cats, tags = [], []
        for a in el.find_all('a', rel=True, href=True):
            rel = a['rel'] if isinstance(a['rel'], list) else [a['rel']]
            name = a.get_text(' ', strip=True).lstrip('·•»· ').strip()
            href = norm_url(a['href'])
            if 'category' in rel:
                cats.append({'name': name, 'url': href})
            elif 'tag' in rel:
                tags.append({'name': name, 'url': href})
        # Clases WP (category-xxx / tag-xxx) como respaldo
        classes = el.get('class') or []
        cat_slugs = [c[9:] for c in classes if c.startswith('category-')]
        tag_slugs = [c[4:] for c in classes if c.startswith('tag-')]
        if 'page' in classes or 'type-page' in classes:
            is_page = True
        comments = []
        if single or len(soup.find_all(id=re.compile(r'^post-\d+$'))) == 1:
            for li in soup.find_all(id=re.compile(r'^comment-\d+$')):
                if li.find_parent(id=re.compile(r'^comment-\d+$')) and li.name != 'li':
                    continue
                cid = int(li['id'].split('-')[1])
                ca = li.find(class_=re.compile(r'comment-author|fn')) or li.find('cite')
                cauthor = ca.get_text(' ', strip=True) if ca else ''
                cauthor = re.sub(r'\s*(says|dice):?$', '', cauthor, flags=re.I)
                cd = li.find(class_=re.compile(r'comment-meta|commentmetadata|comment-date'))
                cdate = cd.get_text(' ', strip=True) if cd else ''
                body = li.find(class_=re.compile(r'comment-(body|content|text)'))
                if body is None:
                    body = li
                ps = body.find_all('p')
                ctext = ''.join(str(p) for p in ps) if ps else body.get_text(' ', strip=True)
                comments.append({'id': cid, 'author': cauthor, 'date_text': cdate,
                                 'date': parse_date_text(cdate), 'html': ctext})
        truncated = bool(re.search(r'#more-\d+|more-link|seguir leyendo|read more|\[\.\.\.\]|\[&hellip;\]|…\s*$',
                                   content, re.I)) and not single
        key = pid
        add_variant(key, dict(source='html', capture=os.path.basename(path), ts=ts, page=page_norm,
                              single=single, title=title, link=link, content=content, author=author,
                              date=date, datetime=datetime_full, categories=cats, tags=tags,
                              cat_slugs=cat_slugs, tag_slugs=tag_slugs, comments=comments,
                              truncated=truncated, is_page=is_page))
    return found


def process_feed(path, page_url, ts):
    raw = open(path, 'rb').read()
    soup = BeautifulSoup(raw, 'xml')
    n = 0
    for it in soup.find_all(['item', 'entry']):
        guid = it.find(['guid', 'id'])
        gtxt = guid.get_text() if guid else ''
        m = re.search(r'[?&]p=(\d+)', gtxt)
        if not m:
            continue
        pid = int(m.group(1))
        title = html.unescape(it.find('title').get_text()) if it.find('title') else ''
        link_el = it.find('link')
        link = link_el.get('href') or link_el.get_text() if link_el else ''
        link = norm_url(link)
        date = None
        dt_full = None
        pd = it.find(['pubDate', 'published'])
        if pd:
            try:
                if pd.name == 'pubDate':
                    d = parsedate_to_datetime(pd.get_text())
                else:
                    d = datetime.fromisoformat(pd.get_text().replace('Z', '+00:00'))
                dt_full = d.isoformat()
                date = d.date().isoformat()
            except Exception:
                pass
        cr = it.find(['creator', 'name'])
        author = cr.get_text(strip=True) if cr else None
        terms = [c.get_text(strip=True) or c.get('term', '') for c in it.find_all('category')]
        ce = it.find('encoded') or it.find('content')
        content = ce.get_text() if ce else ''
        desc = it.find(['description', 'summary'])
        if not content and desc:
            content = desc.get_text()
        if content:
            frag = BeautifulSoup(content, 'lxml')
            body = frag.body or frag
            content = clean_content(body)
        truncated = not ce or bool(re.search(r'\[\.\.\.\]|\[&#8230;\]|\[…\]', content))
        if '/feed/' in (page_url or '') and re.search(r'/\d{4}/\d{2}/\d{2}/', page_url or ''):
            continue  # feed de comentarios de una entrada
        n += 1
        add_variant(pid, dict(source='feed', capture=os.path.basename(path), ts=ts, page=norm_url(page_url),
                              single=False, title=title, link=link, content=content, author=author,
                              date=date, datetime=dt_full, categories=[{'name': t, 'url': None} for t in terms],
                              tags=[], cat_slugs=[], tag_slugs=[], comments=[], truncated=truncated,
                              feed_terms=terms, is_page=False))
    return n


def main():
    manifest = [json.loads(l) for l in open(os.path.join(RAW, 'manifest.jsonl'), encoding='utf-8')]
    nfiles = 0
    for rec in manifest:
        if not rec.get('ok') or rec['mime'].startswith('image/'):
            continue
        path = os.path.join(CAP, rec['file'])
        if not os.path.exists(path):
            continue
        head = open(path, 'rb').read(400).lower()
        try:
            if b'<rss' in head or b'<feed' in head or b'<?xml' in head and b'<html' not in head:
                process_feed(path, rec['original'], rec['ts'])
            else:
                process_html(path, rec['original'], rec['ts'])
            nfiles += 1
        except Exception as e:
            log.append(f'ERROR {rec["file"]}: {e!r}')

    out = []
    for pid, p in posts.items():
        vs = p['variants']
        # contenido: preferir página individual no truncada; si no, el más largo no truncado; si no, el más largo
        def score(v):
            tl = text_len(v['content'])
            return (tl > 20 or '<img' in (v['content'] or ''), v['single'] and tl > 0, not v['truncated'],
                    v['source'] == 'feed', tl)
        best = max(vs, key=score)
        def first(field):
            for v in sorted(vs, key=score, reverse=True):
                if v.get(field):
                    return v[field]
            return None
        link = None
        for v in sorted(vs, key=score, reverse=True):
            if v.get('link') and POST_URL_RE.search(v['link']):
                link = v['link']; break
        link = link or first('link')
        title = first('title')
        dates = [v['date'] for v in vs if v.get('date')]
        url_date = None
        if link:
            m = POST_URL_RE.search(link)
            if m:
                url_date = f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
        date = url_date or (max(set(dates), key=dates.count) if dates else None)
        dt_full = first('datetime')
        author = None
        authors = [v['author'] for v in vs if v.get('author')]
        if authors:
            author = max(set(authors), key=authors.count)
        catmap = {}
        for v in vs:
            if v['source'] == 'html':
                for c in v['categories']:
                    if c['url']:
                        catmap[c['url'].rstrip('/')] = c['name']
        tagmap = {}
        for v in vs:
            for t in v['tags']:
                if t['url']:
                    tagmap[t['url'].rstrip('/')] = t['name']
        feed_terms = sorted({t for v in vs for t in v.get('feed_terms', [])})
        comments = {}
        for v in vs:
            for c in v['comments']:
                if c['id'] not in comments or len(c['html']) > len(comments[c['id']]['html']):
                    comments[c['id']] = c
        slug = None
        if link:
            m = POST_URL_RE.search(link)
            slug = m.group(4) if m else link.strip('/').split('/')[-1] or None
        is_page = any(v.get('is_page') for v in vs) or (link and not POST_URL_RE.search(link))
        status = 'completo' if (best['single'] or not best['truncated']) else 'extracto'
        if not best['content']:
            status = 'sin texto'
        out.append(dict(
            id=pid, type='page' if is_page else 'post', title=title, slug=slug, link=link,
            date=date, datetime=dt_full, author=author,
            categories=[{'url': u, 'name': n} for u, n in sorted(catmap.items())],
            tags=[{'url': u, 'name': n} for u, n in sorted(tagmap.items())],
            feed_terms=feed_terms,
            content=best['content'], content_status=status,
            content_source=dict(capture=best['capture'], ts=best['ts'], kind=best['source'],
                                single=best['single']),
            comments=sorted(comments.values(), key=lambda c: c['id']),
            n_captures=len(vs),
            captures=sorted({v['capture'] for v in vs}),
        ))
    out.sort(key=lambda p: (p['date'] or '0000', p['id']))
    json.dump(out, open(os.path.join(DATOS, 'posts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for p in out:
        json.dump(p, open(os.path.join(DATOS, 'entradas', f'{p["id"]:05d}.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    open(os.path.join(DATOS, 'extraccion.log'), 'w', encoding='utf-8').write('\n'.join(log))
    from collections import Counter
    print('ficheros', nfiles, 'entradas', len(out), Counter(p['content_status'] for p in out),
          Counter(p['type'] for p in out))
    ds = [p['date'] for p in out if p['date']]
    print('rango', min(ds) if ds else None, max(ds) if ds else None, 'errores', len(log))


main()
