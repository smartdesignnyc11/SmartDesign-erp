"""The field never sees money (CLAUDE.md), on the screens a foreman, crew member or driver opens: Documents leaves out
contracts, change orders, purchase orders, invoices and estimates (the list, its tabs, its counts), and the Plans set
check shows no dollar tiles. Found by the foreman expert's review (2026-10-21): a signed estimate under Contracts and
"Our Cost $0" on Drawings. The office still sees all of it. Desktop and phone.
A vendor's invoice the office filed carries the vendor's prices too (found 12-20: the driver's Receipts, the crew's Photos
and the foreman's Documents listed the four invoices Chen filed, and opened them): a field person sees only the receipts
they snapped themselves, in the list, its counts and by opening one; the driver's Receipts in the field app opens on them.
Run: python3 field_money_test.py"""
import asyncio
from harness import async_playwright, open_app, sign_in, Checks

SEE = """() => { setCurrent('p121'); fileFilter = 'all'; view = 'files'; render();
  const list = document.getElementById('file-list'), tabs = [...document.querySelectorAll('#file-filter button')].map(b => b.dataset.f);
  const money = (S.files || []).filter(f => fileIsMoney(f)).map(f => f.name);
  const txt = list ? list.innerText : '';
  return { tabs, moneyOnFile: money.length, shown: money.filter(n => txt.includes(String(n).slice(0, 18))).length, kpis: xsKpis({ before: 1, field: 0, avoided: 1200, ours: 300, avgDays: 2, open: 0 }) } }"""

# the vendor invoices the office filed, and one receipt the person snapped themself (a record as uploadFiles writes it)
RCPT = """async () => { setCurrent('p121'); fileFilter = 'all'; view = 'files';
  const me = S.project.userName, id = 'f_own_' + role();
  S.files.find(f => f.id === id) || S.files.push({ id, name: 'Store receipt ' + me + ' 0903.jpg', type: 'image/jpeg', size: 900, cat: 'receipt', date: today(), by: me, link: null, notes: '', uploadedAt: appNowIso() });
  render();
  const txt = (document.getElementById('file-list') || { innerText: '' }).innerText;
  const office = (S.files || []).filter(f => 'receipt' === f.cat && f.by !== me);
  let opened = false;
  try { await openFile(office[0].id); } catch (e) {}
  opened = !!document.querySelector('#viewer.on');
  try { 'function' == typeof closeViewer ? closeViewer() : document.getElementById('viewer').classList.remove('on'); } catch (e) {}
  fileFilter = 'receipt'; render();
  const rtxt = (document.getElementById('file-list') || { innerText: '' }).innerText;
  return { me, office: office.length, shown: office.filter(f => txt.includes(f.name)).length, own: txt.includes('Store receipt ' + me), opened,
    tab: office.filter(f => rtxt.includes(f.name)).length, tabOwn: rtxt.includes('Store receipt ' + me) } }"""

async def main():
    c = Checks()
    async with async_playwright() as p:
        for phone in (False, True):
            tag = 'phone' if phone else 'desktop'
            b, pg, errs = await open_app(p, phone)
            for uid in ('u_angel', 'u_alberto', 'u_alex'):
                await sign_in(pg, uid)
                r = await pg.evaluate(SEE)
                c.ok(r['moneyOnFile'] >= 1, f'{tag} {uid}: the job has money documents on file to hide ({r["moneyOnFile"]})')
                c.ok(r['shown'] == 0, f'{tag} {uid}: Documents lists no contract, change order, purchase order or invoice ({r["shown"]} shown)')
                c.ok(not any(t in ('contract', 'change-order', 'purchase-order', 'invoice', 'estimate') for t in r['tabs']), f'{tag} {uid}: no money tabs ({r["tabs"]})')
                c.ok('Our Cost' not in r['kpis'] and '$' not in r['kpis'], f'{tag} {uid}: the set check shows no dollar tiles')
                r = await pg.evaluate(RCPT)
                c.ok(r['office'] >= 1, f'{tag} {uid}: the office has filed vendor invoices on the job ({r["office"]})')
                c.ok(r['shown'] == 0 and r['tab'] == 0, f'{tag} {uid}: no vendor invoice the office filed is listed, under All or Receipts ({r["shown"]}, {r["tab"]})')
                c.ok(r['own'] and r['tabOwn'], f'{tag} {uid}: the receipt {r["me"]} snapped is listed, under All and Receipts')
                c.ok(not r['opened'], f'{tag} {uid}: a vendor invoice the office filed does not open')
            await sign_in(pg, 'u_alan')
            r = await pg.evaluate(SEE)
            c.ok(r['shown'] >= 1 and 'Our Cost' in r['kpis'], f'{tag}: the PM still sees the contract and the cost tiles ({r["shown"]})')
            r = await pg.evaluate(RCPT)
            c.ok(r['shown'] == r['office'] >= 1 and r['opened'], f'{tag}: the PM still sees and opens the vendor invoices ({r["shown"]} of {r["office"]})')
            if phone:
                # the field app: the driver's Receipts, from the menu, as he would open it
                await pg.evaluate("() => { fileFilter = 'all'; try { localStorage.setItem('sd.fieldapp', '1') } catch (e) {} }")
                await sign_in(pg, 'u_alex')
                await pg.wait_for_selector('#fa-top [data-fa-menu]', timeout=8000)
                await pg.click('#fa-top [data-fa-menu]')
                await pg.click('#fa-menu [data-fa-item=receipts]')
                await pg.wait_for_timeout(600)
                r = await pg.evaluate("""() => { const txt = (document.getElementById('file-list') || { innerText: '' }).innerText, me = S.project.userName;
                  return { view, tab: fileFilter, title: (document.querySelector('#fa-top .fa-title') || {}).innerText, own: txt.includes('Store receipt ' + me),
                    other: (S.files || []).filter(f => f.by !== me && txt.includes(f.name.slice(0, 18))).length, snap: !!document.querySelector('.view.on [data-fm-shoot=receipt]') } }""")
                c.ok(r['view'] == 'files' and r['tab'] == 'receipt' and r['title'] == 'Receipts', f'{tag}: the driver\'s Receipts in the field app opens on his receipts ({r["view"]}, {r["tab"]}, {r["title"]})')
                c.ok(r['own'] and r['other'] == 0 and r['snap'], f'{tag}: it lists the receipt he snapped, nobody else\'s file, and Snap a Receipt ({r["own"]}, {r["other"]}, {r["snap"]})')
                await pg.evaluate("() => { try { localStorage.removeItem('sd.fieldapp') } catch (e) {} }")
            c.ok(not errs, f'{tag}: page errors {errs[:2]}')
            await b.close()
    print(f'{len(c.fail)} FAILED ({c.n} checks)' if c.fail else f'ALL PASS ({c.n} checks)')
    raise SystemExit(1 if c.fail else 0)

asyncio.run(main())
