/* =====================================================================================================================
   House rules: the one register of every hard value and rule Alan set (Alan, 2026-12-27).
   "Make sure you hard code any hard values and rules we set ... We don't want different pieces of information living in
   multiple places. We want everything we decide to live in one place and function as one."

   What was wrong: the rules already built were fixed in code, but as constants spread over a dozen files, each with
   his words in a comment; the rules decided and not built yet (purchasing, the profile, mail, the agents) lived only in
   the repository's documents, where the brain cannot read them and nothing checks them.

   What this is:
     - HOUSE_RULES, one row per rule: its plain sentence, its value where it has one, Alan's words where they were kept,
       the day, and its state:
         "enforced"  the code does it; `where` names the place and `check` the suite that fails if it stops (verified
                     the day the row was written);
         "partial"   part of it is built and checked; `gap` says in plain words what is not;
         "logged"    the decision log says it was built; nobody has re-verified it against this row yet. A new row may
                     start here; none is left here after the 12-27 pass;
         "decided"   decided, not built yet (`gap` may say what exists today).
     - HR(id): the value. The code reads its numbers and role lists from here (the clock, the end of day, chats, plans,
       the schedule, RFIs), so a value has one home. An id with no value throws, at load, on purpose.
     - It is part of The SmartDesign Standard, not a new place: the page shows it under its own chip (Rules We Set), and
       the brain reads it as rows of the Standard's own table (EQ_TABLES.standard, section "house rule"), so Ask, search
       and the Report Builder have it.
   What it is not: the Standard's own lines (three quotes above $2,500, the 2-hour acknowledgement and the rest) stay in
   the Standard and are not repeated here. A rule of Alan's that the Standard already carries is not a second row.

   Design gate (BACKLOG 1.16): extends the Standard (its page, its query table). No new store, list, queue or menu item.
   Changing a rule: by Alan, in this file, with the day and his words, until rules are edited in the app with who, when
   and why the way the Standard is (decided, not built).
   Suite: tests/house_rules_test.py.
===================================================================================================================== */
const HOUSE_RULES = [];
const hrAdd = (area, rows) => rows.forEach((r) => HOUSE_RULES.push(Object.assign({ area: area, by: "Alan", on: "", said: "", where: "", check: "", gap: "" }, r)));

