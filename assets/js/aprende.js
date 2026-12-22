/* QORI AI: página /aprende/ (la portada anterior). Checkout de Culqi, Priority, acordeón y analítica,
   traídos del antiguo index.html. El botón de WhatsApp y el menú están en qori.js. */
// Animaciones de Scroll Revel
const revealObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('active');
        }
    });
}, { threshold: 0.1 });

document.querySelectorAll('.reveal').forEach(el => {
    revealObserver.observe(el);
});

// Función Acordeón
function toggleAccordion(element) {
    const content = element.nextElementSibling;
    const icon = element.querySelector('.accordion-icon');

    // Cerrar todos los demás
    document.querySelectorAll('.accordion-content').forEach(c => {
        if (c !== content) {
            c.style.maxHeight = null;
            c.previousElementSibling.classList.remove('active');
            c.previousElementSibling.querySelector('.accordion-icon').classList.remove('rotate-180');
        }
    });

    // Alternar el actual
    element.classList.toggle('active');
    if (content.style.maxHeight) {
        content.style.maxHeight = null;
        icon.classList.remove('rotate-180');
    } else {
        content.style.maxHeight = content.scrollHeight + "px";
        icon.classList.add('rotate-180');
    }
}

/* ========================================================
   CHECKOUT — suscripciones con Culqi
   El plan NUNCA se toma del marcado ni de un valor por
   defecto: openCheckout(plan) exige un plan explícito y
   renderiza antes de abrir el modal. Por eso el resumen
   arranca en "—" y no en los datos de un plan concreto.

   Flujo: datos del cliente (este formulario) → Culqi Checkout
   tokeniza la tarjeta (los datos de tarjeta nunca tocan esta
   página) → qori-payments-worker crea cliente, tarjeta (con 3DS
   si el banco lo pide) y suscripción.

   Montos: total con IGV, en céntimos. Deben coincidir con
   PLAN_PRICES del Worker, que además los verifica contra Culqi.
   ======================================================== */
const PAY_API = 'https://qori-payments-worker.qoriaiofficial.workers.dev';
const CULQI_CHECKOUT_JS = 'https://js.culqi.com/checkout-js';
const CULQI_3DS_JS = 'https://3ds.culqi.com';
const CO_SUPPORT = 'soporte@universoqoriia.com';

const CO_PLANS = {
    plus: {
        name: 'QORI PLUS',
        tag: 'PLUS',
        desc: 'Cursos, automatización, biblioteca premium, prompts, talleres y recursos exclusivos.',
        monthly: { code: 'qori-plus-mensual', amount: 3422 },   // S/ 34.22
        annual:  { code: 'qori-plus-anual',   amount: 32851 }   // S/ 328.51 = 12 × 34.22 − 20%
    },
    pro: {
        name: 'QORI PRO',
        tag: 'PRO · RECOMENDADO',
        desc: 'Ruta completa de aprendizaje, mentoría, proyectos, estrategia, herramientas avanzadas y acceso prioritario.',
        monthly: { code: 'qori-pro-mensual', amount: 9322 },    // S/ 93.22
        annual:  { code: 'qori-pro-anual',   amount: 89491 }    // S/ 894.91 = 12 × 93.22 − 20%
    }
};
let coCurrentPlan = null;
let coIsAnnual = false;
let coBusy = false;       // pago en curso: no cambiar de plan ni cerrar sin confirmar
let coAttempt = null;     // { key, planCode, amount, planLabel, customer, tokenId }
let coCulqi = null;       // instancia de CulqiCheckout del intento actual
let coPayConfig = null;   // /api/config del Worker (llave pública y precios)
let co3DSToken = null;    // token que espera el resultado de Culqi3DS
let co3DSTimer = null;
let coPollTimer = null;

class CoUserError extends Error {}
const coSleep = ms => new Promise(r => setTimeout(r, ms));

function coSelected() {
    const p = CO_PLANS[coCurrentPlan];
    return p ? { plan: p, ...(coIsAnnual ? p.annual : p.monthly) } : null;
}

function coMoney(cents) {
    const [int, dec] = (cents / 100).toFixed(2).split('.');
    return 'S/ ' + int.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '.' + dec;
}

