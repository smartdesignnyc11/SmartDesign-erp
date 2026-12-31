"""The field app on its own (Alan, 12-30: "we need to separate the field app from the erp until we perfect it").

The field test site is packaged with SD_FIELD_ONLY set (platform/field_test_site.py). This walk packages it the same
way, opens that page and checks that nothing of the platform can be reached from it:
  the name list shows only the firm's own people, under the field app's name; the field app is on with no link word,
  at a phone's width and a desk's; Settings has no way to the full platform; field=0 does not leave; a client
  remembered on the phone gets the name list, not the client portal. And the platform's own build is unchanged:
  with no word set, the switch and the way out are still there (tests/field_app_walk.py walks that side).
Run: ./slot.sh python3 field_only_walk.py
"""
import asyncio, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = tempfile.mkdtemp(prefix='sd_field_only_')
subprocess.run([sys.executable, os.path.join(ROOT, 'platform', 'field_test_site.py'), OUT], check=True, stdout=subprocess.DEVNULL)
PLAIN = os.environ.get('SD_DIST') or os.path.join(ROOT, 'dist', 'smartdesigns_projects.html')
os.environ['SD_DIST'] = os.path.join(OUT, 'index.html')
sys.path.insert(0, HERE)
from harness import async_playwright, open_app, sign_in, http_url  # noqa: E402

FAILS = []
N = [0]

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

STATE = """() => { const vis = (e) => !!e && e.getClientRects().length > 0; const si = document.getElementById('signin');
  return { only: window.SD_FIELD_ONLY === true, fa: typeof faOn === 'function' && faOn(), signin: !!si && si.classList.contains('on'),
    names: [...document.querySelectorAll('#signin [data-signin]')].map((b) => b.dataset.signin), brand: (document.querySelector('#signin .brand .name') || {}).textContent || '',
    words: si ? si.innerText : '', bar: vis(document.getElementById('fa-bar')), rail: [...document.querySelectorAll('.rail, .side, #nav, .topbar, .bnav, #bnav, .tabbar')].filter(vis).map((e) => e.id || e.className).slice(0, 4),
    user: (typeof currentUser === 'function' && currentUser() || {}).id || '', scr: typeof faScr !== 'undefined' ? faScr : '', q: location.search }; }"""

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.goto(http_url())
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=90000)
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} }")
        users = await pg.evaluate("() => DB.users.map((u) => ({ id: u.id, role: u.role, client: !!u.clientId }))")
        out = [u['id'] for u in users if u['role'] == 'client' or u['client'] or str(u['role']).startswith('mb_')]
        # ---- 1. the name list
        await pg.evaluate("() => signOut()")
        await pg.wait_for_timeout(600)
        s = await pg.evaluate(STATE)
        step(s['only'] and s['signin'], f'the packaged page is the field app on its own and opens on the name list ({s["only"]}, {s["signin"]})')
        step(len(out) >= 2 and not [x for x in s['names'] if x in out] and 'u_angel' in s['names'] and 'u_alberto' in s['names'] and 'u_owner' in s['names'],
             f'the name list has the firm\'s own people and no client or acquisitions name ({len(s["names"])} names; left out {out})')
        step(s['brand'] == 'SmartDesign Field' and 'SmartDesigns Projects' not in s['words'] and 'hosted version' not in s['words'], f'it is under the field app\'s own name ({s["brand"]!r})')
        # ---- 2. on, with no link word
        await pg.locator('#signin [data-signin="u_angel"]').tap()
        await pg.wait_for_timeout(900)
        await sign_in(pg, 'u_angel')
        s = await pg.evaluate(STATE)
        step(s['fa'] and s['bar'] and s['q'] == '', f'picking a name opens the field app with no word in the link ({s["fa"]}, bar {s["bar"]}, {s["q"]!r})')
        # ---- 3. no way to the platform
        await pg.evaluate("() => { faGoOwn('settings'); }")
        await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => ({ scr: faScr, leave: document.querySelectorAll('[data-fa-leave]').length, words: (document.getElementById('fa-settings') || document.getElementById('fa-page')).innerText })")
        step(st['scr'] == 'settings' and st['leave'] == 0 and 'Full Platform' not in st['words'] and 'Platform' not in st['words'], f'Settings has no way to the full platform ({st["leave"]} rows)')
        await pg.evaluate("() => { faLeave(); }")
        await pg.wait_for_timeout(400)
        s = await pg.evaluate(STATE)
        step(s['fa'] and s['bar'], 'the old way out does nothing here: the field app is still on')
        await pg.goto(http_url() + '?field=0')
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=90000)
        await pg.wait_for_timeout(900)
        s = await pg.evaluate(STATE)
        step(s['fa'] and s['bar'] and s['user'] == 'u_angel', f'a link with field=0 does not leave the field app ({s["fa"]}, {s["user"]})')
        # ---- 4. a client remembered on the phone gets the name list, never the portal
        await pg.evaluate("u => { DB.deviceUser = u; save(); render(); }", out[0])
        await pg.wait_for_timeout(900)
        s = await pg.evaluate(STATE)
        step(s['signin'] and not s['fa'] and s['user'] in ('', None) and out[0] not in s['names'], f'a client remembered on this phone gets the name list, not the client portal ({s["signin"]}, user {s["user"]!r})')
        await pg.locator('#signin [data-signin="u_alberto"]').tap()
        await pg.wait_for_timeout(900)
        await sign_in(pg, 'u_alberto')
        # ---- 5. a desk's width
        await pg.set_viewport_size({'width': 1280, 'height': 800})
        await pg.evaluate("() => render()")
        await pg.wait_for_timeout(700)
        s = await pg.evaluate(STATE)
        side = await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
        step(s['fa'] and s['bar'] and side <= 0, f'at a desk\'s width it is still the field app, with no sideways scroll ({s["fa"]}, {side}px)')
        step(not errs, f'no script errors ({errs[:3]})')
        await b.close()
        # ---- 6. the platform's own build is unchanged: no word, so the switch decides
        os.environ['SD_DIST'] = PLAIN
        import importlib, harness
        importlib.reload(harness)
        b, pg, errs = await harness.open_app(p, phone=True)
        await pg.goto(harness.http_url())
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=90000)
        await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} }")
        await harness.sign_in(pg, 'u_angel')
        s = await pg.evaluate(STATE)
        step(not s['only'] and not s['fa'], f'the platform\'s own build has no such word and opens as the platform ({s["only"]}, {s["fa"]})')
        await pg.evaluate("() => signOut()")
        await pg.wait_for_timeout(500)
        s = await pg.evaluate(STATE)
        step(s['brand'] == 'SmartDesigns Projects' and [x for x in s['names'] if x in out], f'its name list is the platform\'s, clients included ({s["brand"]!r})')
        await b.close()
    print(('ALL PASS (%d steps)' % N[0]) if not FAILS else '%d of %d passed' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
