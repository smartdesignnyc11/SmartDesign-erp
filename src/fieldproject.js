/*<<fieldproject.js>>*/
/* ==== the field app's project page (lane FA3, Alan 12-16/17: docs/FIELD_APP.md page 6 and "Overnight 12-17"; mock-ups
   Projects 6a, Project 6, ProjectToday 6e, SheetList 6b, Schedule 6f, ScheduleTimeline 6g, Phase 6h, NewTask 6i) =========
   A row on Projects, and Current Plans in a chat's Info, open this page instead of the platform's job page. It is drawn
   in the frame's #fa-page while the switch is on (faOn, src/fieldapp.js); with it off nothing here draws and the platform
   is unchanged.

   What it is. One header (Back, the job's name, its work day), six tabs: Today (Alan: "The project should open on the
   today page"), Documents, Photos, People, Schedule, Tasks. Inside it three more screens with Back: a folder's sheets,
   a phase of the schedule, and New Task.
     Today: a sheet revised today first, with Review (Alan: "plan changes should show up on the today page"); what is put
     on the person on this job; today on the job (the work running, inspections, deliveries, subs, milestones); who is
     clocked in on it; for those who see the schedule, what is coming in the next week.
     Documents: Alan's nine folders in his order (Architectural, LPC, Interior Design, Millwork, CD Set, MEP, Sprinklers,
     Structural, Spec Sheets), each with its count; the drawing register's current revisions (plSheets) sorted into
     them by their set and words, and the job's other files under Other only when there are any. A sheet opens in the
     platform's viewer (plOpen), a file in its file viewer (openFile).
     Photos: the job's photo stream (DB.photos, the platform's viewer pstLightbox). People: the job's crew (p.team), its
     PM and foreman; a tap opens a direct chat.
     Schedule (foremen, PMs, the owner, and a person given u.faSchedule; never crew or drivers): List (today, tomorrow,
     later this week, next week) and Timeline (a bar per phase over four weeks, a line for today). Read only: the field
     cannot change the schedule (Alan 12-17). A row or a bar opens the phase: its dates and progress, who is on it, its
     tasks, its photos, what the field reported, Running Late and Report Done (Alan: "keep both").
     Running Late and Report Done change nothing on the schedule: each is a field flag to the PM (fSend into
     DB.field.raises, the platform's one channel for a question from the site, with its due time and escalation),
     naming the phase (taskId), who and when (appNowIso). Report Done on a phase with open tasks lists them and asks.
     Tasks: the person's own on this job (tkMineOpen), offers waiting on them, what they gave others, and for those who
     see the schedule everyone else's. New Task (and Add Task on a phase) makes the task through the one creator
     (crCreateTask): to whom follows tkGivesAtOnce (down the chain at once, else the hand-off offer); the task carries
     its phase on the link a task already has to a schedule line, rec.link = { kind: "sched", id } (the one tkBlock
     writes, src/taskfield.js; read with rec.links[] through tkLinks, src/meeting.js), so a task blocked on a phase and
     a task made on it are the same list. The phase whose dates hold the
     due date is Suggested and chosen; crew take it without seeing the list. Putting a task on a phase never moves the
     schedule's dates.

   The field sees no money here: no record drawn on these screens carries an amount (sheets, photos, people, schedule
   lines, task titles; a purchase order is drawn by its vendor only), and files with prices (FILE_MONEY_CATS, receipts)
   are left out of Documents.

   Design gate (BACKLOG §1.16): extends the job (DB.projects), its schedule lines (p.tasks), the drawing register
   (plSheets), the photo stream (DB.photos), the one task list (tkAll, crCreateTask) and the field flag (DB.field.raises,
   F_TYPES gains two kinds, late and done, kept out of the Raise page's own grid). No new store, list or queue.
   Suite: tests/field_project_walk.py.

   A changed plan (lane FA-Plans, Alan 12-16/17: docs/FIELD_APP.md pages 6 and 7; mock-ups PlanChange 7, PlanHold 7a,
   PlanMismatch 7b). A revised sheet reaches everyone on the job at once, each person confirms, the foreman confirms
   for the site, the PM verifies within one hour and after that it is the owner's.
   Design gate: extends the drawing register's revision (a row of DB.studio.sheets, written by plIssue) with who was
   told (row.told), the PM's verify and how long it took (row.verify), Stop and Wait and the questions asked
   (row.stop, row.asks); who opened a sheet and who confirmed it stay where the register already keeps them
   (DB.studio.acks, kinds "view" and "ack", written by plView and plAck). The PM's hour and the owner's turn are a
   field flag (DB.field.raises, the platform's one channel with a due time and an escalation: F_TYPES gains
   planverify and planstop, one hour each, kept off the Raise page's grid; fTick hands it to the owner). A question is
   the platform's Drawing Question (rfi) and Does Not Match Site its Hidden Condition (extra). A possible change order
   hands off to newChangeOrderDialog. A lead plumber, lead electrician or assistant foreman is a mark on the job
   beside its crew list (p.leads, keyed by the person), set by a PM or the owner on People. No new store, list or
   queue. Suite: tests/field_plans_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
let fpPid = "", // the job
  fpTab = "today", // today | docs | photos | people | sched | tasks
  fpSub = "", // "" the tabs | folder | phase | newtask
  fpFolder = "",
  fpPhase = "", // a schedule line's id
  fpMode = "list", // the schedule's list or timeline
  fpWeek = 0, // the timeline's page, four weeks a page
  fpNt = null, // New Task as it is being filled in
  fpDocQ = "", // what is typed into Documents' search
  fpLastHtml = "",
  fpSheetKind = "";
const FP_TABS = [
  ["today", "Today"],
  ["docs", "Documents"],
  ["photos", "Photos"],
  ["people", "People"],
  ["sched", "Schedule"],
  ["tasks", "Tasks"],
];
// Alan's folders, in his order (12-16)
// the nine folders and their order are Alan's (src/houserules.js, plan.folders); the keys are this file's
const FP_FOLDERS = ["arch", "lpc", "interior", "millwork", "cd", "mep", "sprink", "struct", "spec"].map((k, i) => [k, HR("plan.folders")[i]]);
const FP_IC = {
  warn: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17.5v.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  prev: '<path d="M15 5l-7 7 7 7"/>',
  next: '<path d="M9 5l7 7-7 7"/>',
  sheet: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/>',
  chat: '<path d="M4 6a2 2 0 012-2h12a2 2 0 012 2v9a2 2 0 01-2 2h-7l-4.5 3.5V17H6a2 2 0 01-2-2z"/>',
  phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z"/>',
};
const fpSvg = (k, n, w) => `<svg viewBox="0 0 24 24" width="${n || 20}" height="${n || 20}" fill="none" stroke="currentColor" stroke-width="${w || 1.9}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FP_IC[k] || FA_IC[k] || ""}</svg>`;
const fpE = (s) => faEsc(s);
const fpJob = () => (DB.projects || []).find((p) => p.id === fpPid) || null;
const fpOnScreen = () => {
  try {
    return faOn() && "project" === faScr;
  } catch (e) {
    return !1;
  }
};
// who sees the schedule (Alan 12-17: foremen, assistant foremen, lead plumbers and electricians, PMs and himself; not
// crew). The platform marks no lead or assistant foreman on a person, so the role decides, and u.faSchedule === true is
// the per-person rule an admin sets for a lead or an assistant foreman.
const FP_SCHED_ROLES = HR("sched.roles");
// the three marks a PM or the owner puts on a crew member on a job (p.leads[uid]); a marked person sees its schedule
const FP_LEAD = { plumber: "Lead Plumber", electric: "Lead Electrician", asst: "Assistant Foreman" };
const fpLeadOf = (p, u) => (p && u && p.leads && FP_LEAD[p.leads[u.id]] ? p.leads[u.id] : "");
const fpMayMark = (u) => !!u && ["pm", "owner"].includes(u.role);
const fpMaySched = (u, p) => !!u && (FP_SCHED_ROLES.includes(u.role) || !0 === u.faSchedule || !!fpLeadOf(p || fpJob(), u));
const fpTabsFor = (u) => FP_TABS.filter(([k]) => "sched" !== k || fpMaySched(u));

// ---- the two new kinds of field flag: to the PM, never on the Raise page's own grid (not enumerable) -------------------
try {
  "undefined" != typeof F_TYPES &&
    (F_TYPES.late ||
      Object.defineProperty(F_TYPES, "late", { value: { n: "Running Late", d: "A phase is running late: the PM moves the dates", to: "pm", hrs: 24, ico: "clock" }, enumerable: !1, configurable: !0 }),
    F_TYPES.done ||
      Object.defineProperty(F_TYPES, "done", { value: { n: "Report Done", d: "A phase is done: the PM marks it on the schedule", to: "pm", hrs: 24, ico: "check" }, enumerable: !1, configurable: !0 }),
    // a changed plan: the PM verifies within one hour, then it is the owner's (fTick); the foreman stopped work
    F_TYPES.planverify ||
      Object.defineProperty(F_TYPES, "planverify", { value: { n: "Verify Plan Change", d: "A revised sheet is posted: the PM verifies it within one hour", to: "pm", hrs: HR("plan.verifyHours"), ico: "ruler" }, enumerable: !1, configurable: !0 }),
    F_TYPES.planstop ||
      Object.defineProperty(F_TYPES, "planstop", { value: { n: "Work Stopped", d: "The foreman stopped work on a changed sheet and waits for the PM", to: "pm", hrs: 1, ico: "flag" }, enumerable: !1, configurable: !0 }));
} catch (e) {}

// ---- dates and words ---------------------------------------------------------------------------------------------------
const fpDay = (d, n) => iso(addDays(d, n));
function fpMonday(d) {
  const x = parse(d),
    w = (x.getDay() + 6) % 7;
  return fpDay(d, -w);
}
const fpShort = (d) => {
  const x = parse(d);
  return x ? x.toLocaleDateString("en-US", { month: "short", day: "numeric" }) : "";
};
function fpClock(hm) {
  const [h, m] = String(hm || "0:0").split(":").map(Number);
  return `${h % 12 || 12}:${String(m || 0).padStart(2, "0")} ${h >= 12 ? "PM" : "AM"}`;
}
const fpFirst = (n) => String(n || "").trim().split(/\s+/)[0] || "";

// ---- the job's records --------------------------------------------------------------------------------------------------
// the schedule's phases the field works from: the build lines (the platform's own field filter, fActive)
const fpIsBuild = (t) => !!t && "build" === (t.track || "build");
const fpPhases = (p) => ((p && p.tasks) || []).filter((t) => fpIsBuild(t) && "milestone" !== t.type);
// a schedule line's name in plain words: an arrow typed into a name reads "to" on the phone (no glyphs on the field app)
const fpName = (t) => String((t && t.name) || "").replace(/\s*[\u2190-\u21ff]\s*/g, " to ");
const fpLine = (p, id) => ((p && p.tasks) || []).find((t) => t.id === id) || null;
function fpPct(t) {
  if (!t) return 0;
  if ("done" === t.status) return 100;
  return Math.max(0, Math.min(100, Math.round(+t.pct || 0)));
}
const fpHold = (t) => !!t && (/^(hold|on-hold|blocked)$/.test(String(t.status || "")) || !!t.blocked);
function fpState(t, td) {
  if (!t) return "";
  if ("done" === t.status) return "done";
  if (fpHold(t)) return "hold";
  if ("in-progress" === t.status || (t.start <= td && fpPct(t) > 0)) return "doing";
  return t.start > td ? "later" : "doing";
}
// people on a line: who it names (a person on the firm, or the sub or trade as written), the subs booked on it, and the
// people its open tasks are on
function fpWhoOn(p, t) {
  const out = [],
    add = (n) => n && !out.includes(n) && out.push(n);
  const o = String(t.owner || "").trim();
  o && !/^(crew|all|tbd|vendor|sub|subs)$/i.test(o) && add(o);
  (((DB.field || {}).subs) || []).filter((s) => s.projectId === p.id && s.taskId === t.id).forEach((s) => add(s.lead ? `${s.vendor}` : s.vendor));
  fpPhaseTasks(p, t).forEach((x) => add(tkFirst(x.owner || x.assignee || "")));
  return out.filter(Boolean);
}
// the schedule lines a task is linked to: rec.link and rec.links[] of kind "sched" (tkBlock and New Task write them),
// and the older kind "task" an action used for a schedule line (actionDue reads it that way)
function fpSchedIds(x) {
  const r = tdyRec(x) || {},
    L = "function" == typeof tkLinks ? tkLinks(r) : [r.link].concat(r.links || []);
  return L.filter((l) => l && ("sched" === l.kind || "task" === l.kind) && l.id).map((l) => l.id);
}
// the one task list, read for a phase: open tasks on the job linked to this phase
function fpPhaseTasks(p, t) {
  try {
    return tkAll({ open: !0 }).filter((x) => x.projectId === p.id && !x.approval && "sched" !== x.kind && fpSchedIds(x).includes(t.id));
  } catch (e) {
    return [];
  }
}
const fpPhotoOk = (x) => !!x && "receipt" !== x.source && !/^receipt/i.test(String(x.caption || ""));
const fpPhotos = (p, taskId) =>
  ((typeof pstAll === "function" ? pstAll() : DB.photos) || [])
    .filter((x) => x && x.projectId === p.id && fpPhotoOk(x) && (!taskId || x.taskId === taskId))
    .slice()
    .sort((a, b) => String(b.at || b.date || "").localeCompare(String(a.at || a.date || "")));
// the field reports on a phase: the two new kinds of field flag
const fpReports = (p, taskId) => (((DB.field || {}).raises) || []).filter((r) => r.projectId === p.id && (!taskId || r.taskId === taskId) && ("late" === r.type || "done" === r.type));
// the job's people: its crew list, its PM and its foreman; the firm's staff only
function fpPeople(p) {
  const ids = [],
    add = (x) => x && x.id && !ids.includes(x.id) && ids.push(x.id);
  (p.team || []).forEach((id) => add((DB.users || []).find((u) => u.id === id)));
  try {
    add(tkJobPm(p));
  } catch (e) {}
  try {
    add(tkJobForeman(p));
  } catch (e) {}
  return ids.map((id) => (DB.users || []).find((u) => u.id === id)).filter((u) => u && !msgIsClient(u) && "function" == typeof tkRankOf && tkRankOf(u) > 0);
}
const fpRoleName = (u, p) => String(FP_LEAD[fpLeadOf(p, u)] || ("undefined" != typeof ROLE_NAMES && ROLE_NAMES[u.role]) || u.role || "").toLowerCase();

// what happens on the job on a day: work running (today only), lines starting, inspections, deliveries, subs, milestones
function fpEvents(p, day, running) {
  const out = [],
    td = today();
  if (running)
    fpPhases(p)
      .filter((t) => "done" !== t.status && t.start <= day && t.end >= day)
      .forEach((t) => {
        const st = fpState(t, td),
          who = fpWhoOn(p, t).slice(0, 2).join(", "),
          pc = fpPct(t);
        out.push({ k: "work", taskId: t.id, title: fpName(t), sub: [who, "hold" === st ? "On hold" : pc ? `${pc}% done` : t.end > day ? `through ${fmt(t.end)}` : "ends today"].filter(Boolean).join(" · "), bad: "hold" === st || t.end < td });
      });
  else
    fpPhases(p)
      .filter((t) => "done" !== t.status && t.start === day)
      .forEach((t) => out.push({ k: "work", taskId: t.id, title: fpName(t), sub: [`Starts`, fpWhoOn(p, t).slice(0, 2).join(", ")].filter(Boolean).join(" · ") }));
  ((p && p.tasks) || []).filter((t) => fpIsBuild(t) && "milestone" === t.type && "done" !== t.status && (t.start === day || t.end === day)).forEach((t) => out.push({ k: "ms", tag: "Milestone", title: fpName(t), sub: "", taskId: "" }));
  (p.inspections || [])
    .filter((i) => i.date === day && !["passed", "failed", "cancelled"].includes(i.status))
    .forEach((i) => out.push({ k: "insp", tag: "Inspection", title: i.name, sub: String(i.status || "").replace(/-/g, " "), taskId: fpLine(p, i.gates) && fpIsBuild(fpLine(p, i.gates)) ? i.gates : "" }));
  (DB.pos || [])
    .filter((po) => po.projectId === p.id && ["issued", "partial"].includes(po.status) && po.expected === day)
    .forEach((po) => out.push({ k: "del", tag: "Delivery", title: po.vendor || "A delivery", sub: po.number || "", taskId: "" }));
  (p.materials || [])
    .filter((m) => m.eta === day && "on-site" !== m.status)
    .forEach((m) => out.push({ k: "del", tag: "Delivery", title: m.name, sub: day === td ? "Due today, not received" : "", bad: day === td, taskId: fpLine(p, m.taskId) && fpIsBuild(fpLine(p, m.taskId)) ? m.taskId : "" }));
  (((DB.field || {}).subs) || [])
    .filter((s) => s.projectId === p.id && s.date === day)
    .forEach((s) => out.push({ k: "sub", tag: "Sub", trade: s.trade || "", st: s.status || "", title: s.vendor, sub: [s.trade, { noshow: "No-show", unconfirmed: "Not confirmed", confirmed: "Confirmed", onsite: "On site" }[s.status] || ""].filter(Boolean).join(" · "), bad: "noshow" === s.status, taskId: fpLine(p, s.taskId) && fpIsBuild(fpLine(p, s.taskId)) ? s.taskId : "" }));
  return out;
}
// who is clocked in on the job now: today's time rows clocked in by now and not clocked out by now (on the app's
// clock), by name (other people's hours are not the field's to see)
function fpOnSite(p) {
  const td = today(),
    now = appNowIso(),
    E = DB.employees || [],
    names = [];
  (DB.time || []).filter((t) => t.date === td && t.projectId === p.id && (!t.in || t.in <= now) && (!t.out || t.out > now)).forEach((t) => {
    const e = E.find((x) => x.id === t.empId);
    e && e.name && !names.includes(e.name) && names.push(e.name);
  });
  return names;
}
// sheets revised today on the job: the register's current revisions issued today
const fpPlanToday = (p) => ("function" == typeof plSheets ? plSheets(p.id, { current: !0 }).filter((s) => s.issuedOn === today()) : []);

