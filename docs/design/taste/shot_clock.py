import asyncio, os
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, 'clock')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={'width': 1330, 'height': 1040}, device_scale_factor=2)).new_page()
        await pg.goto('file://' + os.path.join(OUT, 'clock.html')); await pg.wait_for_timeout(300)
        chk = await pg.evaluate("""() => [...document.querySelectorAll('.ph')].map((ph) => { const pg = ph.querySelector('.pg'), r = pg.getBoundingClientRect(); let cut = 0, wide = 0;
          pg.querySelectorAll('*').forEach((e) => { const x = e.getBoundingClientRect(); if (!x.width) return; if (x.bottom > r.bottom + 1) cut++; if (x.right > r.right + 1) wide++; });
          const last = pg.lastElementChild.getBoundingClientRect(); return { cut, wide, room: Math.round(r.bottom - last.bottom) }; })""")
        await pg.locator('.sheet').screenshot(path=os.path.join(OUT, 'clock.png')); print(chk, await pg.evaluate("() => document.fonts.check('16px Inter')"))
        await b.close()
asyncio.run(main())
