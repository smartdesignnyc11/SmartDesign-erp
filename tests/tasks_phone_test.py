"""The task module on the phone (CONSOLIDATION §2.3; Alan, 2026-10-21: "The task module is one of the most important and it
isn't great on mobile"). Desktop and 390px, as the owner, the PM, the coordinator, the foreman and the crew.

  list      Tasks opens on Due Soon (overdue and the next 7 days, grouped by day) and never opens empty while work is
            coming; rows are 64 to 72px with a 44px check circle and a 16px title; one header line on the phone (a
            filter chip and a search icon) and a round + New Task above the bar; nothing scrolls sideways
  one       "Due Soon" (the old "Next 7 Days"), "Today" and "Overdue" read one number: the list's chip, the rows it
            shows, tkMyCounts(), Ask, and the designer's Today
  sheet     a tap on a task opens one sheet with the keyboard down (Done, quick dates, Hand Off, the source); the same
            sheet opens from Today, the job's list, Sales, the foreman's Today's Work and a toast's Open; Edit is second
  hand      the PM hands a task to the coordinator from the sheet: it stays the PM's until she accepts, it is on her
            Today with Accept, and Accept moves the owner to her; a decline needs a reason and sends it back
  find      at 390px, after every way of making a task (the + button, a job's New Task, the quick add, Today's New ›
            Task), the new task is on the screen, its sheet opens from its row, and after a reload it is still there
  forward   Sales Tasks and the owner's and PM's My Day open Tasks with their chip; the crew's Tasks page is gone from
            their menu and its old link lands on Clock; the crew's work rows open the sheet
  proof     Done on a task the Standard needs proof for asks for the photo (the list, the sheet and the foreman's row)
  dupes     Make It a Task offers the matching decision first; adding to it makes no third copy
  scale     one priority scale: High, Medium, Low
Invented data only."""
import asyncio, json, os
from harness import async_playwright, open_app, sign_in, go, Checks, ROOT

ROW = r"""() => { const v = document.querySelector('.view.on'); const vis = e => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const F = (() => { const b = [...document.querySelectorAll('#mtabs, #tabbar')].find(vis); return b ? b.getBoundingClientRect().top : innerHeight; })();
  const rows = [...v.querySelectorAll('.tk2-row')].filter(vis).map(r => { const b = r.getBoundingClientRect(), c = r.querySelector('.tk2-check, .tk2-donemark'), cb = c ? c.getBoundingClientRect() : { width: 0, height: 0 }, t = r.querySelector('.tk2-title');
    return { key: r.dataset.tkkey, wait: !!r.querySelector('.tv-mwait'), hand: !!r.querySelector('.tk2-acts [data-tkhand]'), h: Math.round(b.height), y: Math.round(b.top), cw: Math.round(cb.width), ch: Math.round(cb.height), fs: t ? parseFloat(getComputedStyle(t).fontSize) : 0, lines: t ? Math.round(t.getBoundingClientRect().height / parseFloat(getComputedStyle(t).lineHeight)) : 0 }; });
  const small = [...v.querySelectorAll('button, a.btn, input[type=checkbox], select, summary')].filter(vis).filter(b => { const r = b.getBoundingClientRect(); return r.top < F && r.bottom > 0 && (r.height < 44 || r.width < 44) && r.width > 0; }).map(b => ((b.innerText || b.getAttribute('aria-label') || '?').replace(/\s+/g, ' ').slice(0, 20)) + ' ' + Math.round(b.getBoundingClientRect().width) + 'x' + Math.round(b.getBoundingClientRect().height));
  const chip = v.querySelector('[data-tkfilter]'), fab = document.querySelector('.view.on .tk2-fab'), fb = fab ? fab.getBoundingClientRect() : null, srch = v.querySelector('[data-tksearch]');
  return { view, t2View, tkWho, rows, small, above: rows.filter(r => r.y < F - 16).length, sw: document.documentElement.scrollWidth,
    chip: chip ? chip.innerText.replace(/\s+/g, ' ').trim() : '', chipN: chip && chip.querySelector('.n') ? +chip.querySelector('.n').textContent : null,
    fab: fb ? { w: Math.round(fb.width), h: Math.round(fb.height), right: Math.round(innerWidth - fb.right), bottom: Math.round(F - fb.bottom) } : null, search: !!srch,
    add: (() => { const a = v.querySelector('.tv-qa'); return a && vis(a) ? Math.round(a.getBoundingClientRect().height) : 0; })(),
    groups: [...v.querySelectorAll('.tk2-ghd')].filter(vis).map(h => h.childNodes[0] ? h.childNodes[0].textContent.trim() : ''), empty: (v.querySelector('.tk2-empty') || {}).textContent || '' }; }"""

SHEET = r"""() => { const m = document.getElementById('mbm'); if (!m) return null; const a = document.activeElement;
  const ctl = [...m.querySelectorAll('button, input, select')].filter(c => c.getClientRects().length).map(c => (c.innerText || c.getAttribute('aria-label') || c.placeholder || '').replace(/\s+/g, ' ').trim());
  const all = [...m.querySelectorAll('button')].map(c => (c.textContent || '').replace(/\s+/g, ' ').trim());
  return { title: (m.querySelector('.mbm-hd h3') || {}).innerText || '', key: (m.querySelector('[data-tks]') || { dataset: {} }).dataset.tks || '', ctl, all,
    primary: ((m.querySelector('#mbm-ok') || {}).innerText || '').trim(), kbd: !!(a && /^(INPUT|TEXTAREA)$/.test(a.tagName) && m.contains(a)), text: m.innerText }; }"""

