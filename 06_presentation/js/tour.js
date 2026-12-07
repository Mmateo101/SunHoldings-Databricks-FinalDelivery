/* THE DISCOUNT CASE — guided tours of the products. Each Space moves a red box over the screenshot and pins a tag that
   says what you can read there (instead of bullet points). Screenshots: img/shots (1280×720 dashboards, 1.5× pixels).
   Box coordinates are in the dashboards' CSS pixels and are computed with the same grid as shared/kit.js. */
const KG = { PX: 8, PW: 1264, GAP: 8, Y0: 139, TOP: 241, Y1: 684 };
const stripB = (ws, i) => { const n = ws.length, tw = ws.reduce((a, b) => a + b, 0), free = KG.PW - KG.GAP * (n - 1); let x = KG.PX;
  for (let j = 0; j < i; j++) x += Math.round(free * ws[j] / tw) + KG.GAP; return [x, KG.Y0, Math.round(free * ws[i] / tw), KG.TOP - KG.GAP - KG.Y0]; };
const rowB = (fr, i) => { const free = KG.PW - KG.GAP * (fr.length - 1); let x = KG.PX; for (let j = 0; j < i; j++) x += Math.round(free * fr[j]) + KG.GAP; return [x, KG.TOP, Math.round(free * fr[i]), KG.Y1 - KG.TOP]; };
const pad = ([x, y, w, h], p = 4) => [x - p, y - p, w + 2 * p, h + 2 * p];

function tourPhoto(r, shots, W0, H0) {
  const imgs = Object.entries(shots).map(([k, f]) => `<img data-k="${k}" src="img/shots/${f}" style="position:absolute;left:0;top:0;width:${W0}px;height:auto;opacity:0">`).join('');
  return mk(r, W0, H0, `<div class="tour" style="width:${W0}px;height:${H0}px">${imgs}<div class="tbox"></div><div class="ttag"><b></b><span></span></div></div>`);
}
function TOUR(o) {
  return SCENE({
    id: o.id, rain: 0, caps: o.steps.map(s => s.cap || o.cap),
    build(r) {
      this.bg = BG(r, o.place());
      this.ph = tourPhoto(r, o.shots, o.W0, o.H0);
      this.box = this.ph.querySelector('.tbox'); this.tag = this.ph.querySelector('.ttag'); this.img = k => this.ph.querySelector(`img[data-k="${k}"]`);
      this.extra = (o.extra || []).map(([f, w, h]) => mk(r, w, h, `<div class="tour" style="width:${w}px;height:${h}px"><img src="img/shots/${f}" style="width:${w}px;display:block"></div>`));
    },
    reset() { this.shot = null; },
    go(k, tl) {
      const st = o.steps[k], first = !this.ph._on;
      put(this.ph, tl, o.at[0], o.at[1], o.at[2], { from: 'up', rot: o.rot || -.6 });
      if (st.shot !== this.shot) { Object.keys(o.shots).forEach(s => tl.to(this.img(s), { opacity: s === st.shot ? 1 : 0, duration: first ? 0 : .45 }, first ? 0 : .1)); this.shot = st.shot; }
      if (!st.b) { tl.to([this.box, this.tag], { autoAlpha: 0, duration: .3 }, 0); }
      else {
        const [x, y, w, h] = pad(st.b), d = first ? 0 : .7, tw = st.tw || 380, below = y + h + 120 < o.H0;
        const tx = Math.max(8, Math.min(o.W0 - tw - 8, x + (st.right ? w - tw : 0))), ty = below ? y + h + 14 : Math.max(8, y - 104);
        tl.to(this.box, { left: x, top: y, width: w, height: h, autoAlpha: 1, duration: d, ease: 'power3.inOut' }, first ? .8 : 0);
        this.tag.querySelector('b').textContent = st.t; this.tag.querySelector('span').textContent = st.s;
        tl.set(this.tag, { width: tw }, first ? .8 : 0).fromTo(this.tag, { autoAlpha: 0, left: tx, top: ty + 18, rotation: below ? -2 : 2 }, { autoAlpha: 1, top: ty, duration: .45, ease: 'back.out(2)' }, (first ? .8 : 0) + d * .8);
        tl.fromTo(this.box, { boxShadow: '0 0 0 9999px rgba(13,15,23,.34), 0 0 0 0 rgba(200,55,45,.9)' }, { boxShadow: '0 0 0 9999px rgba(13,15,23,.34), 0 0 0 14px rgba(200,55,45,0)', duration: .8, repeat: 1 }, (first ? .8 : 0) + d);
      }
      this.extra.forEach((e, i) => st.extra ? put(e, tl, o.extraAt[i][0], o.extraAt[i][1], o.extraAt[i][2], { from: 'right', rot: o.extraAt[i][3], at: .2 + i * .25 }) : hide(e, tl));
    }
  });
}

/* ---------- Dashboard 1 · General ---------- */
const GS = [1, 1, 1, 1.7], GD = [1, 1, 1, 1.7], GR = [1, 1, 1.5, 1];
TOUR({ id: 'tour_general', cap: 'Dashboard 1 · General', place: () => placeCork({ dark: true, seed: 2 }), W0: 1280, H0: 720, at: [215, 172, 1490],
  shots: { sales: 'general_sales.jpg', disc: 'general_discounts.jpg', rest: 'general_restaurants.jpg' },
  steps: [
    { shot: 'sales', b: stripB(GS, 0), t: 'General · Total sales', s: 'This week, and the change vs last week' },
    { shot: 'sales', b: rowB([.6, .4], 0), t: 'Sales per week', s: 'The selected week in dark; every other week in grey', tw: 420 },
    { shot: 'sales', b: rowB([.6, .4], 1), t: 'When do we sell?', s: 'Day × hour: Friday and Saturday evenings carry the week', tw: 420, right: 1 },
    { shot: 'disc', b: rowB([.56, .44], 0), t: 'Discounts · share of sales', s: 'Week by week, against the whole chain', tw: 420 },
    { shot: 'rest', b: rowB([.42, .58], 0), t: 'Who discounts the most?', s: 'Red = more than 1.5× the chain', tw: 400 },
    { shot: 'rest', b: rowB([.42, .58], 1), t: 'Is it every week?', s: 'One restaurant vs the chain and the out-of-line line', tw: 430, right: 1 } ] });

