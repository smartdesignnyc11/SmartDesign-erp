"""The field app between people, through the real server (Alan, 12-23: "get that ready for full action with the entire
team... PM, foreman, crew, Jeanette's role, and mine").

Every field walk in tests/ is one person on one simulated phone with invented data. This one is several people on
several phones, each signed in through the real sign-in screen as an invented test account in the test workspace
'qa-field' (platform/test/qa_accounts.py --add f-owner,f-pm,f-foreman,f-crew,f-controller). A step passes only when
what one person did shows on another person's phone without that phone being reloaded.

The hosted build (platform/public, made by platform/build.py) is served from this machine by default, so the page's
own calls to /api (notifications, the assistant) are not exercised here; SDP_SITE names a deployed copy instead.

Slice 1, the job reaches the field and a message crosses:
  1. the PM takes the foreman and the crew member off the job: their phones lose it;
  2. the PM puts them on: the job and its team chat arrive on both phones;
  3. the crew member writes in the team chat: the foreman, the PM and the owner see the line;
  4. the foreman opens the chat: the crew member's Who Read It names him;
  5. with everyone idle, no phone saves the job again (the save storm, 12-23);
  6. the clock: the crew member clocks in and out on his phone, the foreman approves the day from To Do, the PM
     approves it, and the desk has it for payroll;
  7. the look a field person picks and the finished walkthrough survive opening the app again, and a second phone;
  8. the language: the office sets a person's, the person sets their own, and every device hears both;
  9. a field phone holds no money.

Signing in is typed into the real form. Every other step is a tap or a read of the screen.

    cd platform && python3 build.py && SD_QA_USERS=/abs/qa_users.json python3 test/live_field_test.py
"""
import asyncio, functools, http.server, json, os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tests'))
import pwlaunch  # noqa: E402,F401  (browser fallback, see tests/pwlaunch.py)
from playwright.async_api import async_playwright  # noqa: E402

QA = json.load(open(os.environ.get('SD_QA_USERS') or sys.exit('set SD_QA_USERS')))
PUB = os.environ.get('SDP_PUB') or os.path.join(HERE, '..', 'public')   # SDP_PUB: another copy of the hosted build
SITE = os.environ.get('SDP_SITE', '')
if not SITE:
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_H, directory=PUB))
    threading.Thread(target=_srv.serve_forever, daemon=True).start()
    SITE = 'http://127.0.0.1:%d' % _srv.server_address[1]
    os.environ.setdefault('PLAYWRIGHT_DISABLE_FORCED_CHROMIUM_PROXIED_LOOPBACK', '1')
JOB = os.environ.get('SD_FIELD_JOB', 'p121')            # the demo job the walk works on
TOKEN = 'walk%d' % (int(time.time()) % 1000000)        # this run's own words, so an old run's lines are never read as this one's
FAILS = []; N = [0]; SAVES = []

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def tap(pg, sel, timeout=4000):
    try:
        await pg.locator(sel).first.tap(timeout=timeout)
    except Exception as e:
        print('  (could not tap ' + sel + ': ' + str(e).split('\n')[0][:140] + ')', flush=True)
        return False
    await pg.wait_for_timeout(400)
    return True

async def until(pg, js, arg=None, secs=75):
    """How many seconds until the screen (never a reload) shows it; -1 when it never does."""
    t0 = time.time()
    while time.time() - t0 < secs:
        try:
            if await pg.evaluate(js, arg): return round(time.time() - t0)
        except Exception:
            pass
        await pg.wait_for_timeout(1000)
    return -1

FF_PAGE = "() => { const w = document.querySelector('#ff-first [data-ff-page]'); return w ? w.dataset.ffPage + '|' + (w.dataset.ffN || '') : ''; }"
async def first_day(pg):
    """The first-day walkthrough, finished the way the person would: Continue, Skip Tour where offered, Not Now on location."""
    for _ in range(30):
        at = await pg.evaluate(FF_PAGE)
        if not at: break
        skip = await pg.evaluate("() => !!document.querySelector('#ff-first [data-ff-skip]')")
        try: await pg.locator('#ff-first [data-ff-skip]' if skip else '#ff-first [data-ff-next]').first.tap(timeout=3000)
        except Exception: pass
        try:
            if at.startswith('clock') and await pg.locator('#mbm #mbm-cancel').count(): await pg.locator('#mbm #mbm-cancel').tap(timeout=3000)
        except Exception: pass
        await pg.wait_for_timeout(500)
    return not await pg.evaluate(FF_PAGE)

