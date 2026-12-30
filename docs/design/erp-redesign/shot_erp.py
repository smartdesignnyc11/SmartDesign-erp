import asyncio, sys, os
from playwright.async_api import async_playwright
import os
D = os.path.dirname(os.path.abspath(__file__)) + '/erp/'
only = sys.argv[1:]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in sorted(os.listdir(D)):
            if not f.endswith('.html') or (only and not any(o in f for o in only)): continue
            ph = f.endswith('_p.html'); w = 390 if ph else 1440
            ctx = await b.new_context(viewport={'width': w, 'height': 844 if ph else 900}, device_scale_factor=2)
            pg = await ctx.new_page(); await pg.goto('file://' + D + f); await pg.evaluate('document.fonts.ready')
            h = await pg.evaluate('document.documentElement.scrollHeight'); await pg.set_viewport_size({'width': w, 'height': h})
            side = await pg.evaluate('document.documentElement.scrollWidth > innerWidth')
            clip = await pg.evaluate("[...document.querySelectorAll('td,th,b,span,div,h1,h2,h3')].filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible').length")
            wide = await pg.evaluate("[...document.querySelectorAll('.page *, .ph *')].filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 0.5; }).length")
            tn = await pg.evaluate("(() => { const s = document.createElement('span'); s.style.cssText = 'position:absolute;visibility:hidden;font-size:20px'; document.body.appendChild(s); s.textContent = '1111111111'; const a = s.offsetWidth; s.textContent = '0000000000'; const b = s.offsetWidth; s.remove(); return [a, b]; })()")
            fam = await pg.evaluate("document.fonts.check('16px \"Public Sans\"')")
            await pg.screenshot(path=D + f.replace('.html', '.png')); print(f, 'height', h, 'sideways:', side, 'past the edge:', wide, 'figures line up:', tn[0] == tn[1], 'font loaded:', fam)
            await ctx.close()
        await b.close()
asyncio.run(main())
