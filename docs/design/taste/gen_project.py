"""The field app's project page, Today tab, redrawn to the field standard (Alan, 12-31: "we need to work on the actual
project page"). Left: the page as it is (a photograph of the app). Right: the redraw, first screen and scrolled.
One data set, the demo's own job; counts are asserted. Picture before code."""
import base64, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import gen_taste as T
OUT = os.path.join(H, 'project'); os.makedirs(OUT, exist_ok=True)
NOW = os.environ.get('PROJ_NOW', os.path.join(H, '..', 'field', 'project_now_today.png'))
IC = {'phone': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
      'warn': '<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4"/><path d="M12 17h.01"/>'}
def svg(k, n=24, w=1.8):
    if k in IC: return f'<svg viewBox="0 0 24 24" width="{n}" height="{n}" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IC[k]}</svg>'
    return T.svg(k, n, w)

JOB = '121 State Street'
TABS = [('Today', 0), ('Documents', 1), ('Photos', 0), ('People', 0), ('Schedule', 0), ('Tasks', 1)]
NEEDS = [('Morning huddle', 'Due today')]
# who is expected on this job today: name, what they are, state, the line under the state
HERE = [('Alberto', 'Crew', 'in', 'Since 7:02 AM'), ('Carlos Millwork', 'Sub, millwork', 'in', 'On site'),
        ('Satish', 'Crew', 'due', 'Not in yet'), ('Restoration crew', 'Sub, restoration', 'miss', 'No-show')]
# work with a person or a sub on it today: phase, who, percent done
WORK = [('Framing & blocking, 3rd floor', 'Alberto', 90), ('Rough electrical', 'Satish', 55),
        ('Windows & interior trim', 'Window Works', 20), ('Millwork, parlor kitchen & laundry', 'Carlos Millwork', 10)]
OTHER = ['Demo & subfloor prep', 'Restoration', 'Exterior: scaffold, brick mold & paint']   # running, nobody on them today
COMING = [('Fri, Sep 4', 'Carlos Millwork', 'Sub, millwork', 'ok', 'Confirmed'), ('Fri, Sep 4', 'Restoration crew', 'Sub, restoration', 'warn', 'Not confirmed'),
          ('Tue, Sep 8', 'Plumbing inspection', '2nd floor bath', '', 'Scheduled'), ('Tue, Sep 8', 'Framing & blocking, garden bedroom', 'Starts, Alberto', '', ''),
          ('Tue, Sep 8', 'John (plumber)', 'Sub, plumbing permit', 'ok', 'Confirmed')]
SHOWN = 3
assert len(WORK) + len(OTHER) == 7, 'the job has seven phases running today, as the page shows now'
IN = sum(1 for p in HERE if p[2] == 'in'); assert (IN, len(HERE)) == (2, 4)

def tabs():
    return '<div class="tabs">' + ''.join(f'<span class="tb tp {"on" if i == 0 else ""}">{t}{f"<i>{n}</i>" if n else ""}</span>' for i, (t, n) in enumerate(TABS)) + '</div>'
def sec(t, n=''):
    return f'<div class="sec"><b>{t}</b>{f"<span>{n}</span>" if n != "" else ""}</div>'
def alert():
    return (f'<div class="al tp"><span class="ai">{svg("warn", 22, 2)}</span><div class="am"><b>A plan changed</b><span>SK-3, garden bath joist sistering</span><span>Rev A, not verified yet</span></div>'
            f'<span class="bt pri tp">Review</span></div>')
def needs():
    return sec('Needs You', len(NEEDS)) + ''.join(f'<div class="rw tp"><div class="m"><b>{a}</b><span>{b}</span></div><span class="bt tp">{svg("check", 16, 2.2)}Done</span></div>' for a, b in NEEDS)
def here():
    r = ''
    for nm, what, st, line in HERE:
        r += f'<div class="rw hr tp"><span class="dt {st}"></span><div class="m"><b>{nm}</b><span>{what}</span></div><span class="st {st}">{line}</span>{f'<span class="ic tp">{svg("phone", 20, 1.9)}</span>' if st != "in" else '<span class="ic0"></span>'}</div>'
    return sec('Here Today', f'{IN} of {len(HERE)}') + r
