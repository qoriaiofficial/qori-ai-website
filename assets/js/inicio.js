/* QORI AI: carga del mapa 3D en la página de inicio.
   Orden: textos, botones e imagen fija primero. Cuando la página ya cargó y el navegador está
   libre, se descargan three.js, el modelo y GSAP. Se quedan con la imagen fija: teléfonos
   antiguos, ahorro de datos, conexión lenta, "reducir movimiento" y equipos sin tarjeta gráfica.
   Para revisar cada versión:  /?mapa=3d  (fuerza el 3D)   /?mapa=foto  (fuerza la imagen fija) */
(function () {
    'use strict';
    var escena = document.getElementById('escena'), lienzo = document.getElementById('mapa');
    var recorrido = document.getElementById('recorrido');
    if (!escena || !lienzo) return;

    var modo = new URLSearchParams(location.search).get('mapa');
    var forzar = modo === '3d';
    function apto() {
        if (forzar) return true;
        if (modo === 'foto') return false;
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
        var c = navigator.connection;
        if (c && (c.saveData || /^(slow-2g|2g|3g)$/.test(c.effectiveType || ''))) return false;
        if (navigator.deviceMemory && navigator.deviceMemory < 4) return false;
        if (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4) return false;
        return 'noModule' in document.createElement('script') && !!window.WebGL2RenderingContext;
    }
    if (!apto()) return;

    // Sin tarjeta gráfica el navegador dibuja el 3D con el procesador y la página se traba.
    // Se revisa antes de descargar nada: en ese caso queda la imagen fija.
    function hayGrafica() {
        if (forzar) return true;
        var gl = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true });
        if (!gl) return false;
        var info = gl.getExtension('WEBGL_debug_renderer_info');
        var nombre = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
        var cerrar = gl.getExtension('WEBGL_lose_context'); if (cerrar) cerrar.loseContext();
        return !/swiftshader|llvmpipe|softpipe|software|basic render/i.test(nombre);
    }

    function script(src) {
        return new Promise(function (ok, mal) {
            var s = document.createElement('script');
            s.src = src; s.async = false; s.onload = ok; s.onerror = mal; document.head.appendChild(s);
        });
    }
    function cuandoLibre(fn) {
        var libre = window.requestIdleCallback ? function () { requestIdleCallback(fn, { timeout: 4000 }); } : function () { setTimeout(fn, 600); };
        if (document.readyState === 'complete') libre(); else window.addEventListener('load', libre);
    }

    cuandoLibre(function () {
        if (!hayGrafica()) return;
        Promise.all([
            import('/assets/js/mapa-3d.js?v=1'),
            script('/assets/js/vendor/gsap.min.js'),
            script('/assets/js/vendor/ScrollTrigger.min.js')
        ]).then(function (r) {
            return r[0].crearMapa({ canvas: lienzo, permitirSoftware: forzar });
        }).then(arrancar).catch(function () { /* se queda la imagen fija */ });
    });

    function arrancar(mapa) {
        var paradas = Array.prototype.slice.call(document.querySelectorAll('.parada'));
        var pines = {};
        document.querySelectorAll('[data-pin]').forEach(function (e) { pines[e.dataset.pin] = e; });
        var dpr = Math.min(window.devicePixelRatio || 1, window.innerWidth < 760 ? 1.75 : 2);
        var centros = [], enPantalla = true, id = 0, antes = 0, vivo = true;

        // Cada texto manda la cámara a su parada: cuando queda al centro (en vertical, cuando se ve
        // completo hasta el botón), la cámara ya llegó.
        function medir() {
            var alto = window.innerHeight, vertical = window.innerWidth / alto <= 0.9;
            centros = paradas.map(function (p, i) {
                var b = p.getBoundingClientRect(), y = b.top + window.scrollY;
                return i === 0 ? 0 : vertical ? y + b.height - alto : y + b.height / 2 - alto / 2;
            });
        }
        function mover(ya) {
            var y = window.scrollY, i = 0;
            while (i < centros.length - 2 && y > centros[i + 1]) i++;
            var f = (y - centros[i]) / (centros[i + 1] - centros[i]);
            // Se detiene un momento en cada parada (15 % a cada lado).
            mapa.ir(i + Math.min(Math.max((f - 0.15) / 0.7, 0), 1), ya);
        }

        // Si el equipo no llega a mover el mapa con fluidez: primero menos resolución, luego la imagen fija.
        var suma = 0, n = 0;
        function vigilar(dt) {
            if (forzar || document.hidden) return;
            if (++n <= 8) return;
            suma += dt;
            if (n < 48) return;
            var medio = suma / 40; suma = 0; n = 0;
            if (medio < 0.045) { vigilar = function () {}; return; }
            if (dpr > 1) { dpr = 1; mapa.tamano(dpr); } else apagar();
        }
        function apagar() {
            vivo = false; cancelAnimationFrame(id); escena.classList.remove('viva');
            setTimeout(function () { mapa.destruir(); lienzo.remove(); }, 1500);
        }

        function cuadro(t) {
            id = 0;
            if (!vivo || !enPantalla || document.hidden) { antes = 0; return; }
            id = requestAnimationFrame(cuadro);
            if (document.body.style.overflow === 'hidden') { antes = 0; return; }      // hay una ventana abierta encima
            var dt = antes ? (t - antes) / 1000 : 0.016; antes = t;
            mapa.cuadro(Math.min(dt, 0.1));
            mapa.etiquetas().forEach(function (e) {
                var s = pines[e.k]; if (!s) return;
                s.style.opacity = e.a.toFixed(2);
                s.style.transform = 'translate(' + e.x.toFixed(1) + 'px,' + e.y.toFixed(1) + 'px) translate(-50%,-130%)';
            });
            if (antes) vigilar(dt);
        }
        function seguir() { if (!id && vivo) id = requestAnimationFrame(cuadro); }

        gsap.registerPlugin(ScrollTrigger);
        ScrollTrigger.create({
            trigger: recorrido, start: 'top bottom', end: 'bottom top',
            onUpdate: function () { mover(false); },
            onToggle: function (st) { enPantalla = st.isActive; seguir(); },
            onRefresh: function () { mapa.tamano(dpr); medir(); mover(false); }
        });
        document.addEventListener('visibilitychange', seguir);
        lienzo.addEventListener('webglcontextlost', function (e) { e.preventDefault(); apagar(); });

        mapa.tamano(dpr); medir(); mover(true); mapa.cuadro(0.016);
        requestAnimationFrame(function () { escena.classList.add('viva'); seguir(); });
    }
})();
