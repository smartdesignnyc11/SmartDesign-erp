"""A changed set of plans reaches everyone on the job, and the app knows who saw it (lane FA-Plans, Alan 12-16/17:
docs/FIELD_APP.md pages 6 and 7; mock-ups PlanChange 7, PlanHold 7a, PlanMismatch 7b).

Walked as the person at 390x844 on 121 State Street, with invented changes. The designer posts two revised sheets
from the project page's Documents; the foreman, a crew member and a crew member the PM marked lead plumber each see
it on Today with the changed pages listed, a tap opens the changed page, each confirms; the foreman confirms for the
site; a lead's question and "does not match the site" reach the PM; Stop and Wait tells the PM; 61 minutes on with no
verify the owner has it; the PM's verify closes it and the time taken is on the revision; the lead sees the schedule
and the crew member does not; nobody in the field can change it.
Signing in, the switch and the clock are set by script; every other step is a tap, a typed key or a read of the
screen. The app's records are read only to know what the screen must show. One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_plans_walk.py
    FPL_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in, URL  # noqa: E402

SHOTS = os.environ.get('FPL_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
GLYPH = re.compile('[\u203a\u2192\u2713\u25be\u2190\u2714\u2715\u00d7]')
PID, JOB = 'p121', '121 State Street'
FAILS, N = [], [0]
BASE = datetime.datetime(2026, 11, 15, 5, 0, 0, tzinfo=datetime.timezone.utc)   # midnight in the firm's time zone

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

def wall(hm):
    """the wall time the pinned demo day reads as hm (appClock: 7:30 AM + the wall day scaled to ten hours)"""
    h, m = map(int, hm.split(':'))
    return BASE + datetime.timedelta(seconds=int((h * 3600 + m * 60 - 27000) * 2.4) + 2)

async def at(pg, hm):
    await pg.clock.set_fixed_time(wall(hm))

async def tap(pg, sel, nth=0):
    try:
        await pg.locator(sel).nth(nth).tap(timeout=3000)
    except Exception:
        print('  (could not tap ' + sel + ')', flush=True)
        return False
    await pg.wait_for_timeout(250)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

TOAST = "() => { const t = document.getElementById('toast'); return t ? t.innerText + ' | ' + [...t.querySelectorAll('button, a')].map((b) => b.innerText).join(',') : ''; }"
DRAWN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const sheet = document.querySelector('#fp-sheet .fp-sheet');
  const roots = (vis(sheet) ? [sheet] : [...document.querySelectorAll('#fa-top, #fa-page, #fa-bar')]).filter(vis);
  const txt = roots.map((e) => e.innerText + ' ' + [...e.querySelectorAll('[aria-label]')].map((x) => x.getAttribute('aria-label')).join(' ')).join(' ');
  const prim = roots.flatMap((r) => [...r.querySelectorAll('.btn.primary, [data-fa-primary], [data-fp-primary]')]).filter((b) => vis(b) && b.getBoundingClientRect().bottom > 0 && b.getBoundingClientRect().top < innerHeight);
  const small = roots.flatMap((r) => [...r.querySelectorAll('button, a, select')]).filter(vis).map((b) => { const q = b.getBoundingClientRect(); return { t: (b.innerText || b.getAttribute('aria-label') || b.tagName).trim().split('\\n')[0].slice(0, 30), h: Math.round(q.height), w: Math.round(q.width) }; }).filter((x) => x.h < 44 || x.w < 44);
  const se = document.scrollingElement, pg = document.getElementById('fa-page');
  const own = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  return { txt, prim: prim.map((b) => b.innerText.trim()), small, own: own ? own.dataset.faScreen : '',
    sideways: Math.max(se.scrollWidth - se.clientWidth, pg && vis(pg) ? pg.scrollWidth - pg.clientWidth : 0, vis(sheet) ? sheet.scrollWidth - sheet.clientWidth : 0) };
}"""

async def rules(pg, who, where, own):
    D = await pg.evaluate(DRAWN)
    m, g = MONEY.findall(D['txt']), GLYPH.findall(D['txt'])
    step(D['own'] == own and D['sideways'] <= 0 and len(D['prim']) <= 1 and not m and not g and not D['small'],
         f'{who}: {where} does not scroll sideways ({D["sideways"]}px), has one filled primary at most ({D["prim"]}), no dollar signs {m or ""}, no glyph icons {g or ""}, every tap target 44 px {D["small"][:3] or ""} (screen {D["own"]!r})')

