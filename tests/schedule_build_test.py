"""The schedule from the signed contract (Alan's yes, 12-20; docs/PLAN.md, src/schedbuild.js), walked as the PM on the
desktop and on the phone, from a job with a signed contract and no task.

The failing step it was written against: cycle walk J9. A job with a contract, a schedule of values and an approved
change order had 0 tasks and no screen built any, so the foreman's measure had nowhere to land and nothing was ready to
bill.

The contract is put on the job by script, the way conversion does it (docAction approveconvert on an approved
estimate): six lines, one of each kind the rule names (a labor and material split, no split, an hours budget, a
supply-only line, a second split, an Excluded line). Everything after that is a tap or a read of the screen. The app's
own calendar (nextWork, addWork) is read only to know what dates the sheet must show. Invented data only.

    python3 build.py && cd tests && ./slot.sh python3 schedule_build_test.py
"""
import asyncio, sys
from harness import async_playwright, open_app, sign_in, go, Checks

SETUP = """async () => { const c = blankClient('Wren Okafor'); DB.clients.push(c);
  const p = blankProject('88 Garnet Street', '88 Garnet Street, Brooklyn', '2026-09-09', ''); p.clientId = c.id; p.tasks = []; p.materials = []; DB.projects.push(p);   // a job with no schedule yet (cycle walk J9's 214 Lincoln)
  const d = newDoc(c, 'estimate', { fields: { title: '88 Garnet Street renovation', projectId: p.id } });
  d.status = 'approved'; d.template = 'construction';
  d.lines = [
    { id: 'L1', num: 1, item: 'Demolition & disposal', qty: 1, unit: 'ls', rate: 12000, cost: 8000, costLabor: 6000, costMaterial: 2000, code: '02' },
    { id: 'L2', num: 2, item: 'Framing & rough carpentry', qty: 1, unit: 'ls', rate: 20000, cost: 14000, code: '03' },
    { id: 'L3', num: 3, item: 'Plumbing rough & finish', qty: 1, unit: 'ls', rate: 18000, cost: 12000, hoursBudget: 64, code: '05' },
    { id: 'L4', num: 4, item: 'Plumbing fixtures (supply)', qty: 1, unit: 'ls', rate: 9000, cost: 7000, cat: 'reimbursable', code: '05' },
    { id: 'L5', num: 5, item: 'Tile & waterproofing', qty: 1, unit: 'ls', rate: 15000, cost: 10000, costLabor: 3520, costMaterial: 6480, code: '08' },
    { id: 'L6', num: 6, item: 'Roof deck', excluded: true, qty: 1, unit: 'ls', rate: 0, code: '04' },
  ];
  await docAction(c, d, 'approveconvert');
  const E = (DB.employees || []).filter(e => e.active !== false && +e.rate > 0), rate = E.reduce((a, e) => a + +e.rate * (1 + (+e.burden || 0) / 100), 0) / E.length;
  return { cid: c.id, pid: p.id, did: d.id, sov: (c.sov || []).filter(v => v.source === 'Contract').length, tasks: p.tasks.length, contract: c.contract,
    d1: Math.max(1, Math.ceil(6000 / (16 * rate))), d5: Math.max(1, Math.ceil(3520 / (16 * rate))) } }"""

# the dates a run of tasks must show: each starts the working day after the one before ends (the app's calendar)
CHAIN = """([start, days]) => { let s = nextWork(start); return days.map(n => { const a = s, b = addWork(a, n - 1); s = addWork(b, 1); return [a, b, fmt(a) + ' to ' + fmt(b)]; }) }"""

