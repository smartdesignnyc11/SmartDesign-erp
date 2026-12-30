"""The field app's chat screen (lane FA2, docs/FIELD_APP.md pages 2, 3, 4, 5b, 12), walked as the person at 390x844.

Crew (Alberto), foreman (Angel) and PM (Alan) open a chat in the frame, write, read, hold a message, make a task from
it, assign it, follow up, see who read it, tag with @, write with no signal, and the foreman's Today agrees with his To
Do. Signing in and turning the switch on are done by script (as the person's own setting would); every other step is a
tap, a typed key or a read of the screen. The app's functions are read only to know what the screen must show.
One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_chat_walk.py
    FC_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

SHOTS = os.environ.get('FC_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
GLYPH = re.compile('[\u2190-\u21ff\u2700-\u27bf\u2600-\u26ff\u25a0-\u25ff\u203a\u2039\u00d7\u2713\u2714\u2715\u2716\U0001F300-\U0001FAFF]')
JOB = 'job:p121'
JOB_NAME = '121 State Street'
# the platform's chat with the switch off, as master drew it before this lane (98ade87): the foreman's Site Leads group
OFF_MASTER = {'head': 'Site Leads', 'sub': 'You, Alan, Chen Biron', 'controls': ['msg-plus', 'chat-text', 'msg-voice'], 'lines': 2,
              'sheet': ['Done', 'Good', 'On It', 'Question', 'Reply', 'Make a Task', 'Copy', 'Cancel']}
OFF_JS = """() => { const vis = (e) => !!e && e.getClientRects().length > 0;
 return { head: ((document.querySelector('#msg-head .msg-ttl b') || {}).innerText || ''), sub: ((document.querySelector('#msg-head .msg-sub') || {}).innerText || ''),
  controls: [...document.querySelectorAll('#v-chat .chat-compose button, #v-chat .chat-compose textarea, #v-chat .chat-compose label')].filter(vis).map(e => e.id || e.getAttribute('aria-label')),
  lines: document.querySelectorAll('#chat-list .cm[data-mid]').length, fa: !!document.querySelector('#fa-top, #fa-page, #fa-bar, #fc-sheet, #fc-list') } }"""
LOOKS = {'mono': '#f4f4f2', 'paper': '#f4f1ea', 'blue': '#f4f5f7'}
# the platform's task cards with the switch off, on master (98ade87): one task offered to the crew, one given to him,
# one offered to the foreman. The crew's Clock and the foreman's Today must draw the same (an offer once, with Accept
# and no Done; Put on You counts only what is theirs).
# captured from master by: SD_DIST=<master build> python3 field_chat_walk.py --capture-off
OFF_TASKS_MASTER = {'crew': {'mine': ['Sweep the stair hall +Done'], 'mineHead': 'Put on You 1 open', 'offers': ['Bring the ladder to the third floor +Accept'], 'offersHead': 'Offered to You 1', 'ladder': 1, 'drain': 0},
                    'foreman': {'mine': ['Morning huddle — 121 State Street +Done', 'Bring the ladder to the third floor +Done', 'Morning huddle — 206 Lenox +Done'], 'mineHead': 'PUT ON YOU 3 open', 'offers': ['Check the cellar drain +Accept'], 'offersHead': 'Offered to You 1', 'ladder': 1, 'drain': 1}}
TASKS_SETUP = """() => {
  const mk = (who, f) => { signIn(who); return crCreateTask(Object.assign({ for: 'p:p121', due: today() }, f)); };
  mk('u_angel', { title: 'Bring the ladder to the third floor', assignee: 'Alberto' });
  mk('u_angel', { title: 'Sweep the stair hall', assignee: 'Alberto', handoff: false });
  mk('u_alan', { title: 'Check the cellar drain', assignee: 'Angel' });
  save(); return true; }"""
TASKS_JS = """() => { const v = document.querySelector('.view.on'); if (!v) return null;
  const rows = (sel) => [...v.querySelectorAll(sel)].map((r) => (r.querySelector('b') || r).innerText.trim() + (r.querySelector('[data-tkrowdone], [data-tdydone]') ? ' +Done' : '') + (r.querySelector('[data-tkoffacc]') ? ' +Accept' : ''));
  const head = (sel) => { const c = v.querySelector(sel); return c ? ((c.querySelector('.hd') || {}).innerText || '').replace(/\\s+/g, ' ').trim() : ''; };
  return { mine: rows('.tkr-mine [data-tkopen], .f-mine [data-tkopen]'), mineHead: head('.tkr-mine, .f-mine'),
    offers: rows('.tkr-offers [data-tkopen]'), offersHead: head('.tkr-offers'),
    ladder: (v.innerText.match(/Bring the ladder/g) || []).length, drain: (v.innerText.match(/Check the cellar drain/g) || []).length }; }"""

async def off_tasks(p):
    # a fresh app, the switch off: the crew's Clock and the foreman's Today as the platform draws them
    b, pg, errs = await open_app(p, phone=True)
    await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} }")
    await pg.evaluate(TASKS_SETUP)
    await sign_in(pg, 'u_alberto')
    await pg.evaluate("() => { view = 'time'; render(); }")
    await pg.wait_for_timeout(300)
    crew = await pg.evaluate(TASKS_JS)
    await sign_in(pg, 'u_angel')
    await pg.evaluate("() => { view = 'ftoday'; render(); }")
    await pg.wait_for_timeout(300)
    fore = await pg.evaluate(TASKS_JS)
    await b.close()
    return {'crew': crew, 'foreman': fore}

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
        await L.tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(250)
    return True

async def tap_backdrop(pg):
    # the backdrop just above the sheet, where a thumb finds it (with seven options the sheet covers the middle of the screen)
    pt = await pg.evaluate("""() => { const s = document.querySelector('#fc-sheet .fc-sheet'); if (!s) return null; const top = s.getBoundingClientRect().top;
        for (const [x, y] of [[40, top - 24], [350, top - 24], [195, top - 40], [40, 110]]) { if (y < 4) continue; const e = document.elementFromPoint(x, y); if (e && e.matches('[data-fc-sheetx]')) return [x, y]; } return null; }""")
    if not pt:
        print('  (no backdrop to tap above the sheet)', flush=True)
        return False
    await pg.touchscreen.tap(pt[0], pt[1])
    await pg.wait_for_timeout(250)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

# what is on the screen: the frame's own screen, the header's words, sideways scroll
SCREEN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const own = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  const se = document.scrollingElement, pg = document.getElementById('fa-page'), l = document.getElementById('fc-list');
  const top = document.getElementById('fa-top');
  return { own: own ? own.dataset.faScreen : '', top: top && vis(top) ? top.innerText : '', back: vis(document.querySelector('#fa-top [data-fa-back]')),
    page: pg && vis(pg) ? pg.innerText : '', platformHead: vis(document.querySelector('#msg-head')) || vis(document.querySelector('header.topbar')),
    bar: vis(document.getElementById('fa-bar')),
    sideways: Math.max(se.scrollWidth - se.clientWidth, pg && vis(pg) ? pg.scrollWidth - pg.clientWidth : 0, l ? l.scrollWidth - l.clientWidth : 0),
    ground: pg ? getComputedStyle(pg).backgroundColor : '' };
}"""
LIST = "() => (document.getElementById('fc-list') || {}).innerText || ''"
SHEET = """() => { const s = document.getElementById('fc-sheet'); return s && s.getClientRects().length ? [...s.querySelectorAll('button, [data-fc-createk], .fc-sbt')].map((b) => b.innerText.trim()).filter(Boolean).join(' | ') : ''; }"""

