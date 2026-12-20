# The field and messaging app: build plan (second version)

For Alan's approval. Written 2026-12-16, redone the same day after his answer: "We have a lot of the code already in the main ERP system. We don't have months." Nothing is built yet. What Alan asked for is in `docs/FIELD_APP.md`.

## The answer

1. **Build it from the code we have.** The main platform already has the chats, the clock by location, Spanish for the field, tasks, the daily log, photos, notifications and saving with no signal. The app is that code behind a new, simple front, inside a real installed app.
2. **The installed app adds only what a web page cannot do:** see location with the phone in a pocket, native notifications, the step count, and the store listing.
3. **It is the same system, not a second one.** Same database, same records, same pay rules. There is nothing to keep in step, because there is only one of everything.
4. **First use moves from late January to the first week of January.** Release one is complete by the end of January instead of mid-February.
5. **The dates rest on:** the new Anthropic key (translation needs it), the Apple account, a person testing each build on a real phone within a day, and usage being available.
6. **What comes with reusing the code:** its known weak spots. The test net for messages, the clock and tasks is partly stale and gets repaired first, so the app is not built on unchecked ground.

## What is already built, and what is new

| Piece | Already in the main platform | New work |
|---|---|---|
| Chats | Job, direct and group chats; photos; cards; a message into a task; guests by email; the field sees only its jobs | Several chats per project, linked to the project; company-wide and trade chats; read receipts; follow-up and assign from a message |
| Language | Spanish screens for the field; a place in each message for its translation | Automatic translation both ways on send |
| Voice | A recorder exists in the app | Voice notes in chats, turned into text and translated; recording a meeting with photos lined up to the words |
| Notifications | Phone notifications for new messages, with rules on who is told | Native notifications in the installed app; settings per person |
| Clock | Clock-in by location while the app is open; site hours; lunch; the 8 h 15 check; overtime per week; foreman approval | Location from a pocket; breaks punched; supply houses as places and paid trips; the PM's approval after the foreman's; steps |
| Documents | Job files; Drive connection per person | Publish from Drive puts the old sheet on hold in the field at once; the crew moves to other work and waits; the PM verifies against a clock of at least one hour, then Alan (one PM today; the chain is a setting per job); verifying asks whether it is a change order; each team lead confirms Understood, asks a question, or reports that the sheet does not match the site; who saw it and how long each approval took are tracked; what changed. Sheets open full screen as the real PDF page: zoom, compare, mark up, send to chat, saved for no signal. Mark Up takes a drawing, a note, a photo, a video or a voice note pinned to the spot. A set stays one file with a page index, not split into files (recommended, waiting on Alan). Tested 12-17 on one real 8-sheet set: sheet numbers and titles read 8 of 8 from the title block. Stage 0 still checks render speed on a real phone, a scanned set, another architect's title block, and finding changes between two revisions. Everyone on the job gets the change alert; the foreman confirms. Comparing two copies of a set was tested 12-17: it placed the only difference (a DOB Accepted stamp in the title block) on all 8 sheets and raised nothing on the drawings; a real drawing change is still untested. Title-block-only differences are stamps, not changes, and a DOB Accepted stamp marks the accepted set. The alert lists every change under its sheet; a tap opens that sheet at the spot, and Next steps through all changes across sheets. The designer marks each change at Publish. Folders: Architectural, LPC, Interior Design, Millwork, CD Set, MEP, Sprinklers, Structural, Spec Sheets |
| Daily log | The log, the Friday update, the briefings | The end-of-day question per person or project; daily, weekly, monthly and project reports |
| Tasks | One task list, hand-off, accept or decline | Nothing beyond the message actions above |
| No signal | The phone saves locally and sends when it is back | The current plan set kept on the phone |
| Sign-in | Email and Google | Phone number and a text code |
| The front | The full ERP menu | The simple front: chats with the clock on top, the project behind the chat's name, a side menu |

## What each person sees

