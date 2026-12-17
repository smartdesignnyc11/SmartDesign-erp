"""What the PM does with a phase report from the field (Running Late, Report Done).

The foreman sends each report from the field app's phase page, on the phone. The PM then handles it on the main
platform, on the desktop and on the phone: a report is not a question, so its button is Mark Done or Move Dates, the
schedule line changes through that button, and the report closes when the line changes (by the button or anywhere else).
The foreman reads what the PM did on the phase. Run: tests/slot.sh python3 phase_report_test.py"""
import asyncio, sys
from playwright.async_api import async_playwright
from harness import open_app, sign_in, Checks, http_url

PID = 'p121'
RAISE = "(t, k) => { const r = DB.field.raises.filter((x) => x.projectId === 'p121' && x.taskId === t && x.type === k).pop(); return r ? { id: r.id, status: r.status, answer: r.answer || '', by: r.answeredBy || '', to: r.to } : null; }"
TASK = "(t) => { const x = DB.projects.find((p) => p.id === 'p121').tasks.find((y) => y.id === t); return { status: x.status, start: x.start, end: x.end, actualEnd: x.actualEnd || '', hist: (x.history || []).length, last: (x.history || []).slice(-1)[0] || null }; }"
QUEUE = "() => mApprovals().filter((x) => 'raise' === x.kind).map((x) => x.id)"


async def tap(pg, sel):
    try:
        await pg.locator(sel).first.tap(timeout=4000)
    except Exception:
        return False
    await pg.wait_for_timeout(300)
    return True


async def click(pg, sel):
    try:
        await pg.locator(sel).first.click(timeout=4000)
    except Exception:
        return False
    await pg.wait_for_timeout(300)
    return True


async def fill(pg, sel, text):
    try:
        await pg.fill(sel, text, timeout=3000)
    except Exception:
        return False
    return True


async def report(pg, phase, kind, note):
    """The foreman, in the field app: the job's Schedule, the phase, the report sheet, a note, Send."""
    await pg.evaluate("(pid) => fpOpen(pid, 'sched')", PID)
    await pg.wait_for_timeout(250)
    ok = await tap(pg, f'#fa-page [data-fp-row="{phase}"]')
    ok = await tap(pg, f'#fa-page [data-fp-{kind}]') and ok
    await pg.fill('#fp-note', note)
    ok = await tap(pg, '#fp-sheet [data-fp-send]') and ok
    return ok


async def as_pm(pg, phone):
    await pg.set_viewport_size({'width': 390, 'height': 844} if phone else {'width': 1440, 'height': 900})
    await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} 'function' == typeof faLeave && faLeave(); signIn('u_alan'); render(); }")
    await pg.wait_for_timeout(250)


async def as_foreman(pg):
    # the way back in is the link (Use the Full Platform holds until then): save, open the link again, sign in.
    # The walk reloads, so it runs over the harness's local web server, as the hosted app is opened (http_url)
    await pg.set_viewport_size({'width': 390, 'height': 844})
    await pg.evaluate("async () => { await saveNow(); }")
    await pg.goto(http_url() + '?field=1')
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
    await sign_in(pg, 'u_angel')
    await pg.wait_for_timeout(300)


ROW = """(id) => { const el = document.querySelector('.view.on .m-appr[data-mk="raise"][data-mid="' + id + '"], .view.on .td2-row[data-kind="raise"][data-id="' + id + '"]');
  return el ? { where: el.classList.contains('m-appr') ? 'approvals' : 'today', btn: [el.dataset.verb || ((el.querySelector('.m-appr-a button') || {}).innerText || '').trim()] } : null; }"""
BTN = '.view.on .m-appr[data-mid="{0}"] .m-appr-a button, .view.on .td2-row[data-kind="raise"][data-id="{0}"] .td-verb'


async def approvals(pg):
    """Where the PM's site questions wait: Approvals, Site Questions; on a screen that folds Approvals into Today, Today."""
    await pg.evaluate("() => { window.mApprKind = 'raise'; view = 'mapprove'; render(); }")
    await pg.wait_for_timeout(300)


async def row(pg, rid):
    return await pg.evaluate(ROW, rid)


async def dialog(pg):
    return await pg.evaluate("() => { const m = document.getElementById('mbm'); return m ? { title: (m.querySelector('.mbm-hd h3') || {}).innerText || '', body: (m.querySelector('.mbm-bd') || {}).innerText || '', ok: (m.querySelector('#mbm-ok') || {}).innerText || '', alt: (m.querySelector('#mbm-alt') || {}).innerText || '', blue: m.querySelectorAll('.btn.primary').length, co: !!m.querySelector('[data-jobnew]'), wide: m.querySelector('.mbm-box').getBoundingClientRect().right > innerWidth + 1 } : null; }")


async def toast_text(pg):
    return await pg.evaluate("() => [...document.querySelectorAll('.toast')].map((t) => t.innerText).join(' | ')")


