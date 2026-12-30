"""The field app's first day, Help, To Do's clock rows and My Hours (lane FA4, docs/FIELD_APP_PLAN.md "Three looks and
the first day", docs/FIELD_APP.md "The first-day walkthrough reviewed"; mock-ups Welcome1 to Welcome11, ToDo, Hours),
walked as the person at 390x844.

Alberto (crew) in Spanish, Angel (the foreman) in English and the PM go through the first-day walkthrough by taps: the
language, the look (a tap previews it), the clock (Allow Location asks the browser only on that tap), the assistant and
its name, the feature pages (Skip Tour only there), notifications last. It resumes where they left it after a reload,
never shows again once finished, and Help shows the pages again. Then To Do (the foreman's hours to approve, the crew's
clock question) and My Hours. Signing in, turning the switch on and three facts set beforehand (the Spanish reviewed
by the office, a day of Alberto's with no lunch punched, a counter on the browser's location and notification asks)
are done by script; every other step is a tap, a typed key or a read of the screen. The app's own functions are read
only to know what the screen must show. One PASS or FAIL line per step; the failed steps are printed again at the end.

    python3 build.py && cd tests && ./slot.sh python3 field_first_walk.py
    FF_SHOTS=/some/folder/outside/the/repo  saves the screenshots (390x844, scale 2, White and Black)
    python3 field_first_walk.py --capture-off   prints the switch-off fingerprints to pin (run it on master's build)
"""
import asyncio, datetime, hashlib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in, finish_first_day, http_url, PHONE  # noqa: E402

SHOTS = os.environ.get('FF_SHOTS', '')
GLYPH = re.compile('[\u2190-\u21ff\u2700-\u27bf\u2600-\u26ff\u25a0-\u25ff\u203a\u2039\u00d7\u2713\u2714\u2715\u2716\u2022\U0001F300-\U0001FAFF]')
MONEY = re.compile(r'\$\s?\d|\b\d[\d,]*\.\d\d\b|\bpay\b|\bpaid\b|\brate\b|\bwages?\b|\bgross\b|\bpago\b|\bpagad|\btarifa\b|\bsueldo\b|\bsalario\b|\bcost\b|\bcosto\b', re.I)
LOOKS = {'mono': '#f4f4f2', 'paper': '#f4f1ea', 'blue': '#f4f5f7'}
FEATURE = {'chats', 'plus', 'plans', 'todo', 'job'}
# The platform with the switch off, as master drew it before this lane (879d528): each person's first page, its bar and
# its words (digits read as #, so a clock's minutes do not count as a change). Captured with --capture-off on master.
OFF_MASTER = {
    'u_alberto': {'view': 'v-time', 'bar': ['Clock', 'Requests', 'Schedule', 'Messages'], 'sha': 'fa422f35912e'},
    'u_angel': {'view': 'v-ftoday', 'bar': ['Today', 'Daily Log', 'Site', 'Requests', 'Messages'], 'sha': '33025b23e701'},
    'u_alan': {'view': 'v-home', 'bar': ['Today', 'Projects', 'Clients', 'Tasks', 'Messages'], 'sha': 'e08e630eb109'},
}
OFF_SIGN = """(uid) => { try { localStorage.removeItem('sd.fieldapp'); } catch (e) {} signIn(uid); render(); }"""
OFF_READ = """() => { const vis = (e) => !!e && e.getClientRects().length > 0;
  const v = document.querySelector('.view.on');
  return { view: v ? v.id : '', bar: [...document.querySelectorAll('.tabbar button, .tabbar a, .mtabs button')].filter(vis).map((b) => b.innerText.trim().split('\\n')[0].trim()),
    text: v ? v.innerText : '', fa: !!document.querySelector('#fa-top, #fa-page, #fa-bar, #ff-first') || document.body.classList.contains('fa-on') }; }"""

async def off_page(pg, uid):
    # the person's first page with the switch off, read once it has stopped changing (a page that draws in parts
    # is read whole, on master and here alike)
    await pg.evaluate(OFF_SIGN, uid)
    last = None
    for _ in range(20):
        await pg.wait_for_timeout(250)
        o = await pg.evaluate(OFF_READ)
        if last and o == last:
            return o
        last = o
    return last


def fingerprint(text):
    t = re.sub(r'\d', '#', text or '')
    t = re.sub(r'\s+', ' ', t).strip()
    return hashlib.sha1(t.encode('utf-8')).hexdigest()[:12]

# set beforehand by script: the office recorded the Spanish review (so a crew member may choose Spanish, the menu's own
# rule), and Alberto's day today, closed and sent, with no lunch punched (the clock asks him about it)
SETUP = """() => {
  DB.company.esReview = { reviewedBy: 'Jeanette', note: 'walk', approvedBy: 'Owner', approvedAt: appNowIso() };
  const e = (DB.time || []).find((t) => t.empId === 'em2' && t.date === today() && t.out && !t.payrollId);
  if (!e) return false;
  e.breakMin = 0; e.pauses = [];
  save(); return true; }"""
# a counter on the browser's two asks (location, notifications), installed before the app loads. The browser is one
# that has not been asked about notifications yet (a new phone): a headless browser can start at "denied", where the app
# rightly asks nothing, and then the walk could not see the ask on any build.
ASK_INIT = """(() => { window.__ffAsk = { geo: 0, note: 0 };
  try { const G = navigator.geolocation; if (G) { const g = G.getCurrentPosition.bind(G), w = G.watchPosition.bind(G);
    G.getCurrentPosition = function (a, b, c) { window.__ffAsk.geo++; return g(a, b, c); };
    G.watchPosition = function (a, b, c) { window.__ffAsk.geo++; return w(a, b, c); }; } } catch (e) {}
  try { if (window.Notification) { const r = Notification.requestPermission.bind(Notification);
    let state = 'default';
    Object.defineProperty(Notification, 'permission', { configurable: true, get: () => state });
    Notification.requestPermission = function () { window.__ffAsk.note++; state = 'denied'; try { return Promise.resolve(r.apply(null, arguments)).then(() => state, () => state); } catch (e) { return Promise.resolve(state); } }; } } catch (e) {} })();"""

