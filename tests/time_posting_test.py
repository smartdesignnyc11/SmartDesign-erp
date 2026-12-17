"""Only approved hours post to job cost (Alan, 2026-12-16; docs/FIELD_APP_STAGE0.md, "Unapproved hours already post to
job cost"). The app shows a job's hours and labor cost approved and not approved; only approved hours are in the job's
labor cost, its actual, its margin, the reports and Ask. Hours not approved are a second figure beside it, with the
same words everywhere ("30.1 h not approved, $1,365"), and a field role sees the hours with no dollar amount.

The walk, on a phone (390x844, touch) for the field and at the desk for the office, in one browser so it is one set
of records:
  1. Alberto (crew) clocks in at 121 State and clocks out: his day is submitted, the job's posted labor does not move,
     and the hours show as not approved.
  2. Angel (foreman) sees the job's hours not approved on Crew, hours with no money, answers the lunch question and
     approves Alberto's day: a first step (Alan, 12-17 rule 9), so the posted labor does not move and the hours stay
     not approved, now "with the PM". The PM approves it: the posted labor rises by exactly his hours times his loaded
     rate.
  3. The owner rejects Alex's submitted day on Time: it is in neither figure.
  4. The posted figure and the not-approved figure are the same on the job's Budget, Reports > Project, the monthly
     Pack's labor table, the PM's Crew Hours vs Plan, and two Ask answers (labor on the job, labor cost on the job).
  5. A foreman asking Ask about labor cost gets no dollar amount.
  6. The ties that include labor still tie: the job's cost is its parts, its cost codes add up to it, and every
     report tie that held before the walk still holds.

Signing in is a function call (signIn + render, as every suite does). The fixture moves the firm's day to Friday
2026-09-04 (appSetDay, as tests/field_stage0_walk.py does) so Alberto has a fresh day to clock.

Run: python3 build.py && tests/slot.sh python3 time_posting_test.py
"""
import asyncio, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, URL, PHONE, DESKTOP, Checks  # noqa: E402
from field_stage0_walk import SITE, sign_in, tap, visible, tab, modal_text  # noqa: E402

C = Checks()


def step(name, ok, why=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f' — {why}' if why else ''), flush=True)
    C.ok(ok, name + (f' ({why})' if why and not ok else ''))
    return ok


# (a build without the not-approved figure answers 0 and "none", so each step below fails by name, not by a crash)
JOB = """() => { const J = jobFin(DB.projects.find(p => p.id === 'p121')), T = (r) => typeof laborNotApprovedText === 'function' ? laborNotApprovedText(J.hoursNotApproved, J.laborNotApproved, r) : '(no not-approved figure)';
  return {lab: J.laborCost, h: J.hours, nlab: J.laborNotApproved || 0, nh: J.hoursNotApproved || 0, actual: J.actual, text: T(), field: T('foreman'), money: money(J.laborCost)}; }"""


