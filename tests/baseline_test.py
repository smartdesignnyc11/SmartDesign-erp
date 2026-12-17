"""Pins the figures the round-4 build produced (app day 2026-09-03, owner). If a change moves one,
it must be on purpose: update the number here and say why in the commit."""
import asyncio, sys
from harness import *
async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_app(p)
        await sign_in(pg, 'u_owner')
        r = await pg.evaluate("""() => {
          const pl = companyPL(['2026-01-01', today()]);
          const rtb = readyToBill();
          return {
            today: today(),
            income: Math.round(pl.income), net: Math.round(pl.net),
            rtb: rtb.amount, rtbN: rtb.n, held: rtb.held.length,
            badges: Object.fromEntries(['jobs','sales','buy','money','billing'].map(g => [g, needs(g)])),
            owe: paAsk('how much do we owe vendors').headline,
            po: paAsk('PO-2026-047').headline,
            users: ['u_owner','u_alan','u_chen','u_angel','u_alberto','u_alex','u_klein','u_cambri','u_sarah','u_billing','u_controller']
                     .filter(u => !(DB.users || []).some(x => x.id === u)),
          };
        }""")
        c.ok(r['today'] == '2026-09-03', f"app day {r['today']}")
        # truthpct (BACKLOG §1.2): the EAC rolls up by estimate line, so 121 State earns $1,532.47 less this year
        # (EAC $384,087.50 -> $388,887.50). Income 144292 -> 142759, net -3797 -> -5330.
        # lane F (11-12, one EAC for a job): 121 State's $1,466.05 on no estimate line (37.92 crew hours clocked to code 12) is in its estimate at
        # completion ($388,887.50 -> $390,353.55), so it earns $460.55 less. Income 142759 -> 142299, net -5330 -> -5790.
        # Alan's 12-16 rule (only approved hours post to job cost; process rule 8): 121 State's four submitted 9/3 days
        # (30.07 h, $1,365.27) leave its cost to date, so it earns $1,528.23 less. Income 142299 -> 140770, net -5790 -> -7319.
        c.ok(r['income'] == 140770, f"YTD income {r['income']} (was 142299 before the 12-16 rule, 142759 before lane F, 144292 before truthpct)")
        c.ok(r['net'] == -7319, f"YTD net {r['net']} (was -5790 before the 12-16 rule, -5330 before lane F, -3797 before truthpct)")
        # leaks (BACKLOG 1.5 #2): a job is held per line, never whole. 121 State's measured framing and electrical
        # ($12,651.25) were held because the job is billed ahead on the WIP schedule; they now propose an application:
        # ready to bill 20980 / 2 rows / 1 held -> 33631.25 / 3 rows / 0 held, and Billing's badge 2 -> 3.
        # leaks (BACKLOG 1.5 #1): the windows line floats $13,968.74 of materials bought and delivered beyond what
        # the Kleins have been billed for it; it is a row to bill as stored materials: 33631.25 / 3 -> 47599.99 / 4,
        # and Billing's badge 3 -> 4.
        # chain (2026-10-11): what a line has billed is read in dollars, line by line, not as the sum of its percentages
        # rounded to two places (51.67% of $37,800 overstated the windows line's billing by $1.25): the floated windows
        # row is $13,969.99, not $13,968.74, so 47599.99 -> 47601.24. Less the seed's 6.5 designer hours dated 9/4
        # (a day not yet worked, read as ready to bill), removed by pilotfix2: 46301.24.
        # lane 1, round one (TRIAGE class 2's accept, 2026-10-26): the queue proposes nothing on a job billed ahead of
        # the work. 121 State is billed $66,470 ahead line by line, so its application ($12,651.25) and the windows'
        # stored materials (now $10,169.99, delivered less billed: the disputed $3,800 never bills) are held rows with
        # the reason: 46301.24 / 4 rows / 0 held -> 19680 / 2 rows / 2 held.
        # lane 1, round three (2026-10-26, the month walk's E248): holding the whole application left measured work
        # unbilled. A job billed ahead on the whole still bills every line behind its measure and holds only the lines
        # ahead (at 0), so 121 State's application ($12,651.25: framing and electrical) is ready again, with the reason
        # naming the 7 lines it holds; the windows' stored materials stay held (the windows line is itself ahead):
        # 19680 / 2 rows / 2 held -> 32331.25 / 3 rows / 1 held, and Billing's badge (its ready rows) 2 -> 3.
        c.ok(r['rtb'] == 32331.25 and r['rtbN'] == 3 and r['held'] == 1, f"ready to bill {r['rtb']} / {r['rtbN']} rows / {r['held']} held")
        # Purchasing 10 -> 17 (procurement P1, 2026-10-25): the badge is the Buy Board's one reader, late or due to order
        # this week (PRED.buyNeeds, the coordinator's Buy Board chip on Today), no longer "late to order, held, due this
        # week or waiting on a decision". 16 late: 12 not ordered by their order-by date (the 6 it counted before, plus 2
        # approved FF&E items, 2 change-order lines and the 2 sub scopes, demolition and scaffold, with no sub contracted)
        # and 4 ordered with a promise after the site needs them (appliances, insulation, white oak flooring, Carlos's
        # millwork); and 1 due this week (the acknowledged tape-and-plastic request; the unacknowledged studs are an
        # Approvals card). The 4 waiting on a decision and not yet late left it.
        # Billing 4 -> 2 (lane 1, 2026-10-26, TRIAGE class 2's accept): 121 State is billed ahead, so its application and
        # the windows' stored materials are held rows with the reason, not items to bill or send
        # Purchasing 17 -> 0 for the owner (the 11-03 Purchasing pages, docs/mockups/purchasing/SPEC.md: Needs You counts
        # only the person's own next taps; the owner's menu carries no counts and his Today only the escalations). The
        # coordinator's Buy Board reads 8 and the PM's 1 (purchasing_test pages). One number: the owner's Buy Board page
        # shows no Needs You count either, checked below.
        c.ok(r['badges'] == {'jobs': 2, 'sales': 4, 'buy': 0, 'money': 6, 'billing': 3}, f"rail badges {r['badges']}")
        ob = await pg.evaluate("""() => { view = 'proc'; render(); const v = document.querySelector('#v-proc');
          const s = v && v.querySelector('[data-pusec="mine"]'); return { sec: !!s, n: s ? s.querySelectorAll('.pu-sh .n').length : -1,
            rows: s ? s.querySelectorAll('[data-purow]').length : -1, rail: needs('buy') }; }""")
        c.ok(ob['sec'] and ob['n'] == 0 and ob['rows'] == 0 and ob['rail'] == 0, f"the owner's Buy Board shows no Needs You count, as his rail ({ob})")
        c.ok('$0' in r['owe'], f"AP owed: {r['owe']}")
        # procurement P0 (2026-10-25): the firm pays NY sales tax on materials; Tino charges it, so PO-2026-047 is
        # $8,010 + 8.875% = $8,720.89 (it was "Exempt — capital improvement", which never exempts our purchases)
        # PU-Safe 2 (11-18) changed this pin: an order's money reads to the cent in Ask, as its paper prints it ($8,720.89)
        c.ok('Tino' in r['po'] and '$8,720.89' in r['po'], f"PO lookup: {r['po']}")
        c.ok(not r['users'], f"missing demo users {r['users']}")
        c.ok(not errs, f'errors {errs[:3]}')
        await b.close()
    sys.exit(c.done())
asyncio.run(main())