// ---- Documents: the register's current sheets and the job's other files, in Alan's folders ------------------------------
const FP_WORDS = [
  ["sprink", /sprinkler|\bfp-\d|fire protection/i],
  ["millwork", /millwork|cabinet|casework|vanity/i],
  ["struct", /struct|flitch|beam|joist|steel|\bs-\d|\bcalc/i],
  ["mep", /\bmep\b|plumb|electric|mechanical|hvac|\b[mep]-\d/i],
  ["lpc", /\blpc\b|landmark|\bl-\d/i],
  ["spec", /spec|cut sheet|data sheet|submittal/i],
  ["interior", /finish|interior|ff&?e|design presentation|deck|rendering/i],
];
function fpFolderOfSheet(s) {
  const words = `${s.number || ""} ${s.title || ""}`,
    set = s.set;
  if ("lpc" === set) return "lpc";
  if ("struct" === set) return "struct";
  if ("spec" === set) return "spec";
  if ("ffe" === set || "deck" === set) return "interior";
  if ("mep" === set) return /sprinkler|\bfp-\d/i.test(words) ? "sprink" : "mep";
  if ("cd" === set) return "cd";
  if ("shop" === set) return /millwork|cabinet|casework/i.test(words) ? "millwork" : (FP_WORDS.find(([, rx]) => rx.test(words)) || ["arch"])[0];
  return "arch"; // sd, dob and anything else drawn by the architect
}
function fpFolderOfFile(f) {
  // the folder the person filed it in (src/fielddoc.js) comes before any guess from its name
  if (f.folder && ("other" === f.folder || FP_FOLDERS.some(([k]) => k === f.folder))) return f.folder;
  const w = `${f.name || ""} ${f.notes || ""}`,
    hit = FP_WORDS.find(([, rx]) => rx.test(w));
  return hit ? hit[0] : "drawing" === f.cat ? "arch" : "other";
}
function fpDocs(p) {
  const sheets = "function" == typeof plSheets ? plSheets(p.id, { current: !0 }) : [],
    fids = new Set(("function" == typeof plDB ? plDB().sheets : []).map((s) => s.fileId).filter(Boolean)),
    files = (p.files || []).filter((f) => f && !fids.has(f.id) && "photo" !== f.cat && "receipt" !== f.cat && !("function" == typeof fileIsMoney && fileIsMoney(f))),
    by = {};
  sheets.forEach((s) => (by[fpFolderOfSheet(s)] = by[fpFolderOfSheet(s)] || []).push({ kind: "sheet", s: s }));
  files.forEach((f) => (by[fpFolderOfFile(f)] = by[fpFolderOfFile(f)] || []).push({ kind: "file", f: f }));
  Object.values(by).forEach((L) => L.sort((a, b) => String(a.s ? a.s.number : a.f.name).localeCompare(String(b.s ? b.s.number : b.f.name), void 0, { numeric: !0 })));
  return by;
}

// ---- open, and the frame's hand-over --------------------------------------------------------------------------------------
function fpOpen(pid, tab) {
  const p = (DB.projects || []).find((x) => x.id === pid);
  if (!p) return void toast("That project is no longer here");
  ("project" !== faScr || fpPid !== pid || fpSub) && faPush();
  (faScr = "project"), (faHostView = ""), (faHostTitle = ""), (faMenuOn = !1), (faSheetOn = !1);
  (fpDocQ = ""), (fpPid = pid), (fpTab = tab && fpTabsFor(faMe()).some(([k]) => k === tab) ? tab : "today"), (fpSub = ""), (fpFolder = ""), (fpPhase = ""), (fpMode = "list"), (fpWeek = 0), (fpNt = null);
  "function" == typeof setCurrent && (!S || S.id !== pid) && setCurrent(pid);
  fpSheetClose();
  fpPlanSweep(p);
  faPark();
  render();
  fpTop();
}
// a screen inside the project: Back returns to the one before
function fpGo(sub, o) {
  faPush();
  fpSub = sub;
  fpDocQ = "";
  o && "folder" in o && (fpFolder = o.folder);
  o && "phase" in o && (fpPhase = o.phase);
  fpSheetClose();
  render();
  fpTop();
}
function fpTop() {
  try {
    document.getElementById("fa-page").scrollTop = 0;
  } catch (e) {}
}
const fpSave = () => ({ pid: fpPid, tab: fpTab, sub: fpSub, folder: fpFolder, phase: fpPhase, mode: fpMode, week: fpWeek, nt: fpNt });
function fpRestore(x) {
  x = x || {};
  (fpDocQ = ""), (fpPid = x.pid || fpPid), (fpTab = x.tab || "today"), (fpSub = x.sub || ""), (fpFolder = x.folder || ""), (fpPhase = x.phase || ""), (fpMode = x.mode || "list"), (fpWeek = x.week || 0), (fpNt = x.nt || null);
  fpSheetClose();
  const p = fpJob();
  p && "function" == typeof setCurrent && (!S || S.id !== p.id) && setCurrent(p.id);
}

// ---- the header -------------------------------------------------------------------------------------------------------
function fpTopHtml(u) {
  const p = fpJob();
  if (!p) return `<div class="fa-title"></div>`;
  const job = msgJobName(p),
    two = (a, b, nocaseA) => `<div class="fp-head"><span class="fp-ht"${nocaseA ? " data-nocase" : ""}>${a}</span><span class="fp-hs">${b}</span></div>`;
  if ("folder" === fpSub) {
    const L = (fpDocs(p)[fpFolder] || []).length,
      name = (FP_FOLDERS.find(([k]) => k === fpFolder) || ["", "Other"])[1];
    const nCh = (fpDocs(p)[fpFolder] || []).filter((x) => x.s && fpChangedWeek(x.s)).length;
    return two(fpE(name), `<span data-nocase>${fpE(job)}</span> · <span>${L}</span> <span>${1 === L ? "item" : "items"}</span>${nCh ? ` · <span data-fp-folder-ch>${nCh}</span> <span>changed this week</span>` : ""}`);
  }
  if ("phase" === fpSub) {
    const t = fpLine(p, fpPhase);
    return two(fpE(t ? fpName(t) : "Phase"), `<span data-nocase>${fpE(job)}</span>`, !0);
  }
  if ("newtask" === fpSub) return two("New Task", `<span data-nocase>${fpE(job)}</span>`);
  if ("plan" === fpSub) return two("A Plan Changed", `<span data-nocase>${fpE(job)}</span>`);
  let h = null;
  try {
    h = siteHours(p);
  } catch (e) {}
  // who to reach on this job, with Call and Chat (Alan, 12-31, docs/design/field/project_proposed_today.png): its PM, or
  // for the PM its foreman. Beside a name the work day is written short, so the line fits a phone.
  const c = fpContact(p, u),
    hm = (x) => fpE(c ? fpClock(x).replace(/\s*[AP]M$/i, "") : fpClock(x)),
    day = h ? `<span>Work day</span> <span data-nocase>${hm(h.start)}</span> <span>to</span> <span data-nocase>${hm(h.end)}</span>` : "",
    who = c ? `<span data-fp-contact="${fpE(c.u.id)}"><span>${c.label}</span> <span data-nocase>${fpE(fpFirst(c.u.name))}</span></span>` : "";
  return two(fpE(job), [who, day].filter(Boolean).join(" · "), !0) + (c ? `${fpCallHtml(c.u.phone, "fa-ib")}<button type="button" class="fa-ib" data-fp-chatwith="${fpE(c.u.id)}" aria-label="Chat">${fpSvg("chat", 22)}</button>` : "");
}
function fpContact(p, u) {
  let pm = null,
    fm = null;
  try {
    pm = tkJobPm(p);
  } catch (e) {}
  try {
    fm = tkJobForeman(p);
  } catch (e) {}
  if (pm && u && pm.id !== u.id) return { u: pm, label: "PM" };
  if (fm && u && fm.id !== u.id) return { u: fm, label: "Foreman" };
  return null;
}
// a Call control: a plain phone link, so the phone's own dialer opens. Nothing when no number is on file.
function fpCallHtml(phone, cls) {
  const d = String(phone || "").replace(/[^\d+]/g, "");
  return d ? `<a class="${cls}" href="tel:${fpE(d)}" data-fp-call aria-label="Call">${fpSvg("phone", 20)}</a>` : "";
}

// ---- the page ---------------------------------------------------------------------------------------------------------
function fpDrawPage(pg, u) {
  const p = fpJob();
  // the PM's hour is checked as the page draws, so a person who stays on the job sees it pass to the owner
  try {
    "function" == typeof fTick && fTick();
  } catch (e) {}
  let html;
  if (!p) html = `<section data-fa-screen="project" data-fp-root><div class="fa-empty">That project is no longer here.</div></section>`;
  else if ("folder" === fpSub) html = `<section data-fa-screen="folder" id="fp-folder" data-fp-root>${fpFolderHtml(p, u)}</section>`;
  else if ("phase" === fpSub) html = `<section data-fa-screen="phase" id="fp-phase" data-fp-root>${fpPhaseHtml(p, u)}</section>`;
  else if ("newtask" === fpSub) html = `<section data-fa-screen="newtask" id="fp-newtask" data-fp-root>${fpNewTaskHtml(p, u)}</section>`;
  else if ("plan" === fpSub) html = `<section data-fa-screen="plan" id="fp-plan" data-fp-root>${fpPlanHtml(p, u)}</section>`;
  else {
    const tabs = fpTabsFor(u);
    tabs.some(([k]) => k === fpTab) || (fpTab = "today");
    // one number per label: Documents counts the changed sheets Today's alert counts, Tasks counts Needs You
    const nT = { docs: fpPlanRows(p, u).length, tasks: tkMineOpen(u.id).filter((t) => t.projectId === p.id).length };
    const body = { today: fpTodayHtml, docs: fpDocsHtml, photos: fpPhotosHtml, people: fpPeopleHtml, sched: fpSchedHtml, tasks: fpTasksHtml }[fpTab](p, u);
    html = `<section data-fa-screen="project" id="fp-project" data-fp-root><div class="fp-tabs" role="tablist" aria-label="Project">${tabs
      .map(([k, l]) => `<button type="button" role="tab" class="fp-tab${k === fpTab ? " on" : ""}" data-fp-tab="${k}" aria-selected="${k === fpTab}"><span class="fp-tl">${l}</span>${nT[k] ? `<i class="fp-tn" data-fp-tabn="${k}">${nT[k]}</i>` : ""}</button>`)
      .join("")}</div><div id="fp-body" data-fp-on="${fpTab}">${body}</div></section>`;
  }
  // the bottom menu stays on the job's tabs, so Create works from inside the job; a screen inside it (a folder, a phase,
  // a form) keeps the whole height (Alan, 12-31: "go with your recommendations")
  document.body.classList.toggle("fp-sub", !p || !!fpSub);
  if (html !== fpLastHtml || !pg.querySelector("[data-fp-root]")) {
    pg.innerHTML = html;
    fpLastHtml = html;
    try {
      "function" == typeof pstFill && pstFill(pg);
    } catch (e) {}
  }
  p && ("folder" === fpSub || (!fpSub && "docs" === fpTab)) && fpDocsFill();
  pg.hidden = !1;
}

// ---- small pieces ---------------------------------------------------------------------------------------------------------
const fpCard = (head, inner, attrs) => `<div class="fp-card"${attrs || ""}>${head ? `<div class="fp-ch">${head}</div>` : ""}${inner}</div>`;
const fpCnt = (n, attr) => `<span class="fp-n"${attr || ""}>${n}</span>`;
function fpRow(o) {
  // a row that opens something is a button with a chevron; one that does not is plain
  const inner = `<span class="fp-mid"><span class="fp-rt"${o.nocase ? " data-nocase" : ""}>${o.title}</span>${o.sub ? `<span class="fp-rs${o.bad ? " bad" : ""}">${o.sub}</span>` : ""}</span>${o.tag ? `<span class="fp-tag${o.tagCls ? " " + o.tagCls : ""}">${o.tag}</span>` : ""}${o.right ? `<span class="fp-right">${o.right}</span>` : ""}`;
  return o.attrs ? `<button type="button" class="fp-row"${o.attrs}>${inner}<span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>` : `<div class="fp-row"${o.plain || ""}>${inner}</div>`;
}
const fpEmpty = (t) => `<div class="fp-none">${t}</div>`;

