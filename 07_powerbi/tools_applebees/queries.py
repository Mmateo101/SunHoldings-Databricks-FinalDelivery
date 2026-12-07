"""SQL of every table in the Power BI model (read-only SELECTs against Unity Catalog).

Each query keeps the logic of the Lakeview dataset it replaces (named in `origin`), at an aggregated grain so the model
stays small. `{cat}` is replaced by the catalog parameter (Power Query) or by 'applebees_semantic' (export_local.py).
Column spec: (source column, model column, type, options). Types: date, int, double, text, bool.
Used by gen_model.py (Power Query + TMDL) and export_local.py (Parquet files for the 'Local folder' test mode).
"""

# Revenue-center grouping of the Applebee's General dashboard (ds_checks, ds_flow, ds_items_checks)
RC_GROUP = """CASE WHEN r.revenue_center_name = 'In-Store' THEN 'In-Store'
         WHEN r.revenue_center_name = 'To Go' THEN 'To Go'
         WHEN r.revenue_center_name IN ('Online', 'Online AS') OR r.revenue_center_name LIKE 'Olo%' THEN 'Online'
         WHEN r.revenue_center_name = 'Door Dash' THEN 'DoorDash'
         WHEN r.revenue_center_name = 'Uber Eats' THEN 'Uber Eats'
         ELSE 'Other delivery & catering' END"""

APPROVAL_DISC = """CASE WHEN e.manager_id = 0 THEN 'No manager recorded'
    WHEN e.manager_id = e.discount_employee_id THEN 'Self-approved'
    ELSE 'Approved by another person' END"""

# Latest completed run of the weekly review model (same filter as the Weekly Review List dashboard)
REVIEW_RUN = """(SELECT * FROM {cat}.stark_model_a00841967.review_list_week
   WHERE model_run_id = (SELECT max_by(model_run_id, completed_at) FROM {cat}.stark_model_a00841967.review_list_runs WHERE status = 'completed'))"""

# Final-presentation layer (early warning, walkouts, approval pairs, AI case files). It lives in the workspace catalog,
# so it is always read by its full name, whatever the Catalog parameter says.
FINAL = 'workspace.stark_final'
SCENARIO_RUN = """(SELECT max_by(model_run_id, completed_at) FROM {cat}.stark_model_a00841967.scenario_model_runs WHERE status = 'completed')"""

H = {'hidden': True}
PCT = {'format': '0.00%'}
USD = {'format': r'\$#,0'}
N0 = {'format': '#,0'}

