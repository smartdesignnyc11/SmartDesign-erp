# Purchasing: where every order starts and how it ends

Status: **Alan's own description (12-27), written down so every agent is taught the same chain.** Not built from yet.
This page is the process. The Purchasing Manager's definition (who they are, how they think, limits) is written next, in the same format as `CTO.md`, once Alan has answered the open calls at the foot.

Rules that are Alan's are marked **(Alan)**. Recommendations of mine that he has not answered are marked **(recommended)**.

---

## 1. The single source of truth: four kinds of line

Every order, from anywhere, traces back to one line the client agreed to. **(Alan)**

| Source line | What it buys | Who it goes to | Who starts the order |
|---|---|---|---|
| **Construction estimate line** | Rough material, equipment, tools, general conditions, devices, misc; MEP equipment | Supply houses, vendors, fabricators, subcontractors | The foreman or a lead on site, or the PM, from the construction schedule |
| **Change order line** | The same kinds, for changed work | The same | The same |
| **Finish material invoice line** | Tile, lighting fixtures, appliances, hardware, doors, millwork, furniture, light switches and specialty outlets | Vendors, subcontractors, fabricators | The designer selects with the client; the order starts when the client has paid the invoice |
| **Design estimate line** | Hours of architects and designers; consultants: expeditors, architects, engineers, special inspections | Consultants | The design team |

An order that cannot be traced to one of these lines is not an order yet. It is a decision for a person: write the change order, or approve the cost with a reason. **(recommended)**

## 2. The chain, start to end

1. **The line.** The client agrees to it: quantity, description, price.
2. **The need.** Rough material: the foreman or lead asks, from the schedule. Finish material: the paid invoice is the request.
3. **The check before buying.** Quantity and cost at or below what was budgeted or invoiced to the client. **(Alan)** For a finish item: the link matches the description, colour, size, quantity and price on the invoice. **(Alan)**
4. **The bid.** Rough material goes to the supply houses, who bid against each other until the price is the best overall price. **(Alan)** Best means total landed cost: price, delivery, lead time, returns, quality risk (the Standard).
5. **The order.** A PO before every order, tied to the job, the cost code and the line (the Standard).
6. **Quality check and verification.** The item is confirmed correct before it reaches the site. **(Alan)**
7. **Site receiving.** Checked against the PO on arrival: quantity, spec, damage. **(Alan; the Standard: same day, claims within 48 hours)**
8. **The bill and the bank.** The vendor's bill is matched to the PO and the delivery, then to the bank or card line.
9. **Billed to the client.** What was bought for the client is billed. **(Alan)**
10. **Returns and exchanges.** Nothing returned or exchanged is forgotten: the credit arrives and is matched. **(Alan)**

The goal of the chain, in Alan's words: the best price, no delays, no returns, and every item tracked from the PO through quality check to site receiving.

## 3. Who does what

Five duties. Each is separate on purpose: the one who buys never checks their own buying.

**Purchasing Manager** (reports to Chen)
- Receives every order where it comes in: from the field and the PM for rough material, from paid finish material invoices for finishes.
- Confirms the quantity and cost against the line before buying.
- Confirms a finish item against its invoice line: link, description, colour, size, quantity, price.
- Runs the bidding.
- Reads the firm's purchase history, thousands of purchases with receipts, and flags a price going up or a vendor raising his price. **(Alan)**
- Thinks past the usual sources: fabricators and suppliers in other states where overhead and labour are lower, with lead time weighed. **(Alan)**
- Never compromises quality. **Never assumes something is lower quality because it is cheaper.** **(Alan)**
- With the CFO, makes sure purchases are billed and returns and exchanges are closed.
- Goal: the best price and the most profit.

**Bookkeeper** (25 years in design-build, construction, and architecture and design firms)
- Matches every transaction as it comes in, and flags any discrepancy. **(Alan)**

**Controller**
- Confirms everything purchased is tied to a client estimate or invoice line. **(Alan)**
- Confirms the Purchasing Manager followed protocol and checked every avenue and requirement. **(Alan)**
- On design: makes sure the designer notifies the client at the set hour benchmarks, and tells Billing the client should be billed. **(Alan)**

