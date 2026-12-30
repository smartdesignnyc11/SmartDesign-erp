"""Every page of the field app can be left: by the phone's own Back (the edge swipe on an iPhone, the Back gesture on
Android) and by a Back or Close control that stays at the top of the screen (Alan, 12-30).

Walked as the person at 390x844 with touch, over a local web server as the hosted app is opened. Every page is opened
by a tap on the real control. On each page the walk checks three things:

  1. a Back or Close control is on the screen, at the top, and can be tapped, with the page scrolled to its foot as well;
  2. with the phone's top inset set (an installed web app draws under the status bar), that control sits below it;
  3. the phone's Back (history.back(), what the swipe does) returns to the screen the person came from, the app is still
     loaded, and no history entry is added back while going back (Android skips such an entry and leaves the app).

Then the chains: several pages deep and back out one swipe at a time; the app's own Back buttons followed by a swipe;
a swipe on the first screen. One PASS or FAIL line per step.

    python3 build.py && cd tests && ./slot.sh python3 field_back_walk.py
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in, http_url  # noqa: E402

INSET = 47  # an iPhone's status bar, in CSS pixels

results = []
def step(ok, msg):
    results.append((bool(ok), msg))
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)

# what the walk reads from the screen; nothing here makes a step happen
PROBE = r"""() => {
  if (window.__fb) return;
  const vis = (el) => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const PAGES = '#ff-first, #ft-page, #fg-page, #frq-page, #fco-page, #fdoc-page, #fdl-page, #fmeet-page, #fcam-page';
  const pages = () => [...document.querySelectorAll(PAGES)].filter(vis)
    .map((el, i) => ({ el, z: +getComputedStyle(el).zIndex || 0, i })).sort((a, b) => a.z - b.z || a.i - b.i).map((x) => x.el);
  const txt = (el) => ((el && el.innerText) || '').replace(/\s+/g, ' ').trim().slice(0, 60);
  const g = (f) => { try { return f(); } catch (e) { return ''; } };
  const overlays = () => ['#mbm', '.drawer.on', '.ct-sheet', '.msg-sheet', '#fc-sheet', '.fp-sheet', '#pal.on', '.m-sheet'].filter((s) => vis(document.querySelector(s)));
  window.__alive = 1;
  window.__pushes = 0; window.__inBack = false; window.__backPushes = 0;
  const ps = history.pushState.bind(history);
  history.pushState = function () { window.__pushes++; window.__inBack && window.__backPushes++; return ps.apply(null, arguments); };
  const BACK = /^(back|close|cancel|done|go back|atr[aá]s|cerrar|cancelar|listo|volver)/i;
  const isBack = (b) => BACK.test(b.getAttribute('aria-label') || '') || BACK.test(txt(b)) || b.matches('[data-fa-back],[data-fa-close]');
  // the layer the person is looking at: the topmost thing at the middle of the screen, up to its fixed ancestor
  const layer = () => {
    let el = document.elementFromPoint(innerWidth / 2, innerHeight / 2), top = null;
    for (let n = el; n && n !== document.body; n = n.parentElement) if (getComputedStyle(n).position === 'fixed') top = n;
    return top;
  };
  window.__fb = {
    sig: () => JSON.stringify({
      pages: pages().map((el) => el.id + '~' + txt(el.querySelector('.ft-tt, [data-ff-page]')) + '~' + (el.querySelector('.ft-scrim, [class$="-sheet"], [class*="-sheet "]') ? 'sheet' : '')),
      scr: g(() => faScr), hist: g(() => faHist.length), view: g(() => ('host' === faScr ? view : '')), top: txt(document.querySelector('#fa-top')),
      chat: g(() => ('chat' === faScr ? fcKey + '/' + fcSub : '')), proj: g(() => ('project' === faScr ? fpPid + '/' + fpSub + '/' + fpFolder : '')),
      menu: g(() => faMenuOn), sheet: g(() => faSheetOn), over: overlays(),
    }),
    name: () => { const P = pages(); return P.length ? P[P.length - 1].id + ' "' + txt(P[P.length - 1].querySelector('.ft-tt')) + '"' : g(() => faScr + ('host' === faScr ? ':' + view : '')) + ' "' + txt(document.querySelector('#fa-top .fa-title, #fa-top')) + '"'; },
    // the Back or Close control the person can reach at the top of what they are looking at
    ctl: () => {
      const L = layer(), roots = [L, ...pages().slice(-1), document.getElementById('fa-top')].filter(Boolean);
      for (const root of roots) {
        const c = [...root.querySelectorAll('button, a, [role=button]')].filter((b) => vis(b) && isBack(b))
          .map((b) => ({ b, r: b.getBoundingClientRect() })).filter((x) => x.r.top < 140 && x.r.bottom > 0).sort((a, b) => a.r.top - b.r.top)[0];
        if (!c) continue;
        const cx = c.r.left + c.r.width / 2, cy = c.r.top + c.r.height / 2, hit = document.elementFromPoint(cx, cy);
        return { label: c.b.getAttribute('aria-label') || txt(c.b), top: Math.round(c.r.top), h: Math.round(c.r.height), w: Math.round(c.r.width), hit: !!hit && (hit === c.b || c.b.contains(hit)), in: root.id || root.className };
      }
      return null;
    },
    // scroll whatever scrolls on this screen to its foot, as a person reading down the page
    foot: () => {
      const L = layer() || document.getElementById('fa-page');
      const S = [document.scrollingElement, ...(L ? [L, ...L.querySelectorAll('*')] : [])].filter((n) => n && n.scrollHeight > n.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(n).overflowY + (n === document.scrollingElement ? 'auto' : '')));
      S.forEach((n) => (n.scrollTop = n.scrollHeight));
      return S.length;
    },
    topScreen: () => g(() => !pages().length && !overlays().length && !faMenuOn && !faSheetOn && ['home', 'projects', 'todo', 'clock'].includes(faScr)),
  };
}"""

async def sig(pg):
    return await pg.evaluate("() => window.__fb.sig()")

async def swipe(pg):
    """The phone's own Back. Returns (still loaded, entries added back while going back)."""
    await pg.evaluate("() => { window.__inBack = true; window.__backPushes = 0; history.back(); }")
    await pg.wait_for_timeout(450)
    try:
        r = await pg.evaluate("() => { const r = [window.__alive === 1, window.__backPushes]; window.__inBack = false; return r; }")
    except Exception:
        return False, 0
    return bool(r[0]), r[1]