The app opens on the chats, with the person's assistant pinned first and no clock on that page (Alan 12-17, page 1; this replaces the first version's clock strip). The bottom bar is Chats, Projects, the plus button, Clock, To Do. The plus button offers Camera, Photos, Voice Note, Record, Request Material, Delivery, Flag and Document (Alan 12-17, page 5). Tapping the chat's name opens the project's plans, filing sets, spec sheets, approved finishes, people and photos. The side menu holds My Hours, Documents, Daily Log, Reports and Settings. What a person may do is a set of switches on the person, starting from a template for their trade.

New from Alan's last answer:
- **Read receipts.** Under a message you sent: who has read it and when. The Who Read It page opens for the sender, and on any message for PMs, designers, Jeanette or higher (Alan, 12-16). A Nudge button pushes only the people who have not read it: one nudge per message, held for anyone with no signal until they are back.
- **From any message:** Make a Task, Follow Up (a task with a date for you), or Assign to someone. The task keeps a link back to the message.

## Accurate financials: how each part feeds the books

This is the test for every piece. A feature that does not make a number more accurate, or that could make one less accurate, is wrong.

| What the field does | Where it lands | What keeps it accurate |
|---|---|---|
| Clocks in and out | Labor cost on the job, and the pay run | Only approved hours count as job cost. Today unapproved hours are counted; that is the first job-cost fix and it goes in with the clock. |
| Works on a task | The cost code and estimate line | The laborer never picks a code. The foreman's end-of-day answer says who did what; the system proposes the code and line; the foreman confirms it when he approves the hours. |
| Makes a supply run | Paid time on the job the materials are for | The trip is recorded between two known places, with times. |
| Photographs a delivery | Receiving against the purchase order | The photo is the evidence for the three-way match before the vendor's bill is paid. |
| Flags missing material | A request on the Buy Board | Linked to the task and estimate line, so the purchase carries its line from the start. |
| Reports extra work | A draft change order for the PM | Caught the day it happens, so work is not done unbilled. |
| Answers the end-of-day question | Percent complete on the job's lines | It records who assessed it and when, which is what progress billing needs. |
| Approves hours | Payroll, or the contractor's bill | Foreman, then PM, then the main platform. Every edit to a punch needs a reason and is logged. |

Nobody in the field sees money. They produce the facts the money rests on.

## Mock-ups first, and the existing code is checked before it is built on (Alan, 12-16)

No interface code is written until Alan approves the mock-ups: eleven phone screens at https://claude.ai/artifact/PP7gDDiVBvqNhtGoEPLaKH (source in `docs/field_app_mockups/`, listed in `docs/FIELD_APP.md`).

The main platform's code is the starting point, not the answer. Stage 0 now includes walking each piece to be reused (messages, the clock, Spanish, tasks from a message, the daily log, notifications) as the person on a phone. A piece that passes is reused; a piece that fails is rebuilt, and I say which before stage 1 starts. If the walk shows most of it failing, I come back with a different way to start, with the dates.

## From a message

Holding a message opens its options. The assistant reads the message and puts the option that fits first:
- a time and place ("I can meet you there tomorrow at 10 AM") offers **Add to Calendar**, filled in, with the job attached;
- something missing or short offers **Request Material**, which becomes a request on the Buy Board;
- something to do offers **Make a Task** or **Remind Me**.

Always available: Make a Task, Follow Up, Assign to Someone, Add to Job Notes, Flag, Reply, Who Read It. The two likeliest also show as buttons under the message in the chat, as in Alan's example. The assistant fills in; the person taps. Nothing is created without a tap.

## Hours and cost, approved and not approved

Every project shows labor hours and labor cost in two columns, **Approved** and **Not Approved Yet**, in total and by kind of work, against the labor budget, with where the unapproved hours are waiting (the foreman, the PM) and for how long. Only approved hours post to job cost and the pay run. Unapproved hours are shown and labelled, never hidden and never counted as final. This is also the first job-cost fix on the main platform, where unapproved hours are counted in job cost today with no label.

The field sees hours only. Labor cost, and other people's hours and stats, are off by default and shown only to a user Alan (or another admin) has given that rule.

