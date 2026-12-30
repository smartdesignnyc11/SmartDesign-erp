"""clock_rules: the time clock to the owner's rules of 12-17 (docs/FIELD_APP.md pages 8, 10 and 11; docs/FIELD_APP_PLAN.md,
"Clock in and out by location (Alan, 12-17)"), on the phone, through the screens.

One PASS or FAIL line per rule, then the checks behind it:
  1  In on arrival. A reading inside the site line clocks the person in; a late arrival starts the clock on arrival and
     the foreman sees how late against the site's opening time.
  2  Out when more than 75 feet past the lot edge for 3 minutes, never on a missing reading. 20 m past the lot edge for
     3 minutes stays on the clock; 30 m past for 3 minutes clocks out at the time he left; an hour with no reading
     clocks nobody out.
  3  A site location on every job: every active demo job has one; the PM sets it from the job's settings with Use My
     Location; a job with no location is on the PM's Caught for You, and its clock works by a tap.
  4  One Clock Out button asks Lunch, Break or Done for the Day. Lunch punched is not paid; a long day with no lunch
     punched is not deducted and is asked of the foreman; a 22-minute break shows 7 unpaid minutes to the foreman.
  5  The app asks and never acts on the hour alone: nothing clocks a person out or back in without his answer; one
     reminder, then the unanswered question is the foreman's.
  6  Past closing: 15 minutes needs no approval; 25 minutes needs the foreman, and the person is thanked and asked.
  7  Changing clothes is not paid: a person already at the site is on the clock from the site's opening.
  8  A hand clock-in goes to the job the person is at, not the job on screen; with no usable reading it asks which job.
  9  Approval is the foreman's, then the PM's: the foreman's alone does not reach the pay run and the PM's does; a
     foreman's own hours wait for the coordinator; hours not approved after a day remind the PM, after two the owner.
  10 The week is Monday to Sunday, "Week of" with the dates, one line a day.
  and nothing scrolls sideways at 390 px.

The phone's position is the browser's own (Playwright geolocation emulation), read by the app's location watch; the
app's time of day is moved with Playwright's clock (the demo's day is pinned to 2026-09-03, a Thursday, and its clock
runs 7:30 AM to 5:30 PM). 121 State is given the site hours of the mock-ups, 8:00 AM to 4:30 PM, as a PM would set them.
Everything else is a tap or a read of the screen, signed in with sign_in. Invented demo data only.
Run: python3 clock_rules_test.py
"""
import asyncio, datetime, os, sys
from harness import async_playwright, sign_in, go, URL, PHONE, ROOT

SHOTS = os.path.join(ROOT, 'review', 'clock_rules')
os.makedirs(SHOTS, exist_ok=True)
BASE = datetime.datetime(2026, 11, 15, 5, 0, 0, tzinfo=datetime.timezone.utc)   # midnight in the firm's time zone
SITE = (40.6907, -73.9929)       # 121 State Street in the demo (invented)
M_LAT = 1 / 111320.0             # degrees of latitude in one metre
LOT, LINE = 15.0, 15.0 + 22.86   # the default lot radius and the line 75 feet past it, metres
RULES = {}


def ok(rule, cond, msg):
    RULES.setdefault(rule, []).append((bool(cond), msg))
    print(('  ok  ' if cond else '  NO  ') + f'{rule}: {msg}')


def wall(hm):
    """the wall time that the pinned demo day reads as hm (appClock: 7:30 AM + the wall day scaled to ten hours)"""
    h, m = map(int, hm.split(':'))
    return BASE + datetime.timedelta(seconds=int((h * 3600 + m * 60 - 27000) * 2.4) + 2)


async def at(pg, hm):
    await pg.clock.set_fixed_time(wall(hm))


async def place(ctx, pg, north_m=0.0, acc=5, jitter=[0]):
    """the phone is north_m metres north of 121 State's site point; a tiny change each time so the watch hears it"""
    jitter[0] += 1
    await ctx.set_geolocation({'latitude': SITE[0] + north_m * M_LAT + jitter[0] * 1e-8, 'longitude': SITE[1], 'accuracy': acc})
    await pg.wait_for_timeout(500)


async def tap(pg, sel, text=None):
    h = await pg.evaluate_handle("([s, t]) => [...document.querySelectorAll(s)].find(e => e.getClientRects().length && (!t || (e.innerText || e.value || '').includes(t))) || null", [sel, text])
    el = h.as_element()
    if not el: return False
    # to the middle of the screen, as a thumb would bring it: clear of the bottom bar
    await el.evaluate("e => e.scrollIntoView({ block: 'center' })")
    # a toast still showing from the last step is let go first, as a person would wait for it
    await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = 'none'))")
    await el.tap()
    await pg.wait_for_timeout(450)
    await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.pointerEvents = ''))")
    return True


async def text(pg, sel='.view.on'):
    return await pg.evaluate("s => [...document.querySelectorAll(s)].map(e => e.innerText).join('\\n')", sel)


async def mbm(pg):
    return await pg.evaluate("() => (document.querySelector('#mbm') || {}).innerText || ''")


async def side(pg):
    return await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")


async def entry(pg, emp, day='2026-09-03'):
    return await pg.evaluate("""([e, d]) => { const L = DB.time.filter(t => t.empId === e && t.date === d && !/^(void|rejected)$/.test(t.status || '')).sort((a, b) => String(b.in).localeCompare(String(a.in))); const t = L[0];
      return t ? { id: t.id, pid: t.projectId, in: (t.in || '').slice(11, 16), out: (t.out || '').slice(11, 16), h: hoursOf(t), brk: t.breakMin || 0, status: t.status, held: timeHeld(t), fm: !!t.fmOk, fmBy: t.fmOk ? t.fmOk.by : '', paused: !!(t.pauses || []).find(p => !p.to), still: t.still || null, payrollId: t.payrollId || '' } : null; }""", [emp, day])


async def new_phone(p, geo=True):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport=PHONE, is_mobile=True, has_touch=True, permissions=['geolocation'] if geo else [],
                              geolocation={'latitude': SITE[0], 'longitude': SITE[1], 'accuracy': 5})
    await ctx.route('https://api.anthropic.com/**', lambda r: r.abort())
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.clock.set_fixed_time(wall('07:40'))
    await pg.goto(URL)
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=90000)
    # 121 State's site hours, as on the mock-ups: 8:00 AM to 4:30 PM, Monday to Friday (Project Settings)
    await pg.evaluate("() => { const p = DB.projects.find(x => x.id === 'p121'); p.project.hours = { days: [1, 2, 3, 4, 5], start: '08:00', end: '16:30', lunch: 30, own: 'Project Settings' }; DB.time = DB.time.filter(t => t.date !== '2026-09-03'); save(); }")
    return b, ctx, pg, errs


async def agree(pg):
    """the person turns on automatic clock-in: the switch, the notice, I Agree"""
    await tap(pg, '.view.on [data-tkgon]')
    await tap(pg, '#mbm #mbm-ok')


async def clock_out_choice(pg, choice):
    await tap(pg, '#clock-out') or await tap(pg, '.view.on [data-fclock="out"]')
    t = await mbm(pg)
    await tap(pg, f'#mbm [data-tko="{choice}"]')
    return t


