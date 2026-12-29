/* QORI AI · Sonido opcional: una música suave, cuatro efectos y las cuatro voces de QoriBot.
   Qué voz le toca a cada parada se elige en _data/guia.yml ("voces").
   Este archivo y el audio se bajan recién cuando el visitante enciende el sonido (botón de la cabecera, ver qori.js).
   No cambia nada del sitio: solo mira lo que pasa en la página (se abre una tarjeta, arranca la cámara, habla QoriBot) y lo acompaña. */
const VOLUMEN = { musica: .25, pin: .22, card: .4, region: .35, qoribot: .4, shimmer: .35 };
const ESPERA = { pin: .25, card: .15, region: 1.5, shimmer: 1, qoribot: .4 };      // segundos mínimos entre dos iguales
const LAZO = [.25, 77.05];      // la música da la vuelta entre estos segundos; el archivo trae un poco más a cada lado para que no se note

let ctx, musica, suena = false, reloj = 0, voz = null;
const sonidos = {}, comienzo = {}, antes = {}, ahora = () => performance.now() / 1000;
const trae = (n, priority) => fetch(new URL('../audio/' + n + '.m4a?v=3', import.meta.url), { priority }).then(r => { if (!r.ok) throw new Error(n); return r.arrayBuffer(); })
  .then(b => new Promise((si, no) => ctx.decodeAudioData(b, si, no)));

/* Enciende o apaga. El contexto de audio lo crea qori.js dentro del toque del visitante: si no, el teléfono no lo deja sonar. */
export function sonar(contexto, v) {
  suena = v; clearTimeout(reloj);
  if (!ctx) { if (!v) return; ctx = contexto; arma(); }
  if (v) { ctx.resume().catch(() => {}); if (!document.hidden) volumen(VOLUMEN.musica, 2); }
  else { calla(); volumen(0, 1); reloj = setTimeout(() => ctx.suspend(), 1100); }
}
function volumen(v, s, desde) {
  const g = musica.gain, t = ctx.currentTime, a = desde ?? g.value;
  g.cancelScheduledValues(t); g.setValueAtTime(a, t); g.linearRampToValueAtTime(v, t + s);
}
function calla(s = .06) { if (voz) { const t = ctx.currentTime; voz.g.gain.cancelScheduledValues(t); voz.g.gain.setTargetAtTime(0, t, s); voz.f.stop(t + s * 6); voz = null; } }

const vozDe = g => 'qoribot-' + (g.dataset.voz || 1);

/* Al descomprimir, cada navegador deja su propio silencio al inicio: aquí se busca dónde empieza de verdad, para saltarlo al tocar. */
function arranque(b) {
  let pico = 0, desde = b.length;
  const L = [...Array(b.numberOfChannels)].map((_, i) => b.getChannelData(i));
  L.forEach(c => { for (let i = 0; i < c.length; i++) pico = Math.max(pico, Math.abs(c[i])); });
  L.forEach(c => { let i = 0; while (i < desde && Math.abs(c[i]) < pico * .08) i++; desde = Math.min(desde, i); });
  return desde / b.sampleRate;
}

/* Un efecto a la vez: el nuevo apaga con suavidad al anterior. Las cuatro voces (qoribot-1 a qoribot-4) comparten volumen y espera. */
function toca(n) {
  const t = ahora(), tipo = n.split('-')[0];
  if (!suena || !sonidos[n] || document.hidden || ctx.state !== 'running' || t - (antes[tipo] ?? -9) < ESPERA[tipo]) return;
  antes[tipo] = t; calla(tipo === 'qoribot' ? .2 : .06);      // el soplo del viaje se apaga despacio bajo la voz de QoriBot, sin corte
  const f = ctx.createBufferSource(), g = ctx.createGain(), esta = { f, g };
  f.buffer = sonidos[n]; g.gain.setValueAtTime(0, ctx.currentTime); g.gain.linearRampToValueAtTime(VOLUMEN[tipo], ctx.currentTime + .002);
  f.connect(g); g.connect(ctx.destination); f.start(0, comienzo[n]); voz = esta;
  f.onended = () => { if (voz === esta) voz = null; };
}

function arma() {
  musica = ctx.createGain(); musica.gain.value = 0; musica.connect(ctx.destination);
  // Los efectos y las voces que usa esta página, primero y ya descomprimidos en memoria: al tocarlos no se baja ni se prepara nada.
  const voces = [...document.querySelectorAll('.globo')].map(vozDe);
  new Set(['pin', 'card', 'region', 'shimmer', ...voces]).forEach(n => trae('sfx-' + n, 'high').then(b => { comienzo[n] = arranque(b); sonidos[n] = b; }).catch(() => {}));
  trae('qori-musica-loop', 'low').then(b => {
    const f = ctx.createBufferSource(); f.buffer = b; f.loop = true; [f.loopStart, f.loopEnd] = LAZO; f.connect(musica); f.start(0, LAZO[0]);
    if (suena) volumen(VOLUMEN.musica, 2, 0);
  }).catch(() => {});

  // Con la pestaña oculta, silencio; al volver, sigue donde quedó. Si el teléfono cortó el audio (una llamada), el siguiente toque lo recupera (qori.js).
  const duerme = () => { if (!suena) return; if (document.hidden) { calla(); ctx.suspend(); } else { volumen(VOLUMEN.musica, 1, 0); ctx.resume(); } };
  document.addEventListener('visibilitychange', duerme); if (document.hidden) duerme();
  mira();
}

