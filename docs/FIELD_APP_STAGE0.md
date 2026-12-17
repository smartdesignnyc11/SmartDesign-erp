# Field app, stage 0: what the platform already does, walked as each person

2026-12-17. Build of master at e82964f (`python3 build.py`, one build). Phone 390x844, touch, Chromium. Demo data only.

The walk is `tests/field_stage0_walk.py`: 63 steps, one PASS or FAIL line each. Last run: **46 pass, 16 fail, 1 not run**, about 3 minutes. It is the first check the field app is built against; every failing step below fails in it.

How it was done. Each person was signed in by a function call (`signIn` + `render`). Every step after that is a tap, a typed field or a read of the screen, and the result is then checked in the records (hours in a pay run, labor in job cost). Two things were set up by a call, and the script says so: the firm's day moved to Fri 9/4 for the clock (the seed already holds a closed 9/3 shift for every crew member), and the owner's Team page opened by `setView` (see Spanish). The browser clock is installed so the demo's site-hours clock reads 7:34 AM at the start.

## The seven verdicts

| Piece | Verdict | In one line |
|---|---|---|
| 1. Messages | **Reuse** | Job, direct and group chats, photos, and the field seeing only its jobs all work as the people do them. Two older message suites are red and stay red. |
| 2. A message into a task | **Repair** | Long press, Make a Task, Hand Off and Accept work. The task is made for the sender, sits outside the receiver's Tasks list until accepted, and drops out of the sender's sight once accepted. |
| 3. The clock | **Repair** (large) | Automatic clock-in with the app open, the work split at clock-out, foreman approval, the pay run and job cost all connect. Unapproved hours already count in job cost, and five coded rules differ from Alan's 12-17 rules. |
| 4. Spanish | **Reuse** the screens, **Rebuild** translation | The field screens read in Spanish. The crew cannot turn it on until the review is signed off, and no line is translated today: the Traducir slot needs a server that is not built. |
| 5. The daily log | **Repair** | The foreman files a full log with photos in seven steps. The PM is not told, and the PM's page for the job shows a summary with no way to acknowledge it. |
| 6. Notifications | **Repair** (web), **Rebuild** (installed app) | The hosted copy has Web Push for messages with server-side rules; the single-file app has only the unread badge. A job-chat line buzzes only the people @mentioned. |
| 7. Saving with no signal | **Repair** | A message and a clock-out made with no signal are kept on the phone and survive a reopen, under a clear No Signal banner. The line itself says Sent before it has gone out, and a photo taken with no signal is never retried. |

## What most changes the plan and its dates

1. **The clock is a rework, not a reuse.** The plan treats the clock as built and adds background location in stage 2. The walk found the coded rules are the older ones: a 250 m site radius (Alan: 75 ft, from the lot edge), 15 minutes away before clocking out (Alan: 3 minutes), lunch taken off automatically (Alan: Clock Out asks Lunch, Break or Done), an unanswered 8 h 15 question that clocks the man out after 30 minutes (Alan: the hour never stops the clock), no 20-minutes-past-closing rule, and foreman approval only (Alan: foreman, then PM). Only 121 State has a site location in the data; every other job has none, so automatic clock-in cannot work there. My estimate for the clock repair is 7 to 11 working days before the native background location (5 to 8 more). That is more than the stage 2 window in the plan (about 8 working days from Jan 4 to Jan 15). Unless the clock rules start in parallel with stage 1, stage 2 is likely to slip about a week.
2. **Unapproved hours already post to job cost.** A crew member's submitted, unapproved 7.5 h raised 121 State's labor cost from $3,390.01 to $3,737.71 before anyone approved it (`jobFin` counts every entry not rejected, open ones too). The plan's rule, "hours and cost shown approved and not approved, only approved posted", is a repair to `jobFin` (wrapped 9 times) and to every report that reads it. It matters before stage 2: the field app will create many more open and unapproved entries.
3. **Photos taken with no signal are lost to the office, and a line with no signal says Sent.** In the hosted copy, a photo is uploaded once when it is sent; if that fails it is only logged (`putBlob` wrapper, `src/app.js` 54114), with no queue and no retry. The record says the photo is there, and the office cannot open it. On the phone, a line written in a cellar is marked Sent before it has left. Stage 1 is chats with photos, and the plan says saving with no signal "works from the link". Both need fixing in stage 1, not after.