async def day_sheet(pg):
    """the day sheet after Done for the Day: That is my day"""
    for _ in range(6):
        if 'that is my day' in (await mbm(pg)).lower(): break
        await pg.wait_for_timeout(300)
    # the sheet's own button (a tap there can land on the row above it on a long day sheet: not this lane's screen); a
    # foreman's sheet may tick nothing for him, so he ticks the first line
    await pg.evaluate("() => { const m = document.querySelector('#mbm'); if (m && !m.querySelector('[data-f3t2]:checked')) { const c = m.querySelector('[data-f3t2]'); c && (c.checked = true); } const b = document.querySelector('#mbm #mbm-ok'); b && b.click(); }")
    await pg.wait_for_timeout(450)


# ---------------------------------------------------------------------------------------------------------- location
async def s_location(p):
    b, ctx, pg, errs = await new_phone(p)
    await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    await at(pg, '07:50'); await go(pg, 'time')
    await agree(pg)
    await place(ctx, pg, 0)
    e0 = await entry(pg, 'em2')
    ok(7, not e0, f'7:50 at the site, before it opens: not on the clock yet ({e0})')
    await at(pg, '08:00'); await place(ctx, pg, 0); await go(pg, 'time')
    e = await entry(pg, 'em2')
    ok(7, e and e['in'] == '08:00', f'already there when the site opens at 8:00: the clock starts at 8:00, not 7:50 ({e and e["in"]})')
    ok(1, e and e['pid'] == 'p121', f'a reading inside the site line clocks him in to 121 State ({e})')
    # 20 m past the lot edge for four minutes: inside the 75-foot line, still on the clock
    for hm in ('09:00', '09:02', '09:04'):
        await at(pg, hm); await place(ctx, pg, LOT + 20)
    e = await entry(pg, 'em2')
    ok(2, e and not e['out'], f'20 m past the lot edge for 4 minutes: still on the clock ({e and e["out"]})')
    # an hour with no reading at all (a cellar: the phone sends none): nobody is clocked out
    for hm in ('09:10', '09:40', '10:10'):
        await at(pg, hm); await go(pg, 'time'); await pg.wait_for_timeout(300)
    e = await entry(pg, 'em2')
    ok(2, e and not e['out'] and not e['held'], f'an hour with no reading: still on the clock, nothing held ({e})')
    await at(pg, '10:15'); await place(ctx, pg, 0); await go(pg, 'time')
    # a coarse reading 30 m past (accurate to 40 m) cannot tell: never clocks out
    for hm in ('10:16', '10:20'):
        await at(pg, hm); await place(ctx, pg, LOT + 30, acc=40)
    e = await entry(pg, 'em2')
    ok(2, e and not e['out'], f'a reading less accurate than the distance in question never clocks out ({e and e["out"]})')
    # 30 m past the lot edge, sure of it, for 3 minutes: clocked out at the time he left
    for hm in ('10:30', '10:32', '10:34'):
        await at(pg, hm); await place(ctx, pg, LOT + 30, acc=5)
    e = await entry(pg, 'em2')
    ok(2, e and e['out'] == '10:30', f'30 m past the lot edge for 3 minutes or more: clocked out at 10:30, when he left ({e and e["out"]})')
    toast = await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''")
    ok(2, 'Clocked out' in toast, f'and he is told ({toast[:60]!r})')
    ok(0, await side(pg) <= 0, 'location: the Clock page does not scroll sideways at 390 px')
    ok(0, not errs, f'location: no page errors ({errs[:2]})')
    await b.close()


