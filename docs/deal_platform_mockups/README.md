# Deal-matching platform: mock-ups

Source for the design canvas at https://claude.ai/artifact/W89FREW2FwtWvLLUnx6kQ9 (private to Alan until he shares it), made the same way as the field app's (`docs/field_app_mockups/`): one 390 x 844 phone board per page, web boards where the page map says Web, invented data, numbered by the page map (`docs/source/Deal-matching_platform_page_map_v1.pdf`, Alan, 12-20).

Drawn as Daniel Reyes, an LP at an invented family office, matching to his Fund II buy box. The platform name is a placeholder until the brand is picked (open decision in the page map). Play on Home clicks through the loop.

## Round 1 (12-20): core loop 1, an investor finds a deal and gets into the room

| Board | Page | File |
|---|---|---|
| B1 | Home (Today) | `Main.dc.html` |
| C1 | For You | `ForYou.dc.html` |
| C1a | Pass, with a reason (goes to the sponsor without the name; tunes the buy box) | `PassReason.dc.html` |
| C4 | Deal teaser: the ask, the capital stack bar, Score and Fit | `Teaser.dc.html` |
| C5 | Deal Score breakdown: 4 x 25 with drivers, analyst note, Fit and the one criterion missed | `Score.dc.html` |
| C4a | Request access: accreditation, what the sponsor sees, the NDA | `RequestAccess.dc.html` |
| E1 | Deal room, phone (Overview) | `DealRoom.dc.html` |
| E1 | Deal room, web (Documents) | `DealRoomWeb.dc.html` |

## Next rounds, from the page map's next step
2. Post a deal (D1-D6), then My Deals (D7), on the web.
3. Buy box editor (F2), member profile (G2), live room (H2).
Then the rest of the 28 v1 pages: A1-A4, C2, C6, E2, F1, G1, H1, I1, I4, I5.

## Version B (12-20): listing style (Alan: "a cross between PropertyShark and StreetEasy. The deal page should have a picture and then the data below that.")

On the canvas's second page, so the two looks compare screen for screen on the same invented deal. A listing site's feel (photo-led cards, a list beside a map, a sticky action card) with a property record's depth (record, unit mix, sales and financing history, comparable sales, neighborhood). Its own look, not a copy of either site. Grey boxes are photo slots; the map is drawn.

| Board | Page | File |
|---|---|---|
| C2 | Marketplace, web: list and map, filter chips, Save Search | `B_Marketplace.dc.html` |
| C4 | Deal page, web: photo gallery, then the data; Request Access in a side card | `B_DealPage.dc.html` |
| C1 | For You, phone: photo listing cards | `B_ForYou.dc.html` |
| C4 | Deal page, phone: photo, then the data, full scroll | `B_DealPhone.dc.html` |

Alan picked Version B (12-21: "Go with the listing style").

## Engagement (12-21): why people open it every day (Alan: "something that makes people want to be on the app. Some addicting aspect to it like instagram and Zillow.")

The canvas's third page, in the listing style. The five hooks and the guardrails are on the canvas as notes.

| Board | What it is | File |
|---|---|---|
| Home as a feed | Stories row (live session, sponsor updates, closings, markets), then one deal at a time, video first; save, ask, share, pass on the side; ends at "4 new deals" | `E_Feed.dc.html` |
| Story | A closing tombstone that tags the lender, LP count, counsel and insurer, so every party shares it | `E_Story.dc.html` |
| Capital Check | The Zestimate for sponsors and owners: an address gives an estimated Score and who would fund it; Track Monthly or Post This Deal | `E_CapitalCheck.dc.html` |
| Activity | Saved deals that changed, network, your markets; ends at "all caught up" | `E_Activity.dc.html` |
| Firm profile | Followers, closed volume, a photo grid of the track record, reviews, tagged closings | `E_Profile.dc.html` |
| Deal page, phone and web | Alan, 12-21: "Let's see the deal page for this concept", then "We don't need a sponsor video and we don't need to hide who the sponsor is. People care about the current deal, the numbers, and stats." Photo first, then the deal named with its sponsor and address, a grid of the numbers (9 on phone, 12 on web), the ask and stack, the score, rents, property, market, sales history with parties named; the sponsor's track record, questions and a dated What Changed list further down. No video anywhere on the engagement page. Save and Request Access pinned. No soft-circle progress shown (guardrail) | `E_Deal.dc.html`, `E_DealWeb.dc.html` |

Guardrails: no nudge to commit money (no confetti, streaks, countdowns or "others invested" counts); the feed ends; equity only to verified accredited investors; securities counsel reviews the feed and Capital Check before launch.

Next: round 2 (post a deal D1-D6, My Deals D7) in the listing style, with Capital Check as the front door to posting.