Also worth Alan's attention: a job-chat line notifies only the people @mentioned in it. With project chats as the app's front door, most posts would buzz nobody. This is a one-line rule in `platform/netlify/functions/lib/notify.mjs`, and it is his call.

## What puts accurate hours, payroll or job cost at risk

- **Unapproved hours in job cost** (above). Job profit, overspend catches and the WIP all read `jobFin`.
- **A hand clock-in goes to the job on screen, not the job he is at.** `clockEvent` (`src/app.js` 16358) clocks in to `S`, the selected project. A crew member on two jobs (Alberto is on 121 State and 206 Lenox) who taps Clock In with the wrong job showing posts his day to the wrong job. The distance is kept, and a punch more than 250 m off site needs the approver's reason (`timeOffSite`), so it is caught at approval and not before. The automatic punch picks the nearest site (`tkgSiteNear`).
- **Lunch is deducted, never asked.** 30 minutes comes off any day of 6 h or more (`timePaidDayH`, `siteHours().lunch`), whether lunch was taken or not.
- **The 8 h 15 question closes punches by guess.** With no answer in 30 minutes, the app clocks the man out at his last reading on site (`tkStillCheck`, `TKG_NOTICE`). The punch is held from pay until he confirms (`timeHeld`), so pay is safe. The hours shown before he confirms are a guess.
- **No PM approval.** Approved by the foreman is approved for payroll. The pay run then holds it ("Build Payroll from Approved Time" on Accounting > Bills and Payroll > Payroll).
- **Overtime is right for the plan's week.** Overtime is counted past 40 h, Monday to Sunday, at 1.5x (`OT_WEEK_H`, `OT_RATE`, `timeOtWeeks`). It is counted once across pay runs, and overlapping punches are held (`tkHoldOverlaps`).

---

## 1. Messages: Reuse

**Done.** Angel (foreman) opened Messages from the bottom bar. The 121 State job chat was folded under More Job Chats because it was empty, and he opened it there. He typed a line and tapped Send, then sent a photo with + > Photo or File. Alberto (crew) saw the row "121 State Street · Team · Angel: [subfloor.png] · 2 unread", opened it, and read both the text and the photo. Alberto started a direct chat (New Message > Angel > Start Chat > Send), and it was at the top of Angel's list. Angel started a group with Alberto and Chen (New Message > two people > group name > Start Chat > Send), and it was in Chen's list. Alberto's list held exactly his two jobs (121 State, 206 Lenox) and no client threads. Angel's list held only 121 State. 13 of 13 steps pass.

**Notes.**
- Angel holds a task on 206 Lenox but is not on that job's team list, so he has no chat there. The team list is the PM's (`msgTeamSeed`). The field app should check that every person with work on a job is on its team.
- An empty job chat hides under More Job Chats. On the field front, where the job chat is the home screen, it must always be shown.

**Key functions** (`src/app.js`): `msgThreadsFor` 205815 (not wrapped), `msgVisible` 205838 (not wrapped), `msgFieldJob` 205709, `msgNewThread` 206697 (not wrapped), `msgStamp` 207296 (not wrapped), `sendChat` 8254 (wrapped 5 times: 107826, 190619, 190676, 199682, 207255), `renderChat` 8246 (wrapped 2 times: 207020, `p2nav.js` 466), `msgListHtml` 206925.

**Suites.**
- `messages_lane_test.py`: 4 FAILED of 70, the same as on 11-19. They are the unread counts: Messages' number is not Team + Mail + Field, and reading a thread does not lower every place equally. This breaks "one question, one number".
- `messages2_test.py`: 6 FAILED of 73, the same as on 11-19. Three are the suite's own expectations of an older screen and three are timeouts on the same selectors. The suite is stale and the app is not wrong here.
- `read_receipts_test.py`: 10 of 10 pass.
- Platform: `fieldjobs_test.mjs` 7 of 7 and `cloud_merge_test.mjs` 19 of 19 pass.

