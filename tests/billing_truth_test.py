"""Lane 1, round one: billing and cash tell the truth (docs/loop/round1/TRIAGE.md classes 1, 2, and the money parts of
3, 7 and 8; journeys J8, J9 and J10). Each check is done as the person, through the screens, on the desktop (1440)
and the phone (390), and the outcome is read in the records. Invented data only (the Ashbys' 214 Lincoln Place job is
the walk's own invented client).

DEP  The deposit is its own invoice (decision 5, adopted as a reversible default). The owner records the Ashbys'
     signature; billing opens Billing and the deposit is in the queue (Ready to Bill), with the 2-business-day date.
     Draft opens the Deposit Invoice sheet at the contract's 25%; Create makes one line of $22,780 (25% of $91,120),
     no retainage, due on receipt, tied to the contract, and nothing on the schedule of values moves.
PRO  Each progress application credits the deposit pro rata: 10% on a $20,000 line takes $500 (25%) of the deposit
     off what is due, on the screen and in the record; the SOV lines' % complete never carries the deposit.
CASH No bank line, not collected: Rivera's $21,350 (7/30, 8/14), never seen at the bank, is outside Cash Today, the
     P&L's collected and cash-basis revenue, and its invoices do not read Paid; each screen says "recorded, not yet
     in the bank". Safe to Spend reads one value on every screen that names it, with what is set aside.
Q    The Billing Queue never offers a one-tap Send on an unfinished draft row, and proposes no billing on a job
     billed ahead without the reason on the row.
TYPED A payment typed by hand is never offered as a bank line to match.

    python3 tests/billing_truth_test.py            (through tests/slot.sh)
"""
import asyncio, re, sys
from harness import *

LINES = [  # the Ashbys' 12 lines, $91,120 (sim/cycle_book.json's takeoff, rounded to the walk's contract)
    ('Demolition and protection', 9200), ('Framing', 11400), ('Plumbing rough and finish', 12600), ('Electrical rough and finish', 10800),
    ('Drywall and cement board', 6400), ('Tile: floors and walls', 9800), ('Cabinetry install', 7200), ('Doors and trim', 5600),
    ('Paint', 4800), ('Plumbing fixture allowance', 6500), ('Lighting allowance', 3820), ('Supervision and fee', 3000),
]
CONTRACT = sum(a for _, a in LINES)   # 91,120
DEPOSIT = round(CONTRACT * 0.25, 2)   # 22,780


async def js(pg, body, arg=None):
    return await pg.evaluate("async (arg) => { const sleep = ms => new Promise(r => setTimeout(r, ms)); " + body + " }", arg)


async def fresh(p, uid, phone=False):
    b, pg, errs = await open_app(p, phone=phone)
    await sign_in(pg, uid)
    return b, pg, errs


async def menu_tap(pg, v):
    """the 11-03 menu, as a person taps it: the page's entry, its group opened by its name first; False if no entry"""
    head = await pg.evaluate("""v => { const b = document.querySelector(`#nav-groups button[data-v="${v}"]:not([data-tab]):not([data-pid])`);
      if (!b) return null; const k = b.closest('[data-mngr]'); return k ? k.dataset.mngr : ''; }""", v)
    if head is None: return False
    if head:
        h = pg.locator(f'#nav-groups [data-mnchev="{head}"]').first   # the chevron shows the pages (11-12: the name opens the overview)
        if await h.get_attribute('aria-expanded') != 'true': await h.click(); await pg.wait_for_timeout(200)
    await pg.locator(f'#nav-groups button[data-v="{v}"]:not([data-tab]):not([data-pid])').first.click()
    await pg.wait_for_timeout(400)
    return True


async def nav(pg, phone, grp):
    """the person's own tap: the phone's bar, or the desktop's menu (the 11-03 menu: Accounting > Billing)"""
    if phone:
        await pg.locator(f'#mtabs button[data-mv="{grp}"]').first.click()
        await pg.wait_for_timeout(400)
    elif not await menu_tap(pg, grp):
        raise SystemExit(f'no menu entry for {grp}')


async def tap_text(pg, sel, text):
    """tap the first visible control matching sel whose own label is text"""
    loc = pg.locator(sel).filter(has_text=re.compile('^\\s*' + re.escape(text) + '\\s*$'))
    n = await loc.count()
    for i in range(n):
        if await loc.nth(i).is_visible():
            await loc.nth(i).click(); await pg.wait_for_timeout(400); return True
    return False


SIGNED_SETUP = """
  const c = blankClient('Wren & Julian Ashby'); c.propertyAddr = '214 Lincoln Place, Brooklyn';
  c.contacts = [{ id: uid('ct'), name: 'Wren Ashby', email: 'wren.ashby@example.com', role: 'Owner', primary: true }];
  DB.clients.push(c);
  const p = blankProject('214 Lincoln Place', '214 Lincoln Place, Brooklyn', today(), ''); p.clientId = c.id; DB.projects.push(p);
  const e = newDoc(c, 'estimate', { template: 'construction', fields: { title: '214 Lincoln Place — renovation', projectId: p.id } });
  e.lines = arg.map(([item, amt]) => ({ id: uid('l'), item, desc: '', qty: 1, unit: 'ls', rate: amt, cost: Math.round(amt * 0.7), taxable: false }));
  e.status = 'sent'; e.sentAt = today(); e.sentTo = 'wren.ashby@example.com'; docMark(e); save();
  return { cid: c.id, pid: p.id, eid: e.id, number: e.number };
"""


async def owner_signs(pg, S):
    """the owner records the Ashbys' signed copy on the estimate (the J4 step before this journey), through its sheet"""
    await js(pg, "view = 'clients'; clientOpen = arg.cid; clientTab = 'fin'; finTab = 'estimates'; docOpen = { kind: 'estimate', id: arg.eid }; render(); await sleep(300);", S)
    if not await tap_text(pg, f'#doc-{S["eid"]} [data-docact="lkapprove"], #doc-{S["eid"]} button', 'Record Client Approval'):
        await tap_text(pg, f'#doc-{S["eid"]} summary', 'More')
        await pg.locator(f'#doc-{S["eid"]} [data-docact="lkapprove"]').first.click(); await pg.wait_for_timeout(400)
    await pg.locator('#mbm [data-f="why"]').fill('Signed copy by email from Wren Ashby, 9/3 (signed PDF on file)')
    await pg.locator('#mbm #mbm-ok').click(); await pg.wait_for_timeout(700)
    return await js(pg, "const c = DB.clients.find(x => x.id === arg.cid), e = c.estimates.find(x => x.id === arg.eid); return [e.status, e.projectId];", S)


