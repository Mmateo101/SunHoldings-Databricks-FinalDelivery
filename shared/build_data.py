"""Builds shared/data.json for the dashboards + expedient demo (02–04 product folders).

Read-only. Sources:
  * Databricks (profile DEFAULT): the SELECT of src/transformations/gold/final/employee_risk_week.sql,
    gold.fraud_manager_week scored by src/transformations/gold/final/manager_risk_week.py,
    semantic.review_signals and workspace.stark_final.ai_expedients.
  * The Power BI project's Parquet copies (final_presentation/powerbi/_local_data) for the General dashboard.
People and restaurants are anonymized: Employee E-0001, Manager M-001, Restaurant 01. No names leave this script.

Usage: python shared/build_data.py            (needs databricks-sdk, pandas, pyarrow, scipy)
       python shared/build_data.py --cached   (reuse shared/_cache/*.parquet)
"""
import hashlib, json, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = HERE / '_cache'; CACHE.mkdir(exist_ok=True)
PBI = ROOT.parent / 'final_presentation' / 'powerbi' / '_local_data'
sys.path.insert(0, str(ROOT / '01_final_tables' / 'src' / 'transformations' / 'gold' / 'final'))
from manager_risk_week import score  # noqa: E402

CAT = 'applebees_semantic'
CACHED = '--cached' in sys.argv


def sql(q):
    sys.path.insert(0, str(ROOT.parent / 'final_presentation' / 'analysis'))
    from dbx import sql as run
    return run(q)


def pull(name, q):
    f = CACHE / f'{name}.parquet'
    if CACHED and f.exists():
        return pd.read_parquet(f)
    d = sql(q); d.to_parquet(f); print(f'{name}: {len(d):,} rows'); return d


def final_select(path):
    """The SELECT part of a CREATE TABLE ... AS SELECT script, with the variables filled in."""
    t = (ROOT / '01_final_tables' / path).read_text(encoding='utf-8')
    t = '\n'.join(l for l in t.splitlines() if not l.lstrip().startswith('--'))
    return t[t.index('SELECT'):].rstrip().rstrip(';').replace('${catalog}', CAT)


# ------------------------------------------------------------------ pulls
emp = pull('employee_risk_week', final_select('src/transformations/gold/final/employee_risk_week.sql'))
mgr_raw = pull('fraud_manager_week', f'SELECT * FROM {CAT}.gold.fraud_manager_week')
sig = pull('review_signals', f"""SELECT week_start, employee_id, indicator, observed, expected, times_usual, evaluable
  FROM {CAT}.semantic.review_signals WHERE period_weeks = 1""")
ai = pull('ai_expedients', 'SELECT week_start, employee_id, location_id, expedient FROM workspace.stark_final.ai_expedients')
names = pull('names', f"SELECT DISTINCT employee_id, employee_name FROM {CAT}.semantic.review_list")

for d in (emp, mgr_raw, sig, ai):
    d['week_start'] = pd.to_datetime(d['week_start']).dt.strftime('%Y-%m-%d')
num = lambda d, skip: d.assign(**{c: pd.to_numeric(d[c], errors='coerce') for c in d.columns if c not in skip})
emp = num(emp, {'week_start', 'trend_status', 'trend_driver', 'reasons', 'model_run_id'})
sig = num(sig, {'week_start', 'indicator', 'evaluable'})
mgr = score(mgr_raw)

# ------------------------------------------------------------------ anonymization
salt = 'stack-overflow-final'
pseud = lambda ids, p, w: {i: f'{p}-{k + 1:0{w}d}' for k, i in enumerate(sorted(set(ids), key=lambda x: hashlib.sha256(f'{salt}{x}'.encode()).hexdigest()))}
E = pseud(emp.employee_id.astype(int), 'E', 4)
M = pseud(mgr.manager_id.astype(int), 'M', 3)
stores = pd.read_parquet(PBI / 'Store.parquet').sort_values('location_id')
R = {int(l): f'Restaurant {k + 1:03d}' for k, l in enumerate(stores.location_id)}
NAMES = [n for n in names.employee_name.dropna().astype(str) if len(n) > 3]


