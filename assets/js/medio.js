/* QORI AI: movimiento de las secciones del medio de la portada (de «Hola, soy QoriBot» a «Únete a la Red»).
   Al entrar en pantalla, cada bloque sube a su sitio uno tras otro, una luz cruza cada tarjeta y los números del Método se dibujan. Una sola vez:
   al volver a subir, nada se repite. No se esconde nada de antemano: sin este archivo, con "reducir movimiento" o con ahorro de datos, todo está
   puesto desde el principio. Se prepara con la página ya cargada. El fondo de curvas (.relieve) y su luz viven en inicio.css. */
(function () {
    'use strict';
    var raiz = document.documentElement, SUBE = 'cubic-bezier(.2, .65, .25, 1)';
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || (navigator.connection || {}).saveData || !window.IntersectionObserver || !raiz.animate) return;
    var vivas = new Set(), turno = 0, dibujo = 0;
    function anima(e, cuadros, dura, espera, curva) {
        var a = e.animate(cuadros, { duration: dura, delay: espera, easing: curva || SUBE, fill: 'backwards' });
        vivas.add(a); a.finished.then(function () { vivas.delete(a); }, function () {}); return a;
    }
    document.addEventListener('visibilitychange', function () { vivas.forEach(function (a) { if (document.hidden) a.pause(); else a.play(); }); });      // con la pestaña oculta, en pausa

    /* Las piezas de una sección: tarjetas, títulos, párrafos, botones y filas. QoriBot no se toca: él llega por su cuenta. */
    function piezas(e) {
        if (e.matches('.relieve, .medio-luz, .presenta, .companero, .ancla')) return [];
        if (e.matches('.descargas') && window.innerWidth < 768 || !e.matches('.qm-card, .accordion-item, h2, h3, p, a, span, li') && e.children.length) return [].concat.apply([], [].map.call(e.children, piezas));
        return [e];
    }
    function luz(e, espera) {
        var i = document.createElement('i'), b = document.createElement('b'); i.className = 'pasada'; i.appendChild(b); e.appendChild(i);
        anima(b, [{ transform: 'translateX(-160%) skewX(-18deg)' }, { transform: 'translateX(245%) skewX(-18deg)' }], 1200, espera, 'ease-in-out').finished.then(function () { i.remove(); });
    }
    function traza(e, espera) {
        var n = e.textContent, pie = document.createElement('i'), b = document.createElement('b'), NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'), t = document.createElementNS(NS, 'text');
        pie.style.cssText = 'display:inline-block;width:0;height:0'; e.appendChild(pie); var y = pie.offsetTop; e.removeChild(pie);      // dónde se apoya el número
        b.textContent = n; b.style.fontWeight = 'inherit'; e.textContent = ''; e.appendChild(b);
        s.setAttribute('class', 'traza'); s.setAttribute('aria-hidden', 'true'); t.setAttribute('x', '50%'); t.setAttribute('y', y); t.setAttribute('text-anchor', 'middle'); t.textContent = n; s.appendChild(t); e.appendChild(s);
        anima(t, [{ strokeDashoffset: 150 }, { strokeDashoffset: 0 }], 1000, espera, 'ease-in-out');
        anima(b, [{ opacity: 0 }, { opacity: 0, offset: .62 }, { opacity: 1 }], 1500, espera, 'linear').finished.then(function () { e.textContent = n; });
    }

    function empieza() {
        var ojo = new IntersectionObserver(function (es) {
            var ya = performance.now();
            es.forEach(function (x) {
                var e = x.target; if (!x.isIntersecting) { e._fuera = true; return; }
                ojo.unobserve(e); if (!e._fuera) return;                       // lo que ya estaba a la vista al cargar no se toca
                var d = Math.min(Math.max(turno - ya, 0), 560); turno = ya + d + 75;
                anima(e, [{ opacity: 0, transform: 'translateY(22px)' }, { opacity: 1, transform: 'none' }], 620, d);
                if (e.matches('.qm-card:not(.rounded-full)')) luz(e, d + 240);
                var n = e.closest('#method') && e.querySelector('.qm-card > span'); if (n) { var q = Math.min(Math.max(dibujo - ya, d + 120), 1300); dibujo = ya + q + 190; traza(n, q); }
            });
        });
        [].forEach.call(document.querySelectorAll('.medio'), function (s) { [].map.call(s.children, piezas).forEach(function (L) { L.forEach(function (e) { ojo.observe(e); }); }); });
        // Navegadores que todavía no mueven el fondo con la página por su cuenta: aquí, con la misma cuenta de inicio.css
        if (!CSS.supports('animation-timeline: view()')) {
            var L = [].map.call(document.querySelectorAll('.relieve'), function (e) { return e.parentNode; }), id = 0, mueve = function () {
                id = 0; L.forEach(function (s) { var r = s.getBoundingClientRect(), h = window.innerHeight; if (r.top < h + 400 && r.bottom > -400) s.querySelector('.relieve div').style.transform = 'translateY(' + ((h - r.top) / (h + r.height) * 160 - 80).toFixed(1) + 'px)'; });
            };
            window.addEventListener('scroll', function () { if (!id) id = requestAnimationFrame(mueve); }, { passive: true }); mueve();
        }
    }
    window.addEventListener('load', function () { (window.requestIdleCallback || setTimeout)(empieza); });
})();
