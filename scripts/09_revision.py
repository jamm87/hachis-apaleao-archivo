# Página para revisar a mano las resubidas candidatas -> web/revision-resubidas.html
# Se marca un candidato por elemento (o ninguno) y el botón "Descargar selección" genera resubidas_aprobadas.json,
# que se copia a datos/ y se aplica volviendo a ejecutar 04_web.py.
# Uso: python -I 09_revision.py <carpeta Recuperado Wayback>
import json, os, re, sys, html

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'datos')
WEB = os.path.join(ROOT, 'web')
res = json.load(open(os.path.join(D, 'resubidas.json'), encoding='utf-8'))
perd = {x['clave']: x for x in json.load(open(os.path.join(D, 'medios_perdidos.json'), encoding='utf-8'))}
apr_f = os.path.join(D, 'resubidas_aprobadas.json')
aprobadas = json.load(open(apr_f, encoding='utf-8')) if os.path.exists(apr_f) else {}
files = {f.split('-')[0].lstrip('0'): f for f in os.listdir(os.path.join(WEB, 'entradas'))}
e = html.escape
NOMBRE = {'youtube': 'YouTube', 'soundcloud': 'SoundCloud', 'mixcloud': 'Mixcloud', 'vimeo': 'Vimeo'}

items = []
for k, v in res.items():
    x = perd.get(k)
    if not x:
        continue
    ent = v['entradas'][0]
    ctx = (x['contexto'][0] if x['contexto'] else '').split(' || ')
    items.append({
        'clave': k, 'servicio': NOMBRE.get(v['servicio'], 'Flash · ' + v['servicio']), 'tipo': v['tipo'],
        'entrada': ent['titulo'], 'fecha': ent['fecha'], 'file': files.get(str(ent['id'])),
        'titulo_original': v.get('titulo_original') if v.get('titulo_original_fuente') == 'wayback' else None,
        'sc_pagina': v.get('sc_pagina'), 'consulta': v.get('consulta'),
        'texto_enlace': ctx[0] if len(ctx) > 1 else None, 'contexto': ctx[-1][-260:],
        'urls': x.get('urls_bloque') or [], 'candidatos': v.get('candidatos') or [],
    })
items.sort(key=lambda i: (i['fecha'] or '', i['clave']))
con = sum(1 for i in items if i['candidatos'])
probables = sum(1 for i in items if i['candidatos'] and i['candidatos'][0]['parecido'] >= 0.75)

page = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Revisión de resubidas — Hachís Apaleao</title><link rel="stylesheet" href="estilo.css">
<style>
:root{{--fg:#1d1d1f;--muted:#6b6b70;--bg:#faf9f6;--card:#fff;--acc:#b3261e;--line:#e4e2dc;color-scheme:light}}
.item{{background:var(--card);border:1px solid var(--line);padding:16px 20px;margin:16px 0}}
.item h3{{font:700 16px Helvetica,Arial,sans-serif;margin:0 0 4px}}
.item .m{{font:12px Helvetica,Arial,sans-serif;color:var(--muted)}}
.item .ctx{{font:13px Georgia,serif;color:#555;border-left:3px solid var(--line);padding:2px 10px;margin:8px 0}}
.cand{{display:flex;gap:10px;align-items:flex-start;font:14px Helvetica,Arial,sans-serif;padding:6px 0;border-top:1px dotted var(--line)}}
.cand .t{{flex:1}}.cand .s{{font-size:12px;color:var(--muted)}}
.cand.top .t b{{background:#e8f3e1;padding:0 3px}}
.cand button,.barra button{{font:12px Helvetica,Arial,sans-serif;cursor:pointer}}
.cand .emb{{width:100%}}
.barra{{position:sticky;top:0;background:#fffbe9;border:1px solid #ecd9a0;padding:8px 12px;font:14px Helvetica,Arial,sans-serif;z-index:5;display:flex;gap:12px;flex-wrap:wrap;align-items:center}}
.elegido{{outline:2px solid #6aa84f}}
.nota-sc{{font:12px Helvetica,Arial,sans-serif;background:#eef4fb;border:1px solid #c9dcf0;padding:4px 8px;margin:6px 0}}
</style></head>
<body><header class="site"><div class="in"><h1><a href="index.html">Hachís Apaleao</a></h1>
<span class="tag-archivo">Revisión de resubidas de vídeos y audios perdidos</span></div></header>
<main>
<p>Hay {len(items)} vídeos, audios y reproductores Flash que ya no existen. Para {con} se encontraron posibles resubidas
en YouTube o Mixcloud; en {probables} el primer resultado coincide bastante con lo buscado (resaltado en verde).
Aparecen marcadas las {len(aprobadas)} resubidas que ya están aplicadas a la web. Para cambiar algo,
escucha o mira el candidato («cargar») y marca el que sea la misma pieza, o «ninguno». La selección se guarda en este navegador.</p>
<p>Al terminar, pulsa «Descargar selección», guarda <code>resubidas_aprobadas.json</code> en la carpeta <code>datos</code>
y vuelve a generar la web (o pídeselo a Claude).</p>
<div class="barra"><span id="cuenta"></span>
<label><input type="checkbox" id="solo"> solo con candidatos</label>
<button id="bajar">Descargar selección</button><button id="borrar">Borrar selección</button></div>
<div id="lista"></div>
</main>
<script>
const ITEMS = {json.dumps(items, ensure_ascii=False)};
const INICIAL = {json.dumps(aprobadas, ensure_ascii=False)};
const KEY = 'hachis-resubidas';
let sel = JSON.parse(localStorage.getItem(KEY) || 'null') || INICIAL;
const esc = s => (s ?? '').toString().replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c]);
function emb(url) {{
  const m = url.match(/[?&]v=([\\w-]{{11}})/);
  if (m) return `<div class="embed video"><iframe src="https://www.youtube-nocookie.com/embed/${{m[1]}}" allow="encrypted-media; fullscreen" allowfullscreen></iframe></div>`;
  if (url.includes('mixcloud.com')) return `<div class="embed audio"><iframe height="120" src="https://www.mixcloud.com/widget/iframe/?hide_cover=1&feed=${{encodeURIComponent(new URL(url).pathname)}}"></iframe></div>`;
  return '';
}}
function render() {{
  const solo = document.getElementById('solo').checked;
  const out = [];
  ITEMS.forEach((it, n) => {{
    if (solo && !it.candidatos.length) return;
    const elegido = sel[it.clave]?.url;
    let h = `<div class="item${{elegido ? ' elegido' : ''}}" id="i${{n}}"><h3>${{esc(it.servicio)}} · ${{esc(it.tipo)}}</h3>
      <div class="m">${{esc(it.fecha)}} · entrada: ${{it.file ? `<a href="entradas/${{esc(it.file)}}">${{esc(it.entrada)}}</a>` : esc(it.entrada)}}
      ${{it.clave.startsWith('http') ? ` · <a href="${{esc(it.clave)}}">dirección original</a>` : ''}}</div>`;
    if (it.titulo_original) h += `<div class="m">Título original (Wayback Machine): <b>${{esc(it.titulo_original)}}</b></div>`;
    if (it.texto_enlace) h += `<div class="m">Texto del enlace: <b>${{esc(it.texto_enlace)}}</b></div>`;
    if (it.contexto) h += `<div class="ctx">…${{esc(it.contexto)}}</div>`;
    if (it.sc_pagina === 'existe') h += `<div class="nota-sc">La página de SoundCloud sigue respondiendo: puede que el original aún funcione en la web.</div>`;
    h += `<div class="m">Búsqueda: ${{it.consulta ? '«' + esc(it.consulta) + '»' : '(no se buscó: no hay datos suficientes)'}}</div>`;
    it.candidatos.forEach((c, j) => {{
      const top = j === 0 && c.parecido >= 0.75;
      h += `<div class="cand${{top ? ' top' : ''}}"><input type="radio" name="r${{n}}" data-n="${{n}}" data-j="${{j}}" ${{elegido === c.url ? 'checked' : ''}}>
        <div class="t"><b>${{esc(c.titulo)}}</b> <span class="s">· ${{esc(c.servicio)}} · ${{esc(c.canal)}} · ${{esc(c.duracion || '')}} ${{c.publicado ? '· ' + esc(c.publicado) : ''}} · parecido ${{c.parecido}}</span>
        <a class="s" href="${{esc(c.url)}}" target="_blank" rel="noopener">abrir</a> <button data-load="${{n}}-${{j}}">cargar</button><div class="emb" id="e${{n}}-${{j}}"></div></div></div>`;
    }});
    if (it.candidatos.length) h += `<div class="cand"><input type="radio" name="r${{n}}" data-n="${{n}}" data-j="-1" ${{elegido ? '' : 'checked'}}><div class="t">ninguno</div></div>`;
    out.push(h + '</div>');
  }});
  document.getElementById('lista').innerHTML = out.join('');
  document.getElementById('cuenta').textContent = Object.keys(sel).length + ' resubidas marcadas';
}}
document.addEventListener('change', ev => {{
  const t = ev.target;
  if (t.id === 'solo') return render();
  if (t.dataset.n === undefined) return;
  const it = ITEMS[+t.dataset.n], j = +t.dataset.j;
  if (j < 0) delete sel[it.clave];
  else {{ const c = it.candidatos[j]; sel[it.clave] = {{url: c.url, titulo: c.titulo, canal: c.canal}}; }}
  localStorage.setItem(KEY, JSON.stringify(sel));
  document.getElementById('i' + t.dataset.n).classList.toggle('elegido', j >= 0);
  document.getElementById('cuenta').textContent = Object.keys(sel).length + ' resubidas marcadas';
}});
document.addEventListener('click', ev => {{
  const b = ev.target.dataset?.load; if (!b) return;
  const [n, j] = b.split('-').map(Number);
  document.getElementById('e' + b).innerHTML = emb(ITEMS[n].candidatos[j].url);
}});
document.getElementById('bajar').onclick = () => {{
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(sel, null, 1)], {{type: 'application/json'}}));
  a.download = 'resubidas_aprobadas.json'; a.click();
}};
document.getElementById('borrar').onclick = () => {{ if (confirm('¿Borrar toda la selección?')) {{ sel = {{}}; localStorage.removeItem(KEY); render(); }} }};
render();
</script></body></html>"""
open(os.path.join(WEB, 'revision-resubidas.html'), 'w', encoding='utf-8').write(page)
print(len(items), 'elementos;', con, 'con candidatos;', probables, 'probables')