def scrub(t):
    if not isinstance(t, str):
        return t
    for n in NAMES:
        if n in t:
            t = t.replace(n, 'The employee')
    return t


# ------------------------------------------------------------------ GENERAL dashboard (store x week grain)
cal = pd.read_parquet(PBI / 'Calendar.parquet')[['business_date', 'fraud_week_start']]
cal['business_date'] = pd.to_datetime(cal.business_date); cal['wk'] = pd.to_datetime(cal.fraud_week_start).dt.strftime('%Y-%m-%d')
ch = pd.read_parquet(PBI / 'Channel.parquet')[['revenue_center_id', 'revenue_center']]
s = pd.read_parquet(PBI / 'Sales.parquet')
s['business_date'] = pd.to_datetime(s.business_date)
s = s.merge(cal[['business_date', 'wk']], on='business_date').merge(ch, on='revenue_center_id', how='left')
s['weekday'] = s.business_date.dt.dayofweek
WEEKS = sorted(s.wk.unique())
LOCS = sorted(int(x) for x in s.location_id.unique())
CHANNELS = ['In-Store', 'To Go', 'Online', 'DoorDash', 'Uber Eats', 'Other delivery & catering']
DAYPARTS = ['Lunch', 'Afternoon', 'Dinner', 'Late', 'Other']
wi = {w: i for i, w in enumerate(WEEKS)}
r2 = lambda v: round(float(v), 2)

g = s.groupby(['location_id', 'wk']).agg(sales=('gross_sales', 'sum'), checks=('checks', 'sum'), guests=('guests', 'sum'),
                                          disc=('discount_amount', 'sum'), dchecks=('discounted_checks', 'sum'), uses=('discount_uses', 'sum')).reset_index()
pay = pd.read_parquet(PBI / 'Payments.parquet'); pay['business_date'] = pd.to_datetime(pay.business_date)
pay = pay.merge(cal[['business_date', 'wk']], on='business_date')
tips = pay.groupby(['location_id', 'wk']).agg(tips=('rate_tips', 'sum'), billed=('rate_billed', 'sum'), cash=('checks_with_cash', 'sum')).reset_index()
g = g.merge(tips, on=['location_id', 'wk'], how='left').fillna(0)
sw = [[int(r.location_id), wi[r.wk], r2(r.sales), int(r.checks), r2(r.disc), int(r.dchecks), int(r.uses), r2(r.tips), r2(r.billed), int(r.guests)] for r in g.itertuples()]
chn = s.groupby(['location_id', 'wk', 'revenue_center']).agg(sales=('gross_sales', 'sum'), disc=('discount_amount', 'sum')).reset_index()
chn = [[int(r.location_id), wi[r.wk], CHANNELS.index(r.revenue_center), r2(r.sales), r2(r.disc)] for r in chn.itertuples() if r.revenue_center in CHANNELS]
dp = s.groupby(['location_id', 'wk', 'daypart']).agg(sales=('gross_sales', 'sum'), disc=('discount_amount', 'sum')).reset_index()
dp = [[int(r.location_id), wi[r.wk], DAYPARTS.index(r.daypart), r2(r.sales), r2(r.disc)] for r in dp.itertuples() if r.daypart in DAYPARTS]
heat = s.groupby(['wk', 'weekday', 'hour']).agg(sales=('gross_sales', 'sum'), checks=('checks', 'sum')).reset_index()
heat = [[wi[r.wk], int(r.weekday), int(r.hour), r2(r.sales)] for r in heat.itertuples()]
du = pd.read_parquet(PBI / 'DiscountUses.parquet'); du['business_date'] = pd.to_datetime(du.business_date)
du = du.merge(cal[['business_date', 'wk']], on='business_date')
dn = pd.read_parquet(PBI / 'Discount.parquet')[['discount_id', 'discount_name', 'discount_level']]
top_ids = du.groupby('discount_id').positive_amount.sum().nlargest(30).index
codes = dn[dn.discount_id.isin(top_ids)].set_index('discount_id')
CODES = [[str(codes.loc[i, 'discount_name']), str(codes.loc[i, 'discount_level'])] for i in top_ids]
ci = {i: k for k, i in enumerate(top_ids)}
duw = du[du.discount_id.isin(top_ids)].groupby(['location_id', 'wk', 'discount_id']).agg(uses=('uses', 'sum'), amt=('positive_amount', 'sum')).reset_index()
duw = [[int(r.location_id), wi[r.wk], ci[r.discount_id], int(r.uses), r2(r.amt)] for r in duw.itertuples()]