// ---- Today (Alan, 12-31: the picture docs/design/field/project_proposed_today.png) ---------------------------------------
// One flat list on the grey ground: what is wrong, what needs the person, who is here, what is being worked on, what
// is coming. Each running phase is listed once: here when someone is on it today, otherwise one tap away in Schedule.
// who sees when others clocked in and who has not come: the people who run the job. Crew see who is on site, by name.
const fpSeesTimes = (u) => !!u && ["pm", "owner", "foreman"].includes(u.role);
const fptSec = (t, n, attr) => `<div class="fpt-sec"><b>${t}</b>${null != n && "" !== n ? `<span class="fpt-n"${attr || ""}>${n}</span>` : ""}</div>`;
const fptList = (rows, attr, cls) => `<div class="fpt-list${cls ? " " + cls : ""}"${attr || ""}>${rows}</div>`;
function fptRow(o) {
  const inner = `${o.lead || ""}<span class="fpt-mid"><span class="fpt-rt"${o.nocase ? " data-nocase" : ""}>${o.title}</span>${o.sub ? `<span class="fpt-rs${o.subCls ? " " + o.subCls : ""}">${o.sub}</span>` : ""}</span>${o.right || ""}`;
  return o.attrs ? `<button type="button" class="fpt-row"${o.attrs}>${inner}<span class="fa-chev">${faSvg("chev", 16, 2)}</span></button>` : `<div class="fpt-row"${o.plain || ""}>${inner}${o.tail || ""}</div>`;
}
const fpRunning = (p) => {
  const td = today();
  return fpPhases(p).filter((t) => "done" !== t.status && t.start <= td && t.end >= td);
};
// who is on the job today: the people clocked in on it (in, or left), the firm's people named on a phase running today
// who have not clocked in, and the subs booked for today. Read from the time rows, the schedule and the sub bookings.
function fpHere(p) {
  const td = today(),
    now = appNowIso(),
    E = DB.employees || [],
    U = DB.users || [],
    rows = [],
    byEmp = {};
  (DB.time || [])
    .filter((t) => t.date === td && t.projectId === p.id && (!t.in || t.in <= now))
    .forEach((t) => {
      const e = E.find((x) => x.id === t.empId);
      if (!e || !e.name) return;
      const inNow = !t.out || t.out > now,
        r = byEmp[e.id];
      if (r) return void (inNow ? ((r.st = "in"), (r.at = t.in || r.at)) : "left" === r.st && t.out > r.at && (r.at = t.out));
      rows.push((byEmp[e.id] = { k: "p", name: e.name, usr: U.find((x) => x.empId === e.id) || U.find((x) => x.name === e.name) || null, st: inNow ? "in" : "left", at: (inNow ? t.in : t.out) || "" }));
    });
  const team = fpPeople(p),
    first = (n) => fpFirst(n).toLowerCase();
  fpRunning(p).forEach((t) =>
    [String(t.owner || "")].concat(fpPhaseTasks(p, t).map((x) => x.owner || x.assignee || "")).forEach((n) => {
      const m = n && team.find((x) => first(x.name) === first(n));
      m && !rows.some((r) => "p" === r.k && ((r.usr && r.usr.id === m.id) || r.name === m.name)) && rows.push({ k: "p", name: m.name, usr: m, st: "due", at: "" });
    }),
  );
  (((DB.field || {}).subs) || [])
    .filter((s) => s.projectId === p.id && s.date === td)
    .forEach((s) => rows.some((r) => "s" === r.k && r.name === s.vendor && r.what === (s.trade || "")) || rows.push({ k: "s", name: s.vendor, what: s.trade || "", phone: s.phone || "", st: { onsite: "in", confirmed: "due", unconfirmed: "warn", noshow: "miss" }[s.status] || "due" }));
  const ord = ["in", "due", "warn", "miss", "left"];
  return rows.map((r, i) => [r, i]).sort((a, b) => ord.indexOf(a[0].st) - ord.indexOf(b[0].st) || a[1] - b[1]).map((x) => x[0]);
}
function fpHereHtml(p, u) {
  const boss = fpSeesTimes(u),
    all = fpHere(p),
    L = boss ? all : all.filter((r) => "in" === r.st),
    nIn = all.filter((r) => "in" === r.st).length;
  if (!L.length) return "";
  const at = (r) => (boss && r.at ? ` <span data-nocase>${fpE(fpClock(String(r.at).slice(11, 16)))}</span>` : ""),
    say = (r) =>
      "s" === r.k
        ? { in: "On site", due: "Expected", warn: "Not confirmed", miss: "No-show" }[r.st]
        : "in" === r.st
          ? boss && r.at
            ? "Since"
            : "On site"
          : "left" === r.st
            ? "Left"
            : "Not in yet",
    what = (r) => ("s" === r.k ? `<span>Sub</span>${r.what ? `, <span data-nocase>${fpE(r.what)}</span>` : ""}` : r.usr ? `<span>${fpE(FP_LEAD[fpLeadOf(p, r.usr)] || ("undefined" != typeof ROLE_NAMES && ROLE_NAMES[r.usr.role]) || "")}</span>` : ""),
    // Call, on the people who are not here: the phone's dialer, or their chat when no number is on file
    reach = (r) => {
      if (!boss || "in" === r.st || "left" === r.st || (r.usr && r.usr.id === u.id)) return "";
      return fpCallHtml("s" === r.k ? r.phone : r.usr && r.usr.phone, "fpt-ic") || (r.usr ? `<button type="button" class="fpt-ic" data-fp-chatwith="${fpE(r.usr.id)}" aria-label="Chat">${fpSvg("chat", 20)}</button>` : "");
    },
    tails = L.map(reach),
    pad = tails.some(Boolean);
  return (
    fptSec("Here Today", boss ? `<span>${nIn}</span> <span>of</span> <span>${L.length}</span>` : `${L.length}`, " data-fp-here-n") +
    fptList(
      L.map((r, i) =>
        fptRow({
          lead: `<span class="fpt-dot ${r.st}"></span>`,
          title: fpE(r.name),
          nocase: !0,
          sub: what(r),
          right: `<span class="fpt-st ${r.st}"><span>${say(r)}</span>${"p" === r.k && ("in" === r.st || "left" === r.st) ? at(r) : ""}</span>`,
          tail: tails[i] || (pad ? `<span class="fpt-ic0"></span>` : ""),
          plain: ` data-fp-here="${r.st}"`,
        }),
      ).join(""),
      " data-fp-onsite",
    )
  );
}
function fpTodayHtml(p, u) {
  const td = today(),
    sched = fpMaySched(u),
    out = [];
  // a changed plan, first: one changed sheet is named in the alert and is a tap to that page; several are a row each.
  // Review opens who saw it and what to do
  const P = fpPlanRows(p, u);
  if (P.length) {
    const nCh = P.reduce((a, x) => a + fpChanges(x).length, 0),
      unv = P.filter((x) => !fpVerified(x)).length,
      one = 1 === P.length ? P[0] : null,
      state = `<span>${unv ? "not verified yet" : "verified"}</span>`,
      mid = one
        ? `<button type="button" class="fpt-am" data-fp-review data-fp-plansheet="${fpE(one.id)}"><b><span>A plan changed</span></b><span class="fpt-al" data-nocase>${fpE(one.number)}, ${fpE(String(one.title || "").replace(/\s*\u2014\s*/g, ", "))}</span><span class="fpt-al"><span>Rev</span> <span data-nocase>${fpE(one.rev)}</span>, ${state}</span></button>`
        : `<div class="fpt-am"><b><span>A plan changed</span></b><span class="fpt-al">${fpPlanCount(nCh, P.length)}</span><span class="fpt-al">${state}</span></div>`;
    out.push(
      `<div class="fp-plan fpt-plan" data-fp-planchange="${P.length}"><div class="fpt-alert"><span class="fp-al-i">${fpSvg("warn", 22)}</span>${mid}<button type="button" class="fp-btn fp-primary" data-fp-planopen data-fp-primary>Review</button></div>${one ? "" : P.map((x) => fpPlanSheetRow(x)).join("")}</div>`,
    );
  }
  // what is put on the person on this job, and what is offered to them. The job's name is not repeated inside the job
  const mine = tkMineOpen(u.id).filter((t) => t.projectId === p.id),
    offers = ("function" == typeof tkOfferedToMe ? tkOfferedToMe(u.id) : []).filter((t) => t.projectId === p.id && !t.approval),
    inJob = (t) => Object.assign({}, t, { key: t.key || t2Key(t), project: "" });
  mine.length && out.push(fptSec("Needs You", mine.length, " data-fp-mine-n") + fptList(mine.map((t) => tkRowOpenHtml(inJob(t), { meta: fpTaskPhaseName(p, t) })).join(""), " data-fp-mine", "fp-tk"));
  offers.length && out.push(fptSec("Offered to You", offers.length) + fptList(offers.map(fpOfferHtml).join(""), " data-fp-offers", "fp-tk"));
  // the PM and the owner: what the field reported on this job's phases and is not answered yet
  if (["pm", "owner"].includes(u.role)) {
    const R = fpReports(p).concat(fpPlanFlags(p, u)).filter((r) => !["answered", "closed"].includes(r.status));
    R.length &&
      out.push(
        fptSec("From the Field", R.length) +
          fptList(
            R.map((r) => {
              const t = fpLine(p, r.taskId),
                by = `<span data-nocase>${fpE(r.by || "")}</span> · <span data-nocase>${fpE(stampText(r.at))}</span>`;
              if (fpIsPlanFlag(r))
                return fptRow({ title: `<span>${fpE(F_TYPES[r.type].n)}</span>: <span data-nocase>${fpE(r.sheet || "")}</span>`, sub: `${by}${r.escalated ? " · <span>past one hour</span>" : ""}`, subCls: r.escalated ? "bad" : "", attrs: ` data-fp-planopen data-fp-planflag="${fpE(r.type)}"` });
              return fptRow({ title: `<span>${fpE(F_TYPES[r.type].n)}</span>: <span data-nocase>${fpE(fpName(t))}</span>`, sub: by, attrs: t ? ` data-fp-row="${fpE(t.id)}"` : "" });
            }).join(""),
          ),
      );
  }
  // who is here
  out.push(fpHereHtml(p, u));
  // what is due today that is not a phase: an inspection, a delivery, a milestone
  const E = fpEvents(p, td, !0),
    due = E.filter((x) => ["insp", "del", "ms"].includes(x.k));
  due.length &&
    out.push(
      fptSec("Due Today", due.length) +
        fptList(
          due
            .map((x) =>
              fptRow({ title: fpE(x.title), nocase: !0, sub: [`<span>${x.tag}</span>`, x.sub ? `<span${"insp" === x.k ? "" : " data-nocase"}>${fpE(x.sub)}</span>` : ""].filter(Boolean).join(", "), subCls: x.bad ? "bad" : "", attrs: sched && x.taskId ? ` data-fp-day="${x.k}" data-fp-row="${fpE(x.taskId)}"` : "", plain: ` data-fp-day="${x.k}"` }),
            )
            .join(""),
        ),
    );
  // the work: the phases running today with someone on them; the rest are one tap away in Schedule, not listed twice
  const run = fpRunning(p).map((t) => ({ t: t, who: fpWhoOn(p, t) })),
    on = run.filter((x) => x.who.length),
    W = on.length ? on : run,
    rest = run.length - W.length,
    more = (n, words, key) => {
      const inner = `<span class="fpt-mid"><span class="fpt-rs"><span data-fp-more-n>${n}</span> <span>${words}</span></span></span>`;
      return sched ? `<button type="button" class="fpt-row fpt-more" data-fp-goto="sched" data-fp-more="${key}">${inner}<b><span>Schedule</span></b><span class="fa-chev">${faSvg("chev", 16, 2)}</span></button>` : `<div class="fpt-row fpt-more" data-fp-more="${key}">${inner}</div>`;
    };
  out.push(
    fptSec("Work Today", W.length, " data-fp-work-n") +
      fptList(
        W.length
          ? W.map((x) => {
              const pc = fpPct(x.t),
                hold = "hold" === fpState(x.t, td);
              return fptRow({
                title: fpE(fpName(x.t)),
                nocase: !0,
                sub: [x.who.length ? `<span data-nocase>${fpE(x.who.slice(0, 2).join(", "))}</span>` : `<span>through</span> <span data-nocase>${fpE(fmt(x.t.end))}</span>`, hold ? "<span>On hold</span>" : ""].filter(Boolean).join(" · "),
                subCls: hold ? "warn" : "",
                right: `<span class="fpt-pc"><b data-nocase>${pc}%</b><i><u style="width:${pc}%"></u></i></span>`,
                attrs: sched ? ` data-fp-day="work" data-fp-row="${fpE(x.t.id)}"` : "",
                plain: ` data-fp-day="work"`,
              });
            }).join("") + (rest > 0 ? more(rest, 1 === rest ? "more phase running" : "more phases running", "work") : "")
          : `<div class="fpt-row"><span class="fpt-mid"><span class="fpt-rs">Nothing on the schedule today</span></span></div>`,
        " data-fp-work",
      ),
  );
  // coming up: the next seven days, for the people who see the schedule. Three here, the rest in Schedule
  if (sched) {
    const C = [];
    for (let i = 1; i <= 7; i++) {
      const d = fpDay(td, i);
      fpEvents(p, d, !1).forEach((x) => C.push(Object.assign({ day: d }, x)));
    }
    const SUB = { confirmed: ["Confirmed", "ok"], unconfirmed: ["Not confirmed", "warn"], noshow: ["No-show", "miss"], onsite: ["On site", "ok"] };
    C.length &&
      out.push(
        fptSec("Coming Up") +
          fptList(
            C.slice(0, 3)
              .map((x) => {
                const st = "sub" === x.k ? SUB[x.st] : null;
                return fptRow({
                  lead: `<span class="fpt-dy" data-nocase>${fpE(fmtL(x.day))}</span>`,
                  title: fpE(x.title),
                  nocase: !0,
                  sub: "sub" === x.k ? `<span>Sub</span>${x.trade ? `, <span data-nocase>${fpE(x.trade)}</span>` : ""}` : "work" === x.k ? `<span>${fpE(x.sub || "")}</span>` : [`<span>${x.tag || ""}</span>`, x.sub ? `<span>${fpE(x.sub)}</span>` : ""].filter(Boolean).join(", "),
                  right: st ? `<span class="fpt-st ${st[1]}"><span>${st[0]}</span></span>` : "",
                  attrs: x.taskId ? ` data-fp-up data-fp-row="${fpE(x.taskId)}"` : "",
                  plain: " data-fp-up",
                });
              })
              .join("") + (C.length > 3 ? more(C.length - 3, "more this week and next", "up") : ""),
            " data-fp-coming",
          ),
      );
  }
  return out.join("");
}
function fpOfferHtml(t) {
  const H = t.handoff || {},
    k = fpE(t.key);
  return `<div class="tkr-row fa-offer" data-tkopen="${k}" role="button" tabindex="0"><div class="tkr-mid"><b data-nocase>${fpE(t.title || "")}</b><span class="tkr-m"><span>Offered by</span> <span data-nocase>${fpE(tkFirst(H.by || H.from || "someone"))}</span></span></div><div class="fa-offer-acts"><button type="button" class="btn" data-tkoffacc="${k}">Accept</button><button type="button" class="btn" data-tkoffdec="${k}">Decline</button></div></div>`;
}
function fpTaskPhaseName(p, t) {
  const id = fpSchedIds(t)[0],
    l = id && fpLine(p, id);
  return l ? fpName(l) : "";
}

