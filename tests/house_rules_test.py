"""The rules Alan set live in one register (src/houserules.js), and the app and the brain read it.

What was wrong (Alan, 12-27: "Make sure you hard code any hard values and rules we set ... We want everything we decide
to live in one place and function as one."): the numbers were fixed as constants spread over the field files, and the
rules decided and not built lived only in the repository's documents, where the brain cannot read them.

Checks:
  - the register is sound: ids unique, every row has a sentence and a state, a rule with Alan's words keeps them;
  - a rule marked enforced names the file that does it and a suite that exists;
  - the code reads its values from the register: no second copy of the number in the files that use it, and the
    constant the code runs on equals the register's value;
  - the page shows it (The SmartDesign Standard, Rules We Set) with one number per state that equals its rows, on the
    desk and at 390 px with no sideways scroll;
  - the brain reads it: the Standard's own table carries one row per rule, findable by its words.

    python3 build.py && cd tests && ./slot.sh python3 house_rules_test.py
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
src = lambda f: open(os.path.join(ROOT, 'src', f), encoding='utf-8').read()
FAILS, N = [], [0]
def step(ok, msg):
    N[0] += 1; print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

# a second copy of a registered value in the file that uses it: the old literal definitions
OLD = {
    'fieldclock.js': [r'TKG_AWAY_MIN = \d', r'TKG_LINE_M = [\d.]+,', r'TKG_LUNCH_MIN = \d', r'TKG_BREAK_MIN = \d', r'TKG_PAST_FREE_MIN = \d', r'TKG_BREAK_PAID = \d', r'"owner" === r \? 2 : 1'],
    'fieldday.js': [r'FD_MAX_FOLLOW = \d'],
    'fieldchat.js': [r'FC_EVERYONE_ROLES = \[', r'FC_READ_ROLES = \['],
    'fieldproject.js': [r'FP_SCHED_ROLES = \[', r'"Spec Sheets"', r'within one hour", to: "pm", hrs: \d'],
    'fieldrfi.js': [r'FRQ_ROLES = \['],
}
LIVE = """() => ({
  n: HOUSE_RULES.length,
  ids: HOUSE_RULES.map((r) => r.id),
  bad: HOUSE_RULES.filter((r) => !r.rule || !HR_STATE[r.state] || !r.area || /!/.test(r.rule)).map((r) => r.id),
  enforced: HOUSE_RULES.filter((r) => 'enforced' === r.state).map((r) => ({ id: r.id, where: r.where, check: r.check })),
  loose: HOUSE_RULES.filter((r) => !['enforced', 'partial'].includes(r.state) && (r.where || r.check)).map((r) => r.id),
  nogap: HOUSE_RULES.filter((r) => 'partial' === r.state && !r.gap).map((r) => r.id),
  unverified: HOUSE_RULES.filter((r) => 'logged' === r.state).map((r) => r.id),
  counts: { enforced: hrCount('enforced'), partial: hrCount('partial'), logged: hrCount('logged'), decided: hrCount('decided') },
  code: {
    away: [TKG_AWAY_MIN, HR('clock.awayMin')], line: [TKG_LINE_M, 22.86], lunch: [TKG_LUNCH_MIN, HR('clock.lunchMin')],
    brk: [TKG_BREAK_MIN, HR('clock.breakMin')], paid: [TKG_BREAK_PAID, HR('clock.breaksPaid')], past: [TKG_PAST_FREE_MIN, HR('clock.pastCloseFreeMin')],
    follow: [FD_MAX_FOLLOW, HR('day.follow')], every: [FC_EVERYONE_ROLES.join(), HR('chat.everyone').join()], read: [FC_READ_ROLES.join(), HR('chat.readRoles').join()],
    sched: [FP_SCHED_ROLES.join(), HR('sched.roles').join()], folders: [FP_FOLDERS.map((x) => x[1]).join(), HR('plan.folders').join()], rfi: [FRQ_ROLES.join(), HR('rfi.roles').join()],
    verify: [(F_TYPES.planverify || {}).hrs, HR('plan.verifyHours')],
  },
  values: { feet: HR('clock.lineFeet'), away: HR('clock.awayMin'), lunch: HR('clock.lunchMin'), brk: HR('clock.breakMin'), paid: HR('clock.breaksPaid'), past: HR('clock.pastCloseFreeMin'), follow: HR('day.follow'), verify: HR('plan.verifyHours'), stuck: HR('hours.stuck').join() },
  throws: (() => { try { HR('no.such.rule'); return false; } catch (e) { return true; } })(),
  copy: (() => { const a = HR('chat.everyone'); a.push('crew'); return HR('chat.everyone').length; })(),
})"""
PAGE = """() => { const L = [...document.querySelectorAll('[data-hrules]')], C = L[0]; if (!C) return null;
  const rows = [...C.querySelectorAll('[data-hrule]')], by = (s) => rows.filter((r) => r.dataset.state === s).length;
  return { head: (C.querySelector('h3') || {}).textContent, counts: (C.querySelector('[data-hr-counts]') || {}).textContent, rows: rows.length,
    enforced: by('enforced'), partial: by('partial'), logged: by('logged'), decided: by('decided'), gaps: C.querySelectorAll('[data-hr-gap]').length, lists: L.length, seen: C.getBoundingClientRect().height > 200 && rows[0].getBoundingClientRect().width > 200,
    chip: ((document.querySelector('#yd-standard [data-ydchip="rules"]') || {}).textContent || '').replace(/\\s+/g, ' ').trim(), wide: document.documentElement.scrollWidth - window.innerWidth,
    glyph: /[\\u203a\\u2192\\u2713\\u25be]/.test(C.textContent), lunch: !!rows.find((r) => /Lunch is 30 minutes, unpaid/.test(r.textContent) && /30 minutes/.test(r.textContent)) }; }"""
BRAIN = """() => { const R = eqRows('standard').filter((r) => 'house rule' === r.section);
  const f = (rx) => R.find((r) => rx.test(r.text));
  return { n: R.length, feet: (f(/75 feet/) || {}).value, quality: (f(/Two quality checks/) || {}).state, noLine: !!f(/order with no line is approved by the PM/i),
    said: /Hours and cost is not an option for a client report/.test((f(/never on a client report/) || {}).text || ''), go: ((R[0] || {})._go || {}).view }; }"""

async def main():
    # ---- the source: no second copy -----------------------------------------------------------------------------------
    for f, pats in OLD.items():
        t = src(f)
        hit = [p for p in pats if re.search(p, t)]
        step(not hit and 'HR("' in t, f'{f} reads its values from the register, with no second copy' + (f' (still fixed here: {hit})' if hit else ''))
    async with async_playwright() as p:
        b, pg, errs = await open_app(p)
        await sign_in(pg, 'u_owner')
        L = await pg.evaluate(LIVE)
        step(L['n'] >= 60 and len(set(L['ids'])) == L['n'], f'the register holds {L["n"]} rules, each with its own id')
        step(not L['bad'], 'every rule has a plain sentence, an area and a state' + (f' (not: {L["bad"]})' if L['bad'] else ''))
        miss = [e['id'] for e in L['enforced'] if not e['where'] or not e['check'] or not os.path.exists(os.path.join(ROOT, 'tests', e['check']))
                or not os.path.exists(os.path.join(ROOT, e['where'].split(' ')[0].rstrip(',')))]
        step(not miss, f'each of the {len(L["enforced"])} enforced rules names the file that does it and a suite that exists' + (f' (not: {miss})' if miss else ''))
        step(not L['loose'], 'a rule that is decided and not built claims no check' + (f' (claims one: {L["loose"]})' if L['loose'] else ''))
        step(not L['nogap'], 'a rule built in part says in plain words what is not built' + (f' (silent: {L["nogap"]})' if L['nogap'] else ''))
        step(not L['unverified'], 'no rule is left as logged and unverified' + (f' ({L["unverified"]})' if L['unverified'] else ''))
        import subprocess
        hit = subprocess.run(['git', 'grep', '-l', '-I', '-E', 'sk-ant-[A-Za-z0-9_-]{20,}'], cwd=ROOT, capture_output=True, text=True).stdout.split()
        step(not hit, 'no Anthropic key is in the repository' + (f' (found in {hit[:3]})' if hit else ''))
        off = [k for k, v in L['code'].items() if v[0] != v[1]]
        step(not off, 'the values the code runs on are the register\'s (the clock, end of day, chats, plans, schedule, RFI)' + (f' (differ: {off})' if off else ''))
        V = L['values']
        step(V == {'feet': 75, 'away': 3, 'lunch': 30, 'brk': 15, 'paid': 2, 'past': 20, 'follow': 5, 'verify': 1, 'stuck': '1,2'},
             f'Alan\'s numbers: 75 feet, 3 minutes, lunch 30, break 15 twice a day, 20 past closing, five follow-ups, one hour, one and two days ({V})')
        step(L['throws'] and L['copy'] == 3, 'a rule with no value fails loudly, and a caller cannot change a list in the register')
        # ---- the page ---------------------------------------------------------------------------------------------------
        await pg.evaluate("() => { view = 'standard'; render(); }")
        await pg.wait_for_timeout(400)
        await pg.locator('#yd-standard [data-ydchip="rules"]').click(timeout=4000)
        await pg.wait_for_timeout(300)
        P = await pg.evaluate(PAGE)
        step(bool(P) and P['head'] == 'Rules We Set' and P['rows'] == L['n'] and P['seen'] and P['lists'] == 1 and str(L['n']) in P['chip'],
             f'The SmartDesign Standard has a Rules We Set chip with the count, and one tap shows one list, a row per rule, on the screen ({P and (P["chip"], P["rows"], P["seen"], P["lists"])})')
        C = L['counts']
        W = (('enforced', 'enforced'), ('partial', 'built in part'), ('logged', 'logged as built'), ('decided', 'decided, not built'))
        step(bool(P) and all(P[k] == C[k] for k, _ in W) and all((f'{C[k]} {w}' in P['counts']) == (C[k] > 0) for k, w in W) and f'{L["n"]} rules' in P['counts'] and P['gaps'] >= C['partial'],
             f'one number per state, equal to its rows ({P and P["counts"]})')
        step(bool(P) and P['lunch'] and not P['glyph'], 'a rule reads as its sentence with its value, and no glyph stands in for an icon')
        step(bool(P) and P['wide'] <= 0, f'the desk page does not scroll sideways ({P and P["wide"]})')
        # ---- the brain --------------------------------------------------------------------------------------------------
        B = await pg.evaluate(BRAIN)
        step(B['n'] == L['n'] and B['go'] == 'standard', f'the brain reads one row per rule from the Standard\'s own table ({B["n"]}), each opening the Standard')
        step(B['feet'] == '75 feet' and B['quality'] == 'Decided, Not Built' and B['noLine'] and B['said'],
             f'a rule is found by its words, with its value, its state and what Alan said ({B})')
        sysTxt = await pg.evaluate("() => { try { return String(mindSystem('who approves an order with no line?')); } catch (e) { return 'ERR ' + e.message; } }")
        step('section "house rule"' in sysTxt, 'the assistant is told to read the rules before it states a rule, a limit or who approves')
        await sign_in(pg, 'u_alberto')
        F = await pg.evaluate("() => { try { return eqRows('standard').filter((r) => 'house rule' === r.section).some((r) => /\\$\\s?\\d/.test(r.text)); } catch (e) { return 'ERR ' + e.message; } }")
        step(F is False, f'no rule carries a dollar figure, so the field reads nothing it should not ({F})')
        step(not errs, 'no page errors on the desk' + (f': {errs[:2]}' if errs else ''))
        await b.close()
        # ---- the phone --------------------------------------------------------------------------------------------------
        b, pg, errs = await open_app(p, phone=True)
        await sign_in(pg, 'u_owner')
        await pg.evaluate("() => { view = 'standard'; render(); }")
        await pg.wait_for_timeout(400)
        await pg.locator('#yd-standard [data-ydchip="rules"]').click(timeout=4000)
        await pg.wait_for_timeout(300)
        P = await pg.evaluate(PAGE)
        step(bool(P) and P['rows'] == L['n'] and P['seen'] and P['wide'] <= 0, f'at 390 px the rules show and the page does not scroll sideways ({P and (P["rows"], P["wide"])})')
        step(not errs, 'no page errors on the phone' + (f': {errs[:2]}' if errs else ''))
        await b.close()
    print(f'\n{"ALL PASS" if not FAILS else "FAILED"}: {N[0] - len(FAILS)} of {N[0]}')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
