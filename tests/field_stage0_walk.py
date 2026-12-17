"""Stage 0 walk for the field app (docs/FIELD_APP_STAGE0.md, docs/FIELD_APP_PLAN.md "What is already built").

The first check the field app is built against. It walks the seven pieces the plan says the platform already has, as
the people who use them, on a phone (390x844, touch): messages, a message into a task, the clock, Spanish, the daily
log, notifications, and saving with no signal. Signing in is a function call (signIn + render, as every suite does);
after that every step is a tap, a typed field or a read of what the screen shows. Outcomes are checked in the records
where the screen cannot show them (hours in a pay run, labor in job cost). A step that only works by calling an
internal function fails here and says so.

One PASS or FAIL line per step, with a short reason. A step that fails today fails here; nothing is skipped.

Fixture, not a step: the demo day (2026-09-03) already holds a closed shift for every crew member, so the clock walk
moves the firm's day to Friday 2026-09-04 (appSetDay, the call the Firm's Clock card makes) before the crew member
clocks in. The browser's clock is installed so the app's site-hours clock reads 7:34 AM at the start (on a pinned demo
day a wall-clock day runs through 07:30 to 17:30).

Run: python3 build.py && tests/slot.sh python3 field_stage0_walk.py      (about 4 minutes)
     SD_STAGE0_SHOTS=/some/dir   saves a picture of the screen at each failing step (outside the repo).
     --only messages,task,clock,spanish,log,notify,offline   runs some pieces (the clock piece runs before offline).
"""
import asyncio, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, URL, PHONE  # noqa: E402

SHOTS = os.environ.get('SD_STAGE0_SHOTS') or ''
SITE = {'latitude': 40.6907, 'longitude': -73.9929, 'accuracy': 15}      # 121 State Street (p121.project.geo)
AWAY = {'latitude': 40.7000, 'longitude': -73.9929, 'accuracy': 15}      # about a kilometre north of it
# a 24x24 PNG for the photo steps (invented, plain grey)
def _png(w=24, h=24, grey=150):
    import struct, zlib
    raw = b''.join(b'\x00' + bytes([grey, grey, grey]) * w for _ in range(h))
    ck = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ck(b'IDAT', zlib.compress(raw)) + ck(b'IEND', b'')
PNG = _png()
RES = []
CUR = {'piece': ''}


def step(name, ok, why=''):
    tag = 'PASS' if ok else 'FAIL'
    RES.append((CUR['piece'], name, ok, why))
    print(f"{tag} [{CUR['piece']}] {name}" + (f" — {why}" if why else ''), flush=True)
    return ok


def notrun(name, why):
    RES.append((CUR['piece'], name, None, why))
    print(f"NOT RUN [{CUR['piece']}] {name} — {why}", flush=True)


async def shot(pg, name):
    if not SHOTS: return
    os.makedirs(SHOTS, exist_ok=True)
    try: await pg.screenshot(path=os.path.join(SHOTS, re.sub(r'[^a-z0-9]+', '_', name.lower())[:60] + '.png'))
    except Exception: pass


async def fail(pg, name, why):
    step(name, False, why)
    await shot(pg, f"{CUR['piece']}_{name}")
    return False


async def sign_in(pg, uid):
    """The one function call allowed: who is holding the phone."""
    await pg.evaluate("u => { try { mbCloseModal && mbCloseModal(); } catch (e) {} signIn(u); render(); }", uid)
    await pg.wait_for_timeout(400)
    await close_menu(pg)


