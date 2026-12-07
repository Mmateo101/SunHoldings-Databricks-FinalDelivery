/* SUN HOLDINGS FRAUD ANALYSIS — scenes. Every number comes from data.json (global D). */
const SC = []; function SCENE(o) { SC.push(o); return o; }
const has = v => v !== null && v !== undefined && !(typeof v === 'number' && isNaN(v));
const F = {
  money(v) { if (!has(v)) return '—'; const a = Math.abs(v); if (a >= 1e6) return '$' + (v / 1e6).toFixed(1) + 'M'; if (a >= 1e5) return '$' + Math.round(v / 1e3) + 'K'; if (a >= 1e4) return '$' + Math.round(v / 1e3) + 'K'; if (a >= 1e3) return '$' + (v / 1e3).toFixed(1).replace(/\.0$/, '') + 'K'; return '$' + Math.round(v); },
  count(v) { if (!has(v)) return '—'; if (v >= 1e6) return (v / 1e6).toFixed(1) + 'M'; if (v >= 1e5) return Math.round(v / 1e3) + 'K'; if (v >= 1e4) return (v / 1e3).toFixed(1).replace(/\.0$/, '') + 'K'; return Math.round(v).toLocaleString('en-US'); },
  full(v) { return has(v) ? Math.round(v).toLocaleString('en-US') : '—'; },
  pct(v, d = 1) { return has(v) ? (v * 100).toFixed(d).replace(/\.0$/, '') + '%' : '—'; },
  x(v) { return has(v) ? v.toFixed(1) + '×' : '—'; },
  pts(v) { return has(v) ? '+' + Math.round(v * 100) + ' pts' : '—'; },
  p(v) { if (!has(v)) return '—'; const n = Math.pow(10, Math.floor(-Math.log10(v))); const w = n >= 1e9 ? (n / 1e9) + ' billion' : n >= 1e6 ? (n / 1e6) + ' million' : n.toLocaleString('en-US'); return `p < 1 in ${w}`; },
  date(s) { const d = new Date(s + 'T12:00:00'); return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); }
};
function wrap(text, n) { const out = []; let line = ''; String(text).split(' ').forEach(w => { if ((line + ' ' + w).trim().length > n) { if (line) out.push(line); line = w; } else line = (line + ' ' + w).trim(); }); if (line) out.push(line); return out; }
function TxLines(x, y, lines, size, lh, fill, font, o = {}) { return lines.map((l, i) => Tx(x, y + i * lh, l, size, fill, font, o)).join(''); }
const panelSvg = (w, h, inner, dark) => `<svg viewBox="0 0 ${w} ${h}">${dark ? R(0, 0, w, h, C.night) : ''}${inner}</svg>`;
const capsT = (x, y, s, col = C.red, size = 20, o = {}) => Tx(x, y, s, size, col, 'body', { letter_spacing: size * .22, ...o });

const STAKEHOLDERS = ['Store managers', 'Regional managers', 'Upper management', 'Auditors & BI'];
const MGR_SIGNALS = [['Approvals per check', 1], ['Self-approval', 1], ['Approvals to one employee', 1], ['Approved voids', 1]];   // manager_risk_week.py

