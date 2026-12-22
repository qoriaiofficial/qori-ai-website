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
    var sentido = guia.dataset.mira === 'izquierda' ? -1 : 1, sitio = [], ancho = 1, W = 1, H = 1, vertical = false, actual = '';
    var apoyo = paradas.map(function (p) { return p.querySelector('h1, .ficha'); }), textos = paradas.map(function (p) { return p.querySelector('.caja, .ficha'); });

    function medir() {
        W = window.innerWidth; H = window.innerHeight; vertical = W / H <= .9;
        ancho = guia.offsetWidth;
        sitio = paradas.map(function (p, i) {
            if (!vertical) return { x: i ? textos[i].getBoundingClientRect().right + 34 : Math.max(24, (W - 1180) / 2 + 24) + 470 };
            return { x: i ? W - ancho - 22 : 14 };
        });
    }
    function ver(v) { if (v === actual) return; actual = v; for (var k in vistas) vistas[k].classList.toggle('activa', k === v); }
    function curva(x) { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); }

    window.QORI_GUIA = { medir: medir, cuadro: function (e, dt, fijo) {
        if (!sitio.length) medir();
        var i = e.i, t = e.t, s = sitio[i], x = 0, vista = 'frente', se = 1, lejos = W + ancho * .4;
        var sale = vertical ? [0, i ? .13 : .17] : [.03, .40], entra = vertical ? [.90, 1] : [.78, 1];      // en teléfono va y viene con la ficha
        if (t > 0 && fijo) { if (t > .5) s = sitio[++i]; }
        else if (t > sale[0]) {
            if (t < sale[1]) {                                                                          // se va caminando
                var k = (t - sale[0]) / (sale[1] - sale[0]); x = sentido * curva(k) * (sentido > 0 ? lejos - s.x : s.x + ancho * 1.4); vista = k < .10 ? 'tres-cuartos' : 'lado';
            } else if (t > entra[0]) {                                                                   // entra en la parada siguiente
                s = sitio[++i]; var q = (t - entra[0]) / (entra[1] - entra[0]); x = -sentido * (1 - curva(q)) * (sentido > 0 ? s.x + ancho * 1.4 : lejos - s.x); vista = q > .97 ? 'frente' : q > .80 ? 'tres-cuartos' : 'lado';
            } else se = 0;
        }
        // El suelo: en pantallas anchas, el borde de abajo; en teléfono, el borde de arriba de la ficha (o del título en la portada).
        var y = vertical ? H - apoyo[i].getBoundingClientRect().top - (i ? 3 : -12) : 34;
        if (vertical && fijo && e.texto[i] < .5) se = 0;
        guia.style.opacity = vertical ? Math.min(1, e.texto[i] * 1.4) : 1;
        guia.style.visibility = se ? 'visible' : 'hidden';
        guia.style.transform = 'translate(' + (s.x + x).toFixed(1) + 'px,' + (-y).toFixed(1) + 'px)';
        ver(vista);
        var paso = vista === 'lado' ? Math.sin(x / 17) : 0;                                             // vaivén mínimo al caminar, con los pies en el suelo
        cuerpo.style.transform = 'rotate(' + (paso * .8).toFixed(2) + 'deg)';
        guia.classList.toggle('quieto', vista === 'frente' && !fijo);
        globos.forEach(function (g, n) { if (g) g.classList.toggle('abierto', n === i && vista === 'frente' && se === 1); });
    } };
    window.addEventListener('resize', medir); window.addEventListener('load', medir);
})();