results = []
def step(ok, msg):
    results.append((bool(ok), msg))
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)

def rgb_hex(s):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', s or '')
    return '#%02x%02x%02x' % tuple(int(x) for x in m.groups()) if m else (s or '').strip().lower()

async def booted(pg):
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
    try:
        await pg.wait_for_function("() => !(typeof faOn === 'function' && faOn()) || !!document.querySelector('#fa-top')", timeout=8000)
    except Exception:
        pass

async def tap(pg, sel):
    L = pg.locator(sel).first
    try:
        await L.scroll_into_view_if_needed(timeout=2000)
        await L.tap(timeout=3000)
    except Exception as e:
        print('  (could not tap ' + sel + ': ' + ' '.join(str(e).split())[:600] + ')', flush=True)
        return False
    await pg.wait_for_timeout(200)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

async def raw_sign_in(pg, uid):
    await sign_in(pg, uid, first_day=False)

async def saved(pg):
    # the people records (where the walkthrough, the look and the name live) are in the browser's storage, as they are on
    # the screen, before the page goes away (idbGet reads what a reload will read)
    try:
        await pg.wait_for_function("""async () => { const s = await idbGet(KEY); if (!s) return false;
            try { return JSON.stringify(JSON.parse(s).users) === JSON.stringify(DB.users); } catch (e) { return false; } }""", timeout=20000, polling=300)
    except Exception as e:
        print('  (the people records are not in storage after 20 s: ' + ' '.join(str(e).split())[:200] + ')', flush=True)

PAGE = """() => { const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const o = document.getElementById('ff-first'), w = o && o.querySelector('[data-ff-page]');
  if (!o || !w || !vis(o)) return { on: false };
  const btns = [...o.querySelectorAll('button, input')].filter(vis).map((b) => { const r = b.getBoundingClientRect(); return { t: (b.innerText || b.getAttribute('aria-label') || b.tagName).trim().split('\\n')[0], l: r.left, r: r.right, top: r.top, b: r.bottom, w: r.width, h: r.height }; });
  const gaps = [];
  for (let i = 0; i < btns.length; i++) for (let j = i + 1; j < btns.length; j++) { const a = btns[i], c = btns[j];
    const dx = Math.max(0, Math.max(a.l, c.l) - Math.min(a.r, c.r)), dy = Math.max(0, Math.max(a.top, c.top) - Math.min(a.b, c.b));
    Math.max(dx, dy) < 8 && gaps.push(a.t + '/' + c.t); }
  return { on: true, page: w.dataset.ffPage, n: +w.dataset.ffN, total: +w.dataset.ffTotal, text: o.innerText, aria: [...o.querySelectorAll('[aria-label]')].map((x) => x.getAttribute('aria-label')).join(' '),
    skip: vis(o.querySelector('[data-ff-skip]')), back: vis(o.querySelector('[data-ff-back]')), next: ((o.querySelector('[data-ff-next]') || {}).innerText || '').trim(),
    prim: [...o.querySelectorAll('[data-fa-primary], .btn.primary')].filter(vis).length, small: btns.filter((b) => b.h < 44 || b.w < 44).map((b) => b.t), gaps,
    sideways: Math.max(document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth, o.scrollWidth - o.clientWidth), ground: rgb_bg(o) };
  function rgb_bg(e) { return getComputedStyle(e).backgroundColor; } }"""
SCREEN = """() => {
  const vis = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const own = [...document.querySelectorAll('#fa-page > [data-fa-screen]')].find(vis);
  const v = document.querySelector('.view.on'), se = document.scrollingElement, pg = document.getElementById('fa-page');
  return { own: own ? own.dataset.faScreen : '', view: v && vis(v) ? v.id.replace(/^v-/, '') : '', host: document.body.classList.contains('fa-host'),
    title: (document.querySelector('#fa-top .fa-title') || {}).innerText || '', back: vis(document.querySelector('#fa-top [data-fa-back]')),
    first: vis(document.getElementById('ff-first')), text: pg && vis(pg) ? pg.innerText : '',
    sideways: Math.max(se.scrollWidth - se.clientWidth, pg && vis(pg) ? pg.scrollWidth - pg.clientWidth : 0) };
}"""
# the English words of a page as the app defines them (FF_PAGES), to prove a Spanish page shows none of them
ENGLISH = """(k) => { const P = FF_PAGES[k] || {}, u = faMe(); const L = [P.title, P.sub, P.btn].filter(Boolean);
  ffRowsOf(k, u).forEach((r) => L.push(r[1], r[2])); return L; }"""

OFF_PAGE = {'on': False, 'page': '', 'n': 0, 'total': 0, 'text': '', 'aria': '', 'skip': False, 'back': False, 'next': '', 'prim': 0, 'small': [], 'gaps': [], 'sideways': 0, 'ground': ''}
NOTICE = """() => { const m = document.getElementById('mbm'); const u = faMe() || {};
  return { on: !!m, title: m ? (m.querySelector('h3') || {}).innerText || '' : '', text: m ? m.innerText : '',
    ok: m ? ((m.querySelector('#mbm-ok') || {}).innerText || '').trim() : '', no: m ? ((m.querySelector('#mbm-cancel') || {}).innerText || '').trim() : '',
    acked: !!(u.geoAck && u.geoAck.at && !u.geoAck.off), geo: window.__ffAsk ? window.__ffAsk.geo : -1, note: window.__ffAsk ? window.__ffAsk.note : -1,
    wide: m ? Math.round(m.querySelector('.mbm-box').getBoundingClientRect().right) : 0,
    eng: m ? ((m.querySelector('.mbm-bd') || m).innerText.match(/(When |the app|clocks you|your foreman|It never|job site)/g) || []) : [] }; }"""

