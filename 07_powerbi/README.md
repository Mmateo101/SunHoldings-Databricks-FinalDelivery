# 07 · Power BI dashboards (.pbip)

This folder holds **three Power BI projects**. Open any `.pbip` in Power BI Desktop.

| Project | Pages | Model | Generator | Details |
|---|---|---|---|---|
| `Sun Holdings Fraud Analysis.pbip` | 9: the three HTML dashboards (General 4 · Risk 4 · Employee expedient 1), same KPIs and names as 02–04 | `Sun Holdings Fraud Analysis.SemanticModel` (final tables `employee_risk_week`, `manager_risk_week`; people anonymized in the SQL) | `tools/` | this file, below |
| `Applebees General Dashboard.pbip` | cover + 7: chain overview, restaurant health, sales, discounts, codes, gratuity & voids, items | `Applebees Dashboards.SemanticModel` (shared by both reports; open one at a time) | `tools_applebees/` | [README_applebees.md](README_applebees.md) |
| `Applebees Risk Dashboard.pbip` | cover + 9: risk overview, restaurant risk, review list, employee detail, employees, managers, outliers, approvals & AI case files, how the model works | same shared model | `tools_applebees/` | [README_applebees.md](README_applebees.md) |

All three validate against the official PBIR schemas (0 errors). The two Applebees reports were also tested against the engine
(181 visuals, 0 errors, 0 empty, local snapshot). Connection: every model has `Host` and `HTTP path` parameters with placeholders;
set them to your workspace and SQL warehouse, then **Refresh** and sign in with a Databricks personal access token.

---

## Sun Holdings Fraud Analysis (9 pages)

One Power BI project, **Sun Holdings Fraud Analysis**, with the three HTML dashboards as 9 pages:

| Page | Same as | KPI strip (first card = hero) | Two big visuals |
|---|---|---|---|
| General · Sales | 02 · Sales | Gross sales · Checks · Average check · where the sales come from (100 % bar) | Sales per week · When do we sell (weekday × hour) |
| General · Discounts | 02 · Discounts | Given in discounts · Share of sales · Checks with a discount · whole check vs one item | Discount share week by week (restaurant vs chain) · Codes that cost the most |
| General · Tips & voids | 02 · Tips & voids | Card tip rate · how guests paid and tipped · Items voided · Voids approved by the same person | Card tip rate per week · Why items were voided |
| General · Restaurants | 02 · Restaurants | Restaurants out of line · Chain share · who gave the discounts · Focus restaurant rank | Restaurants that discount the most · Is the focus restaurant out of line every week? |
| Risk · This week | 03 · This week | P1 · P2 · are the flagged getting worse (trend split) · Managers approving unusually | Who goes first and why (list) · P1 per week |
| Risk · Employees | 03 · Employees | On the list · median discount share · new vs repeating · most common signal | What puts them on the list · The list |
| Risk · Managers | 03 · Managers | Unusual managers · Managers scored · approvals by the unusual · Discounts approved | Manager risk top 10 · What makes them unusual |
| Risk · Restaurants | 03 · Restaurants | Restaurants with P1 · with P1 or P2 · focus restaurant · unusual managers there | Where the flagged are (P1/P2) · Who is flagged at the focus restaurant |
| Employee expedient | 04 | Risk + priority · Works at · Current manager · Own history · Weeks at P1/P2 | Managers over time · 4 weekly charts vs a typical employee · What is unusual · Why + AI summary |

A dark bar on top of every page is the page navigator. Every Risk and Expedient page shows the priority key in the footer:

- **P1 · High** — review first: top 5 % of the week's risk ranking AND rising or spiking against their own history.
- **P2 · Medium** — review next: top 5 % but stable/falling, OR rising against their own history while outside the top 5 %.
- **P3 · Low** — watch: between top 5 % and top 10 %, OR a one-week spike outside the top 5 %.
- **Risk** = P(fraud | data). It starts at 3 % for everyone before the week's data; it ranks who to review first, it is not proof.

## How it works

