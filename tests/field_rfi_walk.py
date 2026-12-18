"""The field app's RFI and RFQ page (src/fieldrfi.js), walked at 390x844.

Alan, 12-18: "let's add RFI/RFQ and change order". 12-16: "They should have the option to create RFQ and RFI's and
then send them"; who may: "Chen, Jeanette, PM, foreman, designer"; "Yes, they should go through a PM first."

The foreman (Angel) presses the plus, then RFI / RFQ:
- a page of the field app opens; two choices, RFI · Question and RFQ · Price; one button, Send to the PM by name;
- a question: the words, the sheet, where, what he suggests, a photo, Work Is Stopped; it is the office's own record
  (a field raise of type rfi to the PM, and the job's issue), and it is on his page, waiting;
- a price request: what it is for, a line from the job's own lines and a typed line, when it is needed; it is the
  office's own request (DB.rfqs), a draft that waits on the PM; no price is on his page, ever;
- the request cannot reach a vendor or leave the draft while it waits on the PM (the writer refuses; the desk says who);
- the PM (Alan) opens the page: both wait on him, the stopped question first; he answers one, passes one to the
  designer, sends the request back with a reason; the foreman edits and sends it again; the PM approves and it is the
  coordinator's;
- the foreman reads the answer, Got It closes it and the job's issue; his request reads With the coordinator;
- crew have no such button; a PM's own request needs no second read; the Flag page's Drawing Question opens this page;
- in Spanish the page is in Spanish.

Signing in, the language and the camera's picture are set by script; every other step is a tap, a typed key or a read
of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_rfi_walk.py
    FRQ_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FRQ_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]
Q1 = 'Is the soffit in the hall bath 84 or 86 inches'
Q2 = 'Which way does the pantry door swing'
PX = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='40' height='30'><rect width='40' height='30' fill='%23b9a58a'/></svg>"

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

async def typ(pg, sel, text):
    try:
        await pg.locator(sel).tap(timeout=3000)
        await pg.keyboard.type(text)
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    except Exception as e:
        print('  (could not type into ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(150)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

OPEN = "() => !!document.getElementById('frq-page')"
PAGE = "() => (document.getElementById('frq-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#frq-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
MODES = "() => [...document.querySelectorAll('#frq-page [data-frq-mode]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
MINE = "() => [...document.querySelectorAll('#frq-page [data-frq-mine] [data-frq-row]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
FORYOU = "() => [...document.querySelectorAll('#frq-page [data-frq-foryou] [data-frq-row]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
CARDS = "() => [...document.querySelectorAll('#frq-page .frq-acard')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
LINES = "() => [...document.querySelectorAll('#frq-page [data-frq-lines] [data-frq-line]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#frq-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
LASTR = "() => { const r = DB.field.raises[DB.field.raises.length - 1]; return r ? { id: r.id, type: r.type, pid: r.projectId, title: r.title, note: r.note, sheet: r.sheet, where: r.where || '', suggest: r.guess || '', stopped: !!r.stopped, by: r.by, to: r.to, cc: r.cc, status: r.status, photos: (r.photos || []).length, dueBy: r.dueBy } : {}; }"
LASTQ = "() => { const r = (DB.rfqs || [])[(DB.rfqs || []).length - 1]; return r ? { id: r.id, number: r.number, pid: r.projectId, title: r.title, status: r.status, sub: !!r.sub, needBy: r.needBy, n: r.lines.length, lines: r.lines.map(l => [l.item, +l.qty, l.unit, !!(l.estimateLineId || l.coLineId || l.invoiceLineId || l.selId || (l.line && 'hand' !== l.key))]), ask: r.ask || null, by: r.createdBy, vendors: (r.vendors || []).length } : {}; }"
TOP = "() => { const b = document.querySelector('#frq-page .ft-body'); b && (b.scrollTop = 0); }"

async def plus(pg, kind='rfi'):
    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def as_user(pg, uid, clock=None):
    await pg.evaluate("() => { try { ['frq-page', 'fg-page', 'ft-page'].forEach(i => { const e = document.getElementById(i); e && e.remove(); }); document.body.classList.remove('ft-open'); } catch (e) {} }")
    await sign_in(pg, uid)
    await pg.evaluate("(u) => { mReadPhoto = (cb) => cb(u); }", PX)
    await pg.wait_for_timeout(300)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FRQ_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '10:10')
        await as_user(pg, 'u_angel')
        pm = await pg.evaluate("() => tkFirst(fPerson('pm').name)")
        co = await pg.evaluate("() => tkFirst(fPerson('coord').name)")
        r0 = await pg.evaluate("() => DB.field.raises.length")
        q0 = await pg.evaluate("() => (DB.rfqs || []).length")

        # ---- the button opens the field app's own page
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        tiles = await pg.evaluate("() => [...document.querySelectorAll('[data-fa-create]')].map(b => b.dataset.faCreate)")
        step('rfi' in tiles, 'foreman: the plus menu has RFI / RFQ (%r)' % tiles)
        await tap(pg, '[data-fa-create="rfi"]')
        step(await pg.evaluate(OPEN), 'foreman: RFI / RFQ opens a page of the field app (view %r)' % await pg.evaluate("() => view"))
        if not await pg.evaluate(OPEN):
            print('%d of %d steps pass' % (N[0] - len(FAILS), N[0])); await b.close(); sys.exit(1)
        modes = await pg.evaluate(MODES)
        step(len(modes) == 2 and 'RFI' in modes[0] and 'Question' in modes[0] and 'RFQ' in modes[1] and 'Price' in modes[1], 'foreman: two choices, RFI · Question and RFQ · Price (%r)' % modes)
        bar = await pg.evaluate(BAR)
        step(await pg.evaluate("() => document.querySelectorAll('#frq-page .ft-primary').length") == 1 and bar == ['Send to ' + pm], 'foreman: one button, Send to the PM by name (%r)' % bar)
        step(await pg.evaluate(SIDEWAYS) == 0, 'foreman: the page does not scroll sideways')
        await shot(pg, '01_open')

        # ---- a question
        await tap(pg, '#frq-page [data-frq-send]')
        step(await pg.evaluate("() => DB.field.raises.length") == r0 and 'question' in (await pg.evaluate(TOAST)).lower(), 'foreman: nothing is sent with no question (%r)' % await pg.evaluate(TOAST))
        await pg.wait_for_timeout(1900)
        await typ(pg, '#frq-q', Q1)
        sheets = await pg.evaluate("() => { try { return plSheets(frqPid, { current: !0 }).map(s => String(s.number)); } catch (e) { return []; } }")
        if sheets:
            await tap(pg, '#frq-page [data-frq-open="sheet"]')
            await tap(pg, '#frq-page [data-frq-sheet="%s"]' % sheets[0])
            row = await pg.evaluate("() => ((document.querySelector('#frq-page [data-frq-open=\"sheet\"]') || {}).innerText || '').replace(/\\s+/g, ' ')")
            step(sheets[0] in row, 'foreman: the sheet is picked from the job\'s current sheets (%r)' % row)
        await typ(pg, '#frq-where', 'Hall bath, second floor')
        await typ(pg, '#frq-sug', 'Hold 84 to clear the duct')
        await tap(pg, '#frq-page [data-frq-cam]')
        due1 = await pg.evaluate("() => ((document.querySelector('#frq-page .frq-due') || {}).innerText || '').replace(/\\s+/g, ' ')")
        await tap(pg, '#frq-page [data-frq-stop]')
        due2 = await pg.evaluate("() => ((document.querySelector('#frq-page .frq-due') || {}).innerText || '').replace(/\\s+/g, ' ')")
        step(due1 != due2 and '4 hours' in due2 and await pg.evaluate("() => document.querySelector('#frq-page [data-frq-stop]').getAttribute('aria-checked')") == 'true',
             'foreman: Work Is Stopped shortens the answer clock (%r, then %r)' % (due1, due2))
        await shot(pg, '02_question')
        iss0 = await pg.evaluate("() => (DB.projects.find(p => p.id === frqPid).issues || []).length")
        await tap(pg, '#frq-page [data-frq-send]')
        L = await pg.evaluate(LASTR)
        step(L.get('type') == 'rfi' and L['to'] == 'pm' and L['cc'] == [] and L['title'].startswith(Q1) and L['stopped'] and L['photos'] == 1 and 'Hall bath' in L['where'] and 'Hold 84' in L['suggest'] and (not sheets or L['sheet'] == sheets[0]),
             'foreman: the question is the office\'s own record, to the PM only, with the sheet, where, the suggestion and the photo (%r)' % L)
        step(await pg.evaluate("(a) => { const I = DB.projects.find(p => p.id === a[0]).issues || []; return I.length === a[1] + 1 && I[I.length - 1].raiseId === a[2] && 'rfi' === I[I.length - 1].type; }", [L.get('pid'), iss0, L.get('id')]),
             'foreman: the question opens the job\'s issue, as the office\'s own dialog does')
        said = await pg.evaluate(TOAST)
        step(('Sent to ' + pm) in said and 'Open' not in said, 'foreman: one short line says where it went (%r)' % said)
        mine = await pg.evaluate(MINE)
        step(any(Q1 in m and 'Not seen yet' in m and 'Stopped' in m for m in mine), 'foreman: the question is on his page, waiting, marked stopped (%r)' % mine)
        step(await pg.evaluate("() => (document.getElementById('frq-q') || {}).value") == '', 'foreman: the form is clear for the next one')
        rid1 = L.get('id')
        await pg.wait_for_timeout(1900)
        if sheets:
            await tap(pg, '#frq-page [data-frq-open="sheet"]')
            await tap(pg, '#frq-page [data-frq-sheet="%s"]' % sheets[0])
            dup = await pg.evaluate("() => ((document.querySelector('#frq-page .frq-dup') || {}).innerText || '').replace(/\\s+/g, ' ')")
            step('Asked Already' in dup and Q1[:20] in dup, 'foreman: an open question on the same sheet shows before he asks it twice (%r)' % dup)
            await tap(pg, '#frq-page [data-frq-open="sheet"]')
            await tap(pg, '#frq-page [data-frq-sheet=""]')
        await typ(pg, '#frq-q', Q2)
        await tap(pg, '#frq-page [data-frq-send]')
        L2 = await pg.evaluate(LASTR)
        step(L2.get('title', '').startswith(Q2) and not L2['stopped'] and L2['dueBy'] >= L['dueBy'], 'foreman: a second question, not stopped, carries the two-day clock (%r, %r)' % (L['dueBy'], L2.get('dueBy')))
        rid2 = L2.get('id')
        await pg.wait_for_timeout(1900)

        # ---- a price request
        await pg.evaluate(TOP)
        await tap(pg, '#frq-page [data-frq-mode="rfq"]')
        step(await pg.evaluate("() => !!document.getElementById('frq-for') && !document.getElementById('frq-q')"), 'foreman: RFQ · Price shows the price form')
        await tap(pg, '#frq-page [data-frq-send]')
        step(await pg.evaluate("() => (DB.rfqs || []).length") == q0, 'foreman: nothing is sent with no lines (%r)' % await pg.evaluate(TOAST))
        await pg.wait_for_timeout(1900)
        await typ(pg, '#frq-for', 'Stair railing, parlor floor')
        srcs = await pg.evaluate("() => { try { return rfqLineSources(frqPid).length; } catch (e) { return 0; } }")
        if srcs:
            await tap(pg, '#frq-page [data-frq-open="joblines"]')
            sheet = await pg.evaluate("() => ((document.querySelector('#frq-page .ft-sheet') || {}).innerText || '')")
            step(not MONEY.search(sheet) and await pg.evaluate("() => document.querySelectorAll('#frq-page [data-frq-src]').length") >= 1, 'foreman: the job\'s own lines are offered by name, with no money (%d lines)' % srcs)
            await shot(pg, '03_job_lines')
            await tap(pg, '#frq-page [data-frq-src]')
            if await pg.evaluate("() => !!document.querySelector('#frq-page [data-frq-srcdone]')"): await tap(pg, '#frq-page [data-frq-srcdone]')
        await tap(pg, '#frq-page [data-frq-open="line"]')
        await typ(pg, '#frq-item', 'Oak handrail, 2 1/4 round')
        await typ(pg, '#frq-qty', '28')
        await pg.evaluate("() => { const u = document.getElementById('frq-unit'); u && (u.value = ''); }")
        await typ(pg, '#frq-unit', 'lf')
        await tap(pg, '#frq-page [data-frq-lineadd]')
        lines = await pg.evaluate(LINES)
        step(len(lines) == (2 if srcs else 1) and 'Oak handrail' in lines[-1] and '28' in lines[-1] and 'lf' in lines[-1], 'foreman: the lines read what, how many and the unit (%r)' % lines)
        need = await pg.evaluate("() => iso(addDays(today(), 14))")
        await pg.evaluate("(d) => { const e = document.getElementById('frq-need'); e.value = d; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }", need)
        await typ(pg, '#frq-note', 'Match the rail on the garden floor')
        await shot(pg, '04_price')
        await tap(pg, '#frq-page [data-frq-send]')
        Q = await pg.evaluate(LASTQ)
        step(await pg.evaluate("() => (DB.rfqs || []).length") == q0 + 1 and Q['status'] == 'draft' and Q['title'] == 'Stair railing, parlor floor' and Q['needBy'] == need and Q['n'] == len(lines)
             and Q['ask'] and not Q['ask'].get('okAt') and Q['vendors'] == 0, 'foreman: the request is the office\'s own, a draft that waits on the PM (%r)' % Q)
        step((not srcs) or Q['lines'][0][3], 'foreman: a line picked from the job carries its link from the start (%r)' % Q.get('lines'))
        mine = await pg.evaluate(MINE)
        step(any('Stair railing' in m and ('Waiting on ' + pm) in m for m in mine), 'foreman: the request is on his page, waiting on the PM (%r)' % mine)
        step(not MONEY.search(await pg.evaluate(PAGE)), 'foreman: no money on the page')
        qid = Q.get('id')
        await shot(pg, '05_waiting')
        # his request, opened
        await tap(pg, '#frq-page [data-frq-mine] [data-frq-row="rfq:%s"]' % qid)
        page = await pg.evaluate(PAGE)
        step('Oak handrail' in page and ('Waiting on ' + pm) in page and not MONEY.search(page), 'foreman: his request opens with its lines and where it stands, no money (%r)' % page[:160].replace('\n', ' | '))
        await tap(pg, '#frq-page [data-frq-back]')

        # ---- it cannot reach a vendor while it waits on the PM
        gate = await pg.evaluate("""(id) => { const r = rfqById(id), v = (DB.vendors || []).filter(x => x.email).slice(0, 3).map(x => x.id); let sent = !0; try { sent = rfqSend(r, v, iso(addDays(today(), 5))); } catch (e) { sent = 'threw'; } return { sent: sent, status: r.status, hold: rfqPmHold(r), state: rfqStateOf(r).label, actor: rfqStateOf(r).actor }; }""", qid)
        step(gate['sent'] is False and gate['status'] == 'draft' and gate['hold'] and gate['actor'] == 'pm', 'the writer refuses to send it to vendors while it waits on the PM (%r)' % gate)
        await pg.evaluate("() => { const t = document.getElementById('toast'); t && t.classList.remove('on', 'act', 'toast-up'); }")

        # ---- the escalation clock: a stopped question goes up after four working hours, the other one does not
        esc = await pg.evaluate("""(a) => { const r1 = DB.field.raises.find(x => x.id === a[0]), r2 = DB.field.raises.find(x => x.id === a[1]), at1 = r1.at, at2 = r2.at, back = new Date(appNowMs() - 5 * 36e5);
            const stamp = iso(back) + 'T' + String(back.getHours()).padStart(2, '0') + ':' + String(back.getMinutes()).padStart(2, '0') + ':00';
            r1.at = stamp; r2.at = stamp; fTick(); const out = [!!r1.escalated, !!r2.escalated, fWorkHours(r1.at)];
            r1.at = at1; r2.at = at2; r1.escalated = !1; delete r1.escalatedAt; r1.cc = []; return out; }""", [rid1, rid2])
        step(esc[2] < 4 or (esc[0] and not esc[1]), 'a stopped question escalates after four working hours; the two-day one does not (%r)' % esc)

        # ---- the PM
        await as_user(pg, 'u_alan')
        await plus(pg)
        step(await pg.evaluate("() => !!document.getElementById('frq-q') && !frqFor && !frqLines.length"), 'PM: the page opens on the question, with nothing left from the last person')
        fy = await pg.evaluate(FORYOU)
        step(len(fy) >= 3 and Q1 in fy[0] and 'Stopped' in fy[0] and any('Stair railing' in x for x in fy) and any(Q2 in x for x in fy), 'PM: both questions and the request wait on him, the stopped question first (%r)' % fy)
        await shot(pg, '06_pm')
        await tap(pg, '#frq-page [data-frq-foryou] [data-frq-row="rfi:%s"]' % rid1)
        page = await pg.evaluate(PAGE)
        step(Q1 in page and 'Hall bath' in page and 'Hold 84' in page and 'Work Is Stopped' in page and await pg.evaluate("() => document.querySelectorAll('#frq-page .ft-shot').length") == 1,
             'PM: the question opens with where, what the foreman suggests, the photo and that work is stopped (%r)' % page[:200].replace('\n', ' | '))
        step(await pg.evaluate("(id) => DB.field.raises.find(r => r.id === id).status", rid1) == 'seen', 'PM: opening it marks it seen')
        bar = await pg.evaluate(BAR)
        step(await pg.evaluate("() => document.querySelectorAll('#frq-page .ft-primary').length") == 1 and 'Answer' in bar, 'PM: one button, Answer; Send to Designer beside it (%r)' % bar)
        await shot(pg, '07_pm_question')
        await tap(pg, '#frq-page [data-frq-open="answer"]')
        await typ(pg, '#frq-ans', 'Hold 84 inches. The duct wins.')
        await tap(pg, '#frq-page [data-frq-anssend]')
        A = await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id), p = DB.projects.find(x => x.id === r.projectId), is = (p.issues || []).find(i => i.raiseId === id); return { status: r.status, answer: r.answer, by: r.answeredBy, issue: is && is.status }; }", rid1)
        step(A['status'] == 'answered' and 'Hold 84' in A['answer'] and A['issue'] == 'answered', 'PM: the answer is on the question and the job\'s issue is answered (%r)' % A)
        await pg.wait_for_timeout(1900)
        if await pg.evaluate("() => !!fPerson('designer')"):
            des = await pg.evaluate("() => tkFirst(fPerson('designer').name)")
            await tap(pg, '#frq-page [data-frq-foryou] [data-frq-row="rfi:%s"]' % rid2)
            await tap(pg, '#frq-page [data-frq-fwd]')
            F = await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id); return { to: r.to, cc: r.cc, status: r.status }; }", rid2)
            step(F['to'] == 'designer' and 'pm' in F['cc'] and des in await pg.evaluate(TOAST), 'PM: Send to Designer passes the question on with the PM copied (%r, %r)' % (F, await pg.evaluate(TOAST)))
            await pg.wait_for_timeout(1900)
        # the request: send it back
        if await pg.evaluate("() => !document.querySelector('#frq-page [data-frq-foryou]')"): await tap(pg, '#frq-page [data-frq-back]')
        await tap(pg, '#frq-page [data-frq-foryou] [data-frq-row="rfq:%s"]' % qid)
        page = await pg.evaluate(PAGE)
        bar = await pg.evaluate(BAR)
        step('Oak handrail' in page and 'Match the rail' in page and 'Approve' in bar and 'Send Back' in bar and not MONEY.search(page), 'PM: the request opens with its lines and the note; Approve and Send Back (%r)' % bar)
        await shot(pg, '08_pm_request')
        await tap(pg, '#frq-page [data-frq-open="back"]')
        await typ(pg, '#frq-backnote', 'Count the returns too')
        await tap(pg, '#frq-page [data-frq-backsend]')
        Q = await pg.evaluate("(id) => { const r = rfqById(id); return { status: r.status, ask: r.ask }; }", qid)
        step(Q['status'] == 'draft' and Q['ask'].get('backAt') and 'returns' in Q['ask'].get('backNote', ''), 'PM: Send Back returns it with the reason (%r)' % Q['ask'])
        await pg.wait_for_timeout(1900)

        # ---- the foreman fixes it and sends it again
        await as_user(pg, 'u_angel')
        await plus(pg)
        cards = await pg.evaluate(CARDS)
        step(any(Q1 in c and 'Hold 84' in c for c in cards) and any('Stair railing' in c and 'Count the returns' in c for c in cards), 'foreman: the answer and the request sent back are first on his page (%r)' % cards)
        await shot(pg, '09_answers')
        await tap(pg, '#frq-page [data-frq-edit="%s"]' % qid)
        lines = await pg.evaluate(LINES)
        step(await pg.evaluate("() => (document.getElementById('frq-for') || {}).value") == 'Stair railing, parlor floor' and any('Oak handrail' in l for l in lines), 'foreman: Edit loads the request back into the form (%r)' % lines)
        await tap(pg, '#frq-page [data-frq-open="line"]')
        await typ(pg, '#frq-item', 'Handrail returns')
        await typ(pg, '#frq-qty', '4')
        await tap(pg, '#frq-page [data-frq-lineadd]')
        nq = await pg.evaluate("() => (DB.rfqs || []).length")
        await tap(pg, '#frq-page [data-frq-send]')
        Q = await pg.evaluate("(id) => { const r = rfqById(id); return { status: r.status, n: r.lines.length, ask: r.ask, items: r.lines.map(l => l.item) }; }", qid)
        step(await pg.evaluate("() => (DB.rfqs || []).length") == nq and 'Handrail returns' in Q['items'] and not Q['ask'].get('backAt') and not Q['ask'].get('okAt'), 'foreman: sending again updates the same request and it waits on the PM again (%r)' % Q)
        await pg.wait_for_timeout(1900)
        await pg.evaluate(TOP)
        await tap(pg, '#frq-page .frq-acard [data-frq-gotit="%s"]' % rid1)
        G = await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id), p = DB.projects.find(x => x.id === r.projectId), is = (p.issues || []).find(i => i.raiseId === id); return [r.status, is && is.status]; }", rid1)
        step(G == ['closed', 'closed'], 'foreman: Got It closes the question and the job\'s issue (%r)' % G)
        await pg.wait_for_timeout(1900)

        # ---- the PM approves; it is the coordinator's
        await as_user(pg, 'u_alan')
        await plus(pg)
        await tap(pg, '#frq-page [data-frq-foryou] [data-frq-row="rfq:%s"]' % qid)
        await tap(pg, '#frq-page [data-frq-ok]')
        Q = await pg.evaluate("(id) => { const r = rfqById(id); return { status: r.status, ask: r.ask, state: rfqStateOf(r).actor }; }", qid)
        said = await pg.evaluate(TOAST)
        step(Q['status'] == 'purchasing' and Q['ask'].get('okAt') and Q['state'] == 'coord' and co in said, 'PM: Approve moves it to Purchasing for the coordinator (%r, %r)' % (Q, said))
        await pg.wait_for_timeout(1900)
        step(not any('Stair railing' in x for x in await pg.evaluate(FORYOU)), 'PM: it no longer waits on him')
        # a PM's own request needs no second read
        await pg.evaluate(TOP)
        await tap(pg, '#frq-page [data-frq-mode="rfq"]')
        bar = await pg.evaluate(BAR)
        await typ(pg, '#frq-for', 'Stone threshold, entry')
        await tap(pg, '#frq-page [data-frq-open="line"]')
        await typ(pg, '#frq-item', 'Bluestone threshold 36 by 6')
        await typ(pg, '#frq-qty', '1')
        await tap(pg, '#frq-page [data-frq-lineadd]')
        await tap(pg, '#frq-page [data-frq-send]')
        Q2r = await pg.evaluate(LASTQ)
        if Q2r.get('title') != 'Stone threshold, entry': print('  (after Send: toast %r, lines %r, for %r)' % (await pg.evaluate(TOAST), await pg.evaluate(LINES), await pg.evaluate("() => frqFor")), flush=True)
        step(bar == ['Send to ' + co] and Q2r['title'] == 'Stone threshold, entry' and Q2r['status'] == 'purchasing', 'PM: his own request goes straight to the coordinator (%r, %r)' % (bar, Q2r.get('status')))
        await pg.wait_for_timeout(1900)

        # ---- the foreman reads where it stands
        await as_user(pg, 'u_angel')
        await plus(pg)
        mine = await pg.evaluate(MINE)
        step(any('Stair railing' in m and ('With ' + co) in m for m in mine), 'foreman: his request reads With the coordinator (%r)' % mine)
        step(not MONEY.search(await pg.evaluate(PAGE)), 'foreman: still no money on the page')
        await shot(pg, '10_with_coord')
        # the Flag page's Drawing Question opens this page
        await tap(pg, '#frq-page [data-frq-back]')
        await plus(pg, 'flag')
        await tap(pg, '#fg-page [data-fg-kind="rfi"]')
        step(await pg.evaluate(OPEN) and await pg.evaluate("() => !document.getElementById('fg-page') && !!document.getElementById('frq-q')"), 'foreman: Drawing Question on the Flag page opens this page, on the question')
        await tap(pg, '#frq-page [data-frq-back]')
        # Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'es'; }")
        await as_user(pg, 'u_angel')
        await plus(pg)
        await pg.wait_for_timeout(400)
        page = await pg.evaluate(PAGE)
        step('Pregunta' in page and 'Precio' in page and ('Mandar a ' + pm) in page and 'Question' not in page and 'Send to' not in page, 'foreman in Spanish: the page is in Spanish (%r)' % page[:160].replace('\n', ' | '))
        step(await pg.evaluate(SIDEWAYS) == 0, 'foreman in Spanish: the page does not scroll sideways')
        await shot(pg, '11_spanish')
        await tap(pg, '#frq-page [data-frq-back]')
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'en'; }")

        # ---- who has the button
        for uid, want in (('u_alberto', False), ('u_alex', False), ('u_chen', True)):
            await as_user(pg, uid)
            await tap(pg, '#fa-bar [data-fa-tab="plus"]')
            tiles = await pg.evaluate("() => [...document.querySelectorAll('[data-fa-create]')].map(b => b.dataset.faCreate)")
            step(('rfi' in tiles) == want, '%s: RFI / RFQ %s on the plus menu (%r)' % (uid, 'is' if want else 'is not', tiles))
            await pg.evaluate("() => { try { faSheetOn = !1; faDraw(); } catch (e) {} }")

        # ---- the desk: the request waits on the PM by name, and cannot be pushed past him
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '0'); } catch (e) {} }")
        hold = await pg.evaluate("""() => { const me = DB.users.find(u => u.id === 'u_angel'); const r = rfqCreate({ projectId: 'p121', title: 'Desk check', lines: [{ key: 'hand', item: 'Test line', qty: 2, unit: 'ea' }], by: me.name }); r.ask = { by: me.name, uid: me.id, at: appNowIso(), pm: fPerson('pm').name, pmUid: fPerson('pm').id, note: '', okAt: '', okBy: '', backAt: '', backNote: '', photos: [] }; save(); return r.id; }""")
        await sign_in(pg, 'u_chen')
        await pg.evaluate("(id) => rfqOpenFor(id)", hold)
        await pg.wait_for_timeout(600)
        desk = await pg.evaluate("() => (document.getElementById('main') || document.body).innerText")
        step('PM Review' in desk and await pg.evaluate("() => !document.getElementById('rfq-to-buy') && !document.getElementById('rfq-to-fm')"), 'coordinator at the desk: the request reads PM Review and has no way past the PM')
        step(not await pg.evaluate("(id) => mApprovals().some(x => x.id === 'rfq:' + id + ':pm')", hold), 'coordinator at the desk: it is not in the coordinator\'s queue')
        await sign_in(pg, 'u_alan')
        step(await pg.evaluate("(id) => mApprovals().some(x => x.id === 'rfq:' + id + ':pm')", hold), 'PM at the desk: it is in the PM\'s queue')
        await pg.evaluate("(id) => rfqOpenFor(id)", hold)
        await pg.wait_for_timeout(600)
        step(await pg.evaluate("() => !!document.getElementById('rfq-pm-ok') && !!document.getElementById('rfq-pm-back')"), 'PM at the desk: Approve and Send Back are on the request')
        await pg.evaluate("() => document.getElementById('rfq-pm-ok').click()")
        await pg.wait_for_timeout(500)
        step(await pg.evaluate("(id) => rfqById(id).status", hold) == 'purchasing', 'PM at the desk: Approve moves it to Purchasing')

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    print('%d of %d steps pass' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
