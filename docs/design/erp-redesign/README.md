# ERP redesign mock-ups (draft for Alan's approval, 2026-12-30)

Mock-ups only. Nothing here is loaded by the build, and no screen in the app has changed.

- `send_1_home.png`, `send_2_project.png`, `send_3a_estimate.png`, `send_3b_send.png`, `send_3c_buy.png`, `send_3d_po.png`: each screen at desk (1440) and phone (390) width.
- `gen_erp.py` builds the twelve pages into `erp/` from one data set (the demo's own figures for 121 State Street) and asserts the totals tie. `shot_erp.py` takes the pictures and prints the width, edge, figure-alignment and font checks.
- `font_public.css` embeds Public Sans (SIL Open Font License 1.1).

Run: `python3 gen_erp.py && python3 shot_erp.py`

The decision and the flow findings behind these are in `docs/DECISIONS.md` (2026-12-30) and `docs/PLAN.md`.
