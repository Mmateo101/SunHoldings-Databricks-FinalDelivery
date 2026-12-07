"""Writes one DAX query per data visual of both reports, so engine_check.ps1 can run every visual against the model
loaded in Power BI Desktop. Each query groups by the visual's columns and evaluates its measures (first 20 rows).
Visual-level filters and slicers are not applied: the check is that every visual's fields evaluate without an error.
Employee detail and Restaurant health visuals are evaluated for one employee / one restaurant (their pages need one picked).
Usage: python tools_applebees/visual_queries.py <out.json> [employee_id] [store name]"""
import glob, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(AQUI, '..'))
SKIP = {'shape', 'textbox', 'image', 'actionButton', 'slicer', 'pageNavigator'}


def ref(field):
    if 'Measure' in field:
        e = field['Measure']
        return 'm', f"[{e['Property']}]"
    e = field['Column']
    return 'c', f"'{e['Expression']['SourceRef']['Entity']}'[{e['Property']}]"


def queries():
    out = []
    for vf in sorted(glob.glob(os.path.join(PROJECT, '*.Report', 'definition', 'pages', '*', 'visuals', '*', 'visual.json'))):
        v = json.load(open(vf, encoding='utf-8'))
        vis = v['visual']
        if vis['visualType'] in SKIP or 'query' not in vis:
            continue
        cols, meas = [], []
        for role in vis['query']['queryState'].values():
            projs = role['projections'][:1] if role.get('fieldParameters') else role['projections']
            for p in projs:
                kind, r = ref(p['field'])
                (meas if kind == 'm' else cols).append(r)
        cols = list(dict.fromkeys(cols))
        meas = list(dict.fromkeys(meas))
        if cols:
            body = ', '.join(cols + [f'"v{i}", {m}' for i, m in enumerate(meas)])
            dax = f'EVALUATE TOPN ( 20, SUMMARIZECOLUMNS ( {body} ) )'
        else:
            dax = 'EVALUATE ROW ( ' + ', '.join(f'"v{i}", {m}' for i, m in enumerate(meas)) + ' )'
        page_name = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(vf))), 'page.json'), encoding='utf-8'))['displayName']
        if page_name == 'Employee detail' and EMP:
            dax = dax.replace('EVALUATE ', 'EVALUATE CALCULATETABLE ( ', 1) + f" , 'Employee'[Employee ID] = {EMP} )"
        if page_name == 'Restaurant health' and STORE:
            dax = dax.replace('EVALUATE ', 'EVALUATE CALCULATETABLE ( ', 1) + f" , 'Store'[Store] = \"{STORE}\" )"
        report = vf.split(os.sep + 'definition')[0].split(os.sep)[-1].replace('.Report', '')
        page = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(vf))), 'page.json'), encoding='utf-8'))['displayName']
        out.append({'report': report, 'page': page, 'visual': v['name'], 'type': vis['visualType'], 'dax': dax})
    return out


EMP = sys.argv[2] if len(sys.argv) > 2 else None
STORE = sys.argv[3] if len(sys.argv) > 3 else None

if __name__ == '__main__':
    qs = queries()
    json.dump(qs, open(sys.argv[1], 'w', encoding='utf-8'), indent=1)
    print(len(qs), 'visual queries')
