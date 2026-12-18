"""The field app's Delivery page (src/fielddeliv.js), walked as the foreman and as crew at 390x844.

Alan, 12-18, after trying the plus menu on the test site: "When you click the delivery page it takes you to the same
place as when you click document. That page needs a lot of work." For a foreman the button opened the office's Files
page with the camera up, which filed a picture of a ticket and counted nothing; for crew, the office's Deliveries page.
This walk fails if it does again.

The foreman (Angel) presses the plus, then Delivery:
- a page of the field app opens, not an office page and not the Document page;
- Coming lists the orders on the job with something still to come, late first, each with its day in words; a
  subcontract is not a delivery; no price anywhere;
- he opens today's order: the ticket's photo is asked for first; each line has a count that starts empty, All Here, and
  Good, Short, Damaged or Wrong; nothing is received without the ticket or without a count, or over what is to come;
- Check In writes the office's own receipt (what is good is received; what is short or damaged is a claim on its
  line), keeps the ticket's photo on the job tied to the order, and records where it was put;
- the order is under Checked In Today with who and where, and still under Coming for what is left;
- Not on the List sends a delivery nobody expected to the coordinator, with the ticket, and receives nothing;
- from the job's chat the page opens on that job; in Spanish the page is in Spanish.

Signing in, the language, the orders the office placed and the camera's picture are set by script; every other step
is a tap, a typed key or a read of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_delivery_walk.py
    FDL_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FDL_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]

def png(w=64, h=48, rgb=(200, 196, 180)):
    raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')

TICKET = {'name': 'IMG_7001.png', 'mimeType': 'image/png', 'buffer': png()}

# The orders the office placed (set by script, as the coordinator's Issue does): one due today with three lines, one
# that was due two days ago. Prices are on the lines, as on every order; the page must never show them.
SEED = """() => {
  const base = DB.pos.find(po => po.projectId === 'p121' && ['issued', 'partial'].includes(po.status) && !poIsSub(po));
  const mk = (id, number, vendor, expected, lines) => Object.assign(JSON.parse(JSON.stringify(base)), { id, number, vendor, expected, status: 'issued', receipts: [], issues: [], slips: [], flag: '', staged: '',
    lines: lines.map((l, i) => ({ id: id + '_l' + (i + 1), item: l[0], desc: l[0], qty: l[1], unit: l[2], price: l[3], materialId: '', line: '', received: 0, code: '' })) });
  const yday = iso(addDays(parse(today()), -2));
  DB.pos.push(mk('po_walk_a', 'PO-2026-901', 'Kamco Supply', today(), [['5/8 in. Type X drywall, 4x8', 40, 'sheets', 18.5], ['Cement board, 3x5', 12, 'sheets', 14.25], ['Joint compound, 5 gal', 6, 'pails', 21]]));
  DB.pos.push(mk('po_walk_b', 'PO-2026-902', 'Brooklyn Plumbing Supply', yday, [['2 in. copper pipe, type L', 60, 'ft', 9.4]]));
  save();
  return base.number;
}"""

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

async def hand(pg, sel, files):
    """The phone hands over a photo: the button is tapped, the camera opens, the picture comes back."""
    try:
        async with pg.expect_file_chooser(timeout=3000) as fc:
            await pg.locator(sel).first.tap(timeout=3000)
        await (await fc.value).set_files(files)
    except Exception as e:
        print('  (no camera from ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(500)
    return True

async def count(pg, line, text):
    sel = f'#fdl-page [data-fdl-q="{line}"]'
    await pg.locator(sel).tap(timeout=3000)
    await pg.keyboard.press('Control+A'); await pg.keyboard.press('Backspace')
    if text != '': await pg.keyboard.type(str(text))
    await pg.wait_for_timeout(150)

async def bad(pg, line, text):
    sel = f'#fdl-page [data-fdl-bad="{line}"]'
    await pg.locator(sel).tap(timeout=3000)
    await pg.keyboard.press('Control+A'); await pg.keyboard.press('Backspace')
    await pg.keyboard.type(str(text))
    await pg.wait_for_timeout(150)

async def said(pg):
    """The page's short line: read as soon as it shows (a line about a save waits for the write to land)."""
    for _ in range(15):
        t = await pg.evaluate(TOAST)
        if t: return t
        await pg.wait_for_timeout(100)
    return ''

async def checkin(pg):
    await tap(pg, '#fdl-page [data-fdl-checkin]')
    try:
        await pg.wait_for_function("() => typeof fdlBusy !== 'undefined' && !fdlBusy", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)

