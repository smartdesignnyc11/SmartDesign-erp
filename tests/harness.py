"""Shared Playwright helpers. Every suite opens the build next to it (dist/), never a hardcoded path.
The app's day is pinned to 2026-09-03 (today()); seeded demo data loads on first boot."""
import os, asyncio, json
from playwright.async_api import async_playwright
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pwlaunch  # noqa: E402,F401  (browser fallback, see pwlaunch.py)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# SD_DIST names another build to open (a copy built while a long suite holds dist/); the default is dist/.
URL = 'file://' + (os.environ.get('SD_DIST') or os.path.join(ROOT, 'dist', 'smartdesigns_projects.html'))
# The demo owner is a person (DEMO_OWNER in src/app.js, CoS 11-05): a stamp, a log line or an audit row the owner writes
# names her. 'Owner' alone is the role's word (a task for the owner's seat, "the Owner approves").
# A suite that reloads the page opens the build over a local web server (http_url()), as the hosted app is opened. Over
# file:// headless Chromium hands a reloaded page another storage area every other reload (lane FA4, 12-17: a key set
# before the reload was gone after it and back on the next, a write made in between went to the other area), which
# made the looks, the switch and the frame after a reload fail at random in the field walks.
_HTTP = None
def http_url():
    global _HTTP
    if _HTTP is None:
        import http.server, threading, functools
        class _Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        d = os.path.dirname(URL[len('file://'):])
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=d))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        _HTTP = 'http://127.0.0.1:%d/%s' % (srv.server_address[1], os.path.basename(URL))
    return _HTTP
OWNER = 'Maren Holloway'
USERS = ['u_owner', 'u_alan', 'u_chen', 'u_angel', 'u_alberto', 'u_alex', 'u_klein', 'u_sarah', 'u_billing', 'u_controller']
DESKTOP = {'width': 1440, 'height': 900}
PHONE = {'width': 390, 'height': 844}

async def open_app(p, phone=False, scale=None):
    scale = scale or int(os.environ.get('SD_SCALE', '0')) or None      # SD_SCALE=2: pictures a person will look at
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport=PHONE if phone else DESKTOP, is_mobile=phone, has_touch=phone, **({'device_scale_factor': scale} if scale else {}))
    # The Buy Board opens on its Table on the desktop (src/puschedule.js, CoS 11-06). Suites written for the Needs board
    # pin Needs, the person's remembered choice; SD_PU_VIEW=default leaves the default (tests/pu_table_test.py clears
    # the choice itself, and the screen and counts lints run once with the default to see the Table).
    if (os.environ.get('SD_PU_VIEW') or 'needs') != 'default':
        await ctx.add_init_script("try { localStorage.setItem('sd.pu.view.desk', 'needs'); localStorage.setItem('sd.pu.view.phone', 'needs'); } catch (e) {}")
    # Offline suites never reach the real AI service. The file:// demo calls api.anthropic.com directly; a container
    # that blocks it logs a CORS console error, which failed billback_gate, livejobs and spanish on 11-18 for reasons
    # outside the app. Refusing the call makes it a plain network error (filtered below as ERR_) on every machine.
    # A suite that mocks the AI registers its own page.route, which takes precedence over this one.
    await ctx.route('https://api.anthropic.com/**', lambda r: r.abort())
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append('console: ' + m.text))
    await pg.goto(URL)
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
    # A phone run must lay out at the phone's width. Without the viewport meta the page lays out at 980px
    # and every sideways-scroll check passes vacuously (the round-4 recovery lost that tag).
    want = (PHONE if phone else DESKTOP)['width']
    got = await pg.evaluate('innerWidth')
    if got != want: raise SystemExit(f'layout width {got}, expected {want}: is the viewport meta missing?')
    return b, pg, errs

# The demo's clock is the real day scaled into 07:30 to 17:30 (appClock in src/app.js), so a walk that taps "End of Day"
# or reads "a time that has passed" gave another answer late at night than in the afternoon (field_task_walk failed two
# steps at 23:10 New York time on 12-18: every time of day had passed). A suite whose steps depend on the hour sets the
# clock first. The clock keeps running from there; only the starting hour is fixed. Returns what the app's clock reads.
SET_CLOCK = """(hm) => { const R = Date, s = (c) => { const p = String(c).split(':').map(Number); return 3600 * p[0] + 60 * p[1] + (p[2] || 0); },
  off = Math.round((s(hm) - s(appClock())) * 2.4 * 1000);
  function D(...a) { if (!new.target) return new R(R.now() + off).toString(); return Reflect.construct(R, a.length ? a : [R.now() + off], new.target); }
  D.prototype = R.prototype; D.now = () => R.now() + off; D.parse = R.parse; D.UTC = R.UTC; window.Date = D; return String(appClock()).slice(0, 5); }"""

async def set_clock(pg, hm):
    got = await pg.evaluate(SET_CLOCK, hm)
    if abs((int(got[:2]) * 60 + int(got[3:5])) - (int(hm[:2]) * 60 + int(hm[3:5]))) > 1: raise SystemExit(f'set_clock({hm}): the app clock reads {got}')
    return got

async def sign_in(pg, uid, first_day=True):
    await pg.evaluate("u => { signIn(u); render(); }", uid)
    await pg.wait_for_timeout(150)
    # the field app, when it is on, draws its frame (and the first-day walkthrough) on that render: wait for it rather
    # than reading the screen too early, then finish the walkthrough the way the person would (lane FA4)
    try:
        await pg.wait_for_function("() => !(typeof faOn === 'function' && faOn()) || !!document.querySelector('#fa-top')", timeout=5000)
    except Exception:
        pass
    if first_day and not await finish_first_day(pg):
        # a walkthrough that will not finish covers every screen behind it: no suite may read on underneath it
        raise SystemExit('FAIL sign_in(%s): the first-day walkthrough did not finish, stuck on page %r' % (uid, await pg.evaluate(FF_PAGE)))

