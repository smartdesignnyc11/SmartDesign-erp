"""The field app's frame (lane FA1, docs/FIELD_APP_PLAN.md "Build order"), walked as the person at 390x844.

The switch, Home with the assistant first and the person's chats, the five-item bar, the menu by role, the three looks
and Spanish. Signing in and turning the switch on are done by script (localStorage 'sd.fieldapp', as the person's own
setting would); everything else is a tap and a read of the screen. The app's own functions are read only to know what
the screen must show (msgThreadsFor, msgUnread, ROLE_VIEWS), never to make a step happen.
One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_app_walk.py
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in, http_url  # noqa: E402

SHOTS = os.environ.get('FA_SHOTS', '')  # a folder outside the repo for the screenshots, or nothing
# The platform's phone for the crew as master drew it before the field app (2026-12-17, d0a464c): the bar and the heading
# The platform's phone as master drew it before the field app (2026-12-17, d0a464c): each role's bar (labels without their
# counts) and first heading
OFF = {
    'u_alberto': (['Clock', 'Requests', 'Schedule', 'Messages'], 'Clock'),
    'u_angel': (['Today', 'Daily Log', 'Site', 'Requests', 'Messages'], 'Today'),
    'u_alan': (['Today', 'Projects', 'Clients', 'Tasks', 'Messages'], 'Today'),
}
# where Clock and To Do land: a platform page (its view) or the frame's own screen
CLOCK_VIEW = {'crew': 'time', 'foreman': 'ftoday', 'PM': 'time'}
TODO_AT = {'crew': ('own', 'todo'), 'foreman': ('own', 'todo'), 'PM': ('view', 'tkall')}
OFF_JS = """() => ({ bar: [...document.querySelectorAll('.tabbar button, .tabbar a, .mtabs button')].filter((b) => b.getClientRects().length).map((b) => b.innerText.trim().split('\\n')[0].trim()),
    head: ((document.querySelector('.view.on .ph h2, .view.on h1, .view.on h2') || {}).innerText || '').trim(), fa: !!document.querySelector('#fa-bar, #fa-top, #fa-page') || document.body.classList.contains('fa-on') })"""
# the To Do badge, and the number the screen it opens shows: the frame's To Do (its rows and its count) or the Tasks
# page's own mark (data-ocbadge="tkall": "N late or due today", or "Nothing late or due today")
TODO_JS = """() => { const n = +((document.querySelector('#fa-bar [data-fa-tab=todo] .fa-n') || {}).innerText || 0);
  const own = document.getElementById('fa-todo');
  if (own && own.getClientRects().length) return { badge: n, shown: +((own.querySelector('[data-fa-count]') || {}).innerText || 0), rows: own.querySelectorAll('[data-tkopen]').length, empty: !!own.querySelector('[data-fa-empty]'), title: (document.querySelector('#fa-top .fa-title') || {}).innerText };
  const m = document.querySelector('.view.on [data-ocbadge=tkall]'), t = m ? m.innerText : '';
  return { badge: n, shown: /^\\d+/.test(t) ? parseInt(t, 10) : (m ? 0 : -1), rows: -1, empty: false, title: (document.querySelector('#fa-top .fa-title') || {}).innerText, mark: t };
}"""
LOOKS = {  # name: (ground, primary)
    'mono': ('#f4f4f2', '#111111'),
    'paper': ('#f4f1ea', '#1b1a17'),
    'blue': ('#f4f5f7', '#2457a6'),
}
GLYPH = re.compile('[\u2190-\u21ff\u2700-\u27bf\u2600-\u26ff\u25a0-\u25ff\u203a\u2039\u00d7\u2713\u2714\u2715\u2716\U0001F300-\U0001FAFF]')
MONEY = re.compile(r'\$\s?\d')

results = []
def step(ok, msg):
    results.append((bool(ok), msg))
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)

def rgb_hex(s):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', s or '')
    return '#%02x%02x%02x' % tuple(int(x) for x in m.groups()) if m else (s or '').strip().lower()

async def booted(pg):
    # booted, and the frame drawn when the switch is on (the read after a reload waits for the screen it reads)
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
    try:
        await pg.wait_for_function("() => !(typeof faOn === 'function' && faOn()) || !!document.querySelector('#fa-top')", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(200)

async def saved(pg):
    # the people records (the look lives on the person) are in the browser's storage, as the screen has them, before
    # the page goes away: save() writes 1.5 s after the change, and a reload before that reads the old look
    try:
        await pg.wait_for_function("""async () => { const s = await idbGet(KEY); if (!s) return false;
            try { return JSON.stringify(JSON.parse(s).users) === JSON.stringify(DB.users); } catch (e) { return false; } }""", timeout=20000, polling=300)
    except Exception:
        print('  (the people records were not in storage after 20 s)', flush=True)

async def tap(pg, sel):
    # a control that is not on the screen is a failed step, not a crash: the step after it reads the screen
    L = pg.locator(sel).first
    try:
        await L.tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(250)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

# what is on the screen now: the frame's own page, or the platform's page it hosts
SCREEN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const own = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  const v = document.querySelector('.view.on');
  const se = document.scrollingElement, pg = document.getElementById('fa-page');
  return { own: own ? own.dataset.faScreen : '', view: v && vis(v) ? v.id.replace(/^v-/, '') : '', host: document.body.classList.contains('fa-host'),
    title: (document.querySelector('#fa-top .fa-title') || {}).innerText || '', back: vis(document.querySelector('#fa-top [data-fa-back]')),
    sideways: Math.max(se.scrollWidth - se.clientWidth, pg && vis(pg) ? pg.scrollWidth - pg.clientWidth : 0) };
}"""
# glyphs and emoji in anything the frame draws; blue/filled primaries on the screen
DRAWN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const txt = [...document.querySelectorAll('#fa-top, #fa-bar, #fa-page, #fa-menu, #fa-sheet')].filter(vis).map((e) => e.innerText + ' ' + [...e.querySelectorAll('[aria-label]')].map((x) => x.getAttribute('aria-label')).join(' ')).join(' ');
  const prim = [...document.querySelectorAll('.btn.primary, [data-fa-primary], #fsay')].filter((b) => vis(b) && (b.offsetParent !== null || getComputedStyle(b).position === 'fixed') && b.getBoundingClientRect().bottom > 0 && b.getBoundingClientRect().top < innerHeight);
  return { txt, prim: prim.map((b) => b.innerText.trim() || b.getAttribute('aria-label')) };
}"""

async def home_rows(pg):
    return await pg.evaluate("""() => [...document.querySelectorAll('#fa-home [data-fa-row]')].map((r) => ({ kind: r.dataset.faRow, key: r.dataset.faThread || '',
      n: +((r.querySelector('.fa-n') || {}).innerText || 0), text: r.innerText, h: Math.round(r.getBoundingClientRect().height) }))""")

async def truth(pg):
    return await pg.evaluate("""() => { const u = msgMe(); return msgThreadsFor(u).map((T) => ({ key: T.key, n: msgUnread(T, u).n })); }""")

async def check_home(pg, uid, who, crew=False):
    s = await pg.evaluate(SCREEN)
    step(s['own'] == 'home', f'{who}: the switch on, Home is the first screen ({s})')
    rows = await home_rows(pg)
    step(bool(rows) and rows[0]['kind'] == 'asst', f'{who}: the assistant is the first row ({[r["kind"] for r in rows[:2]]})')
    T = await truth(pg)
    got = sorted(r['key'] for r in rows if r['kind'] == 'chat')
    want = sorted(t['key'] for t in T)
    step(got == want, f'{who}: the chats listed are exactly msgThreadsFor ({len(got)} rows, {len(want)} threads)')
    by = {t['key']: t['n'] for t in T}
    bad = [(r['key'], r['n'], by.get(r['key'])) for r in rows if r['kind'] == 'chat' and r['n'] != by.get(r['key'])]
    step(not bad, f'{who}: each row shows msgUnread as its count {bad or ""}'.strip())
    if crew:
        money = [r['text'][:60] for r in rows if MONEY.search(r['text'])]
        step(not money, f'{who}: no row shows a money amount {money or ""}'.strip())
    step(s['sideways'] <= 0, f'{who}: Home does not scroll sideways ({s["sideways"]}px)')
    over = await pg.evaluate("""() => [[195, 400], [40, 690], [195, 690], [350, 690], [350, 110]].map(([x, y]) => { const e = document.elementFromPoint(x, y); return e && !e.closest('#fa-page') ? (e.id || e.className || e.tagName) + '@' + x + ',' + y : ''; }).filter(Boolean)""")
    step(not over, f'{who}: nothing of the platform floats over Home {over or ""}'.strip())
    return rows

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        # the walk reloads: it runs over a local web server, as the hosted app does (see http_url in harness.py)
        await pg.goto(http_url())
        await booted(pg)
        # ---- 1. the switch off: the platform's phone is what it was
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} }")
        for uid, who in (('u_alberto', 'crew'), ('u_angel', 'foreman'), ('u_alan', 'PM')):
            await sign_in(pg, uid)
            off = await pg.evaluate(OFF_JS)
            step((off['bar'], off['head']) == OFF[uid] and not off['fa'], f'switch off: the {who} phone is unchanged (bar {off["bar"]}, heading {off["head"]!r}, frame {off["fa"]})')
        # ---- 2. the switch on (the person's setting), then a reload
        await pg.goto(http_url() + '?field=1')
        await booted(pg)
        on = await pg.evaluate("() => { try { return localStorage.getItem('sd.fieldapp'); } catch (e) { return 'x'; } }")
        step(on == '1', f'switch: field=1 in the link turns the field app on and keeps it ({on!r})')
        # ---- the foreman: Home, then a line written in the job's chat
        await sign_in(pg, 'u_angel')
        await check_home(pg, 'u_angel', 'foreman')
        await shot(pg, 'home_foreman')
        rows = await home_rows(pg)
        job = next((r for r in rows if r['key'].startswith('job:')), None)
        line = 'Third floor framing is done, ready for the inspector'
        if job:
            await tap(pg, f'#fa-home [data-fa-thread="{job["key"]}"]')
            s = await pg.evaluate(SCREEN)
            # lane FA2: the frame opens its own chat screen (src/fieldchat.js), no longer the platform's chat it hosted
            step(s['own'] == 'chat' and s['back'] and not s['host'], f'foreman: a chat opens the chat screen inside the frame, with Back ({s})')
            await pg.locator('#fc-text').tap()
            await pg.keyboard.type(line)
            await tap(pg, '[data-fc-send]')
            seen = await pg.evaluate("() => document.getElementById('fc-list').innerText")
            step(line in seen, 'foreman: the line typed and sent is in the thread')
            await shot(pg, 'chat_foreman')
            await tap(pg, '#fa-top [data-fa-back]')
            s = await pg.evaluate(SCREEN)
            rows = await home_rows(pg)
            r = next((x for x in rows if x['key'] == job['key']), {})
            step(s['own'] == 'home' and line[:30] in r.get('text', ''), f'foreman: Back returns to Home and the chat shows the line as its last ({s["own"]})')
        else:
            step(False, 'foreman: no job chat on Home to write in')
        # ---- the crew: the line is unread for them, the count is msgUnread, no money
        await sign_in(pg, 'u_alberto')
        rows = await check_home(pg, 'u_alberto', 'crew', crew=True)
        r = next((x for x in rows if job and x['key'] == job['key']), {})
        step(r.get('n', 0) >= 1, f'crew: the foreman\'s line is unread on the job\'s row ({r.get("n")})')
        await shot(pg, 'home_crew')
        # ---- the PM
        await sign_in(pg, 'u_alan')
        await check_home(pg, 'u_alan', 'PM')
        await shot(pg, 'home_pm')
        # ---- 3. the bar: five items, 44px, 8px apart, each opens a real page
        for uid, who in (('u_alberto', 'crew'), ('u_angel', 'foreman'), ('u_alan', 'PM')):
            await sign_in(pg, uid)
            B = await pg.evaluate("""() => [...document.querySelectorAll('#fa-bar [data-fa-tab]')].map((b) => { const r = b.getBoundingClientRect(); return { k: b.dataset.faTab, t: b.innerText.trim() || b.getAttribute('aria-label'), w: r.width, h: r.height, l: r.left, r: r.right }; })""")
            gaps = [round(B[i + 1]['l'] - B[i]['r'], 1) for i in range(len(B) - 1)]
            step(len(B) == 5 and all(x['w'] >= 44 and x['h'] >= 44 for x in B) and all(g >= 8 for g in gaps),
                 f'{who}: the bar has five items, each 44px or more, 8px or more apart ({[x["t"] for x in B]}, gaps {gaps})')
            for k in ('projects', 'clock', 'todo', 'chats'):
                await tap(pg, f'#fa-bar [data-fa-tab="{k}"]')
                s = await pg.evaluate(SCREEN)
                if k == 'clock':
                    # the field app's own Clock page since 12-30 (src/fieldclockpage.js); it was the platform's page, hosted
                    ok = s['own'] == 'clock' and not s['host']
                elif k == 'todo':
                    w = TODO_AT[who]
                    ok = (s['own'] == 'todo') if w[0] == 'own' else (s['host'] and s['view'] == w[1])
                else:
                    ok = s['own'] == ('home' if k == 'chats' else 'projects')
                step(ok and s['sideways'] <= 0, f'{who}: {k} opens its page and does not scroll sideways ({s})')
                if k == 'todo':
                    T = await pg.evaluate(TODO_JS)
                    good = T['badge'] == T['shown'] and (T['rows'] < 0 or T['rows'] == T['badge']) and (T['badge'] > 0 or T['rows'] < 0 or T['empty'])
                    step(good and T['title'] == 'To Do', f'{who}: the To Do badge is the number the screen it opens shows ({T})')
                if k == 'projects':
                    P = await pg.evaluate("""() => { const u = msgMe(), L = tkMineOpen(u.id); return [...document.querySelectorAll('#fa-projects [data-fa-job]')].map((r) => {
                        const t = (r.querySelector('.fa-l2') || {}).innerText || '', m = /^(\\d+) task/.exec(t); return { id: r.dataset.faJob, shown: m ? +m[1] : 0, want: L.filter((x) => x.projectId === r.dataset.faJob).length }; }); }""")
                    bad = [x for x in P if x['shown'] != x['want']]
                    step(P and not bad, f'{who}: each project row\'s task count is tkMineOpen for that job ({P})')
                if who == 'PM' and k == 'projects':
                    await shot(pg, 'projects_pm')
                if k == 'projects':
                    n = await pg.evaluate("() => document.querySelectorAll('#fa-projects [data-fa-job]').length")
                    if n:
                        await tap(pg, '#fa-projects [data-fa-job]')
                        s2 = await pg.evaluate(SCREEN)
                        # lane FA3 (12-17): a project opens the field app's own project page (src/fieldproject.js),
                        # no longer the platform's job page hosted in the frame
                        step(s2['own'] == 'project' and not s2['host'] and s2['back'] and s2['sideways'] <= 0, f'{who}: a project opens its project page with Back ({s2})')
                        await tap(pg, '#fa-top [data-fa-back]')
                        s3 = await pg.evaluate(SCREEN)
                        step(s3['own'] == 'projects', f'{who}: Back from the job returns to Projects ({s3["own"]})')
                    else:
                        step(False, f'{who}: Projects lists no job')
            if who == 'crew':
                # the Clock tab is the field app's own page (12-30, src/fieldclockpage.js): its one button is the screen's one primary
                await tap(pg, '#fa-bar [data-fa-tab="chats"]')
                await tap(pg, '#fa-bar [data-fa-tab="clock"]')
                ci = await pg.evaluate("() => ({ scr: faScr, prim: [...document.querySelectorAll('[data-fa-primary]')].filter((b) => b.getClientRects().length).map((b) => (b.innerText || '').trim()) })")
                step(ci['scr'] == 'clock' and len(ci['prim']) == 1 and ci['prim'][0] in ('Clock In', 'Clock Out'), f'crew: the Clock page has one primary, its Clock In or Clock Out ({ci})')
            await tap(pg, '#fa-bar [data-fa-tab="plus"]')
            C = await pg.evaluate("() => [...document.querySelectorAll('#fa-sheet [data-fa-create]')].map((b) => b.innerText.trim().split('\\n')[0])")
            step(len(C) >= 1 and await pg.evaluate("() => /Create/.test((document.querySelector('#fa-sheet .fa-sheet-t') || {}).innerText || '')"), f'{who}: the plus opens Create ({C})')
            if who == 'foreman':
                await shot(pg, 'create_foreman')
            D = await pg.evaluate(DRAWN)
            step(len(D['prim']) <= 1, f'{who}: one primary at most on the Create sheet ({D["prim"]})')
            # each Create item opens its page (a file picker may open too: that is the action itself)
            for i in range(len(C)):
                if not await pg.evaluate("() => !!document.querySelector('#fa-sheet.on')"):
                    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
                pg.once('filechooser', lambda fc: None)
                await tap(pg, f'#fa-sheet [data-fa-create]:nth-child({i + 1})')
                if C[i] == 'Flag':
                    # Flag has a page of its own in the field app (src/fieldflag.js, Alan 12-18); it opened the office's
                    # Raise page, and this step passed on whatever page happened to be up. tests/field_flag_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('fg-page'), kinds: document.querySelectorAll('#fg-page [data-fg-kind]').length, sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['kinds'] >= 5 and own['sideways'] <= 0, f'{who}: Create > Flag opens the field app\'s own Flag page ({own})')
                    await tap(pg, '#fg-page [data-fg-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('fg-page')"), f'{who}: Back closes the Flag page')
                    continue
                if C[i] == 'Delivery':
                    # Delivery has a page of its own too (src/fielddeliv.js, Alan 12-18); it opened the office's Files page
                    # for a foreman and the office's Deliveries page for crew. tests/field_delivery_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('fdl-page'), coming: !!document.querySelector('#fdl-page [data-fdl-coming]'), sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['coming'] and own['sideways'] <= 0, f'{who}: Create > Delivery opens the field app\'s own Delivery page ({own})')
                    await tap(pg, '#fdl-page [data-fdl-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('fdl-page')"), f'{who}: Back closes the Delivery page')
                    continue
                if C[i] == 'Document':
                    # Document has a page of its own too (src/fielddoc.js, Alan 12-18); it opened the office's Files page,
                    # the same page Delivery opened. tests/field_document_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('fdoc-page'), folders: document.querySelectorAll('#fdoc-page [data-fdoc-folder]').length, sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['folders'] == 10 and own['sideways'] <= 0, f'{who}: Create > Document opens the field app\'s own Document page ({own})')
                    await tap(pg, '#fdoc-page [data-fdoc-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('fdoc-page')"), f'{who}: Back closes the Document page')
                    continue
                if C[i] == 'Meeting':
                    # Meeting records a walkthrough on a page of its own (src/fieldmeet.js, Alan 12-18); nothing records
                    # until the person starts it. tests/field_meeting_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('fmeet-page'), start: !!document.querySelector('#fmeet-page [data-fmeet-start]'), live: typeof fmeetLive !== 'undefined' && !!fmeetLive, sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['start'] and not own['live'] and own['sideways'] <= 0, f'{who}: Create > Meeting opens the field app\'s own Meeting page, not recording ({own})')
                    await tap(pg, '#fmeet-page [data-fmeet-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('fmeet-page')"), f'{who}: Back closes the Meeting page')
                    continue
                if C[i] == 'RFI / RFQ':
                    # a question on the drawings or a price request, on a page of its own (src/fieldrfi.js, Alan 12-18);
                    # both go through the PM first. tests/field_rfi_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('frq-page'), modes: document.querySelectorAll('#frq-page [data-frq-mode]').length, send: document.querySelectorAll('#frq-page .ft-primary').length, sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['modes'] == 2 and own['send'] == 1 and own['sideways'] <= 0, f'{who}: Create > RFI / RFQ opens the field app\'s own page ({own})')
                    await tap(pg, '#frq-page [data-frq-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('frq-page')"), f'{who}: Back closes the RFI and RFQ page')
                    continue
                if C[i] == 'Camera':
                    # Camera has a page of its own (src/fieldcam.js, 12-18); it opened the office's Files page inside the
                    # frame. The phone's camera opens with it. tests/field_camera_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('fcam-page'), take: !!document.querySelector('#fcam-page [data-fcam-take]'), send: document.querySelectorAll('#fcam-page .ft-primary').length, sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['take'] and own['send'] == 1 and own['sideways'] <= 0, f'{who}: Create > Camera opens the field app\'s own Camera page ({own})')
                    await tap(pg, '#fcam-page [data-fcam-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('fcam-page')"), f'{who}: Back closes the Camera page')
                    continue
                if C[i] == 'Change Order':
                    # extra work, asked of the PM before it is built, on a page of its own (src/fieldco.js, Alan 12-18);
                    # nothing is priced or sent to a client from the phone. tests/field_co_walk.py walks it.
                    own = await pg.evaluate("() => ({ open: !!document.getElementById('fco-page'), whys: document.querySelectorAll('#fco-page [data-fco-why]').length, send: document.querySelectorAll('#fco-page .ft-primary').length, sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth })")
                    step(own['open'] and own['whys'] == 3 and own['send'] == 1 and own['sideways'] <= 0, f'{who}: Create > Change Order opens the field app\'s own page ({own})')
                    await tap(pg, '#fco-page [data-fco-back]')
                    step(not await pg.evaluate("() => !!document.getElementById('fco-page')"), f'{who}: Back closes the Change Order page')
                    continue
                s = await pg.evaluate(SCREEN)
                step(s['host'] and bool(s['view']) and s['sideways'] <= 0, f'{who}: Create > {C[i]} opens a real page ({s["view"]})')
            await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        # ---- 4. the menu by role
        menus = {}
        for uid, who in (('u_alberto', 'crew'), ('u_angel', 'foreman'), ('u_alan', 'PM')):
            await sign_in(pg, uid)
            await tap(pg, '#fa-top [data-fa-menu]')
            M = await pg.evaluate("""() => ({ open: !!document.querySelector('#fa-menu.on'), head: (document.querySelector('#fa-menu .fa-who') || {}).innerText || '',
                items: [...document.querySelectorAll('#fa-menu [data-fa-item]')].map((b) => ({ k: b.dataset.faItem, t: b.innerText.trim().split('\\n')[0], v: b.dataset.faView || '', h: b.getBoundingClientRect().height })),
                may: ROLE_VIEWS[role()] || [] })""")
            menus[who] = M
            if who in ('crew', 'foreman'):
                await shot(pg, 'menu_' + who)
            bad = [x['t'] for x in M['items'] if x['v'] and x['v'] not in M['may']]
            step(M['open'] and M['items'] and not bad, f'{who}: the menu opens with only pages they may open ({[x["t"] for x in M["items"]]}{", not allowed: " + str(bad) if bad else ""})')
            step(all(x['h'] >= 44 for x in M['items']), f'{who}: every menu row is 44px or taller')
            for it in M['items']:
                if it['k'] in ('signout',):
                    continue
                if not await pg.evaluate("() => !!document.querySelector('#fa-menu.on')"):
                    await tap(pg, '#fa-top [data-fa-menu]')
                await tap(pg, f'#fa-menu [data-fa-item="{it["k"]}"]')
                s = await pg.evaluate(SCREEN)
                # Settings, Language, My Hours and Help are the frame's own screens (My Hours and Help since lane FA4: the
                # person's own week and the walkthrough's pages again); every other item hosts a platform page
                OWN = ('settings', 'language', 'hours', 'help')
                ok = (s['own'] == it['k']) if it['k'] in OWN else (s['host'] and bool(s['view']))
                step(ok and s['back'] and s['sideways'] <= 0, f'{who}: menu > {it["t"]} opens a page with Back ({s["own"] or s["view"]})')
                await tap(pg, '#fa-top [data-fa-back]')
        crew_n, fore_n = len(menus['crew']['items']), len(menus['foreman']['items'])
        step(crew_n < fore_n, f'menu: the crew see fewer items than the foreman ({crew_n} and {fore_n})')
        # Sign Out, last: it ends on the device's sign-in list and the frame is gone
        await sign_in(pg, 'u_alberto')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="signout"]')
        gone = await pg.evaluate("() => ({ signin: document.getElementById('signin').classList.contains('on'), fa: document.body.classList.contains('fa-on') })")
        step(gone['signin'] and not gone['fa'], f'menu > Sign Out opens the sign-in list and the frame steps aside ({gone})')
        # ---- 5. the three looks, chosen in Settings, kept over a reload
        await sign_in(pg, 'u_angel')
        for name, (ground, primary) in LOOKS.items():
            await tap(pg, '#fa-top [data-fa-menu]')
            await tap(pg, '#fa-menu [data-fa-item="settings"]')
            await tap(pg, f'#fa-settings [data-fa-look="{name}"]')
            await tap(pg, '#fa-bar [data-fa-tab="chats"]')
            got = await pg.evaluate("""() => { const g = document.getElementById('fa-page'), p = document.querySelector('#fa-bar [data-fa-tab=plus] .fa-plus'); return { g: g ? getComputedStyle(g).backgroundColor : '', p: p ? getComputedStyle(p).backgroundColor : '' }; }""")
            step(rgb_hex(got['g']) == ground and rgb_hex(got['p']) == primary, f'look {name}: the ground and the primary are {ground} and {primary} ({rgb_hex(got["g"])}, {rgb_hex(got["p"])})')
            if name != 'mono':
                await shot(pg, 'home_look_' + name)
        await saved(pg)
        await pg.reload()
        await booted(pg)
        got = await pg.evaluate("() => { const g = document.getElementById('fa-page'); return g ? getComputedStyle(g).backgroundColor : ''; }")
        step(rgb_hex(got) == LOOKS['blue'][0], f'look: the choice survives a reload ({rgb_hex(got)})')
        # back to the default for what follows
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="settings"]')
        await tap(pg, '#fa-settings [data-fa-look="mono"]')
        await tap(pg, '#fa-top [data-fa-back]')
        # ---- 6. no glyphs or emoji in anything the frame draws; one primary at most on its screens
        bad, many = [], []
        for uid in ('u_alberto', 'u_angel', 'u_alan'):
            await sign_in(pg, uid)
            for k in ('chats', 'projects'):
                await tap(pg, f'#fa-bar [data-fa-tab="{k}"]')
                D = await pg.evaluate(DRAWN)
                bad += GLYPH.findall(D['txt'])
                len(D['prim']) > 1 and many.append((uid, k, D['prim']))
            await tap(pg, '#fa-top [data-fa-menu]')
            D = await pg.evaluate(DRAWN)
            bad += GLYPH.findall(D['txt'])
            await tap(pg, '#fa-menu [data-fa-item="settings"]')
            D = await pg.evaluate(DRAWN)
            bad += GLYPH.findall(D['txt'])
            len(D['prim']) > 1 and many.append((uid, 'settings', D['prim']))
            await tap(pg, '#fa-top [data-fa-back]')
        step(not bad, f'no emoji or glyph icon characters in the frame {sorted(set(bad)) or ""}'.strip())
        step(not many, f'one primary at most on each of the frame\'s screens {many or ""}'.strip())
        # ---- 7. Spanish: a field person whose language is Spanish reads the frame in Spanish
        await sign_in(pg, 'u_alberto')
        en = await pg.evaluate("() => [...document.querySelectorAll('#fa-bar [data-fa-tab]')].map((b) => b.innerText.trim()).filter(Boolean)")
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_alberto').lang = 'es'; save(); }")
        await sign_in(pg, 'u_alberto')
        await pg.wait_for_timeout(300)
        es = await pg.evaluate("() => ({ bar: [...document.querySelectorAll('#fa-bar [data-fa-tab]')].map((b) => b.innerText.trim()).filter(Boolean), title: (document.querySelector('#fa-top .fa-title') || {}).innerText || '', asst: ((document.querySelector('#fa-home [data-fa-row=asst] .fa-rt') || {}).innerText || '') })")
        await tap(pg, '#fa-top [data-fa-menu]')
        es['menu'] = await pg.evaluate("() => [...document.querySelectorAll('#fa-menu [data-fa-item]')].map((b) => b.innerText.trim().split('\\n')[0])")
        changed = [a for a, b2 in zip(en, es['bar']) if a != b2]
        step(len(changed) >= 3 and es['asst'] != 'My Assistant' and 'Settings' not in es['menu'] and 'My Hours' not in es['menu'],
             f'Spanish: the bar, the assistant row and the menu read in Spanish ({es})')
        await shot(pg, 'home_crew_es')
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_alberto').lang = 'en'; save(); }")
        # ---- 8. the way out: Use the Full Platform brings the platform's own bar back, and it stays off
        await sign_in(pg, 'u_alan')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="settings"]')
        await pg.evaluate("() => { document.getElementById('toast').innerText = ''; }")
        await tap(pg, '#fa-settings [data-fa-look="mono"]')
        t = await pg.evaluate("() => document.getElementById('toast').innerText")
        step(not t.strip(), f'look: tapping the look already chosen shows no toast ({t!r})')
        D = await pg.evaluate(DRAWN)
        step(len(D['prim']) <= 1 and 'Use the Full Platform' not in D['prim'], f'Settings: Use the Full Platform is not a primary button ({D["prim"]})')
        await tap(pg, '#fa-settings [data-fa-leave]')
        try:
            await pg.wait_for_function("() => !document.body.classList.contains('fa-on') && !document.querySelector('#fa-top')", timeout=5000)
        except Exception:
            pass
        off = await pg.evaluate(OFF_JS)
        t = await pg.evaluate("() => document.getElementById('toast').innerText")
        step(off['bar'] == OFF['u_alan'][0] and not off['fa'] and 'full platform' in t, f'Use the Full Platform: the frame is gone and the platform\'s bar is back, with a toast ({off}, {t!r})')
        await pg.reload()
        await booted(pg)
        off = await pg.evaluate(OFF_JS)
        step(off['bar'] == OFF['u_alan'][0] and not off['fa'], f'Use the Full Platform: still off after a reload ({off})')
        await pg.goto(http_url() + '?field=1')
        await booted(pg)
        on = await pg.evaluate("() => ({ fa: document.body.classList.contains('fa-on'), own: !!document.querySelector('#fa-home'), url: location.search })")
        step(on['fa'] and on['own'] and 'field' not in on['url'], f'field=1 turns it on again, and the link\'s word leaves the address ({on})')
        await pg.goto(http_url() + '?field=0')
        await booted(pg)
        off = await pg.evaluate(OFF_JS)
        k = await pg.evaluate("() => { try { return localStorage.getItem('sd.fieldapp'); } catch (e) { return 'x'; } }")
        step(not off['fa'] and k is None and off['bar'] == OFF['u_alan'][0], f'field=0 in the link turns it off ({off}, stored {k!r})')
        # ---- page errors during the walk
        step(not errs, f'no page errors during the walk {errs[:3] or ""}'.strip())
        await b.close()
    bad = [m for ok, m in results if not ok]
    if bad:
        print('\nFAILED STEPS:')
        for m in bad:
            print('FAIL ' + m)
    print('ALL PASS' if not bad else f'{len(bad)} FAILED', f'({len(results)} steps)')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