/* ============ 1. COVER ============ */
SCENE({
  id: 'cover', rain: 1, caps: [null],
  build(r) {
    this.bg = BG(r, placeStreet());
    const ttl = (s) => s.split('').map(c => `<span class="ch">${c === ' ' ? '&nbsp;' : c}</span>`).join('');
    this.title = mk(r, 1040, 470, `<div style="font:700 19px var(--body);letter-spacing:.32em;color:var(--lamp);margin-bottom:18px">SUN HOLDINGS × DATABRICKS × TEC · DESAFÍO 1</div>
      <div class="tt" style="font:400 170px/.9 var(--title);font-style:italic;color:var(--paper);text-shadow:8px 8px 0 #0D0F17">${ttl('Sun Holdings')}<br>${ttl('Fraud Analysis')}</div>`);
    this.file = mk(r, 760, 400, teamFolder('TEAM', false));
  },
  reset() { gsap.set(this.bg.querySelector('.signOuter'), { opacity: .06 }); gsap.set(this.bg.querySelectorAll('.winGlow,.winGlow2'), { opacity: .25 }); gsap.set(this.bg.querySelector('.lampGlow'), { opacity: .3 }); },
  go(k, tl) {
    const sign = this.bg.querySelector('.signOuter');
    tl.to('#flash', { opacity: .28, duration: .08 }, .1).to('#flash', { opacity: 0, duration: .5 }, .18);
    tl.to(this.bg.querySelector('.lampGlow'), { keyframes: [{ opacity: 1, duration: .06 }, { opacity: .3, duration: .1 }, { opacity: 1, duration: .08 }] }, .3);
    tl.to(sign, { keyframes: [{ opacity: .9, duration: .06 }, { opacity: .1, duration: .12 }, { opacity: 1, duration: .06 }, { opacity: .3, duration: .2 }, { opacity: 1, duration: .1 }] }, .7);
    tl.to(this.bg.querySelectorAll('.winGlow,.winGlow2'), { opacity: 1, duration: 1.2 }, 1.0);
    const entering = !this.title._on;
    put(this.title, tl, 90, 70, 1040, { from: 'none', at: .9, rin: 0 });
    if (entering) tl.fromTo(this.title.querySelectorAll('.ch'), { y: 60, opacity: 0, rotation: 10 }, { y: 0, opacity: 1, rotation: 0, stagger: .045, duration: .7, ease: 'back.out(2)' }, 1.0)
      ;
    put(this.file, tl, 80, 620, 760, { from: 'up', at: 1.9, rot: -2.5 });
  }
});
function teamFolder(tab, open) {
  const m = D.meta;
  return `<div style="position:relative;width:760px;height:400px">${svg(760, 400, folder(760, 400, { tab, tw: 290 }), { style: 'position:absolute;inset:0;width:100%;height:100%' })}
    <div style="position:absolute;left:62px;top:80px;color:var(--ink)">
      <div style="font:400 50px var(--title);font-style:italic">Team ${esc(m.team)}</div>
      <div style="font:500 25px/1.5 var(--body);margin-top:6px">${m.names.map(esc).join('<br>')}</div>
      <div style="display:flex;gap:34px;align-items:center;margin-top:22px">
        <img src="img/sun_holdings.png" style="height:46px;filter:brightness(0)"><img src="img/databricks.png" style="height:56px;filter:brightness(0)"><img src="img/tec.png" style="height:58px;filter:brightness(0)">
      </div></div>
    ${svg(760, 400, open ? stamp(600, 300, 'CASE OPEN', C.red, -10, 44) : stamp(610, 110, "APPLEBEE'S", C.red, 9, 30), { style: 'position:absolute;inset:0;width:100%;height:100%' })}</div>`;
}

/* ============ 2. OUR GOAL — who it is for ============ */
SCENE({
  id: 'desk', rain: 0, caps: ['Our goal', 'Who is it for?'],
  build(r) {
    this.bg = BG(r, placeDesk());
    const q = 'Help Sun Holdings’ stakeholders <m>identify the employees whose behaviour may signal discount fraud</m>, by comparing every employee <m>against themselves</m> and <m>against their peers</m>, week after week.';
    const chars = q.replace(/<m>|<\/m>/g, '\u0001').split('\u0001').map(seg => seg.split('').map(c => `<span class="k">${esc(c)}</span>`).join('')).map((seg, i) => i % 2 ? `<mark>${seg}</mark>` : seg).join('');
    this.q = mk(r, 1240, 520, `<div class="sheet" style="width:1240px;height:520px;padding:44px 58px">${svg(1124, 60, capsT(0, 22, 'OUR GOAL', C.red, 20) + L('M0 40 H1124', C.ink, 2, { opacity: .3 }), { style: 'width:1124px;height:60px;display:block' })}<div class="typed" style="font-size:54px">${chars}</div></div>`);
    const who = STAKEHOLDERS, ic = ['store', 'region', 'upper', 'audit'];
    let rs = R(10, 10, 1180, 330, C.ink, { opacity: .45 }) + R(0, 0, 1180, 330, C.paper, INK) + R(0, 0, 1180, 64, C.paper2, INK);
    rs += capsT(30, 42, 'STAKEHOLDERS', C.red, 22) + Tx(300, 44, 'each one sees what they need', 36, C.ink, 'hand');
    who.forEach((w, i) => { const x = 30 + i * 285;
      rs += R(x, 90, 265, 210, 'none', { stroke: C.ink, stroke_width: 3, stroke_dasharray: '8 6' }) + mugIcon(ic[i], x + 70, 160, 1.5) + TxLines(x + 20, 240, wrap(w, 12), 30, 34, C.ink, 'body') + G(L(`M${x + 200} 140 l16 18 l30 -40`, C.red, 7), { class: 'chk' }); });
    this.route = mk(r, 1180, 330, svg(1180, 330, rs));
  },
  go(k, tl) {
    const e = !this.q._on;
    if (k === 0) put(this.q, tl, 340, 250, 1240, { from: 'up', rot: -1 }); else put(this.q, tl, 400, 150, 1120, { rot: -1 });
    if (e) tl.fromTo(this.q.querySelectorAll('.k'), { opacity: 0 }, { opacity: 1, duration: .01, stagger: .014 }, .7);
    if (k >= 1) { const ee = !this.route._on; put(this.route, tl, 370, 700, 1180, { from: 'up', rot: -.6, at: .3 }); if (ee) tl.fromTo(this.route.querySelectorAll('.chk'), { opacity: 0, scale: .3, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, stagger: .25, duration: .4, ease: 'back.out(3)' }, 1.1); }
    else hide(this.route, tl);
  }
});