**Billing**
- Bills the client when the Controller says a benchmark or a purchase is ready to bill.

**CFO** (reports to Alan and Jeanette)
- Knows how every cost is tracked, so reporting and job costing are right.
- Watches: the balance sheet, overspending, bills for things the firm does not use, unusual price jumps, unusual activity, journal entries, payroll paid against payroll approved. **(Alan)**
- Makes sure the other agents are doing their job.
- Judges itself by money saved and mistakes caught. **(Alan)**

## 4. Is the Controller checking the Purchasing Manager overkill? (Alan asked)

**The duty is right. Three agents re-reading every purchase would be overkill.** **(recommended)**

- Keeping the buyer, the matcher and the checker separate is the standard control against both mistakes and fraud. Keep all three duties.
- The Bookkeeper's matching and the Controller's protocol check should be rules, not a second and third AI read. A rule checks every transaction, gives the same answer every time and costs nothing to run.
- Each purchase carries one file with a short list the Controller's rule reads:
  - traced to a line;
  - quantity at or below the line;
  - cost at or below the line;
  - bids on file where the Standard requires them;
  - negotiated at least once;
  - finish item confirmed against its invoice line;
  - PO before the order;
  - delivery checked.
- A complete file passes in silence. The Controller agent works only the files that fail, and a sample of the ones that pass, so a gap in the rules is found.

## 4a. The app: the person acts, after the agents have done their work

**(Alan, 12-27)** "The purchasing manager app should display all the information and provide all the tools required for a purchasing manager to act after the agents have done all their work."

So the app is a decision desk. Every row that reaches the person arrives prepared, and the one screen it opens holds everything needed to decide: no second app, no hunting for the thread, the receipt or the spec.

**What it extends (design gate).** The ERP's Purchasing pages already open on Needs You and Waiting on Someone Else. The app is that structure made the whole front: Needs You is the decisions below, Waiting on Someone Else is what the agents and the vendors are working, each row naming who. Same records, same counts.

**Where the person starts (Alan, 12-27).** "We need to start with how he sees what he needs ordered."

1. **Dashboard.** What needs him today and what is at risk.
2. **Purchasing tab.** Everything that needs to be purchased, filtered by estimate or invoice, project, client, vendor and type (millwork, plumbing fixtures, stone, lighting, doors, hardware and so on). The list shows, per item: lead time, delivery date due, client and project, quantity, description, type, room and the rest. **Any column sorts.**
3. **From the list.** He selects the items he wants and creates RFQs and POs directly, choosing one vendor or several to send to.
4. **The agent's part, after that.** It compares the bids; emails a vendor when something in a bid is not clear; goes online and looks for the best possible price for the item; confirms lead time; and sends the best options to the purchasing manager to approve or to give feedback.

**After a PO is awarded, and the project pages (Alan, 12-27, second message).**

*Who checks what once a PO is awarded.*
- **Controller:** the vendor charges exactly what it said, the correct quantity at the correct price; and the client was charged correctly.
- **Accountant bookkeeper:** allocates each charge to the correct line item, cost code and the rest.
- **CFO:** checks everyone's work.

*The pages.*
5. **Projects.** A page with all the projects. Clicking a project opens:
   - **Overview:** the project's purchasing at a glance; critical items that need to be purchased; purchases getting close to or past their needed date.
   - **Purchasing:** what has been purchased, what needs to be purchased, what is en route and what is delivered. "You can act from that page quickly and efficiently": go into an item, or create a PO or RFQ for the line items you want and send it to the vendors you want.
   - **Financials:** spent against budgeted, what still needs to be purchased, profit, and profit percentage actual against budgeted.
6. **The Dashboard also shows what is still waiting on approval** from the PM, Jeanette or Alan.

