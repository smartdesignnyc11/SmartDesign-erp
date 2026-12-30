"""Mock-ups for the main ERP's redesign: Home, one project, and an estimate through to a purchase order.
Desk (1440) and phone (390). Data is the demo's own (121 State Street, EST-2026-014), pulled from the built app.
Nothing here is app code; it draws pictures for Alan's approval."""
import os
D = os.path.dirname(os.path.abspath(__file__)) + '/'
FONT = open(D + 'font_public.css').read()

# ---------------------------------------------------------------- data (the demo's own figures)
LINES = [  # n, item, scope, qty, unit, rate, cost, spent or committed, purchase orders
    (1, 'Demolition & disposal', 'Garden unit and 3rd floor, dumpsters, protection', 1, 'ls', 28000, 21500, 3300, ''),
    (2, 'Framing, blocking & rough carpentry', '', 1, 'ls', 41000, 32000, 4180, ''),
    (3, 'Windows — front & rear façade', 'Supply and install, LPC-compliant profiles, brick mold', 9, 'ea', 4200, 29700, 33500, 'PO-2026-044, Window Works'),
    (4, 'Plumbing — rough & finish', 'Two baths, two kitchens, laundry; fixtures by allowance', 1, 'ls', 58000, 45500, 9800, ''),
    (5, 'Electrical — rough & finish', 'New circuits, lighting per plan, devices', 1, 'ls', 46500, 36000, 0, ''),
    (6, 'Insulation, drywall, taping & prime', '', 1, 'ls', 38000, 29500, 411, ''),
    (7, 'Tile — two baths', 'Waterproofing, tile labor; tile by allowance', 1, 'ls', 34500, 26800, 4250, 'PO-2026-041, Nemo Tile'),
    (8, 'Flooring', 'White oak 3rd fl; LVP garden', 1, 'ls', 31000, 24000, 8721, 'PO-2026-047, Tino'),
    (9, 'Millwork & countertops', 'Parlor and garden kitchens, laundry, living/dining built-ins', 1, 'ls', 96000, 75000, 76000, 'PO-2026-048, Carlos Millwork'),
    (10, 'Trim, doors, paint & hardware', '', 1, 'ls', 42000, 32500, 0, ''),
    (11, 'Exterior — scaffold, brick mold, paint', '', 1, 'ls', 16000, 12300, 0, ''),
    (12, 'Permits, inspections, special inspections', '', 1, 'ls', 9500, 9500, 1425, ''),
    (13, 'General conditions & supervision', '', 1, 'ls', 6700, 5200, 0, ''),
]
TOTAL = sum(q * r for _, _, _, q, _, r, _, _, _ in LINES)
COST = sum(c for *_, c, _, _ in LINES)
SPENT = sum(s for *_, s, _ in LINES)
assert TOTAL == 485000 and COST == 379500, (TOTAL, COST)
assert SPENT == 141587 and COST - SPENT == 237913, (SPENT, COST - SPENT)
MARGIN = round((TOTAL - COST) / TOTAL * 100)
assert MARGIN == 22
BILLBACK = [('Range, 36" dual fuel', '121 State Street', 9889), ('Brass centre post, 4 pieces', '121 State Street', 418), ('Shower drain, square', '121 State Street', 119),
            ('Widespread lavatory faucet', '45 Cranberry St', 2068), ('Brass cabinet cup pulls', '45 Cranberry St', 488), ('Zellige field tile', '45 Cranberry St', 3509)]
BB = sum(a for *_, a in BILLBACK)
assert BB == 16491
SHOWN_APPROVALS = 1 + 3 + 1 + len(BILLBACK)
assert 24 - SHOWN_APPROVALS == 13 and 24 + 3 == 27
PO_QTY, PO_PRICE = 60, 12.50
PO_AMT = PO_QTY * PO_PRICE
assert PO_AMT == 750 and 26800 - 4250 - PO_AMT == 21800


def m(n, cents=False):
    return ('-' if n < 0 else '') + '$' + (f'{abs(n):,.2f}' if cents else f'{abs(n):,.0f}')


# ---------------------------------------------------------------- icons: line-drawn, one weight
def ic(name, s=18):
    P = {
        'today': '<rect x="3.5" y="5" width="17" height="15" rx="1"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
        'tasks': '<path d="M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"/>',
        'msg': '<path d="M4 5h12v9H9l-4 3v-3H4z"/><path d="M16 9h4v9h-1v3l-4-3h-4"/>',
        'jobs': '<path d="M4 20V9l8-5 8 5v11"/><path d="M9 20v-6h6v6"/>',
        'buy': '<path d="M3 4h3l2 11h10l2-8H7"/><circle cx="9" cy="19" r="1.3"/><circle cx="17" cy="19" r="1.3"/>',
        'sales': '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
        'acct': '<rect x="3" y="6" width="18" height="12" rx="1"/><circle cx="12" cy="12" r="2.5"/>',
        'reports': '<path d="M4 20h16M7 20v-7M12 20V5M17 20v-10"/>',
        'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
        'search': '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
        'ask': '<path d="M12 4l1.8 4.7L18.5 10l-4.7 1.3L12 16l-1.8-4.7L5.5 10l4.7-1.3z"/><path d="M18.5 16v4M16.5 18h4"/>',
        'plus': '<path d="M12 5v14M5 12h14"/>',
        'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
        'alert': '<path d="M12 4l9 16H3z"/><path d="M12 10v4.5M12 17.2v.3"/>',
        'chev': '<path d="M9 6l6 6-6 6"/>',
        'down': '<path d="M6 9l6 6 6-6"/>',
        'back': '<path d="M15 6l-6 6 6 6"/>',
        'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
        'mail': '<rect x="3.5" y="6" width="17" height="12" rx="1"/><path d="M4 7l8 6 8-6"/>',
        'phone': '<path d="M6 4h4l1.5 4.5-2 1.5a11 11 0 0 0 4.5 4.5l1.5-2L20 14v4a2 2 0 0 1-2 2A14 14 0 0 1 4 6a2 2 0 0 1 2-2z"/>',
        'sched': '<path d="M4 6h10M4 12h14M4 18h8"/><path d="M14 4v4M18 10v4M12 16v4"/>',
        'doc': '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
        'budget': '<path d="M4 20V4M4 20h16"/><path d="M8 16v-5M12 16V8M16 16v-3"/>',
        'decide': '<path d="M12 4v16M12 8l6-3v6l-6-3M12 14l-6-3v6l6-3"/>',
        'site': '<path d="M4 20h16M6 20V10l6-5 6 5v10"/><path d="M10 20v-5h4v5"/>',
        'truck': '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7"/><circle cx="7.5" cy="17.5" r="1.5"/><circle cx="17.5" cy="17.5" r="1.5"/>',
        'clients': '<circle cx="9" cy="9" r="3"/><path d="M3.5 19c.6-3 2.7-4.5 5.5-4.5s4.9 1.5 5.5 4.5"/><circle cx="17" cy="8" r="2.2"/><path d="M16.5 14.5c2.2.2 3.6 1.6 4 4"/>',
        'box': '<rect x="4" y="4" width="16" height="16" rx="1"/>',
        'boxon': '<rect x="4" y="4" width="16" height="16" rx="1" fill="currentColor"/><path d="M8 12.3l2.8 2.8L16.5 9.5" stroke="#fff"/>',
        'dash': '<path d="M7 12h10"/>',
    }[name]
    return f'<svg class="ic" width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{P}</svg>'


