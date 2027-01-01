/* QORI AI: QoriBot, el guía del viaje. Camina por el suelo (nunca vuela): sale de escena de lado cuando
   la cámara viaja y entra caminando en la parada siguiente. Dónde está depende solo del avance de la página
   (lo manda inicio.js), así que al subir vuelve por el mismo camino.
   En 3D está vivo: respira, sigue el puntero o el dedo con la cabeza y los ojos, saluda si pasas encima (o lo
   tocas), habla mientras su globo está abierto y al final señala el botón de WhatsApp. No tiene sonido.
   En cada parada dice dos o tres frases, un globo tras otro (textos en _data/guia.yml): ver "Lo que dice" y "Dónde va cada globo".
   En la franja El Oro de la Semana señala el formulario: de pie bajo la franja o, en teléfono, en su sitio de siempre.
   Después del viaje acompaña hasta el final, siempre el mismo QoriBot (un solo modelo, un solo lienzo): grande en
   "Hola, soy QoriBot", pequeño a un lado de la pantalla en el resto, y otra vez grande en el cierre. Reacciona en tres
   momentos: en Recursos señala las descargas, en Servicios saluda y en el cierre entra caminando y señala WhatsApp.
   Imagen quieta: solo con "reducir movimiento". En un equipo lento baja su resolución y sus cuadros, pero no se detiene; si el sistema le
   quita la tarjeta gráfica (Android lo hace al cambiar de aplicación), vuelve solo; y donde el 3D no puede, respira y se balancea su imagen. */