async def clear_toast(pg):
    # a toast with Open stays about six seconds and a long one lies over the header: the person taps it away
    if await pg.locator('#toast.on').count():
        await pg.evaluate("() => { const t = document.getElementById('toast'); t && t.classList.contains('on') && (t.querySelector('.toast-msg') || t).click(); }")
        await pg.wait_for_timeout(150)

async def open_project(pg):
    # from inside a job the bar is hidden: Back, as the person would, until it shows
    await clear_toast(pg)
    for _ in range(4):
        if await pg.locator('#fa-bar [data-fa-tab="projects"]').is_visible(): break
        await tap(pg, '#fa-top [data-fa-back]')
    await tap(pg, '#fa-bar [data-fa-tab="projects"]')
    await tap(pg, f'#fa-projects [data-fa-job="{PID}"]')

async def tab(pg, k):
    return await tap(pg, f'#fa-page [data-fp-tab="{k}"]')

TABS = "() => [...document.querySelectorAll('#fa-page [data-fp-tab]')].map((b) => b.dataset.fpTab)"
ROWS = """(ids) => ids.map((id) => { const s = plRow(id); return { rev: plRev(s), told: (s.told || []).map((x) => x.uid), verify: s.verify || null, pmAsk: s.pmAsk || '', stop: s.stop || null, asks: (s.asks || []).map((a) => a.kind),
  acks: plDB().acks.filter((a) => a.sheetId === id && a.kind === 'ack').map((a) => a.uid + '@' + a.at), views: plDB().acks.filter((a) => a.sheetId === id && a.kind === 'view').map((a) => a.uid) }; })"""
FLAGS = "() => DB.field.raises.filter((r) => r.type === 'planverify' || r.type === 'planstop' || r.planSheet).map((r) => ({ id: r.id, type: r.type, to: r.to, cc: r.cc, status: r.status, esc: !!r.escalated, by: r.by, sheet: r.sheet, note: r.note }))"
TODAY = """() => { const c = document.querySelector('#fa-page [data-fp-planchange]'); return c ? { n: +c.dataset.fpPlanchange, first: c === document.getElementById('fp-body').firstElementChild, pages: [...c.querySelectorAll('[data-fp-plansheet]')].map((b) => b.dataset.fpPlansheet), text: c.innerText, review: !!c.querySelector('[data-fp-planopen]') } : null; }"""
PLAN = """() => { const r = document.getElementById('fp-plan'); if (!r) return null; return { text: r.innerText, changes: r.querySelectorAll('[data-fp-change]').length, pages: [...r.querySelectorAll('.fp-sheet[data-fp-plansheet]')].map((b) => b.dataset.fpPlansheet),
  buttons: [...r.querySelectorAll('.fp-pacts button')].map((b) => b.innerText.trim()), saw: [...r.querySelectorAll('[data-fp-saw]')].map((x) => x.dataset.fpSaw + ':' + x.dataset.fpSawstate), sawN: (r.querySelector('[data-fp-saw-n]') || {}).innerText || '',
  unverified: [...r.querySelectorAll('[data-fp-unverified]')].map((x) => x.dataset.fpUnverified), verified: r.querySelectorAll('[data-fp-verified]').length, mins: [...r.querySelectorAll('[data-fp-mins]')].map((x) => +x.innerText), stopped: r.querySelectorAll('[data-fp-stopped]').length, site: [...r.querySelectorAll('[data-fp-site]')].map((x) => x.dataset.fpSite), co: r.querySelectorAll('[data-fp-co]').length }; }"""