CLOSE = "() => { try { mbCloseModal(); } catch (e) {} document.querySelectorAll('#mbm').forEach(e => e.remove()); }"


async def tap_row(pg, sel='.view.on .tk2-row .tk2-title', i=0):
    ok = await pg.evaluate("([s, i]) => { const e = [...document.querySelectorAll(s)].filter(x => x.getClientRects().length)[i]; if (!e) return false; e.click(); return true; }", [sel, i])
    await pg.wait_for_timeout(350)
    return await pg.evaluate(SHEET) if ok else None


async def reset(pg, uid, v='tkall'):
    await pg.evaluate(CLOSE)
    await sign_in(pg, uid)
    # This suite checks the List (rows, the day groups, the sheet from a row). Since Alan's 10-26 ask the desktop opens
    # Tasks on the Table, its columns (task_views_test checks those), so on a wide screen each person picks the List
    # here first, as a person would with the layout switch; the phone opens on the List as before.
    await pg.evaluate("() => { if (!isMobile() && tvMayUse()) { tvLayoutSet('cards'); tvLayoutFor = (currentUser() || {}).id || ''; tkMode = 'cards'; } }")
    await go(pg, v)
    await pg.wait_for_timeout(250)


async def list_checks(c, pg, label, phone):
    """the list as each office role opens it"""
    for uid in ('u_owner', 'u_alan', 'u_chen'):
        await reset(pg, uid)
        m = await pg.evaluate(ROW)
        who = f'{label} {uid}'
        # the approved Your Day mock-up (docs/mockups/today/SPEC.md, 11-03): Tasks opens on Mine › All, every open task of the person's (it opened on Due Soon before)
        c.ok(m['view'] == 'tkall' and m['t2View'] == 'all' and m['tkWho'] == 'me', f'{who}: Tasks opens on Mine, All ({m["view"]}, {m["t2View"]}, {m["tkWho"]})')
        soon = await pg.evaluate("() => tkMyCounts().week")
        mine = await pg.evaluate("() => tkMyCounts().all")
        c.ok(len(m['rows']) == mine, f'{who}: Mine lists every open task of theirs ({len(m["rows"])} rows, {mine} open)')
        c.ok(mine == 0 or len(m['rows']) > 0, f'{who}: it does not open empty while {mine} are open')
        # a row with a Waiting On chip carries it on its own line (Phone.dc.html), so it is taller by that line; on the
        # phone a title wraps to two lines rather than end in an ellipsis (capture 11-05 #8, lane T2), so a row is 64 to
        # 96px and a Waiting On row up to 124
        bad = [r for r in m['rows'] if not (64 <= r['h'] <= ((124 if r['wait'] else 96) if phone else (100 if r['wait'] else 72)))]
        c.ok(m['rows'] and not bad, f'{who}: every row is 64 to 96px tall on the phone (72 on the desktop), a Waiting On row up to 124 (100) ({bad[:3] or [r["h"] for r in m["rows"][:6]]})')
        c.ok(all(r['cw'] >= 44 and r['ch'] >= 44 for r in m['rows']), f'{who}: the check circle is at least 44px ({[(r["cw"], r["ch"]) for r in m["rows"][:3]]})')
        c.ok(all(r['fs'] >= 16 and r['lines'] <= 2 for r in m['rows']), f'{who}: titles are 16px on at most two lines ({[(r["fs"], r["lines"]) for r in m["rows"][:3]]})')
        c.ok(m['sw'] <= (390 if phone else 1440), f'{who}: nothing scrolls sideways ({m["sw"]})')
        if phone:
            c.ok(not m['small'], f'{who}: every target on the first screen is at least 44px ({m["small"][:4]})')
            # the approved Your Day mock-up (docs/mockups/today/SPEC.md, 11-03): Tasks opens on Mine › All, every open task of the person's
            c.ok(m['chip'].startswith('Mine · All') and m['search'], f'{who}: one header line, a filter chip and a search icon ("{m["chip"]}", search {m["search"]})')
            # one add (Alan, 2026-10-24, Phone.dc.html): the add line under the chips, no floating button
            c.ok(not m['fab'] or m['fab']['w'] == 0, f'{who}: no floating + ({m["fab"]})')
            c.ok(m['add'] >= 44, f'{who}: the add line is there, 44px ({m["add"]})')
            # the number sits on the Mine chip of the bar (the Your Day mock-up's chips: Mine, Waiting On, Team); it is the rows Mine shows
            mn = await pg.evaluate("() => { const b = document.querySelector('.view.on [data-ydchip=\"b:open\"] .n'); return b ? +b.textContent : null; }")
            c.ok(mn == mine == len(m['rows']), f'{who}: the Mine chip reads the rows it shows ({mn} vs {mine}, {len(m["rows"])} rows)')
            if m['rows']:
                c.ok(m['above'] >= min(3, len(m['rows'])), f'{who}: at least three rows above the fold ({m["above"]})')
        else:
            # on Tasks the saved tab My Week carries the Due Soon number (one filter row, 2026-10-24); a field
            # screen keeps the Due Soon chip
            # the approved Your Day mock-up (docs/mockups/today/SPEC.md, 11-03): Tasks opens on Mine › All, every open task of the person's: the saved tab Mine carries its number, the rows it shows
            n = await pg.evaluate("() => { const b = document.querySelector('.view.on [data-tvview=\"b:open\"] .n') || document.querySelector('.view.on [data-ydchip=\"b:open\"] .n'); return b ? +b.textContent : 0; }")
            c.ok(n == mine, f'{who}: the Mine number on the wide screen reads the same ({n} vs {mine})')
        day = lambda g: g in ('Overdue', 'Late', 'Today', 'Tomorrow', 'No Date', 'Later On', 'Further Out') or g.count(',') == 1
        c.ok(mine == 0 or (m['groups'] and all(day(g) for g in m['groups'])), f'{who}: grouped by day ({m["groups"][:4]})')
        # one number: Today, Overdue and Due Soon, the list against the counts and Ask
        for v in ('today', 'overdue', 'week'):
            await pg.evaluate("v => { t2View = v; renderTkAll(); }", v)
            n = len((await pg.evaluate(ROW))['rows'])
            want = await pg.evaluate("v => tkMyCounts()[v]", v)
            c.ok(n == want, f'{who}: {v} shows {n} rows and counts {want}')
        a = await pg.evaluate("async () => { let r = paAsk('how many of my tasks are due soon'); if (r && r.then) r = await r; return (r && r.headline) || ''; }")
        n_ask = int(a.split()[0]) if a and a.split()[0].isdigit() else (0 if a.startswith('Nothing') else -1)
        c.ok(n_ask == soon, f'{who}: Ask gives the same Due Soon number ({n_ask} vs {soon}: "{a[:90]}")')
        a = await pg.evaluate("async () => { let r = paAsk('which of my tasks are overdue'); if (r && r.then) r = await r; return (r && r.headline) || ''; }")
        od = await pg.evaluate("() => tkMyCounts().overdue")
        n_ask = int(a.split()[0]) if a and a.split()[0].isdigit() else (0 if a.startswith('Nothing') else -1)
        c.ok(n_ask == od, f'{who}: Ask gives the same Overdue number ({n_ask} vs {od}: "{a[:90]}")')
        await pg.evaluate("() => { t2View = 'week'; renderTkAll(); }")
        # a tap opens the sheet, keyboard down, with Done, the dates and Hand Off
        sh = await tap_row(pg)
        c.ok(sh and sh['key'], f'{who}: a tap on a row opens the task sheet ({(sh or {}).get("title")})')
        if sh:
            c.ok(not sh['kbd'], f'{who}: the keyboard stays down')
            # Hand Off: the panel's footer on a wide screen; on the phone the row's swipe (PhoneSheet.dc.html's footer is photo,
            # note and the next step) and the sheet's More
            c.ok(any(x == 'Hand Off' or x.startswith('Hand Off') for x in (sh['all'] if phone else sh['ctl'])) and (not phone or all(r['hand'] for r in m['rows'])), f'{who}: Hand Off is one move away ({sh["ctl"][:8]})')
            # PM review 11-05 #6 (lane T2): on the phone the sheet leads with Due, Owner and Remind, and the Due row opens the
            # quick dates (the four Move the Date buttons were a second way to set it); the wide screen keeps its buttons
            # (chief of staff 11-06: the Due row is proven to open them, not only to be there)
            if phone:
                qd = await pg.evaluate("""() => { const d = document.querySelector('#mbm [data-tvsf="due"]'); if (!d) return null; d.click();
                  const p = document.getElementById('tv-pop'); const L = p ? [...p.querySelectorAll('button')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()) : [];
                  try { tvPopClose(); } catch (e) {} return L; }""")
                c.ok(qd and any(x.startswith(('Today', 'Tomorrow')) for x in qd), f'{who}: the Due row opens the quick dates ({(qd or [])[:5]})')
            else:
                c.ok(any(x.startswith(('Today', 'Tomorrow')) for x in sh['ctl']), f'{who}: the sheet has quick dates ({sh["ctl"][:6]})')
            c.ok(sh['primary'] in ('Mark Done', 'Accept') or 'Mark Done' in sh['all'], f'{who}: Done is the blue button or in the sheet (blue: {sh["primary"]})')
            # the capture of every task screen (11-05 #6, lane T2): every task opens this one sheet, so a task's old Edit form
            # is no way in; a schedule line keeps Edit Schedule. Edit is never blue
            c.ok(sh['primary'] not in ('Edit', 'Edit Schedule') and not ('Edit' in sh['all'] and sh['key'].split(':')[0] in ('action', 'firm', 'hub')), f'{who}: no old Edit form for a task, and Edit is never blue ({sh["primary"]})')
        await pg.evaluate(CLOSE)


