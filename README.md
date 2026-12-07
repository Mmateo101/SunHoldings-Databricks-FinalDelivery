# Applebee's discount fraud detection · Final delivery

Sun Holdings × Databricks × Tec de Monterrey data challenge · Team **Stack Overflow**
(Luis Ernesto Colunga Lozano · Mateo Rodolfo Flores Torres · Miguel Angel Villafuerte Villarreal)

**Question.** How can Sun Holdings detect, prevent and diagnose discount fraud by comparing store employees and managers
against themselves over time and against other employees?

This repository holds the four deliverables promised in the Phase 3 proposal and the final presentation, **one folder per product**.
Every dashboard is a static page: serve the repository root (`python -m http.server 8792`) and open the folder.

| Folder | Product | What it answers |
|---|---|---|
| [`01_final_tables/`](01_final_tables) | **Final tables** (silver → gold → final) and one view per stakeholder, with the weekly job | one row per employee or manager and week, every metric a column, the Bayesian risk last |
| [`02_dashboard_general/`](02_dashboard_general) | **Dashboard 1 · General** (4 pages: Sales · Discounts · Tips & voids · Restaurants) | How is the business doing? |
| [`03_dashboard_risk/`](03_dashboard_risk) | **Dashboard 2 · Risk** (4 pages: This week · Employees · Managers · Restaurants) | Who do we review this week, and why? |
| [`04_employee_expedient/`](04_employee_expedient) | **Dashboard 3 · Employee expedient** (1 page) | Search an employee: managers over time, week by week vs a typical employee, Bayesian risk, what is unusual |
| [`05_thursday_emails/`](05_thursday_emails) | **Thursday emails**: store manager, regional manager, upper management | What each reader needs to know this week |
| [`06_presentation/`](06_presentation) | **Final presentation** (Noir style, about 5 minutes, Space ▶ · ← back · F full screen) | goal and stakeholders → measures → Bayesian network → guided tour of every product |
| `shared/` | style, chart kit, logos, `build_data.py` (anonymized data for 02–04) | |

