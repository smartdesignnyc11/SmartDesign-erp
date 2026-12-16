# The field and messaging app: build plan

For Alan's approval. Written 2026-12-16. Nothing is built yet. What Alan asked for is in `docs/FIELD_APP.md`; this is how it gets built, in what order, and what it costs.

## The answer

1. It is one real app for iPhone and Android, built once for both. It opens on the chats with the clock across the top. Everything else is one tap behind a project or in the side menu.
2. It shares one database with the main platform. A message, an hour or a plan exists once and both apps read it. Nothing is removed from the main platform.
3. The crew can be on it in two waves. Wave A is chats and the clock, earliest January 18, more likely the week of January 25. Wave B adds documents, daily logs and reports, about three weeks later. The store listing follows in late February.
4. Those dates rest on four things: the Apple account opened this week, someone at the firm testing each build on a real phone within a day, usage being available, and the first step below passing.
5. The first step is a proof, not a feature: an empty app on one iPhone and one Android phone that signs in, receives a notification, clocks in by location with the phone in a pocket, and saves with no signal. If any of those fail, I find out in days and for about 2 points of usage.
6. The biggest risk is not the code. It is the men going back to WhatsApp, and automatic clock-in misbehaving on some phones. Both are handled below.

## What each person sees

**Everyone.** A list of chats. A strip at the top shows the clock: "On the clock at 603 Bergen, 3 h 12" with a Break button. Inside a chat, a plus button offers Camera, Voice Note, Record Meeting, Delivery, Flag and File. Tapping the chat's name opens the project: its plans, filing sets, spec sheets, approved finishes, people and photos.

**Side menu.** My Hours, Documents, Daily Log, Reports, Settings. Later: requests, receipts, change orders, punch list, safety, tools.

| Person | Sees beyond the above |
|---|---|
| Laborer, carpenter, plumber, electrician, tiler | Only his chats, his jobs' documents, his own hours, his end-of-day question |
| Driver | The same, plus supply houses and delivery photos |
| Foreman | Who is on the clock today, hours to approve, plan changes to confirm, flags, the daily log |
| Sub, vendor or client who was invited | Only the chat they were invited to |
| Designer | Chats and the published sheets. Publishing is done in the main platform, where the Drive files are |
| PM, assistant PM, procurement | Sheets to verify, hours to approve after the foreman, flags sent to them, reports waiting for approval |
| Alan | Everything, and one hours summary per pay period listing only the exceptions |

What a person may do is a set of switches on the person (create chats, invite guests, request materials, approve hours, verify plans, record meetings). Each trade starts from a template, and you change any switch per person.

## How the two apps stay one system

Today the main platform saves each job as one large record, with its whole chat inside it. That works for a small office. It will not hold 30 to 200 people sending messages, photos and clock events all day, some of them with no signal.

So the things the field produces move into their own tables in the same database, one row each: a message, a clock event, a published sheet, a confirmation, a log answer. The app writes those rows. The main platform's Messages page, Time and Crew page and job Files read and write the same rows. The pay rules (overtime per week, the 8 h 15 check, lunch) stay in the main platform, in one place. The app records what happened; the platform decides what is paid.

Existing chats and hours are moved across once, checked by count, before anyone uses the app.

## Release one, exactly

**In**
- Chats: project chats (several per project), direct, company-wide and trade chats, each linkable to a project. Text, photos with a note on each, voice notes, files.
- Spanish and English both ways. Each person reads in their language; the original is one tap away. Voice notes show as text too.
- Notifications on the phone, with settings per person.
- The clock: automatic in and out by location, breaks, paid trips to a supply house, tap as the fallback, foreman then PM approval, then into the main platform for payroll.
- Steps while on the clock, stored with the hours. Shown to nobody until you say who.
- Documents: the designer publishes sheets from Drive, the PM verifies, the field sees only verified sheets, the foreman and PM confirm each change, and the old sheet leaves the field's view. The current set is kept on the phone for cellars.
- The end-of-day question, 10 minutes before each job's end of day, set per person or per project. One reminder, then the foreman is told.
- Reports: daily, weekly, monthly and per project, written from the day's messages, photos, logs and hours. Internal ones go out on their own. A client report waits for approval.
- Flags: Safety, Missing Material, Damage, Drawing Question, Delay, each to the people you confirmed.
- Delivery photo, filed to the job.
- Works with no signal and sends when back in range.

