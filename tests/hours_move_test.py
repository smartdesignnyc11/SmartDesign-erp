"""A foreman moves a person's hours between tasks before approving (Alan, 12-17; src/fieldclock.js, tkMoveSheet).

The rule was in the code with no check behind it (found verifying the rules register, 12-27). Hours moved between
tasks move job cost between cost codes, so a wrong move is a wrong report.

On the phone, as the foreman, on Crew:
  - every person's hours still to approve carry Move Hours;
  - the sheet shows what the hours were for, a task and hours per line, the time on the clock, and no money;
  - hours that do not add up to the clock are refused, and nothing changes;
  - a move that adds up is saved: the hours' lines name the new task and its cost code, the time on the clock is
    untouched, the audit trail keeps who moved what from what, and the toast says what happened with Open;
  - hours already approved by the PM cannot be moved; the crew member has no Move Hours.

    python3 build.py && cd tests && ./slot.sh python3 hours_move_test.py
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

MONEY = re.compile(r'\$\s?\d')
TOAST = "() => { const t = document.getElementById('toast'); return t ? t.innerText : ''; }"
ROWS = """() => [...document.querySelectorAll('#fcrew-body [data-fhrs]')].map((r) => { const t = DB.time.find((x) => x.id === r.dataset.fhrs);
  return { id: t.id, st: t.status, emp: t.empId, work: (t.work || []).map((w) => [w.taskId, w.hours, w.code]), clock: hoursClock(t), mv: !!r.querySelector('[data-tkmove]') }; })"""
SHEET = """() => { const m = document.getElementById('mbm'); if (!m) return null;
  return { text: m.innerText, lines: [...m.querySelectorAll('[data-tkmv]')].map((r) => ({ task: r.querySelector('[data-tkmvt]').value, h: +r.querySelector('[data-tkmvh]').value,
    opts: [...r.querySelectorAll('[data-tkmvt] option')].map((o) => o.value) })), wide: document.documentElement.scrollWidth - window.innerWidth }; }"""
REC = """(id) => { const t = DB.time.find((x) => x.id === id), A = (DB.audit || []).filter((a) => a.refId === id && 'hours-moved' === a.action);
  return { work: (t.work || []).map((w) => [w.taskId, w.hours, w.code, w.note]), clock: hoursClock(t), inAt: t.in, outAt: t.out, st: t.status, audits: A.length,
    last: A.length ? { by: A[A.length - 1].by || A[A.length - 1].note || '', before: JSON.stringify(A[A.length - 1].before || ''), after: JSON.stringify(A[A.length - 1].after || '') } : null }; }"""
FAILS, N = [], [0]
def step(ok, msg):
    N[0] += 1; print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def crew_page(pg):
    await pg.evaluate("() => { view = 'fcrew'; render(); }")
    await pg.wait_for_timeout(500)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await sign_in(pg, 'u_angel')
        await crew_page(pg)
        R = await pg.evaluate(ROWS)
        wait = [r for r in R if r['st'] == 'submitted']
        step(len(wait) >= 2 and all(r['mv'] for r in wait), f'foreman: each of the {len(wait)} days still to approve carries Move Hours')
        t = next((r for r in wait if len(r['work']) >= 2), None)
        step(bool(t), f'the demo has a day split over two tasks ({t and t["work"]})')
        if not t:
            print('FAILED'); sys.exit(1)
        tid = t['id']
        before = await pg.evaluate(REC, tid)
        await pg.locator(f'[data-tkmove="{tid}"]').tap(timeout=4000)
        await pg.wait_for_timeout(400)
        S = await pg.evaluate(SHEET)
        step(bool(S) and 'Hours Were For' in S['text'] and len(S['lines']) == len(t['work']) and abs(sum(x['h'] for x in S['lines']) - t['clock']) < 0.26,
             f'the sheet shows what the hours were for, a task and hours per line, adding up to the clock ({S and [(x["task"], x["h"]) for x in S["lines"]]}, clock {t["clock"]})')
        step(bool(S) and not MONEY.search(S['text']) and S['wide'] <= 0, 'the sheet shows no dollar sign and does not scroll sideways')
        # a line with no task on it stays as it is: Save with nothing touched moves nothing
        step(bool(S) and [x['task'] for x in S['lines']] == [w[0] or '' for w in t['work']],
             f'each line opens on its own task, and a line with no task opens on itself, not on the day\'s first task ({S and [x["task"] for x in S["lines"]]})')
        await pg.locator('#mbm-ok').tap(timeout=4000)
        await pg.wait_for_timeout(400)
        toast = await pg.evaluate(TOAST)
        now = await pg.evaluate(REC, tid)
        step([w[:3] for w in now['work']] == [w[:3] for w in before['work']] and now['audits'] == before['audits'] and 'No hours were moved' in toast,
             f'Save with nothing touched moves nothing: the cost codes stay ({[w[2] for w in now["work"]]}) and the audit trail gains nothing ({toast[:40]!r})')
        await pg.locator(f'[data-tkmove="{tid}"]').tap(timeout=4000)
        await pg.wait_for_timeout(400)
        S = await pg.evaluate(SHEET)
        # hours that do not add up are refused
        h0 = S['lines'][0]['h']
        await pg.evaluate("(h) => { const i = document.querySelector('#mbm [data-tkmv] [data-tkmvh]'); i.value = h; i.dispatchEvent(new Event('input', { bubbles: true })); }", h0 + 2)
        await pg.locator('#mbm-ok').tap(timeout=4000)
        await pg.wait_for_timeout(300)
        toast = await pg.evaluate(TOAST)
        now = await pg.evaluate(REC, tid)
        step('add up to' in toast and now['work'] == before['work'] and now['audits'] == before['audits'] and await pg.evaluate("() => !!document.getElementById('mbm')"),
             f'hours that do not add up to the clock are refused, the sheet stays and nothing changes ({toast[:70]!r})')
        # a move that adds up: the first line goes to another task of the day
        other = next((o for o in S['lines'][0]['opts'] if o and o not in [x['task'] for x in S['lines']]), None)
        step(bool(other), f'the day offers another task to move to ({S["lines"][0]["opts"]})')
        await pg.evaluate("""([h, task]) => { const r = document.querySelector('#mbm [data-tkmv]'); const i = r.querySelector('[data-tkmvh]'); i.value = h; i.dispatchEvent(new Event('input', { bubbles: true }));
          const s = r.querySelector('[data-tkmvt]'); s.value = task; s.dispatchEvent(new Event('change', { bubbles: true })); }""", [h0, other])
        await pg.locator('#mbm-ok').tap(timeout=4000)
        await pg.wait_for_timeout(500)
        toast = await pg.evaluate(TOAST)
        after = await pg.evaluate(REC, tid)
        step(after['work'] and after['work'][0][0] == other and after['work'][0][1] == h0 and [w[:3] for w in after['work'][1:]] == [w[:3] for w in before['work'][1:]],
             f'the move is saved: the first line now names the task he picked with the same hours, and the line he did not touch keeps its cost code ({[w[:3] for w in after["work"]]})')
        step(after['clock'] == before['clock'] and after['inAt'] == before['inAt'] and after['outAt'] == before['outAt'] and after['st'] == 'submitted',
             f'the time on the clock is untouched and the hours still wait for approval ({after["clock"]} h)')
        step(after['audits'] == before['audits'] + 1 and after['last'] and other not in after['last']['before'] and other in after['last']['after'] and len(after['last']['before']) > 4,
             f'the audit trail keeps what was moved, from what to what ({after["audits"]} entry)')
        step('hours' in toast and 'Open' in toast and not MONEY.search(toast), f'the toast says what happened, with Open and no dollar sign ({toast[:90]!r})')
        step(not await pg.evaluate("() => !!document.getElementById('mbm')"), 'the sheet closes after the save')
        # approved hours cannot be moved
        opened = await pg.evaluate("(id) => { const t = DB.time.find((x) => x.id === id); t.status = 'approved'; const r = tkMoveSheet(t); const open = !!document.getElementById('mbm'); t.status = 'submitted'; return { r: r === null, open }; }", tid)
        step(opened['r'] and not opened['open'], 'hours the PM has approved cannot be moved')
        await sign_in(pg, 'u_alberto')
        n = await pg.evaluate("() => { try { view = 'fcrew'; render(); } catch (e) {} tkMoveMount(); return [...document.querySelectorAll('[data-tkmove]')].filter((b) => b.getBoundingClientRect().width > 0).length; }")
        step(n == 0, f'the crew member has no Move Hours on his screen ({n})')
        step(not errs, 'no page errors' + (f': {errs[:2]}' if errs else ''))
        await b.close()
    print(f'\n{"ALL PASS" if not FAILS else "FAILED"}: {N[0] - len(FAILS)} of {N[0]}')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
