"""Adds the 'tables' sample (what each stakeholder sees of the final tables) to 06_presentation/data.json,
from the anonymized shared/data.json (run shared/build_data.py first). Usage: python 06_presentation/build_tables.py"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / 'shared' / 'data.json').read_text(encoding='utf-8'))
W, EF, store = D['meta']['weeks'], D['ef'], (lambda l: D['stores'].get(str(l), f'Restaurant {l}'))
emp = [dict(id=r[0], loc=r[1], w=r[2], **dict(zip(EF, r[3:3 + len(EF)])), prio=r[-3], trend=r[-2], reasons=r[-1]) for r in D['emp']]
w = max(r['w'] for r in emp if r['risk_probability'] is not None)
top = sorted([r for r in emp if r['w'] == w and r['prio'] == 1], key=lambda r: -r['risk_probability'])
LOC = top[0]['loc']; locs = sorted(int(k) for k in D['stores']); i = locs.index(LOC); REGION = locs[max(0, i - 3):i + 5]
f2 = lambda v, d=2: None if v is None else round(v, d)
# upper management: every restaurant this week (v_upper_store_week), the 8 with the highest discount share
sw = lambda wk, loc=None: [r for r in D['sw'] if r[1] == wk and (loc is None or r[0] == loc)]
ch = sw(w); chain = sum(r[4] for r in ch) / sum(r[2] for r in ch); up = []
for loc in sorted({r[0] for r in ch}):
    a_ = sw(w, loc); s_, c_, d_ = sum(r[2] for r in a_), sum(r[3] for r in a_), sum(r[4] for r in a_)
    if s_ > 0: up.append([W[w], store(loc), round(s_), c_, round(s_ / c_, 2), round(d_), round(d_ / s_, 4), round(chain, 4), sum(1 for e in emp if e['w'] == w and e['loc'] == loc and e['prio'] == 1)])
upper_rows = sorted(up, key=lambda r: -r[6])[:8]
reg = sorted([r for r in emp if r['w'] == w and r['prio'] in (1, 2) and r['loc'] in REGION], key=lambda r: (r['prio'], -r['risk_probability']))[:8]
reg_rows = [[W[w], r['id'], store(r['loc']), r['prio'], f2(r['risk_probability'], 3), r['trend'] or '', (r['reasons'] or '').split('.')[0].split(' (')[0][:70]] for r in reg]
bi = sorted([r for r in emp if r['w'] == w and r['risk_probability'] is not None], key=lambda r: -r['risk_probability'])[:9]
bi_rows = [[W[w], r['id'], store(r['loc']), r['checks'], round(r['sales']), f2(r['discount_frequency'], 3), f2(r['cash_ratio']), f2(r['tip_ratio']), f2(r['full_comp_ratio'], 3), f2(r['voids_per_100_checks'], 1), r['trend'] or '', r['prio'], f2(r['risk_percentile'], 3), f2(r['risk_probability'], 3)] for r in bi]
T = {'regional': {'table': 'gold.v_regional_employee_risk  ·  their restaurants', 'cols': ['week_start', 'employee_id', 'location', 'priority', 'risk_probability', 'trend_status', 'reasons'], 'rows': reg_rows},
     'upper': {'table': 'gold.v_upper_store_week  ·  every restaurant', 'cols': ['week_start', 'location', 'sales', 'checks', 'avg_check', 'discount_amount', 'discount_share', 'chain_share', 'p1_employees'], 'rows': upper_rows},
     'bi': {'table': 'gold.employee_risk_week  ·  every column', 'cols': ['week_start', 'employee_id', 'location', 'checks', 'sales', 'discount_frequency', 'cash_ratio', 'tip_ratio', 'full_comp_ratio', 'voids_per_100', 'trend_status', 'priority', 'risk_percentile', 'risk_probability'], 'rows': bi_rows}}
p = ROOT / '06_presentation' / 'data.json'; d = json.loads(p.read_text(encoding='utf-8')); d['tables'] = T
p.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
print({k: len(v['rows']) for k, v in T.items()}, upper_rows[0], reg_rows[0], bi_rows[0], sep='\n')
