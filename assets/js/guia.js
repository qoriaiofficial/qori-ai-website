/* QORI AI: QoriBot, el guía del viaje. Camina por el suelo (nunca vuela): sale de escena de lado cuando
   la cámara viaja, entra caminando en la parada siguiente, gira a tres cuartos y saluda de frente.
   Todo depende del avance de la página (lo manda inicio.js), así que al subir se deshace igual.
   Con "reducir movimiento" o ahorro de datos queda quieto, de frente, con sus frases. */
(function () {
    'use strict';
    var guia = document.getElementById('qoribot-guia'); if (!guia) return;
    var cuerpo = guia.firstElementChild, vistas = {}, paradas = Array.prototype.slice.call(document.querySelectorAll('.parada'));
    var globos = paradas.map(function (p) { return p.querySelector('.globo'); });
    Array.prototype.forEach.call(guia.querySelectorAll('[data-vista]'), function (i) { vistas[i.dataset.vista] = i; });
    var sentido = guia.dataset.mira === 'izquierda' ? -1 : 1, sitio = [], ancho = 1, W = 1, H = 1, suelo = 34, vertical = false, actual = '';
    var apoyo = paradas.map(function (p) { return p.querySelector('h1, .ficha'); }), textos = paradas.map(function (p) { return p.querySelector('.caja, .ficha'); });

    function medir() {
        W = window.innerWidth; H = window.innerHeight; vertical = W / H <= .9;
        ancho = guia.offsetWidth; suelo = parseFloat(getComputedStyle(guia).getPropertyValue('--suelo')) || 34;
        sitio = paradas.map(function (p, i) {
            if (!vertical) return { x: i ? textos[i].getBoundingClientRect().right + 34 : Math.max(24, (W - 1180) / 2 + 24) + 470 };
            return { x: i ? W - ancho - 22 : 14 };
        });
    }
    function ver(v) { if (v === actual) return; actual = v; for (var k in vistas) vistas[k].classList.toggle('activa', k === v); }
    function curva(x) { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); }

    window.QORI_GUIA = { medir: medir, cuadro: function (e, dt, fijo) {
        if (!sitio.length) medir();
        var i = e.i, t = e.t, s = sitio[i], x = 0, vista = 'frente', se = 1, op = 1, k, q;
        var sale = vertical ? [0, i ? .13 : .17] : [.03, .40], entra = vertical ? [.81, .97] : [.90, .995];      // en teléfono va y viene con la ficha
        if (t > 0 && fijo) { if (t > .5) s = sitio[++i]; }
        else if (t > sale[0]) {
            if (t < sale[1]) {                                                                          // se va caminando
                k = (t - sale[0]) / (sale[1] - sale[0]); vista = k < .12 ? 'tres-cuartos' : 'lado';
                var fin = vertical ? W + 20 : W - ancho - 120;                                       // se despide antes de llegar al botón de WhatsApp
                x = sentido * curva(k) * (sentido > 0 ? fin - s.x : s.x + ancho); op = vertical ? 1 : 1 - curva((k - .62) / .30);
            } else if (t > entra[0]) {                                                                   // entra en la parada siguiente
                s = sitio[++i]; q = (t - entra[0]) / (entra[1] - entra[0]);        // sale de detrás de la ficha, que ya está abierta
                x = -sentido * (1 - curva(q)) * (vertical ? s.x + ancho : ancho * 1.25); op = vertical ? 1 : curva((q - .26) / .22); vista = q > .97 ? 'frente' : q > .78 ? 'tres-cuartos' : 'lado';
            } else se = 0;
        }
        // El suelo: en pantallas anchas, el borde de abajo; en teléfono, el borde de arriba de la ficha (o del título en la portada).
        var y = vertical ? H - apoyo[i].getBoundingClientRect().top - (i ? 3 : -12) : suelo;
        if (vertical && fijo && e.texto[i] < .5) se = 0;
        guia.style.opacity = (vertical ? Math.min(1, e.texto[i] * 1.4) : op).toFixed(3);
        guia.style.visibility = se ? 'visible' : 'hidden';
        guia.style.transform = 'translate(' + (s.x + x).toFixed(1) + 'px,' + (-y).toFixed(1) + 'px)';
        ver(vista);
        var paso = vista === 'lado' ? Math.sin(x / 17) : 0;                                             // vaivén mínimo al caminar, con los pies en el suelo
        cuerpo.style.transform = 'rotate(' + (paso * .8).toFixed(2) + 'deg)';
        guia.classList.toggle('quieto', vista === 'frente' && !fijo);
        globos.forEach(function (g, n) { if (g) g.classList.toggle('abierto', n === i && vista === 'frente' && se === 1); });
    } };
    // Las otras vistas se piden cuando la página ya cargó: no compiten con el texto ni con el mapa.
    function vestir() { for (var k in vistas) { var v = vistas[k]; if (v.dataset.srcset) { v.srcset = v.dataset.srcset; delete v.dataset.srcset; } } }
    if (document.readyState === 'complete') vestir(); else window.addEventListener('load', vestir);
    window.addEventListener('resize', medir); window.addEventListener('load', medir);
})();