async def badge(pg):
    return await pg.evaluate("() => +((document.querySelector('#fa-bar [data-fa-tab=todo] .fa-n') || {}).innerText || 0)")

async def home(pg):
    # Home by the bar (or Back from a chat)
    if await pg.locator('#fa-top [data-fa-back]').count() and await pg.locator('#fc-chat, #fc-info, #fc-read').count():
        await tap(pg, '#fa-top [data-fa-back]')
    if await pg.locator('#fa-bar [data-fa-tab="chats"]').is_visible():
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')

async def open_chat(pg, key):
    await home(pg)
    ok = await tap(pg, f'#fa-home [data-fa-thread="{key}"]')
    await pg.wait_for_timeout(200)
    return ok

async def send(pg, text):
    try:
        await pg.locator('#fc-text').tap(timeout=3000)
    except Exception:
        print('  (no message box to type in)', flush=True)
        return
    await pg.keyboard.type(text)
    await tap(pg, '[data-fc-send]')
    await pg.wait_for_timeout(250)

async def line_mid(pg, text):
    return await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].reverse().find((x) => x.innerText.includes(t)); return r ? r.dataset.mid : ''; }", text)

async def todo_text(pg):
    await home(pg)
    await tap(pg, '#fa-bar [data-fa-tab="todo"]')
    return await pg.evaluate("() => (document.getElementById('fa-todo') || document.querySelector('.view.on') || {}).innerText || ''")

