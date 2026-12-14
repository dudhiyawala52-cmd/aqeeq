(() => {
  const body = document.body;
  const loader = document.getElementById('loader');
  const loaderBg = document.getElementById('loaderBg');
  const loaderLogo = document.getElementById('loaderLogo');
  const headerMark = document.querySelector('#brand .brand__mark');
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)';
  const EASE_IN_OUT = 'cubic-bezier(0.76, 0, 0.24, 1)';

  function revealPage() {
    body.classList.remove('is-loading');
    loader.remove();
    document.querySelectorAll('.reveal').forEach((el, i) => {
      setTimeout(() => el.classList.add('is-in'), 90 * i);
    });
  }

  // Draw the red "a" as one continuous movement: in along the bottom,
  // round the curve, up the diagonal into the tip, and on into the two arms
  // growing outward from the tip. One easing runs across the whole
  // distance, so the speed never drops between the parts.
  function paintMark(svgEl, isCancelled = () => false, duration = 1500) {
    const chain = [...svgEl.querySelectorAll('[class*="__seg--"]')];
    const arms = [...svgEl.querySelectorAll('[class*="__arm"]')];
    const chainLens = chain.map(el => el.getTotalLength());
    const armLen = Math.max(...arms.map(el => el.getTotalLength()));
    const total = chainLens.reduce((a, b) => a + b, 0) + armLen;
    const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    const set = d => {
      chain.forEach((el, i) => {
        const len = chainLens[i];
        el.style.strokeDashoffset = String(1 - Math.min(Math.max(d, 0), len) / len);
        d -= len;
      });
      const arm = String(1 - Math.min(Math.max(d, 0), armLen) / armLen);
      arms.forEach(el => { el.style.strokeDashoffset = arm; });
    };
    set(0);
    return new Promise((resolve, reject) => {
      const t0 = performance.now();
      const step = now => {
        if (isCancelled()) { reject(new Error('cancelled')); return; }
        const t = Math.min(1, (now - t0) / duration);
        set(ease(t) * total);
        if (t < 1) requestAnimationFrame(step);
        else resolve();
      };
      requestAnimationFrame(step);
    });
  }

  function clearMark(svgEl) {
    svgEl.querySelectorAll('[class*="__seg"]').forEach(el => { el.style.strokeDashoffset = ''; });
  }

  function animate(el, keyframes, options) {
    return el.animate(keyframes, { fill: 'forwards', ...options }).finished;
  }

  async function playLoader() {
    const letters = [...loaderLogo.querySelectorAll('.letter')];

    // Start with the red "a" mark alone in the centre of the screen.
    // 124.2 / 1495.5 is where the mark's centre sits in the logo's width.
    const markOffset = (0.5 - 124.2 / 1495.5) * 100;
    loaderLogo.style.transform = `translateX(${markOffset}%)`;

    // 1. The "a" is painted in one stroke: in along the bottom, round the
    //    curve and up the diagonal; then the arrow's two arms open out.
    await new Promise(r => setTimeout(r, 250));
    await paintMark(loaderLogo, undefined, 1500);
    loaderLogo.classList.remove('is-painting');
    await new Promise(r => setTimeout(r, 150));

    // 2. The logo slides to centre while "qeeq" rises in, letter by letter.
    const slide = animate(loaderLogo,
      [{ transform: `translateX(${markOffset}%)` }, { transform: 'translateX(0)' }],
      { duration: 900, easing: EASE_IN_OUT });
    const rise = letters.map((letter, i) => animate(letter,
      [{ transform: 'translateY(105%)' }, { transform: 'translateY(0)' }],
      { duration: 800, delay: 180 + i * 80, easing: EASE_OUT }));
    await Promise.all([slide, ...rise]);
    loaderLogo.style.transform = 'none';
    await new Promise(r => setTimeout(r, 350));

    // 3. The dark panel lifts away; the name tucks away and the symbol
    //    flies into the centre of the header box.
    const from = loaderLogo.getBoundingClientRect();
    const to = headerMark.getBoundingClientRect();
    const markWidth = from.width * 250 / 1495.5;
    const scale = to.width / markWidth;
    const dx = to.left - from.left;
    const dy = to.top - from.top;

    const flight = animate(loaderLogo,
      [{ transform: 'translate(0, 0) scale(1)' },
       { transform: `translate(${dx}px, ${dy}px) scale(${scale})` }],
      { duration: 1100, easing: EASE_IN_OUT });
    const tuck = letters.map((letter, i) => animate(letter,
      [{ transform: 'translateY(0)', opacity: 1 }, { transform: 'translateY(105%)', opacity: 0 }],
      { duration: 500, delay: (letters.length - 1 - i) * 50, easing: EASE_IN_OUT }));
    const lift = animate(loaderBg,
      [{ clipPath: 'inset(0 0 0 0)' }, { clipPath: 'inset(0 0 100% 0)' }],
      { duration: 1100, easing: EASE_IN_OUT });

    await Promise.all([flight, lift, ...tuck]);
    revealPage();
  }

  if (reduceMotion || !loaderLogo.animate) {
    revealPage();
  } else {
    const start = () => playLoader().catch(revealPage);
    (document.fonts ? document.fonts.ready : Promise.resolve()).then(start, start);
  }

  // ---------- Header logo: hover repaints the symbol, then shows the name ----------
  const brand = document.getElementById('brand');
  const brandMark = brand.querySelector('.brand__mark');
  let hoverRun = 0;

  async function brandEnter() {
    const run = ++hoverRun;
    brand.classList.remove('is-expanded');
    if (reduceMotion) { brand.classList.add('is-expanded'); return; }
    // Hide the symbol, then paint it back in the same continuous movement.
    brand.classList.add('is-painting');
    try {
      await paintMark(brandMark, () => run !== hoverRun, 650);
    } catch (e) { return; } // cancelled by a newer hover or by leaving
    brand.classList.remove('is-painting');
    if (run === hoverRun) brand.classList.add('is-expanded');
  }
  function brandLeave() {
    hoverRun++;
    clearMark(brandMark);
    brand.classList.remove('is-expanded', 'is-painting');
  }
  brand.addEventListener('mouseenter', brandEnter);
  brand.addEventListener('mouseleave', brandLeave);
  brand.addEventListener('focus', () => { if (brand.matches(':focus-visible')) brandEnter(); });
  brand.addEventListener('blur', brandLeave);

  // ---------- Menu: "Our story" video card ----------
  // Put the video file's path in data-src on #storyVideo to make it play.
  const story = document.getElementById('story');
  const storyVideo = document.getElementById('storyVideo');
  story.addEventListener('click', () => {
    const src = storyVideo.dataset.src;
    if (!src) return;
    if (!storyVideo.src) storyVideo.src = src;
    story.classList.add('is-playing');
    storyVideo.controls = true;
    storyVideo.play().catch(() => {});
  });

  // ---------- Header: menu ----------
  const navbox = document.getElementById('navbox');
  const menuBtn = document.getElementById('menuBtn');
  const panel = document.getElementById('navPanel');

  function setMenu(open) {
    navbox.classList.toggle('is-open', open);
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.querySelector('.navbox__menu-label').textContent = open ? 'Close' : 'Menu';
    panel.inert = !open;
    body.classList.toggle('menu-open', open);
    if (!open && story.classList.contains('is-playing')) storyVideo.pause();
  }
  menuBtn.addEventListener('click', () => setMenu(!navbox.classList.contains('is-open')));
  panel.addEventListener('click', e => { if (e.target.closest('a')) setMenu(false); });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && navbox.classList.contains('is-open')) { setMenu(false); menuBtn.focus(); }
  });
  document.addEventListener('click', e => {
    if (navbox.classList.contains('is-open') && !navbox.contains(e.target)) setMenu(false);
  });

  // ---------- Header: hide on scroll down, show on scroll up ----------
  const header = document.getElementById('siteHeader');
  let lastY = window.scrollY;
  let ticking = false;
  window.addEventListener('scroll', () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      const y = window.scrollY;
      const goingDown = y > lastY;
      const menuOpen = navbox.classList.contains('is-open');
      header.classList.toggle('is-hidden', goingDown && y > 140 && !menuOpen);
      lastY = y;
      ticking = false;
    });
  }, { passive: true });
})();