/* ---------- Dashboard 2 · Risk ---------- */
const RW = [1, 1, 1.9, 1.1], RM = [1, 1, 1.6, 1];
TOUR({ id: 'tour_risk', cap: 'Dashboard 2 · Risk', place: () => placeCork({ dark: true, seed: 5 }), W0: 1280, H0: 720, at: [215, 172, 1490],
  shots: { week: 'risk_week.jpg', mgr: 'risk_managers.jpg' },
  steps: [
    { shot: 'week', b: stripB(RW, 0), t: 'Risk · Review first', s: 'Employees at priority 1 this week (▲ vs last week)' },
    { shot: 'week', b: rowB([.6, .4], 0), t: 'Who goes first, and why', s: 'Risk from the Bayesian network + the reason in words; a click opens the expedient', tw: 460 },
    { shot: 'week', b: rowB([.6, .4], 1), t: 'Is the list growing?', s: 'Priority 1 employees per week', tw: 380, right: 1 },
    { shot: 'week', b: stripB(RW, 3), t: 'Managers approving unusually', s: '2 or more of their 4 signals are high', tw: 380, right: 1 },
    { shot: 'mgr', b: rowB([.6, .4], 0), t: 'Which managers', s: 'Risk of each manager, with approvals and how much goes to one employee', tw: 460 },
    { shot: 'mgr', b: rowB([.6, .4], 1), t: 'What makes them unusual', s: 'The signal behind each flag', tw: 360, right: 1 } ] });

/* ---------- Dashboard 3 · Employee expedient ---------- */
const XS = [1.35, 1, 1, 1, .9], XF = [.27, .46, .27];
const xCol = i => { const free = KG.PW - 2 * KG.GAP, wA = Math.round(free * XF[0]), wB = Math.round(free * XF[1]), wC = free - wA - wB, xs = [KG.PX, KG.PX + wA + KG.GAP, KG.PX + wA + wB + 2 * KG.GAP]; return [xs[i], [wA, wB, wC][i]]; };
const XH = KG.Y1 - KG.TOP, XHH = Math.round((XH - KG.GAP) / 2), XHS = Math.round(XH * .44);
TOUR({ id: 'tour_expedient', cap: 'Dashboard 3 · Employee expedient', place: () => placeDesk(), W0: 1280, H0: 720, at: [215, 172, 1490],
  shots: { x: 'expedient.jpg' },
  steps: [
    { shot: 'x', b: stripB(XS, 0), t: 'Search an employee', s: 'Risk this week, priority, and how they rank' },
    { shot: 'x', b: stripB(XS, 2), t: 'Current manager', s: 'Who approves most of their discounts now', tw: 360 },
    { shot: 'x', b: [xCol(0)[0], KG.TOP, xCol(0)[1], XH], t: 'Every manager, from when to when', s: 'Number = discounts each one approved', tw: 360 },
    { shot: 'x', b: [xCol(1)[0], KG.TOP, xCol(1)[1], XH], t: 'Against a typical employee', s: 'Sales, discounts and cash/no tip, week by week', tw: 420 },
    { shot: 'x', b: [xCol(1)[0] + Math.round((xCol(1)[1] - KG.GAP) / 2) + KG.GAP, KG.TOP + XHH + KG.GAP, Math.round((xCol(1)[1] - KG.GAP) / 2), XHH], t: 'Bayesian risk each week', s: 'Coloured by priority', tw: 330 },
    { shot: 'x', b: [xCol(2)[0], KG.TOP, xCol(2)[1], XHS], t: 'What is unusual', s: 'Each signal vs their own usual (× times)', tw: 330, right: 1 },
    { shot: 'x', b: [xCol(2)[0], KG.TOP + XHS + KG.GAP, xCol(2)[1], XH - XHS - KG.GAP], t: 'What to check', s: 'Why the model flagged them + the AI summary', tw: 330, right: 1 } ] });

/* ---------- Thursday emails ---------- */
TOUR({ id: 'tour_emails', cap: 'Every Thursday, an email', place: () => placeHall(), W0: 686, H0: 970, at: [240, 150, 620], rot: -1,
  shots: { reg: 'email_regional.jpg' }, extra: [['email_store.jpg', 686, 655], ['email_upper.jpg', 686, 613]], extraAt: [[930, 170, 560, 2], [1300, 420, 560, -1.5]],
  steps: [
    { shot: 'reg', b: [75, 77, 560, 62], t: 'One sentence first', s: 'Who to review this week', tw: 330 },
    { shot: 'reg', b: [75, 243, 538, 416], t: 'The list, ordered by risk', s: 'Each ID opens the expedient', tw: 330 },
    { shot: 'reg', b: [75, 680, 450, 88], t: 'Managers to watch', s: 'From the manager model', tw: 300 },
    { shot: 'reg', b: null, extra: 1, cap: 'Three readers, three emails' } ] });

/* the closing scene stays last */
SC.push(SC.splice(SC.findIndex(s => s.id === 'end'), 1)[0]);