## Three looks and the first day (Alan, 12-17)

The app has three looks (Alan 12-17): White and Black, which uses the main platform's own colors and is the one selected first; Ink and Paper (near-black on warm paper); and Blue. Each person picks one in the first-day walkthrough and can change it in Settings; it is saved on the person. Status colors are the same in both, and anything a client sees has one firm look. Every screen is built from named colors from stage 1 and checked in all three looks.

The first-day walkthrough runs at first sign-in, in the person's language (redone 12-17 on Alan's review): language; look; the clock (arrive, leave, steps; Allow Location; no lunch, break or "it asks" lines); what the assistant does (writes up the day, gets materials, reminds, answers, follows up, speaks the person's language; nothing sent without their OK); its name, with a short example; then one page per feature: chats, the plus button, plans and documents, To Do with tasks and hours; notifications last (Allow Notifications). Foremen and leads get one more page on running the job. Feature pages can be skipped and are kept under Help. Mock-ups 20 to 20j. A staff voice sample joins it once the attorney confirms.

## The project page and the menu (Alan, 12-17)

A project opens on Today: plan changes made today, what needs the person, the day (daily update, work done, on site, labor by rule) and what is coming up. The Schedule tab has a list by day and a four-week timeline of phases, both reading the main platform's schedule. The field cannot change the schedule (Alan 12-17); the PM changes it in the main platform. Tapping a bar opens the phase: progress, people, hours, tasks and photos. The Schedule tab shows to lead plumbers, lead electricians, foremen, assistant foremen, PMs and Alan; crew do not see it (Alan 12-17). Lead plumber, lead electrician and assistant foreman are roles to add. On a phase, Running Late and Report Done stay (Alan 12-17): each sends the PM a note tied to the phase and changes nothing by itself. A task can be put on a phase when it is made (Alan 12-17), so it shows under that bar; the assistant suggests the phase from the task's words, the person can change it, and it never moves the schedule's dates. Hours on that task land on the phase's line in job cost.

The menu differs by person, set by their rule, starting from a set per role (crew, foreman, PM). A row appears only when the page behind it exists and works for that person. In the first frame (FA1) a row may open the main platform's own page for it (My Hours, Material Requests, Deliveries, Receipts for the driver, Change Orders for the PM, Safety for the foreman), which is replaced as each field screen is built (overnight call 12-17, for Alan's review). Not in the menu until built: My Steps, Punch List, Reports, Recordings, Tools, Help. Settings holds the look and "Use the Full Platform", which turns the field app off on that phone.

## PDF reports (Alan, 12-17)

Every report screen (a person's day, work done, the job's daily update, after a walkthrough) has one Create Report button that opens the same sheet. The person picks the kind (daily, weekly, monthly or client), the period, what it is about and what to include, sees the PDF, then chooses who gets it: the client, people on the job, or any other email. Mock-ups 18, 18a, 18b.

Rules: the person creating a client report decides what it shows, and hours and cost are never offered as options on one (Alan 12-17); a client report never carries hours, labor cost or internal notes, and uses only verified work; labor cost appears on an internal report only when its maker has the labor-cost rule; a client report is only ever sent by a PM or Alan, and their send is the approval; every PDF is stamped with who made it and when, and a copy is saved on the job in the app and in the main platform. Client reports go by email, so the smartdesign.nyc DKIM fix comes first. Who makes them (Alan 12-17): PMs and Alan make all four kinds; foremen make daily, weekly and monthly and never a client report; crew and designers make none. The Create Report button shows only to those people. Reports never write or send themselves (Alan 12-17): when one is due the PM is notified and gets a To Do row; the PM starts it, the app fills it from the period's records, the PM checks it is accurate and sends.

## Each person's own assistant, and what the hours were for (Alan, 12-16)

Every person has a private chat with their own assistant. Five minutes before clock-out it asks what they worked on and for photos of the work. If they were at more than one site, it shows the time at each and the travel between them and asks about each site. From the answer it proposes what the hours were for (the kind of work and the estimate line), saves the photos to the job and raises anything missing as a material request.

