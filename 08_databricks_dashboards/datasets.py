"""SQL of every dataset of the three Databricks AI/BI dashboards (read-only SELECTs).

Same sources, rules and anonymization as the Power BI model (07_powerbi/tools/queries.py) and shared/build_data.py:
Restaurant 001.. by location_id, E-0001.. / M-001.. by the SHA-256 order of the id with the same salt. No names are loaded.
Default catalog = applebees_semantic (set with --dataset-catalog), so tables are written as schema.table.
Weeks run Thursday to Wednesday (fraud_week_start)."""

SALT = 'stack-overflow-final'
STORES = ("stores AS (SELECT location_id, concat('Restaurant ', lpad(CAST(row_number() OVER (ORDER BY location_id) AS STRING), 3, '0')) AS restaurant "
          "FROM semantic.dim_location WHERE has_activity)")
WEEKS = ("weeks AS (SELECT business_date, fraud_week_start AS week_start FROM semantic.dim_date "
         "WHERE fraud_week_start IN (SELECT d.fraud_week_start FROM semantic.fct_check f JOIN semantic.dim_date d USING (business_date) "
         "GROUP BY 1 HAVING count(DISTINCT f.business_date) = 7))")   # complete weeks only (the first and last weeks are partial)
EMPS = (f"emps AS (SELECT employee_id, concat('E-', lpad(CAST(row_number() OVER (ORDER BY sha2(concat('{SALT}', CAST(employee_id AS STRING)), 256)) AS STRING), 4, '0')) AS employee "
        "FROM (SELECT DISTINCT employee_id FROM gold.employee_risk_week))")
MGRS = (f"mgrs AS (SELECT manager_id, concat('M-', lpad(CAST(row_number() OVER (ORDER BY grp, sha2(concat('{SALT}', CAST(manager_id AS STRING)), 256)) AS STRING), 3, '0')) AS manager FROM ("
        "SELECT DISTINCT manager_id, 0 AS grp FROM gold.manager_risk_week UNION ALL "
        "SELECT DISTINCT manager_id, 1 AS grp FROM gold.discount_events WHERE manager_id IS NOT NULL AND discount_employee_id IS NOT NULL "
        "AND manager_id NOT IN (SELECT manager_id FROM gold.manager_risk_week)))")
DOOR = ("CASE WHEN r.revenue_center_name = 'In-Store' THEN 'In-store' WHEN r.revenue_center_name = 'To Go' THEN 'To go' "
        "ELSE 'Delivery & online' END")
UNUSUAL_MIN_SIGNALS = 3   # same rule as the Power BI model: a manager is "unusual" with 3+ of the 4 signals high

