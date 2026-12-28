/* QORI AI · Ciudades y lugares del mapa 3D.
   Para agregar, quitar o corregir un lugar: [nombre tal como se lee, latitud, longitud, altura del terreno en metros].
   Los pines los dibuja mapa-3d.js; aquí está la etiqueta con el nombre: al pasar el puntero en computadora, al tocar en teléfono.
   En la portada se ven todos; en cada parada, solo los de esa región. */
export const CIUDADES = {
  costa: [
    ['Punta Sal', -3.98, -80.98, 19],
    ['Máncora', -4.10, -81.05, 31],
    ['Lobitos', -4.46, -81.28, 19],
    ['Puerto Pizarro', -3.51, -80.39, 8],
    ['Pimentel', -6.84, -79.93, 5],
    ['Puerto Malabrigo (Chicama)', -7.70, -79.44, 12],
    ['Huanchaco', -8.08, -79.12, 22],
    ['Chan Chan', -8.11, -79.07, 26],
    ['Caral', -10.89, -77.52, 506],
    ['Lima', -12.05, -77.04, 142],
    ['Pachacamac', -12.26, -76.90, 30],
    ['Cerro Azul', -13.03, -76.48, 16],
    ['El Carmen, Chincha', -13.50, -76.06, 178],
    ['Paracas', -13.84, -76.25, 29],
    ['Huacachina', -14.09, -75.76, 460],
    ['Líneas de Nasca', -14.74, -75.13, 448]
  ],
  sierra: [
    ['Cajamarca', -7.16, -78.50, 2834],
    ['Pataz', -7.78, -77.59, 2881],
    ['Huaraz y Cordillera Blanca', -9.53, -77.53, 3405],
    ['Chavín de Huántar', -9.59, -77.18, 3739],
    ['Huancayo y Valle del Mantaro', -12.07, -75.21, 3285],
    ['Ayacucho', -13.16, -74.22, 2895],
    ['Pampa de Quinua', -13.05, -74.13, 3347],
    ['Cusco', -13.53, -71.97, 3581],
    ['Machu Picchu', -13.16, -72.55, 2553],
    ['Vinicunca', -13.87, -71.30, 4738],
    ['Cañón del Colca (Chivay)', -15.64, -71.60, 3989],
    ['Arequipa y el Misti', -16.40, -71.54, 2412],
    ['Puno y Lago Titicaca', -15.84, -70.02, 3949]
  ],
  selva: [
    ['Kuélap', -6.42, -77.92, 2564],
    ['Moyobamba', -6.03, -76.97, 911],
    ['Tarapoto (Ahuashiyacu)', -6.47, -76.33, 587],
    ['Tingo María', -9.30, -76.00, 828],
    ['Chanchamayo (La Merced)', -11.05, -75.33, 1192],
    ['Villa Rica y Oxapampa', -10.66, -75.33, 2233],
    ['Tambopata (Puerto Maldonado)', -12.59, -69.19, 199],
    ['Iquitos', -3.75, -73.25, 87]
  ]
};

