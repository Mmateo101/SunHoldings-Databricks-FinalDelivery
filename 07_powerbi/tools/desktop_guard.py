"""Refuses to regenerate the project while Power BI Desktop has it open (Desktop saves its in-memory copy over the files).
Adapted from the user's guardia_desktop.py (Tablero Egresados)."""
import subprocess
import sys

NAME = 'Sun Holdings Fraud Analysis'


def desktop_windows():
    try:
        out = subprocess.run(['tasklist', '/v', '/fo', 'csv', '/nh', '/fi', 'IMAGENAME eq PBIDesktop.exe'],
                             capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30).stdout
    except Exception:
        return []
    titles = []
    for line in out.splitlines():
        fields = [c.strip('"') for c in line.split('","')]
        if len(fields) >= 9 and fields[0].lower().startswith('pbidesktop'):
            titles.append(fields[-1])
    return titles


def check():
    open_ = desktop_windows()
    with_project = [t for t in open_ if NAME.lower() in t.lower()]
    if with_project:
        sys.exit(f'STOP: Power BI Desktop has the project open ({with_project[0]!r}). Close it without saving and run the generator again.')
    if open_:
        print(f'Note: {len(open_)} Power BI Desktop window(s) open without this project.')