SHEET = """() => { const m = document.getElementById('mbm'); if (!m) return null;
  const rows = [...m.querySelectorAll('[data-sb-row]')].map(r => ({ key: r.dataset.sbRow.split(':').pop(), name: r.querySelector('.sb-n').innerText.trim(), when: r.querySelector('[data-sb-when]').innerText.trim(),
    days: +r.querySelector('[data-sb-days]').value, from: r.querySelector('[data-sb-from]').innerText.trim(), mats: [...r.querySelectorAll('[data-sb-mat]')].map(x => x.dataset.sbMat.split(':').pop()) }));
  const up = m.querySelector('[data-sb-up]:not([disabled])'), dn = up && up.parentElement.querySelector('[data-sb-down]'), a = up && up.getBoundingClientRect(), b = dn && dn.getBoundingClientRect();
  const ok = m.querySelector('#mbm-ok'), o = ok.getBoundingClientRect();
  return { title: m.querySelector('h3').innerText.trim(), rows, text: m.innerText, start: (m.querySelector('[data-sb-start]') || {}).value || '', sum: (m.querySelector('[data-sb-sum]') || {}).innerText || '',
    gap: a && b ? Math.round(b.left - a.right) : -1, btnH: a ? Math.round(a.height) : 0, ok: ok.innerText.trim(), okSeen: o.height > 0 && o.bottom <= innerHeight + 1 && o.top >= 0,
    blue: [...m.querySelectorAll('.btn.primary')].filter(x => x.getClientRects().length).map(x => x.innerText.trim()), side: document.documentElement.scrollWidth - innerWidth,
    boxSide: (() => { const x = m.querySelector('.mbm-box'); return x ? x.scrollWidth - x.clientWidth : 0 })() } }"""

PAGE = """() => { const b = document.getElementById('sb-banner'); return { banner: b ? b.innerText.replace(/\\n+/g, ' ') : '', open: !!(b && b.querySelector('[data-sb-open]')), orph: b && b.querySelector('[data-sb-orph]') ? b.querySelector('[data-sb-orph]').innerText : '',
  blue: [...document.querySelectorAll('#v-sched .btn.primary')].filter(x => x.getClientRects().length).map(x => x.innerText.trim()), side: document.documentElement.scrollWidth - innerWidth } }"""

TASKS = """(pid) => { const p = DB.projects.find(x => x.id === pid); return (p.tasks || []).slice().sort((a, b) => a.start.localeCompare(b.start)).map(t => ({ id: t.id, name: t.name, ref: (t.lineRef || '').split(':').pop(), full: t.lineRef || '', co: t.coId || '',
  start: t.start, end: t.end, deps: t.deps, mats: (t.matLines || []).map(k => k.split(':').pop()), status: t.status, trade: t.trade, notes: t.notes || '', pct: t.pct || 0 })) }"""


async def tap(pg, sel):
    el = pg.locator(sel).first
    await el.scroll_into_view_if_needed()
    await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = 'none'))")
    await el.click()
    await pg.wait_for_timeout(350)


async def set_field(pg, sel, value):
    el = pg.locator(sel).first
    await el.scroll_into_view_if_needed()
    await el.fill(str(value))
    await el.dispatch_event('change')
    await pg.wait_for_timeout(300)


async def open_sched(pg, pid):
    await pg.evaluate("pid => { setCurrent(pid); }", pid)
    await go(pg, 'sched')
    await pg.wait_for_timeout(300)


