# Databricks notebook source
# MAGIC %md
# MAGIC # manager_risk_week: manager metrics + Bayesian network risk
# MAGIC One row per manager, restaurant and week (Thursday to Wednesday). Columns: every metric of
# MAGIC `gold.fraud_manager_week`, one column per signal with the evidence *h* = P(signal is high), and the
# MAGIC risk probability as the **last** column.
# MAGIC
# MAGIC **The network** (same structure as the Phase 3 employee networks): one hidden node, *Violation* (yes/no),
# MAGIC with one child per observable signal. For each signal, empirical Bayes estimates the manager's true rate,
# MAGIC shrunk toward the peer rate when the manager has little volume, and *h* = P(true rate > peers' 90th percentile).
# MAGIC Without a violation a signal is high 10 % of the time by construction (the 90th percentile); with one,
# MAGIC with probability *a* = 0.5. Bayes' rule:
# MAGIC
# MAGIC `odds(violation | signals) = odds(prior) · Π [ h·a/0.10 + (1−h)·(1−a)/0.90 ]`, prior = 3 %.
# MAGIC
# MAGIC **Peers** = all managers active the same week (a restaurant has a median of 4 managers, too few for a
# MAGIC 90th percentile). For a rare signal whose 90th percentile is 0 (self-approval), "high" means above twice the peer rate.
# MAGIC Managers with fewer than 10 approvals that week get no risk (NULL).
# MAGIC The weights are reasonable assumptions, not fitted on confirmed cases (none exist yet): use the
# MAGIC probability to rank and review, not as proof.

# COMMAND ----------
import numpy as np
import pandas as pd
from scipy import stats

PRIOR, A, MIN_APPROVALS = 0.03, 0.5, 10
# signal: (numerator, denominator, model)  beta = beta-binomial (share), gamma = gamma-Poisson (rate per check)
SIGNALS = {
    'h_approvals':     ('approved_uses', 'store_checks', 'gamma'),        # approvals per check of the store
    'h_self_approval': ('self_approved_uses', 'approved_uses', 'beta'),   # approves their own discounts
    'h_concentration': ('top_employee_uses', 'approved_uses', 'beta'),    # approvals go to one employee
    'h_voids':         ('approved_voids', 'store_checks', 'gamma'),       # approved voids per check
}


def high_prob(g: pd.DataFrame, k: str, n: str, model: str) -> pd.Series:
    """P(true rate > 90th percentile of the peers), empirical Bayes within one peer group."""
    g = g[g[n] > 0]
    if len(g) < 10:
        return pd.Series(np.nan, index=g.index)
    r = g[k] / g[n]
    t, m, v = r.quantile(.9), r.mean(), r.var()
    if t <= 0:                       # rare signal (e.g. self-approval): most peers have none, so the 90th percentile is 0
        if m <= 0:                   # and P(rate > 0) would be ~1 for everyone. Then "high" = above twice the peer rate.
            return pd.Series(0.0, index=g.index)
        t = 2 * m
    if model == 'gamma':
        a = max(m * m / max(v - m / g[n].mean(), 1e-9), 0.5)
        b = a / max(m, 1e-9)
        return pd.Series(stats.gamma.sf(t, a + g[k], scale=1 / (b + g[n])), index=g.index)
    c = max(m * (1 - m) / max(v, 1e-9) - 1, 1.0)
    return pd.Series(stats.beta.sf(t, m * c + g[k], (1 - m) * c + g[n] - g[k]), index=g.index)


def score(mw: pd.DataFrame) -> pd.DataFrame:
    """mw = gold.fraud_manager_week as pandas. Returns the table with h_* columns and risk_probability last."""
    df = mw.copy()
    num_cols = [c for c in df.columns if c not in ('week_start', 'manager_id', 'location_id')]
    df[num_cols] = df[num_cols].apply(pd.to_numeric)
    ok = df.approved_uses >= MIN_APPROVALS
    for s, (k, n, model) in SIGNALS.items():
        df[s] = np.nan
        for _, g in df[ok].groupby('week_start'):
            df.loc[g.index, s] = high_prob(g, k, n, model)
    H = df[list(SIGNALS)]
    lo = np.log(PRIOR / (1 - PRIOR)) + np.log(H.fillna(0.10) * A / 0.10 + (1 - H.fillna(0.10)) * (1 - A) / 0.90).sum(axis=1)
    df['risk_probability'] = np.where(ok, 1 / (1 + np.exp(-lo)), np.nan)
    df['risk_percentile'] = df[ok].groupby('week_start').risk_probability.rank(pct=True)   # 0-1, same scale as the employee table
    cols = [c for c in df.columns if c not in ('risk_percentile', 'risk_probability')] + ['risk_percentile', 'risk_probability']
    return df[cols]


# COMMAND ----------
if __name__ == '__main__' and 'dbutils' in globals():   # inside Databricks: read gold, write the final table
    dbutils.widgets.text('catalog', 'applebees_semantic')
    dbutils.widgets.text('target', '')
    cat, target = dbutils.widgets.get('catalog'), dbutils.widgets.get('target')
    if not target:
        raise ValueError('Set the target widget, e.g. applebees_semantic.gold.manager_risk_week')
    out = score(spark.table(f'{cat}.gold.fraud_manager_week').toPandas())
    out['week_start'] = pd.to_datetime(out['week_start']).dt.date
    (spark.createDataFrame(out).write.mode('overwrite').option('overwriteSchema', 'true').saveAsTable(target))
    spark.sql(f"COMMENT ON TABLE {target} IS 'One row per manager, restaurant and week: approval metrics + Bayesian network risk (last column).'")
