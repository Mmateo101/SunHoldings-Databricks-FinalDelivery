"""SQL of every table in the Power BI model (read-only SELECTs against Unity Catalog).

Same sources as shared/build_data.py, the script that feeds the HTML dashboards (02 General, 03 Risk, 04 Expedient):
  * General: semantic.fct_check, silver.payments / checks / voids, gold.discount_events, semantic.dim_* (aggregated per
    store x day x revenue center x hour, so the model stays small).
  * Risk + Expedient: the final tables <final schema>.employee_risk_week and manager_risk_week, semantic.review_signals,
    gold.discount_events (who approved each employee's discounts) and the AI expedients table.
Placeholders replaced by Power Query parameters: {cat} = Catalog, {final} = Final schema, {ai} = AI expedients table.
People and restaurants are anonymized in SQL with the same rule as build_data.py: Restaurant 001.. by location_id,
E-0001.. / M-001.. by the SHA-256 order of the id. No names are loaded.
Column spec: (source column, model column, type, options). Types: date, int, double, text, bool.
"""

RC_GROUP = """CASE WHEN r.revenue_center_name = 'In-Store' THEN 'In-Store'
         WHEN r.revenue_center_name = 'To Go' THEN 'To Go'
         WHEN r.revenue_center_name IN ('Online', 'Online AS') OR r.revenue_center_name LIKE 'Olo%' THEN 'Online'
         WHEN r.revenue_center_name = 'Door Dash' THEN 'DoorDash'
         WHEN r.revenue_center_name = 'Uber Eats' THEN 'Uber Eats'
         ELSE 'Other delivery & catering' END"""

SALT = 'stack-overflow-final'   # same salt as shared/build_data.py, so the labels match the HTML dashboards
H = {'hidden': True}
PCT = {'format': '0.0%'}
USD = {'format': r'\$#,0'}
N0 = {'format': '#,0'}