async def t_deposit(C, p, phone):
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_owner', phone)
    S = await js(pg, SIGNED_SETUP, LINES)
    st = await owner_signs(pg, S)
    C.ok(st == ['converted', S['pid']], f'DEP {dev}: the owner records the signature and the contract is on 214 Lincoln ({st})')
    await sign_in(pg, 'u_billing')
    await nav(pg, phone, 'billing')
    # the deposit waits in Billing's queue (Ready to Bill) from the hour it is signed, with its 2-business-day date
    q = await js(pg, """const v = document.getElementById('v-billing'); const txt = v ? v.innerText : '';
      const btn = [...document.querySelectorAll('#v-billing [data-blact]')].find(b => /deposit/i.test(b.dataset.blact) && b.getClientRects().length);
      const row = btn && (btn.closest('tr, .gcard, .card, [data-edit]') || btn.parentElement);
      return { has: /214 Lincoln/.test(txt) && /deposit/i.test(txt), id: btn ? btn.dataset.blact : '', label: btn ? btn.innerText.trim() : '',
               row: row ? row.innerText.replace(/\\s+/g, ' ') : '' };""")
    C.ok(q['has'] and q['id'], f'DEP {dev}: the signed contract\'s deposit waits in Billing\'s queue (Ready to Bill): {q}')
    C.ok(bool(re.search(r'invoice by 9/(4|7|8)', q['row'])) and 'no retainage' in q['row'], f'DEP {dev}: the row says no retainage and the 2-business-day date: {q["row"][:200]!r}')
    if not q['id']:
        await b.close(); return
    await pg.locator(f'[data-blact="{q["id"]}"]').first.click(); await pg.wait_for_timeout(500)
    m = await js(pg, "const m = document.getElementById('mbm'); return m ? { title: m.querySelector('h3') ? m.querySelector('h3').innerText : '', pct: (m.querySelector('#dep-pct') || {}).value, amt: (m.querySelector('#dep-amt') || {}).value, ok: (m.querySelector('#mbm-ok') || {}).innerText } : null;")
    C.ok(bool(m) and 'Deposit Invoice' in m['title'] and m['pct'] == '25' and abs(float(m['amt'] or 0) - DEPOSIT) < 0.01 and m['ok'] == 'Create Deposit Invoice',
         f'DEP {dev}: Draft opens the Deposit Invoice sheet at the contract\'s 25%, ${DEPOSIT:,.2f}: {m}')
    if not m:
        await b.close(); return
    await pg.locator('#mbm #mbm-ok').click(); await pg.wait_for_timeout(700)
    r = await js(pg, """const c = DB.clients.find(x => x.id === arg.cid);
      const I = (c.invoices || []).filter(i => i.status !== 'void');
      const dep = I.find(i => i.depositOf === arg.eid && i.mode !== 'sov');
      const t = document.getElementById('toast');
      return { n: I.length, sov: I.filter(i => i.mode === 'sov').length, dep: dep && { lines: dep.lines.length, total: docTotal(dep).total, ret: +dep.retainagePct || 0,
               due: dep.due, date: dep.date, terms: dep.terms, status: dep.status, project: dep.projectId, number: dep.number },
               open: !!(docOpen && dep && docOpen.id === dep.id), toast: t ? t.innerText : '',
               sovPct: (c.sov || []).map(v => sovBilled(c, v.id)).reduce((a, x) => a + x, 0),
               queue: billingRows().filter(r => r.kind === 'ready' && r.rtb && r.rtb.kind === 'deposit').length,
               print: dep && typeof docPrintHtml === 'function' ? docPrintHtml(c, dep).replace(/<[^>]+>/g, ' ') : '' };""", S)
    C.ok('Deposit Invoice' in r['print'] and 'deposit is credited against the progress applications' in r['print'] and 'Retainage is held' not in r['print'],
         f'DEP {dev}: it prints as a Deposit Invoice with its own footer, not the construction one: {r["print"][-300:]!r}')
    d = r['dep'] or {}
    C.ok(bool(d) and d['lines'] == 1 and abs(d['total'] - DEPOSIT) < 0.01 and d['ret'] == 0 and d['due'] == d['date'] and d['project'] == S['pid'] and d['status'] == 'draft',
         f'DEP {dev}: one line of ${DEPOSIT:,.2f}, no retainage, due on receipt, on 214 Lincoln, a draft for review: {r}')
    C.ok(r['sov'] == 0 and r['sovPct'] == 0, f'DEP {dev}: nothing on the schedule of values moves (no SOV invoice, 0% billed on every line): {r["sov"]} {r["sovPct"]}')
    C.ok(r['open'] and 'Open' in r['toast'] and (d.get('number') or '#') in r['toast'], f'DEP {dev}: the deposit opens, and the toast names it with Open: {r["toast"]!r}')
    C.ok(r['queue'] == 0, f'DEP {dev}: the deposit leaves Ready to Bill once drafted ({r["queue"]} left)')
    C.ok(not errs, f'DEP {dev}: no page errors: {errs[:3]}')
    await b.close()