The chain is: the man says what he did; the assistant proposes the split; the foreman approves the hours; the PM verifies the work (Verify or Not to Plan, against the plan sheet) and can report on one person, everyone on the project, or a trade, by day, week, month or phase. A proposal never posts by itself.

Paid breaks: up to 15 minutes each, no more than two a day. Lunch is 30 minutes, unpaid. Travel between two job sites is paid and charged to the job he is travelling to. Time off site with no break or supply run is held out until the foreman says what it was. The people who approve hours see the hours they approve; anyone else needs the per-user rule.

## The daily update, by role (Alan, 12-16)

The end-of-day questions depend on the person. A laborer is asked what he worked on. A foreman is asked whether each task agreed for the day was done, whether the week's milestones were hit, whether anyone was hurt and whether anything was built different from the plan. The PM, the procurement manager and an admin get their own (the PM: verifications and decisions waiting; procurement: orders and deliveries due; admin: hours to pay and invoices owed on milestones hit). Questions come only from what the system knows was agreed: tasks due, milestones, yesterday's promises, open flags, material requests, unconfirmed plan changes. At most five a day, most answered with a tap.

The answers become one daily update per job: done, still open, changed, on site. It goes to the people on the job, each seeing what their rules allow; a client version goes only after approval. A milestone marked hit is verified by the PM before it starts the invoice clock.

## Recording a walkthrough (Alan, 12-16)

One button starts it. You mark who is there. The transcript carries each speaker's name; photos taken during the recording are placed at the words they belong to, by time first and by what is in the picture second. Afterward the assistant drafts punch list items, tasks, change orders and a report, each linked to the words and the photo. The PM or Alan reviews and approves; nothing is created or sent before that.

Said plainly: the main platform has a meeting module, which is walked before it is reused. Telling voices apart on a noisy site from one phone is not measured and will make mistakes; a tap renames a speaker everywhere. Knowing a person's voice needs a stored voice sample, which staff give once with consent and clients and vendors do not give. It records with the screen off and with no signal and transcribes when signal returns.

**Video in the camera (Alan, 12-16).** The camera has Photo and Video. In Video the person can take photos while filming, and what they say is written down, so a report, change order, task or punch list item can be drafted from the clip. It runs on the same engine as the walkthrough recorder. The words and photos upload first; the video follows on Wi-Fi or good signal. A clip is capped (recommended 5 minutes; Record is for longer). Storage cost for video is not measured yet and is checked in stage 0.

**RFIs and RFQs from the field (Alan, 12-16).** From a video, a walkthrough or a message a person can draft an RFI (a question on the drawings: to whom, the question, the photos, the sheet, needed by) or an RFQ (what is needed, the vendors, needed on site by) and send it. An RFI replaces the drawing-question flag and lives on one numbered list per job, chased until answered. An RFQ is the main platform's RFQ record, tied to the job and the estimate line; sending to vendors is a per-user rule, on by default for Chen, Jeanette, the PMs, the foremen and the designers; the prices that return show only to people allowed to see cost. An RFI to an outside architect or engineer goes through a PM first.

Where it lands: recording, who is here, photos and the transcript come in stage 3. Voices known automatically and the one-tap drafts follow in the two weeks after, once a real walkthrough has been tested in stage 0. This rests on the speech service chosen in stage 0 and is an estimate, not a measurement.

## The brain

Messages, voice notes, photos, published documents and log answers all go to the brain. From them it updates projects, tasks, notes and people's records. It acts on its own only inside the rules set for each person. Anything that moves money, commits the firm or reaches a client waits for a person's approval, as everywhere else in the platform. The mark on an out-of-date reply and the private catch-up notes are part of this and come in stage 3 and after.

## Stages and dates

