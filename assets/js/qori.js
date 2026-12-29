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
    var son = document.getElementById('sonido'), Contexto = window.AudioContext || window.webkitAudioContext, ctx, suena = false;
    var GESTOS = ['pointerup', 'touchend', 'keydown', 'click'];
    function marcaSonido(v) {
        suena = v;
        son.setAttribute('aria-pressed', v);
        son.setAttribute('aria-label', v ? 'Silenciar' : 'Activar sonido');
    }
    function mandaSonido() {                      // siempre dentro de un toque o una tecla: si no, el navegador no lo deja sonar
        if (suena) { ctx = ctx || new Contexto(); ctx.resume(); }
        if (ctx) import('/assets/js/sonido.js?v=3').then(function (m) { m.sonar(ctx, suena); }).catch(function () { marcaSonido(false); });
    }
    function primerToque(e) {                     // la última vez lo dejó encendido: empieza con su primer toque, clic o tecla
        if (son.contains(e.target) || (navigator.userActivation && !navigator.userActivation.isActive)) return;
        GESTOS.forEach(function (g) { document.removeEventListener(g, primerToque, true); });
        if (suena) mandaSonido();
    }
    if (son && !Contexto) son.hidden = true;
    else if (son) {
        son.addEventListener('click', function () {
            marcaSonido(!suena);
            try { localStorage.setItem('qori-sonido', suena ? '1' : '0'); } catch (e) {}
            mandaSonido();
        });
        try { if (localStorage.getItem('qori-sonido') === '1') marcaSonido(true); } catch (e) {}
        if (suena) GESTOS.forEach(function (g) { document.addEventListener(g, primerToque, true); });
    }

    // ---- Clic en cualquier botón de WhatsApp: Meta, Google Analytics y TikTok ----
    document.addEventListener('click', function (e) {
        if (!e.target.closest('a[href^="https://wa.me/"]')) return;
        if (typeof window.fbq === 'function') window.fbq('track', 'Contact');
        if (typeof window.gtag === 'function') window.gtag('event', 'whatsapp_click');
        if (window.ttq) window.ttq.track('Contact');
    });

    // ---- file_download: los recursos gratuitos alojados en /Downloads/ ----
    // Mismos parámetros que la medición mejorada de GA4, para que los informes sean consistentes.
    document.addEventListener('click', function (e) {
        var a = e.target.closest('a[href*="qoriaiofficial.github.io/Downloads/"]');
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