TABLES = {
    # ------------------------------------------------------------------ dimensions
    'Calendar': dict(
        origin='semantic.dim_date. Weeks run Thursday to Wednesday (fraud_week_start)',
        sql="""SELECT business_date, fraud_week_start AS week_start, date_format(business_date, 'E') AS weekday,
  ((dayofweek(business_date) + 2) % 7) + 1 AS weekday_number
FROM {cat}.semantic.dim_date""",
        cols=[('business_date', 'Date', 'date', {'format': 'mmm d, yyyy'}), ('week_start', 'week_start', 'date', H),
              ('weekday', 'Weekday', 'text', {'sortBy': 'Weekday number'}), ('weekday_number', 'Weekday number', 'int', H)]),
    'Week': dict(
        origin='semantic.dim_date grouped by week (Thu-Wed). A week with fewer than 7 days in the period is partial',
        sql="""SELECT fraud_week_start AS week_start, date_format(fraud_week_start, 'MMM d') AS week_short,
  concat(date_format(fraud_week_start, 'MMM d'), '–', date_format(date_add(fraud_week_start, 6), 'MMM d')) AS week_label,
  count(*) < 7 AS is_partial
FROM {cat}.semantic.dim_date GROUP BY fraud_week_start""",
        cols=[('week_start', 'week_start', 'date', {'format': 'mmm d, yyyy', 'hidden': True}), ('week_short', 'Week', 'text', {'sortBy': 'week_start'}),
              ('week_label', 'Week (Thu–Wed)', 'text', {'sortBy': 'week_start'}), ('is_partial', 'Partial week', 'bool', {})]),
    'Store': dict(
        origin='semantic.dim_location (restaurants with activity), anonymized as Restaurant 001.. in location_id order',
        sql="""SELECT location_id, concat('Restaurant ', lpad(CAST(row_number() OVER (ORDER BY location_id) AS STRING), 3, '0')) AS restaurant
FROM {cat}.semantic.dim_location WHERE has_activity""",
        cols=[('location_id', 'location_id', 'int', H), ('restaurant', 'Restaurant', 'text', {})]),
    'Channel': dict(
        origin='silver.revenue_centers: revenue-center grouping of the General dashboard, and the 3 "doors" of the Sales strip',
        sql=f"""SELECT r.revenue_center_id, {RC_GROUP} AS revenue_center,
  CASE WHEN r.revenue_center_name = 'In-Store' THEN 'In-store' WHEN r.revenue_center_name = 'To Go' THEN 'To go'
       ELSE 'Delivery & online' END AS door
FROM {{cat}}.silver.revenue_centers r""",
        cols=[('revenue_center_id', 'revenue_center_id', 'int', H), ('revenue_center', 'Revenue center', 'text', {}),
              ('door', 'Door', 'text', {'sortBy': 'Door order'})],
        m_extra='Table.AddColumn(Typed, "Door order", each List.PositionOf({"In-store", "To go", "Delivery & online"}, [Door]), Int64.Type)',
        extra_cols=[('Door order', 'int', H)]),
    'Discount': dict(
        origin='semantic.dim_discount',
        sql="SELECT discount_id, discount_name, CASE WHEN lower(discount_level) = 'check' THEN 'Whole check' ELSE 'One item' END AS level FROM {cat}.semantic.dim_discount",
        cols=[('discount_id', 'discount_id', 'int', H), ('discount_name', 'Code', 'text', {}), ('level', 'Level', 'text', {})]),
    'Employee': dict(
        origin='employees of employee_risk_week, anonymized as E-0001.. (same rule as build_data.py)',
        sql=f"""SELECT employee_id,
  concat('E-', lpad(CAST(row_number() OVER (ORDER BY sha2(concat('{SALT}', CAST(employee_id AS STRING)), 256)) AS STRING), 4, '0')) AS employee
FROM (SELECT DISTINCT employee_id FROM {{cat}}.{{final}}.employee_risk_week)""",
        cols=[('employee_id', 'employee_id', 'int', H), ('employee', 'Employee', 'text', {})]),
    'Manager': dict(
        origin='managers of manager_risk_week, then managers that only appear in gold.discount_events; anonymized as M-001..',
        sql=f"""WITH a AS (SELECT DISTINCT manager_id, 0 AS grp FROM {{cat}}.{{final}}.manager_risk_week),
b AS (SELECT DISTINCT manager_id, 1 AS grp FROM {{cat}}.gold.discount_events
      WHERE manager_id IS NOT NULL AND discount_employee_id IS NOT NULL AND manager_id NOT IN (SELECT manager_id FROM a)),
u AS (SELECT * FROM a UNION ALL SELECT * FROM b)
SELECT manager_id,
  concat('M-', lpad(CAST(row_number() OVER (ORDER BY grp, sha2(concat('{SALT}', CAST(manager_id AS STRING)), 256)) AS STRING), 3, '0')) AS manager
FROM u""",
        cols=[('manager_id', 'manager_id', 'int', H), ('manager', 'Manager', 'text', {})]),

    # ------------------------------------------------------------------ General facts (aggregated)
    'Sales': dict(
        origin='semantic.fct_check per store x day x revenue center x hour (General: sales, checks, discounts)',
        sql="""SELECT location_id, business_date, revenue_center_id, open_hour AS hour,
  count(*) AS checks, CAST(sum(gross_sales) AS DOUBLE) AS gross_sales,
  CAST(sum(recorded_discount_amount) AS DOUBLE) AS discount_amount,
  count_if(discount_complete AND has_positive_discount) AS discounted_checks
FROM {cat}.semantic.fct_check
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('hour', 'hour', 'int', H), ('checks', 'check_count', 'int', H), ('gross_sales', 'gross_sales', 'double', H),
              ('discount_amount', 'discount_amount', 'double', H), ('discounted_checks', 'discounted_checks', 'int', H)]),
    'Payments': dict(
        origin='silver.payments + silver.checks: tips on card, Olo and gift card, and how each check ended (General: Tips & voids)',
        sql="""WITH base AS (
  SELECT p.location_id, p.business_date, p.tip, p.amount,
    (p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD') AS tip_tender,
    max(CASE WHEN p.payment_type = 'CASH' THEN 1 ELSE 0 END) OVER (PARTITION BY p.location_id, p.business_date, p.check_id) = 1 AS check_has_cash,
    sum(CASE WHEN p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD' THEN p.tip ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) AS check_card_tip,
    max(CASE WHEN p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD' THEN 1 ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) = 1 AS check_has_tip_tender
  FROM {cat}.silver.payments p
  WHERE p.payment_type <> 'GC Sold'
)
SELECT location_id, business_date,
  CASE WHEN check_card_tip > 0 THEN 'Card, tip left'
       WHEN check_has_cash THEN 'Cash'
       WHEN check_has_tip_tender THEN 'Card, no tip'
       ELSE 'Delivery / other' END AS tip_outcome,
  count(*) AS payments,
  CAST(sum(CASE WHEN tip_tender THEN tip ELSE 0 END) AS DOUBLE) AS rate_tips,
  CAST(sum(CASE WHEN tip_tender THEN amount - tip ELSE 0 END) AS DOUBLE) AS rate_billed
FROM base
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H),
              ('tip_outcome', 'How the check was paid', 'text', {'sortBy': 'Outcome order'}),
              ('payments', 'payments', 'int', H), ('rate_tips', 'rate_tips', 'double', H), ('rate_billed', 'rate_billed', 'double', H)],
        m_extra='Table.AddColumn(Typed, "Outcome order", each List.PositionOf({"Card, tip left", "Card, no tip", "Cash", "Delivery / other"}, [How the check was paid]), Int64.Type)',
        extra_cols=[('Outcome order', 'int', H)]),
    'DiscountUses': dict(
        origin='gold.discount_events per store x day x code (General: which codes cost the most)',
        sql="""SELECT location_id, business_date, discount_id, count(*) AS uses,
  CAST(sum(CASE WHEN amount > 0 THEN amount ELSE 0 END) AS DOUBLE) AS positive_amount
FROM {cat}.gold.discount_events
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('discount_id', 'discount_id', 'int', H),
              ('uses', 'uses', 'int', H), ('positive_amount', 'positive_amount', 'double', H)]),
    'Voids': dict(
        origin='silver.voids per store x day x reason x approval (General: Tips & voids)',
        sql="""SELECT location_id, business_date, void_category,
  CASE WHEN manager_id = employee_id THEN 'Same person' ELSE 'Other' END AS approval,
  count(*) AS voids, CAST(sum(amount) AS DOUBLE) AS void_amount
FROM {cat}.silver.voids
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H),
              ('void_category', 'Void reason', 'text', {}), ('approval', 'Void approval', 'text', {}),
              ('voids', 'void_count', 'int', H), ('void_amount', 'void_amount', 'double', H)]),

    # ------------------------------------------------------------------ Risk + Expedient (final tables)
    'EmployeeWeek': dict(
        origin='<final schema>.employee_risk_week: one row per employee, restaurant and week, with the weekly Bayesian risk',
        sql="""SELECT week_start, employee_id, location_id, checks, CAST(sales AS DOUBLE) AS sales, CAST(discount_amount AS DOUBLE) AS discount_amount,
  discount_frequency, store_discount_share, cash_ratio, risk_percentile, risk_probability, priority,
  CASE priority WHEN 1 THEN 'P1' WHEN 2 THEN 'P2' WHEN 3 THEN 'P3' END AS priority_label,
  CASE trend_status WHEN 'rising' THEN '▲ Rising' WHEN 'spike' THEN '● Spike' WHEN 'falling' THEN '▼ Falling'
       WHEN 'stable' THEN '— Stable' WHEN 'insufficient_history' THEN '· New' ELSE '· n/a' END AS trend,
  reasons
FROM {cat}.{final}.employee_risk_week""",
        cols=[('week_start', 'week_start', 'date', H), ('employee_id', 'employee_id', 'int', H), ('location_id', 'location_id', 'int', H),
              ('checks', 'Checks', 'int', N0), ('sales', 'Sales', 'double', USD), ('discount_amount', 'Discount amount', 'double', USD),
              ('discount_frequency', 'Discount share', 'double', PCT), ('store_discount_share', 'Store usual', 'double', PCT),
              ('cash_ratio', 'Cash or no tip ratio', 'double', {'format': '0.00'}), ('risk_percentile', 'Risk percentile', 'double', PCT),
              ('risk_probability', 'Risk', 'double', {'format': '0%'}), ('priority', 'Priority number', 'int', H),
              ('priority_label', 'Priority', 'text', {'sortBy': 'Priority number'}), ('trend', 'Trend', 'text', {}), ('reasons', 'Why', 'text', {})]),
    'ManagerWeek': dict(
        origin='<final schema>.manager_risk_week: one row per manager, restaurant and week, with the evidence of each signal',
        sql="""SELECT week_start, manager_id, location_id, approved_uses, CAST(approved_amount AS DOUBLE) AS approved_amount, approved_employees,
  self_approval_ratio, concentration_ratio, approved_voids_per_100_checks,
  h_approvals, h_self_approval, h_concentration, h_voids, risk_probability,
  CAST(coalesce(h_approvals, 0) >= 0.5 AS INT) + CAST(coalesce(h_self_approval, 0) >= 0.5 AS INT)
    + CAST(coalesce(h_concentration, 0) >= 0.5 AS INT) + CAST(coalesce(h_voids, 0) >= 0.5 AS INT) AS high_signals
FROM {cat}.{final}.manager_risk_week""",
        cols=[('week_start', 'week_start', 'date', H), ('manager_id', 'manager_id', 'int', H), ('location_id', 'location_id', 'int', H),
              ('approved_uses', 'Approvals', 'int', N0), ('approved_amount', 'Approved amount', 'double', USD),
              ('approved_employees', 'Employees approved', 'int', N0), ('self_approval_ratio', 'Own approvals share', 'double', PCT),
              ('concentration_ratio', 'Share to one employee', 'double', PCT), ('approved_voids_per_100_checks', 'Voids per 100 checks', 'double', {'format': '0.00'}),
              ('h_approvals', 'h_approvals', 'double', H), ('h_self_approval', 'h_self_approval', 'double', H),
              ('h_concentration', 'h_concentration', 'double', H), ('h_voids', 'h_voids', 'double', H),
              ('risk_probability', 'Manager risk', 'double', {'format': '0%'}),
              ('high_signals', 'High signals', 'int', {})]),
    'Signals': dict(
        origin='semantic.review_signals (period_weeks = 1): each signal of the week against the employee\'s usual level',
        sql="""SELECT week_start, employee_id, indicator,
  CASE indicator WHEN 'Checks with a discount and a void' THEN 'Discount + void on one check' WHEN 'Discounts' THEN 'Discounts on many checks'
       ELSE indicator END AS signal,
  CAST(observed AS DOUBLE) AS observed, CAST(expected AS DOUBLE) AS expected, CAST(times_usual AS DOUBLE) AS times_usual
FROM {cat}.semantic.review_signals WHERE period_weeks = 1""",
        cols=[('week_start', 'week_start', 'date', H), ('employee_id', 'employee_id', 'int', H), ('indicator', 'indicator', 'text', H),
              ('signal', 'Signal', 'text', {}), ('observed', 'Observed', 'double', {'format': '#,0'}),
              ('expected', 'Expected', 'double', {'format': '0.00'}), ('times_usual', 'times_usual', 'double', H)]),
    'ManagerHistory': dict(
        origin='gold.discount_events: who approved each employee\'s discounts, from when to when (no org chart exists in the data)',
        sql="""SELECT discount_employee_id AS employee_id, manager_id, location_id,
  min(business_date) AS first_date, max(business_date) AS last_date, count(*) AS approvals,
  count_if(business_date > date_sub(emax, 28)) AS approvals_recent,
  CASE WHEN manager_id = discount_employee_id THEN 'Yes' ELSE '' END AS self_approved
FROM (SELECT *, max(business_date) OVER (PARTITION BY discount_employee_id) AS emax FROM {cat}.gold.discount_events
      WHERE manager_id IS NOT NULL AND discount_employee_id IS NOT NULL)
GROUP BY 1, 2, 3""",
        cols=[('employee_id', 'employee_id', 'int', H), ('manager_id', 'manager_id', 'int', H), ('location_id', 'location_id', 'int', H),
              ('first_date', 'From', 'date', {'format': 'mmm d'}), ('last_date', 'To', 'date', {'format': 'mmm d'}),
              ('approvals', 'approvals', 'int', H), ('approvals_recent', 'approvals_recent', 'int', H),
              ('self_approved', 'Self-approved', 'text', {})]),
    'AIExpedient': dict(
        origin='AI expedients table (ai_query summaries for the top employees of each week)',
        sql="SELECT week_start, employee_id, expedient FROM {ai}",
        cols=[('week_start', 'week_start', 'date', H), ('employee_id', 'employee_id', 'int', H), ('expedient', 'AI summary', 'text', {})]),
}
