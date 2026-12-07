/* THE DISCOUNT CASE — ink kit: palette, SVG primitives and the places of the city */
const NS = 'http://www.w3.org/2000/svg';
const C = {
  night: '#141A2E', ink: '#0D0F17', dusk: '#232A44', fog: '#39425E', slate: '#6B7594', wet: '#9FB2CF',
  paper: '#EDE6D6', paper2: '#D8CDB6', lamp: '#E9B44C', lamp2: '#B9842E', red: '#C8372D', brick: '#7A3B2E'
};
let _uid = 0; const uid = p => p + (++_uid);
function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const at = o => Object.entries(o).filter(([, v]) => v != null && v !== false).map(([k, v]) => `${k.replace(/_/g, '-')}="${v}"`).join(' ');
const R = (x, y, w, h, f, o = {}) => `<rect ${at({ x, y, width: w, height: h, fill: f, ...o })}/>`;
const Ci = (cx, cy, r, f, o = {}) => `<circle ${at({ cx, cy, r, fill: f, ...o })}/>`;
const E = (cx, cy, rx, ry, f, o = {}) => `<ellipse ${at({ cx, cy, rx, ry, fill: f, ...o })}/>`;
const Pa = (d, f, o = {}) => `<path ${at({ d, fill: f, ...o })}/>`;
const L = (d, s, w, o = {}) => `<path ${at({ d, fill: 'none', stroke: s, stroke_width: w, stroke_linecap: 'round', stroke_linejoin: 'round', ...o })}/>`;
const G = (inner, o = {}) => `<g ${at(o)}>${inner}</g>`;
const TR = (x, y, s, inner, o = {}) => `<g transform="translate(${x} ${y})${s !== 1 ? ` scale(${s})` : ''}" ${at(o)}>${inner}</g>`;
const ROT = (x, y, deg, inner, o = {}) => `<g transform="translate(${x} ${y}) rotate(${deg})" ${at(o)}>${inner}</g>`;
const FAM = { title: "'Instrument Serif',Georgia,serif", num: "'Space Grotesk',sans-serif", hand: "'Caveat',cursive", body: "'Space Grotesk',sans-serif", inter: "'Inter',sans-serif" };
function Tx(x, y, str, size, fill, font = 'body', o = {}) {
  const w = o.w || (font === 'title' ? 400 : font === 'hand' ? 700 : 700); const oo = { ...o }; delete oo.w;
  return `<text ${at({ x, y, fill, font_family: FAM[font], font_size: size, font_style: font === 'title' ? 'italic' : 'normal', font_weight: w, ...oo })}>${esc(str)}</text>`;
}
const svg = (w, h, inner, o = {}) => `<svg xmlns="${NS}" viewBox="0 0 ${w} ${h}" ${at(o)}>${inner}</svg>`;
const INK = { stroke: C.ink, stroke_width: 5, stroke_linejoin: 'round' };
const shadow = (x, y, w, h, o = {}) => R(x + 14, y + 14, w, h, C.ink, { opacity: .5, rx: o.rx || 0 });

/* ---------- people ---------- */
function detective(o = {}) {
  const f = o.fill || C.ink, rim = o.rim || C.wet;
  let s = '';
  s += Pa('M-30 -120 L-35 -6 L-12 -6 L-8 -120Z', f) + Pa('M8 -120 L12 -6 L35 -6 L30 -120Z', f);
  s += Pa('M-40 -8 h32 v10 h-38z', f) + Pa('M8 -8 h34 l5 10 h-39z', f);
  s += Pa('M-50 -284 Q0 -298 50 -284 L62 -200 L76 -104 Q0 -90 -76 -104 L-62 -200Z', f);
  s += Pa('M-34 -292 L-6 -262 L-24 -304Z', f) + Pa('M34 -292 L6 -262 L24 -304Z', f);
  s += E(0, -308, 21, 25, f);
  s += E(0, -326, 54, 9, f) + Pa('M-31 -328 Q-31 -366 -7 -363 Q0 -356 7 -363 Q31 -366 31 -328Z', f);
  s += L('M-31 -333 L31 -333', C.dusk, 5);
  s += L('M-60 -198 L60 -198', C.dusk, 4) + L('M2 -282 L6 -110', C.dusk, 3);
  s += L('M50 -284 L62 -200 L76 -104', rim, 3, { opacity: .75 }) + L('M31 -330 Q33 -350 24 -362', rim, 3, { opacity: .6 }) + L('M30 -120 L35 -8', rim, 2.5, { opacity: .55 });
  if (o.smoke !== false) {
    s += R(14, -301, 20, 4, C.paper, { rx: 2 }) + Ci(35, -299, 3.5, C.lamp, { class: 'a-ember' });
    for (let i = 0; i < 3; i++) s += G(L(`M36 -305 q-10 -22 4 -40 q14 -18 0 -40`, C.paper, 3, { opacity: .5 }), { class: 'a-smoke', style: `animation-delay:${i * 2}s` });
  }
  return s;
}
function suspect(v, o = {}) { // feet at (0,0), ~ -700 tall
  const f = C.ink, rim = C.wet; let s = '';
  const W = [1, 1.18, .92][v], H = [1, .9, 1.04][v];
  s += `<g transform="scale(${W} ${H})">`;
  s += Pa('M-34 -230 L-40 -8 L-12 -8 L-6 -230Z', f) + Pa('M6 -230 L12 -8 L40 -8 L34 -230Z', f);
  s += Pa('M-44 -10 h34 v12 h-40z', f) + Pa('M8 -10 h36 l5 12 h-41z', f);
  s += Pa('M-70 -540 Q0 -566 70 -540 L84 -400 L80 -220 Q0 -206 -80 -220 L-84 -400Z', f);
  s += Pa('M-70 -536 L-96 -400 L-86 -300 L-66 -300 L-66 -420Z', f) + Pa('M70 -536 L96 -400 L86 -300 L66 -300 L66 -420Z', f);
  s += E(0, -592, 34, 42, f);
  if (v === 0) s += E(0, -620, 76, 12, f) + Pa('M-44 -622 Q-44 -676 -10 -672 Q0 -662 10 -672 Q44 -676 44 -622Z', f) + L('M-44 -630 L44 -630', C.dusk, 6);
  if (v === 1) s += Pa('M-44 -606 Q-40 -650 6 -652 Q50 -650 60 -612 L78 -604 Q40 -598 -44 -606Z', f);
  if (v === 2) s += Pa('M-40 -604 Q-40 -660 0 -662 Q40 -660 40 -604Z', f) + E(0, -604, 50, 8, f);
  s += L('M70 -540 L84 -400 L80 -220', rim, 3.5, { opacity: .7 }) + L('M34 -594 Q38 -566 24 -552', rim, 3, { opacity: .6 });
  s += '</g>';
  return s;
}

