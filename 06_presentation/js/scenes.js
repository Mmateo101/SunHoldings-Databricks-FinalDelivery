/* THE DISCOUNT CASE — scenes. Every number comes from data.json (global D). */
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

const MGR_SIGNALS = [['Approvals per check', 1], ['Self-approval', 1], ['Approvals to one employee', 1], ['Approved voids', 1]];   // manager_risk_week.py

/* ============ 1. COVER ============ */
SCENE({
  id: 'cover', rain: 1, caps: [null],
  build(r) {
    this.bg = BG(r, placeStreet());
    const ttl = (s) => s.split('').map(c => `<span class="ch">${c === ' ' ? '&nbsp;' : c}</span>`).join('');
    this.title = mk(r, 1040, 470, `<div style="font:700 19px var(--body);letter-spacing:.32em;color:var(--lamp);margin-bottom:18px">SUN HOLDINGS × DATABRICKS × TEC · DESAFÍO 1</div>
      <div class="tt" style="font:400 196px/.86 var(--title);font-style:italic;color:var(--paper);text-shadow:8px 8px 0 #0D0F17">${ttl('The Discount')}<br>${ttl('Case')}</div>
      <div class="st" style="font:700 50px var(--hand);color:var(--lamp);margin-top:16px;transform:rotate(-1.5deg)">Catching discount fraud before it grows</div>`);
    this.file = mk(r, 760, 400, teamFolder('CASE FILE · TEAM', false));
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
      .fromTo(this.title.querySelector('.st'), { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: .8 }, 1.8);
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
    ${svg(760, 400, open ? stamp(600, 300, 'CASE OPEN', C.red, -10, 44) : stamp(610, 110, 'CONFIDENTIAL', C.red, 9, 26), { style: 'position:absolute;inset:0;width:100%;height:100%' })}</div>`;
}

/* ============ 2. THE PROBLEM — the detective's desk ============ */
SCENE({
  id: 'desk', rain: 0, caps: () => [`Where did ${F.money(D.headline.discounts)} go?`, 'Our goal', 'Who needs to know?'],
  build(r) {
    const h = D.headline; this.bg = BG(r, placeDesk());
    const W = 916, red = Math.max(10, W * h.discounts / h.sales);
    let s = folder(1100, 700, { tab: 'CASE 01 · DISCOUNTS', tw: 330 });
    s += capsT(84, 140, 'GIVEN AWAY IN DISCOUNTS', C.red, 22);
    s += Tx(70, 330, F.money(h.discounts), 230, C.red, 'num', { class: 'bigN', letter_spacing: -6 });
    s += Tx(86, 400, `out of ${F.money(h.sales)} in sales`, 40, C.ink, 'body', { w: 500 });
    s += R(84, 432, W, 60, C.paper2, { stroke: C.ink, stroke_width: 4 });
    for (let x = 84 + 30; x < 84 + W - red; x += 30) s += L(`M${x} 436 V488`, C.ink, 1.5, { opacity: .25 });
    s += G(R(84 + W - red, 432, red, 60, C.red, { stroke: C.ink, stroke_width: 4 }), { class: 'sliver' });
    s += Tx(84 + W - red - 18, 532, `discounts: ${F.pct(h.discounts / h.sales)} of sales`, 32, C.red, 'hand', { text_anchor: 'end' }) + L(`M${84 + W - red - 10} 512 Q${84 + W - red + 4} 506 ${84 + W - red / 2} 496`, C.red, 3);
    [[h.days, 'DAYS'], [h.stores, 'RESTAURANTS'], [F.count(h.checks), 'CHECKS']].forEach(([v, l], i) => { s += Tx(90 + i * 330, 630, String(v), 64, C.ink, 'num') + capsT(92 + i * 330, 658, l, C.slate, 17); });
    s += L('M1000 30 V120 Q1000 140 1020 140 Q1040 140 1040 120 V50', C.slate, 7) + stamp(900, 190, 'OPEN', C.red, 12, 46);
    this.caseF = mk(r, 1100, 700, svg(1100, 700, s));
    const q = 'Show every stakeholder <m>how their business is doing</m> and <m>which employees to review first</m>, measured with the signals we read as discount fraud.';
    const chars = q.replace(/<m>|<\/m>/g, '\u0001').split('\u0001').map((seg, i) => seg.split('').map(c => `<span class="k">${esc(c)}</span>`).join('')).map((seg, i) => i % 2 ? `<mark>${seg}</mark>` : seg).join('');
    this.q = mk(r, 900, 600, `<div class="sheet" style="width:900px;height:600px;padding:44px 52px">${svg(900, 60, capsT(0, 22, 'OUR GOAL', C.red, 20) + L('M0 40 H796', C.ink, 2, { opacity: .3 }), { style: 'width:796px;height:60px;display:block' })}<div class="typed" style="font-size:50px">${chars}</div></div>`);
    const who = D.solution.rows, ic = ['store', 'region', 'upper', 'audit'];
    let rs = R(10, 10, 1180, 330, C.ink, { opacity: .45 }) + R(0, 0, 1180, 330, C.paper, INK) + R(0, 0, 1180, 64, C.paper2, INK);
    rs += capsT(30, 42, 'ROUTE TO', C.red, 22) + Tx(240, 44, 'the stakeholders', 36, C.ink, 'hand');
    who.forEach((w, i) => {
      const x = 30 + i * 285;
      rs += R(x, 90, 265, 210, 'none', { stroke: C.ink, stroke_width: 3, stroke_dasharray: '8 6' }) + mugIcon(ic[i], x + 70, 160, 1.5) + TxLines(x + 20, 240, wrap(w, 12), 30, 34, C.ink, 'body') +
        G(L(`M${x + 200} 140 l16 18 l30 -40`, C.red, 7), { class: 'chk' });
    });
    this.route = mk(r, 1180, 330, svg(1180, 330, rs));
  },
  go(k, tl) {
    const enterF = !this.caseF._on;
    if (k === 0) put(this.caseF, tl, 410, 190, 1100, { from: 'up', rot: -1 });
    if (k === 1) put(this.caseF, tl, 60, 210, 880, { rot: -2 });
    if (k === 2) put(this.caseF, tl, 60, 170, 760, { rot: -2 });
    if (enterF) { const n = this.caseF.querySelector('.bigN'); const tgt = D.headline.discounts; const o = { v: 0 }; tl.to(o, { v: tgt, duration: 1.4, ease: 'power2.out', onUpdate: () => n.textContent = F.money(o.v) }, .3); tl.fromTo(this.caseF.querySelector('.sliver'), { opacity: 0 }, { opacity: 1, duration: .3, repeat: 4, yoyo: true }, 1.6); }
    if (k >= 1) { const e = !this.q._on; put(this.q, tl, k === 1 ? 990 : 900, k === 1 ? 160 : 110, 880, { from: 'right', rot: 1.5, at: .2 }); if (e) tl.fromTo(this.q.querySelectorAll('.k'), { opacity: 0 }, { opacity: 1, duration: .01, stagger: .016 }, .9); }
    else hide(this.q, tl);
    if (k >= 2) { const e = !this.route._on; put(this.route, tl, 370, 728, 1180, { from: 'up', rot: -.6, at: .3 }); if (e) tl.fromTo(this.route.querySelectorAll('.chk'), { opacity: 0, scale: .3, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, stagger: .25, duration: .4, ease: 'back.out(3)' }, 1.1); }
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

/* ============ 9. THE MODELS — the war-room corkboard ============ */
SCENE({
  id: 'models', rain: 0, caps: ['Bayesian network: what is it for?', 'This week remembers', 'Against their own past'],
  build(r) {
    const Rd = D.redes, Mo = D.model; this.bg = BG(r, placeCork({ dark: true, seed: 4 }));
    const sig = D.metrics.employee.slice(2, 8).map(x => x[0]);
    let s = ''; const cx = 600, cy = 640;
    const PX = [140, 330, 510, 690, 870, 1060], PY = [470, 360, 300, 300, 360, 470];
    const pos = sig.map((_, i) => [PX[i], PY[i]]);
    pos.forEach(([x, y]) => s += redString(x, y + 90, cx, cy - 90, 30, { pathLength: 1, stroke_dasharray: 1, class: 'bs', w: 5 }));
    sig.forEach((n, i) => { const [x, y] = pos[i]; s += TR(x - 88, y - 20, 1, indexCard(176, 110, { lines: false }) + pin(88, 10, C.red) + TxLines(88, wrap(n, 11).length > 1 ? 50 : 66, wrap(n, 11), 30, 30, C.ink, 'title', { text_anchor: 'middle' })); });
    s += TR(cx - 150, cy - 110, 1, R(10, 10, 300, 250, C.ink, { opacity: .5 }) + R(0, 0, 300, 250, C.paper, INK) + R(14, 14, 272, 160, C.fog) + TR(150, 172, .22, suspect(0)) + pin(150, 12, C.red) + Tx(150, 218, 'RISK SCORE', 26, C.red, 'body', { text_anchor: 'middle', letter_spacing: 4 }) + Tx(150, 244, 'one per employee-week', 22, C.ink, 'hand', { text_anchor: 'middle' }));
    s += Tx(40, 70, 'Bayesian network', 58, C.paper, 'title') + Tx(44, 112, '6 signals → P(violation this week)', 36, C.lamp, 'hand');
    s += G(R(870, 640, 320, 170, C.paper, INK) + pin(1030, 650, C.lamp) + Tx(1030, 726, `${Rd.core_multi}`, 64, C.red, 'num', { text_anchor: 'middle' }) + TxLines(1030, 762, [`stay in the top ${Rd.top} of all`, `${Rd.six_signal_nets} six-signal networks`], 24, 26, C.ink, 'body', { text_anchor: 'middle', w: 500 }), { class: 'core' });
    s += Tx(880, 860, `${Rd.nets} networks tried · by chance ≈ ${Math.round(Rd.chance)}`, 30, C.lamp, 'hand');
    this.bn = mk(r, 1200, 880, svg(1200, 880, s));
    let m = R(0, 0, 900, 640, C.night);
    m += R(40, 160, 400, 380, C.lamp, { opacity: .9 }) + R(40, 160, 400, 380, 'url(#ht)', { opacity: .12 }) + R(460, 160, 400, 380, C.brick) + R(460, 160, 400, 380, 'url(#htR)', { opacity: .25 });
    m += L('M40 160 H860 V540 H40Z', C.ink, 8) + R(436, 160, 28, 380, C.ink) + R(436, 330, 28, 210, C.dusk) + L('M464 330 L520 350 L520 560 L464 540', C.ink, 6);
    m += bulb(240, 160, 30).replace(/C\.paper/g, '') + Ci(660, 214, 22, C.red) + L('M660 160 V192', C.ink, 4);
    m += Tx(240, 520, 'Normal', 50, C.ink, 'title', { text_anchor: 'middle' }) + Tx(660, 520, 'Violation', 50, C.paper, 'title', { text_anchor: 'middle' });
    m += `<g class="a-walk">${TR(300, 500, .36, detective({ smoke: false }))}</g>`;
    m += L('M330 120 Q450 60 590 120', C.red, 6) + Pa('M580 104 L604 126 L574 132Z', C.red) + Tx(460, 64, `${F.pct(Mo.p_start)} start`, 36, C.red, 'num', { text_anchor: 'middle' });
    m += L('M760 600 Q860 620 840 560 Q820 520 780 560', C.red, 6) + Pa('M770 548 L790 572 L762 574Z', C.red) + Tx(750, 600, `${F.pct(Mo.p_stay)} stay`, 36, C.red, 'num', { text_anchor: 'end' });
    m += Tx(40, 610, 'next week', 30, C.paper, 'hand');
    m += Tx(40, 70, 'Markov chain', 54, C.paper, 'title');
    this.mk = mk(r, 900, 640, `<div class="panel dark" style="width:900px;height:640px">${panelSvg(900, 640, m, true)}</div>`);
    const sc = D.showcase.filter(w => has(w.cus)); const cm = Math.max(...sc.map(w => w.cus), 1e-9);
    let c = capsT(40, 64, 'EACH EMPLOYEE VS. THEIR OWN HISTORY', C.ink, 22) + Tx(40, 110, 'CUSUM: adds up every week above their usual', 34, C.red, 'hand');
    const X = i => 80 + i * (560 / Math.max(1, sc.length - 1)), Y = v => 520 - v / cm * 300;
    for (let gy = 220; gy <= 520; gy += 50) c += L(`M60 ${gy} H660`, C.wet, 1.2, { opacity: .6 });
    c += L('M60 520 H660', C.ink, 3) + Tx(70, 556, 'their own usual', 28, C.slate, 'hand');
    c += L(sc.map((w, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(w.cus)}`).join(' '), C.red, 6, { pathLength: 1, stroke_dasharray: 1, class: 'cl' }) + Ci(X(sc.length - 1), Y(sc[sc.length - 1].cus), 12, C.red, INK);
    c += Tx(80, 600, 'Employee A, week by week', 28, C.ink, 'hand');
    const stc = (D.early && D.early.status_counts) || {}; const stamps = [['RISING', C.red, stc.rising], ['SPIKE', C.ink, stc.spike], ['FALLING', C.ink, stc.falling], ['STABLE', C.slate, stc.stable]];
    stamps.forEach(([t, col, n], i) => { c += G(stamp(830, 210 + i * 120, t, col, -6 + i * 4, 34) + (has(n) ? Tx(830, 268 + i * 120, F.full(n), 26, col, 'num', { text_anchor: 'middle' }) : ''), { class: 'stp' }); });
    this.cs = mk(r, 1000, 680, `<div class="panel" style="width:1000px;height:680px">${panelSvg(1000, 680, c)}</div>`);
  },
  go(k, tl) {
    const e = !this.bn._on;
    if (k === 0) put(this.bn, tl, 360, 150, 1200, { from: 'up' }); else if (k === 1) put(this.bn, tl, 40, 190, 900); else put(this.bn, tl, 40, 170, 740);
    if (e) { tl.fromTo(this.bn.querySelectorAll('.bs'), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .8, stagger: .12 }, .6); tl.fromTo(this.bn.querySelector('.core'), { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: .6 }, 1.8); }
    if (k === 1) put(this.mk, tl, 990, 210, 880, { from: 'right', rot: 1, at: .3 }); else if (k === 2) put(this.mk, tl, 60, 720, 450, { rot: -1 }); else hide(this.mk, tl);
    if (k === 2) { const ee = !this.cs._on; put(this.cs, tl, 830, 190, 1040, { from: 'right', rot: .8, at: .3 }); if (ee) { tl.fromTo(this.cs.querySelector('.cl'), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.4 }, .9); tl.fromTo(this.cs.querySelectorAll('.stp'), { opacity: 0, scale: 1.6, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, stagger: .18, duration: .35, ease: 'power4.in' }, 1.6); } } else hide(this.cs, tl);
  }
});