function openCheckout(plan) {
    if (!CO_PLANS[plan]) {
        console.error('openCheckout: plan desconocido ->', plan);
        return;
    }
    if (coBusy) {   // hay un pago en curso: solo volver a mostrarlo
        openModal('modal-checkout');
        return;
    }
    coCurrentPlan = plan;
    resetCheckout();
    updateCheckout();
    openModal('modal-checkout');
    qTrackBeginCheckout(plan);   // solo checkouts nuevos: el reingreso con coBusy no cuenta de nuevo
}

// Vuelve al formulario (oculta éxito/pendiente) sin perder el plan.
function resetCheckout() {
    if (coBusy) return;
    clearTimeout(coPollTimer);
    coAttempt = null;
    coHideError();
    coSetPayLoading(false);
    coShowState('form');
}

function coShowState(name) {
    document.getElementById('co-checkout-state').style.display = name === 'form' ? '' : 'none';
    document.getElementById('co-success-state').style.display = name === 'success' ? '' : 'none';
    document.getElementById('co-pending-state').style.display = name === 'pending' ? '' : 'none';
    const modal = document.querySelector('#modal-checkout .modal');
    if (modal) modal.scrollTop = 0;
}

function coShowError(msg) {
    const el = document.getElementById('co-error');
    el.textContent = msg;
    el.classList.add('show');
    el.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}

function coHideError() {
    document.getElementById('co-error').classList.remove('show');
}

function coSetPayLoading(on) {
    const btn = document.getElementById('pay-btn');
    btn.classList.toggle('loading', on);
    btn.disabled = on;
}

function coSetBusy(on) {
    coBusy = on;
    coSetPayLoading(on);
}

function toggleBilling() {
    if (coBusy) return;
    const t = document.getElementById('billingToggle');
    t.classList.toggle('annual');
    coIsAnnual = t.classList.contains('annual');

    const spans = t.querySelectorAll(':scope > span');
    spans.forEach(s => s.classList.remove('active'));
    spans[coIsAnnual ? 1 : 0].classList.add('active');

    updateCheckout();
}

function updateCheckout() {
    const s = coSelected();
    if (!s) return;

    document.getElementById('summaryName').textContent = s.plan.name;
    document.getElementById('summaryTag').textContent = s.plan.tag;
    document.getElementById('summaryDesc').textContent = s.plan.desc;
    document.getElementById('summaryPlanLabel').textContent = s.plan.name;
    document.getElementById('summaryCycle').textContent = coIsAnnual ? 'Anual' : 'Mensual';

    // El monto cobrado es el total con IGV; el subtotal y el IGV se desglosan a partir de él.
    const total = s.amount;
    const subtotal = Math.round(total / 1.18);
    document.getElementById('summarySubtotal').textContent = coMoney(subtotal);
    document.getElementById('summaryTax').textContent = coMoney(total - subtotal);
    document.getElementById('summaryTotal').textContent = coMoney(total);
    document.getElementById('pay-btn-text').textContent = 'Continuar al pago seguro · ' + coMoney(total);
}

/* ===== Carga diferida de las librerías de Culqi (solo al pagar) ===== */
const coScripts = {};
function coLoadScript(src) {
    if (!coScripts[src]) {
        coScripts[src] = new Promise((resolve, reject) => {
            const s = document.createElement('script');
            s.src = src;
            s.async = true;
            s.onload = () => resolve();
            s.onerror = () => { delete coScripts[src]; reject(new Error('No se pudo cargar ' + src)); };
            document.head.appendChild(s);
        });
    }
    return coScripts[src];
}

async function coGetPayConfig() {
    if (coPayConfig) return coPayConfig;
    const res = await fetch(PAY_API + '/api/config');
    if (!res.ok) throw new Error('config HTTP ' + res.status);
    coPayConfig = await res.json();
    return coPayConfig;
}

function coReadCustomer() {
    const v = id => document.getElementById(id).value.trim().replace(/\s+/g, ' ');
    return {
        first_name: v('co-first-name'),
        last_name: v('co-last-name'),
        email: v('co-email').toLowerCase(),
        phone_number: v('co-phone').replace(/[\s-]/g, ''),
        address: v('co-address'),
        address_city: v('co-city'),
        country_code: document.getElementById('country-select').value
    };
}