async def handoff(c, pg, label):
    """PM to coordinator: the sheet's person picker, her Today with Accept, Accept moves the owner"""
    await reset(pg, 'u_alan')
    key = await pg.evaluate("""() => { const m = crCreateTask({ title: 'Hand-off check: confirm the tile ETA with Nemo', for: 'p:p121', assignee: tkMe(), due: addWork(today(), 2) });
      save(); return `${m.kind}:${m.id}:${m.projectId || ''}`; }""")
    await pg.evaluate("k => tkSheet(k)", key)
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.querySelector('#mbm [data-tkshandopen]').click()")
    await pg.wait_for_timeout(150)
    # the people sheet (taskfix #3): a tap picks her, the note is optional, one button hands it off
    sent = await pg.evaluate("""() => { const b = [...document.querySelectorAll('#mbm [data-tkhto]')].find(b => /^Chen/.test(b.dataset.tkhto)); if (!b) return false; b.click();
      document.querySelector('#mbm [data-tkhnote]').value = 'Nemo owes us the date'; const ok = document.querySelector('#mbm #mbm-ok'); if (ok.textContent.trim() !== 'Hand Off to Chen') return false; ok.click(); return true; }""")
    await pg.wait_for_timeout(300)
    st = await pg.evaluate("k => { const x = tkAll().find(t => t.key === k); return x ? { owner: x.owner, offered: x.offeredTo, state: (x.handoff || {}).state, log: ((tdyRec(x.row) || {}).handoffs || []).length } : null; }", key)
    c.ok(sent and st and st['state'] == 'offered' and st['offered'].startswith('Chen') and st['owner'].startswith('Alan'), f'{label}: the PM offered it to Chen and still owns it ({st})')
    toast = await pg.evaluate("() => (document.getElementById('toast') || {}).innerText || ''")
    c.ok('Chen' in toast and 'Open' in toast, f'{label}: the hand-off toasts with Open ("{toast[:80]}")')
    mine = await pg.evaluate("k => openTasks('me').some(x => t2Key(x) === k)", key)
    c.ok(mine, f'{label}: until she accepts it stays on the PM\'s Mine')
    # her Today: on All with Accept, and the Tasks filter's offer line above her own rows (offered is not hers until she
    # accepts, so it is not in her Tasks number: taskfix #1)
    await reset(pg, 'u_chen', 'home')
    r = await pg.evaluate("""k => { tdyTabSet('all'); render(); const id = k; const cards = [...document.querySelectorAll('.view.on .td-do .td-card')].filter(e => e.getClientRects().length);
      const A = tdyModel().all, i = A.findIndex(it => it.kind === 'tdyTask' && it.id === id), shown = cards.some(e => e.dataset.id === id); const all = i >= 0 ? { i, of: A.length, shown } : null;
      const card = all && all.shown ? [...document.querySelectorAll('.view.on .td-do .td-card')].find(e => e.dataset.id === id) : null, verb = card ? card.querySelector('[data-tdverb]').innerText.trim() : (i >= 0 ? tdCard(A[i]).verb : '');
      const row = td2Model().rows.find(x => x.it.kind === 'tdyTask' && x.it.id === id);
      return { all, verb, now: row ? row.sec : null, why: row ? row.meta : '' }; }""", key)
    # the approved Today mockup (2026-10-25) has no Tasks chip: an offer is owed an answer today, so it is a Now row
    # with Accept (the Tasks page keeps its offer line, below)
    c.ok(r['verb'] == 'Accept' and r['now'] == 'now' and 'offered' in r['why'], f'{label}: it is on Chen\'s Today with Accept, in Now ({r})')
    # its place in All is Today's order (the Coming Up lane's); the Tasks filter and the list's offer line always show it
    c.ok(r['all'] is not None, f'{label}: and in her Today, All ({r["all"]})')
    off = await pg.evaluate("() => { view = 'tkall'; render(); const b = document.querySelector('.view.on [data-tkoffer]'); return b ? b.innerText.replace(/\\s+/g, ' ') : ''; }")
    c.ok('offered' in off.lower(), f'{label}: her Tasks shows it offered to her ("{off[:80]}")')
    # Accept from the sheet moves the owner
    await pg.evaluate("k => tkSheet(k)", key)
    await pg.wait_for_timeout(250)
    sh = await pg.evaluate(SHEET)
    c.ok(sh and sh['primary'] == 'Accept' and 'Decline' in sh['ctl'], f'{label}: her sheet says Accept, with Decline beside it ({sh and sh["primary"]})')
    await pg.evaluate("() => document.querySelector('#mbm #mbm-ok').click()")
    await pg.wait_for_timeout(300)
    st = await pg.evaluate("k => { const x = tkAll().find(t => t.key === k); return x ? { owner: x.owner, state: (x.handoff || {}).state, mine: openTasks('me').some(y => t2Key(y) === k) } : null; }", key)
    c.ok(st and st['owner'].startswith('Chen') and st['state'] == 'accepted' and st['mine'], f'{label}: Accept makes it hers ({st})')
    # a decline needs a reason and goes back
    key2 = await pg.evaluate("""() => { signIn('u_alan'); const m = crCreateTask({ title: 'Hand-off check two: order the access panels', for: 'p:p121', assignee: tkMe(), due: addWork(today(), 3) });
      const x = tkItems().find(y => y.id === m.id); tdyHandOff(x, 'Chen Biron', ''); signIn('u_chen'); render(); return `${m.kind}:${m.id}:${m.projectId || ''}`; }""")
    await pg.evaluate("k => tkSheet(k)", key2)
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => document.querySelector('#mbm [data-tksdecline]').click()")
    still = await pg.evaluate("k => (tkAll().find(t => t.key === k).handoff || {}).state", key2)
    c.ok(still == 'offered', f'{label}: Decline with no reason is refused ({still})')
    await pg.evaluate("() => { document.querySelector('#mbm [data-tksreason]').value = 'Not mine: the PM orders access panels'; document.querySelector('#mbm [data-tksdecline]').click(); }")
    await pg.wait_for_timeout(200)
    st = await pg.evaluate("k => { const x = tkAll().find(t => t.key === k); return { state: (x.handoff || {}).state, owner: x.owner }; }", key2)
    c.ok(st['state'] == 'declined' and st['owner'].startswith('Alan'), f'{label}: Decline with a reason sends it back ({st})')
    await pg.evaluate(CLOSE)