// ---- Documents (6) and a folder (6b) ------------------------------------------------------------------------------------
// ---- Documents (Alan, 01-01: the picture docs/design/field/project_proposed_docs.png) -----------------------------------
// What changed this week first, each a tap to that sheet; a search across the job's sheets and files; his nine folders
// in his order. The list under the search is filled after the page draws (fpDocsFill), so typing never redraws the field.
const FP_DOC_DAYS = 7; // "changed this week": issued in the last seven days, today included
const fpChangedWeek = (s) => !!s && !!s.issuedOn && s.issuedOn <= today() && s.issuedOn >= fpDay(today(), 1 - FP_DOC_DAYS);
// waiting on the PM: a sheet the field was told about (or issued today) that is not verified yet
const fpWaits = (s) => !!s && (s.issuedOn === today() || !!s.told) && !fpVerified(s);
const fpFolderName = (k) => (FP_FOLDERS.find(([x]) => x === k) || ["", "Other"])[1];
const fpDocDay = (d) => (d === today() ? "<span>Today</span>" : `<span data-nocase>${fpE(fpChangedWeek({ issuedOn: d }) ? fmtL(d) : fpShort(d))}</span>`);
const fpChangedFirst = (a, b) => (b.issuedOn === today()) - (a.issuedOn === today()) || String(b.issuedOn || "").localeCompare(String(a.issuedOn || "")) || String(a.number).localeCompare(String(b.number), void 0, { numeric: !0 });
function fpdSearchHtml(hint) {
  return `<div class="fpd-srch"><label class="fpd-sf">${faSvg("search", 18, 2)}<input type="search" id="fp-docq" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" placeholder="${hint}" aria-label="${hint}"><button type="button" class="fpd-clr" data-fp-docclr aria-label="Clear" hidden>${fpSvg("close", 18, 2)}</button></label></div>`;
}
function fpdSheetRow(s, folder) {
  const w = fpWaits(s);
  return `<button type="button" class="fpt-row fpd-row" data-fp-sheet="${fpE(s.id)}"${w ? " data-fp-waits" : ""}><span class="fpd-num${w ? " ch" : ""}" data-nocase>${fpE(s.number)}</span><span class="fpt-mid"><span class="fpt-rt" data-nocase>${fpE(String(s.title || "").replace(/\s*\u2014\s*/g, ", "))}</span><span class="fpt-rs"><span>Rev</span> <span data-nocase>${fpE(s.rev)}</span> · ${fpDocDay(s.issuedOn)}${folder ? ` · <span>${fpE(fpFolderName(folder))}</span>` : ""}</span></span>${w ? `<span class="fpt-st warn"><span>Not verified</span></span>` : ""}<span class="fa-chev">${faSvg("chev", 16, 2)}</span></button>`;
}
function fpdFileRow(f, folder) {
  return `<button type="button" class="fpt-row fpd-row" data-fp-file="${fpE(f.id)}"><span class="fpd-num">${fpSvg("sheet", 18)}</span><span class="fpt-mid"><span class="fpt-rt" data-nocase>${fpE(String(f.name || "").replace(/\s*\u2014\s*/g, ", "))}</span><span class="fpt-rs"><span data-nocase>${fpE((f.fromField && f.by ? String(f.by).split(" ")[0] + " · " : "") + fpShort(f.date))}</span>${folder ? ` · <span>${fpE(fpFolderName(folder))}</span>` : ""}</span></span><span class="fa-chev">${faSvg("chev", 16, 2)}</span></button>`;
}
const fpdRow = (x, folder) => ("sheet" === x.kind ? fpdSheetRow(x.s, folder) : fpdFileRow(x.f, folder));
// what the search finds: every word typed is in the sheet's number or title, or the file's name
function fpDocFind(L, q) {
  const W = String(q || "").toLowerCase().split(/\s+/).filter(Boolean);
  if (!W.length) return L;
  return L.filter((x) => {
    const h = (x.s ? `${x.s.number} ${x.s.title}` : `${x.f.name}`).toLowerCase();
    return W.every((w) => h.includes(w));
  });
}
function fpDocsHtml(p) {
  const may = "function" == typeof plCanIssue && plCanIssue();
  return `${may ? `<div class="fp-top-acts"><button type="button" class="fp-btn" data-fp-newrev>${fpSvg("plus", 18, 2.2)}<span>New Revision</span></button></div>` : ""}${fpdSearchHtml("Search sheets and files")}<div id="fp-docres"></div>`;
}
function fpDocsBodyHtml(p) {
  const by = fpDocs(p),
    F = FP_FOLDERS.concat((by.other || []).length ? [["other", "Other"]] : []),
    all = [];
  F.forEach(([k]) => (by[k] || []).forEach((x) => all.push(Object.assign({ folder: k }, x))));
  if (fpDocQ.trim()) {
    const hit = fpDocFind(all, fpDocQ);
    return fptSec("Results", hit.length, " data-fp-results-n") + fptList(hit.length ? hit.map((x) => fpdRow(x, x.folder)).join("") : `<div class="fpt-row"><span class="fpt-mid"><span class="fpt-rs">Nothing matches</span></span></div>`, " data-fp-results");
  }
  const ch = all.filter((x) => x.s && fpChangedWeek(x.s)).sort((a, b) => fpChangedFirst(a.s, b.s));
  return (
    (ch.length ? fptSec("Changed This Week", ch.length, " data-fp-changed-n") + fptList(ch.map((x) => fpdSheetRow(x.s, x.folder)).join(""), " data-fp-changed") : "") +
    fptSec("Folders", all.length, " data-fp-docs-n") +
    fptList(
      F.map(([k, l]) => {
        const L = by[k] || [],
          n = L.length,
          c = L.filter((x) => x.s && fpChangedWeek(x.s)).length;
        return n
          ? `<button type="button" class="fpt-row fpd-fo" data-fp-folder="${k}"><span class="fpt-mid"><span class="fpt-rt">${l}</span></span>${c ? `<span class="fpt-st warn" data-fp-folder-chn="${c}"><span>${c}</span> <span>changed</span></span>` : ""}<span class="fpd-ct" data-fp-n="${n}" data-nocase>${n}</span><span class="fa-chev">${faSvg("chev", 16, 2)}</span></button>`
          : `<div class="fpt-row fpd-fo empty" data-fp-folder-empty="${k}"><span class="fpt-mid"><span class="fpt-rt">${l}</span></span><span class="fpd-ct none" data-fp-n="0"><span>None yet</span></span><span class="fpd-nochev"></span></div>`;
      }).join(""),
      " data-fp-folders",
    )
  );
}
function fpFolderHtml(p) {
  return `${fpdSearchHtml("Search in this folder")}<div id="fp-docres"></div>`;
}
// a folder: what changed first (today, then this week), then by number
function fpFolderBodyHtml(p) {
  const L = (fpDocs(p)[fpFolder] || []).slice(),
    rank = (x) => (x.s && fpChangedWeek(x.s) ? 0 : 1);
  if (!L.length) return fptList(`<div class="fpt-row"><span class="fpt-mid"><span class="fpt-rs">Nothing filed here yet</span></span></div>`);
  const S = L.map((x, i) => [x, i]).sort((a, b) => rank(a[0]) - rank(b[0]) || (0 === rank(a[0]) ? fpChangedFirst(a[0].s, b[0].s) : a[1] - b[1])).map((x) => x[0]),
    hit = fpDocFind(S, fpDocQ);
  return fptList(hit.length ? hit.map((x) => fpdRow(x, "")).join("") : `<div class="fpt-row"><span class="fpt-mid"><span class="fpt-rs">Nothing matches</span></span></div>`, " data-fp-folder-rows");
}
function fpDocsFill() {
  const el = document.getElementById("fp-docres"),
    p = fpJob();
  if (!el || !p) return;
  const q = document.getElementById("fp-docq");
  q && q.value !== fpDocQ && document.activeElement !== q && (q.value = fpDocQ);
  const clr = document.querySelector("#fa-page [data-fp-docclr]");
  clr && (clr.hidden = !fpDocQ);
  const html = "folder" === fpSub ? fpFolderBodyHtml(p) : fpDocsBodyHtml(p);
  el.__fpHtml !== html && ((el.innerHTML = html), (el.__fpHtml = html));
}
document.addEventListener("input", (e) => {
  const t = e.target;
  t && "fp-docq" === t.id && fpOnScreen() && ((fpDocQ = t.value || ""), fpDocsFill());
});

// ---- Photos -----------------------------------------------------------------------------------------------------------
// Photos, grouped by the day each was taken, newest day first (Alan, 2027-01-01: "Photos should be grouped by date")
function fpPhotosHtml(p) {
  const L = fpPhotos(p);
  if (!L.length) return fpCard("", fpEmpty("No photos on this job yet"));
  const td = today(),
    yd = fpDay(td, -1),
    days = [],
    by = {};
  L.forEach((x) => {
    const d = /^\d{4}-\d{2}-\d{2}/.test(String(x.at || x.date || "")) ? String(x.at || x.date).slice(0, 10) : "";
    by[d] || ((by[d] = []), days.push(d));
    by[d].push(x);
  });
  days.sort((a, b) => (a && b ? b.localeCompare(a) : a ? -1 : b ? 1 : 0));
  const name = (d) => (!d ? "<span>No date</span>" : `${d === td ? "<span>Today</span>, " : d === yd ? "<span>Yesterday</span>, " : ""}<span data-nocase>${fpE(fmtL(d))}${d.slice(0, 4) === td.slice(0, 4) ? "" : ", " + d.slice(0, 4)}</span>`);
  return days.map((d) => `<div class="fpt-sec" data-fp-photos-day="${fpE(d)}"><b>${name(d)}</b><span class="fpt-n" data-fp-photos-n>${by[d].length}</span></div><div class="fpt-gridwrap">${fpGrid(by[d])}</div>`).join("");
}
const fpGrid = (L) =>
  `<div class="fp-grid">${L.map((x) => `<button type="button" class="fp-ph" data-fp-photo="${fpE(x.id)}" aria-label="Photo: ${fpE(x.caption || "")}"><img data-pstimg="${fpE(x.id)}|thumb" alt=""></button>`).join("")}</div>`;

// ---- People -------------------------------------------------------------------------------------------------------------
// People, to the standard (Alan, 01-02: "you can do these things without asking me"): one flat list of the job's own
// people, a green dot on whoever is clocked in on it now, Chat on each, Call for those who run the job; then the subs
// on the job with their lead, for those who run it.
function fpSubsOf(p) {
  const out = [];
  (((DB.field || {}).subs) || [])
    .filter((x) => x.projectId === p.id && x.vendor)
    .forEach((x) => {
      const r = out.find((y) => y.vendor === x.vendor);
      r ? ((r.phone = r.phone || x.phone || ""), (r.lead = r.lead || x.lead || ""), (r.trade = r.trade || x.trade || "")) : out.push({ vendor: x.vendor, trade: x.trade || "", lead: x.lead || "", phone: x.phone || "" });
    });
  return out.sort((a, b) => a.vendor.localeCompare(b.vendor));
}
function fpPeopleHtml(p, u) {
  const L = fpPeople(p),
    mark = fpMayMark(u),
    boss = fpSeesTimes(u);
  if (!L.length) return fptList(`<div class="fpt-row"><span class="fpt-mid"><span class="fpt-rs">Nobody is on this job's crew yet</span></span></div>`);
  const inNow = fpHere(p).filter((r) => "p" === r.k && "in" === r.st),
    isIn = (x) => inNow.some((r) => (r.usr && r.usr.id === x.id) || r.name === x.name),
    // a role is a label: Title Case
    role = (x) => String(FP_LEAD[fpLeadOf(p, x)] || ("undefined" != typeof ROLE_NAMES && ROLE_NAMES[x.role]) || x.role || "").replace(/(^|[\s/-])([a-z])/g, (m, a, b) => a + b.toUpperCase()),
    rows = L.map((x) => {
      const me = x.id === u.id,
        on = isIn(x),
        lead = fpLeadOf(p, x),
        // a PM or the owner marks a crew member lead plumber, lead electrician or assistant foreman on this job
        sel =
          mark && "crew" === x.role
            ? `<select class="fp-leadsel" data-fp-lead="${fpE(x.id)}" aria-label="Mark on this job: ${fpE(x.name)}">${[["", "Crew"]]
                .concat(Object.entries(FP_LEAD))
                .map(([k, l]) => `<option value="${k}"${k === lead ? " selected" : ""}>${l}</option>`)
                .join("")}</select>`
            : "",
        reach = me ? "" : `${boss ? fpCallHtml(x.phone, "fpt-ic") : ""}<button type="button" class="fpt-ic" data-fp-chatwith="${fpE(x.id)}" aria-label="Message ${fpE(x.name)}">${fpSvg("chat", 20)}</button>`;
      return fptRow({
        lead: `<span class="fpt-dot${on ? " in" : ""}"${on ? " data-fp-on-site" : ""}></span>`,
        title: `<span data-nocase>${fpE(x.name)}</span>${me ? " <span>(you)</span>" : ""}`,
        sub: `<span data-fp-rolename>${fpE(role(x))}</span>${on ? ` · <span class="fpp-on">On site</span>` : ""}`,
        tail: sel + reach,
        plain: ` data-fp-person="${fpE(x.id)}"`,
      });
    }).join(""),
    S = boss ? fpSubsOf(p) : [],
    subs = S.map((x) =>
      fptRow({
        lead: `<span class="fpt-dot"></span>`,
        title: fpE(x.vendor),
        nocase: !0,
        sub: [x.trade ? `<span data-nocase>${fpE(x.trade)}</span>` : "", x.lead ? `<span data-nocase>${fpE(x.lead)}</span>` : ""].filter(Boolean).join(" · "),
        tail: fpCallHtml(x.phone, "fpt-ic"),
        plain: ` data-fp-subrow`,
      }),
    ).join("");
  return fptSec("Team", L.length, " data-fp-people-n") + fptList(rows, " data-fp-people") + (S.length ? fptSec("Subs", S.length, " data-fp-subs-n") + fptList(subs, " data-fp-subs") : "");
}
function fpLeadSet(uid, k) {
  const p = fpJob(),
    me = faMe(),
    x = (DB.users || []).find((y) => y.id === uid);
  if (!p || !x || !fpMayMark(me)) return void toast("A PM or the owner marks a lead");
  const was = fpLeadOf(p, x);
  k = FP_LEAD[k] ? k : "";
  if (was === k) return;
  p.leads = p.leads || {};
  k ? (p.leads[uid] = k) : delete p.leads[uid];
  try {
    audit("team", p.id, "lead mark", was ? FP_LEAD[was] : "Crew", k ? FP_LEAD[k] : "Crew", `${x.name} on ${msgJobName(p)}`);
  } catch (e) {}
  save();
  const pid = p.id;
  render();
  toast(k ? `${x.name} is ${FP_LEAD[k].toLowerCase()} on ${msgJobName(p)} and sees its schedule` : `${x.name} is crew on ${msgJobName(p)} again and does not see its schedule`, () => fpOpen(pid, "people"));
}

// ---- Schedule: List (6f) and Timeline (6g) -------------------------------------------------------------------------------
function fpSchedHtml(p, u) {
  const sw = `<div class="fp-seg" role="tablist" aria-label="Schedule view">${[
    ["list", "List"],
    ["timeline", "Timeline"],
  ]
    .map(([k, l]) => `<button type="button" role="tab" data-fp-mode="${k}" aria-selected="${k === fpMode}" class="${k === fpMode ? "on" : ""}">${l}</button>`)
    .join("")}</div>`;
  return sw + ("timeline" === fpMode ? fpTimelineHtml(p) : fpListHtml(p));
}
function fpListHtml(p) {
  const td = today(),
    tm = fpDay(td, 1),
    sun = fpDay(fpMonday(td), 6),
    nextMon = fpDay(fpMonday(td), 7),
    nextSun = fpDay(nextMon, 6),
    groups = [
      ["today", `<span>Today</span> · <span>${fpE(fmtL(td))}</span>`, [[td, !0]]],
      ["tomorrow", `<span>Tomorrow</span> · <span>${fpE(fmtL(tm))}</span>`, [[tm, !1]]],
      ["week", "<span>Later This Week</span>", []],
      ["next", "<span>Next Week</span>", []],
    ];
  for (let d = fpDay(tm, 1); d <= sun; d = fpDay(d, 1)) groups[2][2].push([d, !1]);
  for (let d = nextMon; d <= nextSun; d = fpDay(d, 1)) d > tm && groups[3][2].push([d, !1]);
  const cards = groups
    .map(([k, head, days]) => {
      const E = days.flatMap(([d, run]) => fpEvents(p, d, run).map((x) => Object.assign({ day: d }, x)));
      if (!E.length) return "";
      const showDay = "week" === k || "next" === k;
      return fpCard(
        head,
        E.map((x) => {
          const sub = [showDay ? `<span>${fpE(fmtL(x.day))}</span>` : "", x.sub ? `<span>${fpE(x.sub)}</span>` : ""].filter(Boolean).join(" · ");
          return x.taskId ? fpRow({ title: fpE(x.title), nocase: !0, sub: sub, bad: x.bad, tag: x.tag || "", attrs: ` data-fp-row="${fpE(x.taskId)}"` }) : fpRow({ title: fpE(x.title), nocase: !0, sub: sub, bad: x.bad, tag: x.tag || "", plain: " data-fp-ev" });
        }).join(""),
        ` data-fp-when="${k}"`,
      );
    })
    .join("");
  return cards || fpCard("", fpEmpty("Nothing on the schedule in the next two weeks"));
}
function fpTimelineHtml(p) {
  const td = today(),
    from = fpDay(fpMonday(td), -7 + 28 * fpWeek),
    to = fpDay(from, 27),
    span = 28,
    pos = (d) => Math.max(0, Math.min(100, (100 * dayDiff(from, d)) / span)),
    L = fpPhases(p)
      .filter((t) => t.start <= to && (t.end || t.start) >= from)
      .sort((a, b) => String(a.start).localeCompare(String(b.start)) || String(a.end).localeCompare(String(b.end))),
    weeks = [0, 7, 14, 21].map((n) => fpDay(from, n)),
    grid = weeks.map((d, i) => `<span class="fp-wk" style="left:${(100 * i) / 4}%"><span>${fpE(fpShort(d))}</span></span>`).join(""),
    tdIn = td >= from && td <= to,
    insp = (p.inspections || []).filter((i) => i.date && i.date >= from && i.date <= to),
    rows = L.map((t) => {
      const st = fpState(t, td),
        a = pos(t.start),
        b = pos(fpDay(t.end || t.start, 1)),
        pc = fpPct(t),
        right = "done" === st ? "<span>Done</span>" : "hold" === st ? '<span class="warn">On hold</span>' : t.start > td ? `<span>Starts</span> <span>${fpE(fpShort(t.start))}</span>` : `<span>${pc}%</span>`,
        dia = insp
          .filter((i) => i.gates === t.id)
          .map((i) => `<span class="fp-dia" style="left:${pos(i.date)}%" aria-label="Inspection ${fpE(fpShort(i.date))}"></span>`)
          .join("");
      return `<button type="button" class="fp-tl-row" data-fp-bar="${fpE(t.id)}"><span class="fp-tl-h"><span class="fp-rt" data-nocase>${fpE(fpName(t))}</span><span class="fp-tl-r">${right}</span></span><span class="fp-track"><i class="st-${st}" style="left:${a}%;width:${Math.max(1.5, b - a)}%">${"doing" === st ? `<b style="width:${pc}%"></b>` : ""}</i>${dia}</span></button>`;
    }).join("");
  return fpCard(
    "",
    `<div class="fp-tl-nav"><button type="button" class="fa-ib" data-fp-week="-1" aria-label="Earlier">${fpSvg("prev", 22, 2)}</button><span class="fp-tl-t"><span>${fpE(fpShort(from))}</span> <span>to</span> <span>${fpE(fpShort(to))}</span></span><button type="button" class="fa-ib" data-fp-week="1" aria-label="Later">${fpSvg("next", 22, 2)}</button></div><div class="fp-tl"><div class="fp-tl-grid">${grid}${tdIn ? `<span class="fp-tline" data-fp-todayline style="left:${pos(td) + 100 / span / 2}%"></span>` : ""}</div>${rows || fpEmpty("No phases in these four weeks")}</div>${tdIn ? `<div class="fp-tl-today"><span style="left:${pos(td) + 100 / span / 2}%">Today</span></div>` : ""}<div class="fp-legend"><span><i class="st-done"></i><span>Done</span></span><span><i class="st-doing"></i><span>In progress</span></span><span><i class="st-later"></i><span>Not started</span></span><span><i class="st-hold"></i><span>On hold</span></span><span><i class="fp-dia-k"></i><span>Inspection</span></span></div>`,
    " data-fp-timeline",
  );
}