function mira() {
  const raiz = document.documentElement, $ = q => [...document.querySelectorAll(q)];

  /* Todo lo que se abre y se cierra hace el mismo clic suave: la tarjeta de una ciudad, el menú y el Panorama. */
  let carta = '';
  const titulo = () => raiz.classList.contains('carta-abierta') ? document.getElementById('carta-titulo').textContent : '';
  const tarjeta = () => { const c = titulo(); if (c === carta) return; carta = c; toca('card'); };
  carta = titulo();
  const menu = document.getElementById('mobile-nav'), abre = new MutationObserver(() => toca('card'));      // si uno se abre y otro se cierra a la vez, es un solo clic
  [menu, ...$('.accordion-header')].forEach(e => e && abre.observe(e, { attributes: true, attributeFilter: ['class'] }));

  /* Los botones principales de las secciones del medio: la campanita dorada, bajita. Los de WhatsApp y los formularios, en silencio. */
  document.addEventListener('click', e => {
    setTimeout(tarjeta); const b = e.target.closest('a, button'); if (!b || /wa\.me|whatsapp/i.test(b.href || '')) return;
    if (b.matches('.medio .qm-btn, .recursos .btn-oro')) toca('pin');
    else if (b.matches('.menu a') && !menu.classList.contains('open')) toca('card');      // en computadora el menú siempre está abierto: suena al elegir
  }, true);

  /* Viaje: suena en el mismo cuadro en que la cámara arranca hacia otra región (inicio.js avisa por dónde va, de 0 = portada a 3 = Selva).
     Una sola vez por cambio: arrepentirse y volver no lo repite. Con imágenes fijas, suena cuando cambia la imagen. */
  let base = null, hacia = null, parada = 0;
  const rumbo = n => { if (hacia === n) return; hacia = n; if (n) toca('region'); };
  window.QORI_VIAJE = p => {
    const n = Math.round(p), t = ahora();
    if (Math.abs(p - n) < .002) {
      if (base === null) base = n;
      if (n !== base) { rumbo(n); base = n; hacia = null; parada = t; } else if (!parada) parada = t;
      return;
    }
    if (base === null) { base = n; hacia = p > n ? n + 1 : n - 1; }      // se encendió a mitad de un viaje
    if (parada && t - parada > 1.2) hacia = null; parada = 0;
    if (Math.abs(p - base) > 1) base = p > base ? Math.floor(p) : Math.ceil(p);
    rumbo(p > base ? Math.ceil(p) : Math.floor(p));
  };

  /* QoriBot: solo la primera frase de cada parada, apenas aparece su globo, y solo donde el visitante se detiene:
     si la página pasa de largo (un salto del menú, un deslizamiento muy rápido), ahí no habla. */
  let alto = scrollY, cuando = 0, prisa = 0;
  addEventListener('scroll', () => { const t = performance.now(), d = t - cuando; if (d < 4) return; prisa = d < 200 ? Math.abs(scrollY - alto) / d : 0; alto = scrollY; cuando = t; }, { passive: true });
  const dePaso = g => {
    if (performance.now() - cuando < 120 && prisa > 2.5) return true;
    const p = g.closest('.parada'), q = p && p.getBoundingClientRect(); return !!p && (q.top > innerHeight / 2 || q.bottom < innerHeight / 2);
  };
  const abiertos = new Set($('.globo.abierto')), dicho = new Map();
  function habla(g) {
    if (!g.classList.contains('abierto')) { abiertos.delete(g); return; }
    if (abiertos.has(g)) return; abiertos.add(g); if (dePaso(g) || ahora() - (dicho.get(g) ?? -99) < 8) return;
    dicho.set(g, ahora()); toca(vozDe(g));
  }
  const ojo = new MutationObserver(L => new Set(L.map(m => m.target)).forEach(e => { if (e === raiz) tarjeta(); else habla(e); }));
  [raiz, ...$('.globo')].forEach(e => ojo.observe(e, { attributes: true, attributeFilter: ['class'] }));

  /* Tarjetas de Servicios: al poner el ratón encima o llegar con el teclado; en teléfono, al tocarlas. Nunca por bajar la página:
     el ratón quieto no cuenta, aunque la tarjeta pase por debajo. */
  let sobre = null, x = -1, y = -1, dedo = false;
  document.addEventListener('pointerdown', e => { dedo = e.pointerType !== 'mouse'; }, { capture: true, passive: true });
  document.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse' || e.screenX === x && e.screenY === y) return; const quieto = x < 0; x = e.screenX; y = e.screenY;
    const c = e.target.closest && e.target.closest('.lingote'); if (c && c !== sobre && !quieto) toca('shimmer'); sobre = c;
  }, { passive: true });
  $('.lingote').forEach(c => {
    c.addEventListener('click', e => { if (dedo && !e.target.closest('a')) toca('shimmer'); });      // su botón de WhatsApp, en silencio
    c.addEventListener('focusin', e => { if (!c.contains(e.relatedTarget) && e.target.matches(':focus-visible')) toca('shimmer'); });
  });
}
