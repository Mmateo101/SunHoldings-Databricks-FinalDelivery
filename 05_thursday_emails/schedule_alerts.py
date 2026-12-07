"""Schedules the three Thursday emails as Databricks SQL alerts (alerts-v2), so Databricks itself sends them, no SMTP needed.

Each alert runs a small query on the final tables; when it returns > 0 rows of evidence the alert triggers and Databricks
emails the subscriber with the alert's custom summary (= the email subject) and custom description (= the email HTML from
templates.py, as rendered in samples/).

Usage (Databricks CLI profile of your choice):
    python 05_thursday_emails/render_samples.py
    python 05_thursday_emails/schedule_alerts.py --to someone@company.com,other@company.com --cron "0 0 9 ? * THU" --profile <PROFILE>
For a one-off send use a dated cron, e.g. "0 53 16 7 12 ? 2026" (16:53 on 7 Dec 2026, Mexico City time).
People outside the workspace cannot be user_email subscribers: create an email notification destination with their addresses
(workspace admin) and pass its id with --destination. Recipients are passed on the command line, so no address is stored in the repo.
"""
import argparse, json, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--to', default='', help='workspace users: one address, or several separated by commas')
ap.add_argument('--destination', default='', help='id of an email notification destination (for people outside the workspace)')
ap.add_argument('--cron', default='0 0 9 ? * THU')
ap.add_argument('--tz', default='America/Mexico_City')
ap.add_argument('--warehouse', required=True, help='SQL warehouse id')
ap.add_argument('--schema', default='applebees_semantic.gold')
ap.add_argument('--profile', required=True)
ap.add_argument('--name-suffix', default='', help='added to the alert names, so several sets can coexist')
a = ap.parse_args()

S = HERE / 'samples'; subj = json.loads((S / 'subjects.json').read_text(encoding='utf-8'))
last = f"(SELECT max(week_start) FROM {a.schema}.employee_risk_week WHERE risk_probability IS NOT NULL)"
Q = {'store_manager': ('Store manager', f"SELECT count(*) AS employees_scored FROM {a.schema}.employee_risk_week WHERE week_start = {last}"),
     'regional_manager': ('Regional manager', f"SELECT count_if(priority = 1) AS p1_employees FROM {a.schema}.employee_risk_week WHERE week_start = {last}"),
     'upper_management': ('Upper management', f"SELECT count(*) AS restaurant_weeks FROM {a.schema}.v_upper_store_week")}
for k, (who, q) in Q.items():
    html = (S / f'{k}.html').read_text(encoding='utf-8'); body = html[html.index('<table'):html.rindex('</table>') + 8]
    col = q.split(' AS ')[1].split()[0]
    spec = dict(display_name=f'Stack Overflow - Thursday email - {who}{a.name_suffix}', query_text=q, warehouse_id=a.warehouse,
                custom_summary=subj[k], custom_description=body,
                evaluation=dict(comparison_operator='GREATER_THAN', empty_result_state='OK', source=dict(name=col, display=col, aggregation='MAX'),
                                threshold=dict(value=dict(double_value=0)), notification=dict(notify_on_ok=False, subscriptions=[dict(user_email=e.strip()) for e in a.to.split(',') if e.strip()] + ([dict(destination_id=a.destination)] if a.destination else []))),
                schedule=dict(quartz_cron_schedule=a.cron, timezone_id=a.tz))
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(spec, f, ensure_ascii=False)
    r = subprocess.run(['databricks', 'alerts-v2', 'create-alert', '--json', '@' + f.name, '--profile', a.profile, '-o', 'json'], capture_output=True, text=True, encoding='utf-8')
    print(k, json.loads(r.stdout)['id'] if r.returncode == 0 else r.stderr.strip())