async def close_menu(pg):
    """The open menu closes with a tap on the dimmed page beside it."""
    if await pg.evaluate("() => !!document.querySelector('.rail.open')"):
        await pg.touchscreen.tap(PHONE['width'] - 40, PHONE['height'] // 2)
        await pg.wait_for_timeout(400)


async def text(pg, sel='body'):
    try: return await pg.locator(sel).first.inner_text(timeout=3000)
    except Exception: return ''


async def page_text(pg):
    """What the page shows, without a toast left over from the last person's taps."""
    return await pg.evaluate("() => { const t = document.getElementById('toast'); const keep = t ? t.textContent : null; if (t) t.textContent = ''; const s = document.body.innerText; if (t) t.textContent = keep; return s; }")


async def visible(pg, sel):
    try: return await pg.locator(sel).first.is_visible(timeout=1500)
    except Exception: return False


async def tap(pg, sel, wait=400):
    """A tap on what the selector names; once more if the screen redrew under the finger."""
    for i in range(2):
        try:
            loc = pg.locator(sel).locator('visible=true').first
            await loc.scroll_into_view_if_needed(timeout=5000)
            await loc.tap(timeout=5000)
            break
        except Exception:
            if i: raise
            await pg.wait_for_timeout(800)
    await pg.wait_for_timeout(wait)


async def tap_text(pg, words, scope='body', wait=400, exact=True):
    loc = pg.locator(scope).get_by_text(words, exact=exact).locator('visible=true').first
    await loc.scroll_into_view_if_needed(timeout=5000)
    await loc.tap(timeout=5000)
    await pg.wait_for_timeout(wait)


async def tab(pg, v):
    """The bottom bar, else the menu: the way a person reaches a page."""
    if await visible(pg, '[data-msgback]'): await tap(pg, '[data-msgback]', 400)   # a conversation is full screen
    if await visible(pg, f'[data-tab="{v}"]'):
        return await tap(pg, f'[data-tab="{v}"]', 600)
    sel = f'.mn-top[data-v="{v}"], [data-v="{v}"], [data-view="{v}"]'
    if not await pg.locator(sel).locator('visible=true').count() and await visible(pg, '#menu-btn'):
        await tap(pg, '#menu-btn', 500)
    # a page inside a group: open the groups one at a time until it shows
    for g in await pg.evaluate("() => [...document.querySelectorAll('[data-mnchev]')].filter(e => e.offsetParent).map(e => e.dataset.mnchev)"):
        if await pg.locator(sel).locator('visible=true').count(): break
        try: await pg.locator(f'[data-mnchev="{g}"]').first.tap(timeout=2000); await pg.wait_for_timeout(300)
        except Exception: pass
    loc = pg.locator(sel).locator('visible=true').first
    await loc.tap(timeout=5000)
    await pg.wait_for_timeout(600)


async def long_press(pg, sel):
    """A finger held on a line (the phone's way to the message actions). The hold ends in a touchcancel, as on a phone
    whose system takes a long press; a touchend from Chrome's emulation is followed by a synthetic click that lands on
    the sheet's backdrop and closes it at once (seen 12-17; whether a real iPhone does the same is not proven here).
    Returns whether the sheet was open while the finger was down."""
    el = pg.locator(sel).last
    await el.scroll_into_view_if_needed()
    bub = el.locator('.msg-bub').first
    box = await (bub if await bub.count() else el).bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    cdp = await pg.context.new_cdp_session(pg)
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    await pg.wait_for_timeout(800)
    held = await pg.evaluate("() => !!document.getElementById('msg-sheet')")
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchCancel', 'touchPoints': []})
    await pg.wait_for_timeout(400)
    return held


async def toasts(pg):
    return await pg.evaluate("() => [...document.querySelectorAll('.toast, #toast, .toasts > *')].map(e => e.innerText).join(' / ')")


async def modal_text(pg):
    return await text(pg, '#mbm') if await visible(pg, '#mbm') else ''


# ------------------------------------------------------------------------------------------------- 1. messages
async def open_job_chat(pg, pid):
    await tab(pg, 'chat')
    if not await visible(pg, f'[data-msgopen="job:{pid}"]') and await visible(pg, '[data-msgquiet]'):
        await tap(pg, '[data-msgquiet]')          # More Job Chats: quiet job threads are folded
    if not await visible(pg, f'[data-msgopen="job:{pid}"]'): return False
    await tap(pg, f'[data-msgopen="job:{pid}"]', 600)
    return await visible(pg, '#chat-text')


async def send_line(pg, words):
    await tap(pg, '#chat-text', 150)
    await pg.fill('#chat-text', words)
    await pg.wait_for_timeout(200)
    await tap(pg, '#chat-send', 700)
    return words in await text(pg, '#chat-list')


async def thread_keys(pg):
    """The conversations the list offers, read from the rows on the screen (job threads unfolded)."""
    await tab(pg, 'chat')
    if await visible(pg, '[data-msgquiet][aria-expanded="false"]'): await tap(pg, '[data-msgquiet]')   # it toggles
    return await pg.evaluate("() => [...document.querySelectorAll('[data-msgopen]')].filter(e => e.offsetParent).map(e => e.dataset.msgopen)")


async def piece_messages(pg, ctx):
    CUR['piece'] = '1 messages'
    T1 = 'Stage0: subfloor in the garden unit is down, ready for the inspector'
    await sign_in(pg, 'u_angel')
    ok = await open_job_chat(pg, 'p121')
    if not ok: return await fail(pg, 'foreman opens the 121 State job chat from Messages', 'no job chat row for 121 State')
    step('foreman opens the 121 State job chat from Messages', True, 'Messages > More Job Chats > 121 State Street (the job chat is folded under More Job Chats while it is empty)')
    step('foreman sends a text in the job chat', await send_line(pg, T1), 'the line shows in the thread after Send')
    # a photo: + > Photo or File, a picture from the phone
    before = await pg.locator('#chat-list img, #chat-list .msg-med').count()
    try:
        await tap(pg, '#msg-plus')
        async with pg.expect_file_chooser(timeout=5000) as fc:
            await tap_text(pg, 'Photo or File')
        ch = await fc.value
        await ch.set_files(files=[{'name': 'subfloor.png', 'mimeType': 'image/png', 'buffer': PNG}])
        await pg.wait_for_timeout(1500)
        if await visible(pg, '#chat-send') and await pg.locator('#chat-send').is_enabled():
            await tap(pg, '#chat-send', 1200)
        after = await pg.locator('#chat-list img, #chat-list .msg-med').count()
        step('foreman sends a photo in the job chat', after > before, f'photo lines in the thread {before} -> {after}')
    except Exception as e:
        await fail(pg, 'foreman sends a photo in the job chat', f'{type(e).__name__}: {str(e)[:120]}')
    # the crew member on the same job
    await sign_in(pg, 'u_alberto')
    await tab(pg, 'chat')
    if not await visible(pg, '[data-msgopen="job:p121"]') and await visible(pg, '[data-msgquiet]'): await tap(pg, '[data-msgquiet]')
    row = await text(pg, '[data-msgopen="job:p121"]') if await visible(pg, '[data-msgopen="job:p121"]') else ''
    step('crew member sees the job chat in his list with the new line', bool(re.search(r'subfloor in the garden|photo|\.png', row, re.I)), f'row reads "{row[:80]}"' if row else 'no row for 121 State in his list')
    ok = await open_job_chat(pg, 'p121')
    body = await text(pg, '#chat-list') if ok else ''
    step('crew member opens it and reads the text', T1 in body, '' if T1 in body else 'the line is not in his view of the thread')
    imgs = await pg.locator('#chat-list img').count() if ok else 0
    step('crew member sees the photo', imgs > 0, f'{imgs} image(s) in the thread')
    # a direct chat: Alberto to Angel
    T2 = 'Stage0 direct: Angel, do we have the joist hangers?'
    try:
        await tab(pg, 'chat')
        await tap(pg, '#msg-new', 600)
        await pg.fill('#msg-nq', 'Angel')
        await pg.wait_for_timeout(300)
        await pg.locator('#mbm label.msg-person', has_text='Angel').locator('visible=true').first.locator('input').check()
        await tap(pg, '#mbm-ok', 900)
        ok = await visible(pg, '#chat-text') and await send_line(pg, T2)
        step('crew member starts a direct chat with the foreman and sends', ok, 'New Message > Angel > Start Chat > Send')
    except Exception as e:
        await fail(pg, 'crew member starts a direct chat with the foreman and sends', f'{type(e).__name__}: {str(e)[:120]}')
    await sign_in(pg, 'u_angel')
    await tab(pg, 'chat')
    lst = await text(pg, 'body')
    step('foreman finds the direct chat at the top of his list', 'joist hangers' in lst, '' if 'joist hangers' in lst else 'not in his list')
    # a group: Angel, Alberto and Chen
    T3 = 'Stage0 group: hangers and the LVL arrive Tuesday'
    try:
        await tap(pg, '#msg-new', 600)
        for who in ('Alberto', 'Chen'):
            await pg.fill('#msg-nq', who); await pg.wait_for_timeout(250)
            await pg.locator('#mbm label.msg-person', has_text=who).locator('visible=true').first.locator('input').check()
        await pg.fill('#msg-nq', '')
        await pg.fill('#mbm [data-f="title"]', 'Stage0 Framing')
        await tap(pg, '#mbm-ok', 900)
        ok = await visible(pg, '#chat-text') and await send_line(pg, T3)
        step('foreman starts a group chat with a crew member and the coordinator', ok, 'New Message > Alberto, Chen > group name > Start Chat > Send')
    except Exception as e:
        await fail(pg, 'foreman starts a group chat with a crew member and the coordinator', f'{type(e).__name__}: {str(e)[:120]}')
    await sign_in(pg, 'u_chen')
    await tab(pg, 'chat')
    lst = await text(pg, 'body')
    step('coordinator finds the group chat in her list', 'Stage0 Framing' in lst or 'LVL arrive' in lst, '' if ('Stage0 Framing' in lst or 'LVL' in lst) else 'not in her list')
    # the field sees only its own jobs
    await sign_in(pg, 'u_alberto')
    keys = await thread_keys(pg)
    jobs = sorted({k.split(':', 1)[1] for k in keys if k.startswith(('job:', 'client:'))})
    mine = await pg.evaluate("() => DB.projects.filter(p => (p.team || []).includes('u_alberto')).map(p => p.id).sort()")
    clientk = [k for k in keys if k.startswith('client:')]
    step('crew member lists only his own jobs\' chats', set(jobs) <= set(mine) and not clientk, f'jobs listed {jobs}, his jobs {mine}, client threads {clientk}')
    step('every job he is on has a chat he can reach', set(mine) <= set(jobs), f'missing {sorted(set(mine) - set(jobs))}' if not set(mine) <= set(jobs) else 'all reachable')
    await sign_in(pg, 'u_angel')
    keys = await thread_keys(pg)
    jobs = sorted({k.split(':', 1)[1] for k in keys if k.startswith('job:')})
    tasks206 = await pg.evaluate("() => (DB.projects.find(p => p.id === 'p206') || {actions: []}).actions.filter(a => /angel/i.test(a.assignee || '')).length")
    step('foreman lists only his own jobs\' chats', jobs == ['p121'], f'jobs listed {jobs}; he also holds {tasks206} task(s) on 206 Lenox, whose team does not include him, so he has no chat there')


# ------------------------------------------------------------------------------------------------- 2. message into a task
async def piece_task(pg, ctx):
    CUR['piece'] = '2 task'
    T = 'Stage0 task: order 40 joist hangers for the 3rd floor'
    await sign_in(pg, 'u_angel')
    if not await open_job_chat(pg, 'p121'):
        return await fail(pg, 'foreman opens the job chat', 'no job chat')
    await send_line(pg, T)
    sel = f'#chat-list .cm[data-mid]:has-text("joist hangers for the 3rd floor")'
    await long_press(pg, sel)
    if not await visible(pg, '#msg-sheet [data-msgtask]'):
        return await fail(pg, 'a long press on the line offers Make a Task', 'no message sheet after a held press')
    step('a long press on the line offers Make a Task', True, 'Reply, Make a Task, Copy')
    await tap(pg, '#msg-sheet [data-msgtask]', 900)
    m = await modal_text(pg)
    if m and await visible(pg, '#mbm-ok'):      # the duplicate guard can ask first
        await tap(pg, '#mbm-ok', 900)
    made = await pg.evaluate("""() => { const p = DB.projects.find(x => x.id === 'p121'); const m = (p.chat || []).find(x => /joist hangers for the 3rd/.test(x.text || ''));
        if (!m || !m.taskId) return null; const a = (p.actions || []).find(x => x.id === m.taskId) || (DB.tasks || []).find(x => x.id === m.taskId); return a ? {id: a.id, assignee: a.assignee, title: a.title, due: a.due} : {id: m.taskId}; }""")
    step('the line becomes a task', bool(made), f"assigned to {made.get('assignee')}, due {made.get('due')}" if made else 'no task on the line')
    if not made: return
    step('the task can be given to someone else at the moment it is made', made.get('assignee') not in ('Angel', '', None),
         f"it is made for the sender ({made.get('assignee')}) with no assignee choice; reassigning is a second step in the task sheet")
    await shot(pg, 'task_made_for_sender')
    # hand it to the coordinator through the task sheet: Open Task > Hand Off > Chen > Hand Off
    try:
        await long_press(pg, sel)
        await tap(pg, '#msg-sheet [data-msgtaskopen]', 900)
        await tap(pg, '[data-tkshandopen]', 700)
        await pg.locator('#mbm').get_by_text('Chen', exact=True).first.tap()
        await pg.wait_for_timeout(200)
        await tap(pg, '#mbm-ok', 900)
        who = await pg.evaluate(f"() => {{ const p = DB.projects.find(x => x.id === 'p121'); const a = (p.actions || []).find(x => x.id === '{made['id']}') || (DB.tasks || []).find(x => x.id === '{made['id']}'); return a ? JSON.stringify({{assignee: a.assignee, hand: a.handoff || a.hand || a.handOff || null}}).slice(0, 160) : ''; }}")
        step('the foreman hands the task to the coordinator from the task sheet', 'Chen' in who, f'Open Task > Hand Off > Chen; record {who}')
    except Exception as e:
        await fail(pg, 'the foreman hands the task to the coordinator from the task sheet', f'{type(e).__name__}: {str(e)[:120]}')
    # the assignee finds it in one place: where she lands, then her Tasks
    async def look(uid, views):
        await sign_in(pg, uid)
        seen = []
        if 'joist hangers for the 3rd' in await text(pg, 'body'): seen.append(await pg.evaluate('view'))
        for v in views:
            try:
                await tab(pg, v)
                if 'joist hangers for the 3rd' in await text(pg, 'body'): seen.append(v)
            except Exception: pass
        return seen
    seen = await look('u_chen', ('tkall',))
    step('the coordinator finds the handed-off task where she lands', any(v != 'tkall' for v in seen), f'found on {seen}')
    # Re-based 2026-12-17 (the red-suite repair, docs/DECISIONS.md 12-17). This step asked for the offer in her Tasks list
    # before she had accepted it. The owner's rule since then (docs/FIELD_APP.md, 12-17, call 6 and the FA2 review): a task
    # handed sideways or up the chain is an offer, and an offer is not on the receiver's open-task list until she
    # accepts, because there it "could be marked Done without being accepted". So the walk now checks both halves: not
    # in Tasks while it is an offer, and in Tasks once accepted (the step after the Accept below).
    step('an offered task is not in her Tasks list until she accepts it (an offer is not hers yet)', 'tkall' not in seen, f'found on {seen}')
    if seen:
        try:
            await sign_in(pg, 'u_chen')
            row = pg.locator('div, li, section').filter(has_text='joist hangers for the 3rd').filter(has=pg.get_by_text('Accept', exact=True)).last
            acc = row.get_by_text('Accept', exact=True).locator('visible=true')
            n = await acc.count()
            if n:
                await acc.first.scroll_into_view_if_needed(); await acc.first.tap(); await pg.wait_for_timeout(900)
                if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 900)
            else: await shot(pg, 'task_no_accept')
            who = await pg.evaluate(f"() => {{ const p = DB.projects.find(x => x.id === 'p121'); const a = (p.actions || []).find(x => x.id === '{made['id']}') || (DB.tasks || []).find(x => x.id === '{made['id']}'); return a ? a.assignee : ''; }}")
            step('the coordinator accepts it and it becomes hers', 'Chen' in who, f'Accept buttons {n}; assignee now {who}')
        except Exception as e:
            await fail(pg, 'the coordinator accepts it and it becomes hers', f'{type(e).__name__}: {str(e)[:120]}')
    seen = await look('u_chen', ('tkall',))
    step('once accepted, the coordinator finds it in her Tasks list (one place for everything she owes)', 'tkall' in seen, f'found on {seen}')
    seen = await look('u_angel', ('ftoday', 'tkall'))
    step('the sender still finds the task he handed off', len(seen) >= 1, f'found on {seen}' if seen else 'not on his Today, and the field menu has no Tasks page (Clock is the crew\'s list)')
    if not seen: await shot(pg, 'sender_loses_task')


