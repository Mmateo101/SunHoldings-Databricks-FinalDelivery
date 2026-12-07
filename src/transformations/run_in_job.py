# Databricks notebook source
# MAGIC %md
# MAGIC # Run checked-in SQL files inside a Job
# MAGIC Same statement splitter and variable checks as `run_sql.py` (which runs them from a laptop on a SQL warehouse),
# MAGIC but on the Job's Spark session. Widgets: `files` (comma-separated paths relative to the repo root) and
# MAGIC `vars` (comma-separated name=value pairs, e.g. `catalog=applebees_semantic,target=applebees_semantic.gold.x`).

# COMMAND ----------
import sys
from pathlib import Path

for name in ('repo_root', 'files', 'vars'):
    dbutils.widgets.text(name, '')
root = Path(dbutils.widgets.get('repo_root'))
sys.path.insert(0, str(root / 'src' / 'transformations'))
from run_sql import statements, render  # noqa: E402

variables = {'catalog': 'applebees_semantic'}
for pair in filter(None, dbutils.widgets.get('vars').split(',')):
    k, _, v = pair.partition('=')
    variables[k.strip()] = v.strip()
for f in filter(None, dbutils.widgets.get('files').split(',')):
    for i, sql in enumerate(statements(root / f.strip()), 1):
        spark.sql(render(sql, variables))
        print('OK', f, i, ' '.join(sql.split())[:90])
