"""Amend Invoice: the screen for the one sanctioned change to a sent invoice (CLAUDE.md, Financial truth: posted money
records are append-only; a change is a linked reversal and a re-post with a reason; the trail is tamper-evident).

Done as the billing lead on the desk, through the invoice's own page, and read back as the controller:
  find     the action is on a sent invoice's page, under More, never the blue button (fails on the build before it)
  amend    a line's rate changes with a typed reason; the sheet shows the effect first; the invoice total, the ledger's
           receivable (1100) and what the client owes agree afterwards; the reversal and the re-post are linked and
           carry the person and the reason; no drift; the audit chain and the sealed months still verify
  shows    the invoice says it was amended, by whom, when and why, with the earlier version one tap away; the
           controller reads the linked pair in the ledger
  finding  the Controller's "changed after it was sent" finding has a button that opens the sheet
  refuse   an empty or one-word reason, payments beyond the new total, a closed month, a paid invoice, a role that may
           not: each refuses and changes nothing; the foreman and the client are not offered it
  phone    the sheet at 390 px does not scroll sideways

All demo data here is invented."""
import asyncio, re, sys
from harness import *

ONLY = set(sys.argv[1:])
want = lambda s: not ONLY or s in ONLY
WHY = 'Tile line billed at the old rate; Dana agreed the corrected rate on the 9/2 call'


class Check:
    def __init__(self): self.n = 0; self.bad = []
    def ok(self, cond, msg):
        self.n += 1
        print(('  ok   ' if cond else '  FAIL ') + msg)
        if not cond: self.bad.append(msg)


# a sent invoice that can be amended: open, priced by quantity and rate, in an open month, nothing received on it
PICK = """(o) => { o = o || {}; const out = [];
  DB.clients.forEach(c => (c.invoices || []).forEach(d => {
    if (['draft', 'void', 'superseded'].includes(d.status) || d.creditMemo || d.retainageRelease || d.revisedBy) return;
    const st = invoiceStatus(c, d), paid = invoicePaid(c, d), locked = glLocked(d.date, c.entityId || glProjectEntity(d.projectId), 'ar');
    const l = (d.lines || []).find(x => +x.qty > 0 && +x.rate > 0);
    if (o.paid ? st !== 'paid' : st === 'paid') return;
    if (!o.paid && (d.mode === 'sov' || !l || locked || (o.skip || []).includes(d.id))) return;
    if (!o.paid && !o.anyPaid && paid > 0.005) return;
    out.push({cid: c.id, id: d.id, number: d.number, client: c.name, line: l ? l.id : '', rate: l ? +l.rate : 0, qty: l ? +l.qty : 0, total: docTotal(d).total, date: d.date});
  }));
  return out[0] || null; }"""
STATE = """x => { const c = DB.clients.find(k => k.id === x.cid), d = c.invoices.find(i => i.id === x.id);
  const J = DB.gl.journals.filter(j => j.key === 'inv:' + d.id).sort((a, b) => a.n - b.n);
  const ar = J.reduce((s, j) => s + (j.lines || []).filter(l => l.acct === '1100').reduce((a, l) => a + (+l.dr || 0) - (+l.cr || 0), 0), 0);
  const arAll = DB.gl.journals.filter(j => ['posted', 'reversed'].includes(j.status)).reduce((s, j) => s + (j.lines || []).filter(l => l.acct === '1100' && l.partyId === c.id).reduce((a, l) => a + (+l.dr || 0) - (+l.cr || 0), 0), 0);
  return {total: docTotal(d).total, ar: Math.round(ar * 100) / 100, arClient: Math.round(arAll * 100) / 100, owes: clientFin(c).outstanding, drift: glInvoiceDrift(c, d), kept: Array.isArray(d.glLines), status: d.status,
    nj: J.length, naudit: DB.audit.length, hist: (d.history || []).length,
    J: J.map(j => ({id: j.id, n: j.n, kind: j.kind, status: j.status, memo: j.memo || '', by: j.by || '', why: j.why || '', reversalOf: j.reversalOf || '', amends: j.amends || '', reversedBy: j.reversedBy || '', sig: [j.n, j.date, JSON.stringify((j.lines || []).map(l => [l.acct, l.dr, l.cr]))].join('|')}))}; }"""


