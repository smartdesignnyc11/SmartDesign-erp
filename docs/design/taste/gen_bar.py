"""The field app's bottom menu, redrawn (Alan, 12-30: "something about it feels cheap", plus button bigger).
Three columns: the bar as it is, and two redraws. Only the bar differs between columns. Picture before code."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import gen_taste as T
import gen_clock as C
OUT = os.path.join(H, 'bar'); os.makedirs(OUT, exist_ok=True)
svg = T.svg
TABS = [('chats', 'Chats', 'chats'), ('projects', 'Projects', 'projects'), None, ('clock', 'Clock', 'clock'), ('todo', 'To Do', 'todo')]
def bar_new(kind, on, n=2):
    out = ''
    for t in TABS:
        if t is None:
            out += f'<div class="mid"><span class="plus">{svg("plus", 32, 2.4)}</span></div>'; continue
        k, lbl, ic = t
        out += f'<div class="tab {"on" if on == k else ""}"><span class="ico">{svg(ic, 26, 2)}</span><span class="lb">{lbl}</span>{f"<span class=n>{n}</span>" if k == "todo" and n else ""}</div>'
    return f'<div class="nb nb{kind}">{out}<i class="hi"></i></div>'
CSS = T.CSS3 + C.CSS + """
.col{width:390px}.sheet .pair{gap:30px}.lab span{font-size:15px}
.row{height:62px}.av{width:38px;height:38px;font-size:12px;border-radius:4px}.nm{font-size:15px}.msg{font-size:13px}.tm{font-size:11px}
.cnt{border-radius:4px}
.pgc{background:var(--card);padding:0}
.vd{min-height:27px}
.bar{position:relative}
.hi0{position:absolute;left:50%;bottom:8px;width:134px;height:5px;margin-left:-67px;border-radius:3px;background:#111}
.nb{flex:none;display:flex;align-items:flex-start;position:relative}
.nb .tab{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:12px;position:relative}
.nb .ico{display:flex;align-items:center;justify-content:center;width:52px;height:30px}
.nb .mid{flex:none;width:86px;display:flex;justify-content:center}
.nb .plus{display:flex;align-items:center;justify-content:center;border-radius:4px}
.nb .n{position:absolute;top:1px;left:50%;margin-left:9px;min-width:19px;height:19px;padding:0 4px;border-radius:4px;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center}
.nb .hi{position:absolute;left:50%;bottom:8px;width:134px;height:5px;margin-left:-67px;border-radius:3px}
/* A: a solid ink bar at today's height, the plus a white square raised above it */
.nbA{height:84px;background:#111;padding:6px 6px 0}
.nbA .tab{height:54px;color:rgba(255,255,255,.74)}
.nbA .tab.on{color:#fff;font-weight:700}
.nbA .tab.on:before{content:"";position:absolute;top:-6px;left:24%;right:24%;height:3px;background:#fff}
.nbA .plus{width:64px;height:64px;margin-top:-18px;background:#fff;color:#111;border:2.5px solid #111;box-shadow:0 4px 12px rgba(0,0,0,.18)}
.nbA .n{background:#fff;color:#111;border:1.5px solid #111}
.nbA .hi{background:#fff}
/* B: a white bar under an ink line, the lit tab a black block, the plus a black square raised above the bar */
.nbB{height:84px;background:#fff;border-top:1.5px solid #111;padding:6px 6px 0}
.nbB .tab{height:54px;color:var(--ink2)}
.nbB .tab.on{color:#111;font-weight:700}
.nbB .tab.on .ico{background:#111;color:#fff;border-radius:4px}
.nbB .plus{width:66px;height:66px;margin-top:-26px;background:#111;color:#fff;border:3px solid #fff;box-shadow:0 6px 16px rgba(0,0,0,.22)}
.nbB .n{background:#111;color:#fff;border:1.5px solid #fff}
.nbB .hi{background:#111}
"""
tools = f'<span class="ib">{svg("search", 22)}</span><span class="ib">{svg("compose", 22)}</span>'
def chats_phone(bar): return T.phone(T.top('Chats', 'menu', tools) + f'<div class="pg pgc">{T.chats()}</div>' + bar)
def clock_phone(bar):
    ph, _ = C.clock('12:00', 'in', 4 + 26 / 60, 'On the clock since 7:34 AM', '121 State Street', 'Clock Out')
    old = T.bar('clock'); assert ph.count(old) == 1
    return ph.replace(old, bar)
def old_bar(on, pri): return T.bar(on, 2, pri).replace('</div>', '</div>', 1)[:-6] + '<i class="hi0"></i></div>'
def sheet(name, title, sub, f, on, pri):
    cols = [('Now', 'As it is today', f(old_bar(on, pri))), ('A', 'Black bar, raised white plus', f(bar_new('A', on))), ('B', 'White bar, raised black plus', f(bar_new('B', on)))]
    body = ''.join(f'<div class="col"><div class="lab"><b>{k}</b><span>{l}</span></div>{p}</div>' for k, l, p in cols)
    open(os.path.join(OUT, name + '.html'), 'w').write(f'<!doctype html><html><head><meta charset="utf-8"><style>{T.BASE}{CSS}</style></head><body><div class="sheet"><div class="q">{title}</div><div class="qs">{sub}</div><div class="pair">{body}</div></div></body></html>')
sheet('bar_chats', 'The bottom menu, on Chats', 'The bar is the same height in all three (84 points). Only the plus grows: 54 points today, 64 in A, 66 in B, and it becomes a square to match the squared corners you picked.', chats_phone, 'chats', True)
sheet('bar_clock', 'The bottom menu, on the Clock', 'The same three bars under a page that has its own black button.', clock_phone, 'clock', False)
print('wrote bar sheets')