TABLES = {
    # ------------------------------------------------------------------ dimensions
    'Calendar': dict(
        origin='semantic.dim_date (global date / weekday filters of all three dashboards)',
        sql="""SELECT business_date, date_format(business_date, 'E') AS weekday, ((dayofweek(business_date) + 5) % 7) + 1 AS weekday_number,
  week_start, month_start, fraud_week_start
FROM {cat}.semantic.dim_date""",
        cols=[('business_date', 'Date', 'date', {'format': 'mmm d, yyyy'}), ('weekday', 'Weekday', 'text', {'sortBy': 'Weekday number'}),
              ('weekday_number', 'Weekday number', 'int', H), ('week_start', 'Week', 'date', {'format': 'mmm d'}),
              ('month_start', 'Month', 'date', {'format': 'mmm yyyy'}), ('fraud_week_start', 'fraud_week_start', 'date', {'format': 'mmm d', 'hidden': True})]),
    'Store': dict(
        origin='semantic.dim_location (Store filter of the Risk Monitor)',
        sql="SELECT location_id, location_name FROM {cat}.semantic.dim_location WHERE has_activity",
        cols=[('location_id', 'location_id', 'int', H), ('location_name', 'Store', 'text', {})]),
    'Channel': dict(
        origin='silver.revenue_centers + semantic.dim_revenue_center (Channel filter; General revenue-center grouping)',
        sql=f"""SELECT r.revenue_center_id, r.revenue_center_name, coalesce(d.channel_group, 'Unknown') AS channel_group,
  {RC_GROUP} AS revenue_center
FROM {{cat}}.silver.revenue_centers r LEFT JOIN {{cat}}.semantic.dim_revenue_center d USING (revenue_center_id)""",
        cols=[('revenue_center_id', 'revenue_center_id', 'int', H), ('revenue_center_name', 'Revenue center (POS)', 'text', {}),
              ('channel_group', 'Channel', 'text', {}), ('revenue_center', 'Revenue center', 'text', {})]),
    'Discount': dict(
        origin='semantic.dim_discount (ds_codes, ds_codes_unconfirmed)',
        sql="""SELECT discount_id, discount_name, discount_level, research_confidence, research_status, program_scope, presence_pattern,
  left(web_meaning, 220) AS web_meaning
FROM {cat}.semantic.dim_discount""",
        cols=[('discount_id', 'discount_id', 'int', H), ('discount_name', 'Code', 'text', {}), ('discount_level', 'Level', 'text', {}),
              ('research_confidence', 'Meaning confidence', 'text', {}), ('research_status', 'Research status', 'text', {}),
              ('program_scope', 'Program scope', 'text', {}), ('presence_pattern', 'When used', 'text', {}),
              ('web_meaning', 'What the research found', 'text', {})]),
    'Employee': dict(
        origin='employees of the review model and of semantic.kpi_employee (one row per employee)',
        sql=f"""SELECT employee_id, max(employee_name) AS employee_name FROM (
  SELECT employee_id, employee_name FROM {REVIEW_RUN} AS src
  UNION ALL
  SELECT employee_id, employee_name FROM {{cat}}.semantic.kpi_employee WHERE is_kpi_eligible
  UNION ALL
  SELECT employee_id, employee_name FROM {{cat}}.semantic.dim_employee
  WHERE employee_id IN (SELECT employee_id FROM {{cat}}.semantic.review_signals UNION SELECT employee_id FROM {FINAL}.approval_pairs))
GROUP BY employee_id""",
        cols=[('employee_id', 'Employee ID', 'int', {'format': '0'}), ('employee_name', 'Employee name', 'text', {})],
        anonymize={'employee_name': ('Employee ', 'employee_id')}),

    # ------------------------------------------------------------------ facts (aggregated)
    'Sales': dict(
        origin='General ds_checks / ds_trend_checks + Risk ds_daily (gold.check_facts = semantic.fct_check, checked row by row)',
        sql="""SELECT s.location_id, s.business_date, s.revenue_center_id, s.open_hour AS hour, s.daypart,
  count(*) AS checks, CAST(sum(s.guest_count) AS DOUBLE) AS guests,
  CAST(sum(s.gross_sales) AS DOUBLE) AS gross_sales,
  CAST(sum(s.rate_gross_component) AS DOUBLE) AS rate_gross, CAST(sum(s.rate_discount_component) AS DOUBLE) AS rate_discount,
  CAST(sum(s.recorded_discount_amount) AS DOUBLE) AS discount_amount,
  sum(f.application_count) AS discount_uses, sum(f.positive_application_count) AS discount_uses_money_off,
  CAST(sum(f.check_discount_known_subtotal) AS DOUBLE) AS check_discount_amount, sum(f.check_application_count) AS check_discount_uses,
  CAST(sum(f.item_discount_known_subtotal) AS DOUBLE) AS item_discount_amount, sum(f.item_application_count) AS item_discount_uses,
  count_if(s.discount_complete AND s.has_positive_discount) AS discounted_checks, count_if(s.discount_complete) AS discount_complete_checks
FROM {cat}.semantic.fct_check s
JOIN {cat}.gold.check_facts f USING (location_id, business_date, check_id)
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('hour', 'hour', 'int', H), ('daypart', 'Daypart', 'text', {'sortBy': 'Daypart order'}),
              ('checks', 'check_count', 'int', H), ('guests', 'guests', 'double', H), ('gross_sales', 'gross_sales', 'double', H),
              ('rate_gross', 'rate_gross', 'double', H), ('rate_discount', 'rate_discount', 'double', H), ('discount_amount', 'discount_amount', 'double', H),
              ('discount_uses', 'discount_uses', 'int', H), ('discount_uses_money_off', 'discount_uses_money_off', 'int', H),
              ('check_discount_amount', 'check_discount_amount', 'double', H), ('check_discount_uses', 'check_discount_uses', 'int', H),
              ('item_discount_amount', 'item_discount_amount', 'double', H), ('item_discount_uses', 'item_discount_uses', 'int', H),
              ('discounted_checks', 'discounted_checks', 'int', H), ('discount_complete_checks', 'discount_complete_checks', 'int', H)],
        m_extra='Table.AddColumn(Typed, "Daypart order", each List.PositionOf({"Other", "Lunch", "Afternoon", "Dinner", "Late"}, [Daypart]), Int64.Type)',
        extra_cols=[('Daypart order', 'int', H)]),
    'Payments': dict(
        origin='General ds_tips / ds_trend_tips (Risk ds_tips = the "Credit card" rows)',
        sql="""WITH base AS (
  SELECT p.location_id, p.business_date, hour(c.open_time) AS hour_of_day, c.revenue_center_id,
    CASE WHEN p.is_credit_card THEN 'Credit card'
         WHEN upper(p.payment_type) LIKE 'OLO%' THEN 'Online (Olo)'
         WHEN p.payment_type = 'GIFT CARD' THEN 'Gift card'
         WHEN p.payment_type = 'CASH' THEN 'Cash'
         WHEN upper(p.payment_type) IN ('DOORDASH', 'UBEREATS', 'GRUBHUB', 'POSTMATES', 'EZCATER',
              'DELIVERLOGIC', 'FOODJA', 'BITESQUAD', 'WOTW') THEN 'Delivery partner'
         ELSE 'Other' END AS payment_method,
    p.amount, p.tip,
    row_number() OVER (PARTITION BY p.location_id, p.business_date, p.check_id ORDER BY p.payment_ordinal) = 1 AS first_payment,
    max(CASE WHEN p.payment_type = 'CASH' THEN 1 ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) = 1 AS check_has_cash,
    sum(CASE WHEN p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD' THEN p.tip ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) AS check_card_tip,
    max(CASE WHEN p.is_credit_card OR upper(p.payment_type) LIKE 'OLO%' OR p.payment_type = 'GIFT CARD' THEN 1 ELSE 0 END)
      OVER (PARTITION BY p.location_id, p.business_date, p.check_id) = 1 AS check_has_tip_tender
  FROM {cat}.silver.payments p
  JOIN {cat}.silver.checks c USING (location_id, business_date, check_id)
  WHERE p.payment_type <> 'GC Sold'
)
SELECT b.location_id, b.business_date, b.revenue_center_id, b.hour_of_day AS hour, b.payment_method,
  CASE WHEN b.check_card_tip > 0 THEN 'Tip left by card'
       WHEN b.check_has_cash THEN 'Paid in cash (tip unknown)'
       WHEN b.check_has_tip_tender THEN 'Paid by card, no tip'
       ELSE 'Delivery partner or other (no tip possible)' END AS tip_outcome,
  count(*) AS payments,
  CAST(sum(b.tip) AS DOUBLE) AS tips,
  CAST(sum(b.amount - b.tip) AS DOUBLE) AS billed,
  CAST(sum(CASE WHEN b.payment_method IN ('Credit card', 'Online (Olo)', 'Gift card') THEN b.tip ELSE 0 END) AS DOUBLE) AS rate_tips,
  CAST(sum(CASE WHEN b.payment_method IN ('Credit card', 'Online (Olo)', 'Gift card') THEN b.amount - b.tip ELSE 0 END) AS DOUBLE) AS rate_billed,
  sum(CASE WHEN b.first_payment THEN 1 ELSE 0 END) AS checks,
  sum(CASE WHEN b.first_payment AND b.check_has_cash THEN 1 ELSE 0 END) AS checks_with_cash
FROM base b
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('hour', 'hour', 'int', H), ('payment_method', 'Payment method', 'text', {}), ('tip_outcome', 'Tip outcome', 'text', {}),
              ('payments', 'payments', 'int', H), ('tips', 'tips', 'double', H), ('billed', 'billed', 'double', H),
              ('rate_tips', 'rate_tips', 'double', H), ('rate_billed', 'rate_billed', 'double', H),
              ('checks', 'checks', 'int', H), ('checks_with_cash', 'checks_with_cash', 'int', H)]),
    'MoneyFlow': dict(
        origin='General ds_flow (Sankey: revenue center -> component -> destination); one row per Sankey link',
        sql=f"""WITH chk AS (
  SELECT f.location_id, f.business_date, f.check_id, c.revenue_center_id, f.gross_sales, f.recorded_discount_amount AS discount
  FROM {{cat}}.gold.check_facts f
  JOIN {{cat}}.silver.checks c USING (location_id, business_date, check_id)
),
tax AS (SELECT location_id, business_date, check_id, sum(amount) AS tax FROM {{cat}}.silver.taxes GROUP BY ALL),
tip AS (SELECT location_id, business_date, check_id, sum(tip) AS tip FROM {{cat}}.silver.payments
        WHERE payment_type <> 'GC Sold' GROUP BY ALL),
per AS (
  SELECT chk.business_date, chk.revenue_center_id,
    CAST(sum(chk.gross_sales) AS DOUBLE) AS gross, CAST(sum(chk.discount) AS DOUBLE) AS discount,
    CAST(sum(coalesce(tax.tax, 0)) AS DOUBLE) AS tax, CAST(sum(coalesce(tip.tip, 0)) AS DOUBLE) AS tip
  FROM chk
  LEFT JOIN tax USING (location_id, business_date, check_id)
  LEFT JOIN tip USING (location_id, business_date, check_id)
  GROUP BY ALL
),
flow AS (
  SELECT business_date, revenue_center_id, component, destination, amount
  FROM per
  LATERAL VIEW stack(4,
    'Gross sales', 'Discounts (not charged)', discount,
    'Gross sales', 'Net sales (restaurant)', gross - discount,
    'Tax', 'Tax (to government)', tax,
    'Gratuity', 'Gratuity (to staff)', tip) s AS component, destination, amount
)
SELECT f.business_date, f.revenue_center_id, rc.revenue_center AS source, f.component AS target, sum(f.amount) AS amount
FROM flow f JOIN (SELECT revenue_center_id, {RC_GROUP} AS revenue_center FROM {{cat}}.silver.revenue_centers r) rc USING (revenue_center_id)
GROUP BY ALL
UNION ALL
SELECT business_date, revenue_center_id, component AS source, destination AS target, sum(amount) AS amount
FROM flow GROUP BY ALL""",
        cols=[('business_date', 'business_date', 'date', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('source', 'From', 'text', {}), ('target', 'To', 'text', {}), ('amount', 'amount', 'double', H)]),
    'DiscountUses': dict(
        origin='Risk ds_discount_usage / ds_top_codes / ds_key_codes + General ds_top_discounts(_level) (gold.discount_events)',
        sql=f"""SELECT e.location_id, e.business_date, c.revenue_center_id, e.discount_id,
  {APPROVAL_DISC} AS approval_type,
  count(*) AS uses, CAST(sum(e.amount) AS DOUBLE) AS discount_amount,
  CAST(sum(CASE WHEN e.amount > 0 THEN e.amount ELSE 0 END) AS DOUBLE) AS positive_amount
FROM {{cat}}.gold.discount_events e
JOIN {{cat}}.silver.checks c USING (location_id, business_date, check_id)
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('discount_id', 'discount_id', 'int', H), ('approval_type', 'Approval', 'text', {}),
              ('uses', 'uses', 'int', H), ('discount_amount', 'discount_amount', 'double', H), ('positive_amount', 'positive_amount', 'double', H)]),
    'Voids': dict(
        origin='Risk ds_voids (silver.voids)',
        sql="""SELECT v.location_id, v.business_date, c.revenue_center_id, v.void_category,
  CASE WHEN v.manager_id = 0 THEN 'No manager recorded'
    WHEN v.manager_id = v.employee_id THEN 'Self-approved'
    ELSE 'Approved by another person' END AS approval_type,
  count(*) AS voids, CAST(sum(v.amount) AS DOUBLE) AS void_amount
FROM {cat}.silver.voids v
JOIN {cat}.silver.checks c USING (location_id, business_date, check_id)
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('void_category', 'Void reason', 'text', {}), ('approval_type', 'Void approval', 'text', {}),
              ('voids', 'void_count', 'int', H), ('void_amount', 'void_amount', 'double', H)]),
    'TipDistribution': dict(
        origin='General ds_tip_distribution (in-store checks paid only with tip-recording tenders), per day so the date filter applies',
        sql="""WITH p AS (
  SELECT location_id, business_date, check_id, sum(tip) AS tip, sum(amount - tip) AS billed,
    bool_and(is_credit_card OR upper(payment_type) LIKE 'OLO%' OR payment_type = 'GIFT CARD') AS tip_tenders
  FROM {cat}.silver.payments
  WHERE payment_type <> 'GC Sold'
  GROUP BY ALL
),
base AS (
  SELECT p.business_date, c.traffic_count, p.tip / p.billed AS tip_pct
  FROM p
  JOIN {cat}.silver.checks c USING (location_id, business_date, check_id)
  JOIN {cat}.silver.revenue_centers r ON r.revenue_center_id = c.revenue_center_id
  WHERE r.revenue_center_name = 'In-Store' AND p.tip_tenders AND p.billed > 0 AND c.traffic_count > 0
),
g AS (
  SELECT business_date, 'All parties' AS party_size, tip_pct FROM base
  UNION ALL
  SELECT business_date, CASE WHEN traffic_count <= 3 THEN 'Up to 3 guests'
              WHEN traffic_count <= 6 THEN 'Over 3 to 6 guests'
              ELSE 'Over 6 guests' END, tip_pct
  FROM base
)
SELECT business_date, party_size, CAST(least(floor(tip_pct * 100), 50) / 100.0 AS DOUBLE) AS tip_pct, count(*) AS checks
FROM g GROUP BY ALL""",
        cols=[('business_date', 'business_date', 'date', H), ('party_size', 'Party size', 'text', {'sortBy': 'Party order'}),
              ('tip_pct', 'Tip as % of the check', 'double', {'format': '0%'}), ('checks', 'checks', 'int', H)],
        m_extra='Table.AddColumn(Typed, "Party order", each List.PositionOf({"All parties", "Up to 3 guests", "Over 3 to 6 guests", "Over 6 guests"}, [Party size]), Int64.Type)',
        extra_cols=[('Party order', 'int', H)]),
    'ItemsChecks': dict(
        origin='General ds_items_checks / ds_trend_items (no store column, as in the original)',
        sql="""WITH li AS (
  SELECT location_id, business_date, check_id,
    sum(CASE WHEN gross_price > 0 AND quantity > 0 AND major_cat_name <> 'MISC' THEN quantity ELSE 0 END) AS items,
    sum(CASE WHEN gross_price > 0 AND quantity > 0 AND major_cat_name <> 'MISC' THEN gross_price ELSE 0 END) AS items_sales
  FROM {cat}.silver.check_items
  GROUP BY ALL
),
base AS (
  SELECT f.business_date, hour(c.open_time) AS hour_of_day, c.revenue_center_id,
    CASE WHEN c.traffic_count <= 0 THEN 'Not recorded'
         WHEN c.traffic_count <= 3 THEN 'Up to 3 guests'
         WHEN c.traffic_count <= 6 THEN 'Over 3 to 6 guests'
         ELSE 'Over 6 guests' END AS party_size,
    coalesce(li.items, 0) AS items, coalesce(li.items_sales, 0) AS items_sales
  FROM {cat}.gold.check_facts f
  JOIN {cat}.silver.checks c USING (location_id, business_date, check_id)
  LEFT JOIN li USING (location_id, business_date, check_id)
)
SELECT business_date, hour_of_day AS hour, revenue_center_id, party_size,
  CASE WHEN round(items) >= 15 THEN 15 ELSE CAST(round(items) AS INT) END AS items_on_check,
  count(*) AS checks, CAST(sum(items) AS DOUBLE) AS items, CAST(sum(items_sales) AS DOUBLE) AS items_sales
FROM base
GROUP BY ALL""",
        cols=[('business_date', 'business_date', 'date', H), ('hour', 'hour', 'int', H), ('revenue_center_id', 'revenue_center_id', 'int', H),
              ('party_size', 'Guests on the check', 'text', {'sortBy': 'Guests order'}), ('items_on_check', 'items_on_check', 'int', H),
              ('checks', 'checks', 'int', H), ('items', 'items', 'double', H), ('items_sales', 'items_sales', 'double', H)],
        m_extra='Table.AddColumn(Table.AddColumn(Typed, "Paid items on the check", each if [items_on_check] >= 15 then "15+" else Text.From([items_on_check]), type text), "Guests order", each List.PositionOf({"Up to 3 guests", "Over 3 to 6 guests", "Over 6 guests", "Not recorded"}, [Guests on the check]), Int64.Type)',
        extra_cols=[('Paid items on the check', 'text', {'sortBy': 'items_on_check'}), ('Guests order', 'int', H)]),
    'ItemCategories': dict(
        origin='General ds_items_categories (silver.check_items, paid items only)',
        sql="""SELECT location_id, business_date, initcap(major_cat_name) AS category,
  CAST(sum(quantity) AS DOUBLE) AS items, CAST(sum(gross_price) AS DOUBLE) AS items_sales
FROM {cat}.silver.check_items
WHERE gross_price > 0 AND quantity > 0 AND major_cat_name <> 'MISC'
GROUP BY ALL""",
        cols=[('location_id', 'location_id', 'int', H), ('business_date', 'business_date', 'date', H), ('category', 'Category', 'text', {}),
              ('items', 'items', 'double', H), ('items_sales', 'items_sales', 'double', H)]),
    'TopItems': dict(
        origin='General ds_top_items_units (per day; the top 10 is a measure)',
        sql="""SELECT business_date, item_name, CAST(sum(quantity) AS DOUBLE) AS units, CAST(sum(gross_price) AS DOUBLE) AS sales
FROM {cat}.silver.check_items
WHERE gross_price > 0 AND quantity > 0 AND major_cat_name <> 'MISC'
GROUP BY ALL""",
        cols=[('business_date', 'business_date', 'date', H), ('item_name', 'Item', 'text', {}), ('units', 'units', 'double', H), ('sales', 'sales', 'double', H)]),

    # ------------------------------------------------------------------ full-period KPI tables (only the store filter applies)
    'StoreKPI': dict(
        origin='Risk ds_location_kpi (semantic.kpi_location)',
        sql="""SELECT location_id, location_name, CASE WHEN is_outlier THEN 'Outlier' ELSE 'Within range' END AS status, discount_rate,
  CAST(gross_sales AS DOUBLE) AS gross_sales, CAST(discount_amount AS DOUBLE) AS discount_amount, checks,
  discounted_check_frequency, CAST(average_positive_discount AS DOUBLE) AS average_positive_discount, approving_managers, discounting_employees,
  unspecified_manager_uses, self_approved_uses, voids, void_amount, card_tip_rate, outlier_threshold, peer_median_rate
FROM {cat}.semantic.kpi_location""",
        cols=[('location_id', 'location_id', 'int', H), ('location_name', 'Store name', 'text', {}), ('status', 'Store status', 'text', {}),
              ('discount_rate', 'Store discount rate', 'double', PCT), ('gross_sales', 'Store gross sales', 'double', USD), ('discount_amount', 'Store discount amount', 'double', USD),
              ('checks', 'Store checks', 'int', N0), ('discounted_check_frequency', 'Store checks with a discount', 'double', PCT),
              ('average_positive_discount', 'Average discount', 'double', {'format': r'\$#,0.00'}), ('approving_managers', 'Approving managers', 'int', N0),
              ('discounting_employees', 'Discounting employees', 'int', N0), ('unspecified_manager_uses', 'Store discounts without a manager', 'int', N0),
              ('self_approved_uses', 'Self-approved discounts', 'int', N0), ('voids', 'Store voids', 'int', N0), ('void_amount', 'Store void amount', 'double', USD),
              ('card_tip_rate', 'Store card tip rate', 'double', PCT), ('outlier_threshold', 'outlier_threshold', 'double', H), ('peer_median_rate', 'peer_median_rate', 'double', H)]),
    'ManagerKPI': dict(
        origin='Risk ds_manager_kpi (semantic.kpi_manager, eligible managers)',
        sql="""SELECT manager_id, manager_name, location_id, location_name, CASE WHEN is_outlier THEN 'Outlier' ELSE 'Within range' END AS status, approvals,
  employees_approved, CAST(approved_amount AS DOUBLE) AS approved_amount, approved_discount_rate, self_approved_uses, active_days,
  outlier_threshold, peer_median_rate
FROM {cat}.semantic.kpi_manager WHERE is_kpi_eligible""",
        cols=[('manager_id', 'Manager ID', 'int', {'format': '0'}), ('manager_name', 'Manager', 'text', {}), ('location_id', 'location_id', 'int', H),
              ('location_name', 'Manager store', 'text', {}), ('status', 'Manager status', 'text', {}), ('approvals', 'Approvals', 'int', N0),
              ('employees_approved', 'Employees approved', 'int', N0), ('approved_amount', 'Approved amount', 'double', USD),
              ('approved_discount_rate', 'Approved rate', 'double', PCT), ('self_approved_uses', 'Self-approved', 'int', N0),
              ('active_days', 'Active days', 'int', N0), ('outlier_threshold', 'outlier_threshold', 'double', H), ('peer_median_rate', 'peer_median_rate', 'double', H)],
        anonymize={'manager_name': ('Manager ', 'manager_id')}),
    'EmployeeKPI': dict(
        origin='Risk ds_employee_kpi / ds_employee_watchlist / ds_outlier_compare (semantic.kpi_employee, eligible employees)',
        sql="""SELECT employee_id, employee_name, location_id, location_name, CASE WHEN is_outlier THEN 'Outlier' ELSE 'Within range' END AS status,
  CASE WHEN is_outlier THEN 'Outlier employees' ELSE 'Other employees' END AS employee_group,
  checks, gross_sales, discount_uses, CAST(discount_amount AS DOUBLE) AS discount_amount, self_approved_uses, discount_rate,
  discount_uses_per_100_checks, active_weeks, card_tips, card_billed, card_tip_rate, CAST(excess_discount_vs_median AS DOUBLE) AS excess_discount_vs_median,
  outlier_threshold, peer_median_rate
FROM {cat}.semantic.kpi_employee WHERE is_kpi_eligible""",
        cols=[('employee_id', 'employee_id', 'int', H), ('employee_name', 'Employee', 'text', {}), ('location_id', 'location_id', 'int', H),
              ('location_name', 'Employee store', 'text', {}), ('status', 'Employee status', 'text', {}), ('employee_group', 'Group', 'text', {}),
              ('checks', 'Employee checks', 'int', N0), ('gross_sales', 'Employee gross sales', 'double', USD), ('discount_uses', 'discount_uses', 'int', H),
              ('discount_amount', 'Employee discount amount', 'double', USD), ('self_approved_uses', 'Employee self-approved', 'int', N0),
              ('discount_rate', 'Employee discount rate', 'double', PCT), ('discount_uses_per_100_checks', 'Discounts per 100 checks', 'double', {'format': '#,0.0'}),
              ('active_weeks', 'Active weeks', 'int', N0), ('card_tips', 'card_tips', 'double', H), ('card_billed', 'card_billed', 'double', H),
              ('card_tip_rate', 'Employee card tip rate', 'double', PCT), ('excess_discount_vs_median', 'Money above median', 'double', USD),
              ('outlier_threshold', 'outlier_threshold', 'double', H), ('peer_median_rate', 'Store median rate', 'double', PCT)],
        anonymize={'employee_name': ('Employee ', 'employee_id')}),
    'ReviewList': dict(
        origin='Weekly Review List ds_latest / ds_scored / ds_history (latest completed run, every scored employee-week)',
        sql=f"""SELECT week_start, employee_id, employee_name, concat(coalesce(employee_name, 'Employee'), ' · ', employee_id) AS employee_label,
  location_id, location_name, priority,
  CASE priority WHEN 1 THEN '1 · High' WHEN 2 THEN '2 · Medium' WHEN 3 THEN '3 · Watch' END AS priority_label,
  coalesce(priority, 9) AS priority_order, reasons, bayes_probability, bayes_percentile, bayes_plausible_min, bayes_plausible_max,
  CAST(least(floor(bayes_probability * 10), 9) / 10.0 AS DOUBLE) AS probability_band,
  CASE ts_status WHEN 'stable' THEN 'Stable' WHEN 'rising' THEN 'Rising' WHEN 'spike' THEN 'Spike' WHEN 'falling' THEN 'Falling'
    WHEN 'insufficient_history' THEN 'Not enough history' WHEN 'not_evaluated' THEN 'Not evaluated' ELSE ts_status END AS ts_status,
  CASE ts_top_driver WHEN 'discount_frequency' THEN 'Discounts' WHEN 'full_comp' THEN 'Fully comped checks'
    WHEN 'discount_void' THEN 'Discount and void on a check' WHEN 'voids' THEN 'Voided items' ELSE ts_top_driver END AS ts_top_driver,
  checks, discounted_checks, discount_share, store_discount_share
FROM {REVIEW_RUN} AS src""",
        cols=[('week_start', 'Week starting', 'date', {'format': 'mmm d, yyyy'}), ('employee_id', 'employee_id', 'int', H),
              ('employee_name', 'employee_name', 'text', H), ('employee_label', 'Employee', 'text', {}),
              ('location_id', 'location_id', 'int', H), ('location_name', 'Restaurant', 'text', {}),
              ('priority', 'priority_number', 'int', H), ('priority_label', 'Priority', 'text', {'sortBy': 'priority_order'}), ('priority_order', 'priority_order', 'int', H),
              ('reasons', 'Why', 'text', {}), ('bayes_probability', 'Violation probability', 'double', {'format': '0.0%'}),
              ('probability_band', 'Probability band', 'double', {'format': '0%'}),
              ('bayes_percentile', 'Model percentile', 'double', {'format': '0.0%'}),
              ('bayes_plausible_min', 'Lowest scenario', 'double', {'format': '0.0%', 'hidden': True}),
              ('bayes_plausible_max', 'Highest scenario', 'double', {'format': '0.0%', 'hidden': True}),
              ('ts_status', 'Own history', 'text', {}), ('ts_top_driver', 'Main driver', 'text', {}), ('checks', 'Checks in week', 'int', N0),
              ('discounted_checks', 'Discounted checks', 'int', N0), ('discount_share', 'Discount share', 'double', {'format': '0.0%'}),
              ('store_discount_share', 'Store usual share', 'double', {'format': '0.0%'})],
        anonymize={'employee_name': ('Employee ', 'employee_id'), 'employee_label': ('Employee ', 'employee_id')}),
    'Promotions': dict(
        origin='Risk ds_promotions (reference.promotion_calendar)',
        sql="""SELECT promotion_event, dates, scope, related_discount_codes, relationship_strength, left(evidence_in_pos_data, 220) AS evidence_in_pos_data
FROM {cat}.reference.promotion_calendar""",
        cols=[('promotion_event', 'Promotion', 'text', {}), ('dates', 'Dates', 'text', {}), ('scope', 'Scope', 'text', {}),
              ('related_discount_codes', 'Related codes', 'text', {}), ('relationship_strength', 'Link to data', 'text', {}),
              ('evidence_in_pos_data', 'Evidence in POS data', 'text', {})]),

    # ------------------------------------------------------------------ risk model and final layer (Risk dashboard)
    'ModelTransitions': dict(
        origin='Markov chain of the weekly model: reference scenario of the latest completed scenario run (stark_model_a00841967.scenario_parameters)',
        sql=f"""WITH p AS (
  SELECT onset, persistence, initial_probability, weekly_base_rate, memory_half_life_weeks,
    (SELECT count(*) FROM {{cat}}.stark_model_a00841967.scenario_parameters WHERE model_run_id = {SCENARIO_RUN}) AS scenarios
  FROM {{cat}}.stark_model_a00841967.scenario_parameters
  WHERE is_reference AND model_run_id = {SCENARIO_RUN}
)
SELECT from_state, to_state, CAST(probability AS DOUBLE) AS probability, CAST(initial_probability AS DOUBLE) AS initial_probability,
  CAST(weekly_base_rate AS DOUBLE) AS weekly_base_rate, CAST(memory_half_life_weeks AS DOUBLE) AS memory_half_life_weeks, scenarios
FROM p LATERAL VIEW stack(4,
  'Normal', 'Normal', 1 - onset,
  'Normal', 'Violation', onset,
  'Violation', 'Normal', 1 - persistence,
  'Violation', 'Violation', persistence) s AS from_state, to_state, probability""",
        cols=[('from_state', 'This week', 'text', {}), ('to_state', 'Next week', 'text', {}), ('probability', 'probability', 'double', H),
              ('initial_probability', 'initial_probability', 'double', H), ('weekly_base_rate', 'weekly_base_rate', 'double', H),
              ('memory_half_life_weeks', 'memory_half_life_weeks', 'double', H), ('scenarios', 'scenarios', 'int', H)]),
    'Signals': dict(
        origin='semantic.review_signals (time series behind the review list: each employee against their own history, per indicator)',
        sql="""SELECT week_start, employee_id, indicator, CAST(observed AS DOUBLE) AS observed, CAST(expected AS DOUBLE) AS expected,
  CAST(times_usual AS DOUBLE) AS times_usual, CAST(cusum_share_of_threshold AS DOUBLE) AS cusum_share
FROM {cat}.semantic.review_signals WHERE evaluable""",
        cols=[('week_start', 'Signal week', 'date', {'format': 'mmm d, yyyy'}), ('employee_id', 'employee_id', 'int', H),
              ('indicator', 'Indicator', 'text', {}), ('observed', 'Observed', 'double', {'format': '#,0'}),
              ('expected', 'Expected', 'double', {'format': '#,0.0'}), ('times_usual', 'Times usual', 'double', {'format': '#,0.0"x"'}),
              ('cusum_share', 'cusum_share', 'double', H)]),
    'WalkoutWatch': dict(
        origin='stark_final.walkout_watch (walkouts per 1,000 checks per restaurant and week vs the chain 90th percentile)',
        sql=f"""SELECT location_id, week_start, checks, walkouts, CAST(per_1000 AS DOUBLE) AS per_1000, CAST(chain_p90 AS DOUBLE) AS chain_p90, above_p90
FROM {FINAL}.walkout_watch""",
        cols=[('location_id', 'location_id', 'int', H), ('week_start', 'Walkout week', 'date', {'format': 'mmm d'}),
              ('checks', 'ww_checks', 'int', H), ('walkouts', 'ww_walkouts', 'int', H), ('per_1000', 'Walkouts per 1,000 (week)', 'double', {'format': '#,0.0'}),
              ('chain_p90', 'chain_p90', 'double', H), ('above_p90', 'Above chain p90', 'bool', {})]),
    'EarlyWarning': dict(
        origin='stark_final.early_warning (do rising employees become priority 1 within 4 weeks?)',
        sql=f"SELECT week_start, rising, rising_then_p1, others, others_then_p1 FROM {FINAL}.early_warning",
        cols=[('week_start', 'Warning week', 'date', {'format': 'mmm d'}), ('rising', 'rising', 'int', H), ('rising_then_p1', 'rising_then_p1', 'int', H),
              ('others', 'others', 'int', H), ('others_then_p1', 'others_then_p1', 'int', H)]),
    'ApprovalPairs': dict(
        origin='stark_final.approval_pairs (employee-manager approval pairs; tight = share >= 0.8 and lift >= 2 with 20+ approvals)',
        sql=f"""SELECT a.location_id, a.employee_id, a.manager_id, m.employee_name AS manager_name, concat(coalesce(e.employee_name, 'Employee'), ' · ', a.employee_id) AS employee_label, l.location_name,
  a.n, a.e_tot,
  CAST(a.share AS DOUBLE) AS share, CAST(a.lift AS DOUBLE) AS lift, CAST(a.m_store_share AS DOUBLE) AS m_store_share,
  CASE WHEN a.tight THEN 'Tight pair' ELSE 'Normal' END AS pair_type
FROM {FINAL}.approval_pairs a
LEFT JOIN {{cat}}.semantic.dim_employee m ON m.employee_id = a.manager_id
LEFT JOIN {{cat}}.semantic.dim_employee e ON e.employee_id = a.employee_id
LEFT JOIN {{cat}}.semantic.dim_location l ON l.location_id = a.location_id""",
        cols=[('location_id', 'location_id', 'int', H), ('employee_id', 'employee_id', 'int', H), ('manager_id', 'Approving manager ID', 'int', {'format': '0'}),
              ('manager_name', 'Approving manager', 'text', {}), ('employee_label', 'Pair employee', 'text', {}),
              ('location_name', 'Pair restaurant', 'text', {}), ('n', 'Approvals by this manager', 'int', N0), ('e_tot', 'Employee approvals', 'int', N0),
              ('share', 'Share of employee approvals', 'double', {'format': '0.0%'}), ('lift', 'Lift vs store', 'double', {'format': '#,0.0"x"'}),
              ('m_store_share', 'Manager share of store', 'double', {'format': '0.0%'}), ('pair_type', 'Pair type', 'text', {})],
        anonymize={'manager_name': ('Manager ', 'manager_id'), 'employee_label': ('Employee ', 'employee_id')}),
    'CaseFiles': dict(
        origin='stark_final.ai_expedients (one AI-written case file per priority-1 employee of the latest week; ai_query, Llama 3.3 70B)',
        sql=f"""SELECT a.week_start, a.employee_id, a.location_id, concat(coalesce(e.employee_name, 'Employee'), ' · ', a.employee_id) AS employee_label,
  l.location_name, CAST(a.bayes_probability AS DOUBLE) AS bayes_probability, a.reasons, a.expedient
FROM {FINAL}.ai_expedients a
LEFT JOIN {{cat}}.semantic.dim_employee e ON e.employee_id = a.employee_id
LEFT JOIN {{cat}}.semantic.dim_location l ON l.location_id = a.location_id""",
        cols=[('week_start', 'Case week', 'date', {'format': 'mmm d, yyyy'}), ('employee_id', 'employee_id', 'int', H), ('location_id', 'location_id', 'int', H),
              ('employee_label', 'Case employee', 'text', {}), ('location_name', 'Case restaurant', 'text', {}),
              ('bayes_probability', 'Case probability', 'double', {'format': '0.0%'}), ('reasons', 'Case reasons', 'text', {}),
              ('expedient', 'AI case file', 'text', {})],
        anonymize={'employee_label': ('Employee ', 'employee_id')}),
}
