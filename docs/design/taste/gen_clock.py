"""The field app's Clock page drawn to Alan's picks from the taste round (12-30): ring and bars, cards on a grey ground,
squared corners, black and white with color only where it means something. Invented demo content. Picture before code."""
import os, math, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import gen_taste as T
OUT = os.path.join(H, 'clock'); os.makedirs(OUT, exist_ok=True)
hm, svg = T.hm, T.svg
DAY = 8.0; WEEKH = 40.0
PAST = [('Monday', 0), ('Tuesday', 8 + 25 / 60), ('Wednesday', 8.0), ('Thursday', 9.1)]
def week(today):
    rows = PAST + [('Today', today), ('Saturday', None), ('Sunday', None)]
    return rows, sum(h or 0 for _, h in rows)
CSS = """
.sheet .pair{gap:30px}
.ph{--rad:4px}
.pg{background:var(--ground);padding:12px 12px 0}
.card{background:var(--card);border:1px solid var(--rule);border-radius:var(--rad);padding:16px 16px 16px}
.card + .card{margin-top:12px;padding:12px 16px 12px}
.ring{display:flex;flex-direction:column;align-items:center}
.rings{display:flex;justify-content:center;gap:20px}
.rg{display:flex;flex-direction:column;align-items:center;gap:8px}
.rg > span{font-size:13px;font-weight:600;color:var(--ink2)}
.ringbox{position:relative;width:150px;height:150px}
.ringbox svg{position:absolute;inset:0}
.ringin{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
.ringin b{font-size:19px;font-weight:700;letter-spacing:-.01em}
.ringin span{font-size:12px;color:var(--ink3)}
.st{display:flex;align-items:center;gap:8px;font-size:16px;font-weight:600;margin-top:12px}
.dot{border-radius:5px}.dot.off{background:#B5B5B0}.dot.hold{background:var(--warn)}
.job{font-size:14px;color:var(--ink2);margin-top:4px;min-height:17px}
.btn{margin-top:12px;border-radius:var(--rad);min-height:60px}
.vh{display:flex;justify-content:space-between;align-items:center;font-size:15px;font-weight:700;min-height:34px}
.vh span{display:flex;align-items:center;gap:6px;font-weight:500;color:var(--ink3);font-size:13px}
.vd{display:grid;grid-template-columns:92px 1fr 86px;align-items:center;gap:10px;min-height:28px;font-size:15px}
.vd i{display:block;height:8px;background:var(--tint);position:relative;overflow:hidden;border-radius:1px}
.vd i u{position:absolute;left:0;top:0;bottom:0;background:var(--ink)}
.vd.t i u.run{background:var(--ok)}.vd.t i u.hold{background:var(--warn)}
.vd b{text-align:right;font-weight:600}.vd.t span,.vd.t b{font-weight:700}
.vd.none b{font-weight:400;color:var(--ink3);font-size:13px}
.vtot{display:flex;justify-content:space-between;border-top:2px solid var(--ink);margin-top:4px;padding-top:8px;font-size:17px;font-weight:700}
.lab span{font-size:15px}
.col{width:390px}
"""
def ring(hours, of, col):
    r = 68; c = 2 * math.pi * r; f = min(1, hours / of)
    arc = f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="{col}" stroke-width="11" stroke-dasharray="{c * f:.1f} {c:.1f}" transform="rotate(-90 75 75)"/>' if f > 0 else ''
    return f'<svg viewBox="0 0 150 150"><circle cx="75" cy="75" r="{r}" fill="none" stroke="#EFEFEF" stroke-width="11"/>{arc}</svg>'
def clock(now, state, today, say, job, button):
    rows, total = week(today)
    dot = {'in': '', 'lunch': 'hold', 'out': 'off'}[state]
    def row(d, h):
        cls = ('t ' if d == 'Today' else '') + ('none' if not h else '')
        fill = f'<u class="{"run" if state == "in" else "hold" if state == "lunch" else ""}" style="width:{min(100, (h or 0) / 10 * 100):.0f}%"></u>' if h else ''
        return f'<div class="vd {cls}"><span>{d}</span><i>{fill}</i><b class="num">{hm(h) if h else ("No hours" if h == 0 and d != "Today" else "")}</b></div>'
    col = {'in': '#1E7F4E', 'lunch': '#B4690E', 'out': '#111111'}[state]
    one = lambda lbl, h, of, c: f'<div class="rg"><div class="ringbox">{ring(h, of, c)}<div class="ringin"><b class="num">{hm(h) if h else "0 h"}</b><span>of {of:.0f} h</span></div></div><span>{lbl}</span></div>'
    body = (f'<div class="card"><div class="ring"><div class="rings">{one("This Week", total, WEEKH, "#111111")}{one("Today", today, DAY, col)}</div>'
            f'<div class="st"><span class="dot {dot}"></span>{say}</div><div class="job">{job}</div></div><div class="btn">{button}</div></div>'
            f'<div class="card"><div class="vh">Week of Aug 31 to Sep 6<span>{svg("chev", 16, 2)}</span></div>{"".join(row(d, h) for d, h in rows)}'
            f'<div class="vtot"><span>Total</span><span class="num">{hm(total)}</span></div></div>')
    top = T.top('Clock').replace('<span>7:34</span>', f'<span>{now}</span>')
    return T.phone(top + f'<div class="pg">{body}</div>' + T.bar('clock')), total
p1, t1 = clock('7:30', 'out', 0, 'Not clocked in', '', 'Clock In')
p2, t2 = clock('12:00', 'in', 4 + 26 / 60, 'On the clock since 7:34 AM', '121 State Street', 'Clock Out')
p3, t3 = clock('12:12', 'lunch', 4 + 26 / 60, 'On lunch since 12:00 PM', '121 State Street', 'Clock In')
assert hm(t1) == '25 h 31 min' and hm(t2) == hm(t3) == '29 h 57 min', (hm(t1), hm(t2))
assert abs((t2 - t1) - (4 + 26 / 60)) < 1e-9
html = (f'<!doctype html><html><head><meta charset="utf-8"><style>{T.BASE}{CSS}</style></head><body><div class="sheet"><div class="q">Clock page, with the week ring added</div>'
        f'<div class="qs">Two rings: the week on the left, today on the right. The week is black, like the days already worked. Today is green while the clock runs and amber while it is paused. One button.</div><div class="pair">'
        f'<div class="col"><div class="lab"><b>1</b><span>Before work</span></div>{p1}</div><div class="col"><div class="lab"><b>2</b><span>On the clock</span></div>{p2}</div>'
        f'<div class="col"><div class="lab"><b>3</b><span>On lunch</span></div>{p3}</div></div></div></body></html>')
open(os.path.join(OUT, 'clock.html'), 'w').write(html)
print('wrote clock.html', hm(t1), hm(t2))