async def check_page(pg, who, how, s0, expect_ctl=True):
    """On the page just opened: the control at the top (also at the page's foot, also under the inset), then the swipe."""
    name = await pg.evaluate("() => window.__fb.name()")
    tag = '%s, %s: %s' % (who, how, name)
    s1 = await sig(pg)
    if s1 == s0:
        step(True, tag + ': the tap opened nothing to leave')
        return False
    top = await pg.evaluate("() => window.__fb.topScreen()")
    if expect_ctl and not top:
        c = await pg.evaluate("() => window.__fb.ctl()")
        step(bool(c and c['hit'] and c['h'] >= 40 and c['w'] >= 40), tag + ': a Back or Close control is at the top and can be tapped (%s)' % (c,))
        n = await pg.evaluate("() => window.__fb.foot()")
        await pg.wait_for_timeout(120)
        c2 = await pg.evaluate("() => window.__fb.ctl()")
        step(bool(c2 and c2['hit'] and c2['top'] >= 0), tag + ': it is still there with the page scrolled to its foot (%s scrolled, %s)' % (n, c2))
        await pg.evaluate("n => document.documentElement.style.setProperty('--fa-sat', n + 'px')", INSET)
        await pg.wait_for_timeout(120)
        c3 = await pg.evaluate("() => window.__fb.ctl()")
        step(bool(c3 and c3['top'] >= INSET and c3['hit']), tag + ': under a %spx status bar the control sits below it (top %s)' % (INSET, c3 and c3['top']))
        await pg.evaluate("() => document.documentElement.style.removeProperty('--fa-sat')")
        await pg.wait_for_timeout(80)
    alive, added = await swipe(pg)
    if not alive:
        step(False, tag + ': the swipe left the app')
        return None
    s2 = await sig(pg)
    step(s2 == s0, tag + ': the swipe returns to the screen before' + ('' if s2 == s0 else ' (before %s | after %s)' % (s0[:230], s2[:230])))
    step(added == 0, tag + ': no history entry is added back while going back (%s)' % added)
    return s2 == s0

