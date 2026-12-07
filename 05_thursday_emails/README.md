# Thursday emails

Three emails, one per reader, built every Thursday with the week that closed on Wednesday (weeks run Thursday to Wednesday).
Each one is a short story: **one sentence that says what to do → three big numbers → where to look → one button**.
The HTML is email-safe (tables, inline styles, 600 px wide) and is the same everywhere: `templates.py`.

| File | What it does |
|---|---|
| `templates.py` | `store_manager(d)`, `regional_manager(d)`, `upper_management(d)` → `(subject, html)` |
| `build_weekly_emails.py` | Databricks notebook (last task of the weekly job): reads the final tables and views, builds one email per row of `stakeholder_scope`, stores them in `weekly_emails`; with `send = true` it also sends them through SMTP (secret scope `stack_overflow_mail`) |
| `render_samples.py` | renders the three emails with the anonymized data of the dashboards → `samples/*.html` + `samples/subjects.json` |
| `schedule_alerts.py` | schedules the three emails as **Databricks SQL alerts**, so Databricks itself sends them (no SMTP needed): `--to`, `--cron`, `--warehouse`, `--profile`; the recipient is a command-line argument, so no address lives in the repo |
| `samples/` | `store_manager.html` · `regional_manager.html` · `upper_management.html` (open them in a browser) |

## 1 · Store manager: "Your week"

`Restaurant 041 · your week (Aug 13–Aug 19)`. Sales, checks and average check against last week; the share of sales given in
discounts against the chain; the three codes that cost the most. Store managers see their own restaurant only: employee risk goes to
the regional manager.

## 2 · Regional manager: "Employees to review first"

`Employees to review first · week of Aug 13–Aug 19`. Headline: *Review 2 employees first this week, then 4 more.* Then the list
ordered by priority and risk (ID, restaurant, P1/P2, trend, the reason in words; each ID opens the expedient) and the three managers to
watch (risk, approvals, share that goes to one employee).

## 3 · Upper management: "Week summary"

`Week summary · Aug 13–Aug 19`. Sales and discounts of the chain against last week, employees at P1 (21, ▲ 9 vs last week), managers
approving unusually (17: risk ≥ 10 %, i.e. two or more of their four signals high), and the restaurants with the most P1 employees.
No individual names.

The risk ranks who to look at first; it is not proof of fraud. Numbers: week of Aug 13, 2026, anonymized data.

## Sending them

* **Every Thursday, from the job**: `build_weekly_emails.py` with `send = true` and the SMTP secret scope.
* **From Databricks alerts** (what the demo uses): `python 05_thursday_emails/render_samples.py`, then
  `python 05_thursday_emails/schedule_alerts.py --to <address> --warehouse <id> --profile <profile> --cron "0 0 9 ? * THU"`.
  Each alert runs a small query on the final tables; when it returns evidence (> 0) it triggers and Databricks emails the subscriber with
  the email's subject and HTML.