**Not proven, needs a real phone.** The camera button (`#msg-cam`) and HEIC photos from an iPhone. Upload time on a weak signal. Two phones seeing the same line through the hosted sync (here both people used one browser's local data).

**Size.** Fixing the unread count disagreement takes 0.5 to 1 day (the four failing checks say exactly what disagrees). The rest of stage 1's chat work is new work, as the plan says. This rests on the code being in one section with few wrappers and a green read-receipt suite.

## 2. A message into a task: Repair

**Done.**
1. Angel posted "order 40 joist hangers" in the job chat and held his finger on it. The sheet offered Reply, Make a Task and Copy.
2. Make a Task made "STA-27" for **Angel**, due today, with a link back to the message. Nothing asked who it was for.
3. He opened it (hold > Open Task), tapped Hand Off and picked Chen. The hand-off was recorded as offered.
4. Chen found it on her Today with Accept, but not in her Tasks list.
5. Chen tapped Accept and it became hers.
6. Angel then could not find it anywhere: not on his Today, and the field menu has no Tasks page.

5 of 8 steps pass.

**Fails.**
- No assignee choice at the moment the task is made.
- An offered hand-off is not in the receiver's Tasks list.
- After acceptance the sender loses sight of it. Nothing on the field side shows what he is waiting on.

**Key functions.** `msgMakeTask` 206864 (wrapped once, `tasks.js` 1441, the duplicate guard). `msgSheet` 207208 and the long-press listener at 207220. `crCreateTask` 124908 (wrapped 2 times: 204622, `meeting.js` 2525). `tdyHandOff` 203969 (wrapped once, `taskfield.js` 113). `tdyAccept` 203987.

**Suites.** `tasks_field_test.py`: 100 of 100 pass.

**Not proven, needs a real phone.** In Chrome's touch emulation, the sheet opens on the hold, but lifting the finger fires a click that lands on the sheet's backdrop and closes it at once. The walk ends the hold with a touch-cancel to get past this. Whether an iPhone or Android phone does the same is not known, and it is the first thing to try on the two phones. If it does, Make a Task cannot be reached on a phone.

**Size.** 2 to 3 days: an assignee picker on Make a Task, offered hand-offs in Tasks, and a Waiting On list for the field. All three ride on records that exist (`rec.handoff`).

## 3. The clock: Repair (large)

**Done.**
1. Alberto (crew) opened Clock at 121 State with the phone at the site. He tapped Turn On Automatic Clock-In, read the notice and tapped I Agree. The next location reading clocked him in automatically ("Clocked in at 121 State Street, 7:34 AM", Undo). The entry is marked automatic and keeps the distance (0 m) and accuracy.
2. The screen had no lunch or break control.
3. At 3:34 PM he tapped Clock Out. It asked "Which of today's work did they go to?", with the line he leads ticked, and he confirmed. The entry was 7.5 h after a 30-minute break, submitted, on cost code 03.
4. Angel (foreman) found it on Crew with Approve and approved it ("Alberto · 9/4 — 7.5 h approved").
5. The controller went to Accounting > Bills and Payroll > Payroll and tapped Build Payroll from Approved Time. The entry went into the run.
6. Job cost rose $347.70 (7.5 h at $38 loaded) **at the submit**, not at the approval.

10 of 13 steps pass.

**What location does today.** It works only with the app open, by consent. After the notice, a reading inside a site's radius clocks in, and 15 minutes outside clocks out at the time he left. A reading less accurate than the radius asks instead of punching. Location is kept only at the punch, never as a track. Clock In and Clock Out by hand stay, and record the distance. The automatic clock watches only inside a window (default Monday to Friday, 07:00 to 17:00, `tkgWatching`). `fieldclock.js` says plainly that background geofencing needs a native wrapper and is not built.

**Rules already coded** (`src/fieldclock.js` unless named):

| Rule | Coded | Alan 12-17 |
|---|---|---|
| Site line | radius 250 m (`p.project.geo.radius`, `tkgSiteNear` 101) | 75 ft from the lot edge |
| Time away before clocking out | 15 min (`TKG_AWAY_MIN` 35) | 3 min, never on a missing reading |
| Site hours | 07:00 to 17:00, Mon to Fri (`TKG_WIN_DEF` 437, `siteHours` app.js 2072) | per job, set by the site's open and close |
| Lunch | 30 min taken off any day of 6 h or more (`timePaidDayH` app.js 15476) | Clock Out asks Lunch, Break or Done |
| Break past 15 min | not coded | the extra is unpaid and shown to the foreman |
| 8 h 15 check | asks at 8.25 h, every 60 min after; no answer in 30 min clocks out at the last reading and holds the punch (`TKG_STILL_H` 514, `tkStillCheck` 524) | asks; the hour never stops the clock |
| Past closing | not coded | up to 20 min paid, more needs the foreman |
| Overtime | past 40 h a week, Monday to Sunday, at 1.5x (`OT_WEEK_H`, `OT_RATE` app.js 16563, `timeOtWeeks` 16577, `timeWeekOf` 16618) | the same |
| Overlapping punches | held out of the pay run until the foreman picks (`tkTimeOverlaps` 801, `tkHoldOverlaps` 837) | |
| Off-site punch | needs the approver's reason (`timeOffSite` app.js 15729) | |
| Approval | foreman only (`fHoursToApprove` app.js 15601, `timeApprove` 15790) | foreman, then PM |

**Key functions.**
- `tkGeoTick` 270 (not wrapped), `tkgPunchIn` 113, `tkgPunchOut` 142.
- `startGeofence` app.js 16319 (not wrapped). It uses `watchPosition`, which a browser serves only while the page is open.
- `clockEvent` app.js 16358 (wrapped 4 times: 68135, 68171, 68364, `taskfield.js` 382).
- `renderTime` app.js 16059 (wrapped 4 times: 47262, 68500, 110701, `acctpages.js` 845).
- `payrollFromTime` app.js 16638 (wrapped 2 times: `livejobs.js` 675, `fieldclock.js` 867).
- `jobFin` app.js 31427 (wrapped 9 times: 32200, 36358, 38538, 126619, 135495, 141821, 172774, 191390, `p0money.js` 323). The labor line is at 31491: every time entry not rejected counts.

**Suites.** `fieldclock_test.py` 121 of 121 pass. `labour_rules_test.py` 65 of 65 pass. `punch_safe_test.py` 178 of 178 pass. These suites pin the current rules, so they will need the approved changes to the rules (process rule 8) when the clock is reworked.

**Not proven, needs a real phone.**
- Every location result here is emulated: the accuracy of a reading inside a brownstone, the 75 ft line at 603 Bergen, how often a phone in a pocket reports.
- iOS stops a web page's location in the background, so on an iPhone from the link the automatic clock works only while the app is on screen.
- The leave-the-site clock-out was not walked; `fieldclock_test.py` covers it.

**Size.**
- Rules to Alan's 12-17 list: 4 to 6 days.
- Approved versus unapproved in `jobFin` and the reports that read it: 2 to 3 days.
- PM approval after the foreman: 1 to 2 days.
- Native background location and geofences (Capacitor), calling the existing punch functions: 5 to 8 days plus device testing.

What this rests on: `fieldclock.js` is 1,586 lines with a 121-check suite to change alongside. `jobFin` has 9 wrappers to read before its root changes. Nothing here was measured on a lane, and the native part has not been tried at all.

## 4. Spanish: Reuse the screens, Rebuild translation

**Done.**
1. Alberto opened the menu. There was no Idioma · Language control: it stays hidden until the owner records that the Spanish words were reviewed (`esReviewed`), and they are not.
2. As the owner, I looked for the Team list's language select from the phone menu (Team, Company Settings, the setup page) and did not find it. `spanish_test.py` reaches it by calling `setView('proj')`, and the walk did the same, saying so. The select then saved Spanish for him.
3. As Alberto, Clock, Requests, Schedule and Messages read in Spanish. The one English sentence left was the Messages notice "Chats here are company records; the owner can read them."
4. In the job chat, Angel's English lines carried Traducir. Tapping it said "Para traducir hace falta la app de la empresa en línea", and nothing was filled.

6 of 10 steps pass.

**The translation slot.** Each message has a place for its translation (`m.tr[lang]`, read by `msgTextFor`). Today it is filled only when someone taps Traducir (`esTranslateLine`). That goes to the platform hook `MSG_TRANSLATE`, which is not set, or to the AI service through `esAiTranslate`, which needs the hosted copy. Nothing translates on send. A push notification's title is in Spanish for a Spanish reader, but the line itself is not translated.

**How the Spanish was checked.** The check is a word list (the visible text with no common English words), not a reading by a person. The screenshot `spanish_clock.png` shows the Clock in Spanish. Jeanette's review is still the real test.

**Key functions** (`src/field_es.js`): `esOn` 37, `esPass` 243, `esSetLang` 331, `esLangCtl` 360, `esAiTranslate` 547, `esTranslateLine` 574, `esChatDecorate` 599, none wrapped. `msgTextFor` app.js 206156 (wrapped once, `field_es.js` 532). `renderUsers` app.js 20244 (wrapped once, `field_es.js` 377).

**Suites.** `spanish_test.py` 120 of 120 pass.

**Not proven, needs a real phone.** Voice in Spanish (the recogniser asks for es-US), and the speed of the Spanish pass (a MutationObserver over every redraw) on a low-end Android.

**Size.**
- Translation on send, both ways, by a server function that fills `m.tr`: 2 to 3 days.
- A phone path for the owner's language select: half a day.

The review sign-off is Alan's and Jeanette's call, not code.

## 5. The daily log: Repair

**Done.**
1. Angel opened Daily Log from the bottom bar. It is seven steps: Weather (Clear, 64), Crew (filled from the clock), On Site, Work, Delays & Safety, Photos, Sign Off.
2. Delays & Safety would not let him past until he answered yesterday's carried delay (Still Delaying).
3. Take Photos added two pictures, so the log showed 3.
4. He ticked "I was on site today" and tapped Sign and Send. The record was signed with 3 photos.
5. Alan (PM): nothing on his Today named the log, and no notification was raised.
6. On Projects > 121 State Street > Site, "Today on Site" showed the crew hours, progress, "6 today" photos and the problems from the log. There was no Acknowledge there, and the rows do not open the signed log.

5 of 8 steps pass.

**Fails.**
- The PM is not told.
- The PM cannot acknowledge the log from where he finds it. The Acknowledge button (`dlAckHtml`, `dlAck` 169300) exists only inside the log's own sheet, which this path does not reach.

**Key functions** (`src/app.js`): `dlRenderFlow` 169361, `dlWire` 169430, `dlSignBlockers` 168938, `dlSubmit` 169629 (wrapped once, `jobpage.js` 1349, a warning on the hours), `fRenderLog` 51198 (wrapped once, 169675), `dlClockFor` 168846 (crew hours come from the clock).

**Suites.** There is no suite of the log's own. `labour_rules_test.py` (65 of 65) covers its hours. `daywalk.py` and `cycle_walk.py` touch it and were not run (they are long, and they are not this piece's).