// ---- a phase (6h) ---------------------------------------------------------------------------------------------------------
function fpPhaseHtml(p, u) {
  const t = fpLine(p, fpPhase);
  if (!t) return fpCard("", fpEmpty("That phase is no longer on the schedule"));
  const td = today(),
    st = fpState(t, td),
    pc = fpPct(t),
    word = { done: "Done", hold: "On hold", doing: "In progress", later: "Not started" }[st],
    who = fpWhoOn(p, t),
    T = fpPhaseTasks(p, t),
    Ph = fpPhotos(p, t.id),
    R = fpReports(p, t.id).slice().sort((a, b) => String(b.at).localeCompare(String(a.at))),
    may = fpMaySched(u);
  const head = fpCard(
    "",
    `<div class="fp-ph-top"><b><span>${word}</span>${"doing" === st ? ` · <span>${pc}%</span>` : ""}</b><span class="fp-rs" data-fp-dates><span>${fpE(fpShort(t.start))}</span> <span>to</span> <span>${fpE(fpShort(t.end || t.start))}</span></span></div><div class="fp-prog" data-fp-progress><i class="st-${st}" style="width:${"done" === st ? 100 : "later" === st ? 0 : pc}%"></i></div>${
      who.length ? `<div class="fp-rs"><span data-nocase>${fpE(who.join(", "))}</span></div>` : ""
    }`,
  );
  const tasks = fpCard(
    `<span>Tasks</span> ${fpCnt(T.length, " data-fp-phase-n")}${may ? `<button type="button" class="fp-link" data-fp-addtask>${fpSvg("plus", 18, 2.2)}<span>Add Task</span></button>` : ""}`,
    `<div class="fp-tk" data-fp-phase-tasks>${T.map((x) => tkRowOpenHtml(x, { meta: tkFirst(x.owner || x.assignee || "") })).join("") || fpEmpty("No tasks on this phase")}</div>`,
  );
  const photos = Ph.length ? fpCard(`<span>Photos</span> ${fpCnt(Ph.length)}`, fpGrid(Ph.slice(0, 12))) : "";
  const reps = R.length
    ? fpCard(
        "<span>Reported</span>",
        R.map(
          (r) =>
            `<div class="fp-row" data-fp-reported><span class="fp-mid"><span class="fp-rt"><span>${fpE(F_TYPES[r.type].n)}</span></span><span class="fp-rs"><span data-nocase>${fpE(r.by || "")}</span> · <span data-nocase>${fpE(stampText(r.at))}</span> · <span>${fpE(
              "answered" === r.status ? "Answered" : "seen" === r.status ? "Seen" : "Sent",
            )}</span></span>${r.note ? `<span class="fp-rs" data-verbatim>${fpE(r.note)}</span>` : ""}${r.answer ? `<span class="fp-rs" data-verbatim>${fpE(r.answer)}</span>` : ""}</span></div>`,
        ).join(""),
      )
    : "";
  const acts = may ? `<div class="fp-acts"><button type="button" class="fp-btn" data-fp-late>Running Late</button><button type="button" class="fp-btn" data-fp-done>Report Done</button></div>` : "";
  return head + tasks + photos + reps + acts;
}

// ---- Running Late and Report Done: a field flag to the PM, never a change to the schedule ---------------------------------
function fpSheetClose() {
  const el = document.getElementById("fp-sheet");
  el && el.remove();
  fpSheetKind = "";
  try {
    faMenuOn || faSheetOn || document.getElementById("fc-sheet") || document.body.classList.remove("fa-over");
  } catch (e) {}
}
function fpSheetOpen(kind) {
  const p = fpJob(),
    t = p && fpLine(p, fpPhase);
  if (!t) return;
  fpSheetKind = kind;
  const open = "done" === kind ? fpPhaseTasks(p, t) : [],
    pm = "function" == typeof fPerson ? fPerson("pm") : null,
    el = document.getElementById("fp-sheet") || Object.assign(document.createElement("div"), { id: "fp-sheet" });
  el.className = "on";
  el.innerHTML = `<div class="fa-scrim" data-fp-sheetx></div><div class="fa-sheet fp-sheet" role="dialog" aria-label="${"late" === kind ? "Running Late" : "Report Done"}"><div class="fa-grab" aria-hidden="true"></div><div class="fp-sh-t">${"late" === kind ? "Running Late" : "Report Done"}</div><div class="fp-rs" data-nocase>${fpE(fpName(t))}</div>${
    open.length
      ? `<div class="fp-sh-h"><span>Open Tasks</span> ${fpCnt(open.length)}</div><div class="fp-sh-l">${open.map((x) => `<div class="fp-row" data-fp-open-task="${fpE(x.key)}"><span class="fp-mid"><span class="fp-rt" data-nocase>${fpE(x.title)}</span><span class="fp-rs" data-nocase>${fpE(tkFirst(x.owner || x.assignee || ""))}</span></span></div>`).join("")}</div>`
      : ""
  }<label class="fp-field"><span>${"late" === kind ? "What Is Holding It Up" : open.length ? "What About the Open Tasks" : "Note to the PM"}</span><textarea id="fp-note" rows="3"></textarea></label><button type="button" class="fp-btn fp-primary fp-wide" data-fp-send data-fp-primary>${pm ? `<span>Send to</span> <span data-nocase>${fpE(fpFirst(pm.name))}</span>` : "<span>Send</span>"}</button></div>`;
  el.parentNode || document.body.appendChild(el);
  document.body.classList.add("fa-over");
}
function fpReport() {
  const p = fpJob(),
    t = p && fpLine(p, fpPhase),
    kind = fpSheetKind,
    tx = document.getElementById("fp-note"),
    note = tx ? tx.value.trim() : "";
  if (!t || !kind || "function" != typeof fSend) return fpSheetClose();
  const open = "done" === kind ? fpPhaseTasks(p, t) : [];
  if ("late" === kind && !note) return toast("Say what is holding it up"), void (tx && tx.focus());
  if (open.length && !note) return toast("Say what happens to the open tasks"), void (tx && tx.focus());
  (!S || S.id !== p.id) && setCurrent(p.id);
  // fSend toasts "Sent to <PM>"; this report says more (what, which phase) and opens the phase, so it is the one toast
  const tw = toast;
  let r = null;
  toast = () => {};
  try {
    r = fSend({ type: kind, projectId: p.id, taskId: t.id, to: "pm", title: `${"late" === kind ? "Running late" : "Done"}: ${t.name}`, note: note, openTasks: open.map((x) => x.key) });
  } finally {
    toast = tw;
  }
  try {
    audit("schedule", t.id, "late" === kind ? "reported running late" : "reported done", "", r ? r.id : "", `${t.name}: ${note}`);
  } catch (e) {}
  fpSheetClose();
  const pm = fPerson("pm"),
    ph = fpPhase,
    pid = p.id;
  render();
  toast(`${F_TYPES[kind].n} sent to ${pm ? pm.name : "the PM"} for ${fpName(t)}`, () => (fpOpen(pid, "sched"), fpGo("phase", { phase: ph })));
}

// ---- Tasks ---------------------------------------------------------------------------------------------------------------
function fpTasksHtml(p, u) {
  const byDue = (a, b) => String(a.due || "9999").localeCompare(String(b.due || "9999")),
    mine = tkMineOpen(u.id).filter((t) => t.projectId === p.id).sort(byDue),
    offers = ("function" == typeof tkOfferedToMe ? tkOfferedToMe(u.id) : []).filter((t) => t.projectId === p.id && !t.approval),
    given = ("function" == typeof tkAssignedBy ? tkAssignedBy(u.id) : []).filter((t) => t.projectId === p.id).sort(byDue),
    seen = new Set([...mine, ...offers, ...given].map((t) => t.key)),
    // everyone else's on the job, for those who run the site: the field's own (the office's tasks can carry money)
    fieldOwner = (t) => {
      const x = (DB.users || []).find((y) => y.id === (t.ownerUid || "") || (y.name && tkFirst(y.name) === tkFirst(t.owner || t.assignee || "")));
      return !!x && msgIsField(x);
    },
    rest = fpMaySched(u)
      ? tkAll({ open: !0 })
          .filter((t) => t.projectId === p.id && !t.approval && ("action" === t.kind || "issue" === t.kind) && !seen.has(t.key) && fieldOwner(t))
          .sort(byDue)
      : [],
    meta = (t, pre) => [pre, fpTaskPhaseName(p, t)].filter(Boolean).join(" · "),
    // the job's name is not repeated on a row inside the job
    inJobRow = (t, o) => tkRowOpenHtml(Object.assign({}, t, { key: t.key || t2Key(t), project: "" }), o);
  return `<div class="fp-top-acts"><button type="button" class="fp-btn" data-fp-newtask>${fpSvg("plus", 18, 2.2)}<span>New Task</span></button></div>${fpCard(
    `<span>Needs You</span> ${fpCnt(mine.length, " data-fp-tasks-mine-n")}`,
    `<div class="fp-tk" data-fp-tasks-mine>${mine.map((t) => inJobRow(t, { meta: meta(t) })).join("") || fpEmpty("Nothing on you on this job")}</div>`,
  )}${offers.length ? fpCard(`<span>Offered to You</span> ${fpCnt(offers.length)}`, `<div class="fp-tk">${offers.map(fpOfferHtml).join("")}</div>`) : ""}${
    given.length ? fpCard(`<span>Assigned by You</span> ${fpCnt(given.length)}`, `<div class="fp-tk">${given.map((t) => inJobRow(t, { meta: meta(t, `${tkFirst(t.owner || t.assignee || "")}`), noDone: !0 })).join("")}</div>`) : ""
  }${rest.length ? fpCard(`<span>Everyone Else</span> ${fpCnt(rest.length)}`, `<div class="fp-tk">${rest.map((t) => inJobRow(t, { meta: meta(t, tkFirst(t.owner || t.assignee || "")), noDone: !0 })).join("")}</div>`) : ""}`;
}

// ---- New Task (6i), and Add Task on a phase ----------------------------------------------------------------------------------
// the phases a task can go on: not done, running in the next four weeks, or the one it was opened from
function fpNtPhases(p, prefer) {
  const td = today(),
    end = fpDay(td, 28);
  return fpPhases(p)
    .filter((t) => "done" !== t.status && (t.id === prefer || ((t.end || t.start) >= td && t.start <= end)))
    .sort((a, b) => String(a.start).localeCompare(String(b.start)));
}
// the phase whose dates hold the due date: the one it was opened from, else the person's own line, else one under way,
// else the one ending first
function fpSuggest(p, due, u, prefer) {
  const L = fpPhases(p).filter((t) => "done" !== t.status && t.start <= due && (t.end || t.start) >= due);
  if (!L.length) return "";
  const pr = L.find((t) => t.id === prefer);
  if (pr) return pr.id;
  const me = fpFirst(u && u.name).toLowerCase(),
    own = me && L.find((t) => fpFirst(t.owner).toLowerCase() === me);
  if (own) return own.id;
  const doing = L.filter((t) => "in-progress" === t.status);
  return (doing.length ? doing : L).slice().sort((a, b) => String(a.end).localeCompare(String(b.end)))[0].id;
}
function fpNtStart(phase) {
  const p = fpJob(),
    u = faMe(),
    t = phase && fpLine(p, phase),
    td = today(),
    due = t && t.start > td ? t.start : td;
  fpNt = { title: "", who: u.id, due: due, from: phase || "", picked: !1, sched: "" };
  fpNt.sched = fpSuggest(p, due, u, fpNt.from);
  fpGo("newtask");
}
function fpNtWho(p, u) {
  return [u].concat(fpPeople(p).filter((x) => x.id !== u.id));
}
function fpNewTaskHtml(p, u) {
  const N = fpNt || { title: "", who: u.id, due: today(), sched: "", from: "" },
    sug = fpSuggest(p, N.due, u, N.from),
    P = fpNtPhases(p, N.from),
    sched = fpMaySched(u),
    opt = (x) => `<option value="${fpE(x.id)}"${x.id === N.who ? " selected" : ""}>${x.id === u.id ? "Me" : fpE(x.name)}</option>`,
    radio = (id, title, sub, on, s) =>
      `<button type="button" class="fp-radio" role="radio" aria-checked="${on}" data-fp-nt-sched="${fpE(id)}"><span class="fp-dot${on ? " on" : ""}" aria-hidden="true"></span><span class="fp-mid"><span class="fp-rt"${id ? " data-nocase" : ""}>${title}</span>${sub ? `<span class="fp-rs">${sub}</span>` : ""}</span>${s ? '<span class="fp-tag sug" data-fp-suggested>Suggested</span>' : ""}</button>`;
  const list = sched
    ? fpCard(
        "<span>Schedule</span>",
        `<div role="radiogroup" aria-label="Schedule">${P.slice()
          .sort((a, b) => (a.id === sug ? -1 : b.id === sug ? 1 : 0))
          .map((t) => radio(t.id, fpE(fpName(t)), `<span>${fpE(fpShort(t.start))}</span> <span>to</span> <span>${fpE(fpShort(t.end || t.start))}</span>${fpHold(t) ? " · <span>on hold</span>" : ""}`, N.sched === t.id, t.id === sug))
          .join("")}${radio("", "Not on the Schedule", "", !N.sched, !1)}</div>`,
      )
    : "";
  return `${fpCard("<span>Task</span>", `<label class="fp-field fp-big"><textarea id="fp-nt-title" rows="2" aria-label="Task" placeholder="What needs doing">${fpE(N.title)}</textarea></label>`)}${fpCard(
    "",
    `<label class="fp-field fp-line"><span>Assign To</span><select id="fp-nt-who">${fpNtWho(p, u).map(opt).join("")}</select></label><label class="fp-field fp-line"><span>Due</span><input type="date" id="fp-nt-due" value="${fpE(N.due)}" min="${fpE(today())}"></label>`,
  )}${list}<div class="fp-bottom"><button type="button" class="fp-btn fp-primary fp-wide" data-fp-create data-fp-primary>Create Task</button></div>`;
}
function fpNtCreate() {
  const p = fpJob(),
    u = faMe(),
    N = fpNt;
  if (!p || !u || !N) return;
  const tt = document.getElementById("fp-nt-title");
  tt && (N.title = tt.value);
  const title = String(N.title || "").replace(/\s+/g, " ").trim();
  if (!title) return toast("Say what needs doing"), void (tt && tt.focus());
  const to = (DB.users || []).find((x) => x.id === N.who) || u,
    other = to.id !== u.id;
  if (other && !fpPeople(p).some((x) => x.id === to.id)) return void toast("That person is not on this job");
  // crew do not see the schedule: their task takes the suggested phase
  const sched = fpMaySched(u) ? N.sched : fpSuggest(p, N.due, u, N.from),
    gives = other && "function" == typeof tkGivesAtOnce && tkGivesAtOnce(u, to),
    made = crCreateTask({
      title: title,
      for: "p:" + p.id,
      assignee: other ? to.name : "function" == typeof tkMe ? tkMe() : u.name,
      due: N.due || today(),
      area: msgIsField(u) || msgIsField(to) ? "field" : "",
      source: { label: `${u.name || "Someone"} in the field app` },
      // down the chain it is theirs at once; to the same rank or upward it is the one create-time hand-off (an offer)
      handoff: other && gives ? !1 : void 0,
    });
  if (!made || !made.rec) return;
  const offered = !!(other && made.offeredTo);
  other && !offered && ((made.rec.assignedBy = u.name || ""), (made.rec.assignedByUid = u.id || ""));
  const line = sched && fpLine(p, sched);
  if (line) {
    "function" == typeof tkAddLink ? tkAddLink(made.rec, { kind: "sched", id: line.id }) : (made.rec.link = { kind: "sched", id: line.id });
    try {
      audit("task", made.rec.id, "on the schedule", "", line.id, `${title} on ${line.name}`);
    } catch (e) {}
  }
  save();
  fpNt = null;
  const due = made.rec.due || today(),
    when = due === today() ? "due today" : `due ${fmt(due)}`,
    say = offered ? `Offered to ${to.name}, ${when}. It stays yours until ${fpFirst(to.name)} accepts` : other ? `Task for ${to.name}, ${when}. It is on ${fpFirst(to.name)}'s To Do` : `Task for you, ${when}. It is on your To Do`;
  faBack();
  toast(say, () => ("function" == typeof crOpenTask ? crOpenTask(made) : null));
}

