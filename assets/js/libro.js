/* ========================================================
   LIBRO DE RECLAMACIONES (Art. 150 Ley 29571)
   El codigo correlativo y la fecha los genera el Worker: la
   fecha tiene valor legal y no puede depender del reloj del
   navegador. Aqui solo se envia, se muestra la constancia y se
   permite imprimirla o descargarla.
   ======================================================== */

// Pegar aqui la URL del worker desplegado, p. ej.
// https://qori-reclamaciones-worker.<subdominio>.workers.dev/reclamo
const LR_ENDPOINT = 'https://qori-reclamaciones-worker.qoriaiofficial.workers.dev/reclamo';

let lrUltima = null;

function lrError(msg) {
    const e = document.getElementById('lr-error');
    e.textContent = msg;
    e.classList.add('show');
    e.scrollIntoView({ block: 'center' });
}

function lrLimpiarError() {
    document.getElementById('lr-error').classList.remove('show');
}

async function lrEnviar(ev) {
    ev.preventDefault();
    lrLimpiarError();

    if (LR_ENDPOINT.startsWith('PENDIENTE')) {
        lrError('El registro aun no esta configurado. Escribenos a soporte@universoqoriia.com y atenderemos tu reclamacion.');
        return;
    }

    const form = document.getElementById('lr-form');
    const fd = new FormData(form);
    const datos = {
        tipo: fd.get('tipo'),
        bien: fd.get('bien'),
        nombre: fd.get('nombre'),
        documento: fd.get('documento'),
        email: fd.get('email'),
        telefono: fd.get('telefono') || '',
        apoderado: fd.get('apoderado') || '',
        descripcionBien: fd.get('descripcionBien'),
        monto: fd.get('monto') || '',
        detalle: fd.get('detalle'),
        pedido: fd.get('pedido'),
        conformidad: document.getElementById('lr-conformidad').checked,
    };

    const btn = document.getElementById('lr-enviar');
    btn.classList.add('cargando');

    try {
        const res = await fetch(LR_ENDPOINT, {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify(datos),
        });
        const r = await res.json();
        if (!res.ok || !r.ok) {
            throw new Error(r && r.error === 'campos_invalidos'
                ? 'Revisa los campos obligatorios.'
                : 'No pudimos registrar tu reclamacion.');
        }
        lrUltima = { ...datos, codigo: r.codigo, fecha: r.fecha };
        lrMostrarConstancia(lrUltima);
    } catch (err) {
        lrError('No pudimos registrar tu reclamacion. Intentalo de nuevo o escribenos a soporte@universoqoriia.com.');
    } finally {
        btn.classList.remove('cargando');
    }
}

function lrMostrarConstancia(c) {
    document.getElementById('lr-codigo').textContent = c.codigo;
    document.getElementById('lr-fecha').textContent = 'Registrada el ' + c.fecha + ' (hora de Perú)';

    const filas = [
        ['Proveedor', 'QORI AI · RUC 10436928861'],
        ['Domicilio', 'CALLE EDUARDO MENDOZA MZ.B LT.5 URB. LAS LILAS -  SANTIAGO DE SURCO'],
        ['Tipo', c.tipo === 'reclamo' ? 'Reclamo' : 'Queja'],
        ['Consumidor', c.nombre],
        ['Documento', c.documento],
        ['Correo', c.email],
        ['Teléfono', c.telefono],
        ['Apoderado', c.apoderado],
        ['Bien contratado', c.bien === 'producto' ? 'Producto' : 'Servicio'],
        ['Descripción', c.descripcionBien],
        ['Monto reclamado', c.monto],
        [c.tipo === 'reclamo' ? 'Detalle del reclamo' : 'Detalle de la queja', c.detalle],
        ['Pedido', c.pedido],
    ].filter(([, v]) => v);

    document.getElementById('lr-constancia').innerHTML = filas
        .map(([k, v]) => '<dt>' + k + '</dt><dd></dd>')
        .join('');
    // El valor se asigna como texto para no interpretar lo que escribio
    // el consumidor como HTML.
    const dds = document.querySelectorAll('#lr-constancia dd');
    filas.forEach((f, i) => { if (dds[i]) dds[i].textContent = f[1]; });

    document.getElementById('lr-form-estado').style.display = 'none';
    document.getElementById('lr-ok-estado').style.display = '';
    document.querySelector('#modal-libro-reclamaciones .modal').scrollTop = 0;
}

function lrDescargar() {
    if (!lrUltima) return;
    const c = lrUltima;
    const lineas = [
        'HOJA DE RECLAMACION ' + c.codigo,
        'Registrada el ' + c.fecha + ' (hora de Peru)',
        '',
        'PROVEEDOR',
        'QORI AI - RUC 10436928861',
        'Domicilio: CALLE EDUARDO MENDOZA MZ.B LT.5 URB. LAS LILAS -  SANTIAGO DE SURCO',
        '',
        'CONSUMIDOR',
        'Nombre: ' + c.nombre,
        'Documento: ' + c.documento,
        'Correo: ' + c.email,
        'Telefono: ' + (c.telefono || '-'),
        'Apoderado: ' + (c.apoderado || '-'),
        '',
        'BIEN CONTRATADO',
        'Tipo: ' + (c.bien === 'producto' ? 'Producto' : 'Servicio'),
        'Descripcion: ' + c.descripcionBien,
        'Monto reclamado: ' + (c.monto || '-'),
        '',
        (c.tipo === 'reclamo' ? 'RECLAMO' : 'QUEJA'),
        c.detalle,
        '',
        'PEDIDO DEL CONSUMIDOR',
        c.pedido,
        '',
        'El consumidor confirmo su conformidad con los terminos de esta hoja.',
        'Plazo de respuesta: 15 dias habiles (Ley 31435).',
    ].join('\r\n');

    const blob = new Blob([lineas], { type: 'text/plain;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = c.codigo + '.txt';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// Cada apertura parte del formulario limpio, nunca de una constancia
// anterior: mostrar los datos de otra persona seria una fuga.
function openLibroReclamaciones() {
    lrUltima = null;
    document.getElementById('lr-form').reset();
    lrLimpiarError();
    document.getElementById('lr-form-estado').style.display = '';
    document.getElementById('lr-ok-estado').style.display = 'none';
    openModal('modal-libro-reclamaciones');
}