**Not proven, needs a real phone.** The camera on Take Photos, several photos at once from the phone's library, and the log on a weak signal.

**Size.** 1 to 2 days to tell the PM (a To Do row and a push) and put Acknowledge where he lands. The plan's end-of-day assistant is new work on top of this.

## 6. Notifications: Repair (web), Rebuild (installed app)

**Done.** Angel posted "@Alberto bring the long level tomorrow". No browser notification was raised, and no service worker runs in the single-file app. Alberto's Messages tab showed the unread count. 1 of 3 steps pass. The rest of this piece was read from the hosted code, as asked. I did not sign in to the live site.

**What exists in the hosted copy.**
- `platform/sw.src.js` caches the app shell (never data or `/api`). It shows a push, one per conversation by its tag, and opens the conversation when tapped (`notificationclick` > `sdp-open` > `msgOpenFromUrl`).
- `platform/public/cloud.js` turns push on when the person allows notifications: VAPID, then `push_subscribe`.
- After each saved line the app calls `/api/notify` (`msgNotify` app.js 206595, `msgNotifyFlush` 206604, retried after 15 s and on `online`).

**Who is told** (`platform/netlify/functions/lib/notify.mjs`, `notifyMessage`):
- a direct or group chat: every other member;
- a job chat: only the people @mentioned in the line who may read it;
- the field: only on its own jobs, never a client-thread line or a money card;
- never the sender;
- at most one notification per conversation per person every 2 minutes (`notify_claim`).

