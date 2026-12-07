/* Applebee's Discount Dashboard · final delivery demo.
   Same layout as the Power BI report (1280×720 pages): white header + menu + logos, dark filter band,
   KPI cards in a narrow left column, 2–3 charts per row in white frames, footer with the source.
   Every chart and KPI title is a question. Data: data.js (built by build_data.py, anonymized). */
(() => {
'use strict';
const D = window.DATA;
const C = { ink: '#2E2724', muted: '#7A6D64', border: '#E6DDD3', red: '#B23A2E', amber: '#D48A3A', sand: '#CDBBA7', grey: '#B5AAA0', check: '#4F5B66', item: '#C2873B', green: '#6B8F5E', cream: '#FAF6F1' };
const CAT = ['#4F5B66', '#C2873B', '#8C9A7E', '#9C6B4E', '#D9BFA0', '#6E7F8D', '#B5AAA0'];
const PRIO = { 1: ['High', C.red, 'p1'], 2: ['Medium', C.amber, 'p2'], 3: ['Watch', C.sand, 'p3'] };
const TREND = { rising: ['▲ Rising', C.red], spike: ['● Spike', C.amber], falling: ['▼ Falling', C.green], stable: ['— Stable', C.muted], insufficient_history: ['· New', C.grey], not_evaluated: ['· n/a', C.grey] };
const $ = s => document.querySelector(s);
const page = $('#page');

/* ---------------- formatting ---------------- */
const money = (v, d = 0) => v == null ? '–' : '$' + (Math.abs(v) >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : Math.abs(v) >= 1e4 ? (v / 1e3).toFixed(1) + 'K' : v.toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d }));
const int = v => v == null ? '–' : Math.round(v).toLocaleString('en-US');
const pct = (v, d = 1) => v == null || !isFinite(v) ? '–' : (v * 100).toFixed(d) + '%';
const x2 = v => v == null ? '–' : v.toFixed(2);
const dshort = s => new Date(s + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
const wlabel = s => { const a = new Date(s + 'T12:00:00'), b = new Date(a); b.setDate(a.getDate() + 6); return `${dshort(s)}–${b.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`; };
const delta = (a, b, kind = 'pct') => { if (a == null || b == null || !b) return ''; const r = kind === 'pp' ? (a - b) * 100 : (a / b - 1) * 100; const s = r >= 0 ? '+' : ''; return `${s}${r.toFixed(1)}${kind === 'pp' ? ' pts' : '%'}`; };
const cls = (a, b, goodUp = true) => a == null || b == null ? '' : ((a >= b) === goodUp ? 'up' : 'dn');
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const sum = (a, f) => a.reduce((s, r) => s + (f(r) || 0), 0);

/* ---------------- data access ---------------- */
const W = D.meta.weeks, EW = D.meta.emp_weeks, STORES = D.stores;
const store = id => STORES[id] || `Restaurant ${id}`;
const PERIOD0 = D.meta.period[0], PERIOD1 = D.meta.period[1];
const partial = i => W[i] < PERIOD0 || (() => { const e = new Date(W[i] + 'T12:00:00'); e.setDate(e.getDate() + 6); return e.toISOString().slice(0, 10) > PERIOD1; })();
const COMPLETE = W.map((_, i) => i).filter(i => !partial(i));
const LAST_FULL = COMPLETE[COMPLETE.length - 1];
// employee rows: [E, loc, w, checks, sales, dr, df, cash, tip, comp, voids100, sds, pct, prob, prio, trend, reasons]
const EMP = D.emp.map(r => ({ id: r[0], loc: r[1], w: r[2], checks: r[3], sales: r[4], dr: r[5], ds: r[6], cash: r[7], tip: r[8], comp: r[9], voids: r[10], sds: r[11], pct: r[12], prob: r[13], prio: r[14], trend: r[15], reasons: r[16] }));
const MGR = D.mgr.map(r => ({ id: r[0], loc: r[1], w: r[2], uses: r[3], amt: r[4], emps: r[5], appr: r[6], self: r[7], conc: r[8], voids: r[9], vsp: r[10], hA: r[11], hS: r[12], hC: r[13], hV: r[14], pct: r[15], prob: r[16] }));
const byEmp = {}; EMP.forEach(r => (byEmp[r.id] = byEmp[r.id] || []).push(r)); Object.values(byEmp).forEach(a => a.sort((x, y) => x.w - y.w));
const SIG = {}; D.sig.forEach(([e, w, k, o, x, t]) => { (SIG[e + '|' + w] = SIG[e + '|' + w] || []).push({ ind: D.ind[k], obs: o, exp: x, times: t }); });
const SCORED = [...new Set(EMP.filter(r => r.prob != null).map(r => r.w))].sort((a, b) => a - b);
const LAST_SCORED = SCORED[SCORED.length - 1];
const EMP_IDS = Object.keys(byEmp).sort();

/* ---------------- state ---------------- */
const S = { page: 'cover', gWeek: LAST_FULL, store: 'all', rWeek: LAST_SCORED, prio: 'all', emp: null, role: 'auditor', mail: 'store', mailStore: null };
const firstP1 = EMP.filter(r => r.w === LAST_SCORED && r.prio === 1).sort((a, b) => b.prob - a.prob)[0];
S.emp = firstP1 ? firstP1.id : EMP_IDS[0];

/* ---------------- tooltip ---------------- */
const tip = $('#tip');
document.addEventListener('mousemove', e => { const t = e.target.closest('[data-tip]'); if (!t) { tip.style.display = 'none'; return; }
  tip.innerHTML = t.getAttribute('data-tip'); tip.style.display = 'block'; const w = tip.offsetWidth;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - w - 8) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; });

