/* SUN HOLDINGS FRAUD ANALYSIS — building the solution, in one continuous scene.
   A board (who gets what from each product) fills up column by column. To show a product the deck zooms from its column
   into the screenshot, a red box moves on each Space and a tag says what you can read there; then the screenshot shrinks
   back into its column as a thumbnail and the next product starts from the board. Nothing cuts: the board is always there.
   Screenshots: img/shots (1280×720 dashboards at 1.5×). Box coordinates are in the dashboards' CSS pixels, computed with the
   same grid as shared/kit.js. */
const KG = { PX: 8, PW: 1264, GAP: 8, Y0: 139, TOP: 241, Y1: 684 };
const stripB = (ws, i) => { const n = ws.length, tw = ws.reduce((a, b) => a + b, 0), free = KG.PW - KG.GAP * (n - 1); let x = KG.PX;
  for (let j = 0; j < i; j++) x += Math.round(free * ws[j] / tw) + KG.GAP; return [x, KG.Y0, Math.round(free * ws[i] / tw), KG.TOP - KG.GAP - KG.Y0]; };
const rowB = (fr, i) => { const free = KG.PW - KG.GAP * (fr.length - 1); let x = KG.PX; for (let j = 0; j < i; j++) x += Math.round(free * fr[j]) + KG.GAP; return [x, KG.TOP, Math.round(free * fr[i]), KG.Y1 - KG.TOP]; };
const pad = ([x, y, w, h], p = 4) => [x - p, y - p, w + 2 * p, h + 2 * p];
const XS = [1.35, 1, 1, 1, .9], XF = [.27, .46, .27];
const xCol = i => { const free = KG.PW - 2 * KG.GAP, wA = Math.round(free * XF[0]), wB = Math.round(free * XF[1]), wC = free - wA - wB, xs = [KG.PX, KG.PX + wA + KG.GAP, KG.PX + wA + wB + 2 * KG.GAP]; return [xs[i], [wA, wB, wC][i]]; };
const XH = KG.Y1 - KG.TOP, XHH = Math.round((XH - KG.GAP) / 2), XHS = Math.round(XH * .44), XHW = Math.round((xCol(1)[1] - KG.GAP) / 2);