DATASETS = {
  # ---------------------------------------------------------------- General
  'ds_sales': ('Sales per week, restaurant and door', f"""WITH {STORES}, {WEEKS}
SELECT w.week_start, s.restaurant, {DOOR} AS door,
  count(*) AS checks, CAST(sum(c.gross_sales) AS DOUBLE) AS gross_sales,
  CAST(sum(c.recorded_discount_amount) AS DOUBLE) AS discount_amount,
  count_if(c.discount_complete AND c.has_positive_discount) AS discounted_checks
FROM semantic.fct_check c JOIN weeks w USING (business_date) JOIN stores s USING (location_id)
LEFT JOIN silver.revenue_centers r ON r.revenue_center_id = c.revenue_center_id
GROUP BY ALL"""),
  'ds_hours': ('Sales per weekday and hour', f"""WITH {STORES}, {WEEKS}
SELECT w.week_start, s.restaurant, ((dayofweek(c.business_date) + 2) % 7) + 1 AS weekday_number,
  concat(CAST(((dayofweek(c.business_date) + 2) % 7) + 1 AS STRING), ' ', date_format(c.business_date, 'E')) AS weekday,
  c.open_hour AS hour, CAST(sum(c.gross_sales) AS DOUBLE) AS gross_sales
FROM semantic.fct_check c JOIN weeks w USING (business_date) JOIN stores s USING (location_id)
GROUP BY ALL"""),
  'ds_codes': ('Discount codes per week and restaurant', f"""WITH {STORES}, {WEEKS}
SELECT w.week_start, s.restaurant, d.discount_name AS code,
  CASE WHEN lower(d.discount_level) = 'check' THEN 'Whole check' ELSE 'One item' END AS level,
  count(*) AS uses, CAST(sum(CASE WHEN e.amount > 0 THEN e.amount ELSE 0 END) AS DOUBLE) AS amount
FROM gold.discount_events e JOIN weeks w USING (business_date) JOIN stores s USING (location_id)
LEFT JOIN semantic.dim_discount d ON d.discount_id = e.discount_id
GROUP BY ALL"""),
  'ds_tips': ('How checks were paid and tipped', f"""WITH {STORES}, {WEEKS}, base AS (
  SELECT p.location_id, p.business_date, p.tip, p.amount,
    (p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD') AS tip_tender,
    max(CASE WHEN p.payment_type = 'CASH' THEN 1 ELSE 0 END) OVER (PARTITION BY p.location_id, p.business_date, p.check_id) = 1 AS check_has_cash,
    sum(CASE WHEN p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD' THEN p.tip ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) AS check_card_tip,
    max(CASE WHEN p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD' THEN 1 ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) = 1 AS check_has_tip_tender
  FROM silver.payments p WHERE p.payment_type <> 'GC Sold')
SELECT w.week_start, s.restaurant,
  CASE WHEN check_card_tip > 0 THEN '1 Card, tip left' WHEN check_has_cash THEN '3 Cash'
       WHEN check_has_tip_tender THEN '2 Card, no tip' ELSE '4 Delivery / other' END AS paid,
  count(*) AS payments,
  CAST(sum(CASE WHEN tip_tender THEN tip ELSE 0 END) AS DOUBLE) AS tips,
  CAST(sum(CASE WHEN tip_tender THEN amount - tip ELSE 0 END) AS DOUBLE) AS billed
FROM base b JOIN weeks w USING (business_date) JOIN stores s USING (location_id)
GROUP BY ALL"""),
  'ds_voids': ('Voids per week, restaurant and reason', f"""WITH {STORES}, {WEEKS}
SELECT w.week_start, s.restaurant, v.void_category AS reason,
  CASE WHEN v.manager_id = v.employee_id THEN 'Same person' ELSE 'Other' END AS approval,
  count(*) AS voids, CAST(sum(v.amount) AS DOUBLE) AS void_amount
FROM silver.voids v JOIN weeks w USING (business_date) JOIN stores s USING (location_id)
GROUP BY ALL"""),
  'ds_rest': ('Discount share per restaurant and week, against the chain', f"""WITH {STORES}, {WEEKS},
r AS (SELECT w.week_start, s.restaurant, CAST(sum(c.recorded_discount_amount) AS DOUBLE) AS discount_amount, CAST(sum(c.gross_sales) AS DOUBLE) AS gross_sales
      FROM semantic.fct_check c JOIN weeks w USING (business_date) JOIN stores s USING (location_id) GROUP BY ALL)
SELECT week_start, restaurant, discount_amount, gross_sales, discount_amount / nullif(gross_sales, 0) AS discount_share,
  sum(discount_amount) OVER (PARTITION BY week_start) / nullif(sum(gross_sales) OVER (PARTITION BY week_start), 0) AS chain_share,
  (discount_amount / nullif(gross_sales, 0)) > 1.5 * sum(discount_amount) OVER (PARTITION BY week_start) / nullif(sum(gross_sales) OVER (PARTITION BY week_start), 0) AS out_of_line
FROM r"""),
  # ---------------------------------------------------------------- Risk + Expedient
  'ds_emp': ('Employees per week with the weekly risk (employee_risk_week)', f"""WITH {STORES}, {EMPS}
SELECT e.week_start, s.restaurant, m.employee, e.checks, CAST(e.sales AS DOUBLE) AS sales, CAST(e.discount_amount AS DOUBLE) AS discount_amount,
  e.discount_frequency AS discount_share, e.store_discount_share AS store_usual, e.cash_ratio, e.risk_percentile, e.risk_probability AS risk,
  CASE e.priority WHEN 1 THEN 'P1 High' WHEN 2 THEN 'P2 Medium' WHEN 3 THEN 'P3 Low' ELSE 'Not listed' END AS priority,
  CASE e.trend_status WHEN 'rising' THEN 'Rising' WHEN 'spike' THEN 'Spike' WHEN 'falling' THEN 'Falling'
       WHEN 'stable' THEN 'Stable' WHEN 'insufficient_history' THEN 'New' ELSE 'n/a' END AS trend,
  e.reasons AS why, CAST(e.priority IN (1, 2) AS INT) AS flagged, CAST(e.priority = 1 AS INT) AS p1, CAST(e.priority = 2 AS INT) AS p2,
  CAST(e.priority IS NOT NULL AS INT) AS listed, CAST(e.risk_probability > 0.5 AS INT) AS above_50
FROM gold.employee_risk_week e JOIN stores s USING (location_id) JOIN emps m USING (employee_id)"""),
  'ds_mgr': ('Managers per week with the 4 approval signals (manager_risk_week)', f"""WITH {STORES}, {MGRS}
SELECT g.week_start, s.restaurant, m.manager, g.approved_uses AS approvals, CAST(g.approved_amount AS DOUBLE) AS approved_amount,
  g.approved_employees, g.self_approval_ratio AS own_approvals_share, g.concentration_ratio AS share_to_one_employee,
  g.approved_voids_per_100_checks AS voids_per_100_checks, g.risk_probability AS manager_risk,
  CAST(coalesce(g.h_approvals, 0) >= 0.5 AS INT) AS high_approvals, CAST(coalesce(g.h_self_approval, 0) >= 0.5 AS INT) AS high_self_approval,
  CAST(coalesce(g.h_concentration, 0) >= 0.5 AS INT) AS high_concentration, CAST(coalesce(g.h_voids, 0) >= 0.5 AS INT) AS high_voids,
  CAST(coalesce(g.h_approvals, 0) >= 0.5 AS INT) + CAST(coalesce(g.h_self_approval, 0) >= 0.5 AS INT)
    + CAST(coalesce(g.h_concentration, 0) >= 0.5 AS INT) + CAST(coalesce(g.h_voids, 0) >= 0.5 AS INT) AS high_signals,
  CAST(CAST(coalesce(g.h_approvals, 0) >= 0.5 AS INT) + CAST(coalesce(g.h_self_approval, 0) >= 0.5 AS INT)
    + CAST(coalesce(g.h_concentration, 0) >= 0.5 AS INT) + CAST(coalesce(g.h_voids, 0) >= 0.5 AS INT) >= {UNUSUAL_MIN_SIGNALS} AS INT) AS unusual
FROM gold.manager_risk_week g JOIN stores s USING (location_id) JOIN mgrs m USING (manager_id)"""),
  'ds_sig': ("Each signal of the week against the employee's usual level (review_signals)", f"""WITH {EMPS}
SELECT r.week_start, m.employee,
  CASE r.indicator WHEN 'Checks with a discount and a void' THEN 'Discount + void on one check' WHEN 'Discounts' THEN 'Discounts on many checks'
       ELSE r.indicator END AS signal,
  CAST(r.observed AS DOUBLE) AS observed, CAST(r.expected AS DOUBLE) AS expected, CAST(r.times_usual AS DOUBLE) AS times_usual,
  CAST(r.times_usual >= 2 AS INT) AS high
FROM semantic.review_signals r JOIN emps m USING (employee_id) WHERE r.period_weeks = 1"""),
  'ds_mgrhist': ("Who approved each employee's discounts, from when to when", f"""WITH {STORES}, {EMPS}, {MGRS}
SELECT m.employee, g.manager, s.restaurant, min(e.business_date) AS first_date, max(e.business_date) AS last_date, count(*) AS approvals,
  CASE WHEN e.manager_id = e.discount_employee_id THEN 'Yes' ELSE '' END AS self_approved
FROM gold.discount_events e JOIN emps m ON m.employee_id = e.discount_employee_id JOIN mgrs g ON g.manager_id = e.manager_id
JOIN stores s ON s.location_id = e.location_id
GROUP BY ALL"""),
  'ds_ai': ('AI summary of each top employee', f"""WITH {EMPS}
SELECT a.week_start, m.employee, a.expedient AS ai_summary
FROM workspace.stark_final.ai_expedients a JOIN emps m USING (employee_id)"""),
}