async def notice(pg):
    try:
        await pg.wait_for_selector('#mbm #mbm-ok', timeout=3000)
    except Exception:
        pass
    return await pg.evaluate(NOTICE)

async def page(pg):
    P = await pg.evaluate(PAGE)
    return P if P.get('on') else dict(OFF_PAGE)

async def wait_page(pg, want=None, was=None):
    js = "([w, was]) => { const e = document.querySelector('#ff-first [data-ff-page]'); const k = e ? e.dataset.ffPage : ''; return w === null ? k !== was : k === w; }"
    try:
        await pg.wait_for_function(js, arg=[want, was], timeout=5000)
    except Exception:
        pass
    return await page(pg)

async def page_rules(pg, who, P, look=''):
    g = GLYPH.findall(P.get('text', '') + ' ' + P.get('aria', ''))
    step(P['on'] and P['sideways'] <= 0 and P['prim'] == 1 and not g and not P['small'] and not P['gaps'],
         f'{who}: page {P.get("page")} ({P.get("n")} of {P.get("total")}{", " + look if look else ""}) does not scroll sideways ({P.get("sideways")}px), one filled primary ({P.get("prim")}), no glyph icons {g or ""}, tap targets 44 px {P.get("small") or ""} and 8 px apart {P.get("gaps") or ""}')
    step((P['skip'] == (P['page'] in FEATURE)), f'{who}: Skip Tour is on the page only if it is a feature page ({P.get("page")}, skip {P.get("skip")})')

async def toast(pg):
    return await pg.evaluate("() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText + ' | ' + [...t.querySelectorAll('button, a')].map((b) => b.innerText).join(',') : ''; }")

async def todo_truth(pg):
    return await pg.evaluate("""() => { const u = faMe(); return { badge: +((document.querySelector('#fa-bar [data-fa-tab=todo] .fa-n') || {}).innerText || 0), n: faTodoN(), mine: faMine(u).length, offers: faOffers(u).length,
      rows: document.querySelectorAll('#fa-todo [data-tkopen]').length - document.querySelectorAll('#fa-todo [data-fa-given] ~ .fa-todo [data-tkopen]').length }; }""")

async def capture_off():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.goto(http_url())
        await booted(pg)
        for uid in OFF_MASTER:
            o = await off_page(pg, uid)
            print(uid, {'view': o['view'], 'bar': o['bar'], 'sha': fingerprint(o['text']), 'fa': o['fa']})
        await b.close()

async def walk_all(pg, who, look):
    """Help > Start Again, then every page by Continue, each checked in the look the person has."""
    await tap(pg, '#fa-top [data-fa-menu]')
    await tap(pg, '#fa-menu [data-fa-item="help"]')
    await tap(pg, '#fa-page [data-ff-again]')
    P = await wait_page(pg, None, '')
    seen = []
    for _ in range(14):
        if not P.get('on'):
            break
        seen.append(P['page'])
        await page_rules(pg, who, P, look)
        step(rgb_hex(P['ground']) == LOOKS[look], f'{who}: page {P["page"]} is drawn in the {look} look ({rgb_hex(P["ground"])})')
        was = P['page']
        await tap(pg, '#ff-first [data-ff-next]')
        if was == 'clock' and (await notice(pg))['on']:
            await tap(pg, '#mbm #mbm-cancel')  # a person who has not agreed is asked again, and says Not Now again
        P = await wait_page(pg, None, was)
    return seen

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=2 if SHOTS else None)
        await pg.context.add_init_script(ASK_INIT)
        # The walk runs at one hour of the day whenever it is started. The first pages show the time ("11:31", then
        # "12:46 pm" after noon) and the foreman's Today changes again once the site has closed, so the words pinned in
        # OFF_MASTER were true only in the morning: the walk failed every afternoon on that alone (12-17). The clock
        # still runs from here; it is not stopped.
        await pg.clock.install(time=datetime.datetime(2026, 12, 17, 14, 40, tzinfo=datetime.timezone.utc))
        # the walk reloads: it runs over a local web server, as the hosted app does (see http_url in harness.py)
        await pg.goto(http_url())
        await booted(pg)
        try:
            await walk(pg, errs)
        except Exception as e:
            # a screen the walk cannot read is a failed step, and the walk stops there
            step(False, f'the walk stopped: {str(e).splitlines()[0][:200]}')
        await b.close()
    bad = [m for ok, m in results if not ok]
    if bad:
        print('\nFAILED STEPS:')
        for m in bad:
            print('FAIL ' + m)
    print('ALL PASS' if not bad else f'{len(bad)} FAILED', f'({len(results)} steps)')
    return 1 if bad else 0