/* ===== Paso 1: validar datos y abrir Culqi Checkout ===== */
async function processPayment(e) {
    e.preventDefault();   // la validación nativa (required/pattern/checkbox) ya pasó
    if (coBusy) return;
    coHideError();
    const sel = coSelected();
    if (!sel) return;
    const customer = coReadCustomer();

    coSetPayLoading(true);
    try {
        const cfg = await coGetPayConfig();
        const remote = cfg.plans && cfg.plans[sel.code];
        if (!remote || !remote.available || remote.amount !== sel.amount || remote.currency !== 'PEN') {
            throw new CoUserError('Este plan no está disponible en este momento. Escríbenos a ' + CO_SUPPORT + '.');
        }
        await Promise.all([coLoadScript(CULQI_CHECKOUT_JS), coLoadScript(CULQI_3DS_JS)]);

        coAttempt = {
            key: crypto.randomUUID(),   // un intento = una llave; el Worker lo procesa una sola vez
            planCode: sel.code,
            amount: sel.amount,
            planLabel: sel.plan.name + ' ' + (coIsAnnual ? 'Anual' : 'Mensual'),
            customer,
            tokenId: null
        };
        coOpenCulqi(cfg.publicKey);
    } catch (err) {
        console.error('[checkout]', err);
        coShowError(err instanceof CoUserError ? err.message
            : 'No pudimos iniciar el pago. Revisa tu conexión e inténtalo nuevamente.');
    } finally {
        coSetPayLoading(false);
    }
}

function coOpenCulqi(publicKey) {
    const a = coAttempt;
    coCulqi = new CulqiCheckout(publicKey, {
        settings: { title: 'QORI AI · ' + a.planLabel, currency: 'PEN', amount: a.amount },
        client: { email: a.customer.email },
        options: {
            lang: 'es',
            installments: false,
            modal: true,
            paymentMethods: { tarjeta: true, yape: false, billetera: false, bancaMovil: false, agente: false, cuotealo: false },
            paymentMethodsSort: ['tarjeta']
        },
        appearance: {
            theme: 'default',
            hiddenCulqiLogo: false,
            hiddenBannerContent: false,
            hiddenBanner: false,
            hiddenToolBarAmount: false,
            hiddenEmail: true,   // ya lo tenemos del formulario
            menuType: 'select',
            buttonCardPayText: 'Suscribirme',   // sin monto: Culqi ya lo agrega al botón (antes salía dos veces)
            logo: null,
            defaultStyle: {
                bannerColor: '#0A0A0A',
                buttonBackground: '#D4AF37',
                menuColor: '#D4AF37',
                linksColor: '#D4AF37',
                buttonTextColor: '#1A1505',
                priceColor: '#D4AF37'
            }
        }
    });
    coCulqi.culqi = coOnCulqiResult;
    coCulqi.open();
}

function coOnCulqiResult() {
    const c = coCulqi;
    if (!c || !coAttempt || coBusy) return;
    if (c.token && c.token.id) {
        c.close();
        coAttempt.tokenId = c.token.id;
        coSetBusy(true);
        coSubmit();
    } else if (c.error) {
        // Culqi muestra el error en su formulario; lo repetimos por si el cliente lo cierra.
        coShowError((c.error && c.error.user_message) || 'No pudimos validar tu tarjeta. Revisa los datos e inténtalo nuevamente.');
    }
}

/* ===== Paso 2: enviar el token al Worker ===== */
async function coSubmit(authentication3DS) {
    const a = coAttempt;
    const body = { idempotencyKey: a.key, planCode: a.planCode, tokenId: a.tokenId, tyc: true, customer: a.customer };
    if (authentication3DS) body.authentication3DS = authentication3DS;

    let res, data;
    for (let i = 0; ; i++) {
        try {
            res = await fetch(PAY_API + '/api/subscribe', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });
            data = await res.json().catch(() => ({}));
            // El Worker todavía procesa este mismo intento (p. ej. tras un reintento de red): esperar.
            if (res.status === 409 && data.error === 'duplicate_request' && i < 5) { await coSleep(3000); continue; }
            // 5xx sin cuerpo del Worker (caída de la plataforma): resultado incierto, reintentar con la misma llave.
            if (res.status >= 500 && !data.error && i < 3) { await coSleep(2000 * (i + 1)); continue; }
            break;
        } catch (err) {
            // Sin respuesta: el intento pudo haberse procesado. Reintentar con la MISMA llave es seguro.
            if (i < 3) { await coSleep(2000 * (i + 1)); continue; }
            return coShowUncertain(a.customer.email);
        }
    }
    if (res.status >= 500 && !data.error) return coShowUncertain(a.customer.email);
    coHandleResult(data);
}