VIEWER = "() => { const V = document.getElementById('viewer'); return V && V.classList.contains('on') ? (document.getElementById('v-name') || {}).innerText || 'on' : ''; }"
CLOSE_V = "() => { const b = document.getElementById('v-close'); b && b.click(); }"

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await at(pg, '09:00')

        # ---- 0. the switch off: the register's write makes no flag and draws no frame
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} }")
        await sign_in(pg, 'u_sarah')
        off = await pg.evaluate("""() => { const n0 = DB.field.raises.length, cur = plSheets('p121', { current: true }).filter((s) => s.issuedOn !== today()).sort((a, b) => String(b.number).localeCompare(String(a.number)))[0];
          const row = plIssue({ projectId: 'p121', number: cur.number, changed: 'Note 4 reworded' }); save(); render();
          return { made: !!row, flags: DB.field.raises.length - n0, pmAsk: (row && row.pmAsk) || '', frame: document.body.classList.contains('fa-on'), type: Object.keys(F_TYPES).includes('planverify') || Object.keys(F_TYPES).includes('planstop') }; }""")
        step(off['made'] and off['flags'] == 0 and not off['pmAsk'] and not off['frame'] and not off['type'], f'switch off: a revision posted on the platform raises no new flag, draws no field frame, and the Raise page has no new kind ({off})')

        await pg.goto(URL + '?field=1')
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
        await pg.wait_for_timeout(200)
        await at(pg, '09:00')

        # ---- 1. the PM marks a crew member lead plumber on People
        who = 'PM'
        await sign_in(pg, 'u_alan')
        await open_project(pg)
        await tab(pg, 'people')
        crew = await pg.evaluate("() => [...document.querySelectorAll('#fa-page select[data-fp-lead]')].map((s) => s.dataset.fpLead)")
        # the lead is a second crew member on the job's own crew list (Satish on the demo job)
        LEAD = ([x for x in crew if x == 'u_satish'] + [x for x in crew if x != 'u_alberto'] + [''])[0]
        LNAME = await pg.evaluate("(id) => ((DB.users.find((u) => u.id === id) || {}).name || '').split(' ')[0]", LEAD)
        step(bool(LEAD) and 'u_alberto' in crew, f'{who}: People offers the mark on each crew member of the job ({crew}; the lead will be {LNAME})')
        try:
            await pg.locator(f'#fa-page select[data-fp-lead="{LEAD}"]').select_option('plumber', timeout=3000)
        except Exception as e:
            print('  (could not choose the mark)', e, flush=True)
        await pg.wait_for_timeout(300)
        t = await pg.evaluate(TOAST)
        mk = await pg.evaluate("(id) => ({ mark: (DB.projects.find((x) => x.id === 'p121').leads || {})[id] || '', word: ((document.querySelector('#fa-page [data-fp-person=\"' + id + '\"] [data-fp-rolename]') || {}).innerText || '') })", LEAD)
        step(mk['mark'] == 'plumber' and 'lead plumber' in mk['word'].lower() and 'lead plumber' in t and 'Open' in t, f'{who}: {LNAME} is marked lead plumber on the job, the row says so and the toast has Open ({mk}, {t!r})')
        await rules(pg, who, 'People', 'project')
        await shot(pg, '01_people_marks')

        # ---- 2. the designer posts two revised sheets from Documents
        who = 'designer'
        await sign_in(pg, 'u_sarah')
        await open_project(pg)
        await tab(pg, 'docs')
        nums = await pg.evaluate("() => plSheets('p121', { current: true }).filter((s) => s.issuedOn !== today() && ['cd', 'shop', 'mep', 'struct'].includes(s.set)).map((s) => s.number).sort().slice(0, 2)")
        CH = ['East wall moves 6 inches north to clear the new duct; Door D-4 opening widens from 30 to 32 inches', 'Header over door D-4 becomes a double 2x10']
        ids = []
        for i, num in enumerate(nums):
            await tap(pg, '#fa-page [data-fp-newrev]')
            try:
                await pg.locator('#mbm [data-f="number"]').fill(num, timeout=3000)
                await pg.locator('#mbm [data-f="number"]').dispatch_event('change')
                await pg.locator('#mbm [data-f="changed"]').fill(CH[i], timeout=3000)
                await pg.locator('#mbm #mbm-ok').tap(timeout=3000)
            except Exception as e:
                print('  (the New Revision dialog did not take the entry)', str(e)[:200], flush=True)
            await pg.wait_for_timeout(400)
            ids.append(await pg.evaluate("(n) => { const s = plCurrent('p121', n); return s && s.issuedOn === today() && s.told ? s.id : ''; }", num))
        step(len(nums) == 2 and all(ids), f'{who}: New Revision on Documents posts two revised sheets through the register\'s own dialog ({nums}, {ids})')
        ids = [x for x in ids if x]
        R = await pg.evaluate(ROWS, ids)
        Fl = await pg.evaluate(FLAGS)
        want = set(await pg.evaluate("() => fpPeople(DB.projects.find((x) => x.id === 'p121')).map((u) => u.id)"))
        step(bool(R) and all(set(r['told']) == want and {'u_angel', 'u_alberto', LEAD} <= set(r['told']) for r in R), f'everyone on the job is told at once: each revision records them ({[len(r["told"]) for r in R]} of {len(want)} people)')
        pv = [f for f in Fl if f['type'] == 'planverify']
        step(len(pv) == 1 and pv[0]['to'] == 'pm' and pv[0]['status'] == 'sent' and not pv[0]['esc'] and all(r['pmAsk'] == pv[0]['id'] and not r['verify'] for r in R), f'the PM\'s hour is one open field flag to the PM naming both sheets, not escalated ({pv})')

        # ---- 3. the crew member, the lead plumber and the foreman: Today, the changed pages, a tap to the page, the confirm
        expected = await pg.evaluate("() => plSheets('p121', { current: true }).filter((s) => s.issuedOn === today()).map((s) => s.id)")
        for uid, who, label in (('u_alberto', 'crew', 'I Saw the Change'), (LEAD, 'lead plumber', 'I Saw the Change'), ('u_angel', 'foreman', 'Confirm for the Site')):
            await at(pg, {'u_alberto': '09:10', 'u_angel': '09:20'}.get(uid, '09:15'))
            await sign_in(pg, uid)
            await open_project(pg)
            T = await pg.evaluate(TODAY)
            step(bool(T) and T['first'] and T['n'] == len(expected) and set(ids) <= set(T['pages']) and all(n in T['text'] for n in nums) and T['review'], f'{who}: the changed plan is first on Today with every changed page listed ({T and T["n"]} pages, {nums})')
            await rules(pg, who, 'Today', 'project')
            if uid == 'u_alberto': await shot(pg, '02_today_crew')
            await tap(pg, f'#fa-page [data-fp-planchange] [data-fp-plansheet="{ids[0]}"]')
            v = await pg.evaluate(VIEWER)
            step(nums[0] in v, f'{who}: a tap on a changed page opens that page ({v!r})')
            await pg.evaluate(CLOSE_V)
            await pg.wait_for_timeout(200)
            await tap(pg, '#fa-page [data-fp-planopen]')
            P = await pg.evaluate(PLAN)
            step(bool(P) and set(ids) <= set(P['pages']) and P['changes'] >= 3 and 'East wall moves 6 inches north' in P['text'] and 'Header over door D-4' in P['text'] and label in P['buttons'] and 'Ask a Question' in P['buttons'] and 'Does Not Match Site' in P['buttons'],
                 f'{who}: Review lists each change under its sheet, with {label}, Ask a Question and Does Not Match Site ({P and P["buttons"]}, {P and P["changes"]} changes)')
            if uid == 'u_alberto':
                step(not P['saw'] and bool(P['sawN']), f'{who}: sees how many have seen it, not the names ({P["sawN"]!r})')
            if uid == 'u_angel':
                step('Stop and Wait' in P['buttons'] and 'Call PM' in P['buttons'] and 'pm' in P['unverified'] and 'no' in P['site'], f'{who}: has Stop and Wait and Call PM; the sheet reads not verified yet and waiting on him ({P["buttons"]}, {P["unverified"]})')
            await rules(pg, who, 'A Plan Changed', 'plan')
            if uid == 'u_angel': await shot(pg, '03_plan_foreman')
            await tap(pg, '#fa-page [data-fp-planack]')
            t = await pg.evaluate(TOAST)
            R = await pg.evaluate(ROWS, ids)
            hm = {'u_alberto': 'T09:10', 'u_angel': 'T09:20'}.get(uid, 'T09:15')
            step(all(any(a.startswith(uid + '@') and hm in a for a in r['acks']) and uid in r['views'][:99] or (any(a.startswith(uid + '@') and hm in a for a in r['acks']) and r is not R[0]) for r in R) and 'confirmed' in t.lower() and 'Open' in t,
                 f'{who}: {label} records who and when on each revision, and the toast has Open ({[r["acks"] for r in R]}, {t!r})')
            P = await pg.evaluate(PLAN)
            step(bool(P) and label not in P['buttons'] and 'You confirmed' in P['text'], f'{who}: the screen now reads You confirmed, the button is gone ({P and P["buttons"]})')
        P = await pg.evaluate(PLAN)
        step(bool(P) and 'yes' in P['site'] and {'u_angel:confirmed', 'u_alberto:confirmed', LEAD + ':confirmed'} <= set(P['saw']), f'foreman: the sheet reads confirmed for the site, and Who Saw It names each person and state ({P and P["site"]}, {P and P["saw"]})')

        # ---- 4. Stop and Wait tells the PM
        await at(pg, '09:25')
        await tap(pg, '#fa-page [data-fp-planask="stop"]')
        await rules(pg, 'foreman', 'the Stop and Wait sheet', 'plan')
        await pg.locator('#fp-note').fill('Framing the east wall now')
        await tap(pg, '#fp-sheet [data-fp-asksend]')
        t = await pg.evaluate(TOAST)
        Fl = await pg.evaluate(FLAGS)
        R = await pg.evaluate(ROWS, ids)
        st = [f for f in Fl if f['type'] == 'planstop']
        P = await pg.evaluate(PLAN)
        step(len(st) == 1 and st[0]['to'] == 'pm' and 'Angel' in st[0]['by'] and all(r['stop'] and 'Angel' in r['stop']['by'] for r in R) and 'stopped' in t and 'Open' in t and bool(P) and P['stopped'] >= 2,
             f'foreman: Stop and Wait sends the PM a flag, each revision records who stopped and when, the screen says so ({st}, {t!r})')

        # ---- 5. the lead's question and "does not match the site"
        await sign_in(pg, LEAD)
        await open_project(pg)
        await tap(pg, '#fa-page [data-fp-planopen]')
        await tap(pg, '#fa-page [data-fp-planask="ask"]')
        await tap(pg, '#fp-sheet [data-fp-asksend]')
        t = await pg.evaluate(TOAST)
        step('question' in t.lower() and await pg.locator('#fp-sheet .fp-sheet').count() == 1, f'lead plumber: an empty question is not sent ({t!r})')
        await pg.locator('#fp-note').fill('Does the waste line still run in the east wall')
        await tap(pg, '#fp-sheet [data-fp-asksend]')
        t = await pg.evaluate(TOAST)
        Fl = await pg.evaluate(FLAGS)
        q = [f for f in Fl if f['type'] == 'rfi']
        step(len(q) == 1 and (q[0]['to'] == 'pm' or 'pm' in q[0]['cc']) and LNAME in q[0]['by'] and 'waste line' in q[0]['note'] and 'Question on' in t and 'Open' in t, f'lead plumber: Ask a Question goes through the platform\'s Drawing Question to the designer and the PM ({q}, {t!r})')
        await sign_in(pg, 'u_alberto')
        await open_project(pg)
        await tap(pg, '#fa-page [data-fp-planopen]')
        await tap(pg, '#fa-page [data-fp-planask="mismatch"]')
        await pg.locator('#fp-note').fill('The duct sits 4 inches lower than drawn')
        await shot(pg, '04_mismatch_sheet')
        await tap(pg, '#fp-sheet [data-fp-asksend]')
        t = await pg.evaluate(TOAST)
        Fl = await pg.evaluate(FLAGS)
        R = await pg.evaluate(ROWS, ids)
        mm = [f for f in Fl if f['type'] == 'extra']
        step(len(mm) == 1 and mm[0]['to'] == 'pm' and 'Alberto' in mm[0]['by'] and 'does not match' in t and any('mismatch' in r['asks'] for r in R), f'crew: Does Not Match Site raises the platform\'s site question to the PM and is named on the revision ({mm}, {t!r})')

        # ---- 6. the schedule: the lead sees it, the crew member does not, nobody in the field can change it
        await tap(pg, '#fa-top [data-fa-back]')
        tabs_crew = await pg.evaluate(TABS)
        await sign_in(pg, LEAD)
        await open_project(pg)
        tabs_lead = await pg.evaluate(TABS)
        step('sched' in tabs_lead and 'today' in tabs_crew and 'sched' not in tabs_crew, f'the lead plumber has the Schedule tab and the crew member does not (lead {tabs_lead}, crew {tabs_crew})')
        await tab(pg, 'sched')
        ed = await pg.evaluate("() => ({ rows: document.querySelectorAll('#fa-page [data-fp-row], #fa-page [data-fp-ev]').length, inputs: document.querySelectorAll('#fa-page #fp-body input, #fa-page #fp-body select, #fa-page #fp-body textarea, #fa-page #fp-body [contenteditable], #fa-page #fp-body [draggable=true]').length })")
        before = await pg.evaluate("() => JSON.stringify(DB.projects.find((x) => x.id === 'p121').tasks.map((t) => [t.id, t.start, t.end, t.status]))")
        await tap(pg, '#fa-page button[data-fp-row]')
        ph = await pg.evaluate("() => ({ scr: (document.querySelector('#fa-page > [data-fa-screen]') || {}).dataset.faScreen, inputs: document.querySelectorAll('#fp-phase input, #fp-phase select, #fp-phase [contenteditable]').length })")
        after = await pg.evaluate("() => JSON.stringify(DB.projects.find((x) => x.id === 'p121').tasks.map((t) => [t.id, t.start, t.end, t.status]))")
        step(ed['rows'] >= 1 and ed['inputs'] == 0 and ph['scr'] == 'phase' and ph['inputs'] == 0 and before == after, f'lead plumber: the schedule and a phase are read only, nothing to type or drag, the dates are as they were ({ed}, {ph})')
        await rules(pg, 'lead plumber', 'a phase', 'phase')

        # ---- 7. the PM has the items; 61 minutes on with no verify the owner has it
        await at(pg, '09:40')
        await sign_in(pg, 'u_alan')
        await open_project(pg)
        ff = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-planflag]')].map((x) => x.dataset.fpPlanflag)")
        step(sorted(ff) == ['extra', 'planstop', 'planverify', 'rfi'], f'PM: From the Field on Today holds the verify, the stop, the question and the mismatch ({ff})')
        await rules(pg, 'PM', 'Today', 'project')
        await sign_in(pg, 'u_owner')
        await open_project(pg)
        ow = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-planflag]')].map((x) => x.dataset.fpPlanflag)")
        Fl = await pg.evaluate(FLAGS)
        step('planverify' not in ow and not [f for f in Fl if f['type'] == 'planverify'][0]['esc'], f'owner, 40 minutes after the post: the verify is still the PM\'s ({ow})')
        await at(pg, '10:02')
        await pg.evaluate("() => render()")
        await pg.wait_for_timeout(300)
        ow0 = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-planflag]')].map((x) => x.dataset.fpPlanflag)")
        step('planverify' in ow0, f'owner, still on the job 61 minutes after the post: the item comes to him as the page draws ({ow0})')
        await open_project(pg)
        ow = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-planflag]')].map((x) => x.dataset.fpPlanflag)")
        Fl = await pg.evaluate(FLAGS)
        pv = [f for f in Fl if f['type'] == 'planverify'][0]
        step('planverify' in ow and pv['esc'] and 'owner' in pv['cc'] and pv['status'] == 'sent', f'owner, 61 minutes after the post with no verify: the item is his, on Today ({ow}, {pv})')
        await tap(pg, '#fa-page [data-fp-planflag="planverify"]')
        P = await pg.evaluate(PLAN)
        step(bool(P) and 'owner' in P['unverified'] and 'Verify the Change' in P['buttons'] and 'East wall moves' in P['text'], f'owner: the item opens what changed, reads past the hour and offers Verify the Change ({P and P["unverified"]}, {P and P["buttons"]})')
        await rules(pg, 'owner', 'A Plan Changed', 'plan')
        await shot(pg, '05_plan_owner')

        # ---- 8. the PM verifies, marks a possible change order; the time taken is recorded
        await at(pg, '10:05')
        await sign_in(pg, 'u_alan')
        await open_project(pg)
        await tap(pg, '#fa-page [data-fp-planopen]')
        await tap(pg, '#fa-page [data-fp-planco]')
        await tap(pg, '#fa-page [data-fp-planverify]')
        t = await pg.evaluate(TOAST)
        R = await pg.evaluate(ROWS, ids)
        Fl = await pg.evaluate(FLAGS)
        pv = [f for f in Fl if f['type'] == 'planverify'][0]
        P = await pg.evaluate(PLAN)
        step(all(r['verify'] and 'Alan' in r['verify']['by'] and 60 <= r['verify']['mins'] <= 70 and r['verify']['co'] for r in R) and pv['status'] == 'answered' and 'verified' in t.lower() and 'Open' in t,
             f'PM: Verify the Change writes who, when and the minutes it took on each revision and closes the flag ({[r["verify"] for r in R][:1]}, flag {pv["status"]}, {t!r})')
        step(bool(P) and P['verified'] >= 2 and all(60 <= m <= 70 for m in P['mins']) and P['co'] >= 2 and 'Start Change Order' in P['buttons'], f'PM: the sheet reads verified with the minutes and a possible change order, with Start Change Order ({P and P["mins"]}, {P and P["buttons"]})')
        await tap(pg, '#fa-page [data-fp-planstartco]')
        co = await pg.evaluate("() => { const m = document.getElementById('mbm'); return m && m.getClientRects().length ? (m.querySelector('h3') || {}).innerText || 'open' : ''; }")
        step('Change Order' in co, f'PM: Start Change Order hands off to the platform\'s own change order start ({co!r})')
        await pg.evaluate("() => { const x = document.querySelector('#mbm .mbm-x'); x && x.click(); }")
        await sign_in(pg, 'u_owner')
        await open_project(pg)
        ow = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-planflag]')].map((x) => x.dataset.fpPlanflag)")
        step('planverify' not in ow, f'owner: the verify item is gone once the PM verified ({ow})')

        # ---- 9. the field after the verify: verified, a possible change order, no money; Spanish
        await sign_in(pg, 'u_angel')
        await open_project(pg)
        await tap(pg, '#fa-page [data-fp-planopen]')
        P = await pg.evaluate(PLAN)
        step(bool(P) and P['verified'] >= 2 and P['co'] >= 2 and 'Start Change Order' not in P['buttons'] and not MONEY.findall(P['text']), f'foreman: reads verified by the PM and a possible change order, with no amount and no way to start one ({P and P["buttons"]})')
        await open_project(pg)
        await tab(pg, 'docs')
        F = await pg.evaluate("() => [...document.querySelectorAll('#fa-page [data-fp-folders] > *')].map((r) => (r.querySelector('.fpt-rt') || {}).innerText || '')")
        step(F[:9] == ['Architectural', 'LPC', 'Interior Design', 'Millwork', 'CD Set', 'MEP', 'Sprinklers', 'Structural', 'Spec Sheets'], f'foreman: Documents shows the nine folders in Alan\'s order ({F})')
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_alberto').lang = 'es'; save(); }")
        await sign_in(pg, 'u_alberto')
        await open_project(pg)
        T = await pg.evaluate(TODAY)
        await tap(pg, '#fa-page [data-fp-planopen]')
        await pg.wait_for_timeout(300)
        P = await pg.evaluate(PLAN)
        top = await pg.evaluate("() => (document.getElementById('fa-top') || {}).innerText || ''")
        es = ['Qué Cambió', 'Quién lo Vio', 'Verificado por', 'Hacer una Pregunta', 'No Coincide con la Obra', 'Confirmaste']
        missing = [w for w in es if not P or w not in P['text']]
        english = [w for w in ('What Changed', 'Who Saw It', 'Verified by', 'Ask a Question', 'Does Not Match Site', 'You confirmed', 'Posted by', 'Possible change order') if P and w in P['text']]
        step(bool(T) and 'Cambió un plano' in T['text'] and 'Cambió un Plano' in top and not missing and not english and 'East wall moves 6 inches north' in P['text'], f'crew in Spanish: Today and the changed plan read in Spanish, the designer\'s words stay as written (missing {missing}, English left {english}, top {top[:40]!r})')
        await rules(pg, 'crew in Spanish', 'A Plan Changed', 'plan')
        await shot(pg, '06_plan_spanish')

        why = await pg.evaluate("() => { const b = document.querySelector('#fa-top [data-fa-back]'); if (!b) return 'no Back button'; const q = b.getBoundingClientRect(), e = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return e && (e === b || b.contains(e)) ? '' : 'covered by ' + (e ? (e.id || e.className || e.tagName) : 'nothing'); }")
        await clear_toast(pg)
        ok = await tap(pg, '#fa-top [data-fa-back]')
        back = await pg.evaluate("() => (document.querySelector('#fa-page > [data-fa-screen]') || {}).dataset.faScreen")
        step(ok and back == 'project', f'crew in Spanish: Back returns from the changed plan to the job ({back!r}{"; before the toast was tapped away Back was " + why if why else ""})')
        await pg.evaluate("() => { DB.users.find((u) => u.id === 'u_alberto').lang = 'en'; save(); render(); }")

        real = [e for e in errs if 'ResizeObserver' not in e]
        step(not real, f'no page errors ({real[:3]})')
        await b.close()
    print(f'\n{N[0] - len(FAILS)} of {N[0]} steps pass')
    if FAILS:
        print('FAILED:'); [print('  ' + f) for f in FAILS]
        sys.exit(1)

asyncio.run(main())
