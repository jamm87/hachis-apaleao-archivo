// Fuente: scripts/plantilla/blog.js. Sin dependencias; funciona también abriendo web/index.html con doble clic.
(function () {
  'use strict';
  var RAIZ = document.currentScript.src.replace(/blog\.js.*$/, '');

  // --- Entrada al azar (ENTRADAS viene de entradas.js) ---
  document.querySelectorAll('[data-azar]').forEach(function (b) {
    b.hidden = false;
    b.addEventListener('click', function () {
      var aqui = decodeURIComponent(location.pathname.split('/').pop());
      var otras = ENTRADAS.filter(function (f) { return f !== aqui; });
      location.href = RAIZ + 'entradas/' + otras[Math.floor(Math.random() * otras.length)];
    });
  });

  var BAY = [[0]];
  while (BAY.length < 8) {
    var n = BAY.length, o = [];
    for (var by = 0; by < n * 2; by++) { o.push([]); for (var bx = 0; bx < n * 2; bx++) o[by].push(4 * BAY[by % n][bx % n] + [[0, 2], [3, 1]][by < n ? 0 : 1][bx < n ? 0 : 1]); }
    BAY = o;
  }

  // --- Campo tramado: ondas lentas + el puntero, a 1 bit con una matriz de Bayer de 8x8 ---
  var cv = document.querySelector('.campo canvas');
  if (cv) {
    var g = cv.getContext('2d'), quieto = matchMedia('(prefers-reduced-motion: reduce)'), PX = 4, t = 0, id = 0, mx = -99, my = -99, visible = true;
    var pinta = function () {
      var W = Math.ceil(cv.clientWidth / PX), H = Math.ceil(cv.clientHeight / PX);
      if (!W || !H) return;
      if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
      var im = g.createImageData(W, H), d = im.data;
      for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) {
        var v = y / H, w = Math.sin(x * 0.045 + t) + Math.sin(y * 0.09 - t * 0.7 + Math.sin(x * 0.03 + t * 0.5) * 2) + Math.sin((x + y) * 0.035 - t * 0.6);
        var k = 0.62 - v * 0.75 + (w * 0.15 + Math.max(0, 1 - Math.hypot(x - mx, y - my) * PX / 170) * 0.55) * (1 - v);
        if (k > (BAY[y % 8][x % 8] + 0.5) / 64) { var i = (y * W + x) * 4; d[i] = 30; d[i + 1] = 78; d[i + 2] = 68; d[i + 3] = 255; }
      }
      g.putImageData(im, 0, 0);
    };
    var marcha = function () {
      clearInterval(id); pinta();
      if (!quieto.matches && visible && !document.hidden) id = setInterval(function () { t += 0.045; pinta(); }, 80);
    };
    new ResizeObserver(pinta).observe(cv);
    new IntersectionObserver(function (e) { visible = e[0].isIntersecting; marcha(); }).observe(cv);
    document.addEventListener('visibilitychange', marcha);
    quieto.addEventListener('change', marcha);
    document.addEventListener('pointermove', function (e) {
      if (quieto.matches) return;
      var b = cv.getBoundingClientRect(); mx = (e.clientX - b.left) / PX; my = (e.clientY - b.top) / PX;
    });
  }

  // --- H.A. Recs.: el mismo campo, bajo el disco que se señala ---
  var discos = document.querySelectorAll('.discos a');
  if (discos.length) {
    var halo = document.createElement('canvas'), hg = halo.getContext('2d'), calma = matchMedia('(prefers-reduced-motion: reduce)');
    var ht = 0, reloj = 0, hx = -99, hy = -99;
    halo.className = 'halo'; halo.setAttribute('aria-hidden', 'true');
    var trama = function () {
      var W = Math.ceil(halo.clientWidth / 4), H = Math.ceil(halo.clientHeight / 4);
      if (!W || !H) return;
      if (halo.width !== W || halo.height !== H) { halo.width = W; halo.height = H; }
      var im = hg.createImageData(W, H), d = im.data;
      for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) {
        var w = Math.sin(x * 0.09 + ht) + Math.sin(y * 0.11 - ht * 0.7 + Math.sin(x * 0.06 + ht * 0.5) * 2) + Math.sin((x + y) * 0.07 - ht * 0.6);
        var borde = Math.min(1, Math.min(x, y, W - 1 - x, H - 1 - y) / 12);
        var k = (0.55 + w * 0.15 + Math.max(0, 1 - Math.hypot(x - hx, y - hy) * 4 / 170) * 0.45) * borde;
        if (k > (BAY[y % 8][x % 8] + 0.5) / 64) { var i = (y * W + x) * 4; d[i] = 30; d[i + 1] = 78; d[i + 2] = 68; d[i + 3] = 255; }
      }
      hg.putImageData(im, 0, 0);
    };
    var apaga = function () { clearInterval(reloj); halo.remove(); hx = hy = -99; };
    var enciende = function (a) {
      clearInterval(reloj); a.appendChild(halo); trama();
      if (!calma.matches) reloj = setInterval(function () { ht += 0.09; trama(); }, 80);
    };
    discos.forEach(function (a) {
      a.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') enciende(a); });
      a.addEventListener('pointermove', function (e) {
        if (calma.matches || halo.parentNode !== a) return;
        var b = halo.getBoundingClientRect(); hx = (e.clientX - b.left) / 4; hy = (e.clientY - b.top) / 4;
      });
      a.addEventListener('pointerleave', apaga);
      a.addEventListener('focus', function () { if (a.matches(':focus-visible')) enciende(a); });
      a.addEventListener('blur', apaga);
    });
  }

  // --- Portada: gráfica, buscador y ficha ---
  var lista = document.getElementById('entradas');
  if (!lista) return;
  var MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  var llano = function (s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); };
  var filas = [].slice.call(lista.tBodies[0].rows).map(function (tr) { return { tr: tr, f: tr.dataset.f, s: llano(tr.textContent), a: tr.querySelector('a') }; });
  var q = document.getElementById('buscar'), cab = document.getElementById('cabecera'), botones = [].slice.call(document.querySelectorAll('[data-filtro]'));
  var ventana = document.querySelector('.ventana'), ficha = document.getElementById('ficha'), filtro, sel;

  function elige(r) {
    if (!r || r === sel) return;
    if (sel) sel.tr.classList.remove('sel');
    sel = r; r.tr.classList.add('sel');
    var c = r.tr.cells, medio = ficha.querySelector('.medio'), m;
    medio.textContent = '';
    if (r.tr.dataset.img) { m = new Image(); m.src = r.tr.dataset.img; m.alt = 'Imagen de la entrada'; }
    else { m = document.createElement('div'); m.className = 'tesela'; m.appendChild(document.createElement('span')).textContent = c[0].textContent; }
    medio.appendChild(m);
    ficha.querySelector('h2').textContent = r.a.textContent;
    ficha.querySelector('p').textContent = [c[0], c[2], c[3]].map(function (x) { return x.textContent; }).filter(function (x) { return x !== '—'; }).join(' · ');
    ficha.querySelector('a').href = r.a.href;
  }
  function filtra(mueve) {
    var b = llano(q.value.trim()), n = 0, primera, conImagen;
    filas.forEach(function (r) {
      var si = b ? r.s.indexOf(b) >= 0 : r.f.indexOf(filtro) === 0;
      r.tr.hidden = !si;
      if (si) { n++; primera = primera || r; if (!conImagen && r.tr.dataset.img) conImagen = r; }
    });
    botones.forEach(function (x) { x.setAttribute('aria-pressed', !b && x.dataset.filtro.indexOf(filtro) === 0); });
    cab.textContent = (b ? 'Búsqueda' : filtro.length === 4 ? filtro : MES[+filtro.slice(5) - 1] + ' ' + filtro.slice(0, 4)) + ' / ' + n;
    document.getElementById('vacio').hidden = n > 0;
    if (mueve) { ventana.scrollTop = 0; elige(conImagen || primera); }
  }
  function pon(f) { filtro = f; q.value = ''; filtra(true); }
  botones.forEach(function (b) {
    b.addEventListener('click', function () { pon(b.dataset.filtro); history.replaceState(null, '', '#' + filtro); });
  });
  q.addEventListener('input', function () { filtra(true); });
  function apunta(e) { var tr = e.target.closest('tbody tr'); if (tr) elige(filas[tr.sectionRowIndex]); }
  lista.addEventListener('pointerover', function (e) { if (e.pointerType === 'mouse') apunta(e); });
  lista.addEventListener('focusin', apunta);
  function inicio() {
    var h = location.hash.slice(1);
    pon(botones.some(function (b) { return b.dataset.filtro === h; }) ? h : lista.dataset.inicio);
  }
  addEventListener('hashchange', inicio);
  ficha.hidden = q.hidden = false;
  inicio();
  if (filtro === lista.dataset.inicio) elige(filas.filter(function (r) { return r.tr.dataset.destacada; })[0]);
  var act = document.querySelector('.anyo>[aria-pressed=true]') || document.querySelector('.meses [aria-pressed=true]'), gr = document.querySelector('.grafica');
  if (act) gr.scrollLeft = act.getBoundingClientRect().left - gr.getBoundingClientRect().left;
})();