CSS = FONT + r'''
:root{--ink:#16181A;--ink2:#43474B;--ink3:#6E7378;--ink4:#A0A4A8;--rule:#D8DBD7;--rule2:#E8EAE6;--paper:#FFFFFF;--ground:#F3F4F1;--well:#F7F8F5;
  --late:#A3311F;--late2:#F8E7E2;--wait:#855A08;--wait2:#F6EDD6;--done:#1F6B58;--done2:#E0EFE9;--r:2px}
*{box-sizing:border-box} html,body{margin:0}
body{font-family:"Public Sans",-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:14px;line-height:1.45;color:var(--ink);background:var(--ground);
  font-variant-numeric:tabular-nums lining-nums;-webkit-font-smoothing:antialiased}
.ic{flex:none;display:block}
a{color:inherit;text-decoration:underline;text-decoration-color:var(--ink4);text-underline-offset:3px}
h1,h2,h3,p{margin:0}
.num{text-align:right;white-space:nowrap}
.mute{color:var(--ink3)} .late{color:var(--late);font-weight:600} .wait{color:var(--wait);font-weight:600} .done{color:var(--done);font-weight:600}
/* buttons: one solid lead per screen; everything else is outlined */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:36px;padding:0 14px;border:1px solid var(--ink4);border-radius:var(--r);background:var(--paper);
  color:var(--ink);font:inherit;font-weight:600;white-space:nowrap}
.btn.lead{background:var(--ink);border-color:var(--ink);color:#fff}
.btn.sm{height:30px;padding:0 10px;font-size:13px}
.btn.wide{width:100%}
/* chips are squared; colour only when the chip is a state in the data */
.chip{display:inline-flex;align-items:center;gap:6px;height:22px;padding:0 7px;border:1px solid var(--rule);border-radius:var(--r);background:var(--paper);color:var(--ink2);font-size:12px;font-weight:600;white-space:nowrap}
.chip.late{background:var(--late2);border-color:transparent;color:var(--late)} .chip.wait{background:var(--wait2);border-color:transparent;color:var(--wait)} .chip.done{background:var(--done2);border-color:transparent;color:var(--done)}
/* desk shell */
.shell{display:grid;grid-template-columns:252px minmax(0,1fr);min-height:900px}
.rail{background:var(--paper);border-right:1px solid var(--rule);display:flex;flex-direction:column;padding:16px 12px 14px}
.brand{display:flex;align-items:center;gap:10px;padding:0 6px 14px}
.mark{width:30px;height:30px;background:var(--ink);color:#fff;display:grid;place-items:center;font-weight:800;font-size:12px;letter-spacing:.02em;border-radius:var(--r)}
.brand b{display:block;font-size:15px;line-height:1.15} .brand span{display:block;font-size:12px;color:var(--ink3)}
.seg{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border:1px solid var(--rule);border-radius:var(--r);background:var(--well);padding:2px;gap:2px}
.seg span{display:flex;align-items:center;justify-content:center;gap:6px;height:30px;font-weight:600;font-size:13px;color:var(--ink2);border-radius:1px;white-space:nowrap;padding:0 10px}
.seg span.on{background:var(--ink);color:#fff}
.seg span i{font-style:normal;font-weight:500;opacity:.75}
.cap{font-size:12px;font-weight:600;color:var(--ink3);padding:16px 8px 6px}
.nav a{display:flex;align-items:center;gap:10px;height:36px;padding:0 8px;white-space:nowrap;text-decoration:none;color:var(--ink2);border-left:3px solid transparent;font-weight:500}
.nav a.on{color:var(--ink);font-weight:700;border-left-color:var(--ink);background:var(--well)}
.nav a.sub{padding-left:39px;height:32px;font-size:13.5px}
.nav a .n{margin-left:auto;font-size:12px;font-weight:700;color:var(--ink);border:1px solid var(--rule);border-radius:var(--r);min-width:24px;height:20px;display:grid;place-items:center;padding:0 5px;background:var(--paper)}
.nav a .tw{margin-left:auto;color:var(--ink4)}
.who{margin-top:auto;border-top:1px solid var(--rule);padding:12px 8px 0;display:flex;align-items:center;gap:10px}
.who b{display:block;font-size:13.5px} .who span{display:block;font-size:12px;color:var(--ink3)} .who .ic{margin-left:auto;color:var(--ink3)}
.av{width:30px;height:30px;border:1px solid var(--ink4);border-radius:var(--r);display:grid;place-items:center;font-size:12px;font-weight:700}
.main{min-width:0;display:flex;flex-direction:column}
.top{height:60px;background:var(--paper);border-bottom:1px solid var(--rule);display:flex;align-items:center;gap:10px;padding:0 32px}
.top h1{font-size:17px;font-weight:700;margin-right:auto;display:flex;align-items:baseline;gap:10px;white-space:nowrap}
.top h1 small{font-size:13px;font-weight:500;color:var(--ink3)}
.crumb{font-size:13px;color:var(--ink3);font-weight:500;display:flex;align-items:center;gap:6px} .crumb .ic{color:var(--ink4)}
.find{display:flex;align-items:center;gap:8px;height:36px;width:250px;padding:0 10px;border:1px solid var(--rule);border-radius:var(--r);background:var(--well);color:var(--ink3)}
.find kbd{margin-left:auto;font:inherit;font-size:12px;border:1px solid var(--rule);border-radius:var(--r);padding:0 5px;background:var(--paper)}
.page{padding:24px 32px 40px;display:flex;flex-direction:column;gap:22px;max-width:1188px;width:100%;flex:1}
.rail .seg span{padding:0 4px}
/* the title block: every record opens with its facts in labelled cells, as a drawing sheet does */
.tb{display:grid;background:var(--paper);border:1px solid var(--rule);border-top:2px solid var(--ink)}
.tb>div{padding:11px 16px 12px;border-left:1px solid var(--rule);min-width:0}
.tb>div:first-child{border-left:0}
.tb label{display:block;font-size:12px;color:var(--ink3);font-weight:500;margin-bottom:2px;white-space:nowrap}
.tb b{display:block;font-size:15px;font-weight:600;line-height:1.3;white-space:nowrap}
.tb .name b{font-size:22px;font-weight:800;letter-spacing:-.015em;line-height:1.15}
.tb .big b{font-size:22px;font-weight:700;letter-spacing:-.01em;line-height:1.15}
.tb small{display:block;font-size:12px;color:var(--ink3);margin-top:1px}
.tb .row{display:flex;align-items:center;gap:8px}
.headrow{display:flex;align-items:center;gap:10px}
.headrow h2{font-size:17px;font-weight:700;margin-right:auto;display:flex;align-items:baseline;gap:8px}
.headrow h2 i{font-style:normal;font-weight:500;color:var(--ink3);font-size:14px}
.tabs{display:flex;gap:26px;border-bottom:1px solid var(--rule)}
.tabs span{padding:0 0 10px;font-weight:500;color:var(--ink2);border-bottom:2px solid transparent;margin-bottom:-1px;white-space:nowrap}
.tabs span.on{color:var(--ink);font-weight:700;border-bottom-color:var(--ink)}
/* schedules: a white sheet, a firm rule under the head, hairlines between rows */
.sheet{background:var(--paper);border:1px solid var(--rule)}
.sheet>header{display:flex;align-items:center;gap:10px;padding:13px 16px 11px}
.sheet>header h3{font-size:15px;font-weight:700;margin-right:auto;display:flex;align-items:baseline;gap:8px}
.sheet>header h3 i{font-style:normal;font-weight:500;color:var(--ink3);font-size:13px}
table{border-collapse:collapse;width:100%}
th{font-size:12px;font-weight:600;color:var(--ink3);text-align:left;padding:7px 16px 7px;border-bottom:1.5px solid var(--ink);white-space:nowrap;vertical-align:bottom}
td{padding:11px 16px;border-bottom:1px solid var(--rule2);vertical-align:middle}
tr:last-child td{border-bottom:0}
td{white-space:nowrap} td:has(>b),td.w{white-space:normal} td.k b{white-space:nowrap}
td b{font-weight:600} td small{display:block;color:var(--ink3);font-size:13px;margin-top:1px}
th.num{text-align:right}
tr.grp td{background:var(--well);font-size:12.5px;font-weight:700;color:var(--ink2);padding:7px 16px;border-bottom:1px solid var(--rule)}
tr.grp td i{font-style:normal;font-weight:500;color:var(--ink3);margin-left:6px}
tr.sel td{background:var(--well)} tr.sel td:first-child{box-shadow:inset 3px 0 0 var(--ink)}
tr.tot td{border-top:1.5px solid var(--ink);font-weight:700;border-bottom:0}
.act{text-align:right;white-space:nowrap;width:1%}
.cols{display:grid;gap:22px;align-items:start}
.panel{background:var(--paper);border:1px solid var(--rule);padding:18px}
.panel h3{font-size:18px;font-weight:700;line-height:1.3;margin:8px 0 14px}
.kv{display:grid;grid-template-columns:120px 1fr;row-gap:9px;font-size:14px;margin:0 0 16px;border-top:1px solid var(--rule2);padding-top:13px}
.kv dt{color:var(--ink3)} .kv dd{margin:0;font-weight:500}
.stack{display:flex;flex-direction:column;gap:8px} .pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.since{background:var(--paper);border:1px solid var(--rule)}
.since li{display:grid;grid-template-columns:128px 1fr;gap:12px;padding:10px 16px;border-top:1px solid var(--rule2);list-style:none;align-items:baseline}
.since ul{margin:0;padding:0}
.since li span:first-child{font-size:12.5px;font-weight:600;color:var(--ink2)}
.note{font-size:13px;color:var(--ink3);padding:9px 16px 11px;border-top:1px solid var(--rule2)}
.fold{padding:11px 16px;border-top:1px solid var(--rule2);font-weight:600;display:flex;align-items:center;gap:8px}
/* steps: a real sequence */
.steps{display:grid;grid-auto-flow:column;grid-auto-columns:max-content;gap:0;border:1px solid var(--rule);background:var(--paper);width:max-content;max-width:100%}
.steps span{display:flex;align-items:center;gap:8px;padding:8px 16px;font-weight:600;color:var(--ink3);border-left:1px solid var(--rule);white-space:nowrap}
.steps span:first-child{border-left:0}
.steps span b{width:20px;height:20px;border:1px solid var(--ink4);border-radius:var(--r);display:grid;place-items:center;font-size:12px}
.steps span.on{color:var(--ink);background:var(--well)} .steps span.on b{background:var(--ink);border-color:var(--ink);color:#fff}
.steps span.ok{color:var(--ink2)} .steps span.ok b{border-color:var(--done);color:var(--done)}
.intl{border-left:1px solid var(--rule)}
.inp{display:block;border:1px solid var(--ink4);border-radius:var(--r);height:34px;padding:0 9px;line-height:32px;background:var(--paper);min-width:0}
.inp.focus{border-color:var(--ink);box-shadow:0 0 0 2px rgba(22,24,26,.14);color:var(--ink3)}
.bar{position:sticky;bottom:0;background:var(--paper);border-top:1.5px solid var(--ink);display:flex;align-items:center;gap:10px;padding:12px 32px}
.bar .sum{display:flex;gap:28px;margin-right:auto}
.bar .sum div label{display:block;font-size:12px;color:var(--ink3)} .bar .sum div b{font-size:16px;font-weight:700}
.checks li{display:grid;grid-template-columns:22px 118px 1fr;gap:8px;padding:10px 0;border-top:1px solid var(--rule2);list-style:none;align-items:start}
.checks{margin:0;padding:0} .checks li:first-child{border-top:0}
.checks .ic{margin-top:1px} .checks li>span{font-weight:600} .checks li>div{color:var(--ink2)}
.paper{background:var(--paper);border:1px solid var(--rule);padding:30px 34px;font-size:12.5px;box-shadow:0 1px 0 var(--rule)}
.paper h4{margin:0;font-size:20px;font-weight:800;letter-spacing:-.01em}
.paper td,.paper th{padding:5px 0;font-size:12.5px} .paper th{border-bottom:1px solid var(--ink)} .paper td{border-bottom:1px solid var(--rule2)}
.field label{display:block;font-size:12px;color:var(--ink3);margin-bottom:3px}
/* phone */
.ph{width:390px;background:var(--ground);min-height:844px;display:flex;flex-direction:column}
.ph .ptop{height:56px;background:var(--paper);border-bottom:1px solid var(--rule);display:flex;align-items:center;gap:8px;padding:0 12px 0 8px}
.ph .ptop h1{font-size:17px;font-weight:700;margin-right:auto;line-height:1.15;min-width:0}
.ph .ptop h1 small{display:block;font-size:12px;font-weight:500;color:var(--ink3)}
.ib{width:44px;height:44px;display:grid;place-items:center;border-radius:var(--r);flex:none}
.ib.o{border:1px solid var(--rule);background:var(--well)}
.ph .btn{height:44px;font-size:15px} .ph .btn.sm{height:38px;font-size:14px;padding:0 12px}
.ph .body{padding:14px 16px 20px;display:flex;flex-direction:column;gap:16px;flex:1}
.ph .seg span{height:38px;font-size:14px;padding:0 6px}
.ph .tb{grid-template-columns:1fr 1fr;gap:1px;background:var(--rule)}
.ph .tb>div{padding:9px 12px 10px;border:0;background:var(--paper)} .ph .tb .full{grid-column:1/-1}
.facts.four{grid-template-columns:.75fr 1fr 1fr .8fr}
.ph .tb .name b{font-size:20px}
.rows{background:var(--paper);border:1px solid var(--rule)}
.rows .g{background:var(--well);font-size:12.5px;font-weight:700;color:var(--ink2);padding:7px 14px;border-bottom:1px solid var(--rule);border-top:1px solid var(--rule);display:flex;gap:6px}
.rows .g:first-child{border-top:0} .rows .g i{font-style:normal;font-weight:500;color:var(--ink3)} .rows .g b{margin-left:auto;font-weight:700}
.rw{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;padding:12px 14px;border-bottom:1px solid var(--rule2);align-items:center;min-height:56px}
.rw:last-child{border-bottom:0}
.rw b{font-weight:600;font-size:15px;line-height:1.3;display:block} .rw small{display:block;color:var(--ink3);font-size:13px;margin-top:2px}
.rw .r{text-align:right;font-weight:600;white-space:nowrap} .rw .r small{font-weight:500}
.rw .go{color:var(--ink4)} .rw .full{grid-column:1/-1;margin-top:10px}
.facts.two{grid-template-columns:1fr 1fr}
.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:0;margin-top:8px;border:1px solid var(--rule2)}
.facts div{padding:6px 8px;border-left:1px solid var(--rule2);min-width:0} .facts div:first-child{border-left:0}
.facts label{display:block;font-size:11.5px;color:var(--ink3)} .facts b{font-size:13.5px;font-weight:600}
.pnav{position:sticky;bottom:0;display:grid;grid-template-columns:repeat(5,1fr);background:var(--paper);border-top:1px solid var(--rule);height:64px;margin-top:auto}
.pnav span{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:11.5px;font-weight:500;color:var(--ink3);border-top:2px solid transparent;position:relative}
.pnav span.on{color:var(--ink);font-weight:700;border-top-color:var(--ink)}
.pnav span i{position:absolute;top:7px;left:calc(50% + 6px);font-style:normal;font-size:11px;font-weight:700;color:var(--ink);background:var(--paper);border:1px solid var(--ink4);border-radius:var(--r);min-width:18px;height:16px;display:grid;place-items:center;padding:0 3px}
.pbar{position:sticky;bottom:0;background:var(--paper);border-top:1.5px solid var(--ink);padding:10px 16px 14px;margin-top:auto;display:flex;flex-direction:column;gap:10px}
.pbar .sum{display:flex;justify-content:space-between;gap:12px;font-size:13px;color:var(--ink3)} .pbar .sum b{color:var(--ink);font-size:15px}
.secs{display:grid;grid-template-columns:repeat(4,1fr);background:var(--paper);border:1px solid var(--rule)}
.secs span{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px;height:68px;font-size:11.5px;font-weight:500;color:var(--ink2);text-align:center;line-height:1.15;border-left:1px solid var(--rule2);border-top:1px solid var(--rule2);padding:0 4px}
.secs span:nth-child(4n+1){border-left:0} .secs span:nth-child(-n+4){border-top:0}
.secs span.on{background:var(--ink);color:#fff;font-weight:700}
.ph .since li{grid-template-columns:1fr;gap:2px;padding:10px 14px}
.ph .checks li{grid-template-columns:22px 1fr} .ph .checks li>div{grid-column:2}
.ph .steps{width:100%;grid-auto-columns:1fr} .ph .steps span{padding:8px 6px;justify-content:center;font-size:12.5px;gap:6px}
'''