| Stage | What the crew gets | Earliest | Likely |
|---|---|---|---|
| Before 0 | Alan approves the mock-ups. **Done 12-17:** "We should start building the app." The three items left open that day were settled the same day: the client report, Running Late and Report Done (kept), and the first-day walkthrough (redone, 20 to 20j) | | Dec 17 |
| 0 | The proof on two real phones: the existing app inside the installed shell, signing in, notified, clocked in from a pocket. Each reused piece walked as the person | Dec 21 | Dec 23 |
| 1 | **Chats.** The simple front; project, company and trade chats; read receipts; task, follow-up, assign, calendar event and the suggested action from a message; voice notes with text; translation both ways; notifications; sign-in by text code | Dec 30 | Jan 4 to 6 |
| 2 | **The clock.** Automatic in and out, breaks, supply runs, steps, foreman then PM approval into payroll; hours and cost shown approved and not approved, only approved posted | Jan 11 | Jan 15 |
| 3 | **Documents, end of day, reports, flags, delivery photo,** and the brain reading all of it | Jan 25 | Jan 29 |
| Store | Submitted at stage 2; two to four weeks of review. As of 12-20 the Apple enrollment has not started, so the date moves: six to ten weeks from the day it starts | | Late February at the earliest (was mid-February) |

**How stage 1 reaches the phones before Apple approves the account:** Android phones install the app directly. iPhones open it from a link and add it to the Home Screen, which is how the main platform already works on a phone. When Apple approves the account, iPhones move to the installed app with the same screens and the same chats. Nobody starts over.

### Before the App Store: what works from a link (Alan asked 12-17)

Yes, the app is used from a link before it is on the App Store. There are two links, and they arrive in this order.

**1. The web link (stage 1).** The person opens it, signs in, and adds it to the Home Screen. It then opens like an app.

| Works from the web link | Needs the installed app |
|---|---|
| Chats, photos, voice notes, translation | Clock in and out by location with the phone in a pocket |
| Read receipts, tasks, follow-ups, calendar events | The step count |
| Documents and plans, plan-change notices | Recording a long walkthrough with the screen off |
| To Do, the end-of-day assistant, reports and PDFs | Notifications on an iPhone that has not added it to the Home Screen |
| The clock by a tap, with the location read at that moment | |
| Notifications on Android; on iPhone once it is on the Home Screen (iOS 16.4 or later) | |

Saving with no signal works from the link through the platform's existing offline store; stage 0 tests it in a cellar before anyone relies on it.

**2. The test link for the installed app (stage 2).** The real installed app does not wait for the public listing. iPhones install it through Apple's TestFlight from a link (up to 100 people on the firm's own team with no review; more with a short beta review; a build lasts 90 days and is replaced by the next). Android phones install it from a link directly or through Google's internal testing. The public listing follows after Apple's review and changes nothing for the people already using it.

What this rests on: the Apple developer account. Enrolling as a company needs a D-U-N-S number and Apple's check of the firm, which can take a week or more. It is the longest wait in the plan and only Alan can start it. Without it, iPhones stay on the web link, which means no automatic clock on iPhones until it clears.

Same account on both links: a person who starts on the web link signs in to the installed app with the same phone number and finds the same chats. Nobody starts over.

603 Bergen and 140 Prospect Place start at stage 1 and get each later stage as it lands.

## Build order (started 12-17 on Alan's go: "Let's start building what we can")

Each piece is written against a walk that fails first, at 390 px, as the person. Nothing is removed from the main platform: the field app is a front that turns on by a switch, and with the switch off the platform is unchanged.

