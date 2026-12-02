/* QORI AI: script compartido de las páginas Noticias y Newsletter, y del
   bloque "El Oro de la Semana" de la página principal.
   - Menú móvil (solo existe en las páginas Jekyll; en index.html no hace nada
     porque allí #nav-toggle ya tiene su propio onclick).
   - Formularios .oro-form -> Brevo en segundo plano, con honeypot. */
(function () {
    'use strict';

    // ---- Menú móvil (páginas Jekyll) ----
    var btn = document.getElementById('nav-toggle');
    var panel = document.getElementById('mobile-nav');
    if (btn && panel && !btn.hasAttribute('onclick')) {
        btn.addEventListener('click', function () {
            var open = !panel.classList.contains('open');
            panel.classList.toggle('open', open);
            btn.classList.toggle('open', open);
            btn.setAttribute('aria-expanded', String(open));
            btn.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
        });
        panel.addEventListener('click', function (e) {
            if (e.target.closest('a')) {
                panel.classList.remove('open');
                btn.classList.remove('open');
                btn.setAttribute('aria-expanded', 'false');
                btn.setAttribute('aria-label', 'Abrir menú');
            }
        });
    }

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
            // Clases de Tailwind para la página principal, que no carga qori.css.
            msg.classList.toggle('text-auto-green', ok);
            msg.classList.toggle('text-red-500', !ok);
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
