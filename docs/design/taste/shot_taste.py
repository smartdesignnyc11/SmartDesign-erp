import asyncio, os, sys
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, 'out')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={'width': 900, 'height': 1040}, device_scale_factor=2)).new_page()
        for n in range(1, 8):
            await pg.goto('file://' + os.path.join(OUT, 'pair%d.html' % n)); await pg.wait_for_timeout(250)
            el = pg.locator('.sheet')
            # per phone: nothing drawn past the page's foot or the frame's side, and the font the app uses is loaded
            chk = await pg.evaluate("""() => [...document.querySelectorAll('.ph')].map((ph) => { const pg = ph.querySelector('.pg'), r = pg.getBoundingClientRect(); let cut = 0, wide = 0;
              pg.querySelectorAll('*').forEach((e) => { const x = e.getBoundingClientRect(); if (!x.width) return; if (x.bottom > r.bottom + 1 && x.top < r.bottom) cut++; if (x.right > r.right + 1) wide++; });
              return { cutAtFoot: cut, pastSide: wide, over: pg.scrollHeight - pg.clientHeight }; })""")
            font = await pg.evaluate("() => document.fonts.check('16px Inter')")
            await el.screenshot(path=os.path.join(OUT, 'pair%d.png' % n))
            print(n, chk, 'Inter', font)
        await b.close()
asyncio.run(main())