async def ask(pg, q):
    """Ask through the header's Ask: the answer's text, headline first."""
    if not await pg.evaluate("() => view === 'pa' && !!document.getElementById('pa-in')"):
        await pg.evaluate("() => { const b = document.querySelector('#tb-ask'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)
    if not await pg.evaluate("() => !!document.getElementById('pa-in')"):
        await pg.evaluate("() => { view = 'pa'; render(); }")
        await pg.wait_for_timeout(400)
    n = await pg.evaluate("() => document.querySelectorAll('#v-pa .pa-m.me').length")
    await pg.fill('#pa-in', q)
    await pg.press('#pa-in', 'Enter')
    try:
        await pg.wait_for_function("""n => { const Q = document.querySelectorAll('#v-pa .pa-m.me');
            if (Q.length <= n) return false; const a = Q[Q.length - 1].nextElementSibling;
            const b = a && a.matches('.pa-m.a') && a.querySelector('.pa-b');
            return b && b.innerText.trim() && !/Reading the records/i.test(b.innerText) }""", arg=n, timeout=20000)
    except Exception:
        return ''
    return await pg.evaluate("() => { const Q = [...document.querySelectorAll('#v-pa .pa-m.me')].pop(); const a = Q && Q.nextElementSibling; const b = a && a.querySelector('.pa-b'); return b ? b.innerText.trim() : '' }")


async def ties(pg):
    return await pg.evaluate("() => { const R = ['2026-01-01', today()]; return rpTies(R).map(t => ({id: t.id, ok: !!t.ok, diff: t.diff})); }")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport=PHONE, is_mobile=True, has_touch=True, permissions=['geolocation'], geolocation=SITE, timezone_id='America/New_York')
        await ctx.route('https://api.anthropic.com/**', lambda r: r.abort())
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        # 00:10 in New York: the pinned demo day's clock reads 7:34 AM (tests/field_stage0_walk.py)
        await pg.clock.install(time=datetime.datetime(2026, 12, 17, 5, 10, tzinfo=datetime.timezone.utc))
        await pg.goto(URL)
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=120000)
        T0 = await ties(pg)
        await pg.evaluate("() => appSetDay('2026-09-04')")
        await pg.wait_for_timeout(500)
        J0 = await pg.evaluate(JOB)
        print('start:', J0)

        # ---- 1. the crew member's day, submitted
        await sign_in(pg, 'u_alberto')
        await tab(pg, 'time')
        try:
            await tap(pg, '#clock-in', 2500)
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 1500)
        except Exception as e:
            step('Alberto clocks in at 121 State', False, f'{type(e).__name__}: {str(e)[:120]}')
        await pg.clock.fast_forward('19:12:00')   # to 3:30 PM on the app's site-hours clock
        await pg.wait_for_timeout(800)
        if await visible(pg, '#mbm-cancel'): await tap(pg, '#mbm-cancel', 400)
        await tab(pg, 'time')
        try:
            await tap(pg, '#clock-out', 2500)
            # Alan 12-17: Clock Out asks Lunch, Break or Done for the Day
            if await visible(pg, '#mbm [data-tko="done"]'): await tap(pg, '#mbm [data-tko="done"]', 1200)
            if 'Which of today' in await modal_text(pg): await tap(pg, '#mbm-ok', 1200)
        except Exception as e:
            step('Alberto clocks out', False, f'{type(e).__name__}: {str(e)[:120]}')
        E = await pg.evaluate("() => { const t = DB.time.filter(t => t.empId === 'em2' && t.date === '2026-09-04' && t.out)[0]; if (!t) return null; const e = DB.employees.find(x => x.id === t.empId); return {id: t.id, st: t.status, h: hoursOf(t), rate: laborRate(e), tu: payrollTrueUp()(t, e), pid: t.projectId}; }")
        step('Alberto clocks in and out at 121 State, and his day is submitted', bool(E) and E['st'] == 'submitted' and E['pid'] == 'p121', str(E))
        if not E:
            await b.close(); return C.done()
        crew_txt = await pg.evaluate("() => document.body.innerText")
        J1 = await pg.evaluate(JOB)
        step('submitted hours leave the job\'s posted labor cost unchanged', abs(J1['lab'] - J0['lab']) < 0.005 and abs(J1['h'] - J0['h']) < 0.005,
             f"labor {J0['lab']} -> {J1['lab']}, hours {J0['h']} -> {J1['h']}")
        step('submitted hours leave the job\'s cost to date unchanged', abs(J1['actual'] - J0['actual']) < 0.005, f"actual {J0['actual']} -> {J1['actual']}")
        want_nl = round(E['h'] * E['rate'] * E['tu'], 2)
        step('the submitted hours show as not approved, hours and cost', abs(J1['nh'] - J0['nh'] - E['h']) < 0.005 and abs(J1['nlab'] - J0['nlab'] - want_nl) < 0.02,
             f"not approved {J0['nh']} h / {J0['nlab']} -> {J1['nh']} h / {J1['nlab']} (his day {E['h']} h, {want_nl})")
        step('the crew member\'s own screen shows no labor dollar amount', 'not approved, $' not in crew_txt, '')

        # ---- 2. the foreman sees it, hours only, and approves
        await sign_in(pg, 'u_angel')
        await pg.evaluate("() => setCurrent('p121')")
        await tab(pg, 'fcrew')
        w = await pg.evaluate("() => { const e = document.querySelector('[data-labwait=\"p121\"]'); return e ? e.innerText : ''; }")
        step('the foreman\'s Crew shows the job\'s hours not approved, the same figure as the job', w == J1['field'], f'"{w}" vs "{J1["field"]}"')
        step('the foreman sees hours and no dollar amount', bool(w) and '$' not in w, w)
        # no lunch punched on his 8 h day: the foreman answers first (the review of 12-18): Worked Through, and why, so
        # the hours stand as clocked and the arithmetic below is his whole day
        if await visible(pg, f'[data-tklunch="through"][data-tkid="{E["id"]}"]'):
            await tap(pg, f'[data-tklunch="through"][data-tkid="{E["id"]}"]', 900)
            await pg.locator('#mbm [data-f="why"]').first.fill('He set the beams through lunch, I was there')
            await tap(pg, '#mbm-ok', 900)
        ok = False
        if await visible(pg, f'[data-fappr="{E["id"]}"]'):
            await tap(pg, f'[data-fappr="{E["id"]}"]', 900)
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 900)
            r = await pg.evaluate(f"() => {{ const t = DB.time.find(t => t.id === '{E['id']}') || {{}}; return {{ st: t.status, fm: (t.fmOk || {{}}).by || '' }}; }}")
            ok = r['st'] == 'submitted' and r['fm'] == 'Angel'
        step('the foreman approves Alberto\'s day on Crew: a first step, on to the PM (Alan 12-17 rule 9)', ok, '')
        Jf = await pg.evaluate(JOB)
        step('the foreman\'s approval leaves the posted labor unchanged', abs(Jf['lab'] - J1['lab']) < 0.005 and abs(Jf['h'] - J1['h']) < 0.005, f"labor {J1['lab']} -> {Jf['lab']}")
        step('the foreman\'s approval leaves the hours in not approved', abs(Jf['nh'] - J1['nh']) < 0.005, f"{J1['nh']} -> {Jf['nh']}")
        wh = await pg.evaluate("() => { const e = document.querySelector('[data-labwhere=\"p121\"]'); const w = document.querySelector('[data-labwait=\"p121\"]'); return [e ? e.innerText : '', w ? w.innerText : '', !!(w && w.closest('.hd'))]; }")
        step('the job\'s row on Crew keeps the one figure and says where the hours wait: with the PM', wh[1] == Jf['field'] and 'with the PM' in wh[0] and not wh[2], str(wh))
        # the PM approves it on his Today (the phone's Approvals open there)
        await sign_in(pg, 'u_alan')
        await tab(pg, 'home')
        card = f'.view.on .td-card[data-kind="time"][data-id="{E["id"]}"]'
        if not await visible(pg, card) and await visible(pg, '[data-tdytabbtn="appr"]'): await tap(pg, '[data-tdytabbtn="appr"]', 900)
        ok = False
        if await visible(pg, card + ' [data-tdverb]'):
            await tap(pg, card + ' [data-tdverb]', 1200)
            if await visible(pg, '#mbm-ok'): await tap(pg, '#mbm-ok', 900)
            ok = await pg.evaluate(f"() => (DB.time.find(t => t.id === '{E['id']}') || {{}}).status") == 'approved'
        step('the PM approves Alberto\'s day on his Today', ok, '')
        await sign_in(pg, 'u_angel')
        J2 = await pg.evaluate(JOB)
        step('approval raises the posted labor by exactly his hours times his loaded rate', abs(J2['lab'] - J1['lab'] - want_nl) < 0.015,
             f"labor {J1['lab']} -> {J2['lab']} (+{round(J2['lab'] - J1['lab'], 2)}); {E['h']} h x {round(E['rate'], 4)} x true-up {E['tu']} = {want_nl}")
        step('approval raises the posted hours by his hours', abs(J2['h'] - J1['h'] - E['h']) < 0.005, f"hours {J1['h']} -> {J2['h']}")
        step('approval takes his hours out of not approved', abs(J1['nh'] - J2['nh'] - E['h']) < 0.005, f"{J1['nh']} -> {J2['nh']}")
        a = await ask(pg, 'how much did labor cost on 121 State')
        step('a foreman asking Ask about labor cost sees no dollar amount', '$' not in a, a[:160])

        # ---- 3. a rejected day is in neither figure (the owner rejects Alex's 9/3 on Time)
        await pg.set_viewport_size(DESKTOP)
        await sign_in(pg, 'u_owner')
        await pg.evaluate("() => { view = 'time'; render(); }")
        await pg.wait_for_timeout(600)
        rej = await pg.evaluate("() => { const t = DB.time.find(t => t.id === 'te9'); return {st: t.status, h: hoursOf(t), clock: hoursClock(t)}; }")
        try:
            await pg.locator('[data-edit="time:te9"]').first.click(timeout=5000)
            await pg.wait_for_timeout(500)
            await pg.locator('[data-tact="reject"]').first.click(timeout=5000)
            await pg.wait_for_timeout(600)
            # Reject asks for the reason (it goes to the crew member)
            await pg.locator('#mbm [data-f="why"]').first.fill('Not on site that day: the 4.2 km clock-in')
            await pg.locator('#mbm-ok').first.click(timeout=5000)
            await pg.wait_for_timeout(600)
        except Exception as e:
            step('the owner rejects Alex\'s day on Time', False, f'{type(e).__name__}: {str(e)[:120]}')
        st = await pg.evaluate("() => DB.time.find(t => t.id === 'te9').status")
        step('the owner rejects Alex\'s day on Time', st == 'rejected', f'status {rej["st"]} -> {st}')
        J3 = await pg.evaluate(JOB)
        step('a rejected day is not in the posted labor', abs(J3['lab'] - J2['lab']) < 0.005, f"{J2['lab']} -> {J3['lab']}")
        step('a rejected day is not in the hours not approved', abs(J2['nh'] - J3['nh'] - rej['clock']) < 0.005, f"{J2['nh']} -> {J3['nh']} (his day {rej['clock']} h)")
        print('after the walk:', J3)

        # ---- 4. one number on every screen that shows the job's labor
        await pg.evaluate("() => { jpOpenJob('p121', 'costs'); }")
        await pg.wait_for_timeout(600)
        bud = await pg.evaluate("() => { const e = document.getElementById('jp-labor'); return e ? e.innerText : ''; }")
        step('the job\'s Budget shows the posted labor and hours', J3['money'] in bud and f"{round(J3['h'], 1):g} h approved" in bud, bud)
        step('the job\'s Budget shows the hours not approved, the same words', J3['text'] in bud, f'"{bud}" lacks "{J3["text"]}"')
        await pg.evaluate("() => { view = 'reports'; repTab = 'profit'; repProj = 'p121'; render(); }")
        await pg.wait_for_timeout(800)
        rp = await pg.evaluate("() => document.body.innerText")
        m = re.search(r'Actual to date[^\n]*\n?[^\n]*labor (\$[\d,]+)([^\n]*)', rp)
        step('Reports > Project shows the posted labor', bool(m) and m.group(1) == J3['money'], m.group(0)[:160] if m else 'no "labor $" under Actual to date')
        step('Reports > Project shows the hours not approved, the same words', bool(m) and J3['text'] in m.group(2), m.group(2)[:120] if m else '')
        await pg.evaluate("() => { view = 'reports'; repTab = 'pack'; render(); }")
        await pg.wait_for_timeout(1200)
        pk = await pg.evaluate("() => { const r = [...document.querySelectorAll('tr')].find(t => /^121 State Street/.test(t.innerText) && /%/.test(t.innerText) && t.closest('table') && /Hours \\(month\\)/i.test(t.closest('table').innerText)); return r ? r.innerText : ''; }")
        Jm = await pg.evaluate("() => { const J = jobFin(DB.projects.find(p => p.id === 'p121'), [today().slice(0, 8) + '01', today()]); return {money: money(J.laborCost), text: typeof laborNotApprovedText === 'function' ? laborNotApprovedText(J.hoursNotApproved, J.laborNotApproved) : '(no not-approved figure)'}; }")
        step('the monthly Pack\'s labor table shows the month\'s posted labor', Jm['money'] in pk, f'"{pk[:140]}" vs {Jm["money"]}')
        step('the monthly Pack\'s labor table shows the month\'s hours not approved', Jm['text'] in pk, f'"{pk[:160]}" vs "{Jm["text"]}"')
        cr = await pg.evaluate("() => { const d = document.createElement('div'); d.innerHTML = ptCrew(); const r = [...d.querySelectorAll('tr')].find(t => /121 State/.test(t.innerText)); const w = d.querySelector('[data-labwait=\"p121\"]'); return {row: r ? r.innerText : '', wait: w ? w.innerText : ''}; }")
        step('Crew Hours vs Plan shows the posted labor to date and the hours not approved', J3['money'] in cr['row'] and cr['wait'] == J3['text'], str(cr)[:200])
        a1 = await ask(pg, 'what is the labor on 121 State')
        step('Ask, labor on the job: the posted figure and the hours not approved', J3['money'] in a1 and J3['text'] in a1, a1[:240])
        a2 = await ask(pg, 'how much did labor cost on 121 State')
        step('Ask, labor cost on the job: the posted figure and the hours not approved', a2.startswith(J3['money']) and J3['text'] in a2, a2[:240])
        a3 = await ask(pg, 'what is the cost to date on 121 State')
        step('Ask, cost on the job: the labor in it is the posted figure', f"labor {J3['money']}" in a3 and J3['text'] in a3, a3[:300])

        # ---- 6. the ties that include labor
        jc = await pg.evaluate("() => { const C = rpJobCost(DB.projects.find(p => p.id === 'p121')); return {parts: C.partsDiff, codes: C.codeDiff, rebill: C.rebill, labor: C.parts.find(x => x.id === 'labor').amt}; }")
        step('the job\'s cost is its parts, labor the posted figure', abs(jc['parts'] - jc['rebill']) < 0.02 or abs(jc['parts']) < 0.02, str(jc))
        step('the job\'s cost codes add up to its cost', abs(jc['codes']) < 0.05, str(jc))
        step('the job report\'s labor part is the posted figure', abs(jc['labor'] - J3['lab']) < 0.005, str(jc))
        T1 = await ties(pg)
        held = {t['id'] for t in T0 if t['ok']}
        broke = [t for t in T1 if t['id'] in held and not t['ok']]
        step('every report tie that held before the walk still holds', not broke, str(broke)[:240])

        # ---- 7. the month-end close refuses while hours worked in the month are not approved (Alan, 12-17)
        await pg.evaluate("() => { signIn('u_owner'); render(); }")
        ym = await pg.evaluate("() => fin2CloseYm()")
        B0 = await pg.evaluate("ym => fin2CloseBlockers(ym).filter(b => /not approved/.test(b.why)).map(b => b.why)", ym)
        step('before: no hours wait in the month the close would run', ym == '2026-08' and not B0, f'{ym} {B0}')
        W = await pg.evaluate("""() => { const src = DB.time.find(t => t.empId === 'em2' && t.out) || DB.time.find(t => t.out);
          const mk = (id, st, h) => Object.assign({}, src, { id, date: '2026-08-20', forDate: '', in: '2026-08-20T12:00:00.000Z', out: new Date(Date.parse('2026-08-20T12:00:00.000Z') + h * 36e5).toISOString(), breakMin: 0, pauses: [], status: st, fmOk: null, approvedBy: '', projectId: 'p121', moves: [] });
          DB.time.push(mk('tclose1', 'submitted', 8), mk('tclose2', 'rejected', 5)); save(); render();
          const S = laborSplit([DB.time.find(t => t.id === 'tclose1')]);
          return { text: laborNotApprovedText(S.hoursNotApproved, S.laborNotApproved), h: S.hoursNotApproved, cost: S.laborNotApproved,
            job: laborNotApprovedText(jobFin(DB.projects.find(p => p.id === 'p121')).hoursNotApproved, 1).split(',')[0] }; }""")
        B1 = await pg.evaluate("ym => fin2CloseBlockers(ym).filter(b => /not approved/.test(b.why)).map(b => ({ why: b.why, go: (b.go || {}).view }))", ym)
        step('hours worked in the month and not approved stop the close, in hours and dollars, the rejected entry not counted',
             len(B1) == 1 and B1[0]['why'].startswith('1 time entry worked in August 2026 is not approved') and W['text'] in B1[0]['why'] and W['h'] == 8 and W['cost'] > 0 and B1[0]['go'] == 'time', f'{B1} {W}')
        step('the reason says what closing over them would do', len(B1) == 1 and 'understated' in B1[0]['why'], str(B1)[:200])
        pgx = await pg.evaluate("() => { const d = document.createElement('div'); d.innerHTML = fin2ClosePageHtml(); return ((d.querySelector('.fin2-block') || {}).innerText || (d.querySelector('.fin2-block') || {}).textContent || ''); }")
        step('the Close page shows it with the other things that stop the locks', W['text'] in pgx and 'not approved' in pgx, pgx[:300])
        row = await pg.evaluate("ym => closeChecklist(ym).filter(i => /Time entries not approved/.test(i.label)).map(i => [i.n, i.ok])", ym)
        step('the checklist row counts the same entries', row == [[1, False]], str(row))
        r = await pg.evaluate("ym => { const keep = fin2CloseBlockers; let r; try { const mine = keep(ym).filter(b => /not approved/.test(b.why)); fin2CloseBlockers = () => mine; r = fin2RunClose(ym, 'closing with the hours still open'); } finally { fin2CloseBlockers = keep; } return { ok: !!(r && r.ok), why: (r && r.why) || '', locked: lockedThrough() }; }", ym)
        step('Run the Close refuses on them even with a reason, and locks nothing', not r['ok'] and 'not approved' in r['why'] and not r['locked'], str(r)[:300])
        await pg.evaluate("() => { const e = DB.time.find(t => t.id === 'tclose1'); e.status = 'approved'; e.approvedBy = 'Alan'; save(); render(); }")
        B2 = await pg.evaluate("ym => fin2CloseBlockers(ym).filter(b => /not approved/.test(b.why)).length", ym)
        step('once they are approved the close is no longer stopped by hours', B2 == 0, str(B2))
        await b.close()
    step('no page errors', not errs, ' | '.join(errs[:3])[:300])
    return C.done()


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