# ------------------------------------------------------------------------------------------------- 3. the clock
async def piece_clock(pg, ctx):
    CUR['piece'] = '3 clock'
    # fixture: a fresh working day (see the module note)
    await pg.evaluate("() => appSetDay('2026-09-04')")
    await pg.wait_for_timeout(500)
    await ctx.set_geolocation(SITE)
    lab0 = await pg.evaluate("() => jobFin(DB.projects.find(p => p.id === 'p121')).laborCost")
    await sign_in(pg, 'u_alberto')
    await tab(pg, 'time')
    t = await text(pg, 'body')
    step('crew member opens the Clock and sees Clock In and the site', 'Clock In' in t and '121 State' in t, '')
    # what location does today: the notice, then I Agree, then the phone at the site clocks him in while the app is open
    auto = False
    try:
        await tap(pg, '[data-tkgon]', 700)
        m = await modal_text(pg)
        await tap(pg, '#mbm-ok', 1500)
        await ctx.set_geolocation({**SITE, 'latitude': SITE['latitude'] + 0.00001})   # a fresh reading at the site
        await pg.wait_for_timeout(2500)
        auto = await pg.evaluate("() => DB.time.filter(t => t.empId === 'em2' && t.date === '2026-09-04' && !t.out).map(t => t.source + '|' + (t.auto ? 'auto' : ''))")
        step('automatic clock-in by location, with the app open, after the notice', bool(auto), f'notice: "{m[:70]}..."; open entries {auto}')
    except Exception as e:
        await fail(pg, 'automatic clock-in by location, with the app open, after the notice', f'{type(e).__name__}: {str(e)[:120]}')
    if not auto:
        try:
            await tab(pg, 'time')
            await tap(pg, '#clock-in', 2500)
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 1500)
        except Exception as e:
            return await fail(pg, 'crew member clocks in by tap', f'{type(e).__name__}: {str(e)[:120]}')
    e = await pg.evaluate("() => DB.time.filter(t => t.empId === 'em2' && t.date === '2026-09-04' && !t.out).map(t => ({in: t.in, src: t.source, geo: t.geoIn}))[0] || null")
    step('he is on the clock at the job, with his distance from the site kept', bool(e and e.get('geo') and e['geo'].get('dist') is not None),
         f"in {e and e['in']}, source {e and e['src']}, {e and e.get('geo') and e['geo'].get('dist')} m from the site" if e else 'no open entry')
    # lunch: the plan's rule is one Clock Out that asks Lunch, Break or Done; today there is no lunch control
    t = await text(pg, 'body')
    has_lunch = bool(re.search(r'\b(Lunch|Break|Start Lunch|Clock Out for Lunch)\b', t))
    step('crew member takes lunch from the Clock screen', has_lunch, 'a lunch or break control is on the screen' if has_lunch else 'no lunch or break control: lunch is taken off by rule (siteHours().lunch, 30 min on a day of 6 h or more)')
    if not has_lunch: await shot(pg, 'clock_no_lunch_control')
    # leaving the site for more than 15 minutes clocks him out (with the app open)
    # (not walked: it would end the shift before the day's work; tkGeoTick's away rule is covered by fieldclock_test.py)
    # the end of the day: 3:30 PM on the app's site-hours clock (8 wall hours = 19.2 h of the browser clock)
    await pg.clock.fast_forward('19:12:00')
    await pg.wait_for_timeout(800)
    for s in ('#mbm-cancel',):
        if await visible(pg, s): await tap(pg, s, 400)
    await tab(pg, 'time')
    try:
        await tap(pg, '#clock-out', 2500)
    except Exception:
        try: await tap_text(pg, 'Clock Out', wait=2500)
        except Exception as ex: return await fail(pg, 'crew member clocks out by tap', f'no Clock Out on the Clock screen: {str(ex)[:80]}')
    # 12-17: Clock Out asks Lunch, Break or Done for the Day; he is done
    ask = await modal_text(pg)
    if await visible(pg, '#mbm [data-tko="done"]'):
        step('Clock Out asks Lunch, Break or Done for the Day', all(w in ask for w in ('Lunch', 'Break', 'Done for the Day')), ask.split('\n')[0][:80])
        await tap(pg, '#mbm [data-tko="done"]', 1200)
    m = await modal_text(pg)
    tt = await toasts(pg)
    if 'Which of today' in m:
        step('clocking out asks which of today\'s work the hours went to', True, m.split('\n')[0])
        # the line he leads is ticked already (1 ticked); he confirms
        await tap(pg, '#mbm-ok', 1200)
        if await visible(pg, '#mbm-ok'): await fail(pg, 'his answer is taken', (await toasts(pg))[:100])
    done = await pg.evaluate("() => DB.time.filter(t => t.empId === 'em2' && t.date === '2026-09-04' && t.out).map(t => ({id: t.id, in: t.in, out: t.out, h: hoursOf(t), brk: t.breakMin, st: t.status, work: (t.work || []).length}))")
    step('crew member clocks out by tap', bool(done), f"{done[0]['in'][11:16]} to {done[0]['out'][11:16]}, {done[0]['h']} h after a {done[0]['brk']} min break, status {done[0]['st']}; screen: {(m or tt)[:90]}" if done else 'no closed entry')
    if not done: return
    eid = done[0]['id']
    step('his day is submitted for approval with its work on a cost code', done[0]['st'] == 'submitted' and done[0]['work'] > 0, f"status {done[0]['st']}, {done[0]['work']} work line(s)")
    lab1 = await pg.evaluate("() => jobFin(DB.projects.find(p => p.id === 'p121')).laborCost")
    st = await pg.evaluate(f"() => (DB.time.find(t => t.id === '{eid}') || {{}}).status")
    step('hours not yet approved stay out of the job\'s labor cost', abs(lab1 - lab0) < 0.01 or st == 'approved',
         f'121 State labor cost {lab0} -> {lab1} while the entry is "{st}": unapproved hours already count in job cost (jobFin counts every entry not rejected)')
    # no lunch was punched: the app asks him first, on his own Clock page, and never deducts on its own
    await tab(pg, 'time')
    said = ''
    if await visible(pg, '[data-tklsa="yes"]'):
        said = await text(pg, '[data-tklself]')
        await tap(pg, '[data-tklsa="yes"]', 900)
    step('with no lunch punched he is asked "Did you take lunch today?" and answers Yes', 'Did you take lunch' in said, said[:90] or 'no lunch question on his Clock page')
    # the foreman approves: he confirms the lunch first, then approves; a first step, sent on to the PM
    await sign_in(pg, 'u_angel')
    found = ''
    for v in ('fcrew', 'ftoday'):
        await tab(pg, v)
        if await visible(pg, f'[data-fappr="{eid}"]'): found = v; break
    step('the hours reach the foreman to approve', bool(found), f'on {found}' if found else 'no Approve for Alberto on Crew or Today')
    approved = False
    if found:
        try:
            if await visible(pg, f'[data-tklunch="took"][data-tkid="{eid}"]'):
                await tap(pg, f'[data-tklunch="took"][data-tkid="{eid}"]', 900)
            lq = await pg.evaluate(f"() => {{ const t = DB.time.find(x => x.id === '{eid}'); return t ? {{ q: t.lunchQ || null, h: hoursOf(t) }} : null; }}")
            step('the foreman confirms the lunch: Took Lunch, 30 min not paid, with his name', bool(lq and lq['q'] and lq['q'].get('ok') == 'took' and lq['q'].get('by') == 'Angel'), f"{lq}")
            await tap(pg, f'[data-fappr="{eid}"]', 900)
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 900)
            r = await pg.evaluate(f"() => {{ const t = DB.time.find(x => x.id === '{eid}') || {{}}; return {{ st: t.status, fm: (t.fmOk || {{}}).by || '' }}; }}")
            step('the foreman approves the day (a first step: sent on to the PM)', r['fm'] == 'Angel' and r['st'] == 'submitted', f'Crew > Approve on Alberto\'s 9/4; {r}; {(await toasts(pg))[:100]}')
        except Exception as ex:
            await fail(pg, 'the foreman approves the day (a first step: sent on to the PM)', f'no Approve for this entry on his Crew page: {str(ex)[:100]}')
    # the PM approves on his Today (the phone's Approvals open there), and sees what the foreman did
    await sign_in(pg, 'u_alan')
    try:
        await tab(pg, 'home')
        card = f'.view.on .td-card[data-kind="time"][data-id="{eid}"]'
        # Today shows the first rows; the Approvals chip lists every one waiting on him
        if not await visible(pg, card) and await visible(pg, '[data-tdytabbtn="appr"]'): await tap(pg, '[data-tdytabbtn="appr"]', 900)
        row = await text(pg, card) if await visible(pg, card) else ''
        await tap(pg, card + ' [data-tdverb]', 1200)
        if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 900)
        st = await pg.evaluate(f"() => (DB.time.find(t => t.id === '{eid}') || {{}}).status")
        approved = st == 'approved'
        step('the PM approves it on his Today, where the row says the foreman approved it', approved and 'Approved by Angel' in row, f'entry status {st}; row "{row[:100]}"')
    except Exception as ex:
        await fail(pg, 'the PM approves it on his Today, where the row says the foreman approved it', f'{type(ex).__name__}: {str(ex)[:120]}')
    # payroll: the controller builds the run from approved time
    await sign_in(pg, 'u_controller')
    inrun = None
    try:
        await tab(pg, 'ap')                                    # Accounting > Bills and Payroll
        await tap(pg, '[data-acchip="ap:payroll"]', 800)       # the Payroll chip
        btn = pg.locator('button').filter(has_text=re.compile(r'From Time|Build|New Pay Run|Run Payroll|Payroll from Time', re.I)).locator('visible=true')
        if await btn.count():
            label = (await btn.first.inner_text()).strip()
            await btn.first.scroll_into_view_if_needed(); await btn.first.tap(); await pg.wait_for_timeout(1200)
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 1200)
        else:
            label = ''
            await shot(pg, 'payroll_chip')
        inrun = await pg.evaluate(f"() => {{ const t = DB.time.find(x => x.id === '{eid}'); return t && t.payrollId ? t.payrollId : ''; }}")
        step('approved hours reach the pay run', bool(inrun), f'"{label}" built run {inrun}' if inrun else (f'the entry is in no run after "{label}"' if label else 'no button on Bills and Payroll > Payroll builds a run from time'))
    except Exception as ex:
        await fail(pg, 'approved hours reach the pay run', f'{type(ex).__name__}: {str(ex)[:120]}')
    lab2 = await pg.evaluate("() => jobFin(DB.projects.find(p => p.id === 'p121')).laborCost")
    st = await pg.evaluate(f"() => (DB.time.find(t => t.id === '{eid}') || {{}}).status")
    step('the approved hours are in the job\'s labor cost', st == 'approved' and lab2 > lab0, f'entry {st}; 121 State labor cost {lab0} -> {lab2}')
    # 12-17: the line is the lot (geo.lot, 15 m by default) plus 75 ft (22.86 m); 3 minutes past it clocks out
    rules = await pg.evaluate("() => { const p = DB.projects.find(p => p.id === 'p121'), g = p.project.geo || {}; return {lunch: siteHours(p).lunch, stillH: typeof TKG_STILL_H !== 'undefined' ? TKG_STILL_H : null, otWeek: typeof OT_WEEK_H !== 'undefined' ? OT_WEEK_H : null, otRate: typeof OT_RATE !== 'undefined' ? OT_RATE : null, away: TKG_AWAY_MIN, lot: +g.lot > 0 ? +g.lot : 15, line: typeof tkgLineM === 'function' ? tkgLineM(p) : null}; }")
    want = round(rules['lot'] + 22.86, 2)
    step('the coded rules match the plan (lot plus 75 ft line, 3 min hold, week Monday to Sunday)', rules['line'] is not None and abs(rules['line'] - want) < 0.01 and rules['away'] <= 3,
         f"coded: lot {rules['lot']} m, line {rules['line']} m (plan {want} m), away {rules['away']} min before clock-out, lunch {rules['lunch']} min (asked, never deducted), still-working ask at {rules['stillH']} h, overtime past {rules['otWeek']} h a week at x{rules['otRate']}")


