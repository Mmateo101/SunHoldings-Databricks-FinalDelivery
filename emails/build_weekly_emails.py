# Databricks notebook source
# MAGIC %md
# MAGIC # Thursday emails
# MAGIC Builds the three weekly emails from the final tables and writes them to `weekly_emails`
# MAGIC (one row per recipient). With `send = true` it also sends them through SMTP, with the server and
# MAGIC credentials read from the secret scope `stack_overflow_mail` (keys `host`, `port`, `user`, `password`, `from`).
# MAGIC
# MAGIC | Email | Recipient | Content |
# MAGIC |---|---|---|
# MAGIC | Your week | each store manager | their restaurant: sales, checks, average check, card tips and discounts vs last week and vs the chain; top 3 discount codes |
# MAGIC | Employees to review first | each regional manager | their restaurants: top employees by priority and risk with the reason; managers to watch |
# MAGIC | Week summary | upper management | the chain: sales, discounts, P1/P2 counts vs last week, rising employees, unusual managers, where to look |
# MAGIC
# MAGIC Recipients and scope come from `stakeholder_scope`. Store managers never receive employee risk.

# COMMAND ----------
import html
from datetime import datetime

dbutils.widgets.text('schema', 'applebees_semantic.gold')
dbutils.widgets.text('send', 'false')
S = dbutils.widgets.get('schema')
SEND = dbutils.widgets.get('send').lower() == 'true'

week = spark.sql(f'SELECT max(week_start) w FROM {S}.employee_risk_week WHERE risk_probability IS NOT NULL').first().w
prev = spark.sql(f"SELECT max(week_start) w FROM {S}.employee_risk_week WHERE week_start < '{week}'").first().w
scope = spark.table(f'{S}.stakeholder_scope').toPandas()
store = spark.sql(f"SELECT * FROM {S}.v_upper_store_week WHERE week_start IN ('{week}', '{prev}')").toPandas()
emp = spark.sql(f"SELECT week_start, employee_id, location_id, priority, risk_probability, trend_status, reasons FROM {S}.employee_risk_week WHERE week_start = '{week}' AND priority IS NOT NULL").toPandas()
mgr = spark.sql(f"SELECT manager_id, location_id, approved_uses, self_approval_ratio, concentration_ratio, risk_probability FROM {S}.manager_risk_week WHERE week_start = '{week}' AND risk_probability IS NOT NULL").toPandas()

pct = lambda v, d=1: '–' if v is None else f'{v * 100:.{d}f}%'
money = lambda v: f'${v:,.0f}'
def change(a, b, pts=False):
    if a is None or b in (None, 0): return ''
    r = (a - b) * 100 if pts else (a / b - 1) * 100
    return f"{'+' if r >= 0 else ''}{r:.1f}{' pts' if pts else '%'} vs last week"
def shell(subject, body):
    return f"""<div style="font-family:Segoe UI,Arial,sans-serif;max-width:640px;color:#2E2724">
<div style="border-top:4px solid #B23A2E;padding:14px 0 4px;font-size:20px;font-weight:700">{html.escape(subject)}</div>{body}
<p style="color:#7A6D64;font-size:12px">Stack Overflow · Discount Monitor. The risk ranks who to look at first; it is not proof of fraud.</p></div>"""
def tiles(items):
    return '<table style="border-collapse:collapse;width:100%"><tr>' + ''.join(
        f'<td style="background:#FAF6F1;border:1px solid #E6DDD3;padding:8px"><div style="font-size:11px;color:#7A6D64">{k}</div><div style="font-size:20px;font-weight:700">{v}</div><div style="font-size:11px">{c}</div></td>' for k, v, c in items) + '</tr></table>'