Dashboard grammar (taken from the team's Power BI reports): a strip of KPI cards on top, the first one dark (the hero); shares are drawn as
a 100 % bar inside a card; then one row of two big visuals. The eye goes from the hero (top left) to the main chart (bottom left) to the
detail (bottom right). Grey for context, one colour for the focus, values written on the marks.

## Who gets what

| | Final tables | Dashboards | Thursday email | Expedient |
|---|---|---|---|---|
| **Store managers** | no access | no access | *Your week*: sales vs last week | no access |
| **Regional managers** | their restaurants (`v_regional_*`) | General · their restaurants | *Employees to review first* (top 6) | their employees |
| **Upper management** | everything | General + Risk · everything | *Week summary* | any employee |
| **Auditors & BI** | everything | General + Risk · everything | — | any employee |

## Pipeline: bronze → silver → gold → final tables

```
raw POS JSON (volume)                       bronze
   │  Lakeflow pipeline (streaming tables)  01_final_tables/resources/pipelines/ · 01_final_tables/src/transformations/silver/
   ▼
12 silver tables (checks, items, discounts, payments, voids, employees …) + quality flags
   │  SQL                                   01_final_tables/src/transformations/gold/fraud_*
   ▼
gold.fraud_employee_day/week · gold.fraud_manager_day/week   (one row per person and day / week, Thu–Wed)
   │  weekly Bayesian model + time series (team bundle stark_overflow) → semantic.review_list
   ▼
FINAL  employee_risk_week   metrics + priority + reasons + risk_probability (last column)     employee_risk_week.sql
       manager_risk_week    metrics + evidence per signal + risk_probability (last column)    manager_risk_week.py
       stakeholder views    v_regional_employee_risk · v_regional_manager_risk · v_upper_store_week · stakeholder_scope
   │
   ▼
dashboards (02–04) · Thursday emails (05_thursday_emails/) · expedient
```

One job runs it all every Wednesday at 22:00 (Monterrey), so the emails go out Thursday morning with the week that just closed:
`01_final_tables/resources/jobs/final_tables.yml` (bundle `databricks.yml` at the root). The schedule ships **paused**.

### The two final tables

**`employee_risk_week`** · 34,256 rows (employee × restaurant × week, 18 weeks). Columns, in order: keys
(`week_start`, `employee_id`, `location_id`, `days_worked`), volume (`checks`, `sales`), the six signals with every numerator and
denominator (discount, cash or no tip, card tip, full comps, discount + void, voids), then the model output: `store_discount_share`,
`trend_status` (time series against their own history), `priority` (see *Priorities* below), `reasons` in plain words,
`risk_percentile`, and **`risk_probability`** = P(policy violation this week | evidence), from the weekly Bayesian model.
The model needs 4 training weeks per restaurant, so the first weeks have metrics and no risk.

**`manager_risk_week`** · 9,450 rows (manager × restaurant × week). Every column of `gold.fraud_manager_week`, then the evidence of
each signal and **`risk_probability`**. It uses the same Bayesian network as the Phase 3 employee networks: a hidden node *Violation*
with one child per signal (approvals per check, self-approval, approvals concentrated on one employee, approved voids per check).
For each signal, empirical Bayes gives *h* = P(the manager's true rate is above the 90th percentile of the managers active that week);
`odds(violation | signals) = odds(3 %) · Π [h·0.5/0.10 + (1−h)·0.5/0.90]`. Managers with fewer than 10 approvals that week get no risk. For a rare signal (self-approval: most managers never do it, so the 90th
percentile is 0) *high* means above twice the peer rate; without this rule every manager had h = 1 for that signal. A manager is
**unusual** when risk ≥ 10 %, which means two or more of the four signals are high (17 managers in the week of Aug 13).

The weights are reasonable assumptions, not fitted on confirmed cases (none exist yet). **The probability ranks who to review first; it is
not proof of fraud.**

### Priorities and the risk number (same definitions in every product)

**Risk** = P(fraud | data) for one employee in one week. Everyone starts at **3 %** (our prior: how common fraud is before looking at the
week). The week's measures move it: in the week of Aug 13 the typical employee ended at **2.3 %**, **53 of 1,727** ended above 50 %, and the
highest at **98 %**. Next week starts from this week's result (Markov memory), not from 3 % again.

**Priority** uses the employee's place in the week's risk ranking plus their trend against their own history:

| Priority | Rule | Week of Aug 13 |
|---|---|---|
| **P1 · High** · review first | top 5 % of the week **and** rising or spiking against their own history | 21 |
| **P2 · Medium** · review next | top 5 % but stable or falling, **or** rising against their own history while outside the top 5 % | 116 |
| **P3 · Low** · watch | between the top 5 % and top 10 %, **or** a one-week spike outside the top 5 % | 104 |
| no priority | everyone else | ~1,500 |

(The rule was read from the data: every row of `employee_risk_week` in that week follows it.)

### Run it

```bash
# laptop, on a SQL warehouse (dry run first: checks the variables, touches nothing)
export DATABRICKS_WAREHOUSE_ID=<warehouse id>
python 01_final_tables/src/transformations/run_sql.py 01_final_tables/src/transformations/gold/final/employee_risk_week.sql --dry-run --var target=<catalog>.<schema>.employee_risk_week
python 01_final_tables/src/transformations/run_sql.py 01_final_tables/src/transformations/gold/final/stakeholder_views.sql --dry-run --var schema=<catalog>.<schema>
# or the whole weekly job, with the bundle
databricks bundle validate --profile <profile>
databricks bundle deploy -t dev --profile <profile>
```

## Data of the dashboards (`shared/build_data.py`)

`python shared/build_data.py [--cached]` rebuilds `data.js` in 02, 03 and 04 with read-only queries (the SELECT of
`employee_risk_week.sql`, `gold.fraud_manager_week` scored by `manager_risk_week.py`, `semantic.review_signals`, `gold.discount_events`
for each employee's managers, the AI expedients) plus the Power BI project's Parquet copies. **People and restaurants are anonymized**
(`E-0001`, `M-001`, `Restaurant 001`), and the script fails its leak check if a real name or restaurant name reaches the output.
"Managers of an employee" = the managers who approved their discounts (there is no org chart in the data); the current one is the
manager with the most approvals in the employee's last four weeks.

## Repository layout

```
databricks.yml                                   bundle (includes 01_final_tables/resources)
01_final_tables/resources/pipelines/             silver pipeline
01_final_tables/resources/jobs/final_tables.yml  weekly job (silver → gold → final → views → emails)
01_final_tables/src/transformations/silver/      streaming tables
01_final_tables/src/transformations/gold/        fraud tables by day and week (+ check facts for the model)
01_final_tables/src/transformations/gold/final/  employee_risk_week · manager_risk_week · stakeholder_views
02_dashboard_general/ 03_dashboard_risk/ 04_employee_expedient/   index.html + app.js + data.js
05_thursday_emails/                              templates, Databricks builder, samples, alert scheduler
06_presentation/                                 Noir deck (img/shots = screenshots of every product)
shared/                                          kit.js · style.css · assets · build_data.py
```