- **Filters.** *Week (Thu–Wed)* is synced on every page; leave it empty to see the latest week (latest full week on General,
  latest scored week on Risk and the expedient). Every KPI compares the picked week with the week before. *Restaurant* filters
  General 1–3 and Risk 1–3. The two *Restaurants* pages use a *Focus restaurant* picker instead (empty = the top restaurant),
  so the ranking always shows every restaurant. The expedient has *Search an employee*.
- **Data.** Every table is one read-only `SELECT` (in `tools/queries.py`) against Unity Catalog, imported through the Databricks
  connector. The final tables `employee_risk_week` and `manager_risk_week` feed Risk and the expedient; `semantic.fct_check`,
  `silver.payments`, `silver.voids` and `gold.discount_events` feed General (aggregated per restaurant × day). People and
  restaurants are anonymized **in the SQL** with the same rule as `shared/build_data.py` (E-0001, M-001, Restaurant 001),
  so the labels match the HTML dashboards. No names are loaded.
- **Model.** 21 tables, 171 measures (one for every KPI of the HTML dashboards, plus its "(week)", "(last week)" and "(change)"
  versions and the colour measures), 25 relationships.

## Open it and point it at Databricks

1. Open `Sun Holdings Fraud Analysis.pbip` in Power BI Desktop (recent version with PBIR / TMDL enabled).
2. *Transform data → Edit parameters*: set **Host** (`<your-workspace>.cloud.databricks.com`) and **HTTP path**
   (`/sql/1.0/warehouses/<warehouse-id>`) of a SQL warehouse. The other parameters already have the challenge values:
   *Catalog* `applebees_semantic`, *Final schema* `gold`, *AI expedients table*, *Data source* `Databricks`.
3. *Refresh*. Sign in with your Databricks account (OAuth or a personal access token) when asked. Do not save credentials in the project.

**Local test mode** (no warehouse at hand): `python tools/export_local.py` writes `_local_data/*.parquet` (gitignored; it needs the
team's private SQL helper), then set *Data source* = `Local folder` and *Local folder* = that folder.

## Regenerate

The project is **written by Python**; change the generators, not the files Desktop saves.

```
python tools/gen_model.py        # .SemanticModel (TMDL): parameters, Power Query, measures, relationships
python tools/gen_report.py       # .Report (PBIR): 9 pages, visuals, synced slicers, theme
python tools/download_schemas.py "Sun Holdings Fraud Analysis.Report" "%TEMP%\pbir-schemas"
python tools/validate_report.py  "Sun Holdings Fraud Analysis.Report" "%TEMP%\pbir-schemas" "Sun Holdings Fraud Analysis.SemanticModel/definition"
```

Close Desktop first (`tools/desktop_guard.py` stops the generators if the project is open). `gen_model.py --local` writes your local
folder path into the parameters: run it without `--local` again before committing.

**Last validation:** 362 report files checked against the official PBIR schemas (visualContainer 2.4.0, page 2.1.0, report 3.3.0)
and every field cross-checked against the model: **0 errors**. Every SQL in `queries.py` was run read-only on the warehouse
(all 16 tables return rows). The project was not opened in Power BI Desktop by the generator; open it once and refresh to confirm.

## Left out / differences with the HTML

- **"Managers approving unusually" = 3 or more of the 4 manager signals high** (h ≥ 0.5), the rule agreed on 2026-12-07
  (`UNUSUAL_MIN_SIGNALS` in `gen_model.py`). The HTML dashboards still use risk ≥ 10 % (about 2 of 4 signals), so their counts are higher
  (17 vs 1 in the week of Aug 13).
- Clicking a person does not open the expedient (no drill-through yet): pick the employee in the expedient's search box.
- General · Discounts: the third card always shows *Checks with a discount* (the HTML switches to the chain share when one restaurant is picked).
- General · Tips & voids: void reasons are the top 10 reasons (the HTML groups the rest as *Other*).
- No reference line for the chain on the restaurant ranking; the chain share is in the KPI card. No row-level security yet
  (`stakeholder_scope` is empty), so the "who gets what" split is done by sharing, not by the model.
- Bars drawn as custom SVG in the HTML (manager timeline in the expedient, P1/P2 bars per restaurant) are a table and a stacked bar here.