The title is in Spanish for a Spanish reader. Other than messages, only the watcher's run pushes. Daily logs, hours to approve, hand-offs and the To Do list do not. There are no settings per person, and no mute or tag rules. `notify()` app.js 16345 is the in-page `Notification` plus a toast, used while the app is open.

**Suites.** `platform/test/notify_test.mjs` 24 of 24 pass. `cloud_merge_test.mjs` 19 of 19 and `cloud_boot_merge_test.mjs` 6 of 6 pass.

**Not proven, needs a real phone.** All of it: delivery to an Android phone and to an iPhone from the Home Screen (iOS 16.4 or later), the lock screen, a tap opening the conversation, and the 2-minute quiet window in real use.

**Size.**
- The job-chat rule, settings per person, and pushes for logs, hours and hand-offs: 2 to 3 days on the web push that exists.
- Native push in the installed app (APNs and FCM through Capacitor): 3 to 5 days in stage 2.

## 7. Saving with no signal: Repair

**Done.**
1. Angel clocked in on his Today (by tap, with location).
2. The browser was put offline. A banner said "No signal — everything you do is saved on this phone and syncs when you are back." He sent a line in the job chat and it showed in the thread, marked with one tick labelled **Sent**.
3. He clocked out on Today, with the location at the punch kept.
4. The browser was put back online and the app reopened. The message and the clock-out were both there.