# ------------------------------------------------------------------------------------------------- 4. Spanish
SPANISH_HINT = re.compile(r'\b(Hoy|Entrar|Salir|Mensajes|Pedidos|Horario|Marcar|Reloj|Semana|Equipo|Tareas|Registro|Diario|Enviar)\b')
ENGLISH = re.compile(r'\b(the|and|Today|Clock In|Clock Out|Messages|Requests|Schedule|Send|Daily Log|Site|Hours|Approve|Done|Blocked|Need Something|Started|ends|This week|Awaiting Approval)\b')


async def english_left(pg):
    t = await pg.evaluate("() => { const r = document.querySelector('#main') || document.body; const out = []; const w = document.createTreeWalker(r, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) { const el = n.parentElement; if (!el || !el.offsetParent || el.closest('[data-nocase],[data-verbatim],#chat-list .msg-bub,textarea,input')) continue; const s = n.textContent.trim(); if (s.length > 2) out.push(s); } return out; }")
    eng = [s for s in t if ENGLISH.search(s) and not SPANISH_HINT.search(s)]
    return t, eng


async def piece_spanish(pg, ctx):
    CUR['piece'] = '4 spanish'
    await sign_in(pg, 'u_alberto')
    await tap(pg, '#menu-btn', 500)
    own = await visible(pg, '#es-lang [data-eslang="es"]')
    step('crew member switches himself to Spanish from the menu', own, 'Idioma · Language is in the menu' if own else 'no Idioma · Language control: it stays hidden until the owner marks the Spanish words reviewed (esReviewed), and they are not')
    if own: await tap(pg, '#es-lang [data-eslang="es"]', 800)
    await close_menu(pg)
    if not own:
        # the owner sets him to Spanish on the Team list (Company and Settings > Team), the path the review allows
        try:
            await sign_in(pg, 'u_owner')
            where = ''
            for v in ('team', 'cosettings', 'proj'):
                try: await tab(pg, v)
                except Exception: continue
                if await pg.locator('[data-ulang="u_alberto"]').count(): where = v; break
            if not where:
                await fail(pg, 'the owner sets the crew member to Spanish on the Team list', 'no phone menu path reaches the Team list with the language selects (tried Team, Company Settings, the setup page); spanish_test.py reaches it by calling setView')
                # so that the screens below can be read in Spanish, the owner's page is opened the way the suite does (a function call, not a step)
                await pg.evaluate("() => { settingsMode = 'company'; setView('proj'); }"); await pg.wait_for_timeout(500)
                where = 'proj (opened by setView)'
            await pg.locator('[data-ulang="u_alberto"]').first.scroll_into_view_if_needed()
            await pg.locator('[data-ulang="u_alberto"]').first.select_option('es')
            await pg.wait_for_timeout(700)
            lang = await pg.evaluate("() => DB.users.find(x => x.id === 'u_alberto').lang")
            step('the Team list\'s language select saves Spanish for him', lang == 'es', f'on view {where}; u.lang = {lang}')
        except Exception as e:
            await fail(pg, 'the owner sets the crew member to Spanish on the Team list', f'{type(e).__name__}: {str(e)[:120]}')
        await sign_in(pg, 'u_alberto')
    for v, name in (('time', 'Clock'), ('req', 'Requests'), ('sched', 'Schedule'), ('chat', 'Messages')):
        try:
            await tab(pg, v)
            await pg.wait_for_timeout(500)
            allt, eng = await english_left(pg)
            share = 100 * (len(allt) - len(eng)) // max(1, len(allt))
            ok = len(eng) <= max(2, len(allt) // 20)
            step(f'the {name} screen reads in Spanish', ok, f'{share}% of {len(allt)} text pieces read as Spanish or neutral; English left: {eng[:5]}')
            if not ok or name == 'Clock': await shot(pg, f'spanish_{name}')
        except Exception as e:
            await fail(pg, f'the {name} screen reads in Spanish', f'{type(e).__name__}: {str(e)[:120]}')
    # one message: Angel's English line in the job chat, and its translation slot
    try:
        ok = await open_job_chat(pg, 'p121')
        b = await text(pg, '#chat-list')
        has_btn = await pg.locator('#chat-list').get_by_text(re.compile(r'^(Traducir|Translate)$')).count()
        step('a job chat line in English offers Traducir', has_btn > 0, f'{has_btn} Traducir button(s)')
        if has_btn:
            before = b
            await pg.locator('#chat-list').get_by_text(re.compile(r'^(Traducir|Translate)$')).last.tap()
            await pg.wait_for_timeout(2500)
            after = await text(pg, '#chat-list')
            filled = await pg.evaluate("() => (DB.projects.find(p => p.id === 'p121').chat || []).filter(m => m.tr && m.tr.es).length")
            step('tapping Traducir fills the line in Spanish', filled > 0 and after != before,
                 f'{filled} line(s) carry m.tr.es; offline the translation goes to the AI service (esAiTranslate), which this run cannot reach; the screen says: {(await toasts(pg))[:90]}')
            await shot(pg, 'traducir_needs_server')
        step('a line is translated on send, with no tap', False, 'there is no translate-on-send: m.tr is filled only on request (esTranslateLine), and the platform hook MSG_TRANSLATE is not set')
    except Exception as e:
        await fail(pg, 'a job chat line in English offers Traducir', f'{type(e).__name__}: {str(e)[:120]}')
    # back to English for the later pieces
    await pg.evaluate("() => { const u = DB.users.find(x => x.id === 'u_alberto'); if (u) u.lang = ''; }")


# ------------------------------------------------------------------------------------------------- 5. daily log
async def piece_log(pg, ctx):
    CUR['piece'] = '5 daily log'
    await sign_in(pg, 'u_angel')
    await tab(pg, 'flog')
    b = await text(pg, 'body')
    step('foreman opens the Daily Log for today', 'Daily Log' in b or 'Sign' in b, '')
    # the log is a stepper: Weather, Crew, On Site, Work, Delays & Safety, Photos, Sign Off
    seen, photos, signed, asked = [], 0, False, []
    try:
        await tap(pg, '[data-dlwx="Clear"]', 300)
        await pg.fill('[data-dlf="temp"]', '64')
    except Exception as e:
        asked.append(f'weather: {str(e)[:60]}')
    for _ in range(12):
        cur = (await text(pg, '.dl-st.on')).strip()
        if cur in seen and cur != 'Sign Off':
            asked.append(f'Next did not leave {cur}: {(await text(pg, "#flog-body"))[:260]!r} {(await toasts(pg))[:100]}')
            break
        seen.append(cur)
        card = '#flog-body'
        if cur == 'Work':
            ta = pg.locator(f'{card} textarea, {card} input[type=text]').locator('visible=true')
            if await ta.count(): await ta.first.fill('Stage0: subfloor down in the garden unit; framing on 3 finished')
        if cur == 'Delays & Safety':
            # a delay carried from yesterday is answered, as the log asks
            for w in ('Still Delaying', 'No Incidents', 'Nothing to Report', 'None Today', 'No'):
                b2 = pg.locator(card).locator('button').filter(has_text=re.compile('^' + w + '$')).locator('visible=true')
                for i in range(await b2.count()):
                    try: await b2.nth(0).tap(); await pg.wait_for_timeout(300)
                    except Exception: pass
        if cur == 'Photos':
            btn = pg.locator(card).locator('button:not(.dl-st), label').filter(has_text=re.compile(r'^\s*Take Photos\s*$', re.I)).locator('visible=true')
            try:
                async with pg.expect_file_chooser(timeout=5000) as fc:
                    await btn.first.tap()
                ch = await fc.value
                await ch.set_files(files=[{'name': 'log1.png', 'mimeType': 'image/png', 'buffer': PNG}, {'name': 'log2.png', 'mimeType': 'image/png', 'buffer': PNG}])
                await pg.wait_for_timeout(1800)
                photos = await pg.evaluate("() => { const t = document.querySelector('#flog-body'); const m = t && t.innerText.match(/(\\d+) photos? on this log/); return m ? +m[1] : 0; }")
            except Exception as e:
                asked.append(f'photos: {(await text(pg, card))[:120]!r}')
        if cur == 'Sign Off':
            cb = pg.locator('[data-dlsign]').first
            if await cb.count() and not await cb.is_checked(): await cb.tap(); await pg.wait_for_timeout(200)
            sb = pg.locator(card).locator('button:not(.dl-st)').filter(has_text=re.compile(r'^\s*Sign and Send\s*$')).locator('visible=true')
            if await sb.count():
                await sb.first.scroll_into_view_if_needed(); await sb.first.tap(); await pg.wait_for_timeout(1200)
                if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 1000)
            signed = await pg.evaluate("() => (DB.field.logs || []).some(l => l.projectId === 'p121' && l.date === today() && l.status !== 'draft')")
            if not signed: asked.append(f'sign off ({await sb.count()} Sign button, box ticked {await cb.is_checked() if await cb.count() else None}): toast "{(await toasts(pg))[:160]}"')
            break
        if await visible(pg, '#dl-next'): await tap(pg, '#dl-next', 600)
        else: asked.append(f'no Next on {cur}'); break
    step('foreman adds photos to the log', photos > 0, f'{photos} photo(s) on the Photos step' if photos else '; '.join(a for a in asked if a.startswith('photos')) or 'no photo control')
    step('foreman signs and sends the log', signed, f'steps {seen}' if signed else f'steps {seen}; {"; ".join(asked)[:300]}')
    if not signed: await shot(pg, 'log_not_signed')
    ph = await pg.evaluate("() => { const l = (DB.field.logs || []).find(l => l.projectId === 'p121' && l.date === today()); return l ? (l.photoIds || []).length : -1; }")
    step('the signed log carries the photos', ph > 0, f'{ph} photo(s) on the record')
    # the PM: where it lands and how he is told
    await sign_in(pg, 'u_alan')
    b = await page_text(pg)                           # the page, not a toast left from the foreman's phone
    lines = [l for l in b.split('\n') if re.search(r'daily log|log', l, re.I) and re.search(r'121 State|Angel|today|signed|sent', l, re.I)]
    told = any(re.search(r'Angel|signed|sent|filed|came in|new', l, re.I) for l in lines)
    step('the PM is told on his Today that the log came in', told, f'Today says: {lines[:3]}' if lines else 'nothing on his Today names the log')
    if not told: await shot(pg, 'pm_today_no_log')
    notes = await pg.evaluate("() => (DB.notifs || DB.notifications || []).filter(n => /log/i.test(JSON.stringify(n))).length")
    step('the PM gets a notification for the log', notes > 0 or bool(await pg.evaluate("() => window.__notes.filter(n => /log/i.test(n[0])).length")), 'no notification record and no browser notification; dlSubmit writes the record, a job log line and a toast for the signer only')
    found = ''
    try:
        await tap(pg, '#menu-btn', 500)
        if not await pg.locator('[data-v="dash"]').locator('visible=true').count():
            await tap(pg, '[data-mnchev="jobs"]', 400)
        await pg.locator('[data-v="dash"]', has_text='121 State').locator('visible=true').first.tap()
        await pg.wait_for_timeout(800)
        await tap(pg, '[data-jpsec="jsite"]', 900)          # the job page's Site section
        bb = await page_text(pg)
        found = 'Projects > 121 State Street > Site, "Today on Site"' if re.search(r'Today\s+on\s+Site', bb, re.I) else ''
        why = '' if found else f'Site section reads {bb[:160]!r}'
    except Exception as e:
        found, why = '', f'{type(e).__name__}: {str(e)[:120]}'
    step('the PM finds the day\'s log on the job', bool(found), found or why)
    ack = await pg.locator('[data-dlack]').count()
    step('the PM can Acknowledge the log from there, so the foreman knows it was read', ack > 0, f'{ack} Acknowledge button(s) on the page; the summary rows do not open the signed log')
    if not ack: await shot(pg, 'pm_site_no_ack')