async def long_press(pg, cdp, sel):
    # a finger held on the line for 0.7 s, then lifted as a finger lifts (no touch-cancel)
    box = await pg.locator(sel).first.bounding_box()
    if not box:
        return False
    x, y = box['x'] + min(40, box['width'] / 2), box['y'] + box['height'] / 2
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    await pg.wait_for_timeout(700)
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    await pg.wait_for_timeout(500)
    return True

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        ctx = pg.context
        cdp = await ctx.new_cdp_session(pg)
        # ---- 0. the switch off: the platform's chat is what master drew
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} }")
        await sign_in(pg, 'u_angel')
        await pg.locator('.tabbar button, .mtabs button', has_text='Messages').first.tap()
        await pg.wait_for_timeout(300)
        await tap(pg, '[data-msgopen="dm:th_seed_leads"]')
        off = await pg.evaluate(OFF_JS)
        await pg.evaluate("() => { const l = document.querySelector('#chat-list .cm[data-mid]'); l && l.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true})); }")
        await pg.wait_for_timeout(200)
        off['sheet'] = await pg.evaluate("() => [...document.querySelectorAll('#msg-sheet button')].map(b => b.innerText.trim()).filter(Boolean)")
        await pg.evaluate("() => document.getElementById('msg-sheet')?.remove()")
        fa = off.pop('fa')
        step(off == OFF_MASTER and not fa, f'switch off: the platform\'s chat is unchanged from master ({off}, frame {fa})')
        ot = await off_tasks(p)
        step(OFF_TASKS_MASTER is not None and ot['crew'] == OFF_TASKS_MASTER['crew'], f'switch off: the crew\'s Clock draws Put on You and Offered to You as master did ({ot["crew"]})')
        step(OFF_TASKS_MASTER is not None and ot['foreman'] == OFF_TASKS_MASTER['foreman'], f'switch off: the foreman\'s Today draws Put on You and Offered to You as master did ({ot["foreman"]})')
        # ---- the switch on
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")

        # ---- 1. crew: the chat opens in the frame, one header, the name once, no sideways scroll; a line sent and seen
        await sign_in(pg, 'u_alberto')
        await open_chat(pg, JOB)
        s = await pg.evaluate(SCREEN)
        step(s['own'] == 'chat' and s['back'], f'crew: a chat opens on the field app\'s own chat screen, with Back ({s["own"]}, back {s["back"]})')
        step(not s['platformHead'], 'crew: one header: the platform\'s chat header and top bar are not on the screen')
        n = (s['top'] + '\n' + s['page']).count(JOB_NAME)
        step(n == 1, f'crew: the chat\'s name shows once ({n} times)')
        step('Team' in s['top'] and 'tap for info' in s['top'], f'crew: the header says what the chat belongs to and that a tap opens it ({s["top"]!r})')
        step(not s['bar'], 'crew: the chat screen has its composer, not the five-item bar')
        step(s['sideways'] <= 0, f'crew: the chat does not scroll sideways ({s["sideways"]}px)')
        comp = await pg.evaluate("() => ['[data-fc-plus]', '#fc-text', '[data-fc-send]'].map((q) => { const e = document.querySelector(q); return e ? Math.round(Math.min(e.getBoundingClientRect().height, e.getBoundingClientRect().width)) : 0; })")
        step(all(x >= 44 for x in comp), f'crew: the composer has the plus, the box and Send, each at least 44 px ({comp})')
        crew_line = 'We are short two boxes of 3-inch screws for tomorrow'
        await send(pg, crew_line)
        seen = await pg.evaluate(LIST)
        step(crew_line in seen, 'crew: the line typed and sent is in the chat')
        st = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm.me')].find((x) => x.innerText.includes(t)); return r ? (r.querySelector('.fc-st') || {}).innerText || '' : ''; }", crew_line)
        step(st in ('Sent', 'Delivered'), f'crew: my line says Sent ({st!r})')
        await shot(pg, 'chat_crew_mono')

        # ---- 2. the foreman sees it unread on Home with the right count, opens it, and the count clears
        await sign_in(pg, 'u_angel')
        want = await pg.evaluate("k => { const u = msgMe(), T = msgThread(k, u); return T ? msgUnread(T, u).n : -1; }", JOB)
        got = await pg.evaluate("k => +((document.querySelector(`#fa-home [data-fa-thread='${k}'] .fa-n`) || {}).innerText || 0)", JOB)
        step(want >= 1 and got == want, f'foreman: Home shows the job chat unread with the platform\'s count ({got}, msgUnread {want})')
        await open_chat(pg, JOB)
        step(crew_line in await pg.evaluate(LIST), 'foreman: he reads the crew\'s line in the chat')
        # the line carries its writer's name, not the name of whoever used the phone before (the stale-name class)
        who = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm.them')].find((x) => x.innerText.includes(t)); return r ? r.innerText.split('\\n')[0] : ''; }", crew_line)
        step(who == 'Alberto', f'foreman: the crew\'s line is signed by the crew member who wrote it ({who!r})')
        await home(pg)
        got = await pg.evaluate("k => +((document.querySelector(`#fa-home [data-fa-thread='${k}'] .fa-n`) || {}).innerText || 0)", JOB)
        step(got == 0, f'foreman: after reading, the chat\'s count is gone ({got})')

        # ---- 3. the actions sheet, by the button and by a long press that ends with a normal lift
        await open_chat(pg, JOB)
        mid = await line_mid(pg, crew_line)
        await tap(pg, f'[data-fc-more="{mid}"]')
        await pg.wait_for_timeout(400)
        sh = await pg.evaluate(SHEET)
        step('Make a Task' in sh and 'Assign to Someone' in sh and 'Reply' in sh, f'foreman: the button beside a line opens its actions ({sh})')
        step('Flag' in sh and 'Create' not in sh, 'foreman: Flag is there for him; Create is not (he may make no RFQ or change order)')
        await shot(pg, 'actions_foreman')
        await tap_backdrop(pg)
        step(not await pg.evaluate(SHEET), 'foreman: a tap on the backdrop closes the sheet')
        await long_press(pg, cdp, f'#fc-list .cm[data-mid="{mid}"] .msg-bub')
        sh = await pg.evaluate(SHEET)
        step('Make a Task' in sh, f'foreman: a long press ended by lifting the finger opens the sheet and it stays open ({sh[:60]!r})')
        await pg.wait_for_timeout(600)
        step(bool(await pg.evaluate(SHEET)), 'foreman: the sheet is still open a second after the lift')

        # ---- 4. the foreman assigns a task from the crew's line to the crew member: his at once, in sight for both
        before_crew = await pg.evaluate("() => tkMineOpen('u_alberto').length")
        await tap(pg, '#fc-sheet [data-fc-act="assign"]')
        await tap(pg, '#fc-sheet [data-fc-assign="u_alberto"]')
        await pg.wait_for_timeout(300)
        toast = await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''")
        step('Alberto' in toast, f'foreman: the toast says who the task is for ({toast[:90]!r})')
        chip = await pg.evaluate("m => !!document.querySelector(`#fc-list .cm[data-mid='${m}'] [data-msgtaskopen]`)", mid)
        step(chip, 'foreman: the message keeps its link to the task (Open Task on the line)')
        td = await todo_text(pg)
        step('Assigned by You' in td and 'screws' in td, f'foreman: the task is on his To Do, marked as assigned by him ({td[:120]!r})')
        await sign_in(pg, 'u_alberto')
        n1 = await badge(pg)
        step(n1 == before_crew + 1, f'crew: the To Do badge rose by one ({before_crew} to {n1})')
        td = await todo_text(pg)
        step('screws' in td and 'Accept' not in td, f'crew: the task is on his To Do with nothing to accept ({td[:100]!r})')
        row = pg.locator('#fa-todo [data-tkopen]', has_text='screws').first
        try:
            await row.locator('[data-tkrowdone]').tap(timeout=3000)
        except Exception:
            print('  (could not tap Done)')
        await pg.wait_for_timeout(400)
        n2 = await badge(pg)
        td = await pg.evaluate("() => (document.getElementById('fa-todo') || {}).innerText || ''")
        step(n2 == before_crew and 'screws' not in td, f'crew: Done takes it off his To Do and the badge ({n2})')
        await sign_in(pg, 'u_angel')
        td = await todo_text(pg)
        step('screws' not in td, 'foreman: once it is done it leaves his Assigned by You too')

        # ---- 4b. up the chain it is an offer: the crew assigns a line to the foreman; Angel accepts it on his To Do
        await sign_in(pg, 'u_alberto')
        await open_chat(pg, JOB)
        up_line = 'The cellar pump keeps tripping the breaker'
        await send(pg, up_line)
        umid = await line_mid(pg, up_line)
        await tap(pg, f'[data-fc-more="{umid}"]')
        await tap(pg, '#fc-sheet [data-fc-act="assign"]')
        names = await pg.evaluate("() => [...document.querySelectorAll('#fc-sheet [data-fc-assign]')].map((b) => b.dataset.fcAssign)")
        await tap(pg, '#fc-sheet [data-fc-assign="u_angel"]')
        await pg.wait_for_timeout(300)
        toast = await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''")
        step('Offered to Angel' in toast, f'crew: assigning to the foreman offers it, and the toast says so ({toast[:90]!r})')
        await sign_in(pg, 'u_angel')
        own0 = await pg.evaluate("() => tkMineOpen('u_angel').length")
        n0 = await badge(pg)
        td = await todo_text(pg)
        off_rows = await pg.evaluate("() => [...document.querySelectorAll('#fa-todo .fa-offer')].map((r) => r.innerText)")
        step(any('cellar pump' in r and 'Accept' in r and 'Decline' in r and 'Done' not in r for r in off_rows), f'foreman: it is under Offered to You with Accept and Decline, no Done ({off_rows})')
        hs = await pg.evaluate("""() => { const t = document.getElementById('fa-todo'); const n = (sel) => +((t.querySelector(sel) || {}).innerText || 0);
          return { offers: n('[data-fa-offers-n]'), offerRows: t.querySelectorAll('.fa-offer').length, own: n('[data-fa-count]'), ownRows: t.querySelectorAll('[data-fa-count]') .length ? t.querySelector('[data-fa-count]').closest('.fa-todo-h').nextElementSibling.querySelectorAll('[data-tkopen]').length : 0 }; }""")
        step(hs['offers'] == hs['offerRows'] == 1 and hs['own'] == hs['ownRows'] == own0 and n0 == hs['offers'] + hs['own'], f'foreman: each section\'s count equals its rows, and the two sum to the badge ({hs}, badge {n0})')
        row = pg.locator('#fa-todo .fa-offer', has_text='cellar pump').first
        try:
            await row.locator('[data-tkoffacc]').tap(timeout=3000)
        except Exception:
            print('  (could not tap Accept)')
        await pg.wait_for_timeout(400)
        await todo_text(pg)
        mine_now = await pg.evaluate("() => [...document.querySelectorAll('#fa-todo [data-fa-count]')].length ? document.querySelector('#fa-todo [data-fa-count]').closest('.fa-todo-h').nextElementSibling.innerText : ''")
        step('cellar pump' in mine_now and not await pg.locator('#fa-todo .fa-offer').count() and await badge(pg) == n0, f'foreman: Accept moves it into Put on You; the badge stays {n0}')
        # down the chain, at once: the foreman's pick of the crew was proven above; the crew's list names no client
        staff = await pg.evaluate("L => L.every((id) => { const x = msgUser(id); return x && !msgIsClient(x) && tkRankOf(x) > 0; })", names)
        step(names and staff and 'u_alberto' not in names, f'crew: Assign to Someone lists only the firm\'s other people ({names})')

        # ---- 4c. a client thread: the PM's Assign to Someone names nobody from the client
        await sign_in(pg, 'u_alan')
        await open_chat(pg, 'client:p121')
        c_line = 'Confirming the tile delivery for Monday'
        await send(pg, c_line)
        cmid = await line_mid(pg, c_line)
        clients = await pg.evaluate("k => fcPeople(msgThread(k)).filter((x) => msgIsClient(x)).map((x) => x.id)", 'client:p121')
        await tap(pg, f'[data-fc-more="{cmid}"]')
        has_assign = await pg.locator('#fc-sheet [data-fc-act="assign"]').count()
        if has_assign:
            await tap(pg, '#fc-sheet [data-fc-act="assign"]')
        listed = await pg.evaluate("() => [...document.querySelectorAll('#fc-sheet [data-fc-assign]')].map((b) => b.dataset.fcAssign)")
        step(clients and not any(c in listed for c in clients), f'PM: on the client\'s thread no client is offered a task (client people {clients}; Assign {"offered: " + str(listed) if has_assign else "not offered, as nobody else on the thread is staff"})')
        await tap_backdrop(pg)
        await sign_in(pg, 'u_angel')

        # ---- 5. Follow Up: a dated task for the person who presses it, to follow up with someone outside the chat
        # (Alan 12-17: "a task to follow up with a vendor, sub, inspector"; who first, then the day. The full walk of
        # Follow Up, Remind Me and Calendar Event is field_hold_walk.py)
        await open_chat(pg, JOB)
        f_line = 'Inspector comes Friday at 10, keep the east wall open'
        await send(pg, f_line)
        fmid = await line_mid(pg, f_line)
        await tap(pg, f'[data-fc-more="{fmid}"]')
        await tap(pg, '#fc-sheet [data-fc-act="follow"]')
        due = await pg.evaluate("() => fmt(iso(addDays(parse(today()), 1)))")
        with_who = await pg.evaluate("() => (document.querySelector('#fc-sheet [data-fc-fwho]') || {dataset: {}}).dataset.fcFwho || ''")
        await tap(pg, '#fc-sheet [data-fc-fwho]')
        await tap(pg, '#fc-sheet [data-fc-follow]')
        td = await todo_text(pg)
        step(bool(with_who) and f'Follow up with {with_who}' in td and 'Inspector comes Friday' in td and due in td, f'foreman: Follow Up made a task for him due tomorrow ({due}) on his To Do, naming who it is with ({with_who})')

        # ---- 6. Who Read It: the sender sees who read and when; a crew member does not on someone else's line
        await open_chat(pg, JOB)
        await tap(pg, f'[data-fc-more="{fmid}"]')
        await tap(pg, '#fc-sheet [data-fc-act="read"]')
        rd = await pg.evaluate("() => (document.querySelector('[data-fc-readby]') || {}).innerText || ''")
        nr = await pg.evaluate("() => (document.querySelector('[data-fc-notread]') || {}).innerText || ''")
        step('Alberto' in nr and 'Alberto' not in rd, f'foreman: Who Read It lists Alberto as not read yet ({nr[:60]!r})')
        await sign_in(pg, 'u_alberto')
        await open_chat(pg, JOB)
        step(f_line in await pg.evaluate(LIST), 'crew: he reads the foreman\'s line')
        fm = await line_mid(pg, f_line)
        await tap(pg, f'[data-fc-more="{fm}"]')
        sh = await pg.evaluate(SHEET)
        step(sh and 'Who Read It' not in sh, f'crew: Who Read It is not offered on someone else\'s message ({sh})')
        step('Create' not in sh and 'Flag' not in sh, 'crew: no Create and no Flag for the crew')
        await tap_backdrop(pg)
        await sign_in(pg, 'u_angel')
        await open_chat(pg, JOB)
        st = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm.me')].find((x) => x.innerText.includes(t)); return r ? (r.querySelector('.fc-st') || {}).innerText || '' : ''; }", f_line)
        step(st.startswith('Read by 1 of'), f'foreman: his line says who has read it ({st!r})')
        await tap(pg, f'[data-fc-more="{fmid}"]')
        await tap(pg, '#fc-sheet [data-fc-act="read"]')
        rd = await pg.evaluate("() => (document.querySelector('[data-fc-readby]') || {}).innerText || ''")
        step('Alberto' in rd and re.search(r'\d{1,2}:\d{2} (AM|PM)', rd), f'foreman: Who Read It shows Alberto read it, and when ({rd!r})')
        nudge = await pg.locator('[data-fc-nudge]').count()
        await shot(pg, 'who_read_it')
        if nudge:
            nots = await pg.evaluate("k => { const T = msgThread(k), m = T.all().find((x) => x.text === 'Inspector comes Friday at 10, keep the east wall open'); return fcReaders(T, m).not.map((x) => x.u.id).sort(); }", JOB)
            await tap(pg, '[data-fc-nudge]')
            # the toast can be overtaken by another; what proves it is the line the nudge posted, tagging each non-reader
            tagged = await pg.evaluate("k => { const m = msgThread(k).all().filter((x) => /please read this/.test(x.text || '')).pop(); return m ? (m.mentions || []).slice().sort() : []; }", JOB)
            step(nots and tagged == nots, f'foreman: Nudge tells the people who have not read it, by a line that tags each of them ({tagged})')
            page = (await pg.evaluate(SCREEN))['page']
            step(not await pg.locator('[data-fc-nudge]').count() and 'Nudged' in page, f'foreman: one nudge per message: after it, Who Read It says Nudged and offers no second one ({page[-80:]!r})')
        else:
            step(False, 'foreman: Nudge is offered for the people who have not read it')
            step(False, 'foreman: one nudge per message (not run: no Nudge)')
        await tap(pg, '#fa-top [data-fa-back]')

        # ---- 7. tagging: @ lists the chat's people; a letter narrows by first name; Everyone for the foreman only
        await open_chat(pg, JOB)
        people = await pg.evaluate("k => fcPeople(msgThread(k)).filter((x) => x.id !== msgMe().id).map((x) => msgFirst(x.name))", JOB)
        await pg.locator('#fc-text').tap()
        await pg.keyboard.type('@')
        await pg.wait_for_timeout(200)
        at = await pg.evaluate("() => [...document.querySelectorAll('#fc-at [data-fc-tag]')].map((b) => b.dataset.fcTag)")
        step(people and sorted(x for x in at if x != 'Everyone') == sorted(people), f'foreman: @ lists the people in this chat ({at})')
        step('Everyone' in at, 'foreman: Everyone is offered to the foreman')
        await shot(pg, 'mention_list')
        await pg.keyboard.type('A')
        await pg.wait_for_timeout(200)
        at = await pg.evaluate("() => [...document.querySelectorAll('#fc-at [data-fc-tag]')].map((b) => b.dataset.fcTag)")
        step(at and all(x.startswith('A') for x in at) and len(at) == len([x for x in people if x.startswith('A')]), f'foreman: @A narrows to first names starting with A ({at})')
        await tap(pg, '#fc-at [data-fc-tag="Alberto"]')
        v = await pg.evaluate("() => document.getElementById('fc-text').value")
        step(v == '@Alberto ', f'foreman: picking a name puts the tag in the box ({v!r})')
        await pg.keyboard.type('please bring the screws')
        await tap(pg, '[data-fc-send]')
        tagged = await pg.evaluate("k => { const T = msgThread(k); const m = T.all().filter((x) => /bring the screws/.test(x.text || '')).pop(); return m ? (m.mentions || []) : []; }", JOB)
        step('u_alberto' in tagged, f'foreman: the tagged line names Alberto for the mention handling ({tagged})')
        # first name only: in the Site Leads group, @B does not find Chen Biron, @C does
        await open_chat(pg, 'dm:th_seed_leads')
        await pg.locator('#fc-text').tap()
        await pg.keyboard.type('@B')
        await pg.wait_for_timeout(200)
        b_at = await pg.evaluate("() => [...document.querySelectorAll('#fc-at [data-fc-tag]')].map((b) => b.dataset.fcTag)")
        await pg.keyboard.press('Backspace')
        await pg.keyboard.type('C')
        await pg.wait_for_timeout(200)
        c_at = await pg.evaluate("() => [...document.querySelectorAll('#fc-at [data-fc-tag]')].map((b) => b.dataset.fcTag)")
        step(b_at == [] and c_at == ['Chen'], f'foreman: letters match first names only (@B {b_at}, @C {c_at})')
        await pg.evaluate("() => { const t = document.getElementById('fc-text'); t.value = ''; t.dispatchEvent(new Event('input', {bubbles: true})); }")
        await sign_in(pg, 'u_alberto')
        await open_chat(pg, JOB)
        await pg.locator('#fc-text').tap()
        await pg.keyboard.type('@')
        await pg.wait_for_timeout(200)
        at = await pg.evaluate("() => [...document.querySelectorAll('#fc-at [data-fc-tag]')].map((b) => b.dataset.fcTag)")
        step(at and 'Everyone' not in at, f'crew: @ lists people but not Everyone ({at})')
        await pg.evaluate("() => { const t = document.getElementById('fc-text'); t.value = ''; t.dispatchEvent(new Event('input', {bubbles: true})); }")

        # ---- 8. a crew member sees no money: the PM writes an order number and a price in the job chat
        await sign_in(pg, 'u_alan')
        await open_chat(pg, JOB)
        po = await pg.evaluate("() => { const p = (DB.pos || []).find((x) => x.projectId === 'p121' && x.number); return p ? p.number : ''; }")
        step(bool(po), f'PM: the job has a purchase order to write about ({po or "none: the money check below proves nothing"})')
        await send(pg, f'{po} for the joist hangers is placed')
        await send(pg, 'The extra framing comes to $4,500 on the change order')
        pm_list = await pg.evaluate(LIST)
        step(MONEY.search(pm_list) is not None, 'PM: the PM reads the amounts in his own chat')
        await tap(pg, '.fc-more', 0)
        sh = await pg.evaluate(SHEET)
        step('Who Read It' in sh, f'PM: Who Read It opens for a PM on someone else\'s message ({sh[:120]})')
        step('RFQ' in sh and 'Change Order' in sh, f'PM: Create offers RFQ and Change Order to the PM ({sh[:160]})')
        await shot(pg, 'actions_pm')
        await tap_backdrop(pg)
        await sign_in(pg, 'u_alberto')
        await open_chat(pg, JOB)
        cl = await pg.evaluate(LIST)
        step(MONEY.search(cl) is None and '4,500' not in cl, 'crew: no line or card in the chat shows money')
        step(bool(po) and po in cl, f'crew: he still reads the order line, without its amount ({po})')
        await shot(pg, 'chat_crew_no_money')

        # ---- 9. no signal: a line written offline says Waiting, then not, by itself
        await sign_in(pg, 'u_angel')
        await open_chat(pg, JOB)
        await ctx.set_offline(True)
        await pg.wait_for_timeout(300)
        o_line = 'Down in the cellar, no signal here'
        await send(pg, o_line)
        st = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm.me')].find((x) => x.innerText.includes(t)); return r ? (r.querySelector('.fc-st') || {}).innerText || '' : ''; }", o_line)
        step(st == 'Waiting', f'foreman: a line written with no signal says Waiting ({st!r})')
        await shot(pg, 'chat_offline')
        await ctx.set_offline(False)
        await pg.wait_for_timeout(1200)
        st = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm.me')].find((x) => x.innerText.includes(t)); return r ? (r.querySelector('.fc-st') || {}).innerText || '' : ''; }", o_line)
        step(st and st != 'Waiting', f'foreman: back online, the line no longer says Waiting, without a tap ({st!r})')

        # the browser is online but the sync still holds edits: the line says Waiting until they go
        await pg.evaluate("() => { window.__fcHeld = fcHeld; fcHeld = () => true; }")
        h_line = 'Pump is reset, testing it now'
        await send(pg, h_line)
        st = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm.me')].find((x) => x.innerText.includes(t)); return r ? (r.querySelector('.fc-st') || {}).innerText || '' : ''; }", h_line)
        on = await pg.evaluate("() => navigator.onLine")
        step(on and st == 'Waiting', f'foreman: online but with the sync still holding edits, the line says Waiting, not Sent ({st!r}, online {on})')
        await pg.evaluate("() => { fcHeld = window.__fcHeld; render(); }")

        # ---- 10. the plus in a chat and Info
        await tap(pg, '[data-fc-plus]')
        plus = await pg.evaluate("() => { const s = document.getElementById('fa-sheet'); return s && s.classList.contains('on') ? s.innerText : ''; }")
        step('Photos' in plus and 'Camera' in plus and JOB_NAME in plus, f'foreman: the plus opens Create for this chat\'s job, with Photos for the chat ({plus[:120]!r})')
        await shot(pg, 'plus_sheet')
        # the dark area above the sheet closes it. (The sheet has a fourth row in a chat since Meeting was added, so
        # the middle of the screen is a button: this tap landed on one and the steps after it failed, 12-18.)
        await pg.locator('#fa-sheet [data-fa-close]').tap(position={'x': 195, 'y': 60}, timeout=3000)
        await pg.wait_for_timeout(300)
        step(not await pg.evaluate("() => !!document.querySelector('#fa-sheet.on')"), 'foreman: a tap on the dark area above the sheet closes it')
        await tap(pg, '#fa-top [data-fc-info]')
        s = await pg.evaluate(SCREEN)
        want = await pg.evaluate("k => fcPeople(msgThread(k)).map((x) => x.name)", JOB)
        step(s['own'] == 'chat-info' and all(x in s['page'] for x in want), f'foreman: tapping the name opens Info with the people in the chat ({len(want)})')
        await shot(pg, 'info')
        await tap(pg, '#fa-top [data-fa-back]')
        s = await pg.evaluate(SCREEN)
        step(s['own'] == 'chat', f'foreman: Back from Info returns to the chat ({s["own"]})')

        # ---- 11. one count: the foreman's Today card and his To Do's own tasks (Put on You), not the badge (offers too)
        await todo_text(pg)
        n = await pg.evaluate("() => +((document.querySelector('#fa-todo [data-fa-count]') || {}).innerText || 0)")
        # the Clock tab is the field app's own page since 12-30; the platform's Today is opened in the frame to read its card
        await pg.evaluate("() => faOpenView('ftoday', 'Today')")
        await pg.wait_for_timeout(500)
        card = await pg.evaluate("() => { const c = document.querySelector('.view.on .f-mine'); return c ? { rows: c.querySelectorAll('[data-tkopen]').length, more: (c.innerText.match(/and (\\d+) more/) || [0, 0])[1] } : null; }")
        shown = (card['rows'] + int(card['more'])) if card else 0
        step(n >= 1 and n == shown, f'foreman: Today\'s Put on You shows the same number as his To Do\'s Put on You, and it is not empty ({shown} and {n})')

        # ---- 12. the three looks: the chat in each, no sideways scroll; no glyphs; one filled primary
        for lk, ground in LOOKS.items():
            await pg.evaluate("k => { const u = currentUser(); u.faLook = k; save(); render(); }", lk)
            await open_chat(pg, JOB)
            s = await pg.evaluate(SCREEN)
            step(rgb_hex(s['ground']) == ground and s['sideways'] <= 0 and (s['top'] + s['page']).count(JOB_NAME) == 1, f'look {lk}: the chat takes the look\'s colors, one name, no sideways scroll ({rgb_hex(s["ground"])}, {s["sideways"]}px)')
            if lk != 'mono':
                await shot(pg, f'chat_foreman_{lk}')
        await pg.evaluate("() => { const u = currentUser(); u.faLook = 'mono'; save(); render(); }")
        await open_chat(pg, JOB)
        await shot(pg, 'chat_foreman_mono')
        drawn = await pg.evaluate("() => [...document.querySelectorAll('#fa-top, #fa-page')].map((e) => e.innerText + ' ' + [...e.querySelectorAll('[aria-label]')].map((x) => x.getAttribute('aria-label')).join(' ')).join(' ')")
        g = GLYPH.findall(drawn)
        step(not g, f'chat: no glyph or emoji stands in for an icon {g or ""}'.strip())
        prim = await pg.evaluate("() => [...document.querySelectorAll('#fa-page .fc-send, #fa-page .fc-primary, #fa-page .btn.primary')].filter((b) => b.getClientRects().length).length")
        step(prim == 1, f'chat: one filled primary on the screen, Send ({prim})')
        step(not errs, f'no page errors {errs[:3] if errs else ""}'.strip())
        await b.close()
    bad = [m for ok, m in results if not ok]
    if stopped:
        print(f'the walk stopped early: {stopped}; the steps after it were not run')
    print(f'{len(bad)} FAILED ({len(results)} steps)' if bad else f'ALL PASS ({len(results)} steps)')
    raise SystemExit(1 if bad else 0)

stopped = ''
async def run():
    global stopped
    try:
        await main()
    except SystemExit:
        raise
    except Exception as e:
        stopped = str(e).split('\n')[0][:200]
        step(False, f'walk stopped: {stopped}')
        bad = [m for ok, m in results if not ok]
        print(f'{len(bad)} FAILED ({len(results)} steps)')
        raise SystemExit(1)

async def capture():
    async with async_playwright() as p:
        print(repr(await off_tasks(p)))

asyncio.run(capture() if '--capture-off' in sys.argv else run())