# ---------------------------------------------------------------- shared pieces
def rail(on, who=('A', 'Alan', 'Project Manager'), job=False, buy=False):
    def a(key, icon, label, n='', tw=''):
        cls = ' class="on"' if key == on else ''
        return f'<a{cls}>{ic(icon)}{label}{f"<span class=n>{n}</span>" if n else ""}{f"<span class=tw>{ic(tw, 16)}</span>" if tw else ""}</a>'
    def sub(key, label):
        return f'<a class="sub{" on" if key == on else ""}">{label}</a>'
    jobs = ''.join(sub(k, l) for k, l in (('p121', '121 State Street'), ('p45', '45 Cranberry St'), ('p206', '206 Lenox'), ('p140', '140 Prospect Place'), ('pall', 'All Projects'))) if job else ''
    buys = ''.join(sub(k, l) for k, l in (('board', 'Buy Board'), ('po', 'Purchase Orders'), ('rfq', 'Quotes'), ('del', 'Deliveries'), ('ven', 'Vendors'))) if buy else ''
    return f'''<aside class="rail"><div class="brand"><div class="mark">SD</div><div><b>SmartDesigns</b><span>Projects</span></div></div>
<div class="seg"><span class="on">SmartDesign</span><span>Mercer &amp; Bond</span></div>
<div class="cap">Your Day</div><nav class="nav">{a('home', 'today', 'Today', '27')}{a('tasks', 'tasks', 'Tasks')}{a('msg', 'msg', 'Messages', '4')}</nav>
<div class="cap">Work</div><nav class="nav">{a('jobs', 'jobs', 'Projects', tw='down' if job else 'chev')}{jobs}{a('buy', 'buy', 'Purchasing', tw='down' if buy else 'chev')}{buys}{a('sales', 'sales', 'Sales and Clients', tw='chev')}{a('acct', 'acct', 'Accounting', tw='chev')}{a('rep', 'reports', 'Reports', tw='chev')}</nav>
<div class="cap">Firm</div><nav class="nav">{a('set', 'gear', 'Company and Settings', tw='chev')}</nav>
<div class="who"><div class="av">{who[0]}</div><div><b>{who[1]}</b><span>{who[2]}</span></div>{ic('down', 16)}</div></aside>'''