async def t_prorata(C, p, phone):
    """a progress application credits the deposit pro rata, and the SOV never carries it"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_owner', phone)
    S = await js(pg, SIGNED_SETUP, LINES)
    await owner_signs(pg, S)
    # the deposit invoiced, sent and paid, its payment matched to the bank's line (J8 done)
    await js(pg, """const c = DB.clients.find(x => x.id === arg.cid), e = c.estimates.find(x => x.id === arg.eid);
      const inv = newDoc(c, 'invoice', { mode: 'items' }); Object.assign(inv, { template: 'construction', projectId: arg.pid, depositOf: e.id, title: 'Deposit — 25% of the contract', terms: 'Due on receipt', retainagePct: 0, status: 'sent', sentAt: today() });
      inv.due = inv.date; inv.lines = [{ id: uid('l'), item: 'Deposit on the contract', qty: 1, unit: 'ls', rate: """ + str(DEPOSIT) + """, taxable: false }]; docMark(inv);
      const t = txnStamp({ id: uid('t'), acct: 'ac1', date: today(), amt: """ + str(DEPOSIT) + """, desc: 'DEPOSIT ASHBY WREN 214 LINCOLN', cat: 'income', source: 'ofx', status: 'categorized' }, 'stmt:ashby', 'dep1');
      DB.txns.push(t); c.payments.push({ id: uid('py'), invoiceId: inv.id, date: today(), amount: """ + str(DEPOSIT) + """, method: 'ACH', ref: 'deposit', txnId: t.id }); inv.status = 'paid'; save();""", S)
    await sign_in(pg, 'u_billing')
    # billing starts the application from the contract and bills 10% of framing ($11,400) this period
    await js(pg, "view = 'clients'; clientOpen = arg.cid; clientTab = 'fin'; finTab = 'estimates'; docOpen = { kind: 'estimate', id: arg.eid }; render(); await sleep(300);", S)
    # 11-06: billing opens the signed contract as its document first; New Progress Invoice is its blue (src/docview.js)
    ok = await tap_text(pg, f'#doc-{S["eid"]} [data-docact="progress"], #dv [data-dvact="progress"]', 'New Progress Invoice')
    if not ok:
        await pg.locator(f'#doc-{S["eid"]} [data-docact="progress"], #dv [data-dvact="progress"]').first.click(); await pg.wait_for_timeout(500)
    if await pg.locator('#mbm #mbm-ok').count():
        await pg.locator('#mbm #mbm-ok').click(); await pg.wait_for_timeout(600)
    inv = await js(pg, "const c = DB.clients.find(x => x.id === arg.cid); const i = c.invoices.find(i => i.mode === 'sov' && i.status === 'draft'); return i ? { id: i.id, line: (i.lines.find(l => /Framing/.test(((c.sov.find(v => v.id === l.sovId) || {}).desc) || '')) || {}).id } : null;", S)
    C.ok(bool(inv and inv['line']), f'PRO {dev}: New Progress Invoice opens a draft application with the framing line: {inv}')
    if not inv or not inv['line']:
        await b.close(); return
    box = pg.locator(f'#doc-{inv["id"]} tr[data-line="{inv["line"]}"] [data-f="pct"]').first
    await box.fill('10'); await box.dispatch_event('change'); await pg.wait_for_timeout(500)
    r = await js(pg, """const c = DB.clients.find(x => x.id === arg.cid), i = c.invoices.find(x => x.id === arg.id), t = docTotal(i);
      const v = document.getElementById('doc-' + i.id); const txt = v ? v.innerText : '';
      return { gross: r2(t.sub - t.disc), dep: t.dep || 0, total: t.total, applied: +i.depositApplied || 0, screen: /Less deposit applied/.test(txt),
               line: i.lines.find(l => l.id === arg.line).pct, others: i.lines.filter(l => l.id !== arg.line).reduce((a, l) => a + (+l.pct || 0), 0) };""", inv | {'cid': S['cid']})
    C.ok(abs(r['gross'] - 1140) < 0.01 and abs(r['dep'] - 285) < 0.01 and r['screen'],
         f'PRO {dev}: 10% of framing ($1,140) takes 25% of it ($285) off the deposit, shown as Less deposit applied: {r}')
    C.ok(r['line'] == 10 and r['others'] == 0, f'PRO {dev}: the SOV lines carry only the work (10% on framing, 0 elsewhere): {r}')
    # the ledger: a progress application names its deposit (depositOf) but is not a deposit: its work is revenue (Cr 4100),
    # and the deposit it takes off relieves deposits held (Dr 2400); never Cr 2400 for the work
    g = await js(pg, """const c = DB.clients.find(x => x.id === arg.cid), i = c.invoices.find(x => x.id === arg.id);
      const S = {}; glInvoiceLines(c, i).forEach(l => S[l.acct] = r2((S[l.acct] || 0) + (+l.dr || 0) - (+l.cr || 0))); return S;""", inv | {'cid': S['cid']})
    C.ok(abs(g.get('4100', 0) + 1140) < 0.01 and abs(g.get('2400', 0) - 285) < 0.01, f'PRO {dev}: the application posts its work to revenue (Cr 4100 $1,140) and relieves the deposit (Dr 2400 $285): {g}')
    # the two-payer deposits (Atlantic Row, the Live Jobs demo): each payer's deposit is the firm's own deposit invoice,
    # never on the SOV; Progress #1 credits its payer's share; once every line is billed, 2400 for the contract nets to 0
    await sign_in(pg, 'u_owner')
    lj = await js(pg, """await ljDemoSwitch(true); await sleep(200);
      const c = DB.clients.find(x => x.id === 'cl_lj_atl'); if (!c) return null;
      const S = (L) => { const o = {}; L.forEach(l => o[l.acct] = r2((o[l.acct] || 0) + (+l.dr || 0) - (+l.cr || 0))); return o; };
      const deps = c.invoices.filter(i => invIsDeposit(i)).map(i => ({ n: i.number, mode: i.mode, net: docNet(i), S: S(glInvoiceLines(c, i)), kind: cxKind(i), payer: (typeof depPayer === 'function' ? depPayer(c, i) : (i.payer || '')) }));
      const apps = c.invoices.filter(i => i.mode === 'sov' && i.status !== 'void').map(i => ({ n: i.number, gross: r2(docTotal(i).sub - docTotal(i).disc), dep: +i.depositApplied || 0, payer: (typeof depPayer === 'function' ? depPayer(c, i) : (i.payer || '')) }));
      // bill every remaining line to 100%, one final application per payer, and send it
      for (const pid of ['pay_lj_l', 'pay_lj_t']) {
        LJ.pick = pid; let inv; try { inv = newDoc(c, 'invoice', { mode: 'sov', payer: pid }); } finally { LJ.pick = ''; }
        const est = c.estimates.find(e => e.status === 'converted' || e.status === 'approved'); inv.depositOf = est.id; inv.retainagePct = 10;
        inv.lines.forEach(l => { l.prevPct = r2(sovBilled(c, l.sovId, inv.id)); l.pct = r2(100 - l.prevPct); }); inv.lines = inv.lines.filter(l => l.pct > 0);
        docTotal(inv); inv.status = 'sent'; docMark(inv);
      }
      const est = c.estimates.find(e => e.status === 'converted' || e.status === 'approved');
      const all = c.invoices.filter(i => !['void', 'draft'].includes(i.status) && (i.depositOf === est.id || invIsDeposit(i)));
      const held = r2(all.reduce((a, i) => a + (S(glInvoiceLines(c, i))['2400'] || 0), 0));
      return { deps, apps, held, sovDep: c.invoices.filter(i => invIsDeposit(i) && i.mode === 'sov').length };""")
    ok = lj and len(lj['deps']) == 2 and all(x['mode'] != 'sov' and abs(x['S'].get('2400', 0) + x['net']) < 0.01 and not x['S'].get('4100') and x['kind'] == 'deposit' for x in lj['deps'])
    C.ok(ok, f'PRO {dev}: each Atlantic Row payer\'s deposit is its own one-line deposit invoice, off the SOV, posted to deposits held and printed as a Deposit Invoice: {lj and lj["deps"]}')
    C.ok(lj and lj['apps'] and all(abs(a['dep'] - round(a['gross'] * 0.2, 2)) < 1 for a in lj['apps'][:2]), f'PRO {dev}: Progress #1 for each payer credits its share of that payer\'s deposit (20% of its work): {lj and lj["apps"]}')
    C.ok(lj and abs(lj['held']) < 0.01, f'PRO {dev}: once every line is billed, deposits held (2400) for the contract net to $0: {lj and lj["held"]}')
    C.ok(not errs, f'PRO {dev}: no page errors: {errs[:3]}')
    await b.close()


async def click_js(pg, sel):
    ok = await pg.evaluate("s => { const e = [...document.querySelectorAll(s)].find(x => x.offsetParent) || document.querySelector(s); if (!e) return false; e.click(); return true }", sel)
    await pg.wait_for_timeout(300)
    return ok


async def nav_to(pg, grp, sub=None, tabs=()):
    """the rail button, the sub-nav button, then each tab (finance_xcheck's way); the app's own navigation only when
    there is no button for it"""
    # the 11-03 menu lists each page under its group (no sub-nav strip): the page's own entry
    target = sub or {'jobs': 'ovjobs'}.get(grp, grp)
    if await pg.evaluate("() => innerWidth <= 760 && !document.querySelector('.rail.open')"):
        await click_js(pg, '#menu-btn')   # the phone: the menu first
    await menu_tap(pg, target)
    if await pg.evaluate('view') != target: await go(pg, target)
    for t in tabs: await click_js(pg, t)


MONEY = r'(−|-)?\$([\d,]+(?:\.\d\d)?)'


def money_after(text, label):
    m = re.search(label + r'[^\n$]{0,40}\n?\s*' + MONEY, text)
    if not m: return None
    v = float(m.group(2).replace(',', ''))
    return -v if m.group(1) else v


async def t_cash(C, p, phone):
    """Rivera's $21,350 (7/30 and 8/14) never reached the bank: it is not cash, not collected and not Paid"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_controller', phone)
    # Reports > Cash Forecast: the figure the forecast starts from is the bank's own
    await nav_to(pg, 'reports', None, ['#v-reports [data-repgrp="cash"]', '#v-reports [data-reptab="cash13"]'])
    if await pg.evaluate('repTab') != 'cash13':   # no visible tab for it on this device: the app's own navigation
        await js(pg, "repTab = 'cash13'; render(); await sleep(300);")
    t = await pg.evaluate("() => (document.getElementById('v-reports') || {}).innerText || ''")
    bank = await js(pg, "return companyBalance().cash;")
    fc = await js(pg, "return cashForecast().cash;")
    C.ok(abs(fc - bank) < 0.01, f'CASH {dev}: the forecast starts from the bank ({fc} against the bank {bank}), not the bank plus the $21,350 recorded')
    C.ok('recorded, not yet in the bank' in t and 'Rivera' in t and '205,58' not in t, f'CASH {dev}: the Cash Forecast names $21,350 recorded, not yet in the bank, outside the figure: {t[t.find("13-Week") - 300:t.find("13-Week")][:300]!r}')
    # the P&L's collected and cash-basis revenue
    pl = await js(pg, "const P = companyPL(['2026-01-01', today()]); const k = DB.company.basis; DB.company.basis = 'cash'; const Q = companyPL(['2026-01-01', today()]); DB.company.basis = k; return { collected: P.collected, unbanked: P.unbanked, cashIncome: Q.income };")
    C.ok(abs(pl['collected'] - 169750) < 0.01 and abs((pl.get('unbanked') or 0) - 21350) < 0.01 and abs(pl['cashIncome'] - 169750) < 0.01,
         f'CASH {dev}: collected and cash-basis revenue are $169,750 (bank-backed), $21,350 apart: {pl}')
    # Rivera's invoices on Billing > Invoices do not read Paid
    await sign_in(pg, 'u_billing')
    await nav(pg, phone, 'billing')
    await click_js(pg, '#v-billing [data-billtab="invoices"]')
    inv = await pg.evaluate("""() => { const v = document.getElementById('v-billing'); const rows = [...v.querySelectorAll('tr, .gcard, [data-edit]')].filter(r => /INV-2026-D45/.test(r.innerText));
        return rows.map(r => r.innerText.replace(/\\s+/g, ' ')).slice(0, 4); }""")
    C.ok(len(inv) >= 2 and all('recorded, not yet in the bank' in r for r in inv) and not any(re.search(r'\bpaid\b', r) for r in inv),
         f'CASH {dev}: Rivera\'s two invoices read "recorded, not yet in the bank", never Paid: {inv}')
    # the invoice itself: Paid is not reached, and the pill says how much the bank has not seen
    await js(pg, "const c = DB.clients.find(x => x.id === 'cl45'); clientOpen = c.id; docOpen = { kind: 'invoice', id: 'inD45r' }; if (typeof dvEditing !== 'undefined') dvEditing = 'inD45r'; view = 'clients'; clientTab = 'fin'; render(); await sleep(300);")   # the editor: Edit on the document (11-06)
    d = await js(pg, "const v = document.getElementById('doc-inD45r'); if (!v) return null; const on = v.querySelector('.status-flow .on'); const blue = v.querySelector('.docacts .btn.primary'); return { on: on ? on.innerText : '', pill: (v.querySelector('[data-unbanked]') || {}).innerText || '', blue: blue ? blue.innerText : '' };")
    C.ok(bool(d) and d['on'].lower() != 'paid' and '5,000' in d['pill'], f'CASH {dev}: INV-2026-D45-R stops short of Paid and says $5,000 recorded, not yet in the bank: {d}')
    C.ok(not errs, f'CASH {dev}: no page errors: {errs[:3]}')
    await b.close()