async def find_again(c, pg, label):
    """at 390px: every way of making a task leaves it on the screen, its sheet opens from its row, and a reload keeps it"""
    made = []
    for uid in ('u_owner', 'u_alan', 'u_chen'):
        ways = [('the + button', "() => { view = 'tkall'; render(); document.querySelector('.view.on #tk-new').click(); }"),
                ("Today's New › Task", "() => { view = 'home'; render(); CR_NEW.flatMap(g => g[1]).find(x => x[0] === 'task')[2](); }")]
        if uid != 'u_chen':
            ways.append(("a job's New Task", "() => { setCurrent('p121'); view = 'tasks'; render(); document.querySelector('.view.on #tk-new').click(); }"))
        for i, (how, js) in enumerate(ways):
            title = f'Find again {uid[2:]} {i} {label}'
            await reset(pg, uid, 'home')
            await pg.evaluate(js)
            await pg.wait_for_timeout(300)
            ok = await pg.evaluate("t => { const i = document.querySelector('#mbm [data-f=\"title\"]'); if (!i) return false; i.value = t; i.dispatchEvent(new Event('input', { bubbles: true })); document.querySelector('#mbm #mbm-ok').click(); return true; }", title)
            await pg.wait_for_timeout(500)
            seen = await pg.evaluate("""t => { const r = [...document.querySelectorAll('.view.on .tk2-row')].find(e => e.innerText.includes(t)); if (!r) return { vis: false, view };
              const b = r.getBoundingClientRect(); return { vis: b.bottom > 0 && b.top < innerHeight, flash: r.classList.contains('tk-flash'), view, key: r.dataset.tkkey }; }""", title)
            c.ok(ok and seen['vis'], f'{label} {uid} {how}: the new task is on the screen right after saving ({seen})')
            if seen.get('key'):
                await pg.evaluate("t => { const r = [...document.querySelectorAll('.view.on .tk2-row')].find(e => e.innerText.includes(t)); r.querySelector('.tk2-title').click(); }", title)
                await pg.wait_for_timeout(300)
                sh = await pg.evaluate(SHEET)
                c.ok(sh and sh['key'] == seen['key'], f'{label} {uid} {how}: its row opens its sheet')
                await pg.evaluate(CLOSE)
            made.append((uid, how, title))
    await pg.evaluate("async () => { await saveNow(); }")
    await pg.reload()
    await pg.wait_for_function("document.body.dataset.booted==='1'", timeout=60000)
    for uid, how, title in made:
        await sign_in(pg, uid)
        r = await pg.evaluate("""t => { view = 'tkall'; tkWho = 'me'; tkProject = ''; t2View = 'all'; render(); const x = openTasks('me').find(y => y.title === t);
          return { mine: !!x, listed: [...document.querySelectorAll('.view.on .tk2-row')].some(e => e.innerText.includes(t)) }; }""", title)
        c.ok(r['mine'] and r['listed'], f'{label} {uid} {how}: after a reload it is on Tasks, Mine ({r})')