# The field app's first-day walkthrough (src/fieldfirst.js) shows the first time a person opens the field app. A suite
# that is not about it finishes it as the person would: Continue on each page, Skip Tour where the page offers it
# (the feature pages), Allow Notifications on the last. No hidden switch in the app: this is the person's own way through.
FF_PAGE = "() => { const w = document.querySelector('#ff-first [data-ff-page]'); return w ? w.dataset.ffPage + '|' + (w.dataset.ffN || '') : ''; }"
async def finish_first_day(pg):
    did = False
    for _ in range(30):
        at = await pg.evaluate(FF_PAGE)
        if not at:
            break
        did = True
        skip = await pg.evaluate("() => !!document.querySelector('#ff-first [data-ff-skip]')")
        sel = '#ff-first [data-ff-skip]' if skip else '#ff-first [data-ff-next]'
        try:
            await pg.locator(sel).first.tap(timeout=3000)
        except Exception:
            pass  # a button the person cannot tap is not pressed some other way: the page stays, and the loop reports it
        # Allow Location opens the location notice. The harness answers Not Now, so every suite starts with the clock
        # manual, as before; field_first_walk.py is the suite that agrees.
        try:
            if at.startswith('clock') and await pg.locator('#mbm #mbm-cancel').count():
                await pg.locator('#mbm #mbm-cancel').tap(timeout=3000)
        except Exception:
            pass
        try:
            await pg.wait_for_function("(was) => ((() => { const w = document.querySelector('#ff-first [data-ff-page]'); return w ? w.dataset.ffPage + '|' + (w.dataset.ffN || '') : ''; })()) !== was", arg=at, timeout=5000)
        except Exception:
            pass
    if did:
        # the closing toast ("You are set up ...") is read and goes, as it does for the person, before the suite reads Home
        try:
            await pg.wait_for_function("() => !document.getElementById('toast').classList.contains('on')", timeout=9000)
        except Exception:
            pass
    return not await pg.evaluate(FF_PAGE)

async def go(pg, view):
    await pg.evaluate("v => { view = v; render(); }", view)
    await pg.wait_for_timeout(120)

class Checks:
    def __init__(self): self.n = 0; self.fail = []
    def ok(self, cond, msg):
        self.n += 1
        if not cond: self.fail.append(msg); print('FAIL', msg)
    def done(self):
        print('ALL PASS' if not self.fail else f'{len(self.fail)} FAILED', f'({self.n} checks)')
        return 0 if not self.fail else 1

async def attach_workspace(pg, uid, path=None):
    """Load a workspace JSON for `uid` into the open page (gsAttachWorkspace), so gcDemoConnect() serves it as
    the Loaded Workspace. The file comes from an absolute path OUTSIDE the repo, or from the env var
    SD_WORKSPACE_<UID> (e.g. SD_WORKSPACE_u_chen); a path inside the repo is refused, so a real mailbox never
    lands in the tree (CLAUDE.md, Privacy). docs/ARCHITECTURE.md ("Demo Workspace") has the JSON shape."""
    path = path or os.environ.get('SD_WORKSPACE_' + uid) or os.environ.get('SD_WORKSPACE_' + uid.upper())
    if not path: raise SystemExit(f'attach_workspace: no path and no SD_WORKSPACE_{uid} in the environment')
    real = os.path.realpath(path)
    if not os.path.isabs(path): raise SystemExit(f'attach_workspace: {path} is not an absolute path')
    if real == os.path.realpath(ROOT) or real.startswith(os.path.realpath(ROOT) + os.sep):
        raise SystemExit(f'attach_workspace: {path} is inside the repo; workspace files stay outside it')
    with open(real, encoding='utf-8') as f: ws = json.load(f)
    return await pg.evaluate("([u, ws]) => gsAttachWorkspace(u, ws)", [uid, ws])
# ---------------------------------------------------------------- QuickBooks snapshot (BACKLOG §1.6 item 5)
def qbo_snapshot_path(path=None):
    """The snapshot lives OUTSIDE the repo and is never committed: an absolute path, or the SD_QBO_SNAPSHOT
    environment variable. A path inside the repo is refused so that no real export can be seeded or published."""
    p = path or os.environ.get('SD_QBO_SNAPSHOT') or ''
    if not p: raise ValueError('no snapshot path: pass one or set SD_QBO_SNAPSHOT')
    if not os.path.isabs(p): raise ValueError(f'the snapshot path must be absolute: {p}')
    real = os.path.realpath(p)
    root = os.path.realpath(ROOT)
    if real == root or real.startswith(root + os.sep):
        raise ValueError(f'refused: {p} is inside the repo; keep the QuickBooks snapshot outside it')
    return real

async def load_qbo_snapshot(pg, path=None):
    """Read a QuickBooks snapshot JSON from outside the repo and load it through the app's own import paths
    (qboLoad in the page). Returns qboLoad's result: counts of what was added or updated."""
    real = qbo_snapshot_path(path)
    with open(real, encoding='utf-8') as f: snap = json.load(f)
    if not isinstance(snap, dict) or snap.get('source') != 'quickbooks':
        raise ValueError('not a QuickBooks snapshot: expected {"source": "quickbooks", ...}')
    out = await pg.evaluate("s => qboLoad(s)", snap)
    await pg.wait_for_timeout(150)
    return out