(function () {
    'use strict';
    var guia = document.getElementById('qoribot-guia'); if (!guia) return;
    var paradas = Array.prototype.slice.call(document.querySelectorAll('.parada')), globos = paradas.map(function (p) { return p.querySelector('.globo'); });
    var cierre = document.querySelector('.cierre-guia'), cierreFoto = cierre && cierre.querySelector('.guia-cuerpo'), boton = document.querySelector('#cierre .btn-oro');
    var raiz = document.documentElement, menu = document.getElementById('mobile-nav'), barra = document.querySelector('.nav');
    var presenta = document.querySelector('.presenta'), presentaFoto = presenta && presenta.querySelector('.guia-cuerpo');
    var lado = document.getElementById('companero'), ladoFoto = lado && lado.querySelector('.guia-cuerpo');
    var banda = document.getElementById('banda-guia'), bandaFoto = banda && banda.querySelector('.guia-cuerpo'), franja = document.getElementById('oro-banda'), campo = franja && franja.querySelector('input[type=email]'), escena = document.getElementById('escena');
    var recursos = document.getElementById('recursos'), servicios = document.getElementById('servicios');
    var aparte = false, lejos = 0, callado = -1, paradaVista = 0, seVa = 0;      // en teléfono, mientras hay una tarjeta de pin abierta, sale caminando (lejos: de 0 a 1); al cerrarla vuelve, sin repetir su globo en esa parada (callado)
    var sitio = [], ancho = 1, W = 1, H = 1, suelo = 34, vertical = false, bot = null, abierto = -1, visible = false, altoOro = 0;
    var apoyo = paradas.map(function (p) { return p.querySelector('h1, .ficha'); }), textos = paradas.map(function (p) { return p.querySelector('.caja, .ficha'); });

    function medir() {
        W = window.innerWidth; H = window.innerHeight; vertical = W / H <= .9;
        ancho = guia.offsetWidth; suelo = parseFloat(getComputedStyle(guia).getPropertyValue('--suelo')) || 34;
        sitio = paradas.map(function (p, i) {
            if (!vertical) return { x: i ? textos[i].getBoundingClientRect().right + 34 : Math.max(24, (W - 1180) / 2 + 24) + 470 };
            return { x: i ? W - ancho - 22 : 14 };
        });
        cambia = true;
        var k = [W, H, !!(escena && escena.mapa), document.fonts ? document.fonts.status : ''].join();      // los globos solo se vuelven a acomodar si algo cambió
        if (k !== clave) {
            clave = k; lugares = []; if (abierto >= 0) acomoda(abierto);
            var g = vGlobo('.banda-guia'); if (g) { altoOro = cine(g, W < 768 ? W - 172 : 350)[1]; raiz.style.setProperty('--globo-oro', altoOro + 'px'); }
            g = vGlobo('.cierre-guia'); if (g) alCierre(g);
        }
        if (!bot) acompana();
    }
    // El del cierre: entre el borde de la pantalla y el título, sin tocarlo; la punta sigue saliendo de él. En pantallas angostas va a su lado o, en teléfono, encima.
    function alCierre(g) {
        g.style.setProperty('--cx', '0px'); if (vertical || W <= 1180) { cine(g, Math.min(350, W < 768 ? W - 48 : 350)); return; }
        var r = document.createRange(); r.selectNodeContents(document.querySelector('#cierre h2'));
        var tope = Math.min.apply(0, Array.prototype.map.call(r.getClientRects(), function (q) { return q.left; })) - 22, x = Math.max(24, (W - 1180) / 2 + 24), b = cine(g, Math.min(350, tope - 24))[0];
        g.style.setProperty('--cx', Math.min(0, tope - b - x) + 'px');
    }
    function vGlobo(s) { return document.querySelector(s + ' .globo'); }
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
        // También sale de la escena cuando le toca ir a la franja El Oro de la Semana.
        var paso = dt * (vertical ? 1.7 : .95); seVa = aparte && vertical || enZona() || bot && casa && casa === bandaFoto ? 1 : 0; lejos = fijo ? seVa : lejos + Math.max(-paso, Math.min(paso, seVa - lejos));
        if (lejos > 0) { x += curva(lejos) * (s.x + ancho / 2 < W / 2 ? -(s.x + ancho * 1.35) : W + ancho * .35 - s.x); llego = llego && lejos < .03; if (lejos === 1) se = 0; }
        // El suelo: en pantallas anchas, el borde de abajo; en teléfono, el borde de arriba de la ficha (o del título en la portada).
        var y = vertical ? H - apoyo[i].getBoundingClientRect().top + (i ? 0 : 12) : suelo;
        if (fijo && e.texto[i] < .5) se = 0;                                                        // la imagen fija aparece o no aparece: tampoco se desvanece
        guia.style.visibility = se ? 'visible' : 'hidden'; visible = !!se;
        guia.style.transform = 'translate(' + (s.x + x).toFixed(1) + 'px,' + (-y).toFixed(1) + 'px)';
        paradaVista = i; if (callado !== i) callado = -1;
        var a = llego && se && !(vertical && callado === i) && !(i === 3 && pasada()) ? i : -1; if (a !== abierto) { abierto = a; charla = .35; turno = 0; if (a >= 0) acomoda(a); }
        voces.forEach(function (v, n) { v(n === a); });
        latir();
    }, vivo: vivo, suave: suave, aparta: function (v) { aparte = v; if (v) callado = paradaVista; }, moviendo: function () { return lejos !== seVa; } };

    /* ---------- Lo que dice: una frase por globo, de a una; se queda en la última. Al salir de la parada se detiene y al volver empieza de nuevo ---------- */
    function voz(g) {
        if (!g) return function () {};
        var L = g.querySelectorAll('.frase'), n = 0, reloj = 0, si = false;
        function pon(k) {
            n = k; clearTimeout(reloj); for (var i = 0; i < L.length; i++) L[i].classList.toggle('ve', i === k);
            if (k < L.length - 1) reloj = setTimeout(sigue, Math.max(4000, L[k].textContent.length / 15 * 1000));      // lo que toma leerla: 1 segundo cada 15 letras, 4 como mínimo
        }
        function sigue() { if (document.hidden || document.body.style.overflow === 'hidden') reloj = setTimeout(sigue, 700); else pon(n + 1); }      // con la pestaña oculta o una ventana encima, espera
        g.addEventListener('click', function () { if (si && n < L.length - 1) pon(n + 1); });
        return function (v) { if (v === si) return; si = v; g.classList.toggle('abierto', v); if (v) pon(0); else clearTimeout(reloj); };
    }
    function pasada() {                                                                               // la Selva, última parada: su globo ya subió hasta el menú
        var g = globos[3], q = g && g.getBoundingClientRect(); return !!q && q.top < (barra ? barra.getBoundingClientRect().bottom : 0) - 12;
    }
    window.addEventListener('scroll', function () { if (abierto === 3 && pasada()) { abierto = -1; voces[3](false); } }, { passive: true });
    var voces = globos.map(voz), globoCierre = document.querySelector('.cierre-guia .globo'), vozCierre = voz(globoCierre), vozOro = voz(banda && banda.querySelector('.globo')), antesOro = false;
    function atiende() {                                                                              // los globos que no son del viaje: El Oro de la Semana y el cierre
        var oro = enBanda(), q = globoCierre && globoCierre.getBoundingClientRect();
        if (oro !== antesOro) { antesOro = oro; window.dispatchEvent(new Event('scroll')); }           // la escena tiene que saberlo aunque la página no se mueva
        vozOro(bot ? casa === bandaFoto && !corre && !yendose && oro : !!banda && banda.classList.contains('a-la-vista'));
        vozCierre(!!q && q.height > 0 && q.top > (barra ? barra.offsetHeight : 0) - q.height * .3 && q.bottom < H + q.height * .4 && (!bot || casa === cierreFoto && !corre));
    }

    /* ---------- Dónde va cada globo del viaje: lo más cerca posible de él, sin tapar pines, textos, botones ni el sitio de la tarjeta ---------- */
    var lugares = [], clave = '';
    function cine(g, w) {                                                                             // el globo se ciñe a su línea más larga: devuelve lo que mide con un ancho máximo de w
        g.style.transition = 'none'; g.style.transform = 'none'; g.style.setProperty('--ancho', w + 'px'); var r = document.createRange(), a = 1e9, z = 0, e = getComputedStyle(g);
        g.querySelectorAll('.frase').forEach(function (f) { r.selectNodeContents(f); for (var k = 0, L = r.getClientRects(); k < L.length; k++) { a = Math.min(a, L[k].left); z = Math.max(z, L[k].right); } });
        var t = Math.ceil(z - a + parseFloat(e.paddingLeft) + parseFloat(e.paddingRight)) + 1; if (t < w) g.style.setProperty('--ancho', t + 'px'); var m = [g.offsetWidth, g.offsetHeight, Math.min(t, w)]; g.style.transition = g.style.transform = ''; return m;
    }
    function acomoda(i) {
        var g = globos[i]; if (!g || lugares[i] || !W) return; lugares[i] = true;
        var o = g.parentElement.getBoundingClientRect(), M = escena.mapa && escena.mapa.zonas ? escena.mapa.zonas(i) : [], E = [], s = sitio[i], j;
        function caja(q, m) { if (q.width) E.push([q.left - o.left - m, q.top - o.top - m, q.right - o.left + m, q.bottom - o.top + m]); }
        M.forEach(function (z) { if (z[4]) { E.push([z[0] - 34, z[1] - 32, z[2] + 34, z[3]]); } else E.push([z[0] - 7, z[1] - 7, z[2] + 7, z[3] + 7]); });      // z[4]: el nombre de una región
        // La ficha, en su sitio final aunque todavía esté subiendo
        var f = apoyo[i], cima = i ? f.offsetTop : f.getBoundingClientRect().top - o.top; if (i) E.push([f.offsetLeft - 10, cima - 10, f.offsetLeft + f.offsetWidth + 10, cima + f.offsetHeight + 10]);
        else textos[0].querySelectorAll('h1, p, a').forEach(function (e) { if (e.matches('a')) return caja(e.getBoundingClientRect(), 8); var r = document.createRange(); r.selectNodeContents(e); for (var k = 0, L = r.getClientRects(); k < L.length; k++) caja(L[k], 4); });
        var izq = Math.max(24, (W - 1180) / 2 + 24), techo = (barra ? barra.offsetHeight : 0) + 4, piso = W < 1360 ? H - 100 : H - 10, w0 = document.querySelector('.wa-flotante');
        if (!vertical) E.push([izq, 0, izq + 440, H]); if (w0 && W >= 1360) { var q = w0.getBoundingClientRect(); E.push([q.left - 10, q.top - 10, W, H]); }
        var pie = vertical ? cima + (i ? 0 : -12) : H - suelo, ax = s.x + ancho / 2, boca = pie - ancho * 1.02;
        E.push([s.x - ancho * .16, pie - ancho * 1.5, s.x + ancho * 1.16, pie]);                        // él, con los brazos abiertos
        g.classList.remove('muelle', 'justo'); var letra = getComputedStyle(g), renglon = parseFloat(letra.lineHeight) || 23, relleno = parseFloat(letra.paddingTop) * 2, cuerpo = parseFloat(letra.fontSize);
        function libre(l, t, r, b) { for (j = 0; j < E.length; j++) if (l < E[j][2] && r > E[j][0] && t < E[j][3] && b > E[j][1]) return false; return true; }
        var mejor = null, menos = 1e9, ultimo = ''; g.classList.toggle('mueve', g.classList.contains('puesto') && g.classList.contains('abierto')); g.classList.add('puesto');      // si ya estaba a la vista, se desliza
        // Si no hay sitio con el margen interior de siempre (teléfonos muy bajos), se intenta con uno más justo. La letra no cambia.
        for (var justo = 0; justo < 2 && !mejor; justo++) for (var w = Math.min(380, W - 16); w >= 180; w -= 12) {
            g.classList.toggle('justo', !!justo); var med = cine(g, w), b = med[0], h = med[1]; if (b + 'x' + h === ultimo) continue; ultimo = b + 'x' + h; var lineas = Math.round((h - (justo ? 12 : relleno)) / (justo ? cuerpo * 1.3 : renglon));
            for (var y = techo; y + h <= piso; y += 5) for (var x = 8; x + b <= W - 8; x += 5) {
                var dx = Math.max(x - ax, 0, ax - x - b), dy = Math.max(y - boca, 0, boca - y - h), c = Math.hypot(dx, dy) + h * .4 + Math.max(0, lineas - 3) * 100; if (c >= menos) continue;
                // La punta del globo mira hacia él: por el costado si están a la misma altura; si no, por abajo o por arriba.
                var lado = dx > 0 && dx >= dy, px = lado ? 0 : Math.min(Math.max(ax - x, 26), b - 26), py = lado ? Math.min(Math.max(boca - y, 18), h - 18) : 0, izqda = ax < x;
                if (!libre(x, y, x + b, y + h) || (lado ? !libre(izqda ? x - 13 : x + b, y + py - 9, izqda ? x : x + b + 13, y + py + 9) : boca > y ? !libre(x + px - 10, y + h, x + px + 10, y + h + 13) : !libre(x + px - 10, y - 13, x + px + 10, y))) continue;
                menos = c; mejor = [x, y, b, lado ? (izqda ? 'izq' : 'der') : boca > y ? 'abajo' : 'arriba', lado ? py : px, med[2], justo, lineas];
            }
        }
        // En teléfono, si junto a él no entra en tres líneas y abajo sí queda más corto: al muelle, la franja negra de abajo, a la izquierda de WhatsApp.
        if (!mejor || W < 768 && mejor[7] > 3) {
            var era = g.className; g.classList.remove('puesto', 'justo', 'mueve'); g.classList.add('muelle'); var m = cine(g, W - 94)[1];
            if (!mejor || Math.round((m - 14) / 19.5) < mejor[7]) { raiz.style.setProperty('--globo-muelle', m + 'px'); lugares[i] = 'muelle'; return; }
            g.className = era;
        }
        g.classList.add('puesto');
        g.classList.toggle('justo', !!mejor[6]); g.style.setProperty('--ancho', mejor[5] + 'px'); g.style.setProperty('--gx', mejor[0] + 'px'); g.style.setProperty('--gy', mejor[1] + 'px'); g.style.setProperty('--punta', mejor[4] + 'px'); g.dataset.punta = mejor[3] + (/izq|der/.test(mejor[3]) && boca < mejor[1] - 8 ? ' sube' : ''); lugares[i] = mejor;
    }

    /* ---------- Dónde está después del viaje ---------- */
    function enBanda() { return enZona() && document.activeElement !== campo && !(menu && menu.classList.contains('open')); }      // le toca estar ahí, y nadie escribe su correo
    function enZona() {                                                                               // la franja El Oro de la Semana está a la vista
        if (!banda || !campo || !banda.offsetWidth) return false;
        var t = barra ? barra.getBoundingClientRect().bottom : 0, m = casa === bandaFoto || banda.classList.contains('a-la-vista') ? 36 : 0, q = campo.getBoundingClientRect(), r = franja.getBoundingClientRect();
        return W < 768 ? q.top > t + 8 - m && q.bottom < H - Math.max(104, altoOro + 14) + m : r.top > t - 24 - m && r.bottom + 128 < (W < 1360 ? H - 92 : H) + m;
    }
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
        var salio = guia.getBoundingClientRect().bottom < t + 6, oro = enBanda();
        if (oro && (fin <= t + 24 || salio || !visible)) return bandaFoto;
        if (fin > t + 24 && !(salio && W < 768)) return bot && !visible ? null : guia;                 // todavía en el viaje: termina cuando sus botas ya pasaron bajo el menú
        var p = parte(presentaFoto), c = parte(cierreFoto);
        if (c > (casa === cierreFoto ? .12 : .40)) return cierreFoto;
        if (p > (casa === presentaFoto ? .10 : .22)) return presentaFoto;
        if (cierre && cierre.getBoundingClientRect().top < H * .5) return null;                        // pie de página
        return cabe() ? ladoFoto : null;
    }
    function acompana() {                                                                             // modo fijo: su imagen a un lado, solo cuando no está ya en grande
        if (!lado) return; var d = !bot && destino() === ladoFoto && parte(presentaFoto) < .05 && parte(cierreFoto) < .05;
        lado.classList.toggle('a-la-vista', !!d); if (banda) banda.classList.toggle('a-la-vista', !bot && enBanda()); raiz.classList.toggle('con-companero', !!d || W < 768 && enBanda()); atiende();
    }
    window.addEventListener('scroll', function () { if (!bot) acompana(); }, { passive: true });
    if (menu) new MutationObserver(function () { if (bot) latir(); else acompana(); }).observe(menu, { attributes: true, attributeFilter: ['class'] });
    function revisa() { if (bot) latir(); else acompana(); }
    document.addEventListener('focusin', revisa); document.addEventListener('focusout', function () { setTimeout(revisa, 50); });
    document.addEventListener('click', function (e) { if (e.target.closest('[data-saluda]') && bot && casa && !bot.andando()) { bot.gesto('saluda'); saludo = reloj; } });

    /* ---------- QoriBot en 3D ---------- */
    var lienzo, casa = null, cambia = true, antesX = 0, id = 0, antes = 0, puntero = null, toque = 0, charla = 0, turno = 0, encima = false, saludo = -9, reloj = 0, forzar = false, ligero = false, dpr = 1, escala = 100, alto = 1, largo = 1;
    var PIE = .16, suma = 0, n = 0, avisos = 0, encendido = false, pulso = 1 / 60, previo = 0, cada = 30, intentos = 0, cayo = 0;      // pulso: lo que tarda la pantalla entre cuadro y cuadro · cada: cuadros por segundo a los que se dibuja cuando ahorra
    var corre = 0, yendose = false, zona = '', aviso = 0, movio = 0;      // corre: px que le faltan para llegar a su sitio (entra y sale caminando)

    function vivo(op) {
        if (encendido || !window.IntersectionObserver) return; encendido = true; forzar = op.forzar; ligero = op.ligero;
        var l = lienzo = document.createElement('canvas'); lienzo.className = 'guia-3d'; lienzo.setAttribute('aria-hidden', 'true');
        import('/assets/js/qoribot-3d.js?v=4').then(function (m) { return m.crearQoriBot({ lienzo: lienzo, ligero: ligero }); }).then(function (b) {
            bot = b; dpr = dpr0 || Math.min(window.devicePixelRatio || 1, 2); window.QORI_GUIA.bot = b; suave(false);
            l.addEventListener('webglcontextlost', function (e) { e.preventDefault(); if (bot === b) { apagar(); vuelve(op); } });
            raiz.classList.add('qoribot-vivo'); [lado, banda].forEach(function (e) { if (e) e.classList.remove('a-la-vista'); }); oculta(null);
            if (!oye) { oye = true;
            if (window.matchMedia('(hover: hover)').matches) document.addEventListener('pointermove', function (e) { if (e.pointerType !== 'touch') { puntero = { x: e.clientX, y: e.clientY }; movio = performance.now(); latir(); } }, { passive: true });
            var dedo = function (e) { var t = e.touches && e.touches[0]; if (t) { puntero = { x: t.clientX, y: t.clientY }; toque = performance.now() / 1000; latir(); } };
            document.addEventListener('touchstart', dedo, { passive: true }); document.addEventListener('touchmove', dedo, { passive: true });
            document.documentElement.addEventListener('pointerleave', function () { puntero = null; });
            document.addEventListener('visibilitychange', latir); window.addEventListener('scroll', latir, { passive: true });
            }
            document.dispatchEvent(new CustomEvent('qoribot')); window.dispatchEvent(new Event('scroll')); latir();
        }).catch(function () { apagar(); vuelve(op); });
    }
    var dpr0 = 0, oye = false;
    function suave(v) { raiz.classList.toggle('qori-suave', v && !bot); }                               // su imagen respira y se balancea: mientras llega el 3D, o donde no puede
    function vuelve(op) {                                                                             // se le cayó el 3D (o no bajó): lo intenta otra vez, cada vez con más calma, con la página a la vista
        if (performance.now() - cayo > 6e4) intentos = 0; cayo = performance.now(); if (++intentos > 5) return;
        setTimeout(function otra() { if (document.hidden) document.addEventListener('visibilitychange', function v() { if (!document.hidden) { document.removeEventListener('visibilitychange', v); setTimeout(otra, 300); } }); else { encendido = false; vivo(op); } }, 900 * intentos * intentos);
    }
    function apagar() {                                                                                 // vuelve a su imagen, que sigue respirando
        if (presenta) presenta.closest('section').classList.add('lista');
        var b = bot; bot = window.QORI_GUIA.bot = null; if (casa) casa.classList.remove('con-3d'); casa = null; raiz.classList.remove('qoribot-vivo');
        [presenta, cierre, lado, banda].forEach(function (e) { if (e) { e.style.transform = ''; e.style.visibility = ''; } }); if (id) cancelAnimationFrame(id); id = 0;
        if (lienzo && lienzo.parentNode) lienzo.parentNode.removeChild(lienzo);
        if (b) b.destruir(); suave(true); window.dispatchEvent(new Event('scroll')); acompana();
    }
    function caja(a) { return a === cierreFoto ? cierre : a === presentaFoto ? presenta : a === ladoFoto ? lado : a === bandaFoto ? banda : null; }      // lo que se mueve al entrar o salir
    function oculta(a) { [presentaFoto, cierreFoto, ladoFoto, bandaFoto].forEach(function (e) { var c = e && caja(e); if (c) c.style.visibility = e === a ? 'visible' : 'hidden'; }); raiz.classList.toggle('con-companero', !!a && (a === ladoFoto || a === bandaFoto && W < 768)); }
    function fuera(a) {                                                                               // distancia hasta quedar fuera de la pantalla: por la izquierda, o por la derecha si a su izquierda hay texto
        var c = a.getBoundingClientRect(), x = c.left - corre, m = c.width * .3;
        return a === presentaFoto && x > W * .45 ? W - x + m : -(x + c.width + m);
    }
    function chico(a) { return !!a && (a === ladoFoto || a === bandaFoto); }                              // sus dos sitios pequeños; en teléfono son el mismo
    function mudar(a) {                                                                                 // un solo lienzo: el viaje, la franja, su presentación, el costado o el cierre
        var sigue = W < 768 && chico(casa) && chico(a) && !yendose; if (casa) casa.classList.remove('con-3d'); casa = a; a.appendChild(lienzo); cambia = true; bot.gesto(''); charla = .35; turno = 0; zona = ''; yendose = false; corre = 0;
        [presenta, cierre, lado, banda].forEach(function (e) { if (e) e.style.transform = ''; }); oculta(a); if (a !== guia && !sigue) { corre = fuera(a); caja(a).style.transform = 'translateX(' + corre.toFixed(1) + 'px)'; }
    }
    function ajustar() {
        cambia = false; escala = casa.offsetWidth * .718; alto = Math.round(escala * 2.42); largo = Math.round(escala * 2.3);
        lienzo.style.width = largo + 'px'; lienzo.style.height = alto + 'px'; lienzo.style.left = (casa.offsetWidth - largo) / 2 + 'px'; lienzo.style.bottom = -Math.round(escala * PIE) + 'px';
        bot.tamano(largo, alto, escala, dpr, Math.round(escala * PIE)); antesX = casa.getBoundingClientRect().left;
    }
    function latir() { if (bot && !id && !document.hidden) { antes = previo = 0; id = requestAnimationFrame(cuadro); } }

    function cuadro(ahora) {
        id = 0; if (!bot) return; atiende();
        var late = previo ? (ahora - previo) / 1000 : 0; previo = ahora; if (late > 0 && late < .4) { pulso += (late - pulso) * .1; vigilar(late); if (!bot) return; }
        var d = destino(), a = casa;
        if (document.hidden) return;                                                                  // pestaña oculta: no gasta batería
        if (document.body.style.overflow === 'hidden') { setTimeout(latir, 400); return; }             // hay una ventana abierta encima
        var dt = antes ? (ahora - antes) / 1000 : 0;
        if (d !== casa) {
            if (chico(casa) && !(W < 768 && chico(d)) && !(corre && yendose && Math.abs(corre - fuera(casa)) < 6)) yendose = true;      // de sus sitios pequeños se va caminando antes de aparecer en otro
            else if (d) { mudar(d); a = d; }
            else { if (casa && casa !== guia) oculta(null); if (casa === bandaFoto && casa) { casa.classList.remove('con-3d'); casa = null; yendose = false; corre = 0; window.dispatchEvent(new Event('scroll')); } return; }                                  // no se ve: no gasta batería
        } else { yendose = false; if (a && a !== guia && caja(a).style.visibility !== 'visible') oculta(a); }
        if (!a) return;
        if (cambia) ajustar();
        if (!antes) antesX = a.getBoundingClientRect().left;
        // Quieto y sin nadie moviendo el puntero, basta con unos 30 cuadros por segundo: dibuja en el cuadro de la pantalla más cercano a ese ritmo
        if (dt && (cada < 30 || (ligero || chico(a) && ahora - movio > 1500) && !bot.andando() && !corre) && dt + pulso / 2 < 1 / cada) { id = requestAnimationFrame(cuadro); return; }
        if (a !== guia && (corre || yendose)) {                                                       // camina a su paso hasta su sitio, o hasta salir
            var meta = yendose ? fuera(a) : 0, paso = escala * (yendose ? 2.6 : 1.8) * Math.min(dt, .1), falta = meta - corre;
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
        } else if (a === bandaFoto) {
            var u = campo.getBoundingClientRect(), xl = c.left + c.width / 2 - largo / 2, yl = pie + escala * PIE - alto; b = { x: u.left + Math.min(u.width * .5, 150) - xl, y: u.top + u.height / 2 - yl }; if (W >= 768) b.y = Math.min(b.y, alto * .5 - (b.x - largo / 2) * .55);      // el formulario queda arriba y lejos: levanta el brazo para que se note
            if (!puntero) m = [.7, .5]; if (!corre && !yendose && !bot.haciendo() && !bot.andando() && (charla -= dt) <= 0) { bot.gesto('senala'); charla = 2.4; }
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
        bot.cuadro(Math.min(dt, .1), { avance: avance, mira: m, boton: b, alza: chico(a) ? 1.32 : 0 });
        if (!a.classList.contains('con-3d')) a.classList.add('con-3d');
        id = requestAnimationFrame(cuadro);
    }
    function medio(e) { if (!e) return false; var q = e.getBoundingClientRect(); return q.top < H * .62 && q.bottom > H * .42; }
    function descarga(c, pie) {                                                                      // el botón de descarga más cercano al centro de la pantalla, en px del lienzo
        var mejor = null, dm = 1e9; recursos.querySelectorAll('a[href*="/Downloads/"]').forEach(function (e) { var q = e.getBoundingClientRect(), y = q.top + q.height / 2, k = Math.abs(y - H * .5); if (y > 80 && y < H - 110 && k < dm) { dm = k; mejor = q; } });
        return mejor && { x: mejor.left + mejor.width / 2 - (c.left + c.width / 2 - largo / 2), y: mejor.top + mejor.height / 2 - (pie + escala * PIE - alto) };
    }
    // Si la pantalla no va fluida: menos resolución y luego menos cuadros. Mide lo que tarda la pantalla, no los cuadros que él se salta para ahorrar batería.
    // Solo si aun así el equipo casi no responde (menos de 7 cuadros por segundo, varias veces seguidas) deja el 3D, y su imagen sigue moviéndose.
    function vigilar(late) {
        if (forzar || ++n <= 12) return; suma += late; if (n < 60) return;
        var medio = suma / 48; suma = 0; n = 0; if (medio < .046) { avisos = 0; return; }
        if (dpr > 1) { dpr = dpr0 = Math.max(1, dpr * .7); cambia = true; } else if (dpr > .75) { dpr = dpr0 = .75; cambia = true; } else if (cada > 15) cada = cada > 20 ? 20 : 15; else if (medio > .15 && ++avisos > 3) apagar();
    }
    window.addEventListener('resize', medir); window.addEventListener('load', medir); if (document.fonts && document.fonts.ready) document.fonts.ready.then(medir);
})();
