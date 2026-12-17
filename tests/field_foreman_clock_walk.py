"""The foreman's clock in the field app, walked as Angel at 390x844 (the foreman's walk of 12-17, findings 1, 2, 4, 5
and 14; lane CLOCK-FIX).

What the foreman does, in the order of his day, and what must be true:
  1  Lunch or a break: the moment he taps Lunch, the big button at the top of his Clock page is the way back ("Back From
     Lunch", with since when). A tap on it ends the lunch; it does not offer Lunch, Break and Done for the Day again.
  2  A pause he forgot to end: the tap asks when he got back, and going home from there does not record the afternoon
     as the pause. What he says is kept as his word, with the time he said it.
  3  Done for the Day does not ask again what he worked on when he picked it at clock-in: "Same Task All Day?".
  4  The clock button stays on the first screen however much was made today (Made Today goes under it).
  5  To Do > Hours to Approve lands on the entries; at 390 px a row reads name, date and hours on one line with the
     buttons under it.
  6  Move Hours opens each row on what the person logged, offers it even when it is not one of the day's tasks, and
     Save changes only the row the foreman changed (the cost code and the note of the other row stay).
  and no dollar amount is shown, nothing scrolls sideways, no script error.

Set by script: the switch, signing in, the time of day (Playwright's clock, as clock_rules_test does: the demo's day is
pinned to 2026-09-03), and Angel's own seeded punch for the day is removed so his first tap is a plain Clock In. Every
other step is a tap or a read of the screen; the app's records are read only to know what a tap wrote. One PASS or
FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_foreman_clock_walk.py
    FFC_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

SHOTS = os.environ.get('FFC_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
BASE = datetime.datetime(2026, 11, 15, 5, 0, 0, tzinfo=datetime.timezone.utc)   # midnight in the firm's time zone
FAILS = []
SEEN = []          # every toast and sheet the walk read, for the no-money check


def step(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)


def wall(hm):
    """the wall time that the pinned demo day reads as hm (appClock: 7:30 AM + the wall day scaled to ten hours)"""
    h, m = map(int, hm.split(':'))
    return BASE + datetime.timedelta(seconds=int((h * 3600 + m * 60 - 27000) * 2.4) + 2)


async def tap(pg, sel, text=None, wait=450):
    h = await pg.evaluate_handle("([s, t]) => [...document.querySelectorAll(s)].find(e => e.getClientRects().length && (!t || (e.innerText || e.value || '').includes(t))) || null", [sel, text])
    el = h.as_element()
    if not el:
        print('  (nothing to tap: ' + sel + (' "' + text + '"' if text else '') + ')', flush=True)
        return False
    # to the middle of the screen, as a thumb would bring it; a toast from the last step is let go first
    await el.evaluate("e => e.scrollIntoView({ block: 'center' })")
    await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = 'none'))")
    try:
        await el.tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(wait)
    await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = ''))")
    return True


async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))


async def toast(pg):
    t = await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''")
    SEEN.append(t)
    return t


async def sheet(pg):
    t = await pg.evaluate("() => (document.querySelector('#mbm') || {}).innerText || ''")
    SEEN.append(t)
    return t


async def clock_tab(pg, hm=None):
    """the Clock page, opened from the bar (again after the time of day moves, as a person coming back to the phone)"""
    if hm:
        await pg.clock.set_fixed_time(wall(hm))
    await pg.evaluate("() => { try { document.querySelector('#mbm') && mbCloseModal(); } catch (e) {} }")
    await tap(pg, '#fa-bar [data-fa-tab="chats"]', wait=250)
    await tap(pg, '#fa-bar [data-fa-tab="clock"]', wait=500)
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(150)


BIG = """() => { const b = [...document.querySelectorAll('.view.on .f-hero [data-fclock]')].find(x => x.getClientRects().length); if (!b) return null;
  const r = b.getBoundingClientRect(); return { text: b.innerText.replace(/\\s+/g, ' ').trim(), top: Math.round(r.top + scrollY), h: Math.round(r.height), more: !!b.closest('details') }; }"""
MINE = """() => { const emp = myEmp(), L = DB.time.filter(t => t.empId === emp.id && t.date === today() && !/^(void|rejected)$/.test(t.status || '')).sort((a, b) => String(a.in).localeCompare(String(b.in))), t = L[L.length - 1];
  return t ? { id: t.id, n: L.length, in: (t.in || '').slice(11, 16), out: (t.out || '').slice(11, 16), h: hoursOf(t), brk: t.breakMin || 0, status: t.status, code: t.code || '', line: t.line || '',
    pauses: (t.pauses || []).map(p => ({ kind: p.kind, from: (p.from || '').slice(11, 16), to: (p.to || '').slice(11, 16), unpaid: p.unpaid || 0, said: p.said ? (p.said.at || '').slice(11, 16) : '' })),
    work: (t.work || []).map(w => ({ taskId: w.taskId || '', code: w.code || '', line: w.line || '', hours: w.hours, note: w.note || '' })) } : null; }"""
ENTRY = """id => { const t = DB.time.find(x => x.id === id); return t ? { code: t.code || '', status: t.status, h: hoursClock(t), work: (t.work || []).map(w => ({ taskId: w.taskId || '', code: w.code || '', line: w.line || '', hours: w.hours, note: w.note || '' })) } : null; }"""
SIDE = "() => document.documentElement.scrollWidth - innerWidth"


async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.clock.set_fixed_time(wall('08:00'))
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        # Angel's own seeded punch for the day goes, so the day starts with a plain Clock In (the crew's entries stay)
        await pg.evaluate("() => { const u = DB.users.find(x => x.id === 'u_angel'); DB.time = DB.time.filter(t => !(t.empId === u.employeeId && t.date === today())); save(); }")
        await sign_in(pg, 'u_angel')
        await pg.wait_for_timeout(300)
        now = await pg.evaluate("() => appNowIso().slice(11, 16)")
        if now != '08:00':
            raise SystemExit('FAIL setup: the app reads %s, not 08:00: the time of day could not be set' % now)

        # ---- clock in, and say what he is working on -------------------------------------------------------------
        await clock_tab(pg)
        await tap(pg, '.view.on .f-hero [data-fclock="in"]', wait=800)
        if 'Which Job' in await sheet(pg):
            await tap(pg, '#mbm #mbm-ok', wait=900)
        e = await pg.evaluate(MINE)
        big = await pg.evaluate(BIG)
        step(bool(e and e['in'] and not e['out'] and big and 'Clock Out' in big['text']), f'Clock In: on the clock from {e and e["in"]}, the big button reads {big and big["text"]!r}')
        line = await pg.evaluate("() => { const b = [...document.querySelectorAll('.view.on .lab-pick [data-labline]')].find(x => x.getClientRects().length); return b ? b.innerText.trim() : ''; }")
        await tap(pg, '.view.on .lab-pick [data-labline]')
        e = await pg.evaluate(MINE)
        step(bool(line and e and e['line']), f'What Are You Working On: he picks {line!r} at clock-in')
        await toast(pg)

        # ---- finding 4: the clock stays first however much was made today ------------------------------------------
        await clock_tab(pg, '10:00')
        await tap(pg, '#fa-bar [data-fa-tab="chats"]', wait=300)
        await tap(pg, '#fa-home [data-fa-thread="job:p121"]', wait=400)
        for t in ('Joists are in on the third floor', 'Need the inspector here before we close the wall', 'Dumpster swap is tomorrow at seven', 'Tile for the garden bath is two boxes short'):
            try:
                await pg.locator('#fc-text').tap(timeout=3000)
                await pg.keyboard.type(t)
                await tap(pg, '[data-fc-send]', wait=350)
            except Exception:
                print('  (could not send a chat line)', flush=True)
        await tap(pg, '#fa-top [data-fa-back]', wait=300)
        await clock_tab(pg)
        await pg.wait_for_timeout(900)
        made = await pg.evaluate("() => { const c = document.querySelector('.view.on #fnd-made'); return c && c.getClientRects().length ? { top: Math.round(c.getBoundingClientRect().top + scrollY), rows: c.querySelectorAll('.fnd-row').length } : null; }")
        big = await pg.evaluate(BIG)
        await shot(pg, '01_clock_after_work')
        step(bool(big and big['top'] + big['h'] <= 844 and (not made or made['top'] > big['top'])),
             f'after four chat lines the Clock Out button is on the first screen: its top at {big and big["top"]} px of 844, Made Today {"at " + str(made["top"]) + " px with " + str(made["rows"]) + " rows" if made else "not on this page"}')
        if not made:
            print('  (Made Today did not come up on the Clock page in this run: the step only proves the button is on the first screen)', flush=True)

        # ---- finding 1: lunch, and the way back ----------------------------------------------------------------------
        await clock_tab(pg, '12:00')
        await tap(pg, '.view.on .f-hero [data-fclock="out"]')
        s = await sheet(pg)
        step(all(x in s for x in ('Lunch', 'Break', 'Done for the Day')), f'Clock Out asks: Lunch, Break or Done for the Day ({s[:60]!r})')
        await tap(pg, '#mbm [data-tko="lunch"]', wait=700)
        t = await toast(pg)
        await pg.evaluate("() => window.scrollTo(0, 0)")
        big = await pg.evaluate(BIG)
        await shot(pg, '02_on_lunch')
        step(bool(big and 'Back From Lunch' in big['text'] and '12:00' in big['text'] and big['top'] + big['h'] <= 844 and not big['more']),
             f'on lunch: the big button at the top is the way back and says since when ({big and big["text"]!r}, top {big and big["top"]} px; toast {t[:40]!r})')
        step(await pg.evaluate(SIDE) <= 0, 'the Clock page on lunch does not scroll sideways')
        await clock_tab(pg, '12:25')
        await tap(pg, '.view.on .f-hero [data-fclock="out"]', wait=700)
        again = await pg.evaluate("() => !!document.querySelector('#mbm [data-tko]')")
        e = await pg.evaluate(MINE)
        lunch = (e or {}).get('pauses', [{}])[0] if e and e['pauses'] else {}
        step(bool(not again and lunch.get('to') == '12:25' and lunch.get('unpaid') == 25 and not e['out']),
             f'a tap on it ends the lunch: back at {lunch.get("to")!r}, {lunch.get("unpaid")} min not paid, still on the clock; Lunch, Break, Done offered again: {again}')
        if again or not lunch.get('to'):
            # the old way through, so the walk can go on: the sheet is closed and the pause ended from its own card
            await pg.evaluate("() => { try { mbCloseModal(); } catch (x) {} const e = DB.time.find(t => t.empId === myEmp().id && !t.out); e && tkPauseEnd(e); }")
        big = await pg.evaluate(BIG)
        step(bool(big and 'Clock Out' in big['text']), f'back from lunch the button reads Clock Out again ({big and big["text"]!r})')

        # ---- finding 1: a break he forgot to end, and going home ---------------------------------------------------
        await clock_tab(pg, '13:00')
        await tap(pg, '.view.on .f-hero [data-fclock="out"]')
        await tap(pg, '#mbm [data-tko="break"]', wait=700)
        await clock_tab(pg, '15:30')
        big = await pg.evaluate(BIG)
        step(bool(big and 'Back From Break' in big['text'] and '1:00' in big['text']), f'two and a half hours later the button still says where he is ({big and big["text"]!r})')
        await tap(pg, '.view.on .f-hero [data-fclock="out"]', wait=700)
        s = await sheet(pg)
        await shot(pg, '03_when_did_it_end')
        asked = 'When Did the Break End' in s
        back = await pg.evaluate("() => (document.querySelector('#mbm [data-f=\"back\"]') || {}).value || ''")
        step(asked and back == '13:15', f'the tap asks when the break ended, with 1:15 PM filled in ({s[:50]!r}, Back At {back!r})')
        if asked:
            await tap(pg, '#mbm #mbm-alt', wait=1500)           # Done for the Day
        else:
            await tap(pg, '#mbm [data-tko="done"]', wait=1500)   # the old sheet: Done for the Day with the break open
        s = await sheet(pg)
        e = await pg.evaluate(MINE)
        brk = e['pauses'][1] if e and len(e['pauses']) > 1 else {}
        step(bool(e and e['out'] == '15:30' and brk.get('to') == '13:15' and e['brk'] == 25 and abs(e['h'] - 7.08) < 0.02),
             f'Done for the Day from a forgotten break: out {e and e["out"]}, the break ends {brk.get("to")!r}, {e and e["brk"]} min not paid in the day, {e and e["h"]} h (7.08 h expected: 8:00 to 3:30 less a 25-minute lunch)')
        step(bool(brk.get('said') == '15:30'), f'the time he gave is kept as his word, with when he said it ({brk.get("said")!r})')

        # ---- finding 14: Done for the Day does not ask again what he worked on -------------------------------------
        for _ in range(6):
            if await pg.evaluate("() => !!document.querySelector('#mbm')"): break
            await pg.wait_for_timeout(300)
        s = await sheet(pg)
        rows = await pg.evaluate("() => document.querySelectorAll('#mbm [data-f3t2]').length")
        await shot(pg, '04_same_task')
        step('Same Task All Day?' in s and line in s and rows == 0, f'the day sheet asks "Same Task All Day?" and names {line!r}; task rows with tick boxes: {rows} ({s[:60]!r})')
        if rows:
            await pg.evaluate("() => { const m = document.querySelector('#mbm'); if (m && !m.querySelector('[data-f3t2]:checked')) { const c = m.querySelector('[data-f3t2]'); c && (c.checked = true); } const b = document.querySelector('#mbm #mbm-ok'); b && b.click(); }")
            await pg.wait_for_timeout(500)
        else:
            await tap(pg, '#mbm #mbm-ok', wait=700)
        t = await toast(pg)
        e = await pg.evaluate(MINE)
        w = e['work'] if e else []
        step(bool(e and e['status'] == 'submitted' and len(w) == 1 and abs(w[0]['hours'] - e['h']) < 0.01 and w[0]['note'] == line and w[0]['code'] and w[0]['line'] == e['line']),
             f'Yes, All Day: the day is sent with all {e and e["h"]} h on {w and w[0]["note"]!r}, cost code {w and w[0]["code"]!r} ({t[:70]!r})')
        step('Open' in t and 'approval' in t.lower(), f'the toast says what happened, with Open ({t[:80]!r})')

        # ---- finding 5: Hours to Approve at 390 px ------------------------------------------------------------------
        await tap(pg, '#fa-bar [data-fa-tab="todo"]', wait=500)
        await tap(pg, '[data-ff-hrsjob="p121"]', wait=900)
        await pg.wait_for_timeout(600)
        land = await pg.evaluate("() => { const r = [...document.querySelectorAll('#fcrew-body [data-fhrs]')].find(x => x.getClientRects().length); return r ? Math.round(r.getBoundingClientRect().top) : null; }")
        await shot(pg, '05_hours_to_approve')
        step(land is not None and 0 <= land < 700, f'To Do > Hours to Approve lands on the entries: the first one is {land} px down the 844 px screen')
        lay = await pg.evaluate("""() => [...document.querySelectorAll('#fcrew-body [data-fhrs]')].filter(r => r.getClientRects().length).map(r => { const b = r.querySelector('.grow > b'), bb = b.getBoundingClientRect(), lh = parseFloat(getComputedStyle(b).lineHeight) || 22,
          T = [...r.querySelectorAll('button')].filter(x => x.getClientRects().length).map(x => x.getBoundingClientRect()), g = r.querySelector('.grow').getBoundingClientRect();
          return { who: b.innerText.trim(), lines: Math.round(bb.height / lh), under: T.every(x => x.top >= g.bottom - 1), gw: Math.round(g.width), close: T.some((x, i) => T.some((y, j) => j > i && Math.abs(x.top - y.top) < 4 && Math.abs(y.left - x.right) < 8 && y.left >= x.left)) }; })""")
        bad = [x for x in lay if x['lines'] > 1 or not x['under'] or x['gw'] < 250]
        step(bool(lay) and not bad, f'each of the {len(lay)} rows reads name, date and hours on one line with its buttons under it (not so: {[(x["who"], x["lines"], x["under"], x["gw"]) for x in bad]})')
        step(not [x for x in lay if x['close']], f'the buttons of a row are at least 8 px apart ({[x["who"] for x in lay if x["close"]]})')
        step(await pg.evaluate(SIDE) <= 0, 'Hours to Approve does not scroll sideways')
        own = await pg.evaluate("id => { const r = document.querySelector('#fcrew-body [data-fhrs=\"' + id + '\"]'); return r ? r.innerText.replace(/\\s+/g, ' ') : ''; }", e['id'] if e else '')
        if own:
            step('by his word' in own and '1:15 PM' in own, f'the row of his own day says the break\'s end is his word ({own[:140]!r})')
        else:
            print('  (his own day is not a row on this page: the note for the approver was not read here)', flush=True)

        # ---- finding 2: Move Hours ------------------------------------------------------------------------------------
        mv = await pg.evaluate("""() => [...document.querySelectorAll('#fcrew-body [data-tkmove]')].map(b => { const t = DB.time.find(x => x.id === b.dataset.tkmove); return { id: t.id, who: empName(t.empId), code: t.code || '', work: (t.work || []).map(w => ({ taskId: w.taskId || '', code: w.code || '', hours: w.hours, note: w.note || '' })) }; }).filter(x => x.work.length >= 2 && !/Angel/.test(x.who))""")
        if not mv:
            step(False, 'Move Hours: no entry of the crew with two logged rows is on the page')
        else:
            T = mv[0]
            was = await pg.evaluate(ENTRY, T['id'])
            await tap(pg, f'#fcrew-body [data-tkmove="{T["id"]}"]', wait=500)
            sel = await pg.evaluate("() => [...document.querySelectorAll('#mbm [data-tkmvt]')].map(s => ({ shown: (s.selectedOptions[0] || {}).text || '', all: [...s.options].map(o => o.text) }))")
            SEEN.append(await sheet(pg))
            await shot(pg, '06_move_hours')
            step([x['shown'] for x in sel] == [w['note'] for w in T['work']], f'Move Hours for {T["who"]} opens each row on what he logged: {[x["shown"] for x in sel]} (logged {[w["note"] for w in T["work"]]})')
            step(bool(sel) and all(w['note'] in sel[0]['all'] for w in T['work']), f'what he logged is on offer even when it is not one of the day\'s tasks ({len(sel[0]["all"]) if sel else 0} choices)')
            # he changes the second row only, to the first of the day's tasks that is not what was logged
            other = await pg.evaluate("() => { const s = document.querySelectorAll('#mbm [data-tkmvt]')[1]; const o = s && [...s.options].find(o => !o.selected && !/^w:/.test(o.value)) || (s && [...s.options].find(o => !o.selected)); return o ? { v: o.value, t: o.text } : null; }")
            if other:
                await pg.locator('#mbm [data-tkmvt]').nth(1).select_option(other['v'])
            await tap(pg, '#mbm #mbm-ok', wait=700)
            t = await toast(pg)
            got = await pg.evaluate(ENTRY, T['id'])
            w0, g0 = was['work'][0], got['work'][0] if got and got['work'] else {}
            step(g0 == w0, f'Save leaves the row he did not touch as it was recorded: {g0.get("hours")} h {g0.get("note")!r}, cost code {g0.get("code")!r} (was {w0["hours"]} h {w0["note"]!r}, code {w0["code"]!r})')
            g1 = got['work'][1] if got and len(got['work']) > 1 else {}
            step(bool(other and g1.get('note') == other['t'] and g1.get('hours') == was['work'][1]['hours']), f'the row he changed is now {g1.get("hours")} h on {g1.get("note")!r}, cost code {g1.get("code")!r}')
            step(got['code'] == was['code'], f'the entry\'s own cost code is unchanged ({got["code"]!r}, was {was["code"]!r})')
            step('Open' in t and w0['note'] in t, f'the toast says what the hours are for now, with Open ({t[:110]!r})')
            # another person's entry opens on what he logged too, and Save with nothing changed writes nothing
            rest = await pg.evaluate("""id => [...document.querySelectorAll('#fcrew-body [data-tkmove]')].map(b => DB.time.find(x => x.id === b.dataset.tkmove)).filter(t => t.id !== id && !/Angel/.test(empName(t.empId))).map(t => ({ id: t.id, who: empName(t.empId), note: ((t.work || [])[0] || {}).note || '', json: JSON.stringify([t.code, t.work]) }))""", T['id'])
            if rest:
                R = rest[0]
                await tap(pg, f'#fcrew-body [data-tkmove="{R["id"]}"]', wait=500)
                shown = await pg.evaluate("() => [...document.querySelectorAll('#mbm [data-tkmvt]')].map(s => (s.selectedOptions[0] || {}).text || '')")
                await tap(pg, '#mbm #mbm-ok', wait=600)
                after = await pg.evaluate("id => { const t = DB.time.find(x => x.id === id); return JSON.stringify([t.code, t.work]); }", R['id'])
                step(bool(shown) and (not R['note'] or shown[0] == R['note']) and after == R['json'], f'{R["who"]}\'s entry opens on {shown} (logged {R["note"]!r}) and Save with nothing changed writes nothing: {after == R["json"]}')
            else:
                print('  (no second entry with Move Hours on the page)', flush=True)

        # ---- the whole walk -----------------------------------------------------------------------------------------
        money = [x[:80] for x in SEEN if MONEY.search(x or '')]
        step(not money, f'no dollar amount in any toast or sheet the walk read ({money})')
        step(not errs, f'no script error ({errs[:2]})')
        await b.close()
    print(f'\n{"FAIL" if FAILS else "PASS"} field_foreman_clock_walk: {len(FAILS)} of the steps failed' if FAILS else '\nPASS field_foreman_clock_walk')
    if FAILS:
        for f in FAILS: print('  - ' + f[:160])
        sys.exit(1)

asyncio.run(main())
