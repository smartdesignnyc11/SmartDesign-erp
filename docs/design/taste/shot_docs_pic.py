import asyncio, os
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, 'project')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={'width': 1330, 'height': 1040}, device_scale_factor=2)).new_page()
        await pg.goto('file://' + os.path.join(OUT, 'project_docs.html')); await pg.wait_for_timeout(400)
        chk = await pg.evaluate("""() => [...document.querySelectorAll('.ph')].map((ph) => { const f = ph.getBoundingClientRect(); let wide = 0, clip = [];
          ph.querySelectorAll('*').forEach((e) => { const x = e.getBoundingClientRect(); if (x.width && x.right > f.right + 1) wide++; });
          ph.querySelectorAll('.rw .m b, .rw .m span, .top .tt b, .top .tt span').forEach((e) => { if (e.scrollWidth > e.clientWidth + 1) clip.push(e.innerText.slice(0, 34)); });
          const pg = ph.querySelector('.pg'), i = pg.querySelector('.in'); return { wide, clip, over: Math.round(i.getBoundingClientRect().height - pg.getBoundingClientRect().height) }; })""")
        print(chk); await pg.locator('.sheet').screenshot(path=os.path.join(OUT, 'project_docs.png')); await b.close()
asyncio.run(main())
