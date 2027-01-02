# The field app's design standard

Alan's picks, written down so every screen is held to the same thing. Change it only on his word, and log the change in `docs/DECISIONS.md`.

Source: the taste round of 2026-12-30 (`docs/design/taste/pair1.png` to `pair7.png`). His answer: "B for the clock and everything else is A". Rule `field.design` in `src/houserules.js`.

## How a screen gets made

1. **Brief.** Who is on the screen, where they are standing, and the one thing they came to do. What is left off, and where it went.
2. **Build it to this standard.** Walk the screen as the person first. (Until 2027-01-02 a picture he approved came before any code. On 01-02 he said: "you can do these things without asking me".)
3. **Proof.** The net green, then a picture of the built screen at phone size (390 px), uploaded to the field test site.
4. **Tell him after,** with the built screen, what changed and how it differs from what he last saw.
5. **His mark-up.** Keep, remove, change. His mark-up is built the same way.

The standing go covers bringing a field screen to this standard. It does not cover a new capability, a change to what a role may see or do, the live site, or the ERP: those go to him first. A page of the ERP is never shown inside the field app.

## What he picked

| # | Question | His pick | The rule |
|---|---|---|---|
| 1 | Clock: words and numbers, or a ring and bars | B, ring and bars | A person's own status is drawn: one ring for today, a bar for each day. The number is always written with it. (A second ring for the week was tried and dropped, 12-30.) |
| 2 | Clock: one flat page, or cards | B, cards (read from "B for the clock"; pair 2 was also a Clock pair) | The Clock groups its two parts as cards on a grey ground. Other pages stay flat unless he says so. |
| 3 | Chats: compact or roomy | A, compact | Lists are compact: about 62 px a row, name 15 px, second line 13 px. More rows on the screen beats bigger type. |
| 4 | Create: a list or tiles | A, a list | A menu of actions is a list, and each line says in a few words what it is for. |
| 5 | A task: everything on one page, or summary first | A, everything on one page | A record shows all of its detail on one page, in sections, and scrolls. Detail is not hidden behind taps. |
| 6 | Corners: squared or rounded | A, squared | Tabs, chips, cards, initials and buttons have squared corners (4 px). |
| 7 | Color: black and white, or one blue | A, black and white | Buttons, the lit tab and counts are black. Color appears only where it means something in the data. |

## What color means

- **Green:** running or on track (the clock is running, a phase is on track).
- **Amber:** paused or waiting (on lunch, on a break).
- **Red:** late or wrong.
- Nothing else is colored.

## Standing rules from earlier decisions

- One primary button a screen, and it is the safe next step.
- The bottom menu keeps its height (84 points with the phone's own inset). Only the plus is larger than the tabs (12-30).
- Line-drawn icons only. No emoji, no glyph characters as icons.
- Buttons are short, clear sentences or two words. Title Case on labels only.
- No notes or explanations on a page. If a page needs a note, the page is wrong.
- The crew never sees money. Hours only.
- Never scrolls sideways at 390 px. Tap targets at least 44 px tall and 8 px apart.
- Every page can be left by the phone's Back and by a Back or Close at the top (`field.back`).
- Spanish first for the crew: every word on a new screen gets its Spanish line.

## Open

- The first-day walkthrough offers three color themes (ink and paper, blue, white and black), by his earlier decision. Pick 7 makes white and black the look every screen is designed in. Whether the other two themes stay is his call.
- The ring measures today against 8 hours and the week against 40. Confirm these are the right yardsticks, or name others.
- His screenshots of apps he likes have not been sent yet.

## Approved pictures

| Screen | Approved picture | His words | Built | Proof beside the picture |
|---|---|---|---|---|
| Bottom menu | `docs/design/field/bar_proposed_chats.png`, `bar_proposed_clock.png`, column A | "Go with A" (12-30) | `src/fieldapp.js`, 12-30 | `docs/design/field/bar_built_beside.png` |
| Project page, Today tab | `docs/design/field/project_proposed_today.png` | "go with your recommendations" (12-31): the bottom menu stays inside a job, crew see names only. He did not mark the picture up; it is his to mark up. | `src/fieldproject.js`, 12-31 | `docs/design/field/project_today_built_beside.png` |
| Project page, Photos tab | None: built on his words | "Photos should be grouped by date" (01-01) | `src/fieldproject.js`, 01-01 | `docs/design/field/project_photos_built.png` |
| Project page, Documents tab | `docs/design/field/project_proposed_docs.png` | "It's good" (01-02; not marked up) | `src/fieldproject.js`, 01-02 | `docs/design/field/project_docs_built.png`. Differences: 5 changed sheets in the records, 3 drawn; the folder's search hint is "Search in this folder"; the PM sees New Revision above the search |
| Project page: People, Schedule, Tasks | None: built under the standing go (01-02) | Shown to him after | `src/fieldproject.js`, 01-02 | `docs/design/field/project_people_sched_tasks_built.png` |
| Clock page | `docs/design/field/clock_proposed.png` (one ring), also the page shown in the bar pictures | His picks 1B and 2B, then "go back to one ring" (12-30). He has not said the word yes to this picture; it was built on those words and is his to mark up. | `src/fieldclockpage.js`, 12-30 | `docs/design/field/clock_built_beside.png` |

Known differences between the built screens and the pictures:
- The built app has no drawn phone frame or status bar; the phone supplies its own.
- Project page, Today: the picture drew 4 phases with someone on them and the records give 5; people who have clocked out show as Left (not drawn); a long phase name wraps to two lines; rows are 54 points, not 48, so each Call is a full tap target. The other five tabs are not redrawn yet.
- In the Blue and the Ink and Paper themes the bar takes that theme's primary (blue, warm black). Only black and white was drawn.
- Chats, Projects, To Do and the Create sheet under the new bar are still the old screens (rounded corners, old rows). Each waits on its own picture.