# ------------------------------------------------------------------ RISK + EXPEDIENT (employee x week grain)
emp = emp[emp.week_start.isin(WEEKS)]
EW = sorted(emp.week_start.unique()); ewi = {w: i for i, w in enumerate(EW)}
def nn(v, d=4):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), d)
EF = ['checks', 'sales', 'discount_ratio', 'discount_frequency', 'cash_ratio', 'tip_ratio', 'full_comp_ratio', 'voids_per_100_checks',
      'store_discount_share', 'risk_percentile', 'risk_probability']
emp_rows = []
for r in emp.itertuples():
    emp_rows.append([E[int(r.employee_id)], int(r.location_id), ewi[r.week_start]] + [nn(getattr(r, c)) for c in EF] +
                    [None if pd.isna(r.priority) else int(r.priority), r.trend_status if isinstance(r.trend_status, str) else None,
                     scrub(r.reasons) if isinstance(r.reasons, str) else None])
IND = sorted(sig.indicator.unique())
sig = sig[sig.employee_id.isin(E)]
sig_rows = [[E[int(r.employee_id)], ewi.get(r.week_start), IND.index(r.indicator), nn(r.observed, 2), nn(r.expected, 2), nn(r.times_usual, 2)]
            for r in sig.itertuples() if r.week_start in ewi]
ai_rows = {f'{E[int(r.employee_id)]}|{r.week_start}': scrub(r.expedient) for r in ai.itertuples() if int(r.employee_id) in E}

mgr = mgr[mgr.week_start.isin(WEEKS)]
MF = ['approved_uses', 'approved_amount', 'approved_employees', 'approval_ratio', 'self_approval_ratio', 'concentration_ratio',
      'approved_voids_per_100_checks', 'approval_vs_peers', 'h_approvals', 'h_self_approval', 'h_concentration', 'h_voids', 'risk_percentile', 'risk_probability']
mgr_rows = [[M[int(r.manager_id)], int(r.location_id), ewi[r.week_start]] + [nn(getattr(r, c)) for c in MF] for r in mgr.itertuples() if r.week_start in ewi]

# ------------------------------------------------------------------ voids and how checks were paid (store x week)
vo = pd.read_parquet(PBI / 'Voids.parquet'); vo['business_date'] = pd.to_datetime(vo.business_date)
vo = vo.merge(cal[['business_date', 'wk']], on='business_date')
VCAT = vo.groupby('void_category').voids.sum().nlargest(8).index.tolist()
vo['cat'] = vo.void_category.where(vo.void_category.isin(VCAT), 'Other'); VCAT.append('Other')
VAPP = sorted(vo.approval_type.unique())
vw = vo.groupby(['location_id', 'wk', 'cat', 'approval_type']).agg(n=('voids', 'sum'), amt=('void_amount', 'sum')).reset_index()
vw = [[int(r.location_id), wi[r.wk], VCAT.index(r.cat), VAPP.index(r.approval_type), int(r.n), r2(r.amt)] for r in vw.itertuples()]
TIPO = sorted(pay.tip_outcome.unique())
pw = pay.groupby(['location_id', 'wk', 'tip_outcome']).agg(n=('payments', 'sum')).reset_index()
pw = [[int(r.location_id), wi[r.wk], TIPO.index(r.tip_outcome), int(r.n)] for r in pw.itertuples()]