/* ---------------- layout primitives (Power BI page grid) ---------------- */
const Y0 = 139, Y1 = 684, KX = 8, KW = 212, CX = 228, CW = 1044, GAP = 8;
const el = (html, css) => { const d = document.createElement('div'); d.className = 'abs ' + (css || ''); d.innerHTML = html; page.appendChild(d); return d; };
const at = (d, x, y, w, h) => { Object.assign(d.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' }); return d; };
function chrome(title, desc, bandHtml, foot, note) {
  page.innerHTML = '';
  el(`<div class="t">${title}</div><div class="d">${desc}</div><div class="menu" id="menu" title="Cover"><img src="assets/menu_ink.png" alt="menu"></div><img class="la" src="assets/applebees.png" alt="Applebee's"><img class="ls" src="assets/sun_holdings.png" alt="Sun Holdings">`, 'head');
  el('', 'rline'); el(bandHtml, 'band');
  el(foot || `Source: applebees_semantic (Databricks) · Study period ${dshort(PERIOD0)} – ${dshort(PERIOD1)}, 2026 · People and restaurants anonymized`, 'foot');
  if (note) el(note, 'note');
  $('#menu').onclick = () => go('cover');
}
function kpis(items) { const n = items.length, h = (Y1 - Y0 - GAP * (n - 1)) / n;
  items.forEach(([q, v, color, sub], i) => at(el(`<div class="q">${q}</div><div class="v" style="color:${color || C.ink};${String(v).length > 12 ? 'font-size:19px' : String(v).length > 8 ? 'font-size:23px' : ''}">${v}</div><div class="s">${sub || ''}</div>`, 'fr kpi'), KX, Math.round(Y0 + i * (h + GAP)), KW, Math.round(h))); }
function frame(q, x, y, w, h) { const d = at(el(`<div class="q">${q}</div><div class="body"></div>`, 'fr'), x, y, w, h); const b = d.querySelector('.body'); b.W = w - 12; b.H = h - 40; return b; }
const rows2 = () => { const h = (Y1 - Y0 - GAP) / 2; return [[Y0, h], [Y0 + h + GAP, h]]; };
const cols = fr => { const free = CW - GAP * (fr.length - 1); let x = CX; return fr.map(f => { const w = Math.round(free * f), r = [x, w]; x += w + GAP; return r; }); };
const sel = (id, label, opts, val, w) => `<div class="sl"><label>${label}</label><select id="${id}" style="width:${w}px">${opts.map(([v, t]) => `<option value="${v}" ${String(v) === String(val) ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></div>`;
const seg = (id, label, opts, val) => `<div class="sl"><label>${label}</label><div class="seg" id="${id}">${opts.map(([v, t]) => `<button data-v="${v}" class="${String(v) === String(val) ? 'on' : ''}">${t}</button>`).join('')}</div></div>`;
const bindSel = (id, f) => { const s = $('#' + id); if (s) s.onchange = () => { f(s.value); render(); }; };
const bindSeg = (id, f) => { const s = $('#' + id); if (s) s.querySelectorAll('button').forEach(b => b.onclick = () => { f(b.dataset.v); render(); }); };
const storeOpts = () => [['all', 'All restaurants'], ...Object.entries(STORES).map(([k, v]) => [k, v])];

/* ---------------- charts (SVG) ---------------- */
const svgOpen = (w, h) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">`;
const niceMax = v => { if (!(v > 0)) return 1; const p = Math.pow(10, Math.floor(Math.log10(v))), m = v / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
function colLine(b, labels, bars, line, o = {}) { // columns (left axis) + optional line (right axis)
  const w = b.W, h = b.H, L = 54, R = line ? 46 : 12, T = 14, B = 36, iw = w - L - R, ih = h - T - B, n = labels.length;
  const bm = niceMax(Math.max(...bars.map(v => v || 0))), lm = line ? niceMax(Math.max(...line.filter(v => v != null)) * 1.15) : 1, bw = iw / n;
  let s = svgOpen(w, h);
  for (let k = 0; k <= 4; k++) { const y = T + ih - ih * k / 4; s += `<line x1="${L}" x2="${L + iw}" y1="${y}" y2="${y}" stroke="${C.border}"/><text x="${L - 6}" y="${y + 4}" font-size="10" text-anchor="end" fill="${C.muted}">${o.fb ? o.fb(bm * k / 4) : int(bm * k / 4)}</text>`;
    if (line) s += `<text x="${L + iw + 6}" y="${y + 4}" font-size="10" fill="${C.red}">${o.fl(lm * k / 4)}</text>`; }
  bars.forEach((v, i) => { const bh = ih * (v || 0) / bm, x = L + i * bw + bw * .16, hi = o.hi === i;
    s += `<rect x="${x}" y="${T + ih - bh}" width="${bw * .68}" height="${bh}" fill="${o.colors ? o.colors[i] : hi ? C.check : (o.fade ? '#A7AFB6' : C.check)}" data-tip="<b>${esc(o.tips ? o.tips[i] : labels[i])}</b><br>${o.nb || ''}: ${o.fb ? o.fb(v) : int(v)}${line ? `<br>${o.nl}: ${o.fl(line[i])}` : ''}"/>`;
    if (i % Math.ceil(n / 9) === 0 || n < 10) s += `<text x="${L + i * bw + bw / 2}" y="${h - 20}" font-size="10" text-anchor="middle" fill="${C.ink}">${labels[i]}</text>`; });
  if (line) { const pts = line.map((v, i) => v == null ? null : [L + i * bw + bw / 2, T + ih - ih * v / lm]); let d = ''; pts.forEach((p, i) => { if (p) d += (d && pts[i - 1] ? 'L' : 'M') + p[0] + ' ' + p[1]; });
    s += `<path d="${d}" fill="none" stroke="${C.red}" stroke-width="2.5"/>` + pts.map((p, i) => p ? `<circle cx="${p[0]}" cy="${p[1]}" r="3.2" fill="#fff" stroke="${C.red}" stroke-width="2" data-tip="<b>${esc(o.tips ? o.tips[i] : labels[i])}</b><br>${o.nl}: ${o.fl(line[i])}"/>` : '').join(''); }
  s += `<g font-size="10.5" fill="${C.ink}"><rect x="${L}" y="${h - 11}" width="10" height="10" fill="${C.check}"/><text x="${L + 14}" y="${h - 2}">${o.nb}</text>${line ? `<line x1="${L + 120}" x2="${L + 136}" y1="${h - 6}" y2="${h - 6}" stroke="${C.red}" stroke-width="2.5"/><text x="${L + 140}" y="${h - 2}">${o.nl}</text>` : ''}</g>`;
  b.innerHTML = s + '</svg>'; }
function donut(b, items, fmt) { const w = b.W, h = b.H, r = Math.min(h / 2 - 8, w * .22), cx = r + 16, cy = h / 2, tot = sum(items, d => d[1]); let a = -Math.PI / 2, s = svgOpen(w, h);
  items.forEach(([lab, v, col]) => { const f = v / tot, a2 = a + f * Math.PI * 2, lg = f > .5 ? 1 : 0, p = (an, rr) => [cx + rr * Math.cos(an), cy + rr * Math.sin(an)];
    const [x1, y1] = p(a, r), [x2, y2] = p(a2, r), [x3, y3] = p(a2, r * .6), [x4, y4] = p(a, r * .6);
    if (f > 0) s += `<path d="M${x1} ${y1}A${r} ${r} 0 ${lg} 1 ${x2} ${y2}L${x3} ${y3}A${r * .6} ${r * .6} 0 ${lg} 0 ${x4} ${y4}Z" fill="${col}" stroke="#fff" stroke-width="1.5" data-tip="<b>${esc(lab)}</b><br>${fmt(v)} · ${pct(f)}"/>`; a = a2; });
  s += `<text x="${cx}" y="${cy - 2}" text-anchor="middle" font-size="16" font-weight="700" fill="${C.ink}">${fmt(tot)}</text><text x="${cx}" y="${cy + 15}" text-anchor="middle" font-size="10" fill="${C.muted}">total</text>`;
  items.forEach(([lab, v, col], i) => { const y = cy - items.length * 11 + i * 22 + 8; s += `<rect x="${cx + r + 22}" y="${y - 9}" width="11" height="11" fill="${col}"/><text x="${cx + r + 38}" y="${y + 1}" font-size="11.5" fill="${C.ink}">${esc(lab)}</text><text x="${w - 6}" y="${y + 1}" font-size="11.5" text-anchor="end" font-weight="600" fill="${C.ink}">${pct(v / tot)}</text>`; });
  b.innerHTML = s + '</svg>'; }
function hbars(b, items, o = {}) { // items: [label, value, color?, tip?]
  const w = b.W, h = b.H, L = o.L || 110, R = 58, n = items.length, rh = Math.min(26, h / n), m = o.max || Math.max(...items.map(d => d[1] || 0)) || 1; let s = svgOpen(w, h);
  items.forEach(([lab, v, col, t], i) => { const y = i * rh + (h - n * rh) / 2, bw = (w - L - R) * (v || 0) / m;
    s += `<text x="${L - 6}" y="${y + rh / 2 + 4}" font-size="11" text-anchor="end" fill="${C.ink}">${esc(lab)}</text><rect x="${L}" y="${y + rh * .18}" width="${Math.max(bw, 1)}" height="${rh * .64}" fill="${col || C.check}" data-tip="${t || `<b>${esc(lab)}</b><br>${o.f(v)}`}"/><text x="${L + bw + 5}" y="${y + rh / 2 + 4}" font-size="10.5" fill="${C.ink}">${o.f(v)}</text>`; });
  if (o.ref != null) { const x = L + (w - L - R) * o.ref / m; s += `<line x1="${x}" x2="${x}" y1="0" y2="${h}" stroke="${C.ink}" stroke-dasharray="4 3"/><text x="${x + 3}" y="${h - 3}" font-size="10" fill="${C.ink}">${o.refLab}</text>`; }
  b.innerHTML = s + '</svg>'; }
function stacked(b, labels, series, o = {}) { // series: [name, color, values[]]
  const w = b.W, h = b.H, L = 40, R = 8, T = 10, B = 36, iw = w - L - R, ih = h - T - B, n = labels.length, tot = labels.map((_, i) => sum(series, s => s[2][i])), m = niceMax(Math.max(...tot)), bw = iw / n; let s = svgOpen(w, h);
  for (let k = 0; k <= 4; k++) { const y = T + ih - ih * k / 4; s += `<line x1="${L}" x2="${L + iw}" y1="${y}" y2="${y}" stroke="${C.border}"/><text x="${L - 5}" y="${y + 4}" font-size="10" text-anchor="end" fill="${C.muted}">${int(m * k / 4)}</text>`; }
  labels.forEach((lab, i) => { let y = T + ih; series.forEach(([nm, col, vals]) => { const v = vals[i] || 0, hh = ih * v / m; y -= hh;
      s += `<rect x="${L + i * bw + bw * .15}" y="${y}" width="${bw * .7}" height="${hh}" fill="${col}" opacity="${o.hi == null || o.hi === i ? 1 : .45}" data-tip="<b>${esc(lab)}</b><br>${nm}: ${int(v)}"/>`; });
    s += `<text x="${L + i * bw + bw / 2}" y="${T + ih - ih * tot[i] / m - 4}" font-size="9.5" text-anchor="middle" fill="${C.ink}">${int(tot[i])}</text><text x="${L + i * bw + bw / 2}" y="${h - 20}" font-size="10" text-anchor="middle" fill="${C.ink}">${lab}</text>`; });
  let lx = L; series.forEach(([nm, col]) => { s += `<rect x="${lx}" y="${h - 11}" width="10" height="10" fill="${col}"/><text x="${lx + 14}" y="${h - 2}" font-size="10.5" fill="${C.ink}">${nm}</text>`; lx += 30 + nm.length * 6; });
  b.innerHTML = s + '</svg>'; }
function scatter(b, pts, o) { // pts: [x, y, color, tip, r]
  const w = b.W, h = b.H, L = 46, R = 10, T = 10, B = 34, iw = w - L - R, ih = h - T - B, mx = niceMax(Math.max(...pts.map(p => p[0]))), my = niceMax(Math.max(...pts.map(p => p[1]))); let s = svgOpen(w, h);
  for (let k = 0; k <= 4; k++) { const y = T + ih - ih * k / 4, x = L + iw * k / 4; s += `<line x1="${L}" x2="${L + iw}" y1="${y}" y2="${y}" stroke="${C.border}"/><text x="${L - 5}" y="${y + 4}" font-size="10" text-anchor="end" fill="${C.muted}">${o.fy(my * k / 4)}</text><text x="${x}" y="${T + ih + 14}" font-size="10" text-anchor="middle" fill="${C.muted}">${o.fx(mx * k / 4)}</text>`; }
  const m = Math.min(mx, my); s += `<line x1="${L}" y1="${T + ih}" x2="${L + iw * m / mx}" y2="${T + ih - ih * m / my}" stroke="${C.ink}" stroke-dasharray="4 3" opacity=".5"/>`;
  pts.forEach(([x, y, col, t, r]) => { s += `<circle cx="${L + iw * x / mx}" cy="${T + ih - ih * y / my}" r="${r || 3.5}" fill="${col}" fill-opacity=".8" stroke="#fff" stroke-width=".8" data-tip="${t}"/>`; });
  s += `<text x="${L + iw / 2}" y="${h - 3}" font-size="10.5" text-anchor="middle" fill="${C.ink}">${o.xl}</text><text transform="translate(11 ${T + ih / 2}) rotate(-90)" font-size="10.5" text-anchor="middle" fill="${C.ink}">${o.yl}</text>`;
  b.innerHTML = s + '</svg>'; }
function lines(b, labels, series, o = {}) { // series: [name, color, values[], dash?, dots?]
  const w = b.W, h = b.H, L = 44, R = 24, T = 12, B = 36, iw = w - L - R, ih = h - T - B, n = labels.length, all = series.flatMap(s => s[2]).filter(v => v != null), m = o.max || niceMax(Math.max(...all, 0.0001) * 1.1), bw = iw / Math.max(n - 1, 1); let s = svgOpen(w, h);
  for (let k = 0; k <= 4; k++) { const y = T + ih - ih * k / 4; s += `<line x1="${L}" x2="${L + iw}" y1="${y}" y2="${y}" stroke="${C.border}"/><text x="${L - 5}" y="${y + 4}" font-size="10" text-anchor="end" fill="${C.muted}">${o.f(m * k / 4)}</text>`; }
  if (o.band) s += `<rect x="${L}" y="${T + ih - ih * o.band[1] / m}" width="${iw}" height="${ih * (o.band[1] - o.band[0]) / m}" fill="${C.red}" opacity=".06"/>`;
  labels.forEach((lab, i) => { if (i % Math.ceil(n / 9) === 0) s += `<text x="${L + i * bw}" y="${h - 20}" font-size="10" text-anchor="middle" fill="${C.ink}">${lab}</text>`; });
  series.forEach(([nm, col, vals, dash, dots]) => { let d = ''; vals.forEach((v, i) => { if (v == null) return; d += (d && vals[i - 1] != null ? 'L' : 'M') + (L + i * bw) + ' ' + (T + ih - ih * v / m); });
    s += `<path d="${d}" fill="none" stroke="${col}" stroke-width="${dash ? 2 : 2.6}" ${dash ? 'stroke-dasharray="5 4"' : ''}/>`;
    vals.forEach((v, i) => { if (v == null) return; const c = dots ? dots[i] : col; s += `<circle cx="${L + i * bw}" cy="${T + ih - ih * v / m}" r="${dots ? 4.5 : 3}" fill="${dots ? c : '#fff'}" stroke="${dots ? '#fff' : col}" stroke-width="${dots ? 1.2 : 2}" data-tip="<b>${esc(labels[i])}</b><br>${nm}: ${o.f(v)}"/>`; }); });
  let lx = L; series.forEach(([nm, col, , dash]) => { s += `<line x1="${lx}" x2="${lx + 16}" y1="${h - 6}" y2="${h - 6}" stroke="${col}" stroke-width="2.5" ${dash ? 'stroke-dasharray="5 4"' : ''}/><text x="${lx + 20}" y="${h - 2}" font-size="10.5" fill="${C.ink}">${nm}</text>`; lx += 40 + nm.length * 6; });
  if (o.legend2) s += `<g font-size="10.5" fill="${C.ink}">${o.legend2.map(([nm, c], i) => `<circle cx="${lx + 6 + i * 74}" cy="${h - 6}" r="4.5" fill="${c}"/><text x="${lx + 14 + i * 74}" y="${h - 2}">${nm}</text>`).join('')}</g>`;
  b.innerHTML = s + '</svg>'; }
const pill = p => p ? `<span class="pill ${PRIO[p][2]}">P${p}</span>` : '<span class="pill p0">—</span>';
const trendTxt = t => { const [s, c] = TREND[t] || ['· n/a', C.grey]; return `<span class="trend" style="color:${c}">${s}</span>`; };

/* =====================================================================
   COVER
   ===================================================================== */
function cover() { page.innerHTML = '';
  el('', 'cov-panel'); el('', 'cov-acc');
  el("APPLEBEE'S · SUN HOLDINGS", 'cov-k'); el('DISCOUNT RISK<br>DASHBOARD', 'cov-t');
  el(`${Object.keys(STORES).length} restaurants · ${dshort(PERIOD0)} – ${dshort(PERIOD1)}, 2026`, 'cov-s'); el('', 'cov-r');
  const nav = el(`<a data-p="general">General<small>How much did we sell, and how much went to discounts?</small></a>
    <a data-p="risk">Risk<small>Who should we review this week, and why?</small></a>
    <a data-p="expedient">Employee expedient<small>Everything about one employee on one page</small></a>
    <div class="sep">OTHER DELIVERABLES</div>
    <a data-p="tables">Final tables &amp; stakeholder views<small>What each stakeholder can see</small></a>
    <a data-p="emails">Thursday emails<small>Store manager · Regional manager · Upper management</small></a>`, 'nav');
  nav.querySelectorAll('a').forEach(a => a.onclick = () => go(a.dataset.p));
  el(`<img src="assets/applebees.png" style="width:440px">`, '').style.cssText += 'left:720px;top:120px';
  el(`<img src="assets/sun_holdings.png" style="width:360px">`, '').style.cssText += 'left:760px;top:380px';
  el(`<div style="width:600px;text-align:center;font:400 13px var(--font);color:${C.muted}">Sun Holdings × Databricks × Tec de Monterrey data challenge · Team Stack Overflow</div>`, '').style.cssText += 'left:640px;top:560px';
  el(`<img src="assets/databricks.png" style="height:60px;margin-right:28px"><img src="assets/tec.png" style="height:60px">`, '').style.cssText += 'left:870px;top:600px';
}

/* =====================================================================
   GENERAL · overall diagnosis
   ===================================================================== */
function general() {
  const wk = S.gWeek === 'all' ? null : +S.gWeek, inStore = r => S.store === 'all' || String(r[0]) === S.store;
  const SW = D.sw.filter(inStore), inW = r => wk == null ? COMPLETE.includes(r[1]) || partial(r[1]) : r[1] === wk;
  const agg = rows => ({ sales: sum(rows, r => r[2]), checks: sum(rows, r => r[3]), disc: sum(rows, r => r[4]), dchecks: sum(rows, r => r[5]), tips: sum(rows, r => r[7]), billed: sum(rows, r => r[8]) });
  const cur = agg(SW.filter(inW)), prev = wk != null && wk > 0 ? agg(SW.filter(r => r[1] === wk - 1)) : null;
  chrome('General', 'How much we sold, how much went to discounts and gratuity, by week, channel, daypart, code and restaurant.',
    sel('gWeek', 'Week (Thu–Wed)', [['all', 'Whole period'], ...W.map((w, i) => [i, wlabel(w) + (partial(i) ? ' (partial)' : '')]).reverse()], S.gWeek, 230) +
    sel('gStore', 'Restaurant', storeOpts(), S.store, 220),
    null, wk != null ? `Compared with the previous week (${wlabel(W[wk - 1] || W[0])}).` : 'Whole period: no comparison.');
  bindSel('gWeek', v => S.gWeek = v); bindSel('gStore', v => S.store = v);
  const dr = cur.disc / cur.sales, pdr = prev && prev.disc / prev.sales, gr = cur.tips / cur.billed, pgr = prev && prev.tips / prev.billed;
  kpis([['How much did we sell before discounts?', money(cur.sales), C.ink, prev ? `<span class="${cls(cur.sales, prev.sales)}">${delta(cur.sales, prev.sales)}</span> vs last week` : `${W.length} weeks`],
    ['How many checks did we serve?', int(cur.checks), C.ink, prev ? `<span class="${cls(cur.checks, prev.checks)}">${delta(cur.checks, prev.checks)}</span> vs last week` : `avg check ${money(cur.sales / cur.checks, 2)}`],
    ['How much did we give away in discounts?', money(cur.disc), C.ink, prev ? `<span class="${cls(cur.disc, prev.disc, false)}">${delta(cur.disc, prev.disc)}</span> vs last week` : `${int(cur.dchecks)} discounted checks`],
    ['What share of sales went to discounts?', pct(dr, 2), C.red, prev ? `<span class="${cls(dr, pdr, false)}">${delta(dr, pdr, 'pp')}</span> vs last week` : `${pct(cur.dchecks / cur.checks)} of checks discounted`],
    ['What do card guests tip?', pct(gr, 1), C.ink, prev ? `<span class="${cls(gr, pgr)}">${delta(gr, pgr, 'pp')}</span> vs last week` : 'of the card bill']]);
  const [[r1y, r1h], [r2y, r2h]] = rows2();
  // weekly trend
  let [[ax, aw], [bx, bw]] = cols([.62, .38]);
  const byW = W.map((_, i) => agg(SW.filter(r => r[1] === i)));
  colLine(frame('How much did we sell each week, and what share went to discounts?', ax, r1y, aw, r1h), W.map(dshort), byW.map(a => a.sales), byW.map(a => a.sales ? a.disc / a.sales : null),
    { nb: 'Gross sales', nl: 'Discount rate', fb: v => money(v), fl: v => pct(v, 1), hi: wk, fade: wk != null, tips: W.map((w, i) => wlabel(w) + (partial(i) ? ' (partial week)' : '')) });
  const CH = D.chn.filter(r => inStore(r) && inW(r)), chItems = D.channels.map((c, k) => [c.replace(' & catering', ''), sum(CH.filter(r => r[2] === k), r => r[3]), CAT[k]]).filter(d => d[1] > 0);
  donut(frame('Which channel brings in the sales?', bx, r1y, bw, r1h), chItems, v => money(v));
  // row 2
  const [[cx1, cw1], [cx2, cw2], [cx3, cw3]] = cols([.34, .3, .36]);
  const DU = D.du.filter(r => inStore(r) && inW(r)), codes = D.codes.map((c, k) => [c[0], sum(DU.filter(r => r[2] === k), r => r[4]), c[1], sum(DU.filter(r => r[2] === k), r => r[3])]).sort((a, b) => b[1] - a[1]).slice(0, 8);
  hbars(frame('Which discount codes cost the most?', cx1, r2y, cw1, r2h), codes.map(([n, v, lv, u]) => [n, v, lv === 'Item' ? C.item : C.check, `<b>${esc(n)}</b> · ${lv}-level<br>${money(v)} · ${int(u)} uses`]), { f: v => money(v), L: 92 });
  const DP = D.dp.filter(r => inStore(r) && inW(r)), dps = D.dayparts.map((d, k) => { const rr = DP.filter(r => r[2] === k), s = sum(rr, r => r[3]); return [d, s ? sum(rr, r => r[4]) / s : 0, C.check, `<b>${d}</b><br>Discount rate ${pct(s ? sum(rr, r => r[4]) / s : 0, 2)}<br>Sales ${money(s)}`]; }).filter(d => d[1] > 0);
  hbars(frame('When in the day do we discount most?', cx2, r2y, cw2, r2h), dps, { f: v => pct(v, 2), L: 76, ref: dr, refLab: 'average' });
  const st = Object.keys(STORES).map(id => { const rr = D.sw.filter(r => String(r[0]) === id && inW(r)), s = sum(rr, r => r[2]); return [store(id), s ? sum(rr, r => r[4]) / s : 0, id, s]; }).filter(d => d[3] > 0).sort((a, b) => b[1] - a[1]);
  const allRate = sum(D.sw.filter(inW), r => r[4]) / sum(D.sw.filter(inW), r => r[2]);
  const top = st.slice(0, 9); if (S.store !== 'all' && !top.find(d => d[2] === S.store)) { const me = st.find(d => d[2] === S.store); if (me) top[8] = me; }
  hbars(frame('Which restaurants discount the most?', cx3, r2y, cw3, r2h), top.map(([n, v, id, s]) => [n + (id === S.store ? ' ◀' : ''), v, v > allRate * 1.5 ? C.red : C.check, `<b>${n}</b><br>Discount rate ${pct(v, 2)} · Sales ${money(s)}<br>Rank ${st.findIndex(d => d[2] === id) + 1} of ${st.length}`]),
    { f: v => pct(v, 2), L: 108, ref: allRate, refLab: 'chain' });
}

/* =====================================================================
   RISK · detection
   ===================================================================== */
function risk() {
  const w = +S.rWeek, inS = r => S.store === 'all' || String(r.loc) === S.store;
  const E = EMP.filter(r => r.w === w && r.prob != null && inS(r)), Ep = EMP.filter(r => r.w === w - 1 && r.prob != null && inS(r));
  const Mw = MGR.filter(r => r.w === w && r.prob != null && inS(r)), Mp = MGR.filter(r => r.w === w - 1 && r.prob != null && inS(r));
  chrome('Risk', 'Who to review this week and why: weekly Bayesian risk of every employee and manager against their peers, and the trend against their own history.',
    sel('rWeek', 'Review week (Thu–Wed)', SCORED.map(i => [i, wlabel(EW[i])]).reverse(), S.rWeek, 200) + sel('rStore', 'Restaurant', storeOpts(), S.store, 220) +
    seg('rPrio', 'Priority', [['all', 'All'], ['1', 'P1'], ['2', 'P2'], ['3', 'P3']], S.prio),
    null, 'Risk = P(policy violation this week | evidence). It ranks who to review first; it is not proof of fraud.');
  bindSel('rWeek', v => S.rWeek = +v); bindSel('rStore', v => S.store = v); bindSeg('rPrio', v => S.prio = v);
  const n = (a, p) => a.filter(r => r.prio === p).length, rising = a => a.filter(r => r.trend === 'rising').length, hm = a => a.filter(r => r.prob >= .5).length;
  kpis([['How many employees did the model score?', int(E.length), C.ink, `${wlabel(EW[w])}`],
    ['Who must be reviewed first? (P1)', int(n(E, 1)), C.red, `${n(Ep, 1)} last week`],
    ['Who should be reviewed next? (P2)', int(n(E, 2)), C.amber, `${n(Ep, 2)} last week · P3 ${n(E, 3)}`],
    ['Who is rising against their own history?', int(rising(E)), C.red, `${rising(Ep)} last week`],
    ['Which managers look unusual? (risk ≥ 50%)', int(hm(Mw)), C.ink, `of ${int(Mw.length)} scored · ${hm(Mp)} last week`]]);
  const [[r1y, r1h], [r2y, r2h]] = rows2();
  const [[ax, aw], [bx, bw]] = cols([.62, .38]);
  // review list
  const list = E.filter(r => r.prio && (S.prio === 'all' || String(r.prio) === S.prio)).sort((a, b) => a.prio - b.prio || b.prob - a.prob);
  const b1 = frame(`Who should be reviewed first, and why? (${list.length})`, ax, r1y, aw, r1h);
  b1.innerHTML = `<div class="scroll"><table class="tb"><tr><th>Employee</th><th>Restaurant</th><th>Priority</th><th>Risk</th><th>Discount share</th><th>Store usual</th><th>Trend</th><th>Why</th></tr>${list.map(r =>
    `<tr class="click" data-e="${r.id}" data-tip="${esc(r.reasons || '')}<br><i>Click to open the expedient</i>"><td><b>${r.id}</b></td><td>${store(r.loc)}</td><td>${pill(r.prio)}</td><td class="n"><span class="bar" style="width:${Math.round(r.prob * 46)}px"></span> ${pct(r.prob, 0)}</td><td class="n">${pct(r.ds)}</td><td class="n">${pct(r.sds)}</td><td>${trendTxt(r.trend)}</td><td style="max-width:150px;overflow:hidden;text-overflow:ellipsis">${esc((r.reasons || '').split('.')[0])}</td></tr>`).join('') || '<tr><td colspan="8">Nobody on the list for this filter.</td></tr>'}</table></div>`;
  b1.querySelectorAll('tr[data-e]').forEach(t => t.onclick = () => { S.emp = t.dataset.e; S.expWeek = null; go('expedient'); });
  // flagged per week
  const lab = SCORED.map(i => dshort(EW[i])), inS2 = r => inS(r) && r.prob != null;
  stacked(frame('How many employees are flagged each week?', bx, r1y, bw, r1h), lab, [1, 2, 3].map(p => [`P${p}`, PRIO[p][1], SCORED.map(i => EMP.filter(r => r.w === i && r.prio === p && inS2(r)).length)]), { hi: SCORED.indexOf(w) });
  // row 2
  const [[cx1, cw1], [cx2, cw2], [cx3, cw3]] = cols([.42, .3, .28]);
  const ml = Mw.slice().sort((a, b) => b.prob - a.prob).slice(0, 40);
  const b2 = frame('Which managers approve the most unusual discounts?', cx1, r2y, cw1, r2h);
  b2.innerHTML = `<div class="scroll"><table class="tb"><tr><th>Manager</th><th>Restaurant</th><th>Approvals</th><th>Own</th><th>To one employee</th><th>Risk</th></tr>${ml.map(r =>
    `<tr data-tip="<b>${r.id}</b> · ${store(r.loc)}<br>Approved ${int(r.uses)} discounts (${money(r.amt)}) for ${int(r.emps)} employees<br>Voids approved: ${x2(r.voids)} per 100 checks<br>Evidence (P signal high): approvals ${pct(r.hA, 0)} · self ${pct(r.hS, 0)} · one employee ${pct(r.hC, 0)} · voids ${pct(r.hV, 0)}"><td><b>${r.id}</b></td><td>${store(r.loc)}</td><td class="n">${int(r.uses)}</td><td class="n">${pct(r.self, 0)}</td><td class="n">${pct(r.conc, 0)}</td><td class="n"><span class="bar" style="width:${Math.round(r.prob * 40)}px"></span> ${pct(r.prob, 0)}</td></tr>`).join('')}</table></div>`;
  const pts = E.filter(r => r.ds != null && r.sds != null).map(r => [r.sds, r.ds, r.prio ? PRIO[r.prio][1] : '#cfc6bb', `<b>${r.id}</b> · ${store(r.loc)}<br>Discount share ${pct(r.ds)} vs store ${pct(r.sds)}<br>Risk ${pct(r.prob, 0)}${r.prio ? ' · P' + r.prio : ''}`, r.prio ? 4.5 : 2.6]);
  pts.sort((a, b) => (a[4] - b[4]));
  scatter(frame('Do flagged employees discount more than their store?', cx2, r2y, cw2, r2h), pts, { fx: v => pct(v, 0), fy: v => pct(v, 0), xl: 'store usual discount share', yl: 'employee discount share' });
  const bySt = {}; E.filter(r => r.prio === 1 || r.prio === 2).forEach(r => { bySt[r.loc] = bySt[r.loc] || [0, 0]; bySt[r.loc][r.prio - 1]++; });
  const sts = Object.entries(bySt).sort((a, b) => (b[1][0] * 3 + b[1][1]) - (a[1][0] * 3 + a[1][1])).slice(0, 9);
  hbars(frame('Which restaurants have the most flagged employees?', cx3, r2y, cw3, r2h), sts.map(([l, [p1, p2]]) => [store(l), p1 + p2, p1 ? C.red : C.amber, `<b>${store(l)}</b><br>P1: ${p1} · P2: ${p2}`]), { f: v => int(v), L: 100 });
}

/* =====================================================================
   EXPEDIENT · one employee on one page
   ===================================================================== */
function expedient() {
  const rows = byEmp[S.emp] || [], scored = rows.filter(r => r.prob != null), last = scored[scored.length - 1] || rows[rows.length - 1];
  const wsel = S.expWeek != null ? rows.find(r => r.w === +S.expWeek) || last : last;
  chrome('Employee expedient', 'Everything about one employee: risk week by week, how they compare with their store, which signals are unusual and why they are on the list.',
    `<div class="sl"><label>Employee (type to search)</label><input id="eSearch" list="eList" value="${S.emp}" style="width:200px" autocomplete="off"><datalist id="eList">${EMP_IDS.map(i => `<option value="${i}">`).join('')}</datalist></div>` +
    sel('eWeek', 'Week shown', rows.map(r => [r.w, wlabel(EW[r.w]) + (r.prio ? ` · P${r.prio}` : '')]).reverse(), wsel ? wsel.w : '', 200) +
    sel('ePick', 'Quick pick: P1 this week', [['', '—'], ...EMP.filter(r => r.w === LAST_SCORED && r.prio === 1).sort((a, b) => b.prob - a.prob).map(r => [r.id, `${r.id} · ${store(r.loc)} · ${pct(r.prob, 0)}`])], '', 260),
    null, 'A review aid, not an accusation: the model flags unusual discount behaviour; a person decides.');
  const si = $('#eSearch'); si.onchange = () => { const v = si.value.trim().toUpperCase(); if (byEmp[v]) { S.emp = v; S.expWeek = null; render(); } };
  bindSel('eWeek', v => S.expWeek = v); bindSel('ePick', v => { if (v) { S.emp = v; S.expWeek = null; } });
  if (!wsel) { el('<div class="lock">No data for this employee.</div>', '').style.cssText += `left:${CX}px;top:${Y0}px;width:${CW}px;height:${Y1 - Y0}px`; return; }
  const onList = rows.filter(r => r.prio).length, rank = r => r.prio ? `${PRIO[r.prio][0]} priority` : 'Not on the list';
  kpis([['What is their priority this week?', wsel.prio ? `P${wsel.prio}` : '—', wsel.prio ? PRIO[wsel.prio][1] : C.muted, rank(wsel)],
    ['How likely is a policy violation?', pct(wsel.prob, 0), wsel.prob >= .5 ? C.red : C.ink, wsel.pct != null ? `top ${Math.max(1, Math.round((1 - wsel.pct) * 100))}% of employees this week` : 'model warming up (first 4 weeks)'],
    ['Is it growing against their own history?', (TREND[wsel.trend] || ['n/a'])[0], (TREND[wsel.trend] || [0, C.muted])[1], 'time series (CUSUM)'],
    ['How often do they discount?', pct(wsel.ds), C.ink, `store usual ${pct(wsel.sds)}`],
    ['How many weeks on the review list?', `${onList}`, onList ? C.red : C.ink, `of ${scored.length} weeks scored`]]);
  const [[r1y, r1h], [r2y, r2h]] = rows2();
  const [[ax, aw], [bx, bw]] = cols([.42, .58]);
  // identity + why
  const tot = { checks: sum(rows, r => r.checks), sales: sum(rows, r => r.sales) }, ai = D.ai[`${S.emp}|${EW[wsel.w]}`];
  const b1 = frame('Who is this, and why are they flagged?', ax, r1y, aw, r1h);
  const reasons = (wsel.reasons || '').split(/\.\s+|;\s+/).filter(Boolean);
  b1.innerHTML = `<div class="scroll" style="padding:2px 8px"><div class="ex-head" style="height:64px;padding:0"><div class="ex-av"><svg width="30" height="30" viewBox="0 0 30 30"><circle cx="15" cy="11" r="6" fill="#B5AAA0"/><path d="M4 28c2-7 7-9 11-9s9 2 11 9" fill="#B5AAA0"/></svg></div>
    <div><div class="ex-id">${S.emp} ${pill(wsel.prio)}</div><div class="ex-sub">${store(wsel.loc)} · ${rows.length} weeks worked · ${int(tot.checks)} checks · ${money(tot.sales)} sales</div></div></div>
    <div class="reason">${reasons.length ? `<ul style="margin:6px 0;padding-left:18px">${reasons.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : `<p style="color:${C.muted}">Not on the review list in the week of ${wlabel(EW[wsel.w])}.</p>`}</div>
    ${ai ? `<div class="ai"><b>AI SUMMARY · ai_query, Llama 3.3 · from the numbers above</b>${esc(ai)}</div>` : ''}</div>`;
  // risk over time
  const lab = rows.map(r => dshort(EW[r.w]));
  lines(frame('Is their risk growing week after week?', bx, r1y, bw, r1h), lab, [['Risk (Bayesian model)', C.ink, rows.map(r => r.prob), false, rows.map(r => r.prio ? PRIO[r.prio][1] : '#cfc6bb')]],
    { f: v => pct(v, 0), max: Math.min(1, Math.max(.2, niceMax(Math.max(...rows.map(r => r.prob || 0)) * 1.1))), legend2: [['P1', C.red], ['P2', C.amber], ['P3', C.sand], ['not listed', '#cfc6bb']] });
  // row 2
  const [[cx1, cw1], [cx2, cw2], [cx3, cw3]] = cols([.34, .3, .36]);
  lines(frame('Do they discount more than their store?', cx1, r2y, cw1, r2h), lab, [['Employee', C.red, rows.map(r => r.ds)], ['Store usual', C.check, rows.map(r => r.sds), true]], { f: v => pct(v, Math.abs(v * 100 % 1) > .01 ? 1 : 0) });
  const sg = SIG[`${S.emp}|${wsel.w}`] || [];
  const b5 = frame('Which signals are unusual this week?', cx2, r2y, cw2, r2h);
  if (sg.length) hbars(b5, sg.map(s => [s.ind.replace('Checks with a discount and a void', 'Discount + void').replace('Fully comped checks', 'Full comps'), s.times || 0, (s.times || 0) >= 2 ? C.red : (s.times || 0) >= 1.3 ? C.amber : C.check,
    `<b>${esc(s.ind)}</b><br>${x2(s.obs)} this week vs ${x2(s.exp)} expected<br>${x2(s.times)}× their usual`]), { f: v => x2(v) + '×', L: 104, ref: 1, refLab: 'usual' });
  else b5.innerHTML = `<div class="lock" style="font-size:13px">No history yet for this week.</div>`;
  const b6 = frame('How do their numbers move week by week?', cx3, r2y, cw3, r2h);
  b6.innerHTML = `<div class="scroll"><table class="tb"><tr><th>Week</th><th>Checks</th><th>Disc. share</th><th>Cash/no tip</th><th>Card tip</th><th>Comps</th><th>Voids/100</th><th>Risk</th></tr>${rows.slice().reverse().map(r =>
    `<tr${r.w === wsel.w ? ' style="font-weight:700"' : ''}><td>${dshort(EW[r.w])} ${r.prio ? pill(r.prio) : ''}</td><td class="n">${int(r.checks)}</td><td class="n">${pct(r.ds, 0)}</td><td class="n" data-tip="share of discounted checks paid in cash or with no tip ÷ the same share on non-discounted checks">${x2(r.cash)}</td><td class="n" data-tip="card tip rate on discounted ÷ non-discounted checks">${x2(r.tip)}</td><td class="n">${pct(r.comp, 1)}</td><td class="n">${x2(r.voids)}</td><td class="n">${pct(r.prob, 0)}</td></tr>`).join('')}</table></div>`;
}

/* =====================================================================
   FINAL TABLES & STAKEHOLDER VIEWS
   ===================================================================== */
function tables() {
  const w = +S.rWeek, ROLES = [['auditor', 'Auditors & BI'], ['regional', 'Regional manager'], ['upper', 'Upper management'], ['store', 'Store manager']];
  const role = S.role, st = S.store;
  chrome('Final tables & stakeholder views', 'Deliverable 1: employee_risk_week and manager_risk_week (metrics per row, Bayesian risk as the last column), and the view each stakeholder gets.',
    seg('tRole', 'Signed in as', ROLES, role) + sel('tWeek', 'Week', SCORED.map(i => [i, wlabel(EW[i])]).reverse(), S.rWeek, 180) + sel('tStore', 'Restaurant (regional demo)', storeOpts(), st, 210),
    null, 'Regional scope comes from a stakeholder_scope table (user → restaurants); the data has no region field.');
  bindSeg('tRole', v => S.role = v); bindSel('tWeek', v => S.rWeek = +v); bindSel('tStore', v => S.store = v);
  const what = { auditor: ['Everything', 'Both tables, every column, every restaurant. Expedient of any employee.'],
    regional: ['Their restaurants', 'v_regional_employee_risk and v_regional_manager_risk: rows filtered to their restaurants with current_user().'],
    upper: ['Summary by restaurant', 'v_upper_store_week: one row per restaurant and week. No individual employees.'],
    store: ['No table access', 'They receive the Thursday email about their own restaurant.'] }[role];
  kpis([['Who is looking?', ROLES.find(r => r[0] === role)[1], C.ink, ''], ['What can they see?', what[0], role === 'store' ? C.muted : C.red, ''], ['Rows per week (employees)', int(EMP.filter(r => r.w === w).length), C.ink, 'employee_risk_week'], ['Rows per week (managers)', int(MGR.filter(r => r.w === w).length), C.ink, 'manager_risk_week']]);
  const box = (q, y, h) => frame(q, CX, y, CW, h);
  if (role === 'store') { const b = box('What does a store manager see?', Y0, Y1 - Y0); b.innerHTML = `<div class="lock"><svg width="70" height="70" viewBox="0 0 70 70"><rect x="15" y="30" width="40" height="30" rx="4" fill="${C.grey}"/><path d="M24 30v-8a11 11 0 0 1 22 0v8" fill="none" stroke="${C.grey}" stroke-width="6"/></svg>No access to the tables or to employee risk.<br><span style="font-weight:400">${what[1]}</span><a style="color:${C.red};cursor:pointer;text-decoration:underline" id="toMail">See the store manager email →</a></div>`; $('#toMail').onclick = () => { S.mail = 'store'; go('emails'); }; return; }
  const EC = [['week_start', r => EW[r.w]], ['employee_id', r => r.id], ['location', r => store(r.loc)], ['checks', r => int(r.checks), 1], ['sales', r => money(r.sales), 1], ['discount_ratio', r => pct(r.dr, 2), 1], ['discount_frequency', r => pct(r.ds, 1), 1], ['cash_ratio', r => x2(r.cash), 1], ['tip_ratio', r => x2(r.tip), 1], ['full_comp_ratio', r => pct(r.comp, 1), 1], ['voids_per_100_checks', r => x2(r.voids), 1], ['store_discount_share', r => pct(r.sds, 1), 1], ['trend_status', r => r.trend || ''], ['priority', r => r.prio ? 'P' + r.prio : ''], ['risk_percentile', r => r.pct == null ? '' : r.pct.toFixed(3), 1], ['risk_probability', r => pct(r.prob, 1), 1, 1]];
  const MC = [['week_start', r => EW[r.w]], ['manager_id', r => r.id], ['location', r => store(r.loc)], ['approved_uses', r => int(r.uses), 1], ['approved_amount', r => money(r.amt), 1], ['approved_employees', r => int(r.emps), 1], ['approval_ratio', r => pct(r.appr, 2), 1], ['self_approval_ratio', r => pct(r.self, 1), 1], ['concentration_ratio', r => pct(r.conc, 1), 1], ['approved_voids_per_100_checks', r => x2(r.voids), 1], ['h_approvals', r => x2(r.hA), 1], ['h_self_approval', r => x2(r.hS), 1], ['h_concentration', r => x2(r.hC), 1], ['h_voids', r => x2(r.hV), 1], ['risk_probability', r => pct(r.prob, 1), 1, 1]];
  const grid = (b, cols, rs) => { b.innerHTML = `<div class="scroll"><table class="tb risk"><tr>${cols.map(c => `<th${c[3] ? ' style="background:#B23A2E"' : ''}>${c[0]}</th>`).join('')}</tr>${rs.map(r => `<tr>${cols.map(c => `<td class="${c[2] ? 'n' : ''} ${c[3] ? 'cellrisk' : ''}">${c[1](r) ?? ''}</td>`).join('')}</tr>`).join('')}</table></div>`; };
  const scope = r => role !== 'regional' || st === 'all' || String(r.loc) === st;
  if (role === 'upper') {
    const locs = Object.keys(STORES), rs = locs.map(l => { const e = EMP.filter(r => r.w === w && String(r.loc) === l), m = MGR.filter(r => r.w === w && String(r.loc) === l && r.prob != null), sales = sum(e, r => r.sales);
      return { l, sales, disc: sum(e, r => r.sales * (r.dr || 0)), emps: e.length, p1: e.filter(r => r.prio === 1).length, p2: e.filter(r => r.prio === 2).length, rising: e.filter(r => r.trend === 'rising').length, mr: m.length ? Math.max(...m.map(r => r.prob)) : null, er: e.filter(r => r.prob != null).length ? Math.max(...e.filter(r => r.prob != null).map(r => r.prob)) : null }; })
      .filter(r => r.emps).sort((a, b) => b.p1 - a.p1 || b.p2 - a.p2 || (b.er || 0) - (a.er || 0));
    grid(box(`v_upper_store_week · ${rs.length} restaurants · one row per restaurant (no individual employees)`, Y0, Y1 - Y0), [['week_start', () => EW[w]], ['location', r => store(r.l)], ['sales', r => money(r.sales), 1], ['discount_rate', r => pct(r.disc / r.sales, 2), 1], ['employees_scored', r => int(r.emps), 1], ['p1_employees', r => r.p1 ? `<b style="color:${C.red}">${r.p1}</b>` : 0, 1], ['p2_employees', r => r.p2, 1], ['rising_employees', r => r.rising, 1], ['max_manager_risk', r => pct(r.mr, 0), 1], ['max_employee_risk', r => pct(r.er, 0), 1, 1]], rs);
    return; }
  const h1 = Math.round((Y1 - Y0 - GAP) * .56), e = EMP.filter(r => r.w === w && scope(r)).sort((a, b) => (b.prob ?? -1) - (a.prob ?? -1)).slice(0, 200), m = MGR.filter(r => r.w === w && scope(r)).sort((a, b) => (b.prob ?? -1) - (a.prob ?? -1)).slice(0, 200);
  grid(box(`${role === 'regional' ? 'v_regional_employee_risk' : 'employee_risk_week'} · one row per employee and week · sorted by risk`, Y0, h1), EC, e);
  grid(box(`${role === 'regional' ? 'v_regional_manager_risk' : 'manager_risk_week'} · one row per manager and week · sorted by risk`, Y0 + h1 + GAP, Y1 - Y0 - h1 - GAP), MC, m);
}

/* =====================================================================
   THURSDAY EMAILS (rendered from the same data)
   ===================================================================== */
function emails() {
  const w = LAST_SCORED, wl = wlabel(EW[w]), wp = wlabel(EW[w - 1]);
  const kinds = [['store', 'Store manager'], ['regional', 'Regional manager'], ['upper', 'Upper management']];
  const stDefault = S.mailStore || String((firstP1 || EMP[0]).loc);
  chrome('Thursday emails', 'Deliverable 3: the three weekly emails, sent every Thursday at 9:00 after the Wednesday-night job. Built from the same tables.',
    seg('mKind', 'Recipient', kinds, S.mail) + sel('mStore', 'Restaurant / region (demo)', Object.entries(STORES), stDefault, 220), null, 'Demo: the region is the restaurant chosen here; in production it comes from stakeholder_scope.');
  bindSeg('mKind', v => S.mail = v); bindSel('mStore', v => S.mailStore = v);
  const L = stDefault, sw = i => D.sw.filter(r => String(r[0]) === L && r[1] === i), A = i => { const rr = sw(i); return { s: sum(rr, r => r[2]), c: sum(rr, r => r[3]), d: sum(rr, r => r[4]), t: sum(rr, r => r[7]), b: sum(rr, r => r[8]) }; };
  const all = i => { const rr = D.sw.filter(r => r[1] === i); return { s: sum(rr, r => r[2]), c: sum(rr, r => r[3]), d: sum(rr, r => r[4]) }; };
  const a = A(w), p = A(w - 1), ch = all(w), chp = all(w - 1);
  const tile = (k, v, c, cl) => `<div class="tile"><div class="k">${k}</div><div class="v">${v}</div><div class="c ${cl || ''}">${c}</div></div>`;
  kpis([['Who receives it?', kinds.find(k => k[0] === S.mail)[1], C.ink, ''], ['When?', 'Thu 9:00', C.ink, 'after the Wednesday 22:00 job'], ['Which week?', dshort(EW[w]), C.ink, wl], ['What is it for?', { store: 'Run the store', regional: 'Review people', upper: 'Decide' }[S.mail], C.red, { store: 'sales vs last week', regional: 'top employees to review', upper: 'week summary' }[S.mail]]]);
  const b = frame('', CX, Y0, CW, Y1 - Y0); b.style.top = '0'; b.style.left = '0'; b.style.right = '0'; b.style.bottom = '0'; b.parentElement.querySelector('.q').remove();
  const head = (to, subj) => `<div class="mh"><div class="ms">${subj}</div><b>From:</b> Stack Overflow · Discount Monitor &lt;no-reply&gt; &nbsp;·&nbsp; <b>To:</b> ${to} &nbsp;·&nbsp; <b>Thursday 9:00 AM</b></div>`;
  let html = '';
  if (S.mail === 'store') {
    const DU = D.du.filter(r => String(r[0]) === L && r[1] === w), codes = D.codes.map((c, k) => [c[0], sum(DU.filter(r => r[2] === k), r => r[4]), sum(DU.filter(r => r[2] === k), r => r[3])]).sort((x, y) => y[1] - x[1]).slice(0, 3);
    const dr = a.d / a.s, pdr = p.d / p.s, cdr = ch.d / ch.s;
    html = head(`Store manager · ${store(L)}`, `${store(L)} · your week (${wl})`) + `<div class="mb">Hi, here is how <b>${store(L)}</b> did last week compared with the week before.
      <h4>Your week</h4><div class="tiles">${tile('Gross sales', money(a.s), `${delta(a.s, p.s)} vs ${wp}`, cls(a.s, p.s))}${tile('Checks', int(a.c), `${delta(a.c, p.c)} vs last week`, cls(a.c, p.c))}${tile('Average check', money(a.s / a.c, 2), `${delta(a.s / a.c, p.s / p.c)} vs last week`, cls(a.s / a.c, p.s / p.c))}${tile('Card tips', pct(a.t / a.b), `${delta(a.t / a.b, p.t / p.b, 'pp')} vs last week`, cls(a.t / a.b, p.t / p.b))}</div>
      <h4>Discounts</h4><div class="tiles">${tile('Given away', money(a.d), `${delta(a.d, p.d)} vs last week`, cls(a.d, p.d, false))}${tile('Share of sales', pct(dr, 2), `${delta(dr, pdr, 'pp')} vs last week`, cls(dr, pdr, false))}${tile('Chain average', pct(cdr, 2), dr > cdr ? 'you are above the chain' : 'you are below the chain', dr > cdr ? 'dn' : 'up')}</div>
      <h4>Codes that cost the most</h4><ol style="margin:4px 0;padding-left:20px">${codes.map(([n, v, u]) => `<li><b>${esc(n)}</b>: ${money(v)} (${int(u)} uses)</li>`).join('')}</ol>
      <span class="btn">Open the General dashboard →</span><p style="color:${C.muted};font-size:12px;margin-top:14px">Store managers see their own restaurant only. Employee risk goes to the regional manager.</p></div>`;
  } else if (S.mail === 'regional') {
    const e = EMP.filter(r => r.w === w && String(r.loc) === L && r.prio).sort((x, y) => x.prio - y.prio || y.prob - x.prob);
    const top = (e.length ? e : EMP.filter(r => r.w === w && r.prio).sort((x, y) => x.prio - y.prio || y.prob - x.prob)).slice(0, 8), scopeTxt = e.length ? store(L) : 'the chain (no one flagged in the chosen restaurant)';
    const m = MGR.filter(r => r.w === w && r.prob != null && String(r.loc) === L).sort((x, y) => y.prob - x.prob).slice(0, 3);
    html = head(`Regional manager · region with ${store(L)}`, `Employees to review first · week of ${wl}`) + `<div class="mb">These are the employees to review first in <b>${scopeTxt}</b>, ordered by priority and risk. Each ID opens their expedient.
      <h4>Review first</h4><table class="tb" style="font-size:12.5px"><tr><th>Employee</th><th>Restaurant</th><th>Priority</th><th>Risk</th><th>Trend</th><th>Why</th></tr>${top.map(r => `<tr><td><b style="color:${C.red};text-decoration:underline">${r.id}</b></td><td>${store(r.loc)}</td><td>${pill(r.prio)}</td><td class="n">${pct(r.prob, 0)}</td><td>${trendTxt(r.trend)}</td><td style="white-space:normal;max-width:420px">${esc((r.reasons || '').split('.').slice(0, 2).join('.'))}</td></tr>`).join('')}</table>
      ${m.length ? `<h4>Managers to watch</h4><ul style="margin:4px 0;padding-left:20px">${m.map(r => `<li><b>${r.id}</b> (${store(r.loc)}): risk ${pct(r.prob, 0)} · ${int(r.uses)} approvals · ${pct(r.self, 0)} own · ${pct(r.conc, 0)} to one employee</li>`).join('')}</ul>` : ''}
      <span class="btn">Open the Risk dashboard →</span><p style="color:${C.muted};font-size:12px;margin-top:14px">The risk ranks who to look at first. It is not proof of fraud: check the expedient and talk with the employee.</p></div>`;
  } else {
    const E = EMP.filter(r => r.w === w && r.prob != null), Ep = EMP.filter(r => r.w === w - 1 && r.prob != null), n = (x, k) => x.filter(r => r.prio === k).length, dr = ch.d / ch.s, pdr = chp.d / chp.s;
    const bySt = {}; E.filter(r => r.prio === 1).forEach(r => bySt[r.loc] = (bySt[r.loc] || 0) + 1); const ts = Object.entries(bySt).sort((x, y) => y[1] - x[1]).slice(0, 3);
    const Mh = MGR.filter(r => r.w === w && r.prob >= .5).length;
    html = head('Upper management', `Week summary · ${wl}`) + `<div class="mb">The chain in one minute.
      <h4>Sales and discounts</h4><div class="tiles">${tile('Gross sales', money(ch.s), `${delta(ch.s, chp.s)} vs ${wp}`, cls(ch.s, chp.s))}${tile('Discounts', money(ch.d), `${delta(ch.d, chp.d)} vs last week`, cls(ch.d, chp.d, false))}${tile('Discount rate', pct(dr, 2), `${delta(dr, pdr, 'pp')} vs last week`, cls(dr, pdr, false))}</div>
      <h4>Risk</h4><div class="tiles">${tile('Employees to review (P1)', int(n(E, 1)), `${n(Ep, 1)} last week`, cls(n(E, 1), n(Ep, 1), false))}${tile('P2 · next in line', int(n(E, 2)), `${n(Ep, 2)} last week`, cls(n(E, 2), n(Ep, 2), false))}${tile('Rising employees', int(E.filter(r => r.trend === 'rising').length), 'growing vs their own history', '')}${tile('Unusual managers', int(Mh), 'risk ≥ 50%', '')}</div>
      <h4>Where to look</h4><ul style="margin:4px 0;padding-left:20px">${ts.map(([l, k]) => `<li><b>${store(l)}</b>: ${k} employee${k > 1 ? 's' : ''} at priority 1</li>`).join('')}</ul>
      <span class="btn">Open the dashboards →</span><p style="color:${C.muted};font-size:12px;margin-top:14px">No individual names: regional managers handle the reviews.</p></div>`;
  }
  b.innerHTML = `<div class="mail">${html}</div>`;
}

/* ---------------- router + scaling ---------------- */
const PAGES = { cover, general, risk, expedient, tables, emails };
function render() { (PAGES[S.page] || cover)(); }
function go(p) { S.page = p; location.hash = p; render(); }
function fit() { if (/[?&]shot/.test(location.search)) { const w = $('#wrap'); Object.assign(w.style, { left: '0', top: '0', transform: 'none', boxShadow: 'none' }); return; } const k = Math.min(innerWidth / 1280, innerHeight / 720); const w = $('#wrap'); w.style.transform = `scale(${k}) translate(-50%,-50%)`; w.style.transformOrigin = '0 0'; w.style.left = '50%'; w.style.top = '50%';
  w.style.transform = `translate(-50%,-50%) scale(${k})`; w.style.transformOrigin = '50% 50%'; }
addEventListener('resize', fit); fit();
addEventListener('hashchange', () => { const p = location.hash.slice(1).split('&')[0]; if (PAGES[p] && p !== S.page) { S.page = p; render(); } });
const h = location.hash.slice(1).split('&'); if (PAGES[h[0]]) S.page = h[0];
h.slice(1).forEach(kv => { const [k, v] = kv.split('='); if (k in S) S[k] = isNaN(+v) || k === 'emp' || k === 'store' ? decodeURIComponent(v) : +v; });
render();
window.__demo = { S, go, render };
})();
