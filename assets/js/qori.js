/* QORI AI: script compartido de todas las páginas.
   - Menú móvil.
   - Botón de sonido (apagado de fábrica).
   - Medición de los clics a WhatsApp y de las descargas gratuitas.
   - Formularios .oro-form -> Brevo en segundo plano, con honeypot. */
(function () {
    'use strict';

    // ---- Menú móvil ----
    var btn = document.getElementById('nav-toggle');
    var panel = document.getElementById('mobile-nav');
    function menu(open) {
        panel.classList.toggle('open', open);
        btn.classList.toggle('open', open);
        btn.setAttribute('aria-expanded', String(open));
        btn.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
    }
    if (btn && panel) {
        btn.addEventListener('click', function () { menu(!panel.classList.contains('open')); });
        // Se cierra al elegir un enlace, al tocar fuera y con Escape.
        document.addEventListener('click', function (e) {
            if (!panel.classList.contains('open') || btn.contains(e.target)) return;
            if (e.target.closest('#mobile-nav a') || !panel.contains(e.target)) menu(false);
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && panel.classList.contains('open')) { menu(false); btn.focus(); }
        });
    }

    // ---- Sonido opcional: apagado hasta que el visitante lo enciende. Recién ahí se bajan sonido.js y el audio ----
    // El botón dice siempre la verdad: encendido solo si de veras suena. Si la última vez quedó encendido, al llegar (por un enlace,
    // el logo, atrás o adelante) la música vuelve sola cuando el navegador lo permite; si no, con el primer toque, clic o tecla.
    var son = document.getElementById('sonido'), Contexto = window.AudioContext || window.webkitAudioContext, ctx, quiere = false, espera = false;
    var GESTOS = ['pointerdown', 'pointerup', 'touchend', 'keydown', 'click'];
    function recuerda(v) {
        try { if (v === undefined) return localStorage.getItem('qori-sonido') === '1'; localStorage.setItem('qori-sonido', v ? '1' : '0'); } catch (e) {}
        return quiere;
    }
    function pinta(v) {
        son.setAttribute('aria-pressed', v);
        son.setAttribute('aria-label', v ? 'Silenciar' : 'Activar sonido');
    }
    function revisa() {                           // ¿suena de verdad? Si debería y no, queda listo para el primer toque
        if (document.hidden) return;
        var va = quiere && !!ctx && ctx.state === 'running';
        pinta(va);
        if (espera !== (quiere && !va)) {
            espera = !espera;
            GESTOS.forEach(function (g) { document[espera ? 'addEventListener' : 'removeEventListener'](g, primerToque, true); });
        }
    }
    function mandaSonido() {
        if (quiere && !ctx) { ctx = new Contexto(); ctx.onstatechange = revisa; }
        if (!ctx) return;
        if (quiere) ctx.resume().catch(function () {});
        import('/assets/js/sonido.js?v=5').then(function (m) { m.sonar(ctx, quiere); }).catch(function () { quiere = false; revisa(); });
    }
    function primerToque(e) {
        if (son.contains(e.target) || (navigator.userActivation && !navigator.userActivation.isActive)) return;      // el botón tiene su propio clic
        mandaSonido();
    }
    function regresa() {                          // al llegar a la página: ¿deja el navegador que suene solo?
        quiere = recuerda();
        if (!quiere) { if (ctx) mandaSonido(); revisa(); return; }
        if (!ctx) { ctx = new Contexto(); ctx.onstatechange = function () { if (ctx.state === 'running') { ctx.onstatechange = revisa; mandaSonido(); } revisa(); }; }
        else mandaSonido();
        ctx.resume().catch(function () {});
        setTimeout(revisa, 400);
    }
    if (son && !Contexto) son.hidden = true;
    else if (son) {
        son.addEventListener('click', function () {
            quiere = son.getAttribute('aria-pressed') !== 'true';
            recuerda(quiere); pinta(quiere); mandaSonido(); setTimeout(revisa, 600);
        });
        if (recuerda()) { if (document.readyState === 'complete') regresa(); else window.addEventListener('load', regresa); }
        window.addEventListener('pageshow', function (e) { if (e.persisted) regresa(); });      // vuelve de la memoria del navegador, tal como estaba
        document.addEventListener('visibilitychange', function () { if (!document.hidden) setTimeout(revisa, 400); });
    }

    // ---- Movimiento fino: rueda suave, grano de película y secciones que llegan con suavidad. Nada de esto con "reducir movimiento" o ahorro de datos ----
    var quieto = window.matchMedia('(prefers-reduced-motion: reduce)').matches, ahorro = !!(navigator.connection && navigator.connection.saveData), raiz = document.documentElement;

    // Fundido entre páginas (qori.css): si el visitante cambia de idea a la mitad, el navegador lo corta; no es un error, no hace falta avisarlo.
    ['pageswap', 'pagereveal'].forEach(function (t) { window.addEventListener(t, function (e) { var v = e.viewTransition; if (v) [v.ready, v.finished, v.updateCallbackDone].forEach(function (q) { if (q) q.catch(function () {}); }); }); });

    // Rueda del mouse en computadora: cada paso frena de a poco. Teclado, barra, enlaces, trackpad y pantallas táctiles siguen siendo del navegador.
    if (!quieto && window.matchMedia('(hover: hover) and (pointer: fine)').matches) (function () {
        var meta = 0, y = 0, dejo = 0, id = 0, antes = 0;
        function paso(t) {
            id = 0;
            if (Math.abs(window.scrollY - dejo) > 2) return;                       // la página la movió otra cosa (una tecla, un enlace, la barra): manda esa
            y += (meta - y) * (1 - Math.exp(-Math.min((t - antes) / 1000, .05) * 11)); antes = t;
            if (Math.abs(meta - y) < .6) y = meta;
            window.scrollTo({ top: y, behavior: 'instant' }); dejo = window.scrollY;
            if (y !== meta) id = requestAnimationFrame(paso);
        }
        function propio(e) {                                                       // algo que tiene su propio desplazamiento: una tarjeta, una ventana, un cuadro de texto
            for (; e && e !== document.body && e.nodeType === 1; e = e.parentNode) if (e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY)) return true;
        }
        window.addEventListener('wheel', function (e) {
            var pasos = e.wheelDeltaY / 120;
            if (e.defaultPrevented || !e.cancelable || e.ctrlKey || e.metaKey || e.shiftKey || !pasos || pasos % 1 || Math.abs(e.deltaX) > 0) return;      // un trackpad no da pasos enteros
            if (document.body.style.overflow === 'hidden' || propio(e.target)) return;
            e.preventDefault();
            var fin = raiz.scrollHeight - window.innerHeight, sigue = id && Math.abs(window.scrollY - dejo) <= 2;
            if (!sigue) { y = meta = dejo = window.scrollY; antes = performance.now(); }
            meta = Math.max(0, Math.min(fin, meta + e.deltaY * (e.deltaMode === 1 ? 34 : e.deltaMode === 2 ? window.innerHeight : 1)));
            if (!id) id = requestAnimationFrame(paso);
        }, { passive: false });
        ['pointerdown', 'keydown', 'click'].forEach(function (t) { window.addEventListener(t, function () { if (id) cancelAnimationFrame(id); id = 0; }, { capture: true, passive: true }); });      // un clic o una tecla mandan siempre
    })();

    // Grano: dos capas detrás del contenido que cambian de lugar unas pocas veces por segundo (ver .grano en qori.css)
    if (!quieto && !ahorro) window.addEventListener('load', function () {
        (window.requestIdleCallback || setTimeout)(function () {
            var capas = [document.body], mapa = document.getElementById('mapa');
            capas = capas.map(function (b) { var g = document.createElement('div'); g.className = 'grano'; g.setAttribute('aria-hidden', 'true'); b.insertBefore(g, b.firstChild); return g; });
            if (mapa) { var h = capas[0].cloneNode(); mapa.parentNode.insertBefore(h, mapa.nextSibling); capas.push(h); }
            raiz.classList.add('con-grano');
            setInterval(function () {
                if (document.hidden) return;
                var t = 'translate(' + Math.round(Math.random() * 180 - 90) + 'px,' + Math.round(Math.random() * 180 - 90) + 'px)';
                capas.forEach(function (g) { g.style.transform = t; });
            }, 125);
        });
    });

    // Secciones: al entrar en pantalla suben y aparecen, una sola vez. No se esconde nada de antemano: sin este script, todo está igual a la vista.
    // Se prepara con la página ya cargada y sin medir nada, para no demorar la carga.
    if (!quieto && window.IntersectionObserver && raiz.animate) window.addEventListener('load', function () {
        (window.requestIdleCallback || setTimeout)(function () {
            if (document.querySelector('script[src*="qori-motion"]') && window.innerWidth > 760) return;      // Aprende en computadora ya trae las suyas
            var ojo = new IntersectionObserver(function (es) {
                es.forEach(function (e) {
                    if (!e.isIntersecting) { e.target._fuera = true; return; }
                    ojo.unobserve(e.target);
                    if (e.target._fuera) e.target.animate([{ opacity: 0, transform: 'translateY(34px)' }, { opacity: 1, transform: 'none' }], { duration: 720, easing: 'cubic-bezier(.2, .65, .25, 1)' });      // lo que ya estaba a la vista al cargar no se toca
                });
            });
            [].forEach.call(document.querySelectorAll('main > section:not(#cierre):not(#oro-banda):not(#top):not(.medio) > *, main > div > section, main > article > *, .pie-columnas'), function (e) {
                if (!/absolute|ancla|medio-luz|relieve/.test(e.getAttribute('class') || '')) ojo.observe(e);
            });
        });
    });

    // ---- Clic en cualquier botón de WhatsApp: Meta, Google Analytics y TikTok ----
    document.addEventListener('click', function (e) {
        if (!e.target.closest('a[href^="https://wa.me/"]')) return;
        if (typeof window.fbq === 'function') window.fbq('track', 'Contact');
        if (typeof window.gtag === 'function') window.gtag('event', 'whatsapp_click');
        if (window.ttq) window.ttq.track('Contact');
    });

    // ---- file_download: los recursos gratuitos, en /Downloads/ y los PDF en /assets/uploads/ ----
    // Mismos parámetros que la medición mejorada de GA4, para que los informes sean consistentes.
    document.addEventListener('click', function (e) {
        var a = e.target.closest('a[href*="qoriaiofficial.github.io/Downloads/"], a[href^="/assets/uploads/"][href$=".pdf"]');
        if (!a) return;
        var file = decodeURIComponent(new URL(a.href).pathname.split('/').pop());
        if (typeof window.gtag === 'function') window.gtag('event', 'file_download', {
            file_name: file,
            file_extension: (file.split('.').pop() || '').toLowerCase(),
            link_url: a.href,
            link_text: a.textContent.trim().replace(/\s+/g, ' ').slice(0, 100)
        });
        if (window.ttq) window.ttq.track('Download', {}, {});
    });

    // ---- Newsletter "El Oro de la Semana" ----
    var OK_MSG = '¡Listo! Revisa tu correo y confirma tu suscripción.';
    var ERR_MSG = 'No pudimos registrarte. Inténtalo de nuevo en unos minutos.';

    document.querySelectorAll('form.oro-form').forEach(function (form) {
        var msg = form.querySelector('.oro-msg');
        var submit = form.querySelector('button[type="submit"]');

        function show(ok) {
            msg.textContent = ok ? OK_MSG : ERR_MSG;
            msg.classList.toggle('ok', ok);
            msg.classList.toggle('err', !ok);
            if (ok) form.reset();
        }

        form.addEventListener('submit', async function (e) {
            e.preventDefault();
            if (submit.disabled) return;          // ya hay un envío en curso
            msg.textContent = '';
            // Campo trampa (honeypot de Brevo): solo lo rellenan bots. No se
            // envía nada y se muestra el mismo mensaje de éxito.
            if (form.elements['email_address_check'].value) return show(true);

            submit.disabled = true;
            var ok = false;
            try {
                var res = await fetch(form.dataset.endpoint, {
                    method: 'POST',
                    body: new URLSearchParams(new FormData(form))
                });
                var r = await res.json();
                ok = res.ok && r.success === true;
            } catch (err) {
                ok = false;
            }
            submit.disabled = false;
            show(ok);
            if (!ok) return;
            // Lead solo cuando Brevo confirma el alta (igual que en index.html).
            if (typeof window.gtag === 'function') {
                window.gtag('event', 'generate_lead', {
                    lead_source: 'newsletter_brevo',
                    form_name: 'oro_de_la_semana',
                    form_placement: form.dataset.placement || ''
                });
            }
            if (window.ttq) window.ttq.track('SubmitForm', {}, {});
        });
    });
})();
