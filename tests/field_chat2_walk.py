"""The field app's chat, the rest of mock-up pages 2, 3 and 5b: Save to Job Notes, Create (RFI, Punch List), Mute.

Walked as the person at 390x844, by taps. The crew member (Alberto) writes the lines.
- Save to Job Notes puts the message (its words, who said it, when) in the job's own log, marks the line, and the note
  is found again from the toast, from the line and from the chat's Info.
- Create: a crew member is offered Punch List and neither RFI nor RFQ; a foreman's RFI is a draft that lands with the
  PM (a task on the PM's list), nothing is posted or sent; the PM sends it and it is the job's open RFI.
- Mute, from the chat's Info: a plain line raises no unread count, a line that tags the person does; Home's row carries
  a mark; Unmute restores.
- A client's conversation gets no line from any of these taps. Spanish for a Spanish-setting crew member. No dollar
  sign, no sideways scroll, one filled primary per sheet step. With the switch off the platform counts as before.
Signing in, the switch and the crew member's language are set by script; every other step is a tap, a typed key or a
read of the screen. The records are read only to know what the screen must show. One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_chat2_walk.py
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

MONEY = re.compile(r'\$\s?\d')
JOB = 'job:p121'
FAILS = []
N = [0]
SEEN = []  # every sheet's text, for the money check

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

SHEET = """() => { const s = document.getElementById('fc-sheet'); return s && s.getClientRects().length ? [...s.querySelectorAll('.fc-sb .fc-sbt, .fc-chip, .fc-primary, .fc-sh-t')].map((b) => b.innerText.trim()).filter(Boolean) : []; }"""
SHEET_TEXT = "() => { const s = document.querySelector('#fc-sheet .fc-sheet'); return s ? s.innerText : ''; }"
PRIMARIES = "() => [...document.querySelectorAll('#fc-sheet .fc-primary')].filter((b) => b.getClientRects().length).length"
TOAST = "() => (document.getElementById('toast') || {}).innerText || ''"
LIST = "() => (document.getElementById('fc-list') || {}).innerText || ''"
SIDEWAYS = "() => { const se = document.scrollingElement, s = document.querySelector('#fc-sheet .fc-sheet'); return Math.max(se.scrollWidth - se.clientWidth, s ? s.scrollWidth - s.clientWidth : 0); }"
ROW = """k => { const r = document.querySelector(`#fa-home [data-fa-thread="${k}"]`); if (!r) return null; const n = r.querySelector('.fa-n'), m = r.querySelector('.fc-mute');
  return {n: n ? +n.innerText : 0, mute: !!(m && m.querySelector('svg') && m.getClientRects().length), text: r.innerText}; }"""

async def home(pg):
    if await pg.locator('#fc-sheet .fc-sheet').count():
        await close_sheet(pg)
    for _ in range(3):
        if await pg.locator('#fa-top [data-fa-back]').count() and await pg.locator('#fc-chat, #fc-info, #fc-read').count():
            await tap(pg, '#fa-top [data-fa-back]')
    if await pg.locator('#fa-bar [data-fa-tab="chats"]').is_visible():
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')

async def open_chat(pg, key=JOB):
    await home(pg)
    await tap(pg, f'#fa-home [data-fa-thread="{key}"]')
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
    SEEN.append(await pg.evaluate(SHEET_TEXT))
    return mid

async def chip(pg, text, label):
    """tap the chip with this label on the line that holds this text"""
    mid = await mid_of(pg, text)
    ok = await pg.evaluate("([mid, label]) => { const b = [...document.querySelectorAll(`#fc-list .cm[data-mid=\"${mid}\"] .msg-mk`)].find((x) => x.innerText.trim() === label); if (!b) return false; b.setAttribute('data-walk-chip', '1'); return true; }", [mid, label])
    if not ok: return False
    await tap(pg, '[data-walk-chip="1"]')
    await pg.evaluate("() => document.querySelectorAll('[data-walk-chip]').forEach((b) => b.removeAttribute('data-walk-chip'))")
    SEEN.append(await pg.evaluate(SHEET_TEXT))
    return True

async def chips_of(pg, text):
    mid = await mid_of(pg, text)
    return await pg.evaluate("mid => [...document.querySelectorAll(`#fc-list .cm[data-mid=\"${mid}\"] .msg-mk`)].map((x) => x.innerText.trim())", mid)

async def close_sheet(pg):
    # a sheet that shows a record has its own Close; the options sheet closes from a tap above it
    if await pg.locator('#fc-sheet .fc-sheet button[data-fc-sheetx]').count():
        await tap(pg, '#fc-sheet .fc-sheet button[data-fc-sheetx]')
        if not await pg.locator('#fc-sheet .fc-sheet').count(): return True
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

async def info(pg):
    await tap(pg, '#fa-top [data-fc-info]')
    await pg.wait_for_timeout(200)
    return await pg.evaluate("() => (document.getElementById('fc-info') || {}).innerText || ''")

L_NOTE = 'Owner wants the hall closet door to swing out, not in'
L_RFI = 'Beam at the third floor stair sits 2 inches lower than the drawing shows'
L_PUNCH = 'Paint touch up needed behind the kitchen radiator'
L_PLAIN = 'Lunch is here'
L_TAG = 'the tile saw is free now'
L_AFTER = 'Dumpster swap is done'

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        job = await pg.evaluate("() => { const p = DB.projects.find(x => x.id === 'p121'), pm = tkJobPm(p); return {name: p.project.name, pm: pm ? pm.id : '', pmName: pm ? pm.name : ''}; }")

        # ---- the crew member writes the lines
        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        for line in (L_NOTE, L_RFI, L_PUNCH):
            await send(pg, line)
        seen = await pg.evaluate(LIST)
        step(all(x in seen for x in (L_NOTE, L_RFI, L_PUNCH)), 'crew: the three lines are in the job chat')

        # ---- 1. crew: the options
        await hold(pg, L_NOTE)
        sh = await pg.evaluate(SHEET)
        txt = await pg.evaluate(SHEET_TEXT)
        step('Save to Job Notes' in sh and job['name'] in txt, f"crew: holding a line offers Save to Job Notes and names the job ({job['name']!r})")
        step('Create' in sh and 'Punch List' in sh and 'RFI' not in sh and 'RFQ' not in sh, f'crew: Create offers Punch List and neither RFI nor RFQ ({sh})')
        step(await pg.evaluate(SIDEWAYS) <= 0 and await pg.evaluate(PRIMARIES) <= 1, 'crew: the options sheet does not scroll sideways and has no second filled button')

        # ---- 2. Save to Job Notes
        n_log = await pg.evaluate("() => DB.projects.find(x => x.id === 'p121').log.length")
        await tap(pg, '#fc-sheet [data-fc-act="note"]')
        toast = await pg.evaluate(TOAST)
        step('Saved to Job Notes on ' + job['name'] in toast and 'Open' in toast, f'crew: the toast says where it went and offers Open ({toast[:80]!r})')
        rec = await pg.evaluate("t => { const p = DB.projects.find(x => x.id === 'p121'), n = p.log[0], T = msgThread('job:p121', msgMe()), m = T.all().find(x => x.text === t); return {n: p.log.length, src: n.src, by: n.by, from: n.note && n.note.from, text: n.note && n.note.text, at: !!(n.note && (n.note.at || n.note.said)), link: n.chat && n.chat.id === m.id, back: m.noteId === n.id, msg: n.msg}; }", L_NOTE)
        step(rec['n'] == n_log + 1 and rec['src'] == 'note' and rec['text'] == L_NOTE and 'Alberto' in (rec['from'] or '') and 'Alberto' in (rec['by'] or '') and rec['at'] and rec['link'] and rec['back'],
             f"record: one line in the job's own log with the words, who said it, when, who saved it, and the message it came from ({rec})")
        step('Job Note' in await chips_of(pg, L_NOTE), 'crew: the line carries a Job Note chip')
        await tap(pg, '#toast button, #toast a')
        txt = await pg.evaluate(SHEET_TEXT)
        SEEN.append(txt)
        step('Job Notes' in txt and job['name'] in txt and L_NOTE in txt and 'Alberto' in txt and 'Saved by' in txt, f"crew: the toast's Open shows the note on the job ({txt[:90]!r})")
        step(await pg.evaluate(SIDEWAYS) <= 0 and await pg.evaluate(PRIMARIES) <= 1, 'crew: the notes sheet does not scroll sideways')
        await close_sheet(pg)
        await hold(pg, L_NOTE)
        sh = await pg.evaluate(SHEET)
        step('Open Job Note' in sh and 'Save to Job Notes' not in sh, 'crew: a saved message offers Open Job Note, not a second save')
        await close_sheet(pg)
        itx = await info(pg)
        step('Job Notes' in itx, f'crew: the chat\'s Info has Job Notes ({itx[-80:]!r})')
        await tap(pg, '#fc-info [data-fc-notes]')
        txt = await pg.evaluate(SHEET_TEXT)
        step(L_NOTE in txt, 'crew: Job Notes on Info lists the saved note: it is found again without the message')
        await close_sheet(pg)
        await tap(pg, '#fa-top [data-fa-back]')

        # ---- 3. crew: Punch List
        n_p = await pg.evaluate("() => (DB.field.punch || []).length")
        n_chat = await pg.evaluate("() => msgThread('job:p121', msgMe()).all().length")
        await hold(pg, L_PUNCH)
        await tap(pg, '#fc-sheet [data-fc-createk="punch"]')
        toast = await pg.evaluate(TOAST)
        rec = await pg.evaluate("t => { const L = DB.field.punch, x = L[L.length - 1], m = msgThread('job:p121', msgMe()).all().find(y => y.text === t); return {n: L.length, pid: x.projectId, item: x.item, status: x.status, by: x.by, link: x.chat && x.chat.id === m.id, chat: msgThread('job:p121', msgMe()).all().length}; }", L_PUNCH)
        step('On the punch list' in toast and rec['n'] == n_p + 1 and rec['pid'] == 'p121' and rec['item'] == L_PUNCH and rec['status'] == 'open' and 'Alberto' in rec['by'] and rec['link'],
             f"crew: Punch List puts the message on the job's punch list, open, his, linked to the message ({rec}, {toast[:50]!r})")
        step(rec['chat'] == n_chat, 'crew: no line is posted by the tap')
        ok = await chip(pg, L_PUNCH, 'Punch List')
        txt = await pg.evaluate(SHEET_TEXT)
        step(ok and 'Punch List Item' in txt and L_PUNCH in txt and 'Open' in txt and await pg.evaluate(PRIMARIES) <= 1, f'crew: the Punch List chip on the line opens the item ({txt[:80]!r})')
        await close_sheet(pg)

        # ---- 4. Spanish for a Spanish-setting crew member
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'es'; save(); render(); }")
        await pg.wait_for_timeout(400)
        await hold(pg, L_RFI)
        sh = await pg.evaluate(SHEET)
        step('Guardar en Notas de la Obra' in sh and 'Save to Job Notes' not in sh and 'Crear' in ' '.join(sh), f'crew, Spanish: the new options are in Spanish ({sh})')
        await close_sheet(pg)
        await chip(pg, L_NOTE, 'Nota de la Obra')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Notas de la Obra' in txt and 'Guardado por' in txt and 'Saved by' not in txt and L_NOTE in txt, f'crew, Spanish: the notes sheet, with the words as written ({txt[:90]!r})')
        await close_sheet(pg)
        itx = await info(pg)
        step('Silenciar Chat' in itx and 'Mute Chat' not in itx and 'Notas de la Obra' in itx, f'crew, Spanish: Info offers Silenciar Chat ({itx[-90:]!r})')
        await tap(pg, '#fa-top [data-fa-back]')
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'en'; save(); render(); }")

        # ---- 5. the foreman's RFI is a draft with the PM
        await sign_in(pg, 'u_angel')
        await open_chat(pg)
        await hold(pg, L_RFI)
        sh = await pg.evaluate(SHEET)
        step('RFI' in sh and 'Punch List' in sh, f'foreman: Create offers RFI ({sh})')
        before = await pg.evaluate("() => ({chat: msgThread('job:p121', msgMe()).all().length, out: (DB.outbox || []).length, comms: (DB.comms || []).length, cchat: msgThread('client:p121', DB.users.find(u => u.id === 'u_alan')).all().length})")
        await tap(pg, '#fc-sheet [data-fc-createk="rfi"]')
        toast = await pg.evaluate(TOAST)
        pm_first = job['pmName'].split(' ')[0]
        step('RFI draft made' in toast and pm_first in toast and 'to send' in toast, f'foreman: the toast says it is a draft and who sends it ({toast[:80]!r})')
        rec = await pg.evaluate("t => { const p = DB.projects.find(x => x.id === 'p121'), i = p.issues[p.issues.length - 1], m = msgThread('job:p121', msgMe()).all().find(y => y.text === t), tk = (p.actions || []).find(a => a.id === (i.draft || {}).taskId); return {type: i.type, status: i.status, title: i.title, by: i.by, link: i.chat && i.chat.id === m.id, sent: !!i.sentAt, pm: (i.draft || {}).pm, task: tk ? {title: tk.title, who: tk.assignee, status: tk.status} : null, chat: msgThread('job:p121', msgMe()).all().length, out: (DB.outbox || []).length, comms: (DB.comms || []).length, cchat: msgThread('client:p121', DB.users.find(u => u.id === 'u_alan')).all().length, open: jpDecRows(p).filter(r => r.key === 'iss:' + i.id).length}; }", L_RFI)
        step(rec['type'] == 'rfi' and rec['status'] == 'draft' and rec['title'] == L_RFI and 'Angel' in rec['by'] and rec['link'] and not rec['sent'],
             f"record: the RFI is the job's own issue record, a draft, his, from the message ({ {k: rec[k] for k in ('type', 'status', 'by', 'link', 'sent')} })")
        step(rec['pm'] == job['pm'] and bool(rec['task']) and rec['task']['title'].startswith('Send RFI: ') and rec['task']['status'] != 'done',
             f"record: the draft names the job's PM and carries a Send RFI task in the one task list ({rec['task']})")
        step(rec['chat'] == before['chat'] and rec['out'] == before['out'] and rec['comms'] == before['comms'] and rec['cchat'] == before['cchat'] and rec['open'] == 0,
             f"foreman: nothing was sent: no line in the team or the client chat, no email drafted or filed, and it is not on the job's open RFIs ({rec['chat']}, {rec['out']}, {rec['comms']}, {rec['cchat']}, open {rec['open']})")
        step('RFI Draft' in await chips_of(pg, L_RFI), 'foreman: the line carries an RFI Draft chip')
        await chip(pg, L_RFI, 'RFI Draft')
        txt = await pg.evaluate(SHEET_TEXT)
        step('RFI Draft' in txt and f'With {pm_first} to send' in txt.replace('\n', ' ') and await pg.evaluate(PRIMARIES) == 0 and not await pg.locator('#fc-sheet [data-fc-rfisend]').count(),
             f'foreman: the draft says it is with the PM, and the foreman has no Send ({txt[:120]!r})')
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman: the draft sheet does not scroll sideways')
        await close_sheet(pg)

        # ---- 6. the PM sends it
        await sign_in(pg, job['pm'] or 'u_alan')
        await home(pg)
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        td = await pg.evaluate("() => (document.getElementById('fa-todo') || document.querySelector('.view.on') || {}).innerText || ''")
        step('Send RFI: ' + L_RFI[:20] in td and 'Angel' in td, f"PM: the draft is on the PM's To Do, from the foreman (given upward, so the platform shows it as his hand-off to review) ({td[:130]!r})")
        await open_chat(pg)
        ok = await chip(pg, L_RFI, 'RFI Draft')
        txt = await pg.evaluate(SHEET_TEXT)
        form = await pg.evaluate("() => ({q: (document.getElementById('fc-rfi-q') || {}).value || '', owner: (document.getElementById('fc-rfi-owner') || {}).value || '', due: (document.getElementById('fc-rfi-due') || {}).value || ''})")
        step(ok and form['q'] == L_RFI and form['owner'] == 'Architect / designer' and bool(form['due']) and 'Angel' in txt, f'PM: the draft opens filled in from the message, with who drafted it ({form})')
        step(await pg.evaluate(PRIMARIES) == 1 and await pg.evaluate(SIDEWAYS) <= 0, 'PM: the draft has one filled button, Send RFI, and does not scroll sideways')
        await tap(pg, '#fc-sheet [data-fc-rfisend]')
        toast = await pg.evaluate(TOAST)
        rec = await pg.evaluate("t => { const p = DB.projects.find(x => x.id === 'p121'), i = p.issues.find(x => x.title === t && x.type === 'rfi'), tk = (p.actions || []).find(a => a.id === (i.draft || {}).taskId); return {status: i.status, sentBy: i.sentBy, sentAt: !!i.sentAt, owner: i.owner, task: tk && tk.status, open: jpDecRows(p).filter(r => r.key === 'iss:' + i.id && r.kind === 'RFIs').length, log: (p.log[0] || {}).msg || ''}; }", L_RFI)
        step('RFI sent' in toast and rec['status'] == 'open' and pm_first in (rec['sentBy'] or '') and rec['sentAt'] and rec['task'] == 'done',
             f"PM: Send RFI makes it the job's open RFI, records who sent it, and closes the PM's task ({rec}, {toast[:50]!r})")
        step(rec['open'] == 1 and rec['log'].startswith('RFI: '), f"record: it is on the job's Decisions as an RFI waiting on {rec['owner']}, and in the job's log ({rec['log'][:70]!r})")
        step('RFI Sent' in await chips_of(pg, L_RFI), 'PM: the line now says RFI Sent')
        await chip(pg, L_RFI, 'RFI Sent')
        txt = await pg.evaluate(SHEET_TEXT)
        step('Sent by' in txt and 'Architect / designer' in txt and await pg.evaluate(PRIMARIES) == 0, f'PM: the sent RFI shows who sent it and who owes the answer ({txt[:120]!r})')
        await close_sheet(pg)

        # ---- 7. a client's conversation: the note is saved and nothing is posted where the client reads
        await open_chat(pg, 'client:p121')
        cline = 'We would like the powder room light on a dimmer'
        await send(pg, cline)
        n_c = await pg.evaluate("() => msgThread('client:p121', msgMe()).all().length")
        await hold(pg, cline)
        await tap(pg, '#fc-sheet [data-fc-act="note"]')
        await hold(pg, cline)
        await tap(pg, '#fc-sheet [data-fc-createk="punch"]')
        after = await pg.evaluate("t => { const p = DB.projects.find(x => x.id === 'p121'); return {chat: msgThread('client:p121', msgMe()).all().length, note: p.log.some(l => l.src === 'note' && l.note.text === t), punch: DB.field.punch.some(x => x.item === t)}; }", cline)
        client_sees = await pg.evaluate("t => { const u = DB.users.find(x => x.id === 'u_klein'), T = msgThread('client:p121', u), m = T.all().find(x => x.text === t); return fcMarksHtml(T, u, m); }", cline)
        step(after['chat'] == n_c and after['note'] and after['punch'] and client_sees == '', f"PM, a client's chat: the note and the punch item are saved, no line is posted, and the client is shown no chip ({after})")

        # ---- 8. Mute, as the foreman
        await sign_in(pg, 'u_angel')
        await open_chat(pg)
        itx = await info(pg)
        step('Mute Chat' in itx, 'foreman: the chat\'s Info offers Mute Chat')
        await tap(pg, '#fc-info [data-fc-mute]')
        toast = await pg.evaluate(TOAST)
        itx = await pg.evaluate("() => (document.getElementById('fc-info') || {}).innerText || ''")
        rec = await pg.evaluate("() => !!(DB.users.find(u => u.id === 'u_angel').chatMute || {})['job:p121']")
        step('Muted' in toast and 'A tag still reaches you' in toast and 'Unmute Chat' in itx and rec, f'foreman: Mute Chat mutes it, says a tag still reaches him, and offers Unmute ({toast[:70]!r})')
        step(await pg.evaluate("() => document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth") <= 0, 'foreman: Info does not scroll sideways')
        await home(pg)
        row = await pg.evaluate(ROW, JOB)
        step(bool(row) and row['mute'] and row['n'] == 0, f'foreman: Home\'s row for the chat carries the muted mark ({row})')

        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        await send(pg, L_PLAIN)
        await sign_in(pg, 'u_angel')
        await home(pg)
        row = await pg.evaluate(ROW, JOB)
        cnt = await pg.evaluate("() => { const u = msgMe(), T = msgThread('job:p121', u), r = msgUnread(T, u); return {n: r.n, quiet: r.quiet || 0, total: msgUnreadTotal(u).n}; }")
        step(bool(row) and L_PLAIN in row['text'] and row['n'] == 0 and cnt['n'] == 0 and cnt['quiet'] >= 1, f'foreman, muted: a plain line raises no unread count on the chat ({row}, {cnt})')

        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        await send(pg, '@Angel ' + L_TAG)
        await sign_in(pg, 'u_angel')
        await home(pg)
        row = await pg.evaluate(ROW, JOB)
        step(bool(row) and row['n'] == 1 and row['mute'], f'foreman, muted: a line that tags him does raise it, counted once ({row})')

        await open_chat(pg)
        await info(pg)
        await tap(pg, '#fc-info [data-fc-mute]')
        toast = await pg.evaluate(TOAST)
        rec = await pg.evaluate("() => !!(DB.users.find(u => u.id === 'u_angel').chatMute || {})['job:p121']")
        step('Unmuted' in toast and not rec, f'foreman: Unmute Chat restores it ({toast[:50]!r})')
        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        await send(pg, L_AFTER)
        await sign_in(pg, 'u_angel')
        await home(pg)
        row = await pg.evaluate(ROW, JOB)
        step(bool(row) and row['n'] == 1 and not row['mute'], f'foreman, unmuted: a plain line raises the unread count again, and the mark is gone ({row})')

        # ---- 9. the switch off: a mute set in the field app changes nothing on the platform
        await open_chat(pg)
        await info(pg)
        await tap(pg, '#fc-info [data-fc-mute]')
        await sign_in(pg, 'u_alberto')
        await open_chat(pg)
        await send(pg, 'Back from the supply house')
        await sign_in(pg, 'u_angel')
        on = await pg.evaluate("() => { const u = msgMe(); return msgUnread(msgThread('job:p121', u), u).n; }")
        # the count is read before the platform's chat opens (opening a conversation reads it)
        off_n = await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '0'); } catch (e) {} const u = msgMe(); return msgUnread(msgThread('job:p121', u), u).n; }")
        await pg.evaluate("() => { view = 'chat'; render(); }")
        await pg.wait_for_timeout(500)
        off = await pg.evaluate("() => ({fa: document.body.classList.contains('fa-on'), marks: document.querySelectorAll('[data-fc-noteopen], [data-fc-made], .fc-mute, #fc-sheet').length})")
        off['n'] = off_n
        step(on == 0 and off['n'] >= 1 and not off['fa'] and off['marks'] == 0, f"switch off: the platform counts the muted chat's line as it always did and shows none of the field app's chips (on {on}, off {off})")

        money = [t[:60] for t in SEEN if MONEY.search(t or '')]
        step(not money, f'no sheet in this walk shows a dollar amount ({money[:2]})')
        step(not errs, f'no page errors ({errs[:2]})')
        await b.close()
    print(f'\n{N[0] - len(FAILS)} of {N[0]} steps pass')
    sys.exit(1 if FAILS else 0)

if __name__ == '__main__':
    asyncio.run(main())
