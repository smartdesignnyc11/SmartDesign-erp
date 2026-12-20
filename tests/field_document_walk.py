"""The field app's Document page (src/fielddoc.js), walked as the foreman and as crew at 390x844.

Alan, 12-18, after trying the plus menu on the test site: "when you press document, it takes you to the delivery page
or at least what I think is the delivery page. When you click the delivery page it takes you to the same place as when
you click document. That page needs a lot of work." Both buttons opened the office's Files page. This walk fails if
Document does again.

The foreman (Angel) presses the plus, then Document:
- a page of the field app opens, not the office's Files page, and not the page Delivery opens;
- the job, Take Photo and Choose File, a name, Alan's nine folders and Other, one button;
- nothing is saved without a file, a name and a folder;
- a file from the phone shows as itself, names the document, and the name picks the folder until he picks by hand;
- Save files it on the job (the office's own file record) in that folder, tells the job's chat with the file on the
  line, says where it went in one short line, and lists it under Added by You, which opens the job's folder;
- a photo of a paper is a document, not a job photo; two pages are two files under one name; the switch keeps it out
  of the chat; a file over the limit is refused in plain words;
- from the job's chat the page opens on that job; in Spanish the page is in Spanish; no money anywhere.

Signing in, the language and the files the phone hands over are set by script; every other step is a tap, a typed key
or a read of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_document_walk.py
    FD_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FD_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]
NINE = ['Architectural', 'LPC', 'Interior Design', 'Millwork', 'CD Set', 'MEP', 'Sprinklers', 'Structural', 'Spec Sheets']

def png(w=64, h=48, rgb=(185, 165, 138)):
    raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')

PDF = b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n'
F_PDF = {'name': 'Plumbing rough sign-off.pdf', 'mimeType': 'application/pdf', 'buffer': PDF}
F_CAM = {'name': 'image.jpg', 'mimeType': 'image/png', 'buffer': png()}
F_CAM2 = {'name': 'IMG_4412.png', 'mimeType': 'image/png', 'buffer': png(64, 48, (120, 130, 140))}
F_BIG = {'name': 'Full set.pdf', 'mimeType': 'application/pdf', 'buffer': PDF + b'0' * (5 * 1024 * 1024)}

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

async def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

async def hand(pg, sel, files):
    """The phone hands over a file: the button is tapped, the picker opens, the file comes back."""
    try:
        async with pg.expect_file_chooser(timeout=3000) as fc:
            await pg.locator(sel).first.tap(timeout=3000)
        await (await fc.value).set_files(files)
    except Exception as e:
        print('  (no picker from ' + sel + ': ' + str(e).split('\n')[0][:160] + ')', flush=True)
        return False
    await pg.wait_for_timeout(500)
    return True

async def type_name(pg, text):
    await pg.locator('#fdoc-name').tap(timeout=3000)
    await pg.keyboard.press('Control+A'); await pg.keyboard.press('Backspace')
    if text: await pg.keyboard.type(text)
    await pg.wait_for_timeout(200)

async def save(pg):
    await tap(pg, '#fdoc-page [data-fdoc-save]')
    try:
        await pg.wait_for_function("() => typeof fdocBusy !== 'undefined' && !fdocBusy", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)

OPEN = "() => !!document.getElementById('fdoc-page')"
PAGE = "() => (document.getElementById('fdoc-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#fdoc-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
FOLDERS = "() => [...document.querySelectorAll('#fdoc-page [data-fdoc-folder]')].map(b => b.innerText.trim())"
PICKED = "() => [...document.querySelectorAll('#fdoc-page [data-fdoc-folder].on')].map(b => b.innerText.trim())"
NAME = "() => (document.getElementById('fdoc-name') || {}).value"
MINE = "() => [...document.querySelectorAll('#fdoc-page [data-fdoc-mine] [data-fdoc-row]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
JOBROW = "() => ((document.querySelector('#fdoc-page .fg-job') || {}).innerText || '').trim()"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#fdoc-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
NFILES = "(pid) => (DB.projects.find(p => p.id === pid).files || []).length"
LASTF = """(n) => (DB.projects.find(p => p.id === fdocPid).files || []).slice(-n).map(f => ({ id: f.id, name: f.name, folder: f.folder, cat: f.cat, by: f.by, type: f.type, share: !!f.shareClient, date: f.date }))"""
CHATN = "(pid) => (DB.projects.find(p => p.id === pid).chat || []).length"
LASTCHAT = "(pid) => { const c = (DB.projects.find(p => p.id === pid).chat || []).slice(-1)[0] || {}; return { text: c.text || '', by: c.by || '', files: c.files || [] }; }"
PHOTOS = "() => (DB.photos || []).length"
TOP = "() => { const b = document.querySelector('#fdoc-page .ft-body'); b && (b.scrollTop = 0); }"
VIEW = "() => { const v = document.querySelector('.view.on'); return v ? v.id : ''; }"

async def plus(pg, kind='document'):
    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FD_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '10:20')
        await sign_in(pg, 'u_angel')
        me = await pg.evaluate("() => currentUser().name")

        # ---- the button opens the field app's own page
        pg.once('filechooser', lambda fc: None)
        await plus(pg)
        opened = await pg.evaluate(OPEN)
        step(opened, 'foreman: Create > Document opens the field app\'s Document page, not the office\'s Files page (view %r)' % await pg.evaluate(VIEW))
        if not opened:
            print('%d of %d steps pass' % (N[0] - len(FAILS), N[0])); await b.close(); sys.exit(1)
        pid = await pg.evaluate("() => fdocPid")
        job = await pg.evaluate("() => msgJobName(DB.projects.find(p => p.id === fdocPid))")
        page = await pg.evaluate(PAGE)
        step(bool(job) and job in await pg.evaluate(JOBROW), 'foreman: the page names the job (%r)' % await pg.evaluate(JOBROW))
        step('Take Photo' in page and 'Choose File' in page, 'foreman: the file comes from Take Photo or Choose File')
        F = await pg.evaluate(FOLDERS)
        step(F == NINE + ['Other'], 'foreman: the folders are Alan\'s nine in his order, then Other (%r)' % F)
        bar = await pg.evaluate(BAR)
        step(bar == ['Save Document'], 'foreman: one button, Save Document (%r)' % bar)
        step(await pg.evaluate(SIDEWAYS) <= 0 and not MONEY.search(page), 'foreman: nothing scrolls sideways and no money is on the page')
        words = [w for w in re.split(r'\n+', page) if w.strip()]
        long = [w for w in await pg.evaluate("() => [...document.querySelectorAll('#fdoc-page button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()).filter(Boolean)") if len(w.split()) > 4 and w != job]
        step(not long, 'foreman: every button is a few words (%r)' % long)
        await shot(pg, '01_empty')

        # ---- nothing is saved without a file
        n0 = await pg.evaluate(NFILES, pid)
        await save(pg)
        t = await pg.evaluate(TOAST)
        step(await pg.evaluate(NFILES, pid) == n0 and 'Add the file' in t, 'foreman: Save with no file says so and saves nothing (%r)' % t)
        await pg.wait_for_timeout(2200)

        # ---- a file from the phone
        ok = await hand(pg, '#fdoc-page [data-fdoc-choose]', F_PDF)
        page = await pg.evaluate(PAGE)
        step(ok and 'Plumbing rough sign-off.pdf' in page and 'KB' in page, 'foreman: Choose File opens the phone\'s files and the file shows as itself, with its size')
        step(await pg.evaluate(NAME) == 'Plumbing rough sign-off', 'foreman: the name is filled in from the file (%r)' % await pg.evaluate(NAME))
        step(await pg.evaluate(PICKED) == ['MEP'], 'foreman: the name picks the folder (%r)' % await pg.evaluate(PICKED))
        await shot(pg, '02_file')
        await type_name(pg, 'Sprinkler test report')
        step(await pg.evaluate(PICKED) == ['Sprinklers'], 'foreman: the folder follows the name as it is typed (%r)' % await pg.evaluate(PICKED))
        step(await pg.evaluate("() => document.activeElement && document.activeElement.id") == 'fdoc-name', 'foreman: typing the name keeps the keyboard on the name')
        await tap(pg, '#fdoc-page [data-fdoc-folder="struct"]')
        await type_name(pg, 'Sprinkler test report, cellar')
        step(await pg.evaluate(PICKED) == ['Structural'], 'foreman: a folder picked by hand stays picked (%r)' % await pg.evaluate(PICKED))
        step(await pg.evaluate("() => document.querySelector('#fdoc-page [data-fdoc-tell]').getAttribute('aria-checked')") == 'true', 'foreman: Tell the Job Chat is on to start')
        await shot(pg, '03_ready')

        # ---- Save
        c0 = await pg.evaluate(CHATN, pid); ph0 = await pg.evaluate(PHOTOS)
        await save(pg)
        t = await pg.evaluate(TOAST)
        await shot(pg, '04_saved')
        L = await pg.evaluate(LASTF, 1)
        f = L[0] if L else {}
        step(await pg.evaluate(NFILES, pid) == n0 + 1 and f.get('name') == 'Sprinkler test report, cellar.pdf' and f.get('folder') == 'struct' and f.get('by') == me and f.get('cat') not in ('photo', 'receipt', 'ticket') and not f.get('share'),
             'foreman: Save files it on the job under its name, in the folder, by him, not shared with the client (%r)' % f)
        step('Saved in Structural' in t and 'Open' not in t, 'foreman: one short line says where it went (%r)' % t)
        c = await pg.evaluate(LASTCHAT, pid)
        step(await pg.evaluate(CHATN, pid) == c0 + 1 and 'Sprinkler test report, cellar' in c['text'] and 'Structural' in c['text'] and f.get('id') in c['files'] and c['by'] == me,
             'foreman: the job\'s chat gets one line from him with the file on it (%r)' % c)
        step(await pg.evaluate(OPEN) and await pg.evaluate(NAME) == '' and 'Take Photo' in await pg.evaluate(PAGE), 'foreman: the page is still open and the form is clear')
        M = await pg.evaluate(MINE)
        step(len(M) >= 1 and 'Sprinkler test report, cellar' in M[0] and 'Structural' in M[0] and job in M[0], 'foreman: the document is under Added by You with its folder and job (%r)' % M[:1])
        await pg.wait_for_timeout(2300)
        step(not await pg.evaluate(TOAST), 'foreman: the line is gone in a moment')

        # ---- the row opens the job's folder, the one list of documents
        await tap(pg, '#fdoc-page [data-fdoc-mine] [data-fdoc-row]')
        s = await pg.evaluate("() => ({ open: !!document.getElementById('fdoc-page'), folder: !!document.querySelector('#fp-folder'), text: (document.getElementById('fa-page') || {}).innerText || '', title: (document.getElementById('fa-top') || {}).innerText || '' })")
        step(not s['open'] and s['folder'] and 'Sprinkler test report, cellar' in s['text'] and 'Structural' in s['title'], 'foreman: the row opens the job\'s Structural folder with the document in it (%r)' % s['title'].replace('\n', ' ')[:60])
        row = await pg.evaluate("() => { const r = [...document.querySelectorAll('#fp-folder [data-fp-file]')].find(x => /Sprinkler test report/.test(x.innerText)); return r ? r.innerText.replace(/\\s+/g, ' ').trim() : ''; }")
        step(me.split(' ')[0] in row and 'Rev' not in row, 'foreman: in the folder the document shows who added it and the day, not a revision (%r)' % row)
        cnt = await pg.evaluate("() => { const by = fpDocs(DB.projects.find(p => p.id === fpPid)); return { struct: (by.struct || []).some(x => x.f && /Sprinkler test report/.test(x.f.name)), sprink: (by.sprink || []).some(x => x.f && /Sprinkler test report/.test(x.f.name)) }; }")
        step(cnt['struct'] and not cnt['sprink'], 'foreman: the folder he picked wins over the words in the name (%r)' % cnt)
        await shot(pg, '05_folder')
        await tap(pg, '#fa-top [data-fa-back]'); await tap(pg, '#fa-top [data-fa-back]')

        # ---- a photo of a paper
        pg.once('filechooser', lambda fc: None)
        await plus(pg)
        ok = await hand(pg, '#fdoc-page [data-fdoc-cam]', F_CAM)
        img = await pg.evaluate("() => { const i = document.querySelector('#fdoc-page .fdoc-files img'); return i ? { w: i.naturalWidth, src: i.src.slice(0, 5) } : null; }")
        step(ok and bool(img) and img['w'] > 0, 'foreman: Take Photo opens the camera and the photo shows as itself (%r)' % img)
        step(await pg.evaluate(NAME) == '' and await pg.evaluate(PICKED) == [], 'foreman: a camera photo has no name to offer and no folder is picked (%r)' % await pg.evaluate(NAME))
        n1 = await pg.evaluate(NFILES, pid)
        await save(pg)
        t = await pg.evaluate(TOAST)
        step(await pg.evaluate(NFILES, pid) == n1 and 'Name it' in t, 'foreman: Save with no name says so and saves nothing (%r)' % t)
        await pg.wait_for_timeout(2200)
        await type_name(pg, 'Work notice posted at the door')
        await save(pg)
        t = await pg.evaluate(TOAST)
        step(await pg.evaluate(NFILES, pid) == n1 and 'Pick the folder' in t, 'foreman: Save with no folder says so and saves nothing (%r)' % t)
        await pg.wait_for_timeout(2200)
        await tap(pg, '#fdoc-page [data-fdoc-folder="lpc"]')
        await tap(pg, '#fdoc-page [data-fdoc-tell]')
        step(await pg.evaluate("() => document.querySelector('#fdoc-page [data-fdoc-tell]').getAttribute('aria-checked')") == 'false' and await pg.evaluate(NAME) == 'Work notice posted at the door', 'foreman: the switch turns off and the name is kept')
        await shot(pg, '06_photo')
        c1 = await pg.evaluate(CHATN, pid); ph1 = await pg.evaluate(PHOTOS)
        await save(pg)
        L = await pg.evaluate(LASTF, 1); f = L[0] if L else {}
        step(await pg.evaluate(NFILES, pid) == n1 + 1 and re.match(r'^Work notice posted at the door\.(jpg|png)$', f.get('name', '')) and f.get('folder') == 'lpc' and f.get('cat') not in ('photo', 'receipt', 'ticket'),
             'foreman: the photo is filed as a document in LPC (%r)' % f)
        step(await pg.evaluate(PHOTOS) == ph1, 'foreman: a photo of a paper is not added to the job\'s photos')
        step(await pg.evaluate(CHATN, pid) == c1, 'foreman: with the switch off the chat gets no line')
        await pg.wait_for_timeout(2200)
        step(await pg.evaluate("() => document.querySelector('#fdoc-page [data-fdoc-tell]').getAttribute('aria-checked')") == 'false', 'foreman: the switch stays as he left it')
        await tap(pg, '#fdoc-page [data-fdoc-tell]')

        # ---- two pages, one name
        await hand(pg, '#fdoc-page [data-fdoc-cam]', F_CAM)
        await hand(pg, '#fdoc-page [data-fdoc-cam]', F_CAM2)
        thumbs = await pg.evaluate("() => document.querySelectorAll('#fdoc-page .fdoc-files img').length")
        step(thumbs == 2 and 'Add Page' in await pg.evaluate(PAGE), 'foreman: Add Page adds a second photo (%r)' % thumbs)
        await tap(pg, '#fdoc-page [data-fdoc-drop]')
        step(await pg.evaluate("() => document.querySelectorAll('#fdoc-page .fdoc-files img').length") == 1, 'foreman: a page can be taken off')
        await hand(pg, '#fdoc-page [data-fdoc-cam]', F_CAM)
        await type_name(pg, 'Inspection card')
        await tap(pg, '#fdoc-page [data-fdoc-folder="other"]')
        n2 = await pg.evaluate(NFILES, pid); c2 = await pg.evaluate(CHATN, pid)
        await save(pg)
        L = await pg.evaluate(LASTF, 2); names = [x['name'] for x in L]
        c = await pg.evaluate(LASTCHAT, pid)
        step(await pg.evaluate(NFILES, pid) == n2 + 2 and len(names) == 2 and re.match(r'^Inspection card\.\w+$', names[0]) and re.match(r'^Inspection card 2\.\w+$', names[1]) and all(x['folder'] == 'other' for x in L),
             'foreman: two pages are two files under one name, in Other (%r)' % names)
        step(await pg.evaluate(CHATN, pid) == c2 + 1 and len(c['files']) == 2, 'foreman: the chat gets one line with both pages on it (%r)' % c)
        await pg.wait_for_timeout(2200)
        # the same name again does not write over the first
        await hand(pg, '#fdoc-page [data-fdoc-cam]', F_CAM)
        await type_name(pg, 'Inspection card'); await tap(pg, '#fdoc-page [data-fdoc-folder="other"]')
        await save(pg)
        L = await pg.evaluate(LASTF, 1)
        allnames = await pg.evaluate("() => DB.projects.find(p => p.id === fdocPid).files.map(f => f.name.toLowerCase())")
        step(len(allnames) == len(set(allnames)) and L and L[0]['name'].startswith('Inspection card'), 'foreman: the same name again is kept apart, nothing is written over (%r)' % (L[0]['name'] if L else ''))
        await pg.wait_for_timeout(2200)

        # ---- too big
        n3 = await pg.evaluate(NFILES, pid)
        await hand(pg, '#fdoc-page [data-fdoc-choose]', F_BIG)
        t = await pg.evaluate(TOAST)
        step('too big' in t and '4 MB' in t and 'Full set.pdf' not in await pg.evaluate(PAGE) and await pg.evaluate(NFILES, pid) == n3, 'foreman: a file over the limit is refused in plain words (%r)' % t)
        await pg.wait_for_timeout(2200)
        await pg.evaluate(TOP)
        await shot(pg, '07_mine')

        # ---- Back, and Delivery is another page
        await tap(pg, '#fdoc-page [data-fdoc-back]')
        step(not await pg.evaluate(OPEN), 'foreman: Back closes the page')
        pg.once('filechooser', lambda fc: None)
        await plus(pg, 'delivery')
        step(not await pg.evaluate(OPEN), 'foreman: Delivery does not open the Document page')
        if await pg.evaluate("() => !!document.getElementById('fdl-page')"): await tap(pg, '#fdl-page [data-fdl-back]')
        elif await pg.locator('#fa-top [data-fa-back]').count(): await tap(pg, '#fa-top [data-fa-back]')

        # ---- from the job's chat
        await tap(pg, '#fa-bar [data-fa-tab="chats"]')
        chats = await pg.evaluate("() => [...document.querySelectorAll('#fa-home [data-fa-thread^=\"job:\"]')].map(b => b.dataset.faThread)")
        key = chats[-1] if chats else ''
        if key:
            await tap(pg, f'#fa-home [data-fa-thread="{key}"]')
            await tap(pg, '[data-fc-plus]'); await tap(pg, '[data-fa-create="document"]')
            step(await pg.evaluate(OPEN) and await pg.evaluate("() => fdocPid") == key.split(':', 1)[1], 'foreman: from a job\'s chat the page opens on that job (%r)' % key)
            await hand(pg, '#fdoc-page [data-fdoc-choose]', {'name': 'Flitch beam detail.pdf', 'mimeType': 'application/pdf', 'buffer': PDF})
            step(await pg.evaluate(PICKED) == ['Structural'], 'foreman: a file named for a beam is offered Structural (%r)' % await pg.evaluate(PICKED))
            await save(pg)
            seen = await pg.evaluate("() => !document.getElementById('fdoc-page') ? '' : fdocPid")
            await tap(pg, '#fdoc-page [data-fdoc-back]')
            line = await pg.evaluate("() => (document.getElementById('fc-list') || {}).innerText || ''")
            step('Flitch beam detail' in line, 'foreman: back in the chat, the line with the document is there')
            await shot(pg, '08_chat')
            if await pg.locator('#fa-top [data-fa-back]').count(): await tap(pg, '#fa-top [data-fa-back]')
        else:
            step(False, 'foreman: no job chat was found to open the page from')

        # ---- crew, in Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_alberto').lang = 'es'; save(); }")
        await sign_in(pg, 'u_alberto')
        pg.once('filechooser', lambda fc: None)
        await plus(pg)
        await pg.wait_for_timeout(500)
        page = await pg.evaluate(PAGE)
        step(await pg.evaluate(OPEN), 'crew: Create > Document opens the same page')
        want = ['Documento', 'Tomar Foto', 'Elegir Archivo', 'Nombre', 'Carpeta', 'Arquitectura', 'Fichas Técnicas', 'Otro', 'Avisar al Chat', 'Guardar Documento']
        miss = [w for w in want if w.lower() not in page.lower()]
        step(not miss, 'crew in Spanish: the page reads in Spanish (missing %r)' % miss)
        eng = [w for w in ['Take Photo', 'Choose File', 'Folder', 'Save Document', 'Tell the Job Chat', 'Structural'] if w in page]
        step(not eng, 'crew in Spanish: no English label is left (%r)' % eng)
        ph = await pg.evaluate("() => (document.getElementById('fdoc-name') || {}).placeholder")
        step(ph and ph != 'Name the document', 'crew in Spanish: the name box asks in Spanish (%r)' % ph)
        await hand(pg, '#fdoc-page [data-fdoc-cam]', F_CAM)
        await type_name(pg, 'Hoja de corte del lavabo')
        await tap(pg, '#fdoc-page [data-fdoc-folder="spec"]')
        await shot(pg, '09_spanish')
        cpid = await pg.evaluate("() => fdocPid"); cc = await pg.evaluate(CHATN, cpid)
        await save(pg)
        t = await pg.evaluate(TOAST)
        step('Guardado en Fichas' in t, 'crew in Spanish: the line says where it went, in Spanish (%r)' % t)
        c = await pg.evaluate(LASTCHAT, cpid)
        step(await pg.evaluate(CHATN, cpid) == cc + 1 and 'Hoja de corte del lavabo' in c['text'] and 'documento' in c['text'].lower(), 'crew in Spanish: the chat line is written in his language (%r)' % c['text'])
        M = await pg.evaluate(MINE)
        step(len(M) == 1 and 'Hoja de corte del lavabo' in M[0], 'crew: Added by You lists only his own documents (%r)' % M)
        step(await pg.evaluate(SIDEWAYS) <= 0 and not MONEY.search(await pg.evaluate(PAGE)), 'crew: nothing scrolls sideways and no money is on the page')
        await tap(pg, '#fdoc-page [data-fdoc-back]')

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    print('%d of %d steps pass' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
