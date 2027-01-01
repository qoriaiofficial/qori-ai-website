/* QORI AI: ventanas (modales). Código traído del antiguo index.html.
   Se abren con enlaces #manifiesto, #libro, #terminos, #privacidad, #cookies, #reembolsos. */
// Funciones del Modal
function openModal(id) {
    const modal = document.getElementById(id);
    if (modal) {
        modal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }
}

function closeModal(id) {
    if (id === 'modal-checkout' && coBusy &&
        !confirm('Tu pago está en proceso. Si cierras esta ventana podrías no ver la confirmación. ¿Cerrar de todos modos?')) {
        return;
    }
    const modal = document.getElementById(id);
    if (modal) {
        modal.style.display = 'none';
        // Solo liberar el scroll si no queda otro modal abierto (p. ej. Términos sobre el checkout).
        const anyOpen = [...document.querySelectorAll('.modal-backdrop')].some(m => m.style.display === 'flex');
        if (!anyOpen) document.body.style.overflow = '';
    }
}

// Cerrar modal con la tecla Escape
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal-backdrop').forEach(modal => {
            if (modal.style.display === 'flex') {
                closeModal(modal.id);
            }
        });
    }
});

// Enlaces directos a los modales legales (p. ej. /#libro desde /noticias/).
(function () {
    var abrir = {
        libro: function () { if (window.openLibroReclamaciones) openLibroReclamaciones(); },
        terminos: function () { openModal('modal-terminos'); },
        privacidad: function () { openModal('modal-privacidad'); },
        cookies: function () { openModal('modal-cookies'); },
        reembolsos: function () { openModal('modal-reembolsos'); },
        manifiesto: function () { openModal('modal-manifiesto'); },
        // Solo en /aprende/: enlaces directos al checkout y a Priority.
        plus: function () { if (window.openCheckout) openCheckout('plus'); },
        pro: function () { if (window.openCheckout) openCheckout('pro'); },
        priority: function () { if (window.openPriority) openPriority(); }
    };
    function abrirDesdeHash() {
        var fn = abrir[location.hash.slice(1)];
        if (!fn) return;
        fn();
        // Quitar el hash para que el mismo enlace vuelva a funcionar.
        history.replaceState(null, '', location.pathname + location.search);
    }
    abrirDesdeHash();
    window.addEventListener('hashchange', abrirDesdeHash);
})();
