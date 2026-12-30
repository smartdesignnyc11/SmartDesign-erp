"""The field app's Clock page (src/fieldclockpage.js), walked on a phone (390x844, touch) by taps.

Alan, 12-30: "redo the clockin page on - its overwhelming. the clock in page needs to be very simple and provide them
with their hours for the week". The Clock tab used to open the platform's Clock page (the crew) or the foreman's Today:
tasks with four buttons each, Put on You, Today's Work, the entries table, a paragraph on automatic clock-in.

What this walk holds the page to:
  - the tab opens the field app's own page, not a platform page;
  - one button, and it is the screen's one primary: Clock In, or Clock Out, never Lunch;
  - nothing else on it but the week and, for the person it concerns, one quiet row each;
  - the week is Monday to Sunday, one line a day, and its numbers are the clock's own (My Hours, payroll's week);
  - the clock still works from it end to end: in, out (it asks Lunch, Break or Done), lunch and back, done, the day
    sheet, and a day not sent is asked for here;
  - the platform's own Clock page is unchanged with the field app off.

Fixture, not a step: the demo day already holds a closed shift for every crew member, so the firm's day moves to
Friday 2026-09-04 (appSetDay) and the browser's clock is fixed so the app reads 7:34 AM, as the other clock walks do.
"""
import asyncio, datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in

SHOTS = os.environ.get('FCK_SHOTS', '')
BASE = datetime.datetime(2026, 11, 15, 5, 0, 0, tzinfo=datetime.timezone.utc)
FAILS = []

def step(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

def wall(hm):
    """the wall time the pinned demo day reads as hm (appClock: 7:30 AM + the wall day scaled to ten hours)"""
    h, m = map(int, hm.split(':'))
    return BASE + datetime.timedelta(seconds=int((h * 3600 + m * 60 - 27000) * 2.4) + 2)

async def at(pg, hm):
    await pg.clock.set_fixed_time(wall(hm))
    await pg.evaluate("() => render()")
    await pg.wait_for_timeout(250)

async def tap(pg, sel, wait=500):
    try:
        await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = 'none'))")
        await pg.locator(sel).locator('visible=true').first.tap(timeout=4000)
        await pg.wait_for_timeout(wait)
        return True
    except Exception as e:
        print('  (could not tap %s: %s)' % (sel, type(e).__name__), flush=True)
        return False

async def shot(pg, name):
    if SHOTS:
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

LOOK = """() => { const s = document.getElementById('fa-clock'), hex = (c) => { const m = String(c).match(/\\d+/g); return m ? '#' + m.slice(0, 3).map((n) => (+n).toString(16).padStart(2, '0')).join('') : ''; };
  const ring = s.querySelector('.fck-ring'), arc = s.querySelector('.fck-ring .arc'), bar = document.getElementById('fa-bar'), plus = bar.querySelector('.fa-plus'), cards = [...s.querySelectorAll('.fck-card')];
  const tb = s.querySelector('.fck-day.today i u'), R = ring.getBoundingClientRect(), B = bar.getBoundingClientRect(), P = plus.getBoundingClientRect();
  const da = arc ? arc.getAttribute('stroke-dasharray').split(' ').map(Number) : [0, 1];
  return { ring: [Math.round(R.width), Math.round(R.height)], arc: arc ? hex(getComputedStyle(arc).stroke) : '', frac: +(da[0] / da[1]).toFixed(3), cards: cards.length, radius: [...new Set(cards.map((c) => getComputedStyle(c).borderRadius))],
    ground: hex(getComputedStyle(s).backgroundColor), card: cards[0] ? hex(getComputedStyle(cards[0]).backgroundColor) : '', bars: s.querySelectorAll('[data-fck-day] i').length, todayBar: tb ? hex(getComputedStyle(tb).backgroundColor) : '',
    past: [...new Set([...s.querySelectorAll('.fck-day:not(.today) i u')].map((u) => hex(getComputedStyle(u).backgroundColor)))], bar: [Math.round(B.height), hex(getComputedStyle(bar).backgroundColor)],
    plus: [Math.round(P.width), Math.round(P.height), hex(getComputedStyle(plus).backgroundColor)], plusUp: Math.round(B.top - P.top) }; }"""