def top(title, small='', crumb=None):
    c = ''
    if crumb:
        c = '<div class="crumb">' + f'{ic("chev", 14)}'.join(f'<span>{x}</span>' for x in crumb) + '</div>'
    return f'''<header class="top"><h1>{c or title}{f"<small>{small}</small>" if small else ""}</h1>
<div class="find">{ic('search', 16)}Search<kbd>⌘K</kbd></div><span class="btn">{ic('ask', 16)}Ask</span><span class="btn">{ic('plus', 16)}New</span></header>'''


def desk(railhtml, tophtml, body, bar=''):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>mock</title><style>{CSS}</style></head><body><div class="shell">{railhtml}<div class="main">{tophtml}<div class="page">{body}</div>{bar}</div></div></body></html>'


def phone(tophtml, body, foot):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=390"><title>mock</title><style>{CSS}</style></head><body><div class="ph">{tophtml}<div class="body">{body}</div>{foot}</div></body></html>'


def pnav(on):
    T = (('home', 'today', 'Today', '27'), ('jobs', 'jobs', 'Projects', '2'), ('cl', 'clients', 'Clients', ''), ('tasks', 'tasks', 'Tasks', ''), ('msg', 'msg', 'Messages', '4'))
    return '<nav class="pnav">' + ''.join(f'<span class="{"on" if k == on else ""}">{ic(i, 22)}{l}{f"<i>{n}</i>" if n else ""}</span>' for k, i, l, n in T) + '</nav>'


def ptop(title, small='', back=False, right='ask'):
    lead = f'<span class="ib">{ic("back", 22)}</span>' if back else f'<span class="ib">{ic("menu", 22)}</span>'
    r = f'<span class="ib o">{ic("search", 20)}</span><span class="btn sm">{ic("ask", 16)}Ask</span>' if right == 'ask' else ''
    return f'<header class="ptop">{lead}<h1>{title}{f"<small>{small}</small>" if small else ""}</h1>{r}</header>'


# ---------------------------------------------------------------- 1. Home
SINCE = [('Billed Ahead', '<a>121 State Street</a> has $66,470 billed ahead of the work on 7 lines. The client sees both on the portal.'),
         ('Client Waiting', '<a>Sarah Klein’s mail</a> has waited past the Standard’s 2 business hours.'),
         ('Schedule', '<a>206 Lenox</a> is slipping. Patch, skim &amp; paint starts 9/8, held by a late material, about 6 working days behind.')]
DEC = [('Laundry layout with new washer/dryer sizes', '121 State Street', '8/26', '8 days late'), ('Garden bedroom framing layout', '121 State Street', '8/31', '3 days late'),
       ('3rd floor paint colors and sheen', '206 Lenox', '9/1', '2 days late')]


def home_desk():
    since = '<section class="since"><div class="sheet" style="border:0"><header><h3>Since Yesterday <i>3 changes</i></h3><a>Ask About This</a></header></div><ul>' + ''.join(f'<li><span>{k}</span><span>{t}</span></li>' for k, t in SINCE) + '</ul></section>'
    r = ['<tr class="grp"><td colspan="6">Site Questions<i>1</i></td></tr>',
         '<tr class="sel"><td><b>Restoration crew (Tomas) did not show today</b><small>Asked by Angel</small></td><td>121 State Street</td><td>Today</td><td></td><td class="num"></td><td class="act"></td></tr>',
         '<tr class="grp"><td colspan="6">Decisions<i>3</i></td></tr>']
    for t, j, d, l in DEC:
        r.append(f'<tr><td><b>{t}</b></td><td>{j}</td><td>{d}</td><td><span class="late">{l}</span></td><td></td><td class="act"><span class="btn sm">Choose</span></td></tr>')
    r.append('<tr class="grp"><td colspan="6">Orders<i>1</i></td></tr>')
    r.append('<tr><td><b>Set the material portion: Additional tile prep</b><small>CO-2026-001</small></td><td>121 State Street</td><td>8/31</td><td><span class="late">3 days late</span></td><td></td><td class="act"><span class="btn sm">Open</span></td></tr>')
    r.append(f'<tr class="grp"><td colspan="4">Purchases to Bill Back<i>{len(BILLBACK)}</i></td><td class="num">{m(BB)}</td><td class="act"><span class="btn sm">Link to Lines</span></td></tr>')
    for t, j, a in BILLBACK:
        r.append(f'<tr><td>{t}</td><td>{j}</td><td></td><td></td><td class="num">{m(a)}</td><td></td></tr>')
    appr = f'''<section class="sheet"><header><h3>Approvals <i>24</i></h3></header><table><thead><tr><th>What</th><th>Project</th><th>Due</th><th>Late</th><th class="num">Amount</th><th></th></tr></thead><tbody>{''.join(r)}</tbody></table>
<div class="fold">{ic('down', 16)}Show 13 More Approvals</div></section>'''
    now = f'''<section class="sheet"><header><h3>Now <i>3</i></h3></header><table><thead><tr><th>What</th><th>Project</th><th>Kind</th><th>Late</th><th></th></tr></thead><tbody>
<tr><td><b>Sarah Klein: Fwd: 121 State St alteration agreement</b></td><td>121 State Street</td><td><span class="chip">{ic('mail', 14)}Mail</span></td><td><span class="late">1 day late</span></td><td class="act"><span class="btn sm">Reply</span></td></tr>
<tr><td><b>Robert Torres: the elevator booking for the millwork delivery</b></td><td>121 State Street</td><td><span class="chip">{ic('phone', 14)}Call</span></td><td><span class="late">1 day late</span></td><td class="act"><span class="btn sm">Call Back</span></td></tr>
<tr><td><b>Parlor kitchen + laundry millwork</b><small>PO-2026-048, Carlos Millwork. Promised 9/18, needed 9/2.</small></td><td>121 State Street</td><td><span class="chip">{ic('truck', 14)}Order</span></td><td><span class="late">1 day late</span></td><td class="act"><span class="btn sm">Move the Task</span></td></tr>
</tbody></table></section>'''
    panel = f'''<aside class="panel"><span class="chip">Site Question</span><h3>Restoration crew (Tomas) did not show today</h3>
<dl class="kv"><dt>Asked By</dt><dd>Angel</dd><dt>Project</dt><dd>121 State Street</dd><dt>Answer By</dt><dd>Today</dd><dt>Standard</dt><dd>Internal messages are answered the same business day.</dd><dt>Principle</dt><dd>Schedule</dd></dl>
<div class="stack"><span class="btn lead wide">Answer</span><div class="pair"><span class="btn">Open the Record</span><span class="btn">Ask About This</span></div></div></aside>'''
    body = f'''<div class="tb" style="grid-template-columns:1.5fr 1fr 1fr 1fr 1fr"><div class="name"><label>Thursday, September 3</label><b>Where the Firm Stands</b></div>
<div class="big"><label>Jobs With Late Items</label><b>2</b></div><div class="big"><label>Waiting on Client</label><b>1</b></div><div class="big"><label>Site Questions</label><b>2</b></div><div class="big"><label>Caught for You</label><b>62</b></div></div>
<div class="headrow"><div class="seg"><span class="on">Today <i>27</i></span><span>Approvals <i>24</i></span><span>Coming Up <i>6</i></span></div></div>
<div class="cols" style="grid-template-columns:minmax(0,1fr) 340px"><div class="stack" style="gap:22px">{since}{appr}{now}</div>{panel}</div>'''
    return desk(rail('home'), top('Today'), body)


