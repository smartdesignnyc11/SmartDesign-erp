"""Hold a message in the field app's chat: Make a Task, Follow Up, Remind Me, Calendar Event (Alan, 12-17).

Walked as the person at 390x844. The crew member (Alberto) writes three lines; the foreman (Angel) holds each one:
- Make a Task opens the task's page at once;
- Follow Up asks who it is with (a vendor, a sub, an inspector, or a typed name) and when, and makes that task;
- Remind Me is his own reminder about the message: one a person a message, moved or removed, never shown to others;
- Calendar Event is filled in from the message's own words, lands in the app's one calendar, tells the people invited
  in the chat, comes up on their Home, can be cancelled by the person who made it, and goes to Google Calendar with
  invitations only where that person's Google is connected.
Signing in and the switch are set by script; every other step is a tap, a typed key or a read of the screen. The app's
records are read only to know what the screen must show. One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_hold_walk.py
    FH_SHOTS=/some/folder/outside/the/repo  saves the screenshots
    FH_SCALE=2  takes them at twice the pixels, for a person to read
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

SHOTS = os.environ.get('FH_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
JOB = 'job:p121'
FAILS = []
N = [0]

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def tap(pg, sel, nth=0):
    try:
        await pg.locator(sel).nth(nth).tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(250)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

SHEET = """() => { const s = document.getElementById('fc-sheet'); return s && s.getClientRects().length ? [...s.querySelectorAll('.fc-sb .fc-sbt, .fc-chip, .fc-primary, .fc-sh-t')].map((b) => b.innerText.trim()).filter(Boolean) : []; }"""
SHEET_TEXT = "() => { const s = document.querySelector('#fc-sheet .fc-sheet'); return s ? s.innerText : ''; }"
TOAST = "() => (document.getElementById('toast') || {}).innerText || ''"
LIST = "() => (document.getElementById('fc-list') || {}).innerText || ''"
SIDEWAYS = "() => { const se = document.scrollingElement, s = document.querySelector('#fc-sheet .fc-sheet'); return Math.max(se.scrollWidth - se.clientWidth, s ? s.scrollWidth - s.clientWidth : 0); }"

async def home(pg):
    if await pg.locator('#fa-top [data-fa-back]').count() and await pg.locator('#fc-chat, #fc-info, #fc-read').count():
        await tap(pg, '#fa-top [data-fa-back]')
    if await pg.locator('#fa-bar [data-fa-tab="chats"]').is_visible():
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')

async def open_chat(pg):
    await home(pg)
    await tap(pg, f'#fa-home [data-fa-thread="{JOB}"]')
    await pg.wait_for_timeout(200)

async def send(pg, text):
    await pg.locator('#fc-text').tap(timeout=3000)
    await pg.keyboard.type(text)
    await tap(pg, '[data-fc-send]')

async def mid_of(pg, text):
    return await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].find((x) => x.innerText.includes(t)); return r ? r.dataset.mid : ''; }", text)

async def hold(pg, text):
    mid = await mid_of(pg, text)
    await tap(pg, f'[data-fc-more="{mid}"]')
    await pg.wait_for_timeout(300)
    return mid

async def close_sheet(pg):
    # a tap on the backdrop just above the sheet, where nothing else (a toast at the top) is in the way
    for _ in range(20):
        pt = await pg.evaluate("""() => { const s = document.querySelector('#fc-sheet .fc-sheet'); if (!s) return null;
            const top = s.getBoundingClientRect().top; for (const [x, y] of [[40, top - 24], [350, top - 24], [195, top - 40], [40, 110]]) { if (y < 4) continue;
              const e = document.elementFromPoint(x, y); if (e && e.matches('[data-fc-sheetx]')) return [x, y]; } return []; }""")
        if pt is None: return True
        if pt:
            await pg.touchscreen.tap(pt[0], pt[1])
            await pg.wait_for_timeout(300)
            return not await pg.evaluate("() => !!document.querySelector('#fc-sheet .fc-sheet')")
        await pg.wait_for_timeout(300)
    return False

async def todo_text(pg):
    await home(pg)
    await tap(pg, '#fa-bar [data-fa-tab="todo"]')
    return await pg.evaluate("() => (document.getElementById('fa-todo') || document.querySelector('.view.on') || {}).innerText || ''")

async def close_task(pg):
    # the field app's own task page (src/fieldtask.js) closes with Back; the platform's sheet with Close
    if await pg.locator('#ft-page [data-ft-back]').count():
        await tap(pg, '#ft-page [data-ft-back]')
    else:
        await pg.evaluate("() => { const b = [...document.querySelectorAll('#mbm button')].find(x => /^(Close|Cerrar)$/.test(x.innerText.trim())); b && b.click(); }")
    await pg.wait_for_timeout(300)

L_TASK = 'We are short two boxes of 3-inch screws'
L_FOLLOW = 'Inspector has not confirmed the plumbing rough'
L_REMIND = 'Bring the laser level back from Lenox'
L_EVENT = 'Tino can meet us Friday at 10 to look at the oak floor'

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FH_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        days = await pg.evaluate("() => { const td = parse(today()), d = n => iso(addDays(td, n)); return {today: today(), tom: d(1), week: d(7), fri: d((5 - td.getDay() + 7) % 7 || 7), tomSay: fmt(d(1)), weekSay: fmt(d(7))}; }")

        # ---- the crew member writes the lines
        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        for line in (L_TASK, L_FOLLOW, L_REMIND, L_EVENT):
            await send(pg, line)
        seen = await pg.evaluate(LIST)
        step(all(x in seen for x in (L_TASK, L_FOLLOW, L_REMIND, L_EVENT)), 'crew: the four lines are in the job chat')

        # ---- 1. the foreman holds a line: the options
        await sign_in(pg, 'u_angel')
        await open_chat(pg)
        await hold(pg, L_TASK)
        sh = await pg.evaluate(SHEET)
        want = ['Make a Task', 'Follow Up', 'Assign to Someone', 'Remind Me', 'Calendar Event', 'Flag', 'Reply']
        step([x for x in sh if x in want] == want, f'foreman: holding a line offers Make a Task, Follow Up, Assign, Remind Me, Calendar Event, Flag, Reply ({sh})')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Vendor, sub, inspector' in txt and 'Remind me later' not in txt, 'foreman: Follow Up says who it is for (a vendor, a sub, an inspector); it no longer says Remind me later')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the options sheet does not scroll sideways')
        await shot(pg, '1_options')

        # ---- 2. Make a Task opens the task's page at once
        await tap(pg, '#fc-sheet [data-fc-act="task"]')
        await pg.wait_for_timeout(700)
        page_ = await pg.evaluate("() => { const m = document.getElementById('ft-page'); return m && m.getClientRects().length ? {title: (m.querySelector('#ft-title') || {}).value || '', text: m.innerText, bar: [...m.querySelectorAll('.ft-bar .ft-primary')].map(b => b.innerText.trim())} : null; }")
        step(bool(page_) and L_TASK in page_['title'], f"foreman: Make a Task opens the task's page with no second tap ({(page_ or {}).get('title', '')[:60]!r})")
        step(bool(page_) and 'Due' in page_['text'] and page_['bar'] == ['Save Task'], f"foreman: the new task's page has its due day and one button, Save Task, not Mark Done ({(page_ or {}).get('bar')})")
        toast = await pg.evaluate("() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }")
        step(not toast, f'foreman: no toast covers the page that just opened ({toast[:70]!r})')
        await shot(pg, '2_task_page')
        await close_task(pg)
        toast = await pg.evaluate(TOAST)
        step('Task saved' in toast and 'Open' in toast, f'foreman: leaving the page says the task was saved, with Open ({toast[:70]!r})')
        back = await pg.evaluate("() => !!document.getElementById('fc-list') && document.getElementById('fc-list').getClientRects().length > 0")
        chip = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].find((x) => x.innerText.includes(t)); return !!(r && r.querySelector('[data-msgtaskopen]')); }", L_TASK)
        step(back and chip, 'foreman: closing the task returns to the chat, and the line keeps Open Task')

        # ---- 3. Follow Up: who it is with, then when
        await hold(pg, L_FOLLOW)
        await tap(pg, '#fc-sheet [data-fc-act="follow"]')
        who = await pg.evaluate("() => [...document.querySelectorAll('#fc-sheet [data-fc-fwho]')].map(b => [b.dataset.fcFwho, (b.querySelector('.fc-sbv') || {}).innerText || ''])")
        want_who = await pg.evaluate("() => fcFollowPeople(fcT(msgMe())).map(x => [x.name, x.kind])")
        step(len(who) >= 2 and who == want_who and any(k == 'Inspector' for _, k in who) and any(k in ('Vendor', 'Sub') for _, k in who), f'foreman: Follow Up lists the job\'s vendors, subs and inspectors ({who})')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Someone Else' in txt and not MONEY.search(txt), 'foreman: a name can be typed for someone else, and the list shows no amount')
        await tap(pg, '#fc-sheet [data-fc-fwhonext]')
        toast = await pg.evaluate(TOAST)
        step('type a name' in toast and bool(await pg.evaluate("() => !!document.querySelector('#fc-sheet [data-fc-fwhonext]')")), f'foreman: Next with no name asks for one and stays ({toast[:60]!r})')
        await shot(pg, '3_follow_who')
        insp = next(n for n, k in who if k == 'Inspector')
        await tap(pg, f'#fc-sheet [data-fc-fwho="{insp}"]')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Follow Up' in txt and insp in txt and 'Tomorrow' in txt and 'Pick a Date' in txt, f'foreman: the second step says who it is with and asks the day ({txt[:80]!r})')
        await tap(pg, f'#fc-sheet [data-fc-follow="{days["tom"]}"]')
        await pg.wait_for_timeout(400)
        toast = await pg.evaluate(TOAST)
        step(f'Follow up with {insp}' in toast and 'To Do' in toast, f'foreman: the toast says who the follow-up is with and where it is ({toast[:90]!r})')
        rec = await pg.evaluate("t => { const T = msgThread('job:p121', msgMe()), m = T.all().find(x => x.text === t), p = DB.projects.find(x => x.id === 'p121'), r = m && m.taskId ? (p.actions || []).find(a => a.id === m.taskId) : null; return r ? {title: r.title, due: r.due, who: r.followWith, assignee: r.assignee} : null; }", L_FOLLOW)
        step(bool(rec) and rec['title'].startswith(f'Follow up with {insp}:') and rec['due'] == days['tom'] and rec['who'] == insp and 'Angel' in (rec['assignee'] or ''), f'record: the task is his, due tomorrow, and keeps who it is with ({rec})')
        td = await todo_text(pg)
        step(f'Follow up with {insp}' in td, 'foreman: the follow-up is on his To Do')
        # a typed name
        await open_chat(pg)
        await hold(pg, L_REMIND)
        await tap(pg, '#fc-sheet [data-fc-act="follow"]')
        await pg.locator('#fc-fwhoname').tap()
        await pg.keyboard.type('Marco at the lumber yard')
        await tap(pg, '#fc-sheet [data-fc-fwhonext]')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Marco at the lumber yard' in txt and 'Tomorrow' in txt, 'foreman: a typed name carries to the day step')
        await tap(pg, '#fc-sheet [data-fc-step="fwho"]')
        await tap(pg, '#fc-sheet [data-fc-step=""]')
        await close_sheet(pg)
        n_task = await pg.evaluate("t => { const T = msgThread('job:p121', msgMe()), m = T.all().find(x => x.text === t); return m.taskId || ''; }", L_REMIND)
        step(not n_task, 'foreman: Back and closing the sheet make nothing')

        # ---- 4. Remind Me: his own, one a message, moved, removed, not shown to others
        before = await pg.evaluate("() => tkMineOpen('u_angel').length")
        await hold(pg, L_REMIND)
        await tap(pg, '#fc-sheet [data-fc-act="remind"]')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Remind Me' in txt and 'In 1 Hour' in txt and 'Tomorrow' in txt and 'Next Week' in txt and 'Set Reminder' in txt and 'Remove Reminder' not in txt, 'foreman: Remind Me asks the day and the time')
        # the time option (Alan, 12-17): every quick pick shows its hour, and the day and time can be typed
        rows = await pg.evaluate("() => [...document.querySelectorAll('#fc-sheet [data-fc-remind]')].map(b => ({l: b.querySelector('.fc-sbt').innerText, v: b.querySelector('.fc-sbv').innerText, d: b.dataset.fcRemind, t: b.dataset.fcRt}))")
        am = await pg.evaluate("() => fcRemindMorning(fcT())")
        nowhm = await pg.evaluate("() => appNowIso().slice(0, 16)")
        step(len(rows) == 3 and all(re.match(r'^\d\d:\d\d$', r['t']) and re.search(r'\d{1,2}:\d\d', r['v']) for r in rows), f'foreman: each quick pick shows the hour it will remind him ({rows})')
        hr = rows[0]
        step(hr['l'] == 'In 1 Hour' and f"{hr['d']}T{hr['t']}" > nowhm and int(hr['t'][3:]) % 5 == 0, f'foreman: In 1 Hour is an hour from the app clock, on a five-minute mark (now {nowhm}, {hr})')
        step(rows[1]['d'] == days['tom'] and rows[1]['t'] == am and rows[2]['d'] == days['week'], f"foreman: Tomorrow and Next Week remind at the start of the job's day ({am})")
        pre = await pg.evaluate("() => ({d: document.getElementById('fc-remind-day').value, t: document.getElementById('fc-remind-time').value})")
        step(pre['d'] == days['tom'] and pre['t'] == am, f'foreman: the day and time fields start on tomorrow morning when the message names no time ({pre})')
        await shot(pg, '4_remind_day')
        # a time already gone is refused, in words
        await pg.evaluate("d => { const a = document.getElementById('fc-remind-day'), b = document.getElementById('fc-remind-time'); a.value = d; b.value = '00:05'; }", days['today'])
        await tap(pg, '#fc-sheet [data-fc-remindset]')
        toast = await pg.evaluate(TOAST)
        still = await pg.evaluate("() => !!document.querySelector('#fc-sheet [data-fc-remindset]')")
        none = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t); return !fcRemindOf(m, u); }", L_REMIND)
        step('Pick a time from now on' in toast and still and none, f'foreman: a time that has passed is refused and the sheet stays ({toast[:50]!r})')
        # tomorrow at 2:30 in the afternoon, typed
        await pg.evaluate("d => { const a = document.getElementById('fc-remind-day'), b = document.getElementById('fc-remind-time'); a.value = d; b.value = '14:30'; }", days['tom'])
        await tap(pg, '#fc-sheet [data-fc-remindset]')
        toast = await pg.evaluate(TOAST)
        await pg.wait_for_timeout(400)
        step('Reminder set for' in toast and days['tomSay'] in toast and '2:30' in toast, f'foreman: the toast says the day and the time ({toast[:80]!r})')
        st = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), R = fcRemindOf(m, u); return {task: m.taskId || '', due: R && R.due, time: R && R.rec.dueTime, reminder: !!(R && R.rec.reminder), title: R && R.rec.title, n: tkMineOpen('u_angel').length, chip: !!document.querySelector(`#fc-list .cm[data-mid='${m.id}'] [data-msgtaskopen]`)}; }", L_REMIND)
        step(st['due'] == days['tom'] and st['time'] == '14:30' and st['reminder'] and st['title'].startswith('Reminder: ') and st['n'] == before + 1, f'record: one reminder task, his, due tomorrow at 14:30 ({st})')
        step(not st['task'] and not st['chip'], 'foreman: the message itself is not marked as a task: a reminder is his own')
        td = await todo_text(pg)
        step('Reminder: ' + L_REMIND[:20] in td, 'foreman: the reminder is on his To Do')
        await open_chat(pg)
        await hold(pg, L_REMIND)
        row = await pg.evaluate("() => { const b = document.querySelector('#fc-sheet [data-fc-act=remind] .fc-sbv'); return b ? b.innerText : ''; }")
        step(days['tomSay'] in row and '2:30' in row, f'foreman: holding the line again shows the day and time the reminder is set for ({row!r})')
        await tap(pg, '#fc-sheet [data-fc-act="remind"]')
        pre = await pg.evaluate("() => ({d: document.getElementById('fc-remind-day').value, t: document.getElementById('fc-remind-time').value})")
        step(pre['d'] == days['tom'] and pre['t'] == '14:30', f'foreman: the fields open on the reminder he already set ({pre})')
        # it comes up at its hour: nothing before, then once, with an Open link to the task; it does not ring twice
        await pg.evaluate("() => { const t = document.getElementById('toast'); t.classList.remove('on'); t.textContent = ''; fcRemindTick(); }")
        early = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), R = fcRemindOf(m, u); return {rung: !!R.rec.rungAt, toast: document.getElementById('toast').innerText}; }", L_REMIND)
        step(not early['rung'] and 'Reminder' not in early['toast'], f'foreman: nothing comes up before its hour ({early})')
        # the hour arrives: the record is moved to a minute ago on the app clock (the walk cannot wait a day)
        rang = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), R = fcRemindOf(m, u), n = new Date(appNow().getTime() - 6e4), z = x => String(x).padStart(2, '0'); R.rec.due = today(); R.rec.dueTime = z(n.getHours()) + ':' + z(n.getMinutes()); fcRemindTick(); const el = document.getElementById('toast'); const first = {rung: !!R.rec.rungAt, toast: el.innerText, open: !!el.querySelector('a, button')}; el.classList.remove('on'); el.textContent = ''; fcRemindTick(); first.again = el.innerText; R.rec.due = iso(addDays(parse(today()), 1)); R.rec.dueTime = '14:30'; delete R.rec.rungAt; el.classList.remove('on'); return first; }", L_REMIND)
        step(rang['rung'] and rang['toast'].startswith('Reminder: ' + L_REMIND[:20]) and rang['open'], f'foreman: at its hour the reminder comes up with an Open link ({rang})')
        step('Reminder' not in rang['again'], f"foreman: it does not come up a second time ({rang['again']!r})")
        late = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), R = fcRemindOf(m, u); R.rec.due = iso(addDays(parse(today()), -1)); R.rec.dueTime = '14:30'; fcRemindTick(); const el = document.getElementById('toast'), s = el.innerText; R.rec.due = iso(addDays(parse(today()), 1)); delete R.rec.rungAt; el.classList.remove('on'); return s; }", L_REMIND)
        step(late.startswith('Reminder from') and '2:30' in late, f'foreman: one missed while the app was closed says the hour it was for ({late[:70]!r})')
        await tap(pg, f'#fc-sheet [data-fc-remind="{days["week"]}"]')
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), R = fcRemindOf(m, u); return {due: R && R.due, time: R && R.rec.dueTime, n: tkMineOpen('u_angel').length}; }", L_REMIND)
        toast = await pg.evaluate(TOAST)
        step(st['due'] == days['week'] and st['time'] == am and st['n'] == before + 1 and 'Reminder moved' in toast, f'foreman: another pick moves the day and the time; there is still one ({st}, {toast[:60]!r})')
        # the crew member does not see the foreman's reminder
        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        await hold(pg, L_REMIND)
        row = await pg.evaluate("() => { const b = document.querySelector('#fc-sheet [data-fc-act=remind]'); return b ? b.innerText.trim() : ''; }")
        step(bool(row) and days['weekSay'] not in row and len(row.split('\n')) == 1, f"crew: the foreman's reminder is not on the crew member's sheet ({row!r})")
        sh = await pg.evaluate(SHEET)
        step('Remind Me' in sh and 'Calendar Event' in sh and 'Follow Up' in sh, f'crew: the options are there for the crew ({sh})')
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        outside = await pg.evaluate("() => !!document.getElementById('fc-ev-out')")
        step(not outside, 'crew: the event form has no outside email for the crew')
        step(await close_sheet(pg), 'crew: a tap above the form closes it')
        # the same sheets with the crew member's language set to Spanish (as his own setting would)
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'es'; save(); render(); }")
        await pg.wait_for_timeout(300)
        await hold(pg, L_REMIND)
        await pg.wait_for_timeout(300)
        sh = await pg.evaluate(SHEET)
        step('Recuérdame' in sh and 'Evento de Calendario' in sh and 'Dar Seguimiento' in sh and not any(x in sh for x in ('Remind Me', 'Calendar Event', 'Follow Up')), f'crew, Spanish: the options are in Spanish ({sh})')
        await tap(pg, '#fc-sheet [data-fc-act="follow"]')
        await pg.wait_for_timeout(300)
        txt = await pg.evaluate(SHEET_TEXT)
        step('Dar Seguimiento a' in txt and 'Otra Persona' in txt and 'Proveedor' in txt and not any(x in txt for x in ('Follow Up With', 'Someone Else', 'Vendor')), f'crew, Spanish: who the follow-up is with ({txt[:90]!r})')
        await tap(pg, '#fc-sheet [data-fc-step=""]')
        await tap(pg, '#fc-sheet [data-fc-act="remind"]')
        await pg.wait_for_timeout(300)
        txt = await pg.evaluate(SHEET_TEXT)
        step(all(x in txt for x in ('Recuérdame', 'En 1 Hora', 'Mañana', 'Día', 'Hora', 'Poner Recordatorio')) and not any(x in txt for x in ('Tomorrow', 'In 1 Hour', 'Set Reminder')), f'crew, Spanish: the reminder days and time ({txt[:120]!r})')
        await tap(pg, '#fc-sheet [data-fc-step=""]')
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        await pg.wait_for_timeout(300)
        txt = await pg.evaluate(SHEET_TEXT)
        step(all(x in txt for x in ('Evento de Calendario', 'Título', 'Día', 'Empieza', 'Termina', 'Dónde', 'Personas', 'Guardar Evento')) and not any(x in txt for x in ('Title', 'Starts', 'Ends', 'Where', 'People', 'Save Event')), f'crew, Spanish: the event form ({txt[:120]!r})')
        await close_sheet(pg)
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'en'; save(); render(); }")
        await sign_in(pg, 'u_angel')
        await open_chat(pg)
        await hold(pg, L_REMIND)
        await tap(pg, '#fc-sheet [data-fc-act="remind"]')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Set for' in txt and days['weekSay'] in txt and 'Remove Reminder' in txt, 'foreman: the reminder step says the day it is set for and offers Remove Reminder')
        await tap(pg, '#fc-sheet [data-fc-remindx]')
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t); return {r: !!fcRemindOf(m, u), n: tkMineOpen('u_angel').length}; }", L_REMIND)
        step(not st['r'] and st['n'] == before and 'Reminder removed' in await pg.evaluate(TOAST), f'foreman: Remove Reminder takes it off his To Do ({st})')

        # ---- 5. Calendar Event: filled in from the message, saved, told, coming up, cancelled
        await hold(pg, L_EVENT)
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        form = await pg.evaluate("() => { const v = id => (document.getElementById(id) || {}).value; return {title: v('fc-ev-title'), day: v('fc-ev-day'), from: v('fc-ev-from'), to: v('fc-ev-to'), where: v('fc-ev-where'), out: !!document.getElementById('fc-ev-out'), on: [...document.querySelectorAll('#fc-sheet [data-fc-evp].on')].map(b => b.innerText.trim()), people: [...document.querySelectorAll('#fc-sheet [data-fc-evp]')].map(b => b.innerText.trim()), addr: (DB.projects.find(x => x.id === 'p121') || {}).address || ''}; }")
        step(form['day'] == days['fri'] and form['from'] == '10:00' and form['to'] == '11:00', f"foreman: the day and hour come from the message's own words: Friday at 10 ({form['day']} {form['from']} to {form['to']})")
        step(form['title'].startswith('Tino can meet us') and form['where'].startswith('121 State Street'), f"foreman: the title is the message and the place is the job ({form['title']!r}, {form['where']!r})")
        step(form['on'] == ['Alberto'] and len(form['people']) >= 2 and 'Angel' not in form['people'], f"foreman: the people in the chat are offered, the writer already picked ({form['people']}, on {form['on']})")
        step(form['out'], 'foreman: a foreman may add an outside email')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the event form does not scroll sideways')
        sizes = await pg.evaluate("() => [...document.querySelectorAll('#fc-sheet .fc-ev input, #fc-sheet [data-fc-evp], #fc-sheet [data-fc-evsave]')].map(e => Math.round(e.getBoundingClientRect().height))")
        step(all(x >= 44 for x in sizes), f'foreman: every field and button on the form is at least 44 px tall ({sizes})')
        over = await pg.evaluate("() => { const t = document.getElementById('toast'), s = document.querySelector('#fc-sheet .fc-sheet'); if (!t || !s || !t.getClientRects().length || !t.innerText.trim() || +getComputedStyle(t).opacity < 0.1) return false; const a = t.getBoundingClientRect(), b = s.getBoundingClientRect(); return a.bottom > b.top && a.top < b.bottom; }")
        step(not over, 'foreman: a toast still on the screen does not sit on the sheet')
        await shot(pg, '5_event_form')
        # an end before the start is refused
        await pg.evaluate("() => { document.getElementById('fc-ev-to').value = '09:00'; }")
        await tap(pg, '#fc-sheet [data-fc-evsave]')
        step('end is before' in await pg.evaluate(TOAST) and bool(await pg.evaluate("() => !!document.getElementById('fc-ev-title')")), 'foreman: an end before the start is refused and the form stays')
        await pg.evaluate("() => { document.getElementById('fc-ev-to').value = '11:00'; }")
        n_ev = await pg.evaluate("() => ((DB.calendar || {}).external || []).length")
        await tap(pg, '#fc-sheet [data-fc-evsave]')
        await pg.wait_for_timeout(600)
        toast = await pg.evaluate(TOAST)
        ev = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), e = m && m.eventId ? fcEvent(m.eventId) : null; return e ? {id: e.id, owner: e.owner, start: e.start, end: e.end, where: e.where, pid: e.projectId, att: (e.attendees || []).map(a => a.uid || a.email), status: e.status, gcal: e.gcal || '', n: DB.calendar.external.length, audit: (DB.audit || []).some(a => a.refId === e.id && a.action === 'event-from-message')} : null; }", L_EVENT)
        step(bool(ev) and ev['n'] == n_ev + 1 and ev['owner'] == 'u_angel' and ev['start'] == days['fri'] + 'T10:00:00' and ev['end'] == days['fri'] + 'T11:00:00' and ev['pid'] == 'p121' and ev['att'] == ['u_alberto'] and ev['audit'], f"record: one event in the app's calendar, his, on the job, Alberto invited, on the audit trail ({ev})")
        step('Event saved' in toast and 'Alberto told in this chat' in toast, f'foreman: the toast says it is saved and who was told ({toast[:90]!r})')
        step(bool(ev) and not ev['gcal'], 'record: with no Google connected and nobody outside invited, nothing is said about Google')
        chat = await pg.evaluate(LIST)
        step('@Alberto Calendar event: Tino can meet us' in chat, 'foreman: a line in the chat tells the person invited, by tag')
        chips = await pg.evaluate("() => [...document.querySelectorAll('#fc-list [data-fc-evopen]')].map(b => b.innerText.trim())")
        step(chips == ['Open Event', 'Open Event'], f'foreman: the message and the line that announces it both carry Open Event ({chips})')
        step(not MONEY.search(chat), 'foreman: no amount anywhere in the chat')
        await shot(pg, '5_event_saved')
        await hold(pg, L_EVENT)
        sh = await pg.evaluate(SHEET)
        step('Open Event' in sh and 'Calendar Event' not in sh, 'foreman: the message offers Open Event now, so the event is not made twice')
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Tino can meet us' in txt and '10:00' in txt and 'Alberto' in txt and 'Cancel Event' in txt, f'foreman: the event opens with its day, time and people, and Cancel Event for the person who made it ({txt[:90]!r})')
        await shot(pg, '5_event_open')
        await close_sheet(pg)
        # the person invited
        await sign_in(pg, 'u_alberto')
        await home(pg)
        hm = await pg.evaluate("() => (document.getElementById('fa-home') || {}).innerText || ''")
        step('Tino can meet us' in hm, "crew: the event comes up on the invited person's Home")
        unread = await pg.evaluate("k => +((document.querySelector(`#fa-home [data-fa-thread='${k}'] .fa-n`) || {}).innerText || 0)", JOB)
        step(unread >= 1, f'crew: the chat shows unread for the line that tagged him ({unread})')
        await open_chat(pg)
        await tap(pg, '#fc-list [data-fc-evopen]')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Tino can meet us' in txt and 'Cancel Event' not in txt and 'Cancelar Evento' not in txt, 'crew: he opens the event from the line; cancelling is not his')
        await close_sheet(pg)
        # the person who made it cancels
        await sign_in(pg, 'u_angel')
        await open_chat(pg)
        await tap(pg, '#fc-list [data-fc-evopen]')
        await tap(pg, '#fc-sheet [data-fc-evcancel]')
        ct = await pg.evaluate("() => { const t = document.getElementById('toast'); return [t ? t.innerText : '', !!(t && t.querySelector('a, button'))]; }")
        step('Cancelled Tino can meet us' in ct[0] and ct[1], f'foreman: the cancel toasts what happened, with an Open link to the event ({ct})')
        await pg.wait_for_timeout(500)
        st = await pg.evaluate("id => { const e = fcEvent(id); return {status: e.status, by: e.cancelledBy, audit: (DB.audit || []).some(a => a.refId === id && a.action === 'event-cancelled')}; }", ev['id'])
        chat = await pg.evaluate(LIST)
        chips = await pg.evaluate("() => [...document.querySelectorAll('#fc-list [data-fc-evopen]')].map(b => b.innerText.trim())")
        step(st['status'] == 'cancelled' and st['audit'] and '@Alberto Cancelled: Tino can meet us' in chat and chips == ['Event Cancelled', 'Event Cancelled'], f'foreman: Cancel Event marks it cancelled, on the record, tells the person invited, and the lines say so ({st}, {chips})')
        await sign_in(pg, 'u_alberto')
        await home(pg)
        hm = await pg.evaluate("() => (document.getElementById('fa-home') || {}).innerText || ''")
        step('Coming up' not in hm or 'Tino can meet us' not in hm.split('Coming up')[-1].split('\n')[0], 'crew: a cancelled event no longer comes up on his Home')

        # ---- 6. Google Calendar: only where the person's Google is connected; an outside invitation is their tap
        await sign_in(pg, 'u_alan')
        await open_chat(pg)
        line = 'Walk the third floor with the architect tomorrow at 2:30 pm'
        await send(pg, line)
        await hold(pg, line)
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        form = await pg.evaluate("() => { const v = id => (document.getElementById(id) || {}).value; return {day: v('fc-ev-day'), from: v('fc-ev-from')}; }")
        step(form['day'] == days['tom'] and form['from'] == '14:30', f"PM: 'tomorrow at 2:30 pm' fills the day and hour ({form})")
        await pg.locator('#fc-ev-out').tap()
        await pg.keyboard.type('not-an-address')
        await tap(pg, '#fc-sheet [data-fc-evsave]')
        step('Check the email' in await pg.evaluate(TOAST), 'PM: a bad outside address is refused')
        await pg.evaluate("() => { document.getElementById('fc-ev-out').value = 'architect@example.com'; }")
        await tap(pg, '#fc-sheet [data-fc-evsave]')
        await pg.wait_for_timeout(500)
        toast = await pg.evaluate(TOAST)
        e1 = await pg.evaluate("t => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), e = fcEvent(m.eventId); return {gcal: e.gcal, att: e.attendees.map(a => a.email || a.uid)}; }", line)
        step(e1['gcal'] == 'not-connected' and 'architect@example.com' in e1['att'] and 'not invited yet' in toast and 'connect Google Calendar' in toast, f'PM, Google not connected: the event is saved here and he is told the outside person is not invited yet ({e1}, {toast[:110]!r})')
        # connected (the invented Demo Workspace stands in for Google, served through the same calls): the event goes
        # on his Google calendar with the people's addresses, and the pull that follows does not add it a second time
        conn = await pg.evaluate("() => { gcDemoConnect(); return gcOn(); }")
        await pg.wait_for_timeout(1500)
        step(conn, 'PM: the Demo Workspace is connected (it stands in for Google Calendar)')
        await open_chat(pg)
        line2 = 'Site meeting with the engineer Monday at 9'
        await send(pg, line2)
        await hold(pg, line2)
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        await pg.evaluate("() => { document.getElementById('fc-ev-out').value = 'engineer@example.com'; }")
        n_before = await pg.evaluate("() => DB.calendar.external.length")
        await tap(pg, '#fc-sheet [data-fc-evsave]')
        await pg.wait_for_timeout(500)
        toast = await pg.evaluate(TOAST)
        # The line a save posts in the chat is read by the assistant in the background. With the assistant off, that
        # read's own notice replaced the save's toast within the second, about two runs in three (12-17).
        await pg.wait_for_timeout(1500)
        later = await pg.evaluate(TOAST)
        step('Assistant unavailable' not in later and 'Reading' not in later, f"PM: the background read of the posted line does not toast over the save ({later[:70]!r})")
        await pg.wait_for_timeout(600)
        e2 = await pg.evaluate("""async (t) => { const u = msgMe(), T = msgThread('job:p121', u), m = T.all().find(x => x.text === t), e = fcEvent(m.eventId), W = demoWsFor(u.id);
            const g = (W.events || []).find(x => x.id === e.gcalId) || {};
            const n1 = DB.calendar.external.length; await gsCal(); const n2 = DB.calendar.external.length;
            return {gcal: e.gcal, gid: e.gcalId || '', title: g.summary || '', start: (g.start || {}).dateTime || '', who: (g.attendees || []).map(a => a.email), same: DB.calendar.external.filter(x => x.title === e.title).length, n1, n2}; }""", line2)
        step(e2['gcal'] == 'sent' and bool(e2['gid']) and e2['title'].startswith('Site meeting') and 'engineer@example.com' in e2['who'] and 'Invitation sent to engineer@example.com' in toast, f'PM, connected: the event is on his Google calendar with the outside address, and the toast says the invitation went ({e2}, {toast[:90]!r})')
        step(e2['n1'] == n_before + 1 and e2['same'] == 1, f"PM, connected: the pull from Google does not add the event a second time ({e2['same']} with that title)")

        tz = await pg.evaluate("""(t) => { const u = msgMe(), e = fcEvent(msgThread('job:p121', u).all().find(x => x.text === t).eventId), g = (demoWsFor(u.id).events || []).find(x => x.id === e.gcalId) || {};
            return [(g.start || {}).timeZone || '', (g.end || {}).timeZone || '', gaWhen('2026-09-04T14:00:00Z'), gaWhen('2026-09-04T10:00-04:00'), gaWhen('2026-09-04T10:00')]; }""", line2)
        step(tz[0] == 'America/New_York' and tz[1] == tz[0] and 'timeZone' not in tz[2] and 'timeZone' not in tz[3] and tz[4] == {'dateTime': '2026-09-04T10:00:00', 'timeZone': 'America/New_York'},
             f"PM, connected: the times go to Google with the firm's time zone (Google refuses a local time with neither an offset nor a zone) ({tz})")

        # ---- 7. sizes are not days: 3/4 and 1/2 in a message are inches far more often than dates
        g = await pg.evaluate("""() => ['Need 3/4 pipe Friday', 'Two sheets of 1/2" plywood tomorrow', 'Cut it 5/8 short', 'Inspection on 9/15 at 10', 'Walkthrough 10/2 at 2pm', 'Bring 12/2 wire Monday', 'Need 12/2 wire on site', 'Meet Friday, not 9/15'].map(t => { const r = fcEvGuess(t); return r.day + ' ' + r.from; })""")
        step(g[0].startswith(days['fri']) and g[1].startswith(days['tom']) and g[2].startswith(days['tom']) and g[3] == '2026-09-15 10:00' and g[4] == '2026-10-02 14:00' and g[5].startswith('2026-09-07') and g[6].startswith(days['tom']) and g[7].startswith(days['fri']),
             f"guess: 3/4, 1/2, 5/8 and 12/2 wire are sizes, never a date; a day said in words wins; a real date (9/15, 10/2) is still read ({g})")

        # ---- 8. a client's conversation: the event is saved and nothing is posted where the client reads
        await home(pg)
        await tap(pg, '#fa-home [data-fa-thread="client:p121"]')
        await pg.wait_for_timeout(200)
        cline = 'Can we walk the kitchen with you Friday at 2?'
        await send(pg, cline)
        cl = await pg.evaluate("""() => { const T = msgThread('client:p121', msgMe()); return {kind: T.kind, n: T.all().length}; }""")
        await hold(pg, cline)
        await tap(pg, '#fc-sheet [data-fc-act="event"]')
        n_ev = await pg.evaluate("() => DB.calendar.external.length")
        toast = await pg.evaluate("() => { document.querySelector('#fc-sheet [data-fc-evsave]').click(); return (document.getElementById('toast') || {}).innerText || ''; }")
        after = await pg.evaluate("() => [msgThread('client:p121', msgMe()).all().length, DB.calendar.external.length]")
        step(cl['kind'] == 'client' and after[0] == cl['n'] and after[1] == n_ev + 1 and "Nothing was posted in the client's chat" in toast,
             f"PM, a client's chat: the event is saved, no line is posted where the client reads, and the toast says so ({cl['n']} lines before, {after[0]} after; {toast[:110]!r})")

        step(not errs, f'no page errors ({errs[:2]})')
        await b.close()
    print(f'\n{N[0] - len(FAILS)} of {N[0]} steps pass')
    sys.exit(1 if FAILS else 0)

if __name__ == '__main__':
    asyncio.run(main())