// ---- a changed plan (7, 7a, 7b): told, seen, confirmed, verified ---------------------------------------------------------
let fpPlanCo = !1; // the PM's "possible change order" mark, until Verify writes it on the revision
const fpVerified = (s) => !!(s && s.verify && s.verify.at);
const fpChanges = (s) => {
  const L = (s && s.impact && s.impact.changes) || [];
  return L.length ? L : [String((s && s.changed) || "").trim()].filter(Boolean);
};
const fpAckOf = (s, uid) => plDB().acks.find((a) => "ack" === a.kind && a.sheetId === s.id && a.uid === uid) || null;
const fpViewOf = (s, uid) => plDB().acks.find((a) => "view" === a.kind && a.sheetId === s.id && a.uid === uid) || null;
const fpIsFieldU = (u) => !!u && ("function" == typeof msgIsField ? msgIsField(u) : ["foreman", "crew", "driver"].includes(u.role));
const fpTime = (at) => (String(at || "").slice(0, 10) === today() ? fpClock(String(at).slice(11, 16)) : stampText(at));
const fpRaise = (id) => (((DB.field || {}).raises) || []).find((r) => r.id === id) || null;
const fpRaiseOpen = (r) => !!r && ["sent", "seen"].includes(r.status);
// everyone on the job when the revision was posted (row.told); a revision from before this was built reads the job now
function fpToldOf(p, s) {
  return s.told || fpPeople(p).map((x) => ({ uid: x.id, name: x.name, role: x.role, lead: fpLeadOf(p, x) }));
}
// the changed sheets a person is shown on a job: posted today, or posted since this was built and still waiting on the
// PM's verify, on this person's own confirm, or (for the PM and the owner) on the foreman's confirm for the site
function fpPlanRows(p, u) {
  if (!p || "function" != typeof plSheets) return [];
  const td = today(),
    me = u || faMe() || {},
    boss = ["pm", "owner"].includes(me.role);
  return plSheets(p.id, { current: !0 })
    .filter((s) => s.issuedOn === td || (s.told && (!fpVerified(s) || (s.told.some((x) => x.uid === me.id) && fpIsFieldU(me) && !fpAckOf(s, me.id)) || (boss && plAckState(s).pending.some((n) => n.uid)))))
    .sort((a, b) => String(a.number).localeCompare(String(b.number), void 0, { numeric: !0 }));
}
const fpPlanCount = (nCh, nSh) => `<span>${nCh}</span> <span>${1 === nCh ? "change" : "changes"}</span> · <span>${nSh}</span> <span>${1 === nSh ? "sheet" : "sheets"}</span>`;
function fpPlanSheetRow(s) {
  const n = fpChanges(s).length;
  return `<button type="button" class="fp-row fp-sheet" data-fp-review data-fp-plansheet="${fpE(s.id)}"><span class="fp-num" data-nocase>${fpE(s.number)}</span><span class="fp-mid"><span class="fp-rt" data-nocase>${fpE(String(s.title || "").replace(/\s*\u2014\s*/g, ", "))}</span><span class="fp-rs"><span>Rev</span> <span data-nocase>${fpE(s.rev)}</span> · <span>${n}</span> <span>${1 === n ? "change" : "changes"}</span></span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`;
}
// the field flags a changed plan raised: the PM's hour, Stop and Wait, a question, a mismatch. The PM sees them all;
// the owner sees what has reached him (past the hour, or copied to him)
const fpIsPlanFlag = (r) => !!r && ("planverify" === r.type || "planstop" === r.type || !!r.planSheet);
function fpPlanFlags(p, u) {
  return (((DB.field || {}).raises) || []).filter((r) => r.projectId === p.id && fpIsPlanFlag(r) && ("pm" === u.role || r.escalated || (r.cc || []).includes("owner")));
}
function fpPlanState(p, s, u) {
  const out = [],
    nm = (x) => `<span data-nocase>${fpE(fpFirst(x))}</span>`,
    tm = (x) => `<span data-nocase>${fpE(fpTime(x))}</span>`,
    owner = "function" == typeof fPerson ? fPerson("owner") : null,
    r = fpRaise(s.pmAsk);
  out.push(`<span><span>Posted by</span> ${nm(s.issuedBy || s.issuer)}${s.issuedAt ? " " + tm(s.issuedAt) : ""}</span>`);
  if (fpVerified(s)) {
    const v = s.verify;
    out.push(v.self ? `<span class="ok" data-fp-verified><span>Verified by</span> ${nm(v.by)} <span>on posting</span></span>` : `<span class="ok" data-fp-verified><span>Verified by</span> ${nm(v.by)} ${tm(v.at)} · <span data-fp-mins>${v.mins}</span> <span>min</span></span>`);
    v.co && out.push(`<span data-fp-co>Possible change order</span>`);
  } else if (r && r.escalated) out.push(`<span class="bad" data-fp-unverified="owner"><span>Not verified yet</span> · <span>now with</span> ${nm(owner ? owner.name : "the owner")} · ${tm(r.escalatedAt)}</span>`);
  else if (r && fpRaiseOpen(r)) out.push(`<span data-fp-unverified="pm"><span>Not verified yet</span> · <span>goes to</span> ${nm(owner ? owner.name : "the owner")} · ${tm(appIso(new Date(new Date(r.at).getTime() + 36e5)))}</span>`);
  else out.push(`<span data-fp-unverified><span>Not verified yet</span></span>`);
  s.stop && out.push(`<span class="bad" data-fp-stopped><span>Work stopped by</span> ${nm(s.stop.by)} ${tm(s.stop.at)}</span>`);
  plAckState(s)
    .need.filter((n) => n.uid)
    .forEach((n) => {
      const a = fpAckOf(s, n.uid);
      out.push(a ? `<span class="ok" data-fp-site="yes"><span>Confirmed for the site by</span> ${nm(n.name)} ${tm(a.at)}</span>` : `<span data-fp-site="no"><span>Waiting on</span> ${nm(n.name)} <span>to confirm for the site</span></span>`);
    });
  const Q = (s.asks || []).filter((a) => "stop" !== a.kind);
  Q.forEach((a) => out.push(`<span data-fp-asked="${fpE(a.kind)}"><span>${"mismatch" === a.kind ? "Does not match the site, says" : "Question from"}</span> ${nm(a.name)} ${tm(a.at)}</span>`));
  // what the PM and the owner need to decide: is that area being worked on today
  if (["pm", "owner"].includes(u.role)) {
    const W = ((s.impact && s.impact.tasks) || []).filter((t) => "in-progress" === t.status).map((t) => fpName(t));
    W.length && out.push(`<span data-fp-underway><span>Work under way there today</span>: <span data-nocase>${fpE(W.join(", "))}</span></span>`);
  }
  return out.join("");
}
function fpPlanHtml(p, u) {
  const P = fpPlanRows(p, u);
  if (!P.length) return fpCard("", fpEmpty("No plan change is waiting on this job"));
  const fm = "foreman" === u.role,
    boss = ["pm", "owner"].includes(u.role),
    nCh = P.reduce((a, s) => a + fpChanges(s).length, 0);
  let n = 0;
  const what = fpCard(
    `<span>What Changed</span> · ${fpPlanCount(nCh, P.length)}`,
    P.map(
      (s) =>
        fpPlanSheetRow(s) +
        fpChanges(s)
          .map((c) => `<button type="button" class="fp-ch-line" data-fp-plansheet="${fpE(s.id)}" data-fp-change><span class="fp-ch-n" aria-hidden="true">${++n}</span><span class="fp-mid" data-verbatim>${fpE(c)}</span></button>`)
          .join("") +
        `<div class="fp-st" data-fp-planstate="${fpE(s.id)}">${fpPlanState(p, s, u)}</div>`,
    ).join(""),
    " data-fp-what",
  );
  // who saw it: the field people who were told; a person has seen it once they opened a sheet or confirmed
  const told = [];
  P.forEach((s) => fpToldOf(p, s).forEach((x) => told.some((y) => y.uid === x.uid) || told.push(x)));
  const F = told
      .filter((x) => fpIsFieldU((DB.users || []).find((y) => y.id === x.uid) || x))
      .map((x) => {
        const acks = P.map((s) => fpAckOf(s, x.uid)),
          all = acks.every(Boolean),
          opened = P.some((s) => fpViewOf(s, x.uid)) || acks.some(Boolean);
        return Object.assign({ st: all ? "confirmed" : opened ? "opened" : "no", at: all ? acks.map((a) => a.at).sort().pop() : "" }, x);
      })
      .sort((a, b) => (b.lead || "foreman" === b.role ? 1 : 0) - (a.lead || "foreman" === a.role ? 1 : 0)),
    seen = F.filter((x) => "no" !== x.st).length,
    names = fpMaySched(u, p) || boss,
    who = fpCard(
      `<span>Who Saw It</span> <span class="fp-n" data-fp-saw-n><span data-nocase>${seen} / ${F.length}</span></span>`,
      names
        ? F.map(
            (x) =>
              `<div class="fp-row" data-fp-saw="${fpE(x.uid)}" data-fp-sawstate="${x.st}"><span class="fp-mid"><span class="fp-rt" data-nocase>${fpE(x.name)}</span><span class="fp-rs">${fpE(String(FP_LEAD[x.lead] || ("undefined" != typeof ROLE_NAMES && ROLE_NAMES[x.role]) || x.role || "").toLowerCase())}</span></span><span class="fp-right${"no" === x.st ? " fp-rs bad" : ""}">${
                "confirmed" === x.st ? `<span>Confirmed</span> <span data-nocase>${fpE(fpTime(x.at))}</span>` : "opened" === x.st ? "<span>Opened, not confirmed</span>" : "<span>Not yet</span>"
              }</span></div>`,
          ).join("")
        : "",
      " data-fp-who",
    );
  let acts = "";
  if (boss) {
    const unv = P.filter((s) => !fpVerified(s)).length,
      co = P.some((s) => s.verify && s.verify.co);
    acts = unv
      ? `<div class="fp-pacts"><button type="button" class="fp-btn fp-wide" data-fp-planco aria-pressed="${fpPlanCo}">Possible Change Order</button><button type="button" class="fp-btn fp-primary fp-wide" data-fp-planverify data-fp-primary>Verify the Change</button></div>`
      : co
        ? `<div class="fp-pacts"><button type="button" class="fp-btn fp-wide" data-fp-planstartco>Start Change Order</button></div>`
        : "";
  } else if (fpIsFieldU(u)) {
    const mine = P.map((s) => fpAckOf(s, u.id)),
      done = mine.every(Boolean);
    acts = `<div class="fp-pacts">${
      done
        ? `<div class="fp-st fp-wide" data-fp-mineack><span class="ok"><span>You confirmed</span> <span data-nocase>${fpE(fpTime(mine.map((a) => a.at).sort().pop()))}</span></span></div>`
        : `<button type="button" class="fp-btn fp-primary fp-wide" data-fp-planack data-fp-primary>${fm ? "Confirm for the Site" : "I Saw the Change"}</button>`
    }<button type="button" class="fp-btn" data-fp-planask="ask">Ask a Question</button><button type="button" class="fp-btn" data-fp-planask="mismatch">Does Not Match Site</button>${
      fm ? `<button type="button" class="fp-btn" data-fp-planask="stop">Stop and Wait</button><button type="button" class="fp-btn" data-fp-callpm>Call PM</button>` : ""
    }</div>`;
  }
  return what + who + acts;
}
const fpPlanBack = (pid) => () => (fpOpen(pid), fpGo("plan"));
// each person's confirm is the register's own acknowledgment (plAck), one a person a revision; the foreman's is the one
// the register asked for, so the area's hold lifts on it
function fpPlanAck() {
  const p = fpJob(),
    u = faMe();
  if (!p || !u || !fpIsFieldU(u)) return;
  const L = fpPlanRows(p, u).filter((s) => !fpAckOf(s, u.id)),
    fm = "foreman" === u.role;
  if (!L.length) return;
  L.forEach((s) => plAck(s.id, { how: fm ? "confirmed for the site in the field app" : "saw the change in the field app" }));
  save();
  const names = L.map((s) => plRev(s)).join(", "),
    pm = tkJobPm(p);
  render();
  toast(fm ? `You confirmed ${names} for the site. ${pm ? fpFirst(pm.name) : "The PM"} can see it` : `You confirmed you saw ${names}. ${pm ? fpFirst(pm.name) : "The PM"} can see it`, fpPlanBack(p.id));
}
// the PM's verify (the owner's once it is past the hour): the time it took is written on the revision, the flag closes
function fpPlanVerify() {
  const p = fpJob(),
    u = faMe();
  if (!p || !u || !["pm", "owner"].includes(u.role)) return;
  const L = fpPlanRows(p, u).filter((s) => !fpVerified(s));
  if (!L.length) return;
  const at = appNowIso(),
    co = !!fpPlanCo;
  let mins = 0;
  L.forEach((s) => {
    const m = Math.max(0, Math.round((new Date(at).getTime() - new Date(s.issuedAt || at).getTime()) / 6e4));
    mins = Math.max(mins, m);
    s.verify = { at: at, by: u.name || "", uid: u.id, mins: m, co: co };
    const r = fpRaise(s.pmAsk);
    fpRaiseOpen(r) && Object.assign(r, { status: "answered", answer: co ? "Verified. Possible change order" : "Verified", decision: "", answeredBy: u.name || "", answeredAt: at });
    try {
      audit("sheet", s.id, "verified", "", `${u.name} · ${plRev(s)}`, `${m} min${co ? "; possible change order" : ""}`);
    } catch (e) {}
  });
  const names = L.map((s) => plRev(s)).join(", ");
  log(`${u.name} verified ${names} in ${mins} min${co ? "; possible change order" : ""}`, "plans", u.name);
  fpPlanCo = !1;
  save();
  render();
  toast(`You verified ${names} in ${mins} min. The field can see it`, fpPlanBack(p.id));
}
// Ask a Question, Does Not Match Site, Stop and Wait: each is a field flag through fSend, named on the revision
const FP_ASK = {
  ask: { t: "Ask a Question", l: "Your Question", type: "rfi", need: "Say what your question is" },
  mismatch: { t: "Does Not Match Site", l: "What Is Different", type: "extra", need: "Say what is different on site" },
  stop: { t: "Stop and Wait", l: "Note to the PM", type: "planstop", need: "" },
};
function fpAskOpen(kind) {
  const p = fpJob(),
    u = faMe(),
    P = p ? fpPlanRows(p, u) : [],
    K = FP_ASK[kind];
  if (!P.length || !K) return;
  fpSheetKind = "plan:" + kind;
  const pm = tkJobPm(p),
    el = document.getElementById("fp-sheet") || Object.assign(document.createElement("div"), { id: "fp-sheet" });
  el.className = "on";
  el.innerHTML = `<div class="fa-scrim" data-fp-sheetx></div><div class="fa-sheet fp-sheet" role="dialog" aria-label="${K.t}"><div class="fa-grab" aria-hidden="true"></div><div class="fp-sh-t">${K.t}</div>${
    "stop" !== kind && P.length > 1
      ? `<label class="fp-field"><span>Sheet</span><select id="fp-ask-sheet">${P.map((s) => `<option value="${fpE(s.id)}">${fpE(plRev(s))}</option>`).join("")}</select></label>`
      : `<div class="fp-rs" data-nocase>${fpE(("stop" === kind ? P : P.slice(0, 1)).map((s) => plRev(s)).join(", "))}</div>`
  }<label class="fp-field"><span>${K.l}</span><textarea id="fp-note" rows="3"></textarea></label><button type="button" class="fp-btn fp-primary fp-wide" data-fp-asksend data-fp-primary>${pm ? `<span>Send to</span> <span data-nocase>${fpE(fpFirst(pm.name))}</span>` : "<span>Send</span>"}</button></div>`;
  el.parentNode || document.body.appendChild(el);
  document.body.classList.add("fa-over");
}
function fpAskSend() {
  const p = fpJob(),
    u = faMe(),
    kind = String(fpSheetKind || "").replace(/^plan:/, ""),
    K = FP_ASK[kind],
    tx = document.getElementById("fp-note"),
    note = tx ? tx.value.trim() : "",
    P = p && u ? fpPlanRows(p, u) : [];
  if (!K || !P.length || "function" != typeof fSend) return fpSheetClose();
  if (K.need && !note) return toast(K.need), void (tx && tx.focus());
  const pick = document.getElementById("fp-ask-sheet"),
    L = "stop" === kind ? P : [P.find((s) => pick && s.id === pick.value) || P[0]],
    names = L.map((s) => plRev(s)).join(", ");
  (!S || S.id !== p.id) && setCurrent(p.id);
  const tw = toast;
  let r = null;
  toast = () => {};
  try {
    r = fSend({ type: K.type, projectId: p.id, sheet: names, planSheet: L[0].id, title: `${"ask" === kind ? "Question on" : "mismatch" === kind ? "Does not match the site:" : "Work stopped:"} ${names}`, note: note });
  } finally {
    toast = tw;
  }
  if (!r) return fpSheetClose();
  const at = appNowIso();
  L.forEach((s) => {
    (s.asks = s.asks || []).push({ kind: kind, raiseId: r.id, uid: u.id, name: u.name || "", at: at });
    "stop" === kind && (s.stop = { by: u.name || "", uid: u.id, at: at, raiseId: r.id, note: note });
    try {
      audit("sheet", s.id, "stop" === kind ? "work stopped" : "mismatch" === kind ? "does not match the site" : "question", "", r.id, `${u.name}: ${note}`);
    } catch (e) {}
  });
  save();
  fpSheetClose();
  const to = fPerson(r.to),
    pm = fPerson("pm"),
    who = [to && to.name, pm && pm.name].filter((x, i, A) => x && A.indexOf(x) === i).join(" and ") || "the PM";
  render();
  toast("stop" === kind ? `${who} was told work is stopped on ${names}` : "mismatch" === kind ? `Sent to ${who}: ${names} does not match the site` : `Question on ${names} sent to ${who}`, fpPlanBack(p.id));
}
function fpCallPm() {
  const p = fpJob(),
    pm = p && tkJobPm(p);
  if (!pm) return void toast("No PM is on this job");
  const ph = String(pm.phone || (fPerson("pm") || {}).phone || "").replace(/[^\d+]/g, "");
  if (ph) return void (location.href = "tel:" + ph);
  const T = msgDirectWith(pm.id, !0);
  T && (save(), faOpenChat(T.key));
  toast(`No phone number is on file for ${pm.name}. This is your chat`);
}
// a revision is posted (plIssue, the register's one write): everyone on the job is told at once (row.told). Posted by the
// job's PM or the owner it is verified on posting; posted by anyone else the PM's hour starts (fpPlanArm).
function fpPlanPosted(row) {
  const p = plJob(row.projectId);
  if (!p || row.told) return;
  const at = row.issuedAt || appNowIso(),
    u = faMe() || {},
    pm = tkJobPm(p);
  row.told = fpPeople(p).map((x) => ({ uid: x.id, name: x.name, role: x.role, lead: fpLeadOf(p, x), at: at }));
  ("owner" === u.role || (pm && pm.id === u.id)) && (row.verify = { at: at, by: u.name || "", uid: u.id, mins: 0, co: !1, self: !0 });
  fpPlanArm(row);
}
// the PM's hour: one open flag a job, naming every sheet that waits (the hour runs from the first). Only while the field
// app is on: with the switch off the platform's flags are as they were.
function fpPlanArm(row) {
  if (!row || !row.told || fpVerified(row) || row.pmAsk || "function" != typeof fSend) return;
  let on = !1;
  try {
    on = faOn();
  } catch (e) {}
  if (!on) return;
  const R = ((DB.field || {}).raises) || [],
    open = R.find((r) => "planverify" === r.type && r.projectId === row.projectId && fpRaiseOpen(r));
  if (open) {
    (open.sheets = open.sheets || []).push(row.id);
    open.sheet = open.sheets.map((id) => plRow(id)).filter(Boolean).map((s) => plRev(s)).join(", ");
    open.title = `Verify the plan change: ${open.sheet}`;
    row.pmAsk = open.id;
    return;
  }
  const tw = toast;
  let r = null;
  toast = () => {};
  try {
    r = fSend({ type: "planverify", projectId: row.projectId, sheet: plRev(row), sheets: [row.id], planSheet: row.id, title: `Verify the plan change: ${plRev(row)}`, note: row.changed || "", at: row.issuedAt || appNowIso(), by: row.issuedBy || row.issuer || "" });
  } catch (e) {
  } finally {
    toast = tw;
  }
  r && (row.pmAsk = r.id);
}
// a revision posted where the field app was off (the office's desktop) starts its hour when the job is next opened here
function fpPlanSweep(p) {
  try {
    const L = plSheets(p.id, { current: !0 }).filter((s) => s.told && !fpVerified(s) && !s.pmAsk);
    L.forEach(fpPlanArm);
    L.length && save();
    "function" == typeof fTick && fTick();
  } catch (e) {}
}
try {
  if ("function" == typeof plIssue) {
    const fpIssue0 = plIssue;
    plIssue = function (o) {
      const row = fpIssue0.apply(this, arguments);
      try {
        row && fpPlanPosted(row);
      } catch (e) {}
      return row;
    };
  }
} catch (e) {}