async def t_safe(C, p, phone):
    """Safe to Spend is one figure on every screen that names it, with what is set aside. A $200,000 order due this
    week puts the 13-week low under truly ours, so a screen that prints truly ours under the label shows a second value."""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_owner', phone)
    await js(pg, """const p = DB.projects.find(x => x.id === 'p121');
      DB.pos.push({ id: uid('po'), number: 'PO-2026-990', vendor: 'Invented Steel Co', projectId: p.id, status: 'issued', date: today(), expected: today(),
                    lines: [{ id: uid('pl'), item: 'Structural steel package', qty: 1, unit: 'ls', price: 200000 }], tax: 0, shipping: 0 }); save(); render();""")
    want = await js(pg, "return PRED.safeToSpend.figure();")
    truly = await js(pg, "return companyBalance().trulyOurs;")
    seen = []
    # Home: the brief's Accounting card and its cash sentence (behind the quiet line and Read the Full Brief)
    await nav_to(pg, 'home')
    await click_js(pg, '.view.on .td2-quiet')
    t = await pg.evaluate("() => document.body.innerText")
    m = re.search(MONEY + r'\s*\n\s*Safe to Spend', t)
    m and seen.append(('Today Pulse', (-1 if m.group(1) else 1) * float(m.group(2).replace(',', ''))))
    full = pg.get_by_text('Read the Full Brief', exact=True)
    if await full.count(): await full.first.click(); await pg.wait_for_timeout(500)
    t = await pg.evaluate("() => document.body.innerText")
    v = money_after(t, r'Safe to spend')
    v is not None and seen.append(('Home brief', v))
    m = re.search(r'but ' + MONEY + r' short', t)
    m and seen.append(('Home brief sentence', -float(m.group(2).replace(',', ''))))
    # the Dashboard's cash tile
    await nav_to(pg, 'home', 'dashboard')
    t = await pg.evaluate("() => (document.getElementById('v-dashboard') || {}).innerText || ''")
    m = re.search(MONEY + r'\s*\n\s*Safe to Spend', t)
    m and seen.append(('Dashboard tile', (-1 if m.group(1) else 1) * float(m.group(2).replace(',', ''))))
    C.ok(abs(want - truly) > 1000, f'SAFE {dev}: the setup puts the 13-week low under truly ours ({want} against {truly})')
    C.ok(len(seen) >= 2 and all(abs(v - want) < 1 for _, v in seen), f'SAFE {dev}: every screen that names Safe to Spend reads {want}: {seen}')
    why = await js(pg, "return typeof PRED.safeToSpend.setAside === 'function' ? PRED.safeToSpend.setAside() : '';")
    # the set-aside is cash received for work not yet done, job by job (BACKLOG §1.35 item 1, the Accounting lane 11-03, an
    # approved definition; it named Over-Billed (WIP) before, which set aside money billed and never paid)
    C.ok('in the bank' in why and 'set aside (cash received for work not yet done' in why and 'billed and unpaid is never set aside' in why and 'not counted' in why,
         f'SAFE {dev}: one line says what is set aside and what is not counted: {why!r}')
    C.ok(not errs, f'SAFE {dev}: no page errors: {errs[:3]}')
    await b.close()


