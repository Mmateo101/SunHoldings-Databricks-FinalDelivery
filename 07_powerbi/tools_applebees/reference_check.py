"""Independent reference: headline KPIs computed (a) in pandas from the exported Parquet files and (b) straight from the source
tables on Databricks (read-only), so the numbers Power BI shows after a refresh can be compared.
Usage: python tools_applebees/reference_check.py"""
import os, sys
import pandas as pd
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from export_local import sql  # noqa: E402
D = os.path.join(AQUI, '..', '_local_data')
r = lambda t: pd.read_parquet(os.path.join(D, t + '.parquet'))
s, p, du, rl = r('Sales'), r('Payments'), r('DiscountUses'), r('ReviewList')
latest = rl.week_start.max()
lw = rl[rl.week_start == latest]
local = {
    'Gross sales': s.gross_sales.sum(), 'Checks': s.checks.sum(), 'Discount rate': s.rate_discount.sum() / s.rate_gross.sum(),
    'Gratuity rate': p.rate_tips.sum() / p.rate_billed.sum(), 'Cash check share': p.checks_with_cash.sum() / p.checks.sum(),
    'Code uses': du.uses.sum(), 'Code amount': du.discount_amount.sum(),
    'Latest review week': str(latest), 'High priority': int((lw.priority == 1).sum()), 'Employees scored': len(lw),
}
src = sql("""SELECT sum(gross_sales) gs, count(*) n, sum(rate_discount_component) / sum(rate_gross_component) dr
FROM applebees_semantic.semantic.fct_check""").iloc[0]
tip = sql("""SELECT sum(tip) / sum(amount - tip) FROM applebees_semantic.silver.payments
WHERE is_credit_card OR upper(payment_type) LIKE 'OLO%' OR payment_type = 'GIFT CARD'""").iloc[0, 0]
ev = sql("SELECT count(*), sum(amount) FROM applebees_semantic.gold.discount_events").iloc[0]
remote = {'Gross sales': float(src.gs), 'Checks': int(src.n), 'Discount rate': float(src.dr), 'Gratuity rate': float(tip),
          'Code uses': int(ev.iloc[0]), 'Code amount': float(ev.iloc[1])}
for k, v in local.items():
    print(f'{k:22} local {v!s:>22}   source {remote.get(k, "")!s:>22}')
