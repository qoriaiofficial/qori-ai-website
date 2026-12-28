/* QORI AI: QoriBot, el guía del viaje. Camina por el suelo (nunca vuela): sale de escena de lado cuando
   la cámara viaja y entra caminando en la parada siguiente. Dónde está depende solo del avance de la página
   (lo manda inicio.js), así que al subir vuelve por el mismo camino.
   En 3D está vivo: respira, sigue el puntero o el dedo con la cabeza y los ojos, saluda si pasas encima (o lo
   tocas), habla mientras su globo está abierto y al final señala el botón de WhatsApp. No tiene sonido.
   Después del viaje acompaña hasta el final, siempre el mismo QoriBot (un solo modelo, un solo lienzo): grande en
   "Hola, soy QoriBot", pequeño a un lado de la pantalla en el resto, y otra vez grande en el cierre. Reacciona en tres
   momentos: en Recursos señala las descargas, en Servicios saluda y en el cierre entra caminando y señala WhatsApp.
   Imagen fija, de frente: "reducir movimiento", ahorro de datos y teléfonos o equipos lentos. */
(function () {
    'use strict';
    var guia = document.getElementById('qoribot-guia'); if (!guia) return;
    var paradas = Array.prototype.slice.call(document.querySelectorAll('.parada')), globos = paradas.map(function (p) { return p.querySelector('.globo'); });
    var cierre = document.querySelector('.cierre-guia'), cierreFoto = cierre && cierre.querySelector('.guia-cuerpo'), boton = document.querySelector('#cierre .btn-oro');
    var raiz = document.documentElement, menu = document.getElementById('mobile-nav'), barra = document.querySelector('.nav');
    var presenta = document.querySelector('.presenta'), presentaFoto = presenta && presenta.querySelector('.guia-cuerpo');
    var lado = document.getElementById('companero'), ladoFoto = lado && lado.querySelector('.guia-cuerpo');
    var recursos = document.getElementById('recursos'), servicios = document.getElementById('servicios');
    var aparte = false, lejos = 0, callado = -1, paradaVista = 0;      // en teléfono, mientras hay una tarjeta de pin abierta, sale caminando (lejos: de 0 a 1); al cerrarla vuelve, sin repetir su globo en esa parada (callado)
    var sitio = [], ancho = 1, W = 1, H = 1, suelo = 34, vertical = false, bot = null, abierto = -1, visible = false;
    var apoyo = paradas.map(function (p) { return p.querySelector('h1, .ficha'); }), textos = paradas.map(function (p) { return p.querySelector('.caja, .ficha'); });

    function medir() {
        W = window.innerWidth; H = window.innerHeight; vertical = W / H <= .9;
        ancho = guia.offsetWidth; suelo = parseFloat(getComputedStyle(guia).getPropertyValue('--suelo')) || 34;
        sitio = paradas.map(function (p, i) {
            if (!vertical) return { x: i ? textos[i].getBoundingClientRect().right + 34 : Math.max(24, (W - 1180) / 2 + 24) + 470 };
            return { x: i ? W - ancho - 22 : 14 };
        });
        cambia = true; if (!bot) acompana();
    }
    function curva(x) { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); }

    window.QORI_GUIA = { medir: medir, cuadro: function (e, dt, fijo) {
        if (!sitio.length) medir();
        fijo = fijo || !bot;
        var i = e.i, t = e.t, s = sitio[i], x = 0, llego = true, se = 1, k, q;
        var sale = vertical ? [0, .10] : [.02, .40], entra = vertical ? [.90, .985] : [.83, .985];      // en teléfono camina sobre el borde de la ficha: sale antes de que se cierre y entra cuando ya se abrió
        if (t > 0 && fijo) { if (t > .5) s = sitio[++i]; }
        else if (t > sale[0]) {
            // Sale y entra caminando por el borde derecho de la pantalla. Nunca se desvanece: su cara está completa en cada cuadro.
            // El botón de WhatsApp siempre queda por encima de él.
            if (t < sale[1]) { k = (t - sale[0]) / (sale[1] - sale[0]); llego = false; x = curva(k) * (W + ancho * .35 - s.x); }
            else if (t > entra[0]) { s = sitio[++i]; q = (t - entra[0]) / (entra[1] - entra[0]); x = (1 - curva(q)) * (W + ancho * .35 - s.x); llego = q > .97; }
            else se = 0;
        }
        var pide = aparte && vertical ? 1 : 0; lejos = fijo ? pide : lejos + Math.max(-dt * 1.7, Math.min(dt * 1.7, pide - lejos));
        if (lejos > 0) { x += curva(lejos) * (s.x + ancho / 2 < W / 2 ? -(s.x + ancho * 1.35) : W + ancho * .35 - s.x); llego = llego && lejos < .03; if (lejos === 1) se = 0; }
        // El suelo: en pantallas anchas, el borde de abajo; en teléfono, el borde de arriba de la ficha (o del título en la portada).
        var y = vertical ? H - apoyo[i].getBoundingClientRect().top + (i ? 0 : 12) : suelo;
        if (fijo && e.texto[i] < .5) se = 0;                                                        // la imagen fija aparece o no aparece: tampoco se desvanece
        guia.style.visibility = se ? 'visible' : 'hidden'; visible = !!se;
        guia.style.transform = 'translate(' + (s.x + x).toFixed(1) + 'px,' + (-y).toFixed(1) + 'px)';
        paradaVista = i; if (callado !== i) callado = -1;
        var a = llego && se && !(vertical && callado === i) ? i : -1; if (a !== abierto) { abierto = a; charla = .35; turno = 0; }
        globos.forEach(function (g, n) { if (g) g.classList.toggle('abierto', n === a); });
        latir();
    }, vivo: vivo, apagar: apagar, aparta: function (v) { aparte = v; if (v) callado = paradaVista; }, moviendo: function () { return vertical && lejos !== (aparte ? 1 : 0); } };

    /* ---------- Dónde está después del viaje ---------- */
    function parte(e) {                                                                               // cuánto se ve de su figura grande, de 0 a 1
        if (!e) return 0; var c = e.getBoundingClientRect(), t = barra ? barra.getBoundingClientRect().bottom : 0;
        return c.height ? Math.max(0, Math.min(c.bottom, H) - Math.max(c.top, t)) / c.height : 0;
    }
    function cabe() {                                                                                 // hay sitio para acompañar sin estorbar: ni menú abierto, ni teclado, ni pantalla muy baja
        var f = document.activeElement;
        return !!lado && lado.offsetWidth > 0 && !(menu && menu.classList.contains('open')) && !(ligero && f && /^(INPUT|SELECT|TEXTAREA)$/.test(f.tagName));
    }
    function destino() {
        var fin = document.getElementById('recorrido').getBoundingClientRect().bottom, t = barra ? barra.getBoundingClientRect().bottom : 0;
        if (fin > t + 24) return bot && !visible ? null : guia;                                       // todavía en el viaje: termina cuando sus botas ya pasaron bajo el menú
        var p = parte(presentaFoto), c = parte(cierreFoto);
        if (c > (casa === cierreFoto ? .12 : .40)) return cierreFoto;
        if (p > (casa === presentaFoto ? .10 : .22)) return presentaFoto;
        if (cierre && cierre.getBoundingClientRect().top < H * .5) return null;                        // pie de página
        return cabe() ? ladoFoto : null;
    }
    function acompana() {                                                                             // modo fijo: su imagen a un lado, solo cuando no está ya en grande
        if (!lado) return; var d = !bot && destino() === ladoFoto && parte(presentaFoto) < .05 && parte(cierreFoto) < .05;
        lado.classList.toggle('a-la-vista', !!d); raiz.classList.toggle('con-companero', !!d);
    }
    window.addEventListener('scroll', function () { if (!bot) acompana(); }, { passive: true });
    if (menu) new MutationObserver(function () { if (bot) latir(); else acompana(); }).observe(menu, { attributes: true, attributeFilter: ['class'] });
    document.addEventListener('focusin', function () { latir(); }); document.addEventListener('focusout', function () { setTimeout(latir, 50); });
    document.addEventListener('click', function (e) { if (e.target.closest('[data-saluda]') && bot && casa && !bot.andando()) { bot.gesto('saluda'); saludo = reloj; } });

    /* ---------- QoriBot en 3D ---------- */
    var lienzo, casa = null, cambia = true, antesX = 0, id = 0, antes = 0, puntero = null, toque = 0, charla = 0, turno = 0, encima = false, saludo = -9, reloj = 0, forzar = false, ligero = false, dpr = 1, escala = 100, alto = 1, largo = 1;
    var PIE = .16, suma = 0, n = 0, avisos = 0, encendido = false;
    var corre = 0, yendose = false, zona = '', aviso = 0, movio = 0;      // corre: px que le faltan para llegar a su sitio (entra y sale caminando)

    function vivo(op) {
        if (encendido || !window.IntersectionObserver) return; encendido = true; forzar = op.forzar; ligero = op.ligero;
        lienzo = document.createElement('canvas'); lienzo.className = 'guia-3d'; lienzo.setAttribute('aria-hidden', 'true');
        import('/assets/js/qoribot-3d.js?v=3').then(function (m) { return m.crearQoriBot({ lienzo: lienzo, ligero: ligero }); }).then(function (b) {
            bot = b; dpr = Math.min(window.devicePixelRatio || 1, 2); window.QORI_GUIA.bot = b;
            lienzo.addEventListener('webglcontextlost', function (e) { e.preventDefault(); apagar(); });
            raiz.classList.add('qoribot-vivo'); if (lado) lado.classList.remove('a-la-vista'); oculta(null);
            if (window.matchMedia('(hover: hover)').matches) document.addEventListener('pointermove', function (e) { if (e.pointerType !== 'touch') { puntero = { x: e.clientX, y: e.clientY }; movio = performance.now(); latir(); } }, { passive: true });
            var dedo = function (e) { var t = e.touches && e.touches[0]; if (t) { puntero = { x: t.clientX, y: t.clientY }; toque = performance.now() / 1000; latir(); } };
            document.addEventListener('touchstart', dedo, { passive: true }); document.addEventListener('touchmove', dedo, { passive: true });
            document.documentElement.addEventListener('pointerleave', function () { puntero = null; });
            document.addEventListener('visibilitychange', latir); window.addEventListener('scroll', latir, { passive: true });
            document.dispatchEvent(new CustomEvent('qoribot')); window.dispatchEvent(new Event('scroll')); latir();
        }).catch(function () { apagar(); });
    }
    function apagar() {                                                                                 // vuelve a la imagen fija
        if (presenta) presenta.closest('section').classList.add('lista');
        var b = bot; bot = window.QORI_GUIA.bot = null; if (casa) casa.classList.remove('con-3d'); casa = null; raiz.classList.remove('qoribot-vivo');
        [presenta, cierre, lado].forEach(function (e) { if (e) { e.style.transform = ''; e.style.visibility = ''; } }); if (id) cancelAnimationFrame(id); id = 0;
        if (lienzo && lienzo.parentNode) lienzo.parentNode.removeChild(lienzo);
        if (b) b.destruir(); window.dispatchEvent(new Event('scroll')); acompana();
    }
    function caja(a) { return a === cierreFoto ? cierre : a === presentaFoto ? presenta : a === ladoFoto ? lado : null; }      // lo que se mueve al entrar o salir
    function oculta(a) { [presentaFoto, cierreFoto, ladoFoto].forEach(function (e) { var c = e && caja(e); if (c) c.style.visibility = e === a ? 'visible' : 'hidden'; }); raiz.classList.toggle('con-companero', a === ladoFoto && !!a); }
    function fuera(a) {                                                                               // distancia hasta quedar fuera de la pantalla: por la izquierda, o por la derecha si a su izquierda hay texto
        var c = a.getBoundingClientRect(), x = c.left - corre, m = c.width * .3;
        return a === presentaFoto && x > W * .45 ? W - x + m : -(x + c.width + m);
    }
    function mudar(a) {                                                                                 // un solo lienzo: el viaje, su presentación, el costado o el cierre
        if (casa) casa.classList.remove('con-3d'); casa = a; a.appendChild(lienzo); cambia = true; bot.gesto(''); charla = .35; turno = 0; zona = ''; yendose = false; corre = 0;
        [presenta, cierre, lado].forEach(function (e) { if (e) e.style.transform = ''; }); oculta(a); if (a !== guia) { corre = fuera(a); caja(a).style.transform = 'translateX(' + corre.toFixed(1) + 'px)'; }
    }
    function ajustar() {
        cambia = false; escala = casa.offsetWidth * .718; alto = Math.round(escala * 2.42); largo = Math.round(escala * 2.3);
        lienzo.style.width = largo + 'px'; lienzo.style.height = alto + 'px'; lienzo.style.left = (casa.offsetWidth - largo) / 2 + 'px'; lienzo.style.bottom = -Math.round(escala * PIE) + 'px';
        bot.tamano(largo, alto, escala, dpr, Math.round(escala * PIE)); antesX = casa.getBoundingClientRect().left;
    }
    function latir() { if (bot && !id && !document.hidden) { antes = 0; id = requestAnimationFrame(cuadro); } }

    function cuadro(ahora) {
        id = 0; if (!bot) return;
        var d = destino(), a = casa;
        if (document.hidden) return;                                                                  // pestaña oculta: no gasta batería
        if (document.body.style.overflow === 'hidden') { setTimeout(latir, 400); return; }             // hay una ventana abierta encima
        var dt = antes ? (ahora - antes) / 1000 : 0;
        if (d !== casa) {
            if (casa === ladoFoto && casa && !(corre && yendose && Math.abs(corre - fuera(casa)) < 6)) yendose = true;      // del costado se va caminando antes de aparecer en grande
            else if (d) { mudar(d); a = d; }
            else { if (casa && casa !== guia) oculta(null); return; }                                  // no se ve: no gasta batería
        } else { yendose = false; if (a && a !== guia && caja(a).style.visibility !== 'visible') oculta(a); }
        if (!a) return;
        if (cambia) ajustar();
        if (!antes) antesX = a.getBoundingClientRect().left;
        // Quieto y sin nadie moviendo el puntero, basta la mitad de los cuadros
        if (dt && dt < .030 && (ligero || a === ladoFoto && ahora - movio > 1500) && !bot.andando() && !corre) { id = requestAnimationFrame(cuadro); return; }
        if (a !== guia && (corre || yendose)) {                                                       // camina a su paso hasta su sitio, o hasta salir
            var meta = yendose ? fuera(a) : 0, paso = escala * (yendose ? 2.6 : 1.8) * Math.min(dt, .05), falta = meta - corre;
            corre = Math.abs(falta) <= paso ? meta : corre + (falta > 0 ? paso : -paso); caja(a).style.transform = corre ? 'translateX(' + corre.toFixed(1) + 'px)' : '';
        }
        antes = ahora; reloj = ahora / 1000; if (dt > .5) dt = .05;
        var c = a.getBoundingClientRect(), avance = c.left - antesX; antesX = c.left; if (Math.abs(avance) > W * .7) avance = 0;
        var cx = c.left + c.width / 2, pie = c.bottom, cabeza = pie - escala * 1.45, m = [0, 0], b = null;
        if (puntero && toque && reloj - toque > 3) { puntero = null; toque = 0; }                       // suelta el dedo: vuelve a mirar al frente
        if (puntero) {
            m = [(puntero.x - cx) / (W * .34), (cabeza - puntero.y) / (H * .5)].map(function (v) { return Math.min(1, Math.max(-1, v)); });
            var toca = !yendose && Math.abs(puntero.x - cx) < c.width * .42 && puntero.y > pie - escala * 2 && puntero.y < pie;
            if (toca && !encima && reloj - saludo > 3.4 && !bot.andando()) { bot.gesto('saluda'); saludo = reloj; charla = .6; turno++; }
            encima = toca;
        } else encima = false;
        if (a === cierreFoto) {
            var r = boton.getBoundingClientRect(), l = c.left + c.width / 2 - largo / 2, ar = pie + escala * PIE - alto; b = { x: r.left + Math.min(r.width * .16, 40) - l, y: r.top + r.height / 2 - ar };
            if (!corre && !bot.haciendo() && !bot.andando() && c.top < H * .92 && c.bottom > 60 && (charla -= dt) <= 0) { bot.gesto('senala'); charla = 2.2; }
        } else if (a === ladoFoto) {
            var z = medio(recursos) ? 'recursos' : medio(servicios) ? 'servicios' : '';
            if (z !== zona) { zona = z; aviso = .25; if (bot.haciendo() === 'senala') bot.gesto(''); }
            if (zona === 'recursos') { b = descarga(c, pie); if (b && bot.haciendo() === 'senala') m = [.75, .55]; }      // mientras señala, también mira hacia allá
            if (zona && !corre && !yendose && !bot.haciendo() && !bot.andando() && (aviso -= dt) <= 0) { bot.gesto(zona === 'recursos' ? 'senala' : 'saluda'); saludo = reloj; aviso = 7; }
        } else if (a === presentaFoto) {
            // aquí solo respira y mira: el saludo es al pasar el puntero, al tocarlo o con "Conoce a QoriBot"
        } else if (abierto >= 0 && !bot.haciendo() && !bot.andando()) {                                // gesticula mientras su globo está abierto
            if ((charla -= dt) <= 0) { bot.gesto(abierto === 0 && !turno ? 'saluda' : 'habla'); if (!turno++ && !abierto) saludo = reloj; charla = turno < 2 ? .4 : 2.6; }
        } else if (abierto < 0 && bot.haciendo() && bot.haciendo() !== 'saluda') bot.gesto('');
        bot.cuadro(Math.min(dt, .05), { avance: avance, mira: m, boton: b, alza: a === ladoFoto ? 1.32 : 0 });
        if (!a.classList.contains('con-3d')) a.classList.add('con-3d');
        if (dt) vigilar(dt); id = requestAnimationFrame(cuadro);
    }
    function medio(e) { if (!e) return false; var q = e.getBoundingClientRect(); return q.top < H * .62 && q.bottom > H * .42; }
    function descarga(c, pie) {                                                                      // el botón de descarga más cercano al centro de la pantalla, en px del lienzo
        var mejor = null, dm = 1e9; recursos.querySelectorAll('a[href*="/Downloads/"]').forEach(function (e) { var q = e.getBoundingClientRect(), y = q.top + q.height / 2, k = Math.abs(y - H * .5); if (y > 80 && y < H - 110 && k < dm) { dm = k; mejor = q; } });
        return mejor && { x: mejor.left + mejor.width / 2 - (c.left + c.width / 2 - largo / 2), y: mejor.top + mejor.height / 2 - (pie + escala * PIE - alto) };
    }
    // Si el equipo no lo mueve con fluidez: primero menos resolución; si no alcanza, imagen fija.
    function vigilar(dt) {
        if (forzar || dt > .4) return; if (++n <= 12) return; suma += dt; if (n < 60) return;
        var medio = suma / 48; suma = 0; n = 0; if (medio < .046) return;
        if (dpr > 1) { dpr = 1; cambia = true; } else if (++avisos > 1) apagar();
    }
    window.addEventListener('resize', medir); window.addEventListener('load', medir);
})();
