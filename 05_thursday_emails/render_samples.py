"""Renders the three Thursday emails with the demo's anonymized data (shared/data.json) through templates.py.

Writes 05_thursday_emails/samples/{store_manager,regional_manager,upper_management}.html (open them in a browser or an email client)
and samples/subjects.json (the subject lines).
Usage: python 05_thursday_emails/render_samples.py   (after shared/build_data.py)
"""
import json
from datetime import date, timedelta
from pathlib import Path
from templates import store_manager, regional_manager, upper_management

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / 'shared' / 'data.json').read_text(encoding='utf-8'))
W = D['meta']['weeks']
EF = D['ef']
emp = [dict(id=r[0], loc=r[1], w=r[2], **dict(zip(EF, r[3:3 + len(EF)])), prio=r[-3], trend=r[-2], reasons=r[-1]) for r in D['emp']]
mgr = [dict(id=r[0], loc=r[1], w=r[2], **dict(zip(D['mf'], r[3:]))) for r in D['mgr']]
store = lambda l: D['stores'].get(str(l), f'Restaurant {l}')

w = max(r['w'] for r in emp if r['risk_probability'] is not None)       # latest scored week
p = w - 1
d0 = date.fromisoformat(W[w]); WEEK = f"{d0:%b} {d0.day}–{(d0 + timedelta(days=6)):%b} {(d0 + timedelta(days=6)).day}"


def sw(week, loc=None):
    rows = [r for r in D['sw'] if r[1] == week and (loc is None or r[0] == loc)]
    return dict(sales=sum(r[2] for r in rows), checks=sum(r[3] for r in rows), disc=sum(r[4] for r in rows))


p1 = sorted([r for r in emp if r['w'] == w and r['prio'] == 1], key=lambda r: -r['risk_probability'])
LOC = p1[0]['loc']                                       # demo store: the restaurant of the top employee this week
a, b, ch = sw(w, LOC), sw(p, LOC), sw(w)
codes = {}
for r in D['du']:
    if r[0] == LOC and r[1] == w:
        c = codes.setdefault(r[2], [0, 0]); c[0] += r[4]; c[1] += r[3]
top = sorted(codes.items(), key=lambda kv: -kv[1][0])[:3]
mails = {}
mails['store_manager'] = store_manager(dict(
    store=store(LOC), week=WEEK, sales=a['sales'], sales_prev=b['sales'], checks=a['checks'], checks_prev=b['checks'],
    disc=a['disc'], disc_prev=b['disc'], rate=a['disc'] / a['sales'], chain_rate=ch['disc'] / ch['sales'],
    codes=[(D['codes'][k][0], v[0], v[1]) for k, v in top]))

# demo region: the 8 restaurants around the demo store (the data has no region; production reads stakeholder_scope)
locs = sorted(int(k) for k in D['stores']); i = locs.index(LOC); REGION = locs[max(0, i - 3):i + 5]
listed = sorted([r for r in emp if r['w'] == w and r['prio'] in (1, 2) and r['loc'] in REGION], key=lambda r: (r['prio'], -r['risk_probability']))[:6]
why = lambda t: (t or '').split('.')[0].split(';')[0]
ms = sorted([m for m in mgr if m['w'] == w and m['risk_probability'] is not None and m['loc'] in REGION], key=lambda m: -m['risk_probability'])[:3]
mails['regional_manager'] = regional_manager(dict(
    region=f"{len(REGION)} restaurants ({store(REGION[0])}–{store(REGION[-1]).split()[-1]})", week=WEEK,
    people=[(r['id'], store(r['loc']), r['prio'], r['risk_probability'], r['trend'], why(r['reasons'])) for r in listed],
    p1=sum(1 for r in emp if r['w'] == w and r['prio'] == 1 and r['loc'] in REGION),
    p1_prev=sum(1 for r in emp if r['w'] == p and r['prio'] == 1 and r['loc'] in REGION),
    managers=[(m['id'], store(m['loc']), m['risk_probability'], m['approved_uses'], m['concentration_ratio']) for m in ms]))

chp = sw(p)
by = {}
for r in p1:
    by[r['loc']] = by.get(r['loc'], 0) + 1
mails['upper_management'] = upper_management(dict(
    week=WEEK, sales=ch['sales'], sales_prev=chp['sales'], disc=ch['disc'], disc_prev=chp['disc'],
    rate=ch['disc'] / ch['sales'], rate_prev=chp['disc'] / chp['sales'],
    p1=len(p1), p1_prev=sum(1 for r in emp if r['w'] == p and r['prio'] == 1),
    rising=sum(1 for r in emp if r['w'] == w and r['trend'] == 'rising'),
    managers_unusual=sum(1 for m in mgr if m['w'] == w and (m['risk_probability'] or 0) >= 0.10),
    places=[(store(l), n) for l, n in sorted(by.items(), key=lambda kv: -kv[1])[:3]]))

out = ROOT / '05_thursday_emails' / 'samples'; out.mkdir(exist_ok=True)
for k, (subject, html) in mails.items():
    (out / f'{k}.html').write_text(html, encoding='utf-8')
    print(f'{k:18s} {subject}')
(out / 'subjects.json').write_text(json.dumps({k: s for k, (s, h) in mails.items()}, ensure_ascii=False, indent=1), encoding='utf-8')
