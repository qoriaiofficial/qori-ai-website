/* QORI AI: QoriBot, el guía del viaje. Camina por el suelo (nunca vuela): sale de escena de lado cuando
   la cámara viaja y entra caminando en la parada siguiente. Dónde está depende solo del avance de la página
   (lo manda inicio.js), así que al subir vuelve por el mismo camino.
   En 3D está vivo: respira, sigue el puntero o el dedo con la cabeza y los ojos, saluda si pasas encima (o lo
   tocas), habla mientras su globo está abierto y al final señala el botón de WhatsApp. No tiene sonido.
   Imagen fija, de frente: "reducir movimiento", ahorro de datos y teléfonos o equipos lentos. */
(function () {
    'use strict';
    var guia = document.getElementById('qoribot-guia'); if (!guia) return;
    var paradas = Array.prototype.slice.call(document.querySelectorAll('.parada')), globos = paradas.map(function (p) { return p.querySelector('.globo'); });
    var cierre = document.querySelector('.cierre-guia'), cierreFoto = cierre && cierre.querySelector('.guia-cuerpo'), boton = document.querySelector('#cierre .btn-oro');
    var sitio = [], ancho = 1, W = 1, H = 1, suelo = 34, vertical = false, bot = null, abierto = -1, visible = false;
    var calmado = document.documentElement.classList.contains('sin-movimiento');
    var apoyo = paradas.map(function (p) { return p.querySelector('h1, .ficha'); }), textos = paradas.map(function (p) { return p.querySelector('.caja, .ficha'); });

    function medir() {
        W = window.innerWidth; H = window.innerHeight; vertical = W / H <= .9;
        ancho = guia.offsetWidth; suelo = parseFloat(getComputedStyle(guia).getPropertyValue('--suelo')) || 34;
        sitio = paradas.map(function (p, i) {
            if (!vertical) return { x: i ? textos[i].getBoundingClientRect().right + 34 : Math.max(24, (W - 1180) / 2 + 24) + 470 };
            return { x: i ? W - ancho - 22 : 14 };
        });
        cambia = true;
    }
    function curva(x) { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); }

    window.QORI_GUIA = { medir: medir, cuadro: function (e, dt, fijo) {
        if (!sitio.length) medir();
        fijo = fijo || !bot;
        var i = e.i, t = e.t, s = sitio[i], x = 0, llego = true, se = 1, op = 1, k, q;
        var sale = vertical ? [0, i ? .13 : .17] : [.03, .40], entra = vertical ? [.81, .97] : [.90, .995];      // en teléfono va y viene con la ficha
        if (t > 0 && fijo) { if (t > .5) s = sitio[++i]; }
        else if (t > sale[0]) {
            if (t < sale[1]) {                                                                          // se va caminando
                k = (t - sale[0]) / (sale[1] - sale[0]); llego = false;
                x = curva(k) * ((vertical ? W + 20 : W - ancho - 120) - s.x); op = vertical ? 1 : 1 - curva((k - .62) / .30);      // se despide antes de llegar al botón de WhatsApp
            } else if (t > entra[0]) {                                                                   // entra en la parada siguiente
                s = sitio[++i]; q = (t - entra[0]) / (entra[1] - entra[0]);        // sale de detrás de la ficha, que ya está abierta
                x = -(1 - curva(q)) * (vertical ? s.x + ancho : ancho * 1.25); op = vertical ? 1 : curva((q - .26) / .22); llego = q > .97;
            } else se = 0;
        }
        // El suelo: en pantallas anchas, el borde de abajo; en teléfono, el borde de arriba de la ficha (o del título en la portada).
        var y = vertical ? H - apoyo[i].getBoundingClientRect().top + (i ? 0 : 12) : suelo;
        if (vertical || fijo) { op = calmado ? 1 : Math.min(1, e.texto[i] * 1.4); if (fijo && e.texto[i] < .5) se = 0; }
        guia.style.opacity = op.toFixed(3);
        guia.style.visibility = se ? 'visible' : 'hidden'; visible = !!se;
        guia.style.transform = 'translate(' + (s.x + x).toFixed(1) + 'px,' + (-y).toFixed(1) + 'px)';
        var a = llego && se ? i : -1; if (a !== abierto) { abierto = a; charla = .35; turno = 0; }
        globos.forEach(function (g, n) { if (g) g.classList.toggle('abierto', n === a); });
        latir();
    }, vivo: vivo, apagar: apagar };

    /* ---------- QoriBot en 3D ---------- */
    var lienzo, casa = null, cambia = true, antesX = 0, id = 0, antes = 0, puntero = null, toque = 0, charla = 0, turno = 0, encima = false, saludo = -9, reloj = 0, forzar = false, ligero = false, dpr = 1, escala = 100, alto = 1, largo = 1;
    var PIE = .16, suma = 0, n = 0, avisos = 0, cierreCerca = false, encendido = false;

    function vivo(op) {
        if (encendido || !window.IntersectionObserver) return; encendido = true; forzar = op.forzar; ligero = op.ligero;
        lienzo = document.createElement('canvas'); lienzo.className = 'guia-3d'; lienzo.setAttribute('aria-hidden', 'true');
        import('/assets/js/qoribot-3d.js?v=1').then(function (m) { return m.crearQoriBot({ lienzo: lienzo, ligero: ligero }); }).then(function (b) {
            bot = b; dpr = Math.min(window.devicePixelRatio || 1, 2); window.QORI_GUIA.bot = b;
            lienzo.addEventListener('webglcontextlost', function (e) { e.preventDefault(); apagar(); });
            if (cierre) new IntersectionObserver(function (l) { cierreCerca = l[l.length - 1].isIntersecting; latir(); }, { rootMargin: '10% 0px' }).observe(cierre);
            if (window.matchMedia('(hover: hover)').matches) document.addEventListener('pointermove', function (e) { if (e.pointerType !== 'touch') { puntero = { x: e.clientX, y: e.clientY }; latir(); } }, { passive: true });
            var dedo = function (e) { var t = e.touches && e.touches[0]; if (t) { puntero = { x: t.clientX, y: t.clientY }; toque = performance.now() / 1000; latir(); } };
            document.addEventListener('touchstart', dedo, { passive: true }); document.addEventListener('touchmove', dedo, { passive: true });
            document.documentElement.addEventListener('pointerleave', function () { puntero = null; });
            document.addEventListener('visibilitychange', latir); window.addEventListener('scroll', latir, { passive: true });
            document.dispatchEvent(new CustomEvent('qoribot')); window.dispatchEvent(new Event('scroll')); latir();
        }).catch(function () { apagar(); });
    }
    function apagar() {                                                                                 // vuelve a la imagen fija
        var b = bot; bot = window.QORI_GUIA.bot = null; if (casa) casa.classList.remove('con-3d'); casa = null; if (id) cancelAnimationFrame(id); id = 0;
        if (lienzo && lienzo.parentNode) lienzo.parentNode.removeChild(lienzo);
        if (b) b.destruir(); window.dispatchEvent(new Event('scroll'));
    }
    function mudar(a) {                                                                                 // un solo lienzo: el viaje o el cierre
        if (casa) casa.classList.remove('con-3d'); casa = a; a.appendChild(lienzo); cambia = true; bot.gesto(''); charla = .35; turno = 0;
    }
    function ajustar() {
        cambia = false; escala = casa.offsetWidth * .718; alto = Math.round(escala * 2.42); largo = Math.round(escala * 2.3);
        lienzo.style.width = largo + 'px'; lienzo.style.height = alto + 'px'; lienzo.style.left = (casa.offsetWidth - largo) / 2 + 'px'; lienzo.style.bottom = -Math.round(escala * PIE) + 'px';
        bot.tamano(largo, alto, escala, dpr, Math.round(escala * PIE)); antesX = casa.getBoundingClientRect().left;
    }
    function latir() { if (bot && !id && !document.hidden) { antes = 0; id = requestAnimationFrame(cuadro); } }

    function cuadro(ahora) {
        id = 0; if (!bot) return;
        var a = visible && sitioALaVista() ? guia : cierreCerca ? cierreFoto : null;
        if (!a || document.hidden) return;                                                            // no se ve: no gasta batería
        if (document.body.style.overflow === 'hidden') { setTimeout(latir, 400); return; }             // hay una ventana abierta encima
        var dt = antes ? (ahora - antes) / 1000 : 0; if (a !== casa) mudar(a); if (cambia) ajustar();
        if (!antes) antesX = a.getBoundingClientRect().left;
        // Quieto y sin nadie moviendo el puntero, basta la mitad de los cuadros
        if (dt && dt < .030 && ligero && !bot.andando()) { id = requestAnimationFrame(cuadro); return; }
        antes = ahora; reloj = ahora / 1000; if (dt > .5) dt = .05;
        var c = a.getBoundingClientRect(), avance = c.left - antesX; antesX = c.left; if (Math.abs(avance) > W * .7) avance = 0;
        var cx = c.left + c.width / 2, pie = c.bottom, cabeza = pie - escala * 1.45, m = [0, 0], b = null;
        if (puntero && toque && reloj - toque > 3) { puntero = null; toque = 0; }                       // suelta el dedo: vuelve a mirar al frente
        if (puntero) {
            m = [(puntero.x - cx) / (W * .34), (cabeza - puntero.y) / (H * .5)].map(function (v) { return Math.min(1, Math.max(-1, v)); });
            var toca = Math.abs(puntero.x - cx) < c.width * .42 && puntero.y > pie - escala * 2 && puntero.y < pie;
            if (toca && !encima && reloj - saludo > 3.4 && !bot.andando()) { bot.gesto('saluda'); saludo = reloj; charla = .6; turno++; }
            encima = toca;
        } else encima = false;
        if (a === cierreFoto) {
            var r = boton.getBoundingClientRect(), l = c.left + c.width / 2 - largo / 2, ar = pie + escala * PIE - alto; b = { x: r.left + Math.min(r.width * .16, 40) - l, y: r.top + r.height / 2 - ar };
            if (!bot.haciendo() && !bot.andando() && c.top < H * .92 && c.bottom > 60 && (charla -= dt) <= 0) { bot.gesto('senala'); charla = 2.2; }
        } else if (abierto >= 0 && !bot.haciendo() && !bot.andando()) {                                // gesticula mientras su globo está abierto
            if ((charla -= dt) <= 0) { bot.gesto(abierto === 0 && !turno ? 'saluda' : 'habla'); if (!turno++ && !abierto) saludo = reloj; charla = turno < 2 ? .4 : 2.6; }
        } else if (abierto < 0 && bot.haciendo() && bot.haciendo() !== 'saluda') bot.gesto('');
        bot.cuadro(Math.min(dt, .05), { avance: avance, mira: m, boton: b });
        if (!a.classList.contains('con-3d')) a.classList.add('con-3d');
        if (dt) vigilar(dt); id = requestAnimationFrame(cuadro);
    }
    function sitioALaVista() { var r = document.getElementById('recorrido').getBoundingClientRect(); return r.bottom > 40; }
    // Si el equipo no lo mueve con fluidez: primero menos resolución; si no alcanza, imagen fija.
    function vigilar(dt) {
        if (forzar || dt > .4) return; if (++n <= 12) return; suma += dt; if (n < 60) return;
        var medio = suma / 48; suma = 0; n = 0; if (medio < .046) return;
        if (dpr > 1) { dpr = 1; cambia = true; } else if (++avisos > 1) apagar();
    }
    window.addEventListener('resize', medir); window.addEventListener('load', medir);
})();