**Not in release one**
- Requests, receipts, change orders, punch list, safety talks, tools in the side menu.
- The assistant proposing records from messages, the private catch-up notes, and the mark on an out-of-date reply. These are the second release; they need the chats to exist first.
- Guests in the beta. Invited subs are in from the start; invited clients and vendors come right after Wave A, so a client's first impression is not a test build.
- The 2 PM lunch check (parked by you), who works where tomorrow (left out by you).

## How the hard parts work

**The clock.** Each job and supply house is a circle on the map. The phone tells the app when it crosses one, even in a pocket. The man gets a notification each time: "Clocked in at 603 Bergen, 7:58." If it is wrong he says so with a reason, and every correction is logged. Leaving must hold for a few minutes before it counts, so a walk to the truck does not clock him out. "Every second" is honest to within a minute or two of arrival; a phone cannot do better than that from a pocket. If a phone has location turned off or its battery saver kills the app, the foreman sees that man as "not tracking" and the man taps in.

**Documents.** When the designer presses Publish, the server takes its own copy of the PDF, so a later edit in Drive cannot change what the field is building from. Publishing requires a one-line note of what changed. The app shows the old and new sheet with the changed areas marked. An AI summary of the change is drafted for the designer to correct before it goes out; it is never sent unchecked.

**Voice and language.** A voice note is sent as sound, turned into text by a speech service, then translated. Translation runs on the server with the small model, inside the AI spending caps the platform already has.

**No signal.** The phone keeps its own copy of the man's chats, today's sheets and his clock. Anything he does is saved on the phone first and sent when it can be. Clock events carry the time they happened, not the time they arrived.

**Flags and reports reuse what exists.** A Missing Material flag becomes a request on the Buy Board. A Drawing Question becomes a site question for the PM. Reports are filed on the job. No new queue is created in the main platform.

## Order of work and dates

| Step | What | Done by |
|---|---|---|
| 0 | The proof on two real phones (Android first; iPhone as soon as Apple approves the account) | Dec 22 |
| 1 | The shared tables, the security rules, moving existing chats and hours, the main platform reading them | Dec 30 |
| 2 | Chats, voice, translation, notifications, offline | Jan 8 |
| 3 | The clock, approvals, steps | Jan 18 |
| A | **Wave A on 603 Bergen and 140 Prospect Place** | Jan 18 earliest; week of Jan 25 likely |
| 4 | Documents | Jan 27 |
| 5 | End-of-day questions, reports, flags, delivery photo | Feb 5 |
| B | **Wave B on the same two jobs** | Feb 8 to 15 |
| 6 | Store submission, with two to four weeks of review | Listed late February |

After step 0 I replace these dates with ones based on what the proof measured.

## What it costs

**Usage.** Heavy. My estimate is 10 to 20 points of the weekly allowance each week for six to seven weeks, with the lanes on Opus. This is not measured. Step 0 costs about 2 points and gives the first real number; I report it before going on.

**Money each month, at 30 people (estimates, not quotes).**

| Item | About |
|---|---|
| Apple developer account | $99 a year |
| Google developer account | $25 once |
| Text-message sign-in codes | $10 a month |
| Speech to text | $15 to $40 a month |
| Translation and reports (AI) | $30 to $80 a month, inside the caps; the firm cap of $150 may need raising |
| App build service | $0 to $99 a month |
| Database and photo storage | Already paid; photos add about 5 GB a month |

## How it is tested

Ten journeys are written first and must fail before the work that fixes them starts:

1. A laborer arrives, is clocked in, takes lunch, leaves. His hours go foreman, PM, payroll.
2. A supply run is recorded and paid.
3. The foreman sends a voice note in Spanish. Chen reads it in English in the main platform and replies. The reply arrives in Spanish with a notification.
4. Photos taken in a cellar with no signal arrive on the job when the phone is back in range.
5. The designer publishes a revised framing plan. The PM verifies. The foreman confirms. The old sheet is gone, on the phone too.
6. The 4:20 question is answered by voice and photos and becomes the daily report. Unanswered, it reminds once, then tells the foreman.
7. A Safety flag reaches the foreman, the PM and Alan at once.
8. A sub invited to one chat sees that chat and nothing else.
9. The weekly report goes out; the client report waits for approval.
10. A lost phone is signed out everywhere and its copy is wiped.

**What my checks cannot check.** I cannot hold a phone. Location in a pocket, notifications, the camera and the recorder can only be proven on real devices. Every build comes with a 15-minute checklist for a person at the firm, and nothing is called done on my screen tests alone. I recommend you on an iPhone and Angel or Chen on an Android phone.

## Risks and what I do about them

- **The men stay on WhatsApp.** Each job gets a cutover day. The WhatsApp group is locked to admins with one last message pointing to the app. Sending a photo or a voice note must take fewer taps than WhatsApp, and I count them.
- **Automatic clock-in is wrong on some phones.** Every automatic punch tells the man. He can dispute it. The foreman sees who is not tracking. Step 0 tests this before anything is built on it.
- **Location and steps on personal phones of men paid as contractors.** The app shows a plain notice in Spanish and English at first sign-in and tracks only while on the clock. Your attorney should confirm this before Wave A.
- **Apple rejects a tracking app.** The listing is unlisted (link only), the notice above is what reviewers look for, and the beta does not depend on the review.
- **Two apps drift apart.** One database, one set of pay rules, and the ten journeys cross both apps.
- **This pauses the job-cost fixes** from the 12-13 report. The app lives in its own files, so one lane can fix job cost while another builds the app. That raises weekly usage by about a third.

## Decisions I need from you

1. **Approve this plan and the two waves.**
2. **Sign-in by phone number and a text code** for the crew (no email needed). It needs a small text-message account, which I will name in step 0. Recommended.
3. **Steps:** who sees them. Until you say, nobody does.
4. **Speech-to-text service:** I recommend one outside service that handles Spanish, English and several speakers, with a no-retention setting. I confirm the provider, price and data terms in step 0 before you open the account.
5. **Job-cost fixes in parallel:** recommended, yes.
6. **Phone testers:** you on iPhone, Angel or Chen on Android.
7. **Carried over from the main platform unless you say otherwise:** you can read every chat and each person's chat list says so; nobody sees when a colleague read a message; signing someone out everywhere wipes their phone's copy.
8. **Accounts only you can open:** Apple and Google developer accounts in the firm's legal name, and the new Anthropic key.

## For a developer

- One codebase in React Native (Expo) under `fieldapp/`; built in the cloud for iOS and Android; small fixes delivered over the air between store versions.
- Supabase stays the backend: new tables (`chats`, `chat_members`, `messages`, `clock_events`, `places`, `sheets`, `sheet_acks`, `log_answers`, `flags`, `reports`) with row-level security by membership and permission; storage for photos, audio and sheet copies; realtime for chats; native push through Apple and Google alongside the existing web push.
- `platform/public/cloud.js` gains an adapter that fills `DB.threads`, each job's chat and `DB.time` from the tables and sends writes to them, so the 200,000 lines above it keep reading the same shapes.
- Tests: the database rules on local Postgres (the pattern of `platform/test/schema_pg_test.py`), sync and outbox unit tests, screens through the web build in Playwright, live checks in the QA workspace, and the device checklist.
- If step 0 fails for a reason in the build tooling, the fallback is the same screens in a web shell with native location, push and camera plug-ins.
