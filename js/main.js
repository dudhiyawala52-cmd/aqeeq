(() => {
  const body = document.body;
  const loader = document.getElementById('loader');
  const loaderBg = document.getElementById('loaderBg');
  const loaderLogo = document.getElementById('loaderLogo');
  const headerMark = document.querySelector('#brand .brand__mark');
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)';
  const EASE_IN_OUT = 'cubic-bezier(0.76, 0, 0.24, 1)';

  // ---------- Smooth scrolling (Lenis) ----------
  const lenis = (window.Lenis && !reduceMotion) ? new window.Lenis({ lerp: 0.09, wheelMultiplier: 1 }) : null;
  if (lenis) {
    lenis.stop();
    const raf = time => { lenis.raf(time); requestAnimationFrame(raf); };
    requestAnimationFrame(raf);
  }
  window.aqeeq = { lenis, reduceMotion };

  function revealPage() {
    body.classList.remove('is-loading');
    loader.remove();
    if (lenis) lenis.start();
    document.querySelector('.hero__title')?.classList.add('is-in');
    document.querySelectorAll('.reveal').forEach((el, i) => {
      setTimeout(() => el.classList.add('is-in'), 150 + 110 * i);
    });
    // Tell the hero it can start drawing the growth line.
    document.documentElement.dataset.ready = '1';
    window.dispatchEvent(new Event('aqeeq:ready'));
  }

  function animate(el, keyframes, options) {
    return el.animate(keyframes, { fill: 'forwards', ...options }).finished;
  }

  async function playLoader() {
    const line = loaderLogo.querySelector('.mark-line');
    const fill = loaderLogo.querySelector('.mark-fill');
    const letters = [...loaderLogo.querySelectorAll('.letter')];

    // Start with the red "a" mark alone in the centre of the screen.
    // 124 / 1493 is where the mark's centre sits in the logo's width.
    const markOffset = (0.5 - 124 / 1493) * 100;
    loaderLogo.style.transform = `translateX(${markOffset}%)`;

    // 1. The mark draws itself as a line, then fills in.
    await animate(line, [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }],
      { duration: 1100, easing: EASE_IN_OUT, delay: 200 });
    animate(fill, [{ opacity: 0 }, { opacity: 1 }], { duration: 350, easing: 'ease-out' });
    await animate(line, [{ opacity: 1 }, { opacity: 0 }], { duration: 350 });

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
    const markWidth = from.width * 250 / 1493;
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
    if (lenis) open ? lenis.stop() : lenis.start();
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

  // ---------- Buttons lean towards the cursor ----------
  if (!reduceMotion && window.matchMedia('(hover: hover)').matches) {
    document.querySelectorAll('.magnet').forEach(el => {
      el.addEventListener('mousemove', e => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left - r.width / 2) * 0.25;
        const y = (e.clientY - r.top - r.height / 2) * 0.35;
        el.style.transition = 'transform 0.15s ease-out, background 0.25s, color 0.25s, border-color 0.25s';
        el.style.transform = `translate(${x}px, ${y}px)`;
      });
      el.addEventListener('mouseleave', () => {
        el.style.transition = 'transform 0.6s cubic-bezier(0.22, 1, 0.36, 1), background 0.25s, color 0.25s, border-color 0.25s';
        el.style.transform = '';
      });
    });
  }
})();
