"""A field phone's records, as the server hands them over, never stop a page from drawing.

The hosted server takes every money key off what a field sign-in reads (platform/supabase/schema.sql, strip_money).
Five of those keys are lists the app's code walks on every client (estimates, invoices, changeOrders, payments, sov),
so on a real crew phone `client.estimates` was undefined and a page that counts what needs attention stopped with
"Cannot read properties of undefined (reading 'filter')" (found by the walk between phones, 12-27).
This check strips the demo's records the way the server does, gives them the shape a field sign-in gets at start
(cloudFieldShape), and draws every screen the foreman and the crew member can open.

    python3 build.py && cd tests && ./slot.sh python3 field_shape_test.py
"""
import asyncio, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import async_playwright, open_app, sign_in  # noqa: E402

KEYS = re.search(r"function public\.money_keys\(\).*?select array\[(.*?)\]::text\[\]", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'platform', 'supabase', 'schema.sql'), encoding='utf-8').read(), re.S)
KEYS = re.findall(r"'([^']+)'", KEYS.group(1))
STRIP = """(keys) => { const K = new Set(keys); const strip = (v) => { if (Array.isArray(v)) return v.forEach(strip); if (v && typeof v === 'object') for (const k of Object.keys(v)) K.has(k) ? delete v[k] : strip(v[k]); };
  ['clients', 'projects', 'company', 'pos', 'vendors', 'users'].forEach((c) => strip(DB[c]));
  ['employees', 'payroll', 'bills', 'gl', 'txns', 'payments', 'accounts', 'leads', 'deals'].forEach((c) => (DB[c] = Array.isArray(DB[c]) ? [] : DB[c]));
  return typeof cloudFieldShape === 'function' ? (cloudFieldShape(true), 'shaped') : 'no cloudFieldShape'; }"""
DRAW = """() => { const bad = [], views = (ROLE_VIEWS[role()] || []).slice();
  const tryIt = (what, fn) => { try { fn(); } catch (e) { bad.push(what + ': ' + String(e.message).slice(0, 90) + ' @ ' + String(e.stack).split('\\n').slice(1, 4).map((l) => l.trim().replace(/\\(?file:[^ )]*:(\\d+):\\d+\\)?/, '$1')).join(' < ')); } };
  views.forEach((v) => tryIt('view ' + v, () => { view = v; render(); }));
  ['attention', 'mApproveCount'].forEach((f) => typeof window[f] === 'function' && tryIt(f + '()', () => window[f]()));
  (DB.projects || []).slice(0, 6).forEach((p) => { typeof attention === 'function' && tryIt('attention for ' + p.id, () => { setCurrent(p.id); attention(); }); });
  return { views: views.length, bad: bad }; }"""
FAILS, N = [], [0]
def step(ok, msg):
    N[0] += 1; print(('PASS ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: FAILS.append(msg)

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_app(p, phone=True)
        await pg.evaluate("() => { try { localStorage.setItem('sd.fieldapp', '1'); } catch (e) {} }")
        step(len(KEYS) > 40 and 'estimates' in KEYS, f'the money keys are read from the server\'s own list ({len(KEYS)})')
        for uid, who in (('u_alberto', 'crew'), ('u_angel', 'foreman')):
            await sign_in(pg, uid)
            how = await pg.evaluate(STRIP, KEYS)
            step(how == 'shaped', f'{who}: the records are stripped as the server strips them, then shaped as at start ({how})')
            R = await pg.evaluate(DRAW)
            step(R['views'] > 3 and not R['bad'], f'{who}: every one of the {R["views"]} screens draws, and what needs attention can be counted' + ('' if not R['bad'] else ': ' + ' || '.join(R['bad'][:6])))
            for tabk in ('chats', 'projects', 'clock', 'todo'):
                try: await pg.locator(f'#fa-bar [data-fa-tab="{tabk}"]').tap(timeout=3000)
                except Exception as e: step(False, f'{who}: the bar\'s {tabk} could not be tapped ({str(e)[:80]})')
                await pg.wait_for_timeout(250)
            step(not errs, f'{who}: the four bar pages open with no page error ({errs[:2]})')
            del errs[:]
        await b.close()
    print('ALL PASS (%d checks)' % N[0] if not FAILS else '%d FAILED of %d' % (len(FAILS), N[0])); sys.exit(1 if FAILS else 0)
asyncio.run(main())