async def walk(c, p, phone):
    tag = 'phone' if phone else 'desktop'
    b, pg, errs = await open_app(p, phone)
    await sign_in(pg, 'u_alan')
    J = await pg.evaluate(SETUP)
    pid, did = J['pid'], J['did']
    key = lambda l: f'estimate:{did}:{l}'
    c.ok(J['sov'] == 5 and J['tasks'] == 0 and J['contract'] > 0, f'{tag}: the job is signed (5 priced lines on the schedule of values) and has no task ({J["sov"]}, {J["tasks"]})')

    # ---- the Schedule page says so, and Build the Schedule is the one blue button
    await open_sched(pg, pid)
    P = await pg.evaluate(PAGE)
    c.ok('4 contract lines have no task' in P['banner'] and 'ready to bill' in P['banner'], f'{tag}: the Schedule says 4 contract lines have no task and why it matters ({P["banner"][:110]!r})')
    c.ok(P['open'] and P['blue'] == ['Build the Schedule'], f'{tag}: Build the Schedule is the one blue button ({P["blue"]})')
    c.ok(P['side'] <= 0, f'{tag}: the Schedule with the banner does not scroll sideways ({P["side"]})')

    # ---- the PM's Today and the job's At Risk carry the same row
    rows = await pg.evaluate("pid => (CATCH.find(x => x.name === 'noSchedule').rows() || []).filter(r => r.key === 'nosched:' + pid).map(r => [r.what, r.verb, r.sub])", pid)
    c.ok(len(rows) == 1 and rows[0][1] == 'Build the Schedule' and '4 contract lines have no task' in rows[0][2], f'{tag}: one caught row for the job, Build the Schedule ({rows and rows[0][:2]})')
    await go(pg, 'home'); await pg.wait_for_timeout(400)
    t = await pg.evaluate("() => (document.querySelector('.view.on') || { innerText: '' }).innerText")
    c.ok('88 Garnet Street: no schedule from the contract' in t and 'Build the Schedule' in t, f'{tag}: the PM\'s Today has the row with its button ({[l for l in t.splitlines() if "Garnet" in l][:2]})')
    # it is today's (the contract was signed today), ranked by the Standard's schedule principle: on the first screen,
    # not behind "N more"
    r = await pg.evaluate("() => { const T = td2Model(), x = T.rows.find(x => x.it.kind === 'tdyCatch' && x.it.det === 'noSchedule'); return x ? { sec: x.sec, due: x.due, shown: T.shown.includes(x), p: standardRank(x.it).t } : null }")
    day = await pg.evaluate("() => today()")
    c.ok(bool(r) and r['sec'] == 'now' and r['due'] == day and r['shown'] and r['p'] == 6, f'{tag}: it is due the day the contract was signed, under the schedule principle, on the first screen ({r})')
    risk = await pg.evaluate("pid => { setCurrent(pid); return jpRisks().filter(a => a.go[0] === 'sched').map(a => a.t) }", pid)
    c.ok(len(risk) == 1 and 'No schedule from the contract' in risk[0], f'{tag}: the job\'s At Risk carries it ({risk})')

    # ---- the sheet: every labor line in order, the supply line under the task that uses it, nothing made yet
    await open_sched(pg, pid)
    await tap(pg, '#sb-banner [data-sb-open]')
    S = await pg.evaluate(SHEET)
    c.ok(S and S['title'] == 'Build the Schedule' and S['ok'] == 'Approve the Schedule', f'{tag}: the sheet is Build the Schedule, its button Approve the Schedule ({S and (S["title"], S["ok"])})')
    c.ok([r['key'] for r in S['rows']] == ['L1', 'L2', 'L3', 'L5'], f'{tag}: one task per line that carries labor, in line order ({[r["key"] for r in S["rows"]]})')
    c.ok('Roof deck' not in S['text'], f'{tag}: the Excluded line gets no task')
    c.ok(S['rows'][2]['mats'] == ['L4'] and all(not r['mats'] for i, r in enumerate(S['rows']) if i != 2) and 'Plumbing fixtures (supply)' in S['text'],
         f'{tag}: the supply-only line is a material under the plumbing task, not a task ({[r["mats"] for r in S["rows"]]})')
    c.ok([r['days'] for r in S['rows']] == [J['d1'], 5, 4, J['d5']], f'{tag}: days from the labor budget, 5 where the line has none, the hours budget ({[r["days"] for r in S["rows"]]} against {[J["d1"], 5, 4, J["d5"]]})')
    c.ok('Set the Days' in S['rows'][1]['from'] and 'placeholder' in S['rows'][1]['from'], f'{tag}: the line with no labor budget is marked Set the Days, said as a placeholder ({S["rows"][1]["from"][:70]!r})')
    c.ok('labor budget' in S['rows'][0]['from'] and 'hours' in S['rows'][2]['from'], f'{tag}: the others say what their days rest on ({S["rows"][0]["from"]!r}, {S["rows"][2]["from"]!r})')
    want = await pg.evaluate(CHAIN, ['2026-09-09', [r['days'] for r in S['rows']]])
    c.ok([r['when'] for r in S['rows']] == [w[2] for w in want], f'{tag}: each task starts the working day after the one before ends, from the job\'s start ({[r["when"] for r in S["rows"]]})')
    c.ok(len(await pg.evaluate(TASKS, pid)) == 0, f'{tag}: nothing is on the schedule before Approve')
    c.ok(S['blue'] == ['Approve the Schedule'], f'{tag}: one blue button in the sheet ({S["blue"]})')
    c.ok(S['side'] <= 0 and S['boxSide'] <= 0, f'{tag}: the sheet does not scroll sideways ({S["side"]}, {S["boxSide"]})')
    c.ok(S['gap'] >= 8 and S['btnH'] >= 40, f'{tag}: Move Up and Move Down are 8 px apart and 40 px tall ({S["gap"]}, {S["btnH"]})')
    c.ok('\u203a' not in S['text'] and '\u2192' not in S['text'] and '\u2713' not in S['text'], f'{tag}: no glyph stands in for an icon in the sheet')

    # ---- the start date moves everything; a task's days move what follows; the order changes
    await set_field(pg, '#mbm [data-sb-start]', '2026-09-14')
    S = await pg.evaluate(SHEET)
    want = await pg.evaluate(CHAIN, ['2026-09-14', [r['days'] for r in S['rows']]])
    c.ok([r['when'] for r in S['rows']] == [w[2] for w in want], f'{tag}: a new start date moves every task ({S["rows"][0]["when"]!r})')
    await set_field(pg, f'#mbm [data-sb-days="{key("L2")}"]', 8)
    S = await pg.evaluate(SHEET)
    want = await pg.evaluate(CHAIN, ['2026-09-14', [J['d1'], 8, 4, J['d5']]])
    c.ok(S['rows'][1]['days'] == 8 and [r['when'] for r in S['rows']] == [w[2] for w in want] and 'set by you' in S['rows'][1]['from'].lower(),
         f'{tag}: 8 days on framing moves the tasks after it, and the mark goes ({[r["when"] for r in S["rows"]][1:3]}, {S["rows"][1]["from"]!r})')
    await tap(pg, f'#mbm [data-sb-up="{key("L5")}"]')
    S = await pg.evaluate(SHEET)
    want = await pg.evaluate(CHAIN, ['2026-09-14', [J['d1'], 8, J['d5'], 4]])
    c.ok([r['key'] for r in S['rows']] == ['L1', 'L2', 'L5', 'L3'] and [r['when'] for r in S['rows']] == [w[2] for w in want] and S['rows'][3]['mats'] == ['L4'],
         f'{tag}: Move Up puts tile before plumbing, the dates follow, the fixtures stay under plumbing ({[r["key"] for r in S["rows"]]})')

    # ---- Approve
    await tap(pg, '#mbm #mbm-ok')
    T = await pg.evaluate(TASKS, pid)
    c.ok([t['ref'] for t in T] == ['L1', 'L2', 'L5', 'L3'] and [[t['start'], t['end']] for t in T] == [w[:2] for w in want],
         f'{tag}: Approve puts 4 tasks on the schedule, each tied to its line, on the dates shown ({[(t["ref"], t["start"]) for t in T]})')
    c.ok(all(t['full'] == key(t['ref']) for t in T) and [t['name'] for t in T][0] == 'Demolition & disposal', f'{tag}: the tie is the schedule of values\' own key, the name the line\'s')
    c.ok(T[0]['deps'] == [] and all(T[i]['deps'] == [T[i - 1]['id']] for i in range(1, 4)), f'{tag}: each task follows the one before it ({[len(t["deps"]) for t in T]})')
    c.ok(T[3]['mats'] == ['L4'] and [t['trade'] for t in T] == ['demo', 'frame', 'tile', 'plumb'], f'{tag}: the plumbing task carries the fixtures line; trades from the cost codes ({[t["trade"] for t in T]})')
    c.ok('placeholder' not in T[1]['notes'] and all(t['status'] == 'planned' for t in T), f'{tag}: the framing days were set, so no placeholder note; all planned')
    R = await pg.evaluate("""pid => { const p = DB.projects.find(x => x.id === pid), t = document.getElementById('toast');
      return { modal: !!document.getElementById('mbm'), toast: t ? t.innerText : '', link: !!(t && t.querySelector('a')), log: (p.log || []).map(l => l.msg).find(m => /Schedule approved from the contract/.test(m)) || '',
        audit: (DB.audit || []).filter(a => a.kind === 'schedule' && a.refId === pid).map(a => [a.action, a.who || a.by || '', a.note || '']).pop() || null, target: p.project.target,
        base: p.baseline ? [Object.keys(p.baseline.tasks || {}).length, p.baseline.why || ''] : null } }""", pid)
    c.ok(not R['modal'] and 'Schedule approved for 88 Garnet Street: 4 tasks' in R['toast'] and R['link'], f'{tag}: a toast says what happened, with Open ({R["toast"][:80]!r})')
    c.ok('by Alan' in R['log'] and '4 tasks' in R['log'], f'{tag}: the job\'s log says who approved it ({R["log"][:90]!r})')
    c.ok(R['audit'] and R['audit'][0] == 'approved-from-contract' and '4 tasks' in R['audit'][2], f'{tag}: the audit trail has the approval ({R["audit"]})')
    c.ok(R['base'] and R['base'][0] == 4 and 'schedule approved' in R['base'][1], f'{tag}: the baseline is the schedule that was approved, taken at approval ({R["base"]})')
    c.ok(R['target'] == T[3]['end'], f'{tag}: a job with no target finish takes the schedule\'s end ({R["target"]})')
    P = await pg.evaluate(PAGE)
    c.ok(not P['banner'] and P['blue'] == ['Add task'] or (not P['banner'] and len(P['blue']) == 1), f'{tag}: the banner is gone and Add Task is the blue button again ({P["banner"][:40]!r}, {P["blue"]})')

    # ---- what it feeds: the Buy Board's dates, and the measure
    B = await pg.evaluate("""([pid, k4, k5]) => { const L = buyList(pid); const f = k => { const r = L.find(x => x.key === k); return r ? [r.needBy, r.task ? r.task.name : '', r.kind] : null; }; return [f(k4), f(k5)] }""", [pid, key('L4'), key('L5')])
    c.ok(B[0] and B[0][0] == T[3]['start'] and B[0][1] == 'Plumbing rough & finish', f'{tag}: the Buy Board needs the fixtures the day plumbing starts ({B[0]})')
    c.ok(B[1] and B[1][0] == T[2]['start'], f'{tag}: and the tile the day the tile task starts ({B[1]})')
    M = await pg.evaluate("""([pid, k]) => { const p = DB.projects.find(x => x.id === pid), t = p.tasks.find(x => x.lineRef === k), m0 = pgTaskPctByRef(p, k);
      prgSet(p, t, { pct: 40, by: 'Angel', role: 'foreman', src: 'field' }); const m1 = pgTaskPctByRef(p, k); return [m0 && m0.n, m1 && m1.running, t.pct, t.status] }""", [pid, key('L1')])
    c.ok(M[0] == 1 and M[1] == 1 and M[2] == 40 and M[3] == 'in-progress', f'{tag}: the foreman\'s 40% on demolition lands on its line\'s task ({M})')

    # ---- asked again: nothing twice
    N = await pg.evaluate("pid => { const P = sbPlan(DB.projects.find(x => x.id === pid)); sbOpen(pid); return [P.missing, !!document.getElementById('mbm'), document.getElementById('toast').innerText] }", pid)
    c.ok(N[0] == 0 and not N[1] and 'every contract line' in N[2], f'{tag}: asked again, nothing is missing and no sheet opens ({N})')
    c.ok(len(await pg.evaluate(TASKS, pid)) == 4, f'{tag}: still 4 tasks')

    # ---- an approved change order gets its own task, and only that is proposed
    await pg.evaluate("""([cid, pid]) => { const c = DB.clients.find(x => x.id === cid); (c.changeOrders = c.changeOrders || []).push({ id: 'co_g1', type: 'co', number: 'CO-88-1', title: 'Sister the joists', status: 'approved', projectId: pid, days: 2, date: today(),
      lines: [{ id: 'c1', item: 'Sister joists', qty: 1, unit: 'ls', rate: 2400, cost: 1500, code: '03' }] }); render(); }""", [J['cid'], pid])
    await open_sched(pg, pid)
    P = await pg.evaluate(PAGE)
    c.ok('1 approved change order has no task' in P['banner'] and 'contract line' not in P['banner'].split('.')[0], f'{tag}: the banner names only the change order ({P["banner"][:80]!r})')
    await tap(pg, '#sb-banner [data-sb-open]')
    S = await pg.evaluate(SHEET)
    c.ok(len(S['rows']) == 1 and S['rows'][0]['name'] == 'CO-88-1 Sister the joists' and S['rows'][0]['days'] == 2 and 'change order' in S['rows'][0]['from'], f'{tag}: the sheet proposes the change order alone, 2 days ({S["rows"]})')
    await tap(pg, '#mbm #mbm-ok')
    T2 = await pg.evaluate(TASKS, pid)
    co = [t for t in T2 if t['co'] == 'co_g1']
    c.ok(len(T2) == 5 and len(co) == 1 and co[0]['start'] > T[3]['end'], f'{tag}: 5 tasks; the change order\'s is tied to it and starts after the contract work ({co and (co[0]["start"], T[3]["end"])})')

    # ---- who may not: the coordinator sees it and cannot build; the foreman and the client never see it
    await pg.evaluate("""([cid, pid]) => { const c = DB.clients.find(x => x.id === cid); c.changeOrders.push({ id: 'co_g2', type: 'co', number: 'CO-88-2', title: 'Add a hose bib', status: 'approved', projectId: pid, days: 1, date: today(), lines: [{ id: 'c2', item: 'Hose bib', qty: 1, unit: 'ea', rate: 600, cost: 350, code: '05' }] }); }""", [J['cid'], pid])
    for uid, sees in (('u_chen', True), ('u_angel', False), ('u_klein', False)):
        await sign_in(pg, uid)
        r = await pg.evaluate("""pid => { setCurrent(pid); view = 'sched'; render(); const b = document.getElementById('sb-banner'), n0 = DB.projects.find(x => x.id === pid).tasks.length;
          sbOpen(pid); const m = !!document.getElementById('mbm'), t = document.getElementById('toast').innerText;
          sbD = { pid, start: today(), list: sbPlan(DB.projects.find(x => x.id === pid)).cos, hosts: {} }; const a = sbApprove(); sbD = null;
          return { banner: b ? b.innerText : '', btn: !!(b && b.querySelector('[data-sb-open]')), modal: m, toast: t, approved: a, made: DB.projects.find(x => x.id === pid).tasks.length - n0, rows: CATCH.find(x => x.name === 'noSchedule').rows().length } }""", pid)
        c.ok(bool(r['banner']) == sees and not r['btn'], f'{tag} {uid}: {"sees the banner, with no button" if sees else "does not see the banner"} ({r["banner"][:50]!r}, {r["btn"]})')
        c.ok(not r['modal'] and 'PM or the owner' in r['toast'] and r['approved'] is False and r['made'] == 0 and r['rows'] == 0, f'{tag} {uid}: cannot open the sheet or approve; nothing is made ({r["modal"]}, {r["approved"]}, {r["made"]})')

    # ---- a line that leaves the contract: its task is flagged, never deleted
    await sign_in(pg, 'u_alan')
    await pg.evaluate("""([cid, did]) => { const c = DB.clients.find(x => x.id === cid), d = c.estimates.find(e => e.id === did), k = 'estimate:' + did + ':L2'; c.sov = c.sov.filter(v => v.lineRef !== k); d.lines = d.lines.filter(l => l.id !== 'L2'); }""", [J['cid'], did])
    await open_sched(pg, pid)
    P = await pg.evaluate(PAGE)
    T3 = await pg.evaluate(TASKS, pid)
    c.ok('Framing & rough carpentry' in P['orph'] and 'no longer in the contract' in P['orph'], f'{tag}: the framing task is flagged when its line leaves the contract ({P["orph"][:90]!r})')
    c.ok(any(t['ref'] == 'L2' for t in T3) and len(T3) == 5, f'{tag}: and it is still on the schedule ({len(T3)} tasks)')
    c.ok(P['side'] <= 0, f'{tag}: the Schedule does not scroll sideways ({P["side"]})')
    c.ok(not errs, f'{tag}: page errors {errs[:2]}')
    await b.close()


