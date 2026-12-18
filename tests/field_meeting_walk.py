"""The field app's Meeting page (src/fieldmeet.js), walked as the foreman, the coordinator, the PM, the owner and crew
at 390x844.

Alan, 12-18: "I want to add meeting to the plus sign menu. The menu triggers the recording feature." And 12-16:
"Another important feature is being able to record our walkthroughs... The PM or I can then create reports, tasks,
change orders, and punch lists from these recorded meetings", with everyone present knowing it is recording. The plus
menu had no Meeting. This walk fails if it has none again.

The foreman (Angel) presses the plus, then Meeting:
- a page of the field app opens, not an office page;
- the job, Who Is Here (he is on and stays on), Everyone Knows (off), Start Recording; no money;
- nothing records until Everyone Knows is on, and nothing records when the phone refuses the microphone;
- he taps who is here, adds a name, turns the switch on and starts: the screen says Recording with the time running,
  and the meeting is on the record at once (a meeting of the job, not the office's Meeting Mode);
- Task, Change and Punch Item each mark the moment with one tap; a tap on a moment adds words; Photo takes a picture
  inside the page while it keeps recording, and the picture is a job photo tied to the meeting;
- Pause stops the time, Resume starts it; the sound is saved in parts as it goes; Back asks before leaving;
- End Meeting saves it: how long, who was there, the moments in order; a moment plays from just before it; Make Task
  opens the task page on the job with the moment's words, and the moment then shows its task;
- it is under Recorded for him, for the job's PM and for the owner, and on the office's Meetings list; the coordinator,
  who was not there, does not see it; crew have no Meeting;
- in Spanish the page is in Spanish.

Signing in, the language and the phone's microphone and camera (a tone and a drawn picture, since a test machine has
neither) are set by script; every other step is a tap, a typed key or a read of the screen. Records are read only to
know what the screen must show.

    python3 build.py && cd tests && ./slot.sh python3 field_meeting_walk.py
    FMEET_SHOTS=/some/folder/outside/the/repo  saves the screenshots
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, set_clock, sign_in  # noqa: E402

SHOTS = os.environ.get('FMEET_SHOTS', '')
MONEY = re.compile(r'\$\s?\d')
FAILS = []
N = [0]

# The phone's microphone and camera: a tone and a drawn picture. window.__gum lists what the page asked for;
# window.__deny makes the phone refuse, as a person who tapped Don't Allow.
MEDIA = """() => {
  const AC = window.AudioContext || window.webkitAudioContext, ac = new AC(), osc = ac.createOscillator(), dst = ac.createMediaStreamDestination();
  osc.connect(dst); osc.start();
  const cv = document.createElement('canvas'); cv.width = 320; cv.height = 240;
  const g = cv.getContext('2d'); let n = 0;
  setInterval(() => { g.fillStyle = 'rgb(' + ((n * 9) % 255) + ',140,96)'; g.fillRect(0, 0, 320, 240); g.fillStyle = '#222'; g.fillRect(40 + (n % 40), 60, 120, 90); n++; }, 100);
  const vs = cv.captureStream(10);
  window.__gum = []; window.__deny = false;
  const gum = async (c) => { window.__gum.push(c && c.video ? 'video' : 'audio'); if (window.__deny) throw new DOMException('denied', 'NotAllowedError'); try { await ac.resume(); } catch (e) {} return c && c.video ? vs.clone() : dst.stream.clone(); };
  if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = gum;
  else Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia: gum }, configurable: true });
  return typeof MediaRecorder;
}"""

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

async def said(pg):
    """The page's short line: read as soon as it shows (a line about a save waits for the write to land)."""
    for _ in range(20):
        t = await pg.evaluate(TOAST)
        if t: return t
        await pg.wait_for_timeout(100)
    return ''

async def idle(pg):
    try:
        await pg.wait_for_function("() => typeof fmeetBusy !== 'undefined' && !fmeetBusy", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)

