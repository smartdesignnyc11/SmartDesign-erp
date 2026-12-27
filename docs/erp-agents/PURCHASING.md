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

**Financials across all projects (Alan, 12-28).** "The purchasing manager app should have its own financial page that is similar to the project financial page but is an overview of all project purchasing financials/data. Create a mockup for my approval."

- A Financials tab in the app's own bar. The same five numbers as a project's Financials (Budget, Spent, Committed, Still to Buy, Purchased, Not Billed), summed over the open projects, with filters for project, client, type, vendor and period.
- One table, three views: By Project (each row opens that project's Financials), By Type (opens the lines of that type across jobs), By Vendor (paid, open orders, delivered on time, price against the last purchase).
- Under it: Profit on Purchases for all projects, budgeted against forecast; Purchased, Not Billed by reason for all projects; Prices Going Up; Owed Back to Us (returns and claims not yet credited).
- *What this extends (design gate):* no new numbers. Every figure is the sum of the project pages' figures, which are the ERP's own job cost, order, bill and Bought Not Billed Back records. A project row and its own page show the same number.
- *Thought past the ask:* the total must equal the sum of its rows in every view, checked by a test; closed jobs are off by default and one filter away, so last year's results can be read; By Vendor is where price creep and late delivery show, which one job at a time hides; a refund counts only when it reaches the bank or the card; who sees this page is by permission (it shows profit); a price rise that is not in the forecast yet is said as at risk, not as spent.
- Mock-up 5 sent 12-28 (four pictures, invented data, totals tie to mock-ups 3 and 4). Waiting on his approval.

**The Tracker (Alan, 12-28).** "Let's add a main tracker page and a tracker page under a project that tracks and shows the purchasing only for the project you're on. The main page is a tracker for all projects."

- One list in two places: a Tracker tab in the app's bar for all projects, and a Tracker tab under each project filtered to that project. Same rows, same counts; the project's numbers are a slice of the main page's.
- A row is one ordered line (not one PO), from the PO to the check on site, in five stages: Ordered, Confirmed, En Route, At the Shop, On Site to Check; then Received and Checked, kept as history.
- Each row shows the item, PO and vendor, the stage, the dates ordered, promised and needed on site, the days to spare between promised and needed, and the next step with who has it (the buyer, the agent, Chen, the foreman, the driver).
- Six counts on top: Being Tracked, Late (promised after the needed date), At Risk (2 days to spare or less), No Confirmation (a day or more after the order), Checks Waiting, Problems (damaged, short or wrong). Sorted by least time to spare.
- Opening a row shows its history (every date the vendor moved, with when and why), what on the schedule it holds up, and options the agent has prepared (another supplier in stock with the cost difference, or keep the order and the PM moves the work). The buyer chooses; the PM changes the schedule, not the buyer.
- *What this extends (design gate):* the ERP's PO lines, receiving records and the two quality checks, with the needed date read from the job's approved schedule. No new store. **In the app's bar the Tracker takes the place of the Orders and Deliveries tabs** (they were two lists of the same lines); Returns stays.
- *Thought past the ask:* tracking by PO hides the one late line on a ten-line order, so the row is the line; a partial delivery splits the row (7 of 9 received, 2 open); a vendor's promised date is history, never overwritten, so a vendor who slips twice shows; when the schedule moves, days to spare moves with it and a row can become late with no vendor change; an item at the shop has its own date to leave for site; the foreman's phone shows the same rows for his job as Deliveries, so nobody keeps a second list; the 2-day At Risk line is a rule Alan sets (longer for fabricated items); the agent's chase to a vendor follows the same delegation as its bid requests (after the trial period, at his word).
- Mock-up 6 sent 12-28 (four pictures, invented data, counts tie to mock-up 3). He answered it the same hour with three notes, below; the second drawing (mock-up 7, six pictures) replaces it.

**The Tracker is for status and quick action (Alan, 12-28, second message).** "The point of the tracker is to see where your items' statuses are all the time and take quick action. Delivery status, Location, Etc. The purchasing manager should be able to take quick actions from the main page and mark an item as received/QC confirmed, quickly send items to site. This creates a packing slip for the driver to pick up and for the foreman to confirm everything arrived on site. When you click on the item, you can take more actions such as request return/refund, exchange, etc."

- Every row shows Delivery Status and Location (at the vendor, with the carrier, at the shop and which bay, on the van, on site), the date needed on site, days to spare, and one Quick Action that fits its status: Mark Received, Confirm QC, Send to Site, Chase Again, Message Vendor, Remind the foreman.
- Counts on top are the things to act on: Late, At Risk, No Confirmation, To Check (received at the shop, not checked), Ready to Send (QC confirmed, at the shop), Problems. Each count equals its rows.
- **Send to Site** works on one row or on several selected rows for one job. It makes a **packing slip** (numbered, no prices): from, to, driver, pick-up time, who confirms on site, the lines with their pieces and their QC record. The driver gets the pick-up on his phone and taps each line onto the van; the foreman confirms each line on arrival with a photo; anything short or damaged opens a problem on the item. An item not yet checked cannot go on a slip.
- **The item page** has the history with every location, and More Actions: Request Return, Request Refund, Request Exchange, Report a Problem, Send to Site, Move to Another Project (the PM approves, the cost moves with it), Open PO, Open the Estimate Line. For a problem the agent prepares the options with cost and dates and recommends one; the buyer requests. A return, refund or exchange opens in Returns and stays in Financials under Owed Back to Us until the item or the money is back.
- *What this extends (design gate):* PO lines, `DB.shipments` (the ERP already keeps carrier, number, status and ETA against the schedule's need-by date), the receiving record, stock at the shop (`DB.stock`, `DB.inventory`) and the ERP's return and vendor-credit matching. **New, with a reason:** the packing slip, a hand-off from the shop to a job that the driver and the foreman each confirm; nothing today records who carried what to site. The ERP's existing "Packing Slip or Receipt" camera button means the vendor's paper at receiving; in the app that one is named the vendor's slip so the two are never confused.
- *Thought past the ask:* the person who sends is never the one who confirms arrival (the foreman confirms, on his phone, in the field app); the slip carries no prices because the field sees no money; a direct-to-site delivery from a vendor skips the shop, so the foreman's confirmation is its only check and it needs the photo; Mark Received and Confirm QC each record who and when, and Confirm QC on a finish item asks for the photo against the approved item (one tap on the phone); Send to Site on an item needed weeks from now warns that the site will have to store it; a partial arrival (7 of 9) confirms 7 and leaves 2 open on the same slip.

**The agent tracks the shipment (Alan, 12-28, third message).** "The purchasing agent finds the tracking number, freight company information and contact info, and logs it on the app. The purchasing manager agent checks the tracking to confirm its delivery date. The purchasing manager agent has access and can call the freight company for more information."

- The agent finds the tracking or PRO number, the freight company and its contact (terminal, phone, email) from the vendor's shipping email to the purchasing address or the vendor's order page, and logs them on the item. No number a day after the ship date: the agent asks the vendor.
- The agent checks the carrier's tracking on a set rhythm and compares the carrier's delivery date with the vendor's promise and the date needed on site. A difference changes the row's status and days to spare and shows on the Tracker; the time of the last check is on the page.
- The agent may call the freight company for information. Every call is logged on the item: when, how long, what was asked, what was said. The buyer has Call Freight Company (the number and the PRO on screen) and Have the Agent Call.
- *Guard rails (agreed by Alan, 12-28):* on a call the agent says it is SmartDesign's assistant; it asks for information only; it never agrees to a charge (liftgate, storage, redelivery, inside delivery), a new date or a change of address, which come to the buyer as a decision; a delivery appointment that needs the crew on site is prepared by the agent and confirmed by a person.
- *What it needs before it can be built:* a phone service for the agent's calls (a paid account, needs Alan's word) and the purchasing address the firm owns (already an open call). Until then the agent reads tracking pages and emails the freight company, and the call is the buyer's button.
- *Thought past the ask:* freight to a brownstone block needs an appointment, a liftgate and a person at the door, and a missed appointment costs a redelivery fee and days, so the appointment is a tracked step, not a note; a vendor's own truck has no tracking number, so the agent logs the dispatcher and confirms by phone or message the day before; a tracking page that says Delivered while nobody marked it received is a flag the same day (lost at the door, or delivered to the wrong address).
- Mock-up 7 sent 12-28 (six pictures, invented data; every count equals its rows). Waiting on his approval and four calls: the Tracker replacing Orders and Deliveries; the At Risk line (2 days drawn); the agent's call guard rails; a phone service for the agent's calls.

**His answers on the Tracker and spec sheet calls (Alan, 12-28).** "Let's go with your recs except for #1. Show me those pages before we decide if we remove them or not"

- At Risk: 2 days to spare or less for a stock item, 5 or less for a fabricated one.
- The agent's calls to a freight company: it says it is SmartDesign's assistant, asks for information only, and agrees to no charge, no new date and no change of address. The paid phone service still waits on his word.
- A spec sheet is approved by the designer for a finish item and by the PM for everything else.
- The agent finds the spec sheet when the item is confirmed, before the order; approval for the field follows the purchase.
- **Held: Orders and Deliveries.** Mock-up 9 draws both so he can decide. Drawing them corrected my earlier claim: **Orders is not the same list as the Tracker.** Its row is the PO as a document (vendor, lines, total, who approved, the vendor's confirmation, the bill match, what is paid), and it is where money out with nothing received shows. Deliveries is the Tracker's own rows grouped by arrival day and destination, with the driver's runs. Recommended: Orders stays a tab; Deliveries becomes a By Day view of the Tracker, so a line lives in one list with two ways to look at it.

**Purchase Orders stays; what to settle shows on the Dashboard and Financials (Alan, 12-28).** "PO waiting on PM or me, bills over its PO, items received with no bill, should also be on the main dashboard page. bills over its PO, items received with no bill should also be on the financials somewhere. Make sure when you are making changes, you are doing it in a clean way that doesn't compromise the other data and make the page overwhelming." Then: "Orders tab should be called Purchase Orders".

- The tab is Purchase Orders. Its tiles: Committed, Waiting on Approval, Not Confirmed, Bill Over Its PO, Received, No Bill, Paid, Not Received.
- Dashboard (mock-up 10): the Waiting on Approval card names each purchase order and shows the count and total; one new card, Bills to Settle (bill over its PO with payment held; received with no bill, with its age). No new tile.
- Financials (mock-up 10): one line under the tiles, "Inside Committed, to settle". Received, No Bill is already inside Committed at the PO price, so it is shown as part of Committed and never added to it. The amount a bill is over its PO is not in the forecast while payment is held; it enters the forecast only if a person accepts it.
- The same line belongs on a project's Financials page, for that project only.
- *One label, one number:* Waiting on Approval, Bill Over Its PO and Received, No Bill read the same on the three pages and open the same rows.
- *Think past it:* a received item with no bill understates job cost until the bill arrives, so at month-end the controller accrues it (books by the 10th); the agent asks the vendor for the bill and the row shows its age. Paid, Not Received stays on Purchase Orders only, since a deposit or a prepaid appliance is normal; it moves to the Dashboard only when the promised date passes.
- *The clean-change rule* (`page.clean`): no existing number changes meaning, nothing is shown twice, and a page that would get crowded gets a drill-down instead.

**Deliveries rolls into the Tracker (Alan, 12-28).** "You can roll deliveries into the tracker"

- Nine tabs: Dashboard, Projects, Purchasing, Bids, Purchase Orders, Tracker, Returns, Vendors, Financials.
- The Tracker has a By Status / By Day switch (mock-up 11). Same items, same six tiles, same quick actions; the switch changes only how the rows are grouped.
- By Day sections: On Site, to Confirm; each arrival day (time window, what, on whose truck or which carrier and tracking number, to the shop or to site, who receives); At the Shop, No Run Yet (ready to send with the driver's free time and the agent's suggested run; to check); No Date Yet; Later, closed by default.
- A day with nobody there to receive is flagged on that day's heading, with Send Straight to Site or Hold at the Carrier. Both are a person's decision: redirecting a parcel is a change of address, which the agent never makes.
- *Decided (Alan, 12-28: "Yes it should skip holidays and only count working days."):* days to spare, At Risk and lead times count working days and skip holidays. The ERP's `workdays()` already does this from a job's holiday list. To close at build: `poWorkday` (a PO's due date) skips weekends only, and the holiday list is per job; the firm needs one list in Settings that every job starts from.
- *Think past it:* a delivery that needs people or equipment to unload (the steel beam: crane or four people) shows that on its row, so the foreman is asked before the day, not on it.

**Stats for the purchasing manager and the agent (Alan, 12-28).** "There should be a page for the purchasing manager and agents stats. Total Money saved, percentage, orders over budgeted, Credits negotiated because of vendor issues. It should be a game for them, and shown in a way that makes them want to keep their stats up and avoid purchasing over delays, and get refunds or credits from a vendor if they make a mistake and cause the company money."

Then: "The stats page should have a lot more stats and shown in cool, clean ways. Think fantasy football." Mock-up 13 drew that literally, as a points game. He corrected it: "Don't think about it so literally. It should still be very procurement-oriented, not done for a NFL fan. No point system is necessary. Their stats are their points and represent how well their doing. They should be able to see their overall stats by month, quarter, 6 months, YTD and or by project. See data based on type, etc." Mock-up 14 answered that with a full scorecard page of twenty stats and tables. He corrected that too: "Their profile stat page is too overwhelming. It looks very serious and not fun. The by month, quarter, project, should be filers that you can change the KPI's - not an entire page. Their should be one main page with these data points and then the ability to click them and drill into to see the details." **Mock-up 15 is the design: no points system, one light page, filters, drill-downs.**

- **One page.** A sentence that says how it is going, eight tiles, three running bests. Nothing else.
- **The tiles** (drawn; the list is his call): Net Saved, Orders Over Budget, Credits Recovered, On Site When Needed, Right the First Time, Three Quotes Over $2,500, Price Against Last Paid, each a ring against its target with one line under it; and Money on the Table, which opens the open credits, claims and rebids.
- **Filters, not pages.** Month, Quarter, 6 Months, Year to Date; project; type; who (the manager, the agent, or both). Changing one changes the same tiles.
- **Drill-down.** Tapping a tile opens what is behind it: the trend by month, Break It Down by project, type, vendor or month, the orders, and the causes. The other stats from mock-up 14 (working days late, rush orders, bids per request, approval wait, and the rest) live here, under the tile they explain.
- **Tone.** Encouraging: "4 of 7 on target", best runs, a best-yet mark. Plain words, no exclamation marks.
- *Guards:* every figure is the same one Financials and the Tracker show; a small sample shows its count; a miss is shown by cause; targets are Alan's and a change is logged.

**Vendor ratings (Alan, 12-28).** "Vendors should have a rating (five-star system) and stats. Stats include Average delivery time, on-time deliveries or installation, communication, and price. And the rating is based on this." Drawn in mock-up 15 on the Vendors tab.

- **Four parts, each out of five, equal weight until he says otherwise:**
  - *Delivery Time:* average working days from order to arrival, rated against what the vendor quoted, so a fabricator is not marked down against a supply house.
  - *On Time:* deliveries on the day promised; for a sub, the day the install was finished.
  - *Communication:* measured, never an opinion. Confirms the order within a working day, hours to answer, and whether they told us before a date slipped.
  - *Price:* against the lowest bid on the same items, and against what we last paid.
- **The list** shows each vendor's rating, the four parts with the numbers behind them, and a flag for a price rise or credits owed. **One vendor opened** shows how each part is worked out, the orders behind it, and mistakes and credits with their actions.
- **Not rated until 3 orders.** The rating is internal; a vendor never sees it. It should show beside each bid when bids are compared.
- *Extends what exists:* `vendorPerf()` and `selVendorStats()` in `src/app.js` already measure on-time and lead time. To close at build: lead time counts calendar days there and must count working days; communication is not measured and needs the mail record.
- *Recommended, his call:* mistakes and credits (wrong item, damage, whether they made it right) as a fifth part. In the drawing the cheapest vendor is also the one that owes $1,760.

The first drawing (mock-up 12), kept for its reasoning:

- **Net Saved** is the headline: budget less actual on what was bought, net of what went over, with its percentage, the part verified against paid bills, the part still pending, and a bar against a target.
- **Four tiles:** Money Saved (gross and percent), Orders Over Budget (count of all orders, dollars, whether approved before ordering), Credits From Vendor Issues (received, and what is still owed), On Time to Site.
- **Add to Your Score:** the open credits, claims, rebids and bill disputes with the amount each would add and its quick action. This is what makes the game drive work.
- **Latest Wins**, each with how it was found and who found it (the buyer, the agent or both).
- **What Cost Us**, by cause (price rise, scope change, vendor delay, late approval), and it feeds `learn.twice`.
- **Streaks and Records:** orders in a row at or under budget, days with nothing late to site, vendor mistakes recovered, right the first time.
- **Net Saved by Month**, and **The Agent's Work** as counts (caught before the order, bids compared, vendors chased, price rises flagged).
- *Rules of the score:* the budget is the estimate or invoice line, which the buyer does not set; a saving on an item that arrives late or wrong is offset by what that cost; a credit counts when it reaches the bank or the card; an avoided cost is counted, never added to the dollars; the controller verifies.
- *What could go wrong:* chasing the score by buying cheaper quality (the Standard ranks quality above cost, and Right the First Time and returns are on the page); splitting orders to stay under an approval line (the controller's check); holding an order to wait for a price while the schedule slips (On Time to Site, and At Risk on the Tracker); blame (a miss names its cause, and a late approval by someone else is shown as that).
- *Waiting on Alan:* the target (drawn at 2% of what is bought); who sees the page (recommended: the purchasing manager, Alan and the controller); tying it to pay (recommended: not until the controller has verified two months of numbers).
- This page scores the purchasing seat at Alan's explicit ask. The guard rail that the Chief of Staff and the Record Keeper do not rate people stands for those agents.

**Plans on an RFQ, and the correct spec sheet (Alan, 12-28, fourth message).** "When sending RFQ's we should be able to send plans. It should identify what plans need to be sent, add it, and have the project manager approve it before it sends. Once something is approved and purchased, the purchasing manager agent find the "correct" spec sheet and adds it to the item. It is crucial that it is the correct spec sheets because the field will plan and build according to the spec sheet. One item can have 20 different models that have minor differences such as size, power, installation requirements. It's essential to make sure the correct one is purchased and the correct spec sheet is approved."

*Plans on an RFQ.*
- The agent picks the sheets a bidder needs from the job's own plan set (the nine folders in the field app), names why each is in ("shows the opening sizes", "the stone layout"), and leaves the rest out. The buyer can add or remove. The RFQ then waits on the PM, who approves the request and its sheets together; it sends only after that. If the PM is away it goes to Alan, the same chain as plan approvals.
- Only the current approved revision of a sheet can be attached, and the RFQ records the revision of each sheet it carried.
- *What this extends (design gate):* the ERP's RFQ record and the project's plan files. No new store. It is the same rule already set for the field ("RFI and RFQ go through a PM first"), now for the office's RFQs that carry drawings.
- *Thought past the ask:* a vendor prices what the vendor is sent, so a sheet revised after the RFQ went out makes every bid on it stale: the Bids page flags them and the agent drafts the re-send, for the PM to approve; a bid has to say which revision it priced; sending the whole set gives a stranger the client's name, address and the whole house, so the default is the fewest sheets that price the work, and a title block with the client's name is noted on the PM's approval; a fabricator bidding from another state gets dimensions that must be field-verified, so the RFQ says "verify in field before fabrication" when a field measure is still open.

*The correct spec sheet.*
- The match is by the exact model number, never by the product's name. The agent reads the model number on the approved line (the invoice or estimate line the client approved), on the PO, and on the vendor's order confirmation, and finds the manufacturer's own spec sheet for that number. All of them must agree.
- The agent compares the things that differ between near-identical models, and shows each one against the approved item: size, rough-in dimensions, power (volts, amps, plug or hard-wired), gas or electric, handing, finish, installation requirements. One difference stops it and goes to the buyer.
- The spec sheet is saved as a file with its source and the date it was read (a link changes; a file does not), in the job's Spec Sheets folder, tied to the item.
- A person approves it before the field sees it. Until then it is not in the field's Spec Sheets folder. Once approved, the foreman gets the same notice as a plan change and confirms he has seen it.
- *Decided (Alan, 12-28):* the designer approves the spec sheet for a finish item (the designer chose it with the client); the PM approves it for everything else.
- *What this extends (design gate):* Spec Sheets is already one of the nine plan folders, and the plan-change notice with the foreman's confirmation is built. The spec sheet is a plan file tied to a PO line. No new store.
- *Thought past the ask:* the cheapest place to catch a wrong model is before the order, so the agent finds the spec sheet when the item is confirmed (the existing rule: link, description, color, size, quantity and price must match) and the approval for the field follows the purchase, when the vendor's confirmation shows the same model number; a vendor who ships "an equivalent" has changed the model, so the spec sheet is withdrawn and the item goes back to the buyer; on arrival, check 1 reads the model number on the box against the spec sheet; if an item is exchanged or changed, the old sheet is withdrawn from the field with a notice, because a plumber may already have roughed in to it; manufacturers revise spec sheets, so the saved file is the one that was approved and a newer one is a change to approve, not a silent swap.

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