hrAdd("Clock", [
  { id: "clock.auto", state: "enforced", rule: "The clock starts by itself when the phone arrives at the job site.", where: "src/fieldclock.js", check: "fieldclock_test.py" },
  { id: "clock.lineFeet", v: 75, unit: "feet", state: "enforced", on: "2026-12-17", rule: "A person is off site only when more than 75 feet past the lot's edge, so the street where the van unloads stays on site.", where: "src/fieldclock.js TKG_LINE_M", check: "clock_rules_test.py" },
  { id: "clock.awayMin", v: 3, unit: "minutes", state: "enforced", on: "2026-12-17", rule: "Clock-out by location happens after 3 minutes past the line, and never on a missing reading.", where: "src/fieldclock.js TKG_AWAY_MIN", check: "clock_rules_test.py" },
  { id: "clock.lunchMin", v: 30, unit: "minutes", state: "enforced", rule: "Lunch is 30 minutes, unpaid.", said: "Lunch is 30 minutes.", where: "src/fieldclock.js TKG_LUNCH_MIN", check: "clock_rules_test.py" },
  { id: "clock.breakMin", v: 15, unit: "minutes", state: "enforced", rule: "A paid break is 15 minutes at most.", said: "Longest paid break is 15 minutes and no more than twice a day plus lunch.", where: "src/fieldclock.js TKG_BREAK_MIN", check: "clock_rules_test.py" },
  { id: "clock.breaksPaid", v: 2, unit: "a day", state: "enforced", rule: "No more than two paid breaks a day.", where: "src/fieldclock.js TKG_BREAK_PAID", check: "clock_rules_test.py" },
  { id: "clock.pastCloseFreeMin", v: 20, unit: "minutes", state: "enforced", rule: "Up to 20 minutes past closing needs no approval; more than that the foreman approves or confirms.", said: "The foreman shouldn't need to approve if it's a few minutes more. If it's more than 20 minutes - the foreman should approve or confirm", where: "src/fieldclock.js TKG_PAST_FREE_MIN", check: "clock_rules_test.py" },
  { id: "clock.week", state: "enforced", rule: "The week runs Monday to Sunday and is shown as Week of.", where: "src/fieldclock.js (the person's week)", check: "fieldclock_test.py" },
  { id: "clock.late", state: "enforced", rule: "On a late arrival the clock starts on arrival and the foreman sees how late.", where: "src/fieldclock.js", check: "fieldclock_test.py" },
  { id: "clock.noAutoStop", state: "enforced", where: "src/fieldclock.js", check: "clock_rules_test.py", rule: "The clock does not stop by itself because of the time. It asks whether the person is still on lunch or break.", said: "The clock should not stop by itself just because of the time." },
  { id: "clock.oneButton", state: "enforced", where: "src/fieldclock.js", check: "clock_rules_test.py", rule: "One Clock Out button asks Lunch, Break or Done for the Day." },
  { id: "clock.simple", state: "enforced", on: "2026-12-30", where: "src/fieldclockpage.js", check: "field_clock_page_walk.py", rule: "The field app's Clock page is the clock's state, one button, and the week's hours, Monday to Sunday with the total. Nothing else sits on it but a question the clock has open for that person.", said: "the clock in page needs to be very simple and provide them with their hours for the week" },
  { id: "clock.changing", state: "enforced", where: "src/fieldclock.js", check: "clock_rules_test.py", rule: "Changing clothes is not paid.", said: "Changing time is not paid." },
  { id: "clock.agree", state: "enforced", where: "src/fieldclock.js", check: "fieldclock_test.py", rule: "The office keeps a record of who agreed to clock-in by location." },
]);
hrAdd("Hours", [
  { id: "hours.approve", state: "enforced", rule: "The foreman approves the crew's hours, then the PM. A foreman's own hours go to the coordinator first.", where: "src/fieldclock.js (timeApprove)", check: "time_posting_test.py" },
  { id: "hours.stuck", v: [1, 2], unit: "days", state: "enforced", rule: "Hours not approved after one day remind the PM; after two days they reach Alan.", where: "src/fieldclock.js (Caught for You)", check: "fieldclock_test.py" },
  { id: "hours.move", state: "enforced", where: "src/fieldclock.js (tkMoveSheet)", check: "hours_move_test.py", rule: "A foreman can move hours between tasks." },
  { id: "hours.loaded", state: "enforced", where: "src/fieldclock.js", check: "time_posting_test.py", rule: "Labor cost is fully loaded." },
]);
hrAdd("Field", [
  { id: "field.noMoney", state: "enforced", rule: "The field sees no money, only hours.", where: "platform/supabase/schema.sql (strip_money), the field pages", check: "field_money_test.py" },
  { id: "field.laborByRule", state: "partial", where: "src/fieldapp.js", check: "field_money_test.py", gap: "By role today: the field sees no money, PMs and the owner see labor. A rule set for one person is not built.", rule: "Labor cost and other people's hours show only by a rule an admin sets for that person. PMs and Alan see labor by default." },
  { id: "field.keepMain", state: "enforced", where: "src/fieldapp.js", check: "field_app_walk.py", rule: "Nothing is removed from the main platform.", said: "For now, don't remove anything from the main platform." },
  { id: "field.language", state: "enforced", where: "src/field_es.js", check: "spanish_test.py", rule: "Spanish first for the crew, translated both ways. The office and the person can both set the language." },
  { id: "field.cellar", state: "partial", where: "src/fieldchat.js", check: "field_chat_walk.py", gap: "The app opens from the phone's own copy, and a chat line written with no signal waits and sends itself. Clocking in, a photo and a flag with no signal have not been walked on a phone.", rule: "The field app must work in cellars." },
  { id: "field.back", state: "enforced", on: "2026-12-30", where: "src/fieldback.js", check: "field_back_walk.py", rule: "Every page of the field app can be left two ways: by the phone's own Back (the edge swipe on an iPhone, the Back gesture on Android), and by a Back or Close control that stays at the top of the screen, below the phone's status bar when the app is installed on the home screen.", said: "Make sure that every page on the app that I open, I can either swipe back out of that page and make sure that every page and the whole app is set for a web app so I can scroll up to the back button" },
  { id: "field.design", state: "decided", on: "2026-12-30", rule: "Every field app screen is drawn to the design standard (docs/design/FIELD_STANDARD.md) (from 2027-01-02 built to it and shown to Alan after, on his word \"you can do these things without asking me\"; before that a picture he approved came first): a person's own status is drawn (ring and bars), lists are compact, a menu of actions is a list that says what each is for, a record shows all its detail on one page, corners are squared, and the app is black and white with color only where it means something in the data.", said: "B for the clock and everything else is A", gap: "Built to an approved picture so far: the Clock page and the bottom menu (12-30), the project page's Today tab (12-31). Photos and Documents (01-02). The project page's People, Schedule and Tasks tabs and the other screens still have rounded corners and their old layout." },
  { id: "field.docsChanged", v: [7], unit: "days", state: "enforced", on: "2027-01-01", where: "src/fieldproject.js (fpDocsBodyHtml, FP_DOC_DAYS)", check: "field_project_walk.py", rule: "A job's Documents in the field app open on what changed in the last seven days, each a tap to that sheet, then a search across the job's sheets and files, then the nine folders in Alan's order. A folder with nothing in it stays in the list, greyed. A sheet the field was told about stays amber until it is verified.", said: "It's good" },
  { id: "field.photosByDate", state: "enforced", on: "2027-01-01", where: "src/fieldproject.js (fpPhotosHtml)", check: "field_project_walk.py", rule: "A job's photos in the field app are grouped by the day each was taken, newest day first, each day under its date with its count.", said: "Photos should be grouped by date" },
  { id: "field.jobToday", v: [3], unit: "rows of Coming Up", state: "enforced", on: "2026-12-31", where: "src/fieldproject.js (fpTodayHtml, fpHere)", check: "field_project_walk.py", rule: "A job in the field app opens on Today: a changed plan, what needs the person, who is here, the work, what is coming. The bottom menu stays inside a job, so Create is about that job. A running phase is listed once: on Today when someone is on it, otherwise in Schedule. The people who run the job (PM, owner, foreman) see when each person clocked in, who has not come and Call; crew see who is on site, by name.", said: "go with your recommendations" },
  { id: "field.bar", v: [76, 64], unit: "points", state: "enforced", on: "2026-12-30", where: "src/fieldapp.js", check: "field_clock_page_walk.py", rule: "The field app's bottom menu is a solid bar in the look's primary at its old height, the lit tab under a marker, and the plus a larger white square raised above the bar. The bar's height does not change; only the plus is bigger than the tabs.", said: "The menu bar at the bottom doesn't need to be bigger, only the plus sign" },
  { id: "field.separate", state: "partial", on: "2026-12-30", where: "src/fieldapp.js (faOnly), platform/field_test_site.py", check: "field_only_walk.py", rule: "The field app is kept separate from the ERP until it is right: its own link and its own pages. The two still share one store.", said: "we need to separate the field app from the erp until we perfect it", gap: "Built: the field-only build on the test link (no ERP name list, no switch, no way into the ERP). Not built: pages of its own in place of the ERP pages that still open inside the frame (To Do for the office, Team Hours, Material Requests, Job Files, the assistant, Hours to Approve and others); each needs a picture first." },
]);
hrAdd("Chats", [
  { id: "chat.everyone", v: ["foreman", "pm", "owner"], state: "enforced", on: "2026-12-17", rule: "Only foremen, PMs and above tag Everyone.", where: "src/fieldchat.js FC_EVERYONE_ROLES", check: "field_chat_walk.py" },
  { id: "chat.readRoles", v: ["pm", "designer", "coord", "owner"], state: "enforced", on: "2026-12-16", rule: "Who Read It opens for the sender, PMs, designers, Jeanette or higher.", said: "Sender plus PM's, Designers, Jeanette, or higher", where: "src/fieldchat.js FC_READ_ROLES", check: "field_chat_walk.py" },
  { id: "chat.nudge", v: 1, unit: "a message", state: "enforced", rule: "One nudge per message.", where: "src/fieldchat.js (m.nudge)", check: "field_chat_walk.py" },
  { id: "chat.firstNames", state: "enforced", rule: "Letters after @ match first names only.", said: "Matching names - no to last name or role", where: "src/fieldchat.js (fcPeople)", check: "field_chat_walk.py" },
  { id: "chat.tagMuted", state: "decided", gap: "There is no mute yet. A tag tells the person today; mute must keep doing so when it is built.", rule: "A tag notifies even when the chat is muted." },
  { id: "chat.fromMessage", state: "enforced", where: "src/fieldchat.js", check: "field_hold_walk.py", rule: "From any message a person can make a task, a follow-up, a reminder with a time, or a calendar event." },
]);
hrAdd("End of Day", [
  { id: "day.follow", v: 5, unit: "questions", state: "enforced", on: "2026-12-17", rule: "Five follow-up questions at most.", said: "Yes to five", where: "src/fieldday.js FD_MAX_FOLLOW", check: "field_day_walk.py" },
  { id: "day.send", state: "enforced", rule: "Nothing is filed until the person taps Send My Day.", where: "src/fieldday.js", check: "field_day_walk.py" },
  { id: "day.crew", state: "enforced", where: "src/fieldday.js", check: "field_day_walk.py", rule: "The crew get three simple questions and answer in their own words. Nothing is filled in for them.", said: "Don't populate responses for them." },
  { id: "day.foreman", state: "enforced", where: "src/fieldday.js", check: "field_day_walk.py", rule: "Foremen get the questions a PM or director would ask: what was completed, ready for inspection, materials on site, a sub to schedule." },
  { id: "day.noInjury", state: "enforced", where: "src/fieldday.js", check: "field_day_walk.py", rule: "No question about being hurt or injured.", said: "No need to ask about hurt or injured" },
  { id: "day.unanswered", state: "partial", where: "src/fieldclock.js", check: "clock_rules_test.py", gap: "Done for the clock's question: one reminder, then the foreman sees it. The end-of-day questions are not chased.", rule: "An unanswered prompt goes to the foreman after one reminder." },
]);
hrAdd("Plans and Schedule", [
  { id: "plan.told", state: "enforced", rule: "When a plan changes, everyone on the job is told and the foreman confirms.", said: "The field should get the notification. It's best everyone is on the same page. Foreman still approves/confirms.", where: "src/fieldproject.js, platform/public/cloud.js (planOut)", check: "field_plans_walk.py" },
  { id: "plan.verifyHours", v: 1, unit: "hour", state: "enforced", rule: "The PM verifies a changed plan within one hour; after that it is Alan's.", said: "30 minutes is not enough time. It should be at least an hour.", where: "src/fieldproject.js (F_TYPES.planverify)", check: "field_plans_walk.py" },
  { id: "plan.folders", v: ["Architectural", "LPC", "Interior Design", "Millwork", "CD Set", "MEP", "Sprinklers", "Structural", "Spec Sheets"], state: "enforced", rule: "A job's documents are filed in nine folders.", where: "src/fieldproject.js FP_FOLDERS", check: "field_project_walk.py" },
  { id: "sched.roles", v: ["foreman", "pm", "owner"], state: "enforced", rule: "The schedule shows to the lead plumber, lead electrician, foreman, assistant foreman, PMs and Alan. The crew do not see it.", where: "src/fieldproject.js FP_SCHED_ROLES, FP_LEAD", check: "field_project_walk.py" },
  { id: "sched.fieldReadOnly", state: "enforced", where: "src/fieldproject.js", check: "field_project_walk.py", rule: "The field cannot change the schedule.", said: "The field cannot change the schedule" },
  { id: "sched.approve", state: "decided", on: "2026-12-27", rule: "Schedules are drafted from the estimates, change orders and invoices, and approved by the designer and the PM.", said: "The construction and design estimate get created from estimates, change orders and invoices but are approved by the designer and PM." },
]);
hrAdd("Requests From the Field", [
  { id: "rfi.roles", v: ["owner", "pm", "coord", "billing", "controller", "foreman", "designer", "design_mgr"], state: "enforced", rule: "An RFI or RFQ may be created by Chen, Jeanette, the PM, a foreman or a designer.", said: "Chen, Jeanette, PM, foreman, designer.", where: "src/fieldrfi.js FRQ_ROLES", check: "field_rfi_walk.py" },
  { id: "rfi.pmFirst", state: "enforced", where: "src/fieldrfi.js", check: "field_rfi_walk.py", rule: "An RFI or RFQ goes through a PM first. Nothing reaches a vendor, an architect or a client from the phone.", said: "Yes, they should go through a PM first." },
  { id: "co.desk", state: "enforced", where: "src/fieldco.js", check: "field_co_walk.py", rule: "A change order is priced and sent at the desk, by a person. The field never sees its amount." },
]);
hrAdd("Reports", [
  { id: "report.makers", state: "decided", gap: "The PDF reports (daily, weekly, monthly, client) are not built in the field app.", rule: "PMs, foremen and Alan make reports. Foremen never make client reports.", said: "PM's, foreman, and I can make reports. Foreman does not make client reports." },
  { id: "report.noSelfSend", state: "decided", gap: "The PDF reports are not built in the field app.", rule: "Reports do not send themselves. The PM is notified to send.", said: "The reports should not send themselves. The PM should get notified to send the report." },
  { id: "report.clientNoCost", state: "decided", gap: "The PDF reports are not built in the field app.", rule: "Hours and cost are never on a client report.", said: "Hours and cost is not an option for a client report." },
]);
hrAdd("Tasks", [
  { id: "task.owner", state: "enforced", rule: "A task nobody is assigned belongs to the person who created it.", said: "If no one assigns the task to a person, it is automatically set to the person who created the task.", where: "src/fieldtask.js", check: "field_task_walk.py" },
  { id: "task.subTask", state: "enforced", where: "src/fieldtask.js", check: "field_task_walk.py", rule: "The parts of a task are Sub Tasks; each has its own information and can be assigned to someone else." },
  { id: "task.history", state: "enforced", where: "src/fieldtask.js", check: "field_task_walk.py", rule: "Every edit to a task shows in its history." },
  { id: "punch.notToPlan", v: 2, unit: "days", state: "decided", gap: "Not in the code.", rule: "Not to Plan makes a punch-list item. Unverified after two days, it is overdue." },
]);
hrAdd("Recording and Photos", [
  { id: "record.known", state: "enforced", where: "src/fieldmeet.js", check: "field_meeting_walk.py", gap: "No voice print is built for anyone.", rule: "Everyone present knows when a recording is running. Clients and vendors are never voice-printed." },
  { id: "record.who", state: "partial", where: "src/fieldmeet.js", check: "field_meeting_walk.py", gap: "A task and a change order request are made from a marked moment. A punch item and a report from a recording are not built. The foreman who recorded can also make a task.", rule: "The PM or Alan make reports, tasks, change orders and punch lists from a recorded walkthrough." },
  { id: "photo.byId", state: "enforced", on: "2026-12-27", by: "Build", rule: "A record keeps its photo's id. The picture lives once, in the photo store.", where: "src/app.js (pstShotSweep, shotImg)", check: "field_flag_walk.py" },
  { id: "photo.markup", state: "decided", rule: "One mark-up tool for every picture. The original is kept beside the marked copy." },
]);
hrAdd("Purchasing", [
  { id: "buy.trace", state: "decided", on: "2026-12-27", rule: "Every purchase traces to a construction estimate line, a change order line, a finish material invoice line or a design estimate line.", said: "Everything gets traced back to a single source of truth." },
  { id: "buy.noLine", state: "decided", on: "2026-12-27", rule: "An order with no line is approved by the PM, with a reason. Some reasons open what must follow (a wrong size bought makes a return and a refund).", said: "Yes the PM should approve the PO with no line item and provide a reason. Some reasons may require additional action." },
  { id: "buy.overLine", state: "decided", on: "2026-12-27", rule: "Above the line, the PM, Jeanette, Chen or Alan approves.", said: "The PM, Jeanette, Chen, or I." },
  { id: "buy.bidWindow", state: "decided", on: "2026-12-27", rule: "The bid window depends on the item, the schedule and the cost. Windows, millwork and stone bid longer, start sooner, and are signed off by the designer and the client as matching what was approved.", said: "The bid window depends on the item, construction schedule, and cost." },
  { id: "buy.smallOrders", state: "decided", on: "2026-12-27", rule: "No chasing the best price on a few low-cost items. Weigh the driver's time against the saving.", said: "The agent should weigh the drivers time vs what it's saving." },
  { id: "buy.quality", v: 2, unit: "checks", state: "decided", on: "2026-12-27", rule: "Two quality checks: when the item is first received, and again when it is sent to site.", said: "one when it is first received and then again when it is sent to site." },
  { id: "buy.agentBids", state: "decided", on: "2026-12-27", rule: "The agent may send bid requests after the trial period. Accepting a price and the PO stay with a person.", said: "Yes we can try the bid request after the trial period" },
  { id: "buy.cheaper", state: "decided", on: "2026-12-27", rule: "Never compromise quality, and never assume something is inferior because it is cheaper.", said: "It should never compromise quality but should NEVER assume something is inferior quality just because it's cheaper." },
  { id: "buy.finishMatch", state: "decided", on: "2026-12-27", rule: "For a finish item the link must match the invoice: description, color, size, quantity and price.", said: "The purchasing manager needs to confirm the link matches the description, color, size, qnty, and price on the invoice." },
  { id: "buy.controller", state: "decided", on: "2026-12-27", rule: "After award the Controller confirms the vendor charged exactly the PO, quantity and price, and that the client was charged correctly.", said: "the controller makes sure the vendor charges exactly what it said with the correct quantity at the correct price and also makes sure that the client was charged correctly." },
  { id: "buy.bookkeeper", state: "decided", on: "2026-12-27", rule: "The Bookkeeper allocates every charge to its line item and cost code.", said: "The accountant bookkeeper allocates the charges to the correct line item, cost code, etc." },
  { id: "buy.cfo", state: "decided", on: "2026-12-27", rule: "The CFO checks everyone's work.", said: "The CFO checks everyone's work." },
  { id: "buy.notBilled", state: "decided", on: "2026-12-27", rule: "Every item purchased and not billed to the client is counted, with its cost and its reason.", said: "I want to see how many items and the total cost of items purchased that were never billed for the client" },
  { id: "buy.schedule", state: "decided", on: "2026-12-27", rule: "The purchasing app and its agents read the construction and design schedules, and order-by dates come from them.", said: "They need to use it to stay on track and prevent delays." },
  { id: "buy.financialsAll", state: "decided", on: "2026-12-28", rule: "The purchasing app has its own Financials page across all projects, built from the same numbers as each project's Financials. A total equals the sum of its rows.", said: "The purchasing manager app should have its own financial page that is similar to the project financial page but is an overview of all project purchasing financials/data.", gap: "Mock-up 5 sent; waiting on his approval." },
  { id: "buy.tracker", state: "decided", on: "2026-12-28", rule: "One Tracker in two places: a main page for all projects and a tab under each project for that project. It shows where every ordered item is (delivery status, location) and lets the buyer act from the row.", said: "The point of the tracker is to see where your items' statuses are all the time and take quick action.", gap: "Mock-up 7 sent; waiting on his approval." },
  { id: "buy.quickActions", state: "decided", on: "2026-12-28", rule: "From the main Tracker the buyer marks an item received, confirms QC and sends items to site. On the item: request a return, a refund or an exchange.", said: "The purchasing manager should be able to take quick actions from the main page and mark an item as received/QC confirmed, quickly send items to site." },
  { id: "buy.packingSlip", state: "decided", on: "2026-12-28", rule: "Send to Site makes a packing slip. The driver picks up against it and the foreman confirms on site that everything arrived. The slip carries no prices.", said: "This creates a packing slip for the driver to pick up and for the foreman to confirm everything arrived on site." },
  { id: "buy.agentTracks", state: "decided", on: "2026-12-28", rule: "The purchasing agent finds the tracking number, the freight company and its contact and logs them; it checks the tracking to confirm the delivery date; it may call the freight company for information. On a call it says it is SmartDesign's assistant, asks for information only, and agrees to no charge, no new date and no change of address.", said: "The purchasing manager agent has access and can call the freight company for more information. / Let's go with your recs", gap: "The agent's calls need a paid phone service, which waits on his word." },
  { id: "buy.atRisk", v: [2, 5], unit: "days to spare", state: "decided", on: "2026-12-28", rule: "An ordered item is At Risk at 2 days to spare or less for a stock item and 5 or less for a fabricated one.", said: "Let's go with your recs" },
  { id: "buy.workingDays", state: "decided", on: "2026-12-28", rule: "Days to spare, lead times and due dates in purchasing count working days only and skip holidays.", said: "Yes it should skip holidays and only count working days.", gap: "The ERP's workdays() already skips weekends and each job's holiday list; the purchase order due date (poWorkday) skips weekends only, and the holiday list is kept per job, not once for the firm." },
  { id: "buy.stats", state: "decided", on: "2026-12-28", rule: "The purchasing app has a Stats page for the purchasing manager and the agent. Their stats are their score: there is no points system and no sports framing. It is one light page of a few key numbers, each a tile that shows where it stands against its target. Month, quarter, six months, year to date, project and type are filters that change those same tiles, never separate pages. Tapping a tile opens what is behind it: the trend, the break-down by project, type, vendor and month, and the orders themselves. It should read as encouraging, not as an audit. Every figure is the same one Financials and the Tracker show. A saving counts only against the budget line, net of what went over; a credit counts only when it reaches the bank or the card.", said: "Their profile stat page is too overwhelming. It looks very serious and not fun. The by month, quarter, project, should be filers that you can change the KPI's - not an entire page. Their should be one main page with these data points and then the ability to click them and drill into to see the details. / Don't think about it so literally. It should still be very procurement-oriented, not done for a NFL fan. No point system is necessary. Their stats are their points and represent how well their doing. They should be able to see their overall stats by month, quarter, 6 months, YTD and or by project. See data based on type, etc. / The stats page should have a lot more stats and shown in cool, clean ways. Think fantasy football. / There should be a page for the purchasing manager and agents stats. Total Money saved, percentage, orders over budgeted, Credits negotiated because of vendor issues. It should be a game for them, and shown in a way that makes them want to keep their stats up", gap: "His calls: which numbers are on the main page, the targets, who sees the page, and whether it ever ties to pay." },
  { id: "buy.vendorRating", state: "decided", on: "2026-12-28", v: [5, 4, 3], unit: "stars, parts, orders before a rating", rule: "Every vendor and sub has a rating out of five stars, worked out from the record and never typed in. It has four parts: delivery time (average working days against what the vendor quoted), on-time deliveries or installations, communication (confirms an order within a working day, hours to answer, tells us before a date slips) and price (against the lowest bid on the same items and against what we last paid). Each part shows its own stars and the numbers behind them. A vendor is not rated until it has 3 orders. The rating is internal: a vendor never sees it.", said: "Vendors should have a rating (five-star system) and stats. Stats include Average delivery time, on-time deliveries or installation, communication, and price. And the rating is based on this.", gap: "Extends vendorPerf() and selVendorStats() in src/app.js, which already measure on-time and lead time; lead time there counts calendar days and must count working days (buy.workingDays). Communication is not measured today and needs the mail record. His calls: the weight of each part, whether mistakes and credits become a fifth part, and the 3-order minimum." },
  { id: "buy.trackerByDay", state: "decided", on: "2026-12-28", rule: "Deliveries is not a tab of its own. The Tracker has two views of the same items, By Status and By Day; the tiles and counts are the same in both, and By Day groups the items by arrival day with where each goes, on whose truck and who receives it.", said: "You can roll deliveries into the tracker" },
  { id: "buy.poTab", state: "decided", on: "2026-12-28", rule: "The purchasing app keeps a Purchase Orders tab: each purchase order as a document, with its total, who approved it, the vendor's confirmation, the bill match and what is paid. It is called Purchase Orders, never Orders.", said: "Orders tab should be called Purchase Orders" },
  { id: "buy.settle", state: "decided", on: "2026-12-28", rule: "Purchase orders waiting on approval, bills over their purchase order and items received with no bill show on the purchasing Dashboard. Bills over their purchase order and items received with no bill also show on Financials. Each shows the same count and amount everywhere, and opens the same rows in Purchase Orders.", said: "PO waiting on PM or me, bills over its PO, items received with no bill, should also be on the main dashboard page / bills over its PO, items received with no bill should also be on the financials somewhere." },
  { id: "page.clean", state: "decided", on: "2026-12-28", rule: "An addition to a page goes in without disturbing what is already there: no number already on the page changes its meaning, nothing is shown twice, and the page does not get crowded. If it does not fit cleanly, it gets its own drill-down instead.", said: "Make sure when you are making changes, you are doing it in a clean way that doesn't compromise the other data and make the page overwhelming" },
  { id: "buy.rfqPlans", state: "decided", on: "2026-12-28", rule: "An RFQ can carry plans. The agent identifies the sheets the bid needs and adds them, and the project manager approves before it sends.", said: "It should identify what plans need to be sent, add it, and have the project manager approve it before it sends." },
  { id: "buy.specSheet", state: "decided", on: "2026-12-28", rule: "The purchasing agent finds the correct spec sheet for the exact model, when the item is confirmed and before the order, and adds it to the item. After the purchase the designer approves it for a finish item and the PM for everything else. The field plans and builds from the approved spec sheet only.", said: "It's essential to make sure the correct one is purchased and the correct spec sheet is approved. / Let's go with your recs" },
  { id: "design.hours", state: "decided", on: "2026-12-27", rule: "Design hour benchmarks come from the client's contract and invoice. The client is told at each one and billing is notified.", said: "The design hours is based on the clients contract and invoice and is dictated there." },
]);
hrAdd("Agents and the Brain", [
  { id: "agent.oneAtATime", state: "decided", rule: "Agents are built one at a time, from a written definition Alan reviews before any code.", said: "let's build them one at a time and really think through each persons role, experience, thought process, actions" },
  { id: "agent.shadow", state: "decided", by: "Build", rule: "Each agent first runs in shadow, proposing only and graded by the person it reports to. Its actions are then switched on one at a time, each with a log and an undo." },
  { id: "agent.chief", state: "decided", on: "2026-12-27", rule: "A Chief of Staff checks that everyone is working, and working by their rules, values and goals.", said: "We also need a chief of staff that checks to make sure everyone is working and working according to their rules, values, and goals." },
  { id: "agent.logged", state: "decided", on: "2026-12-27", rule: "Everything an agent does is logged: when it ran, what it read, found, did and proposed, what it cost, and any error.", said: "We need to make sure everything gets logged properly" },
  { id: "agent.notStuck", state: "decided", on: "2026-12-27", rule: "The Chief of Staff makes sure no agent is stuck or failing: a missed run, a run that did not finish, an error, or an agent gone quiet is raised the same day.", said: "the chief of staff needs to make sure the agents aren't stuck or failing in anyway." },
  { id: "brain.one", state: "enforced", on: "2026-12-27", rule: "Everything decided lives in one place and functions as one. A hard value has one home, and the code reads it from here.", said: "We don't want different pieces of information living in multiple places.", where: "src/houserules.js (HR)", check: "house_rules_test.py" },
  { id: "learn.twice", state: "decided", on: "2026-12-27", rule: "A mistake made once is a chance to get better. The same mistake made twice is a loss. Every mistake is recorded with its cause and the change that stops it, and a repeat is escalated.", said: "It's okay to make mistakes but it's not okay to make the same mistake twice." },
  { id: "agent.record", state: "decided", on: "2026-12-27", rule: "One agent goes through every chat and everything the agents learned, makes sure it is recorded properly, and makes sure the agents adjust to new rules.", said: "We don't want things to get missed." },
  { id: "brain.learn", state: "decided", on: "2026-12-27", rule: "The system learns from what is decided and what happens; a change to a rule is approved by the owner.", said: "Let's make sure we don't forget the is in learning from all of this." },
  { id: "apps.shared", state: "decided", rule: "The Today app and the ERP share the same data. The feed and function can differ, and the Today app keeps no data of its own.", said: "The today app and the erp should Sync and share the same data but the feed and function can still be different" },
  { id: "pipeline.auto", state: "decided", rule: "The sales pipeline moves by itself on activity with the lead, and the deal's value follows the estimate.", said: "the sales pipeline should move on its won based on activity with the lead." },
]);
hrAdd("Mail, Calendar and Privacy", [
  { id: "mail.feeds", state: "decided", rule: "Mail and calendar feed the ERP, and the ERP uses them to update whatever and whoever it needs to.", said: "Their data gets feed into the ERP and the erp uses that to update whatever and whoever it needs to" },
  {
    id: "mail.guards", state: "decided", rule: "Five guard rails before mail and calendar are switched on.",
    v: ["Written notice to the team first", "Work accounts only", "A never-pass-on list: HR and pay, medical, legal and attorney mail, personal threads, anything about another employee", "Keep Private per thread; the owner sees the count, not the content", "People approve anything that reaches a client or moves money"],
    said: "Yes, I agree.",
  },
]);
hrAdd("People", [
  { id: "profile.beforeInvite", state: "decided", rule: "Each person has a profile before the invite: name, role, rate, benefits, bonus, set up by an admin so cost and payroll calculate.", said: "We need to create a profile for each user with their relevant information ... before we send them an invite." },
  { id: "profile.pto", v: [30, 60, 90], unit: "days", state: "decided", rule: "PTO is on the profile with a running tab for the year. It is not paid past the limit, and it can begin after 30, 60 or 90 days.", said: "It ensures pto is not paid once over their limit. You also have the option to have the PTO begin only after one month, 60, or 90 days." },
  { id: "profile.reviews", state: "decided", rule: "The profile holds the start date, evaluation periods with reminders, and every anniversary, for a gift and a thank-you." },
]);
hrAdd("Release and Data", [
  { id: "release.go", state: "partial", gap: "Kept by hand. The live site is unchanged since 11-19 (read 12-27). No script refuses a deploy without his go.", rule: "Nothing goes to the live site until Alan has tested it and given his go.", said: "Let's test the site before we deploy it to the main site." },
  { id: "data.recovery", v: 7, unit: "days", state: "partial", gap: "On: read from the database's own settings on 12-27, 7 days. Nothing re-reads it yet.", rule: "The one database keeps 7 days of point-in-time recovery." },
  { id: "ai.key", state: "enforced", where: "platform/netlify/functions", check: "house_rules_test.py", gap: "A check can see only that no key is in the repository. The key is not set on the host yet.", rule: "Alan creates the Anthropic key, sets its monthly limit and pastes it into the host himself. It is never put in chat." },
]);