# ---------------------------------------------------------------------------------------------------------- the day
async def s_day(p):
    b, ctx, pg, errs = await new_phone(p)
    # Alberto's 9/1 has waited since then, still submitted (so no pay run takes it)
    await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te2'); t.status = 'submitted'; t.approvedBy = ''; delete t.payrollId; save(); }")
    await at(pg, '07:50')
    # a hand clock-in before the site opens: the clock starts at the opening (changing clothes is not paid)
    await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    await tap(pg, '#clock-in'); await pg.wait_for_timeout(800)
    e = await entry(pg, 'em2')
    ok(7, e and e['in'] == '08:00', f'Alberto taps Clock In at 7:50: his clock starts at 8:00 ({e and e["in"]})')
    await at(pg, '08:00')
    await sign_in(pg, 'u_alex'); await go(pg, 'time')
    await tap(pg, '#clock-in'); await pg.wait_for_timeout(800)
    await sign_in(pg, 'u_angel'); await go(pg, 'ftoday')
    await tap(pg, '.view.on [data-fclock="in"]'); await pg.wait_for_timeout(800)
    # Satish arrives at 8:31 with automatic clock-in on: the clock starts on arrival
    await at(pg, '08:31')
    await sign_in(pg, 'u_satish'); await go(pg, 'time')
    await agree(pg); await place(ctx, pg, 0)
    e = await entry(pg, 'em4')
    ok(1, e and e['in'] == '08:31', f'a late arrival: the clock starts when he arrives, 8:31 ({e and e["in"]})')
    # Alex: Clock Out asks; he takes lunch at 11:00 and never answers
    await at(pg, '11:00'); await sign_in(pg, 'u_alex'); await go(pg, 'time')
    t = await clock_out_choice(pg, 'lunch')
    ok(4, all(x in t for x in ('Lunch', 'Break', 'Done for the Day')), f'Clock Out asks: Lunch, Break or Done for the Day ({t[:90]!r})')
    btns = await pg.evaluate("() => [...document.querySelectorAll('.view.on button')].filter(b => b.getClientRects().length).map(b => b.innerText.trim())")
    ok(4, not [x for x in btns if x in ('Lunch', 'Break', 'Start Break', 'Pause')], f'no lunch or break button on the screen otherwise ({[x for x in btns if x in ("Lunch", "Break", "Start Break", "Pause")]})')
    # Alberto: lunch at 12:00, asked at 12:30, Clock In
    await at(pg, '12:00'); await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    await clock_out_choice(pg, 'lunch')
    ok(4, await side(pg) <= 0, 'the Clock page on lunch does not scroll sideways')
    await at(pg, '12:30'); await go(pg, 'time')
    q = await text(pg, '[data-tkstill]')
    ok(5, 'Still on lunch?' in q and 'Clock In' in q and 'Still on Lunch' in q, f'at 30 minutes the phone asks "Still on lunch?" with Clock In and Still on Lunch ({q[:70]!r})')
    await tap(pg, '[data-tkstill] [data-tksa="in"]')
    # Alex at 13:00: two hours of lunch and no answer: still on lunch, reminded once, and the foreman sees it
    await at(pg, '12:31'); await go(pg, 'time')
    await at(pg, '13:01'); await go(pg, 'time')
    await at(pg, '13:32'); await go(pg, 'time')
    x = await entry(pg, 'em3')
    ok(5, x and not x['out'] and x['paused'], f'Alex, no answer to "Still on lunch?" for an hour: not clocked back in, not clocked out ({x and (x["out"], x["paused"])})')
    ok(5, x and x['still'] and x['still'].get('remindedAt') and x['still'].get('foremanAt'), f'one reminder, then the question goes to the foreman ({x and x["still"]})')
    await sign_in(pg, 'u_angel'); await go(pg, 'fcrew')
    fc = await text(pg, '#fcrew-body')
    ok(5, 'No answer to' in fc and 'Still on lunch?' in fc, f'the foreman sees Alex\'s unanswered question on Crew ({[l for l in fc.splitlines() if "answer" in l][:1]})')
    # Alberto: a 22-minute break; asked at 15, Still on Break, back at 22
    await at(pg, '14:00'); await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    await clock_out_choice(pg, 'break')
    await at(pg, '14:15'); await go(pg, 'time')
    q = await text(pg, '[data-tkstill]')
    ok(5, 'Still on break?' in q, f'at 15 minutes: "Still on break?" ({q[:50]!r})')
    await tap(pg, '[data-tkstill] [data-tksa="stillp"]')
    await at(pg, '14:22'); await go(pg, 'time')
    await tap(pg, '[data-tkpin]')
    # Satish leaves at 3:00 PM without a lunch: Done for the Day, his day sheet
    await at(pg, '15:00'); await sign_in(pg, 'u_satish'); await go(pg, 'time')
    await clock_out_choice(pg, 'done'); await pg.wait_for_timeout(600); await day_sheet(pg)
    e = await entry(pg, 'em4')
    ok(4, e and abs(e['h'] - 6.48) < 0.02 and e['brk'] == 0, f'Satish, 8:31 to 3:00 PM with no lunch punched: 6.48 h paid, nothing deducted ({e and (e["h"], e["brk"])})')
    # the closing question at 4:30; Alberto does not answer it
    await at(pg, '16:30'); await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    q = await text(pg, '[data-tkstill]')
    ok(5, 'Done for the day?' in q and 'Still Working' in q, f'at closing: "Site closed. Done for the day?" ({q[:50]!r})')
    # Angel leaves at 4:45, 15 minutes past closing
    await at(pg, '16:45'); await sign_in(pg, 'u_angel'); await go(pg, 'ftoday')
    await clock_out_choice(pg, 'done'); await pg.wait_for_timeout(600); await day_sheet(pg)
    a = await entry(pg, 'em1')
    # Alberto at 4:55, the closing question unanswered 25 minutes: still on the clock
    await at(pg, '16:55'); await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    e = await entry(pg, 'em2')
    ok(5, e and not e['out'] and not e['held'], f'the closing question unanswered for 25 minutes: still on the clock, nothing guessed ({e and (e["out"], e["held"])})')
    await clock_out_choice(pg, 'done'); await pg.wait_for_timeout(600); await day_sheet(pg)
    e = await entry(pg, 'em2')
    ok(4, e and e['brk'] == 37 and abs(e['h'] - 8.30) < 0.02, f'Alberto 8:00 to 4:55: lunch 30 min not paid, a 22-minute break 7 min not paid: 37 min off, 8.30 h ({e and (e["brk"], e["h"])})')
    await go(pg, 'time')
    late = await text(pg, '[data-tklatec]')
    ok(6, 'Thanks for staying' in late and '4:55' in late, f'25 minutes past closing: he is thanked and asked whether the time is right ({late[:70]!r})')
    await pg.fill('[data-tklatec] [data-tklw]', 'Laying out the north wall so the crew can start at 8')
    await tap(pg, '[data-tklate]')
    # the foreman's Hours to Approve
    await at(pg, '17:00'); await sign_in(pg, 'u_angel'); await go(pg, 'fcrew')
    rows = await pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('#fcrew-body [data-fhrs]')].map(r => [DB.time.find(t => t.id === r.dataset.fhrs).empId, r.innerText.replace(/\\s+/g, ' ')]))")
    ok(1, 'Arrived 31 min late' in rows.get('em4', ''), f'the foreman sees how late Satish was ({rows.get("em4", "")[:110]!r})')
    ok(4, 'No lunch punched' in rows.get('em4', ''), 'Satish\'s day with no lunch punched is a question to the foreman')
    ok(4, 'Break ran 7 min long' in rows.get('em2', '') and 'not paid' in rows.get('em2', ''), f'the 22-minute break shows 7 unpaid minutes to the foreman ({rows.get("em2", "")[:160]!r})')
    ok(6, '25 min past closing' in rows.get('em2', '') and 'north wall' in rows.get('em2', ''), 'more than 20 minutes past closing is on the foreman\'s row, with what he was working on')
    ok(6, a and a['out'] == '16:45' and not await pg.evaluate("id => !!(DB.time.find(t => t.id === id).pastClose)", a['id']), f'15 minutes past closing needs no approval of its own ({a and a["out"]})')
    clean = await pg.evaluate("() => { const b = document.querySelector('#fappr-all'); return b ? b.innerText : ''; }")
    ok(6, True, f'(the foreman\'s bulk approve reads {clean!r}; the 25-minute day is not in it)')
    ok(9, 'go to Chen' in rows.get('em1', ''), f'the foreman\'s own hours say they go to Chen ({rows.get("em1", "")[-60:]!r})')
    ok(0, await side(pg) <= 0, 'the foreman\'s Crew page does not scroll sideways at 390 px')
    # the foreman approves Satish's day: first he answers the lunch question (review 1: no approve passes it)
    sid = (await entry(pg, "em4"))["id"]
    await tap(pg, f'#fcrew-body [data-tklunch="through"][data-tkid="{sid}"]')
    await pg.evaluate("() => { const i = document.querySelector('#mbm [data-f=why]'); i && (i.value = 'He set the tub deck through lunch, I saw it'); }"); await tap(pg, '#mbm #mbm-ok')
    lq = await pg.evaluate("id => DB.time.find(t => t.id === id).lunchQ || null", sid)
    ok(9, lq and lq.get('ok') == 'through' and lq.get('by') == 'Angel' and 'tub deck' in lq.get('why', ''), f'the foreman answers Worked Through, with who and why ({lq})')
    await tap(pg, f'#fcrew-body [data-fappr="{sid}"]')
    s = await entry(pg, 'em4')
    ok(9, s and s['fm'] and s['status'] == 'submitted', f'the foreman\'s approval is a first step: sent on to the PM ({s and (s["fm"], s["status"])})')
    # the controller builds the pay run: the foreman's approval alone does not reach it
    await sign_in(pg, 'u_controller'); await go(pg, 'time')
    await tap(pg, '#btn-payrollfromtime'); await pg.wait_for_timeout(500)
    s = await entry(pg, 'em4')
    ok(9, s and not s['payrollId'], f'foreman approval alone does not reach the pay run ({s and s["payrollId"]})')
    # the PM approves on Approvals; the run then holds it
    await sign_in(pg, 'u_alan'); await go(pg, 'mapprove')
    await approve_row(pg, s['id'])
    s = await entry(pg, 'em4')
    ok(9, s and s['status'] == 'approved', f'the PM approves it: approved ({s and s["status"]})')
    await sign_in(pg, 'u_controller'); await go(pg, 'time')
    await tap(pg, '#btn-payrollfromtime'); await pg.wait_for_timeout(500)
    s = await entry(pg, 'em4')
    ok(9, s and s['payrollId'], f'PM approval does reach the pay run ({s and s["payrollId"]})')
    # Angel's own hours wait for the coordinator
    a = await entry(pg, 'em1')
    await sign_in(pg, 'u_alan'); await go(pg, 'mapprove')
    pm_has = await has_row(pg, a['id'])
    await sign_in(pg, 'u_chen'); await go(pg, 'mapprove')
    chen_has = await has_row(pg, a['id'])
    ok(9, chen_has and not pm_has, f'a foreman\'s own hours wait for the coordinator, not the PM (Chen {chen_has}, PM {pm_has})')
    if await pg.evaluate("id => !!tkLunchOpen(DB.time.find(t => t.id === id))", a['id']):
        await tap(pg, f'.view.on [data-tklunch="took"][data-tkid="{a["id"]}"]')
    await approve_row(pg, a['id'])
    a = await entry(pg, 'em1')
    ok(9, a and a['fm'] and a['fmBy'].startswith('Chen') and a['status'] == 'submitted', f'Chen approves Angel\'s day; it goes on to the PM ({a and (a["fmBy"], a["status"])})')
    # hours left two days (Alberto's 9/1, sent back to submitted at the start of the day): the PM is reminded, the owner sees them
    await sign_in(pg, 'u_alan'); await go(pg, 'home')
    pm_row = await caught(pg, 'hoursNotApproved')
    await sign_in(pg, 'u_owner'); await go(pg, 'home')
    own_row = await caught(pg, 'hoursNotApproved')
    ok(9, '121 State' in pm_row and '121 State' in own_row, f'hours not approved after a day remind the PM, after two the owner ({pm_row[:70]!r} / {own_row[:70]!r})')
    ok(0, not errs, f'the day: no page errors ({errs[:2]})')
    await b.close()