# ------------------------------------------------------------------------------------------------- 6. notifications
async def piece_notify(pg, ctx):
    CUR['piece'] = '6 notify'
    await sign_in(pg, 'u_alberto')
    await pg.evaluate("() => { window.__notes = []; }")
    await sign_in(pg, 'u_angel')
    if not await open_job_chat(pg, 'p121'): return await fail(pg, 'foreman posts in the job chat', 'no job chat')
    await send_line(pg, 'Stage0 notify: @Alberto bring the long level tomorrow')
    await pg.wait_for_timeout(800)
    n = await pg.evaluate("() => window.__notes.length")
    step('a new message raises a phone notification for the person it is for', n > 0, f'{n} browser notification(s); in this build the push is the hosted server\'s (/api/notify, Web Push); the single-file app sends none (msgNotify returns without the cloud)')
    sw = await pg.evaluate("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)")
    step('a service worker is running to receive pushes', sw, 'none in the single-file build (platform/sw.src.js is only in the hosted copy)')
    await sign_in(pg, 'u_alberto')
    badge = await pg.evaluate("() => { const b = document.querySelector('[data-tab=\"chat\"] .n'); return b ? b.innerText : ''; }")
    step('the crew member sees an unread count on Messages', bool(badge), f'badge "{badge}"')


