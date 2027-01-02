"""The field app's project page, Documents tab, redrawn to the field standard (after Today, 12-31). Left: the tab as it
is (a photograph of the app). Middle: the redraw. Right: inside a folder. The demo job's own sheets and counts; totals
asserted. Picture before code."""
import base64, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import gen_taste as T
import gen_project as G
OUT = os.path.join(H, 'project'); os.makedirs(OUT, exist_ok=True)
NOW = os.environ.get('DOCS_NOW', os.path.join(H, '..', 'field', 'project_now_docs.png'))
svg = G.svg
JOB = G.JOB
# Alan's nine folders in his order, then Other: name, items
FOLDERS = [('Architectural', 3), ('LPC', 1), ('Interior Design', 2), ('Millwork', 2), ('CD Set', 7), ('MEP', 1), ('Sprinklers', 0), ('Structural', 2), ('Spec Sheets', 2), ('Other', 2)]
# the CD Set: number, title, revision, issued, changed this week
CD = [('A-102', 'Garden bedroom and rear extension plan', 'B', 'Wed, Sep 2', 'week'), ('A-201', 'Garden kitchen plan and elevations', 'B', 'Aug 20', ''),
      ('A-202', 'Parlor kitchen and laundry elevations', 'C', 'Aug 12', ''), ('A-301', 'Stair section', '2', 'Wed, Sep 2', 'week'),
      ('A-401', 'Primary bath plan and tile layout', 'A', 'Aug 5', ''), ('A-501', 'Rear facade elevation and window details', 'A', 'Aug 14', ''),
      ('SK-3', 'RFI 3 sketch, garden bath joist sistering', 'A', 'Today', 'today')]
assert len(CD) == dict(FOLDERS)['CD Set'] == 7 and sum(n for _, n in FOLDERS) == 22
CHANGED = sorted([r for r in CD if r[4]], key=lambda r: (r[4] != 'today', r[0]))
assert len(CHANGED) == 3
TABS = [('Today', 0), ('Documents', 1), ('Photos', 0), ('People', 0), ('Schedule', 0), ('Tasks', 1)]
def tabs():
    return '<div class="tabs">' + ''.join(f'<span class="tb {"on" if t == "Documents" else ""}">{t}{f"<i>{n}</i>" if n else ""}</span>' for t, n in TABS) + '</div>'
def sheet_row(r, folder=''):
    num, title, rev, day, ch = r
    st = '<span class="st warn">Not verified</span>' if ch == 'today' else ''
    sub = f'Rev {rev} &nbsp;&middot;&nbsp; {day}' + (f' &nbsp;&middot;&nbsp; {folder}' if folder else '')
    return f'<div class="rw sh"><span class="nm {"ch" if ch == "today" else ""}">{num}</span><div class="m"><b>{title}</b><span>{sub}</span></div>{st}{svg("chev", 16, 2)}</div>'
def search():
    return f'<div class="srch"><span class="sf">{svg("search", 18, 2)}<span>Search sheets and files</span></span></div>'
def docs_body():
    ch = G.sec('Changed This Week', len(CHANGED)) + ''.join(sheet_row(r, 'CD Set') for r in CHANGED)
    fo = G.sec('Folders', sum(n for _, n in FOLDERS))
    for name, n in FOLDERS:
        nch = len(CHANGED) if name == 'CD Set' else 0
        right = (f'<span class="st warn">{nch} changed</span>' if nch else '') + (f'<span class="ct num">{n}</span>{svg("chev", 16, 2)}' if n else '<span class="ct none">None yet</span><span class="nochev"></span>')
        fo += f'<div class="rw fo {"" if n else "empty"}"><div class="m"><b>{name}</b></div>{right}</div>'
    return search() + ch + fo
def folder_body():
    return search().replace('Search sheets and files', 'Search in CD Set') + ''.join(sheet_row(r) for r in sorted(CD, key=lambda r: (r[4] != 'today', r[4] != 'week', r[0])))
def top_folder():
    return (f'<div class="sb"><span>7:34</span><i></i></div><div class="top"><span class="ib">{svg("back", 24, 2)}</span><div class="tt"><b>CD Set</b><span>{JOB} &nbsp;&middot;&nbsp; 7 items &nbsp;&middot;&nbsp; 3 changed this week</span></div></div>')
def phone(body, top, with_tabs=True, shift=0, bar=True):
    return T.phone(top + (tabs() if with_tabs else '') + f'<div class="pg"><div class="in" style="margin-top:-{shift}px">{body}</div></div>' + (G.bar() if bar else ''))
CSS = G.CSS + """
.srch{padding:10px 16px;background:var(--ground)}
.sf{height:40px;display:flex;align-items:center;gap:8px;padding:0 12px;background:var(--card);border:1px solid var(--rule);border-radius:4px;color:var(--ink3);font-size:14px}
.nm{flex:none;min-width:54px;height:30px;padding:0 6px;display:flex;align-items:center;justify-content:center;background:var(--tint);border-radius:4px;font-size:12.5px;font-weight:700}
.nm.ch{background:#FBF1DF;color:var(--warn)}
.fo{min-height:46px}.fo .m b{font-weight:600}.fo.empty .m b{color:var(--ink3);font-weight:500}
.ct{flex:none;font-size:14px;font-weight:700;min-width:18px;text-align:right}.ct.none{font-weight:500;font-size:12.5px;color:var(--ink3)}
.nochev{flex:none;width:16px}
.shot .sbx{height:0}
.sh{min-height:56px;padding-top:6px;padding-bottom:6px}.sh .m b{white-space:normal;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
"""
img = 'data:image/png;base64,' + base64.b64encode(open(NOW, 'rb').read()).decode()
now = f'<div class="shot"><div class="sbx"></div><img src="{img}"></div>'
shift = int(os.environ.get('SHIFT', '0'))
cols = [('Now', 'As it is today', now), ('Proposed', 'Documents', phone(docs_body(), G.top())), ('Proposed', 'Inside a folder', phone(folder_body(), top_folder(), with_tabs=False, bar=False))]
sub = (f'The foreman on {JOB}. Today he opens a folder to learn whether anything in it changed. The redraw puts what changed this week first, each a tap to that sheet, '
       f'adds a search across the sheets and files of the job, and keeps your nine folders in your order. A sheet changed today is marked in amber until it is verified.')
open(os.path.join(OUT, 'project_docs.html'), 'w').write(f'<!doctype html><html><head><meta charset="utf-8"><style>{T.BASE}{CSS}</style></head><body><div class="sheet"><div class="q">The project page, Documents</div><div class="qs">{sub}</div><div class="pair">'
    + ''.join(f'<div class="col"><div class="lab"><b>{k}</b><span>{l}</span></div>{p}</div>' for k, l, p in cols) + '</div></div></body></html>')
print('wrote project_docs')
