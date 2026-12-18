"""A phone's full-size picture is never kept as it is (the root: mReadPhoto in src/app.js).

What the checks did not check: every walk hands the pages a picture of a few hundred bytes, so nothing noticed that the
Flag, RFI, Change Order and Task pages kept whatever the phone's camera gave them, 3 to 5 MB as text, inside the
record. A few of those and every save slows down. The picture is now made smaller where it is read, once, for every
caller.

The foreman opens Flag from the plus and takes a picture through the phone's own picker:
- a picture as heavy as a phone's comes back smaller, 1600 px on its long side at most;
- a small picture comes back exactly as it was.

    python3 build.py && cd tests && ./slot.sh python3 photo_size_test.py
"""
import asyncio, os, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

FAILS = []
N = [0]

def png(w, h, noise):
    # noise does not pack down, so the file is as heavy as a phone's photograph
    row = (lambda: os.urandom(3 * w)) if noise else (lambda: bytes((185, 165, 138)) * w)
    raw = b''.join(b'\x00' + row() for _ in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 1)) + chunk(b'IEND', b'')

BIG = {'name': 'image.jpg', 'mimeType': 'image/png', 'buffer': png(2400, 1800, True)}
SMALL = {'name': 'image.jpg', 'mimeType': 'image/png', 'buffer': png(64, 48, False)}

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def take(pg, files):
    async with pg.expect_file_chooser(timeout=4000) as fc:
        await pg.locator('#fg-page [data-fg-cam]').first.tap(timeout=3000)
    await (await fc.value).set_files(files)
    for _ in range(40):
        await pg.wait_for_timeout(250)
        if await pg.evaluate("() => typeof fgShots !== 'undefined' && fgShots.length > window.__n0"): break
    return await pg.evaluate("""async () => { const u = fgShots[fgShots.length - 1] || ''; const im = new Image();
        await new Promise((res) => { im.onload = res; im.onerror = res; im.src = u; });
        return { len: u.length, w: im.naturalWidth, h: im.naturalHeight, n: fgShots.length }; }""")

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '10:10')
        await sign_in(pg, 'u_angel')
        await pg.wait_for_timeout(300)
        await pg.locator('#fa-bar [data-fa-tab="plus"]').tap()
        await pg.wait_for_timeout(300)
        await pg.locator('#fa-sheet [data-fa-create="flag"]').tap()
        await pg.wait_for_timeout(400)
        step(await pg.evaluate("() => !!document.getElementById('fg-page')"), 'the Flag page is open')
        await pg.evaluate("() => { window.__n0 = fgShots.length; const c = document.querySelector('#fg-page [data-fg-cam]'); c && c.scrollIntoView({ block: 'center' }); }")
        heavy = len(BIG['buffer']) * 4 // 3
        A = await take(pg, BIG)
        step(A['n'] == 1 and 0 < A['len'] < heavy * 0.7 and 0 < max(A['w'], A['h']) <= 1600,
             'a picture as heavy as a phone\'s (%.1f MB as text) is kept smaller: %.1f MB, %d by %d' % (heavy / 1e6, A['len'] / 1e6, A['w'], A['h']))
        await pg.evaluate("() => { window.__n0 = fgShots.length; }")
        small = len(SMALL['buffer'])
        B = await take(pg, SMALL)
        step(B['n'] == 2 and (B['w'], B['h']) == (64, 48) and B['len'] < small * 2 + 200, 'a small picture is kept as it was (%d by %d, %d characters)' % (B['w'], B['h'], B['len']))
        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    if FAILS:
        print('\n%d of %d steps FAIL' % (len(FAILS), N[0]))
        for m in FAILS: print('  ' + m)
        sys.exit(1)
    print('\n%d of %d steps pass' % (N[0], N[0]))

asyncio.run(main())