function coShowUncertain(email) {
    coShowPending(
        'No pudimos confirmar si tu pago se procesó por un problema de conexión. No vuelvas a pagar todavía: ' +
        'revisa tu correo (' + email + ') o escríbenos a ' + CO_SUPPORT + ' y lo verificamos.',
        'No pudimos confirmar tu pago');
}

function coHandleResult(data) {
    if (data.status === 'needs_3ds') return coStart3DS();
    if (data.status === 'created') {
        return data.active ? coShowSuccess(data.communityUrl, data.subscriptionId) : coConfirm(data.subscriptionId);
    }
    if (data.status === 'pending_confirmation') {
        return coShowPending(data.message || 'Estamos confirmando tu suscripción. No vuelvas a pagar: te escribiremos en cuanto se confirme.');
    }
    // Error definitivo para este intento: se puede reintentar (Culqi pedirá la tarjeta otra vez).
    const msg = data.message || (Array.isArray(data.messages) ? data.messages.join(' ') : '');
    coFail(msg || 'No pudimos procesar tu pago. Inténtalo nuevamente en unos minutos.');
}

/* ===== 3DS: el banco pide autenticar al titular ===== */
async function coStart3DS() {
    const a = coAttempt;
    try {
        Culqi3DS.publicKey = coPayConfig.publicKey;
        Culqi3DS.settings = {
            charge: { totalAmount: a.amount, returnUrl: window.location.origin + window.location.pathname, currency: 'PEN' },
            card: { email: a.customer.email }
        };
        Culqi3DS.options = {
            showModal: true,
            showLoading: true,
            showIcon: true,
            style: { btnColor: '#D4AF37', btnTextColor: '#1A1505' }
        };
        co3DSToken = a.tokenId;
        // Si el cliente abandona la verificación y no llega respuesta, liberar el checkout.
        clearTimeout(co3DSTimer);
        co3DSTimer = setTimeout(() => {
            if (!co3DSToken) return;
            co3DSToken = null;
            coFail('La verificación de tu banco no se completó a tiempo. Puedes intentarlo nuevamente.');
        }, 10 * 60 * 1000);
        await Culqi3DS.initAuthentication(a.tokenId);
    } catch (err) {
        console.error('[checkout] 3DS', err);
        co3DSToken = null;
        clearTimeout(co3DSTimer);
        coFail('No pudimos iniciar la verificación de tu banco. Inténtalo nuevamente.');
    }
}

// Culqi3DS entrega el resultado con postMessage desde este mismo origen.
window.addEventListener('message', event => {
    if (event.origin !== window.location.origin || !co3DSToken) return;
    const r = event.data;
    if (!r || typeof r !== 'object') return;
    if (r.parameters3DS && typeof r.parameters3DS === 'object') {
        co3DSToken = null;
        clearTimeout(co3DSTimer);
        coSubmit(r.parameters3DS);   // mismo token y misma llave, ahora con los parámetros 3DS
    } else if (r.error) {
        co3DSToken = null;
        clearTimeout(co3DSTimer);
        coFail('Tu banco no completó la verificación de seguridad. Puedes intentarlo nuevamente o usar otra tarjeta.');
    }
}, false);

function coReset3DS() {
    try { if (window.Culqi3DS) Culqi3DS.reset(); } catch (_) { /* nada que limpiar */ }
}

/* ===== Paso 3: resultado ===== */
// Suscripción creada pero el primer cobro aún no se confirma (status 1/5): consultar al Worker.
function coConfirm(subscriptionId) {
    const email = coAttempt.customer.email;
    coSetBusy(false);   // ya existe la suscripción: cerrar la ventana no causa doble cobro
    coReset3DS();
    coPendingView('Confirmando tu pago…', 'Tu suscripción fue creada. Estamos confirmando el primer cobro con tu banco; esto puede tomar unos segundos.', true);
    let tries = 0;
    const tick = async () => {
        tries++;
        try {
            const res = await fetch(PAY_API + '/api/subscription/' + encodeURIComponent(subscriptionId));
            const d = await res.json();
            if (res.ok && d.active) return coShowSuccess(d.communityUrl, subscriptionId);
            if (res.ok && (d.status === 4 || d.status === 6)) {
                return coPendingView('No pudimos completar tu suscripción',
                    'Tu banco no confirmó el primer cobro y la suscripción no quedó activa. Escríbenos a ' + CO_SUPPORT + ' y te ayudamos.', false);
            }
        } catch (_) { /* reintentar en el siguiente ciclo */ }
        if (tries >= 20) {
            return coPendingView('Tu pago está en confirmación',
                'Tu suscripción fue creada y el primer cobro sigue en confirmación. Te escribiremos a ' + email +
                ' en cuanto se confirme. No es necesario que vuelvas a pagar.', false);
        }
        coPollTimer = setTimeout(tick, 3000);
    };
    clearTimeout(coPollTimer);
    coPollTimer = setTimeout(tick, 2000);
}

