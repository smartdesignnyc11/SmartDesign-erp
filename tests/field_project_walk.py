"""The field app's project page (lane FA3, docs/FIELD_APP.md pages 6 to 6i, mock-ups Projects, Project, ProjectToday,
SheetList, Schedule, ScheduleTimeline, Phase, NewTask), walked as the person at 390x844.

The foreman (Angel), a crew member (Alberto) and the PM (Alan) go from Projects to the project page, through each tab,
into a phase on the schedule, report Running Late and Report Done, add a task on a phase, and find that task again on
the phase, on the assignee's To Do and (the PM's) on the platform's Tasks page with the switch off. Signing in, turning
the switch on and one task given beforehand are done by script; every other step is a tap, a typed key or a read of the
screen. The app's own functions are read only to know what the screen must show. One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_project_walk.py
    FP_SHOTS=/some/folder/outside/the/repo  saves the screenshots (390x844, scale 2, White and Black)
    python3 field_project_walk.py --capture-off   prints the switch-off values to pin (run it on master's build)
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in, URL  # noqa: E402

SHOTS = os.environ.get('FP_SHOTS', '')
MONEY = re.compile(r'\$\s?\d|\b\d[\d,]*\.\d\d\b|\bbudget\b|\bcontract value\b', re.I)
GLYPH = re.compile('[\u2190-\u21ff\u2700-\u27bf\u2600-\u26ff\u25a0-\u25ff\u203a\u2039\u00d7\u2713\u2714\u2715\u2716\U0001F300-\U0001FAFF]')
PID, JOB = 'p121', '121 State Street'
FOLDERS = ['Architectural', 'LPC', 'Interior Design', 'Millwork', 'CD Set', 'MEP', 'Sprinklers', 'Structural', 'Spec Sheets']
LOOKS = {'mono': '#f4f4f2', 'paper': '#f4f1ea', 'blue': '#f4f5f7'}
# The platform with the switch off, as master drew it before this lane (8691378): the PM's job page (jpOpenJob) and the
# foreman's Today. Captured with --capture-off on master's build.
OFF_MASTER = {'job': {'view': 'v-dash', 'head': 'Overview', 'h3': ['Next Up on This Job', 'Pinned Plans']},
              'ftoday': {'view': 'v-ftoday', 'h3': ['PUT ON YOU', "TODAY'S WORK", 'ARRIVING TODAY', 'FOR YOU']}}
OFF_JS = """() => { const vis = (e) => !!e && e.getClientRects().length > 0;
  try { localStorage.removeItem('sd.fieldapp'); } catch (e) {}
  signIn('u_alan'); render(); jpOpenJob('p121');
  const job = { view: (document.querySelector('.view.on') || {}).id, head: ((document.querySelector('.view.on h1, .view.on h2') || {}).innerText || '').trim(),
    h3: [...document.querySelectorAll('.view.on h3')].filter(vis).map((h) => h.innerText.trim()).filter(Boolean).slice(0, 20) };
  signIn('u_angel'); view = 'ftoday'; render();
  const ftoday = { view: (document.querySelector('.view.on') || {}).id, h3: [...document.querySelectorAll('.view.on h3')].filter(vis).map((h) => h.innerText.trim().split('\\n')[0]).filter(Boolean).slice(0, 20) };
  return { job, ftoday, fa: !!document.querySelector('#fa-top, #fa-page, #fa-bar, #fp-project') }; }"""
# one task the PM gave the foreman on the job beforehand (down the chain: his at once), so Today has his own row
SETUP = """() => { signIn('u_alan'); const m = crCreateTask({ for: 'p:p121', due: today(), title: 'Walk the third floor with the inspector', assignee: 'Angel', handoff: false }); signIn('u_alberto'); const p = DB.projects.find((x) => x.id === 'p121'); const b = tkBlock(p, p.tasks.find((t) => t.id === 'frame'), 'Waiting on material', 'LVL for the header not here'); save(); return !!m && !!b; }"""

results = []
def step(ok, msg):
    results.append((bool(ok), msg))
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)

def rgb_hex(s):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', s or '')
    return '#%02x%02x%02x' % tuple(int(x) for x in m.groups()) if m else (s or '').strip().lower()

async def tap(pg, sel, nth=0):
    L = pg.locator(sel).nth(nth)
    try:
        await L.scroll_into_view_if_needed(timeout=2000)
        await L.tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(250)
    return True

async def fill(pg, sel, text):
    try:
        await pg.locator(sel).first.fill(text, timeout=3000)
    except Exception:
        print('  (could not type in ' + sel + ')', flush=True)

async def pick(pg, sel, value):
    try:
        await pg.locator(sel).first.select_option(value, timeout=3000)
    except Exception:
        print('  (could not choose in ' + sel + ')', flush=True)

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

SCREEN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const own = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  const se = document.scrollingElement, pg = document.getElementById('fa-page');
  const tab = document.querySelector('#fa-page [data-fp-tab][aria-selected="true"]');
  return { own: own ? own.dataset.faScreen : '', top: (document.getElementById('fa-top') || {}).innerText || '', back: vis(document.querySelector('#fa-top [data-fa-back]')),
    host: document.body.classList.contains('fa-host'), tab: tab ? tab.dataset.fpTab : '',
    tabs: [...document.querySelectorAll('#fa-page [data-fp-tab]')].filter(vis).map((b) => b.dataset.fpTab),
    page: pg && vis(pg) ? pg.innerText : '',
    sideways: Math.max(se.scrollWidth - se.clientWidth, pg && vis(pg) ? pg.scrollWidth - pg.clientWidth : 0, ...[...document.querySelectorAll('#fa-page *')].filter((e) => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'hidden' && getComputedStyle(e).overflowX !== 'visible').map((e) => e.scrollWidth - e.clientWidth)),
    ground: pg ? getComputedStyle(pg).backgroundColor : '' };
}"""
# what the frame draws: its text (for money and glyphs), the filled primaries in view, the tap targets that are too small
DRAWN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const roots = [...document.querySelectorAll('#fa-top, #fa-page, #fa-bar, #fp-sheet')].filter(vis);
  const txt = roots.map((e) => e.innerText + ' ' + [...e.querySelectorAll('[aria-label]')].map((x) => x.getAttribute('aria-label')).join(' ')).join(' ');
  const prim = [...document.querySelectorAll('.btn.primary, [data-fa-primary], [data-fp-primary]')].filter((b) => vis(b) && b.getBoundingClientRect().bottom > 0 && b.getBoundingClientRect().top < innerHeight);
  const small = roots.flatMap((r) => [...r.querySelectorAll('button, [role=button], a, select, input[type=date], input[type=radio] + *, label.fp-radio')]).filter(vis).map((b) => { const q = b.getBoundingClientRect(); return { t: (b.innerText || b.getAttribute('aria-label') || b.tagName).trim().split('\\n')[0].slice(0, 30), h: Math.round(q.height), w: Math.round(q.width) }; }).filter((x) => x.h < 44 || x.w < 44);
  return { txt, prim: prim.map((b) => (b.innerText || b.getAttribute('aria-label') || '').trim()), small };
}"""
# what the records say the Today tab must show for the job today
TODAY_TRUTH = """(pid) => { const p = DB.projects.find((x) => x.id === pid), td = today();
  const work = (p.tasks || []).filter((t) => 'done' !== t.status && 'milestone' !== t.type && 'build' === (t.track || 'build') && t.start <= td && t.end >= td).length;
  const ms = (p.tasks || []).filter((t) => 'milestone' === t.type && 'done' !== t.status && (t.start === td || t.end === td)).length;
  const insp = (p.inspections || []).filter((i) => i.date === td && !['passed', 'failed', 'cancelled'].includes(i.status)).length;
  const dels = (DB.pos || []).filter((po) => po.projectId === pid && ['issued', 'partial'].includes(po.status) && po.expected === td).length + (p.materials || []).filter((m) => m.eta === td && 'on-site' !== m.status).length;
  const subs = ((DB.field || {}).subs || []).filter((s) => s.projectId === pid && s.date === td).length;
  const plan = plSheets(pid, { current: true }).filter((s) => s.issuedOn === td).length;
  const now = appNowIso(), inNow = new Set((DB.time || []).filter((t) => t.date === td && t.projectId === pid && (!t.in || t.in <= now) && (!t.out || t.out > now)).map((t) => t.empId)).size;
  const onsite = ((DB.field || {}).subs || []).filter((s) => s.projectId === pid && s.date === td && 'onsite' === s.status).length;
  const clocked = new Set((DB.time || []).filter((t) => t.date === td && t.projectId === pid && (!t.in || t.in <= now)).map((t) => t.empId)).size;
  return { work, due: ms + insp + dels, subs, inNow: inNow + onsite, clocked, plan, mine: tkMineOpen(msgMe().id).filter((t) => t.projectId === pid).length }; }"""
# what the Today tab draws (Alan, 12-31, docs/design/field/project_proposed_today.png)
TODAY_DRAWN = """() => { const q = (s) => [...document.querySelectorAll('#fa-page ' + s)], vis = (e) => !!e && e.getClientRects().length > 0, n = (s) => +(((document.querySelector('#fa-page ' + s) || {}).innerText || '-1').trim().split(/\\s+/)[0]);
  const here = q('[data-fp-here]').map((r) => ({ st: r.dataset.fpHere, txt: r.innerText.replace(/\\s+/g, ' ').trim(), call: !!r.querySelector('[data-fp-call], [data-fp-chatwith]') }));
  const bar = document.getElementById('fa-bar'), top = document.getElementById('fa-top');
  return { work: q('[data-fp-day="work"]').length, workN: n('[data-fp-work-n]'), more: +((document.querySelector('#fa-page [data-fp-more="work"] [data-fp-more-n]') || {}).innerText || 0), moreGo: !!document.querySelector('#fa-page button[data-fp-more="work"][data-fp-goto="sched"]'),
    due: q('[data-fp-day]').filter((r) => 'work' !== r.dataset.fpDay).length, here, hereHead: ((document.querySelector('#fa-page [data-fp-here-n]') || {}).innerText || '').replace(/\\s+/g, ' ').trim(),
    up: q('[data-fp-up]').length, upMore: +((document.querySelector('#fa-page [data-fp-more="up"] [data-fp-more-n]') || {}).innerText || 0), pct: q('[data-fp-day="work"] .fpt-pc b').map((b) => b.innerText),
    plan: +((document.querySelector('#fa-page [data-fp-planchange]') || {}).dataset || {}).fpPlanchange || 0, review: !!document.querySelector('#fa-page [data-fp-planchange] [data-fp-review]'),
    first: !!document.querySelector('#fp-body > [data-fp-planchange]:first-child'), mine: q('[data-fp-mine] [data-tkopen]').length, mineN: n('[data-fp-mine-n]'),
    tabN: Object.fromEntries(q('[data-fp-tabn]').map((i) => [i.dataset.fpTabn, +i.innerText])), bar: vis(bar), plus: bar ? Math.round(bar.querySelector('.fa-plus').getBoundingClientRect().width) : 0,
    contact: ((top.querySelector('[data-fp-contact]') || {}).innerText || '').replace(/\\s+/g, ' ').trim(), call: (top.querySelector('a[data-fp-call]') || { getAttribute: () => '' }).getAttribute('href') || '', chat: (top.querySelector('[data-fp-chatwith]') || { dataset: {} }).dataset.fpChatwith || '',
    round: q('.fpt-list, .fpt-row, .fpt-ic, #fp-body .fp-btn, .fpt-plan').map((e) => parseFloat(getComputedStyle(e).borderTopLeftRadius) || 0).reduce((a, b) => Math.max(a, b), 0) }; }"""
DOCS_TRUTH = """(pid) => { const p = DB.projects.find((x) => x.id === pid), S2 = plSheets(pid, { current: true }), fids = new Set(plDB().sheets.map((s) => s.fileId).filter(Boolean));
  const other = (p.files || []).filter((f) => !fids.has(f.id) && 'photo' !== f.cat && 'receipt' !== f.cat && !fileIsMoney(f)).length;
  return { total: S2.length + other }; }"""

async def screen(pg):
    return await pg.evaluate(SCREEN)

async def open_project(pg, who):
    await tap(pg, '#fa-bar [data-fa-tab="projects"]')
    ok = await tap(pg, f'#fa-projects [data-fa-job="{PID}"]')
    s = await screen(pg)
    step(ok and s['own'] == 'project' and s['back'] and not s['host'] and JOB in s['top'] and s['tab'] == 'today',
         f'{who}: Projects > {JOB} opens the field app\'s project page on Today, with Back ({s["own"]}, tab {s["tab"]!r}, top {s["top"][:40]!r})')
    return s

async def tab(pg, k):
    await tap(pg, f'#fa-page [data-fp-tab="{k}"]')
    return await screen(pg)

async def rules(pg, who, where, money=True):
    s = await screen(pg)
    D = await pg.evaluate(DRAWN)
    m = MONEY.findall(D['txt']) if money else []
    g = GLYPH.findall(D['txt'])
    # the rules are checked on the project page's own screens only: on any other screen the step fails, not passes
    step(s['own'] in ('project', 'folder', 'phase', 'newtask') and s['sideways'] <= 0 and len(D['prim']) <= 1 and not g and not m and not D['small'],
         f'{who}: {where} does not scroll sideways ({s["sideways"]}px), has one filled primary at most ({D["prim"]}), no glyph icons {g or ""}, no money {m or ""}, every tap target 44 px {D["small"][:3] or ""}')

async def toast_text(pg):
    return await pg.evaluate("() => { const t = document.getElementById('toast'); return t ? t.innerText + ' | ' + [...t.querySelectorAll('button, a')].map((b) => b.innerText).join(',') : ''; }")

async def capture_off():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        print(await pg.evaluate(OFF_JS))
        await b.close()

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.set_viewport_size({'width': 390, 'height': 844})
        # ---- 0. the switch off: the PM's job page and the foreman's Today are what master drew
        off = await pg.evaluate(OFF_JS)
        fa = off.pop('fa')
        step(off['job'] == OFF_MASTER['job'] and not fa, f'switch off: the PM\'s job page is unchanged from master ({off["job"]})')
        step(off['ftoday'] == OFF_MASTER['ftoday'] and not fa, f'switch off: the foreman\'s Today is unchanged from master ({off["ftoday"]})')
        await pg.goto(URL + '?field=1')
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
        await pg.wait_for_timeout(200)
        await pg.evaluate(SETUP)

        # ---- 1. the foreman
        who = 'foreman'
        await sign_in(pg, 'u_angel')
        s = await open_project(pg, who)
        step(s['tabs'] == ['today', 'docs', 'photos', 'people', 'sched', 'tasks'], f'{who}: six tabs, Today first, Schedule among them ({s["tabs"]})')
        T = await pg.evaluate(TODAY_TRUTH, PID)
        got = await pg.evaluate(TODAY_DRAWN)
        step(T['work'] >= 1 and got['work'] >= 1 and got['work'] + got['more'] == T['work'] and got['workN'] == got['work'] and (got['more'] == 0 or got['moreGo']),
             f'{who}: Work Today lists each running phase once: the ones with someone on them, the rest one tap away in Schedule (rows {got["work"]}, count {got["workN"]}, more {got["more"]}, running {T["work"]})')
        step(got['due'] == T['due'], f'{who}: what is due today that is not a phase (inspections, deliveries, milestones) has a row each (rows {got["due"]}, records {T["due"]})')
        H = got['here']
        nin = len([h for h in H if h['st'] == 'in'])
        step(len(H) >= T['clocked'] + T['subs'] and nin == T['inNow'] and got['hereHead'] == f'{nin} of {len(H)}',
             f'{who}: Here Today has everyone clocked in on the job today and the subs booked for today, and its count equals its rows ({got["hereHead"]!r}, rows {len(H)}, in {nin}, records in {T["inNow"]}, clocked {T["clocked"]}, subs {T["subs"]})')
        miss = [h for h in H if h['st'] in ('miss', 'warn', 'due')]
        step(any('Since' in h['txt'] for h in H if h['st'] == 'in') and all(h['call'] for h in miss if 'Angel' not in h['txt']) and not any(h['call'] for h in H if h['st'] in ('in', 'left')),
             f'{who}: he sees when each person clocked in, and Call is on the ones who are not here ({[h["txt"] for h in H][:6]})')
        step(got['plan'] >= 1 and got['plan'] == T['plan'] and got['review'] and got['first'], f'{who}: a plan change made today is at the top of Today with Review (shown {got["plan"]}, sheets revised today {T["plan"]})')
        step(T['mine'] >= 1 and got['mine'] == T['mine'] and got['mineN'] == T['mine'], f'{who}: his own tasks on this job are on Today, the count equals the rows (rows {got["mine"]}, count {got["mineN"]}, tkMineOpen {T["mine"]})')
        step(got['tabN'].get('tasks') == T['mine'] and got['tabN'].get('docs') == got['plan'], f'{who}: the Tasks tab counts Needs You and the Documents tab counts the changed sheets ({got["tabN"]}, mine {T["mine"]}, sheets {got["plan"]})')
        step(got['bar'] and got['plus'] == 64 and 'PM' in got['contact'] and 'Alan' in got['contact'] and got['call'].startswith('tel:') and got['chat'] == 'u_alan',
             f'{who}: the bottom menu stays inside the job, and the top names the PM with Call and Chat (bar {got["bar"]}, plus {got["plus"]}, {got["contact"]!r}, {got["call"]!r}, chat {got["chat"]!r})')
        step(got['up'] >= 1 and got['up'] <= 3 and got['round'] <= 4, f'{who}: Coming Up shows three at most, the rest in Schedule ({got["up"]} rows, {got["upMore"]} more), and Today\'s corners are squared (largest radius {got["round"]}px)')
        # Create from inside the job is about this job; a screen inside the job (a phase) takes the whole height
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        cj = await pg.evaluate("() => ({ sheet: document.getElementById('fa-sheet').classList.contains('on'), here: typeof fgHere === 'function' ? fgHere() : '' })")
        await pg.evaluate("() => { faSheetOn = false; render(); }")
        await tap(pg, '#fa-page button[data-fp-day="work"]')
        ph = await pg.evaluate("() => ({ own: ([...document.querySelectorAll('#fa-page > [data-fa-screen]')][0] || { dataset: {} }).dataset.faScreen, bar: document.getElementById('fa-bar').getClientRects().length > 0 })")
        await pg.evaluate("() => faBack()")
        await pg.wait_for_timeout(300)
        back = await pg.evaluate("() => ({ tab: fpTab, bar: document.getElementById('fa-bar').getClientRects().length > 0 })")
        step(cj['sheet'] and cj['here'] == PID and ph['own'] == 'phase' and not ph['bar'] and back['tab'] == 'today' and back['bar'],
             f'{who}: Create opens from inside the job and is about this job; a phase opens on the whole screen and Back returns to Today ({cj}, {ph}, {back})')
        await rules(pg, who, 'Today')
        await shot(pg, '6e_today_foreman')
        await tap(pg, '#fa-page [data-fp-review]')
        v = await pg.evaluate("() => { const V = document.getElementById('viewer'); return V && V.classList.contains('on') ? (document.getElementById('v-name') || {}).innerText || 'on' : ''; }")
        step(bool(v), f'{who}: Review opens the changed sheet in the platform\'s viewer ({v!r})')
        await pg.evaluate("() => document.getElementById('v-close') && document.getElementById('v-close').click()")
        await pg.wait_for_timeout(200)
        # Documents
        s = await tab(pg, 'docs')
        # the folder list: a folder with items is a button, an empty one stays in the list but is not a tap (Alan, 01-01)
        F = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-folders] > *')].map((r) => ({ k: r.dataset.fpFolder || r.dataset.fpFolderEmpty, tap: 'BUTTON' === r.tagName, t: (r.querySelector('.fpt-rt') || {}).innerText || '', n: +((r.querySelector('[data-fp-n]') || {}).dataset || {}).fpN || 0, ch: +((r.querySelector('[data-fp-folder-chn]') || {}).dataset || {}).fpFolderChn || 0 }))")
        names = [x['t'] for x in F]
        step(names[:9] == FOLDERS and (len(names) == 9 or names[9:] == ['Other']), f'{who}: Documents shows Alan\'s nine folders in his order ({names})')
        D = await pg.evaluate(DOCS_TRUTH, PID)
        tot = sum(x['n'] for x in F)
        step(D['total'] >= 1 and tot == D['total'], f'{who}: the folders\' counts add up to the job\'s current sheets and files ({tot}, records {D["total"]})')
        # Documents to the picture (docs/design/field/project_proposed_docs.png): what changed this week first, a search, empty folders stay
        W = await pg.evaluate("""(pid) => { const td = today(), from = iso(addDays(td, -6)), S = plSheets(pid, { current: !0 }).filter((x) => x.issuedOn && x.issuedOn >= from && x.issuedOn <= td);
          const rows = [...document.querySelectorAll('#fa-page [data-fp-changed] [data-fp-sheet]')].map((r) => r.dataset.fpSheet), byId = Object.fromEntries(S.map((x) => [x.id, x]));
          return { want: S.map((x) => x.id).sort(), rows, n: +((document.querySelector('#fa-page [data-fp-changed-n]') || {}).innerText || 0), head: +((document.querySelector('#fa-page [data-fp-docs-n]') || {}).innerText || -1),
            order: rows.map((id) => (byId[id] || {}).issuedOn || ''), waits: [...document.querySelectorAll('#fa-page [data-fp-changed] [data-fp-waits]')].length, wantWaits: S.filter((x) => (x.issuedOn === td || x.told) && !(x.verify && x.verify.at)).length,
            y: (document.querySelector('#fa-page [data-fp-changed]') || document.body).getBoundingClientRect().top, fy: (document.querySelector('#fa-page [data-fp-folders]') || document.body).getBoundingClientRect().top,
            search: !!document.querySelector('#fa-page #fp-docq') }; }""", PID)
        step(len(W['want']) >= 1 and sorted(W['rows']) == W['want'] and W['n'] == len(W['rows']) and W['order'] == sorted(W['order'], reverse=True) and W['y'] < W['fy'] and W['waits'] == W['wantWaits'],
             f'{who}: Changed This Week lists every sheet issued in the last seven days, newest first, above the folders; the ones not verified are marked ({len(W["rows"])} rows, records {len(W["want"])}, count {W["n"]}, waiting {W["waits"]} of {W["wantWaits"]})')
        empty = [x for x in F if not x['n']]
        step(W['head'] == tot and all(not x['tap'] for x in empty) and all(x['tap'] for x in F if x['n']) and sum(x['ch'] for x in F) == len(W['rows']),
             f'{who}: the Folders count equals the folders\' own counts, an empty folder stays in the list and is not a tap, and the folders\' "changed" marks add up to the changed sheets ({W["head"]}, {tot}; empty {[x["t"] for x in empty]}; changed {sum(x["ch"] for x in F)})')
        # the search: a sheet by its number, across folders; nothing found says so; clearing brings the folders back
        num = await pg.evaluate("(pid) => (plSheets(pid, { current: !0 }).find((x) => /^A-3/.test(x.number)) || plSheets(pid, { current: !0 })[0]).number", PID)
        await pg.locator('#fa-page #fp-docq').fill(num.lower())
        await pg.wait_for_timeout(250)
        R = await pg.evaluate("() => ({ rows: [...document.querySelectorAll('#fa-page [data-fp-results] [data-fp-sheet], #fa-page [data-fp-results] [data-fp-file]')].map((r) => r.innerText.replace(/\\s+/g, ' ').trim().slice(0, 60)), n: +((document.querySelector('#fa-page [data-fp-results-n]') || {}).innerText || -1), folders: !!document.querySelector('#fa-page [data-fp-folders]'), focus: 'fp-docq' === (document.activeElement || {}).id, val: document.getElementById('fp-docq').value })")
        step(W['search'] and len(R['rows']) >= 1 and R['n'] == len(R['rows']) and all(num in r for r in R['rows']) and not R['folders'] and R['focus'] and R['val'] == num.lower(),
             f'{who}: typing a sheet number finds it across the folders and the field keeps the cursor ({num!r}: {R["rows"]}, count {R["n"]})')
        await rules(pg, who, 'Documents search')
        await pg.locator('#fa-page #fp-docq').fill('zzqq')
        await pg.wait_for_timeout(250)
        none = await pg.evaluate("() => ({ t: (document.querySelector('#fa-page [data-fp-results]') || {}).innerText || '', n: +((document.querySelector('#fa-page [data-fp-results-n]') || {}).innerText || -1) })")
        await tap(pg, '#fa-page [data-fp-docclr]')   # the field's own Clear, a line-drawn icon
        await pg.wait_for_timeout(250)
        back = await pg.evaluate("() => document.querySelectorAll('#fa-page [data-fp-folders] > *').length")
        step(0 == none['n'] and none['t'].strip() != '' and back == len(F), f'{who}: a search that finds nothing says so, and clearing it brings the folders back ({none["t"].strip()!r}, {back} folders)')
        await rules(pg, who, 'Documents')
        await shot(pg, '6_documents_foreman')
        cd = next((x for x in F if x['t'] == 'CD Set'), {'n': 0, 'k': ''})
        await tap(pg, f'#fa-page [data-fp-folder="{cd["k"]}"]')
        s = await screen(pg)
        rows = await pg.evaluate("() => document.querySelectorAll('#fa-page [data-fp-sheet]').length")
        step(cd['n'] >= 1 and s['own'] == 'folder' and rows == cd['n'] and 'CD Set' in s['top'], f'{who}: CD Set opens its sheet list, one row per sheet its count promised ({rows} rows, count {cd["n"]})')
        FO = await pg.evaluate("""(pid) => { const td = today(), from = iso(addDays(td, -6)), by = Object.fromEntries(plSheets(pid, { current: !0 }).map((x) => [x.id, x])), ch = (id) => { const x = by[id]; return !!(x && x.issuedOn >= from && x.issuedOn <= td); };
          const ids = [...document.querySelectorAll('#fa-page [data-fp-folder-rows] [data-fp-sheet]')].map((r) => r.dataset.fpSheet), flags = ids.map(ch);
          return { flags, top: +((document.querySelector('#fa-top [data-fp-folder-ch]') || {}).innerText || 0), bar: getComputedStyle(document.getElementById('fa-bar')).display, search: !!document.querySelector('#fa-page #fp-docq') }; }""", PID)
        nch = sum(1 for f in FO['flags'] if f)
        step(FO['flags'] == sorted(FO['flags'], reverse=True) and FO['top'] == nch == cd['ch'] and FO['bar'] == 'none' and FO['search'],
             f'{who}: inside the folder the changed sheets come first, the header counts them, and the folder has its own search ({nch} changed, header {FO["top"]}, folder row {cd["ch"]})')
        await pg.locator('#fa-page #fp-docq').fill('stair')
        await pg.wait_for_timeout(250)
        fr = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-folder-rows] [data-fp-sheet]')].map((r) => r.innerText.replace(/\\s+/g, ' ').trim().slice(0, 50))")
        await pg.locator('#fa-page #fp-docq').fill('')
        await pg.wait_for_timeout(250)
        step(len(fr) >= 1 and all('tair' in r for r in fr) and len(fr) < rows, f'{who}: the folder\'s search narrows its own list ({fr})')
        await rules(pg, who, 'the sheet list')
        await shot(pg, '6b_sheets_foreman')
        await tap(pg, '#fa-page [data-fp-sheet]')
        v = await pg.evaluate("() => { const V = document.getElementById('viewer'); return V && V.classList.contains('on') ? (document.getElementById('v-name') || {}).innerText : ''; }")
        step(bool(v), f'{who}: a sheet opens in the platform\'s viewer ({v!r})')
        await pg.evaluate("() => document.getElementById('v-close') && document.getElementById('v-close').click()")
        await tap(pg, '#fa-top [data-fa-back]')
        s = await screen(pg)
        step(s['own'] == 'project' and s['tab'] == 'docs', f'{who}: Back from the folder returns to Documents ({s["own"]}, {s["tab"]})')
        # Photos
        s = await tab(pg, 'photos')
        n = await pg.evaluate("() => document.querySelectorAll('#fa-page [data-fp-photo]').length")
        want = await pg.evaluate("(pid) => (DB.photos || []).filter((x) => x.projectId === pid && 'receipt' !== x.source && !/^receipt/i.test(x.caption || '')).length", PID)
        # grouped by the day each was taken, newest day first (Alan, 2027-01-01: "Photos should be grouped by date")
        G = await pg.evaluate("""(pid) => { const day = (x) => String(x.at || x.date || '').slice(0, 10), rec = Object.fromEntries((DB.photos || []).filter((x) => x.projectId === pid).map((x) => [x.id, day(x)]));
          const heads = [...document.querySelectorAll('#fa-page [data-fp-photos-day]')];
          return heads.map((h) => { const grid = h.nextElementSibling, tiles = [...grid.querySelectorAll('[data-fp-photo]')];
            return { d: h.dataset.fpPhotosDay, head: h.innerText.replace(/\\s+/g, ' ').trim(), n: +h.querySelector('[data-fp-photos-n]').innerText, tiles: tiles.length, right: tiles.every((t) => rec[t.dataset.fpPhoto] === h.dataset.fpPhotosDay) }; }); }""", PID)
        days = [g['d'] for g in G]
        cnt = sum(g['n'] for g in G)
        step(want >= 1 and n == want and cnt == n and all(g['n'] == g['tiles'] and g['right'] for g in G) and days == sorted(days, reverse=True) and len(set(days)) == len(days),
             f'{who}: Photos are grouped by the day taken, newest day first; every tile is under its own date and each day\'s count equals its tiles ({n} tiles, records {want}, days {[(g["head"]) for g in G][:5]})')
        await rules(pg, who, 'Photos')
        await shot(pg, '6_photos_foreman')
        await tap(pg, '#fa-page [data-fp-photo]')
        lb = await pg.evaluate("() => !!document.getElementById('pst-lb')")
        step(lb, f'{who}: a photo opens in the platform\'s photo viewer')
        await pg.evaluate("() => document.getElementById('pst-lb') && document.getElementById('pst-lb').remove()")
        # People
        s = await tab(pg, 'people')
        P = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-person]')].map((r) => r.dataset.fpPerson)")
        step(len(P) >= 2 and 'u_alberto' in P and 'u_alan' in P and 'u_angel' in P, f'{who}: People lists the job\'s crew and its PM ({P})')
        # People to the standard (Alan, 01-02): a flat list, a dot on whoever is clocked in on the job now, Call and the subs for those who run it
        PP = await pg.evaluate("""(pid) => { const td = today(), now = appNowIso(), inEmp = new Set((DB.time || []).filter((x) => x.date === td && x.projectId === pid && (!x.in || x.in <= now) && (!x.out || x.out > now)).map((x) => x.empId));
          const E = Object.fromEntries((DB.employees || []).map((e) => [e.id, e])), inName = new Set([...inEmp].map((id) => (E[id] || {}).name).filter(Boolean));
          const rows = [...document.querySelectorAll('#fa-page [data-fp-people] [data-fp-person]')], U = Object.fromEntries(DB.users.map((x) => [x.id, x]));
          const subs = [...new Set(((DB.field || {}).subs || []).filter((x) => x.projectId === pid && x.vendor).map((x) => x.vendor))];
          return { n: +((document.querySelector('#fa-page [data-fp-people-n]') || {}).innerText || -1), rows: rows.length,
            dots: rows.filter((r) => r.querySelector('[data-fp-on-site]')).map((r) => r.dataset.fpPerson).sort(), want: rows.map((r) => r.dataset.fpPerson).filter((id) => U[id] && (inEmp.has(U[id].empId) || inName.has(U[id].name))).sort(),
            calls: rows.filter((r) => r.querySelector('a[data-fp-call][href^="tel:"]')).length, chats: rows.filter((r) => r.querySelector('[data-fp-chatwith]')).length,
            subRows: document.querySelectorAll('#fa-page [data-fp-subs] [data-fp-subrow]').length, subN: +((document.querySelector('#fa-page [data-fp-subs-n]') || {}).innerText || 0), subWant: subs.length,
            round: [...document.querySelectorAll('#fa-page #fp-body *')].filter((e) => e.getBoundingClientRect().width > 30 && parseFloat(getComputedStyle(e).borderTopLeftRadius) > 4).map((e) => e.className).slice(0, 4) }; }""", PID)
        step(PP['n'] == PP['rows'] == len(P) and PP['dots'] == PP['want'] and PP['chats'] == len(P) - 1 and PP['calls'] >= 1 and PP['subRows'] == PP['subN'] == PP['subWant'] and not PP['round'],
             f'{who}: People counts its rows, marks exactly the people clocked in on the job now, gives Chat on everyone else and Call, lists the job\'s subs, and has squared corners ({PP})')
        await rules(pg, who, 'People')
        await shot(pg, '6_people_foreman')
        # Schedule: List first
        s = await tab(pg, 'sched')
        L = await pg.evaluate("() => ({ mode: (document.querySelector('#fa-page [data-fp-mode][aria-selected=true]') || {}).dataset?.fpMode || '', heads: [...document.querySelectorAll('#fa-page [data-fp-when]')].map((h) => h.dataset.fpWhen), rows: document.querySelectorAll('#fa-page [data-fp-row]').length, edit: document.querySelectorAll('#fa-page input:not([type=radio]), #fa-page [contenteditable], #fa-page [draggable=true]').length })")
        step(L['mode'] == 'list' and L['rows'] >= 1 and L['heads'] and L['heads'][0] == 'today', f'{who}: Schedule opens on its List, today first ({L})')
        rd = await pg.evaluate("() => ({ round: [...document.querySelectorAll('#fa-page #fp-body *')].filter((e) => e.getBoundingClientRect().width > 30 && parseFloat(getComputedStyle(e).borderTopLeftRadius) > 4).map((e) => String(e.className)).slice(0, 4), pad: Math.round((document.querySelector('#fa-page [data-fp-when] .fp-row') || document.body).getBoundingClientRect().left) })")
        step(not rd['round'] and rd['pad'] == 0, f'{who}: the Schedule list is flat on the ground with squared corners ({rd})')
        step(L['edit'] == 0, f'{who}: the schedule cannot be changed from the field (no field, drag or edit on it: {L["edit"]})')
        await rules(pg, who, 'the schedule list')
        await shot(pg, '6f_schedule_list_foreman')
        await tap(pg, '#fa-page [data-fp-mode="timeline"]')
        TL = await pg.evaluate("() => ({ mode: (document.querySelector('#fa-page [data-fp-mode][aria-selected=true]') || {}).dataset?.fpMode || '', bars: document.querySelectorAll('#fa-page [data-fp-bar]').length, today: !!document.querySelector('#fa-page [data-fp-todayline]'), frame: !!document.querySelector('#fa-page [data-fp-bar=frame]') })")
        step(TL['mode'] == 'timeline' and TL['bars'] >= 1 and TL['today'] and TL['frame'], f'{who}: Timeline draws a bar per phase and a line for today ({TL})')
        await rules(pg, who, 'the timeline')
        await shot(pg, '6g_timeline_foreman')
        await tap(pg, '#fa-page [data-fp-mode="list"]')
        await tap(pg, '#fa-page [data-fp-mode="timeline"]')
        before = await pg.evaluate("() => JSON.stringify(DB.projects.find((p) => p.id === 'p121').tasks.find((t) => t.id === 'frame'))")
        await tap(pg, '#fa-page [data-fp-bar="frame"]')
        s = await screen(pg)
        ph = await pg.evaluate("() => ({ dates: (document.querySelector('#fa-page [data-fp-dates]') || {}).innerText || '', n: +((document.querySelector('#fa-page [data-fp-phase-n]') || {}).innerText || -1), rows: document.querySelectorAll('#fa-page [data-fp-phase-tasks] [data-tkopen]').length, want: tkAll({ open: true }).filter((t) => t.projectId === 'p121' && tkLinks(tdyRec(t) || {}).some((l) => l.kind === 'sched' && l.id === 'frame')).length, photos: document.querySelectorAll('#fa-page [data-fp-photo]').length, late: !!document.querySelector('#fa-page [data-fp-late]'), done: !!document.querySelector('#fa-page [data-fp-done]') })")
        step(s['own'] == 'phase' and 'Framing' in s['top'] and ph['dates'] and ph['late'] and ph['done'], f'{who}: a bar opens its phase: dates, Running Late and Report Done ({s["top"][:50]!r}, {ph["dates"]!r})')
        step(ph['photos'] >= 1, f'{who}: the phase shows the photos taken on it ({ph["photos"]})')
        await rules(pg, who, 'the phase')
        await shot(pg, '6h_phase_foreman')
        # a task blocked on the phase through tkBlock (rec.link kind sched) is on the phase's Tasks; count equals rows
        BL = await pg.evaluate("() => ({ rows: [...document.querySelectorAll('#fa-page [data-fp-phase-tasks] [data-tkopen]')].map((r) => r.innerText.split('\\n')[0]), n: +((document.querySelector('#fa-page [data-fp-phase-n]') || {}).innerText || -1) })")
        step(any(r.startswith('Blocked:') for r in BL['rows']) and BL['n'] == len(BL['rows']) and BL['n'] == ph['want'], f'{who}: a task blocked on the phase (tkBlock) shows on it; count equals rows ({BL})')
        # nothing on any phase's task list carries money (the PM's Watch tasks included)
        MW = await pg.evaluate("() => { const rx = /\\$\\s?\\d|\\b\\d[\\d,]*\\.\\d\\d\\b|\\bbudget\\b|\\bcontract value\\b/i, out = []; DB.projects.forEach((p) => (p.tasks || []).forEach((t) => fpPhaseTasks(p, t).forEach((x) => rx.test(x.title || '') && out.push(x.title)))); return out; }")
        step(not MW, f'{who}: no task on any phase\'s list carries money words {MW or ""}')
        await tap(pg, '#fa-page [data-fp-done]')
        O = await pg.evaluate("() => [...document.querySelectorAll('#fp-sheet [data-fp-open-task]')].map((r) => r.innerText.split('\\n')[0])")
        n0 = await pg.evaluate("() => DB.field.raises.length")
        await tap(pg, '#fp-sheet [data-fp-send]')
        n1 = await pg.evaluate("() => DB.field.raises.length")
        still = await pg.evaluate("() => !!document.getElementById('fp-sheet')")
        step(any(x.startswith('Blocked:') for x in O) and n1 == n0 and still, f'{who}: Report Done lists the blocked task and does not send without a note ({O}, {n0} to {n1}, sheet open {still})')
        await pg.locator('#fp-sheet [data-fp-sheetx]').tap(position={'x': 40, 'y': 40})
        await pg.wait_for_timeout(250)
        # Running Late
        await tap(pg, '#fa-page [data-fp-late]')
        sh = await pg.evaluate("() => (document.getElementById('fp-sheet') || {}).innerText || ''")
        step('Running Late' in sh, f'{who}: Running Late opens its sheet ({sh[:60]!r})')
        await rules(pg, who, 'the Running Late sheet')
        await shot(pg, '6h_late_sheet_foreman')
        await fill(pg, '#fp-note', 'Waiting on the LVL for the header, two days')
        n0 = await pg.evaluate("() => DB.field.raises.length")
        await tap(pg, '#fp-sheet [data-fp-send]')
        R = await pg.evaluate("() => { const r = DB.field.raises[DB.field.raises.length - 1]; return { n: DB.field.raises.length, type: r.type, taskId: r.taskId, by: r.by, at: r.at, to: r.to, pid: r.projectId, now: appNowIso().slice(0, 13) }; }")
        step(R['n'] == n0 + 1 and R['type'] == 'late' and R['taskId'] == 'frame' and R['by'] == 'Angel' and R['to'] == 'pm' and R['pid'] == PID and R['at'][:13] == R['now'],
             f'{who}: Running Late sends the PM a flag naming the phase, who and when, on the app\'s clock ({R})')
        t = await toast_text(pg)
        step('Alan' in t and 'Open' in t, f'{who}: the toast says it went to the PM, with Open ({t[:90]!r})')
        rep = await pg.evaluate("() => (document.querySelector('#fa-page [data-fp-reported]') || {}).innerText || ''")
        step('Running Late' in rep and 'Angel' in rep, f'{who}: the phase shows it was reported ({rep[:80]!r})')
        after = await pg.evaluate("() => JSON.stringify(DB.projects.find((p) => p.id === 'p121').tasks.find((t) => t.id === 'frame'))")
        step(before == after, f'{who}: Running Late does not change the schedule line')
        # Add Task on the phase
        n_before = ph['want']
        await tap(pg, '#fa-page [data-fp-addtask]')
        s = await screen(pg)
        NT = await pg.evaluate("() => ({ radios: [...document.querySelectorAll('#fa-page [data-fp-nt-sched]')].map((r) => ({ k: r.dataset.fpNtSched, on: r.getAttribute('aria-checked') === 'true', sug: !!r.querySelector('[data-fp-suggested]') })), who: [...((document.getElementById('fp-nt-who') || {}).options || [])].map((o) => o.value) })")
        chosen = [x['k'] for x in NT['radios'] if x['on']]
        sug = [x['k'] for x in NT['radios'] if x['sug']]
        step(s['own'] == 'newtask' and chosen == ['frame'] and sug == ['frame'] and NT['radios'] and NT['radios'][-1]['k'] == '', f'{who}: Add Task opens New Task with this phase Suggested and chosen, Not on the Schedule last ({chosen}, suggested {sug}, {len(NT["radios"])} choices)')
        step('u_alberto' in NT['who'] and 'u_klein' not in NT['who'], f'{who}: the task can go to the job\'s crew, never a client ({NT["who"]})')
        await rules(pg, who, 'New Task')
        await shot(pg, '6i_newtask_foreman')
        await fill(pg, '#fp-nt-title', 'Fire blocking at the top plate, north wall')
        await pick(pg, '#fp-nt-who', 'u_alberto')
        await tap(pg, '#fa-page [data-fp-create]')
        rec = await pg.evaluate("() => { const a = DB.projects.find((p) => p.id === 'p121').actions.find((x) => /^Fire blocking/.test(x.title)); return a ? { sched: (tkLinks(a).find((l) => l.kind === 'sched') || {}).id || '', assignee: a.assignee, handoff: !!a.handoff, by: a.assignedByUid || '' } : null; }")
        step(rec and rec['sched'] == 'frame' and rec['assignee'] == 'Alberto' and not rec['handoff'] and rec['by'] == 'u_angel', f'{who}: the task is made through the one task creator, on the phase, Alberto\'s at once (down the chain) ({rec})')
        t = await toast_text(pg)
        step('Alberto' in t and 'Open' in t, f'{who}: the toast names who has it, with Open ({t[:90]!r})')
        s = await screen(pg)
        ph2 = await pg.evaluate("() => ({ n: +((document.querySelector('#fa-page [data-fp-phase-n]') || {}).innerText || -1), rows: [...document.querySelectorAll('#fa-page [data-fp-phase-tasks] [data-tkopen]')].map((r) => r.innerText.split('\\n')[0]) })")
        step(s['own'] == 'phase' and ph2['n'] == n_before + 1 and len(ph2['rows']) == ph2['n'] and ph2['n'] >= 1 and any('Fire blocking' in r for r in ph2['rows']),
             f'{who}: back on the phase, the task is under its Tasks and the count equals the rows ({ph2})')
        await shot(pg, '6h_phase_with_task_foreman')
        # Report Done with an open task: the sheet lists it and asks
        await tap(pg, '#fa-page [data-fp-done]')
        O = await pg.evaluate("() => ({ open: [...document.querySelectorAll('#fp-sheet [data-fp-open-task]')].map((r) => r.innerText), txt: (document.getElementById('fp-sheet') || {}).innerText || '' })")
        step(len(O['open']) >= 1 and any('Fire blocking' in x for x in O['open']), f'{who}: Report Done lists the phase\'s open tasks first ({O["open"]})')
        await shot(pg, '6h_done_sheet_foreman')
        n0 = await pg.evaluate("() => DB.field.raises.length")
        await tap(pg, '#fp-sheet [data-fp-send]')
        n1 = await pg.evaluate("() => DB.field.raises.length")
        still = await pg.evaluate("() => !!document.getElementById('fp-sheet')")
        step(n1 == n0 and still, f'{who}: with open tasks, Report Done does not send until he says so ({n0} to {n1}, sheet open {still})')
        await fill(pg, '#fp-note', 'Fire blocking goes in tomorrow morning; the rest is done')
        await tap(pg, '#fp-sheet [data-fp-send]')
        R = await pg.evaluate("() => { const r = DB.field.raises[DB.field.raises.length - 1]; return { type: r.type, taskId: r.taskId, open: (r.openTasks || []).length, note: r.note }; }")
        step(R['type'] == 'done' and R['taskId'] == 'frame' and R['open'] >= 1 and 'tomorrow' in R['note'], f'{who}: Report Done goes to the PM with the open tasks named ({R})')
        st = await pg.evaluate("() => DB.projects.find((p) => p.id === 'p121').tasks.find((t) => t.id === 'frame').status")
        step(st != 'done', f'{who}: Report Done does not mark the schedule line done ({st})')
        # the three looks on the project page
        for name, ground in LOOKS.items():
            await pg.evaluate("(n) => faSetLook(n)", name)
            await pg.wait_for_timeout(150)
            g = await pg.evaluate("() => getComputedStyle(document.getElementById('fa-page')).backgroundColor")
            bar = await pg.evaluate("() => { const b = document.querySelector('#fa-page [data-fp-progress] i, #fa-page [data-fp-bar] i'); return b ? getComputedStyle(b).backgroundColor : ''; }")
            own = (await screen(pg))['own']
            step(own == 'phase' and rgb_hex(g) == ground, f'look {name}: the phase is drawn in the look\'s colors (ground {rgb_hex(g)}, bar {rgb_hex(bar)})')
            if name != 'mono':
                await shot(pg, '6h_phase_' + name)
        await pg.evaluate("() => faSetLook('mono')")
        await tap(pg, '#fa-top [data-fa-back]')
        s = await screen(pg)
        step(s['own'] == 'project' and s['tab'] == 'sched', f'{who}: Back from the phase returns to the Schedule ({s["own"]}, {s["tab"]})')
        # Tasks tab
        s = await tab(pg, 'tasks')
        TK = await pg.evaluate("() => ({ mine: document.querySelectorAll('#fa-page [data-fp-tasks-mine] [data-tkopen]').length, n: +((document.querySelector('#fa-page [data-fp-tasks-mine-n]') || {}).innerText || -1), want: tkMineOpen(msgMe().id).filter((t) => t.projectId === 'p121').length, all: (document.getElementById('fa-page') || {}).innerText || '' })")
        step(TK['want'] >= 1 and TK['mine'] == TK['want'] and TK['n'] == TK['want'] and 'Fire blocking' in TK['all'], f'{who}: Tasks shows his own on this job (count {TK["n"]}, rows {TK["mine"]}, tkMineOpen {TK["want"]}) and the one he gave Alberto')
        TS = await pg.evaluate("() => ({ head: ((document.querySelector('#fa-page .fp-ch span') || {}).innerText || '').trim(), meta: [...document.querySelectorAll('#fa-page [data-fp-tasks-mine] .tkr-m')].map((m) => m.innerText), job: msgJobName(DB.projects.find((x) => x.id === 'p121')), round: [...document.querySelectorAll('#fa-page #fp-body *')].filter((e) => e.getBoundingClientRect().width > 30 && parseFloat(getComputedStyle(e).borderTopLeftRadius) > 4).map((e) => String(e.className)).slice(0, 4) })")
        step(TS['head'] == 'Needs You' and not any(TS['job'] in m for m in TS['meta']) and not TS['round'], f'{who}: Tasks calls his list what Today calls it, does not repeat the job\'s name under each task, and has squared corners ({TS})')
        await rules(pg, who, 'Tasks')
        await shot(pg, '6_tasks_foreman')

        # ---- 2. the crew
        who = 'crew'
        await sign_in(pg, 'u_alberto')
        s = await open_project(pg, who)
        step('sched' not in s['tabs'] and s['tabs'] == ['today', 'docs', 'photos', 'people', 'tasks'], f'{who}: no Schedule tab for the crew ({s["tabs"]})')
        T = await pg.evaluate(TODAY_TRUTH, PID)
        got = await pg.evaluate(TODAY_DRAWN)
        H = got['here']
        step(len(H) == T['inNow'] and all(h['st'] == 'in' for h in H) and not any(h['call'] for h in H) and not any(w in h['txt'] for h in H for w in ('Since', 'Left', ' AM', ' PM', 'Not in', 'No-show')) and got['hereHead'] == str(len(H)),
             f'{who}: Here Today is who is on site, by name: no clock times, nobody marked absent, no Call ({[h["txt"] for h in H]}, head {got["hereHead"]!r})')
        step(got['work'] + got['more'] == T['work'] and not got['moreGo'] and got['up'] == 0 and got['bar'], f'{who}: Work Today is listed, with no way into the schedule and no Coming Up; the bottom menu is there (rows {got["work"]}, more {got["more"]}, up {got["up"]})')
        await rules(pg, who, 'Today')
        await shot(pg, '6e_today_crew')
        for k in ('docs', 'photos', 'people', 'tasks'):
            await tab(pg, k)
            await rules(pg, who, k)
        await tab(pg, 'people')
        CP = await pg.evaluate("() => ({ rows: document.querySelectorAll('#fa-page [data-fp-people] [data-fp-person]').length, calls: document.querySelectorAll('#fa-page #fp-body a[data-fp-call]').length, subs: document.querySelectorAll('#fa-page [data-fp-subs]').length, marks: document.querySelectorAll('#fa-page select[data-fp-lead]').length, chats: document.querySelectorAll('#fa-page [data-fp-people] [data-fp-chatwith]').length })")
        step(CP['rows'] >= 2 and CP['chats'] == CP['rows'] - 1 and not CP['calls'] and not CP['subs'] and not CP['marks'], f'{who}: the crew see the team and can message each of them; no Call, no subs, no marks ({CP})')
        await tab(pg, 'tasks')
        TK = await pg.evaluate("() => ({ mine: [...document.querySelectorAll('#fa-page [data-fp-tasks-mine] [data-tkopen]')].map((r) => r.innerText.split('\\n')[0]), n: +((document.querySelector('#fa-page [data-fp-tasks-mine-n]') || {}).innerText || -1) })")
        step(TK['n'] >= 1 and len(TK['mine']) == TK['n'] and any('Fire blocking' in x for x in TK['mine']), f'{who}: the task the foreman gave him is on his Tasks for this job ({TK})')
        await shot(pg, '6_tasks_crew')
        await tap(pg, '#fa-page [data-fp-newtask]')
        s = await screen(pg)
        NT = await pg.evaluate("() => ({ radios: document.querySelectorAll('#fa-page [data-fp-nt-sched]').length })")
        step(s['own'] == 'newtask' and NT['radios'] == 0, f'{who}: New Task does not show the crew the schedule list ({NT})')
        await rules(pg, who, 'New Task')
        await shot(pg, '6i_newtask_crew')
        await fill(pg, '#fp-nt-title', 'Sweep the third floor landing')
        await tap(pg, '#fa-page [data-fp-create]')
        rec = await pg.evaluate("() => { const a = DB.projects.find((p) => p.id === 'p121').actions.find((x) => /^Sweep the third floor landing/.test(x.title)); return a ? { sched: (tkLinks(a).find((l) => l.kind === 'sched') || {}).id || '', assignee: a.assignee } : null; }")
        step(rec and rec['sched'] == 'frame' and rec['assignee'] == 'Alberto', f'{who}: his task takes the suggested phase without him choosing ({rec})')
        t = await toast_text(pg)
        step('Open' in t, f'{who}: the toast has Open ({t[:80]!r})')
        # the project page has no bar (as in a chat): Back to the Tasks tab, Back to Projects, then To Do on the bar
        while (await screen(pg))['own'] in ('project', 'newtask', 'folder', 'phase'):
            if not await tap(pg, '#fa-top [data-fa-back]'):
                break
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        td = await pg.evaluate("() => (document.getElementById('fa-todo') || {}).innerText || ''")
        step('Fire blocking' in td and 'Sweep the third floor landing' in td, f'{who}: both tasks are on his To Do ({td[:120]!r})')
        # in Spanish: the tabs and Today's headings read in his language, and nothing scrolls sideways
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_alberto').lang = 'es'; save(); render(); }")
        await pg.wait_for_timeout(300)
        await tap(pg, '#fa-bar [data-fa-tab="projects"]')
        await tap(pg, f'#fa-projects [data-fa-job="{PID}"]')
        await pg.wait_for_timeout(400)
        s = await screen(pg)
        ES = await pg.evaluate("() => ({ tabs: [...document.querySelectorAll('#fa-page [data-fp-tab] .fp-tl')].map((b) => b.innerText.trim()), heads: [...document.querySelectorAll('#fa-page .fpt-sec b')].map((h) => h.innerText.trim()), words: (document.getElementById('fp-body') || {}).innerText || '' })")
        want = ['Hoy', 'Documentos', 'Fotos', 'Personas', 'Tareas']
        step(s['own'] == 'project' and ES['tabs'] == want and any('Hoy' in h for h in ES['heads']) and not any(w in ES['words'] for w in ('Here Today', 'Work Today', 'Needs You', 'On site', 'more phase', 'A plan changed', 'not verified')) and s['sideways'] <= 0,
             f'{who}: in Spanish the project page\'s tabs and Today\'s headings read in Spanish, no sideways scroll ({ES}, {s["sideways"]}px)')
        await shot(pg, '6e_today_crew_es')
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_alberto').lang = 'en'; save(); render(); }")

        # ---- 3. the PM
        who = 'PM'
        await sign_in(pg, 'u_alan')
        s = await open_project(pg, who)
        step('sched' in s['tabs'], f'{who}: the PM sees the Schedule tab ({s["tabs"]})')
        await rules(pg, who, 'Today', money=False)
        await tab(pg, 'sched')
        rows = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-row]')].map((r) => r.dataset.fpRow)")
        step('frame' in rows, f'{who}: the framing phase is on the schedule list ({len(rows)} rows)')
        await tap(pg, '#fa-page [data-fp-row="frame"]')
        rep = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-reported]')].map((r) => r.innerText).join(' | ')")
        step('Running Late' in rep and 'Report Done' in rep, f'{who}: the phase shows both reports to the PM ({rep[:120]!r})')
        ph = await pg.evaluate("() => ({ n: +((document.querySelector('#fa-page [data-fp-phase-n]') || {}).innerText || -1), rows: [...document.querySelectorAll('#fa-page [data-fp-phase-tasks] [data-tkopen]')].map((r) => r.innerText.split('\\n')[0]), want: tkAll({ open: true }).filter((t) => t.projectId === 'p121' && tkLinks(tdyRec(t) || {}).some((l) => l.kind === 'sched' && l.id === 'frame')).length })")
        step(ph['want'] >= 2 and ph['n'] == ph['want'] and len(ph['rows']) == ph['n'], f'{who}: the phase\'s Tasks reads the one task list by its phase; count equals rows ({ph})')
        await tap(pg, '#fa-page [data-fp-addtask]')
        await fill(pg, '#fp-nt-title', 'Check the header nailing before the inspector')
        await pick(pg, '#fp-nt-who', 'u_angel')
        await tap(pg, '#fa-page [data-fp-create]')
        rec = await pg.evaluate("() => { const a = DB.projects.find((p) => p.id === 'p121').actions.find((x) => /^Check the header nailing/.test(x.title)); return a ? { sched: (tkLinks(a).find((l) => l.kind === 'sched') || {}).id || '', assignee: a.assignee, handoff: !!a.handoff } : null; }")
        step(rec and rec['sched'] == 'frame' and rec['assignee'] == 'Angel' and not rec['handoff'], f'{who}: the PM\'s task on the phase is the foreman\'s at once ({rec})')
        await shot(pg, '6h_phase_pm')
        # upward: the foreman to the PM is an offer, not his at once (tkGivesAtOnce)
        await sign_in(pg, 'u_angel')
        await open_project(pg, 'foreman')
        await tab(pg, 'tasks')
        await tap(pg, '#fa-page [data-fp-newtask]')
        await fill(pg, '#fp-nt-title', 'Confirm the inspector for Tuesday')
        await pick(pg, '#fp-nt-who', 'u_alan')
        await tap(pg, '#fa-page [data-fp-create]')
        rec = await pg.evaluate("() => { const a = DB.projects.find((p) => p.id === 'p121').actions.find((x) => /^Confirm the inspector/.test(x.title)); return a ? { assignee: a.assignee, state: (a.handoff || {}).state || '', to: (a.handoff || {}).toUid || '' } : null; }")
        step(rec and rec['state'] == 'offered' and rec['to'] == 'u_alan', f'foreman: a task for the PM is offered, not put on him (tkGivesAtOnce) ({rec})')
        # the task the foreman put on Alberto on the phase, found on Alberto's own Tasks page with the switch off
        await sign_in(pg, 'u_alberto')
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} faLeave(); view = 'tkall'; render(); }")
        await pg.wait_for_timeout(400)
        txt = await pg.evaluate("() => (document.querySelector('.view.on') || {}).innerText || ''")
        fa = await pg.evaluate("() => document.body.classList.contains('fa-on')")
        step(not fa and 'Fire blocking at the top plate' in txt, f'crew: with the switch off, the task made on the phase is on the platform\'s Tasks page')
        step(not errs, f'no page errors during the walk {errs[:3] or ""}'.strip())
        await b.close()
    bad = [m for ok, m in results if not ok]
    print('ALL PASS' if not bad else f'{len(bad)} FAILED', f'({len(results)} steps)')
    return 1 if bad else 0

if __name__ == '__main__':
    if '--capture-off' in sys.argv:
        asyncio.run(capture_off())
        sys.exit(0)
    sys.exit(asyncio.run(main()))