| Piece | What it is | Rests on |
|---|---|---|
| Stage 0 walk | Each reused piece done as the person; reuse, repair or rebuild | **Done 12-17** (`docs/FIELD_APP_STAGE0.md`). Messages reuse. Repair: a message into a task, the clock (large), the daily log, web notifications, saving with no signal. Rebuild: translation, notifications in the installed app |
| FA1, the frame | Home with the assistant pinned first and the person's chats; the five-item bar; the menu by role; the three looks | Running. Mock-ups 1, 6a, 19, 19a |
| FA2, the chat | The chat screen as drawn (2 to 5f, 12, 12a): read receipts, hold a message, the plus sheet, tagging | The stage 0 verdict on messages |
| FAC, the clock | **Started 12-17 night as two lanes** (approved hours only in job cost; the rules themselves), because stage 0 sized the clock at 7 to 11 working days plus 5 to 8 for the installed part, against about 8 in the plan. Runs beside FA2, not after it (Alan asked 12-17). The clock screens as drawn (8, 8a, 8b, 10, 11) and his rules: in on arrival; out past 75 feet for 3 minutes, never on a missing reading; one Clock Out that asks Lunch, Break or Done for the Day; it asks and never clocks anyone back in; 20 minutes past closing; late arrival; foreman then PM approval; only approved hours post. From the web link it works while the app is open. From a pocket it needs the installed app | The stage 0 verdict on the clock; the installed shell for the pocket part; the attorney before it is turned on for the crew |
| FA3, the project | Today, Documents, Photos, People, Schedule, Tasks; a task on a phase | Mock-ups 6 to 6i |
| FA4, the first day and To Do | The walkthrough (20 to 20j), To Do, My Hours | Mock-ups 9d, 10, 20 |
| Then | Translation and the assistant (needs the Anthropic key), sign-in by text code (needs the text-message account), the installed shell (needs the Apple and Google accounts) | Alan |

## What it costs

**Usage.** Less than the first version, because less is written from nothing. My estimate is 8 to 15 points of the weekly allowance each week for about five weeks, plus about a third more while the job-cost fixes run in parallel. Not measured. Stage 0 gives the first real number and I report it before going on.

**Money each month at 30 people (estimates, not quotes).** Unchanged: about $60 to $230 for text-message codes, speech to text, translation and reports, and the build service. Apple is $99 a year, Google $25 once.

## What I am unsure of, said plainly

- **The storage holds the first 30 people, not 200.** Project chats move into their own records, the way direct and group chats are already stored, which is enough for the beta and the first 30. Before the firm passes about 50 people, each message becomes its own record. That work happens behind the same screens; nobody using the app sees it.
- **Automatic clock-in on every phone.** Stage 0 tests it on two phones. Older Android phones are the usual trouble. The fallback is a tap, and the foreman sees who is not tracking.
- **The main platform has not carried a real job yet.** The field app will be its first real use. That is good for finding problems early, and it means the first weeks will find some.
- **The dates.** They are estimates from the size of the work, not from a measured rate. They are replaced after stage 0.

## How it is tested

The ten journeys from the first version stand, with two added: a message becomes a task assigned to someone else and both people see it; a sender sees who read his message and when. Each is written first and must fail before the work starts. The suites for messages, the clock and tasks are repaired in stage 1. Every build comes with a 15-minute checklist for a person with a real phone, because I cannot hold one.

## Risks

- **The men stay on WhatsApp.** A cutover day per job; the WhatsApp group locked with a last message pointing to the app; a photo or voice note must take fewer taps than WhatsApp.
- **A wrong automatic punch.** Every one notifies the man; he can dispute it with a reason; all edits are logged.
- **Location and steps for men paid as contractors.** A plain notice in Spanish and English at first sign-in; tracking only on the clock. Your attorney should confirm it before stage 2.
- **Apple's review.** The listing is by link only; the notice above is what reviewers look for; the crew does not wait on the review.

## Decisions

Settled by Alan on 12-16: sign-in by phone and text code; the job-cost fixes run in parallel; read receipts on.

Still needed:
1. **Approve the mock-ups** (or mark what to change), then this version and its stages.
2. **Steps:** who sees them. Until you say, nobody does.
3. **Phone testers:** you on iPhone, Angel or Chen on Android.
4. **Two rules carried over unless you say otherwise:** you can read every chat and each person's chat list says so; signing someone out everywhere wipes their phone's copy.
5. **One rule left on breaks:** minutes past 15, or a third break, are unpaid and shown to the foreman at approval (my recommendation).
6. **Accounts only you can open:** the new Anthropic key (needed for stage 1), the Apple and Google developer accounts (needed for stage 2), and the speech-to-text and text-message accounts I will name in stage 0.

## For a developer

