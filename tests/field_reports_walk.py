"""The field app's reports as PDF (lane FA-Reports, docs/FIELD_APP.md "PDF reports asked for", "Reports do not write or
send themselves", "What the client report holds"; mock-ups Report, ReportForeman, ReportPDF, ReportSend, ToDoReport),
walked as the person at 390x844.

The foreman (Angel) makes a daily and a weekly report and sends the weekly to the PM; he is never offered Client or
Labor Cost and sees no dollar on any screen or in either PDF. The PM (Alan) makes a client report: the choices offered
hold no hours and no cost, the report on the screen and the PDF's own text hold neither, and nothing reaches the client
before the Send tap. Each report is found again on the job. The PM's reminder at the week's end opens the weekly report
filled in, and makes nothing by itself. Signing in, the switch, the app's day and the foreman's language are set by
script; every other step is a tap or a read of the screen. The records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_reports_walk.py
    FR_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, base64, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in, URL  # noqa: E402

SHOTS = os.environ.get('FR_SHOTS', '')
MONEY = re.compile(r'\$\s?\d|\b\d[\d,]*\.\d\d\b|\blabor cost\b|\bbudget\b', re.I)
HOURS = re.compile(r'\b\d+(?:\.\d+)?\s?(?:h|hr|hrs|hours?)\b|\bhours\b', re.I)
GLYPH = re.compile('[\u2190-\u21ff\u2700-\u27bf\u2600-\u26ff\u25a0-\u25ff\u203a\u2039\u00d7\u2713\u2714\u2715\u2716\U0001F300-\U0001FAFF]')
PID = 'p121'

results = []
def step(ok, msg):
    results.append((bool(ok), msg))
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)

async def tap(pg, sel, nth=0):
    L = pg.locator(sel).nth(nth)
    try:
        await L.scroll_into_view_if_needed(timeout=2000)
        await L.tap(timeout=3000)
    except Exception as e:
        print('  (could not tap ' + sel + ': ' + str(e).replace('\n', ' ')[:260] + ')', flush=True)
        return False
    await pg.wait_for_timeout(250)
    return True

async def toast_gone(pg):
    """the toast of the step before is read and goes, as it does for the person, before the next tap under it"""
    try:
        await pg.wait_for_function("() => !document.getElementById('toast').classList.contains('on')", timeout=9000)
    except Exception:
        pass

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

SCREEN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const own = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  const se = document.scrollingElement, pg = document.getElementById('fa-page');
  const roots = [...document.querySelectorAll('#fa-top, #fa-page, #fa-bar')].filter(vis);
  const txt = roots.map((e) => e.innerText + ' ' + [...e.querySelectorAll('[aria-label]')].map((x) => x.getAttribute('aria-label')).join(' ')).join(' ');
  const prim = [...document.querySelectorAll('.btn.primary, [data-fa-primary], [data-fp-primary]')].filter((b) => vis(b));
  const small = roots.flatMap((r) => [...r.querySelectorAll('button, [role=button], a, select')]).filter(vis).map((b) => { const q = b.getBoundingClientRect(); return { t: (b.innerText || b.getAttribute('aria-label') || b.tagName).trim().split('\\n')[0].slice(0, 24), w: Math.round(q.width), h: Math.round(q.height) }; }).filter((b) => b.h < 44 || b.w < 44);
  return { own: own ? own.dataset.faScreen : '', top: (document.getElementById('fa-top') || {}).innerText || '', back: vis(document.querySelector('#fa-top [data-fa-back]')),
    host: document.body.classList.contains('fa-host'), view: (document.querySelector('.view.on') || {}).id || '', page: pg && vis(pg) ? pg.innerText : '', txt,
    prim: prim.map((b) => (b.innerText || b.getAttribute('aria-label') || '').trim()), small,
    sideways: Math.max(se.scrollWidth - se.clientWidth, pg && vis(pg) ? pg.scrollWidth - pg.clientWidth : 0) };
}"""
MAKE = """() => { const q = (s) => [...document.querySelectorAll('#fa-page ' + s)];
  const per = document.querySelector('#fa-page [data-fr-period]');
  return { kinds: q('[data-fr-kind]').map((b) => b.dataset.frKind), kind: (q('[data-fr-kind][aria-checked="true"]')[0] || { dataset: {} }).dataset.frKind || '',
    inc: q('[data-fr-inc]').map((b) => b.dataset.frInc), incOn: q('[data-fr-inc][aria-checked="true"]').map((b) => b.dataset.frInc), incLabels: q('[data-fr-inc]').map((b) => b.innerText.trim()),
    period: per ? per.dataset.frPeriod : '', periodText: per ? per.innerText.trim() : '', job: (document.getElementById('fr-job') || {}).value || '',
    doc: (q('[data-fr-preview], [data-fr-made]')[0] || {}).innerText || '', heads: q('.frd-h').map((h) => h.innerText.trim().toLowerCase()), docKind: (q('.frd')[0] || { dataset: {} }).dataset.frDoc || '' }; }"""