def home_phone():
    since = '<section class="since"><div class="sheet" style="border:0"><header style="padding:11px 14px 9px"><h3>Since Yesterday <i>3 changes</i></h3></header></div><ul>' + ''.join(f'<li><span>{k}</span><span>{t}</span></li>' for k, t in SINCE) + '</ul></section>'
    rows = ['<div class="g">Approvals<i>24</i></div>', '<div class="g" style="background:var(--paper);border-top:0">Site Questions<i>1</i></div>',
            f'<div class="rw"><div><b>Restoration crew (Tomas) did not show today</b><small>Asked by Angel</small><small>121 State Street</small></div><div class="r">Today</div><span class="btn lead wide full">Answer</span></div>',
            '<div class="g" style="background:var(--paper)">Decisions<i>3</i></div>']
    for t, j, d, l in DEC:
        rows.append(f'<div class="rw"><div><b>{t}</b><small>{j}</small></div><div class="r"><span class="late">{l}</span><small>Due {d}</small></div></div>')
    rows.append('<div class="g" style="background:var(--paper)">Orders<i>1</i></div>')
    rows.append('<div class="rw"><div><b>Set the material portion: Additional tile prep</b><small>121 State Street</small></div><div class="r"><span class="late">3 days late</span><small>Due 8/31</small></div></div>')
    rows.append(f'<div class="g" style="background:var(--paper)">Purchases to Bill Back<i>{len(BILLBACK)}</i><b>{m(BB)}</b></div>')
    rows.append(f'<div class="rw"><div><b>121 State Street</b><small>3 purchases</small></div><div class="r">{m(9889 + 418 + 119)}</div></div>')
    rows.append(f'<div class="rw"><div><b>45 Cranberry St</b><small>3 purchases</small></div><div class="r">{m(2068 + 488 + 3509)}</div></div>')
    rows.append(f'<div class="rw"><div><b>Show 13 More Approvals</b></div><div class="go">{ic("down", 18)}</div></div>')
    rows.append('<div class="g">Now<i>3</i></div>')
    for t, k, l in (('Sarah Klein: Fwd: 121 State St alteration agreement', 'Mail', '1 day late'), ('Robert Torres: the elevator booking for the millwork delivery', 'Call', '1 day late'),
                    ('Parlor kitchen + laundry millwork', 'Order', '1 day late')):
        rows.append(f'<div class="rw"><div><b>{t}</b><small>121 State Street</small></div><div class="r"><span class="late">{l}</span><small>{k}</small></div></div>')
    body = f'<div class="seg"><span class="on">Today <i>27</i></span><span>Approvals <i>24</i></span><span>Coming Up <i>6</i></span></div>{since}<div class="rows">{"".join(rows)}</div>'
    return phone(ptop('Today', 'Thursday, September 3'), body, pnav('home'))


# ---------------------------------------------------------------- 2. One project
NEXT = [('Today', 'Morning huddle'), ('Tomorrow', 'Friday client update'), ('Tomorrow', 'Site walk and budget vs. actual'), ('Tomorrow', 'Exposed-beam ceiling: confirm 3" drop vs. 2" on plan'),
        ('Mon', 'Shop drawings for the parlor bookcases'), ('Tue', 'DOB 2nd fl bathroom plumbing inspection (existing)')]
PLANS = [('A-100', 'Rev B', 'Garden floor plan'), ('A-102', 'Rev B', 'Garden bedroom and rear extension plan'), ('A-110', 'Rev A', 'Parlor and third floor plans'),
         ('A-201', 'Rev B', 'Garden kitchen plan and elevations'), ('A-202', 'Rev C', 'Parlor kitchen and laundry elevations')]
JTABS = ['Overview', 'Schedule', 'Contract and Billing', 'Budget', 'Purchasing', 'Decisions', 'Site', 'Documents']


def jobhead(on='Overview'):
    return f'''<div class="tb" style="grid-template-columns:repeat(7,auto)"><div class="name"><label>Project</label><div class="row"><b>121 State Street</b>{ic('down', 18)}</div></div>
<div><label>Client</label><b>Sarah &amp; David Klein</b></div><div><label>Scope</label><b>Garden unit + 3rd floor</b></div><div><label>Day</label><b>4 of 47</b></div>
<div><label>Finish</label><b>Wed, Nov 4</b><small class="done">On target</small></div><div><label>Contract</label><b>$491,200</b></div><div><label>Margin at Completion</label><b>21%</b><small>Plan 22%</small></div></div>
<div class="headrow"><div class="tabs" style="flex:1">{''.join(f'<span class="{"on" if t == on else ""}">{t}</span>' for t in JTABS)}</div></div>'''


def proj_desk():
    nums = '''<div class="tb" style="grid-template-columns:repeat(4,1fr);border-top-width:1px"><div class="big"><label>At Risk</label><b class="late" style="font-weight:700">5</b></div><div class="big"><label>Approvals for You</label><b>13</b></div>
<div class="big"><label>Materials Late</label><b class="late" style="font-weight:700">11</b></div><div class="big"><label>Ready to Bill</label><b>$12,651</b></div></div>'''
    over = f'''<section class="sheet"><header><h3>Over Budget <i>1</i></h3></header><table><thead><tr><th style="width:38%">Estimate Line</th><th>Bill</th><th class="num">Budget</th><th class="num">Actual</th><th class="num">Over</th><th></th></tr></thead><tbody>
<tr><td><b>3. Windows — front &amp; rear façade</b></td><td class="k">WW-2026-118<small>Window Works</small></td><td class="num">$29,700</td><td class="num">$33,500</td><td class="num"><span class="late">+$3,800</span></td><td class="act"><span class="btn sm lead">Review</span></td></tr></tbody></table>
<div class="note">Money over budget is money that cannot go to raises, bonuses, more staff, charity or the client’s extras.</div></section>'''
    dec = '''<section class="sheet"><header><h3>Decisions Late <i>2</i></h3></header><table><thead><tr><th style="width:34%">Decision</th><th style="width:27%">Holding Up</th><th>Waiting On</th><th>Due</th><th>Late</th><th></th></tr></thead><tbody>
<tr><td><b>Garden bedroom framing layout</b></td><td class="w">Framing &amp; blocking, garden bedroom</td><td>Architect or designer</td><td>8/31</td><td><span class="late">3 days</span></td><td class="act"><span class="btn sm">Get an Answer</span></td></tr>
<tr><td><b>2nd fl bathroom finishes re-review with client</b></td><td class="w">Rough plumbing</td><td>Client</td><td>9/2</td><td><span class="late">1 day</span></td><td class="act"><span class="btn sm">Get an Answer</span></td></tr></tbody></table></section>'''
    orders = '''<section class="sheet"><header><h3>Orders Late <i>2</i></h3></header><table><thead><tr><th style="width:32%">Item</th><th style="width:30%">Holding Up</th><th>Needed on Site</th><th>Promised</th><th></th></tr></thead><tbody>
<tr><td><b>Insulation</b></td><td class="w">Rough inspection &amp; insulation</td><td>9/11</td><td><span class="late">9/16</span></td><td class="act"><span class="btn sm">Expedite</span></td></tr>
<tr><td><b>White oak flooring (3rd fl)</b></td><td class="w">Finish flooring</td><td>10/2</td><td><span class="late">10/5</span></td><td class="act"><span class="btn sm">Expedite</span></td></tr></tbody></table></section>'''
    nxt = '<section class="sheet"><header><h3>Next Up</h3><a>Tasks on This Job</a></header><table><thead><tr><th>When</th><th>What</th></tr></thead><tbody>' + ''.join(f'<tr><td class="mute">{w}</td><td class="w">{t}</td></tr>' for w, t in NEXT) + '</tbody></table></section>'
    bill = '''<section class="sheet"><header><h3>Ready to Bill</h3></header><div style="padding:0 16px 16px"><p style="font-size:22px;font-weight:700;letter-spacing:-.01em">$12,651</p><p class="mute" style="margin:2px 0 12px">Measured work on 2 lines: Framing and Electrical.</p><span class="btn wide">Draft the Application</span></div></section>'''
    plans = '<section class="sheet"><header><h3>Pinned Plans <i>17 current</i></h3><a>All Drawings</a></header><table><thead><tr><th>Sheet</th><th>Rev</th><th>Title</th></tr></thead><tbody>' + ''.join(f'<tr><td class="k"><b>{a}</b></td><td>{b.replace("Rev ", "")}</td><td class="w">{c}</td></tr>' for a, b, c in PLANS) + '</tbody></table></section>'
    body = f'''{jobhead()}<div class="headrow"><h2>Overview <i>what on this job needs you, and what is next</i></h2><span class="btn">{ic('ask', 16)}Ask About This Job</span><span class="btn">{ic('plus', 16)}New for This Job</span></div>
{nums}<div class="cols" style="grid-template-columns:minmax(0,1fr) 372px"><div class="stack" style="gap:22px">{over}{dec}{orders}</div><div class="stack" style="gap:22px">{nxt}{bill}{plans}</div></div>'''
    return desk(rail('p121', job=True), top('', crumb=['Projects', '121 State Street', 'Overview']), body)