async def person(b, who, phone=True):
    vp = {'width': 390, 'height': 844} if phone else {'width': 1440, 'height': 900}
    ctx = await b.new_context(viewport=vp, is_mobile=phone, has_touch=phone)
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    # every save of a job this phone sends to the server, for the step that counts them while nobody touches anything
    def on_req(r):
        if 'rpc/save_collections' in r.url:
            try: SAVES.extend((time.time(), who, it.get('name')) for it in (json.loads(r.post_data or '{}').get('p_items') or []) if str(it.get('name', '')).startswith('project:'))
            except Exception: pass
    pg.on('request', on_req)
    await pg.goto(SITE + ('/?field=1' if phone else '/'))
    await pg.wait_for_selector('#cl-email', timeout=60000)
    await pg.fill('#cl-email', QA[who]['email']); await pg.fill('#cl-pass', QA[who]['password'])
    await pg.click('#cl-form button[type=submit]')
    # a start that never finishes says why: what the page shows, what it was still waiting for, what it logged
    log, open_reqs = [], {}
    pg.on('console', lambda m: log.append(f'{m.type}: {m.text[:200]}'))
    pg.on('request', lambda r: open_reqs.__setitem__(id(r), r.method + ' ' + r.url.split('?')[0][-70:]))
    pg.on('requestfinished', lambda r: open_reqs.pop(id(r), None)); pg.on('requestfailed', lambda r: (open_reqs.pop(id(r), None), log.append(f'request failed: {r.url.split("?")[0][-70:]} {r.failure}')))
    try:
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=int(os.environ.get('SD_BOOT_SECS', '90')) * 1000)
    except Exception:
        state = await pg.evaluate("() => ({ booted: document.body.dataset.booted || '', signin: !!document.querySelector('#cl-email') && document.querySelector('#cl-email').getClientRects().length > 0, db: typeof DB !== 'undefined' && !!DB, jobs: typeof DB !== 'undefined' && DB ? (DB.projects || []).length : -1, cloud: window.Cloud && Cloud.state ? JSON.stringify(Cloud.state).slice(0, 300) : '', text: document.body.innerText.replace(/\\n+/g, ' | ').slice(0, 300) })")
        print(f'DID NOT START as {who}: {state}\n  page errors {errs[:5]}\n  still waiting on {list(open_reqs.values())[:10]}\n  console (last 30)\n    ' + '\n    '.join(l for l in log[-30:] if '501' not in l), flush=True)
        step(False, f'{who}: signs in through the real form and the app starts (it had not started after {os.environ.get("SD_BOOT_SECS", "90")} s)')
        raise SystemExit('the walk stops here: a person whose app does not start can do none of the steps after it')
    await pg.wait_for_timeout(2500)
    if phone:
        step(await pg.evaluate("() => typeof faOn === 'function' && faOn()"), f'{who}: signs in through the real form and the field app opens')
        step(await first_day(pg), f'{who}: the first-day walkthrough finishes')
    else:
        step(await pg.evaluate("() => !!DB && (DB.projects || []).length > 0"), f'{who}: signs in at the desk and has the jobs')
    return pg, errs

HOME = "() => [...document.querySelectorAll('#fa-home [data-fa-thread]')].map((r) => r.dataset.faThread)"
async def home(pg):
    for _ in range(3):
        if await pg.locator('#fa-top [data-fa-back]').count() and await pg.locator('#fa-top [data-fa-back]').first.is_visible(): await tap(pg, '#fa-top [data-fa-back]')
    await tap(pg, '#fa-bar [data-fa-tab="chats"]')

async def open_chat(pg, key):
    await home(pg)
    return await tap(pg, f'#fa-home [data-fa-thread="{key}"]')