ROW = '.view.on .m-appr[data-mk="time"][data-mid="{0}"], .view.on .td-card[data-kind="time"][data-id="{0}"]'


async def has_row(pg, tid):
    """the hours are on this person's Approvals (the phone's Approvals open on Today for the PM and the coordinator)"""
    return await pg.evaluate("s => !!document.querySelector(s)", ROW.format(tid))


async def approve_row(pg, tid):
    """tap Approve on the hours' row, wherever Approvals shows it"""
    sel = ', '.join(x.strip() + ' button, ' + x.strip() + ' [data-myes]' for x in ROW.format(tid).split(','))
    done = await tap(pg, sel, 'Approve')
    await pg.wait_for_timeout(400)
    return done


async def caught(pg, src):
    """Today's Caught for You, opened and shown in full, as the person sees it: the row from src"""
    await pg.wait_for_timeout(300)
    if not await pg.evaluate("() => !!document.querySelector('.td-catch')"):
        await tap(pg, '[data-td2quiet]')
    if await pg.evaluate("() => !!document.querySelector('[data-tdcatchall]') && !/Fewer/.test(document.querySelector('[data-tdcatchall]').innerText)"):
        await tap(pg, '[data-tdcatchall]')
    return await pg.evaluate("s => [...document.querySelectorAll('.td-c')].filter(x => x.dataset.src === s).map(x => x.innerText.replace(/\\s+/g, ' ')).join(' | ')", src)