def secs(on):
    I = ['today', 'sched', 'doc', 'budget', 'buy', 'decide', 'site', 'doc']
    return '<div class="secs">' + ''.join(f'<span class="{"on" if t == on else ""}">{ic(i, 20)}{t}</span>' for t, i in zip(JTABS, I)) + '</div>'


def proj_phone():
    tb = '''<div class="tb"><div><label>Client</label><b>Sarah &amp; David Klein</b></div><div><label>Finish</label><b>Wed, Nov 4</b><small class="done">On target</small></div>
<div><label>Day</label><b>4 of 47</b></div><div><label>Margin at Completion</label><b>21%</b><small>Plan 22%</small></div></div>'''
    nums = '''<div class="tb" style="border-top-width:1px"><div class="big"><label>At Risk</label><b class="late" style="font-weight:700">5</b></div><div class="big"><label>Approvals for You</label><b>13</b></div>
<div class="big"><label>Materials Late</label><b class="late" style="font-weight:700">11</b></div><div class="big"><label>Ready to Bill</label><b>$12,651</b></div></div>'''
    rows = f'''<div class="rows"><div class="g">Over Budget<i>1</i></div>
<div class="rw"><div><b>3. Windows — front &amp; rear façade</b><small>Bill WW-2026-118, Window Works</small></div><div></div>
<div class="facts full" style="margin-top:8px"><div><label>Budget</label><b>$29,700</b></div><div><label>Actual</label><b>$33,500</b></div><div><label>Over</label><b class="late">+$3,800</b></div></div><span class="btn lead wide full">Review</span></div>
<div class="g">Decisions Late<i>2</i></div>
<div class="rw"><div><b>Garden bedroom framing layout</b></div><div class="r"><span class="late">3 days</span></div><div class="facts two full" style="margin-top:8px"><div><label>Holding Up</label><b>Framing, garden bedroom</b></div><div><label>Waiting On</label><b>Architect or designer</b></div></div></div>
<div class="rw"><div><b>2nd fl bathroom finishes re-review with client</b></div><div class="r"><span class="late">1 day</span></div><div class="facts two full" style="margin-top:8px"><div><label>Holding Up</label><b>Rough plumbing</b></div><div><label>Waiting On</label><b>Client</b></div></div></div>
<div class="g">Orders Late<i>2</i></div>
<div class="rw"><div><b>Insulation</b></div><div></div><div class="facts full" style="margin-top:8px;grid-template-columns:auto auto 1fr"><div><label>Needed</label><b>9/11</b></div><div><label>Promised</label><b class="late">9/16</b></div><div><label>Holding Up</label><b>Rough inspection</b></div></div></div>
<div class="rw"><div><b>White oak flooring (3rd fl)</b></div><div></div><div class="facts full" style="margin-top:8px;grid-template-columns:auto auto 1fr"><div><label>Needed</label><b>10/2</b></div><div><label>Promised</label><b class="late">10/5</b></div><div><label>Holding Up</label><b>Finish flooring</b></div></div></div></div>'''
    nxt = '<div class="rows"><div class="g">Next Up</div>' + ''.join(f'<div class="rw" style="grid-template-columns:76px minmax(0,1fr);min-height:48px"><div class="mute">{w}</div><div>{t}</div></div>' for w, t in NEXT[:4]) + '</div>'
    body = tb + secs('Overview') + nums + rows + nxt
    return phone(ptop('121 State Street', 'Projects', back=True), body, pnav('jobs'))


# ---------------------------------------------------------------- 3. An estimate through to a purchase order
def esthead(state, cls=''):
    return f'''<div class="tb" style="grid-template-columns:repeat(6,auto)"><div class="name"><label>Estimate</label><div class="row"><b>EST-2026-014</b><span class="chip {cls}">{state}</span></div></div>
<div><label>Client</label><b>Sarah &amp; David Klein</b></div><div><label>Project</label><b>121 State Street</b></div><div><label>Title</label><b>Garden unit + 3rd floor renovation</b></div>
<div><label>Date</label><b>Wed, Jul 15</b></div><div><label>Valid Until</label><b>Sat, Aug 15</b></div></div>'''


def steps(n):
    S = ['Lines', 'Terms', 'Review and Send']
    out = ''
    for i, s in enumerate(S, 1):
        cls = 'on' if i == n else ('ok' if i < n else '')
        out += f'<span class="{cls}"><b>{ic("check", 13) if i < n else i}</b>{s}</span>'
    return f'<div class="steps">{out}</div>'


def est_a_desk():
    rows = ''
    for n, item, scope, q, u, r, c, _, _ in LINES:
        mg = round((q * r - c) / (q * r) * 100)
        rows += f'<tr><td class="mute">{n}</td><td><b>{item}</b>{f"<small>{scope}</small>" if scope else ""}</td><td class="num">{q}</td><td>{u}</td><td class="num">{m(r)}</td><td class="num"><b>{m(q * r)}</b></td><td class="num intl">{m(c)}</td><td class="num">{mg}%</td></tr>'
    rows += f'<tr><td class="mute">14</td><td><span class="inp focus">Type an item, or pick one from the Item Library</span></td><td class="num"><span class="inp" style="width:52px;margin-left:auto">1</span></td><td><span class="inp" style="width:48px">ls</span></td><td class="num"><span class="inp" style="width:92px;margin-left:auto"></span></td><td class="num mute">$0</td><td class="num intl"><span class="inp" style="width:92px;margin-left:auto"></span></td><td class="num mute"></td></tr>'
    tbl = f'''<section class="sheet"><table><thead><tr><th colspan="6" style="border-bottom:0;padding-bottom:0;color:var(--ink)">The Client Sees</th><th colspan="2" class="intl" style="border-bottom:0;padding-bottom:0;color:var(--ink)">Internal, Never Printed</th></tr>
<tr><th>#</th><th>Item</th><th class="num">Qty</th><th>Unit</th><th class="num">Rate</th><th class="num">Amount</th><th class="num intl">Cost</th><th class="num">Margin</th></tr></thead><tbody>{rows}</tbody></table>
<div class="fold" style="gap:10px"><span class="btn sm">{ic('plus', 14)}Add Line</span><span class="btn sm">Add From the Item Library</span></div></section>'''
    bar = f'''<div class="bar"><div class="sum"><div><label>Lines</label><b>{len(LINES)}</b></div><div><label>Total</label><b>{m(TOTAL)}</b></div><div><label>Cost</label><b>{m(COST)}</b></div><div><label>Margin</label><b>{MARGIN}%</b></div><div><label>Saved</label><b style="font-weight:500;font-size:14px">Every change saves itself</b></div></div>
<span class="btn">Print or PDF</span><span class="btn lead">Continue to Terms</span></div>'''
    body = f'{esthead("Draft")}<div class="headrow">{steps(1)}</div>{tbl}'
    return desk(rail('p121', job=True), top('', crumb=['121 State Street', 'Contract and Billing', 'Estimate EST-2026-014']), body, bar)


def chk(ok, k, v, extra=''):
    icon = f'<span class="done">{ic("check", 18)}</span>' if ok else f'<span class="wait">{ic("alert", 18)}</span>'
    return f'<li>{icon}<span>{k}</span><div>{v}{extra}</div></li>'


