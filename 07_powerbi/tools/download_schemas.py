"""Downloads the PBIR schemas the report uses, with every $ref, to a local folder (tree by URL path). Copied from the user's bajar_esquemas.py.
Usage: python download_schemas.py <.Report folder> <schema folder>"""
import glob, json, os, re, sys, urllib.parse, urllib.request

rep, tree = sys.argv[1], sys.argv[2]
BASE = 'https://developer.microsoft.com/json-schemas/'
pend = set()
for p in glob.glob(os.path.join(rep, 'definition', '**', '*.json'), recursive=True):
    s = json.load(open(p, encoding='utf-8')).get('$schema')
    if s:
        pend.add(s)
vistos = set()
while pend:
    url = pend.pop()
    if url in vistos or not url.startswith(BASE):
        continue
    vistos.add(url)
    destino = os.path.join(tree, url[len(BASE):].replace('/', os.sep))
    if not os.path.exists(destino):
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as r:
            open(destino, 'wb').write(r.read())
    txt = open(destino, encoding='utf-8').read()
    for ref in re.findall(r'"\$ref"\s*:\s*"([^"#][^"]*)', txt):
        pend.add(urllib.parse.urljoin(url, ref.split('#')[0]))
print(len(vistos), 'schemas')
