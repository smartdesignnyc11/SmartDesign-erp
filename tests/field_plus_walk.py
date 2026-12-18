"""Every button on the field app's plus, for every person, walked at 390x844.

Alan, 12-18: "We need to make sure that all the buttons on the plus menu take you to the right page. For example -
when you press document, it takes you to the delivery page or at least what I think is the delivery page. When you
click the delivery page it takes you to the same place as when you click document... Flag also takes you to a random
page that I have no idea what that page is for exactly."

For each person (owner, PM, coordinator, foreman, crew, driver, designer, billing, controller) the walk presses the
plus and then every button on it, one at a time, and reads where the person landed:
- the button opens something;
- it is a page of the field app, not an office page drawn inside the frame;
- no two buttons land on the same page;
- the page's heading is the button's own words;
- the page does not scroll sideways, and Back puts the person where they were;
- who has which button follows Alan's rules: crew and drivers have no Meeting, RFI / RFQ or Change Order; the people
  he named for RFI and RFQ (the coordinator, billing and the controller, PMs, foremen, designers) have it.

Two buttons are owed a page of their own and are printed as OWED, not passed, each with why:
- Request Material opens the office's Material Requests page. Alan is asking Alberto and Angel how it should flow.
- Camera opens the office's Files page and starts the camera. Its own page (photo and video, as Alan described on
  page 2 of the mock-ups) is not built.
An OWED button still has to open something and must not share its page with another button.

Signing in is by script; every other step is a tap or a read of the screen.

    python3 build.py && cd tests && ./slot.sh python3 field_plus_walk.py
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

FAILS = []
OWES = []
N = [0]
PEOPLE = [('u_owner', 'owner'), ('u_alan', 'PM'), ('u_chen', 'coordinator'), ('u_angel', 'foreman'), ('u_alberto', 'crew'), ('u_alex', 'driver'),
          ('u_sarah', 'designer'), ('u_billing', 'billing'), ('u_controller', 'controller')]
OWED = {
    'request': 'opens the office\'s Material Requests page; waits on what Alberto and Angel tell Alan',
    'camera': 'opens the office\'s Files page and starts the camera; its own page (photo and video) is not built',
}
FIELD_ONLY = ('meeting', 'rfi', 'co')            # never for crew or drivers
RFI_PEOPLE = ('owner', 'PM', 'coordinator', 'foreman', 'designer', 'billing', 'controller')
PAGES = ['fco-page', 'frq-page', 'fmeet-page', 'fdl-page', 'fdoc-page', 'fg-page', 'ft-page']

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

def owed(msg):
    print('OWED ' + msg, flush=True)
    OWES.append(msg)

async def tap(pg, sel):
    try:
        await pg.locator(sel).first.tap(timeout=3000)
    except Exception as e:
        print('  (could not tap ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(350)
    return True

LAND = """(ids) => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const own = ids.find((i) => document.getElementById(i)) || '';
  const host = document.body.classList.contains('fa-host');
  const v = document.querySelector('.view.on');
  const scr = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  const se = document.scrollingElement, body = own ? document.querySelector('#' + own + ' .ft-body') : null;
  return { own: own, host: host, view: host && v ? v.id.replace(/^v-/, '') : '', screen: scr ? scr.dataset.faScreen : '',
    title: (own ? (document.querySelector('#' + own + ' .ft-tt') || {}).innerText : (document.querySelector('#fa-top .fa-title') || {}).innerText) || '',
    sideways: Math.max(se.scrollWidth - se.clientWidth, body ? body.scrollWidth - body.clientWidth : 0),
    back: own ? '#' + own + ' .ft-top .ft-ib' : '#fa-top [data-fa-back]' };
}"""
CLEAN = """(ids) => { try { ids.forEach((i) => { const e = document.getElementById(i); e && e.remove(); }); document.body.classList.remove('ft-open'); } catch (e) {} }"""

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '10:10')
        table = {}
        for uid, who in PEOPLE:
            await pg.evaluate(CLEAN, PAGES)
            await sign_in(pg, uid)
            await pg.wait_for_timeout(300)
            if not await pg.evaluate("() => typeof faOn === 'function' && faOn()"):
                step(False, f'{who}: the field app is on')
                continue
            await tap(pg, '#fa-bar [data-fa-tab="chats"]')
            home = await pg.evaluate(LAND, PAGES)
            await tap(pg, '#fa-bar [data-fa-tab="plus"]')
            B = await pg.evaluate("() => [...document.querySelectorAll('#fa-sheet [data-fa-create]')].map((b) => ({ k: b.dataset.faCreate, t: b.innerText.trim().split('\\n')[0] }))")
            keys = [x['k'] for x in B]
            table[who] = keys
            step(len(B) >= 1 and len(set(keys)) == len(keys), f'{who}: the plus opens, each button once ({keys})')
            if who in ('crew', 'driver'):
                step(not any(k in keys for k in FIELD_ONLY), f'{who}: no Meeting, RFI / RFQ or Change Order ({keys})')
            if who in RFI_PEOPLE:
                step('rfi' in keys and 'co' in keys, f'{who}: RFI / RFQ and Change Order are on the plus ({keys})')
            seen = {}
            for x in B:
                k, t = x['k'], x['t']
                if not await pg.evaluate("() => !!document.querySelector('#fa-sheet.on')"):
                    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
                pg.once('filechooser', lambda fc: None)
                await tap(pg, f'#fa-sheet [data-fa-create="{k}"]')
                L = await pg.evaluate(LAND, PAGES)
                where = L['own'] or ('office:' + L['view'] if L['host'] else '')
                step(bool(where), f'{who}: {t} opens something ({where or "nothing"})')
                if not where:
                    continue
                if where in seen:
                    step(False, f'{who}: {t} lands on the same page as {seen[where]} ({where})')
                else:
                    step(True, f'{who}: {t} has a page no other button opens ({where})')
                    seen[where] = t
                if L['own']:
                    step(True, f'{who}: {t} opens a page of the field app ({L["own"]})')
                    step(L['title'].strip() == t, f'{who}: the page is headed with the button\'s words ({L["title"].strip()!r} for {t!r})')
                elif k in OWED:
                    owed(f'{who}: {t} {OWED[k]} ({where})')
                else:
                    step(False, f'{who}: {t} opens a page of the field app, not an office page ({where})')
                step(L['sideways'] <= 0, f'{who}: {t} does not scroll sideways ({L["sideways"]})')
                await tap(pg, L['back'])
                A = await pg.evaluate(LAND, PAGES)
                step(not A['own'] and not A['host'] and A['screen'] == home['screen'], f'{who}: Back from {t} puts them where they were ({A["own"] or A["view"] or A["screen"]})')
                if A['own'] or A['host']:
                    await pg.evaluate(CLEAN, PAGES)
                    await sign_in(pg, uid)
                    await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        print('\nWho has which button:')
        for who, keys in table.items():
            print('  %-12s %s' % (who, ', '.join(keys)))
        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    owes = sorted(set(m.split(': ', 1)[1].split(' (')[0] for m in OWES))
    if owes:
        print('\nOWED a page of their own (%d places):' % len(OWES))
        for m in owes: print('  ' + m)
    if FAILS:
        print('\n%d of %d steps FAIL' % (len(FAILS), N[0]))
        for m in FAILS: print('  ' + m)
        sys.exit(1)
    print('\n%d of %d steps pass%s' % (N[0], N[0], ', %d owed' % len(OWES) if OWES else ''))

asyncio.run(main())
