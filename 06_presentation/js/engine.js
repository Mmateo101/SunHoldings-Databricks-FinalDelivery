/* SUN HOLDINGS FRAUD ANALYSIS — engine: state-based steps, comic-panel wipe, rain, pen */
let D = null;
const stage = document.getElementById('stage'), scenesEl = document.getElementById('scenes');
const RAIN = { target: 0, cur: 0 };

/* ---------- piece helpers (used by scenes) ---------- */
function BG(root, s) { const d = document.createElement('div'); d.className = 'bg'; d.innerHTML = `<svg viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid slice">${s}</svg>`; root.appendChild(d); return d; }
function mk(root, w0, h0, html) {
  const d = document.createElement('div'); d.className = 'pc'; d.style.width = w0 + 'px'; d.style.height = h0 + 'px'; d.innerHTML = html;
  root.appendChild(d); d.w0 = w0; d.h0 = h0; d._on = false; root._pieces.push(d);
  gsap.set(d, { autoAlpha: 0, x: 0, y: 0, scale: 1, transformOrigin: '0 0' }); return d;
}
function put(el, tl, x, y, w, o = {}) {
  const s = w / el.w0, t = o.at || 0, rot = o.rot || 0;
  if (!el._on) {
    const off = { up: [0, 110], down: [0, -110], left: [-220, 0], right: [240, 0], none: [0, 0] }[o.from || 'up'];
    tl.set(el, { x: x + off[0], y: y + off[1], scale: s, rotation: rot + (o.rin ?? (o.from === 'none' ? 0 : -4)) }, t);
    tl.to(el, { autoAlpha: 1, x, y, rotation: rot, duration: .9, ease: 'power3.out' }, t);
    el._on = true;
  } else tl.to(el, { x, y, scale: s, rotation: rot, autoAlpha: 1, duration: 1, ease: 'power3.inOut' }, t);
}
function hide(el, tl, t = 0) { if (el._on) { tl.to(el, { autoAlpha: 0, duration: .35 }, t); el._on = false; } }
function vis(el, show, tl, t = 0) {
  if (show && !el._on) { tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: .4 }, t); el._on = true; }
  else if (!show && el._on !== false) { tl.to(el, { autoAlpha: 0, duration: .3 }, t); el._on = false; }
}

/* ---------- caption ---------- */
function setCap(S, text, tl) {
  if (text === S.capText) return; S.capText = text;
  if (!text) { tl.to(S.cap, { autoAlpha: 0, duration: .3 }, 0); return; }
  S.cap.innerHTML = text.split('').map(c => `<span class="ch">${c === ' ' ? '&nbsp;' : esc(c)}</span>`).join('');
  tl.set(S.cap, { autoAlpha: 1 }, 0);
  tl.fromTo(S.cap, { x: -60 }, { x: 0, duration: .6, ease: 'power3.out' }, 0);
  tl.fromTo(S.cap.querySelectorAll('.ch'), { y: 34, opacity: 0, rotation: 10 }, { y: 0, opacity: 1, rotation: 0, stagger: .022, duration: .5, ease: 'back.out(2)' }, .1);
}