async def places(c, pg, label, phone):
    """the same sheet from Today, the job, Sales, the foreman and a toast; the forwards; the crew"""
    # Today: a tap on a task card's words opens the sheet
    await reset(pg, 'u_alan', 'home')
    # (the approved Today mockup: All opened in full; on the phone a tap on the row's words opens it, on the desktop a
    # tap selects the row into its panel and its title opens it)
    # the Your Day mock-up (11-03): Today's chips are Today, Approvals and Coming Up (no All); a task due later this week
    # is under Coming Up, so the card is tapped where it is
    await pg.evaluate("() => { tdyTabSet('today'); tdyAllOpen = true; render(); if (!document.querySelector('.view.on .td-card[data-kind=\"tdyTask\"]')) { tdyTabSet('coming'); tdyAllOpen = true; render(); } }")
    sh = await tap_row(pg, '.view.on .td-do .td-card[data-kind="tdyTask"] ' + ('.td2-meta' if phone else '[data-tdrec]'))
    c.ok(sh and sh['key'], f'{label}: a tap on a Today task card opens the task sheet ({(sh or {}).get("title")})')
    await pg.evaluate(CLOSE)
    if phone:
        await pg.evaluate("() => { tdyAllOpen = false; render(); }")
        t = await pg.evaluate("() => [...document.querySelectorAll('.view.on .td-tabs button')].filter(b => b.getClientRects().length).map(b => Math.round(b.getBoundingClientRect().height))")
        c.ok(t and min(t) >= 44, f'{label}: Today\'s filter chips are 44px tall ({t})')
    # the job's list is the same list with the job chip
    await pg.evaluate("() => { setCurrent('p121'); view = 'tasks'; render(); }")
    await pg.wait_for_timeout(200)
    m = await pg.evaluate(ROW)
    c.ok(m['rows'] and m['t2View'] == 'week', f'{label}: Projects › Tasks is the list with the job chip, on Due Soon ({m["t2View"]}, {len(m["rows"])} rows, "{m["chip"]}")')
    sh = await tap_row(pg)
    c.ok(sh and sh['key'], f'{label}: and its rows open the same sheet')
    await pg.evaluate(CLOSE)
    # Sales Tasks and My Day forward to Tasks with their chip
    await reset(pg, 'u_owner', 'hbtasks')
    s = await pg.evaluate("() => ({ view, tkProject, sales: [...document.querySelectorAll('.view.on .tk2-row')].length, allSales: tkItems().filter(x => !x.done && (x.kind === 'hub' || x.kind === 'lead')).length })")
    c.ok(s['view'] == 'tkall' and s['tkProject'] == '__sales' and s['sales'] > 0, f'{label}: Sales Tasks opens Tasks with the Sales chip ({s})')
    await reset(pg, 'u_owner', 'sday')
    s = await pg.evaluate("() => ({ view, tkWho, menu: JSON.stringify(typeof mnMap === 'function' ? mnMap() : {}).includes('\"sday') })")
    c.ok(s['view'] == 'tkall' and s['tkWho'] == 'me', f'{label}: the owner\'s My Day opens Tasks, Mine ({s})')
    for uid in ('u_owner', 'u_alan', 'u_chen'):
        rv = await pg.evaluate("u => { signIn(u); return (ROLE_VIEWS[role()] || []).filter(v => ['hbtasks', 'sday'].includes(v)); }", uid)
        c.ok(not rv, f'{label} {uid}: Sales Tasks and My Day are no longer pages of their own ({rv})')
    # the designer keeps My Day as her Today, and its card is her Due Soon from the one list
    await reset(pg, 'u_sarah', 'sday')
    d = await pg.evaluate("() => { const c = document.querySelector('.view.on .tk2-host'); return c ? { n: +((c.querySelector('.tk2-hd .n') || {}).textContent || -1), rows: c.querySelectorAll('.tk2-row').length, want: tkMyCounts().week, view } : { view }; }")
    c.ok(d.get('n') == d.get('want') and d.get('rows') == min(6, d.get('want', 0)), f'{label}: the designer\'s Today reads her Due Soon, the same number ({d})')
    if d.get('rows'):
        sh = await tap_row(pg)
        c.ok(sh and sh['key'], f'{label}: and its rows open the sheet')
        await pg.evaluate(CLOSE)
    # the foreman: a tap on Today's Work opens the schedule line's card, Edit Schedule second
    await reset(pg, 'u_angel', 'ftoday')
    sh = await tap_row(pg, '.view.on .f-row:has([data-fdone]) .grow > b')
    c.ok(sh and sh['key'].startswith('sched:') and 'Edit Schedule' in sh['ctl'] and sh['primary'] in ('Start It', 'Update Progress', 'Mark Done'), f'{label}: the foreman\'s work row opens its card, Edit Schedule second ({sh and (sh["key"], sh["primary"])})')
    await pg.evaluate(CLOSE)
    if phone:
        # the tasks put on the foreman are drawn as the one task row (.tkr-row, src/taskfield.js), where they were
        # .f-row: they are work he acts on from the first screen, so they count
        m = await pg.evaluate("() => { const bar = [...document.querySelectorAll('#mtabs, #tabbar')].find(e => e.getClientRects().length); const F = bar ? bar.getBoundingClientRect().top : innerHeight; return [...document.querySelectorAll('.view.on .f-row, .view.on .td-card, .view.on .tkr-row')].filter(e => e.getClientRects().length && e.getBoundingClientRect().top < F - 16).length; }")
        c.ok(m >= 3, f'{label}: the foreman\'s first screen holds three work rows or more ({m})')
    # the crew: no Tasks page; the old link lands on Clock; their work rows open the sheet
    await reset(pg, 'u_alberto', 'tasks')
    s = await pg.evaluate("() => ({ view, may: (ROLE_VIEWS.crew || []).includes('tasks'), menu: (MENU.crew.rest || []).some(x => x[0] === 'tasks') })")
    c.ok(s['view'] == 'time' and not s['may'] and not s['menu'], f'{label}: the crew\'s Tasks link lands on Clock and the page has left their menu ({s})')
    if phone:   # the crew run their day on the phone; Clock's desktop layout is a table of hours
        sh = await tap_row(pg, '.view.on .f-row:has([data-fdone]) .grow > b, .view.on .fm-row:has([data-fm-done]) b')
        c.ok(sh and sh['key'].startswith('sched:'), f'{label}: the crew\'s work rows open the same card ({sh and sh["key"]})')
        await pg.evaluate(CLOSE)
    # a toast's Open lands on the task and opens its sheet
    await reset(pg, 'u_alan')
    k = await pg.evaluate("() => { const m = crCreateTask({ title: 'Toast check: walk the parlor with Angel', for: 'me', assignee: tkMe(), due: today() }); save(); crOpenTask(m); return `${m.kind}:${m.id}:`; }")
    await pg.wait_for_timeout(400)
    sh = await pg.evaluate(SHEET)
    c.ok(sh and sh['key'] == k and await pg.evaluate("() => view") == 'tkall', f'{label}: a toast\'s Open lands on Tasks with the task\'s sheet ({sh and sh["key"]})')
    await pg.evaluate(CLOSE)


