/* QORI AI motion layer (only on /aprende/, the former homepage). Adds movement only: no layout, copy or image changes.
   Needs gsap.min.js + ScrollTrigger.min.js (3.12.5) loaded before this file.
   Respects prefers-reduced-motion: the page stays exactly as it is today.
   Desktop: full layer. Phones (<=760px): a light title intro only. */
(function () {
  if (!window.gsap || !window.ScrollTrigger) return;
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  gsap.registerPlugin(ScrollTrigger);

  /* ---------- PHONES (<=760px): light intro only, no letter splitting, no scroll effects ---------- */
  if (window.matchMedia && matchMedia('(max-width: 760px)').matches) {
    var mh = document.getElementById('top');
    if (!mh) return;
    var ml = mh.querySelector('.landscape');
    if (ml) ml.classList.add('qm-kenburns');
    var mc = function (sel) { return mh.querySelectorAll(sel); };
    var mt = gsap.timeline({ defaults: { ease: 'power3.out', duration: 0.8 } });
    [mc('.scene-meta > *'), mc('.hero-copy h1'), mc('.hero-copy p'), mc('.hero-copy a'), mc('.hero-footnote')].forEach(function (els, i) {
      Array.prototype.forEach.call(els, function (e) { e.classList.add('qm-anim'); });
      mt.from(els, { y: 18, opacity: 0, stagger: 0.08, onComplete: function () { this.targets().forEach(function (e) { gsap.set(e, { clearProps: 'opacity,transform' }); e.classList.remove('qm-anim'); }); } }, 0.15 + i * 0.12);
    });
    return;
  }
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
  var links = nav ? nav.querySelectorAll('.menu a') : [];
  links.forEach(function (a) { a.classList.add('qm-ul'); });
  var cta = nav && nav.querySelector('.nav-wa');

  var hero = document.getElementById('top');
  var land = hero.querySelector('.landscape');
  var scenery = hero.querySelectorAll('.landscape, .hero-video'); // still image and, on desktop, the hero video zoom together
  var h1 = hero.querySelector('.hero-copy h1');
  var em = h1.querySelector('em');
  var original = h1.innerHTML;

  /* Title: each word rises out of its own mask, from blurred to sharp */
  function maskWords(node) {
    Array.prototype.slice.call(node.childNodes).forEach(function (n) {
      if (n.nodeType === 3) {
        var frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(function (part) {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
          var m = document.createElement('span'); m.className = 'qm-mask';
          var w = document.createElement('span'); w.className = 'qm-word'; w.textContent = part;
          m.appendChild(w); frag.appendChild(m);
        });
        n.parentNode.replaceChild(frag, n);
      } else if (n.nodeType === 1 && n.tagName !== 'BR') maskWords(n);
    });
  }
  maskWords(h1);
  var words = h1.querySelectorAll('.qm-word');
  var emWords = em ? em.querySelectorAll('.qm-word') : [];

  var heroBtns = hero.querySelectorAll('.hero-copy a');
  heroBtns.forEach(function (b) { b.classList.add('qm-btn'); });

  if (land) land.style.transition = 'opacity 1s ease';

  var copy = hero.querySelector('.hero-copy');
  var T = 0.9; // the landscape plays alone for a moment, like a film opening
  var tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
  tl.fromTo(scenery, { scale: 1.16 }, { scale: 1.02, duration: 4.2, ease: 'power2.out' }, 0)
    .from(calm(nav), { yPercent: -100, opacity: 0, duration: 0.9, onComplete: settle }, T + 0.2)
    .from(logo, { scale: 0.85, opacity: 0, duration: 1.1 }, T + 0.3)
    .from(calm(links), { y: -8, opacity: 0, duration: 0.6, stagger: 0.05, onComplete: settle }, T + 0.45)
    .from(calm(cta), { scale: 0.8, opacity: 0, duration: 0.7, ease: 'back.out(2)', onComplete: settle }, T + 0.7)
    .from(hero.querySelectorAll('.scene-meta > *'), { y: 10, opacity: 0, duration: 0.8, stagger: 0.15 }, T)
    .from(words, { yPercent: 115, opacity: 0, filter: 'blur(12px)', duration: 1.1, stagger: 0.12, ease: 'expo.out' }, T + 0.1)
    .from(emWords, { scale: 1.12, transformOrigin: '0% 80%', duration: 1.6, ease: 'expo.out' }, T + 0.45)
    .from(hero.querySelector('.hero-copy p'), { y: 22, opacity: 0, duration: 0.9 }, T + 0.15) // early, so the largest text paints soon
    .from(calm(heroBtns), { y: 18, opacity: 0, duration: 0.7, stagger: 0.12, onComplete: settle }, T + 0.75)
    .from(hero.querySelector('.hero-footnote'), { opacity: 0, x: -12, duration: 0.7 }, T + 1.0)
    .from(hero.querySelector('.caption-rule'), { scaleX: 0, transformOrigin: 'left', duration: 0.8 }, T + 1.0)
    .from(hero.querySelectorAll('.region-caption > *:not(.caption-rule)'), { y: 14, opacity: 0, duration: 0.7, stagger: 0.1 }, T + 1.1)
    .add(function () {
      heroBtns.forEach(function (b) { b.classList.add('qm-shine'); setTimeout(function () { b.classList.remove('qm-shine'); }, 1100); });
      h1.innerHTML = original;
      /* Slow, endless camera push on the landscape (video + still together) */
      gsap.to(scenery, { scale: 1.08, duration: 22, ease: 'sine.inOut', yoyo: true, repeat: -1 });
    });

  document.documentElement.classList.remove('qm-pre'); // intro has started: show the hero (its from-states are already set)

  /* Slow cinematic drift of the hero image after the intro */

  /* Scroll: the hero holds for a moment while the camera pushes into the landscape,
     the title rises and fades, then the next section slides up over it */
  var push = gsap.timeline({ scrollTrigger: { trigger: hero, start: 'top top', end: '+=65%', pin: true, scrub: 0.6, anticipatePin: 1 } });
  push.to(hero.querySelector('.landscapes'), { scale: 1.28, ease: 'none' }, 0)
      .to(copy, { y: -90, opacity: 0, ease: 'none' }, 0)
      .to(hero.querySelector('.region-caption'), { y: -40, opacity: 0, ease: 'none' }, 0)
      .to(hero.querySelector('.scene-meta'), { opacity: 0, ease: 'none' }, 0);

  /* Nav: hides on scroll down, returns on scroll up */
  var lastY = 0;
  ScrollTrigger.create({ start: 120, end: 'max', onUpdate: function (st) {
    var y = st.scroll();
    if (y > lastY + 6 && y > 300) nav.classList.add('qm-hide');
    else if (y < lastY - 6) nav.classList.remove('qm-hide');
    lastY = y;
  }, onLeaveBack: function () { nav.classList.remove('qm-hide'); } });

  /* ---------- EXPERIENCE ---------- */
  /* Newsletter band: text and form settle in when it comes into view */
  var band = document.getElementById('oro-banda');
  if (band) {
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

  window.addEventListener('load', function () {
    ScrollTrigger.refresh();
    /* The pin adds height above the sections, so a link opened straight to #section lands short: go there again once the layout is final */
    var id = location.hash.slice(1), t = id && document.getElementById(id);
    if (t) requestAnimationFrame(function () { t.scrollIntoView(); });
  });
})();