def work():
    r = ''
    for nm, who, pc in WORK:
        r += f'<div class="rw wk tp"><div class="m"><b>{nm}</b><span>{who}</span></div><div class="pc"><b class="num">{pc}%</b><i><u style="width:{pc}%"></u></i></div>{svg("chev", 16, 2)}</div>'
    r += f'<div class="rw lk tp"><div class="m"><span>{len(OTHER)} more phases running</span></div><b>Schedule</b>{svg("chev", 16, 2)}</div>'
    return sec('Work Today', len(WORK)) + r
def coming():
    r = ''
    for d, nm, what, st, line in COMING[:SHOWN]:
        r += f'<div class="rw cm tp"><span class="dy">{d}</span><div class="m"><b>{nm}</b><span>{what}</span></div><span class="st {st}">{line}</span></div>'
    r += f'<div class="rw lk tp"><div class="m"><span>{len(COMING) - SHOWN} more this week and next</span></div><b>Schedule</b>{svg("chev", 16, 2)}</div>'
    return sec('Coming Up') + r
def bar():
    t = lambda k, lbl, on=False: f'<div class="tab {"on" if on else ""} tp"><span class="ico">{svg(k, 26, 2)}</span><span class="lb">{lbl}</span>{"<span class=n>2</span>" if k == "todo" else ""}</div>'
    return f'<div class="nb">{t("chats", "Chats")}{t("projects", "Projects", True)}<div class="mid"><span class="plus tp">{svg("plus", 32, 2.4)}</span></div>{t("clock", "Clock")}{t("todo", "To Do")}<i class="hi"></i></div>'
def top():
    return (f'<div class="sb"><span>7:34</span><i></i></div><div class="top"><span class="ib tp">{svg("back", 24, 2)}</span><div class="tt"><b>{JOB}</b><span>PM Alan &nbsp;&middot;&nbsp; Work day 7:00 to 5:00</span></div>'
            f'<span class="ib tp">{svg("phone", 22, 1.9)}</span><span class="ib tp">{svg("chats", 22, 1.9)}</span></div>')
BODY = alert() + needs() + here() + work() + coming()
def phone(shift=0):
    return T.phone(top() + tabs() + f'<div class="pg"><div class="in" style="margin-top:-{shift}px">{BODY}</div></div>' + bar())