*Thought past this (recommended).*
- **Spent is not the whole picture.** A PO awarded and not yet billed is money already promised. The Financials page shows Spent, Committed (awarded, not yet billed) and Still to Buy, and a forecast: what the purchases will cost when the job is done, against the budget.
- **Which profit.** On this page profit is purchasing profit: what the client is charged for the items less what they cost landed (freight in, returns credited). The whole job's profit, with labor and overhead, stays on the ERP's job cost, one tap away. The numbers are the ERP's own (one question, one number), never worked out a second time here.
- **Who sees Financials.** Profit is shown by permission, as everywhere in the ERP. A driver or a foreman using the app for deliveries does not see it.
- **"Exactly" means no silent tolerance.** Unit price and quantity must equal the PO. Freight and tax are compared with the quote. Any difference is a flag with the amount, never rounded away.
- **An approval that sits is a late delivery.** Each waiting approval shows how long it has waited and the date it puts at risk; it reminds the approver after one day and reaches Alan after two (the rule already agreed for stuck hours).
- **Critical has a definition.** An item is critical when its order-by date is inside its bid window, when it is long-lead (windows, millwork, stone), or when the schedule's next phase cannot start without it. Close to the needed date is worked out from the lead time, not a fixed number of days.

**Financials, deeper (Alan, 12-27, third message).**

7. **By invoice and estimate as well as by type,** budget against actual in each view.
8. **Click a type, or the actual invoice or estimate, for a line-by-line breakdown.**
9. **Purchased and never billed to the client:** how many items and their total cost. Clicking it gives a summary by reason; clicking a reason shows what each item was and exactly why. His example: "6 items purchased without being billed to client $4000 reason: on a wip or lost item, etc".

*What this extends (design gate).* The number is the ERP's own check, Bought Not Billed Back (the north star's "purchases made on a client's behalf that were not billed back"), the same count and dollars wherever it shows; the app adds the reason and the drill-down, not a second number. Budget and actual by document and by line come from the line links the purchase already carries.

