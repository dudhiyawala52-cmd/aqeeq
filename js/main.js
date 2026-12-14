(() => {
  const body = document.body;
  const loader = document.getElementById('loader');
  const loaderBg = document.getElementById('loaderBg');
  const loaderLogo = document.getElementById('loaderLogo');
  const headerLogo = document.querySelector('#headerLogo img');
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)';
  const EASE_IN_OUT = 'cubic-bezier(0.76, 0, 0.24, 1)';
  const INK = '#2A2928';

  function revealPage() {
    body.classList.remove('is-loading');
    loader.remove();
    document.querySelectorAll('.reveal').forEach((el, i) => {
      setTimeout(() => el.classList.add('is-in'), 90 * i);
    });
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

    // 3. The dark panel lifts away and the logo flies into the header box.
    const from = loaderLogo.getBoundingClientRect();
    const to = headerLogo.getBoundingClientRect();
    const scale = to.width / from.width;
    const dx = to.left - from.left;
    const dy = to.top - from.top;

    const flight = animate(loaderLogo,
      [{ transform: 'translate(0, 0) scale(1)' },
       { transform: `translate(${dx}px, ${dy}px) scale(${scale})` }],
      { duration: 1100, easing: EASE_IN_OUT });
    const recolour = letters.map(letter => animate(letter,
      [{ fill: '#FFFFFF' }, { fill: INK }], { duration: 700, delay: 250, easing: 'ease-out' }));
    const lift = animate(loaderBg,
      [{ clipPath: 'inset(0 0 0 0)' }, { clipPath: 'inset(0 0 100% 0)' }],
      { duration: 1100, easing: EASE_IN_OUT });

    await Promise.all([flight, lift, ...recolour]);
    revealPage();
  }

  if (reduceMotion || !loaderLogo.animate) {
    revealPage();
  } else {
    const start = () => playLoader().catch(revealPage);
    (document.fonts ? document.fonts.ready : Promise.resolve()).then(start, start);
  }

  // ---------- Header: menu ----------
  const navbox = document.getElementById('navbox');
  const menuBtn = document.getElementById('menuBtn');
  const panel = document.getElementById('navPanel');

  function setMenu(open) {
    navbox.classList.toggle('is-open', open);
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.querySelector('.navbox__menu-label').textContent = open ? 'Close' : 'Menu';
    panel.inert = !open;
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