- The field front is a mode of the existing single-file app for field roles and for office users on a phone: a new shell over the existing `msg*`, `tkg*`, `tk*` and Spanish code, with the heavy office modules left out of the field build to keep it small.
- The installed app is that build inside a native shell (Capacitor) with plug-ins for background location and geofences, native push, the pedometer, the camera and the recorder. The geofence events call the existing punch functions.
- Supabase stays as it is. Project chats become `thread:<id>` records linked to a job. Read times move from each person's private record to the thread. A server function fills each message's translation. Phone sign-in uses Supabase's text-code sign-in.
- Later, before 50 people: one row per message and per clock event, behind `cloud.js`.

**Clock in and out by location (Alan, 12-17).** Arriving clocks him in. Being more than 75 feet from the site clocks him out; the street in front, where the van unloads, stays on the clock. No break or lunch button on the screen. Stage 0 tests the 75-foot line at 603 Bergen on two phones: measured from the lot edge, held for 3 minutes before clocking out, and never on a missing reading. Alan confirmed these three rules 12-17. One Clock Out button asks Lunch, Break or Done for the Day. Changing clothes is not paid (Alan 12-17): the clock starts when the site opens for a man already there, and work runs to closing time, with the men off site about 5 minutes later. The week is Monday to Sunday. The hour never stops the clock, and the app never clocks a man back in (Alan 12-17): when lunch or a break runs out the phone asks whether he is still on it, and he answers. At closing the phone asks whether he is done; up to 20 minutes past closing is paid with no approval, and more than 20 minutes needs the foreman (Alan 12-17). A break past 15 minutes is unpaid for the extra and shown to the foreman (Alan 12-17). The end-of-day assistant (Alan 12-17) writes in the app language the user chose; asks a foreman for photos of his work and the crew's; asks about materials, subs and dates only when he has not already said; asks follow-ups drawn from the schedule, notes, chats and the brain, offering to help (for example drafting the material list for Chen); and, past 20 minutes after closing, asks whether the time is right and what he was working on, worded as thanks. The day report goes to the PM, into the job's daily update and onto the job in the ERP; the PM is told by a notification and a To Do row and acts from the report. Attachments show real previews. The assistant asks one question at a time and speaks naturally (Alan 12-17). A foreman's assistant acts like the crew's, with no pre-filled answers, and adds help (Alan 12-17). A foreman's questions are the ones a PM or director would ask (Alan 12-17): what was completed, with photos of what got done and anything the team should be aware of, are we ready for inspection, do you need any materials on site, do we need to schedule a sub; as the assistant learns the job they become specific (schedule Tino for the floors on a date, did the plumbing fixtures arrive, are there tiles to finish the bathroom floor redo), each drawn from the schedule, purchase orders and the punch list. No injury question at the end of day (Alan 12-17). Crew answer in their own words with no pre-filled answers; their three questions are what they worked on with photos, whether it is done, and whether they need materials, which goes to the foreman (Alan 12-17). A foreman gets five follow-ups at most, the rest in the morning (Alan 12-17). A first-day walkthrough at first sign-in is in (Alan 12-17). Angel and Alberto are both foremen. Hours not approved after one day remind the PM and after two days show to Alan; labor cost is fully loaded (wages, payroll taxes, insurance); the labor screen is for PMs and Alan by default (Alan 12-17). A tag notifies the person even when the chat is muted, sits in their To Do until read, and is given to their assistant to track and help with; typing letters after @ narrows the list by first name only; Not to Plan makes a punch-list item for the foreman; a day unverified after two days shows to the PM as overdue; only foremen, PMs and above tag Everyone (Alan 12-17). A late arrival starts the clock on arrival and shows the foreman how late; a foreman's own hours go to Chen; the foreman can move hours between tasks (Alan 12-17). Crew get a fixed short set of end-of-day questions, editable by an admin per role, plus an extra only when that person is named in a task, email, chat or note (Alan 12-17). Each person can name their assistant: one settings field (Alan 12-17, low priority, cheap). Screens carry no explanatory notes; a first-day walkthrough in Spanish is proposed to carry the rules.