async def proof_dupes_scale(c, pg, label):
    await reset(pg, 'u_alan')
    # a task the Standard needs proof for: Done asks for the photo
    k = await pg.evaluate("() => { const m = crCreateTask({ title: 'Close the garden bath walls (drywall)', for: 'p:p121', assignee: tkMe(), due: today() }); save(); render(); return `${m.kind}:${m.id}:${m.projectId}`; }")
    await pg.evaluate("k => tkCheckDone(k)", k)
    await pg.wait_for_timeout(300)
    r = await pg.evaluate("k => ({ open: !tkItems().find(x => t2Key(x) === k).done, sheet: ((document.querySelector('#mbm .mbm-hd h3') || {}).innerText || '') })", k)
    c.ok(r['open'] and r['sheet'].startswith('Proof Needed'), f'{label}: Done on a wall about to close asks for the photo first ({r})')
    await pg.evaluate(CLOSE)
    # Make It a Task offers the matching decision first; adding to it makes no third copy
    before = await pg.evaluate("() => openTasks('all').length")
    await pg.evaluate("() => newTaskDialog({ title: 'Laundry layout: new washer/dryer sizes', projectId: 'p121', notes: 'Sarah Klein asked about the stacked units', source: { label: 'a message from Sarah Klein' } })")
    await pg.wait_for_timeout(250)
    d = await pg.evaluate("() => ({ title: ((document.querySelector('#mbm .mbm-hd h3') || {}).innerText || ''), n: document.querySelectorAll('#mbm [data-tkdupi]').length, first: ((document.querySelector('#mbm [data-tkdupi]') || {}).innerText || '').replace(/\\s+/g, ' '), dec: [...document.querySelectorAll('#mbm [data-tkdupi]')].findIndex(b => / · decision/.test(b.innerText)) })")
    c.ok(d['title'] == 'This May Already Be There' and d['dec'] >= 0, f'{label}: Make It a Task offers the open decision (and the matching task) before a new one ({d})')
    if d['dec'] >= 0:
        await pg.evaluate("i => document.querySelectorAll('#mbm [data-tkdupi]')[i].click()", d['dec'])
        await pg.wait_for_timeout(250)
        after = await pg.evaluate("() => openTasks('all').length")
        note = await pg.evaluate("() => { const p = DB.projects.find(p => p.id === 'p121'); const d = p.decisions.find(d => /laundry/i.test(d.name)); return d ? (d.notes || '') : ''; }")
        c.ok(after == before and 'stacked units' in note, f'{label}: adding to it makes no new task and keeps the words on the decision ({before} -> {after})')
    await pg.evaluate(CLOSE)
    # one priority scale
    pr = await pg.evaluate("""() => { const a = crCreateTask({ title: 'Priority scale check', for: 'me', assignee: tkMe() }).rec; asTaskDialog(a.id);
      const s = document.querySelector('#mbm [data-f="pri3"]'); const o = s ? [...s.options].map(o => o.textContent) : []; mbCloseModal(); return o; }""")
    c.ok(bool(pr) and all(x.split(' ')[0] in ('High', 'Medium', 'Low') for x in pr), f'{label}: one priority scale, High, Medium, Low ({pr})')