/* ---------- navigation ---------- */
let FLAT = [], cur = -1, curScene = -1, curTl = null, wipeTl = null, pending = null;
function buildAll() {
  SC.forEach((S, i) => {
    const r = document.createElement('div'); r.className = 'scene'; r._pieces = []; scenesEl.appendChild(r); S.root = r;
    S.build(r); S.cap = document.createElement('div'); S.cap.className = 'cap'; r.appendChild(S.cap); gsap.set(S.cap, { autoAlpha: 0 });
    S.caps = typeof S.caps === 'function' ? S.caps() : S.caps; S.steps = S.caps.length;
    for (let k = 0; k < S.steps; k++) FLAT.push([i, k]);
  });
}
function resetScene(S) {
  S.root._pieces.forEach(p => { gsap.killTweensOf(p); gsap.set(p, { autoAlpha: 0 }); p._on = false; });
  S.root.querySelectorAll('.gOut').forEach(g => { gsap.set(g, { autoAlpha: 0 }); g._on = false; });
  gsap.set(S.cap, { autoAlpha: 0 }); S.capText = undefined; S.reset && S.reset();
}
function switchTo(si) {
  if (curScene >= 0) { const O = SC[curScene]; O.leave && O.leave(); O.root.classList.remove('live'); O.root.style.visibility = 'hidden'; O._breath && O._breath.kill(); }
  curScene = si; const S = SC[si]; resetScene(S);
  S.root.style.visibility = 'visible'; S.root.classList.add('live');
  RAIN.target = S.rain || 0;
  S._breath = gsap.fromTo(S.bg, { scale: 1 }, { scale: 1.03, duration: 14, repeat: -1, yoyo: true, ease: 'sine.inOut', transformOrigin: '50% 50%' });
  S.enter && S.enter();
}
function runStep(S, k, animate) {
  curTl = gsap.timeline(); setCap(S, S.caps[k], curTl); S.go(k, curTl);
  if (!animate) curTl.progress(1);
}
function finish() {
  if (wipeTl) { wipeTl.kill(); wipeTl = null; gsap.set('#wipe .sh', { xPercent: 0, x: 2600 }); if (pending) { const p = pending; pending = null; p(); } }
  if (curTl) { curTl.progress(1); curTl.kill(); curTl = null; }
}
function goto(n, animate) {
  n = Math.max(0, Math.min(FLAT.length - 1, n)); finish();
  const prev = cur; cur = n; const [si, k] = FLAT[n];
  history.replaceState(null, '', '#' + (n + 1));
  document.getElementById('bar').style.transform = `scaleX(${(n + 1) / FLAT.length})`;
  if (si !== curScene) {
    if (animate && n === prev + 1 && curScene >= 0) wipe(() => { switchTo(si); runStep(SC[si], k, true); });
    else { switchTo(si); if (!(animate && prev < 0)) RAIN.cur = RAIN.target; runStep(SC[si], k, animate && prev < 0); }
  } else runStep(SC[si], k, animate);
}
function wipe(mid) {
  const sh = [...document.querySelectorAll('#wipe .sh')]; pending = mid;
  wipeTl = gsap.timeline({ onComplete: () => { wipeTl = null; } });
  sh.forEach((s, i) => { wipeTl.fromTo(s, { x: 2200 + i * 120 }, { x: s._x, duration: .42, ease: 'power3.in' }, i * .06); });
  wipeTl.add(() => { if (pending) { const p = pending; pending = null; p(); } }, .42 + sh.length * .06);
  sh.forEach((s, i) => wipeTl.to(s, { x: -900 - i * 80, duration: .5, ease: 'power3.out' }, .5 + sh.length * .06 + i * .05));
}
function buildWipe() {
  const w = document.getElementById('wipe'); const xs = [-80, 420, 900, 1380];
  xs.forEach((x, i) => { const d = document.createElement('div'); d.className = 'sh'; d.style.width = '620px'; d.style.left = '0'; d.style.transform = `skewX(-14deg)`; d._x = x; w.appendChild(d); gsap.set(d, { x: 2600, skewX: -14 }); });
}

/* ---------- stage fit ---------- */
let SCALE = 1;
function fit() { SCALE = Math.min(innerWidth / 1920, innerHeight / 1080); stage.style.left = (innerWidth - 1920 * SCALE) / 2 + 'px'; stage.style.top = (innerHeight - 1080 * SCALE) / 2 + 'px'; stage.style.transform = `scale(${SCALE})`; }
addEventListener('resize', fit);