async def set_crew(pg, on):
    """The PM's own way: the job's team chat, its info page, Change Crew, tick or untick, Save Crew."""
    if not await open_chat(pg, 'job:' + JOB): return False
    if not await tap(pg, '#fa-top [data-fc-info]'): return False
    if not await tap(pg, f'[data-fc-crew="{JOB}"]'): return False
    for uid in ('u_angel', 'u_alberto'):
        box = pg.locator(f'#mbm [data-f="c_{uid}"]').first
        if not await box.count():
            print('  (no tick box for ' + uid + ')', flush=True); return False
        if (await box.is_checked()) != on:
            await pg.locator(f'#mbm label:has([data-f="c_{uid}"])').first.tap(timeout=3000)
    ok = await tap(pg, '#mbm #mbm-ok, #mbm [type=submit]')
    await pg.wait_for_timeout(1500)
    return ok

MONEY = """() => { const bad = []; const keys = ['bills', 'payroll', 'txns', 'payments', 'accounts'];
  keys.forEach((k) => { const v = DB[k]; (Array.isArray(v) ? v.length : v && typeof v === 'object' ? Object.keys(v).length : 0) && bad.push(k); });
  ((DB.gl || {}).journals || []).length && bad.push('ledger journals');
  (DB.employees || []).some((e) => ['rate', 'burden', 'salary', 'pay', 'payRate', 'wage', 'ssn'].some((f) => f in e)) && bad.push('pay on the roster');   // names and ids are the phone's; pay is not            // the empty ledger every phone starts with is not money
  (DB.projects || []).forEach((p) => { const s = JSON.stringify(p); /"(contract|unitPrice|unitCost|billRate|payRate)":\\s*[1-9]/.test(s) && bad.push('job ' + p.id + ' carries a price'); });
  return bad; }"""

# The app's clock, moved to a time of the working day (the hosted copy runs on the real clock, and this walk runs at
# any hour). Time keeps running from there; the day does not change.
SHIFT = """(hm) => { const R = window.__RD || (window.__RD = Date), s = (c) => { const p = String(c).split(':').map(Number); return 3600 * p[0] + 60 * p[1] + (p[2] || 0); };
  window.Date = R; const off = Math.round((s(hm) - s(appClock())) * 1000);
  function D(...a) { if (!new.target) return new R(R.now() + off).toString(); return Reflect.construct(R, a.length ? a : [R.now() + off], new.target); }
  D.prototype = R.prototype; D.now = () => R.now() + off; D.parse = R.parse; D.UTC = R.UTC; window.Date = D; return today() + ' ' + String(appClock()).slice(0, 5); }"""
ENTRY = "() => (DB.time || []).filter((t) => t.empId === 'em2' && t.date === today()).map((t) => ({ id: t.id, in: String(t.in || '').slice(11, 16), out: String(t.out || '').slice(11, 16), status: t.status, fm: !!t.fmOk, by: t.approvedBy || '', h: typeof hoursOf === 'function' ? hoursOf(t) : null }))"
SCREEN = "() => (document.querySelector('.view.on') || document.querySelector('#fa-main') || document.body).innerText.replace(/\\n+/g, ' | ').slice(0, 260)"
async def bar(pg, tab):
    await pg.evaluate("() => document.querySelectorAll('#mbm #mbm-cancel').forEach((b) => b.click())")
    for _ in range(4):
        if not await pg.locator('#fa-top [data-fa-back]').count(): break
        await tap(pg, '#fa-top [data-fa-back]'); await pg.wait_for_timeout(300)
    await tap(pg, f'#fa-bar [data-fa-tab="{tab}"]'); await pg.wait_for_timeout(700)