6 of 7 steps pass. One step not run.

**Fails.** The line says Sent with no signal. `msgTickHtml` (app.js 206238) draws one tick titled "Sent" whenever the cloud is not in step, and two ticks titled "Delivered" once it is. So one tick means "saved on this phone", and its word says otherwise. The banner is drawn by `mNet` (app.js 91156).

**What the hosted copy adds** (read, not run).
- `cloud.js` keeps a marker for unsynced edits. It retries every 15 s and when the signal returns, and pushes before pulling at the next boot (`pushPending`). It merges by record when another phone saved first (`merge3`).
- The page header shows "Not synced yet" (the `saveStatus` wrapper, app.js 54104), and the banner shows while the phone is offline. Neither is on the line.
- **Photos are the gap.** `putBlob` (app.js 13421, wrapped once at 54114) saves to the phone, then calls `Cloud.putBlob` once. A failure is only logged. There is no queue and no retry, so a photo taken in a cellar never reaches the office.

**Key functions.** `persist` app.js 2753 (wrapped 4 times: 54089, 157721, 196211, `livejobs.js` 718). `load` app.js 2285 (wrapped once, 53978). `putBlob` and `getBlob` app.js 13421 and 13430 (each wrapped once). `cloud.js`: `push` 420, `pushPending` 451.

**Suites.** `signin_boot_test.py` passed 34 of 34 on 11-18 and was not re-run. Its offline part covers the hosted boot. Platform `cloud_boot_merge_test.mjs` 6 of 6 pass.

**Not proven, needs a real phone.**
- A real cellar.
- A GPS fix with no data signal: `getGeo` waits up to 8 s.
- Safari clearing a website's stored data after 7 days without a visit, for a copy that was not added to the Home Screen. Unsynced edits would be lost with it.
- The hosted queue end to end. `tests/hosted_mock.py` models office roles only, so this needs a mock extended to field roles, or the two phones.

**Size.** 2 to 3 days: the line's own word (Waiting for Signal, then Sent, then Delivered) and an upload queue for photos with retry, so that the photo record says where the photo is.

---

## Not run, and what this report rests on

- **Not run:**
  - The leave-the-site automatic clock-out (covered by `fieldclock_test.py`, which passed).
  - The hosted copy offline, end to end.
  - Push delivery on any phone.
  - A second device for any piece.
  - `daywalk.py`, `cycle_walk.py`, `payrun_test.py`.
- **Instrument limits.** Both people used one browser's data, so sync between phones is not tested. Location, touch and offline are Chrome's emulation. The Spanish check is a word list. Signing in and two set-ups are function calls, and the script says where.
- **The estimates** are mine. They come from the size of the code, its wrappers and its suites, and none was measured on a lane. Together: 7 to 11 days for the clock before native location, and 8 to 13 days for the other six pieces, before the plan's new work.
- **Screenshots** of the failures, saved outside the repo in `/tmp/claude-0/-home-user-SmartDesign-erp/3790d9e3-f6b0-5a44-9d80-20b4623852d4/scratchpad/stage0/`:
  - `task_made_for_sender.png`: a new task with no assignee choice;
  - `sender_loses_task.png`: the foreman's Today after Chen accepted;
  - `clock_no_lunch_control.png`: the Clock with no lunch or break;
  - `spanish_clock.png`: the Clock in Spanish;
  - `traducir_needs_server.png`: "Para traducir hace falta la app de la empresa en línea";
  - `pm_today_no_log.png`: the PM's Today with no word of the log;
  - `pm_site_no_ack.png`: the job's Site with the log summary and no Acknowledge;
  - `offline_line_says_sent.png`: the No Signal banner, and a line sent with no signal marked Sent;
  - `4_spanish_the_owner_sets_the_crew_member_to_spanish_on_the_t.png`: the owner's menu with no path to the Team list's languages.
