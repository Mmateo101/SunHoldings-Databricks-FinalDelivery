"""Runs every dataset of datasets.py on a SQL warehouse (read-only) and prints its row count.
Usage: DATABRICKS_WAREHOUSE_ID=<id> python test_datasets.py [dataset ...]   (profile from DATABRICKS_CONFIG_PROFILE, default DEFAULT)"""
import re, json, subprocess, sys, os
sys.path.insert(0, '.')
from datasets import DATASETS

def fq(q):
    return re.sub(r"(?<![\w.`])(semantic|gold|silver)\.", lambda m: os.environ.get('CATALOG', 'applebees_semantic') + '.' + m.group(1) + '.', q)

def run(qs):
    env = dict(os.environ)
    assert env.get('DATABRICKS_WAREHOUSE_ID'), 'set DATABRICKS_WAREHOUSE_ID'
    r = subprocess.run(['databricks', 'experimental', 'aitools', 'tools', 'query', '--profile', os.environ.get('DATABRICKS_CONFIG_PROFILE', 'DEFAULT'), '--output', 'json', *qs],
                       capture_output=True, text=True, env=env, encoding='utf-8')
    return json.loads(r.stdout)

if __name__ == '__main__':
    keys = sys.argv[1:] or list(DATASETS)
    for k, o in zip(keys, run([f"SELECT count(*) AS n FROM ({fq(DATASETS[k][1])})" for k in keys])):
        print(k, o.get('state'), o.get('rows'), str(o.get('error') or '')[:400])