# what is on record: the job's reports, everything that counts as sent
STATE = """(pid) => { const p = DB.projects.find((x) => x.id === pid), R = (p.files || []).filter((f) => f.report);
  const dms = (msgStore() || []).flatMap((t) => (t.msgs || []).filter((m) => (m.files || []).length).map((m) => ({ members: t.members, files: m.files, by: m.fromUid })));
  return { n: R.length, files: (p.files || []).length, reports: R.map((f) => ({ id: f.id, name: f.name, cat: f.cat, type: f.type, kind: f.report.kind, from: f.report.from, to: f.report.to, sections: f.report.sections, pages: f.report.pages, cost: f.report.cost, byUid: f.report.byUid, sent: f.report.sent, share: !!f.shareClient, money: fileIsMoney(f) })),
    outbox: (DB.outbox || []).length, outReports: (DB.outbox || []).filter((o) => 'report' === o.kind).map((o) => ({ to: o.to, status: o.status, via: o.via, fileId: (o.about || {}).fileId })),
    clientLines: (p.chat || []).filter((m) => 'client' === m.aud && (m.files || []).length).map((m) => m.files).flat(), dms, chat: (p.chat || []).length }; }"""
PDFTEXT = """async (id) => { const u = await getBlob(id); return u || ''; }"""
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText + ' | ' + [...t.querySelectorAll('button, a')].map((b) => b.innerText).join(',') : ''; }"

def pdf_text(data_url):
    """the words the PDF itself draws: its text operators, never its photo bytes"""
    if not data_url.startswith('data:application/pdf;base64,'):
        return None
    raw = base64.b64decode(data_url.split(',', 1)[1]).decode('latin-1')
    if not raw.startswith('%PDF'):
        return None
    out = []
    for m in re.finditer(r'\(((?:\\.|[^\\()])*)\) Tj', raw):
        out.append(re.sub(r'\\([\\()])', r'\1', re.sub(r'\\(\d{3})', lambda k: chr(int(k.group(1), 8)), m.group(1))))
    return ' '.join(out)

async def screen(pg):
    return await pg.evaluate(SCREEN)

async def rules(pg, who, where, want, money=True):
    s = await screen(pg)
    m = MONEY.findall(s['txt']) if money else []
    g = GLYPH.findall(s['txt'])
    step(s['own'] == want and s['sideways'] <= 0 and len(s['prim']) == 1 and not g and not m and not s['small'],
         f'{who}: {where} does not scroll sideways ({s["sideways"]}px), has one filled primary ({s["prim"]}), no glyph icons {g or ""}, no money {m or ""}, every tap target 44 px {s["small"][:3] or ""} (screen {s["own"]!r})')
    return s

async def wait_screen(pg, name, ms=15000):
    try:
        await pg.wait_for_function("(n) => { const s = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find((e) => e.getClientRects().length); return !!s && s.dataset.faScreen === n; }", arg=name, timeout=ms)
    except Exception:
        pass
    await pg.wait_for_timeout(200)

async def go_home(pg):
    """Back, as the person, until the frame's top screen (the menu button) is up"""
    for _ in range(10):
        if await pg.evaluate("() => { const m = document.querySelector('#fa-top [data-fa-menu]'); return !!m && m.getClientRects().length > 0; }"):
            break
        await tap(pg, '#fa-top [data-fa-back]')