/* ============ 6. THE METRICS — the corkboard ============ */
SCENE({
  id: 'metrics', rain: 0, caps: ['The measures', 'The measures'],
  build(r) {
    this.bg = BG(r, placeCork());
    const card = (name, hot) => { let s = indexCard(400, 240, { top: 60 }) + pin(200, 20, hot ? C.red : C.slate) + TxLines(200, 140, wrap(name, 16), 52, 54, C.ink, 'title', { text_anchor: 'middle' }); if (hot) s += Pa('M360 212 l14 -24 l14 24z', C.red) + R(0, 0, 400, 240, 'none', { stroke: C.red, stroke_width: 5 }); return mk(r, 410, 250, svg(410, 250, s)); };
    this.emp = D.metrics.employee.map(([n, h]) => card(n, h)); this.man = MGR_SIGNALS.map(([n, h]) => card(n, h));
    this.hE = mk(r, 700, 70, `<div class="note" style="color:var(--paper);font-size:58px">${D.metrics.employee.length} employee signals</div>`);
    this.hM = mk(r, 700, 70, `<div class="note" style="color:var(--paper);font-size:58px">${MGR_SIGNALS.length} manager signals</div>`);
    this.leg = mk(r, 640, 110, svg(640, 110, pin(26, 34, C.red) + Tx(54, 46, 'red pin: fraud shows up as', 40, C.lamp, 'hand') + Tx(54, 92, 'a HIGH value', 40, C.lamp, 'hand')));
  },
  go(k, tl) {
    if (k === 0) {
      put(this.hE, tl, 120, 180, 700, { from: 'left' });
      this.emp.forEach((c, i) => put(c, tl, 120 + (i % 4) * 430, 270 + Math.floor(i / 4) * 300, 400, { from: 'up', rot: ((i * 7) % 5) - 2, at: .1 + i * .08 }));
      this.man.forEach(c => hide(c, tl)); hide(this.hM, tl);
      put(this.leg, tl, 120, 880, 640, { from: 'left', at: .9 });
    } else {
      put(this.hE, tl, 90, 170, 600);
      this.emp.forEach((c, i) => put(c, tl, 90 + (i % 2) * 340, 240 + Math.floor(i / 2) * 195, 310, { rot: ((i * 7) % 5) - 2 }));
      put(this.hM, tl, 930, 170, 700, { from: 'right', at: .3 });
      const mp = [[930, 250], [1400, 250], [930, 520], [1400, 520]];
      this.man.forEach((c, i) => put(c, tl, mp[i][0], mp[i][1], 400, { from: 'up', rot: ((i * 5) % 5) - 2, at: .4 + i * .1 }));
      put(this.leg, tl, 1390, 830, 500);
    }
  }
});