# ------------------------------------------------------------------------------------------------- 7. no signal
async def piece_offline(pg, ctx):
    CUR['piece'] = '7 offline'
    await ctx.set_geolocation(SITE)
    await sign_in(pg, 'u_angel')
    await tab(pg, 'ftoday')
    try:
        await tap(pg, '[data-fclock="in"]', 2500)
        if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 1500)
    except Exception as e:
        print('  (clock in:', str(e)[:80], ')')
    open_ = await pg.evaluate("() => DB.time.some(t => t.empId === 'em1' && !t.out)")
    step('foreman is on the clock before the signal drops', open_, '')
    await ctx.set_offline(True)
    T = 'Stage0 offline: in the cellar, no signal'
    ok = await open_job_chat(pg, 'p121') and await send_line(pg, T)
    step('with no signal, he sends a message and sees it in the thread', ok, '')
    banner = await page_text(pg)
    nosig = re.search(r'No signal[^\n]*', banner)
    step('the screen says there is no signal and that work is kept', bool(nosig), f'"{nosig.group(0)[:110]}"' if nosig else 'no word of the lost signal')
    last = await pg.evaluate("() => { const L = [...document.querySelectorAll('#chat-list .cm[data-mid]')]; const c = L[L.length - 1]; if (!c) return ''; const n = c.nextElementSibling; return c.innerText + ' || ' + (n ? n.innerText : ''); }")
    claims = bool(re.search(r'\bSent\b|Read by|Seen', last))
    step('the line does not say Sent while it has not gone out', not claims, f'the line reads {last[-80:]!r}: it says Sent with no signal (the tick is the local save)' if claims else 'no Sent mark')
    if claims: await shot(pg, 'offline_line_says_sent')
    await tab(pg, 'ftoday')
    try:
        await tap(pg, '[data-fclock="out"]', 2500)
        if await visible(pg, '#mbm [data-tko="done"]'): await tap(pg, '#mbm [data-tko="done"]', 1200)
        for _ in range(3):
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 1200)
    except Exception as e:
        print('  (clock out:', str(e)[:80], ')')
    closed = await pg.evaluate("() => DB.time.filter(t => t.empId === 'em1' && t.date === today()).every(t => !!t.out)")
    geo = await pg.evaluate("() => { const t = DB.time.filter(t => t.empId === 'em1' && t.date === today()).pop(); return t ? JSON.stringify(t.geoOut) : ''; }")
    step('with no signal, he clocks out', closed, f'location at the punch {geo}')
    await ctx.set_offline(False)
    await pg.reload()
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
    kept = await pg.evaluate(f"() => (DB.projects.find(p => p.id === 'p121').chat || []).some(m => m.text === {T!r})")
    kept_c = await pg.evaluate("() => DB.time.filter(t => t.empId === 'em1' && t.date === today()).every(t => !!t.out)")
    step('after the signal returns and the app reopens, the message is kept', kept, 'kept on this phone (IndexedDB); reaching the server is the hosted copy\'s queue (cloud.js push), not run here')
    step('after the signal returns and the app reopens, the clock-out is kept', kept_c, '')
    notrun('a photo sent with no signal reaches the server when the signal returns', 'needs the hosted copy; by the code, Cloud.putBlob is tried once at send and a failure is only logged (src/app.js putBlob wrapper), with no retry')