async def walk(pg, errs):
    if True:
        # ---- 0. the switch off: each person's first page is what master drew, word for word
        for uid, want in OFF_MASTER.items():
            o = await off_page(pg, uid)
            got = {'view': o['view'], 'bar': o['bar'], 'sha': fingerprint(o['text'])}
            step(got == want and not o['fa'], f'switch off: {uid}\'s first page, bar and words are unchanged from master ({got}, frame {o["fa"]})')
        await pg.goto(http_url() + '?field=1')
        await booted(pg)
        ok = await pg.evaluate(SETUP)
        step(ok, 'setup: the Spanish reviewed, a day of Alberto\'s with no lunch punched')

        # ---- 1. Alberto, crew, in Spanish
        who = 'crew'
        await raw_sign_in(pg, 'u_alberto')
        P = await page(pg)
        step(P['on'] and P['page'] == 'lang' and P['n'] == 1, f'{who}: the first time in the field app the walkthrough opens on the language ({P.get("page")})')
        step(P['on'] and 'Elige tu idioma' in P['text'] and 'Choose your language' in P['text'] and 'Español' in P['text'] and 'English' in P['text'],
             f'{who}: the language page reads in both languages before one is chosen ({P.get("text", "")[:80]!r})')
        step(P['on'] and not P['skip'] and not P['back'], f'{who}: the language page has no Skip Tour and no Back (skip {P.get("skip")}, back {P.get("back")})')
        await page_rules(pg, who, P)
        await tap(pg, '#ff-first [data-ff-lang="es"]')
        try:
            await pg.wait_for_function("() => document.body.classList.contains('es')", timeout=5000)
        except Exception:
            pass
        lang = await pg.evaluate("() => DB.users.find((u) => u.id === 'u_alberto').lang")
        t = await toast(pg)
        P = await page(pg)
        step(lang == 'es' and P['next'] == 'Continuar', f'{who}: Español is saved on him and the walkthrough is in Spanish at once ({lang}, button {P.get("next")!r})')
        step('Open' in t or 'Abrir' in t, f'{who}: choosing the language toasts it with an Open link ({t!r})')
        await shot(pg, 'es_20_language')
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'look')
        L = await pg.evaluate("() => [...document.querySelectorAll('#ff-first [data-ff-look]')].map((b) => ({ k: b.dataset.ffLook, on: b.getAttribute('aria-pressed') === 'true', t: b.innerText.split('\\n')[0] }))")
        step(P['page'] == 'look' and [x['k'] for x in L] == ['mono', 'paper', 'blue'] and L[0]['on'] and not any(x['on'] for x in L[1:]),
             f'{who}: the look page lists White and Black (selected first), Ink and Paper, Blue ({L})')
        step(any(x['t'] == 'Blanco y Negro' for x in L), f'{who}: the looks are named in Spanish ({[x["t"] for x in L]})')
        await page_rules(pg, who, P)
        await shot(pg, 'es_20a_look')
        await tap(pg, '#ff-first [data-ff-look="blue"]')
        P = await page(pg)
        t = await toast(pg)
        step(rgb_hex(P['ground']) == LOOKS['blue'] and ('Open' in t or 'Abrir' in t), f'{who}: a tap on Blue previews it live and toasts with Open ({rgb_hex(P["ground"])}, {t!r})')
        await tap(pg, '#ff-first [data-ff-look="mono"]')
        P = await page(pg)
        step(rgb_hex(P['ground']) == LOOKS['mono'], f'{who}: back to White and Black ({rgb_hex(P["ground"])})')
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'clock')
        asked0 = await pg.evaluate("() => window.__ffAsk ? window.__ffAsk.geo : -1")
        bad = [w for w in ('lunch', 'break', 'almuerzo', 'descanso', 'it asks', 'never guesses', 'pregunta') if w in P['text'].lower()]
        step(P['page'] == 'clock' and not bad and P['back'], f'{who}: the clock page has arrive and leave, no lunch, break or "it asks" lines {bad or ""}, and Back')
        built = await pg.evaluate("() => typeof tkSteps === 'function'")
        said = 'pasos' in P['text'].lower() or 'steps' in P['text'].lower()
        step(said == built, f'{who}: the clock page says steps are counted only when the app counts them (says {said}, counts {built})')
        step(asked0 == 0, f'{who}: the browser has not been asked for the location before Allow Location ({asked0})')
        E = await pg.evaluate(ENGLISH, 'clock')
        left = [x for x in E if x in P['text']]
        step(not left and P['next'] and P['next'] != 'Allow Location', f'{who}: the clock page reads in Spanish (English left {left}, button {P["next"]!r})')
        await page_rules(pg, who, P)
        await shot(pg, 'es_20b_clock')
        # Allow Location opens the location notice: "Your clock runs itself" is true only after I Agree
        await tap(pg, '#ff-first [data-ff-next]')
        N = await notice(pg)
        step(N['on'] and N['ok'] == 'Estoy de Acuerdo' and N['no'] == 'Ahora No' and '75' in N['text'] and 'I Agree' not in N['text'],
             f'{who}: Allow Location opens the location notice in Spanish, with the 75 feet rule ({N["title"]!r}, {N["ok"]!r}, {N["no"]!r})')
        step(not N['eng'], f'{who}: every paragraph of the notice they agree to is in Spanish (English left: {N["eng"]})')
        step(N['geo'] == 0 and not N['acked'] and N['wide'] <= 390, f'{who}: nothing is asked of the browser or turned on until they answer, and the notice fits the phone ({N["geo"]} asks, on {N["acked"]}, right edge {N["wide"]})')
        await shot(pg, 'es_20b_notice')
        await tap(pg, '#mbm #mbm-cancel')
        P = await wait_page(pg, 'asst')
        N = await pg.evaluate(NOTICE)
        step(P['page'] == 'asst' and not N['on'] and not N['acked'] and N['geo'] == 0, f'{who}: Not Now moves on with the clock manual and the browser never asked (page {P.get("page")}, on {N["acked"]}, {N["geo"]} asks)')
        await tap(pg, '#ff-first [data-ff-back]')
        P = await wait_page(pg, 'clock')
        step(P['page'] == 'clock', f'{who}: Back goes a page back ({P.get("page")})')
        await tap(pg, '#ff-first [data-ff-next]')
        N = await notice(pg)
        step(N['on'], f'{who}: after Not Now, Allow Location asks again ({N["on"]})')
        await tap(pg, '#mbm #mbm-ok')
        P = await wait_page(pg, 'asst')
        N = await pg.evaluate(NOTICE)
        t = await toast(pg)
        watch = await pg.evaluate("() => typeof geoWatch !== 'undefined' && null != geoWatch")
        step(P['page'] == 'asst' and N['acked'] and N['geo'] >= 1 and watch, f'{who}: I Agree turns the automatic clock on, asks the browser on that tap and moves on (page {P.get("page")}, on {N["acked"]}, {N["geo"]} asks, watching {watch})')
        step(N['note'] == 0 and 'Abrir' in t, f'{who}: agreeing does not ask about notifications, which have their own page, and toasts with Open ({N["note"]} asks, {t!r})')
        rec = await pg.evaluate("() => { const u = faMe(); return [(u.geoAck || {}).at || '', (u.geoAck || {}).lang || '', (DB.audit || []).some((a) => /auto-clock-by-location/.test(JSON.stringify(a)))]; }")
        step(rec[0].startswith('2026-09-03') and rec[1] == 'es' and rec[2], f'{who}: the agreement is recorded on the app\'s day, in the language it was read in, in the audit trail ({rec})')
        await tap(pg, '#ff-first [data-ff-back]')
        P = await wait_page(pg, 'clock')
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'asst')
        N = await pg.evaluate(NOTICE)
        step(P['page'] == 'asst' and not N['on'], f'{who}: once agreed, Allow Location does not ask to agree again (page {P.get("page")}, notice {N["on"]})')
        E = await pg.evaluate(ENGLISH, 'asst')
        rows = await pg.evaluate("() => document.querySelectorAll('#ff-first .ff-row').length")
        left = [x for x in E if x in P['text']]
        step(P['page'] == 'asst' and rows == 6 and not P['skip'] and not left, f'{who}: the assistant page: six things it does, in Spanish, no Skip Tour (rows {rows}, English left {left})')
        await page_rules(pg, who, P)
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'name')
        step(P['page'] == 'name' and not P['skip'], f'{who}: the name page comes next and cannot be skipped by Skip Tour ({P.get("page")}, skip {P.get("skip")})')
        exn = await pg.evaluate("() => (document.querySelector('#ff-first [data-ff-exname]') || {}).innerText || ''")
        step(exn == 'Mi Asistente', f'{who}: with no name yet, the example\'s heading is in Spanish ({exn!r})')
        await pg.locator('#ff-name').tap()
        await pg.keyboard.type('Sol')
        ex = await pg.evaluate("() => (document.querySelector('#ff-first [data-ff-ex]') || {}).innerText || ''")
        step('Sol' in ex, f'{who}: the example line uses the name as it is typed ({ex[:90]!r})')
        for _ in range(3):
            await pg.keyboard.press('Backspace')
        await pg.wait_for_timeout(200)
        exn = await pg.evaluate("() => (document.querySelector('#ff-first [data-ff-exname]') || {}).innerText || ''")
        step(exn == 'Mi Asistente', f'{who}: with the name cleared, the heading is in Spanish again ({exn!r})')
        await pg.keyboard.type('Sol')
        await page_rules(pg, who, await page(pg))
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'chats')
        t = await toast(pg)
        nm = await pg.evaluate("() => DB.users.find((u) => u.id === 'u_alberto').faAsst || ''")
        step(nm == 'Sol' and 'Sol' in t and ('Open' in t or 'Abrir' in t), f'{who}: the name is saved on him and toasted with Open ({nm!r}, {t!r})')
        step(P['page'] == 'chats' and P['skip'], f'{who}: the feature pages start with chats, with Skip Tour ({P.get("page")})')
        E = await pg.evaluate(ENGLISH, 'chats')
        left = [x for x in E if x in P['text']]
        step(not left, f'{who}: the chats page reads in Spanish (English left {left})')
        # closing the browser mid-way: the same page comes back
        await saved(pg)
        await pg.reload()
        await booted(pg)
        await pg.wait_for_timeout(300)
        P = await page(pg)
        step(P['on'] and P['page'] == 'chats', f'{who}: after a reload mid-way the walkthrough resumes on the same page ({P.get("page")})')
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'plus')
        want = await pg.evaluate("() => FA_CREATE.filter((x) => !x.only && x.may()).length")
        rows = await pg.evaluate("() => document.querySelectorAll('#ff-first .ff-row').length")
        step(P['page'] == 'plus' and rows == want and 'Record' not in P['text'], f'{who}: the plus page lists only what his plus button makes today (rows {rows}, Create offers {want})')
        await page_rules(pg, who, P)
        await tap(pg, '#ff-first [data-ff-skip]')
        P = await wait_page(pg, 'notify')
        note0 = await pg.evaluate("() => window.__ffAsk ? window.__ffAsk.note : -1")
        step(P['page'] == 'notify' and P['n'] == P['total'] and not P['skip'], f'{who}: Skip Tour goes to notifications, the last page, which has no Skip Tour ({P.get("n")} of {P.get("total")})')
        step(note0 == 0, f'{who}: the browser has not been asked about notifications before Allow Notifications ({note0})')
        step(P['total'] == 10, f'{who}: the crew walkthrough has ten pages, without the foreman\'s page ({P.get("total")})')
        await page_rules(pg, who, P)
        await tap(pg, '#ff-first [data-ff-next]')
        try:
            await pg.wait_for_function("() => !document.getElementById('ff-first')", timeout=5000)
        except Exception:
            pass
        note1 = await pg.evaluate("() => window.__ffAsk ? window.__ffAsk.note : -1")
        P = await page(pg)
        done = await pg.evaluate("() => (DB.users.find((u) => u.id === 'u_alberto').faFirst || {}).done || ''")
        step(not P['on'] and note1 >= 1 and done.startswith('2026-09-03'), f'{who}: Allow Notifications asks on that tap and ends the walkthrough, stamped on the app\'s day ({note1} asks, done {done!r})')
        asst = await pg.evaluate("() => (document.querySelector('#fa-home [data-fa-row=asst] .fa-rt') || {}).innerText || ''")
        step(asst == 'Sol', f'{who}: Home\'s first row carries the assistant\'s name ({asst!r})')
        await saved(pg)
        await pg.reload()
        await booted(pg)
        await pg.wait_for_timeout(300)
        P = await page(pg)
        asst = await pg.evaluate("() => (document.querySelector('#fa-home [data-fa-row=asst] .fa-rt') || {}).innerText || ''")
        step(not P['on'] and asst == 'Sol', f'{who}: after a reload the walkthrough does not show again and the name stays ({P.get("on")}, {asst!r})')
        await raw_sign_in(pg, 'u_alan')
        await raw_sign_in(pg, 'u_alberto')
        P = await page(pg)
        step(not P['on'], f'{who}: signing in again does not show the walkthrough again ({P.get("page")})')
        # To Do: the clock's question on his own day, linked to his Clock page
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        q = await pg.evaluate("() => { const r = document.querySelector('#fa-todo [data-ff-clockq]'); return r ? r.innerText : ''; }")
        want = await pg.evaluate("() => ffClockQuestion(faMe())")
        step(bool(want) and q and '¿Tomaste almuerzo hoy?' in q, f'{who}: To Do shows the lunch question his clock asks, in Spanish ({q[:60]!r}, clock {want!r})')
        T = await todo_truth(pg)
        step(T['badge'] == T['n'] == T['mine'] + T['offers'], f'{who}: the To Do badge is still his tasks plus offers, the clock\'s question is not counted in it ({T})')
        s = await pg.evaluate(SCREEN)
        step(s['sideways'] <= 0, f'{who}: To Do does not scroll sideways ({s["sideways"]}px)')
        await shot(pg, 'todo_crew')
        await tap(pg, '#fa-todo [data-ff-clockq]')
        s = await pg.evaluate(SCREEN)
        # the Clock is the field app's own page since 12-30 (src/fieldclockpage.js): the question is on its first screen, no scroll
        card = await pg.evaluate("() => { const c = document.querySelector('#fa-clock [data-tklself]'); if (!c || !c.getClientRects().length) return false; const r = c.getBoundingClientRect(), bar = document.getElementById('fa-bar').getBoundingClientRect(); return r.top >= 0 && r.bottom <= bar.top; }")
        step(s['own'] == 'clock' and card, f'{who}: the row opens his Clock page with the question on its first screen ({s["own"]}, card {card})')
        await tap(pg, '#fa-top [data-fa-back]')
        # My Hours: his own week, one line a day, hours only
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="hours"]')
        s = await pg.evaluate(SCREEN)
        H = await pg.evaluate("""() => { const e = ffEmp(), W = timeWeekOf(e.id, today()), r = [...document.querySelectorAll('#ff-hours [data-ff-day]')];
          return { days: r.map((x) => x.dataset.ffDay), from: W.from, to: W.to, want: tkHm(W.hours), total: (document.querySelector('#ff-hours [data-ff-total]') || {}).innerText || '',
            totalN: +((document.querySelector('#ff-hours [data-ff-total]') || {}).dataset || {}).ffTotal, appr: +((document.querySelector('#ff-hours [data-ff-appr]') || {}).dataset || {}).ffAppr,
            wait: +((document.querySelector('#ff-hours [data-ff-wait]') || {}).dataset || {}).ffWait, head: (document.querySelector('#ff-hours [data-ff-week]') || {}).innerText || '',
            tops: r.map((x) => Math.round(x.getBoundingClientRect().top)), lefts: r.map((x) => Math.round(x.getBoundingClientRect().left)) }; }""")
        step(s['own'] == 'hours' and s['back'], f'{who}: menu > My Hours opens his week inside the frame, with Back ({s["own"] or s["view"]})')
        step(len(H['days']) == 7 and H['days'][0] == H['from'] and H['days'][-1] == H['to'] and H['tops'] == sorted(H['tops']) and len(set(H['lefts'])) == 1,
             f'{who}: seven lines, Monday to Sunday, one under the other ({H["days"][:1]}..{H["days"][-1:]}, week {H["from"]} to {H["to"]})')
        step(('Semana del' in H['head']) and H['total'] and abs(H['appr'] + H['wait'] - H['totalN']) < 0.02 and H['wait'] >= 8,
             f'{who}: Week of with the dates, the total is the clock\'s week, approved and waiting add up to it ({H["head"]!r}, total {H["total"]!r} = {H["want"]!r}, approved {H["appr"]}, waiting {H["wait"]})')
        m = MONEY.findall(s['text'])
        step(not m and s['sideways'] <= 0, f'{who}: My Hours shows hours only, no money words {m or ""}, and does not scroll sideways ({s["sideways"]}px)')
        await shot(pg, 'hours_crew')
        # Help: the pages again, then the whole walkthrough again
        await tap(pg, '#fa-top [data-fa-back]')
        await tap(pg, '#fa-top [data-fa-menu]')
        items = await pg.evaluate("() => [...document.querySelectorAll('#fa-menu [data-fa-item]')].map((b) => b.dataset.faItem)")
        step('help' in items and items.index('help') == len(items) - 2, f'{who}: Help is in the menu, before Sign Out ({items})')
        await tap(pg, '#fa-menu [data-fa-item="help"]')
        s = await pg.evaluate(SCREEN)
        hp = await pg.evaluate("() => [...document.querySelectorAll('#ff-help [data-ff-help]')].map((b) => b.dataset.ffHelp)")
        step(s['own'] == 'help' and s['back'] and 'chats' in hp and 'job' not in hp and s['sideways'] <= 0, f'{who}: Help lists the walkthrough\'s pages, not the foreman\'s ({hp})')
        await tap(pg, '#ff-help [data-ff-help="chats"]')
        s = await pg.evaluate(SCREEN)
        rows = await pg.evaluate("() => document.querySelectorAll('#ff-helppage .ff-row').length")
        step(s['own'] == 'helppage' and rows >= 3 and s['back'] and not s['first'], f'{who}: Help > Chats shows the chats page again inside the frame ({s["own"]}, {rows} rows, title {s["title"]!r})')
        await tap(pg, '#fa-top [data-fa-back]')
        s = await pg.evaluate(SCREEN)
        step(s['own'] == 'help', f'{who}: Back returns to Help ({s["own"]})')
        await tap(pg, '#ff-help [data-ff-again]')
        P = await page(pg)
        step(P['on'] and P['n'] == 1, f'{who}: Start Again runs the whole walkthrough from its first page ({P.get("page")})')
        fin = await finish_first_day(pg)
        step(fin, f'{who}: and it can be finished again')

        # ---- 2. Angel, the foreman, in English: every page by Continue
        who = 'foreman'
        await raw_sign_in(pg, 'u_angel')
        P = await page(pg)
        seen = []
        names = {'lang': '20_language', 'look': '20a_look', 'clock': '20b_clock', 'asst': '20c_assistant', 'name': '20d_name', 'chats': '20e_chats', 'plus': '20f_plus', 'plans': '20g_plans', 'todo': '20h_todo', 'job': '20j_job', 'notify': '20i_notifications'}
        for _ in range(14):
            if not P.get('on'):
                break
            seen.append(P['page'])
            await page_rules(pg, who, P)
            if P['page'] == 'lang':
                step('English' in P['text'] and P['next'] == 'Continue', f'{who}: his English is selected, the walkthrough reads in English ({P["next"]!r})')
            await shot(pg, names.get(P['page'], P['page']))
            was = P['page']
            geo0 = await pg.evaluate("() => window.__ffAsk ? window.__ffAsk.geo : -1")
            await tap(pg, '#ff-first [data-ff-next]')
            if was == 'clock':
                N = await notice(pg)
                step(N['on'] and N['ok'] == 'I Agree' and N['no'] == 'Not Now' and N['geo'] == geo0, f'{who}: Allow Location opens the location notice in English, the browser not yet asked ({N["ok"]!r}, {N["no"]!r}, {N["geo"] - geo0} asks)')
                await shot(pg, '20b_notice')
                await tap(pg, '#mbm .mbm-x')
                N = await pg.evaluate(NOTICE)
                step(not N['on'] and not N['acked'] and N['geo'] == geo0, f'{who}: closing the notice is a no: the clock stays manual and the browser is not asked (on {N["acked"]}, {N["geo"] - geo0} asks)')
            P = await wait_page(pg, None, was)
        step(seen == ['lang', 'look', 'clock', 'asst', 'name', 'chats', 'plus', 'plans', 'todo', 'job', 'notify'],
             f'{who}: the pages in order, with Running the Job before notifications ({seen})')
        asst = await pg.evaluate("() => (document.querySelector('#fa-home [data-fa-row=asst] .fa-rt') || {}).innerText || ''")
        step(asst == 'My Assistant', f'{who}: with no name given, Home still says My Assistant ({asst!r})')
        # To Do: the hours waiting on him, the count equals the rows on the page it opens
        await tap(pg, '#fa-bar [data-fa-tab="todo"]')
        R = await pg.evaluate("""() => ({ head: +((document.querySelector('#fa-todo [data-ff-hrsn]') || {}).innerText || -1),
            rows: [...document.querySelectorAll('#fa-todo [data-ff-hrsjob]')].map((r) => ({ pid: r.dataset.ffHrsjob, n: +r.querySelector('[data-ff-hrsrow-n]').dataset.ffHrsrowN, text: r.innerText })),
            truth: faJobs(faMe()).map((p) => ({ pid: p.id, n: fHoursToApprove(p).entries.filter((t) => t.empId !== (myEmp() || {}).id).length })).filter((x) => x.n),
            own: faJobs(faMe()).reduce((a, p) => a + fHoursToApprove(p).entries.filter((t) => t.empId === (myEmp() || {}).id).length, 0) })""")
        step(R['rows'] and sum(x['n'] for x in R['rows']) == R['head'] and [(x['pid'], x['n']) for x in R['rows']] == [(x['pid'], x['n']) for x in R['truth']],
             f'{who}: To Do shows the hours waiting on him per job, the heading\'s count is its rows ({R})')
        step(R['own'] >= 1, f'{who}: his own sent day is among the hours waiting, so the next step proves something ({R["own"]})')
        T = await todo_truth(pg)
        step(T['badge'] == T['n'] == T['mine'] + T['offers'], f'{who}: the To Do badge is unchanged: his tasks plus offers ({T})')
        await shot(pg, 'todo_foreman')
        if R['rows']:
            first = R['rows'][0]
            await tap(pg, f'#fa-todo [data-ff-hrsjob="{first["pid"]}"]')
            try:
                await pg.wait_for_function("() => !!document.querySelector('#fcrew-body')", timeout=5000)
            except Exception:
                pass
            s = await pg.evaluate(SCREEN)
            n = await pg.evaluate("(me) => [...document.querySelectorAll('#fcrew-body [data-fhrs]')].filter((r) => { const t = DB.time.find((x) => x.id === r.dataset.fhrs); return t && t.empId !== me; }).length", await pg.evaluate("() => (myEmp() || {}).id || ''"))
            step(s['host'] and s['view'] == 'fcrew' and n == first['n'] and s['back'], f'{who}: the row opens Crew > Hours to Approve with as many entries he can act on as it said, his own day not counted ({n} rows, row said {first["n"]}: {first["text"]!r})')
            await tap(pg, '#fa-top [data-fa-back]')
        # My Hours and Help for the foreman
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="hours"]')
        s = await pg.evaluate(SCREEN)
        m = MONEY.findall(s['text'])
        step(s['own'] == 'hours' and 'Week of' in s['text'] and not m, f'{who}: My Hours is his own week, hours only {m or ""}')
        await shot(pg, 'hours_foreman')
        await tap(pg, '#fa-top [data-fa-back]')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="help"]')
        hp = await pg.evaluate("() => [...document.querySelectorAll('#ff-help [data-ff-help]')].map((b) => b.dataset.ffHelp)")
        step('job' in hp, f'{who}: Help has the foreman\'s Running the Job page ({hp})')
        await shot(pg, 'help_foreman')
        # the name, changed later in Settings
        await tap(pg, '#fa-top [data-fa-back]')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="settings"]')
        await tap(pg, '#fa-settings [data-ff-asstname]')
        await pg.locator('#ff-name2').fill('Max')
        await tap(pg, '#fa-page [data-ff-savename]')
        t = await toast(pg)
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        asst = await pg.evaluate("() => (document.querySelector('#fa-home [data-fa-row=asst] .fa-rt') || {}).innerText || ''")
        step(asst == 'Max' and 'Max' in t and 'Open' in t, f'{who}: Settings > Assistant Name changes the name, with a toast and Open ({asst!r}, {t!r})')

        # ---- 3. the PM: no language or clock page; a look that survives a reload; Skip Name
        who = 'PM'
        await raw_sign_in(pg, 'u_alan')
        P = await page(pg)
        step(P['on'] and P['page'] == 'look' and P['total'] == 8, f'{who}: the walkthrough opens on the look, with no language or clock page ({P.get("page")}, {P.get("total")} pages)')
        await tap(pg, '#ff-first [data-ff-look="paper"]')
        await tap(pg, '#ff-first [data-ff-next]')
        await wait_page(pg, 'asst')
        await tap(pg, '#ff-first [data-ff-next]')
        P = await wait_page(pg, 'name')
        await tap(pg, '#ff-first [data-ff-skipname]')
        P = await wait_page(pg, 'chats')
        step(P['page'] == 'chats', f'{who}: Skip Name goes on without a name ({P.get("page")})')
        await tap(pg, '#ff-first [data-ff-skip]')
        P = await wait_page(pg, 'notify')
        await tap(pg, '#ff-first [data-ff-next]')
        await saved(pg)
        await pg.reload()
        await booted(pg)
        await pg.wait_for_timeout(300)
        P = await page(pg)
        g = await pg.evaluate("() => { const e = document.getElementById('fa-page'); return e ? getComputedStyle(e).backgroundColor : ''; }")
        asst = await pg.evaluate("() => (document.querySelector('#fa-home [data-fa-row=asst] .fa-rt') || {}).innerText || ''")
        step(not P['on'] and rgb_hex(g) == LOOKS['paper'] and asst == 'My Assistant', f'{who}: after a reload the look chosen on the first day stays, the walkthrough does not show ({rgb_hex(g)}, {asst!r})')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="settings"]')
        await tap(pg, '#fa-settings [data-fa-look="mono"]')

        # ---- 4. every page in each of the three looks (the foreman, Help > Start Again)
        await sign_in(pg, 'u_angel')
        for look in ('mono', 'paper', 'blue'):
            await tap(pg, '#fa-top [data-fa-menu]')
            await tap(pg, '#fa-menu [data-fa-item="settings"]')
            await tap(pg, f'#fa-settings [data-fa-look="{look}"]')
            await tap(pg, '#fa-top [data-fa-back]')
            seen = await walk_all(pg, 'foreman', look)
            step(len(seen) == 11, f'foreman: all eleven pages walked in the {look} look ({len(seen)})')
            for scr, sel in (('todo', '#fa-bar [data-fa-tab="todo"]'),):
                await tap(pg, sel)
                s = await pg.evaluate(SCREEN)
                step(s['sideways'] <= 0, f'foreman: To Do does not scroll sideways in the {look} look ({s["sideways"]}px)')
            for item in ('hours', 'help'):
                await tap(pg, '#fa-top [data-fa-menu]')
                await tap(pg, f'#fa-menu [data-fa-item="{item}"]')
                s = await pg.evaluate(SCREEN)
                step(s['own'] == item and s['sideways'] <= 0, f'foreman: {item} does not scroll sideways in the {look} look ({s["sideways"]}px)')
                await tap(pg, '#fa-top [data-fa-back]')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="settings"]')
        await tap(pg, '#fa-settings [data-fa-look="mono"]')

        # ---- 5. the switch off mid-walkthrough: no walkthrough, the platform's own phone
        await tap(pg, '#fa-top [data-fa-back]')
        await tap(pg, '#fa-top [data-fa-menu]')
        await tap(pg, '#fa-menu [data-fa-item="help"]')
        await tap(pg, '#ff-help [data-ff-again]')
        P = await page(pg)
        step(P['on'] and P['n'] == 1, f'switch off: the foreman is mid-walkthrough before the switch goes off ({P.get("page")})')
        await saved(pg)
        await pg.goto(http_url() + '?field=0')
        await booted(pg)
        o = await pg.evaluate("() => { signIn('u_angel'); render(); const vis = (e) => !!e && e.getClientRects().length > 0; return { first: !!document.getElementById('ff-first'), fa: document.body.classList.contains('fa-on'), bar: [...document.querySelectorAll('.tabbar button, .tabbar a, .mtabs button')].filter(vis).map((b) => b.innerText.trim().split('\\n')[0].trim()) }; }")
        step(not o['first'] and not o['fa'] and o['bar'] == OFF_MASTER['u_angel']['bar'], f'switch off: a person mid-walkthrough sees the platform\'s own phone, no walkthrough ({o})')

        step(not errs, f'no page errors during the walk {errs[:3] or ""}'.strip())

if __name__ == '__main__':
    if '--capture-off' in sys.argv:
        asyncio.run(capture_off())
        sys.exit(0)
    sys.exit(asyncio.run(main()))
