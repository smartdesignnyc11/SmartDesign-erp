/* The field app's task page (Alan, 12-17: "The page where you input all the task info needs too much work to provide
   you with feedback on. You need to do your own revision, analyze it, revise and then show it to me.")

   What was wrong with the sheet the field app borrowed from the platform (tkSheet, src/tasks.js):
   - it was the office's modal in the office's blue, opened under a toast that covered its own title;
   - the title was the raw chat line and could not be changed where it is read;
   - who has it was a line of small text, and changing it was a button with a sentence of explanation beside it;
   - the due date wrapped to two rows of chips, had no time, and "Pick" sat alone on the second row;
   - nothing said which part of the schedule the task belongs to (Alan, 12-17: "When creating a task - you can assign
     it to the schedule so it shows up when you tap the bar");
   - the checklist and the notes each had a box and an Add button, and the first note repeated the title;
   - "Needs a Photo  Done asks for one" was a loose tick box at the bottom;
   - the blue button right after making a task was Mark Done, one slip from closing what was just made.

   This page is the same record through the same doors: tkResolve reads it, tkSetDue moves the date, tdyHandOff offers
   it (it stays the sender's until the other person accepts), tdyDone closes it with the proof gate, tkLog writes the
   thread, tkAddPhoto files the photo on the job, tkAddLink ties it to a schedule line (fpPhaseTasks reads that link,
   so the task shows when the bar is tapped). No new store, no new list. The platform's sheet is untouched outside the
   field app ("For now, don't remove anything from the main platform").

   Layout: one page, top to bottom in the order a person fills it in. Title, where it came from, then one card of rows
   (who, when, schedule, photo), the steps, the notes and photos, and one button at the bottom. Each row opens a short
   sheet from the bottom of the screen; nothing is typed that the app already knows.

   Third revision (12-17, after the crew's and the foreman's read of the second):
   - one page, two readings. The person who makes or runs a task fills in a form. The person it was given to (crew, a
     driver) reads it and works it: who gave it, the instruction, when, the steps to tick, a photo, a note, Problem and
     Mark Done. Nothing they did not set can be changed by them (the man who must take the photo could switch it off).
   - assigning is one tap on a face, then "Send to Alberto"; the note written there is the first thing he reads.
     Nobody picked: it is the maker's (Alan, 12-17: "If no one assigns the task to a person, it is automatically set
     to the person who created the task").
   - while it waits on the other person the row says so in full-size words and the button is Remind, not Mark Done.
   - Due: time chips in site words, a past time is refused, a late task says Late in red.
   - Mark Done with steps open asks once; a required photo opens the camera first.
   - Problem (the list the platform's Blocked sheet uses) makes a task for whoever gave it, as that sheet does.

   A task that exists opens to read (Alan, 12-18: "Once a task is created, you should see the information that relevant
   to that task with an option to edit. Any edits show up in history"). The form is for making a task and for Edit;
   every change made in it, here or at the desk, is a line in History with who and when.

   The read page is the task's state, not the form with its boxes shut (Alan, 12-18: "You just gave me the same page
   uneditable. What would someone need to see there? Sub tasks should also have their information and be able to assign
   to someone else"). It answers, in this order: where it stands (Not Started, In Progress, Waiting on a person,
   Blocked, Done), who gave it to whom and whether they have seen and accepted it, when it is due and how long is left
   or how late it is, what proof it needs and whether it has it, how far along it is, and what was said and done last.
   A sub task has its own person, due time and state. One given to somebody else is a task of its own on that person's
   To Do (the one task list, crCreateTask, tied to its parent), so it is found, rung, accepted and finished like any
   other, and the parent shows it with the person's name and where it stands.

   The smaller things inside a task are Sub Tasks on this page (Alan, 12-18: "Let's call it sub task"; he asked what
   "Steps" was). They are the record's checklist, the same one the platform's sheet shows under Checklist. */
let ftKey = "",
  ftFresh = !1,
  ftSheet = "",
  ftPick = "",
  ftTo = "",
  ftDay = "",
  ftEdit = !1,
  ftEditN = 0,
  ftSub = -1,
  ftSubTo = "",
  ftDueSub = -1,
  ftBackTo = "",
  ftHistAll = !1,
  ftScroll = 0,
  ftOrig = !1,
  ftSay = "";
const ftTrBusy = new Set(),
  ftTrTried = new Set();