def est_b_desk():
    prow = ''.join(f'<tr><td>{n}</td><td>{item}</td><td class="num">{m(q * r)}</td></tr>' for n, item, _, q, _, r, *_ in LINES)
    paper = f'''<div class="paper"><div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:14px"><div><div class="mute">SmartDesign, 214 Court Street, Brooklyn, NY 11201</div><h4>Estimate EST-2026-014</h4>
<div>Bill to: <b>Sarah &amp; David Klein</b>, 121 State Street, Brooklyn, NY 11201</div><div>Garden unit + 3rd floor renovation. Wed, Jul 15, valid to Sat, Aug 15.</div></div><div class="num"><div class="mute">Total</div><div style="font-size:20px;font-weight:800">{m(TOTAL)}</div></div></div>
<table><thead><tr><th>#</th><th>Item</th><th class="num">Amount</th></tr></thead><tbody>{prow}<tr class="tot"><td></td><td>Total</td><td class="num">{m(TOTAL)}</td></tr></tbody></table>
<p style="margin-top:12px"><b>Allowances.</b> Tile $18/sf, plumbing fixtures $9,500, lighting $7,200.</p><p style="margin-top:4px"><b>Terms.</b> 20% deposit; progress billing monthly; 10% retainage.</p></div>'''
    checks = f'''<section class="sheet"><header><h3>Before It Goes <i>4 of 5 ready</i></h3></header><div style="padding:0 16px 8px"><ul class="checks">
{chk(True, 'Costs', 'Every line has a cost: 13 of 13.')}{chk(True, 'Margin', '22%. The plan is 22%.')}{chk(True, 'Allowances', 'Three named: tile, plumbing fixtures, lighting.')}{chk(True, 'Terms', '20% deposit, monthly progress billing, 10% retainage.')}
{chk(False, 'Scope', 'Scope, inclusions and exclusions are blank. The client would sign without them.', '<div style="margin-top:8px"><span class="btn sm">Write Them</span></div>')}</ul></div></section>'''
    send = f'''<section class="sheet"><header><h3>Send</h3></header><div style="padding:0 16px 16px" class="stack"><div class="field"><label>To</label><span class="inp">sarah.klein@example.com</span></div>
<div class="field"><label>Subject</label><span class="inp" style="height:auto;line-height:1.4;padding:7px 9px">Estimate EST-2026-014: Garden unit + 3rd floor renovation</span></div>
<div class="field"><label>Message</label><span class="inp" style="height:76px;line-height:1.45;padding:8px 9px">Sarah and David, the estimate for the garden unit and third floor is attached. I am glad to walk through it with you.</span></div>
<span class="btn lead wide" style="margin-top:6px">Send to Client</span><div class="pair"><span class="btn">Print or PDF</span><span class="btn">Record It Sent Another Way</span></div>
<p class="mute" style="font-size:13px">Sending records who sent it and when, and marks the estimate Sent.</p></div></section>'''
    body = f'''{esthead("Draft")}<div class="headrow">{steps(3)}</div><div class="cols" style="grid-template-columns:minmax(0,1fr) 400px"><div><div class="headrow" style="margin-bottom:10px"><h2 style="font-size:15px">What the Client Sees</h2></div>{paper}</div><div class="stack" style="gap:22px">{checks}{send}</div></div>'''
    return desk(rail('p121', job=True), top('', crumb=['121 State Street', 'Contract and Billing', 'Estimate EST-2026-014']), body)


def buy_c_desk():
    rows = ''
    for n, item, _, q, u, r, c, s, po in LINES:
        left = c - s
        sel = n == 7
        box = f'<span style="color:var(--ink)">{ic("boxon" if sel else "box", 20)}</span>' if left > 0 else ''
        leftc = f'<span class="late">Over by {m(-left)}</span>' if left < 0 else (m(left) if left else '$0')
        rows += f'<tr class="{"sel" if sel else ""}"><td style="width:1%">{box}</td><td class="mute">{n}</td><td><b>{item}</b></td><td class="num">{m(c)}</td><td class="num">{m(s) if s else "<span class=mute>$0</span>"}</td><td class="num">{leftc}</td><td>{po or "<span class=mute>None yet</span>"}</td></tr>'
    rows += f'<tr class="tot"><td></td><td></td><td>13 lines</td><td class="num">{m(COST)}</td><td class="num">{m(SPENT)}</td><td class="num">{m(COST - SPENT)}</td><td></td></tr>'
    track = ''.join(f'<span class="ok"><b>{ic("check", 13)}</b>{s}</span>' for s in ('Draft', 'Sent', 'Signed', 'Contract and Schedule of Values'))
    tbl = f'''<section class="sheet"><table><thead><tr><th></th><th>#</th><th>Estimate Line</th><th class="num">Budget</th><th class="num">Spent or Committed</th><th class="num">Left to Buy</th><th>Purchase Orders</th></tr></thead><tbody>{rows}</tbody></table></section>'''
    bar = f'''<div class="bar"><div class="sum"><div><label>Selected</label><b>1 line</b></div><div><label>Line</label><b>7. Tile — two baths</b></div><div><label>Left to Buy</label><b>$22,550</b></div></div>
<span class="btn">Ask for Quotes</span><span class="btn lead">Order 1 Line</span></div>'''
    body = f'''{esthead("Signed", "done").replace("<label>Valid Until</label><b>Sat, Aug 15</b>", "<label>Total</label><b>$485,000</b>")}<div class="headrow"><div class="steps">{track}</div></div>
<div class="headrow"><div class="tabs" style="flex:1"><span>Lines</span><span class="on">Buying</span><span>Billing</span></div></div>
<div class="headrow"><h2>Buy From This Estimate <i>tick the lines, then order or ask for quotes</i></h2></div>{tbl}'''
    return desk(rail('p121', job=True), top('', crumb=['121 State Street', 'Contract and Billing', 'Estimate EST-2026-014']), body, bar)


PO_CHECKS = [(True, 'Price', '$12.50 per sf, the same as PO-2026-041 from Nemo Tile.'), (True, 'Line Budget', '$26,800 budget, $4,250 spent, $750 this order. $21,800 left after it.'),
             (True, 'Three Quotes', 'Not needed. The order is under $2,500.'), (True, 'Approval', 'Under $10,000, so the coordinator issues it.'), (True, 'At the Shop', 'None in stock.')]


def po_d_desk():
    head = f'''<div class="tb" style="grid-template-columns:repeat(6,auto)"><div class="name"><label>Purchase Order</label><div class="row"><b>PO-2026-049</b><span class="chip">Draft</span></div></div>
<div><label>Vendor</label><b>Nemo Tile</b><small>Last order PO-2026-041</small></div><div><label>Project</label><b>121 State Street</b></div><div><label>From</label><b>EST-2026-014, line 7</b><small>Tile — two baths</small></div>
<div><label>Needed on Site</label><b>Mon, Sep 14</b></div><div><label>Terms</label><b>2/10 NET 30</b></div></div>'''
    tbl = f'''<section class="sheet"><header><h3>Lines <i>1</i></h3></header><table><thead><tr><th>#</th><th style="width:34%">Item</th><th>Estimate Line</th><th class="num">Qty</th><th>Unit</th><th class="num">Price</th><th class="num">Amount</th></tr></thead><tbody>
<tr><td class="mute">1</td><td class="k"><b>Calacatta porcelain 12x24</b></td><td>7. Tile — two baths</td><td class="num"><span class="inp" style="width:64px;margin-left:auto">{PO_QTY}</span></td><td>sf</td><td class="num"><span class="inp" style="width:84px;margin-left:auto">{m(PO_PRICE, True)}</span></td><td class="num"><b>{m(PO_AMT, True)}</b></td></tr>
<tr class="tot"><td></td><td>Subtotal</td><td></td><td></td><td></td><td></td><td class="num">{m(PO_AMT, True)}</td></tr></tbody></table>
<div class="fold" style="gap:10px"><span class="btn sm">{ic('plus', 14)}Add Line</span><span class="mute" style="font-weight:500">Tax follows the vendor’s record. Deliver to 121 State Street, curb or shipped.</span></div></section>'''
    checks = '<section class="sheet"><header><h3>Checks <i>5 of 5 clear</i></h3></header><div style="padding:0 16px 8px"><ul class="checks">' + ''.join(chk(o, k, v) for o, k, v in PO_CHECKS) + '</ul></div></section>'
    bar = f'''<div class="bar"><div class="sum"><div><label>Vendor</label><b>Nemo Tile</b></div><div><label>Subtotal</label><b>{m(PO_AMT, True)}</b></div><div><label>After Issuing</label><b style="font-weight:500;font-size:14px">The mail to Nemo Tile is drafted for you to send</b></div></div>
<span class="btn">Save Draft</span><span class="btn lead">Issue Purchase Order</span></div>'''
    body = f'{head}<div class="cols" style="grid-template-columns:minmax(0,1fr) 400px">{tbl}{checks}</div>'
    return desk(rail('po', who=('C', 'Chen', 'Coordinator'), buy=True), top('', crumb=['Purchasing', 'Purchase Orders', 'New Purchase Order']), body, bar)


