/* Dashboard 1 · GENERAL — "How is the business doing?"  Four pages: Sales · Discounts · Tips & voids · Restaurants.
   Page grammar (like the team's Power BI and the ECAG reports): a strip of KPI cards on top (the first is the hero; shares
   are drawn as a 100 % bar inside a card instead of a separate chart), then one row of two big visuals. The eye goes
   from the hero (top left) to the main chart (bottom left) to the detail (bottom right).
   Data: data.js (built by shared/build_data.py from the Power BI project's aggregates, anonymized). */
(() => {
'use strict';
const { C, money, int, pct, dshort, wlabel, esc, sum, chg, Y1, TOP, chrome, strip, box, row, sel, bindSel, cols, hbars, lines, heat } = K;
const D = window.DATA, W = D.weeks, STORES = D.stores, store = id => STORES[id] || `Restaurant ${id}`;
const P0 = D.period[0], P1 = D.period[1];
const partial = i => W[i] < P0 || (() => { const e = new Date(W[i] + 'T12:00:00'); e.setDate(e.getDate() + 6); return e.toISOString().slice(0, 10) > P1; })();
const FULL = W.map((_, i) => i).filter(i => !partial(i)), LAST = FULL[FULL.length - 1];
const PAGES = [['sales', 'Sales'], ['discounts', 'Discounts'], ['tips', 'Tips & voids'], ['restaurants', 'Restaurants']];
const h0 = K.readHash();
const S = { page: h0.page || 'sales', week: h0.week != null ? +h0.week : LAST, store: h0.store || 'all' };
const render = () => { K.writeHash(S); ({ sales, discounts, tips, restaurants }[S.page] || sales)(); };
const H = Y1 - TOP;

/* ---------- aggregates ---------- */
const inStore = r => S.store === 'all' || String(r[0]) === S.store;
const agg = rows => ({ sales: sum(rows, r => r[2]), checks: sum(rows, r => r[3]), disc: sum(rows, r => r[4]), dchecks: sum(rows, r => r[5]), tips: sum(rows, r => r[7]), billed: sum(rows, r => r[8]), guests: sum(rows, r => r[9]) });
const week = (i, all) => agg(D.sw.filter(r => r[1] === i && (all || inStore(r))));
const series = f => W.map((_, i) => { const a = week(i); return a.sales ? f(a, i) : null; });
const chainSeries = f => W.map((_, i) => { const a = week(i, true); return a.sales ? f(a) : null; });
const page = () => {
  chrome({ title: 'General', pages: PAGES, page: S.page, onPage: p => { S.page = p; render(); },
    band: sel('gWeek', 'Week (Thu–Wed)', W.map((w, i) => [i, wlabel(w) + (partial(i) ? ' (partial)' : '')]).reverse(), S.week, 220) + sel('gStore', 'Restaurant', [['all', 'All restaurants'], ...Object.entries(STORES)], S.store, 220),
    foot: `Source: applebees_semantic (Databricks) · ${dshort(P0)} – ${dshort(P1)}, 2026 · changes are vs the week of ${wlabel(W[S.week - 1] || W[0])}` });
  bindSel('gWeek', v => S.week = +v, render); bindSel('gStore', v => S.store = v, render);
};
const full = a => a.map((v, i) => partial(i) ? null : v);   // lines skip the partial first/last week
const wl = W.map(dshort), isW = i => i === S.week, faint = i => partial(i);
const door = n => /in.?store|dine/i.test(n) ? 0 : /to.?go|carry|pick/i.test(n) ? 1 : 2;

/* =================== 1. SALES: how much, through which door, and when =================== */
function sales() {
  page();
  const c = week(S.week), p = week(S.week - 1);
  const CH = D.chn.filter(r => inStore(r) && r[1] === S.week), dr = [0, 1, 2].map(k => sum(CH.filter(r => door(D.channels[r[2]]) === k), r => r[3]));
  strip([{ k: 'Gross sales', v: money(c.sales), s: chg(c.sales, p.sales) },
    { k: 'Checks', v: int(c.checks), s: chg(c.checks, p.checks) },
    { k: 'Average check', v: money(c.sales / c.checks, 2), s: chg(c.sales / c.checks, p.sales / p.checks) },
    { k: 'Where the sales come from', bar: [['In-store', dr[0], C.dark], ['To go', dr[1], C.ochre], ['Delivery & online', dr[2], C.sand]] }], [1, 1, 1, 1.7]);
  const [[x1, w1], [x2, w2]] = row([.6, .4]);
  const v = series(a => a.sales);
  cols(box('Sales per week', x1, TOP, w1, H, 'bars'), wl, v, { f: x => money(x), focus: isW, faint, tips: W.map((w, i) => `<b>${wlabel(w)}</b>${partial(i) ? ' (partial week)' : ''}<br>Gross sales ${money(v[i])}<br>${int(week(i).checks)} checks`) });
  const G = Array.from({ length: 7 }, () => Array(14).fill(0));
  D.heat.filter(r => r[0] === S.week && r[2] >= 10).forEach(r => { G[(r[1] + 4) % 7][Math.min(r[2] - 10, 13)] += r[3]; });
  heat(box(`When do we sell?${S.store === 'all' ? '' : ' (whole chain)'}`, x2, TOP, w2, H, 'grid'), G, ['Thu', 'Fri', 'Sat', 'Sun', 'Mon', 'Tue', 'Wed'], Array.from({ length: 14 }, (_, i) => `${(i + 10) % 12 || 12}${i + 10 < 12 ? 'am' : 'pm'}`), { f: x => money(x) + ' in sales', color: C.dark });
}

/* =================== 2. DISCOUNTS: how much, is it normal, which codes =================== */
function discounts() {
  page();
  const c = week(S.week), p = week(S.week - 1), ch = week(S.week, true), r = c.disc / c.sales, rp = p.disc / p.sales, rc = ch.disc / ch.sales;
  const DU = D.du.filter(x => inStore(x) && x[1] === S.week), lvl = l => sum(DU.filter(x => D.codes[x[2]][1].toLowerCase() === l), x => x[4]);
  strip([{ k: 'Given in discounts', v: money(c.disc), s: chg(c.disc, p.disc, { goodUp: false }) },
    { k: 'Share of sales', v: pct(r, 2), color: C.red, s: chg(r, rp, { pts: true, goodUp: false }) },
    S.store === 'all' ? { k: 'Checks with a discount', v: pct(c.dchecks / c.checks), s: chg(c.dchecks / c.checks, p.dchecks / p.checks, { pts: true, goodUp: false }) }
      : { k: 'Chain share of sales', v: pct(rc, 2), s: r > rc ? 'this restaurant is above' : 'this restaurant is below' },
    { k: 'Discount on the whole check or on one item', bar: [['Whole check', lvl('check'), C.dark], ['One item', lvl('item'), C.ochre]] }], [1, 1, 1, 1.7]);
  const [[x1, w1], [x2, w2]] = row([.56, .44]);
  const rate = full(series(a => a.disc / a.sales)), chain = full(chainSeries(a => a.disc / a.sales));
  lines(box('Share of sales given in discounts, week by week', x1, TOP, w1, H, 'trend'), wl,
    S.store === 'all' ? [['Chain', C.red, rate]] : [[store(S.store), C.red, rate], ['Chain', C.grey, chain, { dash: 1, w: 2 }]], { f: x => pct(x, 1), mark: S.week, R: 130 });
  const codes = D.codes.map((cd, k) => { const u = DU.filter(x => x[2] === k); return [cd[0], sum(u, x => x[4]), cd[1], sum(u, x => x[3])]; }).filter(d => d[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, 10);
  hbars(box('Which codes cost the most?', x2, TOP, w2, H, 'hbars'), codes.map(([n, v, lv, u], i) => [n, v, i < 3 ? C.red : C.grey, `<b>${esc(n)}</b> · ${lv === 'check' ? 'whole check' : 'one item'}<br>${money(v)} · ${int(u)} uses`, pct(v / c.disc, 0)]), { f: x => money(x), L: 110, R: 110, rh: 38 });
}

/* =================== 3. TIPS & VOIDS: do guests tip, and why items are voided =================== */
function tips() {
  page();
  const c = week(S.week), p = week(S.week - 1), tr = c.tips / c.billed, tp = p.tips / p.billed;
  const V = D.vw.filter(r => inStore(r) && r[1] === S.week), Vp = D.vw.filter(r => inStore(r) && r[1] === S.week - 1), nv = sum(V, r => r[4]);
  const PW = D.pw.filter(r => inStore(r) && r[1] === S.week), out = k => sum(PW.filter(r => k(D.tipo[r[2]])), r => r[3]);
  const isSelf = k => /self|same/i.test(D.vapp[k]), self = sum(V.filter(r => isSelf(r[3])), r => r[4]);
  const T = D.tipo, has = re => t => re.test(t);
  strip([{ k: 'Card tip rate', v: pct(tr), s: chg(tr, tp, { pts: true }) },
    { k: 'How guests paid and tipped', bar: [['Card, tip left', out(has(/tip left/i)), C.dark], ['Card, no tip', out(has(/no tip/i)), C.red], ['Cash', out(has(/cash/i)), C.sand], ['Delivery / other', out(has(/delivery|other/i)), C.grey]] },
    { k: 'Items voided', v: int(nv), s: chg(nv, sum(Vp, r => r[4]), { goodUp: false }) },
    { k: 'Voids approved by the same person', v: pct(self / nv, 0), color: C.red, s: `${int(self)} of ${int(nv)} voids` }], [1, 2, 1, 1.1]);
  const [[x1, w1], [x2, w2]] = row([.55, .45]);
  const tv = full(series(a => a.billed ? a.tips / a.billed : null)), tvals = tv.filter(v => v != null);
  lines(box('Card tip rate, week by week', x1, TOP, w1, H, 'trend'), wl, [['Tip rate', C.dark, tv]], { f: x => pct(x, 1), mark: S.week, min: Math.floor(Math.min(...tvals) * 100 - 1) / 100, max: Math.ceil(Math.max(...tvals) * 100 + 1) / 100, R: 120 });
  const top = D.vcat.map((n, k) => { const u = V.filter(r => r[2] === k); return [n, sum(u, r => r[4]), sum(u, r => r[5]), sum(u.filter(r => isSelf(r[3])), r => r[4])]; }).filter(d => d[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, 10);
  hbars(box('Why were items voided?', x2, TOP, w2, H, 'hbars'), top.map(([n, v, a, s], i) => [n, v, i === 0 ? C.red : C.grey, `<b>${esc(n)}</b><br>${int(v)} voids · ${money(a)}<br>${pct(s / v, 0)} approved by the same person`, money(a)]), { f: x => int(x), L: 110, R: 110, rh: 38 });
}

/* =================== 4. RESTAURANTS: who is out of line, and is it every week =================== */
function restaurants() {
  page();
  const rows = Object.keys(STORES).map(id => { const a = agg(D.sw.filter(r => String(r[0]) === id && r[1] === S.week)); return [id, a.sales ? a.disc / a.sales : null, a.sales, a.disc]; }).filter(d => d[2] > 0).sort((a, b) => b[1] - a[1]);
  const ch = week(S.week, true), rc = ch.disc / ch.sales, thr = rc * 1.5, out = rows.filter(d => d[1] > thr);
  const focus = S.store !== 'all' && rows.find(d => d[0] === S.store) ? S.store : rows[0][0], me = rows.find(d => d[0] === focus), rank = rows.findIndex(d => d[0] === focus) + 1;
  strip([{ k: 'Restaurants out of line', v: `${out.length} of ${rows.length}`, s: `discount more than 1.5× the chain` },
    { k: 'Chain share of sales in discounts', v: pct(rc, 2), s: `out of line = above ${pct(thr, 2)}` },
    { k: 'Who gave the discounts', bar: [['Out-of-line restaurants', sum(out, d => d[3]), C.red], ['Everyone else', ch.disc - sum(out, d => d[3]), C.grey]] },
    { k: store(focus), v: `#${rank} of ${rows.length}`, color: C.red, s: `${pct(me[1], 2)} of its sales in discounts` }], [1, 1, 1.5, 1]);
  const [[x1, w1], [x2, w2]] = row([.42, .58]);
  const top = rows.slice(0, 13); if (!top.find(d => d[0] === focus)) top[12] = me;
  hbars(box('Which restaurants discount the most?', x1, TOP, w1, H, 'shop'), top.map(([id, v, s]) => [store(id), v, id === focus ? C.dark : v > thr ? C.red : C.grey, `<b>${store(id)}</b><br>${pct(v, 2)} of ${money(s)} sales<br>Rank ${rows.findIndex(d => d[0] === id) + 1} of ${rows.length}`]), { f: x => pct(x, 2), L: 110, R: 60, rh: 32, ref: rc, refLab: 'chain', top: true });
  const mine = full(W.map((_, i) => { const a = agg(D.sw.filter(r => String(r[0]) === focus && r[1] === i)); return a.sales ? a.disc / a.sales : null; }));
  lines(box(`Is ${store(focus)} out of line every week?`, x2, TOP, w2, H, 'trend'), wl, [[store(focus), C.dark, mine], ['Out-of-line line', C.red, full(chainSeries(a => a.disc / a.sales * 1.5)), { dash: 1, w: 1.6 }], ['Chain', C.grey, full(chainSeries(a => a.disc / a.sales)), { dash: 1, w: 2 }]], { f: x => pct(x, 1), mark: S.week, R: 160 });
}

addEventListener('hashchange', () => { const h = K.readHash(); if (h.page && h.page !== S.page) { S.page = h.page; render(); } });
render();
window.__dash = { S, render };
})();