async def main():
    async with async_playwright() as p:
        kw = {'proxy': {'server': os.environ['HTTPS_PROXY'], 'bypass': '127.0.0.1,localhost'}} if os.environ.get('HTTPS_PROXY') else {}
        b = await p.chromium.launch(**kw)
        owner, e_owner = await person(b, 'f-owner', phone=False)
        pm, e_pm = await person(b, 'f-pm')
        foreman, e_fm = await person(b, 'f-foreman')
        crew, e_cr = await person(b, 'f-crew')
        key = 'job:' + JOB

        # 1. off the job: the field phones lose it
        step(await set_crew(pm, False), 'PM: Change Crew on the job\'s team chat takes the foreman and the crew member off')
        for who, pg in (('foreman', foreman), ('crew', crew)):
            await home(pg)
            s = await until(pg, "(k) => !document.querySelector('#fa-home [data-fa-thread=\"' + k + '\"]')", key)
            step(s >= 0, f'{who}: off the crew, the job\'s chat leaves the phone without a reload ({s} s)' if s >= 0 else f'{who}: off the crew, the job\'s chat is still on the phone after 75 s ({await pg.evaluate(HOME)})')

        # 2. on the job: it arrives
        step(await set_crew(pm, True), 'PM: Change Crew puts the foreman and the crew member on the job')
        for who, pg in (('foreman', foreman), ('crew', crew)):
            await home(pg)
            s = await until(pg, "(k) => !!document.querySelector('#fa-home [data-fa-thread=\"' + k + '\"]')", key)
            if s < 0:
                await pg.reload(); await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=150000); await pg.wait_for_timeout(3000)
                again = await pg.evaluate("(k) => !!document.querySelector('#fa-home [data-fa-thread=\"' + k + '\"]')", key)
                step(False, f'{who}: put on the crew, the job\'s team chat arrives without a reload (not in 75 s; after a reload: {"there" if again else "still missing"}; chats: {await pg.evaluate(HOME)})')
            else:
                step(True, f'{who}: put on the crew, the job\'s team chat arrives without a reload ({s} s)')
            await tap(pg, '#fa-bar [data-fa-tab="projects"]')
            step(await pg.evaluate("(j) => !!document.querySelector('[data-fa-job=\"' + j + '\"]')", JOB), f'{who}: the job is on Projects')

        # 3. a line from the crew crosses to the foreman, the PM and the owner
        line = 'Need 2 boxes of 3 inch screws ' + TOKEN
        sent = await open_chat(crew, key)
        if sent:
            try:
                await crew.locator('#fc-text').tap(timeout=3000); await crew.keyboard.type(line); await tap(crew, '[data-fc-send]')
            except Exception as e:
                sent = False; print('  (could not write: ' + str(e).split('\n')[0][:140] + ')', flush=True)
        step(bool(sent) and await crew.evaluate("(t) => document.body.innerText.includes(t)", TOKEN), 'crew: writes a line in the job\'s team chat and sees it there')
        HAS = "(t) => JSON.stringify((typeof DB !== 'undefined' && DB && [DB.projects, DB.threads, DB.field]) || '').includes(t)"
        for who, pg in (('foreman', foreman), ('PM', pm)):
            await home(pg)
            s = await until(pg, "(t) => document.body.innerText.includes(t)", TOKEN)
            if s < 0:
                got = await pg.evaluate(HAS, TOKEN)
                step(False, f'{who}: the crew\'s line shows on the Chats list without a reload (not in 75 s; the phone\'s records {"hold it, the screen does not draw it" if got else "do not hold it"})')
            else:
                step(True, f'{who}: the crew\'s line shows on the Chats list without a reload ({s} s)')
        s = await until(owner, HAS, TOKEN)
        step(s >= 0, f'owner at the desk: the crew\'s line arrives ({s} s)')

        # 4. the foreman reads it; the crew member's Who Read It names him
        opened = await open_chat(foreman, key)
        step(opened and await foreman.evaluate("(t) => (document.querySelector('#fc-list') || document.body).innerText.includes(t)", TOKEN), 'foreman: opens the chat and reads the line')
        await foreman.wait_for_timeout(4000)
        await open_chat(crew, key)
        mid = await crew.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].reverse().find((x) => x.innerText.includes(t)); return r ? r.dataset.mid : ''; }", TOKEN)
        who_read = ''
        t0 = time.time()
        while mid and time.time() - t0 < 75:
            await open_chat(crew, key)
            if await tap(crew, f'[data-fc-more="{mid}"]') and await tap(crew, '#fc-sheet [data-fc-act="read"]'):
                who_read = await crew.evaluate("() => (document.querySelector('[data-fc-readby]') || {}).innerText || ''")
                if 'Angel' in who_read: break
            await crew.wait_for_timeout(5000)
        step('Angel' in who_read, f'crew: Who Read It on his line names the foreman ({who_read.strip()[:80]!r}, {round(time.time() - t0)} s)')

        # 5. nobody touches anything for 30 seconds: no phone saves the job again (12-23: three phones saved it 47 times in 30 s)
        await home(crew); await home(foreman); await home(pm)
        await pm.wait_for_timeout(8000)
        t0 = time.time(); await pm.wait_for_timeout(30000)
        idle = [f'{w} {nm}' for (t, w, nm) in SAVES if t >= t0]
        step(not idle, f'four devices idle on the job for 30 s: nobody saves it again ({len(idle)} saves: {sorted(set(idle))}; {len(SAVES)} in the whole walk)')

        # 6. the clock, from the crew member's phone to payroll's desk
        # set-up, not a step: hours an earlier run of this walk left on the test day are removed at the desk
        await owner.evaluate("() => { const d = today(); DB.time = (DB.time || []).filter((t) => !(t.date === d && ['em1', 'em2'].includes(t.empId))); save(); }")
        await until(crew, "() => !(DB.time || []).some((t) => t.empId === 'em2' && t.date === today())", None, 30)
        for pg in (owner, pm, foreman, crew): await pg.evaluate(SHIFT, '09:10')
        await bar(crew, 'clock')
        step(await crew.locator('#clock-in').count() > 0, f'crew: the Clock page knows who he is and offers Clock In ({await crew.evaluate(SCREEN)!r})')
        await tap(crew, '#clock-in'); await crew.wait_for_timeout(2500)
        if await crew.locator('#mbm #mbm-ok').count(): await tap(crew, '#mbm #mbm-ok')     # no location in a test browser: the phone asks which job
        await crew.wait_for_timeout(1200)
        e = await crew.evaluate(ENTRY)
        step(len(e) == 1 and e[0]['in'] == '09:10' and not e[0]['out'], f'crew: Clock In at 9:10 starts one clock ({e})')
        s = await until(foreman, "() => (DB.time || []).some((t) => t.empId === 'em2' && t.date === today() && !t.out)")
        await bar(foreman, 'projects'); await tap(foreman, f'[data-fp-open="{JOB}"], [data-fa-job="{JOB}"]'); await foreman.wait_for_timeout(900)
        on_site = await foreman.evaluate("() => (document.querySelector('#fa-main') || document.body).innerText.replace(/\\n+/g, ' | ')")
        step(s >= 0 and 'Alberto' in on_site, f'foreman: the job\'s page names Alberto on the clock without a reload ({s} s; {on_site[:200]!r})')

        for pg in (owner, pm, foreman, crew): await pg.evaluate(SHIFT, '15:40')
        await bar(crew, 'clock')
        await tap(crew, '#clock-out'); await crew.wait_for_timeout(900)
        asks = await crew.evaluate("() => (document.querySelector('#mbm') || {}).innerText || ''")
        step(all(x in asks for x in ('Lunch', 'Break', 'Done for the Day')), f'crew: Clock Out asks Lunch, Break or Done for the Day ({asks[:80]!r})')
        await tap(crew, '#mbm [data-tko="done"]'); await crew.wait_for_timeout(1800)
        if await crew.locator('#mbm #mbm-ok').count(): await tap(crew, '#mbm #mbm-ok'); await crew.wait_for_timeout(900)
        # the day sheet, answered the way he would: lunch yes, nothing needed, the hours on the job, sent
        for sel in ('.view.on [data-tklsa="yes"]', '#ask-no', '#work-fill', '#work-submit'):
            if await crew.locator(sel).count(): await tap(crew, sel); await crew.wait_for_timeout(900)
        e = await crew.evaluate(ENTRY)
        step(len(e) == 1 and e[0]['out'] == '15:40' and e[0]['status'] == 'submitted', f'crew: Done for the Day, the day sheet answered, the day is sent for approval ({e}; {await crew.evaluate(SCREEN)!r})')
        tid = e[0]['id'] if e else ''

        await bar(foreman, 'todo')
        s = await until(foreman, "() => !!document.querySelector('[data-ff-hrsjob]')", None, 60)
        step(s >= 0, f'foreman: To Do shows Hours to Approve without a reload ({s} s; {(await foreman.evaluate(SCREEN))[:160]!r})')
        await tap(foreman, f'[data-ff-hrsjob="{JOB}"]'); await foreman.wait_for_timeout(900)
        row = await foreman.evaluate("(id) => { const r = document.querySelector('[data-fhrs=\"' + id + '\"]'); return r ? r.innerText.replace(/\\n+/g, ' | ') : ''; }", tid)
        step('Alberto' in row and '$' not in row, f'foreman: the row is Alberto\'s day, hours and no money ({row[:200]!r})')
        if await foreman.locator(f'#fcrew-body [data-tklunch="took"][data-tkid="{tid}"]').count(): await tap(foreman, f'#fcrew-body [data-tklunch="took"][data-tkid="{tid}"]'); await foreman.wait_for_timeout(700)
        await tap(foreman, f'#fcrew-body [data-fappr="{tid}"]'); await foreman.wait_for_timeout(1200)
        e = await foreman.evaluate(ENTRY)
        said = await foreman.evaluate("() => ((document.querySelector('#toast') || {}).innerText || '') + ' ' + ((document.querySelector('#mbm') || {}).innerText || '')")
        step(bool(e) and e[0]['fm'], f'foreman: Approve passes Alberto\'s day to the PM ({e}; the phone said {said.strip()[:140]!r})')

        s = await until(pm, "(id) => (DB.time || []).some((t) => t.id === id && t.fmOk)", tid)
        # the PM's door on the phone: the menu's Approvals, with its number
        await bar(pm, 'chats'); await tap(pm, '#fa-top [data-fa-menu]'); await pm.wait_for_timeout(600)
        door = await pm.evaluate("() => { const b = document.querySelector('[data-fa-item=\"approvals\"]'); return b ? b.innerText.replace(/\\s+/g, ' ').trim() : ''; }")
        if door: await tap(pm, '[data-fa-item="approvals"]'); await pm.wait_for_timeout(900)
        ROW = f'.view.on .m-appr[data-mk="time"][data-mid="{tid}"], .view.on .td-card[data-kind="time"][data-id="{tid}"]'
        found = await pm.locator(ROW).count() > 0
        row = (await pm.locator(ROW).first.inner_text()).replace('\n', ' | ') if found else ''
        step(s >= 0 and found and 'Alberto' in row, f'PM: the menu\'s Approvals ({door!r}) has the day the foreman approved ({s} s to arrive; the row: {row[:200]!r}{"" if found else "; the screen: " + (await pm.evaluate(SCREEN))[:200]})')
        if not found:      # the walk goes on by the office's Approvals page, so the steps after this one are still read
            await pm.evaluate("() => { view = 'mapprove'; render(); }"); await pm.wait_for_timeout(800)
        await tap(pm, ', '.join(x.strip() + ' [data-myes], ' + x.strip() + ' .td-verb' for x in ROW.split(','))); await pm.wait_for_timeout(1200)
        if await pm.locator('#mbm #mbm-ok').count(): await tap(pm, '#mbm #mbm-ok'); await pm.wait_for_timeout(900)
        e = await pm.evaluate(ENTRY)
        step(bool(e) and e[0]['status'] == 'approved', f'PM: Approve makes the day approved ({e})')
        s = await until(crew, "(id) => (DB.time || []).some((t) => t.id === id && t.status === 'approved')", tid)
        await bar(crew, 'clock')
        step(s >= 0, f'crew: his phone has the day as approved without a reload ({s} s)')
        s = await until(owner, "(id) => (DB.time || []).some((t) => t.id === id && t.status === 'approved')", tid)
        await owner.evaluate("() => { view = 'time'; render(); }"); await owner.wait_for_timeout(900)
        await owner.locator('#btn-payrollfromtime').first.click(timeout=5000); await owner.wait_for_timeout(1200)
        said = await owner.evaluate("() => ((document.querySelector('#toast') || {}).innerText || '').replace(/\\s+/g, ' ')")
        run = await owner.evaluate("(id) => { const t = (DB.time || []).find((x) => x.id === id) || {}, e = (DB.employees || []).find((x) => x.id === 'em2') || {}; return { run: t.payrollId || '', pay: +e.rate > 0, roster: !!e.roster }; }", tid)
        step(s >= 0 and bool(run['run']) and run['pay'] and not run['roster'], f'owner at the desk: Build Payroll from Approved Time takes Alberto\'s day into the pay run, at the pay rate the office holds ({s} s to arrive; {run}; the desk said {said[:150]!r})')

        # 7. what a field person chose stays chosen: the look and the finished walkthrough, after the app is opened
        #    again and on a second phone (12-23: both were lost at every start, and the walkthrough ran again)
        MINE = "() => { const u = faMe() || {}; return { look: u.faLook || 'mono', done: !!(u.faFirst && u.faFirst.done), tour: !!document.querySelector('#ff-first [data-ff-page]') }; }"
        await bar(crew, 'chats'); await tap(crew, '#fa-top [data-fa-menu]'); await crew.wait_for_timeout(500)
        await tap(crew, '[data-fa-item="settings"]'); await crew.wait_for_timeout(700)
        was = (await crew.evaluate(MINE))['look']; pick = 'paper' if was != 'paper' else 'blue'
        await tap(crew, f'[data-fa-look="{pick}"]'); await crew.wait_for_timeout(7000)
        await crew.reload(); await crew.wait_for_function("document.body.dataset.booted==='1'", timeout=90000); await crew.wait_for_timeout(2500)
        m = await crew.evaluate(MINE)
        step(m['look'] == pick and m['done'] and not m['tour'], f'crew: picks another look ({was} to {pick}), opens the app again: the look is kept and the walkthrough does not run again ({m})')
        crew2, e_cr2 = await person(b, 'f-crew')
        m = await crew2.evaluate(MINE)
        step(m['look'] == pick and m['done'], f'crew: on a second phone the look and the finished walkthrough are there ({m})')
        await crew2.context.close()

        # 8. the language: the office sets it, and the person sets it ("Both the office and the user can set the language")
        LANG = "() => ((DB.users || []).find((x) => x.id === 'u_alberto') || {}).lang || 'en'"
        await owner.evaluate("() => { settingsMode = 'company'; setView('proj'); }"); await owner.wait_for_timeout(900)      # the firm's Settings
        sel = owner.locator('#users-list [data-ulang="u_alberto"]').first
        try: await sel.select_option('es', timeout=5000); await owner.wait_for_timeout(1500)
        except Exception as ex: print('  (the Team list\'s language control could not be used: ' + str(ex)[:160] + ')', flush=True)
        step(await owner.evaluate(LANG) == 'es', f'owner at the desk: sets Alberto\'s language to Spanish on the Team list ({await owner.evaluate(LANG)})')
        s1 = await until(crew, "() => ((DB.users || []).find((x) => x.id === 'u_alberto') || {}).lang === 'es' && document.documentElement.lang === 'es'")
        await bar(crew, 'chats'); await tap(crew, '#fa-top [data-fa-menu]'); await crew.wait_for_timeout(600)
        has = await crew.locator('[data-fa-item="language"]').count() > 0
        step(s1 >= 0 and has, f'crew: his phone turns to Spanish without a reload and the menu has Idioma ({s1} s; in the menu: {has})')
        if has: await tap(crew, '[data-fa-item="language"]'); await crew.wait_for_timeout(700)
        await tap(crew, '[data-fa-lang="en"]'); await crew.wait_for_timeout(1500)
        step(await crew.evaluate(LANG) == 'en', f'crew: picks English himself on the Language page ({await crew.evaluate(LANG)})')
        s1 = await until(owner, "() => ((DB.users || []).find((x) => x.id === 'u_alberto') || {}).lang === 'en'")
        s2 = await until(pm, "() => ((DB.users || []).find((x) => x.id === 'u_alberto') || {}).lang === 'en'")
        step(s1 >= 0 and s2 >= 0, f'owner at the desk and the PM\'s phone: Alberto\'s own choice arrives without a reload (desk {s1} s, PM {s2} s)')
        await crew.reload(); await crew.wait_for_function("document.body.dataset.booted==='1'", timeout=90000); await crew.wait_for_timeout(2500)
        step(await crew.evaluate(LANG) == 'en', f'crew: opens the app again and it is still English ({await crew.evaluate(LANG)})')

        # 9. no money on a field phone
        for who, pg in (('foreman', foreman), ('crew', crew)):
            bad = await pg.evaluate(MONEY)
            step(not bad, f'{who}: the phone holds no money records ({bad})')
        for who, errs in (('owner', e_owner), ('PM', e_pm), ('foreman', e_fm), ('crew', e_cr)):
            step(not errs, f'{who}: no page errors ({errs[:3]})')
        await b.close()
    print('\n%d of %d passed' % (N[0] - len(FAILS), N[0]))
    if FAILS:
        print('FAILED:'); [print('  ' + m) for m in FAILS]
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())
