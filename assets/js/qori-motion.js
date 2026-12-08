/* QORI AI motion layer (homepage only). Adds movement only: no layout, copy or image changes.
   Needs gsap.min.js + ScrollTrigger.min.js (3.12.5) loaded before this file.
   Respects prefers-reduced-motion: the page stays exactly as it is today. */
(function () {
  if (!window.gsap || !window.ScrollTrigger) return;
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  gsap.registerPlugin(ScrollTrigger);
  document.documentElement.classList.add('qm-on');

  /* Fix: Tailwind's "transition" class animates opacity/transform in CSS. That fights GSAP:
     ScrollTrigger.refresh() re-reads the end values mid-fade and records 0, leaving elements
     invisible. calm() switches CSS transitions off while GSAP animates an element; settle()
     then hands the element back to the site's CSS (hover effects, nav hide) by clearing
     GSAP's inline styles. */
  function calm(els) {
    if (!els) return els;
    (els.length !== undefined ? Array.prototype.slice.call(els) : [els]).forEach(function (e) { e && e.classList.add('qm-anim'); });
    return els;
  }
  function settle() {
    this.targets().forEach(function (e) {
      gsap.set(e, { clearProps: 'opacity,transform,translate,rotate,scale,letterSpacing' });
      e.classList.remove('qm-anim');
    });
  }

  /* Gold scroll progress line */
  var bar = document.createElement('div'); bar.id = 'qm-progress'; document.body.appendChild(bar);
  gsap.to(bar, { scaleX: 1, ease: 'none', scrollTrigger: { start: 0, end: 'max', scrub: 0.3 } });

  /* ---------- HEADER ---------- */
  var nav = document.querySelector('nav');
  var logo = nav && nav.querySelector('img');
  var links = nav ? nav.querySelectorAll('div.hidden a') : [];
  links.forEach(function (a) { a.classList.add('qm-ul'); });
  var cta = nav && nav.querySelector('a[href="#membresia"]');

  var hero = document.getElementById('top');
  var land = hero.querySelector('.landscape');
  var h1 = hero.querySelector('.hero-copy h1');
  var em = h1.querySelector('em');
  var original = h1.innerHTML;

  function split(node) {
    Array.prototype.slice.call(node.childNodes).forEach(function (n) {
      if (n.nodeType === 3) {
        var frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(function (part) {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
          var w = document.createElement('span'); w.className = 'qm-w';
          Array.prototype.forEach.call(part, function (c) { var s = document.createElement('span'); s.className = 'qm-ch'; s.textContent = c; w.appendChild(s); });
          frag.appendChild(w);
        });
        n.parentNode.replaceChild(frag, n);
      } else if (n.nodeType === 1 && n.tagName !== 'BR') split(n);
    });
  }
  split(h1);

  var sweep = document.createElement('div'); sweep.className = 'qm-sweep'; hero.appendChild(sweep);
  var heroBtns = hero.querySelectorAll('.hero-copy a');
  heroBtns.forEach(function (b) { b.classList.add('qm-btn'); });

  if (land) land.style.transition = 'opacity 1s ease';

  var tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
  tl.from(calm(nav), { yPercent: -100, opacity: 0, duration: 0.9, onComplete: settle }, 0)
    .from(logo, { scale: 0.85, opacity: 0, duration: 1.1 }, 0.2)
    .from(calm(links), { y: -8, opacity: 0, duration: 0.6, stagger: 0.05, onComplete: settle }, 0.35)
    .from(calm(cta), { scale: 0.8, opacity: 0, duration: 0.7, ease: 'back.out(2)', onComplete: settle }, 0.6)
    .fromTo(land, { scale: 1.12 }, { scale: 1, duration: 3.2, ease: 'power2.out' }, 0)
    .from(hero.querySelectorAll('.scene-meta > *'), { y: 10, opacity: 0, duration: 0.8, stagger: 0.15 }, 0.4)
    .from(h1.querySelectorAll('.qm-ch'), { yPercent: 105, opacity: 0, rotateX: -75, transformOrigin: '50% 100%', duration: 0.95, stagger: 0.035 }, 0.55)
    .from(hero.querySelector('.hero-copy p'), { y: 22, opacity: 0, duration: 0.9 }, '-=0.5')
    .from(calm(heroBtns), { y: 18, opacity: 0, duration: 0.7, stagger: 0.12, onComplete: settle }, '-=0.55')
    .from(hero.querySelector('.hero-footnote'), { opacity: 0, x: -12, duration: 0.7 }, '-=0.35')
    .from(hero.querySelector('.caption-rule'), { scaleX: 0, transformOrigin: 'left', duration: 0.8 }, '-=0.6')
    .from(hero.querySelectorAll('.region-caption > *:not(.caption-rule)'), { y: 14, opacity: 0, duration: 0.7, stagger: 0.1 }, '-=0.5')
    .fromTo(sweep, { xPercent: -120, opacity: 1 }, { xPercent: 340, duration: 2.2, ease: 'power2.inOut', onComplete: function () { gsap.set(sweep, { opacity: 0 }); } }, 1.0)
    .add(function () {
      heroBtns.forEach(function (b) { b.classList.add('qm-shine'); setTimeout(function () { b.classList.remove('qm-shine'); }, 1100); });
      h1.innerHTML = original;
      var e2 = h1.querySelector('em'); if (e2) e2.classList.add('qm-glint');
    });

  /* Slow cinematic drift of the hero image after the intro */

  /* Parallax: image moves slower than the page, copy eases away */
  gsap.to(hero.querySelector('.landscapes'), { yPercent: 12, ease: 'none', scrollTrigger: { trigger: hero, start: 'top top', end: 'bottom top', scrub: true } });
  gsap.to(hero.querySelector('.hero-copy'), { y: -60, opacity: 0.25, ease: 'none', scrollTrigger: { trigger: hero, start: '35% top', end: 'bottom top', scrub: true } });
  gsap.to(hero.querySelector('.region-caption'), { y: -30, opacity: 0, ease: 'none', scrollTrigger: { trigger: hero, start: '30% top', end: '80% top', scrub: true } });

  /* Nav: hides on scroll down, returns on scroll up */
  var lastY = 0;
  ScrollTrigger.create({ start: 120, end: 'max', onUpdate: function (st) {
    var y = st.scroll();
    if (y > lastY + 6 && y > 300) nav.classList.add('qm-hide');
    else if (y < lastY - 6) nav.classList.remove('qm-hide');
    lastY = y;
  }, onLeaveBack: function () { nav.classList.remove('qm-hide'); } });

  /* ---------- EXPERIENCE ---------- */
  /* Newsletter band: gold light sweep each time it comes into view */
  var band = document.getElementById('oro-banda');
  if (band) {
    band.classList.add('qm-band');
    var bs = document.createElement('div'); bs.className = 'qm-sweep qm-sweep-band'; band.appendChild(bs);
    ScrollTrigger.create({ trigger: band, start: 'top 85%', onEnter: run, onEnterBack: run });
    function run() { gsap.fromTo(bs, { xPercent: -120, opacity: 1 }, { xPercent: 300, duration: 1.8, ease: 'power2.inOut', onComplete: function () { gsap.set(bs, { opacity: 0 }); } }); }
    gsap.from(calm(band.querySelectorAll('p, form > *:not(.input--hidden):not(.oro-msg)')), { y: 16, opacity: 0, duration: 0.7, stagger: 0.1, ease: 'power3.out', onComplete: settle, scrollTrigger: { trigger: band, start: 'top 88%' } });
  }

  /* Sections: gold line draws along each section's top edge */
  document.querySelectorAll('section.border-t').forEach(function (s) {
    var line = document.createElement('span'); line.className = 'qm-edge'; s.classList.add('qm-rel'); s.appendChild(line);
    gsap.fromTo(line, { scaleX: 0 }, { scaleX: 1, duration: 1.6, ease: 'power2.inOut', scrollTrigger: { trigger: s, start: 'top 85%' } });
  });

  /* Section eyebrows and headings: letter spacing settles in */
  document.querySelectorAll('section .reveal > span.uppercase').forEach(function (el) {
    gsap.from(calm(el), { letterSpacing: '0.6em', opacity: 0, duration: 1.4, ease: 'power3.out', onComplete: settle, scrollTrigger: { trigger: el, start: 'top 90%' } });
  });

  /* Cards: arrive one after another instead of all at once */
  var groups = new Map();
  document.querySelectorAll('.glass-panel.reveal').forEach(function (p) {
    var k = p.parentElement; var i = groups.get(k) || 0; p.style.transitionDelay = (i * 0.12) + 's'; groups.set(k, i + 1);
  });
  document.querySelectorAll('.reveal').forEach(function (wrap) {
    var kids = wrap.querySelectorAll(':scope > .glass-panel');
    if (kids.length > 1) gsap.from(calm(kids), { y: 46, opacity: 0, duration: 0.9, stagger: 0.13, ease: 'power3.out', onComplete: settle, scrollTrigger: { trigger: wrap, start: 'top 85%' } });
  });

  /* Cards: lift and gold glow that follows the cursor */
  document.querySelectorAll('.glass-panel').forEach(function (p) {
    p.addEventListener('pointerenter', function () { p.style.transitionDelay = '0s'; p.classList.add('qm-card'); });
    p.addEventListener('pointermove', function (e) {
      var r = p.getBoundingClientRect();
      p.style.setProperty('--mx', (e.clientX - r.left) + 'px'); p.style.setProperty('--my', (e.clientY - r.top) + 'px');
    });
  });

  /* Buttons: gold shine on hover across the page */
  document.querySelectorAll('a.rounded-full, button.rounded-full, a.bg-gold-highlight').forEach(function (b) { b.classList.add('qm-btn'); });

  /* Big images: gentle parallax inside their frames */
  document.querySelectorAll('section:not(#top) img').forEach(function (img) {
    if (img.closest('nav') || img.naturalWidth && img.naturalWidth < 200) return;
    gsap.fromTo(img, { y: 24 }, { y: -24, ease: 'none', scrollTrigger: { trigger: img, start: 'top bottom', end: 'bottom top', scrub: true } });
  });

  window.addEventListener('load', function () { ScrollTrigger.refresh(); });
})();