async def t_queue(C, p, phone):
    """the Billing Queue: no one-tap Send on a draft row; nothing proposed on a job billed ahead without the reason"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_billing', phone)
    # a half-filled progress draft on 121 State, as billing left it
    await js(pg, """const c = DB.clients.find(x => x.id === 'cl121'), e = c.estimates.find(x => x.status === 'converted');
      const inv = ctProgressInvoice(c, e); inv.projectId = 'p121'; inv.lines.slice(0, 2).forEach(l => l.pct = 5); save(); render();""")
    await nav(pg, phone, 'billing')
    q = await js(pg, """const v = document.getElementById('v-billing');
      const btns = [...v.querySelectorAll('[data-blact]')].filter(b => b.getClientRects().length).map(b => ({ id: b.dataset.blact, label: b.innerText.trim() }));
      const rows = billingRows();
      const draft = rows.filter(r => r.kind === 'draft').map(r => r.id);
      const ahead = rows.filter(r => r.kind === 'ready' && r.job && r.job.id === 'p121' && r.rtb && ['application', 'floated', 'progress'].includes(r.rtb.kind));
      const held = rows.filter(r => r.kind === 'held' && r.job && r.job.id === 'p121');
      return { draftBtns: btns.filter(b => draft.includes(b.id)).map(b => b.label), ahead: ahead.map(r => r.what + ' | ' + r.why), held: held.map(r => r.why),
               win: rows.filter(r => /Windows/.test(r.what + ' ' + r.why)).map(r => r.amount) };""")
    C.ok(q['draftBtns'] and not any(l.lower() == 'send' for l in q['draftBtns']), f'Q {dev}: a draft row offers Review, never a one-tap Send: {q["draftBtns"]}')
    # 121 State is billed ahead on the whole: its application bills only what is behind its measure and says what it
    # holds (E248); nothing else that is progress is ready on it, and whatever waits says why
    C.ok(q['ahead'] and all(w.startswith('line-by-line application') for w in q['ahead']) and all('ahead of the work' in w for w in q['held']),
         f'Q {dev}: 121 State, billed ahead, offers only its line-by-line application; what waits says why: {q}')
    C.ok(q['win'] and all(abs(a - 10170) < 1 for a in q['win']), f'Q {dev}: the windows bought and delivered, not billed, read $10,170 (the disputed $3,800 never bills): {q["win"]}')
    C.ok(not errs, f'Q {dev}: no page errors: {errs[:3]}')
    await b.close()


# the line the month walk reads for a task (tests/month_runtime.js lineBilled): its code, then the job's measured line
ELEC_LINE = """const pr = DB.projects.find(x => x.id === 'p121'), t = pr.tasks.find(x => x.id === 'relec');
      let code = ''; try { code = codeForTrade(t.trade, t.name); } catch (e) {}
      const L = (tpJobPctDetail(pr).lines || []).find(x => x.x && x.x.code === code), svId = L ? L.x.sv.id : '';"""


async def t_measured(C, p, phone):
    """the month walk's E248: on a job billed ahead on the whole, the foreman's measured work still bills at month end;
    only the lines billed ahead hold, at 0, and the row says both"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_angel', phone)
    await js(pg, """const pr = DB.projects.find(x => x.id === 'p121'), t = pr.tasks.find(x => x.id === 'relec');
      prgSet(pr, t, { pct: 100, by: 'Angel', role: 'foreman', src: 'field', note: 'Rough electrical complete' }); save();""")
    await sign_in(pg, 'u_billing')
    await nav(pg, phone, 'billing')
    q = await js(pg, ELEC_LINE + """
      const r = billingRows().find(x => x.kind === 'ready' && x.job && x.job.id === 'p121' && x.rtb && x.rtb.kind === 'application'), A = pbAhead('p121');
      const btn = r && [...document.querySelectorAll('[data-blact]')].find(x => x.dataset.blact === r.id && x.getClientRects().length);
      return { id: r && r.id, why: r && r.why, amt: r && r.amount, btn: btn ? btn.innerText.trim() : '', ahead: A.lines.map(l => l.svId), n: A.lines.length, net: A.net, svId: svId };""")
    # one billed-ahead figure (BACKLOG §1.35 item 4, 11-03): the row names Billed Ahead of the Work, never the net
    m = re.search(r'bills \$[\d,.]+ of measured work on \d+ lines?; holds the lines billed ahead \(Billed Ahead of the Work \$[\d,.]+ on (\d+) lines?\)', q['why'] or '')
    C.ok(q['id'] and q['net'] > 0 and m and int(m.group(1)) == q['n'] and q['n'] > 0,
         f'MEAS {dev}: 121 State, billed ahead on the whole, still has its application ready; the row says what it bills and what it holds: {q}')
    C.ok(q['btn'], f'MEAS {dev}: the row has its own button in the Billing Queue: {q["btn"]!r}')
    if q['btn']:
        await pg.locator(f'[data-blact="{q["id"]}"]').filter(has_text=q['btn']).first.click()
        await pg.wait_for_timeout(600)
    d = await js(pg, ELEC_LINE + """
      const c = DB.clients.find(x => x.id === 'cl121'), inv = (c.invoices || []).find(i => i.mode === 'sov' && i.status === 'draft' && i.projectId === 'p121');
      if (!inv) return null;
      const R = pgRows('p121'), ahead = pbAhead('p121').lines.map(l => l.svId);
      const lines = inv.lines.map(l => { const r = R.find(x => x.sv.id === l.sovId); return { sv: l.sovId, prev: +l.prevPct || 0, pct: +l.pct || 0, meas: r && r.pr.pct != null ? r.pr.pct : null, ahead: ahead.includes(l.sovId) }; });
      return { n: inv.number, lines: lines, elec: lines.find(l => l.sv === svId) || null, svId: svId };""")
    C.ok(d and d['elec'] and d['elec']['prev'] + d['elec']['pct'] >= 99.99,
         f'MEAS {dev}: the drafted application bills the rough electrical up to its 100% measure: {d and d["elec"]}')
    over = [l for l in (d or {}).get('lines', []) if l['pct'] > 0.001 and (l['meas'] is None or l['prev'] + l['pct'] > l['meas'] + 0.01)]
    pushed = [l for l in (d or {}).get('lines', []) if l['ahead'] and l['pct'] > 0.001]
    C.ok(d and not over and not pushed, f'MEAS {dev}: no line is billed past its measure this period, and no line billed ahead is pushed further: over {over} ahead {pushed}')
    s2 = await js(pg, ELEC_LINE + """
      const c = DB.clients.find(x => x.id === 'cl121'), inv = (c.invoices || []).find(i => i.mode === 'sov' && i.status === 'draft' && i.projectId === 'p121');
      if (!inv) return null; await docAction(c, inv, 'send'); await sleep(200);
      const r = pgRows('p121').find(x => x.sv.id === svId);
      return { status: inv.status, billed: r ? +r.ev.billedPct : null, aheadWhy: inv.aheadWhy || null };""")
    C.ok(s2 and s2['status'] != 'draft' and s2['billed'] is not None and s2['billed'] >= 99, f'MEAS {dev}: sent, the rough electrical reads measured 100%, billed 100% (E248 on time): {s2}')
    C.ok(not errs, f'MEAS {dev}: no page errors: {errs[:3]}')
    await b.close()