/* ---------- the board: who gets what (rows) from each product (columns) ---------- */
const READERS = STAKEHOLDERS, RICO = ['store', 'region', 'upper', 'audit'];
const PRODUCTS = [
  { name: 'Final tables', ico: 'table', cells: ['—', 'Their restaurants', 'Everything', 'Everything'] },
  { name: 'General dashboard', cap: 'Dashboard 1 · General', ico: 'dash', cells: ['—', 'Their restaurants', 'All restaurants', 'Everything'],
    W0: 1280, H0: 720, at: [215, 172, 1490], shots: { sales: 'general_sales.jpg', disc: 'general_discounts.jpg', rest: 'general_restaurants.jpg' },
    steps: [
      { shot: 'sales', b: stripB([1, 1, 1, 1.7], 0), t: 'General · Total sales', s: 'This week, and the change vs last week' },
      { shot: 'sales', b: rowB([.6, .4], 0), t: 'Sales per week', s: 'The selected week in dark; every other week in grey', tw: 420 },
      { shot: 'sales', b: rowB([.6, .4], 1), t: 'When do we sell?', s: 'Day × hour: Friday and Saturday evenings carry the week', tw: 420, right: 1 },
      { shot: 'disc', b: rowB([.56, .44], 0), t: 'Discounts · share of sales', s: 'Week by week, against the whole chain', tw: 420 },
      { shot: 'rest', b: rowB([.42, .58], 0), t: 'Who discounts the most?', s: 'Red = more than 1.5× the chain', tw: 400 },
      { shot: 'rest', b: rowB([.42, .58], 1), t: 'Is it every week?', s: 'One restaurant vs the chain and the out-of-line line', tw: 430, right: 1 }] },
  { name: 'Risk dashboard', cap: 'Dashboard 2 · Risk', ico: 'dash', cells: ['—', '—', 'All restaurants', 'Everything'],
    W0: 1280, H0: 720, at: [215, 172, 1490], shots: { week: 'risk_week.jpg', mgr: 'risk_managers.jpg' },
    steps: [
      { shot: 'week', b: stripB([1, 1, 1.9, 1.1], 0), t: 'Risk · Review first', s: 'Employees at priority 1 this week (▲ vs last week)' },
      { shot: 'week', b: rowB([.6, .4], 0), t: 'Who goes first, and why', s: 'Risk from the Bayesian network + the reason in words; a click opens the expedient', tw: 460 },
      { shot: 'week', b: rowB([.6, .4], 1), t: 'Is the list growing?', s: 'Priority 1 employees per week', tw: 380, right: 1 },
      { shot: 'week', b: stripB([1, 1, 1.9, 1.1], 3), t: 'Managers approving unusually', s: '2 or more of their 4 signals are high', tw: 380, right: 1 },
      { shot: 'mgr', b: rowB([.6, .4], 0), t: 'Which managers', s: 'Risk of each manager, with approvals and how much goes to one employee', tw: 460 },
      { shot: 'mgr', b: rowB([.6, .4], 1), t: 'What makes them unusual', s: 'The signal behind each flag', tw: 360, right: 1 }] },
  { name: 'Employee expedient', cap: 'Dashboard 3 · Employee expedient', ico: 'file', cells: ['—', 'Their employees', 'Any employee', 'Any employee'],
    W0: 1280, H0: 720, at: [215, 172, 1490], shots: { x: 'expedient.jpg' },
    steps: [
      { shot: 'x', b: stripB(XS, 0), t: 'Search an employee', s: 'Risk this week, priority, and how they rank' },
      { shot: 'x', b: stripB(XS, 2), t: 'Current manager', s: 'Who approves most of their discounts now', tw: 360 },
      { shot: 'x', b: [xCol(0)[0], KG.TOP, xCol(0)[1], XH], t: 'Every manager, from when to when', s: 'Number = discounts each one approved', tw: 360 },
      { shot: 'x', b: [xCol(1)[0], KG.TOP, xCol(1)[1], XH], t: 'Against a typical employee', s: 'Sales, discounts and cash/no tip, week by week', tw: 420 },
      { shot: 'x', b: [xCol(1)[0] + XHW + KG.GAP, KG.TOP + XHH + KG.GAP, XHW, XHH], t: 'Bayesian risk each week', s: 'Coloured by priority', tw: 330 },
      { shot: 'x', b: [xCol(2)[0], KG.TOP, xCol(2)[1], XHS], t: 'What is unusual', s: 'Each signal vs their own usual (× times)', tw: 330, right: 1 },
      { shot: 'x', b: [xCol(2)[0], KG.TOP + XHS + KG.GAP, xCol(2)[1], XH - XHS - KG.GAP], t: 'What to check', s: 'Why the model flagged them + the AI summary', tw: 330, right: 1 }] },
  { name: 'Thursday email', cap: 'Every Thursday, an email', ico: 'mail', cells: ['Your week', 'Employees to review first', 'Week summary', '—'],
    W0: 1280, H0: 800, at: [260, 140, 1400], shots: { inbox: 'email_inbox.jpg', all: 'email_all.jpg' },
    steps: [
      { shot: 'inbox', b: [190, 84, 330, 290], t: 'Thursday, 9:00, in Outlook', s: 'One email per reader, with the week that closed on Wednesday', tw: 420 },
      { shot: 'inbox', b: [590, 250, 590, 110], t: 'One sentence first', s: 'What to do this week', tw: 360 },
      { shot: 'inbox', b: [590, 385, 590, 410], t: 'The list, ordered by risk', s: 'Each ID opens the expedient', tw: 360, right: 1 },
      { shot: 'all', b: [14, 190, 408, 400], t: 'Store manager', s: 'Their week: sales, checks and discounts vs the chain', tw: 400 },
      { shot: 'all', b: [436, 190, 408, 560], t: 'Regional manager', s: 'Who to review first, and the managers to watch', tw: 400 },
      { shot: 'all', b: [858, 190, 408, 340], t: 'Upper management', s: 'The week in three numbers; no names', tw: 400 }] }];