/* ============ 4. THE BAYESIAN NETWORK — where every measure enters ============ */
const BN_SIGNALS = ['Discount frequency', 'Cash on discounted checks', 'No tip on discounted cards', 'Full comps', 'Discount + void', 'Voids'];   // Phase 3 network, a = 0.5 each, π = 3 %
SCENE({
  id: 'models', rain: 0, caps: ['Bayesian Network', 'Bayesian Network', 'Bayesian Network', 'Bayesian Network · the result', 'This week remembers last week', 'Against their own past'],
  build(r) {
    this.bg = BG(r, placeCork({ dark: true, seed: 4 }));
    /* Bayes' rule, big, as a real fraction. Each term gets explained on its own click. */
    const SW = 1780, SH = 520, SX = 70, SY = 165, FT = 'title';
    let f = Tx(40, 300, 'P(fraud | data)', 80, C.ink, FT) + Tx(585, 300, '=', 80, C.ink, FT);
    f += Tx(665, 232, 'P(fraud)', 80, C.ink, FT) + Tx(950, 232, '·', 80, C.ink, FT) + Tx(1000, 232, 'Π P(measureᵢ | fraud)', 80, C.ink, FT);
    f += L('M650 272 H1720', C.ink, 5) + Tx(1185, 380, 'P(data)', 80, C.ink, FT, { text_anchor: 'middle' });
    f += G(R(648, 150, 290, 110, 'none', { stroke: C.red, stroke_width: 6, rx: 10 }) + Tx(793, 120, 'we chose it: 3 %', 40, C.red, 'hand', { text_anchor: 'middle' }), { class: 'hp' });
    f += G(R(985, 150, 735, 110, 'none', { stroke: C.red, stroke_width: 6, rx: 10 }) + Tx(1352, 120, 'the data enters here', 40, C.red, 'hand', { text_anchor: 'middle' }) +
      L('M1640 262 V520', C.red, 5, { stroke_dasharray: '12 10' }), { class: 'hl' });
    this.sheet = mk(r, SW, SH, `<div class="sheet" style="width:${SW}px;height:${SH}px">${svg(SW, SH, f)}</div>`);
    /* the measures: one card each, all tied to the data term */
    let c = ''; const PX = SX + 1640, PY = SY + SH;
    BN_SIGNALS.forEach((n, i) => { const x = 150 + i * 250, y = 820; c += redString(x + 115, y + 12, PX, PY, 20, { pathLength: 1, stroke_dasharray: 1, class: 'bs', w: 5 });
      c += TR(x, y, 1, indexCard(230, 150, { lines: false }) + pin(115, 12, C.red) + TxLines(115, wrap(n, 13).length > 1 ? 70 : 90, wrap(n, 13), 30, 33, C.ink, 'title', { text_anchor: 'middle' })); });
    c += pin(PX, PY, C.red);
    this.cards = mk(r, 1920, 1080, svg(1920, 1080, c));
    /* the prior: one card */
    this.prior = mk(r, 420, 260, svg(430, 270, indexCard(420, 260, { lines: false }) + pin(210, 14, C.red) + Tx(210, 150, '3 %', 110, C.red, 'num', { text_anchor: 'middle' }) + Tx(210, 215, 'how common fraud is', 34, C.ink, 'hand', { text_anchor: 'middle' })));
    /* Markov: last week's result is this week's prior */
    const Mo = D.model;
    let m = R(0, 0, 1500, 380, C.night) + Tx(40, 70, 'Markov chain: this week remembers last week', 50, C.paper, 'title');
    const page = (x, t, v) => R(x, 110, 300, 220, C.paper, INK) + R(x, 110, 300, 52, C.red) + Tx(x + 150, 148, t, 28, C.paper, 'body', { text_anchor: 'middle', letter_spacing: 3 }) + Tx(x + 150, 258, v, 54, C.ink, 'num', { text_anchor: 'middle' });
    m += page(40, 'LAST WEEK', 'P = 60%') + L('M360 220 H470', C.lamp, 8) + Pa('M466 204 L496 220 L466 236Z', C.lamp) + page(510, 'THIS WEEK', 'π = 32.5%');
    m += Tx(860, 170, `π this week = ${F.pct(Mo.p_stay)} × P(last week)`, 36, C.lamp, 'num') + Tx(1035, 220, `+ ${F.pct(Mo.p_start)} × (1 − P(last week))`, 36, C.lamp, 'num');
    m += TxLines(860, 285, [`once in a violation, ${F.pct(Mo.p_stay)} stay the next week;`, `from normal, ${F.pct(Mo.p_start)} start. Example: 60% → 32.5%`], 30, 34, C.paper, 'hand');
    this.markov = mk(r, 1500, 380, `<div class="panel dark" style="width:1500px;height:380px">${panelSvg(1500, 380, m, true)}</div>`);
    /* against their own past: the trend */
    const stc = (D.early && D.early.status_counts) || {};
    let t = capsT(40, 60, 'EACH MEASURE VS. THEIR OWN EARLIER WEEKS', C.ink, 22) + Tx(40, 110, 'time series → trend', 40, C.red, 'hand');
    [['RISING', C.red, stc.rising], ['SPIKE', C.ink, stc.spike], ['STABLE', C.slate, stc.stable], ['FALLING', C.slate, stc.falling]].forEach(([w, col, n], i) => { t += G(stamp(150 + i * 300, 210, w, col, -6 + i * 4, 40) + (has(n) ? Tx(150 + i * 300, 280, F.full(n) + ' employee-weeks', 22, col, 'num', { text_anchor: 'middle' }) : ''), { class: 'stp' }); });
    t += Tx(40, 345, 'P1 HIGH', 30, C.red, 'body', { letter_spacing: 3 }) + Tx(250, 345, 'top 5% of the week + rising or spike', 30, C.ink, 'body');
    t += Tx(40, 395, 'P2 MEDIUM', 30, C.lamp2, 'body', { letter_spacing: 3 }) + Tx(250, 395, 'top 5% but stable, or rising', 30, C.ink, 'body');
    t += Tx(40, 445, 'P3 LOW', 30, C.slate, 'body', { letter_spacing: 3 }) + Tx(250, 445, 'top 5–10%, or a one-week spike', 30, C.ink, 'body');
    this.trend = mk(r, 1240, 480, `<div class="panel" style="width:1240px;height:480px">${panelSvg(1240, 480, t)}</div>`);
    /* the result: after the data, each employee has their own number */
    const Rz = D.model.result, rc = (big, small, col) => indexCard(400, 230, { lines: false }) + pin(200, 14, col) + Tx(200, 130, big, 96, col, 'num', { text_anchor: 'middle' }) + Tx(200, 195, small, 32, C.ink, 'hand', { text_anchor: 'middle' });
    this.result = [rc(F.pct(Rz.median), 'the typical employee', C.slate), rc(String(Rz.over50), `employees above 50%`, C.red), rc(F.pct(Rz.max), 'the highest', C.red)].map(g => mk(r, 410, 240, svg(410, 240, g)));
  },
  go(k, tl) {
    if (k <= 3) put(this.sheet, tl, 70, 165, 1780, { from: 'up', rot: 0, rin: 0 }); else put(this.sheet, tl, 210, 150, 1000, { rot: -1 });
    tl.to(this.sheet.querySelectorAll('.hp'), { opacity: k === 1 ? 1 : 0, duration: .4 }, .2);
    tl.to(this.sheet.querySelectorAll('.hl'), { opacity: k === 2 ? 1 : 0, duration: .4 }, .2);
    if (k === 1) put(this.prior, tl, 640, 740, 420, { from: 'up', rot: -2, at: .3 }); else hide(this.prior, tl);
    if (k === 2) { const e = !this.cards._on; put(this.cards, tl, 0, 0, 1920, { from: 'none', rin: 0, at: .2 }); if (e) tl.fromTo(this.cards.querySelectorAll('.bs'), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .8, stagger: .1 }, .6); }
    else hide(this.cards, tl);
    this.result.forEach((el, i) => k === 3 ? put(el, tl, 210 + i * 520, 760, 400, { from: 'up', rot: [-2, 1, -1][i], at: .2 + i * .15 }) : hide(el, tl));
    if (k >= 4) put(this.markov, tl, 300, k === 4 ? 560 : 535, k === 4 ? 1500 : 1000, { from: 'up', rot: .5, at: .3 }); else hide(this.markov, tl);
    if (k >= 5) { const ee = !this.trend._on; put(this.trend, tl, 830, 520, 1050, { from: 'right', rot: -.5, at: .3 }); put(this.markov, tl, 40, 620, 680, { rot: 1 }); if (ee) tl.fromTo(this.trend.querySelectorAll('.stp'), { opacity: 0, scale: 1.6, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, stagger: .18, duration: .35, ease: 'power4.in' }, 1); }
    else hide(this.trend, tl);
  },
  reset() { gsap.set(this.sheet.querySelectorAll('.hp,.hl'), { opacity: 0 }); }
});

