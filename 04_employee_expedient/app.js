/* Dashboard 3 · EMPLOYEE EXPEDIENT — one page. Search an employee and read, left to right:
   who they are (strip) → who has supervised them and when → how they compare with a typical employee week by week →
   what is unusual this week and what to check.
   "Managers" = the managers who approved this employee's discounts (gold.discount_events); there is no org chart in the data.
   "Current" = the manager with the most approvals in the employee's last 4 weeks of activity.
   "Typical employee" = the median of every employee scored that week. Data: data.js (anonymized). */
(() => {
'use strict';
const { C, PRIO, TREND, money, int, pct, dshort, wlabel, esc, Y1, TOP, GAP, PX, PW, chrome, strip, box, cols, lines, hbars, pill } = K;
const D = window.DATA, W = D.weeks, STORES = D.stores, store = id => STORES[id] || `Restaurant ${id}`;
const EF = D.ef, ix = k => 3 + EF.indexOf(k);
const EMP = D.emp.map(r => { const o = { id: r[0], loc: r[1], w: r[2], prio: r[3 + EF.length], trend: r[4 + EF.length], reasons: r[5 + EF.length] }; EF.forEach(k => o[k] = r[ix(k)]); return o; });
const BY = {}; EMP.forEach(r => (BY[r.id] = BY[r.id] || []).push(r));
const SIG = {}; D.sig.forEach(([e, w, k, o, x, t]) => (SIG[e + '|' + w] = SIG[e + '|' + w] || []).push({ ind: D.ind[k], obs: o, exp: x, times: t }));
const SCORED = [...new Set(EMP.filter(r => r.risk_probability != null).map(r => r.w))].sort((a, b) => a - b), LAST = SCORED[SCORED.length - 1];
const med = a => { const v = a.filter(x => x != null && isFinite(x)).sort((p, q) => p - q); return v.length ? v[Math.floor(v.length / 2)] : null; };
const TYP = {}; ['sales', 'discount_frequency', 'cash_ratio', 'risk_probability'].forEach(k => TYP[k] = W.map((_, w) => med(EMP.filter(r => r.w === w).map(r => r[k]))));
const SIGN = { 'Checks with a discount and a void': 'Discount + void on one check', Discounts: 'Discounts', 'Fully comped checks': 'Fully comped checks', 'Voided items': 'Voided items' };
const top1 = EMP.filter(r => r.w === LAST && r.prio === 1).sort((a, b) => b.risk_probability - a.risk_probability);
const h0 = K.readHash();
const S = { emp: h0.emp && BY[h0.emp] ? h0.emp : (top1[0] || EMP[0]).id, week: h0.week != null ? +h0.week : LAST };
const wl = W.map(dshort), H = Y1 - TOP;

function render() {
  K.writeHash(S);
  const rows = BY[S.emp].slice().sort((a, b) => a.w - b.w), at = w => rows.find(r => r.w === w), cur = at(S.week) || rows[rows.length - 1];
  const ids = Object.keys(BY).sort();
  chrome({ title: 'Employee expedient', pages: [], desc: 'Who is this employee, who supervises them, and what is unusual?',
    band: `<div class="sl"><label>Search an employee</label><input id="xEmp" list="xList" value="${S.emp}" style="width:150px" autocomplete="off"><datalist id="xList">${ids.map(i => `<option value="${i}">`).join('')}</datalist></div>`
      + K.sel('xWeek', 'Week (Thu–Wed)', SCORED.map(i => [i, wlabel(W[i])]).reverse(), S.week, 200)
      + K.sel('xTop', 'Priority 1 this week', [['', `Pick one (${top1.length})`], ...top1.map(r => [r.id, `${r.id} · ${store(r.loc)} · ${pct(r.risk_probability, 0)}`])], '', 260),
    foot: 'Source: employee_risk_week · gold.discount_events · ai_expedients (Databricks) · People and restaurants anonymized',
    note: 'Risk = P(policy violation this week | evidence). It says who to review first; it is not proof of fraud.' });
  const go = id => { if (BY[id]) { S.emp = id; render(); } };
  const inp = K.$('#xEmp'); inp.onchange = () => go(inp.value.trim().toUpperCase());
  K.$('#xWeek').onchange = e => { S.week = +e.target.value; render(); };
  K.$('#xTop').onchange = e => go(e.target.value);

  /* ---- 1. who: identity strip ---- */
  const mh = (D.mh[S.emp] || []).slice().sort((a, b) => a[2] < b[2] ? -1 : 1), recent = mh.reduce((s, m) => s + m[5], 0);
  const curM = mh.slice().sort((a, b) => b[5] - a[5] || (b[3] > a[3] ? 1 : -1))[0];
  const listed = rows.filter(r => r.prio && r.prio <= 2 && r.w <= S.week).length, scored = rows.filter(r => r.risk_probability != null && r.w <= S.week).length;
  const p = cur.prio, pc = p ? PRIO[p][1] : C.grey;
  strip([{ k: `${S.emp} · risk in the week of ${dshort(W[cur.w])}`, v: cur.risk_probability != null ? `${pct(cur.risk_probability, 0)} <span class="pill ${p ? PRIO[p][2] : 'p0'}" style="font-size:13px;vertical-align:6px">${p ? 'P' + p : 'not listed'}</span>` : 'not scored', s: cur.risk_percentile != null ? `top ${Math.max(1, Math.round((1 - cur.risk_percentile) * 100))}% of employees this week` : 'fewer than 30 checks this week' },
    { k: 'Works at', v: store(cur.loc), s: `${int(cur.checks)} checks · ${money(cur.sales)} this week` },
    { k: 'Current manager', v: curM ? curM[0] : '—', s: curM ? `${recent ? pct(curM[5] / recent, 0) : '—'} of approvals, last 4 weeks` : 'no approvals on record' },
    { k: 'Against their own history', v: `<span style="color:${(TREND[cur.trend] || ['', C.grey])[1]}">${(TREND[cur.trend] || ['n/a'])[0]}</span>`, s: 'this week vs their earlier weeks' },
    { k: 'Weeks at P1 or P2', v: `${listed} of ${scored}`, color: listed > scored / 2 ? C.red : C.ink, s: 'scored weeks so far' }], [1.35, 1, 1, 1, 0.9]);

  /* ---- 2. who has supervised them, from when to when ---- */
  const fr = [.27, .46, .27], free = PW - 2 * GAP, wA = Math.round(free * fr[0]), wB = Math.round(free * fr[1]), wC = free - wA - wB, xA = PX, xB = xA + wA + GAP, xC = xB + wB + GAP;
  const g = box(`Who has supervised ${S.emp}? (${mh.length})`, xA, TOP, wA, H, 'person');
  const t0 = new Date(D.period[0] + 'T12:00:00'), t1 = new Date(D.period[1] + 'T12:00:00'), span = t1 - t0, L = 86, R = 8, gw = g.W - L - R;
  const X = d => L + gw * (new Date(d + 'T12:00:00') - t0) / span, rh = Math.min(42, (g.H - 40) / Math.max(mh.length, 1));
  let s = `<svg width="${g.W}" height="${g.H}">`;
  ['2026-05-01', '2026-06-01', '2026-07-01', '2026-08-01'].forEach(d => { const x = X(d); s += `<line x1="${x}" x2="${x}" y1="0" y2="${mh.length * rh}" stroke="${C.border}"/><text x="${x}" y="${mh.length * rh + 14}" font-size="10" text-anchor="middle" fill="${C.muted}">${dshort(d)}</text>`; });
  mh.forEach(([m, loc, d0, d1, n, nr, self], i) => { const y = i * rh, isC = curM && m === curM[0], col = self ? C.red : isC ? C.dark : C.grey, x0 = X(d0), x1 = Math.max(X(d1), x0 + 4);
    s += `<text x="${L - 8}" y="${y + rh / 2 - 1}" font-size="12" text-anchor="end" font-weight="${isC ? 700 : 400}" fill="${C.ink}">${m}${self ? ' (self)' : ''}</text><text x="${L - 8}" y="${y + rh / 2 + 12}" font-size="10" text-anchor="end" fill="${C.muted}">${store(loc).replace('Restaurant ', 'Rest. ')}</text>`
      + `<rect x="${x0}" y="${y + rh * .22}" width="${x1 - x0}" height="${rh * .56}" rx="2" fill="${col}" data-tip="<b>${m}</b>${isC ? ' · current' : ''} · ${store(loc)}<br>${dshort(d0)} – ${dshort(d1)}<br>${int(n)} approvals (${int(nr)} in the last 4 weeks)${self ? '<br>The employee approved their own discounts' : ''}"/>`
      + `<text x="${Math.min(x1 + 4, g.W - 30)}" y="${y + rh / 2 + 4}" font-size="11" font-weight="700" fill="${C.ink}">${int(n)}</text>`; });
  s += `<text x="0" y="${g.H - 4}" font-size="11" fill="${C.muted}"><tspan fill="${C.dark}" font-weight="700">■</tspan> current  <tspan fill="${C.grey}" font-weight="700">■</tspan> earlier  <tspan fill="${C.red}" font-weight="700">■</tspan> self-approved · number = approvals</text></svg>`;
  g.innerHTML = mh.length ? s : '<div class="lock">No approved discounts on record.</div>';

  /* ---- 3. week by week vs a typical employee (2 × 2) ---- */
  const hh = Math.round((H - GAP) / 2), ww = Math.round((wB - GAP) / 2), mine = k => W.map((_, w) => { const r = at(w); return r ? r[k] : null; });
  const pair = (title, k, f, icon, x, y, extra) => lines(box(title, x, y, ww, hh, icon), wl, [[S.emp, C.dark, mine(k), { w: 2.6 }], ...(extra || []), ['Typical', C.grey, TYP[k], { dash: 1, w: 2 }]], { f, mark: S.week, R: 86, L: 44, ticks: 4 });
  pair('Sales per week', 'sales', x => money(x), 'bars', xB, TOP);
  pair('Share of checks with a discount', 'discount_frequency', x => pct(x, 0), 'trend', xB + ww + GAP, TOP, [['Their store', C.ochre, mine('store_discount_share'), { dash: 1, w: 1.6 }]]);
  pair('Cash or no tip on discounts (×)', 'cash_ratio', x => K.x2(x) + '×', 'trend', xB, TOP + hh + GAP);
  const rk = mine('risk_probability');
  cols(box('Risk each week (Bayesian network)', xB + ww + GAP, TOP + hh + GAP, ww, hh, 'alert'), wl, rk, { f: x => pct(x, 0), max: 1, L: 36, ticks: 4, focus: w => w === S.week,
    color: (w) => { const r = at(w); return r && r.prio ? PRIO[r.prio][1] : C.grey; }, tips: W.map((d, w) => { const r = at(w); return `<b>${wlabel(d)}</b><br>${r && r.risk_probability != null ? `Risk ${pct(r.risk_probability, 0)} · ${r.prio ? 'P' + r.prio : 'not listed'}` : 'not scored'}`; }) });

  /* ---- 4. what is unusual this week, and what to check ---- */
  const sg = (SIG[S.emp + '|' + cur.w] || []).slice().sort((a, b) => b.times - a.times), hs = Math.round(H * .44);
  hbars(box(`What is unusual in the week of ${dshort(W[cur.w])}?`, xC, TOP, wC, hs, 'hbars'), sg.map(x => [SIGN[x.ind] || x.ind, x.times, x.times >= 2 ? C.red : C.grey, `<b>${esc(x.ind)}</b><br>${int(x.obs)} this week vs ${K.x2(x.exp)} expected<br>${K.x2(x.times)}× their usual`, `${int(x.obs)} vs ${K.x2(x.exp)}`]), { f: x => K.x2(x) + '×', L: 120, R: 100, rh: 34 });
  const ai = D.ai[S.emp + '|' + W[cur.w]], tb = box('What to check', xC, TOP + hs + GAP, wC, H - hs - GAP, 'list');
  tb.innerHTML = `<div style="position:absolute;inset:0;overflow:auto;font:400 12.5px/1.45 var(--font);color:${C.ink}">${cur.reasons ? `<p style="margin:0 0 8px"><b>Why the model flagged them:</b> ${esc(cur.reasons)}</p>` : ''}${ai ? `<p style="margin:0"><b>AI summary:</b> ${esc(ai)}</p>` : `<p style="margin:0;color:${C.muted}">${cur.prio ? 'The AI summary is written for the top employees of each week.' : 'Not on the review list this week.'}</p>`}</div>`;
}

addEventListener('hashchange', () => { const h = K.readHash(); if (h.emp && h.emp !== S.emp && BY[h.emp]) { S.emp = h.emp; if (h.week != null) S.week = +h.week; render(); } });
render();
window.__dash = { S, render };
})();