# ------------------------------------------------------------------ who approved each employee's discounts (manager history)
hist = pull('manager_history', f"""SELECT discount_employee_id AS employee_id, manager_id, location_id,
    min(business_date) AS d0, max(business_date) AS d1, count(*) AS n, count_if(business_date > date_sub(emax, 28)) AS n_recent
  FROM (SELECT *, max(business_date) OVER (PARTITION BY discount_employee_id) AS emax FROM {CAT}.gold.discount_events
        WHERE manager_id IS NOT NULL AND discount_employee_id IS NOT NULL)
  GROUP BY 1, 2, 3""")
hist = num(hist, {'d0', 'd1'})
extra = sorted(set(hist.manager_id.astype(int)) - set(M), key=lambda x: hashlib.sha256(f'{salt}{x}'.encode()).hexdigest())
M.update({m: f'M-{len(M) + k + 1:03d}' for k, m in enumerate(extra)})
hist = hist[hist.employee_id.astype(int).isin(E)]
mh = {}
for r in hist.sort_values(['employee_id', 'd0']).itertuples():
    mh.setdefault(E[int(r.employee_id)], []).append([M[int(r.manager_id)], int(r.location_id), str(r.d0)[:10], str(r.d1)[:10], int(r.n), int(r.n_recent),
                                                     int(r.manager_id) == int(r.employee_id)])

data = {
    'vcat': VCAT, 'vapp': VAPP, 'vw': vw, 'tipo': TIPO, 'pw': pw, 'mh': mh,
    'meta': {'source': 'applebees_semantic (Databricks, read-only)', 'weeks': WEEKS, 'emp_weeks': EW, 'period': [str(cal.business_date.min().date()), str(cal.business_date.max().date())]},
    'stores': {str(l): R[l] for l in LOCS},
    'channels': CHANNELS, 'dayparts': DAYPARTS, 'codes': CODES,
    'sw': sw, 'chn': chn, 'dp': dp, 'heat': heat, 'du': duw,
    'ef': EF, 'emp': emp_rows, 'ind': IND, 'sig': sig_rows, 'ai': ai_rows,
    'mf': MF, 'mgr': mgr_rows,
}
out = HERE / 'data.json'
out.write_text(json.dumps(data, separators=(',', ':'), allow_nan=False), encoding='utf-8')
# one data.js per product (each folder opens straight from disk)
meta = {'weeks': WEEKS, 'period': data['meta']['period'], 'stores': data['stores']}
PROD = {
    '02_dashboard_general': ['channels', 'dayparts', 'codes', 'sw', 'chn', 'dp', 'heat', 'du', 'vcat', 'vapp', 'vw', 'tipo', 'pw'],
    '03_dashboard_risk': ['ef', 'emp', 'ind', 'sig', 'mf', 'mgr'],
    '04_employee_expedient': ['ef', 'emp', 'ind', 'sig', 'ai', 'mh', 'mf', 'mgr'],
}
for folder, keys in PROD.items():
    sub = dict(meta, **{k: data[k] for k in keys})
    if folder == '04_employee_expedient':
        sub['mgr'] = [r for r in data['mgr']]          # manager risk shown next to each manager of the employee
    (ROOT / folder).mkdir(exist_ok=True)
    (ROOT / folder / 'data.js').write_text('window.DATA=' + json.dumps(sub, separators=(',', ':'), allow_nan=False) + ';', encoding='utf-8')
    print(f"{folder}/data.js {(ROOT / folder / 'data.js').stat().st_size / 1e6:.1f} MB")
print(f'{len(emp_rows):,} employee-weeks · {len(mgr_rows):,} manager-weeks · {len(sig_rows):,} signals · {len(ai_rows)} AI expedients')

# leak check: no real names and no raw ids in the output
txt = out.read_text(encoding='utf-8')
leaks = [n for n in NAMES if len(n) > 5 and n in txt][:5] + [n for n in stores.location_name.astype(str) if re.search(r'\b' + re.escape(n) + r'\b', txt)][:5]
print('leak check:', 'OK' if not leaks else f'FOUND {leaks}')