async def open_invoice(pg, inv):
    """The open path every list uses: the document opens over the page (src/docview.js)."""
    await pg.evaluate("x => { clientOpen = x.cid; docOpen = {kind: 'invoice', id: x.id}; view = 'billing'; render(); }", inv)
    await pg.wait_for_timeout(250)


async def menu(pg):
    """Open More on the document and return the labels under it and on the bar."""
    await pg.evaluate("() => { const m = document.querySelector('#dv [data-dvact=\"more\"]'); m && m.getAttribute('aria-expanded') !== 'true' && m.click(); }")
    await pg.wait_for_timeout(150)
    return await pg.evaluate("() => ({more: [...document.querySelectorAll('#dv .dv-menu .dv-mi')].map(b => b.textContent.trim()), bar: [...document.querySelectorAll('#dv .dv-bar .dv-b')].map(b => ({t: b.textContent.trim(), blue: b.classList.contains('primary')}))})")


async def tap_amend(pg):
    await menu(pg)
    hit = await pg.evaluate("() => { const b = [...document.querySelectorAll('#dv .dv-menu .dv-mi')].find(x => x.textContent.trim() === 'Amend Invoice'); if (!b) return false; b.click(); return true; }")
    await pg.wait_for_timeout(250)
    return hit


async def sheet(pg):
    return await pg.evaluate("() => { const m = document.getElementById('mbm'); return m ? {title: m.querySelector('h3').textContent, text: m.innerText, fx: (m.querySelector('#amd-fx') || {}).innerText || '', refuse: (m.querySelector('[data-amdrefuse]') || {}).innerText || '', ok: (m.querySelector('#mbm-ok') || {}).textContent || '', okBlue: !!(m.querySelector('#mbm-ok') || {classList: {contains: () => false}}).classList.contains('primary')} : null; }")


async def set_rate(pg, line, rate):
    await pg.fill(f'#mbm [data-amdr="{line}"]', str(rate))
    await pg.wait_for_timeout(120)


async def submit(pg, why):
    await pg.fill('#mbm textarea[data-f="why"]', why)
    await pg.click('#mbm #mbm-ok')
    await pg.wait_for_timeout(350)


async def toasts(pg):
    return await pg.evaluate("() => [...document.querySelectorAll('.toast, #toast, .rc-toast, [class*=toast]')].map(e => e.innerText).join(' | ')")


