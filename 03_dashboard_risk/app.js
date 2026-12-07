/* Dashboard 2 · RISK — "Who do we review this week, and why?"  Four pages: This week · Employees · Managers · Restaurants.
   Data: data.js (employee_risk_week, manager_risk_week and the weekly signals; anonymized). Every name opens the expedient. */
(() => {
'use strict';
const { C, PRIO, TREND, money, int, pct, dshort, wlabel, esc, sum, chg, Y1, TOP, chrome, strip, box, row, sel, bindSel, bindSeg, cols, hbars, pill, trendTxt } = K;
const H = Y1 - TOP;
const D = window.DATA, W = D.weeks, STORES = D.stores, store = id => STORES[id] || `Restaurant ${id}`;
const EMP = D.emp.map(r => ({ id: r[0], loc: r[1], w: r[2], checks: r[3], sales: r[4], ds: r[6], sds: r[11], pct: r[12], prob: r[13], prio: r[14], trend: r[15], reasons: r[16] }));
const MGR = D.mgr.map(r => ({ id: r[0], loc: r[1], w: r[2], uses: r[3], amt: r[4], emps: r[5], self: r[7], conc: r[8], voids: r[9], hA: r[11], hS: r[12], hC: r[13], hV: r[14], prob: r[16] }));
const SIG = {}; D.sig.forEach(([e, w, k, o, x, t]) => { (SIG[e + '|' + w] = SIG[e + '|' + w] || []).push({ ind: D.ind[k], obs: o, exp: x, times: t }); });
const SCORED = [...new Set(EMP.filter(r => r.prob != null).map(r => r.w))].sort((a, b) => a - b), LAST = SCORED[SCORED.length - 1];
const UNU = 0.10;   // unusual manager: risk ≥ 10%, which means two or more of the four signals are high
const PAGES = [['week', 'This week'], ['employees', 'Employees'], ['managers', 'Managers'], ['restaurants', 'Restaurants']];
const h0 = K.readHash();
const S = { page: h0.page || 'week', week: h0.week != null ? +h0.week : LAST, store: h0.store || 'all', prio: h0.prio || 'all' };
const render = () => { K.writeHash(S); ({ week, employees, managers, restaurants }[S.page] || week)(); };
const inS = r => S.store === 'all' || String(r.loc) === S.store;
const E = w => EMP.filter(r => r.w === w && r.prob != null && inS(r)), Mg = w => MGR.filter(r => r.w === w && r.prob != null && inS(r));
const n = (a, p) => a.filter(r => r.prio === p).length;
const expedient = id => `../04_employee_expedient/index.html#emp=${encodeURIComponent(id)}&week=${S.week}`;
const SIGN = { 'Checks with a discount and a void': 'Discount + void on the same check', Discounts: 'Discounts on many checks', 'Fully comped checks': 'Fully comped checks', 'Voided items': 'Voided items' };
const wl = SCORED.map(i => dshort(W[i]));
const page = (extraBand = '') => {
  chrome({ title: 'Risk', pages: PAGES, page: S.page, onPage: p => { S.page = p; render(); },
    band: sel('rWeek', 'Review week (Thu–Wed)', SCORED.map(i => [i, wlabel(W[i])]).reverse(), S.week, 200) + sel('rStore', 'Restaurant', [['all', 'All restaurants'], ...Object.entries(STORES)], S.store, 220) + extraBand,
    foot: `Source: employee_risk_week · manager_risk_week (Databricks) · People and restaurants anonymized`,
    note: 'Risk = P(policy violation this week | evidence). It ranks who to review first; it is not proof of fraud.' });
  bindSel('rWeek', v => S.week = +v, render); bindSel('rStore', v => S.store = v, render); bindSeg('rPrio', v => S.prio = v, render);
};
/* list of people as rows (like the email): ID + restaurant, risk bar, the reason in words; click → expedient */
function peopleRows(b, list) {
  b.innerHTML = `<div class="rows">${list.map(r => { const col = r.prio ? PRIO[r.prio][1] : C.grey;
    return `<a class="row" href="${expedient(r.id)}" style="text-decoration:none;color:inherit" data-tip="<b>${r.id}</b> · open the expedient<br>${esc(r.reasons || '')}">
      <div class="who"><b>${r.id}</b> ${pill(r.prio)}<span>${store(r.loc)} · ${(TREND[r.trend] || ['n/a'])[0]}</span></div>
      <div class="rk" style="color:${col}"><i style="width:${Math.round((r.prob || 0) * 80)}px;background:${col}"></i>${pct(r.prob, 0)}</div>
      <div class="why">${esc((r.reasons || '').split('.')[0])}</div></a>`; }).join('') || '<div class="lock">Nobody on the list for this filter.</div>'}</div>`;
}

/* =================== 1. THIS WEEK: how many to review, who first =================== */
function week() {
  const e = E(S.week), ep = E(S.week - 1), m = Mg(S.week), mp = Mg(S.week - 1), p1 = n(e, 1), p1p = n(ep, 1);
  page();
  const fl = e.filter(r => r.prio === 1 || r.prio === 2), unu = a => a.filter(r => r.prob >= UNU).length;
  strip([{ k: 'Review first (P1)', v: int(p1), s: chg(p1, p1p, { count: true, goodUp: false }) },
    { k: 'Review next (P2)', v: int(n(e, 2)), color: C.amber, s: chg(n(e, 2), n(ep, 2), { count: true, goodUp: false }) },
    { k: 'Are the flagged getting worse? (P1 + P2)', bar: ['rising', 'spike', 'stable', 'falling'].map(t => [TREND[t][0], fl.filter(r => r.trend === t).length, t === 'rising' ? C.red : t === 'spike' ? C.amber : t === 'stable' ? C.grey : C.sand]) },
    { k: 'Managers approving unusually', v: int(unu(m)), s: `2+ of 4 signals high · ${chg(unu(m), unu(mp), { count: true, goodUp: false })}` }], [1, 1, 1.9, 1.1]);
  const [[x1, w1], [x2, w2]] = row([.6, .4]);
  peopleRows(box('Who goes first, and why? · click to open the expedient', x1, TOP, w1, H, 'list'), fl.sort((a, b) => a.prio - b.prio || b.prob - a.prob).slice(0, 8));
  const counts = SCORED.map(i => n(E(i), 1));
  cols(box('Is the review list growing? (P1 per week)', x2, TOP, w2, H, 'bars'), wl, counts, { focus: i => SCORED[i] === S.week, color: (i, f) => f ? C.red : C.grey, L: 30, tips: SCORED.map((w, i) => `<b>${wlabel(W[w])}</b><br>${counts[i]} employees at priority 1`) });
}

/* =================== 2. EMPLOYEES: what puts them on the list, and the list =================== */
function employees() {
  const e = E(S.week), listed = e.filter(r => r.prio && (S.prio === 'all' || String(r.prio) === S.prio));
  const sigCount = Object.keys(SIGN).map(k => [SIGN[k], listed.filter(r => (SIG[r.id + '|' + S.week] || []).some(s => s.ind === k && s.times >= 2)).length]).sort((a, b) => b[1] - a[1]);
  page(K.seg('rPrio', 'Priority', [['all', 'All'], ['1', 'P1'], ['2', 'P2'], ['3', 'P3']], S.prio));
  const ds = K.median(listed.map(r => r.ds)), sds = K.median(listed.map(r => r.sds)), nw = listed.filter(r => !EMP.some(x => x.id === r.id && x.w === S.week - 1 && x.prio)).length;
  strip([{ k: 'Employees on the list', v: int(listed.length), s: `of ${int(e.length)} scored this week` },
    { k: 'Checks they discount (median)', v: pct(ds, 0), color: C.red, s: `their restaurants: ${pct(sds, 0)}` },
    { k: 'New on the list or repeating?', bar: [['New this week', nw, C.red], ['Also listed last week', listed.length - nw, C.grey]] },
    { k: 'Most common signal', v: sigCount[0][1] ? int(sigCount[0][1]) : '0', s: `${sigCount[0][0].toLowerCase()} ≥ 2× usual` }], [1, 1, 1.6, 1.2]);
  const [[x1, w1], [x2, w2]] = row([.36, .64]);
  hbars(box('What puts them on the list?', x1, TOP, w1, H, 'hbars'), sigCount.map(([l, v], i) => [l.replace(' on the same check', ''), v, i === 0 ? C.red : C.grey, `<b>${l}</b><br>${v} listed employees at ≥ 2× their usual`, pct(v / Math.max(listed.length, 1), 0)]), { f: x => int(x), L: 150, R: 70, rh: 46 });
  const b = box(`The list (${listed.length}) · click a row to open the expedient`, x2, TOP, w2, H, 'list');
  const rows = listed.sort((a, b) => a.prio - b.prio || b.prob - a.prob);
  b.innerHTML = `<div class="scroll" style="height:${b.H}px"><table class="tb"><tr><th>Employee</th><th>Restaurant</th><th>Priority</th><th>Discount share</th><th>Store usual</th><th>Trend</th><th>Risk</th></tr>${rows.map(r =>
    `<tr class="click" onclick="location.href='${expedient(r.id)}'" data-tip="${esc(r.reasons || '')}"><td><b>${r.id}</b></td><td>${store(r.loc)}</td><td>${pill(r.prio)}</td><td class="n">${pct(r.ds)}</td><td class="n">${pct(r.sds)}</td><td>${trendTxt(r.trend)}</td><td class="n"><span class="bar" style="width:${Math.round(r.prob * 46)}px;background:${PRIO[r.prio][1]}"></span> ${pct(r.prob, 0)}</td></tr>`).join('')}</table></div>`;
}

/* =================== 3. MANAGERS: who approves unusually, and why =================== */
function managers() {
  const m = Mg(S.week), mp = Mg(S.week - 1), un = m.filter(r => r.prob >= UNU), top = m.slice().sort((a, b) => b.prob - a.prob).slice(0, 10);
  const SG = [['hA', 'Approves many discounts'], ['hS', 'Approves their own'], ['hC', 'Approves for one employee'], ['hV', 'Approves many voids']];
  const why = SG.map(([k, l]) => [l, un.filter(r => r[k] >= .5).length]).sort((a, b) => b[1] - a[1]);
  page();
  strip([{ k: 'Managers approving unusually', v: int(un.length), s: chg(un.length, mp.filter(r => r.prob >= UNU).length, { count: true, goodUp: false }) },
    { k: 'Managers scored', v: int(m.length), s: '10+ approvals this week' },
    { k: 'Approvals made by the unusual ones', bar: [['Unusual managers', sum(un, r => r.uses), C.red], ['Everyone else', sum(m, r => r.uses) - sum(un, r => r.uses), C.grey]] },
    { k: 'Discounts approved', v: money(sum(m, r => r.amt)), s: `${int(sum(m, r => r.uses))} approvals` }], [1, 1, 1.6, 1]);
  const [[x1, w1], [x2, w2]] = row([.6, .4]);
  hbars(box('Which managers approve the most unusually?', x1, TOP, w1, H, 'person'), top.map(r => [`${r.id} · ${store(r.loc)}`, r.prob, r.prob >= UNU ? C.red : C.grey,
    `<b>${r.id}</b> · ${store(r.loc)}<br>${int(r.uses)} approvals (${money(r.amt)}) for ${int(r.emps)} employees<br>Own: ${pct(r.self, 0)} · to one employee: ${pct(r.conc, 0)} · voids: ${K.x2(r.voids)}/100 checks`,
    `${int(r.uses)} approvals · ${pct(r.conc, 0)} to one`]), { f: x => pct(x, 0), L: 170, R: 200, rh: 40, top: true });
  hbars(box('What makes them unusual?', x2, TOP, w2, H, 'alert'), why.map(([l, v], i) => [l, v, i === 0 ? C.red : C.grey, `<b>${l}</b><br>${v} of the ${un.length} unusual managers`, `of ${un.length}`]), { f: x => int(x), L: 170, R: 70, rh: 50 });
}

/* =================== 4. RESTAURANTS: where the flagged are, and who they are =================== */
function restaurants() {
  const all = EMP.filter(r => r.w === S.week && r.prob != null), by = {};
  all.filter(r => r.prio === 1 || r.prio === 2).forEach(r => { by[r.loc] = by[r.loc] || [0, 0]; by[r.loc][r.prio - 1]++; });
  const rank = Object.entries(by).sort((a, b) => (b[1][0] * 3 + b[1][1]) - (a[1][0] * 3 + a[1][1]));
  const focus = S.store !== 'all' ? S.store : (rank[0] || [Object.keys(STORES)[0]])[0];
  page();
  const mine = all.filter(r => String(r.loc) === String(focus)), prev = EMP.filter(r => r.w === S.week - 1 && String(r.loc) === String(focus) && (r.prio === 1 || r.prio === 2)).length, fl = n(mine, 1) + n(mine, 2);
  strip([{ k: 'Restaurants with someone at P1', v: int(rank.filter(d => d[1][0]).length), s: `of ${Object.keys(STORES).length} restaurants` },
    { k: 'Restaurants with P1 or P2', v: int(rank.length), s: 'this week' },
    { k: store(focus), v: `${n(mine, 1)} P1 · ${n(mine, 2)} P2`, color: C.red, s: chg(fl, prev, { count: true, goodUp: false }) },
    { k: `Unusual managers at ${store(focus)}`, v: int(MGR.filter(r => r.w === S.week && String(r.loc) === String(focus) && r.prob >= UNU).length), s: '2+ of 4 signals high' }], [1, 1, 1.2, 1.2]);
  const [[x1, w1], [x2, w2]] = row([.42, .58]);
  const top = rank.slice(0, 14);
  const b = box('Where are the flagged employees?', x1, TOP, w1, H, 'shop'), BH = b.H, rh = Math.min(30, (BH - 18) / top.length), mx = Math.max(...top.map(d => d[1][0] + d[1][1])) || 1, L = 112, bw = b.W - L - 50;
  b.innerHTML = `<svg width="${b.W}" height="${BH}">${top.map(([l, [a, c]], i) => { const y = i * rh, wa = bw * a / mx, wc = bw * c / mx, f = String(l) === String(focus);
    return `<text x="${L - 8}" y="${y + rh / 2 + 4}" font-size="12" text-anchor="end" font-weight="${f ? 700 : 400}" fill="${C.ink}">${store(l)}</text><rect x="${L}" y="${y + rh * .2}" width="${wa}" height="${rh * .6}" fill="${C.red}" data-tip="<b>${store(l)}</b><br>P1: ${a} · P2: ${c}"/><rect x="${L + wa}" y="${y + rh * .2}" width="${wc}" height="${rh * .6}" fill="${C.amber}" data-tip="<b>${store(l)}</b><br>P1: ${a} · P2: ${c}"/><text x="${L + wa + wc + 6}" y="${y + rh / 2 + 4}" font-size="12" font-weight="700" fill="${C.ink}">${a ? `<tspan fill="${C.red}">${a}</tspan> · ` : ''}<tspan fill="${C.amber}">${c}</tspan></text>`; }).join('')}
    <text x="${L}" y="${BH - 4}" font-size="11" fill="${C.muted}"><tspan fill="${C.red}" font-weight="700">■ P1</tspan>   <tspan fill="${C.amber}" font-weight="700">■ P2</tspan></text></svg>`;
  peopleRows(box(`Who is flagged at ${store(focus)}? · click to open the expedient`, x2, TOP, w2, H, 'list'), mine.filter(r => r.prio === 1 || r.prio === 2).sort((a, b) => a.prio - b.prio || b.prob - a.prob));
}

addEventListener('hashchange', () => { const h = K.readHash(); if (h.page && h.page !== S.page) { S.page = h.page; render(); } });
render();
window.__dash = { S, render };
})();