PAGE = """() => { const s = document.getElementById('fa-clock'), pg = document.getElementById('fa-page');
  if (!s) return { own: false, scr: typeof faScr !== 'undefined' ? faScr : '', view: typeof view !== 'undefined' ? view : '' };
  const vis = (e) => !!e.getClientRects().length, q = (x) => [...s.querySelectorAll(x)].filter(vis);
  const emp = myEmp(), W = emp ? timeWeekOf(emp.id, today()) : null;
  return { own: true, scr: faScr, state: (s.querySelector('[data-fck-state]') || { dataset: {} }).dataset.fckState || '',
    say: (s.querySelector('[data-fck-say]') || {}).innerText || '', job: (s.querySelector('.fck-job') || {}).innerText || '',
    btn: q('[data-fck-go]').map((b) => b.innerText.trim()), prim: [...document.querySelectorAll('[data-fa-primary]')].filter(vis).map((b) => (b.innerText || b.getAttribute('aria-label') || '').trim()),
    controls: q('button, a, input, select, textarea').length, words: s.innerText.trim().split(/\\s+/).length,
    tasks: s.querySelectorAll('[data-tkopen], table, .tkr-row').length, asks: q('.tkh-card').length,
    head: (s.querySelector('[data-fck-hours]') || {}).innerText || '', days: q('[data-fck-day]').map((d) => [d.querySelector('span').innerText.trim(), +d.querySelector('[data-fck-h]').dataset.fckH, d.querySelector('b').innerText.trim()]),
    total: +(s.querySelector('[data-fck-total]') || { dataset: {} }).dataset.fckTotal, today: +((s.querySelector('[data-fck-today]') || { dataset: {} }).dataset.fckToday || 0),
    payWeek: W ? W.hours : null, sideways: Math.max(pg.scrollWidth - pg.clientWidth, document.documentElement.scrollWidth - window.innerWidth),
    back: !!document.querySelector('#fa-top [data-fa-back]'), menu: !!document.querySelector('#fa-top [data-fa-menu]'), title: (document.querySelector('#fa-top .fa-title') || {}).innerText || '',
    tabOn: (document.querySelector('#fa-bar .fa-tab.on') || { dataset: {} }).dataset.faTab || '',
    small: q('button').filter((b) => b.getBoundingClientRect().height < 44).map((b) => b.innerText.trim().slice(0, 20)) }; }"""