PIECES = [('messages', piece_messages), ('task', piece_task), ('spanish', piece_spanish), ('log', piece_log), ('notify', piece_notify), ('clock', piece_clock), ('offline', piece_offline)]


async def main():
    only = None
    if '--only' in sys.argv: only = set(sys.argv[sys.argv.index('--only') + 1].split(','))
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport=PHONE, is_mobile=True, has_touch=True, permissions=['geolocation', 'notifications'], geolocation=SITE, timezone_id='America/New_York')
        await ctx.route('https://api.anthropic.com/**', lambda r: r.abort())
        # watch, never drive: count the browser notifications the app raises
        await ctx.add_init_script("""(() => { window.__notes = []; const N = window.Notification; if (!N) return;
            const W = function (t, o) { window.__notes.push([t, o && o.body]); return new N(t, o); }; W.permission = 'granted';
            W.requestPermission = async () => 'granted'; window.Notification = W; })();""")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        # 00:10 in New York: the pinned demo day's clock reads 7:34 AM
        await pg.clock.install(time=datetime.datetime(2026, 12, 17, 5, 10, tzinfo=datetime.timezone.utc))
        await pg.goto(URL)
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=120000)
        if await pg.evaluate('innerWidth') != PHONE['width']: raise SystemExit('not laid out at phone width')
        for name, fn in PIECES:
            if only and name not in only: continue
            try: await fn(pg, ctx)
            except Exception as e:
                step('piece ran to the end', False, f'{type(e).__name__}: {str(e)[:160]}')
                await shot(pg, f'{name}_crash')
        await b.close()
    if errs: print('page errors:', len(errs), '|', ' | '.join(errs[:3])[:300])
    n_ok = sum(1 for r in RES if r[2] is True); n_bad = sum(1 for r in RES if r[2] is False); n_nr = sum(1 for r in RES if r[2] is None)
    print(f'STAGE 0 WALK: {n_ok} pass, {n_bad} fail, {n_nr} not run ({len(RES)} steps)')
    return 0 if not n_bad else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
