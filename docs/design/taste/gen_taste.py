"""The taste round (Alan, 12-30): the same field-app screen two ways, one difference per pair. Invented demo content.
Each pair is one HTML page with two phone frames, A and B. shot_taste.py takes the pictures."""
import os
H = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(H, 'out'); os.makedirs(OUT, exist_ok=True)

IC = {
 'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
 'back': '<path d="M15 5l-7 7 7 7"/>',
 'chev': '<path d="M9 5l7 7-7 7"/>',
 'search': '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
 'compose': '<path d="M5 19h4l10-10-4-4L5 15z"/><path d="M13.5 6.5l4 4"/>',
 'chats': '<path d="M5 5h14v10H10l-4 4v-4H5z"/>',
 'projects': '<path d="M4 7h6l2 2h8v9H4z"/>',
 'plus': '<path d="M12 5v14M5 12h14"/>',
 'clock': '<circle cx="12" cy="12" r="8"/><path d="M12 7.5V12l3 2"/>',
 'todo': '<circle cx="12" cy="12" r="8"/><path d="M8.5 12.2l2.4 2.4 4.6-5"/>',
 'camera': '<path d="M4 8h3.5l1.5-2h6l1.5 2H20v10H4z"/><circle cx="12" cy="13" r="3.2"/>',
 'request': '<path d="M5 8l7-4 7 4v8l-7 4-7-4z"/><path d="M5 8l7 4 7-4M12 12v8"/>',
 'delivery': '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="17.5" r="1.6"/><circle cx="17" cy="17.5" r="1.6"/>',
 'flag': '<path d="M6 21V4M6 5h11l-2 3.5 2 3.5H6"/>',
 'document': '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h5M10 16h5"/>',
 'meeting': '<rect x="9" y="3.5" width="6" height="11" rx="3"/><path d="M6 11.5a6 6 0 0012 0M12 17.5V21"/>',
 'rfi': '<circle cx="12" cy="12" r="8"/><path d="M9.8 9.6a2.3 2.3 0 114 1.6c-.9.8-1.8 1.2-1.8 2.4M12 16.6v.2"/>',
 'co': '<path d="M6 4h12v16H6z"/><path d="M9 9h6M9 13h6M12 15.5v3M10.5 17h3"/>',
 'task': '<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M8.8 12.2l2.2 2.2 4.2-4.6"/>',
 'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
 'photo': '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 16l4.5-4.5 4 4 2.5-2.5 5 5"/><circle cx="15.5" cy="9.5" r="1.4"/>',
 'person': '<circle cx="12" cy="8.5" r="3.5"/><path d="M5 20a7 7 0 0114 0"/>',
 'cal': '<rect x="4" y="6" width="16" height="14" rx="2"/><path d="M4 10h16M8 4v4M16 4v4"/>',
 'spark': '<path d="M12 4l1.8 5.2L19 11l-5.2 1.8L12 18l-1.8-5.2L5 11l5.2-1.8z"/>',
 'history': '<path d="M5 12a7 7 0 107-7 7 7 0 00-5 2.1M5 5v3h3M12 8.5V12l2.5 1.5"/>',
}
def svg(k, n=24, w=1.8):
    return f'<svg viewBox="0 0 24 24" width="{n}" height="{n}" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IC[k]}</svg>'