async def seeded(c, p):
    """the seeded jobs, which have schedules built by hand, are not flagged; and signing schedules nothing by itself"""
    b, pg, errs = await open_app(p, False)
    await sign_in(pg, 'u_alan')
    r = await pg.evaluate("() => DB.projects.filter(p => !p.archived).map(p => [p.project.name, sbPlan(p).missing, p.tasks.length])")
    c.ok(all(x[1] == 0 for x in r), f'seeded: no job with a hand-built schedule is told to build one ({[x for x in r if x[1]]})')
    rows = await pg.evaluate("() => (CATCH.find(x => x.name === 'noSchedule').rows() || []).length")
    c.ok(rows == 0, f'seeded: the PM has no such row on the demo day ({rows})')
    s = await pg.evaluate(SETUP)
    q = await pg.evaluate("pid => { const p = DB.projects.find(x => x.id === pid); return { tasks: p.tasks.length, insp: (p.inspections || []).length, mats: (p.materials || []).length, base: !!p.baseline, log: (p.log || []).map(l => l.msg).join(' | ') } }", s['pid'])
    c.ok(q['tasks'] == 0 and q['insp'] == 0 and q['mats'] == 0 and not q['base'] and 'from the template' not in q['log'],
         f'seeded: signing puts nothing on the schedule by itself, no other job\'s phases ({q["tasks"]} tasks, {q["insp"]} inspections, baseline {q["base"]})')
    # a closed job is not told to build a schedule
    z = await pg.evaluate("pid => { const p = DB.projects.find(x => x.id === pid), R = () => (CATCH.find(x => x.name === 'noSchedule').rows() || []).filter(r => r.key === 'nosched:' + pid).length; const a = R(); p.project.status = 'closed'; const b = R(), n = sbNeeds(p); p.project.status = ''; return [a, b, n] }", s['pid'])
    c.ok(z == [1, 0, False], f'seeded: the signed job has its row, and none once the job is closed ({z})')
    # a job opened by signing (the estimate had no job) starts with no schedule too, and its toast offers the sheet
    n = await pg.evaluate("""async () => { const c = blankClient('Ines Varga'); c.propertyAddr = '31 Alder Court, Brooklyn'; DB.clients.push(c);
      const d = newDoc(c, 'estimate', { fields: { title: '31 Alder Court kitchen', projectId: '' } }); d.status = 'approved'; d.template = 'construction';
      d.lines = [{ id: 'L1', num: 1, item: 'Demolition & disposal', qty: 1, unit: 'ls', rate: 9000, cost: 6000, code: '02' }];
      estPicks.set(d.id, '__new'); await docAction(c, d, 'approveconvert');
      const p = DB.projects.find(x => x.id === d.projectId), t = document.getElementById('toast');
      return { job: p ? p.project.name : '', tasks: p ? p.tasks.length : -1, insp: p ? (p.inspections || []).length : -1, toast: t.innerText, links: [...t.querySelectorAll('a')].map(a => a.innerText.trim()) } }""")
    c.ok(n['job'] and n['tasks'] == 0 and n['insp'] == 0, f'seeded: a job opened by signing has no task copied from another job ({n["job"]!r}, {n["tasks"]} tasks)')
    c.ok('Job created' in n['toast'] and 'schedule is not built yet' in n['toast'] and n['links'] == ['Build the Schedule', 'Open'], f'seeded: its toast says the schedule is not built and offers Build the Schedule ({n["toast"][:80]!r}, {n["links"]})')
    c.ok(not errs, f'seeded: page errors {errs[:2]}')
    await b.close()