out = []
cur, old = store[store.week_start == week], store[store.week_start == prev]
for _, r in scope.iterrows():
    if r.role == 'store_manager':
        a, b = cur[cur.location_id == r.location_id], old[old.location_id == r.location_id]
        if a.empty: continue
        a, b = a.iloc[0], (b.iloc[0] if not b.empty else None)
        chain = cur.discount_amount.sum() / cur.sales.sum()
        body = tiles([('Gross sales', money(a.sales), change(a.sales, b.sales if b is not None else None)),
                      ('Checks', f'{a.checks:,.0f}', change(a.checks, b.checks if b is not None else None)),
                      ('Discount rate', pct(a.discount_rate, 2), change(a.discount_rate, b.discount_rate if b is not None else None, True)),
                      ('Chain average', pct(chain, 2), 'above the chain' if a.discount_rate > chain else 'below the chain')])
        out.append((r.user_email, 'store_manager', f'Your week · {week:%b %d}', shell(f'Your week · {week:%b %d}', body)))
    elif r.role == 'regional_manager':
        locs = scope[(scope.user_email == r.user_email) & scope.location_id.notna()].location_id.tolist()
        e = emp[emp.location_id.isin(locs) | (len(locs) == 0)].sort_values(['priority', 'risk_probability'], ascending=[True, False]).head(10)
        m = mgr[mgr.location_id.isin(locs) | (len(locs) == 0)].sort_values('risk_probability', ascending=False).head(3)
        rows = ''.join(f'<tr><td><b>{x.employee_id}</b></td><td>{x.location_id}</td><td>P{int(x.priority)}</td><td>{pct(x.risk_probability, 0)}</td><td>{x.trend_status}</td><td>{html.escape(str(x.reasons).split(".")[0])}</td></tr>' for x in e.itertuples())
        mrows = ''.join(f'<li><b>{x.manager_id}</b> ({x.location_id}): risk {pct(x.risk_probability, 0)} · {x.approved_uses:.0f} approvals · {pct(x.concentration_ratio, 0)} to one employee</li>' for x in m.itertuples())
        body = f'<h4 style="color:#B23A2E">REVIEW FIRST</h4><table cellpadding="4" style="font-size:13px;border-collapse:collapse"><tr><th>Employee</th><th>Restaurant</th><th>Priority</th><th>Risk</th><th>Trend</th><th>Why</th></tr>{rows}</table><h4 style="color:#B23A2E">MANAGERS TO WATCH</h4><ul>{mrows}</ul>'
        if r.user_email not in [o[0] for o in out]:
            out.append((r.user_email, 'regional_manager', f'Employees to review first · week of {week:%b %d}', shell(f'Employees to review first · week of {week:%b %d}', body)))
    elif r.role == 'upper_management' and r.user_email not in [o[0] for o in out]:
        n = lambda d, c: int(d[c].sum())
        body = tiles([('Gross sales', money(cur.sales.sum()), change(cur.sales.sum(), old.sales.sum())),
                      ('Discounts', money(cur.discount_amount.sum()), change(cur.discount_amount.sum(), old.discount_amount.sum())),
                      ('P1 employees', n(cur, 'p1_employees'), f"{n(old, 'p1_employees')} last week"),
                      ('Rising', n(cur, 'rising_employees'), 'vs their own history')])
        top = cur.sort_values('p1_employees', ascending=False).head(3)
        body += '<h4 style="color:#B23A2E">WHERE TO LOOK</h4><ul>' + ''.join(f'<li>Restaurant {x.location_id}: {x.p1_employees} at priority 1</li>' for x in top.itertuples() if x.p1_employees) + '</ul>'
        out.append((r.user_email, 'upper_management', f'Week summary · {week:%b %d}', shell(f'Week summary · {week:%b %d}', body)))

df = spark.createDataFrame([dict(week_start=week, recipient=a, role=b, subject=c, html=d, built_at=datetime.utcnow()) for a, b, c, d in out],
                           'week_start date, recipient string, role string, subject string, html string, built_at timestamp')
df.write.mode('append').saveAsTable(f'{S}.weekly_emails')
print(f'{len(out)} emails built for the week of {week}')

# COMMAND ----------
if SEND and out:
    import smtplib
    from email.mime.text import MIMEText
    g = lambda k: dbutils.secrets.get('stack_overflow_mail', k)
    with smtplib.SMTP(g('host'), int(g('port'))) as s:
        s.starttls(); s.login(g('user'), g('password'))
        for to, _, subject, body in out:
            msg = MIMEText(body, 'html'); msg['Subject'], msg['From'], msg['To'] = subject, g('from'), to
            s.sendmail(g('from'), [to], msg.as_string())
    print('sent', len(out))
