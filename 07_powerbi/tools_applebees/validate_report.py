"""Validates every report JSON against the official PBIR schemas (downloaded by download_schemas.py), checks text literals
(inner quotes doubled), measure-vs-column name clashes, and that every Entity/Property used by a visual exists in the model.
Adapted from the user's validar_reporte.py.
Usage: python validate_report.py <.Report folder> <schema folder> <SemanticModel/definition folder>"""
import glob, json, os, re, sys
import jsonschema
from referencing import Registry, Resource

rep, tree, model = sys.argv[1:4]
BASE = 'https://developer.microsoft.com/json-schemas/'
resources = []
for p in glob.glob(os.path.join(tree, '**', '*.json'), recursive=True):
    url = BASE + os.path.relpath(p, tree).replace(os.sep, '/')
    resources.append((url, Resource.from_contents(json.load(open(p, encoding='utf-8')))))
registry = Registry().with_resources(resources)
errors = 0
files = glob.glob(os.path.join(rep, 'definition', '**', '*.json'), recursive=True)
for p in files:
    d = json.load(open(p, encoding='utf-8'))
    sch = d.get('$schema')
    if not sch:
        continue
    v = jsonschema.Draft7Validator(registry.get_or_retrieve(sch).value.contents, registry=registry)
    for e in v.iter_errors(d):
        errors += 1
        print(os.path.relpath(p, rep), '|', '/'.join(map(str, e.absolute_path))[:90], '|', e.message[:160])
    for m in re.finditer(r'"Value": "(\'.*?\')"', json.dumps(d, ensure_ascii=False)):
        inner = m.group(1)[1:-1]
        if any(len(r) % 2 for r in re.findall(r"'+", inner)):
            errors += 1
            print('BAD LITERAL', p, inner)

# model objects
objs = {}
for t in glob.glob(os.path.join(model, 'tables', '*.tmdl')):
    s = open(t, encoding='utf-8').read()
    name = re.search(r"^table '?(.+?)'?$", s, re.M).group(1)
    cols = set(re.findall(r"^\tcolumn '?(.+?)'?$", s, re.M))
    meds = set(re.findall(r"^\tmeasure '?(.+?)'? =", s, re.M))
    if cols & meds:
        errors += 1
        print('MEASURE = COLUMN', t, cols & meds)
    objs[name] = (cols, meds)


def walk(x, out):
    if isinstance(x, dict):
        for k in ('Column', 'Measure'):
            if k in x and isinstance(x[k], dict) and 'Property' in x[k]:
                ent = x[k].get('Expression', {}).get('SourceRef', {}).get('Entity')
                if ent:
                    out.append((k, ent, x[k]['Property']))
        for v in x.values():
            walk(v, out)
    elif isinstance(x, list):
        for v in x:
            walk(v, out)


used = []
for p in files:
    walk(json.load(open(p, encoding='utf-8')), used)
for kind, ent, prop in sorted(set(used)):
    if ent not in objs:
        errors += 1
        print('MISSING TABLE', ent, prop)
    elif prop not in objs[ent][0 if kind == 'Column' else 1]:
        errors += 1
        print('MISSING', kind.upper(), f'{ent}[{prop}]')
print(f'{len(files)} files, {len(set(used))} distinct model fields used')
print('errors:', errors)
