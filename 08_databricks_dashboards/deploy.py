"""Creates (or updates) and publishes the three AI/BI dashboards in a Databricks workspace.

Usage:
  python deploy.py --warehouse <sql-warehouse-id> [--profile DEFAULT] [--catalog applebees_semantic] [--schema gold]
                   [--folder "/Workspace/Users/<you>/Stack Overflow - final dashboards"]
A dashboard with the same name already in the folder is updated in place (its link does not change).
"""
import argparse, glob, json, os
from databricks.sdk import WorkspaceClient

AQUI = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--warehouse', required=True)
ap.add_argument('--profile', default='DEFAULT')
ap.add_argument('--catalog', default='applebees_semantic')
ap.add_argument('--schema', default='gold')
ap.add_argument('--folder')
a = ap.parse_args()

w = WorkspaceClient(profile=a.profile)
folder = a.folder or f"/Workspace/Users/{w.current_user.me().user_name}/Stack Overflow - final dashboards"
w.workspace.mkdirs(folder)
existing = {o.path.rsplit('/', 1)[-1].removesuffix('.lvdash.json'): o.resource_id
            for o in w.workspace.list(folder) if o.path.endswith('.lvdash.json')}
params = {'dataset_catalog': a.catalog, 'dataset_schema': a.schema}
for f in sorted(glob.glob(os.path.join(AQUI, '*.lvdash.json'))):
    name = os.path.basename(f).removesuffix('.lvdash.json')
    body = {'display_name': name, 'warehouse_id': a.warehouse, 'serialized_dashboard': open(f, encoding='utf-8').read()}
    if name in existing:
        d = w.api_client.do('PATCH', f'/api/2.0/lakeview/dashboards/{existing[name]}', query=params, body=body)
    else:
        d = w.api_client.do('POST', '/api/2.0/lakeview/dashboards', query=params, body={**body, 'parent_path': folder})
    did = d['dashboard_id']
    w.api_client.do('POST', f'/api/2.0/lakeview/dashboards/{did}/published', body={'warehouse_id': a.warehouse, 'embed_credentials': True})
    print(f'{name}: {did} (published)  {w.config.host.rstrip("/")}/dashboardsv3/{did}/published')