/* ---------- city pieces ---------- */
function lampPost(x, g, h = 440) {
  const top = g - h; let s = '';
  s += R(x - 7, top, 14, h, C.ink) + R(x - 20, g - 26, 40, 26, C.ink) + R(x - 12, g - 60, 24, 10, C.ink);
  s += L(`M${x} ${top + 4} Q${x} ${top - 40} ${x + 46} ${top - 40} L${x + 64} ${top - 40}`, C.ink, 12);
  s += Pa(`M${x + 50} ${top - 46} h28 l10 26 h-48z`, C.ink);
  s += G(Ci(x + 64, top - 14, 13, C.lamp) + Ci(x + 64, top - 14, 26, C.lamp, { opacity: .25 }), { class: 'lampGlow' });
  return s;
}
function cone(x, y, w1, w2, h, op = .1) {
  const d = `M${x - w1 / 2} ${y} L${x + w1 / 2} ${y} L${x + w2 / 2} ${y + h} L${x - w2 / 2} ${y + h}Z`;
  return Pa(d, C.lamp, { opacity: op }) + Pa(d, 'url(#htL)', { opacity: op * 1.6 });
}
function windows(x, y, w, h, r, p = .25, cols = 0) {
  let s = ''; const cw = 22, ch = 32, gx = 18, gy = 26;
  for (let yy = y + 24; yy + ch < y + h - 10; yy += ch + gy) for (let xx = x + 18; xx + cw < x + w - 10; xx += cw + gx) {
    const lit = r() < p; s += R(xx, yy, cw, ch, lit ? C.lamp : C.ink, { opacity: lit ? .8 : .55, class: lit && r() < .25 ? 'a-flick2' : null, style: lit ? `animation-delay:${(r() * 4).toFixed(1)}s` : null });
  }
  return s;
}
function restaurant(o = {}) { // local 840 x 620, ground at 620
  let s = '';
  s += R(0, 0, 840, 300, C.brick) + R(0, 0, 840, 300, 'url(#htS)', { opacity: .12 });
  for (let y = 22; y < 300; y += 22) s += L(`M0 ${y} H840`, C.ink, 1.5, { opacity: .22 });
  s += R(-10, -14, 860, 22, C.ink);
  const wl = [true, false, true, true];
  for (let i = 0; i < 4; i++) {
    const x = 50 + i * 200; s += R(x - 8, 60, 136, 176, C.ink) + R(x, 68, 120, 160, wl[i] ? C.lamp : C.night, { opacity: wl[i] ? .85 : 1 });
    s += L(`M${x + 60} 68 V228 M${x} 148 H${x + 120}`, C.ink, 6);
    if (wl[i]) s += R(x, 68, 120, 160, 'url(#ht)', { opacity: .18 });
    s += R(x - 14, 236, 148, 12, C.ink);
  }
  s += G(E(320, 196, 18, 22, C.ink) + Pa('M290 228 Q320 200 350 228Z', C.ink), { class: 'a-bob' });
  s += R(-10, 292, 860, 112, C.ink);
  s += `<g class="signOuter"><g class="a-flick">`;
  s += Tx(420, 382, "Applebee's", 96, C.lamp, 'title', { text_anchor: 'middle' });
  s += Tx(700, 390, 'GRILL + BAR', 18, C.lamp, 'body', { letter_spacing: 4, text_anchor: 'middle', opacity: .9 });
  for (let i = 0; i < 30; i++) s += Ci(14 + i * 28.5, 304, 4.5, C.lamp, { class: i % 7 === 3 ? 'a-flick2' : null });
  for (let i = 0; i < 30; i++) s += Ci(14 + i * 28.5, 392, 4.5, C.lamp);
  s += `</g></g>`;
  let aw = `M-6 404 H846 L860 452 `;
  for (let i = 0; i < 18; i++) { const x = 860 - i * 48; aw += `Q${x - 24} 470 ${x - 48} 452 `; }
  aw += 'Z'; s += Pa(aw, C.brick);
  for (let i = 0; i < 18; i += 2) s += Pa(`M${i * 48 - 6} 404 h48 l2 48 h-48z`, C.ink, { opacity: .55 });
  s += L('M-6 404 H846', C.ink, 4);
  s += `<g class="winGlow">`;
  s += R(36, 462, 590, 150, C.lamp) + R(36, 540, 590, 72, C.lamp2) + R(36, 462, 590, 150, 'url(#ht)', { opacity: .12 });
  s += R(60, 560, 120, 52, C.ink) + R(250, 560, 140, 52, C.ink) + R(460, 560, 130, 52, C.ink);
  s += E(120, 530, 16, 19, C.ink) + Pa('M92 560 Q120 536 148 560Z', C.ink) + E(330, 526, 17, 20, C.ink) + Pa('M300 560 Q330 532 360 560Z', C.ink);
  s += L('M150 462 V488 M330 462 V488 M520 462 V488', C.ink, 3) + Pa('M136 488 h28 l6 12 h-40z', C.ink) + Pa('M316 488 h28 l6 12 h-40z', C.ink) + Pa('M506 488 h28 l6 12 h-40z', C.ink);
  s += `</g>`;
  s += L('M36 462 H626 V612 H36Z', C.ink, 12) + L('M232 462 V612 M430 462 V612', C.ink, 8);
  s += R(660, 448, 140, 172, C.ink) + R(676, 464, 108, 80, C.lamp, { opacity: .8, class: 'winGlow2' }) + R(762, 560, 10, 26, C.lamp2);
  s += R(-14, 612, 868, 12, C.ink);
  return s;
}
function reflections(x, w, y0, n, col, r, op = .45) {
  let s = '';
  for (let i = 0; i < n; i++) {
    const ww = w * (.35 + r() * .65), xx = x + (w - ww) * r();
    s += R(xx, y0 + i * 15, ww, 6 + r() * 4, col, { opacity: (op * (1 - i / n)).toFixed(2), rx: 3, class: r() < .4 ? 'a-glint' : null, style: `animation-delay:${(r() * 3).toFixed(1)}s` });
  }
  return s;
}
function hydrant(x, g) { return R(x - 14, g - 50, 28, 46, C.ink) + Pa(`M${x - 18} ${g - 50} q18 -22 36 0z`, C.ink) + R(x - 24, g - 36, 48, 9, C.ink) + R(x - 20, g - 6, 40, 6, C.ink); }

