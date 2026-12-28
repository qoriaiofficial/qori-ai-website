/* QORI AI: piezas que comparten la página de inicio y /aprende/. */
// Acordeón del Panorama Completo de la IA: se abre uno a la vez. Funciona con clic, Enter y barra espaciadora.
function toggleAccordion(element) {
    const abrir = !element.classList.contains('active');
    document.querySelectorAll('.accordion-header').forEach(h => {
        const activo = h === element && abrir, content = h.nextElementSibling;
        h.classList.toggle('active', activo);
        h.setAttribute('aria-expanded', String(activo));
        content.style.maxHeight = activo ? content.scrollHeight + 'px' : null;
    });
}
document.addEventListener('keydown', e => {
    if ((e.key === 'Enter' || e.key === ' ') && e.target.classList && e.target.classList.contains('accordion-header')) { e.preventDefault(); toggleAccordion(e.target); }
});
window.addEventListener('resize', () => {
    const h = document.querySelector('.accordion-header.active'); if (h) h.nextElementSibling.style.maxHeight = h.nextElementSibling.scrollHeight + 'px';
});
// La luz dorada de las tarjetas sigue el puntero (en /aprende/ lo hace qori-motion.js)
document.addEventListener('pointermove', e => {
    const p = e.pointerType === 'mouse' && e.target.closest && e.target.closest('.medio .qm-card'); if (!p) return;
    const r = p.getBoundingClientRect(); p.style.setProperty('--mx', (e.clientX - r.left) + 'px'); p.style.setProperty('--my', (e.clientY - r.top) + 'px');
}, { passive: true });
