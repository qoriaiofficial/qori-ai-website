/* QORI AI: el viaje de la página de inicio (portada → Costa → Sierra → Selva).
   Todo sale de una sola cosa: cuánto se ha bajado en la página. Por eso al subir se deshace igual.
   Orden de carga: textos, botones e imagen fija primero. Cuando la página ya cargó y el navegador está
   libre, se descarga el mapa 3D. El mapa se queda en imágenes fijas (mismos colores y contenido) en teléfonos
   antiguos, ahorro de datos, conexión lenta, "reducir movimiento" y equipos sin tarjeta gráfica.
   Al final, solo en equipos capaces, llega el terreno en alta definición (mapa-hd.js) y reemplaza al primero sin salto.
   Para revisar cada versión:  /?mapa=hd  (fuerza el 3D en alta definición)   /?mapa=3d  (fuerza el 3D de siempre)   /?mapa=foto  (fuerza las imágenes fijas) */
(function () {
    'use strict';
    var $ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
    var escena = document.getElementById('escena'), lienzo = document.getElementById('mapa');
    var recorrido = document.getElementById('recorrido'), paradas = $('.parada');
    if (!escena || !lienzo || paradas.length !== 4) return;
    var textos = paradas.map(function (p) { return p.querySelector('.caja, .ficha'); });
    var postales = [null].concat($('.postal')), pines = {};
    $('[data-pin]').forEach(function (e) { pines[e.dataset.pin] = e; });

    var modo = new URLSearchParams(location.search).get('mapa'), forzar = modo === '3d' || modo === 'hd';
    var quieto = !forzar && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var red = navigator.connection || {}, ahorro = !forzar && (red.saveData || /^(slow-2g|2g|3g)$/.test(red.effectiveType || ''));
    if (quieto || ahorro) document.documentElement.classList.add('sin-movimiento');

    /* ---------- Medidas: dónde empieza y termina la lectura de cada parada ---------- */
    var alto = 1, ini = [], fin = [], limite = 0;
    function medir() {
        alto = window.innerHeight; if (window.QORI_GUIA) window.QORI_GUIA.medir();
        paradas.forEach(function (p, i) {
            var b = p.getBoundingClientRect(), y = b.top + window.scrollY;
            ini[i] = i ? y : 0; fin[i] = Math.max(ini[i], y + b.height - alto);
        });
        limite = recorrido.getBoundingClientRect().bottom + window.scrollY;
    }
    function sube(x, a, b) { var t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); }

    /* y → qué se ve. De 0 a 1 en cada viaje: se cierra el servicio, viaja la cámara, aparece la
       ilustración de la región, se funde con el terreno y se abre el servicio siguiente. */
    function estado(y) {
        var e = { p: 0, t: 0, i: 0, texto: [0, 0, 0, 0], postal: [0, 0, 0, 0] };
        for (var i = 3; i > 0 && y < ini[i]; i--);
        e.i = i; e.p = i; e.texto[i] = 1;
        if (y > fin[i] && i < 3) {
            var t = e.t = (y - fin[i]) / (ini[i + 1] - fin[i]);
            e.p = i + Math.min(Math.max((t - (i ? .04 : .08)) / .56, 0), 1);
            e.texto[i] = 1 - (vertical ? sube(t, .09, .20) : sube(t, i ? 0 : .04, i ? .11 : .17)); e.texto[i + 1] = sube(t, .80, .91);
            e.postal[i + 1] = sube(t, .42, .54) * (1 - sube(t, .69, .82));
        }
        return e;
    }

    /* ---------- Imágenes: se piden solo cuando hacen falta ---------- */
    var vertical = window.matchMedia('(max-aspect-ratio: 9/10)').matches;
    var fotos = [escena.querySelector('[data-foto="0"]')], nombres = ['', 'costa', 'sierra', 'selva'];
    function foto(i) {
        if (!fotos[i]) {
            var f = new Image(); f.className = 'capa'; f.alt = ''; f.decoding = 'async';
            f.src = '/assets/img/recorrido/mapa-' + nombres[i] + (vertical ? '-movil' : '-escritorio') + '.webp?v=3';
            escena.insertBefore(f, lienzo); fotos[i] = f; f.offsetWidth;
        }
        return fotos[i];
    }
    function cargarPostal(i) {
        var d = postales[i]; if (!d || d.firstChild) return;
        var m = d.dataset.medidas.split('x'), im = new Image(+m[0], +m[1]); im.alt = d.dataset.alt; im.decoding = 'async';
        im.sizes = vertical ? '94vw' : 'min(64vw, 1000px)'; im.srcset = d.dataset.srcset; d.appendChild(im);
    }

    /* ---------- Pintar ---------- */
    var mapa = null, crearRotulo = null, rotulo = null, dpr = 1, ys = window.scrollY, id = 0, antes = 0, vista = -1, ultimo = null;
    function poner(el, v) { v = v < .004 ? 0 : v > .996 ? 1 : +v.toFixed(3); if (el && el._v !== v) { el._v = v; el.style.setProperty('--ver', v); el.classList.toggle('cerrado', v < .5); if (el.dataset.postal) el.style.visibility = v ? 'visible' : 'hidden'; } return v; }
    function pintar(e, dt) {
        var fijo = !mapa, cubre = 0;
        textos.forEach(function (x, i) { poner(x, quieto ? Math.round(e.texto[i]) : e.texto[i]); });
        postales.forEach(function (x, i) { if (x) cubre = Math.max(cubre, poner(x, quieto ? (e.postal[i] > .5 ? 1 : 0) : e.postal[i])); });
        var cerca = e.t > .02 ? e.i + 1 : 0; if (cerca) cargarPostal(cerca);
        if (fijo) {
            var v = e.t > .5 ? e.i + 1 : e.i; if (e.t > .05) foto(e.i + 1);
            if (v !== vista) { foto(v); fotos.forEach(function (f, i) { if (f) f.classList.toggle('fuera', i !== v); }); vista = v; }
            return false;
        }
        mapa.ir(e.p, true); if (rotulo) rotulo.estado(e);
        var sigue = mapa.cuadro(dt), z = rotulo && rotulo.cuadro();
        mapa.etiquetas().forEach(function (q) {
            var s = pines[q.k]; if (!s) return;
            var choca = z && Math.abs(q.x - (z.left + z.right) / 2) < (z.right - z.left) / 2 + 46 && q.y > z.top - 4 && q.y - 34 < z.bottom;      // el nombre de la ciudad manda sobre el de la región
            s.style.opacity = choca ? 0 : (q.a * (1 - cubre)).toFixed(2); s.style.transform = 'translate(' + q.x.toFixed(1) + 'px,' + q.y.toFixed(1) + 'px)';
        });
        return sigue;
    }

    // Si el equipo no mueve el mapa con fluidez: primero menos resolución; si no alcanza, imágenes fijas.
    var suma = 0, n = 0, avisos = 0, fluido = 0;
    function vigilar(dt) {
        if (forzar || dt > .5) return;
        if (++n <= 6) return;
        suma += dt; if (n < 40) return;
        var medio = fluido = suma / 34; suma = 0; n = 0;
        if (mapa.vivo && mapa.vivo.listo && medio > .034) return mapa.basico();                    // la alta definición le pesa: vuelve el mapa de siempre
        if (medio < .042) return;
        if (dpr > 1) { dpr = Math.max(1, dpr * .7); mapa.tamano(dpr); } else if (++avisos > 1) apagar();
    }
    function apagar() {
        var m = mapa; mapa = escena.mapa = null; vista = -1; medir(); if (rotulo) { rotulo.quitar(); rotulo = null; } escena.classList.remove('viva'); pintar(ultimo, 0);
        setTimeout(function () { m.destruir(); lienzo.style.display = 'none'; }, 1200);
    }      // QoriBot sigue: si el mapa le pesa al equipo, él no tiene por qué quedarse quieto

    var ambiente = false;                       // la cámara está quieta: solo nubes y agua, a menos cuadros por segundo para no gastar batería
    function cuadro(ahora) {
        id = 0;
        if (ambiente && antes && ahora - antes < (vertical ? 38 : 30) && window.scrollY === ys) return seguir();
        var dt = antes ? Math.min(Math.max((ahora - antes) / 1000, 0), 1) : .016, y = window.scrollY; antes = ahora;
        if (y > limite + 50 && ys > limite) { antes = 0; return; }                               // ya no se ve
        if (document.body.style.overflow === 'hidden') { antes = 0; return; }                     // hay una ventana abierta encima
        ys = quieto || Math.abs(y - ys) < .4 ? y : ys + (y - ys) * (1 - Math.exp(-dt * 7));
        ultimo = estado(ys);
        if (window.QORI_VIAJE) window.QORI_VIAJE(mapa ? ultimo.p : ultimo.i + (ultimo.t > .5 ? 1 : 0));      // el sonido, si está encendido: sale en el mismo cuadro en que arranca la cámara
        var sigue = pintar(ultimo, Math.min(dt, .1)); ambiente = sigue === 'ambiente' && ys === y; sigue = sigue || ys !== y;
        if (window.QORI_GUIA) window.QORI_GUIA.cuadro(ultimo, dt, quieto);
        if (mapa && sigue && !ambiente) vigilar(dt);
        if (window.QORI_GUIA && window.QORI_GUIA.moviendo()) { sigue = true; ambiente = false; }                         // QoriBot se aparta de una tarjeta, o vuelve
        if (sigue && !document.hidden) seguir(); else antes = 0;                                  // en lectura, nada se mueve y no gasta batería
    }
    function seguir() { if (!id) id = requestAnimationFrame(cuadro); }

    medir(); pintar(ultimo = estado(ys), 0); seguir();
    window.addEventListener('scroll', seguir, { passive: true });
    window.addEventListener('resize', function () { medir(); if (mapa) mapa.tamano(dpr); seguir(); });
    window.addEventListener('load', function () { medir(); ys = window.scrollY; seguir(); });
    document.addEventListener('visibilitychange', seguir);
    document.addEventListener('click', function () { setTimeout(seguir, 60); });                  // al cerrar una ventana, el mapa sigue
    if (window.ResizeObserver) new ResizeObserver(function () { medir(); seguir(); }).observe(recorrido);

    /* ---------- Secciones de abajo: se preparan de a una, sin trabar la carga ---------- */
    var porPreparar = $('#recorrido ~ section'), nav0 = (performance.getEntriesByType('navigation')[0] || {}).type;
    function prepara(todas) {
        do { var x = porPreparar.shift(); if (x) x.classList.add('lista'); } while (todas && porPreparar.length);
        if (porPreparar.length) (window.requestIdleCallback || setTimeout)(function () { prepara(); }, window.requestIdleCallback ? { timeout: 600 } : 60);
    }
    if (location.hash || nav0 === 'reload' || nav0 === 'back_forward') prepara(true);             // llega directo a una sección: medidas exactas desde el principio
    else window.addEventListener('load', function () { setTimeout(prepara, 200); });
    document.addEventListener('click', function (e) { if (e.target.closest('a[href*="#"]')) { prepara(true); resuelto(); } }, true);

    /* ---------- Brillo de los lingotes y curvas vivas del medio y del cierre: solo a la vista; con la pestaña oculta, en pausa ---------- */
    if (window.IntersectionObserver && !quieto && !ahorro) {
        var ojo = new IntersectionObserver(function (l) { l.forEach(function (e) { e.target.classList.toggle('anda', e.isIntersecting); }); });
        $('.lingotes, .relieve, .cierre').forEach(function (e) { ojo.observe(e); });
        document.addEventListener('visibilitychange', function () { document.documentElement.classList.toggle('oculta', document.hidden); });
    }

    /* ---------- El cierre llena la pantalla: ¿ocupa todo el borde de abajo? (ver .cierre-lleno en inicio.css) ---------- */
    var final = document.getElementById('cierre');
    function borde() { var q = final.getBoundingClientRect(), h = window.innerHeight; document.documentElement.classList.toggle('cierre-lleno', q.top < h - 92 && q.bottom > h - 48); }
    if (final) { ['scroll', 'resize', 'load'].forEach(function (e) { window.addEventListener(e, borde, { passive: true }); }); borde(); }

    /* ---------- Mapa 3D ---------- */
    var tarjeta = document.getElementById('qoribot');      // su sección espera a saber si él llega en 3D: así su foto no se descarga en vano
    function resuelto() { if (tarjeta) tarjeta.classList.add('lista'); }
    function apto() {
        if (forzar) return true;
        if (modo === 'foto' || quieto || ahorro) return false;
        if (navigator.deviceMemory && navigator.deviceMemory < 4) return false;
        if (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4) return false;
        return 'noModule' in document.createElement('script') && !!window.WebGL2RenderingContext;
    }
    // Sin tarjeta gráfica el navegador dibuja el 3D con el procesador y la página se traba.
    // Se revisa antes de descargar nada: en ese caso quedan las imágenes fijas.
    function hayGrafica() {
        if (forzar) return true;
        var gl = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true });
        if (!gl) return false;
        var info = gl.getExtension('WEBGL_debug_renderer_info');
        var nombre = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
        var cerrar = gl.getExtension('WEBGL_lose_context'); if (cerrar) cerrar.loseContext();
        return !/swiftshader|llvmpipe|softpipe|software|basic render/i.test(nombre);
    }
    function cuandoLibre(fn) {
        var libre = window.requestIdleCallback ? function () { requestIdleCallback(fn, { timeout: 4000 }); } : function () { setTimeout(fn, 600); };
        if (document.readyState === 'complete') libre(); else window.addEventListener('load', libre);
    }
    /* Terreno en alta definición: espera a que todo lo demás esté listo y a comprobar que este equipo mueve el mapa con soltura. */
    function alta() {
        if (modo === '3d') return;
        var chico = window.innerWidth < 760, ram = navigator.deviceMemory, hilos = navigator.hardwareConcurrency, qori = false, vueltas = 0;
        if (modo !== 'hd' && ((ram && ram < 8) || (hilos && hilos < (chico && ram ? 6 : 4)))) return;
        document.addEventListener('qoribot', function () { qori = true; });
        (function espera() {
            if (!mapa || ++vueltas > 90) return;
            if (modo !== 'hd' && (!(qori || vueltas > 8) || !fluido || fluido > .023 || document.hidden || window.scrollY > limite)) return setTimeout(espera, 1000);
            (window.requestIdleCallback || setTimeout)(function () { if (mapa) mapa.fino().then(seguir, function () { /* queda el mapa de siempre */ }); });
        })();
    }
    /* QoriBot se mueve en todos los equipos, con mapa 3D o sin él. Imagen quieta: solo para quien pidió "reducir movimiento" (y en /?mapa=foto).
       Sin tarjeta gráfica, sin WebGL o con ahorro de datos no se descarga su modelo: respira y se balancea su imagen (guia.css, .qori-suave). */
    var chica = window.innerWidth < 760, mueve = forzar || !quieto && modo !== 'foto', en3d = forzar || mueve && !red.saveData && !/^(slow-2g|2g)$/.test(red.effectiveType || '') && !!window.WebGL2RenderingContext;
    function qoribot() { if (window.QORI_GUIA) window.QORI_GUIA.vivo({ forzar: forzar, ligero: chica || navigator.deviceMemory <= 4 || navigator.hardwareConcurrency < 4 }); }
    function suave() { if (mueve && window.QORI_GUIA) window.QORI_GUIA.suave(true); }
    if (en3d) { porPreparar = porPreparar.filter(function (x) { return x !== tarjeta; }); document.addEventListener('qoribot', resuelto); }
    if (mueve && (chica || !en3d)) cuandoLibre(suave);
    if (en3d) cuandoLibre(function () {
        if (!hayGrafica()) { suave(); return resuelto(); }
        if (!apto()) return qoribot();
        import('/assets/js/mapa-3d.js?v=9').then(function (m) {
            crearRotulo = m.crearRotulo;
            return m.crearMapa({ canvas: lienzo, permitirSoftware: forzar, ligero: window.innerWidth < 760 || navigator.deviceMemory === 4 });
        }).then(function (m) {
            dpr = Math.min(window.devicePixelRatio || 1, window.innerWidth < 760 ? 1.75 : 2);
            m.tamano(dpr); mapa = m; m.pedir = seguir; escena.mapa = m; rotulo = crearRotulo({ mapa: m, escena: escena }); medir(); pintar(ultimo = estado(ys), .016);
            lienzo.addEventListener('webglcontextlost', function (e) { e.preventDefault(); if (mapa) apagar(); });
            requestAnimationFrame(function () { escena.classList.add('viva'); seguir(); });
        }).catch(function () { /* se quedan las imágenes fijas */ }).then(function () {              // QoriBot llega después del mapa
            qoribot();
            if (mapa) alta();
        });
    });
})();