/* ---------- objects ---------- */
function folder(w, h, o = {}) {
  const tab = o.tab || '', tw = o.tw || 300; let s = '';
  s += R(14, 64, w - 14, h - 64, C.ink, { opacity: .45 });
  s += Pa(`M0 ${h - 14} V18 Q0 2 16 2 H${tw - 24} Q${tw - 4} 2 ${tw + 10} 40 H${w - 14} V${h - 14}Z`, C.paper2, INK);
  if (tab) s += Tx(28, 30, tab, 18, C.ink, 'body', { letter_spacing: 3 });
  s += R(26, 52, w - 54, h - 80, C.paper, INK);
  return s;
}
function stamp(x, y, text, col = C.red, rot = -8, size = 40, o = {}) {
  const w = text.length * size * .68 + 40, h = size * 1.5;
  return ROT(x, y, rot, G(R(-w / 2, -h / 2, w, h, 'none', { stroke: col, stroke_width: 6, rx: 6 }) + R(-w / 2 + 8, -h / 2 + 8, w - 16, h - 16, 'none', { stroke: col, stroke_width: 2.5, rx: 3 }) +
    Tx(0, size * .36, text, size, col, 'body', { text_anchor: 'middle', letter_spacing: size * .08 }), { filter: 'url(#stampf)', opacity: o.op || .92 }), o.cls ? { class: o.cls } : {});
}
function pin(x, y, col = C.red) { return E(x + 6, y + 9, 10, 6, C.ink, { opacity: .45 }) + Ci(x, y, 11, col, { stroke: C.ink, stroke_width: 3 }) + Ci(x - 3.5, y - 3.5, 3.5, C.paper, { opacity: .7 }); }
function redString(x1, y1, x2, y2, sag = 30, o = {}) {
  const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 + sag;
  return L(`M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}`, o.col || C.red, o.w || 4, o);
}
function indexCard(w, h, o = {}) {
  let s = R(10, 10, w, h, C.ink, { opacity: .45 }) + R(0, 0, w, h, C.paper, { stroke: C.ink, stroke_width: 4 });
  if (o.lines !== false) { s += L(`M14 ${o.top || 56} H${w - 14}`, C.red, 2.5, { opacity: .7 }); for (let y = (o.top || 56) + 34; y < h - 10; y += 34) s += L(`M14 ${y} H${w - 14}`, C.wet, 1.5, { opacity: .55 }); }
  return s;
}
function tagShape(w, h, fill = C.paper) { // hole on the left
  return Pa(`M24 0 H${w} V${h} H24 L0 ${h / 2}Z`, fill, INK) + Ci(24, h / 2, 7, C.ink) + Ci(24, h / 2, 3.5, fill);
}
function receiptShape(w, h) {
  let d = `M0 0 H${w} V${h}`; const n = Math.round(w / 22);
  for (let i = 0; i < n; i++) { const x = w - (i + .5) * (w / n), x2 = w - (i + 1) * (w / n); d += ` L${x} ${h - 14} L${x2} ${h}`; }
  d += 'Z';
  return Pa(d, C.paper, INK);
}
function crate(w, h, o = {}) {
  let s = R(10, 10, w, h, C.ink, { opacity: .45 }) + R(0, 0, w, h, C.brick, INK);
  s += L(`M0 ${h / 3} H${w} M0 ${2 * h / 3} H${w}`, C.ink, 3, { opacity: .6 }) + L(`M8 8 L${w - 8} ${h - 8} M${w - 8} 8 L8 ${h - 8}`, C.lamp2, 5, { opacity: .55 });
  s += R(0, 0, w, 9, C.lamp2, { opacity: .7 });
  if (o.label) s += R(w / 2 - 70, h / 2 - 20, 140, 40, C.paper2, { stroke: C.ink, stroke_width: 3 }) + Tx(w / 2, h / 2 + 8, o.label, 22, C.ink, 'body', { text_anchor: 'middle', letter_spacing: 2 });
  return s;
}
function padlock(o = {}) { // centered at 0,0 body 120x110
  const body = o.col || C.lamp; let s = '';
  s += L('M-36 -40 V-78 Q-36 -118 0 -118 Q36 -118 36 -78 V-40', C.slate, 16) + L('M-36 -40 V-78 Q-36 -118 0 -118 Q36 -118 36 -78 V-40', C.ink, 4, { opacity: .5 });
  s += R(-58, -46, 116, 104, body, { rx: 14, ...INK }) + R(-58, -46, 116, 26, C.lamp2, { rx: 14, opacity: .6 });
  s += Ci(0, 4, 13, C.ink) + Pa('M-6 8 L-10 34 H10 L6 8Z', C.ink);
  return s;
}
function envelope(w, h, o = {}) {
  let s = R(12, 12, w, h, C.ink, { opacity: .45 }) + R(0, 0, w, h, o.fill || C.paper2, INK);
  s += L(`M0 0 L${w / 2} ${h * .55} L${w} 0`, C.ink, 4) + L(`M0 ${h} L${w * .38} ${h * .42} M${w} ${h} L${w * .62} ${h * .42}`, C.ink, 3, { opacity: .5 });
  return s;
}
function matchstick(len, o = {}) { // horizontal, head at right end
  return R(0, -7, len, 14, C.paper2, { stroke: C.ink, stroke_width: 3, rx: 3 }) + E(len + 8, 0, 18, 13, o.head || C.red, { stroke: C.ink, stroke_width: 3 });
}
function fingerprint(r, col = C.red, op = .8) {
  let s = '';
  for (let i = 1; i <= 7; i++) {
    const rx = r * i / 7, ry = r * 1.3 * i / 7;
    s += E(0, 0, rx, ry, 'none', { stroke: col, stroke_width: 2.6, stroke_dasharray: `${18 + i * 6} ${5 + (i % 3) * 3}`, opacity: op, transform: `rotate(${i * 9})` });
  }
  return s;
}
function bulb(x, y, len = 160, o = {}) {
  return L(`M${x} ${y} V${y + len}`, C.ink, 4) + R(x - 12, y + len, 24, 26, C.ink) + E(x, y + len + 44, 22, 26, C.paper) + Ci(x, y + len + 44, 60, C.lamp, { opacity: .18 }) + Ci(x, y + len + 44, 110, C.lamp, { opacity: .07 });
}
function clockFace(r, o = {}) {
  let s = Ci(0, 0, r + 10, C.ink) + Ci(0, 0, r, C.paper, INK);
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; s += L(`M${Math.sin(a) * (r - 8)} ${-Math.cos(a) * (r - 8)} L${Math.sin(a) * (r - 20)} ${-Math.cos(a) * (r - 20)}`, C.ink, i % 3 ? 3 : 6); }
  s += G(L(`M0 0 L0 ${-r * .55}`, C.ink, 7), { class: 'a-spin', style: 'animation-duration:40s;transform-box:view-box;transform-origin:0 0' });
  s += G(L(`M0 0 L0 ${-r * .8}`, C.red, 4), { class: 'a-spin', style: 'animation-duration:6s;transform-box:view-box;transform-origin:0 0' });
  s += Ci(0, 0, 7, C.ink);
  return s;
}
function mugIcon(kind, x, y, s = 1, col = C.ink) { // tiny glyphs drawn in ink
  const g = {
    store: R(-26, -6, 52, 34, 'none', { stroke: col, stroke_width: 4 }) + Pa('M-32 -6 L-22 -26 H22 L32 -6Z', col) + R(-8, 10, 16, 18, col),
    region: Ci(-14, -6, 9, 'none', { stroke: col, stroke_width: 4 }) + Ci(16, 4, 9, 'none', { stroke: col, stroke_width: 4 }) + L('M-14 3 L-14 22 M16 13 L16 28 M-30 28 H32', col, 4),
    upper: R(-16, -28, 32, 56, 'none', { stroke: col, stroke_width: 4 }) + L('M-6 -16 h12 M-6 -4 h12 M-6 8 h12', col, 3) + L('M-30 28 H30', col, 4),
    audit: Ci(-6, -6, 16, 'none', { stroke: col, stroke_width: 5 }) + L('M6 6 L24 24', col, 7),
    cash: R(-30, -16, 60, 32, 'none', { stroke: col, stroke_width: 4, rx: 3 }) + Ci(0, 0, 8, 'none', { stroke: col, stroke_width: 3 }),
    card: R(-30, -20, 60, 40, 'none', { stroke: col, stroke_width: 4, rx: 5 }) + R(-30, -10, 60, 8, col),
    pct: Ci(-12, -12, 7, 'none', { stroke: col, stroke_width: 4 }) + Ci(12, 12, 7, 'none', { stroke: col, stroke_width: 4 }) + L('M14 -18 L-14 18', col, 4),
    people: Ci(-12, -12, 9, col) + Pa('M-28 20 Q-12 -4 4 20Z', col) + Ci(14, -8, 8, col) + Pa('M0 22 Q14 2 30 22Z', col),
    cal: R(-26, -20, 52, 46, 'none', { stroke: col, stroke_width: 4 }) + R(-26, -20, 52, 12, col) + L('M-12 -28 v12 M12 -28 v12', col, 4) + L('M-14 4 h8 M2 4 h8 M-14 16 h8', col, 4),
    table: R(-30, -22, 60, 44, 'none', { stroke: col, stroke_width: 4 }) + L('M-30 -8 H30 M-30 6 H30 M-8 -22 V22', col, 3),
    dash: R(-30, -22, 60, 44, 'none', { stroke: col, stroke_width: 4 }) + R(-22, 2, 8, 14, col) + R(-8, -8, 8, 24, col) + R(6, -2, 8, 18, col),
    mail: R(-30, -20, 60, 40, 'none', { stroke: col, stroke_width: 4 }) + L('M-30 -20 L0 4 L30 -20', col, 4),
    file: Pa('M-28 -18 h20 l6 6 h30 v34 h-56z', 'none', { stroke: col, stroke_width: 4, stroke_linejoin: 'round' }),
  }[kind] || '';
  return TR(x, y, s, g);
}