OPEN = "() => !!document.getElementById('fdl-page')"
PAGE = "() => (document.getElementById('fdl-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#fdl-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
COMING = "() => [...document.querySelectorAll('#fdl-page [data-fdl-coming] [data-fdl-po]')].map(b => ({ id: b.dataset.fdlPo, text: b.innerText.replace(/\\s+/g, ' ').trim() }))"
TODAY = "() => [...document.querySelectorAll('#fdl-page [data-fdl-today] .fdl-done')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
LINES = "() => [...document.querySelectorAll('#fdl-page [data-fdl-line]')].map(b => ({ id: b.dataset.fdlLine, text: b.innerText.replace(/\\s+/g, ' ').trim(), q: (b.querySelector('[data-fdl-q]') || {}).value, conds: [...b.querySelectorAll('[data-fdl-cond]')].map(c => c.innerText.trim()), on: [...b.querySelectorAll('[data-fdl-cond].on')].map(c => c.dataset.fdlCond) }))"
JOBROW = "() => ((document.querySelector('#fdl-page .fg-job') || {}).innerText || '').trim()"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#fdl-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
PO = """(id) => { const po = DB.pos.find(x => x.id === id); return { status: po.status, staged: po.staged || '', flag: po.flag || '', slips: (po.slips || []).length,
  lines: po.lines.map(l => ({ id: l.id, rec: +l.received || 0 })), receipts: (po.receipts || []).map(r => ({ by: r.by, date: r.date, lines: r.lines.map(x => [x.lineId, x.qty]), where: r.where || '' })),
  claims: (po.issues || []).filter(c => c.claim).map(c => ({ type: c.type, line: c.lineId, qty: c.qty, by: c.by })) }; }"""
PHOTOS = "(id) => (DB.photos || []).filter(x => x.ref && x.ref.kind === 'po' && x.ref.id === id).length"
RAISES = "() => DB.field.raises.length"
VIEW = "() => { const v = document.querySelector('.view.on'); return v ? v.id : ''; }"
TOP = "() => { const b = document.querySelector('#fdl-page .ft-body'); b && (b.scrollTop = 0); }"