OPEN = "() => !!document.getElementById('fmeet-page')"
PAGE = "() => (document.getElementById('fmeet-page') || {}).innerText || ''"
BAR = "() => [...document.querySelectorAll('#fmeet-page .ft-bar button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())"
PRIMARY = "() => [...document.querySelectorAll('#fmeet-page .ft-primary')].filter(b => b.offsetParent).length"
TOAST = "() => { const t = document.getElementById('toast'); return t && t.classList.contains('on') ? t.innerText : ''; }"
VIEW = "() => { const v = document.querySelector('.view.on'); return v ? v.id : ''; }"
SIDEWAYS = "() => { const se = document.scrollingElement, b = document.querySelector('#fmeet-page .ft-body'); return Math.max(se.scrollWidth - se.clientWidth, b ? b.scrollWidth - b.clientWidth : 0); }"
WHO = "() => [...document.querySelectorAll('#fmeet-page [data-fmeet-who]')].map(b => ({ id: b.dataset.fmeetWho, name: b.innerText.replace(/\\s+/g, ' ').trim(), on: b.getAttribute('aria-pressed') === 'true' }))"
STATE = "() => ((document.querySelector('#fmeet-page [data-fmeet-state]') || {}).innerText || '').trim()"
CLOCK = "() => ((document.querySelector('#fmeet-page [data-fmeet-clock]') || {}).innerText || '').trim()"
MARKS = "() => [...document.querySelectorAll('#fmeet-page [data-fmeet-m]')].map(b => ({ id: b.dataset.fmeetM, text: b.innerText.replace(/\\s+/g, ' ').trim(), img: !!b.querySelector('img') }))"
RECS = "() => [...document.querySelectorAll('#fmeet-page [data-fmeet-recs] [data-fmeet-rec]')].map(b => ({ id: b.dataset.fmeetRec, text: b.innerText.replace(/\\s+/g, ' ').trim() }))"
WALKS = """() => (DB.meetings || []).filter(m => m.kind === 'walk').map(m => ({ id: m.id, title: m.title, projectId: m.projectId, startedAt: m.startedAt, endedAt: m.endedAt || '', status: m.status, attendees: m.attendees,
  source: m.source, summary: m.summary || '', dur: (m.rec || {}).dur || 0, parts: ((m.rec || {}).parts || []).map(p => ({ id: p.id, from: p.from, dur: p.dur })), told: !!(m.rec || {}).told, by: (m.rec || {}).by || '',
  marks: ((m.rec || {}).marks || []).map(k => ({ id: k.id, t: k.t, kind: k.kind, text: k.text || '', photoId: k.photoId || '', task: k.task || null })) }))"""
SECS = lambda s: (lambda m: int(m.group(1)) * 60 + int(m.group(2)) if m else -1)(re.search(r'(\d+):(\d\d)', s or ''))