BASE = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#DCDCD8;font-family:Inter,system-ui,sans-serif;color:#0E0E0E;-webkit-font-smoothing:antialiased}
.sheet{padding:28px 30px 34px;width:max-content}
.q{font-size:26px;font-weight:700;letter-spacing:-.01em;margin-bottom:6px}
.qs{font-size:16px;color:#4A4A46;margin-bottom:22px;max-width:820px;line-height:1.4}
.pair{display:flex;gap:34px}
.col{width:390px}
.lab{display:flex;align-items:baseline;gap:12px;margin-bottom:12px}
.lab b{font-size:30px;font-weight:800}
.lab span{font-size:16px;color:#3A3A36}
.ph{--ground:#F4F4F2;--card:#FFFFFF;--ink:#0E0E0E;--ink2:#3A3A3A;--ink3:#6B6B6B;--rule:#E4E4E2;--pri:#111111;--onpri:#FFFFFF;--tint:#EFEFEF;--ok:#1E7F4E;--warn:#B4690E;--bad:#B3261E;--r:14px;
  position:relative;width:390px;height:844px;background:var(--card);border-radius:34px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.16);display:flex;flex-direction:column;color:var(--ink)}
.sb{height:47px;flex:none;display:flex;align-items:flex-end;justify-content:space-between;padding:0 28px 8px;font-size:15px;font-weight:600;background:var(--ground)}
.sb i{display:block;width:26px;height:12px;border:1.6px solid currentColor;border-radius:4px;position:relative}
.sb i:after{content:"";position:absolute;inset:1.6px;right:6px;background:currentColor;border-radius:1.5px}
.top{height:56px;flex:none;display:flex;align-items:center;gap:6px;padding:0 10px;background:var(--ground);border-bottom:1px solid var(--rule)}
.top .ib{width:44px;height:44px;display:flex;align-items:center;justify-content:center;color:var(--ink)}
.top .t{flex:1;font-size:22px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pg{flex:1;min-height:0;overflow:hidden;background:var(--card)}
.bar{height:84px;flex:none;display:flex;align-items:flex-start;gap:8px;padding:8px 8px 0;background:var(--card);border-top:1px solid var(--rule)}
.tab{flex:1;height:54px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:12px;color:var(--ink2);position:relative}
.tab.on{color:var(--ink);font-weight:700}
.tab .plus{width:54px;height:54px;border-radius:27px;background:var(--tint);color:var(--ink);display:flex;align-items:center;justify-content:center}
.tab .plus.pri{background:var(--pri);color:var(--onpri)}
.tab .n{position:absolute;top:0;right:8px;min-width:20px;height:20px;padding:0 5px;border-radius:10px;background:var(--pri);color:var(--onpri);font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center}
.num{font-variant-numeric:tabular-nums}
.dot{width:10px;height:10px;border-radius:5px;background:var(--ok);flex:none}
.btn{width:100%;min-height:62px;border-radius:16px;background:var(--pri);color:var(--onpri);font-size:19px;font-weight:700;display:flex;align-items:center;justify-content:center}
"""
def bar(on, n=2, plus_pri=False):
    t = lambda k, lbl, ic: f'<div class="tab {"on" if on == k else ""}">{svg(ic)}<span>{lbl}</span>{f"<span class=n>{n}</span>" if k == "todo" and n else ""}</div>'
    return f'<div class="bar">{t("chats", "Chats", "chats")}{t("projects", "Projects", "projects")}<div class="tab"><span class="plus {"pri" if plus_pri else ""}">{svg("plus", 26, 2.2)}</span></div>{t("clock", "Clock", "clock")}{t("todo", "To Do", "todo")}</div>'
def top(title, lead='menu', tools=''):
    return f'<div class="sb"><span>7:34</span><i></i></div><div class="top"><span class="ib">{svg(lead, 24, 2)}</span><span class="t">{title}</span>{tools}</div>'
def phone(inner, cls='', style=''):
    return f'<div class="ph {cls}" style="{style}">{inner}</div>'
def page(n, q, qs, a_lab, a, b_lab, b, css):
    html = f'<!doctype html><html><head><meta charset="utf-8"><style>{BASE}{css}</style></head><body><div class="sheet"><div class="q">{n}. {q}</div><div class="qs">{qs}</div><div class="pair"><div class="col"><div class="lab"><b>A</b><span>{a_lab}</span></div>{a}</div><div class="col"><div class="lab"><b>B</b><span>{b_lab}</span></div>{b}</div></div></div></body></html>'
    open(os.path.join(OUT, f'pair{n}.html'), 'w').write(html)

# ---------------------------------------------------------------------------------------------- the week, one data set
WEEK = [('Monday', 0), ('Tuesday', 8 + 25 / 60), ('Wednesday', 8.0), ('Thursday', 9.1), ('Today', 4 + 26 / 60), ('Saturday', None), ('Sunday', None)]
def hm(h):
    m = round(h * 60); return f'{m // 60} h' + (f' {m % 60:02d} min' if m % 60 else '')
TOTAL = sum(h or 0 for _, h in WEEK)
assert hm(TOTAL) == '29 h 57 min', hm(TOTAL)
TODAY = WEEK[4][1]

# ---------------------------------------------------------------------------------------------- 1. Clock: plain or visual
CSS1 = """
.ck{padding:22px 16px 0}
.st{display:flex;align-items:center;gap:8px;font-size:16px;font-weight:600}
.job{font-size:14px;color:var(--ink2);margin-top:6px}
.big{font-size:46px;line-height:1.1;font-weight:700;letter-spacing:-.01em;margin-top:10px}
.sm{font-size:13px;color:var(--ink3);margin-top:4px}
.ck .btn{margin-top:16px}
.wk{margin:20px 16px 0;border-top:1px solid var(--rule)}
.wkh{display:flex;align-items:center;justify-content:space-between;min-height:50px;font-size:15px;font-weight:700}
.day{display:flex;align-items:center;justify-content:space-between;min-height:44px;border-top:1px solid var(--rule);font-size:16px}
.day b{font-weight:600}.day.t span,.day.t b{font-weight:700}
.day.none b{font-weight:400;color:var(--ink3);font-size:14px}
.day.tot{border-top:2px solid var(--ink);min-height:52px;font-size:17px}.day.tot span,.day.tot b{font-weight:700}
/* B: visual */
.ring{display:flex;flex-direction:column;align-items:center;padding:16px 16px 0}
.ringbox{position:relative;width:184px;height:184px}
.ringbox svg{position:absolute;inset:0}
.ringin{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
.ringin b{font-size:27px;font-weight:700;letter-spacing:-.01em}
.ringin span{font-size:13px;color:var(--ink3)}
.ring .st{margin-top:12px}.ring .job{margin-top:4px}
.ring .btn{margin-top:12px}
.vwk{margin:14px 16px 0}
.vh{display:flex;justify-content:space-between;align-items:baseline;font-size:15px;font-weight:700;margin-bottom:6px}
.vh span{font-weight:500;color:var(--ink3);font-size:13px}
.vd{display:grid;grid-template-columns:92px 1fr 86px;align-items:center;gap:10px;min-height:31px;font-size:15px}
.vd i{display:block;height:8px;border-radius:4px;background:var(--tint);position:relative;overflow:hidden}
.vd i u{position:absolute;left:0;top:0;bottom:0;background:var(--ink);border-radius:4px}
.vd.t i u{background:var(--ok)}
.vd b{text-align:right;font-weight:600}.vd.t span,.vd.t b{font-weight:700}
.vd.none b{font-weight:400;color:var(--ink3);font-size:13px}
.vtot{display:flex;justify-content:space-between;border-top:2px solid var(--ink);margin-top:4px;padding-top:8px;font-size:17px;font-weight:700}
"""
def week_plain():
    rows = ''.join(f'<div class="day {"t" if d == "Today" else ""} {"none" if not h else ""}"><span>{d}</span><b class="num">{hm(h) if h else ("No hours" if h == 0 else "")}</b></div>' for d, h in WEEK)
    return f'<div class="wk"><div class="wkh"><span>Week of Aug 31 to Sep 6</span>{svg("chev", 18, 2)}</div>{rows}<div class="day tot"><span>Total</span><b class="num">{hm(TOTAL)}</b></div></div>'
def clock_plain():
    return f'<div class="ck"><div class="st"><span class="dot"></span>On the clock since 7:34 AM</div><div class="job">121 State Street</div><div class="big num">{hm(TODAY)}</div><div class="sm">Today</div><div class="btn">Clock Out</div></div>{week_plain()}'
def clock_visual():
    import math
    r, c = 92, 2 * math.pi * 92; f = min(1, TODAY / 8)
    ring = f'<svg viewBox="0 0 206 206"><circle cx="103" cy="103" r="{r}" fill="none" stroke="#EFEFEF" stroke-width="14"/><circle cx="103" cy="103" r="{r}" fill="none" stroke="#1E7F4E" stroke-width="14" stroke-linecap="round" stroke-dasharray="{c * f:.1f} {c:.1f}" transform="rotate(-90 103 103)"/></svg>'
    rows = ''.join(f'<div class="vd {"t" if d == "Today" else ""} {"none" if not h else ""}"><span>{d}</span><i><u style="width:{min(100, (h or 0) / 10 * 100):.0f}%"></u></i><b class="num">{hm(h) if h else ("No hours" if h == 0 else "")}</b></div>' for d, h in WEEK)
    return f'<div class="ring"><div class="ringbox">{ring}<div class="ringin"><b class="num">{hm(TODAY)}</b><span>of 8 h today</span></div></div><div class="st"><span class="dot"></span>On the clock since 7:34 AM</div><div class="job">121 State Street</div><div class="btn">Clock Out</div></div><div class="vwk"><div class="vh">Week of Aug 31 to Sep 6<span>of 40 h</span></div>{rows}<div class="vtot"><span>Total</span><span class="num">{hm(TOTAL)}</span></div></div>'
page(1, 'Clock: plain or visual?', 'The same clock and the same week. A says it in words and numbers. B draws it: a ring for today, a bar for each day.',
     'Words and numbers', phone(top('Clock') + f'<div class="pg">{clock_plain()}</div>' + bar('clock')),
     'A ring and bars', phone(top('Clock') + f'<div class="pg">{clock_visual()}</div>' + bar('clock')), CSS1)

# ---------------------------------------------------------------------------------------------- 2. Clock: lines or cards
CSS2 = CSS1 + """
.cards .pg{background:var(--ground);padding:14px 14px 0}
.cards .card{background:var(--card);border-radius:20px;padding:18px 16px 16px;box-shadow:0 1px 2px rgba(0,0,0,.05)}
.cards .card + .card{margin-top:14px;padding:6px 16px 8px}
.cards .ck{padding:0}.cards .wk{margin:0;border-top:0}
.cards .big{font-size:42px}
.cards .day{min-height:41px}.cards .wkh{min-height:46px}
"""
def clock_cards():
    rows = ''.join(f'<div class="day {"t" if d == "Today" else ""} {"none" if not h else ""}"><span>{d}</span><b class="num">{hm(h) if h else ("No hours" if h == 0 else "")}</b></div>' for d, h in WEEK)
    return f'<div class="card"><div class="ck"><div class="st"><span class="dot"></span>On the clock since 7:34 AM</div><div class="job">121 State Street</div><div class="big num">{hm(TODAY)}</div><div class="sm">Today</div><div class="btn">Clock Out</div></div></div><div class="card"><div class="wk"><div class="wkh"><span>Week of Aug 31 to Sep 6</span>{svg("chev", 18, 2)}</div>{rows}<div class="day tot"><span>Total</span><b class="num">{hm(TOTAL)}</b></div></div></div>'
page(2, 'Clock: one flat page or cards?', 'Same content, same sizes. A is one white page with thin lines. B groups the clock and the week into two cards on a grey ground.',
     'One flat page, thin lines', phone(top('Clock') + f'<div class="pg">{clock_plain()}</div>' + bar('clock')),
     'Cards on a grey ground', phone(top('Clock') + f'<div class="pg">{clock_cards()}</div>' + bar('clock'), 'cards'), CSS2)

# ---------------------------------------------------------------------------------------------- 3. Chats: compact or roomy
CHATS = [('AI', 'My Assistant', 'Did you send Chen the material list for framing?', '7:12 AM', 0, 'asst'),
         ('121', '121 State Street', 'Angel: Framing inspection is Thursday at 10', '7:05 AM', 3, 'job'),
         ('206', '206 Lenox', 'Chen: Tile lands Tuesday, 2 pallets', 'Yesterday', 1, 'job'),
         ('AM', 'Angel Morales', 'Bring the laser level tomorrow', 'Yesterday', 0, ''),
         ('CL', 'Chen Liu', 'Spec sheet for the vanity is in Documents', 'Yesterday', 0, ''),
         ('AR', 'Alberto Ruiz', 'Done with the subfloor on 3', 'Tue', 0, ''),
         ('SK', 'Sarah Kim', 'Paint schedule is updated', 'Tue', 0, ''),
         ('AX', 'Alex Tran', 'Dropped the doors at the garden unit', 'Mon', 0, ''),
         ('PL', 'Plumbing', 'Rough-in passed', 'Mon', 0, 'job'),
         ('EL', 'Electric', 'Panel swap is set for the 9th', 'Aug 28', 0, 'job')]
CSS3 = """
.row{display:flex;align-items:center;gap:12px;padding:0 16px;border-bottom:1px solid var(--rule)}
.av{flex:none;border-radius:12px;background:var(--tint);color:var(--ink2);font-weight:700;display:flex;align-items:center;justify-content:center}
.av.ink{background:var(--ink);color:#fff}
.mid{flex:1;min-width:0}
.l1{display:flex;align-items:baseline;gap:8px}
.nm{flex:1;min-width:0;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tm{flex:none;color:var(--ink3)}
.l2{display:flex;align-items:center;gap:8px;margin-top:3px}
.msg{flex:1;min-width:0;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cnt{flex:none;min-width:22px;height:22px;padding:0 6px;border-radius:11px;background:var(--pri);color:#fff;font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center}
.cmp .row{height:62px}.cmp .av{width:38px;height:38px;font-size:12px;border-radius:10px}.cmp .nm{font-size:15px}.cmp .msg{font-size:13px}.cmp .tm{font-size:11px}
.rmy .row{height:86px}.rmy .av{width:54px;height:54px;font-size:15px;border-radius:14px}.rmy .nm{font-size:17px}.rmy .msg{font-size:15px}.rmy .tm{font-size:13px}.rmy .l2{margin-top:5px}
"""
def chats():
    return ''.join(f'<div class="row"><span class="av {"ink" if k == "asst" else ""}">{svg("spark", 20) if k == "asst" else a}</span><span class="mid"><span class="l1"><span class="nm">{n}</span><span class="tm">{t}</span></span><span class="l2"><span class="msg">{m}</span>{f"<span class=cnt>{c}</span>" if c else ""}</span></span></div>' for a, n, m, t, c, k in CHATS)
tools = f'<span class="ib">{svg("search", 22)}</span><span class="ib">{svg("compose", 22)}</span>'
page(3, 'Chats: more on the screen or more room?', 'The same list. A fits more chats and uses smaller type. B gives each chat more room and larger type.',
     'Compact: ten chats showing', phone(top('Chats', 'menu', tools) + f'<div class="pg">{chats()}</div>' + bar('chats', plus_pri=True), 'cmp'),
     'Roomy: seven chats showing', phone(top('Chats', 'menu', tools) + f'<div class="pg">{chats()}</div>' + bar('chats', plus_pri=True), 'rmy'), CSS3)

# ---------------------------------------------------------------------------------------------- 4. Create: list or tiles
CREATE = [('camera', 'Camera', 'A photo or a video on the job'), ('task', 'Task', 'Something to do, for you or someone else'), ('request', 'Request Material', 'Say what you need'),
          ('delivery', 'Delivery', 'Photo of the ticket'), ('flag', 'Flag', 'A problem or a question'), ('document', 'Document', 'A file from this phone'),
          ('meeting', 'Meeting', 'Record a walkthrough'), ('rfi', 'RFI / RFQ', 'A question or a price'), ('co', 'Change Order', 'Extra work, before it is built')]
CSS4 = CSS3 + """
.dim{position:absolute;inset:0;background:rgba(14,14,14,.42)}
.sh{position:absolute;left:0;right:0;bottom:0;background:var(--card);border-radius:24px 24px 0 0;padding:10px 0 26px}
.grab{width:40px;height:5px;border-radius:3px;background:#D0D0CC;margin:0 auto 10px}
.sht{font-size:20px;font-weight:700;padding:4px 20px 10px}
.cr{display:flex;align-items:center;gap:14px;min-height:60px;padding:0 20px;border-top:1px solid var(--rule)}
.cr .ic{width:40px;height:40px;border-radius:12px;background:var(--tint);display:flex;align-items:center;justify-content:center;flex:none}
.cr b{display:block;font-size:16px;font-weight:600}.cr span span{display:block;font-size:13px;color:var(--ink2);margin-top:2px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;padding:6px 18px 0}
.tile{height:104px;border-radius:18px;background:var(--ground);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;font-size:14px;font-weight:600;text-align:center;line-height:1.2;padding:0 6px}
"""
under = top('Chats', 'menu', tools) + f'<div class="pg cmp">{chats()}</div>' + bar('chats', plus_pri=True)
sheet_list = f'<div class="dim"></div><div class="sh"><div class="grab"></div><div class="sht">Create</div>{"".join(f"<div class=cr><span class=ic>{svg(i, 22)}</span><span><b>{t}</b><span>{s}</span></span></div>" for i, t, s in CREATE)}</div>'
sheet_grid = f'<div class="dim"></div><div class="sh"><div class="grab"></div><div class="sht">Create</div><div class="grid">{"".join(f"<div class=tile>{svg(i, 28)}<span>{t}</span></div>" for i, t, s in CREATE)}</div></div>'
page(4, 'Create: a list or tiles?', 'What the plus opens. A is a list, each line says what it is for. B is a grid of tiles, the name only.',
     'A list, with a line on each', phone(under + sheet_list, 'cmp'), 'Tiles, the name only', phone(under + sheet_grid, 'cmp'), CSS4)

# ---------------------------------------------------------------------------------------------- 5. Task: everything or the summary first
CSS5 = """
.tk{padding:18px 16px 0}
.tt{font-size:22px;font-weight:700;line-height:1.25}
.f{display:flex;align-items:center;gap:12px;min-height:52px;border-top:1px solid var(--rule);font-size:15px}
.f .k{width:92px;flex:none;color:var(--ink3);font-size:14px}.f .v{flex:1;font-weight:600}
.sec{font-size:13px;font-weight:700;color:var(--ink3);padding:16px 0 6px;border-top:1px solid var(--rule);margin-top:0}
.sub{display:flex;align-items:center;gap:10px;min-height:42px;font-size:15px}
.box{width:22px;height:22px;border-radius:6px;border:1.8px solid var(--ink3);display:flex;align-items:center;justify-content:center;flex:none}
.box.on{background:var(--ink);border-color:var(--ink);color:#fff}
.sub .who{margin-left:auto;font-size:13px;color:var(--ink3)}
.pics{display:flex;gap:8px;padding-bottom:12px}
.pic{width:76px;height:76px;border-radius:10px;background:linear-gradient(135deg,#D8D4CB,#B9B3A6);display:flex;align-items:center;justify-content:center;color:#6B665C}
.hist{font-size:13px;color:var(--ink2);line-height:1.5;padding-bottom:6px}
.late{color:var(--bad)}
.facts{display:grid;grid-template-columns:1fr 1fr 1fr;gap:0;margin-top:16px;border:1px solid var(--rule);border-radius:14px}
.facts div{padding:12px 12px}.facts div + div{border-left:1px solid var(--rule)}
.facts span{display:block;font-size:12px;color:var(--ink3)}.facts b{display:block;font-size:15px;font-weight:600;margin-top:3px}
.tk .btn{margin-top:16px}
.fold{display:flex;align-items:center;gap:12px;min-height:58px;border-top:1px solid var(--rule);font-size:16px;font-weight:600}
.fold:first-of-type{margin-top:18px}
.fold .ic{color:var(--ink2);display:flex}.fold .v{margin-left:auto;font-weight:500;color:var(--ink3);font-size:14px}
.note{font-size:15px;line-height:1.45;color:var(--ink2);margin-top:10px}
"""
TASK_T = 'Frame the closet wall on 3, per sheet A-201'
NOTE = 'Hold the door opening at 32 inches. Blocking for the shelf at 66.'
task_all = f'''<div class="tk"><div class="tt">{TASK_T}</div><div class="note">{NOTE}</div>
<div class="f" style="margin-top:14px"><span class="k">Project</span><span class="v">121 State Street</span></div>
<div class="f"><span class="k">Assigned to</span><span class="v">Alberto Ruiz</span></div>
<div class="f"><span class="k">Due</span><span class="v late">Wed, Sep 2 (1 day late)</span></div>
<div class="f"><span class="k">Schedule</span><span class="v">Framing</span></div>
<div class="f"><span class="k">Created by</span><span class="v">Angel Morales</span></div>
<div class="sec">Sub Tasks, 1 of 3 done</div>
<div class="sub"><span class="box on">{svg("check", 14, 2.6)}</span>Lay out the plates<span class="who">Alberto</span></div>
<div class="sub"><span class="box"></span>Frame and plumb the wall<span class="who">Alberto</span></div>
<div class="sub"><span class="box"></span>Blocking for the shelf<span class="who">Angel</span></div>
<div class="sec" style="margin-top:8px">Photos</div><div class="pics"><span class="pic">{svg("photo", 26)}</span><span class="pic">{svg("photo", 26)}</span></div>
<div class="sec">History</div><div class="hist">Angel made this task, Mon 3:10 PM<br>Alberto finished Lay out the plates, Tue 9:40 AM<br>Angel moved the due date to Wed, Tue 4:05 PM</div></div>'''
task_sum = f'''<div class="tk"><div class="tt">{TASK_T}</div><div class="note">{NOTE}</div>
<div class="facts"><div><span>Assigned to</span><b>Alberto</b></div><div><span>Due</span><b class="late">1 day late</b></div><div><span>Project</span><b>121 State</b></div></div>
<div class="btn">Mark Done</div>
<div class="fold"><span class="ic">{svg("task", 22)}</span>Sub Tasks<span class="v">1 of 3 done</span>{svg("chev", 18, 2)}</div>
<div class="fold"><span class="ic">{svg("photo", 22)}</span>Photos<span class="v">2</span>{svg("chev", 18, 2)}</div>
<div class="fold"><span class="ic">{svg("cal", 22)}</span>Schedule<span class="v">Framing</span>{svg("chev", 18, 2)}</div>
<div class="fold"><span class="ic">{svg("history", 22)}</span>History<span class="v">3 changes</span>{svg("chev", 18, 2)}</div>
<div class="fold" style="border-bottom:1px solid var(--rule)"><span class="ic">{svg("person", 22)}</span>Created by<span class="v">Angel Morales</span>{svg("chev", 18, 2)}</div></div>'''
page(5, 'A task: everything at once or the summary first?', 'The same task. A shows every detail on one page, and you scroll. B shows what you need to act, and the rest opens on a tap.',
     'Everything on one page', phone(top('Task', 'back') + f'<div class="pg">{task_all}</div>'),
     'Summary first, details on a tap', phone(top('Task', 'back') + f'<div class="pg">{task_sum}</div>'), CSS5)

# ---------------------------------------------------------------------------------------------- 6. Project: square or round
CSS6 = """
.pj{padding:0}
.tabs{display:flex;gap:8px;padding:12px 16px;border-bottom:1px solid var(--rule);overflow:hidden}
.tb{flex:none;height:36px;padding:0 14px;display:flex;align-items:center;font-size:14px;font-weight:600;border:1px solid var(--rule);color:var(--ink2);border-radius:var(--rad-chip)}
.tb.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.hd{font-size:13px;font-weight:700;color:var(--ink3);padding:16px 16px 8px}
.phs{margin:0 16px 12px;border:1px solid var(--rule);border-radius:var(--rad-card);padding:14px}
.pl1{display:flex;align-items:center;gap:10px}
.pl1 b{flex:1;font-size:16px;font-weight:600}
.chip{flex:none;height:26px;padding:0 10px;display:flex;align-items:center;font-size:12px;font-weight:700;border-radius:var(--rad-chip);border:1px solid currentColor}
.chip.ok{color:var(--ok)}.chip.late{color:var(--bad)}
.pl2{font-size:13px;color:var(--ink2);margin-top:6px}
.who{display:flex;gap:6px;margin-top:10px}
.who span{width:30px;height:30px;background:var(--tint);font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;border-radius:var(--rad-av);color:var(--ink2)}
.acts{display:flex;gap:10px;margin-top:12px}
.b2{flex:1;height:46px;display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:600;border:1px solid var(--ink);border-radius:var(--rad-btn)}
.b2.f{background:var(--ink);color:#fff}
"""
def proj():
    def ph(n, chip, cls, l2, av, acts=True):
        a = f'<div class="acts"><span class="b2">Running Late</span><span class="b2 f">Report Done</span></div>' if acts else ''
        return f'<div class="phs"><div class="pl1"><b>{n}</b><span class="chip {cls}">{chip}</span></div><div class="pl2">{l2}</div><div class="who">{"".join(f"<span>{x}</span>" for x in av)}</div>{a}</div>'
    tabs = ''.join(f'<span class="tb {"on" if i == 0 else ""}">{t}</span>' for i, t in enumerate(['Today', 'Documents', 'Photos', 'People', 'Schedule']))
    return f'<div class="pj"><div class="tabs">{tabs}</div><div class="hd">Working Today, Thu Sep 3</div>{ph("Framing, 3rd floor", "On Track", "ok", "Ends Fri, Sep 11", ["AM", "AR", "JV"])}{ph("Rough plumbing", "2 Days Late", "late", "Was due Tue, Sep 1", ["PL", "TS"])}{ph("Exterior paint", "On Track", "ok", "Ends Wed, Sep 30", ["SK"], False)}</div>'
sq = '--rad-chip:3px;--rad-card:4px;--rad-av:4px;--rad-btn:4px'
rd = '--rad-chip:18px;--rad-card:18px;--rad-av:15px;--rad-btn:23px'
page(6, 'A project: square or round?', 'Same page, same sizes. Only the corners change: on the tabs, the status chips, the cards and the buttons.',
     'Squared corners', phone(top('121 State Street', 'back') + f'<div class="pg">{proj()}</div>' + bar('projects'), '', sq),
     'Rounded corners', phone(top('121 State Street', 'back') + f'<div class="pg">{proj()}</div>' + bar('projects'), '', rd), CSS6)

# ---------------------------------------------------------------------------------------------- 7. To Do: black and white, or one color
CSS7 = """
.td{padding:0}
.hd{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:700;color:var(--ink3);padding:16px 16px 8px;background:var(--ground)}
.hd .c{min-width:22px;height:22px;padding:0 6px;border-radius:11px;background:var(--tint2);color:var(--acc);font-size:12px;display:flex;align-items:center;justify-content:center}
.tr{display:flex;align-items:center;gap:12px;min-height:76px;padding:10px 16px;border-bottom:1px solid var(--rule)}
.tr .m{flex:1;min-width:0}
.tr b{display:block;font-size:16px;font-weight:600;line-height:1.25}
.tr .s{display:block;font-size:13px;color:var(--ink2);margin-top:4px}
.tr .s.late{color:var(--bad);font-weight:600}
.dn{flex:none;height:40px;padding:0 14px;border-radius:12px;border:1.5px solid var(--acc);color:var(--acc);display:flex;align-items:center;gap:6px;font-size:14px;font-weight:700}
.ph.acc .tab.on{color:var(--acc)}
.ph .tab .plus.pri{background:var(--acc)}
.ph .tab .n{background:var(--acc)}
.lnk{padding:16px;font-size:15px;font-weight:600;color:var(--acc)}
"""
TASKS = [('Frame the closet wall on 3, per sheet A-201', '121 State Street, 1 day late', True), ('Send Chen the material list for framing', '121 State Street, due today', False),
         ('Walk the rough plumbing with the inspector', '121 State Street, due Fri', False), ('Photos of the subfloor before it is closed', '206 Lenox, due Fri', False)]
def todo():
    rows = ''.join(f'<div class="tr"><span class="m"><b>{t}</b><span class="s {"late" if late else ""}">{s}</span></span><span class="dn">{svg("check", 16, 2.4)}Done</span></div>' for t, s, late in TASKS)
    return f'<div class="td"><div class="hd">Put on You<span class="c">4</span></div>{rows}<div class="hd">Assigned by You<span class="c">1</span></div><div class="tr"><span class="m"><b>Blocking for the shelf at 66</b><span class="s">Assigned by you to Alberto, due Fri</span></span></div><div class="lnk">See Done Tasks</div></div>'
page(7, 'Color: black and white, or one color?', 'Same page. In A the buttons, the lit tab and the counts are black; color appears only where something is late. B adds one blue for what you can tap.',
     'Black and white, color for late only', phone(top('To Do') + f'<div class="pg">{todo()}</div>' + bar('todo', 4, True), '', '--acc:#111111;--tint2:#EFEFEF'),
     'One blue for what you tap', phone(top('To Do') + f'<div class="pg">{todo()}</div>' + bar('todo', 4, True), 'acc', '--acc:#2457A6;--tint2:#E8EFFA'), CSS7)
print('wrote 7 pairs; week total', hm(TOTAL))