const HR_BY = Object.fromEntries(HOUSE_RULES.map((r) => [r.id, r]));
// the value of a rule; a missing id or a rule with no value is a build fault, said at load
function HR(id) {
  const r = HR_BY[id];
  if (!r || void 0 === r.v) throw new Error("House rule has no value: " + id);
  return Array.isArray(r.v) ? r.v.slice() : r.v;
}
const HR_STATE = { enforced: "Enforced", partial: "Built in Part", logged: "Logged as Built", decided: "Decided, Not Built" };
// the header says each state that has rules in it, in this order
const hrCountsText = () => [`${HOUSE_RULES.length} rules`].concat(Object.keys(HR_STATE).filter((k) => hrCount(k)).map((k) => `${hrCount(k)} ${HR_STATE[k].toLowerCase()}`)).join(" · ");
const hrCount = (s) => HOUSE_RULES.filter((r) => r.state === s).length;
function hrValueText(r) {
  if (void 0 === r.v) return "";
  if (Array.isArray(r.v)) {
    if (r.v.every((x) => "number" == typeof x)) return `${r.v.join(", ")} ${r.unit || ""}`.trim();
    const W = "undefined" != typeof STD_ROLE_WORDS ? STD_ROLE_WORDS : {};
    return r.v.map((x) => W[x] || ("design_mgr" === x ? "Design Manager" : x)).join(", ");
  }
  return `${r.v} ${r.unit || ""}`.trim();
}
// ---- on The SmartDesign Standard page, under the Watch --------------------------------------------------------------
function hrHtml() {
  const areas = HOUSE_RULES.map((r) => r.area).filter((a, i, L) => L.indexOf(a) === i),
    line = (r) =>
      `<div class="sw-row hr-row" data-hrule="${esc(r.id)}" data-state="${r.state}"><div class="grow"><b data-nocase>${esc(r.rule)}</b><span class="small muted" data-nocase>${[
        hrValueText(r) ? esc(hrValueText(r)) : "",
        r.said ? `${esc(r.by)}: "${esc(r.said)}"` : esc(r.by),
        r.on ? esc(fmtL(r.on)) : "",
        r.check ? `checked by ${esc(r.check)}` : "",
      ]
        .filter(Boolean)
        .join(" · ")}</span>${r.gap ? `<span class="small" data-hr-gap data-nocase>${esc(r.gap)}</span>` : ""}</div><span class="pill ${"enforced" === r.state ? "ok" : "decided" === r.state ? "warn" : "neutral"}">${HR_STATE[r.state]}</span></div>`;
  return `<section class="card ch-card hr-card" data-hrules><div class="hd"><h3>Rules We Set</h3><span class="small muted" data-hr-counts>${hrCountsText()}</span></div><div class="bd"><p class="small muted">Every hard value and rule set while building, in one place. The app reads its numbers from here.</p>${areas
    .map((a) => `<div class="hr-area"><div class="lab hr-lab">${esc(a)}</div>${HOUSE_RULES.filter((r) => r.area === a).map(line).join("")}</div>`)
    .join("")}</div></section>`;
}
if ("function" == typeof stdWatchHtml) {
  const base = stdWatchHtml;
  stdWatchHtml = function () {
    // the office reads the rules under their own chip on this page (ydStdRender, src/companypages.js); a role that
    // gets the page as it was reads them here. One list either way.
    return base.apply(this, arguments) + ("function" == typeof ydOffice && ydOffice() ? "" : hrHtml());
  };
}
// ---- the brain: rows of the Standard's own table, so Ask, search and the Report Builder read one place ---------------
if ("object" == typeof EQ_TABLES && "function" == typeof EQ_TABLES.standard) {
  const base = EQ_TABLES.standard;
  EQ_TABLES.standard = () =>
    base().concat(
      HOUSE_RULES.map((r) => ({
        _id: "rule:" + r.id,
        _module: "The SmartDesign Standard",
        _label: r.rule,
        _go: { view: "standard" },
        section: "house rule",
        id: r.id,
        name: r.rule,
        text: [r.rule, hrValueText(r), r.said ? `${r.by}: "${r.said}"` : "", r.gap].filter(Boolean).join(" "),
        area: r.area,
        state: HR_STATE[r.state],
        gap: r.gap,
        value: hrValueText(r),
        setBy: r.by,
        setOn: r.on,
        measured: "enforced" === r.state,
      })),
    );
}