PROWS = r"""() => [...document.querySelectorAll('.view.on .tk2-row[data-tkkey]')].filter(r => r.getClientRects().length).map(r => { const R = tkResolve(r.dataset.tkkey), a = (R && R.rec) || {}, x = R ? R.x : {};
  const p = String(a.pri3 || x.pri3 || '').toUpperCase(), pri = /^P[123]$/.test(p) ? +p[1] : ({ high: 1, med: 2, low: 3 }[a.priority || x.priority] || 0);
  const I = tvInfo(x), g = r.closest('.tk2-group, .tv-grp');
  return { key: r.dataset.tkkey, pri, due: x.due || '', sub: ((r.querySelector('.tk2-sub') || {}).innerText || '').replace(/\s+/g, ' ').trim(), when: t2When(x).label, pname: I.pname, owner: tkFirst(I.owner),
    g: g ? ((g.querySelector('.tk2-ghd, .tv-gn') || {}).textContent || '').trim() : '' }; })"""


async def phone_sort(c, pg, label):
    """Alan, 10-26: the phone keeps its one-column list; its Filter sheet sorts by the table's fields, and each row's
    second line shows the person's two chosen fields (Due and Project unless they pick others)"""
    os.makedirs(os.path.join(ROOT, 'review', 'taskviews'), exist_ok=True)
    await reset(pg, 'u_chen')
    await pg.evaluate("() => { tkWho = 'all'; t2View = 'all'; renderTkAll(); window.scrollTo(0, 0); }"); await pg.wait_for_timeout(300)
    R = await pg.evaluate(PROWS)
    two = [r for r in R if r['sub'] and r['pname'] and r['when']]
    c.ok(two and all(r['sub'].find(r['when']) >= 0 and r['sub'].find(r['when']) < r['sub'].rfind(r['pname']) for r in two[:10]), f'{label}: each row\'s second line reads its Due, then its Project ({[r["sub"] for r in two[:3]]})')
    await pg.evaluate("() => tkFilterSheet()"); await pg.wait_for_timeout(300)
    sh = await pg.evaluate("""() => { const m = document.getElementById('mbm'); return m ? { h: [...m.querySelectorAll('.tkf-h')].map(h => h.textContent.trim()), sort: [...m.querySelectorAll('[data-tkfsort]')].map(b => b.dataset.tkfsort),
      dir: [...m.querySelectorAll('[data-tkfdir]')].map(b => b.dataset.tkfdir), row: [...m.querySelectorAll('select[data-tkfrow]')].map(s => s.value), sw: document.documentElement.scrollWidth } : null; }""")
    c.ok(sh and 'Sort By' in sh['h'] and {'due', 'priority', 'ref', 'project', 'owner', 'status'} <= set(sh['sort']) and sh['dir'] == ['asc', 'desc'], f'{label}: the Filter sheet has Sort By, with the table\'s fields and both directions ({sh})')
    c.ok(sh and sh['row'] == ['due', 'project'], f'{label}: the second line\'s two fields default to Due and Project ({sh and sh["row"]})')
    await pg.screenshot(path=os.path.join(ROOT, 'review', 'taskviews', 'ph_sortby.png'))
    await pg.evaluate("() => document.querySelector('#mbm [data-tkfsort=\"priority\"]').click()"); await pg.wait_for_timeout(350)
    R = await pg.evaluate(PROWS)
    G = {}
    for r in R: G.setdefault(r['g'], []).append(r['pri'])
    asc = lambda v: [x for x in v if x] == sorted(x for x in v if x) and v[len([x for x in v if x]):] == [0] * v.count(0)
    c.ok(R and all(asc(v) for v in G.values()), f'{label}: Sort By Priority lists P1 to P3 then none, inside each group ({[(g, v[:6]) for g, v in list(G.items())[:3]]})')
    await pg.evaluate("() => tkFilterSheet()"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.querySelector('#mbm [data-tkfdir=\"desc\"]').click()"); await pg.wait_for_timeout(350)
    R = await pg.evaluate(PROWS)
    G = {}
    for r in R: G.setdefault(r['g'], []).append(r['pri'])
    desc = lambda v: [x for x in v if x] == sorted((x for x in v if x), reverse=True) and v[len([x for x in v if x]):] == [0] * v.count(0)
    c.ok(R and all(desc(v) for v in G.values()) and await pg.evaluate("() => tvSorts()[0].dir") == 'desc', f'{label}: Descending turns it round, none still last ({[(g, v[:6]) for g, v in list(G.items())[:3]]})')
    sw = await pg.evaluate("() => document.documentElement.scrollWidth")
    c.ok(sw <= 390, f'{label}: the sorted list never scrolls sideways ({sw})')
    await pg.screenshot(path=os.path.join(ROOT, 'review', 'taskviews', 'ph_sorted_priority.png'))
    # the second line's fields: Priority and Owner instead
    await pg.evaluate("() => tkFilterSheet()"); await pg.wait_for_timeout(250)
    await pg.select_option('#mbm select[data-tkfrow="0"]', 'priority'); await pg.wait_for_timeout(200)
    await pg.select_option('#mbm select[data-tkfrow="1"]', 'owner'); await pg.wait_for_timeout(300)
    await pg.evaluate(CLOSE); await pg.evaluate("() => renderTkAll()"); await pg.wait_for_timeout(250)
    R = await pg.evaluate(PROWS)
    pr = [r for r in R if r['pri'] and r['owner']]
    c.ok(pr and all(f"P{r['pri']}" in r['sub'] and r['owner'] in r['sub'] and r['pname'] not in r['sub'] for r in pr[:8]), f'{label}: the second line now reads Priority and Owner ({[r["sub"] for r in pr[:3]]})')
    c.ok(await pg.evaluate("() => JSON.stringify(tvPrefs().phoneRow)") == '["priority","owner"]', f'{label}: the choice is the person\'s own setting')
    # back to the list's own order and the standard line
    await pg.evaluate("() => { delete tvT().sort; delete tvPrefs().phoneRow; save(); renderTkAll(); }")
    await pg.evaluate(CLOSE)


async def shots(pg, label):
    """review/tasks/: the list, a sheet, Today and the job's list as the PM, the foreman's Today (never git-added)"""
    d = os.path.join(ROOT, 'review', 'tasks')
    os.makedirs(d, exist_ok=True)
    for uid, v, js, name in [('u_alan', 'tkall', '', 'pm_tasks'), ('u_alan', 'tkall', "() => { const r = document.querySelector('.view.on .tk2-row .tk2-title'); r && r.click(); }", 'pm_sheet'),
                             ('u_alan', 'home', "() => { tdyTabSet('tasks'); render(); }", 'pm_today_tasks'), ('u_alan', 'tasks', "() => { setCurrent('p121'); view = 'tasks'; render(); }", 'pm_job_tasks'),
                             ('u_owner', 'tkall', "() => { tkWho = 'team'; t2Group = null; renderTkAll(); }", 'owner_team'), ('u_angel', 'ftoday', '', 'foreman_today'), ('u_sarah', 'sday', '', 'designer_today')]:
        await reset(pg, uid, v)
        if js: await pg.evaluate(js); await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(d, f'{label}_{name}.png'))
    await pg.evaluate(CLOSE)


async def main():
    c = Checks()
    async with async_playwright() as p:
        for phone in (True, False):
            label = 'phone' if phone else 'desktop'
            b, pg, errs = await open_app(p, phone=phone)
            await list_checks(c, pg, label, phone)
            await places(c, pg, label, phone)
            if phone:
                await handoff(c, pg, label)
                await proof_dupes_scale(c, pg, label)
                await find_again(c, pg, label)
                await phone_sort(c, pg, label)
            await shots(pg, label)
            c.ok(not errs, f'{label}: no page errors {errs[:3]}')
            await b.close()
    return c.done()


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