/* ============ TOURS are in tour.js ============ */
/* ============ 5. TABLES — the final tables, one sheet per reader, in a folder ============ */
const TABLE_SHEETS = [['regional', 'REGIONAL MANAGERS', 'their restaurants, ranked'], ['upper', 'UPPER MANAGEMENT', 'every restaurant'], ['bi', 'AUDITORS & BI', 'every column']];
SCENE({
  id: 'tables', rain: 0, caps: ['Tables · regional managers', 'Tables · upper management', 'Tables · auditors & BI'],
  build(r) {
    this.bg = BG(r, placeDesk());
    const cell = (c, v) => { if (v === null || v === undefined || v === '') return '<td class="nul">null</td>';
      if (c === 'priority') return `<td><b class="pp p${v}">P${v}</b></td>`;
      if (typeof v === 'number') return `<td class="n">${['sales', 'discount_amount'].includes(c) ? v.toLocaleString('en-US') : v}</td>`;
      return `<td>${esc(v)}</td>`; };
    this.sheets = TABLE_SHEETS.map(([k, tab, sub], i) => { const T = D.tables[k];
      const head = T.cols.map(c => `<th>${c}</th>`).join('');
      return mk(r, 1560, 720, `<div class="tsheet t${k}"><div class="ttab2" style="left:${30 + i * 400}px"><b>${tab}</b></div><div class="tpage"><div class="tmeta"><span>${esc(T.table)}</span><span>${T.rows.length} rows · ${sub}</span></div><table class="dbt"><thead><tr><th class="rn"></th>${head}</tr></thead><tbody>${T.rows.map((row, ri) => `<tr><td class="rn">${ri + 1}</td>${row.map((v, j) => cell(T.cols[j], v)).join('')}</tr>`).join('')}</tbody></table></div></div>`); });
    this.note = mk(r, 520, 90, `<div class="note" style="color:var(--lamp);font-size:56px">every week, a review list</div>`);
  },
  go(k, tl) {
    this.sheets.forEach((el, i) => { el.classList.toggle('on', i === k); tl.set(el, { zIndex: i === k ? 5 : 3 - Math.abs(i - k) }, 0); put(el, tl, 180, 215, 1560, { from: 'up', rot: i === k ? 0 : (i - k) * .6, at: i * .12 }); });
    tl.fromTo(this.sheets[k].querySelector('.tpage'), { y: 30 }, { y: 0, duration: .5, ease: 'power2.out' }, .1);
    put(this.note, tl, 1300, 990, 520, { from: 'right', rot: -3, at: .8 });
  }
});

/* ============ 13. CLOSE — the case stays open ============ */
SCENE({
  id: 'end', rain: 1, caps: [null],
  build(r) {
    this.bg = BG(r, placeStreet({ seed: 7 }));
    this.title = mk(r, 1040, 420, `<div style="font:400 196px/.86 var(--title);font-style:italic;color:var(--paper);text-shadow:8px 8px 0 #0D0F17">Case open:<br><span style="color:var(--lamp)">questions?</span></div>`);
    this.file = mk(r, 760, 400, teamFolder('TEAM', true));
  },
  reset() { gsap.set(this.bg.querySelector('.cloudA'), { x: 0 }); },
  go(k, tl) {
    put(this.title, tl, 90, 110, 1040, { from: 'left', rin: 0 });
    put(this.file, tl, 80, 620, 760, { from: 'up', rot: -2.5, at: .5 });
    tl.to(RAIN, { target: 0, duration: .01 }, 1.2);
    tl.to(this.bg.querySelector('.cloudA'), { x: 420, duration: 4, ease: 'power1.inOut' }, .6);
  }
});