TAPS = BODY.count(' tp')
img = 'data:image/png;base64,' + base64.b64encode(open(NOW, 'rb').read()).decode()
CSS = """
.sheet .pair{gap:30px}.lab span{font-size:15px}.col{width:390px}
.ph{--r:4px}
.shot{width:390px;height:844px;border-radius:34px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.16);background:#F4F4F2;display:flex;flex-direction:column}
.shot .sbx{height:47px;flex:none}.shot img{display:block;width:390px}
.top .tt{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}.top .tt b{font-size:19px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.top .tt span{font-size:12px;color:var(--ink3);white-space:nowrap}
.tabs{height:44px;flex:none;display:flex;align-items:stretch;gap:0;padding:0 8px;background:var(--ground);border-bottom:1px solid var(--rule)}
.tb{flex:auto;display:flex;align-items:center;justify-content:center;gap:4px;font-size:13px;font-weight:500;color:var(--ink2);position:relative;white-space:nowrap}
.tb.on{color:var(--ink);font-weight:700}.tb.on:after{content:"";position:absolute;left:6px;right:6px;bottom:-1px;height:3px;background:var(--ink)}
.tb i{font-style:normal;min-width:16px;height:16px;padding:0 4px;border-radius:3px;background:var(--ink);color:#fff;font-size:10px;font-weight:700;display:inline-flex;align-items:center;justify-content:center}
.pg{background:var(--ground)}
.sec{height:30px;display:flex;align-items:center;gap:8px;padding:0 16px;background:var(--ground);font-size:12px;color:var(--ink3)}
.sec b{font-weight:700}.sec span{font-weight:700;color:var(--ink)}
.rw{display:flex;align-items:center;gap:10px;padding:0 16px;background:var(--card);border-bottom:1px solid var(--rule);min-height:52px}
.rw .m{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}
.rw .m b{font-size:15px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rw .m span{font-size:12.5px;color:var(--ink3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rw > svg{color:var(--ink3);flex:none}
.bt{flex:none;height:38px;padding:0 14px;border:1.5px solid var(--ink);border-radius:4px;display:inline-flex;align-items:center;gap:6px;font-size:14px;font-weight:700;background:var(--card);color:var(--ink)}
.bt.pri{background:var(--pri);color:var(--onpri)}
.al{display:flex;align-items:center;gap:12px;padding:10px 16px;background:#FBF1DF;border-bottom:1px solid #EAD9B8}
.al .ai{color:var(--warn);flex:none;display:flex}.al .am{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}
.al .am b{font-size:15px;font-weight:700}.al .am span{font-size:12.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hr{min-height:48px}
.dt{width:9px;height:9px;border-radius:5px;flex:none;background:#BDBDB8}.dt.in{background:var(--ok)}.dt.miss{background:var(--bad)}
.st{flex:none;font-size:12.5px;font-weight:600;color:var(--ink3);white-space:nowrap}.st.in,.st.ok{color:var(--ok)}.st.miss{color:var(--bad)}.st.warn{color:var(--warn)}
.ic0{flex:none;width:40px}
.ic{flex:none;width:40px;height:40px;display:flex;align-items:center;justify-content:center;color:var(--ink);border:1px solid var(--rule);border-radius:4px}
.pc{flex:none;width:74px;display:flex;flex-direction:column;align-items:flex-end;gap:4px}.pc b{font-size:13px;font-weight:700}
.pc i{display:block;width:74px;height:6px;background:var(--tint);border-radius:1px;position:relative;overflow:hidden}.pc u{position:absolute;left:0;top:0;bottom:0;background:var(--ink)}
.lk{min-height:42px}.lk .m span{font-size:13px;color:var(--ink2)}.lk > b{font-size:13px;font-weight:700}
.dy{flex:none;width:68px;font-size:12.5px;font-weight:600;color:var(--ink2)}
.nb{flex:none;display:flex;align-items:flex-start;position:relative;height:84px;background:#111;padding:6px 6px 0}
.nb .tab{flex:1;height:54px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:12px;position:relative;color:rgba(255,255,255,.74)}
.nb .tab.on{color:#fff;font-weight:700}.nb .tab.on:before{content:"";position:absolute;top:-6px;left:24%;right:24%;height:3px;background:#fff}
.nb .ico{display:flex;align-items:center;justify-content:center;width:52px;height:30px}
.nb .mid{flex:none;width:86px;display:flex;justify-content:center}
.nb .plus{display:flex;align-items:center;justify-content:center;border-radius:4px;width:64px;height:64px;margin-top:-18px;background:#fff;color:#111;border:2.5px solid #111;box-shadow:0 4px 12px rgba(0,0,0,.18)}
.nb .n{position:absolute;top:1px;left:50%;margin-left:9px;min-width:19px;height:19px;padding:0 4px;border-radius:4px;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;background:#fff;color:#111;border:1.5px solid #111}
.nb .hi{position:absolute;left:50%;bottom:8px;width:134px;height:5px;margin-left:-67px;border-radius:3px;background:#fff}
"""
now = f'<div class="shot"><div class="sbx"></div><img src="{img}"></div>'
cols = [('Now', 'As it is today', now), ('Proposed', 'When the job opens', phone(0)), ('Proposed', 'Scrolled to its foot', '@@')]
html = lambda shift: (f'<!doctype html><html><head><meta charset="utf-8"><style>{T.BASE}{CSS}</style></head><body><div class="sheet"><div class="q">The project page, Today</div>'
    f'<div class="qs">The foreman on {JOB}. The job opens on what is wrong, what needs him, who is here and what is being worked on. The seven running phases are no longer listed twice: the {len(WORK)} with someone on them today show here, the rest are one tap away in Schedule. The bottom menu stays, so Create works from inside the job. Inside the page: {TAPS} things to tap against 23 today, and it scrolls about a third of a screen instead of a full one.</div>'
    f'<div class="pair">' + ''.join(f'<div class="col"><div class="lab"><b>{k}</b><span>{l}</span></div>{p if p != "@@" else phone(shift)}</div>' for k, l, p in cols) + '</div></div></body></html>')
open(os.path.join(OUT, 'project_today.html'), 'w').write(html(int(os.environ.get('SHIFT', '0'))))
print('wrote project_today; things to tap in the proposed page:', TAPS)
