# Applebee's discount fraud detection · Final delivery

Sun Holdings × Databricks × Tec de Monterrey data challenge · Team **Stack Overflow**
(Luis Ernesto Colunga Lozano · Mateo Rodolfo Flores Torres · Miguel Angel Villafuerte Villarreal)

**Question.** How can Sun Holdings detect, prevent and diagnose discount fraud by comparing store employees and managers
against themselves over time and against other employees?

This repository holds the four deliverables promised in the Phase 3 proposal, and the final presentation.

| # | Deliverable | Where | Demo |
|---|---|---|---|
| 1 | **Final tables**: one row per employee (or manager) and week, every metric as a column, the Bayesian risk as the last column, and one view per stakeholder | `src/transformations/gold/final/` | `demo/` → *Final tables & stakeholder views* |
| 2 | **Dashboards**: *General* (how are we doing?) and *Risk* (who do we review this week?) | `demo/` (same layout as the Power BI report) | `demo/` → *General*, *Risk* |
| 3 | **Thursday emails**: store manager, regional manager, upper management | `emails/` | `demo/` → *Thursday emails* |
| 4 | **Employee expedient**: search one employee and see everything on one page | `demo/` | `demo/` → *Employee expedient* |
| — | Final presentation (5 minutes) | `presentation/dist/index.html` | Space ▶ · ← back · F full screen |

## Who gets what

| | Final tables | Dashboards | Thursday email | Expedient |
|---|---|---|---|---|
| **Store managers** | no access | General · their store | *Your week*: sales vs last week | no access |
| **Regional managers** | their restaurants (`v_regional_*`) | General + Risk · their restaurants | *Employees to review first* (top 5–10) | their employees |
| **Upper management** | summary per restaurant (`v_upper_store_week`) | General + Risk · summary | *Week summary* | no access |
| **Auditors & BI** | everything | everything | — | any employee |

## Pipeline: bronze → silver → gold → final tables

```
raw POS JSON (volume)                       bronze
   │  Lakeflow pipeline (streaming tables)  resources/pipelines/silver_pipeline.yml · src/transformations/silver/*.sql
   ▼
12 silver tables (checks, items, discounts, payments, voids, employees …) + quality flags
   │  SQL                                   src/transformations/gold/fraud_*_{day,week}.sql
   ▼
gold.fraud_employee_day/week · gold.fraud_manager_day/week   (one row per person and day / week, Thu–Wed)
   │  weekly Bayesian model + time series (team bundle stark_overflow) → semantic.review_list
   ▼
FINAL  employee_risk_week   metrics + priority + reasons + risk_probability (last column)     employee_risk_week.sql
       manager_risk_week    metrics + evidence per signal + risk_probability (last column)    manager_risk_week.py
       stakeholder views    v_regional_employee_risk · v_regional_manager_risk · v_upper_store_week · stakeholder_scope
   │
   ▼
dashboards · Thursday emails (emails/build_weekly_emails.py) · expedient
```

One job runs it all every Wednesday at 22:00 (Monterrey), so the emails go out Thursday morning with the week that just closed:
`resources/jobs/final_tables.yml` (bundle `databricks.yml`). The schedule ships **paused**.

### The two final tables

**`employee_risk_week`** · 34,256 rows (employee × restaurant × week, 18 weeks). Columns, in order: keys
(`week_start`, `employee_id`, `location_id`, `days_worked`), volume (`checks`, `sales`), the six signals with every numerator and
denominator (discount, cash or no tip, card tip, full comps, discount + void, voids), then the model output: `store_discount_share`,
`trend_status` (time series against their own history), `priority` (1 high · 2 medium · 3 watch), `reasons` in plain words,
`risk_percentile`, and **`risk_probability`** = P(policy violation this week | evidence), from the weekly Bayesian model.
The model needs 4 training weeks per restaurant, so the first weeks have metrics and no risk.

**`manager_risk_week`** · 9,450 rows (manager × restaurant × week). Every column of `gold.fraud_manager_week`, then the evidence of
each signal and **`risk_probability`**. It uses the same Bayesian network as the Phase 3 employee networks: a hidden node *Violation*
with one child per signal (approvals per check, self-approval, approvals concentrated on one employee, approved voids per check).
For each signal, empirical Bayes gives *h* = P(the manager's true rate is above the 90th percentile of the managers active that week);
`odds(violation | signals) = odds(3 %) · Π [h·0.5/0.10 + (1−h)·0.5/0.90]`. Managers with fewer than 10 approvals that week get no risk.

The weights are reasonable assumptions, not fitted on confirmed cases (none exist yet). **The probability ranks who to review first; it is
not proof of fraud.**

### Run it

```bash
# laptop, on a SQL warehouse (dry run first: checks the variables, touches nothing)
export DATABRICKS_WAREHOUSE_ID=<warehouse id>
python src/transformations/run_sql.py src/transformations/gold/final/employee_risk_week.sql --dry-run --var target=<catalog>.<schema>.employee_risk_week
python src/transformations/run_sql.py src/transformations/gold/final/stakeholder_views.sql --dry-run --var schema=<catalog>.<schema>
# or the whole weekly job, with the bundle
databricks bundle validate --profile <profile>
databricks bundle deploy -t dev --profile <profile>
```

## Demo (`demo/`)

`demo/index.html` reproduces the Power BI report's layout (white header with menu and logos, dark filter band, KPI cards on the left,
2–3 charts per row in white frames, every title a question) with five pages: General, Risk, Employee expedient, Final tables &
stakeholder views, and Thursday emails. Open it from disk or serve the folder (`python -m http.server -d demo`).
Screenshots in `demo/screens/`.

`demo/build_data.py` rebuilds `demo/data.js` with read-only queries (the SELECT of `employee_risk_week.sql`, `gold.fraud_manager_week`
scored by `manager_risk_week.py`, `semantic.review_signals`, the AI expedients) plus the Power BI project's Parquet copies.
**People and restaurants are anonymized** (`E-0001`, `M-001`, `Restaurant 001`), and the script fails its leak check if a real name
or restaurant name reaches the output.

## Presentation (`presentation/`)

`python presentation/build.py` → `presentation/dist/index.html` (one self-contained file). 21 steps, about 5 minutes:
cover → the question → the model (Bayesian network, week after week) → the solution (who gets what, with screenshots of each
deliverable) → how it runs → questions. Speaker notes: `presentation/SPEAKER_NOTES.md`.

## Repository layout

```
databricks.yml                      bundle
resources/pipelines/                silver pipeline
resources/jobs/final_tables.yml     weekly job (silver → gold → final → views → emails)
src/transformations/silver/         streaming tables
src/transformations/gold/           fraud tables by day and week (+ check facts for the model)
src/transformations/gold/final/     employee_risk_week · manager_risk_week · stakeholder_views
src/transformations/run_sql.py      runs the SQL on a warehouse (with --dry-run)
src/transformations/run_in_job.py   runs the same SQL inside the job
emails/                             Thursday emails (builder + format)
demo/                               dashboards, expedient, tables and emails demo
presentation/                       final deck
```
