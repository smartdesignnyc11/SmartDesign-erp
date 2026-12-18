"""The field app's Camera page (src/fieldcam.js), walked at 390x844.

The plus walk (tests/field_plus_walk.py) found Camera still opening the office's Files page inside the frame. Alan,
12-18: "We need to make sure that all the buttons on the plus menu take you to the right page."

The foreman (Angel) presses the plus, then Camera:
- a page of the field app opens, headed Camera, and the phone's camera opens with it (one tap to the shutter);
- with no picture, nothing is saved;
- the picture he takes is on the page with the job named; he says what it shows and where (neither is required), adds
  one from the phone, removes one, and saves;
- each picture is a photo on the job's photo stream (the project page's Photos, the office's Photos), from the field,
  with his words, the place and his name, made smaller on the way in; two pictures with the same file name (a phone's
  camera names every picture the same) stay two different pictures;
- the page is clear for the next one, and Today on This Job shows what was taken today;
- nothing is said in the job chat unless he switches Tell the Job Chat on; then one line with the pictures is there;
- Flag a Problem opens Flag with the picture and the words; Extra Work opens Change Order with them;
- crew have Camera too, without those two buttons; in Spanish the page is in Spanish; no money anywhere.

Signing in, the language and the pictures handed to the phone's picker are set by script; every other step is a tap,
a typed key or a read of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_camera_walk.py
    FCAM_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FCAM_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]

def png(w=64, h=48, rgb=(185, 165, 138)):
    raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')

# a phone's camera names every picture the same; the first is as large as a phone's (it must be made smaller)
F_ONE = {'name': 'image.jpg', 'mimeType': 'image/png', 'buffer': png(2400, 1800, (185, 165, 138))}
F_TWO = {'name': 'image.jpg', 'mimeType': 'image/png', 'buffer': png(80, 60, (60, 110, 160))}
F_LIB = {'name': 'IMG_4412.png', 'mimeType': 'image/png', 'buffer': png(64, 48, (120, 130, 140))}

def step(ok, msg):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def tap(pg, sel, nth=0):
    try:
        await pg.locator(sel).nth(nth).tap(timeout=3000)
    except Exception as e:
        print('  (could not tap ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(300)
    return True

async def hand(pg, sel, files):
    """Tap what opens the phone's picker and hand it the pictures (None: the person backs out of the picker)."""
    try:
        async with pg.expect_file_chooser(timeout=3000) as fc:
            await pg.locator(sel).first.tap(timeout=3000)
        ch = await fc.value
        if files is not None:
            await ch.set_files(files)
    except Exception as e:
        print('  (no picker from ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(500)
    return True

async def typ(pg, sel, text):
    try:
        await pg.locator(sel).tap(timeout=3000)
        await pg.keyboard.type(text)
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    except Exception as e:
        print('  (could not type into ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(150)
    return True

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

OPEN = "() => !!document.getElementById('fcam-page')"
PAGE = "() => (document.getElementById('fcam-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#fcam-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
TRAY = "() => document.querySelectorAll('#fcam-page [data-fcam-shots] .fg-ph').length"
TODAY = "() => document.querySelectorAll('#fcam-page [data-fcam-today] [data-fcam-photo]').length"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#fcam-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
STREAM = "() => (typeof pstAll === 'function' ? pstAll() : DB.photos || []).map(x => ({ id: x.id, pid: x.projectId, source: x.source, caption: x.caption || '', area: x.area || '', by: x.by || '', w: x.w || 0, h: x.h || 0, date: x.date, ref: (x.ref || {}).id || '' }))"
CHATN = "() => ((DB.projects.find(p => p.id === 'p121') || {}).chat || []).length"

async def as_user(pg, uid):
    await pg.evaluate("() => { try { ['fcam-page', 'fco-page', 'frq-page', 'fg-page', 'ft-page', 'fmeet-page'].forEach(i => { const e = document.getElementById(i); e && e.remove(); }); document.body.classList.remove('ft-open'); } catch (e) {} }")
    await sign_in(pg, uid)
    await pg.wait_for_timeout(300)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FCAM_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '10:10')
        await as_user(pg, 'u_angel')
        s0 = await pg.evaluate(STREAM)
        c0 = await pg.evaluate(CHATN)

        # ---- the button opens the field app's own page, and the camera with it
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        ok = await hand(pg, '#fa-sheet [data-fa-create="camera"]', None)
        step(ok, 'foreman: Camera opens the phone\'s camera in the same tap')
        step(await pg.evaluate(OPEN), 'foreman: Camera opens a page of the field app (view %r)' % await pg.evaluate("() => view"))
        if not await pg.evaluate(OPEN):
            print('\n%d of %d steps FAIL' % (len(FAILS), N[0]))
            for m in FAILS: print('  ' + m)
            await b.close(); sys.exit(1)
        head = await pg.evaluate("() => (document.querySelector('#fcam-page .ft-tt') || {}).innerText || ''")
        page = await pg.evaluate(PAGE)
        step(head.strip() == 'Camera' and '121 State' in page, 'foreman: the page is headed Camera and names the job (%r)' % head)
        bar = await pg.evaluate(BAR)
        step(await pg.evaluate("() => document.querySelectorAll('#fcam-page .ft-primary').length") == 1 and bar[-1:] == ['Save Photos'], 'foreman: one main button, Save Photos (%r)' % bar)
        step(not MONEY.search(page) and await pg.evaluate(SIDEWAYS) <= 0, 'foreman: no money on the page, and it does not scroll sideways')
        await shot(pg, '01_open')
        await tap(pg, '#fcam-page [data-fcam-save]')
        said = await pg.evaluate(TOAST)
        step(len(await pg.evaluate(STREAM)) == len(s0) and bool(said), 'foreman: nothing is saved with no picture (%r)' % said)
        await pg.wait_for_timeout(1900)

        # ---- he takes pictures and says what they show
        await hand(pg, '#fcam-page [data-fcam-take]', F_ONE)
        step(await pg.evaluate(TRAY) == 1, 'foreman: the picture he took is on the page (%d)' % await pg.evaluate(TRAY))
        await hand(pg, '#fcam-page [data-fcam-take]', F_TWO)
        await hand(pg, '#fcam-page [data-fcam-phone]', F_LIB)
        step(await pg.evaluate(TRAY) == 3, 'foreman: a second from the camera and one from the phone: three (%d)' % await pg.evaluate(TRAY))
        await tap(pg, '#fcam-page [data-fcam-drop]', 2)
        step(await pg.evaluate(TRAY) == 2, 'foreman: he removes one: two (%d)' % await pg.evaluate(TRAY))
        await typ(pg, '#fcam-what', 'Joists sistered, before the subfloor goes down')
        await typ(pg, '#fcam-where', 'Hall bath')
        hand_off = await pg.evaluate("() => [...document.querySelectorAll('#fcam-page [data-fcam-use]')].map(b => b.innerText.trim())")
        step(hand_off == ['Flag a Problem', 'Extra Work'], 'foreman: a picture can go to Flag or Change Order instead (%r)' % hand_off)
        step(await pg.evaluate("() => document.querySelector('#fcam-page [data-fcam-tell]').getAttribute('aria-checked')") == 'false', 'foreman: Tell the Job Chat is off until he switches it on')
        await shot(pg, '02_taken')
        await tap(pg, '#fcam-page [data-fcam-save]')
        await pg.wait_for_timeout(1500)
        s1 = await pg.evaluate(STREAM)
        new = [x for x in s1 if x['id'] not in {y['id'] for y in s0}]
        step(len(new) == 2 and all(x['pid'] == 'p121' and x['source'] == 'field' and x['by'] == 'Angel' and x['area'] == 'Hall bath' and 'Joists sistered' in x['caption'] for x in new),
             'foreman: two photos on the job\'s photo stream, from the field, with his words, the place and his name (%r)' % new)
        step(all(0 < max(x['w'], x['h']) <= 1600 for x in new), 'foreman: a picture as large as a phone\'s is made smaller on the way in (%r)' % [(x['w'], x['h']) for x in new])
        step(len({(x['w'], x['h']) for x in new}) == 2, 'foreman: two pictures with the same file name stay two different pictures (%r)' % [(x['w'], x['h']) for x in new])
        said = await pg.evaluate(TOAST)
        step('Saved' in said and 'Uploading' not in said, 'foreman: one short line says it is saved (%r)' % said)
        step(await pg.evaluate(TRAY) == 0 and await pg.evaluate("() => (document.getElementById('fcam-what') || {}).value") == '', 'foreman: the page is clear for the next one')
        step(await pg.evaluate(TODAY) >= 2, 'foreman: Today on This Job shows what was taken today (%d)' % await pg.evaluate(TODAY))
        step(await pg.evaluate(CHATN) == c0, 'foreman: nothing was said in the job chat')
        await shot(pg, '03_saved')
        await pg.wait_for_timeout(1900)

        # ---- findable: the project page's Photos has them
        await tap(pg, '#fcam-page [data-fcam-back]')
        step(not await pg.evaluate(OPEN), 'foreman: Back closes the page')
        n = await pg.evaluate("(ids) => { try { return fpPhotos(DB.projects.find(p => p.id === 'p121')).filter(x => ids.includes(x.id)).length; } catch (e) { return -1; } }", [x['id'] for x in new])
        step(n == 2, 'foreman: the job\'s Photos on the project page has both (%d)' % n)

        # ---- told to the job chat when he switches it on
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        await hand(pg, '#fa-sheet [data-fa-create="camera"]', F_TWO)
        step(await pg.evaluate(TRAY) == 1, 'foreman: the picture taken as the page opens is on it (%d)' % await pg.evaluate(TRAY))
        await typ(pg, '#fcam-what', 'Tub set and level')
        await tap(pg, '#fcam-page [data-fcam-tell]')
        await tap(pg, '#fcam-page [data-fcam-save]')
        await pg.wait_for_timeout(1500)
        last = await pg.evaluate("() => { const c = (DB.projects.find(p => p.id === 'p121') || {}).chat || [], m = c[c.length - 1] || {}; return { n: c.length, text: m.text || '', by: m.by || '', files: (m.files || []).length }; }")
        step(last['n'] == c0 + 1 and 'Tub set and level' in last['text'] and last['by'] == 'Angel' and last['files'] == 1, 'foreman: one line in the job chat, his, with the picture on it (%r)' % last)
        step(await pg.evaluate(OPEN), 'foreman: he is still on the Camera page')
        await pg.wait_for_timeout(1900)

        # ---- the picture is really a problem, or extra work
        await hand(pg, '#fcam-page [data-fcam-take]', F_TWO)
        await typ(pg, '#fcam-what', 'Water stain on the new ceiling')
        await tap(pg, '#fcam-page [data-fcam-use="flag"]')
        F = await pg.evaluate("() => ({ open: !!document.getElementById('fg-page'), cam: !!document.getElementById('fcam-page'), shots: document.querySelectorAll('#fg-page .fg-photos .fg-ph').length, text: typeof fgText !== 'undefined' ? fgText : '' })")
        step(F['open'] and not F['cam'] and F['shots'] == 1 and 'Water stain' in F['text'], 'foreman: Flag a Problem opens Flag with the picture and the words (%r)' % F)
        await pg.evaluate("() => { try { fgClose(); } catch (e) {} const e = document.getElementById('fg-page'); e && e.remove(); document.body.classList.remove('ft-open'); }")
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        await hand(pg, '#fa-sheet [data-fa-create="camera"]', F_TWO)
        step(await pg.evaluate(TRAY) == 1, 'foreman: the picture handed to Flag is no longer waiting on the Camera page (%d)' % await pg.evaluate(TRAY))
        await typ(pg, '#fcam-what', 'Client wants a niche in the shower wall')
        await tap(pg, '#fcam-page [data-fcam-use="co"]')
        C = await pg.evaluate("() => ({ open: !!document.getElementById('fco-page'), cam: !!document.getElementById('fcam-page'), shots: document.querySelectorAll('#fco-page .fg-photos .fg-ph').length, what: (document.getElementById('fco-what') || {}).value || '' })")
        step(C['open'] and not C['cam'] and C['shots'] == 1 and 'niche' in C['what'], 'foreman: Extra Work opens Change Order with the picture and the words (%r)' % C)
        await pg.evaluate("() => { try { fcoClose(); } catch (e) {} const e = document.getElementById('fco-page'); e && e.remove(); document.body.classList.remove('ft-open'); }")

        # ---- Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'es'; }")
        await as_user(pg, 'u_angel')
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        await hand(pg, '#fa-sheet [data-fa-create="camera"]', None)
        page = await pg.evaluate(PAGE)
        step('Guardar Fotos' in page and 'Save Photos' not in page and 'Tomar Foto' in page, 'foreman in Spanish: the page is in Spanish (%r)' % page[:200].replace('\n', ' | '))
        step(await pg.evaluate(SIDEWAYS) <= 0, 'foreman in Spanish: the page does not scroll sideways')
        await shot(pg, '04_spanish')
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'en'; }")

        # ---- crew: Camera, without Flag or Change Order
        await as_user(pg, 'u_alberto')
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        await hand(pg, '#fa-sheet [data-fa-create="camera"]', F_TWO)
        uses = await pg.evaluate("() => [...document.querySelectorAll('#fcam-page [data-fcam-use]')].map(b => b.dataset.fcamUse)")
        step(await pg.evaluate(OPEN) and await pg.evaluate(TRAY) == 1 and uses == [], 'crew: Camera opens with the picture, and no Flag or Change Order button (%r)' % uses)
        await tap(pg, '#fcam-page [data-fcam-save]')
        await pg.wait_for_timeout(1500)
        s2 = await pg.evaluate(STREAM)
        mine = [x for x in s2 if x['by'] == 'Alberto' and x['source'] == 'field' and x['date'] == await pg.evaluate("() => today()")]
        step(len(mine) == 1, 'crew: the picture is on the job\'s photo stream with no words asked for (%r)' % mine)
        step(not MONEY.search(await pg.evaluate(PAGE)), 'crew: no money on the page')

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    if FAILS:
        print('\n%d of %d steps FAIL' % (len(FAILS), N[0]))
        for m in FAILS: print('  ' + m)
        sys.exit(1)
    print('\n%d of %d steps pass' % (N[0], N[0]))

asyncio.run(main())
