/* Shared kit of the final-delivery dashboards (General, Risk, Employee expedient).
   Same page grammar as the team's Power BI report: 1280×720 page, white header with the dashboard's pages as tabs,
   dark filter band, one sentence that tells the story of the page, KPI cards on the left (the first one is the hero),
   2–3 charts with a question as title, footer with the source.
   Storytelling rules: one main chart per page, the thing to look at in colour and the rest in grey, labels on the data
   instead of legends, details in tooltips. */
window.K = (() => {
'use strict';
const C = { ink: '#2E2724', muted: '#7A6D64', border: '#E6DDD3', red: '#B23A2E', amber: '#D48A3A', sand: '#CDBBA7', grey: '#C9C0B7', dark: '#3A2F29', slate: '#4F5B66', ochre: '#C2873B', green: '#4F7A4A', cream: '#FAF6F1' };
const PRIO = { 1: ['High', C.red, 'p1'], 2: ['Medium', C.amber, 'p2'], 3: ['Low', C.sand, 'p3'] };
/* the priority rule, the same text everywhere (dashboards, emails, deck, README) */
const PRIO_RULE = { 1: 'P1 · High · review first: top 5% of the week’s risk ranking AND rising or spiking against their own history',
  2: 'P2 · Medium · review next: top 5% but stable, OR rising against their own history',
  3: 'P3 · Low · watch: between the top 5% and top 10%, OR a one-week spike' };
const PRIO_KEY = '<b>P1 High</b> = top 5% + rising or spike · <b>P2 Medium</b> = top 5% stable, or rising · <b>P3 Low</b> = top 5–10%, or a spike · risk starts at 3% before the week’s data';
const TREND = { rising: ['▲ Rising', C.red], spike: ['● Spike', C.amber], falling: ['▼ Falling', C.green], stable: ['— Stable', C.muted], insufficient_history: ['· New', C.grey], not_evaluated: ['· n/a', C.grey] };
const $ = s => document.querySelector(s);
const money = (v, d = 0) => v == null || !isFinite(v) ? '–' : (v < 0 ? '−' : '') + '$' + (Math.abs(v) >= 1e6 ? (Math.abs(v) / 1e6).toFixed(2) + 'M' : Math.abs(v) >= 1e4 ? (Math.abs(v) / 1e3).toFixed(1) + 'K' : Math.abs(v).toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d }));
const int = v => v == null || !isFinite(v) ? '–' : Math.round(v).toLocaleString('en-US');
const pct = (v, d = 1) => v == null || !isFinite(v) ? '–' : (v * 100).toFixed(d) + '%';
const x2 = v => v == null ? '–' : v.toFixed(2);
const dshort = s => new Date(s + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
const wlabel = s => { const a = new Date(s + 'T12:00:00'), b = new Date(a); b.setDate(a.getDate() + 6); return `${dshort(s)}–${b.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`; };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const sum = (a, f) => a.reduce((s, r) => s + (f(r) || 0), 0);
const median = a => { const b = a.filter(v => v != null && isFinite(v)).sort((x, y) => x - y); if (!b.length) return null; const m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
/* change vs last week: arrow + value, coloured good/bad */
function chg(a, b, o = {}) {
  if (a == null || b == null || (!b && !o.count)) return '';
  const r = o.count ? a - b : o.pts ? (a - b) * 100 : (a / b - 1) * 100;
  const good = o.goodUp === false ? r <= 0 : r >= 0, txt = o.count ? `${Math.abs(r).toFixed(0)}` : `${Math.abs(r).toFixed(1)}${o.pts ? ' pts' : '%'}`;
  return `<span class="${r === 0 ? '' : good ? 'up' : 'dn'}">${r > 0 ? '▲' : r < 0 ? '▼' : '='} ${txt}</span> vs last week`;
}

/* ---------------- tooltip ---------------- */
let tip;
document.addEventListener('mousemove', e => { tip = tip || $('#tip'); if (!tip) return; const t = e.target.closest('[data-tip]'); if (!t) { tip.style.display = 'none'; return; }
  tip.innerHTML = t.getAttribute('data-tip'); tip.style.display = 'block'; const w = tip.offsetWidth;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - w - 8) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; });

/* ---------------- page grid ---------------- */
const Y0 = 139, Y1 = 684, KX = 8, KW = 212, CX = 228, CW = 1044, GAP = 8, SY = 177;
const PX = 8, PW = 1264, TOP = 241;   // ECAG grid: KPI strip from Y0 to TOP - GAP, visuals from TOP to Y1, full width
let page;
const el = (html, css) => { const d = document.createElement('div'); d.className = 'abs ' + (css || ''); d.innerHTML = html; page.appendChild(d); return d; };
const at = (d, x, y, w, h) => { Object.assign(d.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' }); return d; };
/* chrome: product name, page tabs, filter band, story sentence, footer */
function chrome(o) {
  page = $('#page'); page.innerHTML = '';
  const tabs = (o.pages || []).map(([k, t]) => `<a data-k="${k}" class="${k === o.page ? 'on' : ''}">${t}</a>`).join('');
  el(`<div class="t">${o.title}</div>${tabs ? `<div class="tabs">${tabs}</div>` : `<div class="d">${o.desc || ''}</div>`}<img class="la" src="../shared/assets/applebees.png" alt="Applebee's"><img class="ls" src="../shared/assets/sun_holdings.png" alt="Sun Holdings">`, 'head');
  page.querySelectorAll('.tabs a').forEach(a => a.onclick = () => o.onPage(a.dataset.k));
  el('', 'rline'); el(o.band || '', 'band');
  if (o.story) el(o.story, 'story');
  el(o.foot || `Source: applebees_semantic (Databricks) · People and restaurants anonymized`, 'foot');
  if (o.note) el(o.note, 'note');
}
/* KPI cards in the left column; the first one is the hero (dark) */
function kpis(items) { const n = items.length, h = (Y1 - Y0 - GAP * (n - 1)) / n;
  items.forEach(([q, v, color, sub], i) => at(el(`<div class="q">${q}</div><div class="v" style="color:${color || C.ink};${String(v).length > 12 ? 'font-size:19px' : String(v).length > 8 ? 'font-size:24px' : 'font-size:32px'}">${v}</div><div class="s">${sub || ''}</div>`, 'fr kpi' + (i === 0 ? ' hero' : '')), KX, Math.round(Y0 + i * (h + GAP)), KW, Math.round(h))); }
/* KPI strip across the top. item: {k, v, s, color, bar: [[label, value, color], ...]} ; the first item is the hero */
function strip(items, widths) { const n = items.length, ws = widths || items.map(() => 1), tw = ws.reduce((a, b) => a + b, 0), free = PW - GAP * (n - 1); let x = PX;
  items.forEach((it, i) => { const w = Math.round(free * ws[i] / tw); let inner = `<div class="k">${it.k}</div>`;
    if (it.bar) { const t = it.bar.reduce((a, b) => a + (b[1] || 0), 0) || 1;
      inner += `<div class="mb">${it.bar.map(([l, v, c]) => `<i style="width:${(100 * v / t).toFixed(2)}%;background:${c}" data-tip="<b>${esc(l)}</b><br>${(100 * v / t).toFixed(1)}%"></i>`).join('')}</div><div class="lg">${it.bar.map(([l, v, c]) => `<em style="background:${c}"></em>${esc(l)} <b>${(100 * v / t).toFixed(1)}%</b>`).join('')}</div>`; }
    else inner += `<div class="v" style="${it.color ? 'color:' + it.color : ''}">${it.v}</div><div class="s">${it.s || ''}</div>`;
    at(el(inner, 'strip' + (i === 0 ? ' hero' : '')), x, Y0, w, TOP - GAP - Y0); x += w + GAP; }); }
const ICON = { trend: '<path d="M3 15l5-5 4 3 6-7" stroke="#fff" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
  bars: '<path d="M4 17V9M10 17V4M16 17v-6" stroke="#fff" stroke-width="3" stroke-linecap="round"/>', hbars: '<path d="M3 5h13M3 10h9M3 15h6" stroke="#fff" stroke-width="3" stroke-linecap="round"/>',
  grid: '<path d="M3 3h6v6H3zM11 3h6v6h-6zM3 11h6v6H3zM11 11h6v6h-6z" fill="#fff"/>', list: '<path d="M3 5h2M8 5h9M3 10h2M8 10h9M3 15h2M8 15h9" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>',
  person: '<circle cx="10" cy="7" r="3.6" fill="#fff"/><path d="M3 18c1-4 4-5.5 7-5.5s6 1.5 7 5.5" fill="#fff"/>', alert: '<path d="M10 3l8 14H2z" fill="#fff"/><path d="M10 8v4" stroke="#3A2F29" stroke-width="2"/>', shop: '<path d="M3 8h14l-1-4H4zM4 9v8h12V9" fill="#fff"/>' };
/* ECAG-style visual frame: icon + title in a grey band */
function box(q, x, y, w, h, icon = 'bars') { const d = at(el(`<div class="q"><span class="ic"><svg width="20" height="20" viewBox="0 0 20 20">${ICON[icon] || ICON.bars}</svg></span>${q}</div><div class="body"></div>`, 'fr2'), x, y, w, h); const b = d.querySelector('.body'); b.W = w - 16; b.H = h - 48; return b; }
const row = fr => split(fr, PX, PW);
function frame(q, x, y, w, h) { const d = at(el(`<div class="q">${q}</div><div class="body"></div>`, 'fr'), x, y, w, h); const b = d.querySelector('.body'); b.W = w - 12; b.H = h - 40; return b; }
/* layout helpers inside the chart area (under the story line) */
const area = () => ({ x: CX, y: SY, w: CW, h: Y1 - SY });
const split = (fr, x = CX, w = CW) => { const free = w - GAP * (fr.length - 1); let p = x; return fr.map(f => { const ww = Math.round(free * f), r = [p, ww]; p += ww + GAP; return r; }); };
const vsplit = (fr, y = SY, h = Y1 - SY) => { const free = h - GAP * (fr.length - 1); let p = y; return fr.map(f => { const hh = Math.round(free * f), r = [p, hh]; p += hh + GAP; return r; }); };
const sel = (id, label, opts, val, w) => `<div class="sl"><label>${label}</label><select id="${id}" style="width:${w}px">${opts.map(([v, t]) => `<option value="${v}" ${String(v) === String(val) ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></div>`;
const seg = (id, label, opts, val) => `<div class="sl"><label>${label}</label><div class="seg" id="${id}">${opts.map(([v, t]) => `<button data-v="${v}" class="${String(v) === String(val) ? 'on' : ''}">${t}</button>`).join('')}</div></div>`;
const bindSel = (id, f, render) => { const s = $('#' + id); if (s) s.onchange = () => { f(s.value); render(); }; };
const bindSeg = (id, f, render) => { const s = $('#' + id); if (s) s.querySelectorAll('button').forEach(b => b.onclick = () => { f(b.dataset.v); render(); }); };

/* ---------------- charts (SVG) ---------------- */
const svgOpen = (w, h) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">`;
const niceMax = v => { if (!(v > 0)) return 1; const p = Math.pow(10, Math.floor(Math.log10(v))), m = v / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
/* columns with focus: every bar grey except the focus ones; labels only on the focus bars */
function cols(b, labels, vals, o = {}) {
  const w = b.W, h = b.H, L = o.L ?? 50, R = 10, T = 22, B = 22, iw = w - L - R, ih = h - T - B, n = labels.length, m = o.max || niceMax(Math.max(...vals.map(v => v || 0)) * 1.08), bw = iw / n, f = o.f || int;
  let s = svgOpen(w, h);
  for (let k = 0; k <= 4; k++) { const y = T + ih - ih * k / 4; s += `<line x1="${L}" x2="${L + iw}" y1="${y}" y2="${y}" stroke="${C.border}"/>` + (o.noAxis ? '' : `<text x="${L - 6}" y="${y + 4}" font-size="10" text-anchor="end" fill="${C.muted}">${f(m * k / 4)}</text>`); }
  vals.forEach((v, i) => { const bh = ih * (v || 0) / m, x = L + i * bw + bw * .14, foc = o.focus ? o.focus(i) : false, col = o.color ? o.color(i, foc) : foc ? C.dark : C.grey;
    s += `<rect x="${x}" y="${T + ih - bh}" width="${bw * .72}" height="${bh}" fill="${col}" ${o.faint && o.faint(i) ? 'opacity=".45"' : ''} data-tip="${esc(o.tips ? o.tips[i] : `<b>${labels[i]}</b><br>${f(v)}`)}"/>`;
    if (foc || (o.labelAll)) s += `<text x="${x + bw * .36}" y="${T + ih - bh - 6}" font-size="12" font-weight="700" text-anchor="middle" fill="${col === C.grey ? C.ink : col}">${f(v)}</text>`;
    if (n <= (o.ticks || 12) || i % Math.ceil(n / (o.ticks || 9)) === 0 || foc) s += `<text x="${L + i * bw + bw / 2}" y="${h - 6}" font-size="10" text-anchor="middle" fill="${foc ? C.ink : C.muted}" font-weight="${foc ? 700 : 400}">${labels[i]}</text>`; });
  b.innerHTML = s + '</svg>'; }
/* horizontal bars, sorted by the caller; label "value · share" at the end of each bar */
function hbars(b, items, o = {}) { // items: [label, value, color?, tip?, sub?]
  const w = b.W, h = b.H, L = o.L || 120, R = o.R || 92, n = items.length, rh = Math.min(o.rh || 30, h / Math.max(n, 1)), m = o.max || Math.max(...items.map(d => d[1] || 0)) || 1; let s = svgOpen(w, h);
  const y0 = o.top ? 0 : (h - n * rh) / 2;
  items.forEach(([lab, v, col, t, sub], i) => { const y = y0 + i * rh, bw = (w - L - R) * Math.max(v || 0, 0) / m;
    s += `<text x="${L - 8}" y="${y + rh / 2 + 4}" font-size="12" text-anchor="end" fill="${C.ink}" font-weight="${col && col !== C.grey ? 600 : 400}">${esc(lab)}</text><rect x="${L}" y="${y + rh * .2}" width="${Math.max(bw, 1.5)}" height="${rh * .6}" rx="1" fill="${col || C.slate}" data-tip="${esc(t || `<b>${lab}</b><br>${o.f(v)}`)}"/><text x="${L + bw + 6}" y="${y + rh / 2 + 4}" font-size="12" font-weight="700" fill="${C.ink}">${o.f(v)}${sub ? `<tspan font-weight="400" fill="${C.muted}"> · ${sub}</tspan>` : ''}</text>`; });
  if (o.ref != null) { const x = L + (w - L - R) * o.ref / m; s += `<line x1="${x}" x2="${x}" y1="${y0 - 4}" y2="${y0 + n * rh + 2}" stroke="${C.ink}" stroke-dasharray="4 3"/><text x="${x + 4}" y="${Math.max(10, y0 - 6)}" font-size="10.5" fill="${C.ink}">${o.refLab}</text>`; }
  b.innerHTML = s + '</svg>'; }
/* lines with the name at the end of each line (no legend); series: [name, color, values[], {dash, w, dots, label}] */
function lines(b, labels, series, o = {}) {
  const w = b.W, h = b.H, L = o.L ?? 46, R = o.R ?? 110, T = 14, B = 22, iw = w - L - R, ih = h - T - B, n = labels.length, all = series.flatMap(s => s[2]).filter(v => v != null),
    m = o.max || niceMax(Math.max(...all, 1e-9) * 1.12), lo = o.min || 0, bw = iw / Math.max(n - 1, 1), Y = v => T + ih - ih * (v - lo) / (m - lo); let s = svgOpen(w, h);
  for (let k = 0; k <= 4; k++) { const v = lo + (m - lo) * k / 4, y = Y(v); s += `<line x1="${L}" x2="${L + iw}" y1="${y}" y2="${y}" stroke="${C.border}"/><text x="${L - 6}" y="${y + 4}" font-size="10" text-anchor="end" fill="${C.muted}">${o.f(v)}</text>`; }
  if (o.mark != null) s += `<rect x="${L + o.mark * bw - bw / 2}" y="${T}" width="${bw}" height="${ih}" fill="${C.sand}" opacity=".25"/>`;
  labels.forEach((lab, i) => { if (n <= (o.ticks || 10) || i % Math.ceil(n / (o.ticks || 8)) === 0) s += `<text x="${L + i * bw}" y="${h - 6}" font-size="10" text-anchor="middle" fill="${C.muted}">${lab}</text>`; });
  const ends = [];
  series.forEach(([nm, col, vals, so = {}]) => { let d = ''; vals.forEach((v, i) => { if (v == null) return; d += (d && vals[i - 1] != null ? 'L' : 'M') + (L + i * bw) + ' ' + Y(v); });
    s += `<path d="${d}" fill="none" stroke="${col}" stroke-width="${so.w || 2.6}" ${so.dash ? 'stroke-dasharray="5 4"' : ''} stroke-linejoin="round"/>`;
    vals.forEach((v, i) => { if (v == null) return; const dc = so.dots ? so.dots[i] : null; if (so.dots || !so.dash) s += `<circle cx="${L + i * bw}" cy="${Y(v)}" r="${so.dots ? 4.6 : 2.6}" fill="${dc || col}" stroke="#fff" stroke-width="1.2" data-tip="<b>${esc(labels[i])}</b><br>${esc(nm)}: ${o.f(v)}"/>`; });
    let li = vals.length - 1; while (li >= 0 && vals[li] == null) li--; if (li >= 0) ends.push([Y(vals[li]), `${nm}${so.label === false ? '' : ' ' + o.f(vals[li])}`, col, L + li * bw]); });
  ends.sort((a, b) => a[0] - b[0]); for (let i = 1; i < ends.length; i++) if (ends[i][0] - ends[i - 1][0] < 14) ends[i][0] = ends[i - 1][0] + 14;
  ends.forEach(([y, t, col, x]) => { s += `<text x="${x + 8}" y="${y + 4}" font-size="11.5" font-weight="700" fill="${col}">${esc(t)}</text>`; });
  b.innerHTML = s + '</svg>'; }
/* heat matrix weekday × hour, one hue */
function heat(b, grid, rowLab, colLab, o = {}) {
  const w = b.W, h = b.H, L = 40, T = 4, B = 18, iw = w - L - 6, ih = h - T - B, nr = grid.length, nc = grid[0].length, cw = iw / nc, rh = ih / nr, m = Math.max(...grid.flat()) || 1; let s = svgOpen(w, h);
  grid.forEach((row, r) => { s += `<text x="${L - 6}" y="${T + r * rh + rh / 2 + 4}" font-size="11" text-anchor="end" fill="${C.ink}">${rowLab[r]}</text>`;
    row.forEach((v, c) => { const a = v / m; s += `<rect x="${L + c * cw + 1}" y="${T + r * rh + 1}" width="${cw - 2}" height="${rh - 2}" fill="${o.color || C.slate}" fill-opacity="${(0.06 + a * .94).toFixed(3)}" data-tip="<b>${rowLab[r]} ${colLab[c]}</b><br>${o.f(v)}"/>`; }); });
  colLab.forEach((t, c) => { if (c % 2 === 0) s += `<text x="${L + c * cw + cw / 2}" y="${h - 4}" font-size="10" text-anchor="middle" fill="${C.muted}">${t}</text>`; });
  b.innerHTML = s + '</svg>'; }
const pill = p => p ? `<span class="pill ${PRIO[p][2]}" data-tip="${PRIO_RULE[p]}">P${p} ${PRIO[p][0]}</span>` : '<span class="pill p0">—</span>';
const trendTxt = t => { const [s, c] = TREND[t] || ['· n/a', C.grey]; return `<span class="trend" style="color:${c}">${s}</span>`; };

/* ---------------- scaling + screenshot mode ---------------- */
function fit() { const w = $('#wrap'); if (/[?&]shot/.test(location.search)) { Object.assign(w.style, { left: '0', top: '0', transform: 'none', boxShadow: 'none' }); return; }
  const k = Math.min(innerWidth / 1280, innerHeight / 720); w.style.left = '50%'; w.style.top = '50%'; w.style.transformOrigin = '50% 50%'; w.style.transform = `translate(-50%,-50%) scale(${k})`; }
addEventListener('resize', fit); addEventListener('DOMContentLoaded', fit);
/* hash state: #page=sales&week=16&store=41 */
const readHash = () => Object.fromEntries(location.hash.slice(1).split('&').filter(Boolean).map(kv => kv.split('=').map(decodeURIComponent)));
const writeHash = st => { const h = Object.entries(st).filter(([, v]) => v != null && v !== '').map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&'); history.replaceState(null, '', '#' + h); };

return { PX, PW, TOP, strip, box, row, C, PRIO, PRIO_RULE, PRIO_KEY, TREND, $, money, int, pct, x2, dshort, wlabel, esc, sum, median, chg, Y0, Y1, KX, KW, CX, CW, GAP, SY, el, at, chrome, kpis, frame, area, split, vsplit, sel, seg, bindSel, bindSeg,
  niceMax, cols, hbars, lines, heat, pill, trendTxt, fit, readHash, writeHash };
})();
