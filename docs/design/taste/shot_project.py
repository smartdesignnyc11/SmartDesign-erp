import asyncio, os, subprocess, sys
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, 'project')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={'width': 1330, 'height': 1040}, device_scale_factor=2)).new_page()
        f = 'file://' + os.path.join(OUT, 'project_today.html')
        await pg.goto(f); await pg.wait_for_timeout(300)
        over = await pg.evaluate("() => { const ph = document.querySelectorAll('.ph')[0], pg = ph.querySelector('.pg'), i = pg.querySelector('.in'); return Math.max(0, Math.round(i.getBoundingClientRect().height - pg.getBoundingClientRect().height)); }")
        subprocess.run([sys.executable, os.path.join(H, 'gen_project.py')], env=dict(os.environ, SHIFT=str(over)), check=True, stdout=subprocess.DEVNULL)
        await pg.goto(f); await pg.wait_for_timeout(400)
        chk = await pg.evaluate("""() => [...document.querySelectorAll('.ph')].map((ph) => { const f = ph.getBoundingClientRect(); let wide = 0, clip = [];
          ph.querySelectorAll('*').forEach((e) => { const x = e.getBoundingClientRect(); if (x.width && x.right > f.right + 1) wide++; });
          ph.querySelectorAll('.rw .m b, .al .am span, .tb, .top .tt b, .top .tt span').forEach((e) => { if (e.scrollWidth > e.clientWidth + 1) clip.push(e.innerText.slice(0, 30)); });
          const pg = ph.querySelector('.pg').getBoundingClientRect(), rows = [...ph.querySelectorAll('.pg .rw, .pg .al, .pg .sec')].filter((r) => { const x = r.getBoundingClientRect(); return x.top >= pg.top - 1 && x.bottom <= pg.bottom + 1; }).length;
          return { wide, clip, rowsInView: rows, tabsW: Math.round(ph.querySelector('.tabs').scrollWidth) }; })""")
        print('scrolls by', over, 'px;', chk, 'Inter', await pg.evaluate("() => document.fonts.check('16px Inter')"))
        await pg.locator('.sheet').screenshot(path=os.path.join(OUT, 'project_today.png'))
        await b.close()
asyncio.run(main())