// communityUrl llega del Worker solo cuando la suscripción está activa (no vive en este HTML).
function coShowSuccess(communityUrl, subscriptionId) {
    const a = coAttempt;
    // Único punto donde Culqi ya confirmó el cobro (d.active). Se lee antes de
    // que coAttempt pase a null más abajo.
    if (a) qTrackPurchase(a, subscriptionId);
    clearTimeout(coPollTimer);
    coSetBusy(false);
    coReset3DS();
    document.getElementById('co-success-plan').textContent = a ? a.planLabel : '';
    document.getElementById('co-success-email').textContent = a ? a.customer.email : 'tu correo';
    const link = document.getElementById('co-community-link');
    const ok = typeof communityUrl === 'string' && /^https:\/\/chat\.whatsapp\.com\/[A-Za-z0-9]+$/.test(communityUrl);
    link.href = ok ? communityUrl : '#';
    link.hidden = !ok;
    document.getElementById('co-community-fallback').hidden = ok;   // sin enlace: se lo mandamos por correo
    coAttempt = null;
    coShowState('success');
}

function coShowPending(msg, title) {
    coSetBusy(false);
    coReset3DS();
    coPendingView(title || 'Estamos confirmando tu pago', msg, false);
}

function coPendingView(title, msg, spinning) {
    document.getElementById('co-pending-title').textContent = title;
    document.getElementById('co-pending-msg').textContent = msg;
    document.getElementById('co-pending-spinner').style.display = spinning ? '' : 'none';
    document.getElementById('co-pending-actions').hidden = spinning;
    coShowState('pending');
}

function coFail(msg) {
    coSetBusy(false);
    coReset3DS();
    coAttempt = null;   // el próximo intento usa llave y token nuevos
    coShowState('form');
    coShowError(msg);
}

/* ========================================================
   PRIORITY (portado desde checkout-site, view-priority)
   Nota: budget-input es type="hidden" y los campos ocultos
   quedan excluidos de la validación nativa, así que su
   atributo required no hace nada por sí solo. Por eso la
   selección de presupuesto se valida a mano y se muestra
   un mensaje visible en lugar de fallar en silencio.
   ======================================================== */
function openPriority() {
    resetPriority();
    openModal('modal-priority');
}

// Devuelve el modal al formulario y restaura los valores por defecto.
function resetPriority() {
    document.getElementById('pr-form-state').style.display = '';
    document.getElementById('pr-success-state').style.display = 'none';
    const btn = document.getElementById('priority-btn');
    if (btn) btn.classList.remove('loading');
    prClearBudgetError();
}

function prClearBudgetError() {
    const err = document.getElementById('pr-budget-error');
    const grid = document.getElementById('pr-budget-options');
    if (err) err.classList.remove('show');
    if (grid) grid.classList.remove('invalid');
}

const PRIORITY_ENDPOINT = 'https://qori-priority-worker.qoriaiofficial.workers.dev'; function submitPriority(e) { e.preventDefault(); const budget = document.getElementById('budget-input'); if (!budget.value) { const err = document.getElementById('pr-budget-error'); const grid = document.getElementById('pr-budget-options'); err.classList.add('show'); grid.classList.add('invalid'); grid.scrollIntoView({ block: 'center' }); return; } prClearBudgetError(); const submitErr = document.getElementById('pr-submit-error'); submitErr.classList.remove('show'); const btn = document.getElementById('priority-btn'); btn.classList.add('loading'); const payload = { nombre: document.getElementById('pr-nombre').value, cargo: document.getElementById('pr-cargo').value, empresa: document.getElementById('pr-empresa').value, email: document.getElementById('pr-email').value, telefono: document.getElementById('pr-telefono').value, metodo_contacto: document.getElementById('contact-input').value, servicio: document.getElementById('pr-servicio').value, descripcion: document.getElementById('pr-descripcion').value, presupuesto: budget.value, plazo: document.getElementById('pr-plazo').value }; fetch(PRIORITY_ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }).then(res => { if (!res.ok) throw new Error('bad_status_' + res.status); return res.json(); }).then(data => { if (!data || data.ok !== true) throw new Error('bad_response'); btn.classList.remove('loading'); document.getElementById('pr-form-state').style.display = 'none'; document.getElementById('pr-success-state').style.display = ''; document.querySelector('#modal-priority .modal').scrollTop = 0; }).catch(err => { console.error('QORI Priority: fallo al enviar la solicitud.', err); btn.classList.remove('loading'); submitErr.classList.add('show'); submitErr.scrollIntoView({ block: 'center' }); }); }