def est_a_phone():
    tb = '''<div class="tb"><div class="name full"><label>Estimate</label><div class="row"><b>EST-2026-014</b><span class="chip">Draft</span></div></div><div><label>Client</label><b>Sarah &amp; David Klein</b></div><div><label>Template</label><b>Construction</b></div>
<div><label>Date</label><b>Wed, Jul 15</b></div><div><label>Valid Until</label><b>Sat, Aug 15</b></div></div>'''
    rows = '<div class="rows"><div class="g">Lines<i>13</i><b style="font-weight:500;color:var(--ink3)">Cost and margin are never printed</b></div>'
    for n, item, _, q, u, r, c, _, _ in LINES[:6]:
        mg = round((q * r - c) / (q * r) * 100)
        rows += f'<div class="rw"><div><b>{n}. {item}</b></div><div class="r">{m(q * r)}</div><div class="facts four full" style="margin-top:8px"><div><label>Qty</label><b>{q} {u}</b></div><div><label>Rate</label><b>{m(r)}</b></div><div><label>Cost</label><b>{m(c)}</b></div><div><label>Margin</label><b>{mg}%</b></div></div></div>'
    rows += f'<div class="rw"><div><b>Show 7 More Lines</b></div><div class="go">{ic("down", 18)}</div></div></div>'
    foot = f'''<div class="pbar"><div class="sum"><span>Total <b>{m(TOTAL)}</b></span><span>Margin <b>{MARGIN}%</b></span><span>Saved</span></div><div class="pair"><span class="btn">{ic('plus', 16)}Add Line</span><span class="btn lead">Continue to Terms</span></div></div>'''
    return phone(ptop('Estimate', '121 State Street', back=True, right=''), tb + steps(1) + rows, foot)


def est_b_phone():
    checks = '<div class="rows"><div class="g">Before It Goes<i>4 of 5 ready</i></div><div style="padding:2px 14px 6px"><ul class="checks">' + chk(False, 'Scope', 'Scope, inclusions and exclusions are blank. The client would sign without them.', '<div style="margin-top:8px"><span class="btn sm">Write Them</span></div>') + \
        chk(True, 'Costs', 'Every line has a cost: 13 of 13.') + chk(True, 'Margin', '22%. The plan is 22%.') + chk(True, 'Allowances', 'Three named: tile, plumbing fixtures, lighting.') + chk(True, 'Terms', '20% deposit, monthly progress billing, 10% retainage.') + '</ul></div></div>'
    send = f'''<div class="rows"><div class="g">Send</div><div class="stack" style="padding:12px 14px 14px"><div class="field"><label>To</label><span class="inp" style="height:44px;line-height:42px">sarah.klein@example.com</span></div>
<div class="field"><label>Subject</label><span class="inp" style="height:auto;line-height:1.4;padding:10px 9px">Estimate EST-2026-014: Garden unit + 3rd floor renovation</span></div></div>
<div class="rw"><div><b>See What the Client Sees</b><small>13 lines, {m(TOTAL)}</small></div><div class="go">{ic("chev", 18)}</div></div></div>'''
    foot = '''<div class="pbar"><div class="pair"><span class="btn">Print or PDF</span><span class="btn lead">Send to Client</span></div></div>'''
    return phone(ptop('Estimate EST-2026-014', 'Draft', back=True, right=''), steps(3) + checks + send, foot)


def buy_c_phone():
    tb = f'''<div class="tb"><div class="name full"><label>Estimate</label><div class="row"><b>EST-2026-014</b><span class="chip done">Signed</span></div></div><div><label>Total</label><b>{m(TOTAL)}</b></div><div><label>Left to Buy</label><b>{m(COST - SPENT)}</b></div></div>'''
    rows = '<div class="rows"><div class="g">Buy From This Estimate<i>13 lines</i></div>'
    for n, item, _, q, u, r, c, s, po in [LINES[5], LINES[6], LINES[7], LINES[8], LINES[9]]:
        left = c - s
        box = f'<span style="color:var(--ink)">{ic("boxon" if n == 7 else "box", 22)}</span>' if left > 0 else '<span style="width:22px;display:block"></span>'
        lf = f'<b class="late">Over {m(-left)}</b>' if left < 0 else f'<b>{m(left)}</b>'
        rows += f'''<div class="rw" style="grid-template-columns:auto minmax(0,1fr);{"background:var(--well);box-shadow:inset 3px 0 0 var(--ink)" if n == 7 else ""}">{box}<div><b>{n}. {item}</b>{f"<small>{po}</small>" if po else ""}</div>
<div class="facts full"><div><label>Budget</label><b>{m(c)}</b></div><div><label>Spent</label><b>{m(s)}</b></div><div><label>Left to Buy</label>{lf}</div></div></div>'''
    rows += '</div>'
    foot = '''<div class="pbar"><div class="sum"><span>1 line <b>7. Tile — two baths</b></span><span><b>$22,550</b> left</span></div><div class="pair"><span class="btn">Ask for Quotes</span><span class="btn lead">Order 1 Line</span></div></div>'''
    return phone(ptop('Estimate', '121 State Street', back=True, right=''), tb + '<div class="seg"><span>Lines</span><span class="on">Buying</span><span>Billing</span></div>' + rows, foot)


def po_d_phone():
    tb = '''<div class="tb"><div class="name full"><label>Purchase Order</label><div class="row"><b>PO-2026-049</b><span class="chip">Draft</span></div></div><div><label>Vendor</label><b>Nemo Tile</b><small>Last order PO-2026-041</small></div><div><label>Project</label><b>121 State Street</b></div>
<div><label>Needed on Site</label><b>Mon, Sep 14</b></div><div><label>Terms</label><b>2/10 NET 30</b></div></div>'''
    line = f'''<div class="rows"><div class="g">Lines<i>1</i></div><div class="rw"><div><b>Calacatta porcelain 12x24</b><small>For 7. Tile — two baths</small></div><div class="r">{m(PO_AMT, True)}</div>
<div class="facts full"><div><label>Qty</label><b>{PO_QTY}</b></div><div><label>Unit</label><b>sf</b></div><div><label>Price</label><b>{m(PO_PRICE, True)}</b></div></div></div>
<div class="rw"><div><b>Add Line</b></div><div class="go">{ic("plus", 18)}</div></div></div>'''
    checks = '<div class="rows"><div class="g">Checks<i>5 of 5 clear</i></div><div style="padding:2px 14px 6px"><ul class="checks">' + ''.join(chk(o, k, v) for o, k, v in PO_CHECKS) + '</ul></div></div>'
    foot = f'''<div class="pbar"><div class="sum"><span>Subtotal <b>{m(PO_AMT, True)}</b></span><span>Nemo Tile</span></div><div class="pair"><span class="btn">Save Draft</span><span class="btn lead">Issue Purchase Order</span></div></div>'''
    return phone(ptop('New Purchase Order', 'Purchasing', back=True, right=''), tb + line + checks, foot)


PAGES = {'1_home_d': home_desk, '1_home_p': home_phone, '2_project_d': proj_desk, '2_project_p': proj_phone, '3a_estimate_d': est_a_desk, '3a_estimate_p': est_a_phone,
         '3b_send_d': est_b_desk, '3b_send_p': est_b_phone, '3c_buy_d': buy_c_desk, '3c_buy_p': buy_c_phone, '3d_po_d': po_d_desk, '3d_po_p': po_d_phone}
if __name__ == '__main__':
    os.makedirs(D + 'erp', exist_ok=True)
    for k, f in PAGES.items():
        open(D + 'erp/' + k + '.html', 'w', encoding='utf-8').write(f())
    print('wrote', len(PAGES), 'pages; totals tie:', m(TOTAL), m(COST), m(SPENT), m(COST - SPENT), f'{MARGIN}%')
