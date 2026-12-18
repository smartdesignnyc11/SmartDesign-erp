"""The field app's Change Order page (src/fieldco.js), walked at 390x844.

Alan, 12-18: "let's add RFI/RFQ and change order". The field sees that a change order was started, never the amount;
nothing reaches a client from the phone; crew do not see change orders.

The foreman (Angel) presses the plus, then Change Order:
- a page of the field app opens: the job, What Changed, Why, Where, Hours It Adds, a photo, Work Is Stopped, and one
  button, Send to the PM by name; under it, every change on the job and where it stands, with no money;
- his ask is the office's own record (a field raise to the PM), with the photo filed on the job; it is on the page,
  waiting; it is not on the desk's Needs a Change Order list until the PM says it is an extra;
- the PM (Alan) opens the page: it waits on him; his answers follow the Standard ("No extra work without a signed
  change order before the work starts. Emergency safety work is the only exception"): Price It First makes it an
  extra the field must not start until the client signs, and the desk lists it under Needs a Change Order; Safety,
  Start Now is the exception, on the audit trail, and the desk still owes its change order;
- the foreman reads the decision first on his page; Got It; the row reads Do Not Start, Being Priced;
- the desk drafts the change order (by script, as Write the Change Order does), sends it and the client approves:
  the row reads With the Client, then Approved (Do Not Start is gone); the amount is never on the foreman's page;
- a client's ask answered No Charge reads No Charge and never reaches the Needs a Change Order list;
- a PM's own ask is an extra as it is made; crew have no such button; in Spanish the page is in Spanish;
- a moment marked Change Order in a recorded walkthrough opens this form with its words, and so does an answered question
  on the RFI page.

Signing in, the language, the camera's picture and the desk's steps are set by script; every other step is a tap, a
typed key or a read of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_co_walk.py
    FCO_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FCO_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]
W1 = 'Rotten joist under the hall bath, sister two joists'
W2 = 'Client wants an outlet at the window seat'
W3 = 'Loose plaster over the stair, take it down'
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

OPEN = "() => !!document.getElementById('fco-page')"
PAGE = "() => (document.getElementById('fco-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#fco-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
LOG = "() => [...document.querySelectorAll('#fco-page [data-fco-log] .fg-row')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
FORYOU = "() => [...document.querySelectorAll('#fco-page [data-fco-foryou] [data-fco-row]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
CARDS = "() => [...document.querySelectorAll('#fco-page .fco-acard')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#fco-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
LASTR = "() => { const r = DB.field.raises[DB.field.raises.length - 1]; return r ? { id: r.id, type: r.type, pid: r.projectId, title: r.title, where: r.where || '', stopped: !!r.stopped, by: r.by, to: r.to, status: r.status, decision: r.decision || '', photos: (r.photos || []).length, ask: r.coAsk || null, wanted: !!r.coWanted } : {}; }"
NEEDS = "(id) => PRED.needsChangeOrder.rows().some(x => x.r && x.r.id === id)"
TOP = "() => { const b = document.querySelector('#fco-page .ft-body'); b && (b.scrollTop = 0); }"

async def plus(pg, kind='co'):
    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def as_user(pg, uid):
    await pg.evaluate("() => { try { ['fco-page', 'frq-page', 'fg-page', 'ft-page', 'fmeet-page'].forEach(i => { const e = document.getElementById(i); e && e.remove(); }); document.body.classList.remove('ft-open'); } catch (e) {} }")
    await sign_in(pg, uid)
    await pg.evaluate("(u) => { mReadPhoto = (cb) => cb(u); }", PX)
    await pg.wait_for_timeout(300)

async def row_of(pg, rid):
    return await pg.evaluate("(id) => ((document.querySelector('#fco-page [data-fco-log] [data-fco-row=\"' + id + '\"]') || {}).innerText || '').replace(/\\s+/g, ' ').trim()", rid)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FCO_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '10:10')
        await as_user(pg, 'u_angel')
        pm = await pg.evaluate("() => tkFirst(fPerson('pm').name)")
        r0 = await pg.evaluate("() => DB.field.raises.length")

        # ---- the button opens the field app's own page
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        tiles = await pg.evaluate("() => [...document.querySelectorAll('[data-fa-create]')].map(b => b.dataset.faCreate)")
        step('co' in tiles, 'foreman: the plus menu has Change Order (%r)' % tiles)
        await tap(pg, '[data-fa-create="co"]')
        step(await pg.evaluate(OPEN), 'foreman: Change Order opens a page of the field app (view %r)' % await pg.evaluate("() => view"))
        if not await pg.evaluate(OPEN):
            print('%d of %d steps pass' % (N[0] - len(FAILS), N[0])); await b.close(); sys.exit(1)
        bar = await pg.evaluate(BAR)
        step(await pg.evaluate("() => document.querySelectorAll('#fco-page .ft-primary').length") == 1 and bar == ['Send to ' + pm], 'foreman: one button, Send to the PM by name (%r)' % bar)
        whys = await pg.evaluate("() => [...document.querySelectorAll('#fco-page [data-fco-why]')].map(b => b.innerText.trim())")
        step(whys == ['Client Asked', 'Hidden Condition', 'Plans Changed'], 'foreman: why it changed: three choices (%r)' % whys)
        page = await pg.evaluate(PAGE)
        step(not MONEY.search(page) and await pg.evaluate(SIDEWAYS) == 0, 'foreman: no money on the page, and it does not scroll sideways')
        await shot(pg, '01_open')

        # ---- the ask
        await tap(pg, '#fco-page [data-fco-send]')
        step(await pg.evaluate("() => DB.field.raises.length") == r0, 'foreman: nothing is sent with no words (%r)' % await pg.evaluate(TOAST))
        await pg.wait_for_timeout(1900)
        await typ(pg, '#fco-what', W1)
        await tap(pg, '#fco-page [data-fco-send]')
        step(await pg.evaluate("() => DB.field.raises.length") == r0 and 'why' in (await pg.evaluate(TOAST)).lower(), 'foreman: nothing is sent until he says why it changed (%r)' % await pg.evaluate(TOAST))
        await pg.wait_for_timeout(1900)
        await tap(pg, '#fco-page [data-fco-why="hidden"]')
        await typ(pg, '#fco-where', 'Hall bath floor')
        await typ(pg, '#fco-hours', '6')
        await tap(pg, '#fco-page [data-fco-cam]')
        await tap(pg, '#fco-page [data-fco-stop]')
        await shot(pg, '02_ask')
        await tap(pg, '#fco-page [data-fco-send]')
        L = await pg.evaluate(LASTR)
        step(L.get('type') == 'extra' and L['to'] == 'pm' and L['title'] == W1 and L['stopped'] and L['photos'] == 1 and 'Hall bath' in L['where'] and L['ask'] and L['ask'].get('cause') == 'hidden' and float(L['ask'].get('hours') or 0) == 6,
             'foreman: the ask is the office\'s own record, to the PM, with why, where, the hours and the photo (%r)' % L)
        rid = L.get('id')
        step(not await pg.evaluate(NEEDS, rid), 'the desk does not list it under Needs a Change Order before the PM decides')
        said = await pg.evaluate(TOAST)
        step(('Sent to ' + pm) in said and 'Open' not in said, 'foreman: one short line says where it went (%r)' % said)
        row = await row_of(pg, rid)
        step(W1 in row and ('Waiting on ' + pm) in row and 'Stopped' in row, 'foreman: it is on the job\'s list, waiting on the PM, marked stopped (%r)' % row)
        step(await pg.evaluate("() => (document.getElementById('fco-what') || {}).value") == '', 'foreman: the form is clear for the next one')
        await shot(pg, '03_waiting')
        await pg.wait_for_timeout(1900)
        # a client's ask
        await typ(pg, '#fco-what', W2)
        await tap(pg, '#fco-page [data-fco-why="client"]')
        await tap(pg, '#fco-page [data-fco-send]')
        L2 = await pg.evaluate(LASTR)
        step(L2.get('type') == 'clientq' and L2['title'] == W2 and not L2['stopped'] and not L2['wanted'], 'foreman: what the client asked for goes to the PM as the client\'s ask (%r)' % L2)
        rid2 = L2.get('id')
        await pg.wait_for_timeout(1900)
        # a third, which the PM will call safety work
        await typ(pg, '#fco-what', W3)
        await tap(pg, '#fco-page [data-fco-why="hidden"]')
        await tap(pg, '#fco-page [data-fco-send]')
        rid3 = (await pg.evaluate(LASTR)).get('id')
        await pg.wait_for_timeout(1900)

        # ---- the PM decides
        await as_user(pg, 'u_alan')
        await plus(pg)
        fy = await pg.evaluate(FORYOU)
        step(len(fy) >= 2 and W1 in fy[0] and 'Stopped' in fy[0] and any(W2 in x for x in fy), 'PM: both wait on him, the stopped one first (%r)' % fy)
        await shot(pg, '04_pm')
        await tap(pg, '#fco-page [data-fco-foryou] [data-fco-row="%s"]' % rid)
        page = await pg.evaluate(PAGE)
        step(W1 in page and 'Hall bath' in page and 'Hidden Condition' in page and '6' in page and 'Work Is Stopped' in page and await pg.evaluate("() => document.querySelectorAll('#fco-page .ft-shot').length") == 1,
             'PM: the ask opens with why, where, the hours it adds, the photo and that work is stopped (%r)' % page[:220].replace('\n', ' | '))
        bar = await pg.evaluate(BAR)
        step(await pg.evaluate("() => document.querySelectorAll('#fco-page .ft-primary').length") == 1 and bar == ['Answer'], 'PM: one button, Answer (%r)' % bar)
        await shot(pg, '05_pm_ask')
        await tap(pg, '#fco-page [data-fco-open="decide"]')
        decs = await pg.evaluate("() => [...document.querySelectorAll('#fco-page [data-fco-dec]')].map(b => b.innerText.trim())")
        step(decs == ['Price It First', 'Safety, Start Now', 'No Charge', 'Hold', 'Call Me'], 'PM: the answers follow the Standard: an extra waits for the price and the signature, or starts now as safety work (%r)' % decs)
        await tap(pg, '#fco-page [data-fco-decsend]')
        step(await pg.evaluate("(id) => DB.field.raises.find(r => r.id === id).status", rid) != 'answered', 'PM: nothing is sent until an answer is picked (%r)' % await pg.evaluate(TOAST))
        await pg.wait_for_timeout(1900)
        await tap(pg, '#fco-page [data-fco-dec="wait"]')
        await typ(pg, '#fco-say', 'Photograph before and after. I will write it today.')
        await shot(pg, '06_pm_answer')
        await tap(pg, '#fco-page [data-fco-decsend]')
        A = await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id); return { status: r.status, decision: r.decision, answer: r.answer, by: r.answeredBy, start: (r.coAsk || {}).start || '' }; }", rid)
        step(A['status'] == 'answered' and A['decision'] == 'extra' and A['start'] == 'signed' and 'Photograph' in A['answer'], 'PM: the answer is on the ask, as the desk\'s own answer writes it (%r)' % A)
        step(await pg.evaluate(NEEDS, rid), 'the desk now lists it under Needs a Change Order')
        await pg.wait_for_timeout(1900)
        # the client's ask: no charge
        await tap(pg, '#fco-page [data-fco-foryou] [data-fco-row="%s"]' % rid2)
        await tap(pg, '#fco-page [data-fco-open="decide"]')
        await tap(pg, '#fco-page [data-fco-dec="nocharge"]')
        await tap(pg, '#fco-page [data-fco-decsend]')
        B = await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id); return { status: r.status, decision: r.decision, wanted: !!r.coWanted }; }", rid2)
        step(B == {'status': 'answered', 'decision': 'nocharge', 'wanted': False} and not await pg.evaluate(NEEDS, rid2), 'PM: No Charge answers it and it never reaches Needs a Change Order (%r)' % B)
        await pg.wait_for_timeout(1900)
        # safety work: the Standard's one exception, on the record
        await tap(pg, '#fco-page [data-fco-foryou] [data-fco-row="%s"]' % rid3)
        await tap(pg, '#fco-page [data-fco-open="decide"]')
        await tap(pg, '#fco-page [data-fco-dec="now"]')
        await typ(pg, '#fco-say', 'Take it down today and photograph it.')
        await tap(pg, '#fco-page [data-fco-decsend]')
        C = await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id); return { decision: r.decision, start: (r.coAsk || {}).start || '', logged: (DB.audit || []).some(a => a.action === 'extra-started-as-safety' && a.refId === id) }; }", rid3)
        step(C['decision'] == 'extra' and C['start'] == 'now' and await pg.evaluate(NEEDS, rid3), 'PM: Safety, Start Now is an extra that may start, and the desk still owes its change order (%r)' % C)
        step(C['logged'], 'PM: starting before a signed change order is on the audit trail')
        await pg.wait_for_timeout(1900)
        # a PM's own ask is an extra as it is made
        await pg.evaluate(TOP)
        await typ(pg, '#fco-what', 'Add blocking for the grab bars, primary bath')
        await tap(pg, '#fco-page [data-fco-why="plans"]')
        await tap(pg, '#fco-page [data-fco-send]')
        L3 = await pg.evaluate(LASTR)
        step(L3.get('title', '').startswith('Add blocking') and L3['status'] == 'answered' and L3['decision'] == 'extra' and await pg.evaluate(NEEDS, L3.get('id')), 'PM: his own ask is an extra as it is made, and on the desk\'s list (%r)' % L3)
        await pg.wait_for_timeout(1900)

        # ---- the foreman reads the decision
        await as_user(pg, 'u_angel')
        await plus(pg)
        cards = await pg.evaluate(CARDS)
        step(any(W1 in c and 'Do not start until the client signs' in c and 'Photograph' in c for c in cards) and any(W2 in c and 'no charge' in c.lower() for c in cards) and any(W3 in c and 'Start now' in c for c in cards), 'foreman: the PM\'s decisions are first on his page, in big words (%r)' % cards)
        await shot(pg, '07_decided')
        await tap(pg, '#fco-page .fco-acard [data-fco-gotit="%s"]' % rid)
        step(await pg.evaluate("(id) => DB.field.raises.find(r => r.id === id).status", rid) == 'closed', 'foreman: Got It closes the ask')
        await pg.wait_for_timeout(1900)
        row = await row_of(pg, rid)
        row2 = await row_of(pg, rid2)
        row3 = await row_of(pg, rid3)
        step('Being Priced' in row and 'Do Not Start' in row and 'No Charge' in row2 and 'Start Now' in row3 and 'Do Not Start' not in row3, 'foreman: the extra reads Do Not Start and Being Priced, the safety work Start Now, the other No Charge (%r, %r, %r)' % (row, row2, row3))

        # ---- the desk drafts it, sends it, the client approves: the row follows, with no amount
        co = await pg.evaluate("""(id) => { const r = DB.field.raises.find(x => x.id === id), p = DB.projects.find(x => x.id === r.projectId); const d = flWriteCO({ kind: 'extra', p: p, r: r, name: r.title, co: null }, 3200, !1); return d ? { id: d.id, number: d.number, status: d.status, total: docTotal(d).total } : null; }""", rid)
        await pg.evaluate("() => { const t = document.getElementById('toast'); t && t.classList.remove('on', 'act', 'toast-up'); }")
        await as_user(pg, 'u_angel')
        await plus(pg)
        row = await row_of(pg, rid)
        step(co and co['total'] == 3200 and 'Being Priced' in row and 'Do Not Start' in row and co['number'] in row, 'foreman: a drafted change order still reads Being Priced, by its number (%r, %r)' % (co, row))
        await pg.evaluate("(id) => { clCoOf(id).d.status = 'sent'; save(); fcoDraw(); }", (co or {}).get('id'))
        row = await row_of(pg, rid)
        step('With the Client' in row and 'Do Not Start' in row, 'foreman: sent to the client reads With the Client, still Do Not Start (%r)' % row)
        await pg.evaluate("(id) => { clCoOf(id).d.status = 'approved'; save(); fcoDraw(); }", (co or {}).get('id'))
        row = await row_of(pg, rid)
        step('Approved' in row and 'Do Not Start' not in row, 'foreman: approved by the client reads Approved, and Do Not Start is gone (%r)' % row)
        page = await pg.evaluate(PAGE)
        step(not MONEY.search(page) and '3,200' not in page and '3200' not in page, 'foreman: the amount is not on his page')
        docs = await pg.evaluate("() => [...document.querySelectorAll('#fco-page [data-fco-log] .fco-doc')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
        open_docs = [d for d in docs if 'With the Client' in d or 'Being Priced' in d]
        step(all('Do Not Start' in d for d in open_docs) and not any('Do Not Start' in d for d in docs if 'Approved' in d and 'Not Approved' not in d), 'foreman: a change order the desk wrote reads Do Not Start until the client approves it (%r)' % docs)
        await pg.evaluate("() => { const e = document.querySelector('#fco-page [data-fco-log]'); e && e.scrollIntoView({ block: 'center' }); }")
        await shot(pg, '08_approved')
        await tap(pg, '#fco-page [data-fco-log] [data-fco-row="%s"]' % rid)
        page = await pg.evaluate(PAGE)
        step('Approved' in page and 'The client signed. Go ahead' in page and W1 in page and not MONEY.search(page) and '3,200' not in page, 'foreman: the change opens with where it stands and no amount (%r)' % page[:160].replace('\n', ' | '))
        await tap(pg, '#fco-page [data-fco-back]')

        # ---- from a recorded walkthrough's moment
        mk = await pg.evaluate("""() => { const me = currentUser(), p = DB.projects.find(x => x.id === 'p121'); mtInit();
            const m = { id: uid('mt'), kind: 'walk', source: 'field-recording', title: 'Walkthrough · ' + msgJobName(p), date: today(), startedAt: appNowIso(), endedAt: appNowIso(), attendees: [me.name], agenda: [], screenLog: [], changes: [], created: [], minutes: null, decisions: [], projectId: p.id, clientId: p.clientId || '', status: 'ended', createdAt: today(), proposals: [], steps: [], summary: '', presenter: me.name, presenterUid: me.id,
              rec: { by: me.id, told: true, members: [me.id], client: '', guests: [], parts: [], marks: [{ id: 'mk_co1', t: 12, kind: 'change', text: 'Client wants the closet 6 inches deeper', by: me.id }], dur: 30 } };
            DB.meetings.push(m); save(); return m.id; }""")
        await tap(pg, '#fco-page [data-fco-back]')
        await pg.evaluate("(id) => fmeetOpen({ at: id })", mk)
        await pg.wait_for_timeout(400)
        has = await pg.evaluate("() => !!document.querySelector('#fmeet-page [data-fmeet-mco=\"mk_co1\"]')")
        step(has, 'a moment marked Change Order in a walkthrough offers Make Change Order')
        if has:
            await tap(pg, '#fmeet-page [data-fmeet-mco="mk_co1"]')
            step(await pg.evaluate(OPEN) and 'closet 6 inches deeper' in (await pg.evaluate("() => (document.getElementById('fco-what') || {}).value")), 'it opens this form with the moment\'s words')
            await tap(pg, '#fco-page [data-fco-why="client"]')
            await tap(pg, '#fco-page [data-fco-send]')
            L4 = await pg.evaluate("(id) => { const r = DB.field.raises[DB.field.raises.length - 1], k = DB.meetings.find(m => m.id === id).rec.marks[0]; return { title: r.title, src: r.src || null, mark: k.co || '', id: r.id }; }", mk)
            step('closet' in L4['title'] and L4['src'] and L4['src'].get('meeting') == mk and L4['mark'] == L4['id'], 'the ask keeps the link to the walkthrough and the moment keeps the ask (%r)' % L4)
            await pg.wait_for_timeout(1900)
            if await pg.evaluate(OPEN): await tap(pg, '#fco-page [data-fco-back]')
        await pg.evaluate("() => { try { fmeetClose(); } catch (e) {} const e = document.getElementById('fmeet-page'); e && e.remove(); document.body.classList.remove('ft-open'); }")

        # ---- from an answered question on the RFI page
        qid = await pg.evaluate("""() => { const me = currentUser(); const r = fSend({ type: 'rfi', projectId: 'p121', title: 'Which way does the pantry door swing', note: '', photos: [], to: 'pm', cc: [], where: 'Pantry' });
            r.status = 'answered'; r.answer = 'Swing it out and add a pocket frame on the hall side'; r.decision = ''; r.answeredBy = 'Alan'; r.answeredAt = appNowIso(); save(); return r.id; }""")
        await pg.evaluate("(id) => frqOpen({ pid: 'p121', at: 'rfi:' + id })", qid)
        await pg.wait_for_timeout(400)
        has = await pg.evaluate("(id) => { const b = document.querySelector('#frq-page [data-frq-mco=\"' + id + '\"]'); return b ? b.innerText.trim() : ''; }", qid)
        step(has == 'Make Change Order', 'an answered question offers Make Change Order (%r)' % has)
        if has:
            await tap(pg, '#frq-page [data-frq-mco="%s"]' % qid)
            F = await pg.evaluate("() => ({ open: !!document.getElementById('fco-page'), what: (document.getElementById('fco-what') || {}).value || '', where: (document.getElementById('fco-where') || {}).value || '', why: (document.querySelector('#fco-page [data-fco-why][aria-checked=\"true\"]') || { dataset: {} }).dataset.fcoWhy || '' })")
            step(F['open'] and 'pocket frame' in F['what'] and F['where'] == 'Pantry' and F['why'] == 'plans', 'it opens this form with the answer, where, and Plans Changed picked (%r)' % F)
            await tap(pg, '#fco-page [data-fco-send]')
            L5 = await pg.evaluate("(id) => { const r = DB.field.raises[DB.field.raises.length - 1], q = DB.field.raises.find(x => x.id === id); return { type: r.type, src: r.src || null, ref: q.coRef || '', id: r.id }; }", qid)
            step(L5['type'] == 'extra' and L5['src'] and L5['src'].get('rfi') == qid and L5['ref'] == L5['id'], 'the ask keeps the question and the question keeps the ask (%r)' % L5)
            await pg.wait_for_timeout(1900)
            if await pg.evaluate(OPEN): await tap(pg, '#fco-page [data-fco-back]')
            again = await pg.evaluate("(id) => { const b = document.querySelector('#frq-page [data-frq-mco=\"' + id + '\"]'); return b ? b.innerText.trim() : ''; }", qid)
            step(again == 'Open Change Order', 'back on the question, the button now opens the ask (%r)' % again)
        await pg.evaluate("() => { try { frqClose(); } catch (e) {} const e = document.getElementById('frq-page'); e && e.remove(); document.body.classList.remove('ft-open'); }")

        # ---- Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'es'; }")
        await as_user(pg, 'u_angel')
        await plus(pg)
        await pg.wait_for_timeout(400)
        page = await pg.evaluate(PAGE)
        step('Orden de Cambio' in page and ('Mandar a ' + pm) in page and 'Send to' not in page and 'Hidden Condition' not in page, 'foreman in Spanish: the page is in Spanish (%r)' % page[:200].replace('\n', ' | '))
        step(await pg.evaluate(SIDEWAYS) == 0, 'foreman in Spanish: the page does not scroll sideways')
        await shot(pg, '09_spanish')
        await tap(pg, '#fco-page [data-fco-back]')
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'en'; }")

        # ---- who has the button
        for uid, want in (('u_alberto', False), ('u_alex', False), ('u_chen', True)):
            await as_user(pg, uid)
            await tap(pg, '#fa-bar [data-fa-tab="plus"]')
            tiles = await pg.evaluate("() => [...document.querySelectorAll('[data-fa-create]')].map(b => b.dataset.faCreate)")
            step(('co' in tiles) == want, '%s: Change Order %s on the plus menu (%r)' % (uid, 'is' if want else 'is not', tiles))
            await pg.evaluate("() => { try { faSheetOn = !1; faDraw(); } catch (e) {} }")

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    print('%d of %d steps pass' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