const FT_IC = {
  back: '<path d="M15 5l-7 7 7 7"/>',
  more: '<circle cx="5" cy="12" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="19" cy="12" r="1.4"/>',
  person: '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c1-4 4-6 7.500-6s6.500 2 7.500 6"/>',
  day: '<rect x="3.5" y="5" width="17" height="15.500" rx="2.500"/><path d="M3.500 10h17M8 3v4M16 3v4"/>',
  sched: '<path d="M4 6h9M4 12h13M4 18h7"/><path d="M17 5v2M20 11v2M14 17v2"/>',
  job: '<path d="M4 20V9l8-5 8 5v11"/><path d="M9.500 20v-6h5v6"/>',
  photo: '<path d="M4 8h3l1.500-2h7L17 8h3v11H4z"/><circle cx="12" cy="13.500" r="3.200"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.700 0l3-3a4 4 0 0 0-5.700-5.700l-1 1"/><path d="M14 10a4 4 0 0 0-5.700 0l-3 3a4 4 0 0 0 5.700 5.700l1-1"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  send: '<path d="M5 12h13M13 6l6 6-6 6"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  check: '<path d="M5 12.500l4.500 4.500L19 7.500"/>',
  clock: '<circle cx="12" cy="12" r="8.500"/><path d="M12 7.500V12l3 2"/>',
  trash: '<path d="M5 7h14M10 7V4.500h4V7M7 7l1 13h8l1-13"/>',
  chev: '<path d="M9 5l7 7-7 7"/>',
  pen: '<path d="M4 20l1-4L16.500 4.500a2 2 0 0 1 3 3L8 19z"/><path d="M14.500 6.500l3 3"/>',
  flag: '<path d="M6 21V4M6 5h11l-2.500 4L17 13H6"/>',
  pin: '<path d="M12 21s-6.500-5.800-6.500-11a6.500 6.500 0 0 1 13 0c0 5.200-6.500 11-6.500 11z"/><circle cx="12" cy="10" r="2.400"/>',
  box: '<path d="M4 8l8-4 8 4v8l-8 4-8-4z"/><path d="M4 8l8 4 8-4M12 12v8"/>',
  warn: '<path d="M12 4.500L3.500 19h17z"/><path d="M12 10v4.500M12 17v.200"/>',
  phone: '<path d="M6 4h3l1.500 4-2 1.500a11 11 0 0 0 6 6l1.500-2 4 1.500v3a2 2 0 0 1-2 2A15 15 0 0 1 4 6a2 2 0 0 1 2-2z"/>',
  chat: '<path d="M4.500 6.500a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H11l-4.500 3.500V16.500h0a2 2 0 0 1-2-2z"/>',
};
const ftSvg = (k, n, w) => `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FT_IC[k] || ""}</svg>`;
const ftE = (s) => esc(s == null ? "" : s);
const ftClock = (day, hm) => ("function" == typeof fcEvClock ? fcEvClock(`${day}T${hm}:00`) : hm);
// two letters for a name; where two people on the list would read the same (Alberto, Alex, Alan), a third letter
const ftIni = (n, among) => {
  const W = String(n || "?").trim().split(/\s+/),
    cut = (s, k) => (s[0] || "").toUpperCase() + s.slice(1, k).toLowerCase();
  if (W.length > 1) return (W[0][0] + W[1][0]).toUpperCase();
  const clash = (among || []).some((o) => o !== n && cut(String(o).trim().split(/\s+/)[0], 2) === cut(W[0], 2) && String(o).trim().split(/\s+/).length < 2);
  return cut(W[0], clash ? 3 : 2);
};
const ftNow = () => String(appNowIso()).slice(11, 16);
// when a note or a photo was added: the hour today, the day and the hour before
const ftWhen = (at) => {
  const s = String(at || ""),
    d = s.slice(0, 10);
  if (!d) return "";
  const hm = s.length > 15 && "function" == typeof fcEvClock ? fcEvClock(s) : "";
  return d === today() ? hm || "Today" : `${fmt(d)}${hm ? ", " + hm : ""}`;
};
const ftHours = (p) => {
  try {
    const h = siteHours(p || null);
    return { start: (h && h.start) || "07:00", end: (h && h.end) || "16:30" };
  } catch (e) {
    return { start: "07:00", end: "16:30" };
  }
};
const ftLate = (x, rec) => !!(x.due && (x.due < today() || (x.due === today() && rec.dueTime && rec.dueTime < ftNow())));
const ftDaySay = (d) => (d === today() ? "Today" : d === iso(addDays(parse(today()), 1)) ? "Tomorrow" : fmtL(d));
// which tasks get this page: the ones people make and work from (a to-do on a job, a personal one). A schedule line,
// a sales step, a draft and an obligation keep the sheet they have; their next step is not a field person's to fill in.
const ftMine = (R) => !!(R && R.rec && /^(action|firm)$/.test(R.x.kind));
function ftState() {
  const R = tkResolve(ftKey);
  if (!R || !ftMine(R)) return null;
  const x = R.x,
    t = R.t || {},
    rec = R.rec,
    me = tdyMe(),
    H = t.handoff || rec.handoff || null,
    offeredToMe = !!(t.offeredToUid && t.offeredToUid === me.id),
    done = !!(x.done || t.done || "done" === rec.status),
    lead = /^(foreman|pm|coord|owner|controller|billing|designer|design_mgr)$/.test(me.role || ""),
    mineToEdit = lead || rec.createdBy === me.name || (t.ownerUid || "") === me.id || tkOwnerMatch(x.assignee, tkMe()),
    // the person a task was given to reads it and works it; what the giver set is the giver's to change
    doer = !lead && !!rec.createdBy && rec.createdBy !== me.name,
    waiting = !!(H && "offered" === H.state && !offeredToMe),
    mineNow = (t.ownerUid || "") === me.id || tkOwnerMatch(t.owner || x.assignee, tkMe()),
    giver = H && /^(offered|accepted)$/.test(H.state) && (H.by || H.from) !== me.name ? H.by || H.from : rec.createdBy && rec.createdBy !== me.name ? rec.createdBy : "",
    p = x.projectId ? (DB.projects || []).find((q) => q.id === x.projectId) : null,
    proofNeed = !done && t.proofNeed ? t.proofNeed : null;
  return {
    doer: doer,
    lead: lead,
    waiting: waiting,
    mineNow: mineNow,
    giver: giver,
    stuck: done ? null : ftStuckOf(rec, p),
    R: R,
    x: x,
    t: t,
    rec: rec,
    me: me,
    H: H,
    p: p,
    offeredToMe: offeredToMe,
    done: done,
    canEdit: !done && !offeredToMe && mineToEdit && !doer,
    canHand: !done && !offeredToMe && mineToEdit && !doer && !waiting && tkPeopleFor(R).length > 0,
    canSched: !done && !offeredToMe && mineToEdit && !doer && !!p && "action" === x.kind && "function" == typeof fpMaySched && fpMaySched(me),
    next: done ? null : tkNextStep(R),
    proofNeed: proofNeed,
    proofMet: proofNeed ? tdyProofMet(x, proofNeed, rec) : null,
    owner: t.owner || x.assignee || "",
    sched: ftSchedOf(rec, p),
  };
}
// the schedule line the task is tied to (the link fpPhaseTasks reads)
function ftSchedOf(rec, p) {
  if (!p) return null;
  const ids = tkLinks(rec)
    .filter((l) => "sched" === l.kind || "task" === l.kind)
    .map((l) => l.id);
  return (p.tasks || []).find((s) => ids.includes(s.id)) || null;
}
function ftSetSched(S, id) {
  const rec = S.rec,
    was = S.sched ? S.sched.name : "",
    keep = (l) => l && "sched" !== l.kind && "task" !== l.kind,
    rest = tkLinks(rec).filter(keep);
  (rec.link = rest[0] || null), (rec.links = rest.slice(1));
  rec.link || delete rec.link;
  id && tkAddLink(rec, { kind: "sched", id: id });
  const now = id ? ((S.p.tasks || []).find((s) => s.id === id) || {}).name || "" : "";
  tkLog(rec, { ev: "sched", from: was, to: now });
  try {
    audit("task", S.x.id, "schedule", was, now, "");
  } catch (e) {}
  save();
  return now;
}
// The schedule line a new task most likely belongs to: a line under way on the task's day whose name shares a word
// with the task ("subfloor" finds "Demo & subfloor prep"). One clear winner or nothing: a wrong guess with a tag on it
// is worse than none, because a person trusts it.
const FT_STOP = /^(with|from|that|this|have|need|short|boxes|floor|room|para|todo|the|and|for|two|three|more|today|inch)$/;
function ftSchedGuess(p, title, day) {
  if (!p) return "";
  const d = day || today(),
    words = String(title || "")
      .toLowerCase()
      .split(/[^a-z0-9áéíóúñ]+/)
      .filter((w) => w.length > 3 && !FT_STOP.test(w)),
    L = ("function" == typeof fpNtPhases ? fpNtPhases(p, "") : (p.tasks || []).filter((s) => "done" !== s.status)).filter((s) => s.start && s.start <= d && (s.end || s.start) >= d),
    sc = L.map((s) => [s.id, words.filter((w) => String(s.name || "").toLowerCase().includes(w)).length]).sort((a, b) => b[1] - a[1]);
  return sc.length && sc[0][1] > 0 && (sc.length < 2 || sc[0][1] > sc[1][1]) ? sc[0][0] : "";
}
// what stops the work, said by the person doing it. It goes where the platform's Blocked sheet sends it: a task for
// whoever gave the job (the foreman), high priority, due today; "Not safe to work" also reaches the PM at once.
function ftStuckOf(rec, p) {
  const K = rec && rec.stuck;
  if (!K) return null;
  const a = ((p && p.actions) || []).concat(asFirmTasks()).find((q) => q.id === K.taskId);
  return a && "done" !== a.status ? K : null;
}
function ftProblem(S, why, note) {
  const rec = S.rec,
    x = S.x,
    p = S.p,
    me = S.me,
    unsafe = "undefined" != typeof TKR_UNSAFE && TKR_UNSAFE === why,
    reason = [why && "Other" !== why ? why : "", note].filter(Boolean).join(": "),
    pm = p && "function" == typeof tkJobPm ? tkJobPm(p) : null,
    fore = p && "function" == typeof tkJobForeman ? tkJobForeman(p) : null,
    g = (S.giver && tdyUserOf(S.giver)) || fore || pm,
    to = g && g.id !== me.id ? g : pm && pm.id !== me.id ? pm : null;
  if (!reason) return ftSaid("Say what stops the work"), "";
  if (!to) return toast("Nobody runs this job's site yet: call the office"), "";
  const safety = unsafe && p && "function" == typeof tkSafetyNote ? tkSafetyNote(p, { name: x.title }, note, me.name) : "",
    title = unsafe ? `Safety: stop work on ${x.title} — not safe to work${note ? `: ${note}` : ""}` : `Blocked: ${x.title} — ${reason}`,
    src = { field: !0, stuckOf: rec.id, unsafe: unsafe, by: me.name || "" },
    made = crCreateTask({ title: title, for: p ? `p:${p.id}` : "firm", assignee: to.name, due: today(), priority: "high", notes: safety || `${me.name || "The crew"} cannot go on with ${x.title}: ${reason}`, source: src, handoff: !1 });
  if (!made) return "";
  unsafe && pm && pm.name !== to.name && crCreateTask({ title: title, for: `p:${p.id}`, assignee: pm.name, due: today(), priority: "high", notes: safety, source: Object.assign({ watchOf: made.id }, src), handoff: !1 });
  rec.stuck = { why: reason, key: why && "Other" !== why ? why : "", note: note || "", unsafe: unsafe, by: me.name || "", at: appNowIso(), taskId: made.id, to: to.name };
  tkLog(rec, { text: `Problem: ${reason}` });
  try {
    audit("task", x.id, unsafe ? "stop-work" : "blocked", "", reason, me.name || "");
  } catch (e) {}
  save();
  return to.name;
}
function ftOpen(key, o) {
  const R = tkResolve(key);
  if (!R) return toast("That task is no longer here"), null;
  (ftKey = R.key), (ftFresh = !!(o && o.fresh)), (ftSay = (o && o.say) || ""), (ftSheet = ""), (ftPick = ""), (ftTo = ""), (ftDay = ""), (ftEdit = !1), (ftHistAll = !1), (ftOrig = !1), (ftScroll = 0), (ftSub = -1), (ftSubTo = ""), (ftDueSub = -1), (ftBackTo = (o && o.back) || "");
  // when this person first saw it: the one who gave it reads "Seen" beside their name
  try {
    const me0 = tdyMe();
    R.rec && ftMine(R) && me0.id && !((R.rec.seenAt = R.rec.seenAt || {})[me0.id]) && ((R.rec.seenAt[me0.id] = appNowIso()), save());
  } catch (e) {}
  // a new task on a job starts under the schedule line its own words name, when one line plainly fits
  if (ftFresh)
    try {
      const S0 = ftState(),
        id = S0 && S0.canSched && !S0.sched ? ftSchedGuess(S0.p, S0.x.title, S0.x.due) : "";
      id && ftSetSched(S0, id);
    } catch (e) {}
  ftCss();
  // a toast still up from the step before (Sent to Alberto, with Open) would sit over the page it offers to open
  try {
    const tt = document.getElementById("toast");
    // (a toast with Open holds itself on screen for six seconds: the browser's own remove takes it down now)
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  let el = document.getElementById("ft-page");
  el || ((el = document.createElement("div")), (el.id = "ft-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  ftDraw();
  return el;
}
// leaving a task's page: what the maker set while making it is the task, not a change to it; and this person has now
// seen everything on it up to here
function ftLeave(key, fresh) {
  try {
    const R = key ? tkResolve(key) : null,
      me = tdyMe();
    if (R && R.rec && ftMine(R) && me.id) {
      const T = R.rec.thread || [],
        last = T.length ? T[T.length - 1].id || "" : "",
        M = (R.rec.sawEdit = R.rec.sawEdit || {});
      fresh && T.forEach((e) => e.ev && (e.setup = !0));
      (M[me.id] !== last || fresh) && ((M[me.id] = last), save());
    }
  } catch (e) {}
}
// from one task's page to another's (a sub task and the task it is part of), with the way back
function ftGo(key, back) {
  ftLeave(ftKey, ftFresh);
  return ftOpen(key, back ? { back: back } : null);
}
function ftClose(quiet) {
  const el = document.getElementById("ft-page");
  el && el.remove();
  document.body.classList.remove("ft-open");
  const was = ftKey,
    fresh = ftFresh;
  ftLeave(was, fresh);
  (ftKey = ""), (ftSheet = ""), (ftFresh = !1), (ftTo = ""), (ftEdit = !1), (ftBackTo = "");
  try {
    render();
  } catch (e) {}
  // a task that was just made says so once, when the person leaves its page, with the way back to it
  if (fresh && !quiet && was) {
    const R = tkResolve(was);
    R && toast(`Task saved: ${tdWords(R.x.title, 8)}`, [{ label: "Open", run: () => ftOpen(was) }]);
  }
}
const ftRow = (ic, label, value, attr, o) => {
  const O = o || {},
    tag = attr ? "button" : "div";
  return `<${tag}${attr ? ' type="button"' : ""} class="ft-row${O.empty ? " empty" : ""}" ${attr || ""}><span class="ft-ri">${ftSvg(ic, 20)}</span><span class="ft-rl">${label}</span><span class="ft-rv"${O.data ? " data-nocase" : ""}><span class="ft-rvt${O.wrap ? " wrap" : ""}">${value}</span></span>${O.sub ? `<span class="ft-rs">${O.sub}</span>` : ""}${attr ? `<span class="ft-rc">${ftSvg("chev", 16)}</span>` : ""}</${tag}>`;
};
// ---- what a task must carry (asked of a PM and a foreman with 20 years, Alan 12-18) ---------------------------------
// Where in the building, what you need and where it is, what done looks like, what to watch out for. Each is one
// optional line on the task's own record; a line shows on the page only when it has something in it.
const FT_FACTS = [
  { k: "place", label: "Where", ic: "pin", ph: "Floor, room, wall" },
  { k: "need", label: "What You Need", ic: "box", ph: "Material and tools, and where they are" },
  { k: "doneMeans", label: "Done Means", ic: "check", ph: "What done looks like" },
  { k: "care", label: "Watch Out", ic: "warn", ph: "Access, hazards, what not to touch" },
];
function ftSetFact(S, k, v) {
  const F = FT_FACTS.find((f) => f.k === k),
    rec = S.rec,
    was = String(rec[k] || ""),
    now = String(v || "").replace(/\s+/g, " ").trim();
  if (!F || !S.canEdit || was === now) return !1;
  now ? (rec[k] = now) : delete rec[k];
  tkLog(rec, { ev: k, from: was, to: now });
  try {
    audit("task", S.x.id, k, was, now, "");
  } catch (e) {}
  save();
  return !0;
}
// the places already named on this job's tasks, newest first: a tap instead of typing "3rd floor, front room" again
function ftPlaces(S) {
  const L = S.p ? S.p.actions || [] : asFirmTasks(),
    out = [];
  for (let i = L.length - 1; i >= 0 && out.length < 4; i--) {
    const v = String((L[i] || {}).place || "").trim();
    v && L[i] !== S.rec && !out.includes(v) && out.push(v);
  }
  return out;
}
// what waits on this task: the schedule line that follows the one it is under
function ftHolds(S) {
  if (!S.p || !S.sched) return null;
  return (
    (S.p.tasks || [])
      // a line already under way is not waiting on anything
      .filter((t) => (t.deps || []).includes(S.sched.id) && "done" !== t.status && "in-progress" !== t.status && !t.actualStart)
      .sort((a, b) => String(a.start || "9").localeCompare(String(b.start || "9")))[0] || null
  );
}
// Call: the dialler when a number is on file; the chat with that person when not, said plainly
let ftDial = (ph) => void (location.href = "tel:" + ph);
function ftCall(name) {
  const u = tdyUserOf(name),
    ph = String((u && u.phone) || "").replace(/[^\d+]/g, "");
  if (ph) return void ftDial(ph);
  const T = u && "function" == typeof msgDirectWith ? msgDirectWith(u.id, !0) : null,
    k = T && (T.key || T.id);
  k && (save(), ftClose(!0), faOpenChat(k, u.name));
  toast(`No phone number is on file for ${tkFirst(name)}. This is your chat`);
}
// ---- the words people wrote, in the reader's language ----------------------------------------------------------------
// A task is written in its writer's language. A reader in another language sees the task, the instruction, the details,
// the sub tasks and the notes in their own, with the original one tap away. The translation is kept on the task
// (rec.tr[lang][the words as written]), so an edit is translated again and nothing stale is shown; it is made by the
// translator the chats use (field_es.js), so it needs the firm's app online.
const ftMyLang = () => {
  try {
    return esLangOf(esUser());
  } catch (e) {
    return "en";
  }
};
const ftLangOfName = (n) => {
  try {
    return esLangOf((n && tdyUserOf(n)) || null);
  } catch (e) {
    return "en";
  }
};
function ftTx(rec, text, by, U) {
  const s = String(text || "");
  if (!U || !s.trim() || ftLangOfName(by) === U.lang) return s;
  const got = ((rec.tr || {})[U.lang] || {})[s];
  if (got) return (U.has = !0), ftOrig ? s : got;
  U.miss.includes(s) || U.miss.push(s);
  return s;
}
async function ftTranslate(key, texts, to, quiet) {
  const f = "function" == typeof esTranslator ? esTranslator() : null,
    es = "es" === to,
    L = texts.slice(0, 24);
  if (!f) return quiet || toast(es ? "Para traducir hace falta la app de la empresa en línea" : "Translating needs the firm's app online (the AI door)"), !1;
  if (ftTrBusy.has(key) || !L.length) return !1;
  ftTrBusy.add(key);
  L.forEach((t) => ftTrTried.add(`${key}|${to}|${t}`));
  quiet || ftDraw();
  try {
    const outs = await Promise.all(L.map((t) => f(t, to))),
      R = tkResolve(key);
    if (R && R.rec) {
      const M = ((R.rec.tr = R.rec.tr || {})[to] = R.rec.tr[to] || {});
      L.forEach((t, i) => outs[i] && String(outs[i]).trim() && (M[t] = String(outs[i]).trim()));
      save();
    }
    return !0;
  } catch (e) {
    quiet || toast((es ? "No se pudo traducir: " : "Could not translate: ") + String(e.message || e).slice(0, 80));
    return !1;
  } finally {
    ftTrBusy.delete(key);
    ftKey === key && document.getElementById("ft-page") && ftDraw();
  }
}
// the line the chat writes when it makes a task from a message: From <who> in <chat>, <day>, <time>: "<the message>"
const FT_AUTO = /^From .+?, (\d{1,2}:\d\d(?: [AP]M)?): "([\s\S]*)"$/;
// what was said and when, for the line under the title: the original words show only once the title has been changed
function ftSaidAt(rec) {
  const hit = [rec.notes].concat((rec.thread || []).map((e) => e.text)).map((t) => FT_AUTO.exec(String(t || ""))).find(Boolean);
  return hit ? { time: hit[1], text: hit[2] } : null;
}
function ftAskOf(S) {
  const rec = S.rec,
    H = S.H,
    act = !!(H && /^(offered|accepted)$/.test(H.state || "")),
    auto = rec.source && rec.source.chat && FT_AUTO.test(String(rec.notes || ""));
  return (act && H.note) || (!auto && !rec.notesMoved && rec.notes) || "";
}
function ftThread(S, top, say) {
  say = say || ((t) => ftE(t));
  const rec = S.rec,
    out = [],
    shots = [];
  let saidTop = !1;
  // the note the chat wrote when it made the task repeats the message; the line under the title already says it
  const auto = rec.source && rec.source.chat && FT_AUTO.test(String(rec.notes || ""));
  rec.notes && !rec.notesMoved && !auto && String(rec.notes).trim() !== String(top || "").trim() && out.push(`<div class="ft-n"><span class="ft-nw" data-nocase>${ftE(tkFirst(rec.createdBy) || "Note")}</span><div class="ft-nt" data-nocase>${say(rec.notes, rec.createdBy)}</div></div>`);
  (rec.thread || []).forEach((e) => {
    const who = `${ftE(tkFirst(e.by) || "Someone")} · ${ftE(ftWhen(e.at))}`;
    if (e.text && FT_AUTO.test(e.text) && rec.source && rec.source.chat) return;
    // the instruction is already at the top of the page; the note that carried it is not said twice
    if (e.text && top && !saidTop && String(e.text).trim() === String(top).trim()) return void (saidTop = !0);
    if (e.text) out.push(`<div class="ft-n"><span class="ft-nw" data-nocase>${who}</span><div class="ft-nt" data-nocase>${/^Problem: /.test(e.text) ? ftE(e.text) : say(e.text, e.by)}</div></div>`);
    else if (e.img) shots.push(`<button type="button" class="ft-shot" data-ft-shot="${ftE(e.img)}" aria-label="Open Photo"><img src="${ftE(e.img)}" alt=""><span data-nocase>${who}</span></button>`);
    else if ("note" === e.ev && e.was) out.push(`<div class="ft-n was"><span class="ft-nw" data-nocase>${who}</span><div class="ft-nt" data-nocase>${ftE(e.was)}</div></div>`);
  });
  return { notes: out.join(""), shots: shots.join(""), n: shots.length };
}
// ---- sub tasks ------------------------------------------------------------------------------------------------------
// A sub task is a line of the task's checklist. Kept by the task's own person it is a light line: a name, a due time,
// who ticked it and when. Given to somebody else it is a task of its own (q.taskId), and the line reads that task.
function ftKid(q) {
  if (!q || !q.taskId) return null;
  const pid = q.taskPid || "",
    L = "action" === q.taskKind ? ((DB.projects || []).find((p) => p.id === pid) || {}).actions || [] : asFirmTasks(),
    rec = L.find((a) => a.id === q.taskId);
  return rec ? { rec: rec, key: `${q.taskKind}:${rec.id}:${pid}` } : null;
}
function ftSubInfo(q) {
  const K = ftKid(q);
  if (K) {
    const r = K.rec,
      H = r.handoff || null,
      wait = !!(H && "offered" === H.state),
      done = "done" === r.status;
    return { kid: K, done: done, who: wait ? H.to : r.assignee || "", wait: wait, seen: wait && H.toUid ? (r.seenAt || {})[H.toUid] || "" : "", due: r.due || "", time: r.dueTime || "", at: done ? q.at || "" : "", late: !done && ftLate({ due: r.due || "" }, r) };
  }
  return { kid: null, done: !!q.done, who: q.done ? q.by || "" : "", wait: !1, seen: "", due: q.due || "", time: q.dueTime || "", at: q.done ? q.at || "" : "", late: !q.done && ftLate({ due: q.due || "" }, { dueTime: q.dueTime || "" }) };
}
// the task a sub task is part of, from the sub task's own record
function ftParentOf(rec) {
  const so = rec && rec.source && rec.source.subOf;
  if (!so) return null;
  const pid = rec.source.subPid || "",
    kind = rec.source.subKind || "action",
    L = "action" === kind ? ((DB.projects || []).find((p) => p.id === pid) || {}).actions || [] : asFirmTasks(),
    par = L.find((a) => a.id === so);
  return par ? { rec: par, key: `${kind}:${par.id}:${pid}` } : null;
}
// give a sub task to a person: it becomes their task, tied to this one
function ftSubSend(S, i, to, note) {
  const q = (S.rec.checklist || [])[i];
  if (!q || q.taskId || !to) return null;
  const made = crCreateTask({ title: q.t, for: S.p ? `p:${S.p.id}` : "firm", assignee: to, due: q.due || S.x.due || "", priority: "", notes: note || "", source: { field: !0, subOf: S.rec.id, subKind: S.x.kind, subPid: S.x.projectId || "" } });
  if (!made || !made.rec) return null;
  const t = q.due ? q.dueTime || "" : S.rec.dueTime || "";
  t && (made.rec.dueTime = t);
  S.sched && tkAddLink(made.rec, { kind: "sched", id: S.sched.id });
  // the person holding one piece reads it without opening the task it is part of: where, what to bring, what to watch
  FT_FACTS.forEach((F) => "doneMeans" !== F.k && S.rec[F.k] && !made.rec[F.k] && (made.rec[F.k] = S.rec[F.k]));
  (made.rec.thread || []).forEach((e) => e.ev && (e.setup = !0));
  Object.assign(q, { taskId: made.rec.id, taskKind: made.kind || S.x.kind, taskPid: made.projectId || "" });
  tkLog(S.rec, { ev: "stepTo", t: q.t, to: to });
  try {
    audit("task", S.x.id, "sub-task", "", to, q.t);
  } catch (e) {}
  save();
  return made;
}
// a sub task that is its own task is finished from its own page, its To Do row or the desk: whichever door, the line on
// the task it is part of follows (tkToggle is the one door for done)
{
  const base = tkToggle;
  tkToggle = function (kind, id, pid) {
    const r = base.apply(this, arguments);
    try {
      const L = "action" === kind ? ((DB.projects || []).find((p) => p.id === pid) || {}).actions || [] : "firm" === kind ? asFirmTasks() : [],
        c = L.find((a) => a.id === id),
        P = c ? ftParentOf(c) : null,
        q = P ? (P.rec.checklist || []).find((y) => y.taskId === id) : null,
        done = !!c && "done" === c.status;
      q && !!q.done !== done && ((q.done = done), (q.by = tdyMe().name || ""), (q.at = appNowIso()), tkLog(P.rec, { ev: "step", t: q.t, done: done }));
    } catch (e) {}
    return r;
  };
}
// ---- where it stands ------------------------------------------------------------------------------------------------
// how long is left today, or how late it is: a number a person can act on, beside the due time
function ftLeft(x, rec, done) {
  if (done || !x.due) return null;
  const td = today();
  if (x.due > td) return null;
  if (x.due < td) {
    const n = Math.round((parse(td) - parse(x.due)) / 864e5);
    return { late: !0, say: 1 === n ? "Late by 1 day" : `Late by ${n} days` };
  }
  if (!rec.dueTime) return null;
  const mins = (hm) => 60 * +hm.slice(0, 2) + +hm.slice(3, 5),
    d = mins(rec.dueTime) - mins(ftNow()),
    a = Math.abs(d),
    n = a < 60 ? `${a} min` : `${Math.floor(a / 60)} h`;
  return d >= 0 ? { late: !1, say: `${n} left` } : { late: !0, say: `Late by ${n}` };
}
function ftStatus(S) {
  const rec = S.rec,
    own = S.owner || "",
    started = (rec.checklist || []).some((q) => ftSubInfo(q).done) || (rec.thread || []).some((e) => (e.img || (e.text && !FT_AUTO.test(e.text))) && e.by === own && !e.setup);
  return S.done
    ? { k: "ok", html: "Done" }
    : S.stuck
      ? { k: "bad", html: "Stuck" }
      : S.offeredToMe
        ? { k: "warn", html: "Waiting on You" }
        : S.waiting
          ? { k: "warn", html: `<span>Waiting on</span> <span data-nocase>${ftE(tkFirst(S.H.to))}</span>` }
          : started
            ? { k: "go", html: "In Progress" }
            : { k: "", html: "Not Started" };
}
// The form: a task being made, or one its maker (or a lead) chose to edit. Everything else reads.
const ftForm = (S) => !!((ftFresh || ftEdit) && S && S.canEdit);
const ftEvCount = (rec) => ((rec && rec.thread) || []).length + ((rec && rec.handoffs) || []).length;
// History: who did what to the task and when, newest first. It reads the two logs the platform keeps on a task (the
// hand-offs and the thread's events), so a change made at the desk shows here as one made on the phone does.
const FT_EDIT_EV = /^(title|due|dueTime|sched|needsPhoto|priority|stepAdd|stepRemove|stepTo|stepDue|owner|status|place|need|doneMeans|care|solved)$/;
const ftDueHtml = (d, t) => (d ? `<span${ftDaySay(d) !== fmtL(d) ? "" : " data-nocase"}>${ftE(ftDaySay(d) !== fmtL(d) ? ftDaySay(d) : fmt(d))}</span>${t ? `<span data-nocase>, ${ftE(ftClock(d, t))}</span>` : ""}` : "");
const ftDueSay = (d, t) => (d ? `${fmt(d)}${t ? ", " + ftClock(d, t) : ""}` : "");
function ftHistory(S) {
  const rec = S.rec,
    L = [],
    nm = (n) => `<span data-nocase>${ftE(tkFirst(n) || "Someone")}</span>`,
    when = (at) => (String(at || "").length > 15 ? ftWhen(at) : at ? fmt(String(at).slice(0, 10)) : ""),
    add = (at, by, say, o) => {
      const O = o || {},
        d = O.detail ? `<span data-nocase>${ftE(O.detail)}</span>` : "",
        w = O.was ? `${d ? `<span data-nocase> · </span>` : ""}<span>was</span> <span data-nocase>${ftE(O.was)}</span>` : "";
      L.push({
        at: String(at || ""),
        by: by || "",
        edit: !!O.edit,
        ti: null == O.ti ? -1 : O.ti,
        n: L.length,
        html: `<li class="ft-hl"><span class="ft-hm">${by ? nm(by) + " " : ""}<span>${say}</span>${O.to ? ` ${nm(O.to)}` : ""}${O.what ? ` <span data-nocase>${ftE(O.what)}</span>` : ""}${O.lab ? ` <span>${ftE(O.lab)}</span>` : ""}</span><span class="ft-ht" data-nocase>${ftE(when(at))}</span>${d || w ? `<span class="ft-hd">${d}${w}</span>` : ""}</li>`,
      });
    };
  rec.createdBy && add(rec.createdAt || "", rec.createdBy, "made this task");
  (rec.handoffs || []).forEach((h) => {
    const by = h.by || h.from || "";
    "offered" === h.ev
      ? add(h.at, by, "sent it to", { to: h.to, detail: h.note })
      : "accepted" === h.ev
        ? add(h.at, by, "accepted it")
        : "declined" === h.ev
          ? add(h.at, by, "could not do it", { detail: h.reason })
          : "reminded" === h.ev
            ? add(h.at, by, "reminded", { to: h.to })
            : "taken back" === h.ev
              ? add(h.at, by, "took it back")
              : "closed" === h.ev || add(h.at, by, "", { what: h.ev });
  });
  let fin = !1;
  (rec.thread || []).forEach((e, i) => {
    if (!e.ev || e.setup) return;
    const o = { edit: FT_EDIT_EV.test(e.ev), ti: i },
      A = (say, x) => add(e.at, e.by, say, Object.assign(o, x || {})),
      // a value the desk logged as it stores it: a day reads as a day
      str = (v) => ("string" == typeof v ? (/^\d{4}-\d\d-\d\d$/.test(v) ? fmt(v) : v) : "");
    switch (e.ev) {
      case "due":
        return A(e.to ? (e.from ? "changed the due date" : "set the due date") : "removed the due date", { detail: ftDueSay(e.to, e.toTime), was: ftDueSay(e.from, e.fromTime) });
      case "dueTime":
        return A(e.to ? "changed the due time" : "removed the due time", { detail: e.to ? ftClock(e.day || today(), e.to) : "", was: e.from ? ftClock(e.day || today(), e.from) : "" });
      case "title":
        return A("renamed it", { detail: e.to, was: e.from });
      case "sched":
        return A(e.to ? "put it on the schedule under" : "took it off the schedule", { detail: e.to, was: e.from });
      case "needsPhoto":
        return A(e.to ? "asked for a photo" : "no longer asks for a photo");
      case "priority":
        return A("high" === e.to ? "marked it urgent" : "high" === e.from ? "removed urgent" : "changed the priority", "high" === e.to || "high" === e.from ? {} : { detail: str(e.to), was: str(e.from) });
      case "stepAdd":
        return A("added a sub task", { detail: e.t });
      case "stepRemove":
        return A("removed a sub task", { detail: e.t });
      case "stepTo":
        return A("gave a sub task to", { to: e.to, detail: e.t });
      case "stepDue":
        return A(e.to ? "set a sub task's due date" : "removed a sub task's due date", { detail: `${e.t}${e.to ? `: ${ftDueSay(e.to, e.toTime)}` : ""}`, was: ftDueSay(e.from, e.fromTime) });
      case "step":
        return A(e.done ? "finished a sub task" : "reopened a sub task", { detail: e.t });
      case "owner":
        return A("gave it to", { to: e.to, was: str(e.from) });
      case "place":
      case "need":
      case "doneMeans":
      case "care":
        return A(e.to ? (e.from ? "changed" : "added") : "removed", { lab: (FT_FACTS.find((F) => F.k === e.ev) || {}).label, detail: e.to, was: e.from });
      case "solved":
        return A("solved the problem", { detail: e.why });
      case "done":
        return (fin = !0), A("finished it");
      case "note":
      case "file":
      case "link":
        return;
      default:
        // a field the desk changed that this page has no words for: say which, with the old and the new
        return str(e.to) || str(e.from) ? A("changed", { what: String(e.ev).replace(/([a-z])([A-Z])/g, "$1 $2").toLowerCase(), detail: str(e.to), was: str(e.from) }) : void 0;
    }
  });
  S.done && !fin && add(rec.completedAt || "", "", "Finished");
  return L.sort((a, b) => a.at.localeCompare(b.at) || a.n - b.n).reverse();
}
// What somebody else changed since this person last had the task open: said at the top, once
function ftChanged(S, HL) {
  const M = S.rec.sawEdit || {};
  if (!(S.me.id in M)) return [];
  const at = (S.rec.thread || []).findIndex((e) => e.id === M[S.me.id]);
  return HL.filter((l) => l.edit && l.by && l.by !== S.me.name && l.ti > at);
}
function ftSheetHtml(S) {
  const x = S.x,
    rec = S.rec,
    td = today(),
    head = (t) => `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">${t}</div>`;
  if ("due" === ftSheet) {
    const H = ftHours(S.p),
      sq = ftDueSub >= 0 ? (rec.checklist || [])[ftDueSub] || {} : null,
      cur = sq ? { due: sq.due || "", time: sq.dueTime || "" } : { due: x.due || "", time: rec.dueTime || "" },
      day = ftDay || cur.due || td,
      now = ftNow(),
      days = [
        ["Today", td],
        ["Tomorrow", iso(addDays(parse(td), 1))],
        // next week is its first working day: the Monday, or the Tuesday when the Monday is a holiday
        ["Next Week", addWork(iso(addDays(parse(td), ((7 - parse(td).getDay()) % 7) || 7)), 1)],
      ],
      times = [
        ["First Thing", H.start],
        ["Before Lunch", "12:00"],
        ["End of Day", H.end],
        ["Any Time", ""],
      ];
    return `${head("Due")}${sq ? `<div class="ft-subn" data-nocase>${ftE(sq.t || "")}</div>` : ""}<div class="ft-gh">Day</div><div class="ft-chips" role="radiogroup" aria-label="Day">${days.map(([n, d]) => `<button type="button" class="ft-chip${day === d ? " on" : ""}" role="radio" aria-checked="${day === d}" data-ft-day="${d}"><b>${n}</b><span data-nocase>${ftE(fmt(d))}</span></button>`).join("")}</div>
<div class="ft-gh">Time</div><div class="ft-chips four">${times.map(([n, t]) => `<button type="button" class="ft-chip${cur.due === day && cur.time === t && cur.due ? " on" : ""}" data-ft-time="${t}"${t && day === td && t < now ? " disabled" : ""}><b>${n}</b>${t ? `<span data-nocase>${ftE(ftClock(day, t))}</span>` : ""}</button>`).join("")}</div>
<div class="ft-f2"><label class="ft-f"><span class="ft-fl">Other Day</span><input type="date" id="ft-due-day" value="${ftE(day)}" min="${td}"></label><label class="ft-f"><span class="ft-fl">Other Time</span><input type="time" id="ft-due-time" value="${ftE(cur.due === day ? cur.time : "")}" step="300"></label></div>
<button type="button" class="ft-primary" data-ft-dueset>Set Due Date</button>${cur.due ? `<button type="button" class="ft-quiet" data-ft-due="">No Due Date</button>` : ""}`;
  }
  if ("who" === ftSheet) {
    const P = tkPeopleFor(S.R),
      names = P.map((u) => u.name),
      on = "function" == typeof tkCrewOnJob && S.p ? tkCrewOnJob(S.p.id) : new Set(),
      field = (u) => /^(foreman|crew|driver|lead|plumber|electrician|asst_foreman)$/.test(u.role || ""),
      pick = ftSub >= 0 ? ftSubTo : ftTo,
      one = (u) => `<button type="button" class="ft-p${pick === u.name ? " on" : ""}" role="radio" aria-checked="${pick === u.name}" data-ft-who="${ftE(u.name)}"><span class="ft-av" aria-hidden="true" data-nocase>${ftE(ftIni(u.name, names))}</span><span class="ft-pn" data-nocase>${ftE(u.name)}</span><span class="ft-pr">${ftE(TK_ROLE_SAY[u.role] || "")}</span><span class="ft-dot" aria-hidden="true"></span></button>`,
      grp = (t, L) => (L.length ? `<div class="ft-gh">${t}</div><div class="ft-people">${L.map(one).join("")}</div>` : ""),
      A = P.filter((u) => on.has(u.id)),
      B = P.filter((u) => !on.has(u.id) && field(u)),
      C = P.filter((u) => !on.has(u.id) && !field(u));
    return `${head("Assign To")}<div class="ft-sc" role="radiogroup" aria-label="Assign To">${grp("On This Job", A)}${grp("Field", B)}${grp("Office", C)}</div>`;
  }
  if ("sched" === ftSheet) {
    const L = "function" == typeof fpNtPhases ? fpNtPhases(S.p, S.sched ? S.sched.id : "") : (S.p.tasks || []).filter((s) => "done" !== s.status),
      cur = S.sched ? S.sched.id : "",
      sug = cur ? "" : ftSchedGuess(S.p, x.title, x.due) || (x.due && "function" == typeof fpSuggest ? fpSuggest(S.p, x.due, S.me, "") : ""),
      row = (id, name, sub, tag) => `<button type="button" class="ft-p two${cur === id ? " on" : ""}" role="radio" aria-checked="${cur === id}" data-ft-sched="${ftE(id)}"><span class="ft-p2"><span class="ft-pn"${id ? " data-nocase" : ""}>${name}</span>${sub ? `<span class="ft-pr" data-nocase>${sub}</span>` : ""}</span>${tag ? `<span class="ft-tag">Suggested</span>` : ""}<span class="ft-dot" aria-hidden="true"></span></button>`,
      one = (s) => row(s.id, ftE(s.name), `${ftE(fmt(s.start))} to ${ftE(fmt(s.end || s.start))}`, s.id === sug),
      live = L.filter((s) => !s.start || s.start <= td).sort((a, b) => (a.id === sug ? -1 : b.id === sug ? 1 : 0)),
      later = L.filter((s) => s.start && s.start > td);
    return `${head("Schedule")}<div class="ft-sc" role="radiogroup" aria-label="Schedule">${live.length ? `<div class="ft-gh">Under Way</div><div class="ft-people">${live.map(one).join("")}</div>` : ""}${later.length ? `<div class="ft-gh">Later</div><div class="ft-people">${later.map(one).join("")}</div>` : ""}<div class="ft-people">${row("", "Not on the Schedule", "", !1)}</div></div>`;
  }
  if ("sub" === ftSheet) {
    const q = (rec.checklist || [])[ftSub];
    if (!q) return "";
    const I = ftSubInfo(q),
      may = S.canEdit && !S.done && !I.done && !I.kid,
      P = may ? tkPeopleFor(S.R) : [],
      on = may && "function" == typeof tkCrewOnJob && S.p ? tkCrewOnJob(S.p.id) : new Set(),
      own = S.waiting ? S.H.to : S.owner,
      crew = P.filter((u) => on.has(u.id) && u.name !== own).slice(0, 4),
      names = crew.map((u) => u.name).concat(own ? [own] : [], ftSubTo ? [ftSubTo] : []),
      face = (name, label, sel) => `<button type="button" class="ft-face${sel ? " on" : ""}" role="radio" aria-checked="${!!sel}" data-ft-subface="${ftE(name)}"><span class="ft-av" aria-hidden="true" data-nocase>${ftE(ftIni(name || own || "?", names))}</span><span data-nocase>${ftE(label)}</span></button>`,
      dueSay = I.due ? ftDueHtml(I.due, I.time) : "No Due Date",
      state = I.done
        ? `<span class="ft-chipst ok">${ftSvg("check", 14, 2.4)}<span>Done</span></span>${I.who || I.at ? `<span class="ft-subw" data-nocase>${ftE([tkFirst(I.who), ftWhen(I.at)].filter(Boolean).join(" · "))}</span>` : ""}`
        : I.wait
          ? `<span class="ft-chipst warn"><span>Waiting on</span> <span data-nocase>${ftE(tkFirst(I.who))}</span></span><span class="ft-subw">${I.seen ? `<span>Seen</span> <span data-nocase>${ftE(ftWhen(I.seen))}</span>` : "Not seen yet"}</span>`
          : `<span class="ft-chipst">Not Done</span>${I.late ? `<span class="ft-late">Late</span>` : ""}`;
    return `${head("Sub Task")}<div class="ft-subn" data-nocase>${ftE(q.t)}</div><div class="ft-substate">${state}</div>
<div class="ft-card">${
      may
        ? `${ftRow("person", "Assigned To", ftE(tkFirst(ftSubTo || own) || "Nobody Yet"), "", { data: !0, sub: ftSubTo ? `<span class="ft-wait">Not sent yet</span>` : "" })}<div class="ft-faces" role="radiogroup" aria-label="Assigned To">${face("", tkFirst(own) || "Me", !ftSubTo)}${crew.map((u) => face(u.name, tkFirst(u.name), ftSubTo === u.name)).join("")}${ftSubTo && !crew.some((u) => u.name === ftSubTo) ? face(ftSubTo, tkFirst(ftSubTo), !0) : ""}<button type="button" class="ft-face" data-ft-subwho><span class="ft-av" aria-hidden="true">${ftSvg("more", 18)}</span><span>More</span></button></div>${ftSubTo ? `<input class="ft-in ft-whonote" id="ft-sub-note" placeholder="Add a note" aria-label="Add a note" value="${ftE((document.getElementById("ft-sub-note") || {}).value || "")}">` : ""}`
        : ftRow("person", "Assigned To", ftE(tkFirst(I.who || own) || "Nobody Yet"), "", { data: !0 })
    }${ftRow("day", "Due", dueSay, may ? "data-ft-subdue" : "", { empty: !I.due })}</div>
${I.kid ? `<button type="button" class="ft-primary" data-ft-kid="${ftE(I.kid.key)}">Open Sub Task</button>` : ftSubTo ? `<button type="button" class="ft-primary" data-ft-subsend>Send to <span data-nocase>${ftE(tkFirst(ftSubTo))}</span></button>` : ""}${S.canEdit && !S.done && !I.kid ? `<button type="button" class="ft-quiet bad" data-ft-stepx="${ftSub}">Remove Sub Task</button>` : ""}`;
  }
  if ("hist" === ftSheet) {
    const HL = ftHistory(S),
      src = tkSourceOf(S.R),
      said = ftSaidAt(rec),
      code = rec.code || x.code || "",
      par = ftParentOf(rec),
      camFrom = src && !par ? (S.p ? String(src.label).replace(` in ${shortName(S.p)}`, "") : String(src.label)) : "",
      showFrom = camFrom && !(S.p && [shortName(S.p), S.p.name].includes(camFrom));
    return `${head("History")}<div class="ft-sc">${code || showFrom ? `<div class="ft-card">${code ? ftRow("link", "Task", ftE(code), "", { data: !0 }) : ""}${showFrom ? ftRow("chat", "Came From", `${ftE(camFrom)}${said ? ` · ${ftE(said.time)}` : ""}`, "data-ft-src", { data: !0, wrap: !0 }) : ""}</div>` : ""}${said && said.text && said.text.trim() !== String(x.title || "").trim() ? `<div class="ft-quote" data-nocase>${ftE(said.text)}</div>` : ""}<ul class="ft-hist">${HL.map((l) => l.html).join("")}</ul></div>`;
  }
  if ("more" === ftSheet) {
    const mine = S.rec.createdBy === S.me.name;
    return `${head("More")}<div class="ft-people">${
      ftFresh && mine && !S.done ? `<button type="button" class="ft-p bad" data-ft-del><span class="ft-ri">${ftSvg("trash", 20)}</span><span class="ft-pn">Delete Task</span></button>` : ""
    }</div>`;
  }
  // "Can't Do It" on a task being offered and "Problem" on one under way ask the same thing the same way: what stops
  // the work, from the platform's own list, big enough for a glove, with room for a few words
  if ("decline" === ftSheet || "problem" === ftSheet) {
    const why = "undefined" != typeof TKR_BLOCK_WHY ? TKR_BLOCK_WHY : ["Other"],
      note = (document.getElementById("ft-why") || {}).value || "",
      to = "problem" === ftSheet ? tkFirst(S.giver) : "";
    return `${head("problem" === ftSheet ? "Problem" : "Can't Do It")}<div class="ft-people" role="radiogroup" aria-label="What stops the work">${why.map((w) => `<button type="button" class="ft-p${ftPick === w ? " on" : ""}" role="radio" aria-checked="${ftPick === w}" data-ft-why="${ftE(w)}"><span class="ft-pn">${ftE(w)}</span><span class="ft-dot" aria-hidden="true"></span></button>`).join("")}</div>
<input class="ft-in" id="ft-why" placeholder="Add a note" aria-label="Add a note" value="${ftE(note)}">
<button type="button" class="ft-primary" data-ft-${"problem" === ftSheet ? "problemset" : "declineset"}${ftPick ? "" : " disabled"}>${to ? `Send to <span data-nocase>${ftE(to)}</span>` : "Send"}</button>`;
  }
  // Mark Done with steps still open asks once
  if ("open" === ftSheet) {
    const n = (rec.checklist || []).filter((q) => !ftSubInfo(q).done).length;
    return `${head(`<span data-nocase>${n}</span> ${1 === n ? "Sub Task Open" : "Sub Tasks Open"}`)}<div class="ft-people">${(rec.checklist || []).filter((q) => !ftSubInfo(q).done).map((q) => `<div class="ft-p ro"><span class="ft-box"></span><span class="ft-pn wrap" data-nocase>${ftE(q.t)}</span></div>`).join("")}</div>
<div class="ft-two"><button type="button" class="ft-second" data-ft-scrimx>Go Back</button><button type="button" class="ft-primary" data-ft-finish>Finish Anyway</button></div>`;
  }
  if ("shot" === ftSheet) return `<img class="ft-big" src="${ftE(ftPick)}" alt="Photo on the task">`;
  return "";
}
function ftDraw() {
  const el = document.getElementById("ft-page");
  if (!el) return;
  const S = ftState();
  if (!S) return ftClose(!0);
  const sc = el.querySelector(".ft-body");
  sc && (ftScroll = sc.scrollTop);
  const x = S.x,
    rec = S.rec,
    H = S.H,
    me = S.me,
    src = tkSourceOf(S.R),
    steps = rec.checklist || [],
    SI = steps.map(ftSubInfo),
    nDone = SI.filter((I) => I.done).length,
    left = ftLeft(x, rec, S.done),
    form = ftForm(S),
    ask = form ? "" : ftAskOf(S),
    // the read page shows what people wrote in the reader's language; the form shows it as written
    U = form ? null : { lang: ftMyLang(), miss: [], has: !1 },
    holderName0 = S.waiting || S.offeredToMe ? (H || {}).to || "" : S.owner || "",
    tx = (t, by) => ftE(ftTx(rec, t, by || rec.createdBy || "", U)),
    T = ftThread(S, ask, tx),
    iHold = S.offeredToMe || (!S.waiting && S.mineNow),
    solver = !form && !!S.stuck && !iHold && !S.waiting && (S.stuck.to === me.name || S.lead),
    // somebody else is doing it: the giver may close it for them, but that is not the giver's next step
    theirs = !form && !iHold && !S.waiting && !S.done && !solver && !!holderName0 && holderName0 !== me.name,
    said = ftSaidAt(rec),
    code = rec.code || x.code || "",
    late = !S.done && ftLate(x, rec),
    dayWord = x.due && ftDaySay(x.due) !== fmtL(x.due),
    dueSay = x.due ? `<span${dayWord ? "" : " data-nocase"}>${ftE(ftDaySay(x.due))}</span>${rec.dueTime ? `<span data-nocase>, ${ftE(ftClock(x.due, rec.dueTime))}</span>` : ""}` : "No Due Date",
    lateTag = late ? `<span class="ft-late">Late</span>` : "",
    photoOn = tkNeedsPhoto(x, rec),
    needShot = !!(S.proofNeed && "photos" === S.proofNeed.kind && !S.proofMet),
    wantShot = tkNeedsPhoto(x, rec) || !!(S.proofNeed && "photos" === S.proofNeed.kind),
    HL = form ? [] : ftHistory(S),
    chg = form ? [] : ftChanged(S, HL),
    toFirst = tkFirst(ftTo || (S.waiting ? H.to : "")),
    // the form has one button: send it, or keep it. The read page has the task's next step.
    primary = form
      ? ftTo
        ? `Send to <span data-nocase>${ftE(toFirst)}</span>`
        : ftFresh
          ? "Save Task"
          : "Save Changes"
      : S.offeredToMe
        ? "Got It"
        : S.done
          ? ""
          : solver
            ? "Problem Solved"
            : S.waiting
            ? H.nudgedAt
              ? "Reminded"
              : `Remind <span data-nocase>${ftE(toFirst)}</span>`
            : theirs
              ? "Mark Done"
              : needShot
                ? "Add Photo and Finish"
              : ftE(S.next ? S.next.label : "Mark Done"),
    second = form ? "" : S.offeredToMe ? `<button type="button" class="ft-second" data-ft-open="decline">Can't Do It</button>` : S.waiting ? `<button type="button" class="ft-second" data-ft-reassign>Reassign</button>` : solver ? "" : S.doer && !S.done ? `<button type="button" class="ft-second" data-ft-open="problem">Problem</button>` : "",
    cam = S.done || S.offeredToMe || S.waiting || solver || theirs || (form && !ftFresh) ? "" : `<button type="button" class="ft-ib ring" data-ft-cam aria-label="Add a Photo">${ftSvg("photo", 24)}</button>`,
    stuckWhy = S.stuck ? `${S.stuck.key ? `<span>${ftE(S.stuck.key)}</span>` : ""}${S.stuck.note || !S.stuck.key ? `<span data-nocase>${S.stuck.key ? ": " : ""}${tx(S.stuck.key ? S.stuck.note : S.stuck.why, S.stuck.by)}</span>` : ""}` : "",
    stuck = S.stuck
      ? `<div class="ft-banner bad ft-stuck">${ftSvg("flag", 18)}<span class="ft-stk"><span class="ft-stk1">${S.stuck.by && S.stuck.by !== me.name ? `<span data-nocase>${ftE(tkFirst(S.stuck.by))}</span> <span>is stuck</span>` : `<span>Problem</span>`}<span data-nocase>: </span>${stuckWhy}</span><span class="ft-stk2">${S.stuck.at ? `<span class="ft-bit"><span>Since</span> <span data-nocase>${ftE(ftWhen(S.stuck.at))}</span></span>` : ""}<span class="ft-bit">${S.stuck.to === me.name ? `<span>Waiting on you</span>` : `<span data-nocase>${ftE(tkFirst(S.stuck.to))}</span> <span>has it</span>`}</span></span></span></div>`
      : "",
    // is this piece due after the task it is part of
    after = (I) => !!(I.due && x.due && !I.done && `${I.due}T${I.time || "00:00"}` > `${x.due}T${rec.dueTime || "23:59"}`),
    holderName = holderName0,
    // a sub task: the box ticks it, its words open what there is to know about it (who, when, where it stands)
    subLine = (I) => {
      const bits = [],
        st = [],
        row = (L) => (L.length ? `<span class="ft-stg">${L.map((b) => `<span class="ft-bit">${b}</span>`).join("")}</span>` : "");
      I.kid && bits.push(`<span class="ft-kidw"><span class="ft-av xs" aria-hidden="true" data-nocase>${ftE(ftIni(I.who))}</span><span data-nocase>${ftE(tkFirst(I.who))}</span></span>`);
      const fin = [I.kid ? "" : tkFirst(I.who), ftWhen(I.at)].filter(Boolean).join(" · ");
      // a line nobody was given is the task's own person's: say the name, so no piece reads as nobody's
      !form && !I.kid && !I.done && bits.push(holderName ? `<span data-nocase>${ftE(tkFirst(holderName))}</span>` : `<span>Nobody Yet</span>`);
      I.done ? fin && bits.push(`<span data-nocase>${ftE(fin)}</span>`) : I.due && bits.push(`<span${I.late ? ' class="bad"' : ""}>${ftDueHtml(I.due, I.time)}</span>`);
      !I.done && I.wait && st.push(I.seen ? `<span class="warn">Not accepted yet</span>` : `<span class="warn">Not seen yet</span>`);
      !I.done && I.late && st.push(`<span class="bad">Late</span>`);
      !form && !I.late && after(I) && st.push(`<span class="warn">After the task is due</span>`);
      return row(bits) + row(st).replace('class="ft-stg"', 'class="ft-stg st"');
    },
    stepsHtml = (edit) =>
      steps
        .map((q, i) => {
          const I = SI[i],
            line = subLine(I),
            lock = S.done || S.offeredToMe;
          return `<div class="ft-step${I.done ? " on" : ""}"><button type="button" class="ft-tick" ${I.kid ? `data-ft-sub="${i}"` : `data-ft-step="${i}"`} role="checkbox" aria-checked="${I.done}" aria-label="${ftE(q.t)}"${lock && !I.kid ? " disabled" : ""}><span class="ft-box">${I.done ? ftSvg("check", 16, 2.4) : ""}</span></button><button type="button" class="ft-stb" data-ft-sub="${i}"><span class="ft-stt" data-nocase>${form ? ftE(q.t) : tx(q.t, q.by)}</span>${line ? `<span class="ft-sti">${line}</span>` : ""}</button>${edit && !I.done && !I.kid ? `<button type="button" class="ft-ib sm" data-ft-stepx="${i}" aria-label="Remove Sub Task">${ftSvg("x", 16)}</button>` : `<span class="ft-rc" aria-hidden="true">${ftSvg("chev", 16)}</span>`}</div>`;
        })
        .join(""),
    bar2 = steps.length ? `<div class="ft-prog" aria-hidden="true"><i style="width:${Math.round((100 * nDone) / steps.length)}%"></i></div>` : "",
    notes = `${T.shots ? `<div class="ft-shots">${T.shots}</div>` : ""}${T.notes ? `<div class="ft-notes">${T.notes}</div>` : ""}${needShot && form ? `<div class="ft-need">${ftSvg("photo", 16)}<span>Add a photo to finish</span></div>` : ""}${S.offeredToMe ? "" : `<div class="ft-comp"><input class="ft-compin" id="ft-note" placeholder="Add a note" aria-label="Add a note" enterkeyhint="send"><button type="button" class="ft-ib fill" data-ft-noteadd aria-label="Add the Note">${ftSvg("send", 20)}</button></div>`}`;
  let body;
  if (!form) {
    // A task that exists, read. The order is what a PM and a foreman said their eye wants (Alan, 12-18): where it
    // stands; what and where; the instruction; the other person and whether they know; when, and what waits on it;
    // what you need, what done looks like, what to watch; the pieces; the notes. History is one tap away.
    const St = ftStatus(S),
      es = "es" === U.lang,
      act = !!(H && /^(offered|accepted)$/.test(H.state || "")),
      from = act ? H.by || H.from || "" : rec.createdBy || "",
      hU = holderName ? tdyUserOf(holderName) : null,
      par = ftParentOf(rec),
      seen = hU ? (rec.seenAt || {})[hU.id] || "" : "",
      fin = S.done ? (rec.thread || []).filter((e) => "done" === e.ev).pop() : null,
      // the one other person on this task, from where the reader stands
      other = iHold ? (from && from !== me.name ? from : "") : holderName && holderName !== me.name ? holderName : "",
      bit = (label, at, cls) => `<span${cls ? ` class="${cls}"` : ""}><span>${label}</span> <span data-nocase>${ftE(ftWhen(at))}</span></span>`,
      bits = (
        S.done
          ? [fin || rec.completedAt ? `<span><span>Finished</span> <span data-nocase>${ftE(fin ? ftWhen(fin.at) : fmt(rec.completedAt))}</span></span>` : ""]
          : iHold
            ? [other && act && H.at ? bit("Sent", H.at) : ""]
            : H && "offered" === H.state
              ? [seen ? bit("Seen", seen) : `<span class="warn">Not seen yet</span>`, H.nudgedAt ? bit("Reminded", H.nudgedAt) : ""]
              : H && "accepted" === H.state && H.decidedAt
                ? [bit("Accepted", H.decidedAt)]
                : []
      ).concat(!iHold && from && from !== me.name && from !== holderName ? [`<span><span>From</span> <span data-nocase>${ftE(tkFirst(from))}</span></span>`] : []),
      toSay = bits.filter(Boolean).map((b) => `<span class="ft-bit">${b}</span>`).join(""),
      whoName = iHold ? (other ? `<span class="ft-w2l">From</span> <span class="ft-w2n" data-nocase>${ftE(tkFirst(other))}</span>` : "") : `<span class="ft-w2n"${holderName ? " data-nocase" : ""}>${ftE(tkFirst(holderName) || "Nobody Yet")}</span>`,
      who =
        whoName || toSay
          ? `<div class="ft-who2"><div class="ft-w2t">${whoName}${toSay ? `<span class="ft-w2s">${toSay}</span>` : ""}</div>${other ? `<div class="ft-w2b"><button type="button" class="ft-pillb" data-ft-call="${ftE(other)}">${ftSvg("phone", 18)}<span>Call</span></button><button type="button" class="ft-pillb" data-ft-msg="${ftE(other)}">${ftSvg("chat", 18)}<span>Message</span></button></div>` : ""}</div>`
          : "",
      holds = ftHolds(S),
      fact = (F, by) => (rec[F.k] ? `<div class="ft-fact ro"><span class="ft-ri">${ftSvg(F.ic, 20)}</span><span class="ft-fc"><span class="ft-fl2">${F.label}</span><span class="ft-fv" data-nocase>${tx(rec[F.k], by)}</span></span></div>` : ""),
      FX = (k) => FT_FACTS.find((F) => F.k === k),
      photoRow = wantShot && !S.done ? ftRow("photo", "Photo", T.n ? `<span data-nocase>${T.n}</span> <span>${1 === T.n ? "photo" : "photos"}</span>` : iHold && !S.offeredToMe ? `<span class="warn">None yet</span>` : `<span>Required</span>`, "") : "",
      camFrom = src && !par ? (S.p ? String(src.label).replace(` in ${shortName(S.p)}`, "") : String(src.label)) : "",
      lateSub = steps.filter((q, i) => !SI[i].late && after(SI[i])).length,
      trBtn = () =>
        U.has
          ? `<button type="button" class="ft-trb" data-ft-orig data-nocase>${ftOrig ? (es ? "Ver Traducción" : "See Translation") : es ? "Traducido · Ver Original" : "Translated · See Original"}</button>`
          : U.miss.length
            ? ftTrBusy.has(ftKey)
              ? `<span class="ft-trb" data-nocase>${es ? "Traduciendo…" : "Translating…"}</span>`
              : `<button type="button" class="ft-trb" data-ft-translate data-nocase>${es ? "Traducir" : "Translate"}</button>`
            : "";
    body = `<div class="ft-chipsrow"><span class="ft-chipst ${St.k}">${"ok" === St.k ? ftSvg("check", 14, 2.4) : ""}<span>${St.html}</span></span>${late ? `<span class="ft-chipst bad">Late</span>` : ""}${"high" === rec.priority && !S.done ? `<span class="ft-chipst ink">${ftSvg("flag", 13)}<span>Urgent</span></span>` : ""}</div>
  ${stuck}
  ${chg.length ? `<div class="ft-banner ft-changed"><span class="ft-chgh">${ftSvg("pen", 16)}<span>Changed since you last looked</span></span><ul class="ft-hist ft-hin">${chg.slice(0, 3).map((l) => l.html).join("")}</ul></div>` : ""}
  <div class="ft-title ro" data-nocase>${tx(x.title || "")}</div>
  ${rec.place || S.p ? `<div class="ft-where">${ftSvg("pin", 18)}<span>${rec.place ? `<span class="ft-wplace" data-nocase>${tx(rec.place)}</span>` : ""}${S.p ? `<span class="ft-wjob" data-nocase>${rec.place ? " · " : ""}${ftE(shortName(S.p))}</span>` : ""}</span></div>` : ""}
  ${par ? `<button type="button" class="ft-partof" data-ft-parent="${ftE(par.key)}">${ftSvg("link", 18)}<span class="ft-fc"><span class="ft-fl2">Part Of</span><span class="ft-fv" data-nocase>${ftE(ftTx(par.rec, par.rec.title || "", par.rec.createdBy || "", U))}</span>${par.rec.due ? `<span class="ft-pdue${ftLate({ due: par.rec.due }, par.rec) ? " bad" : ""}"><span>Due</span> ${ftDueHtml(par.rec.due, par.rec.dueTime || "")}</span>` : ""}</span><span class="ft-rc">${ftSvg("chev", 16)}</span></button>` : ""}
  ${ask ? `<div class="ft-say${iHold ? "" : " mine"}" data-nocase>${tx(ask, act ? H.by || H.from : rec.createdBy)}</div>` : ""}
  %%TR%%
  ${who}
  <div class="ft-card">
    ${ftRow("day", "Due", dueSay, "", { empty: !x.due, sub: left ? `<span class="${left.late ? "bad" : "warn"}">${ftE(left.say)}</span>` : "" })}
    ${holds ? ftRow("sched", "Holds Up", tx(holds.name, "\u00b7"), "", { data: !0, wrap: !0, sub: holds.start ? `<span><span>Starts</span> <span data-nocase>${ftE(fmt(holds.start))}</span></span>` : "" }) : !S.doer && S.sched ? ftRow("sched", "Schedule", ftE(S.sched.name), "", { data: !0, wrap: !0 }) : ""}
    ${rec.followWith ? ftRow("person", "Follow Up With", ftE(rec.followWith), "", { data: !0 }) : ""}
    ${fact(FX("need"))}${fact(FX("doneMeans"))}${photoRow}${fact(FX("care"))}
  </div>
  ${steps.length ? `<div class="ft-h"><span>Sub Tasks</span><span class="ft-hn" data-nocase>${nDone}/${steps.length}</span></div>${bar2}${lateSub ? `<div class="ft-subwarn">${ftSvg("warn", 16)}<span><span data-nocase>${lateSub}</span> <span>${1 === lateSub ? "sub task is due after this task" : "sub tasks are due after this task"}</span></span></div>` : ""}<div class="ft-card">${stepsHtml(!1)}</div>` : ""}
  ${T.shots || T.notes ? `<div class="ft-h"><span>Notes and Photos</span></div>` : ""}
  ${notes}
  ${HL.length ? `<button type="button" class="ft-histrow" data-ft-open="hist">${ftSvg("clock", 20)}<span class="ft-rl">History</span><span class="ft-hn" data-nocase>${HL.length}</span><span class="ft-rc">${ftSvg("chev", 16)}</span></button>` : ""}`;
    body = body.replace("%%TR%%", trBtn());
  } else {
    // making a task, or editing one: the form, in the order it is filled in
    const P = S.canHand ? tkPeopleFor(S.R) : [],
      on = S.canHand && "function" == typeof tkCrewOnJob && S.p ? tkCrewOnJob(S.p.id) : new Set(),
      crew = P.filter((u) => on.has(u.id) && u.id !== me.id).slice(0, 4),
      names = crew.map((u) => u.name).concat(ftTo ? [ftTo] : []),
      // one tap on a face picks who; it is not sent until the button says so. Nobody picked: it is the maker's.
      faces = S.canHand && S.mineNow ? `<div class="ft-faces" role="radiogroup" aria-label="Assigned To"><button type="button" class="ft-face${ftTo ? "" : " on"}" role="radio" aria-checked="${!ftTo}" data-ft-face=""><span class="ft-av" aria-hidden="true" data-nocase>${ftE(ftIni(me.name || "Me", names))}</span><span>Me</span></button>${crew.map((u) => `<button type="button" class="ft-face${ftTo === u.name ? " on" : ""}" role="radio" aria-checked="${ftTo === u.name}" data-ft-face="${ftE(u.name)}"><span class="ft-av" aria-hidden="true" data-nocase>${ftE(ftIni(u.name, names))}</span><span data-nocase>${ftE(tkFirst(u.name))}</span></button>`).join("")}${ftTo && !crew.some((u) => u.name === ftTo) ? `<button type="button" class="ft-face on" role="radio" aria-checked="true" data-ft-face="${ftE(ftTo)}"><span class="ft-av" aria-hidden="true" data-nocase>${ftE(ftIni(ftTo, names))}</span><span data-nocase>${ftE(tkFirst(ftTo))}</span></button>` : ""}<button type="button" class="ft-face" data-ft-open="who"><span class="ft-av" aria-hidden="true">${ftSvg("more", 18)}</span><span>More</span></button></div>` : "",
      whoVal = ftTo ? ftE(tkFirst(ftTo)) : S.waiting ? ftE(tkFirst(H.to)) : ftE(tkFirst(S.owner) || "Nobody Yet"),
      whoSub = ftTo ? `<span class="ft-wait">Not sent yet</span>` : S.waiting ? `<span class="ft-wait">${H.nudgedAt ? `<span>Reminded</span> <span data-nocase>${ftE(ftWhen(H.nudgedAt))}</span>` : "Not accepted yet"}</span>` : "";
    body = `${S.canEdit && "title" in rec ? `<div class="ft-tw"><textarea class="ft-title" id="ft-title" rows="1" aria-label="Task" data-nocase>${ftE(x.title || "")}</textarea><button type="button" class="ft-ib sm" data-ft-rename aria-label="Rename">${ftSvg("pen", 20)}</button></div>` : `<div class="ft-title ro" data-nocase>${ftE(x.title || "")}</div>`}
  ${src ? `<button type="button" class="ft-src" data-ft-src>${ftSvg("link", 16)}<span><span data-nocase>${ftE(S.p ? String(src.label).replace(` in ${shortName(S.p)}`, "") : src.label)}</span>${said ? `<span data-nocase> · ${ftE(said.time)}</span>` : ""}</span></button>` : ""}
  ${said && said.text && said.text.trim() !== String(x.title || "").trim() ? `<div class="ft-quote" data-nocase>${ftE(said.text)}</div>` : ""}
  ${stuck}
  <div class="ft-card">
    ${ftRow("person", "Assigned To", whoVal, S.canHand && !S.mineNow ? "data-ft-open=who" : "", { data: !0, sub: whoSub })}
    ${faces}
    ${ftTo ? `<input class="ft-in ft-whonote" id="ft-who-note" placeholder="Add a note" aria-label="Add a note" value="${ftE((document.getElementById("ft-who-note") || {}).value || "")}">` : ""}
    ${S.waiting && H.note ? `<div class="ft-sent" data-nocase>${ftE(H.note)}</div>` : ""}
    ${ftRow("day", "Due", dueSay + lateTag, S.canEdit ? "data-ft-open=due" : "", { empty: !x.due })}
    ${S.done ? "" : `${S.canEdit || "high" === rec.priority ? `<label class="ft-row ft-sw"><span class="ft-ri">${ftSvg("flag", 20)}</span><span class="ft-rl">Urgent</span><input type="checkbox" id="ft-urgent" ${"high" === rec.priority ? "checked" : ""}${S.canEdit ? "" : " disabled"}><span class="ft-tg" aria-hidden="true"></span></label>` : ""}<label class="ft-row ft-sw"><span class="ft-ri">${ftSvg("photo", 20)}</span><span class="ft-rl">Photo Required</span><input type="checkbox" id="ft-needphoto" ${photoOn ? "checked" : ""}${S.canEdit ? "" : " disabled"}><span class="ft-tg" aria-hidden="true"></span></label>`}
    ${rec.followWith ? ftRow("person", "Follow Up With", ftE(rec.followWith), "", { data: !0 }) : ""}
    ${S.p && (S.canSched || S.sched) ? ftRow("sched", "Schedule", S.sched ? ftE(S.sched.name) : "Not on the Schedule", S.canSched ? "data-ft-open=sched" : "", { data: !!S.sched, empty: !S.sched, wrap: !0 }) : ""}
  </div>
  ${
    S.canEdit
      ? `<div class="ft-h"><span>Details</span></div><div class="ft-card ft-facts">${FT_FACTS.map((F) => `<label class="ft-fact"><span class="ft-ri">${ftSvg(F.ic, 20)}</span><span class="ft-fc"><span class="ft-fl2">${F.label}</span><textarea class="ft-fin" rows="1" id="ft-f-${F.k}" data-ft-fact="${F.k}" placeholder="${F.ph}" aria-label="${F.label}" enterkeyhint="done" autocomplete="off" data-nocase>${ftE(rec[F.k] || "")}</textarea></span></label>${"place" === F.k && !rec.place && ftPlaces(S).length ? `<div class="ft-pchips">${ftPlaces(S).map((v) => `<button type="button" class="ft-pchip" data-ft-place="${ftE(v)}" data-nocase>${ftE(v)}</button>`).join("")}</div>` : ""}`).join("")}</div>`
      : ""
  }
  <div class="ft-h"><span>Sub Tasks</span>${steps.length ? `<span class="ft-hn" data-nocase>${nDone}/${steps.length}</span>` : ""}</div>
  <div class="ft-card">${stepsHtml(S.canEdit)}${S.done || !S.canEdit ? (steps.length ? "" : `<div class="ft-none">No sub tasks</div>`) : `<div class="ft-add"><span class="ft-ri">${ftSvg("plus", 20)}</span><input class="ft-addin" id="ft-step" placeholder="Add a sub task" aria-label="Add a sub task" enterkeyhint="done"></div>`}</div>
  <div class="ft-h"><span>Notes and Photos</span></div>
  ${notes}`;
  }
  el.setAttribute("aria-label", `${code ? code + " " : ""}${x.title || "Task"}`);
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-ft-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt">${form && !ftFresh ? `<span class="ft-mode">Edit Task</span>` : ""}${form ? `<span class="ft-job" data-nocase>${ftE(S.p ? shortName(S.p) : "")}</span>` : ""}</div>${
    !form && S.canEdit
      ? `<button type="button" class="ft-edit" data-ft-edit>${ftSvg("pen", 18)}<span>Edit</span></button>`
      : form && ftFresh && rec.createdBy === me.name
        ? `<button type="button" class="ft-ib" data-ft-more aria-label="More">${ftSvg("more", 24)}</button>`
        : `<span class="ft-ib" aria-hidden="true"></span>`
  }</div>
<div class="ft-body">
  ${body}
</div>
${primary ? `<div class="ft-bar">${second}${cam}<button type="button" class="${theirs ? "ft-second wide" : "ft-primary"}" ${solver ? "data-ft-solved" : "data-ft-go"}${!form && S.waiting && H.nudgedAt ? " disabled" : ""}>${primary}</button></div>` : ""}
${ftSheet ? `<div class="ft-scrim${"shot" === ftSheet ? " dark" : ""}" data-ft-scrim><div class="ft-sheet${"shot" === ftSheet ? " bare" : ""}" role="dialog">${ftSheetHtml(S)}</div></div>` : ""}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = ftScroll);
  const ta = el.querySelector("#ft-title");
  ta && ftGrow(ta);
  el.querySelectorAll(".ft-fin").forEach(ftGrow);
  // words not yet in the reader's language are fetched once, quietly, and the page redraws with them
  if (U && U.miss.length && !ftTrBusy.has(ftKey) && "function" == typeof esTranslator && esTranslator()) {
    const want = U.miss.filter((t) => !ftTrTried.has(`${ftKey}|${U.lang}|${t}`));
    want.length && ftTranslate(ftKey, want, U.lang, !0);
  }
  try {
    "function" == typeof esApply && esApply(el);
  } catch (e) {}
}
const ftGrow = (ta) => ((ta.style.height = "auto"), (ta.style.height = `${ta.scrollHeight}px`));
// What changes in front of the person (a date, a step, a note) is confirmed in one short line that does not cover the
// page and offers no Open, since the page it would open is the one they are on. What leaves the page (assigned, saved,
// deleted, done) toasts as everywhere, with the way back.
// The app adds an Open link to a toast raised soon after a record was made (the Recently Made rule); on this page that
// link opens the page the person is already on, so the short line is marked plain and the link is not shown.
let ftSaidT = 0,
  ftSaidI = 0;
const ftSaid = (msg) => {
  toast(msg, null, 1800);
  const t = document.getElementById("toast");
  if (!t) return;
  // the Recently Made rule makes this a toast with a link, and such a toast holds itself up for six seconds, over the
  // rows under it (a tap on a row only dismissed the line): a short line comes down when its time is up. The next
  // toast clears the mark, so only this line is taken down.
  const up = () => {
    t.setAttribute("data-plain", "1");
    clearTimeout(ftSaidT);
    ftSaidT = setTimeout(() => t.getAttribute("data-plain") && DOMTokenList.prototype.remove.call(t.classList, "on", "act", "toast-up"), 1900);
  };
  clearInterval(ftSaidI);
  if (t._msg === String(msg)) return void up();
  // A line that says something was saved is held back until the write has landed (trAfterWrite), and the toast clears
  // the mark when it finally shows it: "Saved in Structural" came up late with Open and stayed six seconds over the
  // form (tests/field_document_walk.py). The mark goes on when this line is the one showing, whenever that is.
  let n = 0;
  ftSaidI = setInterval(() => {
    if (t._msg === String(msg) && t.classList.contains("on")) return clearInterval(ftSaidI), void up();
    ++n > 60 && clearInterval(ftSaidI);
  }, 50);
};
function ftSaveTitle(ta) {
  const S = ftState(),
    v = String(ta.value || "").replace(/\s+/g, " ").trim();
  if (!S || !S.canEdit) return;
  if (!v) return (ta.value = S.x.title || ""), ftGrow(ta), void ftSaid("A task needs a name");
  if (v === (S.x.title || "")) return;
  const was = S.rec.title || "";
  S.rec.title = v;
  "firm" === S.x.kind && (S.rec.modifiedAt = today());
  tkLog(S.rec, { ev: "title", from: was, to: v });
  try {
    audit("task", S.x.id, "title", was, v, "");
  } catch (e) {}
  save();
  ftSaid("Task renamed");
}
function ftSetDue(day, time) {
  const S = ftState();
  if (!S || !S.canEdit) return;
  const rec = S.rec,
    wasT = rec.dueTime || "";
  time = day && /^\d\d:\d\d$/.test(String(time || "")) ? time : "";
  if (day && day < today()) return void ftSaid("That day has passed");
  if (day === today() && time && time < ftNow()) return void ftSaid("That time has passed");
  if (ftDueSub >= 0) {
    const q = (rec.checklist || [])[ftDueSub],
      wd = (q && q.due) || "",
      wt = (q && q.dueTime) || "";
    if (!q) return;
    if (day !== wd || time !== wt) {
      day ? ((q.due = day), time ? (q.dueTime = time) : delete q.dueTime) : (delete q.due, delete q.dueTime);
      tkLog(rec, { ev: "stepDue", t: q.t, from: wd, fromTime: wt, to: day, toTime: time });
    }
    (ftSheet = "sub"), (ftDueSub = -1), (ftDay = ""), save(), ftDraw();
    return void ftSaid(day ? `Due ${ftDaySay(day) === fmtL(day) ? fmtL(day) : ftDaySay(day).toLowerCase()}${time ? ` at ${ftClock(day, time)}` : ""}` : "No due date");
  }
  const wasD = S.x.due || "";
  if (day !== wasD) {
    if (!tkSetDue(S.R, day)) return;
    const last = (rec.thread || [])[(rec.thread || []).length - 1];
    last && "due" === last.ev && Object.assign(last, { fromTime: wasT, toTime: time });
  }
  if (time !== wasT) {
    (rec.dueTime = time), delete rec.rungAt;
    day === wasD && tkLog(rec, { ev: "dueTime", from: wasT, to: time, day: day });
    try {
      audit("task", S.x.id, "due-time", wasT, time, "");
    } catch (e) {}
  }
  day || delete rec.dueTime;
  (ftSheet = ""), (ftDay = ""), save(), ftDraw();
  ftSaid(day ? `Due ${ftDaySay(day) === fmtL(day) ? fmtL(day) : ftDaySay(day).toLowerCase()}${time ? ` at ${ftClock(day, time)}` : ""}` : "No due date");
}
function ftAddStep(inp) {
  const S = ftState(),
    v = String((inp && inp.value) || "").trim();
  if (!S || S.done || !v) return;
  (S.rec.checklist = S.rec.checklist || []).push({ t: v, done: !1, by: S.me.name || "", at: appNowIso() });
  tkLog(S.rec, { ev: "stepAdd", t: v });
  save(), ftDraw();
  // the box keeps the keyboard, so three steps are three lines and three taps of Enter
  const again = document.getElementById("ft-step");
  again && again.focus({ preventScroll: !0 });
}
function ftAddNote() {
  const S = ftState(),
    i = document.getElementById("ft-note"),
    v = String((i && i.value) || "").trim();
  if (!S) return;
  if (!v) return void ftSaid("Write the note first");
  tkLog(S.rec, { text: v });
  try {
    audit("task", S.x.id, "note", "", v.slice(0, 80), "");
  } catch (e) {}
  save(), ftDraw();
  ftSaid("Note added");
}
function ftDelete() {
  const S = ftState();
  if (!S || !ftFresh || S.rec.createdBy !== S.me.name) return;
  const L = "action" === S.x.kind ? (S.p && S.p.actions) || [] : asFirmTasks(),
    i = L.indexOf(S.rec),
    rec = S.rec,
    title = S.x.title;
  if (i < 0) return;
  L.splice(i, 1);
  // the message it was made from is free again
  try {
    const c = rec.source && rec.source.chat;
    if (c && c.key) {
      const T = msgThread(c.key, msgMe()),
        m = T && T.all().find((y) => y.taskId === rec.id);
      m && (delete m.taskId, delete m.taskKind, delete m.taskPid);
    }
    audit("task", rec.id, "deleted", title, "", "deleted by the person who had just made it");
  } catch (e) {}
  save(), ftClose(!0);
  toast(`Task deleted: ${tdWords(title, 8)}`, [{ label: "Undo", run: () => (L.splice(Math.min(i, L.length), 0, rec), save(), render(), ftOpen(`${S.x.kind}:${rec.id}:${S.x.projectId || ""}`)) }]);
}
document.addEventListener("click", (e) => {
  const el = document.getElementById("ft-page");
  if (!el || !el.contains(e.target)) return;
  const t = e.target,
    S = ftState();
  if (!S) return;
  let b;
  if (t.matches("[data-ft-scrim]")) return (ftSheet = ""), (ftSub = -1), (ftSubTo = ""), (ftDueSub = -1), void ftDraw();
  // Back from Edit is back to the task; what was changed is already kept
  if (t.closest("[data-ft-back]")) return ftEdit && !ftFresh ? ((ftEdit = !1), (ftTo = ""), void ftDraw()) : ftBackTo && tkResolve(ftBackTo) ? void ftGo(ftBackTo) : void ftClose();
  // a sub task: its own sheet, its own person, its own due time
  if ((b = t.closest("[data-ft-stepx]")) && "sub" === ftSheet) (ftSheet = ""), (ftSub = -1), (ftSubTo = "");
  else if ((b = t.closest("[data-ft-sub]"))) return (ftSub = +b.dataset.ftSub), (ftSubTo = ""), (ftDueSub = -1), (ftSheet = "sub"), void ftDraw();
  if ((b = t.closest("[data-ft-subface]"))) return (ftSubTo = b.dataset.ftSubface), void ftDraw();
  if (t.closest("[data-ft-subwho]")) return (ftSheet = "who"), void ftDraw();
  if (t.closest("[data-ft-subdue]")) return (ftDueSub = ftSub), (ftDay = ""), (ftSheet = "due"), void ftDraw();
  if (t.closest("[data-ft-subsend]")) {
    const to = ftSubTo,
      note = ((document.getElementById("ft-sub-note") || {}).value || "").trim();
    if (!ftSubSend(S, ftSub, to, note)) return;
    (ftSheet = ""), (ftSub = -1), (ftSubTo = ""), ftDraw();
    return void ftSaid(`Sent to ${tkFirst(to)}`);
  }
  if ((b = t.closest("[data-ft-kid]"))) return void ftGo(b.dataset.ftKid, ftKey);
  if ((b = t.closest("[data-ft-parent]"))) return void ftGo(b.dataset.ftParent, ftKey);
  if (t.closest("[data-ft-edit]")) return S.canEdit ? ((ftEdit = !0), (ftEditN = ftEvCount(S.rec)), (ftScroll = 0), void ftDraw()) : void 0;
  if (t.closest("[data-ft-histall]")) return (ftHistAll = !ftHistAll), void ftDraw();
  if (t.closest("[data-ft-rename]")) {
    const ta = document.getElementById("ft-title");
    return void (ta && (ta.focus(), ta.setSelectionRange(ta.value.length, ta.value.length)));
  }
  if (t.closest("[data-ft-more]")) return (ftSheet = "more"), void ftDraw();
  if ((b = t.closest("[data-ft-open]"))) return (ftSheet = b.dataset.ftOpen), (ftPick = ""), (ftDay = ""), (ftSub = -1), (ftSubTo = ""), (ftDueSub = -1), void ftDraw();
  if (t.closest("[data-ft-scrimx]")) return (ftSheet = ""), void ftDraw();
  if ((b = t.closest("[data-ft-day]"))) return (ftDay = b.dataset.ftDay), void ftDraw();
  if ((b = t.closest("[data-ft-time]"))) return void ftSetDue(ftDay || (ftDueSub >= 0 ? ((S.rec.checklist || [])[ftDueSub] || {}).due : S.x.due) || today(), b.dataset.ftTime);
  if ((b = t.closest("[data-ft-face]"))) {
    ftTo = b.dataset.ftFace;
    ftDraw();
    return;
  }
  if ((b = t.closest("[data-ft-why]"))) return (ftPick = b.dataset.ftWhy), void ftDraw();
  if (t.closest("[data-ft-finish]")) return (ftSheet = ""), void ftFinish(S, !0);
  if (t.closest("[data-ft-back2]")) return void ftTakeBack(S);
  // Reassign: it comes back to the giver, and the form opens on who gets it next
  if (t.closest("[data-ft-reassign]")) return ftTakeBack(S, !0) ? ((ftEdit = !0), (ftEditN = ftEvCount(S.rec)), (ftScroll = 0), ftDraw(), void ftSaid("Pick who gets it")) : void 0;
  if ((b = t.closest("[data-ft-call]"))) return void ftCall(b.dataset.ftCall);
  if (t.closest("[data-ft-orig]")) return (ftOrig = !ftOrig), void ftDraw();
  if (t.closest("[data-ft-translate]")) {
    const U0 = { lang: ftMyLang(), miss: [], has: !1 };
    return void ftTranslate(ftKey, ftTrWanted(S, U0), U0.lang, !1);
  }
  if (t.closest("[data-ft-solved]")) return void ftSolve(S);
  if ((b = t.closest("[data-ft-place]"))) return ftSetFact(S, "place", b.dataset.ftPlace), void ftDraw();
  if ((b = t.closest("[data-ft-msg]"))) {
    const u = tdyUserOf(b.dataset.ftMsg || S.giver || ""),
      T = u && "function" == typeof msgDirectWith ? msgDirectWith(u.id, !0) : null,
      k = T && (T.key || T.id);
    return void (k && (save(), ftClose(!0), faOpenChat(k, u.name)));
  }
  if (t.closest("[data-ft-src]")) {
    const src = tkSourceOf(S.R);
    return void (src && src.go && (ftClose(!0), src.go()));
  }
  if ((b = t.closest("[data-ft-due]"))) return void ftSetDue(b.dataset.ftDue, b.dataset.ftDue ? S.rec.dueTime || "" : "");
  if (t.closest("[data-ft-dueset]")) {
    const d = (document.getElementById("ft-due-day") || {}).value || "",
      tm = ((document.getElementById("ft-due-time") || {}).value || "").slice(0, 5);
    return d ? void ftSetDue(d, tm) : void ftSaid("Pick a day");
  }
  if ((b = t.closest("[data-ft-who]"))) return ftSub >= 0 ? ((ftSubTo = b.dataset.ftWho === (S.waiting ? S.H.to : S.owner) ? "" : b.dataset.ftWho), (ftSheet = "sub"), void ftDraw()) : ((ftTo = b.dataset.ftWho), (ftSheet = ""), void ftDraw());
  if ((b = t.closest("[data-ft-sched]"))) {
    const now = ftSetSched(S, b.dataset.ftSched);
    (ftSheet = ""), ftDraw();
    return void ftSaid(now ? `On the schedule under ${now}` : "Off the schedule");
  }
  if ((b = t.closest("[data-ft-stepx]"))) {
    const i = +b.dataset.ftStepx,
      s = (S.rec.checklist || [])[i];
    if (!s) return;
    S.rec.checklist.splice(i, 1), tkLog(S.rec, { ev: "stepRemove", t: s.t }), save(), ftDraw();
    return void toast(`Sub task removed: ${tdWords(s.t, 8)}`, [{ label: "Undo", run: () => (S.rec.checklist.splice(i, 0, s), save(), ftDraw()) }]);
  }
  if ((b = t.closest("[data-ft-step]"))) {
    const s = (S.rec.checklist || [])[+b.dataset.ftStep];
    if (!s || S.done) return;
    (s.done = !s.done), (s.by = S.me.name || ""), (s.at = appNowIso());
    tkLog(S.rec, { ev: "step", t: s.t, done: s.done });
    return save(), void ftDraw();
  }
  if (t.closest("[data-ft-noteadd]")) return void ftAddNote();
  if (t.closest("[data-ft-cam]")) {
    const k = ftKey;
    return void mReadPhoto((url) => {
      const R = tkResolve(k);
      R && (tkAddPhoto(R, url), save(), document.getElementById("ft-page") ? (ftDraw(), ftSaid("Photo added")) : toast(`Photo added: ${tdWords(R.x.title, 8)}`, [{ label: "Open", run: () => ftOpen(k) }]));
    }, "environment");
  }
  if ((b = t.closest("[data-ft-shot]"))) return (ftSheet = "shot"), (ftPick = b.dataset.ftShot), void ftDraw();
  if (t.closest("[data-ft-del]")) return void ftDelete();
  if (t.closest("[data-ft-declineset]") || t.closest("[data-ft-problemset]")) {
    const note = ((document.getElementById("ft-why") || {}).value || "").trim();
    if (!ftPick) return void ftSaid("Say what stops the work");
    if ("Other" === ftPick && !note) return void ftSaid("Add a few words");
    if (t.closest("[data-ft-declineset]")) return void (tdyDecline(S.x, [ftPick && "Other" !== ftPick ? ftPick : "", note].filter(Boolean).join(": ")) && ftClose(!0));
    const to = ftProblem(S, ftPick, note);
    if (!to) return;
    (ftSheet = ""), (ftPick = ""), ftDraw();
    return void ftSaid(`Sent to ${tkFirst(to)}`);
  }
  if (t.closest("[data-ft-go]")) {
    // the page stays open, so one short line says it; the platform's toast with Open would cover the page it opens
    if (ftForm(S)) {
      if (ftTo) {
        const note = ((document.getElementById("ft-who-note") || {}).value || "").trim(),
          to = ftTo,
          fresh = ftFresh;
        if (!tdyHandOff(S.t && S.t.key ? Object.assign({}, S.x, { owner: S.t.owner, ownerUid: S.t.ownerUid, ownerHow: S.t.ownerHow }) : S.x, to, note)) return;
        (ftTo = ""), (ftEdit = !1);
        return void (fresh ? ftClose(!0) : (ftDraw(), ftSaid(`Sent to ${tkFirst(to)}`)));
      }
      if (ftFresh) return void ftClose();
      // each change was kept as it was made; the button takes the person back to the task and says so
      const n = ftEvCount(S.rec) - ftEditN;
      (ftEdit = !1), (ftScroll = 0), ftDraw();
      return void (n > 0 && ftSaid("Changes saved"));
    }
    if (S.offeredToMe) return tdyAccept(S.x), ftDraw(), void ftSaid("It is yours now");
    if (S.waiting) return void ftNudge(S);
    return void ftFinish(S, !1);
  }
});
// Mark Done: steps still open ask once; a required photo with none on file opens the camera first; then the same
// door as everywhere (tdyDone and its proof gate)
function ftFinish(S, sure) {
  const k = ftKey,
    open = (S.rec.checklist || []).filter((q) => !ftSubInfo(q).done).length,
    go = () => {
      const R = tkResolve(k),
        St = ftKey === k ? ftState() : null;
      if (!R) return;
      const next = St ? St.next : tkNextStep(R),
        row = R.t && R.t.key ? R.t : Object.assign({ row: R.x }, R.x);
      ftClose(!0);
      setTimeout(() => {
        next ? next.run() : tdyDone(row);
        // who finished it and when, for History (the record itself keeps only the day)
        try {
          const R2 = tkResolve(k);
          R2 && R2.rec && "done" === R2.rec.status && !(R2.rec.thread || []).some((e) => "done" === e.ev) && (tkLog(R2.rec, { ev: "done" }), save());
        } catch (e) {}
      }, 0);
    };
  if (open && !sure) return (ftSheet = "open"), void ftDraw();
  if (S.proofNeed && "photos" === S.proofNeed.kind && !S.proofMet)
    return void mReadPhoto((url) => {
      const R = tkResolve(k);
      R && (tkAddPhoto(R, url), save(), go());
    }, "environment");
  go();
}
// while a task waits on the other person: one reminder (as a chat message gets one nudge), or take it back
function ftNudge(S) {
  const H = S.H;
  if (!H || "offered" !== H.state || H.nudgedAt) return;
  H.nudgedAt = appNowIso();
  tdyLog(S.rec, { ev: "reminded", by: S.me.name || "", to: H.to });
  try {
    audit("task", S.x.id, "reminded", "", H.to, "");
  } catch (e) {}
  save(), ftDraw();
  ftSaid(`Reminded ${tkFirst(H.to)}`);
}
// every text on a task that a reader in another language would want in their own
function ftTrWanted(S, U) {
  const rec = S.rec,
    by = rec.createdBy || "";
  ftTx(rec, S.x.title || "", by, U);
  FT_FACTS.forEach((F) => ftTx(rec, rec[F.k] || "", by, U));
  const H = S.H;
  H && H.note && ftTx(rec, H.note, H.by || H.from || by, U);
  rec.notes && ftTx(rec, rec.notes, by, U);
  (rec.checklist || []).forEach((q) => ftTx(rec, q.t, q.by || by, U));
  (rec.thread || []).forEach((e) => e.text && ftTx(rec, e.text, e.by, U));
  rec.stuck && ftTx(rec, rec.stuck.note || rec.stuck.why || "", rec.stuck.by, U);
  return U.miss;
}
// The person a stuck task waits on says the problem is solved: the problem task closes through the one door for done,
// the task reads In Progress again, and the person doing it sees who cleared it and when.
function ftSolve(S) {
  const K = S.rec.stuck;
  if (!K) return;
  const inP = ((S.p && S.p.actions) || []).find((q) => q.id === K.taskId),
    a = inP || asFirmTasks().find((q) => q.id === K.taskId);
  if (!a) return;
  "done" !== a.status && tkToggle(inP ? "action" : "firm", a.id, inP ? S.p.id : "");
  if ("done" !== a.status) return void toast("Close the problem from your To Do list");
  Object.assign(K, { solvedBy: S.me.name || "", solvedAt: appNowIso() });
  tkLog(S.rec, { ev: "solved", why: K.why || "" });
  try {
    audit("task", S.x.id, "unblocked", K.why || "", "", S.me.name || "");
  } catch (e) {}
  save(), ftDraw();
  ftSaid(`${tkFirst(K.by) || "The crew"} can go on`);
}
// closing a problem ("Blocked: ...") is not finished work: nobody is asked for a photo of it
{
  const base = tkDonePhotoOffer;
  tkDonePhotoOffer = function (x) {
    try {
      const r = x && tdyRec(x);
      if (r && r.source && r.source.stuckOf) return !1;
    } catch (e) {}
    return base.apply(this, arguments);
  };
}
function ftTakeBack(S, quiet) {
  const H = S.H;
  if (!H || "offered" !== H.state) return !1;
  Object.assign(H, { state: "withdrawn", decidedAt: appNowIso() });
  tdyLog(S.rec, { ev: "taken back", by: S.me.name || "", to: H.to });
  try {
    audit("task", S.x.id, "withdrawn", H.to, S.me.name || "", "");
  } catch (e) {}
  save();
  if (quiet) return !0;
  ftDraw();
  ftSaid("It is yours again");
  return !0;
}
document.addEventListener("change", (e) => {
  const f = e.target;
  if (!f || !f.closest || !f.closest("#ft-page")) return;
  const S = ftState();
  if (!S) return;
  if ("ft-needphoto" === f.id) {
    S.rec.needsPhoto = !!f.checked;
    try {
      tkLog(S.rec, { ev: "needsPhoto", to: S.rec.needsPhoto });
      audit("task", S.x.id, "needs-photo", "", String(S.rec.needsPhoto), "");
    } catch (er) {}
    save(), ftDraw();
    return void ftSaid(S.rec.needsPhoto ? "Done will ask for a photo" : "No photo needed");
  }
  if ("ft-urgent" === f.id) {
    const was = S.rec.priority || "";
    S.rec.priority = f.checked ? "high" : "";
    try {
      tkLog(S.rec, { ev: "priority", from: was, to: S.rec.priority });
      audit("task", S.x.id, "priority", was, S.rec.priority, "");
    } catch (er) {}
    save(), ftDraw();
    return void ftSaid(f.checked ? "Marked urgent" : "No longer urgent");
  }
  if (f.dataset && f.dataset.ftFact) return void ftSetFact(S, f.dataset.ftFact, f.value);
  "ft-title" === f.id && ftSaveTitle(f);
});
document.addEventListener("input", (e) => {
  const f = e.target;
  f && ("ft-title" === f.id || (f.classList && f.classList.contains("ft-fin"))) && ftGrow(f);
});
document.addEventListener("keydown", (e) => {
  const f = e.target;
  if (!f || !f.closest || !f.closest("#ft-page")) return;
  if ("Escape" === e.key) return ftSheet ? ((ftSheet = ""), ftDraw()) : ftEdit && !ftFresh ? ((ftEdit = !1), (ftTo = ""), ftDraw()) : ftClose();
  if ("Enter" !== e.key) return;
  if ("ft-step" === f.id) return e.preventDefault(), void ftAddStep(f);
  if ("ft-note" === f.id) return e.preventDefault(), void ftAddNote();
  if ("ft-title" === f.id || (f.dataset && f.dataset.ftFact)) return e.preventDefault(), void f.blur();
});
// the field app opens a person's task on this page; everything else, and the platform, keeps the sheet
{
  const base = tkSheet;
  tkSheet = function (k, opts) {
    try {
      if ("function" == typeof faOn && faOn() && !(opts || {}).hand) {
        const R = tkResolve(k);
        if (R && ftMine(R)) {
          "function" == typeof mbCloseModal && document.getElementById("mbm") && mbCloseModal();
          return ftOpen(R.key, opts);
        }
      }
    } catch (e) {
      console.warn("task page", e);
    }
    return base.apply(this, arguments);
  };
}
// a task that was just made (from a message, from New Task) opens fresh: its button is Save Task, not Mark Done
{
  const base = crOpenTask;
  crOpenTask = function (m) {
    if (m && "function" == typeof faOn && faOn() && /^(action|firm)$/.test(m.kind || "") && m.fresh) {
      const key = `${m.kind}:${m.id}:${m.projectId || ""}`;
      try {
        "function" == typeof tkLand && tkLand(m);
      } catch (e) {}
      const say = m.say || "";
      return void setTimeout(() => ftOpen(key, { fresh: !0, say: say }), 0);
    }
    return base.apply(this, arguments);
  };
}
const FT_CSS = `
body.ft-open{overflow:hidden}
#toast[data-plain] .toast-open,#toast[data-plain] .toast-sep{display:none}
#ft-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#ft-page *{box-sizing:border-box}
.ft-top{flex:none;box-sizing:border-box;height:calc(52px + var(--fa-sat,0px));display:flex;align-items:center;gap:4px;padding:var(--fa-sat,0px) 6px 0;border-bottom:1px solid var(--fa-rule)}
.ft-tt{flex:1;min-width:0;display:flex;align-items:baseline;gap:8px;justify-content:center}
.ft-code{font-size:13px;font-weight:700;letter-spacing:.02em;color:var(--fa-ink2)}
.ft-job{font-size:13px;color:var(--fa-ink3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ft-ib{flex:none;width:44px;height:44px;border:0;background:none;color:var(--fa-ink);display:flex;align-items:center;justify-content:center;border-radius:12px;cursor:pointer}
.ft-ib:active{background:var(--fa-tint)}
.ft-ib.sm{width:44px;height:44px;color:var(--fa-ink3)}
.ft-ib.fill{background:var(--fa-primary);color:var(--fa-on-primary);border-radius:22px}
.ft-body{flex:1;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:16px 16px 28px;display:flex;flex-direction:column;gap:12px}
.ft-body>*{flex-shrink:0}
.ft-tw{display:flex;align-items:flex-start;gap:4px}
.ft-tw .ft-ib{margin:-8px -10px 0 0}
.ft-tw .ft-title{flex:1;min-width:0}
#ft-page .ft-title{width:100%;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:22px!important;line-height:1.25;font-weight:700;padding:0;resize:none;overflow:hidden;outline:none;letter-spacing:-.01em;min-height:0;border-radius:0}
#ft-page .ft-title:focus{box-shadow:0 2px 0 var(--fa-ink)}
.ft-quote{border-left:3px solid var(--fa-rule);padding:2px 0 2px 10px;font-size:14px;line-height:1.35;color:var(--fa-ink2);margin-top:-6px}
.ft-src{align-self:flex-start;max-width:100%;border:0;background:none;color:var(--fa-ink2);font:inherit;font-size:14px;display:flex;align-items:center;gap:6px;padding:0;min-height:32px;margin-top:-8px;cursor:pointer;text-align:left}
.ft-src span{text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--fa-rule);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ft-card{background:var(--fa-card);border-radius:14px;padding:0 14px}
.ft-row{width:100%;min-height:54px;border:0;border-radius:0;border-bottom:1px solid var(--fa-rule);background:none;color:var(--fa-ink);font:inherit;font-size:16px;display:flex;align-items:center;gap:12px;padding:6px 0;text-align:left;cursor:default;flex-wrap:wrap}
button.ft-row{cursor:pointer}
.ft-row:last-child{border-bottom:0}
.ft-ri{flex:none;display:flex;color:var(--fa-ink3)}
.ft-rl{flex:none;color:var(--fa-ink2);font-size:15px}
.ft-rv{flex:1;min-width:0;font-weight:600;text-align:right}
.ft-rvt{display:block;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.ft-row.empty .ft-rv{font-weight:400;color:var(--fa-ink3)}
.ft-rc{flex:none;display:flex;color:var(--fa-ink3);margin-left:-4px}
.ft-rs{order:9;flex-basis:100%;text-align:right;font-size:13px;color:var(--fa-ink3);margin-top:-8px;padding-right:20px}
.ft-rs .bad{color:var(--fa-bad,#B3261E);font-weight:600}
.ft-av{flex:none;width:36px;height:36px;border-radius:18px;background:var(--fa-tint);color:var(--fa-ink);font-size:13px;font-weight:700;display:flex;align-items:center;justify-content:center}
.ft-av.sm{width:26px;height:26px;border-radius:13px;font-size:11px}
.ft-sw{cursor:pointer}
.ft-sw .ft-rl{flex:1;color:var(--fa-ink)}
.ft-sw input{position:absolute;opacity:0;pointer-events:none}
.ft-tg{flex:none;width:48px;height:28px;border-radius:14px;background:var(--fa-rule);position:relative;transition:background .15s}
.ft-tg::after{content:"";position:absolute;left:3px;top:3px;width:22px;height:22px;border-radius:11px;background:var(--fa-card);box-shadow:0 1px 2px rgba(0,0,0,.25);transition:transform .15s}
.ft-sw input:checked+.ft-tg{background:var(--fa-primary)}
.ft-sw input:checked+.ft-tg::after{transform:translateX(20px)}
.ft-sw input:focus-visible+.ft-tg{outline:2px solid var(--fa-ink);outline-offset:2px}
.ft-h{display:flex;align-items:baseline;justify-content:space-between;font-size:13px;font-weight:700;color:var(--fa-ink2);padding:8px 2px 0;letter-spacing:.02em}
.ft-hn{font-weight:600;color:var(--fa-ink3)}
.ft-step{display:flex;align-items:center;border-bottom:1px solid var(--fa-rule);min-height:52px}
.ft-tick{flex:none;width:44px;margin-right:-4px;min-height:52px;border:0;background:none;color:var(--fa-ink);font:inherit;display:flex;align-items:center;padding:8px 0;cursor:pointer}
.ft-stb{flex:1;min-width:0;min-height:52px;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:16px;text-align:left;padding:8px 0;display:flex;flex-direction:column;justify-content:center;gap:4px;cursor:pointer}
.ft-sti{display:flex;flex-direction:column;gap:3px;font-size:13px;color:var(--fa-ink2)}
.ft-stg{display:flex;flex-wrap:wrap;align-items:center;gap:3px 6px}
.ft-stg.st{flex-direction:column;align-items:flex-start}
.ft-stg.st .ft-bit::after{content:none}
#ft-page .ft-second.wide{flex:1 1 auto}
.ft-step.on .ft-sti{color:var(--fa-ink3)}
.ft-bit:not(:last-child)::after{content:"\\00b7";color:var(--fa-ink3);margin-left:6px;font-weight:400}
.ft-kidw{display:inline-flex;align-items:center;gap:6px;vertical-align:middle}
.ft-av.xs{width:20px;height:20px;border-radius:10px;font-size:9px}
.ft-card>.ft-step:last-child{border-bottom:0}
.ft-prog{height:6px;border-radius:3px;background:var(--fa-rule);overflow:hidden;margin:-4px 2px 0}
.ft-prog i{display:block;height:100%;background:var(--fa-primary);border-radius:3px}
.ft-subn{font-size:19px;font-weight:700;line-height:1.3;overflow-wrap:anywhere}
.ft-substate{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.ft-subw{font-size:14px;color:var(--fa-ink2)}
.ft-quiet.bad{color:var(--fa-bad,#B3261E)}
.ft-chipsrow{display:flex;flex-wrap:wrap;gap:6px}
.ft-chipst{display:inline-flex;align-items:center;gap:5px;min-height:28px;padding:3px 11px;border-radius:14px;font-size:13px;font-weight:700;background:var(--fa-tint);color:var(--fa-ink2);border:1px solid transparent}
.ft-chipst.go{background:var(--fa-primary);color:var(--fa-on-primary)}
.ft-chipst.ok{background:var(--fa-card);color:var(--fa-ok,#1E7F4E);border-color:var(--fa-ok,#1E7F4E)}
.ft-chipst.warn{background:var(--fa-card);color:var(--fa-warn,#A85F00);border-color:var(--fa-warn,#A85F00)}
.ft-chipst.bad{background:var(--fa-bad,#B3261E);color:#fff}
.ft-chipst.ink{background:var(--fa-card);color:var(--fa-ink);border-color:var(--fa-ink)}
.ft-gave{font-size:16px;font-weight:600;color:var(--fa-ink2);margin-top:-6px}
.ft-where{display:flex;align-items:flex-start;gap:6px;font-size:17px;font-weight:600;line-height:1.3;margin-top:-6px;color:var(--fa-ink)}
.ft-where svg{flex:0 0 auto;margin-top:2px;color:var(--fa-ink2)}
.ft-where .ft-wjob{font-weight:500;color:var(--fa-ink2)}
.ft-partof{display:flex;align-items:flex-start;gap:10px;width:100%;text-align:left;background:var(--fa-card);border:0;border-radius:14px;padding:12px 14px;color:inherit;font:inherit}
.ft-partof>svg{flex:0 0 auto;margin-top:2px;color:var(--fa-ink2)}
.ft-partof .ft-rc{align-self:center;color:var(--fa-ink3)}
.ft-pdue{font-size:14px;color:var(--fa-ink2)}
.ft-pdue.bad{color:var(--fa-bad,#B3261E);font-weight:600}
.ft-trb{align-self:flex-start;background:none;border:0;padding:4px 0;margin:-8px 0;font:inherit;font-size:14px;font-weight:600;color:var(--fa-ink2);text-decoration:underline;text-underline-offset:3px;min-height:36px}
span.ft-trb{text-decoration:none;display:inline-flex;align-items:center}
.ft-who2{display:flex;flex-direction:column;gap:10px;background:var(--fa-card);border-radius:14px;padding:12px 14px}
.ft-w2t{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px;min-width:0}
.ft-w2l{font-size:14px;color:var(--fa-ink2)}
.ft-w2n{font-size:19px;font-weight:700;overflow-wrap:anywhere}
.ft-w2s{display:flex;flex-wrap:wrap;align-items:center;gap:2px 6px;font-size:15px;color:var(--fa-ink2)}
.ft-w2s .warn{color:var(--fa-warn,#A85F00);font-weight:600}
.ft-w2b{display:flex;gap:10px}
.ft-pillb{flex:1 1 0;display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:44px;border-radius:22px;border:1px solid var(--fa-rule);background:var(--fa-ground);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;padding:0 12px}
.ft-pillb:active{background:var(--fa-active,var(--fa-tint))}
.ft-fact{display:flex;align-items:flex-start;gap:12px;padding:12px 0;border-bottom:1px solid var(--fa-rule)}
.ft-card>.ft-fact:last-child{border-bottom:0}
.ft-fact .ft-ri{margin-top:2px}
.ft-fc{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1 1 auto}
.ft-fl2{font-size:13px;font-weight:600;color:var(--fa-ink2)}
.ft-fv{font-size:17px;font-weight:600;line-height:1.3;overflow-wrap:anywhere}
.ft-fin{width:100%;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:17px;line-height:1.3;padding:2px 0;min-height:30px;outline:0;resize:none;overflow:hidden;display:block}
.ft-fin::placeholder{color:var(--fa-ink3)}
.ft-pchips{display:flex;flex-wrap:wrap;gap:8px;padding:0 0 12px 32px;border-bottom:1px solid var(--fa-rule)}
.ft-pchip{min-height:36px;border-radius:18px;border:1px solid var(--fa-rule);background:var(--fa-ground);color:var(--fa-ink);font:inherit;font-size:14px;font-weight:600;padding:0 12px}
.ft-subwarn{display:flex;align-items:center;gap:6px;font-size:14px;font-weight:600;color:var(--fa-warn,#A85F00);margin:-2px 2px 0}
.ft-histrow{display:flex;align-items:center;gap:12px;width:100%;background:var(--fa-card);border:0;border-radius:14px;padding:14px;color:inherit;font:inherit;text-align:left;min-height:52px}
.ft-histrow .ft-rl{flex:1 1 auto;font-size:16px;font-weight:600}
.ft-histrow .ft-hn{color:var(--fa-ink2);font-size:14px}
.ft-histrow .ft-rc{color:var(--fa-ink3)}
.ft-stuck{flex-wrap:nowrap!important;align-items:flex-start!important}
.ft-stuck>svg{flex:0 0 auto;margin-top:2px}
.ft-stk{display:flex;flex-direction:column;gap:2px;min-width:0}
.ft-stk1{font-size:17px;line-height:1.3;overflow-wrap:anywhere}
.ft-stk2{display:flex;flex-wrap:wrap;gap:2px 6px;font-size:14px;font-weight:500;color:var(--fa-ink2)}
.ft-who{display:flex;flex-direction:column;gap:10px;background:var(--fa-card);border-radius:14px;padding:12px 14px}
.ft-wr{display:flex;align-items:center;gap:10px}
.ft-wp{display:flex;align-items:center;gap:10px;min-width:0;flex:1 1 0}
.ft-wt{display:flex;flex-direction:column;min-width:0;gap:1px}
.ft-wl{font-size:12px;color:var(--fa-ink3)}
.ft-wn{font-size:16px;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ft-ws{display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px;font-size:14px;color:var(--fa-ink2);border-top:1px solid var(--fa-rule);padding-top:10px}
.ft-arrow{flex:none;display:flex;color:var(--fa-ink3)}
.ft-who .ft-ib.ring{width:44px;height:44px;border-radius:22px}
.ft-rs .warn,.ft-sti .warn,.ft-ws .warn,.ft-rv .warn{color:var(--fa-warn,#A85F00);font-weight:600}
.ft-sti .bad{color:var(--fa-bad,#B3261E);font-weight:600}
div.ft-row .ft-rs{padding-right:0}
.ft-box{flex:none;width:24px;height:24px;border-radius:7px;border:1.8px solid var(--fa-ink3);display:flex;align-items:center;justify-content:center;color:var(--fa-on-primary)}
.ft-step.on .ft-box{background:var(--fa-primary);border-color:var(--fa-primary)}
.ft-step.on .ft-stt{color:var(--fa-ink3);text-decoration:line-through}
.ft-stt{flex:1;min-width:0;overflow-wrap:anywhere}
.ft-add{display:flex;align-items:center;gap:12px;min-height:52px}
.ft-addin{flex:1;min-width:0;height:44px;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:16px;outline:none;padding:0}
.ft-addin::placeholder,.ft-compin::placeholder,.ft-in::placeholder{color:var(--fa-ink3)}
.ft-none{min-height:48px;display:flex;align-items:center;color:var(--fa-ink3);font-size:14px}
.ft-shots{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.ft-shot{border:0;padding:0;background:var(--fa-tint);border-radius:12px;overflow:hidden;aspect-ratio:1;position:relative;cursor:pointer}
.ft-shot img{width:100%;height:100%;object-fit:cover;display:block}
.ft-shot span{position:absolute;left:0;right:0;bottom:0;padding:14px 6px 4px;font-size:11px;color:#fff;background:linear-gradient(transparent,rgba(0,0,0,.6));text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ft-notes{display:flex;flex-direction:column;gap:8px}
.ft-n{background:var(--fa-card);border-radius:4px 14px 14px 14px;padding:9px 12px;display:flex;flex-direction:column;gap:2px}
.ft-n.was{opacity:.7}
.ft-nw{font-size:12px;color:var(--fa-ink3)}
.ft-nt{font-size:15px;line-height:1.35;overflow-wrap:anywhere}
.ft-need{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:600;color:var(--fa-warn,#A85F00)}
.ft-comp{display:flex;align-items:center;gap:4px;background:var(--fa-card);border-radius:26px;padding:4px 4px 4px 16px;border:1px solid var(--fa-rule)}
.ft-compin{flex:1;min-width:0;height:44px;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:16px;outline:none}
.ft-hist{margin:0;padding:0 14px;list-style:none;background:var(--fa-card);border-radius:14px}
.ft-hist.ft-hin{padding:0;background:none;border-radius:0;font-weight:400}
.ft-hl{display:grid;grid-template-columns:1fr auto;gap:2px 10px;padding:10px 0;border-bottom:1px solid var(--fa-rule)}
.ft-hl:last-child{border-bottom:0}
.ft-hm{min-width:0;font-size:15px;line-height:1.3;color:var(--fa-ink);overflow-wrap:anywhere}
.ft-ht{font-size:12px;color:var(--fa-ink3);white-space:nowrap;padding-top:3px}
.ft-hd{grid-column:1/-1;font-size:14px;line-height:1.3;color:var(--fa-ink2);overflow-wrap:anywhere}
.ft-hmore{border:0;background:none;color:var(--fa-ink2);font:inherit;font-size:13px;font-weight:700;min-height:44px;margin:-14px 0;padding:0 2px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.ft-edit{flex:none;height:44px;border:0;background:none;color:var(--fa-ink);font:inherit;font-size:16px;font-weight:700;display:flex;align-items:center;gap:6px;padding:0 10px;border-radius:12px;cursor:pointer}
.ft-edit:active{background:var(--fa-tint)}
.ft-mode{font-size:15px;font-weight:700}
.ft-banner.ft-changed{background:var(--fa-card);border:1px solid var(--fa-warn,#A85F00);gap:4px}
.ft-chgh{display:flex;align-items:center;gap:8px;color:var(--fa-warn,#A85F00)}
.ft-banner.ft-changed .ft-hl{padding:6px 0}
.ft-banner{background:var(--fa-tint);border-radius:12px;padding:10px 12px;display:flex;flex-direction:column;gap:2px;font-size:15px;font-weight:600}
.ft-banner.ok{flex-direction:row;align-items:center;gap:8px;color:var(--fa-ok,#1E7F4E);align-self:flex-start;padding:6px 12px 6px 10px}
.ft-bn{font-weight:400;color:var(--fa-ink2)}
.ft-bar{flex:none;display:flex;gap:10px;padding:10px 16px calc(14px + env(safe-area-inset-bottom,0px));background:var(--fa-card);border-top:1px solid var(--fa-rule)}
.ft-primary{flex:1;min-height:52px;width:100%;border:0;border-radius:14px;background:var(--fa-primary);color:var(--fa-on-primary);font:inherit;font-size:17px;font-weight:700;cursor:pointer}
.ft-primary:disabled{opacity:.35}
.ft-second{flex:1;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;font-weight:600;cursor:pointer}
.ft-quiet{min-height:44px;border:0;background:none;color:var(--fa-ink2);font:inherit;font-size:15px;cursor:pointer}
.ft-scrim{position:absolute;inset:0;background:var(--fa-scrim,rgba(14,14,14,.4));display:flex;align-items:flex-end;z-index:2}
.ft-scrim.dark{background:rgba(0,0,0,.88);align-items:center;justify-content:center}
.ft-sheet{width:100%;max-height:86%;overflow:hidden;background:var(--fa-ground);border-radius:18px 18px 0 0;padding:8px 16px calc(18px + env(safe-area-inset-bottom,0px));display:flex;flex-direction:column;gap:12px}
.ft-sheet.bare{background:none;padding:0;max-height:100%;border-radius:0}
.ft-big{max-width:100%;max-height:100vh;display:block;margin:auto}
.ft-sheet>*{flex-shrink:0}
.ft-sheet>.ft-sc{flex:1 1 auto;min-height:0;overflow-y:auto;display:flex;flex-direction:column;gap:8px;margin:0 -4px;padding:0 4px}
.ft-gh{font-size:12px;font-weight:700;color:var(--fa-ink2);letter-spacing:.02em;padding:4px 2px 0}
.ft-p.two{min-height:60px}
.ft-p2{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.ft-p2 .ft-pn{white-space:normal;overflow-wrap:anywhere}
.ft-sg{align-self:center;width:36px;height:4px;border-radius:2px;background:var(--fa-rule)}
.ft-st{font-size:18px;font-weight:700}
.ft-chips{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.ft-chip{min-height:56px;border:1px solid var(--fa-rule);border-radius:12px;background:var(--fa-card);color:var(--fa-ink);font:inherit;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;cursor:pointer;padding:4px}
.ft-chip b{font-size:15px;font-weight:600}
.ft-chip span{font-size:12px;color:var(--fa-ink3)}
.ft-chip.on{background:var(--fa-active);border-color:var(--fa-active);color:var(--fa-on-primary)}
.ft-chip.on span{color:inherit;opacity:.8}
.ft-f2{display:flex;gap:10px}
.ft-f{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px}
.ft-fl{font-size:12px;font-weight:600;color:var(--fa-ink2)}
.ft-f input,.ft-in{min-height:48px;width:100%;border:1px solid var(--fa-rule);border-radius:12px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;padding:0 12px;outline:none}
.ft-f input:focus,.ft-in:focus{border-color:var(--fa-ink)}
.ft-people{background:var(--fa-card);border-radius:14px;padding:0 14px;display:flex;flex-direction:column}
.ft-p{width:100%;min-height:56px;border:0;border-bottom:1px solid var(--fa-rule);background:none;color:var(--fa-ink);font:inherit;font-size:16px;display:flex;align-items:center;gap:12px;text-align:left;padding:6px 0;cursor:pointer}
.ft-p:last-child{border-bottom:0}
.ft-p.bad{color:var(--fa-bad,#B3261E)} .ft-p.bad .ft-ri{color:inherit}
.ft-pn{flex:1;min-width:0;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ft-pr{flex:none;font-size:13px;color:var(--fa-ink3)}
.ft-tag{flex:none;font-size:11px;font-weight:700;color:var(--fa-ink2);background:var(--fa-tint);border-radius:8px;padding:3px 7px}
.ft-dot{flex:none;width:22px;height:22px;border-radius:11px;border:1.8px solid var(--fa-ink3)}
.ft-p.on .ft-dot{border:7px solid var(--fa-primary)}
[data-ft-del] .ft-dot{display:none}
.ft-chips.four{grid-template-columns:repeat(2,1fr)}
.ft-chip:disabled{opacity:.35}
.ft-rvt.wrap{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow-wrap:anywhere;line-height:1.25}
.ft-rs .ft-wait,.ft-wait{font-size:15px;font-weight:600;color:var(--fa-warn,#A85F00)}
.ft-late{display:inline-block;margin-left:8px;padding:2px 8px;border-radius:8px;background:var(--fa-bad,#B3261E);color:#fff;font-size:13px;font-weight:700;vertical-align:1px}
.ft-faces{display:flex;gap:6px;padding:2px 0 12px;border-bottom:1px solid var(--fa-rule);overflow-x:auto;scrollbar-width:none}
.ft-faces::-webkit-scrollbar{display:none}
.ft-face{flex:1 0 58px;max-width:76px;min-height:68px;border:0;background:none;color:var(--fa-ink2);font:inherit;font-size:12px;display:flex;flex-direction:column;align-items:center;gap:5px;padding:4px 0;cursor:pointer;border-radius:12px}
.ft-face span:last-child{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ft-face .ft-av{width:44px;height:44px;border-radius:22px;font-size:14px;border:2px solid transparent}
.ft-face.on{color:var(--fa-ink);font-weight:700}
.ft-face.on .ft-av{background:var(--fa-primary);color:var(--fa-on-primary)}
.ft-card .ft-row:has(+.ft-faces){border-bottom:0}
.ft-whonote{margin:12px 0;background:var(--fa-ground)!important}
.ft-sent{padding:0 0 12px 32px;font-size:15px;color:var(--fa-ink2);border-bottom:1px solid var(--fa-rule);overflow-wrap:anywhere}
.ft-from{display:flex;align-items:center;gap:10px;min-height:44px}
.ft-fromt{flex:1;min-width:0;font-size:16px;font-weight:600}
.ft-say.mine{border-left-color:var(--fa-rule);font-size:16px;font-weight:500;color:var(--fa-ink2)}
.ft-say{background:var(--fa-card);border-left:4px solid var(--fa-primary);border-radius:4px 14px 14px 4px;padding:12px 14px;font-size:19px;line-height:1.3;font-weight:600;overflow-wrap:anywhere}
.ft-ib.ring{border:1px solid var(--fa-rule);background:var(--fa-card);width:52px;height:52px;border-radius:14px}
.ft-from .ft-ib.ring{width:44px;height:44px;border-radius:22px}
.ft-banner.bad{flex-direction:row;flex-wrap:wrap;align-items:center;gap:6px 8px;color:var(--fa-bad,#B3261E);background:var(--fa-card);border:1px solid var(--fa-bad,#B3261E)}
.ft-banner.bad .ft-bn{flex-basis:100%;padding-left:26px}
.ft-two{display:flex;gap:10px}
.ft-p.ro{cursor:default}
.ft-pn.wrap{white-space:normal;font-weight:400;overflow-wrap:anywhere}
.ft-bar .ft-second{flex:0 1 auto;padding:0 16px}
`;
function ftCss() {
  if (document.getElementById("ft-css")) return;
  const s = document.createElement("style");
  (s.id = "ft-css"), (s.textContent = FT_CSS), document.head.appendChild(s);
}
