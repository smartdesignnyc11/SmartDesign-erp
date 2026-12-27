"""The field app's Flag page (src/fieldflag.js), walked as the foreman at 390x844.

Alan, 12-18, after trying the plus menu on the test site: "Flag also takes you to a random page that I have no idea
what that page is for exactly." The button opened the office's Raise page. This walk fails if it does again.

The foreman (Angel) presses the plus, then Flag:
- a page of the field app opens, not the office's page; an answer waiting for him is first, with Got It;
- he picks what it is and reads who it goes to and how soon an answer is due; he writes it, adds a photo, sends it;
- the flag is the office's own record (a field raise), with the photo filed on the job, and it is on his page, waiting;
- he opens it: who has it, Call and Message, Talked to Them, Still Waiting;
- the PM answers (set by script, as the office's Answer does); the answer is first on his page; Got It closes it;
- Safety goes to the PM with the owner copied and offers Call; a drawing question opens the RFI and RFQ page;
- from the job's chat the page opens on that job; in Spanish the page is in Spanish; no money anywhere.

Signing in, the language, the PM's answer and the camera's picture are set by script; every other step is a tap, a typed
key or a read of the screen. Records are read only to know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_flag_walk.py
    FG_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FG_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]
WORDS = 'Rot in the sill under the rear parlor window, about 3 feet'
MORE = 'Found it when we pulled the casing'
CHATLINE = 'The scaffold tie at the rear is loose'
PX = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='40' height='30'><rect width='40' height='30' fill='%23b9a58a'/></svg>"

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

OPEN = "() => !!document.getElementById('fg-page')"
PAGE = "() => (document.getElementById('fg-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#fg-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
KINDS = "() => [...document.querySelectorAll('#fg-page [data-fg-kind]')].map(b => b.innerText.trim())"
GOES = "() => ((document.querySelector('#fg-page .fg-goes') || {}).innerText || '').replace(/\\s+/g, ' ').trim()"
WAIT = "() => [...document.querySelectorAll('#fg-page .fg-rows [data-fg-flag]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
ANS = "() => [...document.querySelectorAll('#fg-page .fg-acard')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
JOBROW = "() => ((document.querySelector('#fg-page .fg-job') || {}).innerText || '').trim()"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#fg-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
RAISES = "() => DB.field.raises.length"
LAST = "() => { const r = DB.field.raises[DB.field.raises.length - 1]; return { type: r.type, pid: r.projectId, title: r.title, note: r.note, by: r.by, to: r.to, cc: r.cc, status: r.status, photos: (r.photos || []).length, esc: !!r.escalated, calls: (r.calls || []).length, id: r.id }; }"
TOP = "() => { const b = document.querySelector('#fg-page .ft-body'); b && (b.scrollTop = 0); }"

async def plus(pg, kind='flag'):
    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=int(os.environ.get('FG_SCALE', '0')) or None)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        await set_clock(pg, '14:10')
        await sign_in(pg, 'u_angel')
        await pg.evaluate("(u) => { mReadPhoto = (cb) => cb(u); window.__dial = []; ftDial = (ph) => window.__dial.push(ph); }", PX)
        me = await pg.evaluate("() => currentUser().name")
        pm = await pg.evaluate("() => tkFirst(fPerson('pm').name)")
        owner = await pg.evaluate("() => tkFirst(fPerson('owner').name)")
        n0 = await pg.evaluate(RAISES)

        # ---- the button opens the field app's own page
        await plus(pg)
        step(await pg.evaluate(OPEN) and await pg.evaluate("() => 'fraise' !== view || !document.querySelector('#fraise-body')?.offsetParent"),
             'foreman: Flag on the plus menu opens the field app\'s Flag page, not the office\'s Raise page (view %r)' % await pg.evaluate("() => view"))
        if not await pg.evaluate(OPEN):
            print('%d of %d steps pass' % (N[0] - len(FAILS), N[0])); await b.close(); sys.exit(1)
        await shot(pg, '1_open')
        kinds = await pg.evaluate(KINDS)
        step(kinds[:1] == ['Safety'] and len(kinds) == 8 and 'Hidden Condition' in kinds and 'Work Is Blocked' in kinds,
             'foreman: what it is: eight kinds, Safety first (%r)' % kinds)
        step(await pg.evaluate("() => document.querySelectorAll('#fg-page .ft-primary').length") == 1 and await pg.evaluate(BAR) == ['Send Flag'],
             'foreman: one button, Send Flag, until a kind is picked (%r)' % await pg.evaluate(BAR))
        step(await pg.evaluate(SIDEWAYS) == 0, 'foreman: the page does not scroll sideways')
        step(not await pg.evaluate(TOAST), 'foreman: no toast covers the new page')
        job = await pg.evaluate(JOBROW)
        step(bool(job), 'foreman: the job is filled in (%r)' % job)
        ans = await pg.evaluate(ANS)
        step(len(ans) == 1 and 'answered' in ans[0] and 'Got It' in ans[0] and 'Go ahead as an extra' in ans[0],
             'foreman: the answer waiting for him is first on the page, with what he was told and Got It (%r)' % ans)
        first = await pg.evaluate("() => { const b = document.querySelector('#fg-page .ft-body'); return b.firstElementChild.className; }")
        step('fg-acard' in first, 'foreman: the answer is above the form (%r)' % first)

        # ---- nothing is sent until it says what it is and what happened
        await tap(pg, '#fg-page [data-fg-send]')
        step(await pg.evaluate(RAISES) == n0 and 'Pick what it is' in await pg.evaluate(TOAST), 'foreman: Send with no kind sends nothing and says Pick what it is (%r)' % await pg.evaluate(TOAST))
        await tap(pg, '#fg-page [data-fg-kind="extra"]')
        goes = await pg.evaluate(GOES)
        step(('Goes to ' + pm) in goes and 'Answer within 4 hours' in goes, 'foreman: Hidden Condition says who it goes to and how soon (%r)' % goes)
        step(await pg.evaluate(BAR) == ['Send to ' + pm], 'foreman: the button names the person (%r)' % await pg.evaluate(BAR))
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        await tap(pg, '#fg-page [data-fg-send]')
        step(await pg.evaluate(RAISES) == n0 and 'Say what happened' in await pg.evaluate(TOAST), 'foreman: Send with no words sends nothing and says Say what happened (%r)' % await pg.evaluate(TOAST))
        await pg.locator('#fg-text').tap(timeout=3000); await pg.keyboard.type(WORDS); await pg.keyboard.press('Enter'); await pg.keyboard.type(MORE)
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        await pg.evaluate("() => document.querySelector('#fg-page [data-fg-cam]').scrollIntoView({ block: 'center' })")
        await tap(pg, '#fg-page [data-fg-cam]')
        step(await pg.evaluate("() => document.querySelectorAll('#fg-page .fg-photos .ft-shot img').length") == 1 and await pg.evaluate("() => document.getElementById('fg-text').value.length") > 20,
             'foreman: Add Photo shows the photo and keeps the words')
        await shot(pg, '2_filled')
        files0 = await pg.evaluate("() => DB.projects.find(p => p.id === fgPid).files.length")
        pid = await pg.evaluate("() => fgPid")
        await tap(pg, '#fg-page [data-fg-send]')
        L = await pg.evaluate(LAST)
        step(await pg.evaluate(RAISES) == n0 + 1 and L['type'] == 'extra' and L['pid'] == pid and L['title'] == WORDS and L['note'] == MORE and L['by'] == me and L['to'] == 'pm' and L['photos'] == 1 and L['status'] == 'sent',
             'foreman: Send makes the office\'s own record: a Hidden Condition on the job, his words, his photo, to the PM (%r)' % L)
        step(await pg.evaluate("(pid) => DB.projects.find(p => p.id === pid).files.length", pid) == files0 + 1, 'foreman: the photo is filed on the job')
        await pg.wait_for_timeout(600)
        inline = await pg.evaluate("() => { const r = DB.field.raises[DB.field.raises.length - 1]; return { data: JSON.stringify(r).includes('data:image'), n: (r.photos || []).length, size: JSON.stringify(r).length, ref: String((r.photos || [])[0] || '').slice(0, 4), stored: (DB.photos || []).some((x) => 'pst:' + x.id === (r.photos || [])[0]) }; }")
        step(not inline['data'] and inline['n'] == 1 and inline['ref'] == 'pst:' and inline['stored'] and inline['size'] < 2000,
             'foreman: the flag keeps the photo\'s id, not the picture itself, so the shared list of flags stays small (%r)' % inline)
        t = await pg.evaluate(TOAST)
        step(('Sent to ' + pm) in t and 'Open' not in t, 'foreman: one line says where it went, with no Open over the page (%r)' % t)
        w = await pg.evaluate(WAIT)
        step(bool(w) and w[0].startswith(WORDS) and 'Hidden Condition' in w[0] and 'Not seen yet' in w[0], 'foreman: the flag is on his page, under Waiting, first (%r)' % w[:1])
        step(await pg.evaluate("() => document.getElementById('fg-text').value") == '' and await pg.evaluate(BAR) == ['Send Flag'] and not await pg.evaluate("() => document.querySelectorAll('#fg-page .fg-photos .ft-shot').length"),
             'foreman: the form is empty again')
        await pg.wait_for_timeout(2300)
        step(not await pg.evaluate(TOAST), 'foreman: the line is gone in a moment and nothing sits over the page')
        await shot(pg, '3_waiting')

        # ---- he opens it
        await pg.evaluate("() => document.querySelector('#fg-page .fg-rows [data-fg-flag]').scrollIntoView({ block: 'center' })")
        await tap(pg, '#fg-page .fg-rows [data-fg-flag]')
        page = await pg.evaluate(PAGE)
        step(WORDS in page and MORE in page and 'Not seen yet' in page and ('With ' + pm) in re.sub(r'\s+', ' ', page) and 'Answer Due' in page and await pg.evaluate("() => document.querySelectorAll('#fg-page .ft-shot img').length") == 1,
             'foreman: the flag opens to his words, his photo, who has it and when the answer is due')
        await pg.wait_for_timeout(500)
        step(await pg.evaluate("() => [...document.querySelectorAll('#fg-page .ft-shot img')].every((im) => im.complete && im.naturalWidth > 0)"), 'foreman: the photo on the flag is drawn from the photo store')
        await tap(pg, '#fg-page .ft-shot')
        await pg.wait_for_timeout(500)
        step(await pg.evaluate("() => { const im = document.querySelector('#fg-page img.fg-big'); return !!im && im.complete && im.naturalWidth > 0; }"), 'foreman: a tap on the photo opens it full size, from the photo store')
        await tap(pg, '#fg-page [data-fg-scrimx]')
        step(await pg.evaluate("() => shotImg('data:image/png;base64,AAAA').startsWith('src=\"data:image/png') && shotImg('pst:ph_1').startsWith('data-pstimg=\"ph_1|thumb')"), 'a flag made before this, with the picture inside it, is still drawn')
        step(await pg.evaluate(BAR) == ['Talked to Them', 'Still Waiting'], 'foreman: while he waits the buttons are Talked to Them and Still Waiting (%r)' % await pg.evaluate(BAR))
        await shot(pg, '4_detail')
        await tap(pg, '#fg-page [data-fg-call]')
        dial = await pg.evaluate("() => window.__dial.slice()")
        phone = await pg.evaluate("() => String(fPerson('pm').phone || '').replace(/[^\\d+]/g, '')")
        if phone:
            step(dial == [phone], 'foreman: Call dials the PM\'s number on file (%r)' % dial)
        else:
            step(not await pg.evaluate(OPEN) and 'No phone number is on file' in await pg.evaluate(TOAST), 'foreman: with no number on file, Call opens the chat with the PM and says so')
            await plus(pg); await pg.evaluate("() => document.querySelector('#fg-page .fg-rows [data-fg-flag]').scrollIntoView({ block: 'center' })"); await tap(pg, '#fg-page .fg-rows [data-fg-flag]')
        await tap(pg, '#fg-page [data-fg-open="talk"]')
        await tap(pg, '#fg-page [data-fg-talkset]')
        step((await pg.evaluate(LAST))['calls'] == 0 and 'Say what they told you' in await pg.evaluate(TOAST), 'foreman: Talked to Them with nothing written saves nothing')
        await pg.locator('#fg-talk').tap(timeout=3000); await pg.keyboard.type('He is coming at two to look')
        await tap(pg, '#fg-page [data-fg-talkset]')
        step((await pg.evaluate(LAST))['calls'] == 1 and 'He is coming at two to look' in await pg.evaluate(PAGE), 'foreman: what was said on the phone is kept on the flag and shows on it')
        # "Saved" is held back until the write has landed; it came up late with Open and stayed six seconds (12-18)
        seen = ''
        for _ in range(12):
            seen = await pg.evaluate(TOAST)
            if seen: break
            await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(2400)
        step('Saved' in seen and 'Open' not in seen and not await pg.evaluate(TOAST), 'foreman: the Saved line has no Open and is gone in a moment (%r, then %r)' % (seen, await pg.evaluate(TOAST)))
        await tap(pg, '#fg-page [data-fg-bump]')
        L = await pg.evaluate(LAST)
        t = await pg.evaluate(TOAST)
        step(L['esc'] and 'owner' in L['cc'] and owner in t, 'foreman: Still Waiting copies the owner and says so (%r)' % t)
        step('No answer yet' in await pg.evaluate(PAGE), 'foreman: the flag now reads No answer yet')

        # ---- the PM answers; the answer is first on the foreman's page
        await pg.evaluate("(id) => { const r = DB.field.raises.find(x => x.id === id); r.status = 'answered'; r.answer = 'Stop there. I am on my way to look at it.'; r.decision = 'hold'; r.answeredBy = fPerson('pm').name; r.answeredAt = appNowIso(); r.coWanted = true; r.coAmount = 4200; save(); }", L['id'])
        await tap(pg, '#fg-page [data-fg-back]')
        await pg.evaluate(TOP)
        ans = await pg.evaluate(ANS)
        step(len(ans) == 2 and ans[0].startswith(WORDS) and 'Hold. Do not go on' in ans[0] and 'Stop there' in ans[0] and (pm + ' answered') in ans[0],
             'foreman: the PM\'s answer is first on his page: the decision in plain words, then what was written (%r)' % ans[:1])
        step(not MONEY.search(await pg.evaluate(PAGE)) and '4200' not in await pg.evaluate(PAGE) and '4,200' not in await pg.evaluate(PAGE), 'foreman: the price the PM put on it is not on the page')
        await shot(pg, '5_answered')
        await tap(pg, '#fg-page .fg-acard [data-fg-flag]')
        step(await pg.evaluate(BAR) == ['Got It'] and 'Hold. Do not go on' in await pg.evaluate(PAGE) and not MONEY.search(await pg.evaluate(PAGE)) and '4200' not in await pg.evaluate(PAGE),
             'foreman: opened, the answered flag shows the answer, one button (Got It) and no money (%r)' % await pg.evaluate(BAR))
        await shot(pg, '6_answered_detail')
        await tap(pg, '#fg-page [data-fg-gotit]')
        L2 = await pg.evaluate("(id) => DB.field.raises.find(x => x.id === id).status", L['id'])
        ans = await pg.evaluate(ANS)
        step(L2 == 'closed' and len(ans) == 1 and not ans[0].startswith(WORDS), 'foreman: Got It closes it and it leaves the top of the page (%r)' % L2)
        step(await pg.evaluate("() => !!document.querySelector('#fg-page [data-fg-open=closed]')"), 'foreman: a closed flag is still findable, behind Closed')
        await pg.evaluate("() => document.querySelector('#fg-page [data-fg-open=closed]').scrollIntoView({ block: 'center' })")
        await tap(pg, '#fg-page [data-fg-open="closed"]')
        step(WORDS in await pg.evaluate("() => (document.querySelector('#fg-page .ft-sheet') || {}).innerText || ''"), 'foreman: Closed lists it')
        await pg.evaluate("() => { const s = document.querySelector('#fg-page [data-fg-scrim]'); s && s.click(); }"); await pg.wait_for_timeout(200)

        # ---- Safety, and a drawing question
        await pg.evaluate(TOP)
        await tap(pg, '#fg-page [data-fg-kind="incident"]')
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        goes = await pg.evaluate(GOES)
        bar = await pg.evaluate(BAR)
        step(('Goes to ' + pm) in goes and owner in goes and 'copied' in goes and 'Answer within 1 hour' in goes and bar == ['Call ' + pm, 'Send to ' + pm],
             'foreman: Safety goes to the PM with the owner copied, wants an answer within the hour and offers Call (%r, %r)' % (goes, bar))
        await shot(pg, '7_safety')
        await pg.locator('#fg-text').tap(timeout=3000); await pg.keyboard.type('Loose guard rail at the third floor stair')
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        await tap(pg, '#fg-page [data-fg-send]')
        L = await pg.evaluate(LAST)
        if L['type'] != 'incident': print('  (after Send: toast %r, box %r, kind %r)' % (await pg.evaluate(TOAST), await pg.evaluate("() => (document.getElementById('fg-text') || {}).value"), await pg.evaluate("() => fgKind")), flush=True)
        step(L['type'] == 'incident' and L['to'] == 'pm' and 'owner' in L['cc'], 'foreman: the safety flag is sent to the PM with the owner copied (%r)' % L)
        await pg.wait_for_timeout(1900)
        # a drawing question has a page of its own (src/fieldrfi.js): the tile opens it on this job, and Flag is where he left it
        await tap(pg, '#fg-page [data-fg-kind="rfi"]')
        step(await pg.evaluate("() => !!document.getElementById('frq-page') && !document.getElementById('fg-page') && !!document.getElementById('frq-q')") and await pg.evaluate("() => frqPid") == pid,
             'foreman: Drawing Question opens the RFI and RFQ page on this job (%r)' % await pg.evaluate("() => frqPid"))
        await tap(pg, '#frq-page [data-frq-back]')
        await plus(pg)

        # ---- another job, when he has more than one
        jobs = await pg.evaluate("() => faJobs(faMe()).map(p => [p.id, msgJobName(p)])")
        if len(jobs) > 1:
            await pg.wait_for_timeout(1900)
            await pg.evaluate(TOP)
            await tap(pg, '#fg-page [data-fg-open="job"]')
            other = [j for j in jobs if j[0] != pid][0]
            await tap(pg, f'#fg-page [data-fg-job="{other[0]}"]')
            step(await pg.evaluate(JOBROW) == other[1] and await pg.evaluate("() => fgPid") == other[0], 'foreman: a tap on the job changes it (%r)' % await pg.evaluate(JOBROW))
            await tap(pg, '#fg-page [data-fg-open="job"]'); await tap(pg, f'#fg-page [data-fg-job="{pid}"]')
        else:
            step(await pg.evaluate("() => document.querySelector('#fg-page .fg-job').disabled"), 'foreman: with one job the job row does not open a list')

        # ---- back leaves the page where he was
        await tap(pg, '#fg-page [data-fg-back]')
        step(not await pg.evaluate(OPEN) and await pg.locator('#fa-bar').is_visible(), 'foreman: Back closes the page and the app is where it was')

        # ---- from the job's chat the page is on that job
        chats = await pg.evaluate("() => [...document.querySelectorAll('#fa-home [data-fa-thread^=\"job:\"]')].map(b => b.dataset.faThread)")
        if not chats:
            await tap(pg, '#fa-bar [data-fa-tab="chats"]')
            chats = await pg.evaluate("() => [...document.querySelectorAll('#fa-home [data-fa-thread^=\"job:\"]')].map(b => b.dataset.faThread)")
        key = chats[-1] if chats else ''
        if key:
            await tap(pg, f'#fa-home [data-fa-thread="{key}"]')
            await tap(pg, '[data-fc-plus]'); await tap(pg, '[data-fa-create="flag"]')
            step(await pg.evaluate(OPEN) and await pg.evaluate("() => fgPid") == key.split(':', 1)[1], 'foreman: from a job\'s chat the Flag page opens on that job (%r, %r)' % (key, await pg.evaluate("() => fgPid")))
            await tap(pg, '#fg-page [data-fg-back]')
            # a message held in the chat becomes the flag's words: nobody types what the app already has
            await pg.locator('#fc-text').tap(timeout=3000); await pg.keyboard.type(CHATLINE); await tap(pg, '[data-fc-send]')
            mid = await pg.evaluate("t => { const r = [...document.querySelectorAll('#fc-list .cm[data-mid]')].reverse().find((x) => x.innerText.includes(t)); return r ? r.dataset.mid : ''; }", CHATLINE)
            await tap(pg, f'[data-fc-more="{mid}"]'); await pg.wait_for_timeout(300)
            await tap(pg, '#fc-sheet [data-fc-act="flag"]'); await pg.wait_for_timeout(400)
            step(await pg.evaluate(OPEN) and await pg.evaluate("() => (document.getElementById('fg-text') || {}).value") == CHATLINE and await pg.evaluate("() => fgPid") == key.split(':', 1)[1],
                 'foreman: Flag on a held chat message opens the page with the message as its words (%r)' % await pg.evaluate("() => (document.getElementById('fg-text') || {}).value"))
            await pg.evaluate("() => { const t = document.getElementById('fg-text'); t.value = ''; t.dispatchEvent(new Event('input', { bubbles: true })); }")
            await tap(pg, '#fg-page [data-fg-back]')
            if await pg.locator('#fa-top [data-fa-back]').count(): await tap(pg, '#fa-top [data-fa-back]')
        else:
            step(False, 'foreman: no job chat was found to open the page from')

        # ---- in Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'es'; save(); }")
        await sign_in(pg, 'u_angel')
        await pg.evaluate("(u) => { mReadPhoto = (cb) => cb(u); }", PX)
        await plus(pg)
        await pg.wait_for_timeout(500)
        kinds = await pg.evaluate(KINDS)
        page = await pg.evaluate(PAGE)
        left = [w for w in ['Safety', 'Work Is Blocked', 'Hidden Condition', 'Sub No-Show', 'Delivery Problem', 'Inspection', 'Client Asked', 'Drawing Question', 'Add Photo', 'Send Flag', 'Waiting', 'Not seen yet', 'No answer yet', 'Got It', 'answered'] if w in page]
        step(kinds[:2] == ['Seguridad', 'Trabajo Detenido'] and not left, 'foreman in Spanish: the page is in Spanish (%r; left in English %r)' % (kinds[:2], left))
        await tap(pg, '#fg-page [data-fg-kind="noshow"]')
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        goes = await pg.evaluate(GOES)
        step(('Va a ' + pm) in goes and 'Respuesta en 2 horas' in goes and await pg.evaluate(BAR) == ['Mandar a ' + pm], 'foreman in Spanish: who it goes to, how soon and the button (%r, %r)' % (goes, await pg.evaluate(BAR)))
        step(await pg.evaluate("() => document.getElementById('fg-text').placeholder") == 'Quién no vino', 'foreman in Spanish: the prompt in the box (%r)' % await pg.evaluate("() => document.getElementById('fg-text').placeholder"))
        step(await pg.evaluate(SIDEWAYS) == 0, 'foreman in Spanish: the page does not scroll sideways')
        await shot(pg, '8_spanish')
        # the answer was written in English: with no translator the button asks; with one it is translated and kept
        await pg.evaluate("() => { window.__mt = window.MSG_TRANSLATE; MSG_TRANSLATE = null; }")
        await pg.evaluate("() => document.querySelector('#fg-page .fg-acard [data-fg-flag]').scrollIntoView({ block: 'center' })")
        await tap(pg, '#fg-page .fg-acard [data-fg-flag]')
        has = await pg.evaluate("() => !!document.querySelector('#fg-page [data-fg-translate]')")
        if await pg.evaluate("() => !esTranslator()"):
            step(has, 'foreman in Spanish: an answer written in English offers Traducir')
            await pg.evaluate("() => { MSG_TRANSLATE = async (t, to) => '[' + to + '] ' + t; }")
            await tap(pg, '#fg-page [data-fg-translate]'); await pg.wait_for_timeout(500)
        else:
            await pg.evaluate("() => { MSG_TRANSLATE = async (t, to) => '[' + to + '] ' + t; fgDraw(); }"); await pg.wait_for_timeout(600)
        page = await pg.evaluate(PAGE)
        kept = await pg.evaluate("() => { const r = DB.field.raises.find(x => x.id === fgAt); return Object.keys(((r.tr || {}).es) || {}).length; }")
        step('[es] ' in page and kept >= 1 and await pg.evaluate("() => !!document.querySelector('#fg-page [data-fg-orig]')"), 'foreman in Spanish: the answer reads in Spanish, is kept on the flag, and the original is one tap away (kept %r)' % kept)
        await pg.evaluate("() => { MSG_TRANSLATE = window.__mt; }")
        await tap(pg, '#fg-page [data-fg-back]'); await tap(pg, '#fg-page [data-fg-back]')

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    print('%d of %d steps pass' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
