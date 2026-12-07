-- ${target}: final employee table. One row per employee, restaurant and week (Thursday to Wednesday).
-- Columns: every metric of gold.fraud_employee_week, then the output of the weekly Bayesian model,
-- with the risk probability as the LAST column.
--
-- Sources (read-only):
--   ${catalog}.gold.fraud_employee_week   metrics (discount, cash/no-tip, card tip, comps, voids...)
--   ${catalog}.semantic.review_list       weekly Bayesian model + time series of the latest completed run
--
-- The model needs 4 training weeks per restaurant, so the first weeks of the period have metrics but no
-- risk (NULL). Employees the model did not score that week also get NULL: no data is not "no risk".
-- Run with: python src/transformations/run_sql.py src/transformations/gold/final/employee_risk_week.sql \
--             --var catalog=applebees_semantic --var target=<catalog>.<schema>.employee_risk_week

CREATE OR REPLACE TABLE ${target}
COMMENT 'One row per employee, restaurant and week: discount metrics + weekly Bayesian risk (last column).'
AS
SELECT
  f.week_start,
  f.employee_id,
  f.location_id,
  f.days_worked,
  -- volume
  f.checks,
  f.sales,
  -- signal 1 · how much they discount
  f.discount_amount,
  f.discount_ratio,
  f.discounted_checks,
  f.nondiscounted_checks,
  f.discount_frequency,
  -- signal 2 · discounted checks paid in cash or with no tip
  f.cash_or_no_tip_discounted_checks,
  f.cash_or_no_tip_nondiscounted_checks,
  f.cash_ratio,
  -- signal 3 · discount moved into the card tip
  f.card_discounted_checks,
  f.card_discounted_tips,
  f.card_discounted_bill,
  f.card_nondiscounted_checks,
  f.card_nondiscounted_tips,
  f.card_nondiscounted_bill,
  f.tip_ratio,
  f.card_discounted_no_tip_checks,
  f.card_nondiscounted_no_tip_checks,
  f.card_no_tip_ratio,
  -- signals 4-6 · full comps, discount + void, voids
  f.full_comp_checks,
  f.full_comp_ratio,
  f.discount_void_checks,
  f.discount_void_ratio,
  f.void_items,
  f.void_amount,
  f.voids_per_100_checks,
  f.void_ratio,
  -- model output
  r.store_discount_share,
  r.ts_status            AS trend_status,        -- time series vs their own history: rising / spike / stable ...
  r.ts_top_driver        AS trend_driver,
  r.priority,                                    -- 1 High (top 5% + rising/spike) · 2 Medium (top 5% stable, or rising) · 3 Low (top 5–10%, or a spike) · NULL not on the list
  r.reasons,
  r.bayes_percentile     AS risk_percentile,     -- share of employees scored that week with a lower risk (0-1)
  r.bayes_plausible_min  AS risk_plausible_min,
  r.bayes_plausible_max  AS risk_plausible_max,
  r.model_run_id,
  r.bayes_probability    AS risk_probability     -- P(policy violation this week | evidence), Bayesian model
FROM ${catalog}.gold.fraud_employee_week f
LEFT JOIN ${catalog}.semantic.review_list r
  ON r.week_start = f.week_start
 AND r.employee_id = f.employee_id
 AND r.location_id = f.location_id;
