"""Each person's end-of-day questions in their assistant chat (lane FA-Day, Alan 12-17; src/fieldday.js).

Walked as the person at 390x844 with the app's clock set near the site's closing time. A crew member whose app is in
Spanish is asked one question at a time in Spanish, answers in his own words, reads the draft of his day and taps Send
My Day; only then is his material need a request the foreman sees and his day on the job's daily log, and the PM is
told in a chat with a card that opens it. A foreman's first question is Alan's words; his follow-ups come from the
day's records (an inspection on the schedule, a purchase order due today, a task due today) and number five at most.
A person more than 20 minutes past closing is thanked and asked what the work was, once. The assistant's name shows
on Home and at the top of its chat. With the switch off nothing is asked.

Signing in, the switch, the clock, the language and the day's records (punches, a task, an order, an inspection) are
set by script; every other step is a tap, a typed key or a read of the screen. One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_day_walk.py
    FDW_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

SHOTS = os.environ.get('FDW_SHOTS', '')
MONEY = re.compile(r'\$')
HURT = re.compile(r'injur|hurt|near.miss|herid|lesion|lastim|accident', re.I)
BASE = datetime.datetime(2026, 11, 15, 5, 0, 0, tzinfo=datetime.timezone.utc)   # midnight in the firm's time zone
FAILS = []

def step(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

def wall(hm):
    """the wall time the pinned demo day reads as hm (appClock: 7:30 AM + the wall day scaled to ten hours)"""
    h, m = map(int, hm.split(':'))
    return BASE + datetime.timedelta(seconds=int((h * 3600 + m * 60 - 27000) * 2.4) + 2)

def plus(hm, mins):
    h, m = map(int, hm.split(':'))
    t = h * 60 + m + mins
    return '%02d:%02d' % (t // 60, t % 60)

async def at(pg, hm):
    await pg.clock.set_fixed_time(wall(hm))

async def tap(pg, sel, nth=0):
    try:
        await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = 'none'))")
        await pg.locator(sel).nth(nth).tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(300)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

async def home(pg):
    for _ in range(4):
        if await pg.locator('#fa-home').count(): return
        if await pg.locator('#fa-top [data-fa-back]').count(): await tap(pg, '#fa-top [data-fa-back]')
        elif await pg.locator('#fa-bar [data-fa-tab="chats"]').count(): await tap(pg, '#fa-bar [data-fa-tab="chats"]')
    await tap(pg, '#fa-bar [data-fa-tab="chats"]')

ASST_ROW = "() => { const r = document.querySelector('#fa-home [data-fa-row=asst]'); return r ? { name: (r.querySelector('.fa-rt') || {}).innerText || '', line: (r.querySelector('.fa-l2') || {}).innerText || '' } : null; }"
# what the chat shows: the assistant's end-of-day lines, the person's lines, the chips, the draft
CHAT = """() => { const T = document.getElementById('pa-thread'); if (!T) return null;
  const vis = (e) => !!e && e.getClientRects().length > 0, box = document.getElementById('pc-dock');
  return { a: [...T.querySelectorAll('.pa-m.a.fd-m .fd-t')].map((x) => x.innerText.trim()), me: [...T.querySelectorAll('.pa-m.me .pa-b')].map((x) => x.innerText.trim()),
    src: [...T.querySelectorAll('.fd-src')].map((x) => x.innerText.trim()),
    chips: [...T.querySelectorAll('.fd-chip')].filter(vis).map((c) => { const r = c.getBoundingClientRect(); return { t: c.innerText.trim(), h: Math.round(r.height), f: parseFloat(getComputedStyle(c).fontSize), l: Math.round(r.left), r: Math.round(r.right), top: Math.round(r.top) }; }),
    draft: (() => { const d = T.querySelector('[data-fd-draft]'); return d && vis(d) ? { text: d.innerText, ans: [...d.querySelectorAll('.fd-a')].map((x) => x.innerText.trim()), send: vis(d.querySelector('[data-fd-send]')) } : null; })(),
    box: vis(box), filled: [...document.querySelectorAll('#v-pa .btn.primary, #fa-page .btn.primary')].filter(vis).map((b) => (b.innerText || b.getAttribute('aria-label') || '').trim()),
    text: (document.getElementById('fa-page') || document.body).innerText, title: (document.querySelector('#fa-top') || {}).innerText || '',
    sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth }; }"""
FILED = """(uid) => { const u = DB.users.find((x) => x.id === uid), td = today(), logs = ((DB.field || {}).logs || []).filter((l) => l.date === td && (l.days || []).some((d) => d.uid === uid)),
  reqs = DB.projects.flatMap((p) => (p.requests || []).filter((r) => 'day' === r.via && String(r.at).slice(0, 10) === td && r.by === ((DB.employees.find((e) => e.id === (u.empId || u.employeeId)) || {}).name || u.name)).map((r) => ({ what: r.what, pid: p.id, status: r.status, id: r.id }))),
  dms = ((DB.threads || (typeof msgStore === 'function' ? msgStore() : [])) || []).filter((t) => (t.members || []).includes(uid) && (t.msgs || []).some((m) => (m.uid === uid || m.byUid === uid || m.by === u.name) && (m.cards || []).some((c) => 'log' === c.kind && logs.some((l) => l.id === c.id)))).map((t) => t.members.find((x) => x !== uid));
  return { logs: logs.map((l) => ({ id: l.id, status: l.status, day: l.days.find((d) => d.uid === uid) })), reqs: reqs, dms: dms, state: (((DB.asst || {})[uid] || {}).fd || {}).state || '' }; }"""

async def open_asst(pg):
    await home(pg)
    await tap(pg, '#fa-home [data-fa-row="asst"]')
    await pg.wait_for_timeout(400)

async def say(pg, text):
    await pg.locator('#pa-in').tap(timeout=3000)
    await pg.keyboard.type(text)
    await tap(pg, '#pa-ask button[type="submit"]')
    await pg.wait_for_timeout(350)

PUNCH = """([inAt, outAt]) => { const e = myEmp(), td = today(); if (!e) return '';
  (DB.time || []).filter((t) => t.empId === e.id && t.date === td).forEach((t) => (t.status = 'void'));
  const t = { id: uid('te'), empId: e.id, date: td, in: `${td}T${inAt}:00`, out: outAt ? `${td}T${outAt}:00` : '', breakMin: 0, projectId: 'p121', code: '', notes: '', status: outAt ? 'submitted' : 'open', approvedBy: '', source: 'phone', work: [] };
  DB.time.push(t); outAt && typeof tkPastClose === 'function' && tkPastClose(t); save(); return t.id; }"""

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        close = await pg.evaluate("() => tkgWindowOf(DB.projects.find((p) => p.id === 'p121')).end")
        job = await pg.evaluate("() => msgJobName(DB.projects.find((p) => p.id === 'p121'))")
        await at(pg, '13:00')
        roles = await pg.evaluate("() => Object.fromEntries(DB.users.filter((u) => ['u_alberto', 'u_angel', 'u_alan'].includes(u.id)).map((u) => [u.id, u.role]))")
        step(roles.get('u_alberto') == 'crew' and roles.get('u_angel') == 'foreman' and roles.get('u_alan') == 'pm', f'the demo has a crew member, a foreman and a PM ({roles}); the site closes at {close}')

        # ================= the crew member, in Spanish =================
        who = 'crew'
        await sign_in(pg, 'u_alberto')
        await pg.evaluate("() => { esSetLang('u_alberto', 'es'); save(); }")
        await pg.evaluate(PUNCH, ['08:00', ''])
        await pg.evaluate("() => render()")
        await home(pg)
        r = await pg.evaluate(ASST_ROW)
        st = await pg.evaluate("() => ((DB.asst || {}).u_alberto || {}).fd || null")
        step(r is not None and st is None, f'{who}: at 1:00 PM, hours before closing, the assistant has asked nothing ({(r or {}).get("line", "")[:50]!r})')
        await at(pg, plus(close, -10))
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        r = await pg.evaluate(ASST_ROW)
        step(r is not None and '¿En qué trabajaste hoy?' in r['line'], f'{who}: ten minutes before the site closes, Home\'s assistant row carries the first question in Spanish ({(r or {}).get("line", "")[:70]!r})')
        await open_asst(pg)
        c = await pg.evaluate(CHAT)
        step(c and len(c['a']) == 1 and c['a'][0].startswith('Hola Alberto.') and 'Mándame una foto o dos' in c['a'][0], f'{who}: the chat holds one question, the first, in Spanish ({c and c["a"]})')
        step(c and not re.search(r'clock out|minut|salida', c['a'][0], re.I), f'{who}: the question does not say he clocks out or how many minutes are left')
        step(c and not c['chips'], f'{who}: no suggested replies under a crew question ({c and c["chips"]})')
        clock0 = await pg.evaluate("() => { const e = myEmp(); return (DB.time || []).filter((t) => t.empId === e.id && t.date === today() && 'void' !== t.status).map((t) => t.out).join('|'); }")
        await shot(pg, '9e_1_first_question')
        A1, A2, A3 = 'Enmarcado de la pared norte en el segundo piso, con Marco', 'Todavía no. Falta como la mitad.', 'Una caja de clavos de 3 pulgadas'
        await say(pg, A1)
        c = await pg.evaluate(CHAT)
        step(c and len(c['a']) == 2 and '¿Quedó terminado?' in c['a'][1] and c['me'][-1] == A1, f'{who}: the second question comes only after his answer, and his words are kept as typed ({c and c["a"][1:]}, {c and c["me"][-1:]})')
        await say(pg, A2)
        c = await pg.evaluate(CHAT)
        step(c and len(c['a']) == 3 and '¿Necesitas algún material?' in c['a'][2] and c['me'][-1] == A2, f'{who}: then the third, about materials ({c and c["a"][2:]})')
        step(c and not c['chips'] and not c['draft'], f'{who}: still no suggested replies, and no draft until the last answer')
        await say(pg, A3)
        c = await pg.evaluate(CHAT)
        d = (c or {}).get('draft') or {}
        step(bool(d) and d.get('ans') == [A1, A2, A3] and d.get('send'), f'{who}: the draft of his day shows his own words, each as typed, with Send My Day ({d.get("ans")})')
        step('Angel' in d.get('text', '') and 'pedido de material' in d.get('text', ''), f'{who}: the draft says the material need goes to the foreman as a request ({d.get("text", "")[-80:]!r})')
        step(c and c['filled'] == ['Mandar mi Día'] and not c['box'], f'{who}: Send My Day is the one filled button on the screen ({c and c["filled"]}, typing box showing {c and c["box"]})')
        step(c and c['sideways'] <= 0 and not MONEY.search(c['text']), f'{who}: the chat does not scroll sideways and shows no dollar sign ({c and c["sideways"]}px)')
        F = await pg.evaluate(FILED, 'u_alberto')
        step(F['state'] == 'draft' and not F['logs'] and not F['reqs'] and not F['dms'], f'{who}: before the tap nothing is filed: no request, no day on the daily log, nobody told ({F})')
        await shot(pg, '9e_2_draft')
        await tap(pg, '[data-fd-send]')
        toast = await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''")
        F = await pg.evaluate(FILED, 'u_alberto')
        day = (F['logs'][0]['day'] if F['logs'] else {}) or {}
        step(F['state'] == 'sent' and len(F['logs']) == 1 and [x['a'] for x in day.get('ans', [])] == [A1, A2, A3], f'{who}: Send My Day puts his day, in his words, on the job\'s daily log for the date ({[x["a"][:20] for x in day.get("ans", [])]})')
        step(len(F['reqs']) == 1 and F['reqs'][0]['what'] == A3 and F['reqs'][0]['pid'] == 'p121' and F['reqs'][0]['status'] == 'new', f'{who}: his material need is one new material request on the job, in his words ({F["reqs"]})')
        step(sorted(F['dms']) == ['u_alan', 'u_angel'], f'{who}: the foreman and the PM are each told in a chat with the day as a card ({F["dms"]})')
        step('Tu día se mandó a' in toast and 'Abrir' in toast, f'{who}: the toast says what happened, with Open ({toast!r})')
        clock1 = await pg.evaluate("() => { const e = myEmp(); return (DB.time || []).filter((t) => t.empId === e.id && t.date === today() && 'void' !== t.status).map((t) => t.out).join('|'); }")
        step(clock0 == clock1 == '', f'{who}: his clock is untouched by any of it: still clocked in ({clock1!r})')
        c = await pg.evaluate(CHAT)
        step(c and c['a'][-1].startswith('Enviado a') and c['box'], f'{who}: the chat says who has it, and the typing box is back ({c and c["a"][-1]!r})')
        await shot(pg, '9e_3_sent')

        # ---- the name field renames the assistant on Home and at the top of its chat
        await home(pg)
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="settings"]')
        await tap(pg, '[data-ff-asstname]')
        await pg.locator('#ff-name2').fill('Sol')
        await tap(pg, '[data-ff-savename]')
        await home(pg)
        r = await pg.evaluate(ASST_ROW)
        await tap(pg, '#fa-home [data-fa-row="asst"]')
        title = await pg.evaluate("() => (document.querySelector('#fa-top') || {}).innerText || ''")
        step(r is not None and r['name'] == 'Sol' and 'Sol' in title, f'{who}: the name field renames the assistant on Home and in the chat header ({(r or {}).get("name")!r}, {title.strip()[:30]!r})')

        # ================= the foreman sees the request =================
        who = 'foreman'
        await at(pg, '13:30')
        await sign_in(pg, 'u_angel')
        await home(pg)
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        await tap(pg, '[data-fa-create="request"]')
        await pg.wait_for_timeout(400)
        reqs = await pg.evaluate("() => (document.getElementById('my-requests') || {}).innerText || ''")
        step(A3 in reqs, f'{who}: Request Material shows the crew member\'s need, in his words, among the job\'s requests ({A3 in reqs})')
        await home(pg)
        row = await pg.evaluate("() => { const r = [...document.querySelectorAll('#fa-home [data-fa-row=chat]')].find((x) => /Alberto/.test(x.innerText)); return r ? { text: r.innerText, un: !!r.querySelector('.fa-n') } : null; }")
        step(row is not None and row['un'], f'{who}: Home shows an unread line from Alberto ({(row or {}).get("text", "")[:60]!r})')

        # ================= the foreman's own end of day =================
        seeded = await pg.evaluate("""() => { const td = today(), p = DB.projects.find((x) => x.id === 'p121');
          const ins = (p.inspections || [])[0]; ins && Object.assign(ins, { date: iso(addDays(parse(td), 1)), status: 'scheduled' });
          DB.pos.push({ id: 'po_fdw', number: 'PO-FDW-1', projectId: 'p121', vendor: 'Harbor Plumbing Supply', date: td, expected: td, status: 'sent', shipTo: 'Site', notes: '', lines: [{ item: 'Plumbing fixtures, main bath', qty: 1, unit: 'set', price: 1250 }] });
          const made = crCreateTask({ title: 'Send Chen the material list for framing', for: 'p:p121', assignee: currentUser().name, due: td, notes: '', area: 'field', handoff: !1 });
          save(); return { ins: ins ? ins.name : '', task: !!made, due: tkAll({ open: !0, uid: 'u_angel' }).filter((t) => t.ownerUid === 'u_angel' && t.due === td).map((t) => t.title) }; }""")
        await pg.evaluate(PUNCH, ['07:30', ''])
        await at(pg, plus(close, -5))
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        await open_asst(pg)
        c = await pg.evaluate(CHAT)
        q1 = (c['a'][0] if c and c['a'] else '')
        step(q1 == f'Hi Angel. What was completed at {job}? Send me photos of what got done today and anything the team should be aware of.', f'{who}: the first question is the photos one, in Alan\'s words ({q1!r})')
        step(c and len(c['a']) == 1 and not c['chips'], f'{who}: one question on the screen, and none of the others yet ({c and len(c["a"])})')
        await say(pg, 'East wall framing on the second floor is done. North wall is about a quarter.')
        asked, srcs = [], []
        for i in range(8):
            c = await pg.evaluate(CHAT)
            if not c or c['draft'] or len(c['a']) < i + 2: break
            asked.append(c['a'][-1])
            if i == 0:
                ch = c['chips']
                gaps = [ch[j + 1]['l'] - ch[j]['r'] for j in range(len(ch) - 1) if ch[j + 1]['top'] == ch[j]['top']]
                step(len(ch) >= 2 and all(x['h'] <= 32 and x['f'] <= 13 for x in ch) and all(g >= 8 for g in gaps), f'{who}: the suggested replies are small (32 px high, 13 px text) and 8 px apart, under the question being asked only ({ch})')
                await tap(pg, '.fd-chip')
            else:
                await say(pg, ['Not yet, it should be here in the morning.', 'Not yet. I will send it tonight.', '4 boxes of 3 inch screws, by 8 tomorrow.', 'Yes. Tino for the floors on Monday.', 'No.', 'No.'][i - 1])
        c = await pg.evaluate(CHAT)
        srcs = c['src'] if c else []
        allq = ' | '.join(asked)
        step(1 <= len(asked) <= 5, f'{who}: {len(asked)} follow-ups, five at most, one at a time')
        step(seeded['ins'] and seeded['ins'] in allq and 'Harbor Plumbing Supply' in allq and any(x in allq for x in seeded['due']), f'{who}: the follow-ups name the day\'s records: the inspection, the order due today, his task due today ({seeded}, asked {[a[:48] for a in asked]})')
        step('Do you need any materials on site?' in allq and 'Do we need to schedule a sub?' in allq, f'{who}: and Alan\'s own: materials on site, a sub to schedule')
        step(set(srcs) >= {'From the schedule', 'From a purchase order due today', 'From your tasks'}, f'{who}: each record-based question says where it came from ({srcs})')
        step(c and not HURT.search(' '.join(c['a'])), f'{who}: no question mentions an injury')
        step(c and not MONEY.search(c['text']) and c['sideways'] <= 0, f'{who}: no dollar sign anywhere in the chat, and it does not scroll sideways')
        d = (c or {}).get('draft') or {}
        step(bool(d) and d.get('send') and len(d.get('ans', [])) == len(asked) + 1, f'{who}: his answers make a draft with Send My Day ({len(d.get("ans", []))} answers)')
        F = await pg.evaluate(FILED, 'u_angel')
        step(F['state'] == 'draft' and not F['logs'] and not F['reqs'] and not F['dms'], f'{who}: nothing is filed before the tap ({F})')
        await shot(pg, '9_foreman_draft')
        await tap(pg, '[data-fd-send]')
        F = await pg.evaluate(FILED, 'u_angel')
        step(F['state'] == 'sent' and len(F['logs']) == 1 and F['dms'] == ['u_alan'] and len(F['reqs']) == 1 and '3 inch screws' in F['reqs'][0]['what'], f'{who}: Send My Day files his day on the same daily log, tells the PM, and makes his material need a request ({F["dms"]}, {F["reqs"]})')

        # ================= the PM is told and can open it =================
        who = 'PM'
        await sign_in(pg, 'u_alan')
        await home(pg)
        row = await pg.evaluate("() => { const r = [...document.querySelectorAll('#fa-home [data-fa-row=chat]')].find((x) => /Alberto/.test(x.innerText)); return r ? { key: r.dataset.faThread, text: r.innerText, un: !!r.querySelector('.fa-n') } : null; }")
        step(row is not None and row['un'], f'{who}: Home shows an unread line from Alberto ({(row or {}).get("text", "")[:60]!r})')
        if row:
            await tap(pg, f'#fa-home [data-fa-thread="{row["key"]}"]')
            await tap(pg, '[data-msgcard]')
            await pg.wait_for_timeout(400)
        rep = await pg.evaluate("() => { const d = document.querySelector('[data-fd-days]'); return d && d.getClientRects().length ? { text: d.innerText, people: [...d.querySelectorAll('[data-fd-day]')].map((x) => x.dataset.fdDay) } : null; }")
        step(rep is not None and A1 in rep['text'] and A3 in rep['text'] and rep['people'] == ['u_alberto', 'u_angel'], f'{who}: the card opens the day on the daily log: the crew member\'s words as he typed them, and the foreman\'s day under it ({rep and rep["people"]})')
        step(rep is not None and not MONEY.search(rep['text']), f'{who}: the day report carries no dollar sign')
        await shot(pg, '9c_report')
        await pg.evaluate("() => { typeof mbCloseModal === 'function' && mbCloseModal(); }")

        # ================= 25 minutes past closing: asked why, once =================
        who = 'late'
        await sign_in(pg, 'u_alberto')
        tid = await pg.evaluate(PUNCH, ['08:00', plus(close, 25)])
        await at(pg, plus(close, 30))
        await pg.evaluate("() => render()")
        await open_asst(pg)
        c = await pg.evaluate(CHAT)
        lateq = [a for a in (c['a'] if c else []) if 'Gracias por quedarte' in a]
        step(len(lateq) == 1 and 'Es para los datos y los reportes' in lateq[0] and '¿Es correcto?' in lateq[0], f'{who}: 25 minutes past closing he is thanked and asked if the time is right and what the work was, for data and reporting ({lateq})')
        WHY = 'Terminé de clavar la pared norte para no dejarla a medias'
        await say(pg, WHY)
        await pg.evaluate("() => render()")
        await home(pg)
        await open_asst(pg)
        c = await pg.evaluate(CHAT)
        n = len([a for a in (c['a'] if c else []) if 'Gracias por quedarte' in a])
        pc = await pg.evaluate("(id) => { const t = DB.time.find((x) => x.id === id) || {}; return t.pastClose || null; }", tid)
        step(n == 1 and pc and pc.get('what') == WHY and pc.get('answeredAt'), f'{who}: asked once, and his answer is kept with his hours, as typed ({n} time, {pc and pc.get("what")!r})')
        await home(pg)
        await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        card = await pg.evaluate("() => document.querySelectorAll('[data-tklatec]').length")
        step(card == 0, f'{who}: his Clock page does not ask the same question again ({card} cards)')

        # ================= the switch off: nothing is asked =================
        who = 'switch off'
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} if (typeof faMem !== 'undefined') faMem = null; }")
        await at(pg, plus(close, -5))
        await pg.evaluate("u => { signIn(u); render(); }", 'u_satish')
        await pg.wait_for_timeout(300)
        await pg.evaluate(PUNCH, ['08:00', ''])
        await pg.evaluate("() => { render(); view = 'pa'; render(); }")
        await pg.wait_for_timeout(400)
        off = await pg.evaluate("() => ({ on: faOn(), fd: !!(((DB.asst || {}).u_satish || {}).fd), msgs: (((DB.asst || {}).u_satish || {}).thread || []).filter((m) => m.fd).length, frame: !!document.getElementById('fa-top'), cls: document.body.classList.contains('fd-draft-on'), els: document.querySelectorAll('.fd-m, .fd-chip, [data-fd-draft]').length })")
        step(not off['on'] and not off['fd'] and off['msgs'] == 0 and not off['frame'] and not off['cls'] and off['els'] == 0, f'{who}: with the field app off, at closing time, the platform asks nothing and draws none of it ({off})')

        step(not errs, f'no script errors ({errs[:2]})')
        # ---- a day the job does not normally work (the clock's rule gives it no closing time): the questions still have a time to start from
        c = await pg.evaluate("""() => { const base = tkCloseIso, e = myEmp(), td = today(); let made = null, out = null;
          if (!(DB.time || []).some((t) => t.empId === e.id && t.date === td && !/^(void|rejected)$/.test(t.status || ''))) DB.time.push((made = { id: 'te_sat_check', empId: e.id, date: td, in: td + 'T08:00:00', out: '', projectId: 'p121', status: 'open', breakMin: 0, work: [] }));
          tkCloseIso = () => '';
          try { const D = fdDayOf(); out = D ? { close: D.close, end: tkgWindowOf(D.p).end, date: D.last.date } : null; } finally { tkCloseIso = base; made && (DB.time = DB.time.filter((x) => x !== made)); }
          return out; }""")
        step(bool(c) and c['close'] == f"{c['date']}T{c['end']}:00", f"a day the job does not normally work: the end-of-day questions use the job's usual end ({c})")
        await b.close()
    print(f'\n{"FAIL" if FAILS else "PASS"}: {len(FAILS)} failed')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