// ---- taps ------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t) return;
  if (t.closest("#fp-sheet")) {
    let b;
    if ((b = t.closest("[data-fp-sheetx]"))) return e.preventDefault(), void fpSheetClose();
    if ((b = t.closest("[data-fp-send]"))) return e.preventDefault(), void fpReport();
    if ((b = t.closest("[data-fp-asksend]"))) return e.preventDefault(), void fpAskSend();
    return;
  }
  if (!t.closest("#fa-page [data-fp-root]")) return;
  // a task row's own controls (Done, Accept, Decline, the sheet) belong to src/taskfield.js's listener
  if (t.closest("[data-tkopen], [data-tkrowdone], [data-tkoffacc], [data-tkoffdec]") && !t.closest("[data-fp-row]")) return;
  let b;
  const p = fpJob();
  if ((b = t.closest("[data-fp-tab]"))) return e.preventDefault(), (fpDocQ = ""), (fpTab = b.dataset.fpTab), render(), fpTop();
  if ((b = t.closest("[data-fp-docclr]"))) {
    e.preventDefault();
    fpDocQ = "";
    const q = document.getElementById("fp-docq");
    return q && ((q.value = ""), q.focus()), void fpDocsFill();
  }
  if ((b = t.closest("[data-fp-goto]"))) return e.preventDefault(), (fpTab = fpTabsFor(faMe()).some(([k]) => k === b.dataset.fpGoto) ? b.dataset.fpGoto : fpTab), render(), fpTop();
  // a changed page: the tap opens that page in the platform's viewer (which records that the person opened it)
  if ((b = t.closest("[data-fp-plansheet]"))) return e.preventDefault(), void plOpen(b.dataset.fpPlansheet);
  if ((b = t.closest("[data-fp-planack]"))) return e.preventDefault(), void fpPlanAck();
  if ((b = t.closest("[data-fp-planverify]"))) return e.preventDefault(), void fpPlanVerify();
  if ((b = t.closest("[data-fp-planco]"))) return e.preventDefault(), (fpPlanCo = !fpPlanCo), void render();
  if ((b = t.closest("[data-fp-planstartco]"))) return e.preventDefault(), void (p && "function" == typeof newChangeOrderDialog && newChangeOrderDialog({ clientId: p.clientId, projectId: p.id }));
  if ((b = t.closest("[data-fp-planask]"))) return e.preventDefault(), void fpAskOpen(b.dataset.fpPlanask);
  if ((b = t.closest("[data-fp-callpm]"))) return e.preventDefault(), void fpCallPm();
  if ((b = t.closest("[data-fp-planopen]"))) return e.preventDefault(), void ("plan" === fpSub ? 0 : fpGo("plan"));
  if ((b = t.closest("[data-fp-newrev]"))) return e.preventDefault(), void (p && plIssueDialog({ projectId: p.id }));
  if ((b = t.closest("[data-fp-chatwith]"))) {
    e.preventDefault();
    const T = msgDirectWith(b.dataset.fpChatwith, !0);
    return void (T && (save(), faOpenChat(T.key)));
  }
  if ((b = t.closest("[data-fp-folder]"))) return e.preventDefault(), void fpGo("folder", { folder: b.dataset.fpFolder });
  if ((b = t.closest("[data-fp-sheet]"))) return e.preventDefault(), void plOpen(b.dataset.fpSheet);
  if ((b = t.closest("[data-fp-file]"))) return e.preventDefault(), p && (!S || S.id !== p.id) && setCurrent(p.id), void openFile(b.dataset.fpFile);
  if ((b = t.closest("[data-fp-photo]"))) {
    e.preventDefault();
    // the viewer pages through every photo on the screen, across the days
    const ids = [...(b.closest("[data-fp-root]") || b.closest(".fp-grid")).querySelectorAll("[data-fp-photo]")].map((x) => x.dataset.fpPhoto);
    return void pstLightbox(b.dataset.fpPhoto, ids);
  }
  if ((b = t.closest("button[data-fp-person]"))) {
    e.preventDefault();
    const T = msgDirectWith(b.dataset.fpPerson, !0);
    return void (T && (save(), faOpenChat(T.key)));
  }
  if ((b = t.closest("[data-fp-mode]"))) return e.preventDefault(), (fpMode = b.dataset.fpMode), void render();
  if ((b = t.closest("[data-fp-week]"))) return e.preventDefault(), (fpWeek += +b.dataset.fpWeek || 0), void render();
  if ((b = t.closest("[data-fp-bar], button[data-fp-row]"))) {
    e.preventDefault();
    if (!fpMaySched(faMe())) return;
    return void fpGo("phase", { phase: b.dataset.fpBar || b.dataset.fpRow });
  }
  if ((b = t.closest("[data-fp-late]"))) return e.preventDefault(), void fpSheetOpen("late");
  if ((b = t.closest("[data-fp-done]"))) return e.preventDefault(), void fpSheetOpen("done");
  if ((b = t.closest("[data-fp-addtask]"))) return e.preventDefault(), void fpNtStart(fpPhase);
  if ((b = t.closest("[data-fp-newtask]"))) return e.preventDefault(), void fpNtStart("");
  if ((b = t.closest("[data-fp-nt-sched]"))) {
    e.preventDefault();
    const tt = document.getElementById("fp-nt-title");
    fpNt && ((fpNt.title = tt ? tt.value : fpNt.title), (fpNt.sched = b.dataset.fpNtSched), (fpNt.picked = !0));
    return void render();
  }
  if ((b = t.closest("[data-fp-create]"))) return e.preventDefault(), void fpNtCreate();
});
// New Task keeps what is typed and chosen; a new due date moves the suggestion (unless the person picked a phase)
document.addEventListener("input", (e) => {
  const f = e.target;
  if (!f || !fpNt) return;
  "fp-nt-title" === f.id && (fpNt.title = f.value);
});
document.addEventListener("change", (e) => {
  const f = e.target;
  if (f && f.dataset && f.dataset.fpLead && f.closest("#fa-page [data-fp-root]")) return void fpLeadSet(f.dataset.fpLead, f.value);
  if (!f || !fpNt || !f.closest || !f.closest("#fa-page [data-fp-root]")) return;
  if ("fp-nt-who" === f.id) return void (fpNt.who = f.value);
  if ("fp-nt-due" === f.id && f.value) {
    const p = fpJob();
    (fpNt.due = f.value), fpNt.picked || (fpNt.sched = fpSuggest(p, f.value, faMe(), fpNt.from));
    render();
  }
});