async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.goto(http_url() + '?field=1')
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)

        # ---- the foreman sends four reports from the phase page
        await sign_in(pg, 'u_angel')
        await tap(pg, '#fa-bar [data-fa-tab="projects"]')
        await tap(pg, f'#fa-projects [data-fa-job="{PID}"]')
        sent = [await report(pg, 'frame', 'done', 'Third floor framed and blocked, ready for rough'),
                await report(pg, 'rest', 'late', 'Plaster repair found behind the stair, three more days'),
                await report(pg, 'win', 'late', 'Two sashes came back wrong, waiting on the shop'),
                await report(pg, 'millpk', 'done', 'Parlor kitchen and laundry are in')]
        R = {}
        for t, kind in [('frame', 'done'), ('rest', 'late'), ('win', 'late'), ('millpk', 'done')]:
            R[t] = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", [t, kind])
        c.ok(all(sent) and all(R.values()), f'foreman: four reports sent from the phase page ({sent}, {R})')
        N = await pg.evaluate("() => { setCurrent('p121'); const P = DB.projects.find((p) => p.id === 'p121'); return ['frame', 'rest', 'win', 'millpk'].map((id) => fTaskNeeds(P.tasks.find((t) => t.id === id)).filter((n) => 'raise' === n.k && /Running late|Done:/.test(n.t)).length); }")
        c.ok(N == [0, 0, 0, 0], f'foreman: a phase he reported does not read as held by the PM on his lookahead ({N})')

        # ---- the PM on the desktop: Report Done
        await as_pm(pg, False)
        q0 = await pg.evaluate(QUEUE)
        c.ok(all(R[k]['id'] in q0 for k in R), f'PM: the four reports are in Approvals, Site Questions ({len(q0)} rows)')
        await approvals(pg)
        r = await row(pg, R['frame']['id'])
        c.ok(r and r['btn'][:1] == ['Mark Done'], f'PM desktop: a Report Done row offers Mark Done, not Answer ({r})')
        r2 = await row(pg, R['rest']['id'])
        c.ok(r2 and r2['btn'][:1] == ['Move Dates'], f'PM desktop: a Running Late row offers Move Dates, not Answer ({r2})')
        r3 = await row(pg, 'fr4')
        c.ok(r3 and r3['btn'][:1] == ['Answer'], f'PM desktop: a real question still offers Answer ({r3})')
        # the same word on the Field page's card and on the job page, and no change-order button beside a report
        await pg.evaluate("() => { setCurrent('p121'); view = 'field'; render(); }")
        await pg.wait_for_timeout(300)
        F = await pg.evaluate("(ids) => ids.map((id) => { const b = document.querySelector('.view.on #f-office [data-fans=\"' + id + '\"]'); return b ? b.innerText.trim() + (b.parentElement.querySelector('[data-jobnew]') ? ' +CO' : '') : null; })", [R['frame']['id'], R['rest']['id'], 'fr4'])
        c.ok(F[0] == 'Mark Done' and F[1] == 'Move Dates' and (F[2] or '').startswith('Answer'), f'PM desktop: the Field page\'s card uses the same words, with no change-order button on a report ({F})')
        await pg.evaluate("() => jpOpenJob('p121')")
        await pg.wait_for_timeout(300)
        J = await pg.evaluate("(ids) => ids.map((id) => ((document.querySelector('.view.on [data-jsans=\"' + id + '\"]') || {}).innerText || '').trim())", [R['frame']['id'], R['rest']['id']])
        c.ok(all(x in ('', 'Mark Done', 'Move Dates') for x in J) and 'Answer' not in J, f'PM desktop: the job page does not call a report a question to answer ({J})')
        await approvals(pg)
        await click(pg, BTN.format(R['frame']['id']))
        d = await dialog(pg)
        c.ok(d and 'Report Done' in d['title'] and 'Framing' in d['title'] and d['ok'] == 'Mark Done' and d['alt'] == 'Not Done Yet' and d['blue'] == 1 and not d['co'],
             f'PM desktop: Mark Done opens the report on its phase, one blue button, no change-order button ({d})')
        c.ok(d and 'Angel' in d['body'] and 'ready for rough' in d['body'], f'PM desktop: the report shows who sent it and what he wrote ({(d or {}).get("body", "")[:120]!r})')
        # Not Done Yet needs a reason
        await click(pg, '#mbm #mbm-alt')
        st = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", ['frame', 'done'])
        c.ok(st['status'] != 'answered' and await pg.evaluate("() => !!document.getElementById('mbm')"), f'PM desktop: Not Done Yet with no reason is refused ({st["status"]})')
        await click(pg, '#mbm #mbm-ok')
        t = await pg.evaluate(TASK, 'frame')
        st = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", ['frame', 'done'])
        tt = await toast_text(pg)
        c.ok(t['status'] == 'done' and t['actualEnd'] == '2026-09-03', f'PM desktop: Mark Done marks the schedule line done on the app\'s day ({t})')
        c.ok(st['status'] == 'answered' and st['by'] == 'Alan' and 'done' in st['answer'].lower(), f'PM desktop: the report is closed with what the PM did ({st})')
        c.ok('Framing' in tt and 'Open' in tt, f'PM desktop: a toast says what happened, with Open ({tt[:100]!r})')
        q1 = await pg.evaluate(QUEUE)
        c.ok(R['frame']['id'] not in q1 and len(q1) == len(q0) - 1, f'PM desktop: the report leaves the queue; the count drops by one ({len(q0)} to {len(q1)})')

        # ---- the report closes when the line changes anywhere else
        await pg.evaluate("() => { setCurrent('p121'); const P = DB.projects.find((p) => p.id === 'p121'); prgSet(P, P.tasks.find((t) => t.id === 'millpk'), { pct: 100, note: 'walked it' }); save(); render(); }")
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", ['millpk', 'done'])
        q2 = await pg.evaluate(QUEUE)
        c.ok(st['status'] == 'answered' and R['millpk']['id'] not in q2, f'PM desktop: a Report Done closes when the line is marked done from the progress sheet ({st})')

        # ---- the PM on the phone: Running Late
        await as_pm(pg, True)
        await approvals(pg)
        r = await row(pg, R['rest']['id'])
        c.ok(r and r['btn'][:1] == ['Move Dates'], f'PM phone: a Running Late row offers Move Dates ({r})')
        await tap(pg, BTN.format(R['rest']['id']))
        d = await dialog(pg)
        c.ok(d and 'Running Late' in d['title'] and 'Restoration' in d['title'] and d['ok'] == 'Move Dates' and d['alt'] == 'Keep the Dates' and d['blue'] == 1 and not d['wide'],
             f'PM phone: Move Dates opens the report on its phase and fits the phone ({d})')
        c.ok(d and 'three more days' in d['body'], f'PM phone: the dialog shows what is holding it up ({(d or {}).get("body", "")[:120]!r})')
        was = await pg.evaluate(TASK, 'rest')
        end0 = await pg.evaluate("() => (document.querySelector('#mbm [data-f=\"end\"]') || {}).value || ''")
        c.ok(end0 == was['end'], f'PM phone: the new end date starts at the line\'s end, nothing to type to see it ({end0} / {was["end"]})')
        await tap(pg, '#mbm #mbm-ok')
        same = await pg.evaluate(TASK, 'rest')
        c.ok(same['end'] == was['end'] and await pg.evaluate("() => !!document.getElementById('mbm')"), f'PM phone: Move Dates with the same date is refused ({same["end"]})')
        await fill(pg, '#mbm [data-f="end"]', '2026-09-22')
        await tap(pg, '#mbm #mbm-ok')
        now = await pg.evaluate(TASK, 'rest')
        st = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", ['rest', 'late'])
        tt = await toast_text(pg)
        c.ok(now['end'] == '2026-09-22' and now['hist'] == was['hist'] + 1 and 'Plaster' in ((now['last'] or {}).get('reason') or ''),
             f'PM phone: Move Dates moves the line\'s end and the schedule history says why ({now})')
        c.ok(st['status'] == 'answered' and '9/22' in st['answer'] and st['by'] == 'Alan', f'PM phone: the report is closed with the new date ({st})')
        c.ok('Restoration' in tt and 'Open' in tt, f'PM phone: a toast says what happened, with Open ({tt[:100]!r})')
        # Keep the Dates needs a reason, and changes nothing on the schedule
        await approvals(pg)
        await tap(pg, BTN.format(R['win']['id']))
        w0 = await pg.evaluate(TASK, 'win')
        await tap(pg, '#mbm #mbm-alt')
        st = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", ['win', 'late'])
        c.ok(st['status'] != 'answered', f'PM phone: Keep the Dates with no reason is refused ({st["status"]})')
        await fill(pg, '#mbm [data-f="a"]', 'The shop delivers Friday; the float covers it')
        await tap(pg, '#mbm #mbm-alt')
        w1 = await pg.evaluate(TASK, 'win')
        st = await pg.evaluate("([t, k]) => (" + RAISE + ")(t, k)", ['win', 'late'])
        c.ok(st['status'] == 'answered' and 'float' in st['answer'] and w1['end'] == w0['end'] and w1['hist'] == w0['hist'], f'PM phone: Keep the Dates answers the foreman and leaves the schedule alone ({st}, {w1["end"]})')
        wide = await pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1")
        c.ok(not wide, 'PM phone: Approvals does not scroll sideways')

        # ---- the foreman reads what the PM did, on the phase
        await as_foreman(pg)
        await pg.evaluate("(pid) => fpOpen(pid, 'sched')", PID)
        await pg.wait_for_timeout(250)
        await tap(pg, '#fa-page [data-fp-row="win"]')
        rep = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-reported]')].map((r) => r.innerText).join(' | ')")
        c.ok('float' in rep and 'Answered' in rep, f'foreman: the phase shows the PM\'s answer ({rep[:140]!r})')
        c.ok(not errs, f'no page errors ({errs[:2]})')
        await b.close()
    return c.done()

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
