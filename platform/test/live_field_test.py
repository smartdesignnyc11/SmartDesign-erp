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
  6. a field phone holds no money.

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

MONEY = """() => { const bad = []; const keys = ['bills', 'payroll', 'txns', 'payments', 'employees', 'accounts'];
  keys.forEach((k) => { const v = DB[k]; (Array.isArray(v) ? v.length : v && typeof v === 'object' ? Object.keys(v).length : 0) && bad.push(k); });
  ((DB.gl || {}).journals || []).length && bad.push('ledger journals');            // the empty ledger every phone starts with is not money
  (DB.projects || []).forEach((p) => { const s = JSON.stringify(p); /"(contract|unitPrice|unitCost|billRate|payRate)":\\s*[1-9]/.test(s) && bad.push('job ' + p.id + ' carries a price'); });
  return bad; }"""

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

        # 6. no money on a field phone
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

asyncio.run(main())
