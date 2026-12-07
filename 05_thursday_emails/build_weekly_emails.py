# Databricks notebook source
# MAGIC %md
# MAGIC # Thursday emails
# MAGIC Builds the three weekly emails from the final tables and writes them to `weekly_emails`
# MAGIC (one row per recipient), with the HTML of templates.py (the same as 05_thursday_emails/samples/). With `send = true` it also sends them through SMTP, with the server and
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
from datetime import datetime, timedelta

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

import os, sys
sys.path.insert(0, os.getcwd())                     # the job runs the notebook from 05_thursday_emails/, next to templates.py
from templates import store_manager, regional_manager, upper_management

week_lab = f"{week:%b} {week.day}–{(week + timedelta(days=6)):%b} {(week + timedelta(days=6)).day}"
rname = lambda l: f'Restaurant {int(l):03d}'
cur, old = store[store.week_start == week], store[store.week_start == prev]
chain = cur.discount_amount.sum() / cur.sales.sum()
codes = spark.sql(f"""SELECT location_id, discount_name, sum(amount) amount, count(*) uses
  FROM {S.split('.')[0]}.gold.discount_events WHERE business_date BETWEEN '{week}' AND date_add('{week}', 6) AND amount > 0
  GROUP BY 1, 2""").toPandas()
out, done = [], set()
for _, r in scope.iterrows():
    if r.user_email in done:
        continue
    if r.role == 'store_manager':
        a, b = cur[cur.location_id == r.location_id], old[old.location_id == r.location_id]
        if a.empty:
            continue
        a, b = a.iloc[0], (b.iloc[0] if not b.empty else a.iloc[0] * float('nan'))
        top = codes[codes.location_id == r.location_id].nlargest(3, 'amount')
        subject, body = store_manager(dict(store=rname(r.location_id), week=week_lab, sales=a.sales, sales_prev=b.sales, checks=a.checks, checks_prev=b.checks,
                                           disc=a.discount_amount, disc_prev=b.discount_amount, rate=a.discount_rate, chain_rate=chain,
                                           codes=[(x.discount_name, float(x.amount), x.uses) for x in top.itertuples()]))
    elif r.role == 'regional_manager':
        locs = scope[(scope.user_email == r.user_email) & scope.location_id.notna()].location_id.tolist()
        mine = lambda d: d[d.location_id.isin(locs)] if locs else d
        e = mine(emp[emp.priority.isin([1, 2])]).sort_values(['priority', 'risk_probability'], ascending=[True, False]).head(6)
        m = mine(mgr).sort_values('risk_probability', ascending=False).head(3)
        p1_prev = spark.sql(f"SELECT location_id FROM {S}.employee_risk_week WHERE week_start = '{prev}' AND priority = 1").toPandas()
        subject, body = regional_manager(dict(region=f'{len(locs) or "all"} restaurants', week=week_lab,
            people=[(x.employee_id, rname(x.location_id), int(x.priority), x.risk_probability, x.trend_status, str(x.reasons).split('.')[0]) for x in e.itertuples()],
            p1=int((mine(emp).priority == 1).sum()), p1_prev=len(mine(p1_prev)),
            managers=[(x.manager_id, rname(x.location_id), x.risk_probability, x.approved_uses, x.concentration_ratio) for x in m.itertuples()]))
    elif r.role == 'upper_management':
        top = cur[cur.p1_employees > 0].sort_values('p1_employees', ascending=False).head(3)
        subject, body = upper_management(dict(week=week_lab, sales=cur.sales.sum(), sales_prev=old.sales.sum(), disc=cur.discount_amount.sum(),
            disc_prev=old.discount_amount.sum(), rate=chain, rate_prev=old.discount_amount.sum() / old.sales.sum(),
            p1=int(cur.p1_employees.sum()), p1_prev=int(old.p1_employees.sum()), rising=int(cur.rising_employees.sum()),
            managers_unusual=int(cur.unusual_managers.sum()), places=[(rname(x.location_id), int(x.p1_employees)) for x in top.itertuples()]))
    else:
        continue
    out.append((r.user_email, r.role, subject, body)); done.add(r.user_email)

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
