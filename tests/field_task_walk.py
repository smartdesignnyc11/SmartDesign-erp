"""The field app's task page (src/fieldtask.js), walked as the foreman and the crew member at 390x844.

Alan, 12-17: "The page where you input all the task info needs too much work ... do your own revision, analyze it,
revise and then show it to me", and "If no one assigns the task to a person, it is automatically set to the person who
created the task."

The crew member (Alberto) writes a line in the job chat. The foreman (Angel) holds it and makes a task:
- the page opens new, his by default, under the schedule line its words name, with one button (Save Task);
- Due takes a tap on a time in site words and refuses a time that has passed;
- one tap on a face and "Send to Alberto" hands it over with a note; until he accepts, the page says so and the
  button is Remind, with Take It Back beside it.
The crew member opens it in Spanish: who gave it, the note, when, the sub tasks (Alan, 12-18: "Let's call it sub task"). He cannot change what the foreman set.
Got It makes it his; Mark Done with sub tasks open asks once; Problem sends the foreman a task.

Signing in, the language and the switch are set by script; one record is aged by script to show Late; every other step
is a tap, a typed key or a read of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_task_walk.py
    FT_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FT_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
JOB = 'job:p121'
LINE = 'We are short two boxes of 3-inch screws for the subfloor'
NOTE = 'Grab them on the way back from Lenox'
FAILS = []
N = [0]

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def tap(pg, sel, nth=0):
    try:
        await pg.locator(sel).nth(nth).tap(timeout=3000)
    except Exception as e:
        print('  (could not tap ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(300)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

ROWS = "() => [...document.querySelectorAll('#ft-page .ft-card .ft-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())"
BAR = "() => [...document.querySelectorAll('#ft-page .ft-bar button')].map(b => (b.innerText || b.getAttribute('aria-label') || '').trim() + (b.disabled ? ' (off)' : ''))"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
HUSH = "() => { const t = document.getElementById('toast'); t && t.classList.remove('on'); }"
PAGE = "() => (document.getElementById('ft-page') || {}).innerText || ''"
OPEN = "() => !!document.getElementById('ft-page')"
SHEET = "() => !!document.querySelector('#ft-page .ft-sheet')"
HIST = "() => [...document.querySelectorAll('#ft-page .ft-sheet ul.ft-hist .ft-hl')].map(l => l.innerText.replace(/\\s+/g, ' ').trim())"
FORM = "() => ({ title: !!document.querySelector('#ft-page #ft-title'), sw: document.querySelectorAll('#ft-page .ft-sw').length, faces: document.querySelectorAll('#ft-page [data-ft-face]').length, add: !!document.querySelector('#ft-page #ft-step'), tap: document.querySelectorAll('#ft-page .ft-card [data-ft-open]').length, edit: !!document.querySelector('#ft-page [data-ft-edit]'), name: ((document.querySelector('#ft-page .ft-title.ro') || {}).innerText || '').trim(), head: ((document.querySelector('#ft-page .ft-mode') || {}).innerText || '').trim() })"
WHO = "() => ((document.querySelector('#ft-page .ft-who2 .ft-w2t') || {}).innerText || '').replace(/\\s+/g, ' ').trim()"
WHERE = "() => ((document.querySelector('#ft-page .ft-where') || {}).innerText || '').replace(/\\s+/g, ' ').trim()"
FACTS = "() => [...document.querySelectorAll('#ft-page .ft-body .ft-fact')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())"
PLACE = '3rd floor, rear room'
NEED = 'Two boxes of 3-inch deck screws, from the yard at Lenox'
CARE = 'Do not block the stair'

async def read_hist(pg, shot_as=''):
    """History is one row on the page; a tap opens it. Returns its lines, newest first, and their times."""
    if not await pg.locator('#ft-page [data-ft-open="hist"]').count(): return [], []
    await pg.evaluate("() => document.querySelector('#ft-page [data-ft-open=hist]').scrollIntoView({ block: 'center' })")
    if not await tap(pg, '#ft-page [data-ft-open="hist"]'):
        print('  (over the History row: ' + await pg.evaluate("() => { const r = document.querySelector('#ft-page [data-ft-open=hist]').getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e ? e.tagName + '#' + e.id + '.' + e.className + ' | row ' + Math.round(r.top) + '-' + Math.round(r.bottom) + ' of ' + innerHeight : 'nothing'; }") + ')', flush=True)
    lines = await pg.evaluate(HIST)
    when = await pg.evaluate("() => [...document.querySelectorAll('#ft-page .ft-sheet ul.ft-hist .ft-ht')].map(x => x.innerText.trim())")
    if shot_as: await shot(pg, shot_as)
    await pg.evaluate("() => { const s = document.querySelector('#ft-page [data-ft-scrim]'); s && s.click(); }"); await pg.wait_for_timeout(200)
    return lines, when
CHIPS = "() => [...document.querySelectorAll('#ft-page .ft-chipsrow .ft-chipst')].map(c => c.innerText.replace(/\\s+/g, ' ').trim())"
SUBS = "() => [...document.querySelectorAll('#ft-page .ft-body .ft-step')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#ft-page .ft-body'), s = document.querySelector('#ft-page .ft-sheet'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0, s ? s.scrollWidth - s.clientWidth : 0); }"
REC = "() => { const R = tkResolve(ftKey), r = R.rec, H = r.handoff || {}; return { owner: R.t.owner || R.x.assignee || '', due: R.x.due || '', time: r.dueTime || '', hand: H.state || '', to: H.to || '', note: H.note || '', nudged: !!H.nudgedAt, photo: !!r.needsPhoto, steps: (r.checklist || []).map(s => !!s.done), done: 'done' === r.status, stuck: r.stuck || null }; }"

async def open_chat(pg):
    if await pg.locator('#fa-bar [data-fa-tab="chats"]').is_visible():
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
    await tap(pg, f'#fa-home [data-fa-thread="{JOB}"]')

async def typ(pg, sel, text, enter=True):
    await pg.locator(sel).tap(timeout=3000)
    await pg.keyboard.type(text)
    if enter: await pg.keyboard.press('Enter')
    await pg.wait_for_timeout(250)

async def open_from_todo(pg, text='screws'):
    """The task, opened the way the person finds it: To Do, then its row."""
    if await pg.locator('#ft-page [data-ft-back]').count(): await tap(pg, '#ft-page [data-ft-back]')
    if await pg.locator('#fa-top [data-fa-back]').count() and await pg.locator('#fc-chat').count(): await tap(pg, '#fa-top [data-fa-back]')
    await tap(pg, '#fa-bar [data-fa-tab="todo"]')
    row = pg.locator('#fa-todo [data-tkopen]', has_text=text).first
    try:
        await row.locator('b').first.tap(timeout=3000)
    except Exception:
        try:
            await row.tap(timeout=3000, position={'x': 60, 'y': 14})
        except Exception:
            return False
    await pg.wait_for_timeout(500)
    return await pg.evaluate(OPEN)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FT_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        # the Due sheet's times depend on the hour: the walk runs in the late afternoon, whatever the hour is outside
        await set_clock(pg, '16:30')
        money = []

        # ---- the crew member writes the line; the foreman holds it and makes a task
        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        await pg.locator('#fc-text').tap(timeout=3000); await pg.keyboard.type(LINE); await tap(pg, '[data-fc-send]')
        await sign_in(pg, 'u_angel')
        await open_chat(pg)
        mid = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].reverse().find((x) => x.innerText.includes(t)); return r ? r.dataset.mid : ''; }", LINE)
        await tap(pg, f'[data-fc-more="{mid}"]'); await pg.wait_for_timeout(300)
        await tap(pg, '#fc-sheet [data-fc-act="task"]'); await pg.wait_for_timeout(700)

        # ---- 1. the new page
        title = await pg.evaluate("() => (document.querySelector('#ft-page #ft-title') || {}).value || ''")
        step(await pg.evaluate(OPEN) and title == LINE, f'foreman: Make a Task opens the task page with the message as its name ({title[:50]!r})')
        rows = await pg.evaluate(ROWS)
        me_on = await pg.evaluate("() => { const f = document.querySelector('#ft-page .ft-face.on'); return f ? f.innerText.trim().split('\\n').pop() : ''; }")
        step(rows[:1] == ['Assigned To Angel'] and me_on == 'Me', f'foreman: nobody picked, so it is his: Assigned To says Angel and Me is the face that is on ({rows[:1]}, {me_on!r})')
        rule = await pg.evaluate("() => { const m = crCreateTask({ title: 'Nobody named on this one', for: 'firm' }), a = m.rec.assignee; asFirmTasks().splice(asFirmTasks().indexOf(m.rec), 1); return [a, tkMe()]; }")
        step(rule[0] == rule[1] == 'Angel', f'the rule at the root: a task made with nobody named belongs to the person who made it ({rule})')
        sch = await pg.evaluate("() => { const R = tkResolve(ftKey), p = DB.projects.find(q => q.id === R.x.projectId), s = ftSchedOf(R.rec, p); return { name: s ? s.name : '', live: !!s && s.start <= today() && (s.end || s.start) >= today(), under: s ? fpPhaseTasks(p, s).some(a => (a.id || (a.rec || {}).id) === R.x.id) : false }; }")
        step(bool(sch['name']) and 'subfloor' in sch['name'].lower() and sch['live'] and any(r == 'Schedule ' + sch['name'] for r in rows),
             f"foreman: it starts under the schedule line its own words name, one under way today ({sch['name']!r}; rows {rows[-1:]})")
        step(sch['under'], 'foreman: tapping that bar on the schedule will show the task (the link the schedule reads)')
        bar = await pg.evaluate(BAR)
        step(bar == ['Add a Photo', 'Save Task'], f'foreman: one button, Save Task, with the camera beside it; no Mark Done on a task just made ({bar})')
        step(not await pg.evaluate(TOAST), 'foreman: no toast covers the new page')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the page does not scroll sideways')
        money.append(await pg.evaluate(PAGE)); await shot(pg, '1_fresh')

        # ---- 2. Due
        await tap(pg, '#ft-page [data-ft-open="due"]')
        due = await pg.evaluate("() => ({ days: [...document.querySelectorAll('#ft-page [data-ft-day]')].map(b => [b.querySelector('b').innerText, b.dataset.ftDay, parse(b.dataset.ftDay).getDay()]), times: [...document.querySelectorAll('#ft-page [data-ft-time]')].map(b => [b.querySelector('b').innerText, b.dataset.ftTime, b.disabled]), now: ftNow(), td: today() })")
        step([d[0] for d in due['days']] == ['Today', 'Tomorrow', 'Next Week'] and due['days'][2][1] > due['td'] and due['days'][2][2] in (1, 2),
             f"foreman: Due offers Today, Tomorrow and Next Week, and Next Week is its first working day ({due['days']})")
        step([t[0] for t in due['times']] == ['First Thing', 'Before Lunch', 'End of Day', 'Any Time'] and all(t[2] == bool(t[1] and t[1] < due['now']) for t in due['times']),
             f"foreman: the times are in site words, and one that has passed today cannot be tapped (now {due['now']}; {due['times']})")
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the Due sheet does not scroll sideways')
        await shot(pg, '2_due')
        await pg.locator('#ft-due-time').fill('07:31'); await tap(pg, '#ft-page [data-ft-dueset]')
        r = await pg.evaluate(REC); said = await pg.evaluate(TOAST)
        step('passed' in said and r['time'] == '' and await pg.evaluate(SHEET), f'foreman: a time that has already passed is refused and the sheet stays ({said!r})')
        await pg.evaluate(HUSH)
        end = next(t for t in due['times'] if t[0] == 'End of Day')
        await tap(pg, '#ft-page [data-ft-time]', 2)
        r = await pg.evaluate(REC); rows = await pg.evaluate(ROWS)
        step(r['due'] == due['td'] and r['time'] == end[1] and not await pg.evaluate(SHEET) and rows[1].startswith('Due Today, '), f"foreman: one tap on End of Day sets today at closing time and closes the sheet ({rows[1]!r})")
        await pg.evaluate(HUSH)

        # ---- 3. one tap on a face, a note, steps, Photo Required
        await pg.evaluate("() => { const b = [...document.querySelectorAll('#ft-page [data-ft-face]')].find(x => /Alberto/.test(x.dataset.ftFace)); b && b.setAttribute('data-walk', '1'); }")
        await tap(pg, '#ft-page [data-walk="1"]')
        rows = await pg.evaluate(ROWS); bar = await pg.evaluate(BAR); r = await pg.evaluate(REC)
        step(rows[0] == 'Assigned To Alberto Not sent yet' and bar[-1] == 'Send to Alberto' and r['hand'] == '', f'foreman: a tap on Alberto picks him, says Not sent yet and makes the button Send to Alberto; nothing is sent yet ({rows[0]!r}, {bar})')
        await typ(pg, '#ft-who-note', NOTE, enter=False)
        for s_ in ('Count what is left in the van', 'Get two boxes from the yard', 'Bring them to the third floor'):
            await typ(pg, '#ft-step', s_)
        keeps = await pg.evaluate("() => (document.activeElement || {}).id === 'ft-step'")
        r = await pg.evaluate(REC)
        step(len(r['steps']) == 3 and keeps, f"foreman: three sub tasks are three lines and three taps of Enter; the box keeps the keyboard ({len(r['steps'])})")
        names = await pg.evaluate("() => ({ heads: [...document.querySelectorAll('#ft-page .ft-h > span:first-child')].map(h => h.innerText.trim()), box: (document.getElementById('ft-step') || {}).placeholder || '', x: (document.querySelector('#ft-page [data-ft-stepx]') || { getAttribute: () => '' }).getAttribute('aria-label') })")
        step('Sub Tasks' in names['heads'] and names['box'] == 'Add a sub task' and names['x'] == 'Remove Sub Task' and 'Steps' not in names['heads'], f"foreman: they are called Sub Tasks, in the heading, the box and the remove button ({names})")
        kept = await pg.evaluate("() => (document.getElementById('ft-who-note') || {}).value || ''")
        step(kept == NOTE, f'foreman: the note for Alberto is still there after adding steps ({kept!r})')
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        det = await pg.evaluate("() => [...document.querySelectorAll('#ft-page .ft-facts .ft-fact')].map(l => [l.querySelector('.ft-fl2').innerText.trim(), l.querySelector('.ft-fin').placeholder])")
        step([d[0] for d in det] == ['Where', 'What You Need', 'Done Means', 'Watch Out'] and all(d[1] for d in det), f"foreman: Details asks the four things a task is usually missing, each one optional line with a hint ({det})")
        for fid, val in (('place', PLACE), ('need', NEED)):
            await pg.locator(f'#ft-f-{fid}').fill(val); await pg.evaluate("i => document.getElementById('ft-f-' + i).dispatchEvent(new Event('change', { bubbles: true }))", fid); await pg.wait_for_timeout(150)
        fx = await pg.evaluate("() => { const r = tkResolve(ftKey).rec; return [r.place || '', r.need || '', r.doneMeans || '', r.care || '']; }")
        step(fx == [PLACE, NEED, '', ''], f"foreman: where and what you need are kept as typed; the two left empty stay empty ({fx})")
        await tap(pg, '#ft-page label.ft-sw:has(#ft-needphoto)')
        r = await pg.evaluate(REC)
        step(r['photo'], 'foreman: Photo Required switches on')
        await pg.evaluate(HUSH); money.append(await pg.evaluate(PAGE)); await shot(pg, '3_filled')
        await tap(pg, '#ft-page .ft-face[data-ft-open="who"]')
        grp = await pg.evaluate("() => [...document.querySelectorAll('#ft-page .ft-sheet .ft-gh')].map(g => g.innerText.trim())")
        step(grp[:1] == ['On This Job'] and grp[-1:] == ['Office'], f'foreman: More lists the job\'s own people first and the office last ({grp})')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the people sheet does not scroll sideways')
        await pg.evaluate("() => { ftSheet = ''; ftDraw(); }")

        # ---- 4. Send
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(500)
        said = await pg.evaluate(TOAST)
        step(not await pg.evaluate(OPEN) and 'Alberto' in said and 'Open' in said, f'foreman: Send to Alberto goes back to the chat and says what happened, with Open ({said[:70]!r})')
        await pg.evaluate(HUSH)
        await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].reverse().find((x) => x.innerText.includes(t)); const c = r && r.querySelector('[data-msgtaskopen]'); c && c.setAttribute('data-walk', '2'); }", LINE)
        await tap(pg, '[data-walk="2"]'); await pg.wait_for_timeout(500)
        rows = await pg.evaluate(ROWS); bar = await pg.evaluate(BAR); r = await pg.evaluate(REC)
        step(r['hand'] == 'offered' and r['to'] == 'Alberto' and r['note'] == NOTE and r['owner'] == 'Angel', f"the record: offered to Alberto with the note, still Angel's until he accepts ({r['hand']}, {r['to']}, owner {r['owner']})")
        who = await pg.evaluate(WHO); chips = await pg.evaluate(CHIPS)
        step(chips[:1] == ['Waiting on Alberto'] and who == 'Alberto Not seen yet' and bar == ['Reassign', 'Remind Alberto'],
             f'foreman: Open Task on the chat line says where it stands in one line (Waiting on Alberto; Alberto, not seen yet), and the button is Remind, not Mark Done ({chips}, {who!r}, {bar})')
        where = await pg.evaluate(WHERE); facts = await pg.evaluate(FACTS); txt = await pg.evaluate(PAGE)
        step(where.startswith(PLACE + ' \u00b7 ') and facts[:1] == ['What You Need ' + NEED] and 'Done Means' not in txt and 'Watch Out' not in txt,
             f"foreman: where is under the task's name with the job after it, what you need is a line, and a detail nobody filled in is not shown ({where!r}, {facts})")
        calls = await pg.evaluate("() => [...document.querySelectorAll('#ft-page .ft-who2 .ft-pillb')].map(b => b.innerText.trim())")
        step(calls == ['Call', 'Message'] and '\nSTA-' not in txt and 'Came From' not in txt, f"foreman: Call and Message are named buttons beside Alberto; the task number and where it came from are not on the page ({calls})")
        say = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-say') || {}).innerText || '').trim()")
        left = await pg.evaluate("() => { const r = [...document.querySelectorAll('#ft-page .ft-card .ft-row')].find(x => /^Due/.test(x.innerText.trim())); return r ? r.innerText.replace(/\\s+/g, ' ').trim() : ''; }")
        proof = [r_ for r_ in rows if r_.startswith('Photo')]
        prog = await pg.evaluate("() => { const i = document.querySelector('#ft-page .ft-prog i'); return i ? i.style.width : null; }")
        step(say == NOTE and re.search(r'(min|h) left$', left) and proof == ['Photo Required'] and prog == '0%',
             f"foreman: the page also says what he told him, how long is left, that a photo is required and how far along it is ({say!r}, {left!r}, {proof}, {prog})")
        f = await pg.evaluate(FORM)
        step(not f['title'] and not f['sw'] and not f['faces'] and not f['add'] and not f['tap'] and f['name'] == LINE and f['edit'],
             f"foreman: a task that exists opens to read, not as the form: its name, its lines and an Edit button; no boxes, switches or faces ({f})")
        hrow = await pg.evaluate("() => ((document.querySelector('#ft-page [data-ft-open=hist]') || {}).innerText || '').replace(/\\s+/g, ' ').trim()")
        hist, _ = await read_hist(pg)
        step(hrow.startswith('History') and any(h.startswith('Angel sent it to Alberto') for h in hist) and any(h.startswith('Angel made this task') for h in hist) and not any('due' in h or 'Where' in h for h in hist),
             f"foreman: History is one row; a tap opens who made it and who it was sent to; what he set while making it is not listed as an edit ({hrow!r}, {hist})")
        await shot(pg, '4_waiting')
        await tap(pg, '#ft-page [data-ft-go]')
        bar = await pg.evaluate(BAR); r = await pg.evaluate(REC)
        step(r['nudged'] and bar == ['Reassign', 'Reminded (off)'], f'foreman: one reminder, then the button is spent ({bar})')
        await pg.evaluate(HUSH)
        await tap(pg, '#ft-page [data-ft-reassign]')
        r = await pg.evaluate(REC); f = await pg.evaluate(FORM); said = await pg.evaluate(TOAST)
        me_on = await pg.evaluate("() => { const f = document.querySelector('#ft-page .ft-face.on'); return f ? f.innerText.trim().split('\\n').pop() : ''; }")
        step(r['hand'] == 'withdrawn' and f['head'] == 'Edit Task' and f['faces'] > 1 and me_on == 'Me' and said.strip() == 'Pick who gets it',
             f"foreman: Reassign takes it back and opens on who gets it next, his own face on until he picks ({r['hand']}, {me_on!r}, {said!r})")
        await pg.evaluate(HUSH)
        await tap(pg, '#ft-page [data-ft-back]')
        who = await pg.evaluate(WHO); chips = await pg.evaluate(CHIPS)
        step(await pg.evaluate(OPEN) and who == '' and chips[:1] == ['Not Started'], f'foreman: backing out leaves it his: no other person on the page, Not Started ({who!r}, {chips})')
        await pg.evaluate(HUSH)

        # ---- 4b. Edit: the form comes back, each change is kept and each is a line in History
        f = await pg.evaluate(FORM)
        step(f['edit'] and not f['faces'] and not f['title'], f'foreman: his own task still reads; changing it starts with Edit ({f})')
        await tap(pg, '#ft-page [data-ft-edit]')
        f = await pg.evaluate(FORM); bar = await pg.evaluate(BAR)
        step(f['title'] and f['sw'] >= 2 and f['faces'] > 1 and f['add'] and f['head'] == 'Edit Task' and bar == ['Save Changes'],
             f"foreman: Edit opens the form, headed Edit Task, with one button, Save Changes ({f}, {bar})")
        await shot(pg, '4b_edit')
        await tap(pg, '#ft-page [data-ft-open="due"]'); await tap(pg, '#ft-page [data-ft-time]', 3); await pg.evaluate(HUSH)
        await tap(pg, '#ft-page label.ft-sw:has(#ft-urgent)'); await pg.evaluate(HUSH)
        for name_ in (LINE + ' today', LINE):
            await pg.locator('#ft-title').fill(name_); await pg.evaluate("() => document.getElementById('ft-title').dispatchEvent(new Event('change', { bubbles: true }))")
            await pg.wait_for_timeout(200); await pg.evaluate(HUSH)
        await pg.locator('#ft-f-care').fill(CARE); await pg.evaluate("() => document.getElementById('ft-f-care').dispatchEvent(new Event('change', { bubbles: true }))"); await pg.wait_for_timeout(150)
        r = await pg.evaluate(REC)
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(300)
        said = await pg.evaluate(TOAST); f = await pg.evaluate(FORM); rows = await pg.evaluate(ROWS)
        step(r['time'] == '' and said.strip() == 'Changes saved' and await pg.evaluate(OPEN) and not f['title'] and f['edit'] and 'Urgent' in await pg.evaluate(CHIPS),
             f"foreman: Save Changes goes back to the task as it now reads and says so in one short line ({said!r}, {rows})")
        await pg.evaluate(HUSH); money.append(await pg.evaluate(PAGE)); await shot(pg, '4c_saved')
        facts = await pg.evaluate(FACTS)
        step('Watch Out ' + CARE in facts, f"foreman: the detail he added in Edit is on the task now ({facts})")
        hist, when = await read_hist(pg, '4d_history')
        want = ('Angel added Watch Out', 'Angel renamed it', 'Angel marked it urgent', 'Angel removed the due time', 'Angel took it back', 'Angel reminded Alberto')
        step(all(any(h.startswith(w) for h in hist) for w in want) and any(h.startswith('Angel removed the due time') and 'was' in h for h in hist) and hist[0].startswith('Angel added Watch Out') and CARE in hist[0],
             f"foreman: every edit is a line in History with who, what it was and when, newest first ({hist[:6]})")
        step(all(re.search(r'\d', w) for w in when) and len(when) == len(hist) and len(hist) > 0, f'foreman: each History line carries its time ({when[:3]})')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the page with History does not scroll sideways')
        await tap(pg, '#ft-page [data-ft-edit]'); await tap(pg, '#ft-page [data-ft-back]')
        f = await pg.evaluate(FORM)
        step(await pg.evaluate(OPEN) and not f['title'] and f['edit'], 'foreman: Back from Edit goes back to the task, not out of it')
        await tap(pg, '#ft-page [data-ft-edit]')
        await pg.evaluate("() => { const b = [...document.querySelectorAll('#ft-page [data-ft-face]')].find(x => /Alberto/.test(x.dataset.ftFace)); b && b.setAttribute('data-walk', '3'); }")
        await tap(pg, '#ft-page [data-walk="3"]'); await typ(pg, '#ft-who-note', NOTE, enter=False)
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(400)
        said = await pg.evaluate(TOAST); r = await pg.evaluate(REC)
        step(r['hand'] == 'offered' and await pg.evaluate(OPEN) and said.strip() == 'Sent to Alberto', f'foreman: sent again from Edit, the page stays, one short line says so and nothing covers it ({said!r})')
        await pg.evaluate(HUSH)

        # ---- 4e. a sub task has its own person and its own time; given to someone else it is on their To Do
        SUB = 'Get two boxes from the yard'
        await tap(pg, '#ft-page .ft-body [data-ft-sub="1"]')
        sh = await pg.evaluate("() => ({ head: ((document.querySelector('#ft-page .ft-st') || {}).innerText || '').trim(), name: ((document.querySelector('#ft-page .ft-sheet .ft-subn') || {}).innerText || '').trim(), state: ((document.querySelector('#ft-page .ft-substate') || {}).innerText || '').trim(), faces: [...document.querySelectorAll('#ft-page [data-ft-subface]')].map(b => b.innerText.trim().split('\\n').pop()) })")
        step(sh['head'] == 'Sub Task' and sh['name'] == SUB and sh['state'] == 'Not Done' and sh['faces'][:1] == ['Alberto'] and 'Satish' in sh['faces'],
             f"foreman: tapping a sub task opens what there is to know about it: its name, where it stands, who has it, with the job's people to give it to ({sh})")
        await pg.evaluate("() => { const b = [...document.querySelectorAll('#ft-page [data-ft-subface]')].find(x => /Satish/.test(x.dataset.ftSubface)); b && b.setAttribute('data-walk', '4'); }")
        await tap(pg, '#ft-page [data-walk="4"]')
        await tap(pg, '#ft-page [data-ft-subdue]'); await tap(pg, '#ft-page [data-ft-day]', 1); await tap(pg, '#ft-page [data-ft-time]', 0); await pg.evaluate(HUSH)
        rows = await pg.evaluate("() => [...document.querySelectorAll('#ft-page .ft-sheet .ft-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())")
        step(rows[0] == 'Assigned To Satish Not sent yet' and rows[-1].startswith('Due Tomorrow, '), f'foreman: he picks Satish and tomorrow first thing for that one sub task; nothing is sent yet ({rows})')
        await shot(pg, '4e_sub_task')
        await typ(pg, '#ft-sub-note', 'Ask Manny at the yard', enter=False)
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        await tap(pg, '#ft-page [data-ft-subsend]'); await pg.wait_for_timeout(300)
        said = await pg.evaluate(TOAST); subs = await pg.evaluate(SUBS)
        kid = await pg.evaluate("() => { const R = tkResolve(ftKey), p = DB.projects.find(q => q.id === R.x.projectId), q = R.rec.checklist[1], a = (p.actions || []).find(y => y.id === q.taskId), H = (a || {}).handoff || {}; return a ? { title: a.title, sub: (a.source || {}).subOf === R.rec.id, hand: H.state || '', to: H.to || '', note: H.note || '', due: a.due, tom: iso(addDays(parse(today()), 1)), time: a.dueTime || '', mine: a.assignee } : null; }")
        step(said.strip() == 'Sent to Satish' and not await pg.evaluate(SHEET) and bool(kid) and kid['title'] == SUB and kid['sub'] and kid['hand'] == 'offered' and kid['to'] == 'Satish' and kid['due'] == kid['tom'] and bool(kid['time']) and kid['note'] == 'Ask Manny at the yard',
             f"foreman: Send to Satish makes it Satish's own task, tied to this one, with its day, hour and note ({said!r}, {kid})")
        step('Satish' in subs[1] and 'Tomorrow' in subs[1] and 'Not seen yet' in subs[1], f"foreman: the sub task's line now carries his name, its time and that he has not seen it ({subs[1]!r})")
        warn = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-subwarn') || {}).innerText || '').replace(/\\s+/g, ' ').trim()")
        step(warn == '1 sub task is due after this task' and 'After the task is due' in subs[1] and 'Alberto' in subs[0] and 'Alberto' in subs[2],
             f"foreman: a sub task due after the task says so, and every sub task carries a name ({warn!r}, {subs})")
        carried = await pg.evaluate("() => { const R = tkResolve(ftKey), p = DB.projects.find(q => q.id === R.x.projectId), a = (p.actions || []).find(y => y.id === R.rec.checklist[1].taskId); return [a.place || '', a.need || '', a.care || '', a.priority || '']; }")
        step(carried[:3] == [PLACE, NEED, CARE] and carried[3] != 'high', f"the record: the sub task carries the task's where, what you need and watch out, so it stands alone; it does not borrow Urgent ({carried})")
        hist, _ = await read_hist(pg)
        step(any(h.startswith('Angel gave a sub task to Satish') and SUB in h for h in hist), f'foreman: giving a sub task away is a line in History ({hist[:2]})')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the page with a sub task line does not scroll sideways')
        await shot(pg, '4f_sub_sent')

        # ---- 5. the crew member, in Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'es'; save(); }")
        await sign_in(pg, 'u_alberto'); await pg.evaluate(HUSH)
        got = await open_from_todo(pg)
        step(got, 'crew: the task opens from its row on To Do')
        if not got:
            await pg.evaluate("() => { const t = tkAll({ open: true }).find(x => /screws/.test(x.title)); t && tkSheet(t.key); }"); await pg.wait_for_timeout(400)
        # what Angel wrote is in English: with no translator on this copy the page offers Traducir and says why it cannot
        trb = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-trb') || {}).innerText || '').trim()")
        await tap(pg, '#ft-page [data-ft-translate]'); said = await pg.evaluate(TOAST)
        step(trb == 'Traducir' and 'traducir' in said.lower(), f"crew: what the foreman wrote is in English; the page offers Traducir, and with no translator it says so ({trb!r}, {said[:50]!r})")
        await pg.evaluate(HUSH)
        await pg.evaluate("() => { MSG_TRANSLATE = async (t, to) => (to === 'es' ? '[es] ' : '[en] ') + t; }")
        await tap(pg, '#ft-page [data-ft-translate]'); await pg.wait_for_timeout(500); await pg.evaluate(HUSH)
        tr = await pg.evaluate("() => ({ title: ((document.querySelector('#ft-page .ft-title') || {}).innerText || '').trim(), say: ((document.querySelector('#ft-page .ft-say') || {}).innerText || '').trim(), where: ((document.querySelector('#ft-page .ft-wplace') || {}).innerText || '').trim(), sub: ((document.querySelector('#ft-page .ft-stt') || {}).innerText || '').trim(), btn: ((document.querySelector('#ft-page .ft-trb') || {}).innerText || '').trim(), kept: Object.keys(((tkResolve(ftKey).rec.tr || {}).es) || {}).length })")
        step(tr['title'] == '[es] ' + LINE and tr['say'] == '[es] ' + NOTE and tr['where'] == '[es] ' + PLACE and tr['sub'].startswith('[es] ') and tr['btn'] == 'Traducido \u00b7 Ver Original' and tr['kept'] >= 5,
             f"crew: with a translator, the task, the note, where and the sub tasks read in his language, marked Traducido, and the translation is kept on the task ({tr})")
        await tap(pg, '#ft-page [data-ft-orig]')
        o = await pg.evaluate("() => [((document.querySelector('#ft-page .ft-title') || {}).innerText || '').trim(), ((document.querySelector('#ft-page .ft-trb') || {}).innerText || '').trim()]")
        await tap(pg, '#ft-page [data-ft-orig]')
        step(o == [LINE, 'Ver Traducci\u00f3n'], f"crew: the original is one tap away, and one tap back ({o})")
        txt = await pg.evaluate(PAGE); bar = await pg.evaluate(BAR); who = await pg.evaluate(WHO)
        big = await pg.evaluate("() => { const s = document.querySelector('#ft-page .ft-say'); return s ? [s.innerText.trim(), parseFloat(getComputedStyle(s).fontSize)] : ['', 0]; }")
        step(who.startswith('De Angel Enviado ') and 'te dio' not in txt and big[0] == '[es] ' + NOTE and big[1] >= 18, f'crew: one line says who it is from and when, and his note is in the biggest words under the name ({who!r}, {big})')
        step(bar == ['No Puedo', 'Entendido'], f'crew: two buttons, No Puedo and Entendido ({bar})')
        lock = await pg.evaluate("() => ({ title: !!document.querySelector('#ft-page #ft-title'), sw: document.querySelectorAll('#ft-page .ft-sw').length, stepx: document.querySelectorAll('#ft-page [data-ft-stepx]').length, more: !!document.querySelector('#ft-page [data-ft-more]'), edit: !!document.querySelector('#ft-page [data-ft-edit]'), open: document.querySelectorAll('#ft-page .ft-card [data-ft-open]').length, add: !!document.querySelector('#ft-page #ft-step'), code: (document.querySelector('#ft-page .ft-code') || {}).innerText || '' })")
        step(not any(lock.values()), f'crew: nothing the foreman set can be changed here: no rename, no switches, no remove, no add, no menu, no Edit, no task number ({lock})')
        hist, _ = await read_hist(pg)
        step('Historial' in txt and any(h.startswith('Angel la envió a Alberto') for h in hist) and not any(re.search(r'\b(sent it to|renamed it|marked it urgent|was)\b', h) for h in hist),
             f'crew: History is on his page too, in Spanish ({hist[:4]})')
        step('Foto Obligatoria' in txt.replace('\n', ' ') and 'Vence' in txt and 'D\u00f3nde' not in txt and 'Lo que Necesitas' in txt, 'crew: it says when it is due, that a photo is required and what he needs, as plain lines')
        subs = await pg.evaluate(SUBS)
        step('Subtareas' in txt and 'Pasos' not in txt and 'Satish' in subs[1], f'crew: the list inside the task is headed Subtareas, and he can see the one Satish has ({subs[1]!r})')
        eng = [w for w in ('Assigned To', 'Due', 'Steps', 'Sub Tasks', 'Notes and Photos', 'Photo', 'Required', "Can't Do It", 'Got It', 'From', 'Sent', 'Call', 'Message', 'History', 'What You Need', 'Watch Out', 'Holds Up', 'Starts', 'Nobody Yet', 'After the task is due') if re.search(r'(^|\n|\s)' + re.escape(w) + r'(\n|\s|$)', txt)]
        step(not eng, f'crew: the page\'s own words are in Spanish ({eng})')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'crew: the page does not scroll sideways')
        money.append(txt); await shot(pg, '5_crew_offered')
        await tap(pg, '#ft-page [data-ft-open="decline"]')
        cant = await pg.evaluate("() => ({ why: [...document.querySelectorAll('#ft-page [data-ft-why]')].map(b => b.innerText.trim()), off: (document.querySelector('#ft-page [data-ft-declineset]') || {}).disabled, head: (document.querySelector('#ft-page .ft-st') || {}).innerText })")
        step(cant['head'] == 'No Puedo' and len(cant['why']) == 5 and cant['off'] is True, f"crew: No Puedo asks what stops the work from five big choices, and cannot be sent empty ({cant['why']})")
        await shot(pg, '6_crew_cant')
        await pg.evaluate("() => { ftSheet = ''; ftDraw(); }")
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(400)
        r = await pg.evaluate(REC); bar = await pg.evaluate(BAR); said = await pg.evaluate(TOAST); txt = await pg.evaluate(PAGE)
        step(r['hand'] == 'accepted' and r['owner'] == 'Alberto' and await pg.evaluate(OPEN) and said.strip() == 'Ya es tuya', f'crew: Entendido makes it his, the page stays and one short line says so ({said!r})')
        step(bar[0] == 'Problema' and bar[1] == 'Agregar una Foto' and bar[2] in ('Foto y Terminar', 'Marcar Terminado') and 'De Angel' in txt.replace('\n', ' '), f'crew: now it reads De Angel, with Problema, the camera and the finish button ({bar})')
        step(bar[2] == 'Foto y Terminar', f'crew: with a photo required and none on the task, the button says the photo comes first ({bar[2]!r})')
        await pg.evaluate(HUSH)
        await tap(pg, '#ft-page [data-ft-step="0"]')
        r = await pg.evaluate(REC)
        step(r['steps'] == [True, False, False], f"crew: he ticks a sub task ({r['steps']})")
        await tap(pg, '#ft-page [data-ft-go]')
        ask = await pg.evaluate("() => ({ head: (document.querySelector('#ft-page .ft-st') || {}).innerText || '', btn: [...document.querySelectorAll('#ft-page .ft-sheet button')].map(b => b.innerText.trim()) })")
        r = await pg.evaluate(REC)
        step(ask['head'].replace('\n', ' ') == '2 Subtareas sin Terminar' and ask['btn'] == ['Volver', 'Terminar Igual'] and not r['done'], f"crew: finishing with two sub tasks open asks once, in his words, and nothing is closed yet ({ask})")
        await shot(pg, '7_crew_steps_open')
        await tap(pg, '#ft-page [data-ft-scrimx]')
        step(not await pg.evaluate(SHEET) and not (await pg.evaluate(REC))['done'], 'crew: Volver goes back to the task, still open')
        await tap(pg, '#ft-page [data-ft-open="problem"]'); await tap(pg, '#ft-page [data-ft-why]', 0)
        send = await pg.evaluate("() => (document.querySelector('#ft-page [data-ft-problemset]') || {}).innerText || ''")
        step(send.strip() == 'Enviar a Angel', f'crew: Problema names who it goes to ({send!r})')
        await shot(pg, '8_crew_problem')
        await tap(pg, '#ft-page [data-ft-problemset]'); await pg.wait_for_timeout(300)
        r = await pg.evaluate(REC); txt = await pg.evaluate(PAGE)
        made = await pg.evaluate("() => { const R = tkResolve(ftKey), p = DB.projects.find(q => q.id === R.x.projectId), a = (p.actions || []).find(q => q.id === (R.rec.stuck || {}).taskId); return a ? { title: a.title, to: a.assignee, pri: a.priority, due: a.due, td: today(), hand: (a.handoff || {}).state || '' } : null; }")
        step(bool(r['stuck']) and bool(made) and made['to'] == 'Angel' and made['pri'] == 'high' and made['due'] == made['td'] and made['title'].startswith('Blocked:') and not made['hand'],
             f"crew: the problem makes a task for Angel, high, due today, his at once ({made})")
        step('Problema' in txt and 'Angel lo tiene' in txt.replace('\n', ' '), 'crew: the page shows the problem and that Angel has it')
        await pg.evaluate(HUSH); money.append(txt); await shot(pg, '9_crew_stuck')
        await pg.evaluate("() => { MSG_TRANSLATE = null; }")
        await pg.evaluate("() => { const b = document.querySelector('#ft-page .ft-body'); b && (b.scrollTop = 0); }")
        await tap(pg, '#ft-page [data-ft-msg]'); await pg.wait_for_timeout(500)
        chat = await pg.evaluate("() => ({ page: !!document.getElementById('ft-page'), chat: !!(document.getElementById('fc-chat') && document.getElementById('fc-chat').getClientRects().length), top: (document.getElementById('fa-top') || {}).innerText || '', box: !!document.getElementById('fc-text') })")
        step(not chat['page'] and chat['chat'] and chat['box'] and 'Angel' in chat['top'], f"crew: the message button beside the giver's name opens his chat with Angel ({chat['top'][:40]!r})")

        # ---- 6. the foreman sees it
        await sign_in(pg, 'u_angel'); await pg.evaluate(HUSH)
        if await pg.locator('#ft-page [data-ft-back]').count(): await tap(pg, '#ft-page [data-ft-back]')
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        todo = await pg.evaluate("() => (document.getElementById('fa-todo') || {}).innerText || ''")
        step('Blocked: We are short' in todo, 'foreman: the problem is on his To Do')
        await pg.evaluate("() => { const t = tkAll({}).find(x => x.title === '%s'); t && tkSheet(t.key); }" % LINE); await pg.wait_for_timeout(500)
        rows = await pg.evaluate(ROWS); txt = await pg.evaluate(PAGE)
        who = await pg.evaluate(WHO); chips = await pg.evaluate(CHIPS)
        bar = await pg.evaluate(BAR)
        stk = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-stuck') || {}).innerText || '').replace(/\\s+/g, ' ').trim()")
        step(stk.startswith('Alberto is stuck: Waiting on material Since ') and stk.endswith('Waiting on you') and who.startswith('Alberto Accepted') and chips[:1] == ['Stuck'] and bar == ['Problem Solved'],
             f'foreman: the task says who is stuck, why, since when and that it waits on him, above everything; his button is Problem Solved, not Finish ({chips}, {stk!r}, {bar})')
        await pg.evaluate("() => { const R = tkResolve(ftKey); R.rec.dueTime = '07:31'; ftDraw(); }")
        rows = await pg.evaluate(ROWS)
        chips = await pg.evaluate(CHIPS)
        step('Late' in chips and re.search(r'Late by \d+ (min|h)$', rows[0]), f'foreman: a task past its hour says Late at the top and by how much on the Due line ({chips}, {rows[0]!r})')
        money.append(await pg.evaluate(PAGE)); await shot(pg, '10_foreman_late')
        await tap(pg, '#ft-page [data-ft-solved]'); await pg.wait_for_timeout(400)
        said = await pg.evaluate(TOAST); chips = await pg.evaluate(CHIPS); bar = await pg.evaluate(BAR)
        sol = await pg.evaluate("() => { const R = tkResolve(ftKey), p = DB.projects.find(q => q.id === R.x.projectId), K = R.rec.stuck || {}, a = (p.actions || []).find(q => q.id === K.taskId); return { by: K.solvedBy || '', prob: a ? a.status : '', banner: !!document.querySelector('#ft-page .ft-stuck') }; }")
        step(sol['by'] == 'Angel' and sol['prob'] == 'done' and not sol['banner'] and 'Stuck' not in chips and said.strip() == 'Alberto can go on' and bar == ['Mark Done'],
             f"foreman: Problem Solved closes the problem, the task is no longer stuck, one short line says Alberto can go on, and closing it for him is a quiet button, not the black one ({sol}, {chips}, {said!r}, {bar})")
        await pg.evaluate(HUSH)
        hist, _ = await read_hist(pg)
        step(any(h.startswith('Angel solved the problem') for h in hist), f'foreman: clearing the problem is a line in History ({hist[:2]})')
        step(not any(MONEY.search(t or '') for t in money), 'no dollar amount on any of these pages')

        # ---- 7. the platform keeps its own sheet
        key = await pg.evaluate("() => ftKey")
        await tap(pg, '#ft-page [data-ft-back]')
        plat = await pg.evaluate("k => { localStorage.setItem('sd.fieldapp', '0'); try { tkSheet(k); const m = document.getElementById('mbm'); return { sheet: !!(m && m.getClientRects().length), page: !!document.getElementById('ft-page') }; } finally { localStorage.setItem('sd.fieldapp', '1'); } }", key)
        step(plat['sheet'] and not plat['page'], f'with the field app off, the same task opens in the platform\'s sheet, untouched ({plat})')

        # ---- 8. a change after he took it is said at the top of his page, once
        await pg.evaluate("() => { const t = tkAll({}).find(x => x.title === '%s'); t && tkSheet(t.key); }" % LINE); await pg.wait_for_timeout(400)
        await tap(pg, '#ft-page [data-ft-edit]'); await tap(pg, '#ft-page label.ft-sw:has(#ft-urgent)'); await pg.evaluate(HUSH)
        await tap(pg, '#ft-page [data-ft-go]'); await tap(pg, '#ft-page [data-ft-back]')
        await sign_in(pg, 'u_alberto'); await pg.evaluate(HUSH)
        await open_from_todo(pg)
        chg = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-banner.ft-changed') || {}).innerText || '').replace(/\\s+/g, ' ').trim()")
        step('Cambió desde la última vez' in chg and 'Angel quitó lo urgente' in chg, f'crew: what the foreman changed since he last looked is said at the top of his page ({chg!r})')
        await shot(pg, '11_crew_changed')
        await tap(pg, '#ft-page [data-ft-back]'); await open_from_todo(pg)
        again = await pg.evaluate("() => !!document.querySelector('#ft-page .ft-banner.ft-changed')")
        step(await pg.evaluate(OPEN) and not again, 'crew: once he has seen it, it is not said again; it stays in History')
        # Call: the dialler when a number is on file (caught here, not dialled); the chat with that person when not
        ph = await pg.evaluate("() => { window.__dial = []; ftDial = (n) => void window.__dial.push(n); const u = DB.users.find(x => x.id === 'u_angel'); window.__ph = u.phone || ''; u.phone = '(917) 555-0100'; return u.phone; }")
        await tap(pg, '#ft-page [data-ft-call]'); await pg.wait_for_timeout(300)
        dial = await pg.evaluate("() => window.__dial")
        step(dial == ['9175550100'] and await pg.evaluate(OPEN), f"crew: Llamar dials Angel's number when one is on file ({len(dial)} call)")
        await pg.evaluate("() => { DB.users.find(x => x.id === 'u_angel').phone = ''; }")
        await tap(pg, '#ft-page [data-ft-call]'); await pg.wait_for_timeout(500)
        said = await pg.evaluate(TOAST)
        chat = await pg.evaluate("() => ({ page: !!document.getElementById('ft-page'), chat: !!(document.getElementById('fc-chat') && document.getElementById('fc-chat').getClientRects().length), top: (document.getElementById('fa-top') || {}).innerText || '' })")
        await pg.evaluate("() => { DB.users.find(x => x.id === 'u_angel').phone = window.__ph; }")
        step(not chat['page'] and chat['chat'] and 'Angel' in chat['top'] and 'Angel' in said, f"crew: with no number on file, Llamar opens his chat with Angel and says why ({said[:60]!r})")
        await pg.evaluate(HUSH)
        if await pg.locator('#ft-page [data-ft-back]').count(): await tap(pg, '#ft-page [data-ft-back]')

        # ---- 8b. the person a sub task was given to finds it, sees what it is part of, and finishing it ticks the line
        await sign_in(pg, 'u_satish'); await pg.evaluate(HUSH)
        got = await open_from_todo(pg, 'two boxes from the yard')
        step(got, "Satish: the sub task is on his To Do as a task of his own")
        if not got:
            await pg.evaluate("() => { const t = tkAll({ open: true }).find(x => /two boxes from the yard/.test(x.title)); t && tkSheet(t.key); }"); await pg.wait_for_timeout(400)
        who = await pg.evaluate(WHO); rows = await pg.evaluate(ROWS); say = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-say') || {}).innerText || '').trim()")
        part = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-partof') || {}).innerText || '').replace(/\\s+/g, ' ').trim()")
        where = await pg.evaluate(WHERE); facts = await pg.evaluate(FACTS); chips = await pg.evaluate(CHIPS)
        step(who.startswith('From Angel Sent ') and say == 'Ask Manny at the yard' and part.startswith('Part Of ' + LINE + ' Due ') and where.startswith(PLACE) and 'What You Need ' + NEED in facts and 'Urgent' not in chips,
             f"Satish: it stands alone: who gave it, what he was told, where, what he needs, and what it is part of with when that is due ({who!r}, {say!r}, {part!r}, {where!r})")
        await shot(pg, '12_sub_task_page')
        await tap(pg, '#ft-page [data-ft-parent]'); await pg.wait_for_timeout(300)
        t1 = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-title') || {}).innerText || '').trim()")
        await tap(pg, '#ft-page [data-ft-back]'); await pg.wait_for_timeout(300)
        t2 = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-title') || {}).innerText || '').trim()")
        step(t1 == LINE and t2 == SUB, f'Satish: Part Of opens the task it belongs to, and Back returns to his sub task ({t1[:30]!r}, {t2!r})')
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(300); await pg.evaluate(HUSH)
        bar = await pg.evaluate(BAR)
        if bar and bar[-1] != 'Mark Done':
            await pg.evaluate("() => { const R = tkResolve(ftKey); tkAddPhoto(R, 'data:image/gif;base64,R0lGODlhAQABAAAAACwAAAAAAQABAAA='); save(); ftDraw(); }")
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(600); await pg.evaluate(HUSH)
        par = await pg.evaluate("() => { const t = tkAll({}).find(x => x.title === '%s'), q = tkResolve(t.key).rec.checklist[1]; return { done: !!q.done, by: q.by || '' }; }" % LINE)
        step(par['done'] and par['by'] == 'Satish', f"Satish: finishing his task ticks the sub task on the task it is part of, under his name ({par})")
        await sign_in(pg, 'u_angel'); await pg.evaluate(HUSH)
        await pg.evaluate("() => { const t = tkAll({}).find(x => x.title === '%s'); t && tkSheet(t.key); }" % LINE); await pg.wait_for_timeout(400)
        subs = await pg.evaluate(SUBS); n = await pg.evaluate("() => ((document.querySelector('#ft-page .ft-hn') || {}).innerText || '').trim()")
        step(n == '2/3' and 'Satish' in subs[1], f"foreman: his page shows two of three done and who did the second ({n}, {subs[1]!r})")
        await shot(pg, '13_foreman_progress')
        await tap(pg, '#ft-page [data-ft-back]')

        # ---- 9. finishing a task is a line in History too
        await sign_in(pg, 'u_angel'); await pg.evaluate(HUSH)
        k2 = await pg.evaluate("() => { const m = crCreateTask({ title: 'Sweep the stoop before the walkthrough', for: 'firm' }); save(); const t = tkAll({}).find(x => x.id === m.rec.id); tkSheet(t.key); return t.key; }"); await pg.wait_for_timeout(400)
        f = await pg.evaluate(FORM); bar = await pg.evaluate(BAR)
        step(not f['title'] and f['edit'] and bar == ['Add a Photo', 'Mark Done'], f'foreman: his own task from the list reads, with Edit and Mark Done ({bar})')
        await tap(pg, '#ft-page [data-ft-go]'); await pg.wait_for_timeout(500); await pg.evaluate(HUSH)
        await pg.evaluate("k => ftOpen(k)", k2); await pg.wait_for_timeout(300)
        hist, _ = await read_hist(pg); f = await pg.evaluate(FORM); bar = await pg.evaluate(BAR)
        step(hist[:1] and hist[0].startswith('Angel finished it') and not f['edit'] and not bar, f'foreman: once done it says who finished it, and there is nothing left to edit or press ({hist[:2]}, {bar})')
        if await pg.evaluate(OPEN): await tap(pg, '#ft-page [data-ft-back]')

        # ---- 10. where: a place already named on this job is one tap on the next task
        await pg.evaluate("() => { const p = DB.projects.find(q => (q.actions || []).some(a => a.place)); const m = crCreateTask({ title: 'Check the blocking at the rear window', for: 'p:' + p.id }); save(); tkSheet(tkAll({}).find(x => x.id === m.rec.id).key); }"); await pg.wait_for_timeout(400)
        await tap(pg, '#ft-page [data-ft-edit]')
        chipsP = await pg.evaluate("() => [...document.querySelectorAll('#ft-page [data-ft-place]')].map(b => b.innerText.trim())")
        await tap(pg, '#ft-page [data-ft-place]'); await pg.evaluate(HUSH)
        pl = await pg.evaluate("() => [tkResolve(ftKey).rec.place || '', (document.getElementById('ft-f-place') || {}).value || '', document.querySelectorAll('#ft-page [data-ft-place]').length]")
        step(PLACE in chipsP and pl[0] == chipsP[0] and pl[1] == chipsP[0] and pl[2] == 0, f"foreman: Where offers the places already named on this job, and one tap fills it in ({chipsP}, {pl})")
        await shot(pg, '14_edit_details')
        await tap(pg, '#ft-page [data-ft-go]'); await tap(pg, '#ft-page [data-ft-back]')

        step(not errs, f'no page errors ({errs[:2]})')
        await b.close()
    print(f'\n{N[0] - len(FAILS)} of {N[0]} steps pass')
    sys.exit(1 if FAILS else 0)

if __name__ == '__main__':
    asyncio.run(main())