async def home(pg, uid):
    """A known start: the person on Chats with nothing open (a fresh sign-in resets the frame)."""
    await pg.evaluate("() => { try { [typeof fgClose, typeof frqClose, typeof fcoClose, typeof fdocClose, typeof fdlClose, typeof fmeetClose, typeof fcamClose, typeof ftClose].forEach(() => 0); } catch (e) {} }")
    await pg.evaluate("u => { signIn('u_owner'); render(); signIn(u); render(); }", uid)
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => { ['fg', 'frq', 'fco', 'fdoc', 'fdl', 'fmeet', 'fcam', 'ft'].forEach((k) => { const el = document.getElementById(k + '-page'); try { el && el.querySelector('[aria-label=Back]').click(); } catch (e) {} }); }")
    await pg.wait_for_timeout(150)

async def tap(pg, sel, nth=0):
    loc = pg.locator(sel).locator('visible=true')
    if await loc.count() <= nth:
        return False
    try:
        await loc.nth(nth).tap(timeout=4000)
    except Exception:
        try:
            await loc.nth(nth).click(timeout=4000, force=True)
        except Exception:
            return False
    await pg.wait_for_timeout(450)
    return True

async def walk_role(pg, uid, who):
    await sign_in(pg, uid)
    await pg.evaluate(PROBE)
    await home(pg, uid)
    s_home = await sig(pg)
    step(await pg.evaluate("() => typeof faOn === 'function' && faOn() && faScr === 'home'"), '%s: the field app is on, at Chats' % who)

    # the bar
    for k in ('projects', 'clock', 'todo'):
        await home(pg, uid)
        s0 = await sig(pg)
        if await tap(pg, '#fa-bar [data-fa-tab="%s"]' % k):
            await check_page(pg, who, 'the bar, ' + k, s0)

    # the menu, and every entry in it
    await home(pg, uid)
    s0 = await sig(pg)
    if await tap(pg, '#fa-top [data-fa-menu]'):
        await check_page(pg, who, 'the menu', s0, expect_ctl=False)  # it closes by a tap beside it, and by the swipe
        await home(pg, uid)
        await tap(pg, '#fa-top [data-fa-menu]')
        items = await pg.evaluate("() => [...document.querySelectorAll('#fa-menu [data-fa-item]')].filter((b) => b.getClientRects().length).map((b) => b.dataset.faItem)")
        for k in items:
            if k == 'signout':
                continue
            await home(pg, uid)
            s0 = await sig(pg)
            await tap(pg, '#fa-top [data-fa-menu]')
            if await tap(pg, '#fa-menu [data-fa-item="%s"]' % k):
                await check_page(pg, who, 'the menu, ' + k, s0)

    # Create, and every entry in it (a page that asks the phone for a file gets no file: the walk only opens and leaves)
    await home(pg, uid)
    s0 = await sig(pg)
    if await tap(pg, '#fa-bar [data-fa-tab="plus"]'):
        await check_page(pg, who, 'Create', s0, expect_ctl=False)
        await home(pg, uid)
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        items = await pg.evaluate("() => [...document.querySelectorAll('#fa-sheet [data-fa-create]')].filter((b) => b.getClientRects().length).map((b) => b.dataset.faCreate)")
        for k in items:
            await home(pg, uid)
            s0 = await sig(pg)
            await tap(pg, '#fa-bar [data-fa-tab="plus"]')
            if await tap(pg, '#fa-sheet [data-fa-create="%s"]' % k):
                await check_page(pg, who, 'Create, ' + k, s0)

    # a chat, its people, the assistant
    await home(pg, uid)
    s0 = await sig(pg)
    if await tap(pg, '#fa-page [data-fa-row="asst"]'):
        await check_page(pg, who, 'the assistant', s0)
    await home(pg, uid)
    s0 = await sig(pg)
    if await tap(pg, '#fa-page [data-fa-row]:not([data-fa-row="asst"])'):
        s_chat = await sig(pg)
        if await tap(pg, '[data-fc-info]'):
            await check_page(pg, who, "a chat's people", s_chat)
        await check_page(pg, who, 'a chat', s0)

    # a project: each tab, and each thing a tab opens
    await home(pg, uid)
    await tap(pg, '#fa-bar [data-fa-tab="projects"]')
    s_list = await sig(pg)
    if await tap(pg, '#fa-page [data-fa-job]'):
        await check_page(pg, who, 'a project', s_list)
        await tap(pg, '#fa-page [data-fa-job]')
        tabs = await pg.evaluate("() => [...document.querySelectorAll('[data-fp-tab]')].filter((b) => b.getClientRects().length).map((b) => b.dataset.fpTab)")
        for t in tabs:
            await tap(pg, '[data-fp-tab="%s"]' % t)
            s_tab = await sig(pg)
            for sel, what in (('#fa-page [data-fp-row]', 'a row'), ('#fa-page [data-fp-folder]', 'a folder'), ('#fa-page [data-tkopen]', 'a task'), ('#fa-page [data-fp-create]', 'Create'), ('#fa-page [data-fp-newtask], #fa-page [data-fp-addtask]', 'New Task')):
                if not await tap(pg, sel):
                    continue
                ok = await check_page(pg, who, 'the project, %s, %s' % (t, what), s_tab)
                if ok is None:
                    return
                if not ok:  # put the walk back on the tab by the app's own controls
                    await home(pg, uid)
                    await tap(pg, '#fa-bar [data-fa-tab="projects"]')
                    await tap(pg, '#fa-page [data-fa-job]')
                    await tap(pg, '[data-fp-tab="%s"]' % t)
                    s_tab = await sig(pg)

    # a task from To Do
    await home(pg, uid)
    await tap(pg, '#fa-bar [data-fa-tab="todo"]')
    s_todo = await sig(pg)
    if await tap(pg, '[data-tkopen]'):
        await check_page(pg, who, 'To Do, a task', s_todo)

    # settings and language (the menu's foot)
    for k in ('settings', 'language', 'help'):
        await home(pg, uid)
        s0 = await sig(pg)
        await tap(pg, '#fa-top [data-fa-menu]')
        if await tap(pg, '#fa-menu [data-fa-item="%s"]' % k):
            await check_page(pg, who, 'the menu, ' + k, s0)

