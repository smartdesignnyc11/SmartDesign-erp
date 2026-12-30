/* ---------------------------------------------------------------------------------------------------------------------
   The field app's Clock page (Alan, 12-30): "redo the clockin page on - its overwhelming. the clock in page needs to
   be very simple and provide them with their hours for the week".

   What it replaced in the bar: the Clock tab opened the platform's Clock page (the crew) or the foreman's Today, both
   drawn for a desk: the clock, the day's tasks with four buttons each, Put on You, Today's Work, the entries table and
   a paragraph on automatic clock-in. Those pages are untouched in the platform (field.keepMain); the tab now opens
   this page instead.

   What is on it, top to bottom, and nothing else:
     Drawn to docs/design/field/clock_proposed.png (Alan's picks, 12-30: one ring for today, a bar a day, two cards
     on a grey ground, squared corners, color only for the clock's state).
     1. where the clock stands (not clocked in, on the clock since, on lunch since), today's hours, and ONE button:
        Clock In or Clock Out. Clock Out asks Lunch, Break or Done for the Day (tkOutAsk); the button never says Lunch.
     2. a question, only while the clock has one open for this person (still on lunch, confirm when you left, lunch
        not punched, a day not sent). These are the clock's own cards (tkStillHtml, tkHoldHtml, tkSentAskHtml,
        tkLateHtml, tkLunchSelfHtml), drawn here because their old place is no longer shown.
     3. the week, Monday to Sunday, one line a day, and the total. It opens My Hours (approved and waiting).
     4. only for the person it concerns, one quiet row each: hours a foreman has to approve, the office's Team Hours,
        and Turn On Automatic Clock-In while it is off (once on it lives in Settings).

   Design gate (BACKLOG §1.16): no new store, list or queue. The clock is clockEvent and tkPauseEnd; the week is
   ffWeekOf (My Hours' own reading: timeHoursOf by day, timeWeekOf for the total); hours to approve are
   ffHoursToApprove (the To Do's rows, the same number). The one thing added to the week's reading is the running
   punch: today's line and the total count the time on the clock so far, so the page never says "Today, no hours"
   to someone who has been working since 7.
   Suite: tests/field_clock_page_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
const FCK_DAY_H = 8; // the ring's yardstick for a day (the week's is the payroll's own OT_WEEK_H)
const FCK_CSS = `
#fa-page > section#fa-clock{background:var(--fa-ground);padding:12px 12px 24px}
.fck-card{background:var(--fa-card);border:1px solid var(--fa-rule);border-radius:4px}
.fck-now{padding:16px;display:flex;flex-direction:column;align-items:center}
.fck-ring{position:relative;width:164px;height:164px;flex:none}
.fck-ring svg{position:absolute;inset:0;width:100%;height:100%}
.fck-ring .trk{stroke:var(--fa-tint)}
.fck-ring .arc{stroke:var(--fa-ink)}
.fck-now[data-fck-state=in] .fck-ring .arc{stroke:var(--fa-ok)}
.fck-now[data-fck-state=lunch] .fck-ring .arc,.fck-now[data-fck-state=break] .fck-ring .arc{stroke:var(--fa-warn)}
.fck-ringin{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
.fck-h{font-size:21px;line-height:1.15;font-weight:700;letter-spacing:-.01em;color:var(--fa-ink);font-variant-numeric:tabular-nums}
.fck-hl{font-size:13px;color:var(--fa-ink3)}
.fck-st{display:flex;align-items:center;gap:8px;font-size:16px;font-weight:600;color:var(--fa-ink);margin-top:12px;text-align:center}
.fck-dot{width:10px;height:10px;border-radius:5px;background:var(--fa-ink3);opacity:.5;flex:none}
.fck-dot.in{background:var(--fa-ok);opacity:1}
.fck-dot.pause{background:var(--fa-warn);opacity:1}
.fck-job{font-size:14px;color:var(--fa-ink2);margin-top:4px;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fck-btn{margin-top:12px;width:100%;min-height:60px;border:0;border-radius:4px;background:var(--fa-primary);color:var(--fa-on-primary);font:inherit;font-size:19px;font-weight:700;cursor:pointer}
.fck-btn:active{opacity:.85}
.fck-warn{font-size:14px;color:var(--fa-warn);margin-top:8px;text-align:center}
.fck-empty{padding:20px 16px;font-size:15px;color:var(--fa-ink2)}
#fa-clock .tkh-card{margin:12px 0 0;padding:14px;border:1px solid var(--fa-rule);border-radius:4px;background:var(--fa-card);box-shadow:none}
#fa-clock .tkh-card .small{font-size:15px;line-height:1.4;color:var(--fa-ink)}
#fa-clock .tkh-acts{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
#fa-clock .tkh-card .btn{min-height:46px;padding:0 16px;border-radius:4px;font-size:15px}
#fa-clock .tkh-card .f{margin-top:10px}
.fck-wk{margin-top:12px;padding:4px 16px 12px}
.fck-wkh{width:100%;display:flex;align-items:center;gap:6px;min-height:44px;padding:0;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:15px;font-weight:700;text-align:left;cursor:pointer}
.fck-wkh span:first-child{flex:1;min-width:0}
.fck-wkh .fck-of{font-size:13px;font-weight:500;color:var(--fa-ink3)}
.fck-wkh svg{color:var(--fa-ink3);flex:none}
.fck-day{display:grid;grid-template-columns:92px 1fr 86px;align-items:center;gap:10px;min-height:29px;font-size:15px;color:var(--fa-ink)}
.fck-day i{display:block;height:8px;border-radius:1px;background:var(--fa-tint);position:relative;overflow:hidden}
.fck-day i u{position:absolute;left:0;top:0;bottom:0;background:var(--fa-ink)}
.fck-day.run i u{background:var(--fa-ok)}
.fck-day.hold i u{background:var(--fa-warn)}
.fck-day b{text-align:right;font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}
.fck-day.today span,.fck-day.today b{font-weight:700}
.fck-day.none b{font-weight:400;color:var(--fa-ink3);font-size:13px}
.fck-day.tot{display:flex;justify-content:space-between;border-top:2px solid var(--fa-ink);margin-top:4px;padding-top:8px;min-height:0;font-size:17px}
.fck-day.tot span,.fck-day.tot b{font-weight:700}
.fck-more{margin-top:12px;overflow:hidden}
.fck-more .fa-row{min-height:60px}
.fck-more .fa-row:last-child{border-bottom:0}
`;
function fckCss() {
  if (document.getElementById("fck-css")) return;
  const s = document.createElement("style");
  (s.id = "fck-css"), (s.textContent = FCK_CSS), document.head.appendChild(s);
}
const fckEmp = () => {
  try {
    return ("function" == typeof tkgEmp ? tkgEmp() : null) || null;
  } catch (e) {
    return null;
  }
};
const fckOpen = (emp) => (emp ? (DB.time || []).find((t) => t.empId === emp.id && !t.out) || null : null);
// the week as My Hours reads it (ffWeekOf), with the running punch counted to now, or to where lunch or a break began
function fckWeek(emp) {
  const W = ffWeekOf(emp),
    e = fckOpen(emp),
    td = W.td;
  let add = 0;
  if (e && timeWorkDay(e) >= W.from && timeWorkDay(e) <= W.to) {
    const P = tkPauseOpen(e),
      d = timeWorkDay(e),
      L = (DB.time || []).filter((t) => t.empId === emp.id && ffLive(t) && timeWorkDay(t) === d),
      live = ffDayH(L.map((t) => (t === e ? Object.assign({}, t, { out: P ? P.from : appNowIso() }) : t))),
      row = W.days.find((x) => x.d === d);
    row && live > row.h && ((add = r2(live - row.h)), (row.h = r2(live)));
  }
  return { from: W.from, to: W.to, td: td, days: W.days, total: r2(W.total + add), today: (W.days.find((x) => x.d === td) || { h: 0 }).h };
}
// a closed day the person has not sent: the hours he said he worked do not add up to the clock's (the platform's own
// test, the "days need work details" line of the crew's attention list)
function fckUnsent(emp) {
  const L = (DB.time || []).filter((t) => t.empId === emp.id && t.out && !t.forDate && !t.payrollId && !/^(void|rejected|approved|submitted)$/.test(String(t.status || "")) && !timeHeld(t) && Math.abs(workHours(t) - hoursClock(t)) > 0.26);
  return [...new Set(L.map((t) => t.date))].sort().map((d) => ({ d: d, t: L.filter((t) => t.date === d).pop() }));
}
function fckAskHtml(emp) {
  const e = fckOpen(emp),
    held = (DB.time || []).filter((t) => t.empId === emp.id && timeHeld(t) && !t.payrollId);
  let h = "";
  try {
    h = (e && e.still && e.still.askedAt ? tkStillHtml() : "") + tkHoldHtml(held) + tkSentAskHtml() + tkLateHtml(emp) + tkLunchSelfHtml(emp);
  } catch (x) {
    console.warn("clock questions", x);
  }
  return (
    h +
    fckUnsent(emp)
      .map((x) => `<div class="card f-card tkh-card" data-fck-unsent="${faEsc(x.d)}"><div class="small"><b>${x.d === today() ? "Today's hours are not sent." : `Your hours for ${faEsc(FF_DAY[new Date(`${x.d}T12:00:00`).getDay()])} are not sent.`}</b> <span>Say what you worked on so the day can be approved.</span></div><div class="tkh-acts"><button type="button" class="btn" data-fck-finish="${faEsc(x.t.id)}">Finish the Day</button></div></div>`)
      .join("")
  );
}
function fckHtml(u) {
  fckCss();
  const emp = fckEmp(),
    field = ["foreman", "crew", "driver"].includes(role()),
    // the office's page of everyone's hours stays one tap away for the seats that had it behind this tab
    team = !field && faMay("time") ? `<button type="button" class="fa-row" data-fck-team><span class="fa-mid"><span class="fa-rt">Team Hours</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>` : "",
    appr = ("function" == typeof ffHoursToApprove ? ffHoursToApprove(u) : [])
      .map(
        (x) =>
          `<button type="button" class="fa-row" data-ff-hrsjob="${faEsc(x.p.id)}"><span class="fa-mid"><span class="fa-rt">Hours to Approve</span><span class="fa-l2" data-nocase>${faEsc(msgJobName(x.p))}</span></span><span class="fa-cnt" data-fck-apprn>${x.n}</span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`,
      )
      .join("");
  if (!emp) return `<div class="fck-card fck-empty" data-fck-noemp>Your clock and your hours show here once the office links you to your employee record.</div>${team ? `<div class="fck-card fck-more">${team}</div>` : ""}`;
  const e = fckOpen(emp),
    P = e ? tkPauseOpen(e) : null,
    p = e ? tkgJob(e.projectId) : null,
    W = fckWeek(emp),
    st = !e ? "out" : P ? ("lunch" === P.kind ? "lunch" : "break") : "in",
    say = "out" === st ? "Not clocked in" : "in" === st ? `On the clock since ${stampTime(e.in)}` : `${"lunch" === st ? "On lunch" : "On a break"} since ${stampTime(P.from)}`,
    geoErr = "undefined" != typeof clockState && clockState && clockState.err && !clockState.blocked && tkgAcked(u),
    geoOff = !tkgAcked(u) && !("undefined" != typeof clockState && clockState && clockState.blocked),
    // the ring: today's hours against a day's yardstick; green while the clock runs, amber while it is paused
    R = 72,
    C = 2 * Math.PI * R,
    frac = Math.min(1, W.today / FCK_DAY_H),
    ring = `<div class="fck-ring"><svg viewBox="0 0 164 164" aria-hidden="true"><circle class="trk" cx="82" cy="82" r="${R}" fill="none" stroke-width="11"/>${
      frac > 0 ? `<circle class="arc" cx="82" cy="82" r="${R}" fill="none" stroke-width="11" stroke-dasharray="${(C * frac).toFixed(1)} ${C.toFixed(1)}" transform="rotate(-90 82 82)"/>` : ""
    }</svg><div class="fck-ringin"><div class="fck-h" data-fck-today="${W.today}">${faEsc(tkHm(W.today))}</div><div class="fck-hl">of ${FCK_DAY_H} h today</div></div></div>`,
    now = `<div class="fck-card fck-now" data-fck-state="${st}">${ring}<div class="fck-st"><span class="fck-dot ${"in" === st ? "in" : "out" === st ? "" : "pause"}" aria-hidden="true"></span><span data-fck-say>${faEsc(say)}</span></div>${
      p ? `<div class="fck-job" data-nocase>${faEsc(tkgSay(p))}</div>` : ""
    }<button type="button" class="fck-btn" data-fck-go="${"in" === st ? "out" : "out" === st ? "in" : "back"}" data-fa-primary>${"in" === st ? "Clock Out" : "Clock In"}</button>${geoErr ? `<div class="fck-warn" data-fck-geoerr>The app cannot read your location. Clock in by hand.</div>` : ""}</div>`,
    // the week: a bar a day on one scale (10 hours fills it), today's in the clock's color
    wkH = "undefined" != typeof OT_WEEK_H ? OT_WEEK_H : 40,
    week = `<div class="fck-card fck-wk" data-fck-week data-weektotal="${W.total}"><button type="button" class="fck-wkh" data-fck-hours><span>Week of ${faEsc(tkMd(W.from))} to ${faEsc(tkMd(W.to))}</span><span class="fck-of">of ${wkH} h</span>${faSvg("chev", 16, 2)}</button>${W.days
      .map(
        (x) =>
          `<div class="fck-day${x.d === W.td ? ` today${"in" === st ? " run" : "out" === st ? "" : " hold"}` : ""}${x.h ? "" : " none"}" data-fck-day="${x.d}"><span>${x.d === W.td ? "Today" : FF_DAY[new Date(`${x.d}T12:00:00`).getDay()]}</span><i aria-hidden="true">${
            x.h ? `<u style="width:${Math.min(100, Math.round((x.h / 10) * 100))}%"></u>` : ""
          }</i><b data-fck-h="${x.h}">${x.h ? faEsc(tkHm(x.h)) : x.d < W.td ? "No hours" : ""}</b></div>`,
      )
      .join("")}<div class="fck-day tot"><span>Total</span><b data-fck-total="${W.total}">${faEsc(tkHm(W.total))}</b></div></div>`,
    auto = geoOff ? `<button type="button" class="fa-row" data-fck-auto><span class="fa-mid"><span class="fa-rt">Turn On Automatic Clock-In</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>` : "",
    more = appr + team + auto;
  return `${now}<div data-fck-ask>${fckAskHtml(emp)}</div>${week}${more ? `<div class="fck-card fck-more">${more}</div>` : ""}`;
}
// Settings: the one switch for automatic clock-in, for a person with a clock (the notice opens before it turns on)
function fckSettingsHtml(u) {
  if (!fckEmp() || ("undefined" != typeof clockState && clockState && clockState.blocked)) return "";
  const on = tkgAcked(u);
  return `<div class="fa-sec">Clock</div><button type="button" class="fa-row fa-opt" data-fck-autoset="${on ? "on" : "off"}"><span class="fa-mid"><span class="fa-rt">Automatic Clock-In</span><span class="fa-l2">${on ? "On. Tap to turn it off." : "Off. Tap to read what it does."}</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`;
}
const fckGo = () => faGoOwn("clock");
document.addEventListener("click", (ev) => {
  const t = ev.target && ev.target.closest ? ev.target : null;
  if (!t || !t.closest("#fa-clock, #fa-settings")) return;
  const find = (id) => (DB.time || []).find((x) => x.id === id);
  let b;
  if ((b = t.closest("[data-fck-go]"))) {
    ev.preventDefault();
    const k = b.dataset.fckGo,
      e = fckOpen(fckEmp());
    return void ("back" === k ? e && tkPauseEnd(e) : clockEvent("in" === k ? "in" : "out"));
  }
  if ((b = t.closest("[data-fck-hours]"))) return ev.preventDefault(), void faGoOwn("hours");
  if ((b = t.closest("[data-fck-team]"))) return ev.preventDefault(), void faOpenView("time", "Team Hours");
  if ((b = t.closest("[data-fck-auto]"))) return ev.preventDefault(), void tkGeoNotice({ open: fckGo });
  if ((b = t.closest("[data-fck-autoset]"))) return ev.preventDefault(), void ("on" === b.dataset.fckAutoset ? tkGeoOff(faMe()) : tkGeoNotice({ open: fckGo }));
  if ((b = t.closest("[data-fck-finish]"))) {
    ev.preventDefault();
    const x = find(b.dataset.fckFinish);
    return void (x && "function" == typeof f3DaySheet && f3DaySheet(x));
  }
  // the clock's own question cards: the same answers their old place wires (tkHoldMount), unless it already did
  if (!t.closest("#fa-clock")) return;
  if ((b = t.closest("[data-tkhok]")) && !b.onclick) return void tkHoldSheet(find(b.dataset.tkhok));
  if ((b = t.closest("[data-tkhsa]")) && !b.onclick) return void tkSentAnswer(b.dataset.tkhsa);
  if ((b = t.closest("[data-tksa]")) && !b.onclick) return void tkStillAnswer(find(b.closest("[data-tkstill]").dataset.tkstill), b.dataset.tksa);
  if ((b = t.closest("[data-tkpin]")) && !b.onclick) return void tkPauseEnd(find(b.dataset.tkpin));
  if ((b = t.closest("[data-tklate]")) && !b.onclick) return void tkLateAnswer(find(b.dataset.tklate), b.closest("[data-tklatec]"));
  if ((b = t.closest("[data-tklsa]")) && !b.onclick) return void tkLunchSelf(find(b.closest("[data-tklself]").dataset.tklself), b.dataset.tklsa);
});
// the hours move while the person is on the clock: the page is drawn again each half minute it is open
setInterval(() => {
  try {
    "function" == typeof faOn && faOn() && "clock" === faScr && !faMenuOn && !faSheetOn && !document.querySelector("#fa-clock input:focus, #fa-clock textarea:focus") && faDraw();
  } catch (e) {}
}, 3e4);