async def plus(pg, kind='delivery'):
    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FDL_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '09:40')
        await sign_in(pg, 'u_angel')
        later = await pg.evaluate(SEED)
        await pg.evaluate("() => { window.__dial = []; typeof ftDial !== 'undefined' && (ftDial = (ph) => window.__dial.push(ph)); }")
        me = await pg.evaluate("() => currentUser().name")
        coord = await pg.evaluate("() => tkFirst(fPerson('coord').name)")
        A, B = 'po_walk_a', 'po_walk_b'
        L1, L2, L3 = A + '_l1', A + '_l2', A + '_l3'

        # ---- the button opens the field app's own page
        pg.once('filechooser', lambda fc: None)
        await plus(pg)
        opened = await pg.evaluate(OPEN)
        step(opened and not await pg.evaluate("() => !!document.getElementById('fdoc-page')"), 'foreman: Create > Delivery opens the field app\'s Delivery page, not an office page and not Document (view %r)' % await pg.evaluate(VIEW))
        if not opened:
            print('%d of %d steps pass' % (N[0] - len(FAILS), N[0])); await b.close(); sys.exit(1)
        job = await pg.evaluate("() => msgJobName(DB.projects.find(p => p.id === fdlPid))")
        step(bool(job) and job in await pg.evaluate(JOBROW), 'foreman: the page names the job (%r)' % await pg.evaluate(JOBROW))
        C = await pg.evaluate(COMING)
        ids = [c['id'] for c in C]
        step(ids[:2] == [B, A] and len(C) == 3, 'foreman: Coming lists the job\'s open orders, the late one first, then today\'s (%r)' % [c['text'][:40] for c in C])
        t = {c['id']: c['text'] for c in C}
        step('Late' in t.get(B, '') and 'Brooklyn Plumbing Supply' in t.get(B, '') and 'Today' in t.get(A, '') and 'Kamco Supply' in t.get(A, '') and 'drywall' in t.get(A, ''),
             'foreman: each row is the vendor, what is on it and the day in words (%r)' % t.get(A, ''))
        page = await pg.evaluate(PAGE)
        step('Carlos Millwork' not in page, 'foreman: a subcontract is not a delivery')
        step(not MONEY.search(page) and await pg.evaluate(SIDEWAYS) <= 0, 'foreman: no money on the page and nothing scrolls sideways')
        step('Not on the List' in page, 'foreman: a delivery nobody expected has its own button')
        await shot(pg, '01_coming')

        # ---- the check-in
        await tap(pg, f'#fdl-page [data-fdl-po="{A}"]')
        page = await pg.evaluate(PAGE)
        Ls = await pg.evaluate(LINES)
        step('Kamco Supply' in page and 'PO-2026-901' in page and len(Ls) == 3, 'foreman: the order opens with its vendor, its number and its three lines')
        step(all(x['q'] == '' for x in Ls) and all(x['conds'] == ['Good', 'Short', 'Damaged', 'Wrong'] for x in Ls) and '40' in Ls[0]['text'] and 'drywall' in Ls[0]['text'],
             'foreman: every count starts empty and each line offers Good, Short, Damaged, Wrong (%r)' % (Ls[0]['text'] if Ls else ''))
        step(await pg.evaluate(BAR) == ['Check In'], 'foreman: one button, Check In (%r)' % await pg.evaluate(BAR))
        step(not MONEY.search(page) and '18.5' not in page and '14.25' not in page, 'foreman: no price on the check-in')
        step('Take Photo' in page, 'foreman: the ticket\'s photo is asked for')
        cut = await pg.evaluate("() => [...document.querySelectorAll('#fdl-page [data-fdl-cond], #fdl-page [data-fdl-all]')].filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.innerText.trim())")
        step(not cut, 'foreman: no button\'s word is cut off (%r)' % sorted(set(cut)))
        await shot(pg, '02_order')
        await checkin(pg)
        t = await said(pg)
        step('ticket' in t.lower() and (await pg.evaluate(PO, A))['receipts'] == [], 'foreman: Check In with no ticket asks for it and receives nothing (%r)' % t)
        await pg.wait_for_timeout(2200)
        ok = await hand(pg, '#fdl-page [data-fdl-cam]', TICKET)
        img = await pg.evaluate("() => { const i = document.querySelector('#fdl-page .fdl-ticket img'); return i ? i.naturalWidth : 0; }")
        step(ok and img > 0, 'foreman: Take Photo opens the camera and the ticket shows as itself')
        await checkin(pg)
        t = await said(pg)
        step('Count' in t and (await pg.evaluate(PO, A))['receipts'] == [], 'foreman: Check In with nothing counted asks for the count and receives nothing (%r)' % t)
        await pg.wait_for_timeout(2200)
        # over what is to come
        await count(pg, L1, 50)
        await checkin(pg)
        t = await said(pg)
        step((await pg.evaluate(PO, A))['receipts'] == [] and bool(t) and await pg.evaluate(f"() => !!document.querySelector('#fdl-page [data-fdl-line=\"{L1}\"].err')"), 'foreman: more than is to come is refused and the line is marked (%r)' % t)
        await pg.wait_for_timeout(2200)
        # all here, short, damaged
        await tap(pg, f'#fdl-page [data-fdl-all="{L1}"]')
        step(await pg.evaluate(f"() => document.querySelector('#fdl-page [data-fdl-q=\"{L1}\"]').value") == '40', 'foreman: All Here fills the count with what is still to come')
        await count(pg, L2, 10)
        await tap(pg, f'#fdl-page [data-fdl-line="{L2}"] [data-fdl-cond="short"]')
        await count(pg, L3, 6)
        await tap(pg, f'#fdl-page [data-fdl-line="{L3}"] [data-fdl-cond="damaged"]')
        step(await pg.evaluate(f"() => {{ const e = document.querySelector('#fdl-page [data-fdl-bad=\"{L3}\"]'); return !!e && e.getClientRects().length > 0; }}"), 'foreman: Damaged asks how many')
        await bad(pg, L3, 1)
        await pg.locator('#fdl-where').tap(timeout=3000); await pg.keyboard.type('Cellar, by the stairs')
        Ls = await pg.evaluate(LINES)
        step([x['on'] for x in Ls] == [['good'], ['short'], ['damaged']] and [x['q'] for x in Ls] == ['40', '10', '6'], 'foreman: the counts and the conditions stay as he set them (%r)' % [(x['q'], x['on']) for x in Ls])
        await pg.evaluate(TOP)
        await shot(pg, '03_counted')
        ph0 = await pg.evaluate(PHOTOS, A)
        await checkin(pg)
        t = await said(pg)
        await shot(pg, '04_checked')
        R = await pg.evaluate(PO, A)
        rec = {l['id']: l['rec'] for l in R['lines']}
        step(rec == {L1: 40, L2: 10, L3: 5} and R['status'] == 'partial', 'foreman: what is good is received: 40, 10 and 5 of 6 (%r, %r)' % (rec, R['status']))
        r0 = R['receipts'][0] if R['receipts'] else {}
        step(len(R['receipts']) == 1 and r0.get('by') == me and sorted(r0.get('lines', [])) == sorted([[L1, 40], [L2, 10], [L3, 5]]), 'foreman: one receipt, by him, with the three lines (%r)' % r0)
        cl = sorted([(c['type'], c['line'], c['qty']) for c in R['claims']])
        step(cl == sorted([('short', L2, 2), ('damaged', L3, 1)]), 'foreman: 2 short and 1 damaged are claims on their own lines (%r)' % cl)
        step(R['staged'] == 'Cellar, by the stairs' and R['slips'] == 1, 'foreman: where it was put and the ticket are on the order (%r, %r slips)' % (R['staged'], R['slips']))
        for _ in range(20):
            if await pg.evaluate(PHOTOS, A) > ph0: break
            await pg.wait_for_timeout(150)
        step(await pg.evaluate(PHOTOS, A) == ph0 + 1, 'foreman: the ticket\'s photo is kept on the job, tied to the order')
        step('Checked in' in t and 'Open' not in t and not MONEY.search(t), 'foreman: one short line, no Open, no money (%r)' % t)
        step(not await pg.evaluate("() => !!fdlAt"), 'foreman: he is back on the list')
        D = await pg.evaluate(TODAY)
        step(len(D) == 1 and 'Kamco Supply' in D[0] and 'Cellar, by the stairs' in D[0] and me.split(' ')[0] in D[0], 'foreman: Checked In Today shows the order, who and where (%r)' % D)
        C = await pg.evaluate(COMING)
        t2 = {c['id']: c['text'] for c in C}
        step(A in t2 and ('Part' in t2[A]), 'foreman: the order stays under Coming for what is left, marked part in (%r)' % t2.get(A, ''))
        page = await pg.evaluate(PAGE)
        step(not MONEY.search(page), 'foreman: still no money on the page')
        await pg.wait_for_timeout(2300)
        step(not await pg.evaluate(TOAST), 'foreman: the line is gone in a moment')
        await pg.evaluate(TOP)
        await shot(pg, '05_after')

        # ---- only what is left is offered the second time
        await tap(pg, f'#fdl-page [data-fdl-po="{A}"]')
        Ls = await pg.evaluate(LINES)
        step([x['id'] for x in Ls] == [L2, L3], 'foreman: opening it again offers only the two lines still to come (%r)' % [x['id'] for x in Ls])
        await tap(pg, '#fdl-page [data-fdl-back]')
        step(await pg.evaluate(OPEN) and not await pg.evaluate("() => !!fdlAt"), 'foreman: Back from an order returns to the list')

        # ---- not on the list
        n0 = await pg.evaluate(RAISES)
        await tap(pg, '#fdl-page [data-fdl-new]')
        page = await pg.evaluate(PAGE)
        step('Take Photo' in page and await pg.evaluate("() => !!document.getElementById('fdl-what')"), 'foreman: Not on the List asks for the ticket and what came')
        await tap(pg, '#fdl-page [data-fdl-send]')
        t = await said(pg)
        step(await pg.evaluate(RAISES) == n0 and bool(t), 'foreman: nothing is sent with nothing said (%r)' % t)
        await pg.wait_for_timeout(2200)
        await hand(pg, '#fdl-page [data-fdl-cam]', TICKET)
        await pg.locator('#fdl-what').tap(timeout=3000); await pg.keyboard.type('Two pallets of mortar mix from Extech')
        await pg.locator('#fdl-where').tap(timeout=3000); await pg.keyboard.type('Front areaway')
        bar = await pg.evaluate(BAR)
        step(len(bar) == 1 and coord in bar[0], 'foreman: one button, and it names who it goes to (%r)' % bar)
        await shot(pg, '06_notlisted')
        pos0 = await pg.evaluate("() => JSON.stringify(DB.pos.map(po => po.lines.map(l => l.received || 0)))")
        await tap(pg, '#fdl-page [data-fdl-send]')
        t = await said(pg)
        r = await pg.evaluate("() => { const r = DB.field.raises[DB.field.raises.length - 1]; return { type: r.type, to: r.to, pid: r.projectId, title: r.title, note: r.note || '', photos: (r.photos || []).length, by: r.by }; }")
        step(await pg.evaluate(RAISES) == n0 + 1 and r['type'] == 'delivery' and r['to'] == 'coord' and 'mortar mix' in r['title'] and 'Front areaway' in (r['title'] + r['note']) and r['photos'] == 1 and r['by'] == me,
             'foreman: it goes to the coordinator as a delivery problem with the ticket and where it is (%r)' % r)
        step(await pg.evaluate("() => JSON.stringify(DB.pos.map(po => po.lines.map(l => l.received || 0)))") == pos0, 'foreman: nothing is received against nothing')
        step(coord in t and 'Open' not in t, 'foreman: one short line says who has it (%r)' % t)
        await pg.wait_for_timeout(2200)
        step(await pg.evaluate(OPEN) and not await pg.evaluate("() => !!fdlNew"), 'foreman: he is back on the list')

        # ---- Back, and from the job's chat
        await tap(pg, '#fdl-page [data-fdl-back]')
        step(not await pg.evaluate(OPEN), 'foreman: Back closes the page')
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        chats = await pg.evaluate("() => [...document.querySelectorAll('#fa-home [data-fa-thread^=\"job:\"]')].map(b => b.dataset.faThread)")
        key = chats[-1] if chats else ''
        if key:
            await tap(pg, f'#fa-home [data-fa-thread="{key}"]')
            await tap(pg, '[data-fc-plus]'); await tap(pg, '[data-fa-create="delivery"]')
            step(await pg.evaluate(OPEN) and await pg.evaluate("() => fdlPid") == key.split(':', 1)[1], 'foreman: from a job\'s chat the page opens on that job (%r)' % key)
            await tap(pg, '#fdl-page [data-fdl-back]')
            if await pg.locator('#fa-top [data-fa-back]').count(): await tap(pg, '#fa-top [data-fa-back]')
        else:
            step(False, 'foreman: no job chat was found to open the page from')

        # ---- crew, in Spanish: the rest of the order
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'es'; save(); }")
        await sign_in(pg, 'u_alberto')
        pg.once('filechooser', lambda fc: None)
        await plus(pg)
        await pg.wait_for_timeout(500)
        step(await pg.evaluate(OPEN), 'crew: Create > Delivery opens the same page')
        if await pg.evaluate("() => fdlPid") != 'p121':
            await tap(pg, '#fdl-page [data-fdl-open="job"]'); await tap(pg, '#fdl-page [data-fdl-job="p121"]')
        page = await pg.evaluate(PAGE)
        want = ['Entrega', 'Por Llegar', 'Hoy', 'Tarde', 'No Está en la Lista', 'Recibido Hoy']
        miss = [w for w in want if w.lower() not in page.lower()]
        step(not miss, 'crew in Spanish: the page reads in Spanish (missing %r)' % miss)
        await tap(pg, f'#fdl-page [data-fdl-po="{A}"]')
        await pg.wait_for_timeout(400)
        page = await pg.evaluate(PAGE)
        want = ['Tomar Foto', 'Todo Llegó', 'Bien', 'Faltó', 'Dañado', 'Equivocado', 'Dónde Quedó', 'Registrar Entrega']
        miss = [w for w in want if w.lower() not in page.lower()]
        step(not miss, 'crew in Spanish: the check-in reads in Spanish (missing %r)' % miss)
        eng = [w for w in ['All Here', 'Check In', 'Damaged', 'Take Photo', 'to come'] if w in page]
        step(not eng and not MONEY.search(page), 'crew in Spanish: no English label is left and no money (%r)' % eng)
        cut = await pg.evaluate("() => [...document.querySelectorAll('#fdl-page [data-fdl-cond], #fdl-page [data-fdl-all]')].filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.innerText.trim())")
        step(not cut, 'crew in Spanish: no button\'s word is cut off (%r)' % sorted(set(cut)))
        await shot(pg, '07_spanish')
        await hand(pg, '#fdl-page [data-fdl-cam]', TICKET)
        await tap(pg, f'#fdl-page [data-fdl-all="{L2}"]')
        await tap(pg, f'#fdl-page [data-fdl-all="{L3}"]')
        await checkin(pg)
        t = await said(pg)
        R = await pg.evaluate(PO, A)
        step(R['status'] == 'received' and len(R['receipts']) == 2 and {l['id']: l['rec'] for l in R['lines']} == {L1: 40, L2: 12, L3: 6}, 'crew: the rest is checked in and the order is received in full (%r)' % R['status'])
        step('Entrega registrada' in t, 'crew in Spanish: the line is in Spanish (%r)' % t)
        C = await pg.evaluate(COMING)
        step(A not in [c['id'] for c in C], 'crew: an order received in full leaves Coming')
        step(len(await pg.evaluate(TODAY)) >= 1, 'crew: it is under Checked In Today')
        await pg.wait_for_timeout(2200)
        await tap(pg, '#fdl-page [data-fdl-back]')

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    print('%d of %d steps pass' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