/* ===== Selección de presupuesto y método de contacto ===== */
document.querySelectorAll('#modal-priority .budget-option').forEach(o => {
    const choose = () => {
        if (o.classList.contains('contact-option')) {
            document.querySelectorAll('#modal-priority .contact-option').forEach(x => x.classList.remove('selected'));
            o.classList.add('selected');
            document.getElementById('contact-input').value = o.dataset.contact;
            return;
        }
        document.querySelectorAll('#modal-priority .budget-option:not(.contact-option)').forEach(x => x.classList.remove('selected'));
        o.classList.add('selected');
        document.getElementById('budget-input').value = o.dataset.budget;
        prClearBudgetError();
    };
    o.addEventListener('click', choose);
    o.addEventListener('keydown', ev => {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); choose(); }
    });
});

/* ========================================================
   ANALÍTICA (GA4 + TikTok Pixel)
   gtag y ttq se definen en línea en el <head>, así que qTrack y
   qTT nunca lanzan error aunque un bloqueador impida cargar
   gtag.js o events.js: el evento simplemente no se envía.

   Equivalencias GA4 -> TikTok (PageView lo hace ttq.page() en el <head>):
     generate_lead  -> SubmitForm
     begin_checkout -> InitiateCheckout
     purchase       -> CompletePayment
     file_download  -> Download

   Meta Pixel (analytics.html): PageView en cada página y Contact en cada clic
   de WhatsApp (qori.js).
   ======================================================== */
function qTrack(name, params) {
    if (typeof gtag === 'function') gtag('event', name, params || {});
}

function qTT(name, params, options) {
    if (window.ttq) window.ttq.track(name, params || {}, options || {});
}

const Q_PLAN_NAMES = { plus: 'QORI PLUS', pro: 'QORI PRO', priority: 'QORI PRIORITY' };

// begin_checkout: se llama desde openCheckout() al abrir un checkout nuevo.
function qTrackBeginCheckout(plan) {
    const p = CO_PLANS[plan];
    if (!p) return;
    const sel = coIsAnnual ? p.annual : p.monthly;
    const value = sel.amount / 100;   // céntimos -> soles, IGV incluido
    qTrack('begin_checkout', {
        currency: 'PEN',
        value: value,
        plan_name: p.name,
        items: [{
            item_id: sel.code,
            item_name: p.name,
            item_variant: coIsAnnual ? 'anual' : 'mensual',
            price: value,
            quantity: 1
        }]
    });
    qTT('InitiateCheckout', { value: value, currency: 'PEN' });
}

// purchase: se llama SOLO desde coShowSuccess(), que únicamente se alcanza
// cuando el Worker confirma con Culqi que la suscripción está activa.
// transaction_id = id de la suscripción en Culqi, para que GA4 deduplique
// y para poder cuadrar los ingresos con CulqiPanel.
function qTrackPurchase(a, subscriptionId) {
    const value = a.amount / 100;
    qTrack('purchase', {
        transaction_id: subscriptionId || a.key,
        currency: 'PEN',
        value: value,
        plan_name: a.planLabel,
        items: [{
            item_id: a.planCode,
            item_name: a.planLabel,
            price: value,
            quantity: 1
        }]
    });
    // event_id = mismo id de la suscripción: TikTok deduplica por él.
    qTT('CompletePayment', { value: value, currency: 'PEN', content_type: 'product' },
        { event_id: subscriptionId || a.key });
}

