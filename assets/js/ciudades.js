/* QORI AI · Pines del mapa 3D: la etiqueta con el nombre, el toque que abre su tarjeta y el uso con teclado.
   Los lugares y sus textos están en _data/pines.yml; los pines los dibuja mapa-3d.js y la tarjeta es tarjeta.js.
   En la portada se ven todos; en cada parada, solo los de esa región. */
import { crearTarjeta } from './tarjeta.js?v=1';

export function crearRotulo({ mapa, escena }) {
  const caja = document.createElement('div'); caja.className = 'ciudad'; caja.hidden = true; caja.setAttribute('aria-hidden', 'true'); escena.appendChild(caja);
  const nav = document.querySelector('.nav');
  const raiz = document.documentElement, paradas = [...document.querySelectorAll('.parada')], guia = () => window.QORI_GUIA || {};
  let elegida = -1, juntas = [], texto = '', tacto = false, px = 0, py = 0, bajo = null, ancho = 0, alto = 0;

  // Un pin tapado por una ficha, el menú, un botón, una ventana o QoriBot no responde.
  const tapa = e => !e || !e.closest('#recorrido') || e.closest('a, button, .ficha, .globo');
  function libre(c) {
    if (c.a < .5 || tapa(document.elementFromPoint(c.x, c.y - c.h * .6))) return false;
    const y = c.y - c.h * .6; return !estorbos().some(r => c.x > r.left + 3 && c.x < r.right - 3 && y > r.top + 3 && y < r.bottom - 3);
  }
  // Lo que no se puede tapar: fichas, globos, QoriBot, el botón de WhatsApp y las líneas de texto de la portada.
  function estorbos() {
    const L = [];
    document.querySelectorAll('.carta-pin.abierta, .parada .globo.abierto, .guia, .wa-flotante, .ficha:not(.cerrado), .portada .caja:not(.cerrado) > *').forEach(e => {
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
    if (i < 0) i = tarjeta.abierta();                                // con la tarjeta abierta, su pin sigue marcado
    if (i === elegida && !(i >= 0 && i === tarjeta.abierta() && juntas.length > 1)) return; elegida = i; mapa.marcar(i);
    if (i < 0) { caja.hidden = true; texto = ''; return; }
    const L = mapa.ciudades(), c = L.find(q => q.i === i); if (!c) { caja.hidden = true; texto = ''; return; }
    // Lugares vecinos que en pantalla caen en el mismo pin (Huanchaco y Chan Chan, por ejemplo): se leen los dos.
    juntas = L.filter(q => q.i === i || tarjeta.abierta() < 0 && q.r === c.r && q.a > .5 && Math.hypot(q.x - c.x, q.y - c.y) < 5).sort((a, b) => a.y - b.y).map(q => q.n);
    const t = juntas.join('\n'); if (t !== texto) { texto = t; caja.textContent = ''; juntas.forEach(n => { const s = document.createElement('span'); s.textContent = n; caja.appendChild(s); }); }
    caja.hidden = false; ancho = caja.offsetWidth; alto = caja.offsetHeight; cuadro();
  }
  /* Coloca la etiqueta junto a su pin, dentro de la pantalla y sin tapar textos, globos ni a QoriBot. Se llama en cada cuadro del mapa. */
  function cuadro() {
    coloca(); if (elegida < 0) return null;
    const c = mapa.ciudades().find(q => q.i === elegida), fijo = tacto || elegida === tarjeta.abierta(); if (!c || c.a < .35 || !fijo && !libre(c)) { if (fijo) caja.hidden = true; else elige(-1); return null; }
    if (caja.hidden) { if (!texto) { elegida = -1; elige(c.i); return null; } caja.hidden = false; }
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

  /* ---------- La tarjeta ---------- */
  let donde = 0, alAbrir = 0, origen = -1, leido = [1, 0, 0, 0];                                        // donde: en qué parada está la página
  const tarjeta = crearTarjeta({ alElegir: abre, alCerrar(i, devolver) {
    if (guia().aparta) guia().aparta(false);
    tacto = false; elige(-1); if (devolver) boton(i).focus({ preventScroll: true }); mapa.pedir();
  } });
  function abre(i) {
    const R = mapa.lugares.map((d, k) => d.r === mapa.lugares[i].r ? k : -1).filter(k => k >= 0), j = R.indexOf(i), n = R.length;
    if (tarjeta.abierta() < 0) { alAbrir = donde; origen = i; } tarjeta.abrir(i, mapa.lugares[i], [R[(j + n - 1) % n], R[(j + 1) % n]]); elige(i);
    if (guia().aparta) guia().aparta(true); mapa.pedir();
  }
  const fuera = e => tarjeta.abierta() >= 0 && !tarjeta.el.contains(e) && !e.closest('.globo');      // tocar el globo de QoriBot solo pasa al siguiente
  // Al seguir el viaje, la tarjeta se cierra igual que la ficha de su región.
  // Pasada la mitad del viaje ya cuenta la parada siguiente: los enlaces (/#costa) dejan la página justo en su borde.
  function estado(e) { const i = e.t > .5 ? e.i + 1 : e.i; leido = e.texto; if (donde !== i) { donde = i; sucio = true; } if (tarjeta.abierta() >= 0 && e.texto[alAbrir] < .6) tarjeta.cerrar(false); }
  function baja() { if (tarjeta.abierta() >= 0 && document.getElementById('recorrido').getBoundingClientRect().bottom < innerHeight - 60) tarjeta.cerrar(false); }
  addEventListener('scroll', baja, { passive: true });

  /* ---------- Teclado y lectores de pantalla: cada pin es un botón. Tab entra al grupo y las flechas pasan de pin en pin ---------- */
  const grupos = paradas.map((p, k) => {
    const g = document.createElement('div'); g.className = 'pin-grupo'; g.setAttribute('role', 'group'); g.setAttribute('aria-label', 'Pines del mapa');
    mapa.lugares.forEach((d, i) => {
      if (k && d.r !== k - 1) return; const b = document.createElement('button'); b.type = 'button'; b.className = 'pin-boton'; b.dataset.i = i; b.tabIndex = g.firstChild ? -1 : 0;
      b.setAttribute('aria-label', 'Lo que hicimos en ' + d.lugar); b.setAttribute('aria-haspopup', 'dialog'); g.appendChild(b);
    });
    g.addEventListener('click', e => { const b = e.target.closest('.pin-boton'); if (b) abre(+b.dataset.i); });
    g.addEventListener('keydown', e => {
      const L = [...g.children].filter(b => !b.hidden), j = L.indexOf(e.target), n = { ArrowRight: j + 1, ArrowDown: j + 1, ArrowLeft: j - 1, ArrowUp: j - 1, Home: 0, End: L.length - 1 }[e.key];
      if (n === undefined || j < 0) return; e.preventDefault(); L[(n + L.length) % L.length].focus({ preventScroll: true });
    });
    g.addEventListener('focusin', e => {
      [...g.children].forEach(b => { b.tabIndex = b === e.target ? 0 : -1; }); if (!e.target.matches(':focus-visible')) return;
      if (donde !== k || leido[k] < .6) k ? p.scrollIntoView() : scrollTo(0, 0);      // si la página está en otra región, o entre dos, primero lleva a la suya
      tacto = true; elige(+e.target.dataset.i); sucio = true; mapa.pedir();
    });
    g.addEventListener('focusout', () => { if (tarjeta.abierta() < 0) { tacto = false; elige(-1); } });
    (p.querySelector('.fija') || p).appendChild(g); return g;
  });
  // Al cerrar, el foco vuelve al pin de la tarjeta; si ahí no se ve, al que la abrió.
  function boton(i) { const g = grupos[donde], b = k => g.querySelector(`[data-i="${k}"]:not([hidden])`); return b(i) || b(origen) || g.querySelector('.pin-boton:not([hidden])') || g.firstChild; }
  let sucio = true, antes = -1;
  function coloca() {                                                // los botones invisibles siguen a su pin; se acomodan cuando el mapa se detiene
    const p = mapa.progreso(); if (p !== antes) { antes = p; sucio = true; mapa.pedir(); return; } if (!sucio && !grupos[donde].contains(document.activeElement)) return;
    sucio = false; const y0 = escena.getBoundingClientRect().top;
    const G = grupos[donde], todos = [...G.children], ve = {};
    mapa.ciudades().forEach(c => { ve[c.i] = c.a > .35; const b = G.querySelector(`[data-i="${c.i}"]`); if (b) b.style.transform = `translate(${(c.x - 16).toFixed(1)}px,${(c.y - c.h * .6 - 16 + y0).toFixed(1)}px)`; });
    grupos.forEach(g => g.classList.toggle('aqui', g === G)); if (leido[donde] < .6) return;
    // Los que aquí no se ven (lejos, en la bruma) se saltan: están en la portada y en las flechas de la tarjeta.
    const si = todos.filter(b => ve[b.dataset.i]); if (!si.length) return; const mudo = document.activeElement;
    if (todos.includes(mudo) && !si.includes(mudo)) { si[0].hidden = false; si[0].focus({ preventScroll: true }); }
    todos.forEach(b => { b.hidden = !si.includes(b); }); if (!si.some(b => b.tabIndex === 0)) si[0].tabIndex = 0;
  }

  /* ---------- Puntero y dedo ---------- */
  let pide = 0, tipo = 'mouse'; const viva = () => escena.classList.contains('viva');
  const alMover = e => {
    if (e.pointerType !== 'mouse') return; px = e.clientX; py = e.clientY; bajo = e.target; tacto = false;
    if (!pide) pide = requestAnimationFrame(() => { pide = 0; if (viva()) { const i = tapa(bajo) ? -1 : busca(px, py, 17); raiz.classList.toggle('sobre-pin', i >= 0); elige(i); mapa.pedir(); } });
  };
  const alBajar = e => { tipo = e.pointerType; if (tipo !== 'mouse') { px = e.clientX; py = e.clientY; } };
  const alSoltar = e => {                                            // un toque corto; si el dedo se desliza, es para bajar por la página
    if (e.pointerType === 'mouse' || !viva() || Math.hypot(e.clientX - px, e.clientY - py) > 10) return;
    const i = tapa(e.target) ? -1 : busca(px, py, 26); if (i >= 0) abre(i); else if (fuera(e.target)) tarjeta.cerrar(true);
  };
  const alHacerClic = e => {
    if (tipo !== 'mouse' || !e.detail || !viva()) return;            // con el dedo ya lo resolvió alSoltar; con el teclado, el botón del pin
    const i = tapa(e.target) ? -1 : busca(e.clientX, e.clientY, 17); if (i >= 0) abre(i); else if (fuera(e.target)) tarjeta.cerrar(true);
  };
  document.addEventListener('pointermove', alMover, { passive: true }); document.addEventListener('pointerdown', alBajar, { passive: true });
  document.addEventListener('pointerup', alSoltar, { passive: true }); document.addEventListener('click', alHacerClic);
  return { cuadro, estado, quitar() {
    document.removeEventListener('pointermove', alMover); document.removeEventListener('pointerdown', alBajar); document.removeEventListener('pointerup', alSoltar); document.removeEventListener('click', alHacerClic); removeEventListener('scroll', baja);
    tarjeta.quitar(); elige(-1); raiz.classList.remove('sobre-pin'); caja.remove(); grupos.forEach(g => g.remove());
  } };
}
