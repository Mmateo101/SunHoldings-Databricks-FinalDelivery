-- Stakeholder views over the two final tables. Who sees what (Phase 3 proposal):
--
--   Store managers     no table access          → the Thursday email about their own restaurant
--   Regional managers  their restaurants only    → v_regional_employee_risk, v_regional_manager_risk
--   Upper management   one row per restaurant    → v_upper_store_week (no individual employees)
--   Auditors & BI      everything                → employee_risk_week, manager_risk_week
--
-- The POS data has no region field, so the scope of each regional manager lives in a small mapping table,
-- stakeholder_scope (user email → restaurants), filled by Sun Holdings. The views filter it with current_user().
-- ${schema} is the schema of the final tables, e.g. applebees_semantic.gold.
-- Run with: python src/transformations/run_sql.py src/transformations/gold/final/stakeholder_views.sql --var schema=<catalog.schema>

CREATE TABLE IF NOT EXISTS ${schema}.stakeholder_scope (
  user_email  STRING NOT NULL COMMENT 'Databricks user (current_user())',
  role        STRING NOT NULL COMMENT 'store_manager | regional_manager | upper_management | auditor',
  location_id BIGINT          COMMENT 'Restaurant in their scope (NULL = all restaurants)'
) COMMENT 'Who can see which restaurants. One row per user and restaurant.';

-- Regional managers: every column of the employee table, only for their restaurants.
CREATE OR REPLACE VIEW ${schema}.v_regional_employee_risk
COMMENT 'employee_risk_week filtered to the restaurants of the signed-in regional manager.'
AS SELECT e.*
FROM ${schema}.employee_risk_week e
WHERE EXISTS (SELECT 1 FROM ${schema}.stakeholder_scope s
              WHERE s.user_email = current_user() AND s.role IN ('regional_manager', 'auditor')
                AND (s.location_id IS NULL OR s.location_id = e.location_id));

CREATE OR REPLACE VIEW ${schema}.v_regional_manager_risk
COMMENT 'manager_risk_week filtered to the restaurants of the signed-in regional manager.'
AS SELECT m.*
FROM ${schema}.manager_risk_week m
WHERE EXISTS (SELECT 1 FROM ${schema}.stakeholder_scope s
              WHERE s.user_email = current_user() AND s.role IN ('regional_manager', 'auditor')
                AND (s.location_id IS NULL OR s.location_id = m.location_id));

-- Upper management: one row per restaurant and week. Counts and maxima, never a person.
CREATE OR REPLACE VIEW ${schema}.v_upper_store_week
COMMENT 'One row per restaurant and week: sales, discount rate, employees by priority, highest risks.'
AS
WITH e AS (
  SELECT week_start, location_id,
    sum(sales) AS sales, sum(discount_amount) AS discount_amount, sum(checks) AS checks,
    count_if(risk_probability IS NOT NULL) AS employees_scored,
    count_if(priority = 1) AS p1_employees,
    count_if(priority = 2) AS p2_employees,
    count_if(priority = 3) AS p3_employees,
    count_if(trend_status = 'rising') AS rising_employees,
    max(risk_probability) AS max_employee_risk
  FROM ${schema}.employee_risk_week GROUP BY week_start, location_id
), m AS (
  SELECT week_start, location_id, count_if(risk_probability >= 0.10) AS unusual_managers, max(risk_probability) AS max_manager_risk   -- unusual = 2+ of the 4 signals high
  FROM ${schema}.manager_risk_week GROUP BY week_start, location_id
)
SELECT e.week_start, e.location_id, e.sales, e.discount_amount, try_divide(e.discount_amount, e.sales) AS discount_rate, e.checks,
  e.employees_scored, e.p1_employees, e.p2_employees, e.p3_employees, e.rising_employees,
  coalesce(m.unusual_managers, 0) AS unusual_managers, m.max_manager_risk, e.max_employee_risk
FROM e LEFT JOIN m USING (week_start, location_id);

-- Grants (replace the group names with the workspace's groups):
-- GRANT SELECT ON TABLE ${schema}.employee_risk_week      TO `auditors_bi`;
-- GRANT SELECT ON TABLE ${schema}.manager_risk_week       TO `auditors_bi`;
-- GRANT SELECT ON VIEW  ${schema}.v_regional_employee_risk TO `regional_managers`;
-- GRANT SELECT ON VIEW  ${schema}.v_regional_manager_risk  TO `regional_managers`;
-- GRANT SELECT ON VIEW  ${schema}.v_upper_store_week       TO `upper_management`;
-- Store managers get no grant: they receive the email.