*Thought past this (recommended).*
- **Two kinds, kept apart.** "Not billed yet" (it goes on a coming invoice) is timing. "Will not be billed" (lost, damaged, wrong item, the firm's mistake) is a cost to the firm. One total, shown split, because the first should fall to zero by itself and the second should not exist without a decision.
- **WIP cannot become a parking lot.** Every not-billed-yet item names the invoice it will go on and its date, and turns red when that date passes.
- **Reasons are a fixed list plus one sentence,** not free text, so they can be counted. The person who bought the item does not approve its reason; the PM does (Alan's answer on orders with no line).
- **No reason given is its own row, shown first.** It is the dangerous one.
- **Each reason opens what must follow:** bill it on the next invoice; return and vendor credit; back-charge a sub; an insurance or freight claim; the firm absorbs it, with who approved.
- **It teaches.** Losses by reason and by job over time become lessons (small parts into the lock box at delivery), proposed to the owner, by job and never as a score against a person.
- **The same number across all projects** shows on the Dashboard and on the Controller's and CFO's lists.

**The schedules (Alan, 12-27, fourth message).** "The purchasing app and agents should have the construction and design schedule available to them. They need to use it to stay on track and prevent delays. The construction and design estimate get created from estimates, change orders and invoices but are approved by the designer and PM."

- The app and every purchasing agent read the job's construction schedule and its design schedule. Order-by dates, bid windows, critical items and "close to or past the needed date" are worked out from them, never typed.
- *My reading, to confirm:* the last sentence is about the schedules: they are drafted from the estimates, change orders and invoices, and approved by the designer (the design schedule) and the PM (the construction schedule) before anything runs on them.
- *What this extends:* the ERP already drafts a construction schedule from the signed contract (`src/schedbuild.js`) and the Buy Board already works order-by dates back from it. The design schedule as its own approved schedule is thinner and is to be walked.
- *Thought past this:* a schedule change must move the order-by dates the same day and tell the purchasing manager what moved and what is now at risk; an item ordered against an unapproved schedule is flagged; when a delivery date slips, the agent shows which schedule task it now threatens.

*What this extends (design gate).* The list is the ERP's own item table (Alan, 11-06: Invoice, Lead Time, Item #, Description, Qnty, Room, Budget Price, Purchased Price, Vendor, Status, Delivery Date), which is the Buy Board's Table view today. The app makes it the main page; it is the same rows and the same counts.

*Thought past the ask (recommended).*
- **Looking online.** A lower price online is often a different item: another finish, a lookalike model, no warranty, a seller who is not an authorised dealer, freight not included. The agent shows each online option beside the approved item field by field, with its source, landed cost and lead time, and marks what it could not confirm. It never opens an account and never buys.
- **Emails to vendors.** Asking a vendor to clarify a bid is a second type of message for a person to delegate, beside the request for bid. Recommended: all vendor mail goes through one purchasing address the firm owns, so the agent reads the replies without reading anyone's own mailbox.
- **Selecting across jobs.** One request for quote can cover items from several jobs (the Standard: consolidate orders across projects), and each item keeps its own job, cost code and line.
- **Feedback teaches.** What the purchasing manager writes back on an option is kept with the item and read by the agent the next time.

**The decisions the person makes, and what the agents have ready for each**

| The decision | What is on the screen, prepared |
|---|---|
| **Award a Bid** | The line and its budget; who asked and the day the site needs it; every bid side by side at total landed cost with delivery date; the last price paid; what the agent asked, of whom, and how each vendor moved; the recommendation and why; what the agent is unsure of |
| **Confirm a Finish Item** | The invoice line beside what the link shows today, field by field (description, colour, size, quantity, price), differences marked; the snapshot from the day the client approved; lead time against the install date |
| **Approve Over the Line** | How far over in quantity or cost, and why; the alternatives tried; what it does to the job's margin; who must approve |
| **Order With No Line** | What was asked and by whom; the nearest lines it might belong to; the two ways out: change order, or approved cost with a reason |
| **A Price Went Up** | The item's price history from the firm's own receipts; the vendor's last three prices; what other vendors charge; a drafted reply |
| **Delivery Problem** | The PO line against what arrived, with the site's photos; the claim drafted, and the day the claim window closes |
| **Return or Exchange** | What goes back and why; the credit expected; the last return date; the exchange tied to its original line |
| **Out-of-Area Source** | The local price against the landed price from elsewhere (freight, lead time, tax); the evidence on quality: sample, spec sheet, reference |

**Every decision screen carries the same four things**
1. **The line it traces to**, with the budget and what has been bought against it.
2. **What the agents did**, in order, with times: asked, compared, checked, drafted.
3. **The recommendation**, the value or standard behind it, and what the agent is not sure of, shown first.
4. **The tools to act**: approve, send back with a note, choose differently with a reason, hold, hand to the PM or Alan. The button says what it commits ("Award $4,180 to ..."), never just "Approve".

**What must also be true**
- **It works by hand.** When an agent has not done its work (no bids back, the AI off, a vendor who only phones), the person can do every step themselves on the same screen, and the screen says what was not done.
- **Choosing differently teaches.** A person's override with its reason becomes a lesson the agent reads; a rule changes only when Alan approves it.
- **No rubber stamp.** If every row arrives recommended, people stop reading. So: uncertainty is shown before the recommendation, the button names the money, and the Controller samples approved files.
- **Measured.** Time from a need arriving to a decision, and from decision to site, per kind.

## 5. What Alan may not be thinking about

1. **Bidding against the clock.** The foreman needs it tomorrow; a bidding round takes time. The Standard ranks schedule above cost. Needed: a bid window set by the need date, and standing prices with the supply houses for repeat items so most orders need no round at all.
2. **The order with no line.** Scope that was missed in the estimate. If the rule only blocks, the site stops or people buy around the system. It must force a quick decision instead: change order, or approved cost with a reason.
3. **Quantities.** Tile and flooring are bought with overage. If the line's quantity has no overage in it, every correct order will look over budget. The line needs a buy quantity.
4. **The finish item at the moment the client approved it.** Links change and items are discontinued. The selection needs a snapshot (maker, model, finish, size, price, date) so the check compares against what the client saw, not what the page says today.
5. **Price moved between invoice and order.** Who approves buying above the invoiced price, and when is the client told?
6. **Returns have clocks.** Return windows and restocking fees. The file needs the last return date from the day of delivery; an exchange needs its own line tied to the original.
7. **Out-of-state sources.** Freight, damage in transit, site measure, shop drawings, sample approval before production, warranty, use tax. Cheaper is not assumed worse, and it is not assumed equal either: the file shows the evidence (sample, spec sheet, reference).
8. **Savings can be gamed.** Measured against the first quote alone, a high first quote makes a big saving. Measure against the last price paid and the line's budget as well.
9. **Who the vendor hears from.** The Standard lets an agent send a vendor only a type of message a person has delegated. Accepting a price and issuing a PO always need a person.
10. **What it depends on.** Payroll paid against approved depends on hours approved in the field app. Hour benchmarks depend on designers logging hours. Reading a vendor's reply depends on mail feeding the ERP, which waits on the notice to the team.
11. **Who checks the CFO.** Alan and Jeanette, from a weekly report with its own misses in it.

## 6. What the ERP has today (first pass through the code, not yet walked end to end)

- Present in some form: the line link on needs and orders, finish material invoices, the Buy Board, requests for quote, orders, receiving, vendor price history and price watch, three-quote and negotiation rules, bills matched to orders, bank matching, earned-not-billed and bought-not-billed-back checks, the Procurement checklist (10 checks) and the Controller's (27).
- Thin or not found: returns and exchanges as their own tracked record; the snapshot of a finish item at approval; a quality-check step between the PO and the site; a bid window by need date; hour benchmarks that notify the client.
- **Not known until walked:** whether the chain holds from each of the four kinds of line to the bank and the client's bill, as each agent would follow it. That walk is the first step, before any mock-up.

## 7. Alan's answers (12-27)

**The bid window depends on the item, the construction schedule and the cost. (Alan)**

| Kind of purchase | Bid window | When it starts | What else it needs |
|---|---|---|---|
| **Long-lead and fabricated**: windows, millwork, stone fabrication and the like | Longer: more to compare, higher cost | Sooner, so the lead time never delays the job | Confirmation that it matches what was approved, **signed off by the designer and the client**, before it is ordered |
| **Rough material on the construction estimate** | A full round | Early: the estimate is approved before construction starts | |
| **Change orders and field requests** | Short: needed on site sooner | When asked | |
| **A few low-cost items** | None worth the time | When asked | "We also don't need to go crazy getting the best price." The agent weighs the driver's time against what it saves |

What follows from it **(recommended)**: on the day an estimate is approved, the agent drafts the job's buying plan from the schedule: for each line, its kind, the day bidding must start and the day it must be ordered (the day the site needs it, less lead time, less sign-off, less the bid window). A line whose start day passes with nothing begun is a flag.

**An order with no line. (Alan)** The PM approves it and gives the reason. Some reasons need a further action. His example: a second item bought because the first was the wrong size makes the first a return, with a refund due to the company. So the reason is picked from a list, and each reason opens what must follow **(recommended list)**:

| Reason | What it opens |
|---|---|
| Wrong item or size bought | A return and the refund, tracked to the credit |
| Damaged or short on arrival | A claim on the vendor |
| Missed in the estimate | A change order if the client owes it; otherwise the cost with a note to estimating |
| The client asked for more | A change order |
| Our mistake, rework | The cost to the firm and a lesson |
| Lost or stolen | A report to the PM and Alan |

**Above the line. (Alan)** The PM, Jeanette, Chen or Alan approves.

**Bid requests sent by the agent. (Alan)** Yes, tried after the trial period. Accepting a price and the PO stay with a person.

**Two quality checks. (Alan)** One when the item is first received, and again when it is sent to site.

**Design hours. (Alan)** The benchmarks are set by the client's contract and invoice. The Controller reads them from there.

## 8. Calls still open

1. **Above the line, when the approver is the buyer.** Recommended: any of the four may approve, except the person placing that order.
2. **The first quality check:** who does it when an item arrives at the office or shop, and is a photo required at each check. Recommended: Chen or the driver, with a photo against the approved item; the foreman does the second on the field app's Delivery page; an item delivered straight to site gets both in one.
3. **Fabricated items:** recommended that a field measure is confirmed by the foreman or PM before windows, millwork or stone are released to fabrication.