async def t_typed(C, p, phone):
    """a payment typed by hand (Satish's $7,400 ACH, the Rosario Zelle) is never offered as a bank line to confirm"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_controller', phone)
    await js(pg, "try { truthProposeAll(); } catch (e) {} save(); render();")
    await nav_to(pg, 'bank')
    sec = await pg.evaluate("() => [...document.querySelectorAll('#v-bank .prop-card')].map(e => e.innerText).join('\\n')")
    typed = await js(pg, "return proposals().filter(t => !bfBacked(t)).map(t => t.desc);")
    C.ok(not typed and 'SATISH' not in sec.upper() and 'ROSARIO' not in sec.upper(), f'TYPED {dev}: no line typed by hand waits as a match to confirm: {typed} {sec[:200]!r}')
    # each Confirm the person can see has what it links, and the "possibly already paid" warning, beside it
    rows = await pg.evaluate("""() => [...document.querySelectorAll('#v-bank .prop-card button')].filter(b => /^Confirm$/.test(b.innerText.trim()) && b.getClientRects().length)
        .map(b => { let r = b; while (r && !(r.innerText || '').includes('·')) r = r.parentElement; const x = b.closest('.prop-row, .pr-card, .pr-row') || r; return x ? x.innerText : ''; })""")
    alb = [r for r in rows if 'ALBERTO' in r.upper()]
    C.ok(rows and all('→' in r for r in rows) and alb and all('Possibly already paid' in r for r in alb),
         f'TYPED {dev}: every visible Confirm shows what it links and the possibly-paid warning: {[r[:160] for r in rows]}')
    C.ok(not errs, f'TYPED {dev}: no page errors: {errs[:3]}')
    await b.close()


async def undep_card(pg, phone):
    """Billing > Payments, as billing opens it: the Recorded, Not Yet in the Bank card"""
    await nav(pg, phone, 'billing')
    await click_js(pg, '#v-billing [data-billtab="payments"]')
    return await pg.evaluate("() => [...document.querySelectorAll('#v-billing .bl-undep')].map(e => e.innerText).join('\\n')")


async def t_bank(C, p, phone):
    """what a bank line backs: one line, one payment; a line backs at most its own amount; only the bank's own record
    (an edited, withdrawn or Demo Feed line is not)"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_billing', phone)
    # 1. a second, unlinked $97,000 payment on 8/6: the seed's one $97,000 wire (t1) already backs the Kleins' payment
    await js(pg, """const c = blankClient('Invented Holdings'); DB.clients.push(c);
      c.payments.push({ id: 'bt_dbl', date: '2026-08-06', amount: 97000, method: 'Wire', ref: 'dbl' }); save(); render();""")
    card = await undep_card(pg, phone)
    r = await js(pg, "const P = DB.clients.flatMap(c => c.payments).filter(p => +p.amount === 97000); return P.map(p => [p.id, (payBankLine(p) || {}).id || '']);")
    C.ok('Invented Holdings' in card and sum(1 for x in r if x[1] == 't1') == 1, f'BANK {dev}: one bank line backs one payment: the second $97,000 reads recorded, not yet in the bank ({r}; {card[:160]!r})')
    # 2. a $50,000 payment linked to a $500 bank line: the line backs $500 of it
    await js(pg, """const c = DB.clients.find(x => x.name === 'Invented Holdings');
      const inv = newDoc(c, 'invoice', { mode: 'items' }); inv.lines = [{ id: uid('l'), item: 'Work', qty: 1, unit: 'ls', rate: 50000 }]; inv.status = 'sent'; docMark(inv);
      DB.txns.push(txnStamp({ id: 'bt_small', date: today(), acct: 'ac1', desc: 'DEPOSIT INVENTED HOLDINGS', amt: 500, cat: 'income', source: 'ofx', status: 'categorized' }, 'stmt:bt', 'small'));
      c.payments.push({ id: 'bt_cap', date: today(), amount: 50000, invoiceId: inv.id, txnId: 'bt_small', method: 'ACH' }); inv.status = 'paid'; save(); render();""")
    card = await undep_card(pg, phone)
    r = await js(pg, "const c = DB.clients.find(x => x.name === 'Invented Holdings'), p = c.payments.find(x => x.id === 'bt_cap'); return { banked: paysBanked(c, [p]), unb: invoiceUnbanked(c, c.invoices[0]) };")
    C.ok(abs(r['banked'] - 500) < 0.01 and abs(r['unb'] - 49500) < 0.01 and '49,500' in card, f'BANK {dev}: a $500 line backs $500 of a $50,000 payment; $49,500 reads recorded, not yet in the bank ({r}; {card[:200]!r})')
    # 3. a line edited here after it arrived (Changed), withdrawn by the bank, or only from the Demo Feed backs nothing
    r = await js(pg, """const c = DB.clients.find(x => x.name === 'Invented Holdings'), out = {};
      const mk = (id, amt, f) => { const t = txnStamp({ id: id, date: today(), acct: 'ac1', desc: 'DEPOSIT ' + id, amt: amt, cat: 'income', source: 'ofx', status: 'categorized' }, 'stmt:bt', id); f(t); DB.txns.push(t);
        c.payments.push({ id: 'p_' + id, date: today(), amount: amt, txnId: id, method: 'ACH' }); };
      mk('bt_chg', 1234, t => { t.amt = 1234; t.desc = 'DEPOSIT EDITED HERE'; });
      mk('bt_rm', 2345, t => { t.prov = { kind: 'feed', removedByBank: true }; });
      mk('bt_demo', 3456, t => { t.origin = null; t.prov = { kind: 'feed', demo: true }; });
      ['bt_chg', 'bt_rm', 'bt_demo'].forEach(id => out[id] = [typeof bfBacked === 'function' ? bfBacked(DB.txns.find(t => t.id === id)) : null, payBanked(c, c.payments.find(p => p.id === 'p_' + id))]);
      save(); render(); return out;""")
    C.ok(all(v[1] is False for v in r.values()), f'BANK {dev}: an edited, withdrawn or Demo Feed line backs no payment, as bfBacked reads them: {r}')
    # 4. a statement import confirms a typed deposit: the payment on it is in the bank at once, not after another change
    r = await js(pg, """const c = blankClient('Typed Holdings'); DB.clients.push(c);
      DB.txns.push({ id: 'bt_typed', date: '2026-09-02', acct: 'ac1', desc: 'DEPOSIT TYPED HOLDINGS', amt: 4321, cat: 'income', status: 'categorized', source: 'manual', prov: { kind: 'manual', by: 'billing' } });
      c.payments.push({ id: 'p_typed', date: '2026-09-02', amount: 4321, txnId: 'bt_typed', method: 'Check', ref: '771' }); save(); render(); await sleep(100);
      const before = payBanked(c, c.payments[0]);
      const o = bfIngest({ kind: 'statement', acctId: 'ac1', imp: { id: 'imp_bt', institution: 'Chase' }, institution: 'Chase' }, [{ date: '2026-09-02', amt: 4321, desc: 'DEPOSIT TYPED HOLDINGS', ref: 'FIT771' }], []);
      return { before, confirmed: o && o.confirmed, after: payBanked(c, c.payments[0]) };""")
    C.ok(r['before'] is False and r['confirmed'] == 1 and r['after'] is True, f'BANK {dev}: the statement that confirms a typed deposit puts its payment in the bank at once: {r}')
    # 5. two payments of one amount, 9/1 and 9/8, and two deposits, 9/7 and 9/12: both are matched (nearest-date-first
    #    gave 9/7 to 9/8 and left 9/1 with nothing within 10 days)
    r = await js(pg, """const c = blankClient('Pairing Partners'); DB.clients.push(c);
      [['bt_l7', '2026-09-07'], ['bt_l12', '2026-09-12']].forEach(([id, d]) => DB.txns.push(txnStamp({ id: id, date: d, acct: 'ac1', desc: 'MOBILE DEPOSIT', amt: 777, cat: 'income', source: 'ofx', status: 'categorized' }, 'stmt:bt', id)));
      c.payments.push({ id: 'p_s1', date: '2026-09-01', amount: 777, method: 'Check' }, { id: 'p_s8', date: '2026-09-08', amount: 777, method: 'Check' }); save(); render();
      return c.payments.map(p => [p.date, (payBankLine(p) || {}).id || '']);""")
    C.ok(sorted(x[1] for x in r) == ['bt_l12', 'bt_l7'], f'BANK {dev}: the 9/1 and 9/8 payments are both matched, to 9/7 and 9/12: {r}')
    C.ok(not errs, f'BANK {dev}: no page errors: {errs[:3]}')
    await b.close()