async def chains(pg, uid, who):
    await home(pg, uid)
    s = [await sig(pg)]
    # three deep and more where the page offers it: Projects, a project, a task on it, the task's own sheet
    await tap(pg, '#fa-bar [data-fa-tab="projects"]'); s.append(await sig(pg))
    await tap(pg, '#fa-page [data-fa-job]'); s.append(await sig(pg))
    await tap(pg, '#fa-page [data-tkopen]'); s.append(await sig(pg))
    if await tap(pg, '#ft-page [data-ft-more], #ft-page [data-ft-due], #ft-page [data-ft-who]'):
        s.append(await sig(pg))
    deep = len(set(s))
    step(deep >= 3, '%s, the chain: %s screens deep (Projects, a project, and a task where the page shows one)%s' % (who, deep - 1, '' if deep >= 3 else ' ' + ' || '.join(x[:150] for x in s)))
    back, seen = [], s[-1]
    for i in range(8):
        alive, _ = await swipe(pg)
        if not alive:
            step(False, '%s, the chain: swipe %s left the app' % (who, i + 1))
            return
        now = await sig(pg)
        if now == seen:
            break
        back.append(now); seen = now
        if now == s[0]:  # Chats, nothing open: one more swipe would leave the app, as it should
            break
    step(bool(back) and back[-1] == s[0], '%s, the chain: swipes walk back to Chats one screen at a time (%s swipes)' % (who, len(back)))
    step(all(b in s for b in back), '%s, the chain: every screen on the way back is one the person came through' % who)
    # the app's own Back buttons, then one swipe: the swipe has nothing of ours left to undo
    await home(pg, uid)
    s0 = await sig(pg)
    await tap(pg, '#fa-bar [data-fa-tab="projects"]')
    await tap(pg, '#fa-page [data-fa-job]')
    await tap(pg, '#fa-top [data-fa-back]')
    s_list = await sig(pg)
    alive, _ = await swipe(pg)
    step(alive and await sig(pg) == s0, '%s: after the app\'s own Back, one swipe goes one more screen back, to Chats' % who)
    # a swipe on the first screen opens nothing and breaks nothing
    await home(pg, uid)
    s0 = await sig(pg)
    await pg.wait_for_timeout(300)
    left = await pg.evaluate("() => (history.state && history.state.fb) | 0")
    step(left == 0, '%s: on Chats with nothing open, no entry of ours is left in the history (%s)' % (who, left))