/* ============ 10. EMPLOYEE A — the stakeout ============ */
SCENE({
  id: 'stakeout', rain: 0, caps: ['One employee, week by week', 'Every week, a review list'],
  build(r) {
    this.bg = BG(r, placeCar());
    const W = D.showcase; let s = R(14, 14, 1200, 800, C.ink, { opacity: .5 });
    s += R(0, 0, 590, 800, C.paper, INK) + R(610, 0, 590, 800, C.paper, INK);
    for (let y = 40; y < 780; y += 40) s += Ci(600, y, 9, 'none', { stroke: C.slate, stroke_width: 4 });
    for (let y = 150; y < 780; y += 46) s += L(`M24 ${y} H566 M634 ${y} H1176`, C.wet, 1.4, { opacity: .6 });
    s += Tx(40, 76, 'Employee A', 58, C.ink, 'title') + Tx(330, 76, 'stakeout log', 38, C.red, 'hand');
    s += capsT(42, 122, 'CHANCE OF A VIOLATION, PER WEEK', C.slate, 16);
    W.forEach((w, i) => { const y = 168 + i * 50, len = Math.max(4, w.p * 340); const hot = w.p >= .05; s += G(Tx(40, y + 10, F.date(w.week), 26, C.ink, 'hand') + R(150, y - 8, len, 22, hot ? C.red : C.slate, { opacity: hot ? 1 : .7 }) + Tx(150 + len + 12, y + 12, F.pct(w.p, w.p < .01 ? 1 : 0), 22, hot ? C.red : C.slate, 'num'), { class: 'wk' }); });
    const X = i => 660 + i * (500 / (W.length - 1)), Y = p => 560 - p * 380;
    s += L('M650 560 H1170', C.ink, 3) + L('M650 180 V560', C.ink, 3) + Tx(656, 176, '100%', 20, C.slate, 'num') + Tx(656, 554, '0', 20, C.slate, 'num');
    s += L(W.map((w, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(w.p)}`).join(' '), C.ink, 4, { pathLength: 1, stroke_dasharray: 1, class: 'ln' });
    s += Ci(X(W.length - 1), Y(W[W.length - 1].p), 12, C.red, INK);
    s += Tx(680, 520, 'quiet…', 38, C.slate, 'hand') + Tx(830, 300, 'then rising', 38, C.red, 'hand');
    s += G(stamp(900, 650, 'PRIORITY 1', C.red, -8, 54), { class: 'stp' });
    const reason = (D.showcase_reason || '').split('. ')[0];
    s += G(TxLines(640, 740, wrap(reason, 44), 26, 28, C.ink, 'hand'), { class: 'rs' });
    this.nb = mk(r, 1214, 814, svg(1214, 814, s));
    const RW = D.review_weeks, wk = Object.keys(RW).sort(); const mx = Math.max(...wk.map(w => RW[w][1] + RW[w][2] + RW[w][3]));
    let v = capsT(40, 64, 'WEEKLY REVIEW LIST', C.ink, 22) + Tx(40, 106, 'employees flagged each week', 32, C.slate, 'hand');
    const bw = 780 / wk.length, k = 400 / mx;
    wk.forEach((w, i) => { const x = 60 + i * bw, c = RW[w]; let yy = 560; const seg = (n, col) => { const h = n * k; yy -= h; return R(x, yy, bw - 14, h, col, { stroke: C.ink, stroke_width: 2.5 }); }; v += G(seg(c[3], C.paper2) + seg(c[2], C.lamp) + seg(c[1], C.red) + (c[1] ? Tx(x + (bw - 14) / 2, yy - 10, c[1], 24, C.red, 'num', { text_anchor: 'middle' }) : ''), { class: 'col' }); if (i % 3 === 0) v += Tx(x, 596, F.date(w), 22, C.ink, 'body', { w: 500 }); });
    v += L('M50 560 H850', C.ink, 4);
    [['Priority 1', C.red], ['Priority 2', C.lamp], ['Priority 3', C.paper2]].forEach(([t, col], i) => v += R(60 + i * 260, 626, 30, 30, col, { stroke: C.ink, stroke_width: 2.5 }) + Tx(102, 650, t, 24, C.ink, 'body').replace('x="102"', `x="${102 + i * 260}"`));
    this.rv = mk(r, 900, 680, `<div class="panel" style="width:900px;height:680px">${panelSvg(900, 680, v)}</div>`);
    const Ea = D.early || {}; let t = R(10, 10, 960, 220, C.ink, { opacity: .5 }) + R(0, 0, 960, 220, C.paper2, INK) + R(0, 0, 960, 44, C.lamp, INK);
    t += capsT(24, 31, 'TELEGRAM · EARLY WARNING', C.ink, 19);
    if (has(Ea.lift)) { t += Tx(30, 150, F.x(Ea.lift), 96, C.red, 'num') + TxLines(260, 96, ['RISING EMPLOYEES BECOME PRIORITY 1', `WITHIN ${Ea.horizon_weeks} WEEKS ${F.x(Ea.lift)} AS OFTEN — STOP`], 23, 32, C.ink, 'body', { letter_spacing: 1.5 }); }
    const al = (D.alerts || []).filter(a => has(a.fires_last_week));
    if (al.length) t += Tx(30, 206, 'Alerts last week: ' + al.map(a => `${a.name.toLowerCase()} ${a.fires_last_week}`).join(' · '), 27, C.red, 'hand');
    this.tg = mk(r, 970, 230, svg(970, 230, t));
  },
  go(k, tl) {
    const e = !this.nb._on;
    if (k === 0) put(this.nb, tl, 350, 160, 1220, { from: 'up', rot: -1 }); else put(this.nb, tl, 30, 210, 840, { rot: -2 });
    if (e) { tl.fromTo(this.nb.querySelectorAll('.wk'), { opacity: 0, x: -20 }, { opacity: 1, x: 0, stagger: .1, duration: .3 }, .5); tl.fromTo(this.nb.querySelector('.ln'), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.4, ease: 'none' }, .6); tl.fromTo(this.nb.querySelector('.stp'), { opacity: 0, scale: 2, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, duration: .3, ease: 'power4.in' }, 2.1); tl.fromTo(this.nb.querySelector('.rs'), { opacity: 0 }, { opacity: 1, duration: .6 }, 2.5); }
    if (k >= 1) { const ee = !this.rv._on; put(this.rv, tl, 910, 130, 950, { from: 'right', rot: 1, at: .3 }); if (ee) tl.fromTo(this.rv.querySelectorAll('.col'), { scaleY: 0, transformOrigin: '50% 100%' }, { scaleY: 1, stagger: .07, duration: .5 }, .8); put(this.tg, tl, 900, 845, 960, { from: 'up', rot: -.8, at: 1.6 }); } else { hide(this.rv, tl); hide(this.tg, tl); }
  }
});

/* ============ TOURS are in tour.js ============ */
/* ============ 13. CLOSE — the case stays open ============ */
SCENE({
  id: 'end', rain: 1, caps: [null],
  build(r) {
    this.bg = BG(r, placeStreet({ seed: 7 }));
    this.title = mk(r, 1040, 420, `<div style="font:400 196px/.86 var(--title);font-style:italic;color:var(--paper);text-shadow:8px 8px 0 #0D0F17">Case open:<br><span style="color:var(--lamp)">questions?</span></div>`);
    this.file = mk(r, 760, 400, teamFolder('CASE FILE · TEAM', true));
  },
  reset() { gsap.set(this.bg.querySelector('.cloudA'), { x: 0 }); },
  go(k, tl) {
    put(this.title, tl, 90, 110, 1040, { from: 'left', rin: 0 });
    put(this.file, tl, 80, 620, 760, { from: 'up', rot: -2.5, at: .5 });
    tl.to(RAIN, { target: 0, duration: .01 }, 1.2);
    tl.to(this.bg.querySelector('.cloudA'), { x: 420, duration: 4, ease: 'power1.inOut' }, .6);
  }
});
