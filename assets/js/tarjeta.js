/* QORI AI · Tarjeta de cada pin: "Lo que hicimos en [lugar]". Los textos salen de _data/pines.yml.
   En computadora ocupa el sitio de la ficha de la región; en teléfono sube desde abajo y deja libre el botón de WhatsApp.
   Se cierra con la X, con Escape, al tocar fuera o al seguir bajando por la página. No carga video ni imágenes: solo enlaces. */
import { WHATSAPP, VIDEO } from './pines.js';
const NOMBRE = { costa: 'Costa', sierra: 'Sierra', selva: 'Selva' };

export function crearTarjeta({ alElegir, alCerrar }) {
  const raiz = document.documentElement, el = document.createElement('div');
  el.className = 'carta-pin'; el.hidden = true; el.tabIndex = -1; el.setAttribute('role', 'dialog'); el.setAttribute('aria-labelledby', 'carta-titulo');
  el.innerHTML = '<button type="button" class="carta-x" aria-label="Cerrar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button>'
    + '<p class="carta-region"></p><h2 id="carta-titulo"></h2><div class="carta-cerca" role="group" aria-label="Lugares cercanos"></div>'
    + '<p class="carta-pieza"></p><p class="carta-fecha"></p><p class="carta-rotulo">Idea clave</p><p class="carta-idea"></p>'
    + '<a class="carta-video" target="_blank" rel="noopener">Ver video</a><p class="carta-servicio"></p><a class="btn-oro carta-wa" target="_blank" rel="noopener">Escríbenos por WhatsApp</a>';
  const $ = c => el.querySelector('.carta-' + c), icono = document.querySelector('.wa-flotante .ico-wa');
  if (icono) $('wa').prepend(icono.cloneNode(true));
  document.body.appendChild(el);                                     // después de la franja negra y por debajo del botón de WhatsApp
  let abierta = -1, reloj = 0;

  function abrir(i, d, cerca) {
    abierta = i; clearTimeout(reloj); el.classList.remove('lista');
    $('region').textContent = NOMBRE[d.region] || ''; el.querySelector('h2').textContent = 'Lo que hicimos en ' + d.lugar;
    $('pieza').textContent = d.pieza; $('fecha').textContent = d.fecha; $('idea').textContent = d.idea; $('servicio').textContent = d.servicio;
    $('video').href = VIDEO + d.video; $('wa').href = WHATSAPP + '?text=' + encodeURIComponent('Hola, vi el mapa de QORI AI y quiero información sobre ' + d.servicio + '.');
    // Pines tan juntos que un dedo no los separa: se cambia de uno a otro desde la misma tarjeta.
    const c = $('cerca'); c.textContent = ''; c.hidden = !cerca.length;
    const grupo = [{ i, n: d.lugar }].concat(cerca).sort((a, b) => a.i - b.i);
    if (cerca.length) grupo.forEach(q => {
      const b = document.createElement('button'); b.type = 'button'; b.textContent = q.n; if (q.i === i) b.setAttribute('aria-current', 'true'); b.addEventListener('click', () => { if (q.i !== abierta) alElegir(q.i, grupo); }); c.appendChild(b);
    });
    el.hidden = false; el.scrollTop = 0; el.offsetWidth; el.classList.add('abierta'); raiz.classList.add('carta-abierta');
    el.focus({ preventScroll: true });
    // El mismo toque que la abre no puede caer en uno de sus botones, y en teléfono se lleva el foco: se lo devolvemos.
    reloj = setTimeout(() => { el.classList.add('lista'); if (!el.contains(document.activeElement)) el.focus({ preventScroll: true }); }, 320);
  }
  function cerrar(devolver) {
    if (abierta < 0) return; const i = abierta, dentro = el.contains(document.activeElement); abierta = -1;
    el.classList.remove('abierta', 'lista'); raiz.classList.remove('carta-abierta'); clearTimeout(reloj); reloj = setTimeout(() => { el.hidden = true; }, 260);
    alCerrar(i, devolver && (dentro || document.activeElement === document.body)); if (el.contains(document.activeElement)) document.activeElement.blur();
  }
  $('x').addEventListener('click', () => cerrar(true));
  function tecla(e) {
    if (abierta < 0) return;
    if (e.key === 'Escape') { e.stopPropagation(); cerrar(true); }
    else if (e.key === 'Tab' && el.contains(document.activeElement)) {      // el tabulador da la vuelta dentro de la tarjeta
      const L = [...el.querySelectorAll('button, a[href]')].filter(x => x.offsetWidth), k = L.indexOf(document.activeElement), u = L.length - 1;
      if (e.shiftKey ? k <= 0 : k === u) { e.preventDefault(); L[e.shiftKey ? u : 0].focus(); }
    }
  }
  document.addEventListener('keydown', tecla, true);
  return { el, abrir, cerrar, abierta: () => abierta, quitar() { cerrar(false); document.removeEventListener('keydown', tecla, true); clearTimeout(reloj); el.remove(); } };
}
