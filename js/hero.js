// Hero: a red "growth line" underlines the last word of the headline,
// then climbs like a rising chart through the services to the red arrow.
(() => {
  const hero = document.getElementById('hero');
  if (!hero) return;

  const svg = document.getElementById('growth');
  const line = document.getElementById('growthLine');
  const dotsLayer = document.getElementById('growthDots');
  const mark = document.getElementById('growthMark');
  const word = document.getElementById('growthWord');
  const copy = document.getElementById('heroCopy');
  const list = document.getElementById('nodes');
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const SVG_NS = 'http://www.w3.org/2000/svg';

  const SERVICES = [
    ['Branding', 'Strategy, identity and brand guidelines.'],
    ['Web design', 'UI/UX, WordPress and e-commerce websites.'],
    ['SEO', 'Technical, on-page and local SEO.'],
    ['Google Ads', 'Google and Meta ads that bring in leads.'],
    ['Social media', 'Strategy, content and paid social.'],
    ['AI automation', 'AI-powered marketing and workflows.'],
  ];

  list.innerHTML = SERVICES.map(([name, desc]) =>
    `<li class="node"><button type="button">${name}<small><span>${desc}</span></small></button></li>`
  ).join('');
  const nodes = [...list.children];

  // Tap support for touch screens: tap a service to open its description.
  nodes.forEach(node => node.querySelector('button').addEventListener('click', () => {
    const open = !node.classList.contains('is-active');
    nodes.forEach(n => n.classList.remove('is-active'));
    node.classList.toggle('is-active', open);
  }));

  let geo = null;      // current geometry: points, lengths, total
  let drawn = 0;       // how much of the line is drawn, 0..1
  let started = false;
  let offsetY = 0, mx = 0, my = 0, tx = 0, ty = 0;

  const isWide = () => window.innerWidth > 900;

  function build() {
    const W = hero.clientWidth;
    const H = hero.clientHeight;
    const h = hero.getBoundingClientRect();
    const w = word.getBoundingClientRect();
    const size = parseFloat(getComputedStyle(word).fontSize);

    // Measure the word without the parallax offset applied to the copy and line.
    const shift = offsetY;
    const left = w.left - h.left;
    const right = w.right - h.left;
    // The word itself may still be mid-animation (sliding up), so take the
    // baseline from its line box, which never moves.
    const ln = word.closest('.ln').getBoundingClientRect();
    const base = ln.bottom - h.top - shift - size * 0.2;

    const pts = [];
    const nodeIdx = [];
    if (isWide()) {
      // Underline the word, then climb.
      pts.push([left - size * 0.05, base]);
      pts.push([right + size * 0.15, base]);
      const start = [right + size * 0.6, base - size * 0.05];
      const end = [W - Math.max(70, W * 0.07), Math.max(150, H * 0.2)];
      pts.push(start);
      const n = SERVICES.length;
      for (let i = 1; i <= n; i++) {
        const t = i / (n + 1);
        const x = start[0] + (end[0] - start[0]) * t;
        // A rising chart in uneven steps: steep climbs, then short flats.
        const stepT = (i - (i % 2 ? 0.75 : 0.15)) / (n + 1);
        const y = start[1] + (end[1] - start[1]) * Math.max(0, stepT);
        nodeIdx.push(pts.length);
        pts.push([x, y]);
      }
      pts.push(end);
    } else {
      // Small screens: underline the word and finish with a short upward tick.
      pts.push([left - size * 0.1, base]);
      pts.push([right - size * 0.1, base]);
      const tip = [Math.min(right + size * 0.55, W - 34), base - size * 0.75];
      pts.push(tip);
    }

    // Cumulative lengths so the dots and labels appear as the line reaches them.
    const lens = [0];
    for (let i = 1; i < pts.length; i++) {
      const [x0, y0] = pts[i - 1];
      const [x1, y1] = pts[i];
      lens.push(lens[i - 1] + Math.hypot(x1 - x0, y1 - y0));
    }
    const total = lens[lens.length - 1];

    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    line.setAttribute('d', 'M' + pts.map(p => p.map(v => v.toFixed(1)).join(',')).join('L'));
    line.style.strokeDasharray = `${total} ${total}`;

    dotsLayer.innerHTML = nodeIdx.map(i =>
      `<circle class="growth__dot" cx="${pts[i][0].toFixed(1)}" cy="${pts[i][1].toFixed(1)}" r="5"/>`
    ).join('');
    const dots = [...dotsLayer.children];

    // Place the labels: above the peaks, below the dips.
    nodes.forEach((node, k) => {
      if (!isWide()) { node.style.left = node.style.top = ''; return; }
      const [x, y] = pts[nodeIdx[k]];
      node.style.left = `${x}px`;
      node.style.top = `${y}px`;
      const prev = pts[nodeIdx[k] - 1];
      node.classList.toggle('is-up', prev[1] - y < size * 0.4);
    });

    geo = { pts, lens, total, nodeIdx, dots };
    paint();
  }

  function placeMark() {
    // Measure the arrow at full size, whatever its current animation state.
    const end = geo.pts[geo.pts.length - 1];
    const width = mark.clientWidth || parseFloat(getComputedStyle(mark).width);
    const height = width * 320 / 250;
    mark.style.left = `${end[0] - width * 0.06}px`;
    mark.style.top = `${end[1] - height * 0.94}px`;
  }

  function paint() {
    if (!geo) return;
    const { lens, total, nodeIdx, dots } = geo;
    const len = total * drawn;
    line.style.strokeDashoffset = `${total - len}`;
    nodeIdx.forEach((i, k) => {
      const on = len >= lens[i] - 1;
      dots[k].classList.toggle('is-on', on);
      if (isWide()) nodes[k].classList.toggle('is-on', on);
    });
    if (!isWide()) nodes.forEach(n => n.classList.toggle('is-on', drawn > 0.5));
    placeMark();
    mark.classList.toggle('is-on', drawn >= 0.999);
  }

  function draw() {
    if (started) return;
    started = true;
    build();
    if (reduceMotion) { drawn = 1; paint(); return; }
    const duration = isWide() ? 2600 : 1200;
    const t0 = performance.now() + 450; // let the headline rise first
    const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    const step = now => {
      const t = Math.min(1, Math.max(0, (now - t0) / duration));
      drawn = ease(t);
      paint();
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  // Start once the loader has handed over the page.
  if (document.documentElement.dataset.ready) draw();
  else window.addEventListener('aqeeq:ready', draw, { once: true });

  const ro = new ResizeObserver(() => { if (started) build(); });
  ro.observe(hero);

  // ---------- Depth: mouse and scroll parallax ----------
  // Uses the CSS `translate` property so it never fights the pop-in
  // animations, which use `transform`.
  function tick() {
    mx += (tx - mx) * 0.06;
    my += (ty - my) * 0.06;
    const s = Math.min(window.scrollY, hero.offsetHeight);
    // Copy and line sink together, slower than the page, so the underline
    // stays on its word; the services float a little; the arrow flies up.
    offsetY = s * 0.12;
    copy.style.translate = `0 ${offsetY}px`;
    svg.style.translate = `0 ${offsetY}px`;
    list.style.translate = `${mx * 8}px ${offsetY + my * 6}px`;
    mark.style.translate = `${mx * 14}px ${offsetY - s * 0.35 + my * 10}px`;
    requestAnimationFrame(tick);
  }
  if (!reduceMotion) {
    if (window.matchMedia('(hover: hover)').matches) {
      hero.addEventListener('mousemove', e => {
        const r = hero.getBoundingClientRect();
        tx = ((e.clientX - r.left) / r.width - 0.5) * 2;
        ty = ((e.clientY - r.top) / r.height - 0.5) * 2;
      });
      hero.addEventListener('mouseleave', () => { tx = 0; ty = 0; });
    }
    requestAnimationFrame(tick);
  }
})();