async def plus(pg, kind='meeting'):
    await tap(pg, '#fa-bar [data-fa-tab="plus"]')
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True, scale=float(os.environ.get('FMEET_SCALE') or 0) or None)
        await pg.evaluate("() => localStorage.setItem('sd.fieldapp', '1')")
        await set_clock(pg, '10:10')
        await sign_in(pg, 'u_angel')
        step(await pg.evaluate(MEDIA) == 'function', 'the test machine can record (a tone for the microphone, a drawn picture for the camera)')
        # parts close every 2.5 s here (every five minutes on a phone); a moment plays from one second before it (ten on a phone)
        await pg.evaluate("() => { window.fmeetPartMs = 2500; window.fmeetLeadSec = 1; }")

        # ---- the foreman: the plus has Meeting, and it opens a page of the field app
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        has = await pg.evaluate("() => !!document.querySelector('[data-fa-create=\"meeting\"]')")
        step(has, 'foreman: the plus menu has Meeting')
        label = await pg.evaluate("() => ((document.querySelector('[data-fa-create=\"meeting\"]') || {}).innerText || '').replace(/\\s+/g, ' ').trim()")
        step(label.startswith('Meeting'), 'foreman: the button reads Meeting (%r)' % label)
        await tap(pg, '[data-fa-create="meeting"]')
        await pg.wait_for_timeout(400)
        step(await pg.evaluate(OPEN), 'foreman: Meeting opens the Meeting page (view %r)' % await pg.evaluate(VIEW))
        if not await pg.evaluate(OPEN):
            print('%d of %d steps pass' % (N[0] - len(FAILS), N[0])); await b.close(); sys.exit(1)
        page = await pg.evaluate(PAGE)
        step('121 State' in page and 'who is here' in page.lower() and 'Everyone Knows' in page, 'before it starts: the job, Who Is Here and Everyone Knows are on the page')
        step(await pg.evaluate(BAR) == ['Start Recording'] and await pg.evaluate(PRIMARY) == 1, 'before it starts: one button, Start Recording (%r)' % await pg.evaluate(BAR))
        step(not MONEY.search(page), 'before it starts: no money on the page')
        step(await pg.evaluate(SIDEWAYS) <= 1, 'before it starts: nothing scrolls sideways')
        W = await pg.evaluate(WHO)
        me = [w for w in W if w['id'] == 'u_angel']
        step(len(W) >= 2 and me and me[0]['on'], 'Who Is Here lists the job\'s people, with the person recording on (%r)' % [w['name'] for w in W])
        await tap(pg, '#fmeet-page [data-fmeet-who="u_angel"]')
        step([w for w in await pg.evaluate(WHO) if w['id'] == 'u_angel'][0]['on'], 'the person recording cannot be taken off')
        knows = await pg.evaluate("() => document.querySelector('#fmeet-page [data-fmeet-knows]').getAttribute('aria-checked')")
        step(knows == 'false', 'Everyone Knows starts off')
        await shot(pg, '01_before')

        # ---- nothing records until everyone knows
        await tap(pg, '#fmeet-page [data-fmeet-start]')
        await idle(pg)
        t = await said(pg)
        step('Tell everyone first' in t and not await pg.evaluate('() => window.__gum.length') and not await pg.evaluate(WALKS), 'Start with Everyone Knows off records nothing and says why (%r)' % t)
        await pg.wait_for_timeout(2000)

        # ---- the phone refuses the microphone
        await tap(pg, '#fmeet-page [data-fmeet-knows]')
        await pg.evaluate('() => { window.__deny = true; }')
        await tap(pg, '#fmeet-page [data-fmeet-start]')
        await idle(pg)
        t = await said(pg)
        step('microphone' in t.lower() and not await pg.evaluate(WALKS) and await pg.evaluate(BAR) == ['Start Recording'], 'a refused microphone records nothing and says so (%r)' % t)
        await pg.evaluate('() => { window.__deny = false; }')
        await pg.wait_for_timeout(2000)

        # ---- who is here, then start
        others = [w for w in await pg.evaluate(WHO) if w['id'] != 'u_angel']
        crew = next((w for w in others if w['id'] == 'u_alberto'), others[0])
        if not crew['on']: await tap(pg, f'#fmeet-page [data-fmeet-who="{crew["id"]}"]')
        await pg.locator('#fmeet-name').tap(timeout=3000)
        await pg.keyboard.type('Dana Reyes')
        await tap(pg, '#fmeet-page [data-fmeet-add]')
        page = await pg.evaluate(PAGE)
        step('Dana Reyes' in page and await pg.evaluate("() => document.getElementById('fmeet-name').value") == '', 'Add Name puts a name on the list and clears the box')
        await shot(pg, '02_ready')
        await tap(pg, '#fmeet-page [data-fmeet-start]')
        await idle(pg)
        st = await pg.evaluate(STATE)
        step(st == 'Recording', 'Start Recording: the screen says Recording (%r)' % st)
        M = await pg.evaluate(WALKS)
        step(len(M) == 1 and M[0]['projectId'] == 'p121' and M[0]['startedAt'] and not M[0]['endedAt'] and M[0]['told'] and M[0]['by'] == 'u_angel', 'the meeting is on the record at once, on the job (%r)' % [(m['projectId'], m['status']) for m in M])
        mid = M[0]['id'] if M else ''
        names = M[0]['attendees'] if M else []
        step(any('Angel' in n for n in names) and 'Dana Reyes' in names and any(crew['name'].split(' ')[0] in n for n in names), 'who was there is on the record (%r)' % names)
        step(not await pg.evaluate("() => (typeof mtCurrent === 'function' && mtCurrent()) ? 1 : 0"), 'it is not the office\'s Meeting Mode')
        c0 = SECS(await pg.evaluate(CLOCK))
        await pg.wait_for_timeout(1600)
        c1 = SECS(await pg.evaluate(CLOCK))
        step(c0 >= 0 and c1 > c0, 'the time runs (%r then %r)' % (c0, c1))
        step(await pg.evaluate(BAR) == ['Pause', 'End Meeting'] and await pg.evaluate(PRIMARY) == 1, 'while it records: Pause and one primary button, End Meeting (%r)' % await pg.evaluate(BAR))
        step(await pg.evaluate(SIDEWAYS) <= 1, 'while it records: nothing scrolls sideways')

        # ---- one tap marks the moment
        await tap(pg, '#fmeet-page [data-fmeet-mark="task"]')
        K = await pg.evaluate(MARKS)
        step(len(K) == 1 and 'Task' in K[0]['text'] and SECS(K[0]['text']) >= 1, 'Task marks the moment with its time (%r)' % K)
        kid = K[0]['id'] if K else ''
        await tap(pg, f'#fmeet-page [data-fmeet-m="{kid}"]')
        await pg.locator('#fmeet-words').tap(timeout=3000)
        await pg.keyboard.type('Move the vanity outlet 6 in. left')
        await tap(pg, '#fmeet-page [data-fmeet-wsave]')
        K = await pg.evaluate(MARKS)
        step(K and 'Move the vanity outlet 6 in. left' in K[0]['text'] and await pg.evaluate(STATE) == 'Recording', 'a tap on a moment adds words, and it keeps recording')

        # ---- a photo inside the page
        await tap(pg, '#fmeet-page [data-fmeet-mark="photo"]')
        await pg.wait_for_timeout(700)
        step(await pg.evaluate("() => { const v = document.querySelector('#fmeet-page video'); return !!(v && v.srcObject); }"), 'Photo opens the camera inside the page')
        await shot(pg, '04_camera')
        await tap(pg, '#fmeet-page [data-fmeet-snap]')
        await idle(pg)
        await tap(pg, '#fmeet-page [data-fmeet-camx]')
        await pg.wait_for_timeout(600)
        K = await pg.evaluate(MARKS)
        ph = [k for k in K if 'Photo' in k['text']]
        M = await pg.evaluate(WALKS)
        pid = next((k['photoId'] for k in M[0]['marks'] if k['kind'] == 'photo'), '')
        tied = await pg.evaluate("(a) => (DB.photos || []).filter(x => x.id === a[0] && x.projectId === 'p121' && x.ref && x.ref.kind === 'meeting' && x.ref.id === a[1] && !x.share).length", [pid, mid])
        step(len(ph) == 1 and ph[0]['img'] and tied == 1, 'the picture is a moment, and a job photo tied to the meeting (%r)' % [k['text'] for k in K])
        step(await pg.evaluate(STATE) == 'Recording' and SECS(await pg.evaluate(CLOCK)) > c1, 'it kept recording while the camera was up')
        await tap(pg, '#fmeet-page [data-fmeet-mark="change"]')
        await tap(pg, '#fmeet-page [data-fmeet-mark="punch"]')
        K = await pg.evaluate(MARKS)
        step(len(K) == 4 and 'Punch Item' in K[0]['text'] and 'Change' in K[1]['text'], 'Change and Punch Item mark their moments, newest first (%r)' % [k['text'] for k in K])
        await shot(pg, '03_recording')

        # ---- pause, resume
        await tap(pg, '#fmeet-page [data-fmeet-pause]')
        p0 = SECS(await pg.evaluate(CLOCK))
        await pg.wait_for_timeout(1500)
        p1 = SECS(await pg.evaluate(CLOCK))
        step(await pg.evaluate(STATE) == 'Paused' and p1 == p0 and await pg.evaluate(BAR) == ['Resume', 'End Meeting'], 'Pause stops the time and the screen says Paused (%r, %r to %r)' % (await pg.evaluate(STATE), p0, p1))
        await tap(pg, '#fmeet-page [data-fmeet-pause]')
        await pg.wait_for_timeout(1300)
        step(await pg.evaluate(STATE) == 'Recording' and SECS(await pg.evaluate(CLOCK)) > p1, 'Resume starts it again')

        # ---- the sound is saved as it goes
        await pg.wait_for_timeout(2600)
        M = await pg.evaluate(WALKS)
        kept = await pg.evaluate("async (ids) => { let n = 0; for (const id of ids) { const d = await getBlob(id); d && /^data:audio|^data:video/.test(d) && d.length > 200 && n++; } return n; }", [x['id'] for x in M[0]['parts']])
        step(len(M[0]['parts']) >= 2 and kept == len(M[0]['parts']), 'the sound is saved in parts while it records (%d parts, %d kept)' % (len(M[0]['parts']), kept))

        # ---- leaving asks first
        await tap(pg, '#fmeet-page [data-fmeet-back]')
        page = await pg.evaluate(PAGE)
        step(await pg.evaluate(OPEN) and 'Keep Recording' in page, 'Back while recording asks before leaving')
        await tap(pg, '#fmeet-page [data-fmeet-keep]')
        step(await pg.evaluate(STATE) == 'Recording', 'Keep Recording goes on')

        # ---- end
        await tap(pg, '#fmeet-page [data-fmeet-end]')
        await idle(pg)
        t = await said(pg)
        M = await pg.evaluate(WALKS)
        m = M[0]
        span = sum(x['dur'] for x in m['parts'])
        step(m['endedAt'] and m['status'] == 'ended' and m['dur'] >= 6 and abs(span - m['dur']) < 1.5, 'End Meeting saves it: ended, %.1f s long, %d parts covering %.1f s' % (m['dur'], len(m['parts']), span))
        step('Meeting saved' in t and 'Open' not in t, 'the page says Meeting saved, with no Open link (%r)' % t)
        page = await pg.evaluate(PAGE)
        step('121 State' in page and 'Dana Reyes' in page and 'Moments' in page and not MONEY.search(page), 'the recording\'s page: the job, who was there, the moments, no money')
        K = await pg.evaluate(MARKS)
        ts = [SECS(k['text']) for k in K]
        step(len(K) == 4 and ts == sorted(ts) and 'Move the vanity outlet' in K[0]['text'], 'the moments are in the order they happened (%r)' % [k['text'] for k in K])
        step(await pg.evaluate(BAR) == [] or await pg.evaluate(PRIMARY) <= 1, 'the recording\'s page has at most one primary button')
        step(await pg.evaluate(SIDEWAYS) <= 1, 'the recording\'s page: nothing scrolls sideways')
        await pg.wait_for_timeout(2200)
        await shot(pg, '05_recorded')

        # ---- hear a moment
        last = m['marks'][-1]
        await tap(pg, f'#fmeet-page [data-fmeet-mplay="{last["id"]}"]')
        await pg.wait_for_timeout(1200)
        at = await pg.evaluate("() => fmeetPlayAt()")
        want = max(0, last['t'] - 1)
        step(at is not None and want - 0.5 <= at <= last['t'] + 3, 'a moment plays from just before it was marked (at %.1f s, marked at %.1f s)' % (at or -1, last['t']))
        on = await pg.evaluate("() => fmeetPlaying()")
        step(on, 'the sound is playing')
        await tap(pg, '#fmeet-page [data-fmeet-play]')
        step(not await pg.evaluate("() => fmeetPlaying()"), 'Play stops it again')

        # ---- a task from a moment
        await tap(pg, f'#fmeet-page [data-fmeet-mtask="{kid}"]')
        await pg.wait_for_timeout(700)
        ft = await pg.evaluate("() => { const e = document.getElementById('ft-page'); return e ? e.innerText + ' ' + [...e.querySelectorAll('input, textarea')].map(i => i.value).join(' ') : ''; }")
        step('Move the vanity outlet 6 in. left' in ft and '121 State' in ft, 'Make Task opens the task page on the job with the moment\'s words')
        await tap(pg, '#ft-page .ft-bar .ft-primary')
        await pg.wait_for_timeout(900)
        if await pg.evaluate("() => !!document.getElementById('ft-page')"):
            await tap(pg, '#ft-page [data-ft-back]')
            await pg.wait_for_timeout(500)
        M = await pg.evaluate(WALKS)
        mk = next(k for k in M[0]['marks'] if k['id'] == kid)
        src = await pg.evaluate("(id) => { const p = DB.projects.find(x => x.id === 'p121'), a = (p.actions || []).find(x => x.id === id); return a ? { title: a.title, src: a.source || {} } : null; }", (mk['task'] or {}).get('id', ''))
        step(bool(mk['task']) and src and src['title'] == 'Move the vanity outlet 6 in. left' and src['src'].get('meeting') == mid and src['src'].get('mark') == kid, 'the task is on the job and keeps the link back to the moment (%r)' % src)
        step(await pg.evaluate(OPEN), 'the recording\'s page is still there behind the task')
        K = await pg.evaluate(MARKS)
        row = next((k for k in K if k['id'] == kid), {'text': ''})
        has_make = await pg.evaluate("(id) => !!document.querySelector('#fmeet-page [data-fmeet-mtask=\"' + id + '\"]')", kid)
        step(not has_make and await pg.evaluate("(id) => !!document.querySelector('#fmeet-page [data-fmeet-mopen=\"' + id + '\"]')", kid), 'the moment shows its task in place of Make Task (%r)' % row['text'])
        await shot(pg, '06_task_made')

        # ---- found again
        await tap(pg, '#fmeet-page [data-fmeet-back]')
        R = await pg.evaluate(RECS)
        step(await pg.evaluate(OPEN) and [r['id'] for r in R] == [mid] and SECS(R[0]['text']) >= 6 and 'Angel' in R[0]['text'], 'Back goes to the Meeting page, and the recording is under Recorded with its length and who recorded it (%r)' % R)
        await shot(pg, '07_list')
        await tap(pg, '#fmeet-page [data-fmeet-back]')
        step(not await pg.evaluate(OPEN), 'Back closes the page')

        # ---- the coordinator was not there
        await sign_in(pg, 'u_chen')
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        if await pg.evaluate("() => !!document.querySelector('[data-fa-create=\"meeting\"]')"):
            await tap(pg, '[data-fa-create="meeting"]')
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => typeof fmeetPid !== 'undefined' && fmeetPid") != 'p121':
                await tap(pg, '#fmeet-page [data-fmeet-open="job"]'); await tap(pg, '#fmeet-page [data-fmeet-job="p121"]')
            R = await pg.evaluate(RECS)
            step(mid not in [r['id'] for r in R] and 'Dana Reyes' not in await pg.evaluate(PAGE), 'the coordinator, who was not there, does not see the recording')
            await tap(pg, '#fmeet-page [data-fmeet-back]')
        else:
            step(False, 'the coordinator has Meeting on the plus')

        # ---- the job's PM and the owner do
        for uid, who in (('u_alan', 'the PM'), ('u_owner', 'the owner')):
            await sign_in(pg, uid)
            await plus(pg)
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => typeof fmeetPid !== 'undefined' && fmeetPid") != 'p121':
                await tap(pg, '#fmeet-page [data-fmeet-open="job"]'); await tap(pg, '#fmeet-page [data-fmeet-job="p121"]')
            R = await pg.evaluate(RECS)
            step(mid in [r['id'] for r in R], '%s sees the recording under Recorded' % who)
            await tap(pg, f'#fmeet-page [data-fmeet-rec="{mid}"]')
            page = await pg.evaluate(PAGE)
            step('Moments' in page and 'Move the vanity outlet' in page and not MONEY.search(page), '%s opens it: the moments are there' % who)
            await tap(pg, '#fmeet-page [data-fmeet-back]'); await tap(pg, '#fmeet-page [data-fmeet-back]')
        # the office's side, on the platform with the field app's switch off
        await pg.evaluate("() => localStorage.removeItem('sd.fieldapp')")
        await sign_in(pg, 'u_owner')
        office = await pg.evaluate("(id) => { mtTab = 'meetings'; mtOpen = ''; setView('meetings'); const a = (document.querySelector('.view.on') || {}).innerText || ''; mtOpen = id; ydMsgKeep = !0; setView('meetings'); const d = (document.getElementById('meetings-body') || {}).innerText || ''; return [a, d]; }", mid)
        row = next((l for l in office[0].split('\n') if 'Walkthrough' in l), '')
        step('Walkthrough' in office[0] and '121 State' in office[0] and 'recorded' in office[0], 'the office\'s Meetings list has the walkthrough under its job (%r)' % row)
        step('Recording' in office[1] and 'Move the vanity outlet' in office[1], 'the office\'s meeting page shows the recording and its moments')
        await tap(pg, f'#meetings-body [data-fmeet-omark="{kid}"]')
        await pg.wait_for_timeout(1200)
        step(await pg.evaluate("() => fmeetPlaying()"), 'the office\'s meeting page plays a moment')
        await pg.evaluate("() => { fmeetPlayStop(); mtOpen = ''; view = 'today'; localStorage.setItem('sd.fieldapp', '1'); render(); }")

        # ---- crew have no Meeting
        await sign_in(pg, 'u_alberto')
        await tap(pg, '#fa-bar [data-fa-tab="plus"]')
        step(not await pg.evaluate("() => !!document.querySelector('[data-fa-create=\"meeting\"]')"), 'crew have no Meeting on the plus')
        await pg.keyboard.press('Escape')
        await pg.evaluate("() => { try { faSheetOn = !1; faDraw(); } catch (e) {} }")

        # ---- in Spanish
        await pg.evaluate("() => { DB.users.find(u => u.id === 'u_angel').lang = 'es'; save(); }")
        await sign_in(pg, 'u_angel')
        await pg.evaluate(MEDIA)
        await plus(pg)
        await pg.wait_for_timeout(500)
        page = await pg.evaluate(PAGE)
        want = ['Reunión', 'Quién Está Aquí', 'Todos Saben', 'Empezar a Grabar', 'Grabadas']
        miss = [w for w in want if w.lower() not in page.lower()]
        step(not miss, 'in Spanish: the page reads in Spanish (missing %r)' % miss)
        eng = [w for w in ['Who Is Here', 'Everyone Knows', 'Start Recording', 'Add Name', 'Recorded'] if w in page]
        step(not eng, 'in Spanish: no English label is left (%r)' % eng)
        await tap(pg, '#fmeet-page [data-fmeet-knows]')
        await tap(pg, '#fmeet-page [data-fmeet-start]')
        await idle(pg)
        await tap(pg, '#fmeet-page [data-fmeet-mark="punch"]')
        page = await pg.evaluate(PAGE)
        want = ['Grabando', 'Foto', 'Tarea', 'Cambio', 'Pendiente', 'Pausa', 'Terminar Reunión']
        miss = [w for w in want if w.lower() not in page.lower()]
        step(not miss, 'in Spanish: the recording screen reads in Spanish (missing %r)' % miss)
        cut = await pg.evaluate("() => [...document.querySelectorAll('#fmeet-page button')].filter(b => b.offsetParent && b.scrollWidth > b.clientWidth + 1).map(b => b.innerText.trim())")
        step(not cut, 'in Spanish: no button\'s word is cut off (%r)' % sorted(set(cut)))
        await shot(pg, '08_spanish')
        await pg.wait_for_timeout(1200)
        # the microphone is taken away (a phone call): the page's handler is called as the phone would call it
        await pg.evaluate("() => fmeetLost()")
        await pg.wait_for_timeout(400)
        step(await pg.evaluate("() => (document.querySelector('#fmeet-page [data-fmeet-state]') || {}).innerText") == 'En Pausa', 'the microphone taken away: the screen says Paused and nothing is lost')
        await tap(pg, '#fmeet-page [data-fmeet-pause]')
        await idle(pg)
        await pg.wait_for_timeout(1300)
        step(await pg.evaluate("() => (document.querySelector('#fmeet-page [data-fmeet-state]') || {}).innerText") == 'Grabando', 'Resume asks for the microphone again and goes on')
        await tap(pg, '#fmeet-page [data-fmeet-end]')
        await idle(pg)
        t = await said(pg)
        step('Reunión guardada' in t, 'in Spanish: the line is in Spanish (%r)' % t)
        M = await pg.evaluate(WALKS)
        two = next(x for x in M if x['id'] != mid)
        step(len(M) == 2 and all(x['endedAt'] for x in M) and len(two['parts']) >= 2 and abs(sum(x['dur'] for x in two['parts']) - two['dur']) < 1.5, 'both meetings are ended on the record, the second in the parts before and after the call')
        await pg.wait_for_timeout(2200)
        await tap(pg, '#fmeet-page [data-fmeet-back]')

        # ---- the phone dies while it records: what was saved is the meeting
        await tap(pg, '#fmeet-page [data-fmeet-knows]')
        await tap(pg, '#fmeet-page [data-fmeet-start]')
        await idle(pg)
        await tap(pg, '#fmeet-page [data-fmeet-mark="task"]')
        await pg.wait_for_timeout(3200)
        await pg.evaluate("() => { const R = fmeetLive; clearInterval(R.timer); R.stream.getTracks().forEach(t => { t.onended = null; t.stop(); }); fmeetLive = null; fmeetClose(); }")
        M = await pg.evaluate(WALKS)
        dead = next(x for x in M if not x['endedAt'])
        step(len(dead['parts']) >= 1, 'the phone dies mid-recording: a part of the sound was already saved (%d)' % len(dead['parts']))
        await plus(pg)
        await pg.wait_for_timeout(500)
        M = await pg.evaluate(WALKS)
        dead = next(x for x in M if x['id'] == dead['id'])
        R = await pg.evaluate(RECS)
        step(dead['endedAt'] and dead['status'] == 'ended' and dead['dur'] >= 2 and dead['id'] in [r['id'] for r in R], 'opening Meeting again: the meeting is closed with what was saved (%.1f s) and is under Recorded' % dead['dur'])
        await tap(pg, f'#fmeet-page [data-fmeet-rec="{dead["id"]}"]')
        step(len(await pg.evaluate(MARKS)) == 1, 'its moment is still there')
        await tap(pg, '#fmeet-page [data-fmeet-back]'); await tap(pg, '#fmeet-page [data-fmeet-back]')

        step(not errs, 'no page errors (%r)' % errs[:3])
        await b.close()
    print('%d of %d steps pass' % (N[0] - len(FAILS), N[0]))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
