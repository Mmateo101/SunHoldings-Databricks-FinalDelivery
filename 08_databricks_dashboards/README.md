# 08 · The three dashboards as Databricks AI/BI dashboards (`.lvdash.json`)

The same three dashboards as the HTML (02–04) and the Power BI project (07), built as **Databricks AI/BI (Lakeview)
dashboards**, so they run inside the workspace on the live tables:

| File | Pages | Same as |
|---|---|---|
| `Sun Holdings - General.lvdash.json` | Sales · Discounts · Tips & voids · Restaurants | 02 · Power BI General 1–4 |
| `Sun Holdings - Risk.lvdash.json` | This week · Employees · Managers · Restaurants | 03 · Power BI Risk 1–4 |
| `Sun Holdings - Employee expedient.lvdash.json` | one page per employee | 04 · Power BI Employee expedient |

- **Filters** (Filters page of each dashboard): *Week (Thu–Wed)*, default the week of Aug 13 (the latest full week, the one in the
  emails and the presentation), and *Restaurant*. KPIs follow the picked week; the trend charts show every week. The expedient has
  *Search an employee* (default E-0295, the top P1 of that week).
- **Same rules as everywhere:** P1 · High / P2 · Medium / P3 · Low (key on the Risk and Expedient pages); risk starts at 3 % and ranks who to
  review first, it is not proof; a manager is *unusual* with 3 or more of the 4 approval signals high (1 manager in the week of Aug 13);
  a restaurant is *out of line* when its discount share is above 1.5 × the chain in that week.
- **Data:** every dataset is one read-only `SELECT` in [`datasets.py`](datasets.py) on `applebees_semantic` (`semantic`, `silver`, `gold`,
  final tables `gold.employee_risk_week` / `gold.manager_risk_week`) and `workspace.stark_final.ai_expedients`. People and restaurants
  are anonymized in the SQL with the same rule as `shared/build_data.py` and the Power BI model (E-0001, M-001, Restaurant 001).
- **Look:** Sun Holdings colours (blue → teal from the logo; red / amber only for P1, P2 and what is out of line), a header on every
  page with the title, a one-line explanation and the Sun Holdings logo, KPIs first, then sections. Trend charts show only complete
  weeks (the first and last weeks of the data have 2 days and 1 day). The logo is not in the repo: `deploy.py --logo <image>` embeds it
  (WebP/PNG under ~40 KB, the widget limit); without it the header shows the name in text.
- **Checked:** all 22 datasets run on the warehouse; the week of Aug 13 gives 21 P1, 116 P2, 53 employees above 50 % and 1 unusual
  manager, the same numbers as the presentation.

## Import into a workspace

Either way, the catalog is `applebees_semantic` and the default schema `gold`.

**Script** (creates the dashboards, or updates them in place if they already exist in the folder, and publishes them):

```powershell
pip install databricks-sdk
python deploy.py --warehouse <sql-warehouse-id> --profile DEFAULT --logo <sun-holdings-logo.webp>
```

**By hand:** Dashboards → Create → Import dashboard from file → pick a `.lvdash.json`, then set the warehouse and, in each dataset, the
catalog `applebees_semantic` / schema `gold`.

## Change them

Edit `datasets.py` (SQL) or `build_dashboards.py` (pages and widgets), then:

```powershell
python build_dashboards.py
$env:DATABRICKS_WAREHOUSE_ID = "<sql-warehouse-id>"; python test_datasets.py
python deploy.py --warehouse <sql-warehouse-id>
```