async def slow_draw(pg, uid, who):
    """A draw slower than the wait for the phone's answer. On 12-30 it read as "no answer": a second step back went out
    before the first had landed and the two together left the app. The draw here is held for 1.7 seconds on purpose."""
    await sign_in(pg, uid)
    await pg.evaluate(PROBE)
    await home(pg, uid)
    opened = await tap(pg, '#fa-top [data-fa-menu]')
    await pg.evaluate("u => { signIn('u_owner'); render(); const t = performance.now(); while (performance.now() - t < 1700) {} signIn(u); render(); }", uid)
    await pg.wait_for_timeout(800)
    try:
        r = await pg.evaluate("() => ({ alive: window.__alive === 1 && typeof faOn === 'function' && faOn(), at: (history.state || {}).fb, scr: faScr })")
    except Exception:
        r = {'alive': False}
    step(opened and bool(r.get('alive')) and r.get('at') == 0 and r.get('scr') == 'home', '%s: a draw that takes 1.7 seconds with the menu open takes one step back, not two, and the app is still open (%s)' % (who, r))
    await pg.wait_for_timeout(1800)
    s0 = await pg.evaluate("() => (window.__fb ? window.__fb.sig() : '')")
    ok = await tap(pg, '#fa-bar [data-fa-tab="projects"]')
    alive, added = await swipe(pg)
    s1 = await pg.evaluate("() => (window.__fb ? window.__fb.sig() : '')")
    step(ok and alive and s1 == s0 and bool(s0), '%s: after it, Back still works: Projects opens and the swipe returns to Chats' % who)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.goto(http_url())
        await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=90000)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        pg.on('filechooser', lambda fc: None)
        for uid, who in (('u_angel', 'the foreman'), ('u_alan', 'the PM'), ('u_alberto', 'the crew')):
            try:
                await walk_role(pg, uid, who)
                await chains(pg, uid, who)
            except Exception as e:  # a walk that stops is red for everything after it
                step(False, '%s: the walk stopped: %s' % (who, str(e)[:300]))
                try:
                    await pg.goto(http_url())
                    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=90000)
                except Exception:
                    pass
        try:
            await slow_draw(pg, 'u_angel', 'the foreman')
        except Exception as e:
            step(False, 'a slow draw: the walk stopped: %s' % str(e)[:300])
        step(not errs, 'no page errors (%s)' % (errs[:3],))
        await b.close()
    bad = [m for ok, m in results if not ok]
    print('\n%d of %d passed' % (len(results) - len(bad), len(results)))
    sys.exit(1 if bad else 0)

asyncio.run(main())
