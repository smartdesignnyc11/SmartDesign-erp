import asyncio, sys, os, datetime
sys.path.insert(0, '/home/user/SmartDesign-erp/tests')
from harness import async_playwright, open_app, sign_in
OUT = '/tmp/claude-0/s/570414184480/scratchpad/built/'
BASE = datetime.datetime(2026, 11, 15, 5, 0, 0, tzinfo=datetime.timezone.utc)
def wall(hm):
    h, m = map(int, hm.split(':'))
    return BASE + datetime.timedelta(seconds=int((h * 3600 + m * 60 - 27000) * 2.4) + 2)
async def at(pg, hm):
    await pg.clock.set_fixed_time(wall(hm)); await pg.evaluate("() => render()"); await pg.wait_for_timeout(300)
async def tap(pg, sel, wait=600):
    await pg.evaluate("() => document.querySelectorAll('#toast, .toast').forEach(t => (t.style.display = 'none'))")
    await pg.locator(sel).locator('visible=true').first.tap(timeout=5000); await pg.wait_for_timeout(wait)
MEAS = """() => { const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; };
  const bar = document.getElementById('fa-bar'), pg = document.getElementById('fa-page');
  return { vw: innerWidth, vh: innerHeight, bar: r(bar), barBg: getComputedStyle(bar).backgroundColor, plus: r(bar.querySelector('.fa-plus')), plusBg: getComputedStyle(bar.querySelector('.fa-plus')).backgroundColor,
    tabs: [...bar.querySelectorAll('.fa-tab')].map((t) => r(t)), page: r(pg), scrollW: document.documentElement.scrollWidth, pageScroll: pg.scrollHeight - pg.clientHeight,
    ring: r(document.querySelector('.fck-ring')), btn: r(document.querySelector('.fck-btn')), say: (document.querySelector('[data-fck-say]') || {}).innerText || '', h: (document.querySelector('.fck-h') || {}).innerText || '',
    total: (document.querySelector('[data-fck-total]') || {}).innerText || '', prim: [...document.querySelectorAll('[data-fa-primary]')].filter((e) => e.getClientRects().length).map((e) => (e.innerText || e.getAttribute('aria-label') || 'plus').trim()),
    font: document.fonts.check('16px Inter') }; }"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=2)
        ctx = pg.context
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await pg.evaluate("() => appSetDay('2026-09-04')"); await pg.wait_for_timeout(400)
        geo = await pg.evaluate("() => (DB.projects.find((p) => p.id === 'p121').project || {}).geo || null")
        await ctx.grant_permissions(['geolocation'])
        if geo: await ctx.set_geolocation({'latitude': geo['lat'], 'longitude': geo['lng'], 'accuracy': 8})
        await sign_in(pg, 'u_alberto'); await at(pg, '07:30')
        await pg.screenshot(path=OUT + 'chats.png'); print('chats', await pg.evaluate(MEAS))
        await tap(pg, '#fa-bar [data-fa-tab="clock"]')
        await pg.screenshot(path=OUT + 'clock_before.png'); print('before', await pg.evaluate(MEAS))
        await at(pg, '07:34'); await tap(pg, '#fa-clock [data-fck-go=in]', 900)
        print('modal after in:', await pg.evaluate("() => { const m = document.getElementById('mbm'); return m && m.getClientRects().length ? m.innerText.slice(0, 200) : ''; }"))
        await at(pg, '12:00')
        await pg.screenshot(path=OUT + 'clock_on.png'); print('on', await pg.evaluate(MEAS))
        await tap(pg, '#fa-clock [data-fck-go=out]', 700)
        await pg.screenshot(path=OUT + 'clock_ask.png')
        await tap(pg, '#mbm [data-tko="lunch"]', 800)
        await at(pg, '12:12')
        await pg.screenshot(path=OUT + 'clock_lunch.png'); print('lunch', await pg.evaluate(MEAS))
        await tap(pg, '#fa-bar [data-fa-tab="plus"]', 700); await pg.screenshot(path=OUT + 'plus_sheet.png')
        await tap(pg, '#fa-sheet .fa-scrim', 400)
        await tap(pg, '#fa-bar [data-fa-tab="projects"]'); await pg.screenshot(path=OUT + 'projects.png')
        await tap(pg, '#fa-bar [data-fa-tab="todo"]'); await pg.screenshot(path=OUT + 'todo.png'); print('todo', await pg.evaluate(MEAS))
        print('errors', errs[:4]); await b.close()
asyncio.run(main())