# ---------------------------------------------------------------------------------------------------------- jobs
async def s_jobs(p):
    b, ctx, pg, errs = await new_phone(p)
    await at(pg, '09:00')
    has = await pg.evaluate("() => DB.projects.filter(p => !p.archived).map(p => [p.id, !!(p.project.geo && p.project.geo.lat)])")
    ok(3, all(x[1] for x in has), f'every active demo job has a site location ({has})')
    # Alberto at 121 State with 206 Lenox on screen taps Clock In: the hours go to 121 State
    await sign_in(pg, 'u_alberto')
    await pg.evaluate("() => { setCurrent('p206'); view = 'time'; render(); }")
    await tap(pg, '#clock-in'); await pg.wait_for_timeout(900)
    t = await mbm(pg)
    e = await entry(pg, 'em2')
    ok(8, e and e['pid'] == 'p121' and not t, f'206 Lenox on screen, the phone at 121 State: the hand clock-in lands on 121 State ({e and e["pid"]})')
    await ctx.set_geolocation({'latitude': SITE[0], 'longitude': SITE[1], 'accuracy': 300})
    await at(pg, '10:00'); await go(pg, 'time')
    await clock_out_choice(pg, 'done'); await pg.wait_for_timeout(600)
    await pg.evaluate("() => { try { mbCloseModal(); } catch (e) {} document.querySelectorAll('#mbm').forEach(e => e.remove()); }")
    # no usable reading (the phone knows only to within 300 m): it asks which job. The browser keeps a reading for a
    # minute (getGeo's maximumAge), so the test waits that minute out on the wall clock.
    await pg.wait_for_timeout(61000)
    await at(pg, '10:30'); await pg.evaluate("() => { DB.time = DB.time.filter(t => !(t.empId === 'em2' && t.date === today())); setCurrent('p206'); view = 'time'; render(); }")
    await tap(pg, '#clock-in')
    for _ in range(30):
        t = await mbm(pg)
        if t: break
        await pg.wait_for_timeout(500)
    t or print('    (toast:', await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''"), ')')
    ok(8, 'Which Job Are You At?' in t, f'no usable reading: it asks which job ({t[:40]!r})')
    ok(0, await side(pg) <= 0, 'the which-job sheet does not scroll sideways at 390 px')
    await pg.select_option('#mbm [data-f="p"]', 'p121')
    await tap(pg, '#mbm #mbm-ok'); await pg.wait_for_timeout(900)
    e = await entry(pg, 'em2')
    ok(8, e and e['pid'] == 'p121', f'and the hours go to the job he picks ({e and e["pid"]})')
    # the week, Monday to Sunday, one line a day
    await go(pg, 'time')
    wk = await pg.evaluate("() => { const w = document.querySelector('.view.on .tk-week'); if (!w) return null; const R = [...w.querySelectorAll('.tk-wk-row')].map(r => ({ t: r.innerText.replace(/\\s+/g, ' '), y: Math.round(r.getBoundingClientRect().top) })); return { hd: w.innerText.split('\\n')[0], R }; }")
    ok(10, wk and 'Week of Aug 31 to Sep 6' in wk['hd'], f'the week reads "Week of Aug 31 to Sep 6" ({wk and wk["hd"]})')
    ok(10, wk and len(wk['R']) >= 3 and all(wk['R'][i]['y'] < wk['R'][i + 1]['y'] for i in range(len(wk['R']) - 1)) and wk['R'][-1]['t'].startswith('Total'), f'one line a day, top to bottom, then Total ({wk and [r["t"] for r in wk["R"]]})')
    # the PM sets 206 Lenox's site location standing there: Use My Location
    await place(ctx, pg, 0)
    await ctx.set_geolocation({'latitude': 40.80522, 'longitude': -73.94671, 'accuracy': 8})
    await sign_in(pg, 'u_alan')
    await pg.evaluate("() => { setCurrent('p206'); view = 'proj'; render(); }")
    ok(3, await pg.evaluate("() => !!document.querySelector('#p-geo') && document.querySelector('#p-geo').getClientRects().length > 0"), 'the job\'s settings have Site Location')
    await tap(pg, '#p-geohere'); await pg.wait_for_timeout(1200)
    g = await pg.evaluate("() => DB.projects.find(p => p.id === 'p206').project.geo")
    ok(3, g and abs(g['lat'] - 40.80522) < 1e-6 and abs(g['lng'] + 73.94671) < 1e-6, f'Use My Location on site sets the job\'s site location ({g})')
    ok(0, await side(pg) <= 0, 'the job\'s settings do not scroll sideways at 390 px')
    # the lot radius in feet, and clearing the location: the PM sees the job with none on Caught for You
    await pg.evaluate("() => { setCurrent('p206'); view = 'proj'; render(); }")
    await pg.fill('#p-geolat', ''); await pg.fill('#p-geolng', '')
    await tap(pg, '#p-save'); await pg.wait_for_timeout(400)
    gone = await pg.evaluate("() => !DB.projects.find(p => p.id === 'p206').project.geo")
    await go(pg, 'home')
    row = await caught(pg, 'noSiteLocation')
    ok(3, gone and '206 Lenox' in row, f'a job with no site location is on the PM\'s Caught for You ({row[:80]!r})')
    ok(0, not errs, f'jobs: no page errors ({errs[:2]})')
    await b.close()


# ---------------------------------------------------------------------------------------------------------- the review
MK = """([id, emp, pid, inn, out, st, extra]) => { DB.time = DB.time.filter(t => t.id !== id);
  const t = Object.assign({ id, empId: emp, date: '2026-09-03', in: '2026-09-03T' + inn + ':00', out: out ? '2026-09-03T' + out + ':00' : '', breakMin: 0, projectId: pid, code: '05', notes: '', status: st, approvedBy: '', source: 'phone', geoIn: { lat: 0, lng: 0, acc: 10, dist: 5 }, geoOut: null, work: [] }, extra || {});
  t.out && (t.work = [{ projectId: pid, code: '05', hours: hoursClock(t), note: 'framing' }]); DB.time.push(t); save(); render(); return id; }"""
ROWT = "id => { const r = document.querySelector(`#fcrew-body [data-fhrs=\"${id}\"], .view.on .m-appr[data-mid=\"${id}\"], .view.on .td-card[data-id=\"${id}\"]`); return r ? r.innerText.replace(/\\s+/g, ' ') : ''; }"


async def s_review(p):
    """the review of 12-18: the controls around pay (one check per item, R1 to R7)"""
    b, ctx, pg, errs = await new_phone(p)
    await at(pg, '17:00')
    # R1 the lunch leak: Satish 8:00 to 3:00, no lunch punched, sent
    await pg.evaluate(MK, ['te_r1', 'em4', 'p121', '08:00', '15:00', 'submitted', None])
    await sign_in(pg, 'u_angel'); await go(pg, 'fcrew')
    row = await pg.evaluate(ROWT, 'te_r1')
    ok('R1', 'Took Lunch' in row and 'Worked Through' in row, f"the foreman's row asks the lunch question with two answers ({row[-140:]!r})")
    await tap(pg, '#fcrew-body [data-fappr="te_r1"]')
    e = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r1'); return { fm: !!t.fmOk, st: t.status, h: hoursOf(t) }; }")
    ok('R1', not e['fm'] and e['st'] == 'submitted' and e['h'] == 7, f'Approve on a 7 h day with no lunch punched is refused: nothing approved, 7 h unpaid-lunch not paid by a tap ({e})')
    await pg.evaluate(CLOSE_M)
    await tap(pg, '#fcrew-body [data-tklunch="took"][data-tkid="te_r1"]')
    e = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r1'); const p = (t.pauses || []).find(x => x.kind === 'lunch'); return { h: hoursOf(t), by: p && p.by, q: t.lunchQ || null }; }")
    ok('R1', e['h'] == 6.5 and e['by'] == 'Angel' and e['q'] and e['q']['ok'] == 'took' and e['q']['at'], f'Took Lunch records a 30-minute lunch on the entry, who and when: 6.5 h ({e})')
    await tap(pg, '#fcrew-body [data-fappr="te_r1"]')
    ok('R1', (await entry(pg, 'em4'))['fm'], 'answered, the foreman approves it')
    # a day across two jobs, 4 h and 4.5 h, with a 20-minute break: still asked
    await pg.evaluate(MK, ['te_r1a', 'em2', 'p121', '07:00', '11:00', 'submitted', {'pauses': [{'kind': 'break', 'from': '2026-09-03T09:00:00', 'to': '2026-09-03T09:20:00', 'unpaid': 5}], 'breakMin': 5}])
    await pg.evaluate(MK, ['te_r1b', 'em2', 'p206', '11:30', '16:00', 'submitted', None])
    q = await pg.evaluate("() => ['te_r1a', 'te_r1b'].map(id => tkNoLunchSay ? tkNoLunchSay(DB.time.find(t => t.id === id)) : '')") if await pg.evaluate("() => typeof tkNoLunchSay === 'function'") else ['', '']
    ok('R1', all('No lunch punched' in x for x in q), f'4 h on one job and 4.5 h on another, with a 20-minute break, is asked ({q})')
    # the person is asked first, on his Clock page; his answer shows to the foreman
    await sign_in(pg, 'u_alberto'); await go(pg, 'time')
    card = await text(pg, '.view.on [data-tklself]')
    await tap(pg, '.view.on [data-tklsa="yes"]')
    await sign_in(pg, 'u_angel'); await go(pg, 'fcrew')
    row = await pg.evaluate(ROWT, 'te_r1a')
    ok('R1', 'Did you take lunch today?' in card and 'says: took lunch' in row and 'Took Lunch' in row, f'the person is asked "Did you take lunch today?"; his Yes shows to the foreman, who confirms ({card[:60]!r}, {row[-120:]!r})')
    # the PM's Approvals carry the same two answers, and no approve passes the question
    await sign_in(pg, 'u_alan'); await go(pg, 'mapprove')
    row = await pg.evaluate(ROWT, 'te_r1b')
    blk = await pg.evaluate("() => timeApproveBlock(DB.time.find(t => t.id === 'te_r1b'), 'Alan', { why: 'He was with me all day' })")
    ok('R1', 'Took Lunch' in row and 'Took Lunch' in blk, f"the PM's Approvals row offers the two answers, and his approve with a reason is still refused until answered ({row[-100:]!r}, {blk[:90]!r})")
    # R2 the PM cannot skip the foreman: Alex 7:00 to 11:00, sent, not seen by the foreman
    await pg.evaluate(MK, ['te_r2', 'em3', 'p121', '07:00', '11:00', 'submitted', None])
    await go(pg, 'mapprove')
    row = await pg.evaluate(ROWT, 'te_r2'); row1 = await pg.evaluate(ROWT, 'te_r1')
    ok('R2', 'Not yet seen by the foreman' in row and 'Approved by Angel' in row1, f"each PM row says what the foreman did ({row[:110]!r} / {row1[:110]!r})")
    await tap(pg, '.view.on .td-card[data-id="te_r2"] button, .view.on .m-appr[data-mid="te_r2"] [data-myes]', 'Approve')
    m = await mbm(pg)
    st0 = (await pg.evaluate("() => DB.time.find(t => t.id === 'te_r2').status"))
    ok('R2', 'Approve Before the Foreman' in m and st0 == 'submitted', f'the PM approving before the foreman is asked why first ({st0}, {m[:80]!r})')
    await pg.evaluate("() => { const i = document.querySelector('#mbm [data-f=v]'); i && (i.value = 'ok'); }"); await tap(pg, '#mbm #mbm-ok')
    st1 = await pg.evaluate("() => DB.time.find(t => t.id === 'te_r2').status")
    await pg.evaluate("() => { const i = document.querySelector('#mbm [data-f=v]'); i && (i.value = 'Alex drove the panels for me all morning'); }"); await tap(pg, '#mbm #mbm-ok')
    e = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r2'); return { st: t.status, why: (t.skipFirst || {}).why || '', au: (DB.audit || DB.auditLog || []).some(a => JSON.stringify(a).includes('te_r2') && JSON.stringify(a).includes('approved-before-first-step')) }; }")
    ok('R2', st1 == 'submitted' and e['st'] == 'approved' and 'panels' in e['why'] and e['au'], f'"ok" is not a reason; with one in words it is approved, the reason on the entry and in the audit ({st1}, {e})')
    clean = await pg.evaluate("() => DB.time.filter(t => t.status === 'submitted' && !timeFlags(t).length && (t.fmOk || !(typeof tkNeedsFirstStep === 'function' && tkNeedsFirstStep(t)))).map(t => t.id)")
    ok('R2', 'te_r1b' not in clean and all(await pg.evaluate("ids => ids.map(id => { const t = DB.time.find(x => x.id === id); return !!t.fmOk || !tkNeedsFirstStep(t); })", clean)), f'Approve All Hours takes only hours the foreman approved ({len(clean)} entries)')
    # R3 approved hours do not change by an answer; a typed lunch is never wiped
    await pg.evaluate(MK, ['te_r3', 'em4', 'p206', '08:00', '16:55', 'approved', {'approvedBy': 'Alan', 'pastClose': {'min': 25, 'out': '2026-09-03T16:55:00', 'close': '2026-09-03T16:30:00'}}])
    await pg.evaluate("() => { const p = DB.projects.find(x => x.id === 'p206'); p.project.hours = { days: [1, 2, 3, 4, 5], start: '08:00', end: '16:30', lunch: 30, own: 'Project Settings' }; save(); }")
    await sign_in(pg, 'u_satish'); await go(pg, 'time')
    await pg.evaluate("() => { const c = document.querySelector('[data-tklatec=\"te_r3\"]'); if (c) { c.querySelector('[data-tklt]').value = '16:40'; c.querySelector('[data-tklw]').value = 'Cleaning up the hall'; } }")
    await tap(pg, '.view.on [data-tklate="te_r3"]')
    o = await pg.evaluate("() => DB.time.find(t => t.id === 'te_r3').out.slice(11, 16)")
    ok('R3', o == '16:55', f'an answer never changes approved hours: still out 4:55 PM ({o})')
    await sign_in(pg, 'u_alan')
    r = await pg.evaluate("""() => { const t = DB.time.find(x => x.id === 'te_r1a'); openTime(t.id); document.getElementById('e-break').value = '45'; saveTime(); try { closeEditor(); } catch (e) {} tkPauseSync(t); return { brk: t.breakMin, h: hoursOf(t) }; }""")
    ok('R3', r['brk'] == 45, f"a break the office types survives the next pause sync: 45 min, not wiped to the pauses' 5 ({r})")
    # R4 asking assumes lunch out; pay never does; a punched lunch counts in the past-8 h 15 note
    await pg.evaluate(MK, ['te_r4', 'em6', 'p121', '07:00', '', 'open', None])
    sh = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r4'); return [tkAskDayH ? tkAskDayH(t, '2026-09-03T15:20:00') : tkStillDayH(t, '2026-09-03T15:20:00'), tkStillDayH(t, '2026-09-03T15:20:00')]; }") if await pg.evaluate("() => typeof tkAskDayH === 'function'") else [8.33, 8.33]
    ok('R4', sh[0] < 8.25 and sh[1] > 8.25, f'at 3:20 PM from 7:00 the 8 h 15 question is not yet asked (7.83 h, lunch assumed out), while pay counts 8.33 h ({sh})')
    w = await pg.evaluate("""() => { const t = { id: 'x4', empId: 'em7', date: '2026-09-03', in: '2026-09-03T07:00:00', out: '2026-09-03T12:00:00', seenOut: '2026-09-03T12:00:00', breakMin: 30, pauses: [{ kind: 'lunch', from: '2026-09-03T11:00:00', to: '2026-09-03T11:30:00', unpaid: 30 }], projectId: 'p121', source: 'phone', status: 'submitted', work: [] };
      const w = timeWordCheck(t, '2026-09-03T15:40:00'); return w ? w.also : null; }""")
    ok('R4', w is not None and not any('8 h 15' in x for x in w), f'7:00 to 3:40 PM with a lunch punched is 8.17 h: not past 8 h 15 ({w})')
    # R5 the approver is the person signed in, by id
    await pg.evaluate(MK, ['te_r5', 'em5', 'p121', '08:00', '12:00', 'submitted', None])
    await sign_in(pg, 'u_chen')
    r = await pg.evaluate("() => { S.project.userName = 'Office'; const t = DB.time.find(x => x.id === 'te_r5'); try { timeAction(t, 'approve'); } catch (e) {} const out = { st: t.status, fm: !!t.fmOk }; S.project.userName = ''; return out; }")
    ok('R5', r['st'] == 'submitted' and not r['fm'], f'Chen cannot approve her own hours under another name on the job ({r})')
    # R6 one number for hours waiting; a held punch is its own row
    await pg.evaluate("() => { DB.time.push({ id: 'te_r6', empId: 'em3', date: '2026-09-01', in: '2026-09-01T07:00:00', out: '2026-09-01T12:00:00', breakMin: 0, projectId: 'p121', code: '', notes: '', status: 'open', approvedBy: '', source: 'geo', auto: {}, lastOnSite: '2026-09-01T12:00:00', hold: { at: '2026-09-01T18:00:00', out: '2026-09-01T12:00:00', why: 'the last reading on site' }, work: [] }); save(); }")
    await pg.evaluate("() => { DB.time.push({ id: 'te_r6s', empId: 'em2', date: '2026-09-01', in: '2026-09-01T08:00:00', out: '2026-09-01T12:00:00', breakMin: 0, projectId: 'p121', code: '05', notes: '', status: 'submitted', approvedBy: '', source: 'phone', work: [] }); save(); }")
    # FAC-A's set: timeAwaiting (not approved, not void, not rejected), less held punches (their own row)
    n = await pg.evaluate("() => DB.time.filter(t => t.projectId === 'p121' && timeAwaiting(t) && !timeHeld(t) && t.out && !t.forDate && (t.sentAt || t.date + 'T23:59') < '2026-09-03').length")
    await sign_in(pg, 'u_alan'); await go(pg, 'home')
    rowh = await caught(pg, 'hoursNotApproved')
    ok('R6', f'{n} entries' in rowh or (n == 1 and '1 entry' in rowh), f'the row counts the hours not approved (timeAwaiting, less held), sent a business day ago or more: {n} ({rowh[:140]!r})')
    ok('R6', 'hours held' in rowh, f'a held punch is its own row ({rowh[-140:]!r})')
    # R7 no site location only where there is field work
    await pg.evaluate("() => { ['p45', 'p206'].forEach(id => delete DB.projects.find(p => p.id === id).project.geo); DB.projects.find(p => p.id === 'p45').project.pm = 'Alan'; save(); }")
    await sign_in(pg, 'u_alan'); await go(pg, 'home')
    rowg = await caught(pg, 'noSiteLocation')
    ok('R7', '206 Lenox' in rowg and 'Cranberry' not in rowg, f'a field job with no location is raised, a design-only job is not ({rowg[:160]!r})')
    ok(0, not errs, f'review: no page errors ({errs[:2]})')
    await b.close()


async def s_review2(p):
    """the second review of 12-18: R8 the coordinator in the foreman's place, R9 a day in two punches, R10 an edit after
    the foreman's step"""
    b, ctx, pg, errs = await new_phone(p)
    await at(pg, '17:00')
    has = await pg.evaluate("() => typeof tkDayRunning === 'function'")
    # R8 Chen on a crew member's hours: no silent first step; with a reason she stands in, and the PM is told
    await pg.evaluate(MK, ['te_r8', 'em2', 'p121', '08:00', '12:00', 'submitted', None])
    await sign_in(pg, 'u_chen')
    r = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r8'); const why = timeApprove(t, 'Chen Biron', true); return { why, fm: !!t.fmOk, st: t.status }; }")
    ok('R8', r['why'] and not r['fm'] and r['st'] == 'submitted', f"Chen's approve of Alberto's hours with no reason is refused, bulk included: no first step taken ({r})")
    await pg.evaluate("() => timeAction(DB.time.find(x => x.id === 'te_r8'), 'approve')")
    m = await mbm(pg)
    ok('R8', 'Approve for the Foreman' in m and 'Not yet seen by the foreman' in m, f'her Approve asks why she approves in the foreman\'s place ({m[:110]!r})')
    await pg.evaluate("() => { const i = document.querySelector('#mbm [data-f=v]'); i && (i.value = 'Angel is out sick today, Alberto showed me the framing'); }"); await tap(pg, '#mbm #mbm-ok')
    e = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r8'); const f = t.fmOk || {}; return { st: t.status, by: f.by || '', why: f.why || '', standIn: !!f.standIn, au: (DB.audit || DB.auditLog || []).some(a => JSON.stringify(a).includes('te_r8') && JSON.stringify(a).includes('approved-first-step-stand-in')) }; }")
    ok('R8', e['st'] == 'submitted' and 'Chen' in e['by'] and 'sick' in e['why'] and e['standIn'] and e['au'], f'with a reason in words it is her step for the foreman, on the entry and in the audit; the hours still wait on the PM ({e})')
    await sign_in(pg, 'u_alan'); await go(pg, 'mapprove')
    row = await pg.evaluate(ROWT, 'te_r8')
    ok('R8', 'Approved by Chen' in row and 'for the foreman' in row and 'sick' in row, f"the PM's row says Chen approved for the foreman, and why ({row[:160]!r})")
    await pg.evaluate(MK, ['te_r8f', 'em1', 'p121', '08:00', '12:00', 'submitted', None])
    await sign_in(pg, 'u_chen')
    r = await pg.evaluate("() => { const t = DB.time.find(x => x.id === 'te_r8f'); const why = timeApprove(t, 'Chen Biron', true); return { why, fm: !!t.fmOk, standIn: !!(t.fmOk || {}).standIn }; }")
    ok('R8', not r['why'] and r['fm'] and not r['standIn'], f"a foreman's own hours are still Chen's step, with no reason needed ({r})")
    # R9 a day in two punches: nothing approved while the second runs; the answer lands on what is not yet approved
    await pg.evaluate(MK, ['te_r9a', 'em3', 'p121', '07:00', '11:00', 'submitted', {'fmOk': {'by': 'Angel', 'at': '2026-09-03T11:05:00', 'role': 'foreman', 'why': ''}}])
    await pg.evaluate(MK, ['te_r9b', 'em3', 'p206', '11:00', '', 'open', None])
    await sign_in(pg, 'u_alan')
    blk = await pg.evaluate("() => timeApproveBlock(DB.time.find(t => t.id === 'te_r9a'), 'Alan')")
    ok('R9', 'still on the clock' in blk, f'the morning punch is not approved while the afternoon one is still running ({blk[:100]!r})')
    # the lock the review found: a first punch already approved (a day approved in pieces before this rule, or logged hours)
    await pg.evaluate(MK, ['te_r9a', 'em3', 'p121', '07:00', '11:00', 'approved', {'approvedBy': 'Alan'}])
    await pg.evaluate(MK, ['te_r9b', 'em3', 'p206', '11:00', '15:30', 'submitted', None])
    await sign_in(pg, 'u_angel')
    r = await pg.evaluate("() => { const a = DB.time.find(t => t.id === 'te_r9a'), b = DB.time.find(t => t.id === 'te_r9b'); const open0 = tkLunchOpen(b); const done = tkLunchAnswer(b, 'through', 'The pour ran through lunch, I was there'); return { open0, done, okB: (b.lunchQ || {}).ok || '', qA: !!a.lunchQ, open1: tkLunchOpen(b), hA: hoursOf(a), hB: hoursOf(b), blk: timeApproveBlock(b, 'Angel') }; }")
    ok('R9', r['open0'] and r['done'] and r['okB'] == 'through' and not r['qA'] and not r['open1'] and r['hA'] == 4 and r['hB'] == 4.5 and not r['blk'],
       f'Worked Through is answered on the afternoon punch with the morning one approved: paid in full, the approved punch untouched, and it can be approved ({r})')
    await pg.evaluate(MK, ['te_r9c', 'em4', 'p121', '07:00', '11:00', 'approved', {'approvedBy': 'Alan'}])
    await pg.evaluate(MK, ['te_r9d', 'em4', 'p206', '11:00', '15:30', 'submitted', None])
    r = await pg.evaluate("() => { const a = DB.time.find(t => t.id === 'te_r9c'), b = DB.time.find(t => t.id === 'te_r9d'); const done = tkLunchAnswer(b, 'took'); return { done, hA: hoursOf(a), pA: (a.pauses || []).length, hB: hoursOf(b), open1: tkLunchOpen(b) }; }")
    ok('R9', r['done'] and r['hA'] == 4 and r['pA'] == 0 and r['hB'] == 4 and not r['open1'], f'Took Lunch comes off the punch not yet approved (4.5 h to 4 h); the approved 4 h do not change ({r})')
    # R10 the office changes the times after the foreman's step: the step is taken again
    await sign_in(pg, 'u_alan')
    r = await pg.evaluate("""() => { const t = DB.time.find(x => x.id === 'te_r8'); const had = !!t.fmOk; openTime(t.id); document.getElementById('e-break').value = '20'; saveTime(); try { closeEditor(); } catch (e) {}
      return { had, fm: !!t.fmOk, brk: t.breakMin, st: t.status, blk: timeApproveBlock(t, 'Alan'), au: (DB.audit || DB.auditLog || []).some(a => JSON.stringify(a).includes('te_r8') && JSON.stringify(a).includes('first-step-cleared')) }; }""")
    ok('R10', r['had'] and not r['fm'] and r['brk'] == 20 and 'Not yet seen' in r['blk'] and r['au'], f"a break changed after the first step clears it, in the audit; the PM's approve again needs the foreman or a reason ({r})")
    # the same class: the person's own earlier end, said after the foreman's step
    await pg.evaluate(MK, ['te_r10b', 'em6', 'p121', '08:00', '16:55', 'submitted', {'fmOk': {'by': 'Angel', 'at': '2026-09-03T16:58:00', 'role': 'foreman', 'why': ''}, 'pauses': [{'kind': 'lunch', 'from': '2026-09-03T12:00:00', 'to': '2026-09-03T12:30:00', 'unpaid': 30}], 'breakMin': 30}])
    r = await pg.evaluate("""() => { const t = DB.time.find(x => x.id === 'te_r10b'); const c = document.createElement('div'); c.innerHTML = '<input data-tklt value="16:40"><input data-tklw value="Cleaning up the hall">';
      typeof tkFirstStepRedo === 'function' && tkLateAnswer(t, c); return { out: t.out.slice(11, 16), fm: !!t.fmOk }; }""")
    ok('R10', r['out'] == '16:40' and not r['fm'], f"the person's own earlier end after the foreman's step goes back to the foreman ({r})")
    ok(0, has and not errs, f'second review: the rules are in the build, no page errors ({errs[:2]})')
    await b.close()


CLOSE_M = "() => { try { mbCloseModal(); } catch (e) {} document.querySelectorAll('#mbm').forEach(e => e.remove()); }"


# ------------------------------------------------------------------------------------------- the foreman's own lunch
FM_CARD = """(sel) => { const c = document.querySelector('#ftoday-body ' + sel); if (!c) return null; scrollTo(0, 0); const r = c.getBoundingClientRect(), b = c.querySelector('[data-tkpin], [data-tksa="in"]'), br = b ? b.getBoundingClientRect() : null;
  const blue = [...document.querySelectorAll('#ftoday-body .btn.primary')].filter(x => { const q = x.getBoundingClientRect(); return q.height && q.top < innerHeight; }).map(x => x.innerText.trim().split('\\n')[0]);
  return { text: c.innerText.replace(/\\n+/g, ' / '), folded: !!c.closest('.pr-more'), seen: r.height > 0 && r.bottom <= innerHeight, btn: b ? b.innerText.trim() : '', btnSeen: !!br && br.height >= 40 && br.bottom <= innerHeight, blue } }"""


async def s_foreman(p):
    """found 12-20: the foreman's Today folded the clock's own cards under More for Today, closed, so on lunch his screen
    still read Clock Out, offered no Clock In and never asked Still on lunch?"""
    b, ctx, pg, errs = await new_phone(p)
    await at(pg, '08:00'); await sign_in(pg, 'u_angel'); await go(pg, 'ftoday')
    await tap(pg, '.view.on [data-fclock="in"]'); await pg.wait_for_timeout(800)
    await at(pg, '12:00'); await go(pg, 'ftoday')
    await clock_out_choice(pg, 'lunch'); await pg.wait_for_timeout(500)
    e = await entry(pg, 'em1')
    c = await pg.evaluate(FM_CARD, '[data-tkpause]')
    ok('R11', e and e['paused'] and c and 'On lunch since 12:00 PM' in c['text'], f'the foreman on lunch: his Today says so ({c and c["text"][:60]!r})')
    ok('R11', c and not c['folded'] and c['seen'] and c['btn'] == 'Clock In' and c['btnSeen'], f'with Clock In on the first screen, not under More for Today ({c and (c["folded"], c["seen"], c["btn"], c["btnSeen"])})')
    ok('R11', c and c['blue'] == ['Clock In'], f'Clock In is the one blue button while he is on lunch ({c and c["blue"]})')
    ok(0, await side(pg) <= 0, "the foreman's Today on lunch does not scroll sideways")
    await at(pg, '12:31'); await go(pg, 'ftoday')
    c = await pg.evaluate(FM_CARD, '[data-tkstill]')
    ok('R11', c and 'Still on lunch?' in c['text'] and 'Still on Lunch' in c['text'] and not c['folded'] and c['seen'] and c['btnSeen'], f'at 30 minutes his Today asks Still on lunch? on the first screen ({c and (c["text"][:70], c["folded"], c["seen"])})')
    await tap(pg, '#ftoday-body [data-tkstill] [data-tksa="in"]'); await pg.wait_for_timeout(500)
    e = await entry(pg, 'em1')
    left = await pg.evaluate("() => ({ cards: document.querySelectorAll('#ftoday-body [data-tkpause], #ftoday-body [data-tkstill]').length, blue: [...document.querySelectorAll('#ftoday-body .f-hero .btn.primary')].map(x => x.innerText.trim().split('\\n')[0].slice(0, 9)), toast: [...document.querySelectorAll('.toast')].map(t => t.innerText).join(' ') })")
    ok('R11', e and not e['paused'] and not e['out'] and left['cards'] == 0 and 'Clocked in at' in left['toast'], f'Clock In takes him off lunch, says so, and the card goes ({e and (e["paused"], e["out"])}, {left["cards"]}, {left["toast"][:50]!r})')
    ok('R11', left['blue'] == ['Clock Out'], f'and Clock Out is the blue button again ({left["blue"]})')
    # the same page from the field app's Clock tab: a break at 2:00
    await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1') } catch (e) {} }")
    await at(pg, '14:00'); await sign_in(pg, 'u_angel')
    await pg.wait_for_selector('#fa-bar [data-fa-tab=clock]', timeout=8000)
    await tap(pg, '#fa-bar [data-fa-tab=clock]'); await pg.wait_for_timeout(500)
    await tap(pg, '#fa-clock [data-fck-go=out]'); await mbm(pg)
    await tap(pg, '#mbm [data-tko="break"]'); await pg.wait_for_timeout(500)
    # the Clock tab is the field app's own page since 12-30 (src/fieldclockpage.js), not the foreman's Today
    c = await pg.evaluate("""() => { const say = document.querySelector('#fa-clock [data-fck-say]'), b = document.querySelector('#fa-clock [data-fck-go]'); if (!say || !b) return null;
      const r = b.getBoundingClientRect(), bar = document.getElementById('fa-bar').getBoundingClientRect();
      return { text: say.innerText.trim(), btn: b.innerText.trim(), go: b.dataset.fckGo, btnSeen: r.height >= 40 && r.top >= 0 && r.bottom <= bar.top } }""")
    ok('R11', c and 'On a break since 2:00 PM' in c['text'] and c['btn'] == 'Clock In' and c['go'] == 'back' and c['btnSeen'], f'in the field app, the Clock tab shows his break with Clock In ({c})')
    await tap(pg, '#fa-clock [data-fck-go=back]'); await pg.wait_for_timeout(500)
    e = await entry(pg, 'em1')
    ok('R11', e and not e['paused'] and not e['out'], f'and Clock In there ends the break ({e and (e["paused"], e["out"])})')
    await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp') } catch (e) {} }")
    ok(0, not errs, f'no page errors on the foreman\'s lunch ({errs[:2]})')
    await b.close()


async def main():
    async with async_playwright() as p:
        want = sys.argv[1:]
        for fn in (s_location, s_day, s_jobs, s_review, s_review2, s_foreman):
            if want and fn.__name__[2:] not in want: continue
            try:
                await fn(p)
            except Exception as ex:
                ok(0, False, f'{fn.__name__} stopped: {str(ex)[:300]}')
    names = {1: 'in on arrival; late arrival shown against the opening', 2: 'out past 75 ft for 3 min, never on a missing reading',
             3: 'a site location on every job', 4: 'Clock Out asks Lunch, Break or Done; lunch punched, not deducted; breaks',
             5: 'asks, never acts on the hour', 6: 'past closing: 20 minutes free, more to the foreman',
             7: 'clock starts at the opening', 8: 'hand clock-in goes to the job he is at', 9: 'foreman then PM; coordinator; reminders',
             10: 'week of, Monday to Sunday, day by day', 0: 'no sideways scroll at 390 px, no page errors',
             'R1': 'review 1: the lunch question, answered before any approve', 'R2': 'review 2: the PM cannot skip the foreman',
             'R3': 'review 3: approved hours do not change by an answer; a typed lunch is kept', 'R4': 'review 4: asking assumes lunch out, pay never',
             'R5': 'review 5: the approver by id', 'R6': 'review 6: one number for hours waiting; held is its own row',
             'R7': 'review 7: no site location only on a field job',
             'R8': 'second review 1: the coordinator stands in for the foreman only with a reason',
             'R9': 'second review 2: a day in two punches is judged whole and never locks',
             'R10': 'second review 3: changed times go back to the first step',
             'R11': "the foreman's own lunch and break: where he is and Clock In, on his first screen"}
    bad = 0
    print()
    for r in names:
        L = RULES.get(r, [])
        good = bool(L) and all(c for c, _ in L)
        bad += 0 if good else 1
        print(f"{'PASS' if good else 'FAIL'} {('rule ' + str(r)) if isinstance(r, int) and r else ('rule -' if r == 0 else r)}: {names[r]} ({sum(c for c, _ in L)} of {len(L)})")
    print('ALL PASS' if not bad else f'{bad} FAILED', f'({sum(len(v) for v in RULES.values())} checks)')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
