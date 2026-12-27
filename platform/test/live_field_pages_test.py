"""The field pages between devices, through the real server: what one person sends, the next person gets.

The single-phone walks in tests/ prove each page on one phone. This one proves the hand-offs: the same invented test
accounts as live_field_test.py (workspace qa-field), the hosted build served from a local port, the real database.

  flag      the foreman flags a hidden condition with a photo; the PM's phone has it, answers it; the foreman's Flag
            page shows the answer; Got It closes it on the PM's phone
  plan      the PM posts a revised sheet; the crew member and the foreman have it on the job's Today; each confirms;
            the PM's phone and the desk know who saw it
  day       the crew member's end-of-day questions; Send My Day; the foreman's phone has his material need; the PM
            is told; the desk has his day on the daily log
  arrive    the crew member agrees to automatic clock-in; the phone's location puts him on the clock at the site
            and takes him off three minutes after he leaves; the foreman and the desk see both; the agreement holds
            when the app is opened again
  delivery  the foreman checks a delivery in against an order; the desk has what came; no price reaches the phone
            and none is lost at the desk

    cd tests && SD_QA_USERS=<file> ./slot.sh python3 ../platform/test/live_field_pages_test.py
    SD_SLICES=flag,day   runs only those
One PASS or FAIL line per step. A slice that cannot go on says so and the next slice still runs.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_field_test as W  # noqa: E402
from live_field_test import step, tap, until, bar, person, SHIFT, JOB, TOKEN  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SLICES = [x for x in os.environ.get('SD_SLICES', 'flag,plan,day,delivery,arrive').split(',') if x]
TOAST = "() => (document.getElementById('toast') || {}).innerText || ''"
# a picture the size a phone's camera hands on after the app has made it smaller (about 300 KB of JPEG)
PHOTO = """() => { const c = document.createElement('canvas'); c.width = 1600; c.height = 1200; const x = c.getContext('2d'), d = x.createImageData(1600, 1200);
  for (let i = 0; i < d.data.length; i += 4) { const v = (i * 2654435761 >>> 24) & 255; d.data[i] = v; d.data[i + 1] = (v * 7) & 255; d.data[i + 2] = (v * 13) & 255; d.data[i + 3] = 255; }
  x.putImageData(d, 0, 0); x.fillStyle = '#b9a58a'; x.fillRect(0, 0, 1600, 900); const u = c.toDataURL('image/jpeg', 0.8); window.__photo = u; mReadPhoto = (cb) => cb(u); return u.length; }"""
ROWKB = "(name) => Math.round(JSON.stringify(DB[name] || null).length / 1024)"
MONEYTXT = "() => /\\$\\s?\\d/.test((document.querySelector('#fa-main') || document.body).innerText)"

async def shut(pg):
    """Leave whatever field page is open by its own Back, as a person would, until the bottom bar is free."""
    for _ in range(4):
        b = pg.locator('[data-fg-back], [data-fdl-back], [data-ft-back], [data-fdoc-back], [data-fco-back], [data-frf-back]').locator('visible=true').first
        if not await b.count(): break
        try: await b.tap(timeout=2000)
        except Exception: break
        await pg.wait_for_timeout(300)

async def plus(pg, kind):
    await shut(pg); await bar(pg, 'plus'); await pg.wait_for_timeout(300)
    return await tap(pg, f'[data-fa-create="{kind}"]')

async def open_job(pg, tab=''):
    await shut(pg); await bar(pg, 'projects'); ok = await tap(pg, f'#fa-projects [data-fa-job="{JOB}"]'); await pg.wait_for_timeout(700)
    if tab: ok = await tap(pg, f'#fa-page [data-fp-tab="{tab}"]') and ok; await pg.wait_for_timeout(500)
    return ok

async def flag(owner, pm, foreman, crew):
    T = 'Rot in the sill ' + TOKEN
    kb = await foreman.evaluate(PHOTO)
    # set-up: earlier runs of this walk left their pictures inside the test workspace's list of flags (the fault this
    # slice found); the desk takes them out, so the list is measured as a workspace that never had the fault
    old = await owner.evaluate("() => { let n = 0; ((DB.field || {}).raises || []).forEach((r) => { const k = (r.photos || []).filter((x) => !String(x).startsWith('data:')); k.length !== (r.photos || []).length && ((r.photos = k), n++); }); n && save(); return n; }")
    if old:
        s0 = await until(foreman, "() => !JSON.stringify((DB.field || {}).raises || []).includes('data:image')", None, 60)
        step(s0 >= 0, f'set-up: the pictures {old} earlier test flags kept inside the list are taken out at the desk, and the foreman\'s phone has the smaller list ({s0} s)')
    kb0 = await foreman.evaluate(ROWKB, 'field')
    await plus(foreman, 'flag'); await foreman.wait_for_timeout(600)
    await tap(foreman, '#fg-page [data-fg-kind="extra"]')
    await foreman.locator('#fg-text').tap(timeout=3000); await foreman.keyboard.type(T); await foreman.keyboard.press('Enter'); await foreman.keyboard.type('Found it when we pulled the casing')
    await foreman.evaluate("() => { document.activeElement && document.activeElement.blur(); document.querySelector('#fg-page [data-fg-cam]').scrollIntoView({ block: 'center' }); }")
    await tap(foreman, '#fg-page [data-fg-cam]'); await foreman.wait_for_timeout(500)
    await tap(foreman, '#fg-page [data-fg-send]'); await foreman.wait_for_timeout(1200)
    mine = await foreman.evaluate("(t) => (DB.field.raises || []).filter((r) => r.title === t).map((r) => ({ id: r.id, status: r.status, to: r.to, photos: (r.photos || []).length }))", T)
    step(len(mine) == 1 and mine[0]['status'] == 'sent' and mine[0]['photos'] == 1 and 'Sent to' in await foreman.evaluate(TOAST), f'foreman: a Hidden Condition flag with a photo is sent, and the phone says to whom ({mine}, {await foreman.evaluate(TOAST)!r})')
    if not mine: return
    rid = mine[0]['id']
    s = await until(pm, "(id) => ((DB.field || {}).raises || []).some((r) => r.id === id)", rid)
    step(s >= 0, f'PM: the flag is on the PM\'s phone without a reload ({s} s; the photo is {kb // 1024} KB)')
    s2 = await until(owner, "(id) => ((DB.field || {}).raises || []).some((r) => r.id === id)", rid, 30)
    step(s2 >= 0, f'owner at the desk: has it too ({s2} s)')
    kb1 = await foreman.evaluate(ROWKB, 'field')
    step(kb1 - kb0 < 60, f'the photo is kept as a file, not inside the list of flags that every phone saves and loads whole (the list grew {kb1 - kb0} KB to {kb1} KB with one photo)')
    # the PM: where it is, the photo, the answer
    await bar(pm, 'chats'); await tap(pm, '#fa-top [data-fa-menu]'); await pm.wait_for_timeout(500)
    await tap(pm, '[data-fa-item="approvals"]'); await pm.wait_for_timeout(900)
    row = pm.locator('.view.on .td-card[data-kind="raise"]', has_text=TOKEN).first
    step(await row.count() == 1, 'PM: Approvals has the flag as a row, in the foreman\'s words')
    seen = await pm.evaluate("async (id) => { const r = DB.field.raises.find((x) => x.id === id), p = DB.projects.find((x) => x.id === r.projectId), f = (p.files || []).filter((x) => (x.notes || '').includes(r.title)); const u = f.length ? await getBlob(f[0].id) : null; return { files: f.length, got: !!u, kb: u ? Math.round(u.length / 1024) : 0, inline: (r.photos || []).map((x) => String(x).slice(0, 5)) }; }", rid)
    step(seen['files'] == 1 and seen['got'], f'PM: the photo is filed on the job and opens on the PM\'s phone ({seen})')
    s3 = await until(pm, "(id) => { const r = DB.field.raises.find((x) => x.id === id), ref = String((r.photos || [])[0] || ''); return ref.startsWith('pst:') && (DB.photos || []).some((x) => 'pst:' + x.id === ref); }", rid, 40)
    shot = await pm.evaluate("async (id) => { const r = DB.field.raises.find((x) => x.id === id), ref = String((r.photos || [])[0] || ''), u = ref.startsWith('pst:') ? await pstUrl(ref.slice(4), 'full').catch(() => '') : ''; return { ref: ref.slice(0, 4), opens: !!u }; }", rid)
    step(s3 >= 0 and shot['opens'], f'PM: the flag names its photo by id, and the picture itself comes to the PM\'s phone from the server ({s3} s, {shot})')
    if await row.count():
        await row.locator('.td-verb').first.tap(timeout=4000); await pm.wait_for_timeout(700)
    ans = 'Go ahead as an extra. Photograph it first. ' + TOKEN
    try:
        await pm.locator('#mbm [data-f="a"]').fill(ans, timeout=4000); await tap(pm, '#mbm #mbm-ok'); await pm.wait_for_timeout(1200)
    except Exception as e:
        print('  (the Answer sheet did not open: ' + str(e)[:140] + ' | ' + (await pm.evaluate(W.SCREEN))[:200] + ')', flush=True)
    st = await pm.evaluate("(id) => { const r = DB.field.raises.find((x) => x.id === id); return { status: r.status, answer: r.answer || '' }; }", rid)
    step(st['status'] == 'answered' and TOKEN in st['answer'], f'PM: Answer on the row records the answer ({st})')
    s = await until(foreman, "(id) => (DB.field.raises.find((x) => x.id === id) || {}).status === 'answered'", rid)
    await plus(foreman, 'flag'); await foreman.wait_for_timeout(700)
    card = await foreman.evaluate("(t) => [...document.querySelectorAll('#fg-page .fg-acard')].map((c) => c.innerText.replace(/\\s+/g, ' ')).find((x) => x.includes(t)) || ''", TOKEN)
    step(s >= 0 and 'Photograph it first' in card and 'Got It' in card, f'foreman: the answer is on his Flag page with Got It, without a reload ({s} s; {card[:120]!r})')
    await tap(foreman, f'#fg-page [data-fg-gotit="{rid}"]'); await foreman.wait_for_timeout(900)
    s = await until(pm, "(id) => (DB.field.raises.find((x) => x.id === id) || {}).status === 'closed'", rid)
    step(s >= 0, f'PM: Got It on the foreman\'s phone closes the flag on the PM\'s ({s} s)')

async def plan(owner, pm, foreman, crew):
    for pg in (owner, pm, foreman, crew): await pg.evaluate(SHIFT, '09:05')
    # set-up: a job with no drawings yet gets its first sheet at the desk, issued on an earlier day, through the app's own issue
    ELIG = "(j) => typeof plSheets === 'function' && plSheets(j, { current: true }).some((s) => s.issuedOn !== today() && ['cd', 'shop', 'mep', 'struct'].includes(s.set))"
    if not await owner.evaluate(ELIG, JOB):
        made = await owner.evaluate("""(j) => { const r = plIssue({ projectId: j, number: 'A-201', title: 'Second Floor Plan', set: 'cd', changed: 'First issue (test set-up)' });
            if (!r) return ''; const s = plCurrent(j, 'A-201'); const d = new Date(today() + 'T12:00:00'); d.setDate(d.getDate() - 7); s.issuedOn = d.toISOString().slice(0, 10); s.issuedAt = s.issuedOn + 'T10:00:00'; saveNow(); return s.id; }""", JOB)
        print('  (set-up: first sheet issued at the desk: ' + str(bool(made)) + ')', flush=True)
    s0 = await until(pm, ELIG, JOB)
    step(s0 >= 0, f'PM: the job\'s sheets are on the PM\'s phone ({s0} s)')
    ok = await open_job(pm, 'docs')
    num = await pm.evaluate("(j) => (plSheets(j, { current: true }).filter((s) => s.issuedOn !== today() && ['cd', 'shop', 'mep', 'struct'].includes(s.set)).map((s) => s.number).sort()[0]) || ''", JOB)
    CH = 'East wall moves 6 inches north ' + TOKEN
    if not num: print('  (sheets on the PM\'s phone: ' + str(await pm.evaluate("(j) => { const a = typeof plSheets === 'function' ? plSheets(j, {}) : null; return a ? { n: a.length, sets: [...new Set(a.map((s) => s.set))], current: plSheets(j, { current: true }).length, today: today() } : 'no plSheets'; }", JOB)) + ' | ' + (await pm.evaluate("() => (document.querySelector('#fa-page') || document.body).innerText.replace(/\\s+/g, ' ').slice(0, 300)")) + ')', flush=True)
    step(ok and bool(num) and await pm.locator('#fa-page [data-fp-newrev]').count() > 0, f'PM: the job\'s Documents on the phone has New Revision (sheet {num!r})')
    if not num: return
    await tap(pm, '#fa-page [data-fp-newrev]')
    try:
        await pm.locator('#mbm [data-f="number"]').fill(num, timeout=4000); await pm.locator('#mbm [data-f="number"]').dispatch_event('change')
        await pm.locator('#mbm [data-f="changed"]').fill(CH, timeout=4000); await pm.locator('#mbm #mbm-ok').tap(timeout=4000)
    except Exception as e:
        print('  (the New Revision sheet did not take the entry: ' + str(e)[:160] + ')', flush=True)
    await pm.wait_for_timeout(1200)
    sid = await pm.evaluate("([j, n]) => { const s = plCurrent(j, n); return s && s.issuedOn === today() ? s.id : ''; }", [JOB, num])
    told = await pm.evaluate("([j, id]) => { const s = plSheets(j, {}).find((x) => x.id === id); return s ? Object.keys(s.told || {}).length || (s.told || []).length || 0 : 0; }", [JOB, sid]) if sid else 0
    step(bool(sid) and told >= 2, f'PM: the revised sheet is posted and the people on the job are told ({told} people)')
    if not sid: return
    HAS = "([j, id]) => typeof plSheets === 'function' && plSheets(j, { current: true }).some((s) => s.id === id)"
    for who, pg, label in (('crew', crew, 'I Saw the Change'), ('foreman', foreman, 'Confirm for the Site')):
        s = await until(pg, HAS, [JOB, sid])
        await open_job(pg)
        on_today = await pg.evaluate("(id) => { const c = document.querySelector('#fa-page [data-fp-planchange]'); return { card: !!c, page: !!(c && c.querySelector('[data-fp-plansheet=\"' + id + '\"]')), text: c ? c.innerText.replace(/\\s+/g, ' ').slice(0, 160) : '' }; }", sid)
        step(s >= 0 and on_today['card'] and on_today['page'], f'{who}: the changed plan is on the job\'s Today with the changed page listed, without a reload ({s} s; {on_today["text"][:90]!r})')
        await tap(pg, '#fa-page [data-fp-planopen]'); await pg.wait_for_timeout(600)
        txt = await pg.evaluate("() => (document.querySelector('#fa-page') || document.body).innerText.replace(/\\s+/g, ' ')")
        step(TOKEN in txt and label in txt, f'{who}: Review shows what changed, in the PM\'s words, with {label}')
        await tap(pg, '#fa-page [data-fp-planack]'); await pg.wait_for_timeout(1200)
        ack = await pg.evaluate("([j, id, me]) => plDB().acks.some((a) => a.projectId === j && a.sheetId === id && a.uid === me && ['ack', 'view'].includes(a.kind))", [JOB, sid, 'u_alberto' if who == 'crew' else 'u_angel'])
        step(ack, f'{who}: {label} records that he saw it ({await pg.evaluate(TOAST)!r})')
    ACKS = "([j, id]) => ['u_alberto', 'u_angel'].filter((u) => plDB().acks.some((a) => a.projectId === j && a.sheetId === id && a.uid === u)).length"
    s1 = await until(pm, f"(a) => ({ACKS})(a) === 2", [JOB, sid]); s2 = await until(owner, f"(a) => ({ACKS})(a) === 2", [JOB, sid], 30)
    step(s1 >= 0 and s2 >= 0, f'PM and the desk: both confirmations arrive, the crew member\'s and the foreman\'s (PM {s1} s, desk {s2} s)' if s1 >= 0 and s2 >= 0 else f'PM and the desk: the confirmations did not both arrive (PM has {await pm.evaluate(ACKS, [JOB, sid])} of 2, desk {await owner.evaluate(ACKS, [JOB, sid])} of 2)')
    await open_job(pm); await pm.wait_for_timeout(500)
    await tap(pm, '#fa-page [data-fp-planopen]'); await pm.wait_for_timeout(700)
    txt = await pm.evaluate("() => (document.querySelector('#fa-page') || document.body).innerText.replace(/\\s+/g, ' ')")
    # a revision the PM posted is verified by the posting; one a designer posts shows the PM's own verify
    step('Confirmed for the site by Angel' in txt and ('Verified by' in txt or bool(await pm.locator('#fa-page [data-fp-planverify]').count())), f'PM: Review names who confirmed for the site, and shows it verified or offers the PM\'s verify ({txt[150:330]!r})')
    if await pm.locator('#fa-page [data-fp-planverify]').count():
        await tap(pm, '#fa-page [data-fp-planverify]'); await pm.wait_for_timeout(1200)
        v = await until(foreman, "([j, id]) => { const s = plSheets(j, {}).find((x) => x.id === id); return !!(s && (s.verify || s.verifiedAt || s.verified)); }", [JOB, sid])
        step(v >= 0, f'foreman: the PM\'s verify reaches the foreman\'s phone ({v} s)')

async def day(owner, pm, foreman, crew):
    # set-up, not a step: the test day's hours for the two test people are removed at the desk, and yesterday's answers on the phone
    await owner.evaluate("() => { const d = today(); DB.time = (DB.time || []).filter((t) => !(t.date === d && ['em1', 'em2'].includes(t.empId))); save(); }")
    gone = await until(crew, "() => !(DB.time || []).some((t) => t.empId === 'em2' && t.date === today())", None, 30)
    if gone < 0: print('  (set-up: the hours removed at the desk are still on the crew member\'s phone after 30 s: ' + str(await crew.evaluate("() => (DB.time || []).filter((t) => t.empId === 'em2' && t.date === today()).map((t) => [t.id, t.status, t.in, t.out])")) + ')', flush=True)
    close = await crew.evaluate("(j) => tkgWindowOf(DB.projects.find((p) => p.id === j)).end", JOB)
    for pg in (owner, pm, foreman, crew): await pg.evaluate(SHIFT, '09:10')
    await shut(crew); await bar(crew, 'clock')
    if not await crew.locator('#clock-in').count():
        print('  (no Clock In on the crew member\'s Clock page: ' + (await crew.evaluate(W.SCREEN)) + ' | ' + str(await crew.evaluate("() => { try { render(); return 'draws'; } catch (e) { return String(e.stack).split('\\n').slice(0, 16).map((l) => l.trim().replace(/\\(?http:\\/\\/[^ )]*field=1/, '')).join(' < '); } }")) + ')', flush=True)
    await tap(crew, '#clock-in'); await crew.wait_for_timeout(2500)
    if await crew.locator('#mbm #mbm-ok').count(): await tap(crew, '#mbm #mbm-ok')
    await crew.wait_for_timeout(1500)
    h, m = [int(x) for x in close.split(':')]; t10 = '%02d:%02d' % divmod(h * 60 + m - 10, 60)      # the questions start 15 minutes before closing
    for pg in (owner, pm, foreman, crew): await pg.evaluate(SHIFT, t10)
    # set-up, not a step: an earlier run's answers for the same test day are taken off his phone
    await crew.evaluate("() => { const a = (DB.asst = DB.asst || {}), me = window.__cloudPerson; a[me] && a[me].fd && (delete a[me].fd, save()); render(); }")
    await bar(crew, 'chats'); await crew.wait_for_timeout(900)
    row = await crew.evaluate("() => { const r = document.querySelector('#fa-home [data-fa-row=asst]'); return r ? r.innerText.replace(/\\s+/g, ' ') : ''; }")
    step('work on today' in row.lower() or '¿en qué trabajaste hoy?' in row.lower(), f'crew: ten minutes before the site closes ({t10}), the assistant row on Home carries the first question ({row[:110]!r})')
    await tap(crew, '#fa-home [data-fa-row="asst"]'); await crew.wait_for_timeout(700)
    A = ['Framed the north wall on the second floor ' + TOKEN, 'Not yet, about half is left', 'One box of 3 inch nails ' + TOKEN]
    for a in A:
        try:
            await crew.locator('#pa-in').tap(timeout=4000); await crew.keyboard.type(a); await tap(crew, '#pa-ask button[type="submit"]'); await crew.wait_for_timeout(900)
        except Exception as e:
            print('  (the assistant chat did not take the answer: ' + str(e)[:140] + ')', flush=True); break
    d = await crew.evaluate("() => { const d = document.querySelector('#pa-thread [data-fd-draft]'); return d ? { ans: [...d.querySelectorAll('.fd-a')].map((x) => x.innerText.trim()), send: !!d.querySelector('[data-fd-send]') } : null; }")
    if not d: print('  (no draft; the chat holds: ' + str(await crew.evaluate("() => { const T = document.getElementById('pa-thread'); return { fd: ((DB.asst || {})[window.__cloudPerson] || {}).fd || null, a: T ? [...T.querySelectorAll('.pa-m.a')].map((x) => x.innerText.trim().slice(0, 90)) : 'no thread', me: T ? [...T.querySelectorAll('.pa-m.me')].map((x) => x.innerText.trim().slice(0, 50)) : [], view: view, box: !!document.getElementById('pa-in') }; }")) + ')', flush=True)
    step(bool(d) and d['ans'] == A and d['send'], f'crew: three questions, one at a time, then the draft of his day in his own words with Send My Day ({d})')
    if not d: return
    await tap(crew, '[data-fd-send]'); await crew.wait_for_timeout(1500)
    F = await crew.evaluate("([j, t]) => { const td = today(), p = DB.projects.find((x) => x.id === j), logs = ((DB.field || {}).logs || []).filter((l) => l.date === td && (l.days || []).some((x) => x.uid === 'u_alberto')); return { state: (((DB.asst || {}).u_alberto || {}).fd || {}).state || '', logs: logs.map((l) => l.id), reqs: (p.requests || []).filter((r) => (r.what || '').includes(t)).map((r) => ({ id: r.id, status: r.status })) }; }", [JOB, TOKEN])
    step(F['state'] == 'sent' and len(F['logs']) == 1 and len(F['reqs']) == 1, f'crew: Send My Day files his day on the daily log and makes his material need one request ({F})')
    if not F['reqs']: return
    rq = F['reqs'][0]['id']
    s = await until(foreman, "([j, id]) => ((DB.projects.find((x) => x.id === j) || {}).requests || []).some((r) => r.id === id)", [JOB, rq])
    await plus(foreman, 'request'); await foreman.wait_for_timeout(900)
    txt = await foreman.evaluate("() => (document.querySelector('.view.on') || document.body).innerText.replace(/\\s+/g, ' ')")
    step(s >= 0 and ('3 inch nails ' + TOKEN) in txt, f'foreman: the crew member\'s material need is on his Request Material page, in the crew member\'s words, without a reload ({s} s)')
    s = await until(owner, "(t) => ((DB.field || {}).logs || []).some((l) => l.date === today() && (l.days || []).some((d) => d.uid === 'u_alberto' && JSON.stringify(d).includes(t)))", TOKEN, 40)
    step(s >= 0, f'owner at the desk: his day is on the job\'s daily log for the date ({s} s)')
    dm = await until(pm, "() => (typeof msgStore === 'function' ? msgStore() : DB.threads || []).some((t) => (t.members || []).includes('u_alberto') && (t.members || []).includes('u_alan') && (t.msgs || []).some((m) => String(m.at || m.ts || '').slice(0, 10) === today() && (m.cards || []).some((c) => 'log' === c.kind)))", None, 40)
    step(dm >= 0, f'PM: is told, with the day attached, in a chat with the crew member ({dm} s)')
    kept = await until(crew, "() => true", None, 2)
    await crew.reload(); await crew.wait_for_function("document.body.dataset.booted==='1'", timeout=90000); await crew.wait_for_timeout(2500)
    st = await crew.evaluate("() => (((DB.asst || {}).u_alberto || {}).fd || {}).state || ''")
    step(st == 'sent', f'crew: opening the app again does not ask him the same questions (state {st!r})')
    # set-up for later runs: the open hours are removed at the desk
    await owner.evaluate("() => { const d = today(); DB.time = (DB.time || []).filter((t) => !(t.date === d && ['em1', 'em2'].includes(t.empId))); save(); }")

async def delivery(owner, pm, foreman, crew):
    for pg in (owner, pm, foreman, crew): await pg.evaluate(SHIFT, '10:30')
    # set-up at the desk: one open order for the job, three lines, due today, with prices the phone must never get
    po = 'po_' + TOKEN
    made = await owner.evaluate("""([j, id, t]) => { const sub = (po) => typeof poIsSub === 'function' && poIsSub(po), base = (DB.pos || []).find((po) => ['issued', 'partial'].includes(po.status) && !sub(po)) || (DB.pos || []).find((po) => !sub(po)); if (!base) return null;
      const L = [['Drywall 5/8 type X ' + t, 40, 'sheets', 19.5], ['Joint compound ' + t, 12, 'pails', 21], ['Corner bead ' + t, 30, 'pc', 4.25]];
      const po = Object.assign(JSON.parse(JSON.stringify(base)), { id: id, number: 'PO-QA-' + t.slice(-5), projectId: j, expected: today(), status: 'issued', receipts: [], issues: [], slips: [], flag: '', staged: '',
        lines: L.map((l, i) => ({ id: id + '_' + (i + 1), item: l[0], desc: l[0], qty: l[1], unit: l[2], price: l[3], materialId: '', line: '', received: 0, code: '' })) });
      po.total = L.reduce((a, l) => a + l[1] * l[3], 0); DB.pos.push(po); save(); return { vendor: po.vendor, total: po.total }; }""", [JOB, po, TOKEN])
    step(bool(made), f'set-up at the desk: an open order for the job, three lines ({made})')
    if not made: return
    s = await until(foreman, "(id) => (DB.pos || []).some((p) => p.id === id)", po)
    held = await foreman.evaluate("(id) => { const p = (DB.pos || []).find((x) => x.id === id); return p ? { lines: p.lines.length, price: p.lines.map((l) => l.price || null), total: p.total || null } : null; }", po)
    step(s >= 0 and held and held['lines'] == 3 and not any(held['price']) and not held['total'], f'foreman: the order reaches his phone with its lines and without a price ({s} s; {held})')
    if s < 0: return
    await plus(foreman, 'delivery'); await foreman.wait_for_timeout(900)
    rowc = await foreman.locator(f'#fdl-page [data-fdl-po="{po}"]').count()
    page = await foreman.evaluate("() => (document.querySelector('#fdl-page') || { innerText: 'NO DELIVERY PAGE' }).innerText.replace(/\\s+/g, ' ').slice(0, 300)")
    step(rowc == 1 and not await foreman.evaluate(MONEYTXT), f'foreman: Delivery lists the order under what is coming, with no money on the page ({page[:140]!r})')
    if not rowc: return
    await tap(foreman, f'#fdl-page [data-fdl-po="{po}"]'); await foreman.wait_for_timeout(600)
    await tap(foreman, f'#fdl-page [data-fdl-all="{po}_1"]'); await tap(foreman, f'#fdl-page [data-fdl-all="{po}_3"]')
    try:
        q = foreman.locator(f'#fdl-page [data-fdl-q="{po}_2"]'); await q.tap(timeout=3000); await q.fill('10'); await foreman.evaluate("() => document.activeElement && document.activeElement.blur()")
        await tap(foreman, f'#fdl-page [data-fdl-line="{po}_2"] [data-fdl-cond="short"]')
        await foreman.locator('#fdl-where').tap(timeout=3000); await foreman.keyboard.type('Cellar, by the stairs'); await foreman.evaluate("() => document.activeElement && document.activeElement.blur()")
    except Exception as e:
        print('  (the count on the second line could not be typed: ' + str(e)[:140] + ')', flush=True)
    # in the cellar: the phone has no signal from here until the check-in is done
    await foreman.context.set_offline(True)
    # the ticket's photo: the button is tapped, the camera opens, the picture comes back
    import struct, zlib
    raw = b''.join(b'\x00' + bytes((200, 196, 180)) * 64 for _ in range(48)); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    ticket = {'name': 'IMG_7001.png', 'mimeType': 'image/png', 'buffer': b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', 64, 48, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')}
    try:
        await foreman.evaluate("() => { const b = document.querySelector('#fdl-page [data-fdl-cam]'); b && b.scrollIntoView({ block: 'center' }); }")
        async with foreman.expect_file_chooser(timeout=4000) as fc: await foreman.locator('#fdl-page [data-fdl-cam]').first.tap(timeout=3000)
        await (await fc.value).set_files(ticket); await foreman.wait_for_timeout(700)
    except Exception as e:
        print('  (no camera from the ticket button: ' + str(e).split('\n')[0][:160] + ')', flush=True)
    await foreman.evaluate("() => { const b = document.querySelector('#fdl-page [data-fdl-checkin]'); b && b.scrollIntoView({ block: 'center' }); }")
    await tap(foreman, '#fdl-page [data-fdl-checkin]')
    try: await foreman.wait_for_function("() => typeof fdlBusy !== 'undefined' && !fdlBusy", timeout=10000)
    except Exception: pass
    await foreman.wait_for_timeout(1200)
    got = await foreman.evaluate("(id) => { const p = DB.pos.find((x) => x.id === id); return { rec: p.lines.map((l) => l.received || 0), receipts: (p.receipts || []).length, status: p.status }; }", po)
    step(got['rec'] == [40, 10, 30] and got['receipts'] == 1, f'foreman, with no signal: Check In records what came: all of two lines, ten of twelve on the short one ({got}; {await foreman.evaluate(TOAST)!r})')
    await foreman.wait_for_timeout(4000)
    still = await owner.evaluate("(id) => ((DB.pos.find((x) => x.id === id) || {}).receipts || []).length", po)
    await foreman.context.set_offline(False); await foreman.evaluate("() => window.dispatchEvent(new Event('online'))")
    step(still == 0, f'the desk has nothing while the phone has no signal ({still} receipts)')
    s = await until(owner, "(id) => { const p = (DB.pos || []).find((x) => x.id === id); return !!p && (p.receipts || []).length === 1; }", po, 120)
    desk = await owner.evaluate("(id) => { const p = DB.pos.find((x) => x.id === id); return { rec: p.lines.map((l) => l.received || 0), price: p.lines.map((l) => l.price), total: p.total, receipts: (p.receipts || []).length, status: p.status }; }", po)
    step(s >= 0 and desk['rec'] == [40, 10, 30], f'owner at the desk: when the phone\'s signal returns the order shows what came, with nobody touching anything ({s} s; {desk})')
    step(desk['price'] == [19.5, 21, 4.25] and abs((desk['total'] or 0) - made['total']) < 0.01, f'owner at the desk: the phone\'s save cost the order none of its prices or its total ({desk["price"]}, {desk["total"]})')
    PH = "async (id) => { const L = (DB.photos || []).filter((x) => x.ref && x.ref.kind === 'po' && x.ref.id === id); let got = 0; for (const x of L) { const u = await pstUrl(x.id, 'full').catch(() => ''); u && got++; } return { n: L.length, opens: got }; }"
    mine = await foreman.evaluate(PH, po)
    s = await until(owner, "(id) => (DB.photos || []).some((x) => x.ref && x.ref.kind === 'po' && x.ref.id === id)", po, 40)
    for _ in range(30):
        desk = await owner.evaluate(PH, po)
        if desk['opens']: break
        await owner.wait_for_timeout(3000)
    step(mine['n'] == 1 and mine['opens'] == 1 and s >= 0 and desk['opens'] == 1, f'owner at the desk: the ticket\'s photo, taken on the foreman\'s phone, opens at the desk (on his phone {mine}; at the desk {desk}, {s} s)')
    # set-up for later runs: the test order is taken off at the desk
    await owner.evaluate("(id) => { DB.pos = DB.pos.filter((p) => p.id !== id); save(); }", po)

# the app's clock at hm on the next day the job works (automatic clock-in watches the job's days and hours only)
SHIFTD = """([hm, j]) => { const R = window.__RD || (window.__RD = Date), s = (c) => { const p = String(c).split(':').map(Number); return 3600 * p[0] + 60 * p[1] + (p[2] || 0); };
  window.Date = R; const W = tkgWindowOf(DB.projects.find((p) => p.id === j)); let d = 0; while (d < 8 && !W.days.includes(addDays(parse(today()), d).getDay())) d++;
  const off = Math.round((s(hm) - s(appClock())) * 1000) + d * 864e5;
  function D(...a) { if (!new.target) return new R(R.now() + off).toString(); return Reflect.construct(R, a.length ? a : [R.now() + off], new.target); }
  D.prototype = R.prototype; D.now = () => R.now() + off; D.parse = R.parse; D.UTC = R.UTC; window.Date = D; return today() + ' ' + String(appClock()).slice(0, 5); }"""
GEO_E = "() => (DB.time || []).filter((t) => t.empId === 'em2' && t.date === today() && !/^(void|rejected)$/.test(t.status || '')).map((t) => ({ id: t.id, in: String(t.in || '').slice(11, 16), out: String(t.out || '').slice(11, 16), src: t.source || '', auto: !!t.auto, status: t.status }))"

async def arrive(owner, pm, foreman, crew):
    everyone = (owner, pm, foreman, crew)
    day = ''
    for pg in everyone: day = await pg.evaluate(SHIFTD, ['09:10', JOB])
    geo = await crew.evaluate("(j) => ((DB.projects.find((p) => p.id === j) || {}).project || {}).geo || null", JOB)
    step(bool(geo) and 'lat' in geo, f'crew: the job on his phone has its site location (the app\'s day for this slice: {day})')
    if not geo: return
    CLEAN = "() => { const d = today(); DB.time = (DB.time || []).filter((t) => !(t.date === d && ['em1', 'em2'].includes(t.empId))); save(); }"
    await owner.evaluate(CLEAN); await until(crew, "() => !(DB.time || []).some((t) => t.empId === 'em2' && t.date === today())", None, 30)
    far = {'latitude': geo['lat'] + 0.004, 'longitude': geo['lng'], 'accuracy': 8}          # about 440 m north
    at = {'latitude': geo['lat'] + 0.00002, 'longitude': geo['lng'], 'accuracy': 8}
    await crew.context.grant_permissions(['geolocation']); await crew.context.set_geolocation(far)
    await shut(crew); await bar(crew, 'clock'); await crew.wait_for_timeout(600)
    if not await crew.locator('[data-tkgon]').count() and await crew.locator('[data-tkgoff]').count():     # an earlier run stopped with it on
        await tap(crew, '[data-tkgoff]'); await crew.wait_for_timeout(800)
    await tap(crew, '.view.on [data-tkgon]'); await crew.wait_for_timeout(600)
    notice = await crew.evaluate("() => (document.querySelector('#mbm') || { innerText: '' }).innerText.replace(/\\s+/g, ' ').slice(0, 200)")
    await tap(crew, '#mbm #mbm-ok'); await crew.wait_for_timeout(1500)
    on = await crew.evaluate("() => { const u = currentUser(); return !!(u.geoAck && u.geoAck.at && !u.geoAck.off); }")
    step('Automatic Clock-In by Location' in notice and on, f'crew: Turn On Automatic Clock-In shows the notice, and I Agree turns it on ({notice[:60]!r})')
    s = await until(owner, "() => { const g = ((DB.users || []).find((u) => u.id === 'u_alberto') || {}).geoAck; return !!(g && g.at && !g.off && g.serverAt); }", None, 60)
    rec = await owner.evaluate("() => ((DB.users || []).find((u) => u.id === 'u_alberto') || {}).geoAck || null")
    step(s >= 0, f"owner at the desk: the office has the record that he agreed, and when, with the server's own time ({s} s; {rec})")
    await crew.wait_for_timeout(2500)
    step(not await crew.evaluate(GEO_E), f'crew: 440 metres from the site, nobody is clocked in ({await crew.evaluate(GEO_E)})')
    await crew.context.set_geolocation(at)
    s = await until(crew, "() => (DB.time || []).some((t) => t.empId === 'em2' && t.date === today() && !t.out && ('geo' === t.source || t.auto))", None, 40)
    E = await crew.evaluate(GEO_E)
    step(s >= 0 and len(E) == 1 and E[0]['in'] in ('09:10', '09:11'), f'crew: at the site, the phone clocks him in by itself at the time he arrived ({s} s; {E}; {await crew.evaluate(TOAST)!r})')
    if s < 0:
        print('  (the last reading: ' + str(await crew.evaluate("() => ({ geo: typeof clockState !== 'undefined' && clockState ? [clockState.geo, clockState.err] : null, watching: tkgWatching(DB.projects.find((p) => p.id === '" + JOB + "')), tick: clockState && clockState.geo ? tkGeoTick(clockState.geo) : 'no reading' })")) + ')', flush=True)
        return
    s = await until(foreman, "() => (DB.time || []).some((t) => t.empId === 'em2' && t.date === today() && !t.out)", None, 40)
    step(s >= 0, f'foreman: his phone has the crew member on the clock ({s} s)')
    await crew.wait_for_timeout(2500)
    await crew.reload(); await crew.wait_for_function("document.body.dataset.booted==='1'", timeout=90000); await crew.wait_for_timeout(2500)
    await crew.evaluate(SHIFTD, ['09:30', JOB])
    on = await crew.evaluate("() => { const u = currentUser(); return !!(u.geoAck && u.geoAck.at && !u.geoAck.off); }")
    E = await crew.evaluate(GEO_E)
    step(on and len(E) == 1 and not E[0]['out'], f'crew: opening the app again, automatic clock-in is still on and he is still on the clock (on: {on}; {E})')
    for pg in (owner, pm, foreman): await pg.evaluate(SHIFTD, ['09:30', JOB])
    await crew.context.set_geolocation({**at, 'latitude': at['latitude'] + 0.00001}); await crew.wait_for_timeout(2500)      # still on site at 9:30
    await crew.context.set_geolocation(far); await crew.wait_for_timeout(2500)                                               # walks away
    step(len(await crew.evaluate(GEO_E)) == 1 and not (await crew.evaluate(GEO_E))[0]['out'], 'crew: away from the site for less than three minutes, he is still on the clock')
    for pg in everyone: await pg.evaluate(SHIFTD, ['09:34', JOB])
    await crew.context.set_geolocation({**far, 'latitude': far['latitude'] + 0.00001})
    s = await until(crew, "() => (DB.time || []).some((t) => t.empId === 'em2' && t.date === today() && !!t.out)", None, 40)
    E = await crew.evaluate(GEO_E)
    step(s >= 0 and len(E) == 1 and E[0]['out'] in ('09:30', '09:31'), f'crew: four minutes away, the phone clocks him out at the time he left, not the time it noticed ({s} s; {E}; {await crew.evaluate(TOAST)!r})')
    s = await until(owner, "() => (DB.time || []).some((t) => t.empId === 'em2' && t.date === today() && /^09:1[01]$/.test(String(t.in).slice(11, 16)) && /^09:3[01]$/.test(String(t.out || '').slice(11, 16)))", None, 60)
    step(s >= 0, f'owner at the desk: the hours are there, 9:10 to 9:30, marked as clocked by location ({s} s; {await owner.evaluate(GEO_E)})')
    # set-up for later runs: the test hours come off at the desk and the crew member's clock goes back to manual
    await owner.evaluate(CLEAN)
    await shut(crew); await bar(crew, 'clock'); await crew.wait_for_timeout(500)
    if await crew.locator('.view.on [data-tkgoff]').count(): await tap(crew, '.view.on [data-tkgoff]'); await crew.wait_for_timeout(1500)
    s = await until(owner, "() => { const g = ((DB.users || []).find((u) => u.id === 'u_alberto') || {}).geoAck; return !!(g && g.off); }", None, 60)
    step(s >= 0, f'owner at the desk: when he turns it off, the office has that too ({s} s)')
    await crew.context.clear_permissions()

async def main():
    async with async_playwright() as p:
        kw = {'proxy': {'server': os.environ['HTTPS_PROXY'], 'bypass': '127.0.0.1,localhost'}} if os.environ.get('HTTPS_PROXY') else {}
        b = await p.chromium.launch(**kw)
        owner, e_owner = await person(b, 'f-owner', phone=False)
        pm, e_pm = await person(b, 'f-pm'); foreman, e_fm = await person(b, 'f-foreman'); crew, e_cr = await person(b, 'f-crew')
        on = await foreman.evaluate("(k) => !!document.querySelector('#fa-home [data-fa-thread=\"' + k + '\"]')", 'job:' + JOB)
        if not on:      # an earlier walk stopped with the two off the job: put them back, as the PM
            await W.set_crew(pm, True); await until(foreman, "(k) => !!document.querySelector('#fa-home [data-fa-thread=\"' + k + '\"]')", 'job:' + JOB)
        for name, fn in (('flag', flag), ('plan', plan), ('day', day), ('delivery', delivery), ('arrive', arrive)):
            if name not in SLICES: continue
            print(f'---- {name}', flush=True)
            try:
                await fn(owner, pm, foreman, crew)
            except Exception as e:
                step(False, f'{name}: the walk could not go on: {str(e)[:1600]}')
        for who, errs in (('owner', e_owner), ('PM', e_pm), ('foreman', e_fm), ('crew', e_cr)):
            step(not errs, f'{who}: no page errors ({errs[:3]})')
        money = [await pg.evaluate(W.MONEY) for pg in (foreman, crew)]
        step(not any(money), f'no money on either field phone after all of it ({money})')
        await b.close()
    print(f'{N[0] - len(FAILS)} of {N[0]} passed'); sys.exit(1 if FAILS else 0)

FAILS, N = W.FAILS, W.N
if __name__ == '__main__':
    asyncio.run(main())