// ---- the look: the frame's colors only ----------------------------------------------------------------------------------
const FP_CSS = `
body.fa-on.fa-proj.fp-sub #fa-bar{display:none}
body.fa-on.fa-proj.fp-sub #fa-page{bottom:0}
body.fa-on.fa-proj #fa-page > section{background:var(--fa-ground);min-height:100%;padding-bottom:28px}
#fa-top a.fa-ib{text-decoration:none}
.fp-tabs{overflow-x:auto;scrollbar-width:none}
.fp-tabs::-webkit-scrollbar{display:none}
.fp-tn{font-style:normal;min-width:16px;height:16px;padding:0 4px;margin-left:4px;border-radius:3px;background:var(--fa-ink);color:var(--fa-card);font-size:10px;font-weight:700;display:inline-flex;align-items:center;justify-content:center;vertical-align:1px}
#fp-body[data-fp-on="today"],#fp-body[data-fp-on="photos"],#fp-body[data-fp-on="docs"],#fp-body[data-fp-on="people"],#fp-body[data-fp-on="sched"],#fp-body[data-fp-on="tasks"],#fa-page #fp-folder{padding:0;gap:0}
/* People, Schedule and Tasks to the standard: a card is a flat section on the grey ground, squared */
#fp-body[data-fp-on="sched"] .fp-card,#fp-body[data-fp-on="tasks"] .fp-card{border-radius:0;padding:0;background:none}
#fp-body[data-fp-on="sched"] .fp-ch,#fp-body[data-fp-on="tasks"] .fp-ch{padding:14px 16px 6px;min-height:0;gap:8px;font-size:13px}
#fp-body[data-fp-on="sched"] .fp-ch .fp-n,#fp-body[data-fp-on="tasks"] .fp-ch .fp-n{background:none;padding:0;min-width:0;height:auto;color:var(--fa-ink);font-size:13px;font-weight:700}
#fp-body[data-fp-on="sched"] .fp-card > .fp-row{padding:8px 16px;background:var(--fa-card);border-top:1px solid var(--fa-rule);width:100%}
#fp-body[data-fp-on="sched"] .fp-card > .fp-row:last-child,#fp-body[data-fp-on="tasks"] .fp-tk{border-bottom:1px solid var(--fa-rule)}
#fp-body[data-fp-on="sched"] .fp-card > .fp-none,#fp-body[data-fp-on="tasks"] .fp-none{background:var(--fa-card);padding:14px 16px;border-top:1px solid var(--fa-rule)}
#fp-body[data-fp-on="sched"] .fp-card > .fp-none{border-bottom:1px solid var(--fa-rule)}
#fp-body[data-fp-on="sched"] .fp-tag,#fp-body[data-fp-on="tasks"] .fp-tag{border-radius:4px}
#fp-body[data-fp-on="sched"] .fp-seg{margin:10px 16px 0;border-radius:4px;gap:4px;padding:3px}
#fp-body[data-fp-on="sched"] .fp-seg button{border-radius:2px}
#fp-body[data-fp-on="sched"] .fp-card[data-fp-timeline]{background:var(--fa-card);margin-top:10px;padding:4px 16px 12px;border-top:1px solid var(--fa-rule);border-bottom:1px solid var(--fa-rule)}
#fp-body[data-fp-on="tasks"] .fp-top-acts{padding:10px 16px 0}
#fp-body[data-fp-on="tasks"] .fp-btn{min-height:44px;border-radius:4px;font-size:14px;font-weight:700;padding:0 14px}
#fp-body[data-fp-on="tasks"] .fp-tk{background:var(--fa-card);border-top:1px solid var(--fa-rule);padding:0 16px}
#fp-body[data-fp-on="tasks"] .fp-tk .tkr-done,#fp-body[data-fp-on="tasks"] .fp-tk .btn{border-radius:4px}
#fp-body[data-fp-on="people"] .fp-leadsel{border-radius:4px;max-width:118px}
#fp-body[data-fp-on="people"] .fpt-row{cursor:default;min-height:58px}
.fpp-on{color:var(--fa-ok);font-weight:600}
#fa-page #fp-folder{display:block}
#fp-body[data-fp-on="docs"] .fp-top-acts{padding:10px 16px 0}
#fp-body[data-fp-on="docs"] .fp-btn{min-height:44px;border-radius:4px;font-size:14px;font-weight:700;padding:0 14px}
.fpd-srch{padding:10px 16px}
.fpd-sf{height:46px;display:flex;align-items:center;gap:8px;padding:0 12px;background:var(--fa-card);border:1px solid var(--fa-rule);border-radius:4px;color:var(--fa-ink3)}
.fpd-sf input{flex:1;min-width:0;height:44px;border:0;outline:0;background:none;color:var(--fa-ink);font:inherit;font-size:16px;padding:0;-webkit-appearance:none;appearance:none}
.fpd-sf:focus-within{border-color:var(--fa-ink)}
.fpd-sf input::-webkit-search-cancel-button,.fpd-sf input::-webkit-search-decoration{-webkit-appearance:none;display:none}
.fpd-sf{padding-right:0}
.fpd-clr[hidden]{display:none}
.fpd-clr:not([hidden]){display:flex}
.fpd-clr{flex:none;width:44px;height:44px;border:0;background:none;color:var(--fa-ink2);align-items:center;justify-content:center;padding:0;cursor:pointer}
.fpd-row{min-height:56px}
.fpd-num{flex:none;min-width:54px;height:30px;padding:0 6px;display:flex;align-items:center;justify-content:center;background:var(--fa-tint);color:var(--fa-ink);border-radius:4px;font-size:12.5px;font-weight:700}
.fpd-num.ch{background:var(--fa-warn2);color:var(--fa-warn)}
.fpd-fo{min-height:48px}
.fpd-fo.empty .fpt-rt{color:var(--fa-ink3);font-weight:500}
.fpd-ct{flex:none;min-width:18px;text-align:right;font-size:14px;font-weight:700;font-variant-numeric:tabular-nums}
.fpd-ct.none{font-size:12.5px;font-weight:500;color:var(--fa-ink3)}
.fpd-nochev{flex:none;width:16px}
.fpt-gridwrap{background:var(--fa-card);border-top:1px solid var(--fa-rule);border-bottom:1px solid var(--fa-rule);padding:8px 16px}
.fpt-gridwrap .fp-grid{gap:4px;padding:0}
.fpt-gridwrap .fp-ph{border-radius:2px}
.fpt-sec{min-height:32px;display:flex;align-items:center;gap:8px;padding:6px 16px 0;font-size:12px;color:var(--fa-ink3)}
.fpt-sec b{font-weight:700}
.fpt-n{font-weight:700;color:var(--fa-ink)}
.fpt-list{background:var(--fa-card);border-top:1px solid var(--fa-rule);border-bottom:1px solid var(--fa-rule);display:flex;flex-direction:column}
.fpt-row{width:100%;display:flex;align-items:center;gap:10px;min-height:54px;padding:5px 16px;border:0;border-top:1px solid var(--fa-rule);background:none;color:var(--fa-ink);text-align:left;font:inherit}
.fpt-list > .fpt-row:first-child{border-top:0}
button.fpt-row{cursor:pointer}
button.fpt-row:active{background:var(--fa-tint)}
.fpt-row .fa-chev{color:var(--fa-ink3);flex:none;display:flex}
.fpt-mid{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}
.fpt-rt{font-size:15px;font-weight:600;line-height:1.25;color:var(--fa-ink);overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.fpt-rs{font-size:12.5px;color:var(--fa-ink3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fpt-rs.warn{color:var(--fa-warn);font-weight:600}
.fpt-rs.bad{color:var(--fa-bad);font-weight:600}
.fpt-dot{width:9px;height:9px;border-radius:5px;flex:none;background:var(--fa-rule)}
.fpt-dot.in{background:var(--fa-ok)}
.fpt-dot.warn{background:var(--fa-warn)}
.fpt-dot.miss{background:var(--fa-bad)}
.fpt-st{flex:none;font-size:12.5px;font-weight:600;color:var(--fa-ink3);white-space:nowrap}
.fpt-st.in,.fpt-st.ok{color:var(--fa-ok)}
.fpt-st.warn{color:var(--fa-warn)}
.fpt-st.miss{color:var(--fa-bad)}
.fpt-ic{flex:none;width:44px;height:44px;display:flex;align-items:center;justify-content:center;color:var(--fa-ink);border:1px solid var(--fa-rule);border-radius:4px;background:var(--fa-card);text-decoration:none;cursor:pointer;padding:0}
.fpt-ic0{flex:none;width:44px}
.fpt-pc{flex:none;width:74px;display:flex;flex-direction:column;align-items:flex-end;gap:4px}
.fpt-pc b{font-size:13px;font-weight:700;font-variant-numeric:tabular-nums}
.fpt-pc i{display:block;width:74px;height:6px;background:var(--fa-tint);border-radius:1px;position:relative;overflow:hidden}
.fpt-pc u{position:absolute;left:0;top:0;bottom:0;background:var(--fa-ink)}
.fpt-more{min-height:44px}
.fpt-more .fpt-rs{font-size:13px;color:var(--fa-ink2)}
.fpt-more > b{flex:none;font-size:13px;font-weight:700}
.fpt-dy{flex:none;width:74px;font-size:12.5px;font-weight:600;color:var(--fa-ink2)}
.fp-plan.fpt-plan{border-radius:0;border-bottom:1px solid var(--fa-rule)}
.fpt-plan .fp-sheet{padding-left:16px;padding-right:16px}
.fpt-alert{display:flex;align-items:center;gap:12px;padding:8px 16px}
.fpt-am{flex:1;min-width:0;min-height:44px;display:flex;flex-direction:column;justify-content:center;gap:1px;border:0;background:none;text-align:left;font:inherit;color:var(--fa-ink);padding:0}
button.fpt-am{cursor:pointer}
.fpt-am b{font-size:15px;font-weight:700}
.fpt-al{font-size:12.5px;color:var(--fa-ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#fp-body[data-fp-on="today"] .fp-btn{min-height:44px;border-radius:4px;font-size:14px;font-weight:700;padding:0 14px}
.fpt-list.fp-tk .tkr-row{min-height:54px;padding:5px 16px}
.fpt-list.fp-tk .tkr-mid b{font-size:15px}
.fpt-list.fp-tk .tkr-m{font-size:12.5px;color:var(--fa-ink3)}
.fpt-list.fp-tk .btn,.fpt-list.fp-tk .tkr-done{border-radius:4px;border:1.5px solid var(--fa-ink);font-size:14px;font-weight:700}
.fp-head{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:1px}
.fp-ht{font-size:18px;font-weight:700;color:var(--fa-ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fp-hs{font-size:12px;color:var(--fa-ink3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fp-tabs{position:sticky;top:0;z-index:2;display:flex;gap:2px;padding:0 6px;background:var(--fa-ground);border-bottom:1px solid var(--fa-rule)}
#fa-page .fp-tab{flex:1 1 auto;min-width:44px;min-height:44px;height:44px;border:0;border-bottom:2px solid transparent;background:none;color:var(--fa-ink2);font:inherit;font-size:13px;font-weight:600;padding:0 2px;cursor:pointer;white-space:nowrap}
#fa-page .fp-tab.on{color:var(--fa-active);border-bottom-color:var(--fa-active);font-weight:700}
#fp-body{padding:12px 12px 0;display:flex;flex-direction:column;gap:12px}
#fp-folder,#fp-phase,#fp-newtask{padding:12px;display:flex;flex-direction:column;gap:12px}
.fp-card{background:var(--fa-card);border-radius:14px;padding:4px 14px;display:flex;flex-direction:column}
.fp-ch{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:700;color:var(--fa-ink2);padding:12px 0 4px;min-height:44px}
.fp-n{min-width:22px;height:22px;padding:0 6px;border-radius:11px;background:var(--fa-tint);color:var(--fa-ink);font-size:12px;display:inline-flex;align-items:center;justify-content:center}
.fp-row{width:100%;display:flex;align-items:center;gap:10px;min-height:56px;padding:8px 0;border:0;border-top:1px solid var(--fa-rule);background:none;color:var(--fa-ink);text-align:left;font:inherit;cursor:pointer}
.fp-card > .fp-row:first-child,.fp-ch + .fp-row{border-top:0}
div.fp-row{cursor:default}
.fp-row:active{background:var(--fa-tint)}
.fp-mid{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.fp-rt{font-size:16px;font-weight:600;color:var(--fa-ink);overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.fp-rs{font-size:13px;color:var(--fa-ink2);overflow-wrap:anywhere}
.fp-rs.bad,.fp-tl-r .warn{color:var(--fa-bad);font-weight:600}
.fp-right{flex:none;font-size:13px;color:var(--fa-ink2)}
.fp-ic{color:var(--fa-ink3);display:flex}
.fp-tag{flex:none;font-size:12px;font-weight:600;padding:3px 8px;border-radius:8px;background:var(--fa-tint);color:var(--fa-ink2)}
.fp-tag.warn{background:var(--fa-warn2);color:var(--fa-warn)}
.fp-tag.sug{background:var(--fa-tint);color:var(--fa-active)}
.fp-none{padding:14px 0;font-size:14px;color:var(--fa-ink3)}
.fp-alert{display:flex;align-items:center;gap:10px;padding:12px 14px;border-radius:14px;background:var(--fa-warn2);color:var(--fa-ink)}
.fp-alert b{font-size:15px}
.fp-al-i{color:var(--fa-warn);display:flex;flex:none}
.fp-btn{min-height:48px;min-width:44px;padding:0 16px;border-radius:12px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;display:inline-flex;align-items:center;justify-content:center;gap:6px;cursor:pointer;flex:none}
.fp-primary{background:var(--fa-primary);color:var(--fa-on-primary);border-color:var(--fa-primary)}
.fp-wide{width:100%}
.fp-link{margin-left:auto;min-height:44px;border:0;background:none;color:var(--fa-active);font:inherit;font-size:14px;font-weight:700;display:inline-flex;align-items:center;gap:4px;cursor:pointer;padding:0 4px}
.fp-top-acts{display:flex;justify-content:flex-end}
.fp-onsite{padding:4px 0 14px;font-size:15px;color:var(--fa-ink)}
.fp-tk .tkr-row{display:flex;align-items:center;gap:10px;min-height:56px;padding:8px 0;border-top:1px solid var(--fa-rule);background:none;color:var(--fa-ink)}
.fp-tk .tkr-row:first-child{border-top:0}
.fp-tk .tkr-mid{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.fp-tk .tkr-mid b{font-size:16px;font-weight:600;color:var(--fa-ink)}
.fp-tk .tkr-m{font-size:13px;color:var(--fa-ink2)}
.fp-tk .tkr-row.late .tkr-m{color:var(--fa-bad)}
.fp-tk .btn,.fp-tk .tkr-done{min-height:44px;min-width:44px;border-radius:12px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);display:inline-flex;align-items:center;gap:4px;padding:0 12px;font-weight:600}
.fp-num{flex:none;min-width:58px;height:36px;padding:0 6px;border-radius:8px;background:var(--fa-tint);color:var(--fa-active);font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center}
.fp-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;padding:4px 0 14px}
.fp-ph{aspect-ratio:1;border:0;border-radius:8px;overflow:hidden;background:var(--fa-tint);padding:0;cursor:pointer;min-height:44px}
.fp-ph img{width:100%;height:100%;object-fit:cover;display:block}
.fp-seg{display:flex;gap:8px;padding:4px;border-radius:12px;background:var(--fa-tint)}
#fa-page .fp-seg button{flex:1;min-height:44px;height:44px;border:0;border-radius:9px;background:none;color:var(--fa-ink2);font:inherit;font-size:15px;font-weight:600;cursor:pointer}
#fa-page .fp-seg button.on{background:var(--fa-card);color:var(--fa-ink);font-weight:700}
.fp-tl-nav{display:flex;align-items:center;justify-content:space-between;padding:4px 0}
.fp-tl-t{font-size:16px;font-weight:700;color:var(--fa-ink)}
.fp-tl{position:relative;padding:28px 0 8px}
.fp-tl-grid{position:absolute;inset:0 0 0 0;pointer-events:none}
.fp-wk{position:absolute;top:0;bottom:0;border-left:1px solid var(--fa-rule);font-size:11px;font-weight:600;color:var(--fa-ink3);padding-left:3px}
.fp-tline{position:absolute;top:18px;bottom:0;border-left:2px dotted var(--fa-bad)}
.fp-tl-today{position:relative;height:16px;overflow:hidden;font-size:11px;font-weight:700;color:var(--fa-bad)}
.fp-tl-today span{position:absolute;transform:translateX(-50%)}
.fp-tl-row{position:relative;width:100%;min-height:52px;display:flex;flex-direction:column;gap:5px;padding:6px 0;border:0;background:none;text-align:left;font:inherit;color:var(--fa-ink);cursor:pointer}
.fp-tl-row:active{background:var(--fa-tint)}
.fp-tl-h{display:flex;gap:8px;align-items:baseline;min-width:0}
.fp-tl-h .fp-rt{flex:1;font-size:14px;-webkit-line-clamp:1}
.fp-tl-r{flex:none;font-size:12px;color:var(--fa-ink2)}
.fp-track{position:relative;height:12px;display:block}
.fp-track i{position:absolute;top:0;height:12px;border-radius:6px;overflow:hidden;display:block}
.fp-track i b{display:block;height:100%;background:var(--fa-primary)}
.st-done{background:var(--fa-ok)}
.st-doing{background:var(--fa-rule)}
.st-later{background:var(--fa-rule)}
.st-hold{background:var(--fa-warn2);box-shadow:inset 0 0 0 1.5px var(--fa-warn)}
.fp-dia,.fp-dia-k{position:absolute;top:1px;width:10px;height:10px;background:var(--fa-ink);transform:translateX(-50%) rotate(45deg)}
.fp-legend{display:flex;flex-wrap:wrap;gap:6px 12px;padding:10px 0 14px;font-size:12px;color:var(--fa-ink2)}
.fp-legend > span{display:inline-flex;align-items:center;gap:5px}
.fp-legend i{width:18px;height:8px;border-radius:4px;display:inline-block}
.fp-legend i.st-doing{background:var(--fa-primary)}
.fp-legend .fp-dia-k{position:static;width:8px;height:8px;transform:rotate(45deg);border-radius:0}
.fp-ph-top{display:flex;align-items:baseline;justify-content:space-between;gap:8px;padding:12px 0 8px;font-size:16px}
.fp-prog{height:10px;border-radius:5px;background:var(--fa-rule);overflow:hidden;margin-bottom:8px}
.fp-prog i{display:block;height:100%;border-radius:5px}
.fp-prog i.st-doing{background:var(--fa-primary)}
.fp-card > .fp-rs:last-child{padding-bottom:12px}
.fp-acts{position:sticky;bottom:0;display:flex;gap:12px;padding:12px 0 4px;background:var(--fa-ground)}
.fp-acts .fp-btn{flex:1}
.fp-field{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600;color:var(--fa-ink2);padding:8px 0}
.fp-field textarea,.fp-field select,.fp-field input{font:inherit;font-size:16px;color:var(--fa-ink);background:var(--fa-card);border:1px solid var(--fa-rule);border-radius:10px;padding:10px 12px;min-height:44px;width:100%;box-sizing:border-box}
.fp-big textarea{font-size:18px;font-weight:600;border:0;padding:4px 0;resize:none}
.fp-line{flex-direction:row;align-items:center;justify-content:space-between;gap:12px;font-size:16px;color:var(--fa-ink);border-top:1px solid var(--fa-rule);min-height:56px}
.fp-card > .fp-line:first-child{border-top:0}
.fp-line select,.fp-line input{width:auto;max-width:60%;border:0;text-align:right;color:var(--fa-ink2);background:none}
.fp-radio{width:100%;display:flex;align-items:center;gap:12px;min-height:56px;padding:6px 0;border:0;border-top:1px solid var(--fa-rule);background:none;text-align:left;font:inherit;color:var(--fa-ink);cursor:pointer}
.fp-radio:first-child{border-top:0}
.fp-dot{width:24px;height:24px;flex:none;border-radius:50%;border:2px solid var(--fa-ink3);box-sizing:border-box}
.fp-dot.on{border:7px solid var(--fa-active)}
.fp-bottom{position:sticky;bottom:0;padding:12px 0 4px;background:var(--fa-ground)}
#fp-sheet{position:fixed;inset:0;z-index:62}
.fp-sheet{gap:8px}
.fp-sh-t{font-size:18px;font-weight:700;color:var(--fa-ink)}
.fp-sh-h{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:700;color:var(--fa-ink2);padding-top:6px}
.fp-sh-l{display:flex;flex-direction:column}
#fp-plan{padding:12px;display:flex;flex-direction:column;gap:12px}
.fp-plan{background:var(--fa-warn2);border-radius:14px;display:flex;flex-direction:column}
.fp-plan .fp-row{padding:8px 14px;border-top:1px solid var(--fa-rule);width:auto}
.fp-ch-line{display:flex;gap:10px;align-items:flex-start;width:100%;min-height:48px;padding:8px 0 8px 4px;border:0;border-top:1px dashed var(--fa-rule);background:none;color:var(--fa-ink);font:inherit;font-size:15px;text-align:left;cursor:pointer}
.fp-ch-n{flex:none;width:24px;height:24px;border-radius:12px;background:var(--fa-warn2);color:var(--fa-warn);font-size:12px;font-weight:700;display:inline-flex;align-items:center;justify-content:center}
.fp-st{padding:8px 0 12px;font-size:13px;color:var(--fa-ink2);display:flex;flex-direction:column;gap:3px}
.fp-st .bad{color:var(--fa-bad);font-weight:600}
.fp-st .ok{color:var(--fa-ok);font-weight:600}
.fp-pacts{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.fp-pacts .fp-btn{min-width:0;padding:0 8px;font-size:15px;text-align:center;line-height:1.15}
.fp-pacts .fp-wide{grid-column:1 / -1}
.fp-btn[aria-pressed="true"]{border-color:var(--fa-active);color:var(--fa-active);box-shadow:inset 0 0 0 1px var(--fa-active)}
.fp-leadsel{flex:none;max-width:132px;min-height:44px;font:inherit;font-size:13px;color:var(--fa-ink);background:var(--fa-card);border:1px solid var(--fa-rule);border-radius:10px;padding:0 6px}
`;
function fpCss() {
  if (document.getElementById("fp-css")) return;
  const s = document.createElement("style");
  (s.id = "fp-css"), (s.textContent = FP_CSS), document.head.appendChild(s);
}
/*<</fieldproject.js>>*/