/* board geometry (stage px) */
const BX = 90, BY = 160, BW = 1740, BH = 870, LW = 290, HH = 200, CW = (BW - LW) / PRODUCTS.length, RH = (BH - HH) / READERS.length;
const thumbAt = c => { const p = PRODUCTS[c], tw = p.W0 > p.H0 ? CW - 64 : (HH - 70) * p.W0 / p.H0; return [BX + LW + c * CW + (CW - tw) / 2, BY + 12, tw]; };

/* the flat list of steps: a board step after each product (the product lands in its column), zoom steps inside */
const FLOW = [{ done: 0 }];
PRODUCTS.forEach((p, c) => { if (!p.steps) return; p.steps.forEach((s, i) => FLOW.push({ cur: c, i, done: c - 1 })); FLOW.push({ done: c }); });

SCENE({
  id: 'build', rain: 0, caps: FLOW.map(f => f.cur != null ? PRODUCTS[f.cur].cap : 'Our deliverables'),
  build(r) {
    this.bg = BG(r, placeCork({ dark: true, seed: 3 }));
    const head = PRODUCTS.map((p, c) => `<div class="bh" style="left:${LW + c * CW}px;width:${CW}px">${c === 0 ? '<svg class="tico" viewBox="0 0 120 80"><rect x="4" y="4" width="112" height="72" fill="#EDE6D6" stroke="#0D0F17" stroke-width="4"/><path d="M4 24H116M4 44H116M4 62H116M42 4V76" stroke="#6B7594" stroke-width="3"/></svg>' : ''}<b>${p.name}</b></div>`).join('');
    const rows = READERS.map((rd, i) => `<div class="br" style="top:${HH + i * RH}px;height:${RH}px;width:${LW}px"><svg class="rico" viewBox="-40 -36 80 72">${mugIcon(RICO[i], 0, 0, 1)}</svg><span>${rd}</span></div>` +
      PRODUCTS.map((p, c) => `<div class="bc c${c}${p.cells[i] === '—' ? ' no' : ''}" style="left:${LW + c * CW}px;top:${HH + i * RH}px;width:${CW}px;height:${RH}px">${p.cells[i] === '—' ? 'no access' : `<svg class="cico" viewBox="-40 -30 80 60">${mugIcon(p.ico, 0, 0, 1, C.red)}</svg><span>${p.cells[i]}</span>`}</div>`).join('')).join('');
    this.board = mk(r, BW, BH, `<div class="board" style="width:${BW}px;height:${BH}px">${head}${rows}</div>`);
    this.cols = PRODUCTS.map((_, c) => [...this.board.querySelectorAll('.c' + c)]);
    this.heads = [...this.board.querySelectorAll('.bh')];
    this.ph = PRODUCTS.map(p => { if (!p.shots) return null;
      const el = mk(r, p.W0, p.H0, `<div class="tour" style="width:${p.W0}px;height:${p.H0}px">${Object.entries(p.shots).map(([k, f]) => `<img data-k="${k}" src="img/shots/${f}" style="position:absolute;left:0;top:0;width:${p.W0}px;opacity:0">`).join('')}<div class="tbox"></div><div class="ttag"><b></b><span></span></div></div>`);
      el.box = el.querySelector('.tbox'); el.tag = el.querySelector('.ttag'); el.img = k => el.querySelector(`img[data-k="${k}"]`); return el; });
  },
  reset() { this.shown = PRODUCTS.map(() => null); this.colOn = PRODUCTS.map(() => false); gsap.set(this.cols.flat(), { autoAlpha: 0 }); gsap.set(this.board, { opacity: 1 });
    this.ph.forEach(el => el && gsap.set([el.box, el.tag], { autoAlpha: 0 })); },
  go(k, tl) {
    const f = FLOW[k], zoom = f.cur != null;
    put(this.board, tl, BX, BY, BW, { from: 'up', rot: 0, rin: 0 });
    tl.to(this.board, { opacity: zoom ? .55 : 1, duration: .6 }, 0);
    /* columns: the final tables are there from the start; a product's column fills when we enter it */
    PRODUCTS.forEach((p, c) => { const on = c <= f.done || c === f.cur;
      if (on !== this.colOn[c]) { tl.to(this.cols[c], { autoAlpha: on ? 1 : 0, y: 0, duration: .35, stagger: .12 }, on ? (zoom ? .1 : .7) : 0); this.colOn[c] = on; }
      tl.to(this.heads[c], { color: c === f.cur || (!zoom && c === f.done && c > 0) ? C.red : C.ink, duration: .3 }, 0); });
    /* screenshots: big when current, thumbnail in its column when done, hidden before */
    this.ph.forEach((el, c) => { if (!el) return; const p = PRODUCTS[c], [tx, ty, tw] = thumbAt(c);
      if (c === f.cur) {
        if (!el._on) { tl.set(el, { x: tx, y: ty, scale: tw / p.W0, rotation: 0, autoAlpha: 1 }, 0); el._on = true; }
        el.style.zIndex = 5; put(el, tl, p.at[0], p.at[1], p.at[2], { at: .15 });
        const st = p.steps[f.i], first = this.shown[c] == null;
        if (st.shot !== this.shown[c]) { Object.keys(p.shots).forEach(s => tl.to(el.img(s), { opacity: s === st.shot ? 1 : 0, duration: first ? 0 : .45 }, first ? 0 : .1)); this.shown[c] = st.shot; }
        const [x, y, w, h] = pad(st.b), t0 = first ? 1.1 : 0, d = first ? 0 : .7, tagW = st.tw || 380, below = y + h + 120 < p.H0;
        const gx = Math.max(8, Math.min(p.W0 - tagW - 8, x + (st.right ? w - tagW : 0))), gy = below ? y + h + 14 : Math.max(8, y - 104);
        tl.to(el.box, { left: x, top: y, width: w, height: h, autoAlpha: 1, duration: d, ease: 'power3.inOut' }, t0);
        el.tag.querySelector('b').textContent = st.t; el.tag.querySelector('span').textContent = st.s;
        tl.set(el.tag, { width: tagW }, t0).fromTo(el.tag, { autoAlpha: 0, left: gx, top: gy + 18, rotation: below ? -2 : 2 }, { autoAlpha: 1, top: gy, duration: .45, ease: 'back.out(2)' }, t0 + d * .8);
        tl.fromTo(el.box, { boxShadow: '0 0 0 9999px rgba(13,15,23,.34), 0 0 0 0 rgba(200,55,45,.9)' }, { boxShadow: '0 0 0 9999px rgba(13,15,23,.34), 0 0 0 14px rgba(200,55,45,0)', duration: .8, repeat: 1 }, t0 + d);
      } else if (c <= f.done) {
        el.style.zIndex = 2; tl.to([el.box, el.tag], { autoAlpha: 0, duration: .2 }, 0);
        if (!el._on) { tl.set(el, { x: tx, y: ty, scale: tw / p.W0, rotation: 0, autoAlpha: 1 }, 0); el._on = true; Object.keys(p.shots).forEach((s, i) => tl.set(el.img(s), { opacity: i === 0 ? 1 : 0 }, 0)); this.shown[c] = Object.keys(p.shots)[0]; }
        else put(el, tl, tx, ty, tw, { at: 0 });
      } else { hide(el, tl); this.shown[c] = null; }
    });
  }
});

/* the closing scene stays last */
SC.push(SC.splice(SC.findIndex(s => s.id === 'end'), 1)[0]);