/* ---------- places (1920x1080) ---------- */
function placeStreet(o = {}) {
  const r = rng(o.seed || 7); let s = '';
  s += R(0, 0, 1920, 1080, C.night) + R(0, 0, 1920, 330, C.ink, { opacity: .35 });
  s += G(Ci(1560, 180, 74, C.paper) + Ci(1560, 180, 74, 'url(#htS)', { opacity: .16 }) + Ci(1532, 160, 14, C.paper2) + Ci(1585, 205, 10, C.paper2) + Ci(1560, 180, 140, C.paper, { opacity: .05 }), { class: 'moon' });
  s += G(R(1370, 196, 340, 26, C.fog, { rx: 13 }) + R(1460, 232, 280, 20, C.fog, { rx: 10 }), { class: 'cloudA' });
  s += G(R(300, 120, 420, 22, C.fog, { rx: 11, opacity: .7 }) + R(380, 150, 300, 16, C.fog, { rx: 8, opacity: .6 }), { class: 'cloudB' });
  let x = 0;
  while (x < 1920) {
    const w = 60 + r() * 120, h = x < 1050 ? 70 + r() * 110 : 150 + r() * 250;
    s += R(x, 640 - h, w - 6, h + 10, C.fog);
    if (r() < .3) s += R(x + w * .3, 640 - h - 40, 10, 40, C.fog) + Pa(`M${x + w * .3 - 14} ${640 - h - 40} h38 l-8 -26 h-22z`, C.fog);
    for (let wy = 640 - h + 18; wy < 628; wy += 24) for (let wx = x + 10; wx < x + w - 20; wx += 20) if (r() < .1) s += R(wx, wy, 7, 11, C.lamp, { opacity: .5, class: r() < .25 ? 'a-flick2' : null, style: `animation-delay:${(r() * 4).toFixed(1)}s` });
    x += w;
  }
  s += R(0, 560, 1920, 110, C.fog, { opacity: .3 });
  // mid buildings
  s += R(0, 470, 340, 400, C.dusk) + windows(0, 470, 340, 360, r, .18);
  s += R(330, 540, 290, 330, C.dusk) + R(330, 540, 290, 330, C.ink, { opacity: .25 }) + windows(330, 540, 290, 300, r, .14);
  for (let i = 0; i < 4; i++) { const y = 520 + i * 80; s += L(`M40 ${y} H300 M40 ${y} L300 ${y + 80}`, C.ink, 4, { opacity: .8 }); }
  s += R(470, 470, 90, 70, C.ink) + L('M478 540 L470 560 M552 540 L560 560', C.ink, 5) + Pa('M460 470 L515 430 L570 470Z', C.ink);
  s += R(620, 330, 330, 540, C.dusk) + windows(620, 330, 330, 500, r, .2);
  s += R(950, 300, 140, 570, C.ink);
  s += TR(1080, 200, 1, restaurant(o));
  // sidewalk + street
  s += R(0, 820, 1920, 44, C.dusk) + L('M0 862 H1920', C.wet, 3, { opacity: .45 });
  for (let i = 0; i < 16; i++) s += L(`M${i * 130} 822 L${i * 130 - 20} 862`, C.ink, 2, { opacity: .4 });
  s += R(0, 864, 1920, 216, C.ink);
  s += reflections(1120, 580, 880, 12, C.lamp, r, .5) + reflections(1200, 500, 870, 6, C.lamp, r, .35) + reflections(900, 120, 875, 10, C.lamp, r, .45) + reflections(650, 260, 880, 7, C.lamp, r, .18);
  for (let i = 0; i < 40; i++) { const xx = r() * 1920, yy = 900 + r() * 170; s += L(`M${xx} ${yy} h${30 + r() * 80}`, C.wet, 2, { opacity: .3, class: r() < .5 ? 'a-glint' : null, style: `animation-delay:${(r() * 3).toFixed(1)}s` }); }
  s += E(1380, 990, 260, 30, C.night) + E(1380, 990, 260, 30, 'url(#htW)', { opacity: .3 }) + Tx(1380, 1004, "Applebee's", 50, C.lamp, 'title', { text_anchor: 'middle', transform: 'scale(1 -0.55) translate(0 -2810)', opacity: .5, class: 'a-glint' });
  // lamp, cone, detective
  s += cone(944, 392, 24, 380, 470, .11) + E(944, 852, 200, 22, C.lamp, { opacity: .22 });
  s += lampPost(880, 832, 430) + hydrant(1030, 836);
  if (o.detective !== false) s += TR(930, 850, 1.12, E(0, 0, 70, 9, C.ink, { opacity: .7 }) + detective(), { class: 'det' });
  return s;
}
function placeDesk() {
  const r = rng(11); let s = R(0, 0, 1920, 1080, C.brick);
  [0, 270, 540, 810].forEach(y => s += L(`M0 ${y} H1920`, C.ink, 4, { opacity: .35 }));
  for (let i = 0; i < 70; i++) { const y = r() * 1080, x = r() * 1700, l = 200 + r() * 600; s += L(`M${x} ${y} q${l / 4} ${-4 - r() * 6} ${l / 2} 0 t${l / 2} 0`, C.ink, 2, { opacity: .14 }); }
  s += E(1380, 300, 980, 620, C.lamp, { opacity: .08 }) + E(1380, 300, 640, 420, C.lamp, { opacity: .07 }) + E(1380, 300, 640, 420, 'url(#htL)', { opacity: .08 });
  let st = ''; for (let i = 0; i < 9; i++) st += R(-600, i * 130, 3400, 58, C.lamp, { opacity: .08 });
  s += `<g transform="translate(600 -300) rotate(28)">${st}</g>`;
  s += R(0, 880, 1920, 200, 'url(#ht)', { opacity: .14 }) + R(0, 0, 1920, 80, 'url(#ht)', { opacity: .1 });
  s += Ci(1850, 70, 170, C.ink) + Ci(1850, 70, 150, C.lamp2) + Ci(1850, 70, 120, C.lamp) + Ci(1850, 70, 40, C.paper);
  s += TR(1800, 610, 1, Ci(8, 8, 74, C.ink, { opacity: .45 }) + Ci(0, 0, 72, C.paper, INK) + Ci(0, 0, 56, C.ink) + Ci(-14, -14, 12, C.fog, { opacity: .6 }) + L('M66 -14 q40 0 40 20 q0 20 -40 18', C.paper, 14) + L('M66 -14 q40 0 40 20 q0 20 -40 18', C.ink, 4, { opacity: .4 }));
  for (let i = 0; i < 3; i++) s += G(L('M1800 560 q-14 -30 4 -60 q18 -30 0 -60', C.paper, 4, { opacity: .35 }), { class: 'a-smoke', style: `animation-delay:${i * 2}s` });
  s += TR(1730, 980, 1, Ci(8, 8, 96, C.ink, { opacity: .45 }) + Ci(0, 0, 94, C.slate, INK) + Ci(0, 0, 70, C.fog) + ROT(0, 0, -30, R(-10, -6, 110, 12, C.paper, { rx: 3 }) + R(-10, -6, 30, 12, C.lamp2, { rx: 3 })) + Ci(-8, 0, 6, C.lamp, { class: 'a-ember' }));
  for (let i = 0; i < 3; i++) s += G(L('M1722 980 q-14 -30 4 -60 q18 -30 0 -60', C.paper, 4, { opacity: .4 }), { class: 'a-smoke', style: `animation-delay:${i * 2 + 1}s` });
  s += TR(120, 1010, 1, R(-110, -90, 260, 200, C.ink, { rx: 40 }) + Ci(20, 0, 70, C.dusk) + Ci(20, 0, 26, C.ink));
  s += ROT(150, 700, -32, R(0, -9, 260, 18, C.ink, { rx: 9 }) + R(30, -11, 70, 4, C.lamp));
  return s;
}
function placeLineup() {
  let s = R(0, 0, 1920, 880, C.fog) + R(0, 0, 1920, 880, 'url(#htS)', { opacity: .07 });
  for (let i = 0; i < 9; i++) {
    const y = 860 - i * 82; s += L(`M0 ${y} H1920`, C.paper, i % 2 ? 2 : 4, { opacity: i % 2 ? .25 : .5 });
    if (i % 2 === 0 && i) { const ft = 3 + i / 2; s += Tx(70, y - 10, ft + "'", 30, C.paper, 'num', { opacity: .6 }) + Tx(1850, y - 10, ft + "'", 30, C.paper, 'num', { opacity: .6, text_anchor: 'end' }); }
  }
  s += R(0, 0, 1920, 70, C.ink) + R(180, 46, 1560, 20, C.paper, { opacity: .9 });
  s += Pa('M180 66 H1740 L1920 880 H0Z', C.paper, { opacity: .05 });
  s += R(0, 880, 1920, 200, C.ink) + L('M0 882 H1920', C.wet, 3, { opacity: .35 });
  s += R(0, 880, 1920, 200, 'url(#htW)', { opacity: .06 });
  s += Pa('M300 0 L520 0 L120 1080 L-100 1080Z', C.paper, { opacity: .035 }) + Pa('M1500 0 L1580 0 L1180 1080 L1100 1080Z', C.paper, { opacity: .035 });
  return s;
}
function placeTable() {
  const r = rng(5); let s = R(0, 0, 1920, 1080, C.fog);
  for (let i = 0; i < 90; i++) { const y = r() * 1080; s += L(`M0 ${y} H1920`, C.wet, 1.2, { opacity: .07 }); }
  s += E(960, 520, 900, 560, C.paper, { opacity: .05 }) + E(960, 520, 560, 360, C.paper, { opacity: .04 });
  s += R(0, 0, 1920, 1080, 'url(#ht)', { opacity: .06 });
  [[40, 40], [1880, 40], [40, 1040], [1880, 1040]].forEach(([x, y]) => s += Ci(x, y, 10, C.slate, { stroke: C.ink, stroke_width: 3 }));
  s += ROT(250, 560, -25, Ci(0, 0, 70, 'none', { stroke: C.ink, stroke_width: 16 }) + Ci(0, 0, 60, C.wet, { opacity: .2 }) + R(64, -12, 150, 24, C.ink, { rx: 10 }));
  s += ROT(170, 960, 8, R(0, 0, 560, 40, C.paper2, INK) + Array.from({ length: 28 }, (_, i) => L(`M${20 + i * 19} 0 v${i % 5 ? 12 : 22}`, C.ink, 2)).join(''));
  return s;
}
function placeEvidenceRoom() {
  const r = rng(3); let s = R(0, 0, 1920, 1080, C.dusk);
  for (let k = 0; k < 6; k++) {
    const x = 40 + k * 320; s += R(x, 140, 16, 760, C.ink) + R(x + 270, 140, 16, 760, C.ink);
    for (let y = 220; y < 900; y += 170) {
      s += R(x, y, 286, 12, C.ink);
      let bx = x + 20; while (bx < x + 250) { const bw = 40 + r() * 50, bh = 60 + r() * 80; s += R(bx, y - bh, bw - 6, bh, r() < .5 ? C.fog : C.night, { stroke: C.ink, stroke_width: 2 }); if (r() < .3) s += R(bx + 8, y - bh + 14, bw - 22, 14, C.paper2, { opacity: .5 }); bx += bw; }
    }
  }
  s += R(0, 0, 1920, 1080, C.ink, { opacity: .35 });
  s += R(0, 0, 1920, 90, C.ink) + [400, 960, 1520].map(x => cone(x, 90, 60, 700, 820, .06) + R(x - 50, 80, 100, 16, C.paper, { opacity: .85 })).join('');
  s += R(0, 960, 1920, 120, C.ink) + L('M0 962 H1920', C.wet, 3, { opacity: .3 });
  return s;
}
function placeCork(o = {}) {
  const r = rng(o.seed || 9); let s = R(0, 0, 1920, 1080, 'url(#cork)');
  for (let i = 0; i < 6; i++) { const x = r() * 1800, y = r() * 1000; s += ROT(x, y, (r() - .5) * 20, R(0, 0, 200 + r() * 120, 140 + r() * 80, C.paper2, { opacity: .18 })); }
  s += E(300, 120, 1300, 700, C.lamp, { opacity: o.dark ? .05 : .1 }) + E(300, 120, 800, 420, C.lamp, { opacity: .06 });
  if (o.dark) s += R(0, 0, 1920, 1080, C.night, { opacity: .35 });
  s += R(0, 0, 1920, 1080, 'url(#ht)', { opacity: .08 });
  s += L('M14 14 H1906 V1066 H14Z', C.ink, 28) + L('M30 30 H1890 V1050 H30Z', C.brick, 6, { opacity: .8 });
  return s;
}
function placeLab() {
  let s = R(0, 0, 1920, 1080, C.night) + R(0, 0, 1920, 1080, 'url(#htP)', { opacity: .08 });
  s += TR(1650, 300, 1, fingerprint(170, C.fog, .7)) + TR(250, 820, 1, fingerprint(120, C.fog, .5));
  s += R(0, 0, 1920, 70, C.ink) + cone(960, 70, 80, 1500, 1010, .05) + R(880, 60, 160, 16, C.paper, { opacity: .8 });
  return s;
}
function placeInterrogation() {
  let s = R(0, 0, 1920, 1080, C.fog) + R(0, 0, 360, 1080, C.dusk, { opacity: .7 }) + R(1560, 0, 360, 1080, C.dusk, { opacity: .7 });
  s += R(0, 0, 1920, 1080, 'url(#htS)', { opacity: .07 });
  s += R(1180, 150, 600, 400, C.ink, { stroke: C.dusk, stroke_width: 14 }) + Pa('M1250 150 L1330 150 L1230 550 L1180 550Z', C.wet, { opacity: .08 }) + Pa('M1400 150 L1430 150 L1330 550 L1300 550Z', C.wet, { opacity: .08 });
  s += `<g class="a-sway" style="transform-box:view-box;transform-origin:960px 0px">${bulb(960, 0, 150)}${cone(960, 216, 40, 1300, 800, .07)}</g>`;
  s += R(0, 900, 1920, 180, C.ink) + L('M0 902 H1920', C.lamp2, 4, { opacity: .5 });
  return s;
}
function placeCar() {
  const r = rng(21); let s = R(0, 0, 1920, 1080, C.night) + R(0, 0, 1920, 300, C.ink, { opacity: .3 });
  let x = 0; while (x < 1920) { const w = 80 + r() * 140, h = 120 + r() * 260; s += R(x, 560 - h, w - 6, h, C.fog); x += w; }
  s += TR(820, 150, .9, restaurant());
  s += R(0, 708, 1920, 400, C.ink) + reflections(860, 560, 720, 6, C.lamp, r, .45);
  const cid = uid('ws');
  s += `<clipPath id="${cid}"><path d="M60 40 Q960 -10 1860 40 L1920 700 H0Z"/></clipPath>`;
  let rain = ''; for (let i = 0; i < 70; i++) { const xx = r() * 1960, yy = r() * 700; rain += G(L(`M${xx} ${yy} l-6 ${30 + r() * 30}`, C.wet, 2, { opacity: .45 }), { class: 'a-rainwin', style: `animation-delay:${(-r() * 1.1).toFixed(2)}s;animation-duration:${(.9 + r() * .5).toFixed(2)}s` }); }
  for (let i = 0; i < 40; i++) rain += Ci(r() * 1920, r() * 680, 3 + r() * 4, C.wet, { opacity: .35 });
  s += `<g clip-path="url(#${cid})">${rain}</g>`;
  s += Pa('M0 0 H1920 V60 Q960 0 0 60Z', C.ink) + Pa('M0 0 L80 0 L30 700 L0 700Z', C.ink) + Pa('M1920 0 L1840 0 L1890 700 L1920 700Z', C.ink);
  s += `<g class="wiper" style="transform-box:view-box;transform-origin:700px 690px">${L('M700 690 L180 380', C.ink, 12)}</g>`;
  s += R(880, 40, 200, 70, C.ink, { rx: 16 }) + R(896, 52, 168, 46, C.dusk, { rx: 10 }) + E(946, 75, 16, 6, C.paper, { opacity: .7 }) + E(1014, 75, 16, 6, C.paper, { opacity: .7 }) + Ci(946, 75, 4, C.ink) + Ci(1014, 75, 4, C.ink);
  s += Pa('M0 690 Q960 630 1920 690 V1080 H0Z', C.dusk) + Pa('M0 760 Q960 700 1920 760 V1080 H0Z', C.ink);
  s += L('M0 690 Q960 630 1920 690', C.wet, 3, { opacity: .35 });
  s += TR(250, 1010, 1, Ci(0, 0, 330, 'none', { stroke: C.ink, stroke_width: 46 }) + Ci(0, 0, 330, 'none', { stroke: C.fog, stroke_width: 6, opacity: .6, stroke_dasharray: '160 900' }) + L('M-300 40 L300 40', C.ink, 30));
  s += TR(1700, 690, 1, R(-50, -110, 100, 110, C.paper2, INK) + R(-50, -110, 100, 22, C.brick) + Ci(0, -50, 24, C.ink, { opacity: .2 }));
  return s;
}
function placeHall() {
  const r = rng(13); let s = R(0, 0, 1920, 1080, C.dusk) + R(0, 640, 1920, 280, C.brick) + L('M0 640 H1920', C.ink, 8);
  for (let i = 0; i < 5; i++) { const x = 60 + i * 400; s += R(x, 200, 240, 720, C.ink) + R(x + 24, 230, 192, 280, C.wet, { opacity: .35 }) + R(x + 24, 230, 192, 280, 'url(#htW)', { opacity: .4 }) + Ci(x + 210, 640, 10, C.lamp); }
  s += R(0, 920, 1920, 160, C.ink) + L('M0 922 H1920', C.wet, 3, { opacity: .3 });
  s += R(0, 0, 1920, 80, C.ink) + [300, 1100, 1700].map(x => cone(x, 80, 50, 600, 840, .06) + R(x - 40, 72, 80, 14, C.paper, { opacity: .8 })).join('');
  s += R(0, 0, 1920, 1080, C.ink, { opacity: .25 });
  return s;
}
function placeAlley() {
  let s = R(0, 0, 1920, 1080, C.brick) + R(0, 0, 1920, 1080, 'url(#htS)', { opacity: .1 });
  for (let y = 0, row = 0; y < 900; y += 44, row++) { s += L(`M0 ${y} H1920`, C.ink, 3, { opacity: .35 }); for (let x = (row % 2) * 70; x < 1920; x += 140) s += L(`M${x} ${y} v44`, C.ink, 3, { opacity: .3 }); }
  s += R(0, 0, 1920, 1080, C.ink, { opacity: .35 });
  s += R(560, 150, 800, 760, C.ink) + R(590, 180, 740, 730, C.slate) + R(590, 180, 740, 730, 'url(#htS)', { opacity: .12 });
  for (let i = 0; i < 4; i++) s += L(`M620 ${300 + i * 160} H1300`, C.ink, 3, { opacity: .3 });
  s += R(1240, 520, 40, 90, C.ink, { rx: 10 });
  s += bulb(960, 0, 70) + cone(960, 140, 40, 1000, 770, .1);
  s += R(0, 910, 1920, 170, C.ink) + L('M0 912 H1920', C.wet, 3, { opacity: .4 }) + E(960, 990, 420, 32, C.night) + E(960, 990, 420, 32, 'url(#htW)', { opacity: .3 });
  s += R(80, 700, 220, 210, C.dusk, INK) + R(70, 680, 240, 30, C.fog, INK) + R(1620, 760, 120, 150, C.fog, INK);
  return s;
}