async def sign_toast(c, p):
    """the toast at signing names the next step for the PM"""
    b, pg, errs = await open_app(p, False)
    await sign_in(pg, 'u_alan')
    await pg.evaluate(SETUP)
    r = await pg.evaluate("() => { const t = document.getElementById('toast'); return { text: t.innerText, links: [...t.querySelectorAll('a')].map(a => a.innerText.trim()) } }")
    c.ok('schedule is not built yet' in r['text'] and 'Build the Schedule' in r['links'] and 'Open' in r['links'], f'signing: the toast says the schedule is not built and offers Build the Schedule ({r["text"][:90]!r}, {r["links"]})')
    await pg.locator('#toast a', has_text='Build the Schedule').click()
    await pg.wait_for_timeout(400)
    c.ok(await pg.evaluate("() => !!document.querySelector('#mbm [data-sb-body]')"), 'signing: its link opens the sheet')
    c.ok(not errs, f'signing: page errors {errs[:2]}')
    await b.close()


async def main():
    c = Checks()
    want = sys.argv[1:]
    async with async_playwright() as p:
        if not want or 'desktop' in want: await walk(c, p, False)
        if not want or 'phone' in want: await walk(c, p, True)
        if not want or 'toast' in want: await sign_toast(c, p)
        if not want or 'seeded' in want: await seeded(c, p)
    print(f'{len(c.fail)} FAILED ({c.n} checks)' if c.fail else f'ALL PASS ({c.n} checks)')
    raise SystemExit(1 if c.fail else 0)

asyncio.run(main())
