/*<<fieldday.js>>*/
/* ==== each person's end-of-day questions, in their assistant chat (lane FA-Day, Alan 12-17: docs/FIELD_APP.md
   "Page 9", five rounds; mock-ups EndOfDay (9), EndOfDay2 (9a), CrewEOD (9e), DayReport (9c)) ========================
   Built from rules over the app's own records, with no AI key: every sentence the assistant says here is a fixed
   sentence (its Spanish is in src/field_es_words.js) with the record's own words after it, so the hosted assistant can
   later take over the wording without changing what is asked, kept or filed.

   Alan's rules, as built:
   - Near the site's closing time (tkCloseIso, the job's own hours) the person's assistant asks, in the person's own
     assistant chat (the 'pa' view, DB.asst[uid].thread: the one assistant, not a second one). It never says the person
     clocks out, and it never touches the clock.
   - One question, the person answers, then the next. The answer is kept as typed.
   - Crew: the same three every day (what did you work on, is it done, do you need any materials), no suggested
     replies; one more only when a task someone gave that person is due.
   - Foremen: the first is Alan's words (what was completed, photos, anything the team should be aware of); then, most
     important first and five at most, what the records give: the inspection coming on the schedule, a purchase order
     due today, a task due today, materials on site, a sub to schedule. What does not fit is kept for the morning
     (fd.later). No injury question. Small suggested replies under the question being asked only.
   - More than 20 minutes past closing (the clock's own tkPastClose): thanked, asked if the time is right and what the
     work was, once. The answer is the clock's own past-closing answer (t.pastClose.what), so the Clock page's card and
     this question are one question.
   - The answers make a draft the person reads. Nothing is filed until Send My Day. That tap puts the day on the job's
     daily log record for the date (DB.field.logs, rec.days: found, or started as a draft the foreman's own log later
     signs over), files a material need as a material request (addRequest, the job's requests), and tells the foreman
     and the PM in a direct chat with the log as a card they open (msgPostDm, the "log" card, dlOpen).

   Design gate (BACKLOG 1.16): no new store, list, queue or menu item. The conversation is the assistant's thread; its
   state rides on the person's assistant record (DB.asst[uid].fd, one day at a time); the sent day rides on the daily
   log record (rec.days); a material need is a material request; the late answer is the time entry's pastClose.
   Everything here runs only while the field app is on (faOn), except reading a sent day on the daily log it is in.
   Suite: tests/field_day_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
const FD_LEAD_MIN = 15, // how long before closing the first question may come
  FD_MAX_FOLLOW = HR("day.follow"); // Alan, 12-17: "Yes to five" (src/houserules.js)
// an answer that means nothing is needed, in either language (only to decide whether a request is made)
const FD_NONE_RX = /^(no|nope|nah|nada|ninguno|ninguna|nothing|none|n\/a|no,? gracias|no,? thanks?|no,? thank you|no,? all set|no,? todo bien|todo bien|all good|all set|estamos bien|we are good|nothing needed|no hace falta nada|no sub needed|ning[u\u00fa]n subcontratista)[\s.,!]*$/i;
const fdLang = (u) => (u && u.lang) || "en";
// one sentence of the app's own words, in the person's language
const fdSay = (u, s) => ("es" === fdLang(u) && "function" == typeof esT ? esT(s) : s);
const fdFirst = (u) => String((u && u.name) || "").trim().split(/\s+/)[0] || "";
const fdKind = (u) => (u && "foreman" === u.role ? "foreman" : u && ("crew" === u.role || "driver" === u.role) ? "crew" : "");
const fdMinOf = (s) => {
  const m = /T(\d\d):(\d\d)/.exec(String(s || ""));
  return m ? 60 * +m[1] + +m[2] : 0;
};
const fdJobName = (p) => {
  try {
    return "function" == typeof msgJobName ? msgJobName(p) : (p.project && p.project.name) || "";
  } catch (e) {
    return (p && p.project && p.project.name) || "";
  }
};
const fdClock = (s) => ("function" == typeof stampTime ? stampTime(s) : String(s || "").slice(11, 16));
function fdRec(u) {
  DB.asst = DB.asst || {};
  return (DB.asst[u.id] = DB.asst[u.id] || { thread: [], memo: [], standing: [], log: [], since: today() });
}
const fdState = (u) => {
  const A = (DB.asst || {})[u.id];
  return A && A.fd && A.fd.day === today() ? A.fd : null;
};
// the person's day on the clock: today's punches, the job of the last one, that job's closing time
function fdDayOf() {
  let emp = null;
  try {
    emp = myEmp();
  } catch (e) {}
  if (!emp) return null;
  const td = today(),
    L = (DB.time || []).filter((t) => t && t.empId === emp.id && t.date === td && !/^(void|rejected)$/.test(String(t.status || ""))).sort((a, b) => String(a.in).localeCompare(String(b.in)));
  if (!L.length) return null;
  const last = L[L.length - 1],
    p = (DB.projects || []).find((x) => x.id === last.projectId);
  if (!p) return null;
  let close = "";
  try {
    // a day the job does not normally work (a Saturday) has no closing time on the clock's own rule, so nobody who
    // worked it was asked about their day (found on the walk between phones, 12-27): the job's usual end stands in
    close = tkCloseIso(last) || `${last.date}T${tkgWindowOf(p).end}:00`;
  } catch (e) {}
  return { emp: emp, L: L, last: last, p: p, close: close };
}
// the punch that ran more than 20 minutes past closing and has not been answered (the clock's own rule and record)
function fdLate(D) {
  const min = "undefined" != typeof TKG_PAST_FREE_MIN ? TKG_PAST_FREE_MIN : 20;
  return (D ? D.L : []).find((t) => t.out && t.pastClose && t.pastClose.min > min && !t.pastClose.answeredAt) || null;
}
// ---- the questions ---------------------------------------------------------------------------------------------------
// k the kind, label the short word the draft and the report show, text the question in the person's language, tail the
// record's own words (kept as written), src where a follow-up came from, chips the small suggested replies (foremen)
function fdTasksDue(u) {
  const td = today();
  try {
    return tkAll({ open: !0, uid: u.id })
      .filter((t) => t.ownerUid === u.id && t.title && t.due && t.due <= td && "sched" !== t.kind && !t.approval)
      .sort((a, b) => String(b.due).localeCompare(String(a.due)));
  } catch (e) {
    return [];
  }
}
function fdCrewQs(u) {
  const Q = [
    { k: "work", label: "Worked On", text: `${fdSay(u, `Hi ${fdFirst(u)}.`)} ${fdSay(u, "What did you work on today? Send me a photo or two.")}` },
    { k: "done", label: "Is It Done", text: `${fdSay(u, "Thanks.")} ${fdSay(u, "Is it done?")}` },
    { k: "mat", label: "Materials", text: `${fdSay(u, "Okay.")} ${fdSay(u, "Do you need any materials?")}` },
  ];
  // one more, only when someone gave this person a task that is due (Alan: "unless they were mentioned in a task")
  const t = fdTasksDue(u).find((x) => {
    const r = ("function" == typeof tdyRec && tdyRec(x)) || {};
    return (r.assignedByUid && r.assignedByUid !== u.id) || (r.handoff && r.handoff.by && r.handoff.by !== u.name);
  });
  if (t) {
    const r = ("function" == typeof tdyRec && tdyRec(t)) || {},
      by = String(r.assignedBy || (r.handoff && r.handoff.by) || "").trim().split(/\s+/)[0];
    Q.push({ k: "task", id: t.key || "", label: "Task", tail: t.title, src: "From your tasks", text: `${fdSay(u, "One more thing.")} ${by ? fdSay(u, `${by} asked you to do this. Is it done?`) : fdSay(u, "This task was due today. Is it done?")} ${t.title}.` });
  }
  return { ask: Q, later: [] };
}
function fdForemanQs(u, D) {
  const p = D.p,
    td = today(),
    job = fdJobName(p),
    first = { k: "work", label: "Completed", text: `${fdSay(u, `Hi ${fdFirst(u)}.`)} ${fdSay(u, `What was completed at ${job}?`)} ${fdSay(u, "Send me photos of what got done today and anything the team should be aware of.")}` },
    dels = [],
    tasks = [],
    fixed = [];
  // the inspection coming on the schedule (skipped when none is coming)
  const ins = (p.inspections || []).filter((i) => i && i.date && i.date >= td && i.date <= iso(addDays(td, 7)) && !["passed", "failed", "cancelled"].includes(i.status)).sort((a, b) => String(a.date).localeCompare(String(b.date)))[0];
  ins && fixed.push({ k: "insp", id: ins.id, label: "Inspection", tail: `${ins.name}, ${fmtL(ins.date)}`, src: "From the schedule", chips: ["Yes", "Not Yet"], text: `${fdSay(u, "Are we ready for this inspection?")} ${ins.name}, ${fdSay(u, fmtL(ins.date))}.` });
  // a purchase order due on site today that is not received (what was ordered and from whom; never an amount)
  (DB.pos || [])
    .filter((po) => po && po.projectId === p.id && po.expected === td && !/^(received|closed|cancelled|void|draft)$/.test(String(po.status || "")))
    .forEach((po) => {
      const what = (po.lines || []).map((l) => l.item || l.desc || "").filter(Boolean).slice(0, 2).join(", "),
        tail = `${po.vendor || "Order"}${what ? ": " + what : ""}`;
      dels.push({ k: "del", id: po.id, label: "Delivery", tail: tail, src: "From a purchase order due today", chips: ["Yes", "Not Yet"], text: `${fdSay(u, "Did this delivery arrive today?")} ${tail}.` });
    });
  // the foreman's own tasks due today (it helps him remember)
  fdTasksDue(u).forEach((t) => tasks.push({ k: "task", id: t.key || "", label: "Task", tail: t.title, src: "From your tasks", chips: ["Done", "Not Yet"], text: `${fdSay(u, "This task was due today. Is it done?")} ${t.title}.` }));
  fixed.push({ k: "mat", label: "Materials", chips: ["Nothing Needed"], text: fdSay(u, "Do you need any materials on site?") });
  fixed.push({ k: "sub", label: "Sub", chips: ["No Sub Needed"], text: fdSay(u, "Do we need to schedule a sub?") });
  // five follow-ups at most, most important first: the inspection, what the records name (one of each kind before a
  // second of any), then materials and subs
  const spec = [dels[0], tasks[0], ...dels.slice(1), ...tasks.slice(1)].filter(Boolean),
    room = Math.max(0, FD_MAX_FOLLOW - fixed.length),
    follow = [...fixed.filter((q) => "insp" === q.k), ...spec.slice(0, room), ...fixed.filter((q) => "insp" !== q.k)];
  ["Good.", "Got it.", "Okay.", "Got it.", "Okay."].forEach((w, i) => follow[i] && (follow[i].text = `${fdSay(u, w)} ${follow[i].text}`));
  return { ask: [first, ...follow], later: spec.slice(room).map((q) => ({ k: q.k, id: q.id, tail: q.tail })) };
}
function fdLateQ(u, t) {
  return { k: "late", id: t.id, label: "Stayed Late", tail: fdClock(t.out), text: `${fdSay(u, `Thanks for staying, ${fdFirst(u)}.`)} ${fdSay(u, `I have you on site until ${fdClock(t.out)}. Is that right?`)} ${fdSay(u, "What were you working on after closing? This is for data and reporting purposes.")}` };
}
// ---- the conversation ------------------------------------------------------------------------------------------------
function fdAsk(u, F) {
  const q = F.qs[F.i];
  q && paSay("a", q.text, { fd: { k: q.k, n: F.i, src: q.src || "", chips: q.chips || [] } });
}
function fdStart(u, D) {
  const kind = fdKind(u),
    Q = "foreman" === kind ? fdForemanQs(u, D) : fdCrewQs(u),
    F = (fdRec(u).fd = { day: today(), pid: D.p.id, kind: kind, state: "asking", qs: Q.ask, later: Q.later, i: 0, ans: [], lateFor: "", startedAt: appNowIso() });
  fdAsk(u, F);
  return F;
}
// what the app does on its own: ask the first question near closing; ask about a late stay once the day is already sent
function fdTick() {
  const u = faMe();
  if (!u || !u.id || !fdKind(u) || ("function" == typeof ffNeeds && ffNeeds(u))) return !1;
  const D = fdDayOf();
  if (!D) return !1;
  const F = fdState(u);
  if (!F) {
    if (!D.close || fdMinOf(appNowIso()) < fdMinOf(D.close) - FD_LEAD_MIN) return !1;
    return fdStart(u, D), save(), !0;
  }
  const t = "sent" === F.state && !F.lateFor ? fdLate(D) : null;
  if (t) return (F.lateFor = t.id), F.qs.push(fdLateQ(u, t)), (F.i = F.qs.length - 1), (F.state = "late"), fdAsk(u, F), save(), !0;
  return !1;
}
const fdOpen = (u) => {
  const F = fdState(u);
  return !!F && ("asking" === F.state || "late" === F.state) && !!F.qs[F.i];
};
function fdAnswer(u, text, chip) {
  const F = fdState(u),
    q = F && F.qs[F.i],
    a = String(text || "").trim();
  if (!q || !a) return;
  paSay("me", a, { fd: { k: q.k } });
  F.ans.push({ k: q.k, id: q.id || "", label: q.label, tail: q.tail || "", a: a, at: appNowIso(), none: FD_NONE_RX.test(a) });
  F.i++;
  if ("late" === F.state) {
    // the day was already sent: his answer is the clock's own past-closing answer, kept with his hours
    fdLateFile(u, F), (F.state = "sent");
    paSay("a", fdSay(u, "Thanks. It goes with your hours."), { fd: { k: "ack" } });
  } else if (F.i < F.qs.length) fdAsk(u, F);
  else {
    const D = fdDayOf(),
      t = F.lateFor ? null : fdLate(D);
    if (t) (F.lateFor = t.id), F.qs.push(fdLateQ(u, t)), fdAsk(u, F);
    else (F.state = "draft"), paSay("a", fdSay(u, "Here is your day. Read it, then send it."), { fd: { k: "draft", draft: 1 } });
  }
  save();
  try {
    "pa" === view ? (renderPa(), paScroll()) : render();
  } catch (e) {}
}
function fdStartOver(u) {
  const D = fdDayOf();
  if (!D || !fdState(u) || "sent" === fdState(u).state) return;
  paSay("a", fdSay(u, "Okay. From the top."), { fd: { k: "ack" } });
  fdStart(u, D), save(), renderPa(), paScroll();
}
// the late answer goes on the time entry the clock asked about (tkLateAnswer's fields), once
function fdLateFile(u, F) {
  const x = F.ans.filter((y) => "late" === y.k).slice(-1)[0],
    t = (DB.time || []).find((y) => y.id === F.lateFor);
  if (!x || !t || !t.pastClose || t.pastClose.answeredAt) return;
  Object.assign(t.pastClose, { what: x.a, said: t.out, answeredAt: appNowIso(), by: u.name || "", via: "assistant" });
  try {
    audit("time", t.id, "past-closing-answered", null, { said: t.out, what: x.a, via: "assistant" });
  } catch (e) {}
}
// ---- who is told -----------------------------------------------------------------------------------------------------
function fdTell(u, p, kind) {
  const U = (DB.users || []).filter((x) => x && x.id !== u.id && !1 !== x.active),
    onJob = (x) => {
      try {
        return !!msgFieldJob(p, x);
      } catch (e) {
        return !1;
      }
    },
    out = [];
  if ("crew" === kind) {
    const f = U.find((x) => "foreman" === x.role && onJob(x)) || U.find((x) => "foreman" === x.role);
    f && out.push(f);
  }
  const pmName = String((p.project && (p.project.pm || p.project.pmName)) || ""),
    pm = U.find((x) => "pm" === x.role && pmName && x.name === pmName) || U.find((x) => "pm" === x.role);
  pm && out.push(pm);
  return out;
}
const fdNeed = (F) => F.ans.filter((x) => "mat" === x.k && !x.none).slice(-1)[0] || null;
function fdHours(D) {
  const C = D.L.filter((t) => t.out);
  if (!C.length) return "";
  let h = 0;
  try {
    h = C.reduce((a, t) => a + (+hoursOf(t) || 0), 0);
  } catch (e) {}
  return `${fdClock(C[0].in)} to ${fdClock(C[C.length - 1].out)}${h ? ` · ${"function" == typeof tkHm ? tkHm(h) : r2(h) + " h"}` : ""}`;
}
// ---- Send My Day: the one tap that files ------------------------------------------------------------------------------
function fdSend(u) {
  const F = fdState(u),
    D = fdDayOf();
  if (!F || "draft" !== F.state) return;
  const p = (DB.projects || []).find((x) => x.id === F.pid) || (D && D.p);
  if (!p) return void toast("This job is no longer here");
  const td = today(),
    by = (D && D.emp && D.emp.name) || u.name || "";
  DB.field = DB.field || {};
  DB.field.logs = DB.field.logs || [];
  // the job's daily log for the date: found, or started as a draft the foreman's own log later signs over
  let rec = DB.field.logs.find((l) => l.projectId === p.id && l.date === td);
  rec || ((rec = { id: uid("fl"), projectId: p.id, date: td, by: by, status: "draft", crew: [], subs: [], deliveries: [], done: [], notes: "", photos: [], at: appNowIso() }), DB.field.logs.push(rec));
  // a material need is a material request on the job (the foreman's and the coordinator's one list)
  const need = fdNeed(F);
  let rq = null;
  if (need)
    try {
      rq = withProject(p, () => addRequest({ what: need.a, note: "From the end of the day", via: "day" }, by));
    } catch (e) {
      console.warn("field day request", e);
    }
  F.lateFor && fdLateFile(u, F);
  const day = { uid: u.id, by: by, role: u.role, kind: F.kind, at: appNowIso(), lang: fdLang(u), hours: D ? fdHours(D) : "", requestId: rq ? rq.id : "", ans: F.ans.map((x) => ({ k: x.k, id: x.id, label: x.label, tail: x.tail, a: x.a })) };
  rec.days = (rec.days || []).filter((x) => x.uid !== u.id);
  rec.days.push(day);
  try {
    audit("log", rec.id, "day-sent", null, { by: by, uid: u.id, answers: day.ans.length, requestId: day.requestId });
  } catch (e) {}
  // told in a direct chat, with the log as a card they open
  const told = [];
  fdTell(u, p, F.kind).forEach((x) => {
    try {
      const T = msgDirectWith(x.id, !0);
      T && (msgPostDm(T, fdSay(u, `My day at ${fdJobName(p)} is sent.`), { cards: [{ kind: "log", id: rec.id }] }), told.push(fdFirst(x)));
    } catch (e) {
      console.warn("field day tell", e);
    }
  });
  Object.assign(F, { state: "sent", sentAt: appNowIso(), logId: rec.id, requestId: day.requestId, told: told });
  paSay("a", told.length ? fdSay(u, `Sent to ${told.join(", ")}.`) : fdSay(u, "Your day is sent."), { fd: { k: "sent" } });
  save(), render();
  toast(told.length ? `Your day is sent to ${told.join(", ")}` : "Your day is sent", [{ label: "Open", run: () => "function" == typeof dlOpen && dlOpen(rec.id) }]);
}
// ---- how it draws in the assistant's chat ----------------------------------------------------------------------------
function fdDraftHtml(u, F) {
  const p = (DB.projects || []).find((x) => x.id === F.pid),
    need = fdNeed(F),
    to = p && fdTell(u, p, "crew" === F.kind ? "crew" : "foreman")[0],
    rows = F.ans.map((x) => `<div class="fd-r"><span class="fd-k"><span>${esc(x.label)}</span>${x.tail ? ` <i data-nocase>${esc(x.tail)}</i>` : ""}</span><span class="fd-a" data-verbatim>${esc(x.a)}</span></div>`).join("");
  return `<div class="fd-draft" data-fd-draft><div class="fd-dh"><b>Your Day</b>${p ? `<span data-nocase>${esc(fdJobName(p))}</span>` : ""}</div>${rows}${need ? `<div class="fd-note"><span>${"crew" === F.kind && to ? esc(`Goes to ${fdFirst(to)} as a material request`) : "Goes to the office as a material request"}</span></div>` : ""}${
    "draft" === F.state ? `<div class="fd-acts"><button type="button" class="btn primary" data-fd-send>Send My Day</button><button type="button" class="btn" data-fd-over>Start Over</button></div>` : ""
  }</div>`;
}
function fdMsgHtml(m) {
  const u = faMe() || paMe(),
    F = fdState(u),
    fd = m.fd || {},
    A = (DB.asst || {})[u.id] || {},
    lastA = (A.thread || []).filter((x) => "a" === x.who && !x.nudge).slice(-1)[0],
    live = !!F && m.day === F.day && lastA && lastA.id === m.id,
    asking = live && fdOpen(u) && fd.n === F.i,
    chips = asking && "foreman" === F.kind && (fd.chips || []).length ? `<div class="fd-chips">${fd.chips.map((c) => `<button type="button" class="fd-chip" data-fd-chip="${esc(c)}">${esc(c)}</button>`).join("")}</div>` : "",
    draft = fd.draft && live && F && "draft" === F.state ? fdDraftHtml(u, F) : "";
  return `<div class="pa-m a fd-m"><div class="pa-ic">${paIcon()}</div><div class="pa-b">${fd.src ? `<div class="fd-src">${esc(fd.src)}</div>` : ""}<span class="fd-t" data-verbatim>${esc(m.text)}</span>${chips}${draft}</div></div>`;
}
{
  const base = paMsgHtml;
  paMsgHtml = function (m, live) {
    try {
      if (m && m.fd && "a" === m.who) return fdMsgHtml(m);
      if (m && m.fd && "me" === m.who) return `<div class="pa-m me fd-m"><div class="pa-b" data-verbatim>${esc(m.text)}</div></div>`;
    } catch (e) {
      console.warn("field day message", e);
    }
    return base.apply(this, arguments);
  };
}
// an answer typed while a question is open is that question's answer: it never goes to the model or the readers
{
  const base = paSend;
  paSend = function (text, opts) {
    try {
      const u = faOn() ? faMe() : null;
      if (u && fdOpen(u) && !(opts && (opts.att || opts.next)) && String(text || "").trim()) {
        const inp = document.getElementById("pa-in");
        inp && (inp.value = "");
        return fdAnswer(u, text);
      }
    } catch (e) {
      console.warn("field day answer", e);
    }
    return base.apply(this, arguments);
  };
}
{
  const base = renderPa;
  renderPa = function () {
    const r = base.apply(this, arguments);
    try {
      const u = faOn() ? faMe() : null,
        F = u ? fdState(u) : null;
      // the draft is read and sent, not typed at: the box steps aside so Send My Day is the one filled button
      document.body.classList.toggle("fd-draft-on", !!F && "draft" === F.state && "pa" === view);
      F && fdCss();
    } catch (e) {}
    return r;
  };
}
{
  const base = render;
  render = function () {
    try {
      faOn() ? fdTick() : document.body.classList.remove("fd-draft-on");
    } catch (e) {
      console.warn("field day", e);
    }
    const r = base.apply(this, arguments);
    try {
      "pa" !== view && document.body.classList.remove("fd-draft-on");
    } catch (e) {}
    return r;
  };
}
// the minute turns while the app is open: the question comes without a tap
setInterval(() => {
  try {
    "function" == typeof faOn && faOn() && fdTick() && render();
  } catch (e) {}
}, 6e4);
document.addEventListener(
  "click",
  (e) => {
    const t = e.target && e.target.closest ? e.target.closest("[data-fd-chip],[data-fd-send],[data-fd-over]") : null;
    if (!t) return;
    e.preventDefault(), e.stopPropagation();
    const u = faMe();
    if (!u) return;
    if (t.dataset.fdChip) return fdAnswer(u, fdSay(u, t.dataset.fdChip), !0);
    if (null != t.dataset.fdSend) return fdSend(u);
    fdStartOver(u);
  },
  !0,
);
// ---- the sent day, read where the daily log is read (the PM's and the foreman's card, the job's Daily Log) -----------
function fdDaysHtml(l) {
  fdCss();
  return `<div class="fd-days" data-fd-days>${(l.days || [])
    .map((d) => {
      const rq = d.requestId ? (DB.projects || []).flatMap((p) => p.requests || []).find((r) => r.id === d.requestId) : null;
      return `<div class="fd-day" data-fd-day="${esc(d.uid)}"><div class="fd-dh"><b><span data-nocase>${esc(String(d.by || "").split(/\s+/)[0])}</span> · <span>Day Sent</span></b><span data-nocase>${esc(fdClock(d.at))}</span></div>${(d.ans || [])
        .map((x) => `<div class="fd-r"><span class="fd-k"><span>${esc(x.label)}</span>${x.tail ? ` <i data-nocase>${esc(x.tail)}</i>` : ""}</span><span class="fd-a" data-verbatim>${esc(x.a)}</span></div>`)
        .join("")}${rq ? `<div class="fd-note"><span>Material request made</span></div>` : ""}${d.hours ? `<div class="fd-r"><span class="fd-k"><span>Hours</span></span><span class="fd-a" data-nocase>${esc(d.hours)}</span></div>` : ""}</div>`;
    })
    .join("")}</div>`;
}
if ("function" == typeof dlRecordHtml) {
  const base = dlRecordHtml;
  dlRecordHtml = function (l, p, preview) {
    const h = base.apply(this, arguments);
    try {
      return l && (l.days || []).length && !preview ? fdDaysHtml(l) + h : h;
    } catch (e) {
      return h;
    }
  };
}
function fdCss() {
  if (document.getElementById("fd-css")) return;
  const s = document.createElement("style");
  s.id = "fd-css";
  s.textContent = `
.fd-m .pc-acts{display:none!important}
.fd-m .fd-t{display:block;font-weight:500;white-space:pre-wrap;overflow-wrap:anywhere}
.fd-src{font-size:12px;opacity:.7;margin:0 0 4px}
.fd-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
button.fd-chip.fd-chip.fd-chip.fd-chip.fd-chip{height:32px!important;min-height:32px!important;padding:0 12px;border-radius:16px;border:1px solid var(--line,#d0d0d0);background:transparent;color:inherit;font-size:13px;line-height:1;cursor:pointer}
.fd-draft,.fd-day{border:1px solid var(--line,#d0d0d0);border-radius:12px;padding:12px;margin-top:10px}
.fd-days{margin:0 0 12px}
.fd-dh{display:flex;justify-content:space-between;gap:10px;align-items:baseline;margin-bottom:8px;font-size:14px}
.fd-dh span{font-size:12px;opacity:.7}
.fd-dh b span{font-size:14px;opacity:1}
.fd-r{display:block;padding:6px 0;border-top:1px solid var(--line,#e4e4e4)}
.fd-k{display:block;font-size:12px;opacity:.7}
.fd-k i{font-style:normal}
.fd-a{display:block;font-size:15px;white-space:pre-wrap;overflow-wrap:anywhere}
.fd-note{font-size:12px;opacity:.75;padding:6px 0;border-top:1px solid var(--line,#e4e4e4)}
.fd-acts{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
.fd-acts .btn{min-height:44px}
body.fd-draft-on #pc-dock{display:none}
`;
  document.head.appendChild(s);
}