async def open_menu_reports(pg):
    await go_home(pg)
    await tap(pg, '#fa-bar [data-fa-tab="chats"]')
    await tap(pg, '#fa-top [data-fa-menu]')
    items = await pg.evaluate("() => [...document.querySelectorAll('#fa-menu [data-fa-item]')].map((b) => b.dataset.faItem)")
    if 'reports' in items:
        await tap(pg, '#fa-menu [data-fa-item="reports"]')
    else:
        await pg.evaluate("() => { const x = document.querySelector('#fa-menu [data-fa-close]'); x && x.click(); }")
    return items

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.set_viewport_size({'width': 390, 'height': 844})
        # ---- 0. the switch off: no frame, nothing of this lane on the screen, no month duty
        off = await pg.evaluate("""() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} signIn('u_alan'); render(); jpOpenJob('p121');
          return { fa: !!document.querySelector('#fa-top, #fa-page, #fa-bar, [data-fr-root], #fr-css'), view: (document.querySelector('.view.on') || {}).id, head: ((document.querySelector('.view.on h1, .view.on h2') || {}).innerText || '').trim(),
            duties: tdyRecurDue().filter((d) => 'monthreport' === d.duty).length, reports: DB.projects.flatMap((p) => (p.files || []).filter((f) => f.report)).length }; }""")
        step(not off['fa'] and off['view'] == 'v-dash' and off['head'] == 'Overview' and off['duties'] == 0 and off['reports'] == 0,
             f'switch off: the PM\'s job page is the platform\'s, with no frame, no report screen and no report duty ({off})')
        await pg.goto(URL + '?field=1')
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
        await pg.wait_for_timeout(200)
        names = await pg.evaluate("""(pid) => { const p = DB.projects.find((x) => x.id === pid), u = (id) => (DB.users.find((x) => x.id === id) || {}).name || '', c = DB.clients.find((x) => x.id === p.clientId) || {};
          return { job: msgJobName(p), full: p.project.name, pm: u('u_alan'), foreman: u('u_angel'), client: c.name || '', lead: nsJobLead(p), today: today() }; }""", PID)
        JOB = names['job']
        s0 = await pg.evaluate(STATE, PID)

        # ---- 1. the foreman: the entry, Create Report, never Client, never cost
        who = 'foreman'
        await sign_in(pg, 'u_angel')
        items = await open_menu_reports(pg)
        s = await screen(pg)
        step('reports' in items and s['own'] == 'reports' and s['back'] and 'No reports made yet' in s['page'], f'{who}: the menu has Reports, and it opens the list with Back, empty at first ({s["own"]}, {s["page"][:50]!r})')
        await rules(pg, who, 'Reports', 'reports')
        await tap(pg, '#fa-page [data-fr-new]')
        s = await screen(pg)
        M = await pg.evaluate(MAKE)
        step(s['own'] == 'frmake' and 'Create Report' in s['top'] and M['kinds'] == ['daily', 'weekly', 'monthly'] and M['kind'] == 'daily',
             f'{who}: Create Report offers Daily, Weekly and Monthly, and no Client ({M["kinds"]}, on {M["kind"]!r})')
        step('cost' not in M['inc'] and 'hours' in M['inc'] and not any(re.search('cost', x, re.I) for x in M['incLabels']), f'{who}: what to include has Hours and no Labor Cost ({M["incLabels"]})')
        await rules(pg, who, 'Create Report (daily)', 'frmake')
        step(names['full'] in M['doc'] and M['docKind'] == 'daily' and 'hours' in M['heads'] and 'work done' in M['heads'] and not MONEY.search(M['doc']),
             f'{who}: the daily report is drawn on the screen from the job\'s records, with hours and no money (sections {M["heads"]})')
        truth = await pg.evaluate("""(pid) => { const p = DB.projects.find((x) => x.id === pid), td = today(), emps = [...new Set(DB.time.filter((t) => t.projectId === pid && t.date === td && !/^(void|rejected)$/.test(t.status || '') && hoursOf(t) > 0).map((t) => (DB.employees.find((e) => e.id === t.empId) || {}).name))].filter(Boolean);
          return { emps, photos: (DB.photos || []).filter((x) => x.projectId === pid && String(x.at || x.date || '').slice(0, 10) === td && 'receipt' !== x.source).length }; }""", PID)
        step(all(n in M['doc'] for n in truth['emps']), f'{who}: everyone with hours on the job today is on the report by name ({truth["emps"]})')
        s1 = await pg.evaluate(STATE, PID)
        step(s1['n'] == s0['n'] and s1['files'] == s0['files'], f'{who}: looking at the report makes nothing ({s1["n"]} reports on the job)')
        await shot(pg, 'foreman_make_daily')
        await tap(pg, '#fa-page [data-fr-create]')
        await wait_screen(pg, 'frpdf')
        t = await pg.evaluate(TOAST)
        s2 = await pg.evaluate(STATE, PID)
        daily = next((r for r in s2['reports'] if r['kind'] == 'daily'), None)
        step(daily and s2['n'] == s0['n'] + 1 and daily['cat'] == 'report' and daily['type'] == 'application/pdf' and daily['byUid'] == 'u_angel' and daily['pages'] >= 1 and daily['from'] == names['today'] and not daily['cost'] and not daily['money'],
             f'{who}: Create PDF files a Daily Report on the job, his, with no cost ({daily})')
        step('Daily Report saved on' in t and JOB in t and 'Open' in t, f'{who}: the toast says what was saved and where, with Open ({t!r})')
        txt = pdf_text(await pg.evaluate(PDFTEXT, daily['id'])) if daily else None
        step(txt is not None and names['full'] in txt and 'Daily Report' in txt and 'Page 1 of' in txt and not MONEY.search(txt),
             f'{who}: the file is a real PDF whose own text has the job and the kind, and no money ({(txt or "")[:70]!r})')
        step(all(n.split()[0] in (txt or '') for n in truth['emps']), f'{who}: the PDF carries the hours by person ({truth["emps"]})')
        step(daily and daily['sent'] == [] and s2['outbox'] == s0['outbox'] and s2['dms'] == s0['dms'] and s2['chat'] == s0['chat'] and not daily['share'],
             f'{who}: making the PDF sent nothing: no chat line, nothing in the outbox, not shared (sent {daily and daily["sent"]})')
        s = await rules(pg, who, 'the report made', 'frpdf')
        step('Not Sent' in s['page'] and s['prim'] == ['Choose Recipients'] and 'Daily Report' in s['top'], f'{who}: the report made reads Not Sent and its one primary is Choose Recipients ({s["prim"]})')
        await shot(pg, 'foreman_pdf_daily')
        # Edit, then the weekly
        await tap(pg, '#fa-page [data-fr-edit]')
        await wait_screen(pg, 'frmake')
        await tap(pg, '#fa-page [data-fr-kind="weekly"]')
        M = await pg.evaluate(MAKE)
        wk = await pg.evaluate("() => { const m = fpMonday(today()); return m + '|' + fpDay(m, 6); }")
        step(M['kind'] == 'weekly' and M['period'] == wk and 'Week of' in M['periodText'] and M['docKind'] == 'weekly' and not MONEY.search(M['doc']),
             f'{who}: Weekly sets the period to this week and redraws the report ({M["period"]}, {M["periodText"]!r})')
        await rules(pg, who, 'Create Report (weekly)', 'frmake')
        await tap(pg, '#fa-page [data-fr-create]')
        await wait_screen(pg, 'frpdf')
        s3 = await pg.evaluate(STATE, PID)
        weekly = next((r for r in s3['reports'] if r['kind'] == 'weekly'), None)
        txt = pdf_text(await pg.evaluate(PDFTEXT, weekly['id'])) if weekly else None
        step(weekly and s3['n'] == s0['n'] + 2 and weekly['from'] + '|' + weekly['to'] == wk and txt is not None and 'Weekly Report' in txt and not MONEY.search(txt),
             f'{who}: Create PDF files a Weekly Report for the week, and its PDF has no money ({weekly and weekly["name"]!r})')
        # who gets it
        await tap(pg, '#fa-page [data-fr-recip]')
        await wait_screen(pg, 'frsend')
        R = await pg.evaluate("() => ({ client: !!document.querySelector('#fa-page [data-fr-client]'), people: [...document.querySelectorAll('#fa-page [data-fr-to]')].map((b) => b.dataset.frTo), send: (document.querySelector('#fa-page [data-fr-send]') || {}).innerText || '', off: !!(document.querySelector('#fa-page [data-fr-send]') || {}).disabled })")
        step(not R['client'] and 'u_alan' in R['people'] and 'client' not in R['people'] and R['off'], f'{who}: Send Report offers the people on the job, never the client, and Send waits for a choice ({R})')
        await rules(pg, who, 'Send Report', 'frsend')
        await tap(pg, '#fa-page [data-fr-to="u_alan"]')
        send = await pg.evaluate("() => ((document.querySelector('#fa-page [data-fr-send]') || {}).innerText || '').replace(/\\s+/g, ' ')")
        mid = await pg.evaluate(STATE, PID)
        first = names['pm'].split()[0]
        step(send.strip() == f'Send to {first}' and next(r for r in mid['reports'] if r['kind'] == 'weekly')['sent'] == [] and mid['dms'] == s0['dms'],
             f'{who}: the button names who it goes to, and choosing him sent nothing ({send!r})')
        await shot(pg, 'foreman_send')
        await tap(pg, '#fa-page [data-fr-send]')
        await wait_screen(pg, 'frpdf')
        t = await pg.evaluate(TOAST)
        s4 = await pg.evaluate(STATE, PID)
        weekly = next((r for r in s4['reports'] if r['kind'] == 'weekly'), None)
        got = [d for d in s4['dms'] if weekly and weekly['id'] in d['files'] and 'u_alan' in (d['members'] or []) and d['by'] == 'u_angel']
        step(weekly and len(weekly['sent']) == 1 and weekly['sent'][0]['to'] == [names['pm']] and len(got) == 1 and s4['outReports'] == [] and not weekly['share'],
             f'{who}: the Send tap put the PDF in his chat with the PM, once, and wrote who got it on the report ({weekly and weekly["sent"]})')
        step('Weekly Report sent to' in t and names['pm'] in t and 'Open' in t, f'{who}: the toast says it was sent and to whom, with Open ({t!r})')
        s = await screen(pg)
        step(s['own'] == 'frpdf' and 'Sent to' in s['page'] and names['pm'] in s['page'], f'{who}: the report now reads Sent to the PM')
        # findable on the job
        await go_home(pg)
        await tap(pg, '#fa-bar [data-fa-tab="projects"]')
        await tap(pg, f'#fa-projects [data-fa-job="{PID}"]')
        await tap(pg, '#fa-page [data-fp-tab="docs"]')
        n = await pg.evaluate("() => +((document.querySelector('#fa-page [data-fr-docs-n]') || {}).dataset || {}).frDocsN")
        folders = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-folder]')].map((r) => +((r.querySelector('[data-fp-n]') || {}).dataset || {}).fpN || 0)")
        step(n == 2 and len(folders) in (9, 10), f'{who}: the job\'s Documents has a Reports row counting his two reports ({n}), under the folders ({len(folders)})')
        await toast_gone(pg)
        await tap(pg, '#fa-page [data-fr-list]')
        L = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fr-open]')].map((r) => ({ t: r.innerText.replace(/\\n+/g, ' | '), st: (r.querySelector('[data-fr-state]') || { dataset: {} }).dataset.frState }))")
        step(len(L) == 2 and sorted(x['st'] for x in L) == ['not', 'sent'] and all(JOB in x['t'] for x in L), f'{who}: Reports lists both, the weekly as Sent and the daily as Not Sent ({[x["t"][:60] for x in L]})')
        await rules(pg, who, 'the job\'s Reports', 'reports')
        await tap(pg, '#fa-page [data-fr-open]')
        await wait_screen(pg, 'frpdf')
        await tap(pg, '#fa-page [data-fr-pdf]')
        await pg.wait_for_timeout(900)
        v = await pg.evaluate("() => ({ on: !!document.querySelector('#viewer.on'), name: (document.getElementById('v-name') || {}).innerText || '', pdf: !!document.querySelector('#v-main iframe'), cur: (S || {}).id, inS: !!(S && (S.files || []).some((f) => f.report)), scr: faScr, btn: !!document.querySelector('#fa-page [data-fr-pdf]') })")
        step(v['on'] and v['name'].endswith('.pdf') and v['pdf'], f'{who}: a row opens the report, and Open PDF shows the file ({v})')
        await pg.evaluate("() => { const v = document.getElementById('viewer'); v && v.classList.remove('on'); }")
        bad = await pg.evaluate("() => { frStart({ kind: 'client' }); return frS ? frS.kind : ''; }")
        step(bad != 'client', f'{who}: asked for a client report some other way, he still gets none ({bad!r})')

        # ---- 2. the same screens for a foreman whose language is Spanish
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_angel').lang = 'es'; save(); render(); }")
        await pg.wait_for_timeout(500)
        items = await open_menu_reports(pg)
        await tap(pg, '#fa-page [data-fr-new]')
        await pg.wait_for_timeout(500)
        s = await screen(pg)
        want = ['Crear Reporte', 'Tipo', 'Diario', 'Semanal', 'Mensual', 'Incluir', 'Trabajo Hecho', 'Sigue Abierto', 'Horas', 'Crear PDF', 'Preparado por']
        left = [w for w in ('Create Report', 'Kind', 'Daily', 'Weekly', 'Monthly', 'Include', 'Work Done', 'Still Open', 'Create PDF', 'Prepared by', 'Plan Changes', 'Deliveries', 'Period') if re.search(r'\b' + w + r'\b', s['txt'])]
        miss = [w for w in want if w not in s['txt']]
        step(s['own'] == 'frmake' and not miss and not left and s['sideways'] <= 0, f'foreman in Spanish: Create Report reads in Spanish (missing {miss}, still English {left}), no sideways scroll')
        await shot(pg, 'foreman_make_es')
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_angel').lang = 'en'; save(); render(); }")
        await pg.wait_for_timeout(300)

        # ---- 3. the PM: the client report, what it may hold, and the Send tap
        who = 'PM'
        await sign_in(pg, 'u_alan')
        await tap(pg, '#fa-bar [data-fa-tab="projects"]')
        await tap(pg, f'#fa-projects [data-fa-job="{PID}"]')
        await tap(pg, '#fa-page [data-fp-tab="docs"]')
        await tap(pg, '#fa-page [data-fr-list]')
        L = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fr-open]')].length")
        step(L == 2, f'{who}: the job\'s Reports shows him the foreman\'s two reports ({L})')
        await tap(pg, '#fa-page [data-fr-new]')
        M = await pg.evaluate(MAKE)
        step(M['kinds'] == ['daily', 'weekly', 'monthly', 'client'] and M['inc'].count('cost') == 1 and 'cost' in M['incOn'],
             f'{who}: Create Report offers all four kinds, and Labor Cost is on by default on his own reports ({M["kinds"]}, on {M["incOn"]})')
        await tap(pg, '#fa-page [data-fr-kind="client"]')
        M = await pg.evaluate(MAKE)
        step(M['kind'] == 'client' and M['inc'] == ['work', 'photos', 'next', 'decisions'] and not any(re.search('hour|cost', x, re.I) for x in M['incLabels']),
             f'{who}: a client report offers Work Done, Photos, Coming Next and Needs Your Decision; hours and cost are not choices ({M["incLabels"]})')
        step(M['docKind'] == 'client' and names['client'] in M['doc'] and 'Prepared for' in M['doc'] and not MONEY.search(M['doc']) and not HOURS.search(M['doc']) and 'hours' not in M['heads'] and 'labor cost' not in M['heads'],
             f'{who}: the client report on the screen is for {names["client"]}, with no hours and no money (sections {M["heads"]})')
        await tap(pg, '#fa-page [data-fr-inc="next"]')
        M2 = await pg.evaluate(MAKE)
        step('coming next' in M['heads'] and 'coming next' not in M2['heads'] and 'next' not in M2['incOn'], f'{who}: he decides what the client sees: Coming Next off takes it out of the report ({M2["heads"]})')
        await rules(pg, who, 'Create Report (client)', 'frmake')
        await shot(pg, 'pm_make_client')
        before = await pg.evaluate(STATE, PID)
        await tap(pg, '#fa-page [data-fr-create]')
        await wait_screen(pg, 'frpdf')
        s5 = await pg.evaluate(STATE, PID)
        cl = next((r for r in s5['reports'] if r['kind'] == 'client'), None)
        txt = pdf_text(await pg.evaluate(PDFTEXT, cl['id'])) if cl else None
        step(cl and cl['cat'] == 'report' and not cl['cost'] and cl['sections'] == ['work', 'photos', 'decisions'] and cl['byUid'] == 'u_alan',
             f'{who}: Create PDF files the Client Report with the sections he left on ({cl and cl["sections"]})')
        step(txt is not None and names['full'] in txt and names['client'] in txt and not MONEY.search(txt) and not HOURS.search(txt),
             f'{who}: the client PDF\'s own text has no hours and no money ({(txt or "")[:80]!r})')
        step(cl and cl['sent'] == [] and not cl['share'] and s5['clientLines'] == before['clientLines'] and s5['outbox'] == before['outbox'] and s5['chat'] == before['chat'],
             f'{who}: nothing has reached the client: not shared, no line in their conversation, nothing in the outbox')
        await shot(pg, 'pm_pdf_client')
        await tap(pg, '#fa-page [data-fr-recip]')
        await wait_screen(pg, 'frsend')
        R = await pg.evaluate("() => ({ client: (document.querySelector('#fa-page [data-fr-client]') || {}).innerText || '', people: [...document.querySelectorAll('#fa-page [data-fr-people] [data-fr-to]')].map((b) => b.dataset.frTo) })")
        step(names['client'] in R['client'] and 'u_angel' in R['people'], f'{who}: Send Report offers the client by name, and the people on the job ({R["client"]!r})')
        await tap(pg, '#fa-page [data-fr-to="client"]')
        send = await pg.evaluate("() => ((document.querySelector('#fa-page [data-fr-send]') || {}).innerText || '').replace(/\\s+/g, ' ')")
        mid = await pg.evaluate(STATE, PID)
        step(send.strip() == 'Send to ' + names['client'].split()[0] and mid['clientLines'] == before['clientLines'] and not next(r for r in mid['reports'] if r['kind'] == 'client')['share'],
             f'{who}: the button names the client, and choosing them sent nothing ({send!r})')
        await rules(pg, who, 'Send Report (client)', 'frsend')
        await tap(pg, '#fa-page [data-fr-send]')
        await wait_screen(pg, 'frpdf')
        t = await pg.evaluate(TOAST)
        s6 = await pg.evaluate(STATE, PID)
        cl = next((r for r in s6['reports'] if r['kind'] == 'client'), None)
        step(cl and cl['share'] and cl['id'] in s6['clientLines'] and len(cl['sent']) == 1 and cl['sent'][0]['to'] == [names['client']] and [o for o in s6['outReports'] if o['fileId'] == cl['id'] and o['status'] == 'sent'],
             f'{who}: the Send tap put the PDF in the client\'s conversation, shared the file with them, logged it in the outbox and on the report ({cl and cl["sent"]})')
        step('Client Report sent to' in t and names['client'] in t, f'{who}: the toast says it went to the client ({t!r})')
        # his own weekly carries labor cost, and the field never sees that one
        await tap(pg, '#fa-top [data-fa-back]')
        await wait_screen(pg, 'frmake')
        await tap(pg, '#fa-page [data-fr-kind="weekly"]')
        M = await pg.evaluate(MAKE)
        cost = await pg.evaluate("(pid) => { const p = DB.projects.find((x) => x.id === pid), P = frPeriod('weekly', today()), C = frCost(p, P.from, P.to); return { rows: C.rows.length, total: C.total, shown: money(C.total) }; }", PID)
        step('labor cost' in M['heads'] and (cost['rows'] == 0 or cost['shown'] in M['doc']), f'{who}: his weekly report shows labor cost by default, the approved figure ({cost})')
        await tap(pg, '#fa-page [data-fr-create]')
        await wait_screen(pg, 'frpdf')
        s7 = await pg.evaluate(STATE, PID)
        mine = next((r for r in s7['reports'] if r['kind'] == 'weekly' and r['byUid'] == 'u_alan'), None)
        step(mine and (mine['cost'] == (cost['rows'] > 0)) and (not mine['cost'] or (mine['cat'] == 'report-cost' and mine['money'])), f'{who}: a report with labor cost is filed as a money document ({mine and mine["cat"]})')
        await tap(pg, '#fa-page [data-fr-recip]')
        await wait_screen(pg, 'frsend')
        ppl = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fr-to]')].map((b) => b.dataset.frTo)")
        step(not mine or not mine['cost'] or ('u_angel' not in ppl and 'client' not in ppl), f'{who}: a report with labor cost cannot be sent to the field or the client ({ppl})')
        await sign_in(pg, 'u_angel')
        await open_menu_reports(pg)
        seen = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fr-open]')].map((r) => r.dataset.frOpen)")
        s = await screen(pg)
        step(not mine or not mine['cost'] or (mine['id'] not in seen and not MONEY.search(s['txt'])), f'foreman: the PM\'s report with labor cost is not on his list ({len(seen)} rows), and no money is on his screen')

        # ---- 4. the PM's reminder at the week's end opens the weekly report filled in, and makes nothing
        who = 'PM'
        fri = await pg.evaluate("() => { const f = tdyFriday(today()); appSetDay(f); return { fri: f, wk: fpMonday(f) + '|' + fpDay(fpMonday(f), 6) }; }")
        await sign_in(pg, 'u_alan')
        await go_home(pg)
        duty = await pg.evaluate("(pid) => { const a = (DB.projects.find((x) => x.id === pid).actions || []).find((x) => x.recur && 'friday' === x.recur.duty && x.due === today()); return a ? { id: a.id, title: a.title, who: a.assignee, status: a.status } : null; }", PID)
        step(duty and duty['who'] == names['lead'] and duty['status'] != 'done', f'{who}: at the week\'s end one item is on the job\'s lead to make and send the report ({duty})')
        before = await pg.evaluate(STATE, PID)
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        await pg.wait_for_timeout(500)
        row = pg.locator(f'.view.on [data-tkkey*="{duty["id"]}"]').first if duty else None
        ok = False
        try:
            await row.scroll_into_view_if_needed(timeout=3000)
            await row.get_by_text(re.compile('client update', re.I)).first.tap(timeout=3000)
            ok = True
        except Exception as e:
            print('  (could not tap the reminder: ' + str(e)[:120] + ')', flush=True)
        await wait_screen(pg, 'frmake', 6000)
        s = await screen(pg)
        M = await pg.evaluate(MAKE)
        step(ok and s['own'] == 'frmake' and M['kind'] == 'weekly' and M['period'] == fri['wk'] and M['job'] in (PID, '') and names['full'] in M['doc'] and M['docKind'] == 'weekly',
             f'{who}: tapping the reminder on To Do opens Create Report on Weekly for that week, filled in ({s["own"]}, {M["kind"]!r}, {M["period"]})')
        after = await pg.evaluate(STATE, PID)
        step(after['n'] == before['n'] and after['outbox'] == before['outbox'] and after['clientLines'] == before['clientLines'] and after['dms'] == before['dms'],
             f'{who}: the reminder made and sent nothing by itself ({after["n"]} reports, as before)')
        await rules(pg, who, 'Create Report from the reminder', 'frmake', money=False)
        # the month's end: one item, only with the switch on
        mo = await pg.evaluate("""(pid) => { const end = frMonthEnd(today()); appSetDay(end); const a = (DB.projects.find((x) => x.id === pid).actions || []).filter((x) => x.recur && 'monthreport' === x.recur.duty);
          const on = tdyRecurDue().filter((d) => 'monthreport' === d.duty && d.projectId === pid).length; faMem = false; const off = tdyRecurDue().filter((d) => 'monthreport' === d.duty).length; faMem = true;
          return { end, n: a.length, who: (a[0] || {}).assignee || '', title: (a[0] || {}).title || '', id: (a[0] || {}).id || '', on, off, month: end.slice(0, 7) }; }""", PID)
        step(mo['n'] == 1 and mo['who'] == names['lead'] and mo['on'] == 1 and mo['off'] == 0, f'{who}: at the month\'s end one item is on the job\'s lead for the monthly report, and none with the switch off ({mo})')
        await sign_in(pg, 'u_alan')
        await go_home(pg)
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        await pg.wait_for_timeout(500)
        ok = False
        try:
            row = pg.locator(f'.view.on [data-tkkey*="{mo["id"]}"]').first
            await row.scroll_into_view_if_needed(timeout=3000)
            await row.get_by_text(re.compile('Monthly report', re.I)).first.tap(timeout=3000)
            ok = True
        except Exception as e:
            print('  (could not tap the monthly reminder: ' + str(e)[:120] + ')', flush=True)
        await wait_screen(pg, 'frmake', 6000)
        M = await pg.evaluate(MAKE)
        step(ok and M['kind'] == 'monthly' and M['period'].startswith(mo['month'] + '-01|') and M['docKind'] == 'monthly', f'{who}: the monthly reminder opens Create Report on Monthly for that month ({M["kind"]!r}, {M["period"]})')

        # ---- 5. the switch off again: the platform as it was, and the reports are on the job's Documents there
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} faLeave(); jpOpenJob('p121'); }")
        await pg.wait_for_timeout(400)
        end = await pg.evaluate("""() => { const fa = !!document.querySelector('#fa-top, #fa-page, #fa-bar, [data-fr-root]') || document.body.classList.contains('fa-on') || document.body.classList.contains('fr-on');
          const head = ((document.querySelector('.view.on h1, .view.on h2') || {}).innerText || '').trim(), v = (document.querySelector('.view.on') || {}).id; view = 'files'; render();
          return { fa, head, v, files: (document.querySelector('.view.on') || {}).innerText || '' }; }""")
        step(not end['fa'] and end['v'] == 'v-dash' and end['head'] == 'Overview' and 'Weekly Report' in end['files'] and 'Client Report' in end['files'],
             f'switch off: the frame is gone, the job page is the platform\'s, and the reports are in the job\'s Documents (frame {end["fa"]}, {end["v"]}, {end["head"]!r})')
        step(not errs, f'no page errors during the walk {errs[:3] or ""}'.strip())
        await b.close()
    bad = [m for ok, m in results if not ok]
    print('ALL PASS' if not bad else f'{len(bad)} FAILED', f'({len(results)} steps)')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