async def main():
    c = Check()
    async with async_playwright() as p:
        b, pg, errs = await open_app(p)
        await sign_in(pg, 'u_billing')
        inv = await pg.evaluate(PICK)
        c.ok(bool(inv), f'a sent invoice in an open month, priced by quantity and rate, is on file: {inv}')
        if not inv:
            await b.close(); return c
        s0 = await pg.evaluate(STATE, inv)

        # ---- find: the action, on the invoice's own page (the reproduce step: no such action on the build before)
        await open_invoice(pg, inv)
        M = await menu(pg)
        c.ok('Amend Invoice' in M['more'], f"find: a sent invoice's page offers Amend Invoice under More: {M['more']}")
        c.ok(not any(x['blue'] and 'Amend' in x['t'] for x in M['bar']) and sum(1 for x in M['bar'] if x['blue']) <= 1, f"find: it is never the blue button, and the page keeps one blue at most: {M['bar']}")
        if 'Amend Invoice' not in M['more']:
            await b.close(); return c
        hit = await tap_amend(pg)
        S = await sheet(pg)
        c.ok(hit and S and S['title'].strip() == f"Amend {inv['number']}", f"find: it opens the amend sheet for {inv['number']}: {S and S['title']}")

        # ---- amend: the effect is shown first; refusals of the reason change nothing
        new_rate = round(inv['rate'] - 10, 2) if inv['rate'] > 20 else round(inv['rate'] + 10, 2)
        c.ok('Nothing changes yet' in S['refuse'], f"amend: before anything is changed the sheet says nothing changes: {S['refuse']!r}")
        await set_rate(pg, inv['line'], new_rate)
        S = await sheet(pg)
        want_total = await pg.evaluate("([x, r]) => { const c = DB.clients.find(k => k.id === x.cid), d = JSON.parse(JSON.stringify(c.invoices.find(i => i.id === x.id))); d.lines.find(l => l.id === x.line).rate = r; return docTotal(d).total; }", [inv, new_rate])
        fmt2 = lambda v: f'${v:,.2f}'
        c.ok(fmt2(s0['total']) in S['fx'] and fmt2(want_total) in S['fx'], f"amend: the sheet shows the invoice total before and after ({fmt2(s0['total'])} to {fmt2(want_total)}): {S['fx'][:120]!r}")
        c.ok('Reversed' in S['fx'] and 'Posted' in S['fx'] and '1100' in S['fx'], 'amend: it shows the ledger lines that will be reversed and the ones that will be posted')
        c.ok(f"{inv['client']} Owes" in S['fx'] and fmt2(s0['owes']) in S['fx'], f"amend: it shows what {inv['client']} owes before and after: {fmt2(s0['owes'])}")
        c.ok('is open' in S['fx'], 'amend: it says the month is open')
        await submit(pg, '')
        s1 = await pg.evaluate(STATE, inv)
        c.ok(await pg.evaluate("() => !!document.getElementById('mbm')") and s1['total'] == s0['total'] and s1['nj'] == s0['nj'] and s1['naudit'] == s0['naudit'], 'refuse: an empty reason is refused, the sheet stays and nothing changes')
        await submit(pg, 'ok')
        s1 = await pg.evaluate(STATE, inv)
        c.ok(await pg.evaluate("() => !!document.getElementById('mbm')") and s1['total'] == s0['total'] and s1['nj'] == s0['nj'], 'refuse: "ok" is not a reason; nothing changes')
        await submit(pg, WHY)
        s2 = await pg.evaluate(STATE, inv)
        T = await toasts(pg)
        c.ok(abs(s2['total'] - want_total) < 0.005 and abs(s2['total'] - s0['total']) > 0.005, f"amend: the invoice reads the amended total: {s0['total']} to {s2['total']}")
        c.ok(abs(s2['ar'] - s2['total']) < 0.005, f"amend: the ledger's receivable (1100) for it is the invoice's total: {s2['ar']} / {s2['total']}")
        c.ok(abs((s2['owes'] - s0['owes']) - (s2['total'] - s0['total'])) < 0.005 and abs((s2['arClient'] - s0['arClient']) - (s2['total'] - s0['total'])) < 0.005, f"amend: what the client owes and the client's receivable in the ledger both move by the change: owes {s0['owes']} to {s2['owes']}, 1100 {s0['arClient']} to {s2['arClient']}")
        c.ok(s2['drift'] == 0 and s2['kept'] and s2['status'] == s0['status'], f"amend: no drift, the new posting is kept, the status is unchanged: {s2['drift']} {s2['kept']} {s2['status']}")
        J = s2['J']
        old = [j for j in J if j['kind'] == 'posting' and j['status'] == 'reversed']
        rev = [j for j in J if j['kind'] == 'reversal']
        new = [j for j in J if j['kind'] == 'posting' and j['status'] == 'posted']
        c.ok(len(J) == s0['nj'] + 2 and len(new) == 1, f"amend: one reversal and one re-post were added, nothing was removed: {s0['nj']} to {len(J)} entries")
        c.ok(old and rev and new and rev[-1]['reversalOf'] == old[-1]['id'] and old[-1]['reversedBy'] == rev[-1]['id'] and new[-1]['amends'] == old[-1]['id'], 'amend: the reversal points at the first posting, and the re-post names the posting it amends')
        first = [j for j in s0['J'] if j['kind'] == 'posting' and j['status'] == 'posted']
        c.ok(first and old and old[-1]['id'] == first[-1]['id'] and old[-1]['sig'] == first[-1]['sig'], 'amend: the first posting is still in the ledger exactly as it was posted (its number, date and lines), marked reversed')
        who = await pg.evaluate('() => fin2Who()')
        c.ok(rev and WHY in rev[-1]['memo'] and rev[-1]['by'] == who and new and new[-1]['why'] == WHY and new[-1]['by'] == who, f"amend: both carry the person ({who}) and the reason")
        c.ok(inv['number'] in T and 'Nothing was sent' in T and 'send it again' in T, f'amend: the toast says what happened and that nothing was sent to the client: {T[:200]!r}')
        c.ok(await pg.evaluate("() => [...document.querySelectorAll('[class*=toast] a, [class*=toast] button')].some(e => e.textContent.trim() === 'Open')"), 'amend: the toast has an Open link')
        av = await pg.evaluate("() => { const v = auditVerify(); return {ok: v.ok !== false && !(v.broken || []).length, rows: DB.audit.filter(a => a.action === 'amended').length}; }")
        c.ok(av['ok'] and av['rows'] >= 1, f'amend: the audit chain still verifies and holds the amendment: {av}')
        tv = await pg.evaluate("() => truthVerifyAll().map(v => [v.ym, v.ok])")
        c.ok(all(x[1] is not False for x in tv), f'amend: every sealed month still verifies: {tv}')

        # ---- shows: on the invoice, and to the controller
        await open_invoice(pg, inv)
        note = await pg.evaluate("() => (document.querySelector('#dv [data-amdnote]') || {}).innerText || ''")
        c.ok('Amended by ' + who in note and WHY in note and fmt2(s0['total']) in note and fmt2(s2['total']) in note and 'send it again' in note, f'shows: the invoice says who amended it, when, why, from what to what, and that it must be sent again: {note[:220]!r}')
        await pg.evaluate("() => document.querySelector('#dv [data-dvact=\"amdprior\"]').click()")
        await pg.wait_for_timeout(200)
        prior = await pg.evaluate("() => (document.querySelector('#mbm [data-amdprior]') || {}).innerText || ''")
        c.ok(fmt2(s0['total']) in prior and fmt2(inv['rate']) in prior, f'shows: the earlier version is reachable, with its lines as they were: {prior[:160]!r}')
        await pg.evaluate("() => mbCloseModal()")
        strip = await pg.evaluate("() => (document.querySelector('#dv .tr-hist') || {}).innerText || ''")
        c.ok('reversed' in strip and 're-posted' in strip and WHY in strip, 'shows: the History strip lists the reversal and the re-post with the reason')
        await sign_in(pg, 'u_controller')
        await pg.evaluate("() => { glTab = 'journal'; glEnt = 'all'; view = 'gl'; render(); }")
        await pg.wait_for_timeout(250)
        opened = await pg.evaluate("id => { if (typeof glOpenJournal !== 'function') return ''; glOpenJournal(id); const m = document.querySelector('#mbm'); return m ? m.innerText : ''; }", new[-1]['id'] if new else '')
        c.ok(WHY in opened and 'reversed' in opened and 're-posted' in opened, f"shows: the controller opens the re-post in the ledger and reads the linked reversal and the reason: {opened[:140]!r}")
        await pg.evaluate("() => mbCloseModal()")

        # ---- finding: an invoice changed after it was sent; the Controller's finding opens the sheet
        # (the seed holds one such invoice, so the one just amended is edited again, this time without a reason)
        inv2 = await pg.evaluate(PICK, {'skip': [inv['id']]}) or await pg.evaluate(PICK)
        if inv2:
            await pg.evaluate("x => { const d = DB.clients.find(k => k.id === x.cid).invoices.find(i => i.id === x.id); glInvoiceLines(DB.clients.find(k => k.id === x.cid), d); d.lines.find(l => l.id === x.line).rate = x.rate + 25; save(); }", inv2)
            f0 = await pg.evaluate(STATE, inv2)
            c.ok(f0['drift'] > 0.5, f"finding: {inv2['number']} edited without a reason drifts from what it posted: {f0['drift']}")
            await pg.evaluate("() => { repTab = 'analyst'; view = 'reports'; render(); }")
            await pg.wait_for_timeout(300)
            btn = await pg.evaluate("x => { const b = [...document.querySelectorAll('[data-amdopen]')].find(e => e.dataset.amdopen.endsWith('|' + x.id)); if (!b) return ''; const row = b.closest('.ana'); b.click(); return row ? row.innerText : 'no row'; }", inv2)
            await pg.wait_for_timeout(250)
            S = await sheet(pg)
            c.ok('was changed after it was sent' in btn and S and S['title'].strip() == f"Amend {inv2['number']}", f"finding: the Controller's finding has an Amend Invoice button that opens the sheet: {btn[:90]!r} / {S and S['title']}")
            if S:
                c.ok('Posted When Sent' in S['fx'] and not S['refuse'], f"finding: the sheet shows what it posted when sent against what it reads now: {S['fx'][:140]!r}")
                await submit(pg, 'Rate corrected on site after the walk-through; the client was told by phone')
                f1 = await pg.evaluate(STATE, inv2)
                c.ok(f1['drift'] == 0 and abs(f1['ar'] - f1['total']) < 0.005 and f1['nj'] == f0['nj'] + 2, f"finding: with the reason the books re-post and the drift is gone: {f1['drift']}, 1100 {f1['ar']} / {f1['total']}")
                left = await pg.evaluate("x => analystFindings().some(f => f.go && f.go.amend === x.id)", inv2)
                c.ok(not left, 'finding: the finding is gone')
        else:
            c.ok(False, 'finding: a second sent invoice to drift is on file')

        # ---- refuse: each one says why and changes nothing
        await sign_in(pg, 'u_billing')
        inv3 = await pg.evaluate(PICK, {'skip': [inv['id'], inv2['id'] if inv2 else '']}) or await pg.evaluate(PICK)
        # payments beyond the new total: a payment is on it, and the amendment would bill less than was received
        await pg.evaluate("x => { const c = DB.clients.find(k => k.id === x.cid), d = c.invoices.find(i => i.id === x.id); c.payments.push({id: 'py_amd_test', invoiceId: d.id, amount: Math.round(docTotal(d).total * 0.9 * 100) / 100, date: today(), method: 'Check', ref: 'test 1001'}); glSync(); save(); }", inv3)
        r0 = await pg.evaluate(STATE, inv3)
        await open_invoice(pg, inv3)
        await tap_amend(pg)
        l3 = await pg.evaluate("x => { const d = DB.clients.find(k => k.id === x.cid).invoices.find(i => i.id === x.id); return d.lines.map(l => l.id); }", inv3)
        for lid in l3:
            await pg.fill(f'#mbm [data-amdq="{lid}"]', '0.1')
        await pg.wait_for_timeout(150)
        S = await sheet(pg)
        c.ok(S and 'overpaid' in S['refuse'] and 'Create Credit' in S['refuse'], f"refuse: payments beyond the new total: the sheet says so before the commit: {S and S['refuse'][:150]!r}")
        await submit(pg, WHY)
        r1 = await pg.evaluate(STATE, inv3)
        c.ok(r1['total'] == r0['total'] and r1['nj'] == r0['nj'] and r1['hist'] == r0['hist'] and r1['naudit'] == r0['naudit'], 'refuse: payments beyond the new total: nothing changes')
        await pg.evaluate("() => mbCloseModal()")
        # a closed month: the month the invoice is posted in is locked
        lock = await pg.evaluate("""x => { const c = DB.clients.find(k => k.id === x.cid), d = c.invoices.find(i => i.id === x.id), ent = c.entityId || glProjectEntity(d.projectId), ym = d.date.slice(0, 7);
            DB.gl.locks = DB.gl.locks || {}; const was = JSON.stringify(DB.gl.locks); (DB.gl.locks[ent] = DB.gl.locks[ent] || {})[ym] = Object.assign({}, DB.gl.locks[ent][ym], {gl: true, ar: true});
            return {was, locked: glLocked(d.date, ent, 'ar'), can: amdCan(c, d)}; }""", inv3)
        if lock['locked']:
            await open_invoice(pg, inv3)
            await tap_amend(pg)
            S = await sheet(pg)
            c.ok(S and 'is closed' in S['refuse'] and 'Reopen the month' in S['refuse'] and not S['ok'], f"refuse: a closed month: the sheet says the month is closed and offers no commit: {S and S['refuse'][:150]!r}")
            rr = await pg.evaluate("([x, w]) => { const r = amdApply(x.cid, x.id, {lines: {[x.line]: {rate: x.rate + 5}}}, w); return {ok: r.ok, why: r.why}; }", [inv3, WHY])
            r2 = await pg.evaluate(STATE, inv3)
            c.ok(rr['ok'] is False and r2['total'] == r0['total'] and r2['nj'] == r0['nj'] and r2['naudit'] == r0['naudit'], f"refuse: a closed month: the write refuses too and nothing changes: {rr}")
        else:
            c.ok(False, f'refuse: could not lock the month for the closed-month check: {lock}')
        await pg.evaluate("w => { DB.gl.locks = JSON.parse(w); mbCloseModal(); }", lock['was'])
        # a paid invoice: a credit memo is the way
        paid = await pg.evaluate(PICK, {'paid': True})
        if paid:
            p0 = await pg.evaluate(STATE, paid)
            await open_invoice(pg, paid)
            offered = await tap_amend(pg)
            S = await sheet(pg)
            c.ok(offered and S and 'paid in full' in S['refuse'] and 'credit memo' in S['refuse'] and S['ok'].strip() == 'Create Credit', f"refuse: a paid invoice is not amended; the sheet says a credit memo is the way and offers Create Credit: {S and S['refuse'][:140]!r}")
            rr = await pg.evaluate("([x, w]) => amdApply(x.cid, x.id, {taxRate: 1}, w).ok", [paid, WHY])
            p1 = await pg.evaluate(STATE, paid)
            c.ok(rr is False and p1['total'] == p0['total'] and p1['nj'] == p0['nj'], 'refuse: a paid invoice: nothing changes')
            await pg.evaluate("() => mbCloseModal()")
        else:
            c.ok(False, 'refuse: a paid invoice is on file')
        # roles that may not: the write refuses, and the page does not offer it
        for uid, label in (('u_angel', 'the foreman'), ('u_alan', 'the PM'), ('u_klein', 'the client')):
            await sign_in(pg, uid)
            g0 = await pg.evaluate(STATE, inv)
            rr = await pg.evaluate("([x, w]) => { const r = amdApply(x.cid, x.id, {lines: {[x.line]: {rate: 1}}}, w); return {ok: r.ok, why: r.why}; }", [inv, WHY])
            g1 = await pg.evaluate(STATE, inv)
            te = await pg.evaluate("([x, w]) => { const r = truthEdit('invoice', {id: x.id}, w, d => { d.taxRate = 1; }); return r.ok; }", [inv, WHY]) if uid != 'u_alan' else False
            c.ok(te is False, f'refuse: the truth layer itself refuses {label}') if uid != 'u_alan' else None
            c.ok(rr['ok'] is False and g1['total'] == g0['total'] and g1['nj'] == g0['nj'], f"refuse: {label} may not amend, and nothing changes: {rr['why']!r}")
            if uid == 'u_klein':
                await pg.evaluate("x => { try { dvCur = {kind: 'invoice', id: x.id, cid: x.cid, portal: true, view: view}; dvDraw(); } catch (e) {} }", inv)
            else:
                await open_invoice(pg, inv)
            await pg.wait_for_timeout(200)
            await menu(pg)
            page_text = await pg.evaluate("() => document.body.innerText")
            c.ok('Amend Invoice' not in page_text, f"refuse: {label} is not offered Amend Invoice on the invoice")
            await pg.evaluate("() => { try { dvClose(); } catch (e) {} docOpen = null; }")
        c.ok(not errs, f'no console or page errors on the desk: {errs[:3]}')
        await b.close()

        # ---- phone: the sheet at 390 px
        b, pg, errs = await open_app(p, phone=True)
        await sign_in(pg, 'u_billing')
        inv = await pg.evaluate(PICK)
        await open_invoice(pg, inv)
        hit = await tap_amend(pg)
        S = await sheet(pg)
        c.ok(hit and S and S['title'].strip() == f"Amend {inv['number']}", 'phone: Amend Invoice opens from More on the phone')
        await set_rate(pg, inv['line'], inv['rate'] + 5)
        w = await pg.evaluate("() => { const m = document.querySelector('#mbm .mbm-box'), bd = m.querySelector('.mbm-bd'); const wide = [...m.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 || e.getBoundingClientRect().left < -1).length; return {doc: document.scrollingElement.scrollWidth, win: innerWidth, bd: bd.scrollWidth - bd.clientWidth, wide}; }")
        c.ok(w['doc'] <= w['win'] and w['bd'] <= 1 and w['wide'] == 0, f'phone: the amend sheet does not scroll sideways at 390 px: {w}')
        tap = await pg.evaluate("() => [...document.querySelectorAll('#mbm .amd input')].every(i => i.getBoundingClientRect().height >= 40)")
        c.ok(tap, 'phone: the fields are at least 40 px tall')
        await submit(pg, WHY)
        s = await pg.evaluate(STATE, inv)
        c.ok(abs(s['ar'] - s['total']) < 0.005 and s['drift'] == 0 and abs(s['total'] - inv['total']) > 0.005, f"phone: the amendment goes through on the phone and the ledger agrees: {s['ar']} / {s['total']}")
        c.ok(not errs, f'no console or page errors on the phone: {errs[:3]}')
        await b.close()
    return c


if __name__ == '__main__':
    c = asyncio.run(main())
    print(f'\n{c.n - len(c.bad)} of {c.n} passed')
    if c.bad:
        print('FAILED:\n  ' + '\n  '.join(c.bad)); sys.exit(1)