OPEN = "() => { const e = myEmp(); const t = (DB.time || []).find((x) => x.empId === e.id && !x.out); return t ? { id: t.id, in: t.in, pid: t.projectId, pauses: (t.pauses || []).map((p) => [p.kind, !!p.to]) } : null; }"

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        ctx = pg.context
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await pg.evaluate("() => appSetDay('2026-09-04')")
        await pg.wait_for_timeout(400)
        geo = await pg.evaluate("() => (DB.projects.find((p) => p.id === 'p121').project || {}).geo || null")
        await ctx.grant_permissions(['geolocation'])
        if geo:
            await ctx.set_geolocation({'latitude': geo['lat'], 'longitude': geo['lng'], 'accuracy': 8})
        await sign_in(pg, 'u_alberto')
        await at(pg, '07:34')

        # ---- 1. the tab opens the field app's own page, and it is simple
        who = 'the crew'
        await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        s = await pg.evaluate(PAGE)
        step(s['own'] and s['scr'] == 'clock', f'{who}: the Clock tab opens the field app\'s own Clock page, not a platform page ({s.get("scr")}, hosted view {s.get("view", "")})')
        if not s['own']:
            print('%d of %d passed' % (0, 1)); await b.close(); sys.exit(1)
        step(s['title'] == 'Clock' and s['menu'] and not s['back'] and s['tabOn'] == 'clock', f'{who}: it is a place of its own in the bar: titled Clock, the menu at the top, the tab lit ({s["title"]}, {s["tabOn"]})')
        step(s['state'] == 'out' and s['say'] == 'Not clocked in' and s['btn'] == ['Clock In'], f'{who}: before work it says Not clocked in and offers Clock In ({s["say"]}, {s["btn"]})')
        step(s['prim'] == ['Clock In'], f'{who}: Clock In is the screen\'s one primary ({s["prim"]})')
        step(s['tasks'] == 0 and s['controls'] <= 4 and s['words'] <= 60, f'{who}: nothing else is on it: no tasks, no table, {s["controls"]} things to tap, {s["words"]} words')
        step(s['sideways'] <= 0 and not s['small'], f'{who}: no sideways scroll, every button at least 44 px tall ({s["sideways"]}px, {s["small"]})')
        names = [d[0] for d in s['days']]
        step(names == ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Today', 'Saturday', 'Sunday'] and s['head'].startswith('Week of Aug 31 to Sep 6'), f'{who}: the week is Monday to Sunday, one line a day ({s["head"].strip()}: {names})')
        step(abs(sum(d[1] for d in s['days']) - s['total']) < 0.02 and abs(s['total'] - s['payWeek']) < 0.011, f'{who}: the days add up to the total, and the total is payroll\'s week ({s["total"]} and {s["payWeek"]})')
        mine = await pg.evaluate("() => { const W = ffWeekOf(myEmp()); return W.days.map((x) => x.h); }")
        step([d[1] for d in s['days']] == mine, f'{who}: each day is the number My Hours shows ({mine})')
        step(all((d[2] == 'No hours') == (d[1] == 0 and i <= 3) for i, d in enumerate(s['days']) if d[1] == 0 or d[2] == 'No hours') and all(d[2] == '' for d in s['days'][5:]), f'{who}: a day worked shows its hours, a day past with none says so, today before work and a day to come are blank ({[d[2] for d in s["days"]]})')
        g = await pg.evaluate(LOOK)
        step(g['ring'] == [164, 164] and g['arc'] == '' and g['cards'] >= 2 and g['radius'] == ['4px'] and g['ground'] != g['card'], f'{who}: drawn to the approved picture: one ring, two cards with squared corners on a grey ground ({g["ring"]}, {g["cards"]} cards, corners {g["radius"]})')
        step(g['bars'] == 7 and g['todayBar'] == '' and g['bar'] == [76, '#111111'] and g['plus'] == [64, 64, '#ffffff'] and g['plusUp'] >= 10, f'{who}: a bar a day; the bottom menu is the black bar at its old height with a 64 px white plus raised above it (bar {g["bar"]}, plus {g["plus"]}, up {g["plusUp"]})')
        await shot(pg, 'clock_out')

        # ---- 2. Clock In, by one tap
        week0 = s['total']
        await tap(pg, '#fa-clock [data-fck-go="in"]', 2500)
        if await pg.locator('#mbm #mbm-ok').count():
            await tap(pg, '#mbm #mbm-ok', 1500)
        o = await pg.evaluate(OPEN)
        s = await pg.evaluate(PAGE)
        step(bool(o) and o['pid'] == 'p121', f'{who}: one tap on Clock In puts him on the clock at the job ({o})')
        step(s['state'] == 'in' and s['say'].startswith('On the clock since') and '121 State' in s['job'] and s['btn'] == ['Clock Out'] and s['prim'] == ['Clock Out'], f'{who}: the page says on the clock, since when and where, and the one button is Clock Out ({s["say"]}, {s["job"]}, {s["btn"]})')
        await at(pg, '09:34')
        s = await pg.evaluate(PAGE)
        g = await pg.evaluate(LOOK)
        step(g['arc'] == '#1e7f4e' and g['todayBar'] == '#1e7f4e' and g['past'] == ['#0e0e0e'] and 0.2 < g['frac'] < 0.3, f'{who}: on the clock the ring and today\'s bar are green, past days black, and the ring is a quarter round at two hours ({g["arc"]}, {g["todayBar"]}, {g["past"]}, {g["frac"]})')
        today = [d for d in s['days'] if d[0] == 'Today'][0]
        step(1.9 <= s['today'] <= 2.1 and abs(today[1] - s['today']) < 0.011 and abs(s['total'] - week0 - s['today']) < 0.02, f'{who}: two hours in, today reads two hours at the top, on its line and in the total ({s["today"]}, {today[1]}, week {week0} to {s["total"]})')
        await shot(pg, 'clock_in')

        # ---- 3. Clock Out asks: Lunch, Break or Done for the Day
        await at(pg, '12:00')
        await tap(pg, '#fa-clock [data-fck-go="out"]', 700)
        opts = await pg.evaluate("() => [...document.querySelectorAll('#mbm [data-tko]')].map((b) => b.querySelector('b').innerText.trim())")
        step(opts == ['Lunch', 'Break', 'Done for the Day'], f'{who}: Clock Out asks which ({opts})')
        await shot(pg, 'clock_out_asks')
        await tap(pg, '#mbm [data-tko="lunch"]', 700)
        s = await pg.evaluate(PAGE)
        g = await pg.evaluate(LOOK)
        step(g['arc'] == '#a85f00' and g['todayBar'] == '#a85f00', f'{who}: on lunch the ring and today\'s bar turn amber ({g["arc"]}, {g["todayBar"]})')
        h_lunch = s['today']
        step(s['state'] == 'lunch' and s['say'].startswith('On lunch since') and s['btn'] == ['Clock In'] and s['asks'] == 0, f'{who}: on lunch the page says so once, and the one button is Clock In ({s["say"]}, {s["btn"]}, {s["asks"]} cards)')
        await at(pg, '12:20')
        s = await pg.evaluate(PAGE)
        step(abs(s['today'] - h_lunch) < 0.011, f'{who}: lunch does not add to today\'s hours ({h_lunch} then {s["today"]})')
        await shot(pg, 'clock_lunch')
        await tap(pg, '#fa-clock [data-fck-go="back"]', 700)
        o = await pg.evaluate(OPEN)
        s = await pg.evaluate(PAGE)
        step(s['state'] == 'in' and o and o['pauses'] == [['lunch', True]], f'{who}: Clock In ends lunch and he is on the clock again ({s["say"]}, {o and o["pauses"]})')

        # ---- 4. Done for the Day: the day sheet; a day not sent is asked for here
        await at(pg, '15:30')
        await tap(pg, '#fa-clock [data-fck-go="out"]', 700)
        await tap(pg, '#mbm [data-tko="done"]', 2500)
        o = await pg.evaluate(OPEN)
        sheet = await pg.evaluate("() => { const m = document.getElementById('mbm'); return m && m.getClientRects().length ? (m.innerText || '').trim().split('\\n')[0] : ''; }")
        step(o is None and bool(sheet), f'{who}: Done for the Day clocks him out and opens the day sheet ({sheet!r})')
        if sheet:
            await pg.evaluate("() => { try { mbCloseModal(); } catch (e) {} render(); }")
            await pg.wait_for_timeout(400)
        if (await pg.evaluate("() => faScr")) != 'clock':
            await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        s = await pg.evaluate(PAGE)
        card = await pg.evaluate("() => { const c = document.querySelector('#fa-clock [data-fck-unsent]'); return c ? c.innerText.trim().split('\\n')[0] : ''; }")
        step(s['state'] == 'out' and s['btn'] == ['Clock In'] and 'not sent' in card, f'{who}: closing the sheet without sending leaves one question on the Clock page ({card!r})')
        step(s['today'] > 7 and abs(s['total'] - week0 - s['today']) < 0.02, f'{who}: the day he worked is on its line and in the total ({s["today"]} h, week {s["total"]})')
        await shot(pg, 'clock_unsent')
        await tap(pg, '#fa-clock [data-fck-finish]', 900)
        sheet2 = await pg.evaluate("() => { const m = document.getElementById('mbm'); return m && m.getClientRects().length ? (m.innerText || '').trim().split('\\n')[0] : ''; }")
        step(bool(sheet2), f'{who}: Finish the Day opens the day sheet again ({sheet2!r})')
        await pg.evaluate("() => { try { mbCloseModal(); } catch (e) {} }")

        # ---- 5. the week opens My Hours; Back returns
        if (await pg.evaluate("() => faScr")) != 'clock':
            await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        await tap(pg, '#fa-clock [data-fck-hours]')
        h = await pg.evaluate("() => ({ scr: faScr, total: +(document.querySelector('[data-ff-total]') || { dataset: {} }).dataset.ffTotal })")
        step(h['scr'] == 'hours' and abs(h['total'] - s['total']) < 0.011, f'{who}: the week opens My Hours, the same total ({h})')
        await tap(pg, '#fa-top [data-fa-back]')
        step((await pg.evaluate("() => faScr")) == 'clock', f'{who}: Back returns to the Clock')

        # ---- 6. automatic clock-in: off, one quiet row here and one switch in Settings; the notice opens first
        auto = await pg.evaluate("() => ({ row: !!document.querySelector('#fa-clock [data-fck-auto]'), acked: tkgAcked(currentUser()) })")
        step(auto['row'] and not auto['acked'], f'{who}: with automatic clock-in off, the page offers it in one row ({auto})')
        await tap(pg, '#fa-clock [data-fck-auto]', 700)
        note = await pg.evaluate("() => { const m = document.getElementById('mbm'); return m && m.getClientRects().length ? (m.innerText || '').trim().slice(0, 60) : ''; }")
        step(bool(note), f'{who}: the row opens the notice to read first ({note!r})')
        await pg.evaluate("() => { try { mbCloseModal(); } catch (e) {} }")
        await pg.evaluate("() => faGoOwn('settings')")
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("() => { const b = document.querySelector('#fa-settings [data-fck-autoset]'); return b ? b.dataset.fckAutoset + ': ' + b.innerText.trim().replace(/\\n/g, ' / ') : ''; }")
        step(st.startswith('off: Automatic Clock-In'), f'{who}: Settings has the one switch ({st})')

        # ---- 7. the foreman: the same page, and his hours to approve, the To Do's number
        who = 'the foreman'
        await sign_in(pg, 'u_angel')
        await pg.evaluate("() => faGoOwn('todo')")
        await pg.wait_for_timeout(300)
        n_todo = await pg.evaluate("() => +((document.querySelector('#fa-todo [data-ff-hrsn]') || {}).innerText || 0)")
        await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        s = await pg.evaluate(PAGE)
        n_clock = await pg.evaluate("() => [...document.querySelectorAll('#fa-clock [data-fck-apprn]')].reduce((a, x) => a + +x.innerText, 0)")
        step(s['own'] and s['btn'] == ['Clock In'] and s['prim'] == ['Clock In'] and s['tasks'] == 0, f'{who}: the same simple page, no task list on it ({s["btn"]}, {s["tasks"]} task rows)')
        step(n_clock == n_todo and n_todo >= 1, f'{who}: Hours to Approve shows the To Do\'s number ({n_clock} and {n_todo})')
        await shot(pg, 'clock_foreman')
        await tap(pg, '#fa-clock [data-ff-hrsjob]', 900)
        v = await pg.evaluate("() => ({ scr: faScr, view: view, back: !!document.querySelector('#fa-top [data-fa-back]') })")
        step(v['scr'] == 'host' and v['view'] == 'fcrew' and v['back'], f'{who}: the row opens the hours to approve, with Back ({v})')

        # ---- 8. the PM: no employee record in the demo, so the page says so, and Team Hours is one tap away
        who = 'the PM'
        await sign_in(pg, 'u_alan')
        await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        pm = await pg.evaluate("() => ({ scr: faScr, noemp: !!document.querySelector('#fa-clock [data-fck-noemp]'), emp: !!myEmp(), team: !!document.querySelector('#fa-clock [data-fck-team]'), btn: document.querySelectorAll('#fa-clock [data-fck-go]').length })")
        step(pm['scr'] == 'clock' and pm['team'] and (pm['noemp'] != pm['emp']) and (pm['btn'] == 1) == pm['emp'], f'{who}: the Clock page, Team Hours on it, and a clock only if he has an employee record ({pm})')
        await tap(pg, '#fa-clock [data-fck-team]', 900)
        v = await pg.evaluate("() => ({ scr: faScr, view: view, back: !!document.querySelector('#fa-top [data-fa-back]') })")
        step(v['scr'] == 'host' and v['view'] == 'time' and v['back'], f'{who}: Team Hours opens the office\'s page of everyone\'s hours, with Back ({v})')

        # ---- 9. the platform's own Clock page is unchanged with the field app off
        who = 'the platform'
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} if (typeof faMem !== 'undefined') faMem = null; signIn('u_alberto'); render(); view = 'time'; render(); }")
        await pg.wait_for_timeout(500)
        off = await pg.evaluate("() => ({ on: faOn(), page: !!document.getElementById('fa-clock'), card: !!document.getElementById('clock-card'), btn: !!document.getElementById('clock-in') || !!document.getElementById('clock-out') })")
        step(not off['on'] and not off['page'] and off['card'] and off['btn'], f'{who}: with the field app off, its Clock page is as it was ({off})')

        step(not errs, f'no script errors ({errs[:2]})')
        await b.close()
    n = sum(1 for _ in FAILS)
    print('%d failed' % n if n else 'ALL PASS')
    sys.exit(1 if n else 0)

asyncio.run(main())
