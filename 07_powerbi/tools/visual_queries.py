"""Writes one DAX query per data visual of the report, so engine_check.ps1 can run every visual against the model loaded
in Power BI Desktop. Each query groups by the visual's columns and evaluates its measures (first 20 rows). Slicers and
visual-level filters are not applied: the check is that every visual's fields evaluate without an error and return rows.
Usage: python tools/visual_queries.py <out.json>"""
import glob, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.normpath(os.path.join(AQUI, '..', 'Sun Holdings Fraud Analysis.Report', 'definition', 'pages'))
if os.name == 'nt':
    REPORT = '\\\\?\\' + REPORT   # long-path prefix: the visual paths pass 260 characters inside OneDrive
SKIP = {'shape', 'textbox', 'image', 'actionButton', 'slicer', 'pageNavigator'}


def ref(field):
    if 'Measure' in field:
        return 'm', f"[{field['Measure']['Property']}]"
    e = field['Column']
    return 'c', f"'{e['Expression']['SourceRef']['Entity']}'[{e['Property']}]"


out = []
for pdir in sorted(os.path.join(REPORT, d) for d in os.listdir(REPORT) if os.path.isdir(os.path.join(REPORT, d))):
    page = json.load(open(os.path.join(pdir, 'page.json'), encoding='utf-8'))['displayName']
    vdir = os.path.join(pdir, 'visuals')
    for vf in sorted(os.path.join(vdir, d, 'visual.json') for d in os.listdir(vdir)):
        vis = json.load(open(vf, encoding='utf-8'))['visual']
        if vis['visualType'] in SKIP or 'query' not in vis:
            continue
        cols, meas = [], []
        for role in vis['query']['queryState'].values():
            for p in role['projections']:
                kind, r = ref(p['field'])
                (meas if kind == 'm' else cols).append(r)
        cols, meas = list(dict.fromkeys(cols)), list(dict.fromkeys(meas))
        if cols:
            body = ', '.join(cols + [f'"v{i}", {m}' for i, m in enumerate(meas)])
            dax = f'EVALUATE TOPN ( 20, SUMMARIZECOLUMNS ( {body} ) )'
        else:
            dax = 'EVALUATE ROW ( ' + ', '.join(f'"v{i}", {m}' for i, m in enumerate(meas)) + ' )'
        title = ''
        try:
            title = vis['visualContainerObjects']['title'][0]['properties']['text']['expr']['Literal']['Value'].strip("'")
        except (KeyError, IndexError):
            pass
        out.append({'page': page, 'visual': os.path.basename(os.path.dirname(vf)), 'type': vis['visualType'], 'title': title, 'dax': dax})
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(out), 'visual queries')
