import asyncio, os
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, 'bar')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={'width': 1330, 'height': 1040}, device_scale_factor=2)).new_page()
        for n in ('bar_chats', 'bar_clock'):
            await pg.goto('file://' + os.path.join(OUT, n + '.html')); await pg.wait_for_timeout(300)
            chk = await pg.evaluate("""() => [...document.querySelectorAll('.ph')].map((ph) => { const pg = ph.querySelector('.pg'), r = pg.getBoundingClientRect(), f = ph.getBoundingClientRect(); let wide = 0;
              ph.querySelectorAll('*').forEach((e) => { const x = e.getBoundingClientRect(); if (x.width && x.right > f.right + 1) wide++; });
              const last = pg.lastElementChild.getBoundingClientRect(), plus = ph.querySelector('.plus').getBoundingClientRect(), tabs = [...ph.querySelectorAll('.tab')].map((t) => Math.round(t.getBoundingClientRect().height));
              return { wide, room: Math.round(r.bottom - last.bottom), plus: Math.round(plus.width) + 'x' + Math.round(plus.height), tabs: Math.min(...tabs) }; })""")
            await pg.locator('.sheet').screenshot(path=os.path.join(OUT, n + '.png')); print(n, chk)
        await b.close()
asyncio.run(main())