// select_content: botones de plan en #membresia.
// En fase de captura para que se dispare ANTES del onclick en línea
// (que abre el checkout y emite begin_checkout): así el embudo queda
// select_content -> begin_checkout y no al revés.
document.querySelectorAll('#membresia a[onclick]').forEach(btn => {
    const m = btn.getAttribute('onclick').match(/openCheckout\('(plus|pro)'\)|openPriority\(\)/);
    if (!m) return;
    const plan = m[1] || 'priority';
    btn.addEventListener('click', () => qTrack('select_content', {
        content_type: 'plan',
        content_id: plan,
        plan_name: Q_PLAN_NAMES[plan]
    }), true);
});

// Newsletter (Brevo): se envía en segundo plano y el mensaje sale en el propio formulario.
// generate_lead solo cuenta cuando Brevo confirma el alta.
const qLeadForm = document.querySelector('form[action*="sibforms.com"]');
if (qLeadForm) {
    const qLeadMsg = document.getElementById('newsletter-msg');
    const qLeadBtn = qLeadForm.querySelector('button[type="submit"]');
    const qLeadShow = (ok) => {
        qLeadMsg.textContent = ok
            ? '¡Listo! Revisa tu correo y confirma tu suscripción.'
            : 'No pudimos registrarte. Inténtalo de nuevo en unos minutos.';
        qLeadMsg.classList.toggle('text-auto-green', ok);
        qLeadMsg.classList.toggle('text-red-500', !ok);
        if (ok) qLeadForm.reset();
    };
    qLeadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (qLeadBtn.disabled) return;   // ya hay un envío en curso
        qLeadMsg.textContent = '';
        // Campo trampa (honeypot de Brevo): solo lo rellenan bots. No se envía
        // nada y se muestra el mismo mensaje de éxito.
        if (qLeadForm.elements['email_address_check'].value) return qLeadShow(true);

        qLeadBtn.disabled = true;
        let ok = false;
        try {
            const res = await fetch(qLeadForm.action, {
                method: 'POST',
                body: new URLSearchParams(new FormData(qLeadForm)),
            });
            const r = await res.json();
            ok = res.ok && r.success === true;
        } catch (err) {
            ok = false;
        }
        qLeadBtn.disabled = false;
        qLeadShow(ok);
        if (!ok) return;
        qTrack('generate_lead', {
            lead_source: 'newsletter_brevo',
            form_name: 'newsletter'
        });
        qTT('SubmitForm');
    });
}

// file_download: todos los recursos gratuitos alojados en /Downloads/.
// Un solo listener delegado cubre los 7 enlaces (Prompt Book y Playbook
// aparecen dos veces cada uno). Los parámetros usan los mismos nombres que
// la medición mejorada de GA4 para que los informes sean consistentes.
document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href*="qoriaiofficial.github.io/Downloads/"]');
    if (!a) return;
    const file = decodeURIComponent(new URL(a.href).pathname.split('/').pop());
    qTrack('file_download', {
        file_name: file,
        file_extension: (file.split('.').pop() || '').toLowerCase(),
        link_url: a.href,
        link_text: a.textContent.trim().replace(/\s+/g, ' ').slice(0, 100)
    });
    qTT('Download');
});

// Video del hero: solo escritorio (>760px), sin movimiento reducido y sin conexion lenta.
(function () {
    var v = document.querySelector('#top .hero-video');
    if (!v) return;
    var mq = function (q) { return window.matchMedia && window.matchMedia(q).matches; };
    var c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    var lenta = !!c && (c.saveData || /^(slow-2g|2g|3g)$/.test(c.effectiveType || ''));
    if (mq('(prefers-reduced-motion: reduce)') || mq('(max-width: 760px)') || lenta) { v.parentNode.removeChild(v); return; }
    Array.prototype.forEach.call(v.querySelectorAll('source[data-src]'), function (s) { s.src = s.getAttribute('data-src'); });
    v.poster = v.getAttribute('data-poster');
    v.addEventListener('playing', function () { v.classList.add('is-playing'); document.getElementById('top').classList.add('video-on'); });
    v.load();
    var p = v.play(); if (p && p.catch) p.catch(function () {});
    // Pausar cuando el hero sale de pantalla (ahorra CPU y bateria) y reanudar al volver.
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (e) {
            if (e[0].isIntersecting) { var q = v.play(); if (q && q.catch) q.catch(function () {}); } else { v.pause(); }
        }).observe(document.getElementById('top'));
    }
})();