/* ---------- rain + grain ---------- */
function startRain() {
  const cv = document.getElementById('rain'), cx = cv.getContext('2d'); const drops = [];
  for (let i = 0; i < 260; i++) drops.push({ x: Math.random() * 2100, y: Math.random() * 1080, l: 18 + Math.random() * 30, v: 16 + Math.random() * 14, a: .15 + Math.random() * .35 });
  const splash = [];
  (function f() {
    RAIN.cur += (RAIN.target - RAIN.cur) * .02;
    cx.clearRect(0, 0, 1920, 1080);
    if (RAIN.cur > .01) {
      const n = Math.floor(drops.length * RAIN.cur); cx.lineWidth = 1.6; cx.lineCap = 'round';
      for (let i = 0; i < n; i++) { const d = drops[i]; d.y += d.v; d.x -= d.v * .22; if (d.y > 1080) { if (Math.random() < .3) splash.push({ x: d.x, y: 880 + Math.random() * 190, t: 0 }); d.y = -40; d.x = Math.random() * 2100; } cx.strokeStyle = `rgba(159,178,207,${d.a * Math.min(1, RAIN.cur * 1.3)})`; cx.beginPath(); cx.moveTo(d.x, d.y); cx.lineTo(d.x + d.l * .22, d.y - d.l); cx.stroke(); }
      for (let i = splash.length - 1; i >= 0; i--) { const s = splash[i]; s.t++; cx.strokeStyle = `rgba(159,178,207,${.4 * (1 - s.t / 14) * RAIN.cur})`; cx.beginPath(); cx.ellipse(s.x, s.y, s.t * 1.4, s.t * .4, 0, 0, Math.PI * 2); cx.stroke(); if (s.t > 14) splash.splice(i, 1); }
    }
    requestAnimationFrame(f);
  })();
  const g = document.getElementById('grain'), gx = g.getContext('2d'), img = gx.createImageData(480, 270);
  for (let i = 0; i < img.data.length; i += 4) { const v = Math.random() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 60; }
  gx.putImageData(img, 0, 0); g.style.width = '1920px'; g.style.height = '1080px';
  setInterval(() => { g.style.transform = `translate(${(Math.random() - .5) * 8}px,${(Math.random() - .5) * 8}px)`; }, 90);
}

/* ---------- pen ---------- */
const PEN = { mode: null, drawing: false };
function setupPen() {
  const cv = document.getElementById('ink'), cx = cv.getContext('2d');
  const pos = e => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / SCALE, (e.clientY - r.top) / SCALE]; };
  cv.addEventListener('pointerdown', e => { if (!PEN.mode) return; PEN.drawing = true; const [x, y] = pos(e); cx.beginPath(); cx.moveTo(x, y); });
  cv.addEventListener('pointermove', e => {
    if (!PEN.drawing) return; const [x, y] = pos(e);
    if (PEN.mode === 'E') { cx.globalCompositeOperation = 'destination-out'; cx.lineWidth = 50; cx.strokeStyle = '#000'; }
    else if (PEN.mode === 'H') { cx.globalCompositeOperation = 'source-over'; cx.lineWidth = 30; cx.strokeStyle = 'rgba(233,180,76,.35)'; }
    else { cx.globalCompositeOperation = 'source-over'; cx.lineWidth = 6; cx.strokeStyle = '#C8372D'; }
    cx.lineCap = 'round'; cx.lineJoin = 'round'; cx.lineTo(x, y); cx.stroke();
  });
  addEventListener('pointerup', () => PEN.drawing = false);
  PEN.set = m => { PEN.mode = PEN.mode === m ? null : m; cv.classList.toggle('on', !!PEN.mode); };
  PEN.off = () => { PEN.mode = null; cv.classList.remove('on'); };
  PEN.clear = () => cx.clearRect(0, 0, 1920, 1080);
}

/* ---------- keys ---------- */
addEventListener('keydown', e => {
  if (e.repeat || !D) return; const k = e.key;
  if (k === ' ' || k === 'ArrowRight' || k === 'Enter' || k === 'PageDown') { e.preventDefault(); goto(cur + 1, true); }
  else if (k === 'ArrowLeft' || k === 'Backspace' || k === 'PageUp') { e.preventDefault(); goto(cur - 1, false); }
  else if (k === 'f' || k === 'F') { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
  else if ('pPhHeE'.includes(k)) PEN.set(k.toUpperCase());
  else if (k === 'x' || k === 'X') PEN.clear();
  else if (k === 'Escape') PEN.off();
  document.getElementById('hint').style.opacity = 0;
});

/* ---------- boot ---------- */
(async function boot() {
  fit();
  D = await (await fetch('data.json')).json();
  await document.fonts.load('400 italic 60px "Instrument Serif"'); await document.fonts.load('700 40px "Caveat"'); await document.fonts.load('700 40px "Space Grotesk"'); await document.fonts.load('500 40px "Space Grotesk"');
  buildAll(); buildWipe(); startRain(); setupPen();
  window.__deck = { go: n => goto(n, false), steps: FLAT.length, get cur() { return cur; }, scenes: SC.map(s => s.id + ':' + s.steps) };
  document.getElementById('loading').style.display = 'none';
  const h = parseInt(location.hash.slice(1), 10);
  goto(isNaN(h) ? 0 : h - 1, true);
})();