export function crearRotulo({ mapa, escena }) {
  const caja = document.createElement('div'); caja.className = 'ciudad'; caja.hidden = true; caja.setAttribute('aria-hidden', 'true'); escena.appendChild(caja);
  const nav = document.querySelector('.nav');
  let elegida = -1, juntas = [], texto = '', tacto = false, px = 0, py = 0, bajo = null, ancho = 0, alto = 0;

  // Un pin tapado por una ficha, el menú, un botón, una ventana o QoriBot no responde.
  const tapa = e => !e || !e.closest('#recorrido') || e.closest('a, button, .ficha');
  function libre(c) {
    if (c.a < .5 || tapa(document.elementFromPoint(c.x, c.y - c.h * .6))) return false;
    const y = c.y - c.h * .6; return !estorbos().some(r => c.x > r.left + 3 && c.x < r.right - 3 && y > r.top + 3 && y < r.bottom - 3);
  }
  // Lo que no se puede tapar: fichas, globos, QoriBot, el botón de WhatsApp y las líneas de texto de la portada.
  function estorbos() {
    const L = [];
    document.querySelectorAll('.parada .globo.abierto, .guia, .wa-flotante, .ficha:not(.cerrado), .portada .caja:not(.cerrado) > *').forEach(e => {
      if (getComputedStyle(e).visibility === 'hidden') return;
      if (/^(H1|P)$/.test(e.tagName) && !e.classList.contains('globo')) { const g = document.createRange(); g.selectNodeContents(e); L.push(...g.getClientRects()); } else L.push(e.getBoundingClientRect());
    });
    return L.filter(q => q.width && q.bottom > 0 && q.top < innerHeight);
  }
  function busca(x, y, radio) {
    let mejor = -1, d = radio; const L = mapa.ciudades();
    for (const c of L) { const q = Math.hypot(c.x - x, c.y - c.h * .6 - y); if (q < d && libre(c)) { d = q; mejor = c.i; } }
    return mejor;
  }
  function elige(i) {
    if (i === elegida) return; elegida = i; mapa.marcar(i);
    if (i < 0) { caja.hidden = true; texto = ''; return; }
    const L = mapa.ciudades(), c = L.find(q => q.i === i);
    // Lugares vecinos que en pantalla caen en el mismo pin (Huanchaco y Chan Chan, por ejemplo): se leen los dos.
    juntas = L.filter(q => q.i === i || q.r === c.r && q.a > .5 && Math.hypot(q.x - c.x, q.y - c.y) < 5).sort((a, b) => a.y - b.y).map(q => q.n);
    const t = juntas.join('\n'); if (t !== texto) { texto = t; caja.textContent = ''; juntas.forEach(n => { const s = document.createElement('span'); s.textContent = n; caja.appendChild(s); }); }
    caja.hidden = false; ancho = caja.offsetWidth; alto = caja.offsetHeight; cuadro();
  }
  /* Coloca la etiqueta junto a su pin, dentro de la pantalla y sin tapar textos, globos ni a QoriBot. Se llama en cada cuadro del mapa. */
  function cuadro() {
    if (elegida < 0) return null;
    const c = mapa.ciudades().find(q => q.i === elegida); if (!c || c.a < .35 || !tacto && !libre(c)) { elige(-1); return null; }
    const E = estorbos(), W = innerWidth, techo = nav.getBoundingClientRect().bottom + 6, m = c.h * .5 + 6, y1 = c.y - c.h - 8 - alto, y2 = c.y - c.h * .6 - alto / 2, y3 = c.y + 8;
    const sitios = [[c.x - ancho / 2, y1], [c.x + m, y2], [c.x - m - ancho, y2], [c.x - ancho / 2, y3], [c.x, y1], [c.x - ancho, y1], [c.x, y3], [c.x - ancho, y3]];
    let mejor = null, menos = 1e9;                                   // el primer sitio libre; si no hay, el que menos tapa
    sitios.forEach(([x, y], k) => {
      x = Math.min(Math.max(x, 8), W - ancho - 8); let malo = k * .5 + Math.max(0, techo - y) * ancho + Math.max(0, y + alto - innerHeight + 8) * ancho;
      E.concat({ left: c.x - c.h * .4, right: c.x + c.h * .4, top: c.y - c.h, bottom: c.y }).forEach(r => { malo += Math.max(0, Math.min(x + ancho + 4, r.right) - Math.max(x - 4, r.left)) * Math.max(0, Math.min(y + alto + 3, r.bottom) - Math.max(y - 3, r.top)); });
      if (malo < menos) { menos = malo; mejor = [x, y]; }
    });
    const [x, y] = mejor;
    caja.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    return { left: x, right: x + ancho, top: y, bottom: y + alto };
  }

  let pide = 0;
  document.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return; px = e.clientX; py = e.clientY; bajo = e.target; tacto = false;
    if (!pide) pide = requestAnimationFrame(() => { pide = 0; if (escena.classList.contains('viva')) { elige(tapa(bajo) ? -1 : busca(px, py, 17)); mapa.pedir(); } });
  }, { passive: true });
  document.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') { px = e.clientX; py = e.clientY; } }, { passive: true });
  document.addEventListener('pointerup', e => {                          // un toque corto; si el dedo se desliza, es para bajar por la página
    if (e.pointerType === 'mouse' || !escena.classList.contains('viva') || Math.hypot(e.clientX - px, e.clientY - py) > 10) return;
    tacto = true; elige(tapa(e.target) ? -1 : busca(px, py, 26)); mapa.pedir();
  }, { passive: true });
  return { cuadro, quitar() { elige(-1); caja.remove(); } };
}