async def t_labels(C, p, phone):
    """two measures, two names; the gap between them is the Controller's; a check not yet deposited is week one's
    "to deposit", outside the balance and Safe to Spend"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_billing', phone)
    await nav(pg, phone, 'billing')
    q = await js(pg, "return { held: billingRows().filter(r => r.kind === 'held' && r.job && r.job.id === 'p121').map(r => r.why), A: (() => { const A = pbAhead('p121'); return { net: A.net, total: A.total, dep: A.depPct }; })() };")
    # one billed-ahead figure (BACKLOG §1.35 item 4, the Accounting lane 11-03, an approved definition): the held reason
    # names Billed Ahead of the Work ($66,470); the net ($53,819) netted two questions into one and is not printed
    net = '${:,.0f}'.format(q['A']['net']); tot = '${:,.0f}'.format(q['A']['total'])
    C.ok(q['held'] and all(tot in w and 'on what was sent' in w and net not in w and 'Billed Ahead of the Work' in w for w in q['held']),
         f'LBL {dev}: the held reason names Billed Ahead of the Work ({tot}), never the net ({net}): {q}')
    win = await js(pg, "return billingRows().filter(r => /Windows/.test(r.what + ' ' + r.why)).map(r => r.held ? r.held.why : r.why).concat(rbRows('p121').filter(x => x.kind === 'floated').map(x => x.why));")
    C.ok(win and not any('dispute' in w for w in win) and any('paid ahead of delivery' in w for w in win), f'LBL {dev}: with no bill held or disputed, the windows overage reads paid ahead of delivery, never in dispute: {win}')
    await js(pg, "const b = DB.bills.find(x => x.number === 'WW-2026-118'); b.dispute = { why: 'over its PO', on: today(), by: 'billing' }; save(); render();")
    win = await js(pg, "return rbRows('p121').filter(x => x.kind === 'floated').map(x => x.why);")
    C.ok(win and all('in dispute' in w for w in win), f'LBL {dev}: once the bill is disputed it says so: {win}')
    await sign_in(pg, 'u_controller')
    f = await js(pg, "return analystFindings().filter(x => /Over-Billed \\(WIP\\)/.test(x.title) && /Billed Ahead of the Work/.test(x.title)).map(x => [x.area, x.title]);")
    C.ok(f and f[0][0] == 'Controller' and '121 State' in f[0][1], f'LBL {dev}: the gap between Over-Billed (WIP) and Billed Ahead of the Work is a Controller finding: {f}')
    await nav_to(pg, 'reports', None, ['#v-reports [data-repgrp="cash"]', '#v-reports [data-reptab="cash13"]'])
    if await pg.evaluate('repTab') != 'cash13': await js(pg, "repTab = 'cash13'; render(); await sleep(300);")
    t = await js(pg, "const e = document.querySelector('#v-reports [data-todeposit]'); return { amt: e ? +e.dataset.todeposit : null, text: e ? e.innerText : '', low: cashForecast().low, safe: PRED.safeToSpend.figure(), w1: cashForecast().weeks[0].inflow };")
    C.ok(t['amt'] is not None and abs(t['amt'] - 21350) < 0.01 and 'Rivera' in t['text'], f'LBL {dev}: the Cash Forecast shows Rivera\'s $21,350 as week one\'s to deposit: {t}')
    # $104,999.32 since the Accounting lane's set-aside (BACKLOG §1.35 item 1); the check not yet deposited stays outside it
    # ($104,538.77 since lane F, 11-12: 121 State earns $460.55 less once its cost on no estimate line is in its EAC, so
    # $460.55 more of the cash received is set aside)
    # ($103,010.54 since 12-17, commit 831d73e: only approved hours post to job cost (Alan, 12-16). 121 State's 30.07
    # submitted hours, $1,365.28, are no longer cost, so it earns $1,528.23 less and that much more of its cash is set
    # aside. Approving those hours gives back $104,538.77, which the next check proves.)
    C.ok(abs(t['safe'] - 103010.54) < 0.01, f'LBL {dev}: outside Safe to Spend (still $103,010.54): {t}')
    ap = await js(pg, "const T = (DB.time || []).filter(x => (x.projectId === 'p121' || x.project === 'p121') && 'submitted' === x.status); T.forEach(x => x.status = 'approved'); const v = PRED.safeToSpend.figure(); T.forEach(x => x.status = 'submitted'); return { n: T.length, safe: v, back: PRED.safeToSpend.figure() };")
    C.ok(ap['n'] > 0 and abs(ap['safe'] - 104538.77) < 0.01 and abs(ap['back'] - 103010.54) < 0.01, f'LBL {dev}: the hours not approved are the whole gap: approved, Safe to Spend is $104,538.77: {ap}')
    await sign_in(pg, 'u_owner')
    await nav_to(pg, 'jobs', 'ovjobs')
    tt = await pg.evaluate("() => (document.getElementById('v-ovjobs') || document.body).innerText")
    C.ok('Over-Billed (WIP)' in tt and not re.search(r'Billed Ahead\s*\n', tt), f'LBL {dev}: Projects names the cost-to-cost figure Over-Billed (WIP): {tt[:200]!r}')
    C.ok(not errs, f'LBL {dev}: no page errors: {errs[:3]}')
    await b.close()


async def t_class(C, p, phone):
    """one answer to "is it a deposit", from the stamp; a sent invoice's books and print are what was sent"""
    dev = 'phone' if phone else 'desktop'
    b, pg, errs = await fresh(p, 'u_controller', phone)
    r = await js(pg, """const k = DB.clients.find(x => x.id === 'cl121'), pr = k.invoices.find(i => i.number === 'INV-2026-035');
      const S = (L) => { const o = {}; L.forEach(l => o[l.acct] = r2((o[l.acct] || 0) + (+l.dr || 0) - (+l.cr || 0))); return o; };
      glSync(); const before = S(glInvoiceLines(k, pr)), j0 = JSON.stringify(S((DB.gl.journals || []).filter(j => j.sourceId === pr.id).flatMap(j => j.lines)));
      pr.title = 'Progress billing #1 (less deposit)'; pr.retainagePct = 0; pr.depositOf = (k.estimates.find(e => e.status === 'converted') || {}).id; save(); render(); await sleep(200);
      glSync(); const after = S(glInvoiceLines(k, pr)), j1 = JSON.stringify(S((DB.gl.journals || []).filter(j => j.sourceId === pr.id).flatMap(j => j.lines)));
      const f = analystFindings().filter(x => x.area === 'Controller' && /INV-2026-035/.test(x.title)).map(x => x.title);
      return { before, after, j0, j1, dep: invIsDeposit(pr), kind: cxKind(pr), f };""")
    C.ok(r['before'] == r['after'] and r['j0'] == r['j1'] and not r['dep'] and r['kind'] == 'progress',
         f'CLS {dev}: retitling a paid application "(less deposit)" and zeroing its retainage never re-books it or reprints it as a deposit: {r}')
    C.ok(any('changed after it was sent' in t for t in r['f']), f'CLS {dev}: the change after it was sent is a Controller finding: {r["f"]}')
    q = await js(pg, """const k = DB.clients.find(x => x.id === 'cl121'), d = k.invoices.find(i => i.number === 'INV-2026-031');
      const html = docPrintHtml(k, d).replace(/<[^>]+>/g, ' ');
      return { kind: cxKind(d), dep: invIsDeposit(d), print: /Deposit Invoice/.test(html), f: analystFindings().filter(x => x.area === 'Controller' && /INV-2026-031/.test(x.title)).map(x => [x.title, x.detail]) };""")
    C.ok(q['kind'] == 'deposit' and q['print'] and not q['dep'], f'CLS {dev}: the Kleins\' INV-2026-031 reprints as the Deposit Invoice they were sent (booked as work, never re-classed silently): {q}')
    C.ok(q['f'] and 'first draw' in q['f'][0][0] and 'reversal and re-post' in q['f'][0][1], f'CLS {dev}: and it is a Controller finding: confirm it as the first draw, or re-class by reversal and re-post: {q["f"]}')
    C.ok(not errs, f'CLS {dev}: no page errors: {errs[:3]}')
    await b.close()


async def main():
    C = Checks()
    only = sys.argv[1:] or ['DEP', 'PRO', 'CASH', 'SAFE', 'Q', 'TYPED', 'BANK', 'LBL', 'CLS', 'MEAS']
    async with async_playwright() as p:
        for phone in (False, True):
            if 'DEP' in only: await t_deposit(C, p, phone)
            if 'PRO' in only: await t_prorata(C, p, phone)
            if 'CASH' in only: await t_cash(C, p, phone)
            if 'SAFE' in only: await t_safe(C, p, phone)
            if 'Q' in only: await t_queue(C, p, phone)
            if 'TYPED' in only: await t_typed(C, p, phone)
            if 'BANK' in only: await t_bank(C, p, phone)
            if 'LBL' in only: await t_labels(C, p, phone)
            if 'CLS' in only: await t_class(C, p, phone)
            if 'MEAS' in only: await t_measured(C, p, phone)
    sys.exit(C.done())

asyncio.run(main())
