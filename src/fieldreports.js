/*<<fieldreports.js>>*/
/* ==== the field app's reports as PDF (lane FA-Reports, Alan 12-17: docs/FIELD_APP.md "Pages 16 and 17 settled, and PDF
   reports asked for", "Reports do not write or send themselves", "What the client report holds"; mock-ups Report 18,
   ReportForeman 18d, ReportPDF 18a, ReportSend 18b, ToDoReport 18c) =====================================================
   Everything here draws only while the field app is on (faOn, src/fieldapp.js); with the switch off nothing here runs
   and the platform is unchanged.

   Who. PMs, foremen and the owner make reports (Alan: "PM's, foreman, and I can make reports. Foreman does not make
   client reports."). A foreman is offered Daily, Weekly and Monthly, never Client. Crew, drivers and everyone else have
   no entry.
   Where. The menu's Reports (every report on the person's jobs) and the project page's Documents, a Reports row under
   the folders (that job's). Both lists carry Create Report.
   The four screens, each one of the frame's own (FF_OWN, src/fieldfirst.js):
     reports   the reports made, newest first; a row opens the report.
     frmake    Create Report: the kind, the job, the period, what to include, and the report itself as it will print,
               built from the app's own records for the period: the daily log, the schedule lines done or moved on,
               tasks done, photos, hours by person, sheets revised, flags, deliveries, what is still open. Create PDF.
     frpdf     the report made: its pages, Choose Recipients, Open PDF, Edit.
     frsend    who gets it: the client (a client report only, a PM or the owner only) and the people on the job, a note,
               and one button that says who it goes to. Nothing is sent before that tap.
   Money. The field sees no money: a foreman's report has hours, never cost, and Labor Cost is not offered to him. A PM
   and the owner have Labor Cost on by default on their own reports (approved hours only, the figure job cost carries;
   laborSplit). A client report has no hours and no cost: the two are not switches that are off, they are not in its
   list (frSectionsFor), its builder never reads the clock, a dollar amount typed into a record's name is cut from it,
   and frClientGuard refuses to make one that still holds an amount or hours. A report with labor cost is filed under a
   money category (FILE_MONEY_CATS), so the platform's own rule keeps it out of a field person's Documents, and it can
   be sent only to people who may see cost.
   The PDF. The platform's own writer (src/docview.js: dvPdfRead reads a page-width render, dvPdfBuild writes the file,
   standard fonts, photos as JPEG). No library, nothing from a network. One firm look whichever look the sender uses.
   Sending. The platform's chats: a staff recipient gets the PDF in their direct chat with the sender (msgDirectWith,
   msgPostDm); the client gets it in the job's client conversation, the file is shared with them (shareClient), the
   send is logged in the outbox (DB.outbox, kind "report") and, on the hosted copy, mailed through the outbox's own
   door (bnSend). Each send is written on the report (who, when, to whom) and in the audit trail.
   The reminder. The Standard's recurring duties already put one item a week per job on the job's lead: the Friday
   client update (TDY_DUTY.friday, tdyRecurDue, tdyRecurSweep; a task on the job). In the field app that item opens
   Create Report with Weekly and its week set, filled in from the week's records. One duty is added for the month's end
   (monthreport: the job's lead, due the month's last working day, only for a job with activity in the month, only
   while the switch is on). A reminder never makes or sends a report.

   Design gate (BACKLOG §1.16): the store extended is the job's documents (p.files, the blob through putBlob): a report
   is a file there with f.report = { kind, from, to, sections, pages, cost, byUid, madeAt, sent[] }. The queue extended
   is the Standard's recurring duties (TDY_DUTY, tdyRecurDue), which land on the one task list. The send path is the
   chats and the outbox. No new store, list or queue.
   Suite: tests/field_reports_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
const FR_KINDS = [
  ["daily", "Daily"],
  ["weekly", "Weekly"],
  ["monthly", "Monthly"],
  ["client", "Client"],
];
const FR_NAME = { daily: "Daily Report", weekly: "Weekly Report", monthly: "Monthly Report", client: "Client Report" };
const FR_SECTIONS = {
  work: "Work Done",
  photos: "Photos",
  open: "Still Open",
  hours: "Hours",
  cost: "Labor Cost",
  plans: "Plan Changes",
  flags: "Flags",
  deliveries: "Deliveries",
  next: "Coming Next",
  decisions: "Needs Your Decision",
};
const FR_MAKERS = ["pm", "owner", "foreman"];
const FR_OFFICE = ["pm", "owner"];
const frMay = (u) => !!u && FR_MAKERS.includes(u.role);
const frMayClient = (u) => !!u && FR_OFFICE.includes(u.role);
// labor cost: the people the platform shows money to who also make reports; never a field role
const frMayCost = (u) => !!u && FR_OFFICE.includes(u.role) && !("function" == typeof laborNoMoney && laborNoMoney(u.role));
const frKindsFor = (u) => FR_KINDS.filter(([k]) => "client" !== k || frMayClient(u));
// what a kind may hold, for the person making it. A client report's list has no hours and no cost in it at all.
function frSectionsFor(kind, u) {
  if ("client" === kind) return ["work", "photos", "next", "decisions"];
  return ["work", "photos", "open", "hours"].concat(frMayCost(u) ? ["cost"] : [], ["plans", "flags", "deliveries"]);
}
const FR_IC = {
  report: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
  prev: '<path d="M15 5l-7 7 7 7"/>',
  next: '<path d="M9 5l7 7-7 7"/>',
};
const frSvg = (k, n, w) => `<svg viewBox="0 0 24 24" width="${n || 20}" height="${n || 20}" fill="none" stroke="currentColor" stroke-width="${w || 1.9}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FR_IC[k] || FA_IC[k] || ""}</svg>`;
const frE = (s) => faEsc(s);

// ---- the report being made ------------------------------------------------------------------------------------------------
let frS = null, // { pid, kind, at, inc: { section: bool }, file, to: { id: bool }, note, fromPid }
  frBusy = !1,
  frListPid = ""; // the Reports list of one job, or "" for all the person's jobs
const frJobOf = (pid) => (DB.projects || []).find((p) => p.id === pid) || null;
const frJob = () => (frS ? frJobOf(frS.pid) : null);
const frJobs = (u) => {
  try {
    return faJobs(u);
  } catch (e) {
    return [];
  }
};
function frDefaults(kind, u, was) {
  const inc = {};
  frSectionsFor(kind, u).forEach((k) => (inc[k] = was && k in was ? was[k] : !0));
  return inc;
}
// the period a kind covers around a day: a day, Monday to Sunday, the month; a client report is the week's
function frPeriod(kind, at) {
  if ("daily" === kind) return { from: at, to: at };
  if ("monthly" === kind) {
    const y = +at.slice(0, 4),
      m = +at.slice(5, 7),
      last = new Date(y, m, 0).getDate();
    return { from: `${at.slice(0, 7)}-01`, to: `${at.slice(0, 7)}-${String(last).padStart(2, "0")}` };
  }
  const mon = fpMonday(at);
  return { from: mon, to: fpDay(mon, 6) };
}
const frMonthName = (d) => new Date(`${d.slice(0, 7)}-15T12:00:00`).toLocaleDateString("en-US", { month: "long", year: "numeric" });
// the period in words, as parts: [app's words, the date] so the Spanish pass reads each in its turn
function frPeriodParts(kind, at) {
  const P = frPeriod(kind, at);
  if ("daily" === kind) return ["", fmtL(at)];
  if ("monthly" === kind) return ["", frMonthName(at)];
  return ["Week of", fpShort(P.from)];
}
const frPeriodHtml = (kind, at) => {
  const [a, b] = frPeriodParts(kind, at);
  return `${a ? `<span>${frE(a)}</span> ` : ""}<span>${frE(b)}</span>`;
};
const frPeriodText = (kind, at) => {
  const P = frPeriod(kind, at);
  return "daily" === kind ? fmtL(at) : "monthly" === kind ? frMonthName(at) : `Week of ${fpShort(P.from)} to ${fpShort(P.to)}`;
};
function frStep(kind, at, d) {
  if ("daily" === kind) return fpDay(at, d);
  if ("monthly" === kind) {
    const x = new Date(+at.slice(0, 4), +at.slice(5, 7) - 1 + d, 1);
    return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-01`;
  }
  return fpDay(at, 7 * d);
}
const frIn = (d, from, to) => {
  const x = String(d || "").slice(0, 10);
  return !!x && x >= from && x <= to;
};

// ---- the period's records, read from the app (nothing typed) ----------------------------------------------------------------
// a dollar amount inside a record's name never rides into a client report
const frNoMoney = (s) =>
  String(s || "")
    .replace(/\s*[(\[]?\s*\$\s?\d[\d,]*(?:\.\d+)?\s?[kKmM]?\b\s*[)\]]?/g, "")
    .replace(/\s{2,}/g, " ")
    .trim();
function frWork(p, from, to, client) {
  const out = [],
    seen = new Set(),
    add = (title, sub) => {
      const t = String(title || "").trim(),
        k = t.toLowerCase();
      t && !seen.has(k) && (seen.add(k), out.push({ title: t, sub: sub || "" }));
    };
  // the schedule: lines finished in the period, and lines whose progress was marked in it
  fpPhases(p).forEach((t) => {
    const name = client ? frNoMoney(t.clientTitle || fpName(t)) : fpName(t);
    if ("done" === t.status && frIn(t.actualEnd || t.end, from, to)) return add(name, "Done");
    let L = [];
    try {
      L = ("function" == typeof prgLog ? prgLog(t) : []).filter((x) => frIn(x.on, from, to));
    } catch (e) {}
    L.length && add(name, `${L[L.length - 1].pct}% done`);
  });
  // a client report holds the schedule's record only: what the foreman wrote that day, and who did it, stay inside
  if (client) return out;
  ("function" == typeof dlLogs ? dlLogs(p.id) : [])
    .filter((l) => "draft" !== l.status && frIn(l.date, from, to))
    .sort((a, b) => String(a.date).localeCompare(String(b.date)))
    .forEach((l) => (l.done || []).forEach((d) => add(String(d).replace(/\s*\u2014\s*/g, ": "), fmtL(l.date))));
  (p.actions || []).filter((a) => "done" === a.status && frIn(a.completedAt, from, to)).forEach((a) => add(a.title, "Task done"));
  return out;
}
const frPhotos = (p, from, to) => fpPhotos(p).filter((x) => frIn(x.at || x.date, from, to));
// what is still open on the job. A field person's report lists the field's own tasks only, as their project page does
// (the office's tasks can carry money in their words), and an amount typed into a title is cut.
function frOpen(p, u) {
  const out = [],
    field = !frMayCost(u),
    fieldOwner = (t) => {
      const x = (DB.users || []).find((y) => y.id === (t.ownerUid || "") || (y.name && tkFirst(y.name) === tkFirst(t.owner || t.assignee || "")));
      return !!x && msgIsField(x);
    };
  try {
    tkAll({ open: !0 })
      .filter((t) => t.projectId === p.id && "sched" !== t.kind && "draft" !== t.kind && !t.approval && (!field || (("action" === t.kind || "issue" === t.kind) && fieldOwner(t))))
      .sort((a, b) => String(a.due || "9999").localeCompare(String(b.due || "9999")))
      .slice(0, 12)
      .forEach((t) => out.push({ title: field ? frNoMoney(t.title) : t.title || "", sub: [tkFirst(t.owner || t.assignee || ""), t.due ? fmtL(t.due) : ""].filter(Boolean).join(" \u00b7 ") }));
  } catch (e) {}
  return out;
}
const frLive = (t) => !!t && !/^(void|rejected)$/.test(String(t.status || ""));
function frTime(p, from, to) {
  return (DB.time || []).filter((t) => t.projectId === p.id && frLive(t) && frIn("function" == typeof timeWorkDay ? timeWorkDay(t) : t.date, from, to));
}
// hours by person: the clock's own reading (overlapping punches once, late time on its day), as My Hours reads a day
function frHours(p, from, to) {
  const by = {};
  frTime(p, from, to).forEach((t) => (by[t.empId] = by[t.empId] || []).push(t));
  const rows = Object.keys(by)
    .map((id) => {
      const e = (DB.employees || []).find((x) => x.id === id);
      return { id: id, name: (e && e.name) || "Someone", h: ffDayH(by[id]), list: by[id] };
    })
    .filter((r) => r.h > 0)
    .sort((a, b) => b.h - a.h || a.name.localeCompare(b.name));
  return { rows: rows, total: r2(rows.reduce((a, r) => a + r.h, 0)) };
}
// labor cost by person: approved hours only, the figure job cost carries (laborSplit); hours waiting are said beside it
function frCost(p, from, to) {
  const H = frHours(p, from, to);
  let cost = 0,
    h0 = 0,
    c0 = 0;
  const rows = H.rows.map((r) => {
    const s = laborSplit(r.list);
    cost += s.cost;
    h0 += s.hoursNotApproved;
    c0 += s.laborNotApproved;
    return { name: r.name, h: s.hours, cost: s.cost };
  });
  return { rows: rows.filter((r) => r.h > 0 || r.cost > 0), total: r2(cost), waitH: r2(h0), waitCost: r2(c0) };
}
function frPlans(p, from, to) {
  try {
    return plSheets(p.id, { current: !0 })
      .filter((s) => frIn(s.issuedOn, from, to))
      .map((s) => ({ title: `${s.number} Rev ${s.rev}`, sub: String(s.title || "").replace(/\s*\u2014\s*/g, ", ") }));
  } catch (e) {
    return [];
  }
}
function frFlags(p, from, to) {
  return (((DB.field || {}).raises) || [])
    .filter((r) => r.projectId === p.id && frIn(r.at, from, to))
    .map((r) => ({
      title: String(r.title || (("undefined" != typeof F_TYPES && F_TYPES[r.type]) || {}).n || "Flag").replace(/\s*\u2014\s*/g, ": "),
      sub: [r.by || "", /^(answered|closed)$/.test(String(r.status || "")) ? "Answered" : "Not Answered"].filter(Boolean).join(" \u00b7 "),
    }));
}
// deliveries: by vendor and item, never an amount
function frDeliveries(p, from, to) {
  const out = [];
  (DB.pos || [])
    .filter((po) => po.projectId === p.id && frIn(po.expected, from, to) && !/^(draft|void|cancelled)$/.test(String(po.status || "")))
    .forEach((po) => out.push({ title: po.vendor || "A delivery", sub: [po.number || "", /^(received|closed)$/.test(String(po.status || "")) ? "Received" : `Expected ${fmtL(po.expected)}`].filter(Boolean).join(" \u00b7 ") }));
  (p.materials || []).filter((m) => frIn(m.eta, from, to)).forEach((m) => out.push({ title: m.name || "", sub: "on-site" === m.status ? "On site" : `Expected ${fmtL(m.eta)}` }));
  return out;
}
// what comes in the two weeks after the period (or after today, when the period is still running)
function frNext(p, to, client) {
  const a = to < today() ? to : today(),
    b = fpDay(a, 14),
    out = [];
  fpPhases(p)
    .filter((t) => "done" !== t.status && t.start && t.end && t.start <= b && t.end > a)
    .sort((x, y) => String(x.start).localeCompare(String(y.start)))
    .slice(0, 8)
    .forEach((t) => out.push({ title: client ? frNoMoney(t.clientTitle || fpName(t)) : fpName(t), sub: t.start > a ? `Starts ${fmtL(t.start)}` : `Through ${fmtL(t.end)}` }));
  (p.inspections || [])
    .filter((i) => i.date > a && i.date <= b && !["passed", "failed", "cancelled"].includes(i.status))
    .forEach((i) => out.push({ title: client ? frNoMoney(i.name) : i.name, sub: fmtL(i.date) }));
  return out;
}
// what waits on the client: the list their own portal shows them (clientJSON)
function frDecisions(p) {
  try {
    return withProject(p, () => (clientJSON().decisionsNeededFromClient || []).map((d) => ({ title: frNoMoney(d.name || d.title || ""), sub: d.due ? `By ${fmtL(d.due)}` : "" }))).filter((d) => d.title);
  } catch (e) {
    return [];
  }
}
// the daily log of the day, for a daily report: the weather and the foreman's note
function frLog(p, day) {
  const l = ("function" == typeof dlLogs ? dlLogs(p.id) : []).find((x) => x.date === day && "draft" !== x.status);
  return l ? { weather: [l.weather, l.temp ? `${l.temp}\u00b0` : ""].filter(Boolean).join(", "), notes: String(l.notes || "").trim(), by: l.signedBy || l.by || "" } : null;
}
// the whole report: only the sections its kind may hold and the maker left on
function frData(u) {
  const p = frJob(),
    kind = frS.kind,
    P = frPeriod(kind, frS.at),
    client = "client" === kind,
    may = frSectionsFor(kind, u).filter((k) => !1 !== frS.inc[k]),
    D = { kind: kind, from: P.from, to: P.to, sections: may, p: p };
  may.includes("work") && (D.work = frWork(p, P.from, P.to, client));
  may.includes("photos") && (D.photos = frPhotos(p, P.from, P.to));
  may.includes("open") && (D.open = frOpen(p, u));
  may.includes("hours") && !client && (D.hours = frHours(p, P.from, P.to));
  may.includes("cost") && !client && frMayCost(u) && (D.cost = frCost(p, P.from, P.to));
  may.includes("plans") && (D.plans = frPlans(p, P.from, P.to));
  may.includes("flags") && (D.flags = frFlags(p, P.from, P.to));
  may.includes("deliveries") && (D.deliveries = frDeliveries(p, P.from, P.to));
  may.includes("next") && (D.next = frNext(p, P.to, client));
  may.includes("decisions") && (D.decisions = frDecisions(p));
  "daily" === kind && (D.log = frLog(p, P.from));
  return D;
}
// does the job have anything recorded in a period (the month's reminder is only for a job with activity)
function frActive(p, from, to) {
  return (
    frTime(p, from, to).length > 0 ||
    ("function" == typeof dlLogs ? dlLogs(p.id) : []).some((l) => frIn(l.date, from, to)) ||
    fpPhotos(p).some((x) => frIn(x.at || x.date, from, to)) ||
    fpPhases(p).some((t) => t.start && t.end && t.start <= to && t.end >= from)
  );
}

// ---- the report as a document: one firm look, on the screen and in the PDF ---------------------------------------------------
const FR_DOC_CSS = `.frd{font-family:Helvetica,Arial,sans-serif;color:#1D2430;font-size:13px;line-height:1.45;padding:0;background:#fff;text-align:left}
.frd *{box-sizing:border-box}
.frd-top{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #1D2430;padding-bottom:8px}
.frd-firm{font-size:12px;font-weight:700;letter-spacing:2px}
.frd-kind{font-size:12px;font-weight:700;color:#5b6373}
.frd-job{font-family:Georgia,"Times New Roman",serif;font-size:24px;font-weight:700;margin-top:14px}
.frd-meta{font-size:12px;color:#5b6373;margin-top:2px}
.frd-h{font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#5b6373;margin:18px 0 4px;border-bottom:1px solid #D9DDE3;padding-bottom:4px}
.frd-t{width:100%;border-collapse:collapse;table-layout:fixed}
.frd-t td{padding:6px 0;border-bottom:1px solid #EEF0F3;vertical-align:top;font-size:13px;overflow-wrap:anywhere}
.frd-t td.r{text-align:right;color:#5b6373;width:42%;padding-left:10px}
.frd-t td.n{text-align:right;width:24%;padding-left:10px;white-space:nowrap}
.frd-t tr.tot td{font-weight:700;border-bottom:0;border-top:1px solid #1D2430}
.frd-none{font-size:12px;color:#5b6373;padding:6px 0}
.frd-ph{width:100%;border-collapse:separate;border-spacing:6px 6px;table-layout:fixed;margin:0 -6px}
.frd-ph td{vertical-align:top;font-size:10px;color:#5b6373;padding:0}
.frd-ph img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;background:#EEF0F3}
.frd-note{font-size:13px;padding:6px 0}
.frd-foot{font-size:11px;color:#5b6373;margin-top:22px;border-top:1px solid #D9DDE3;padding-top:8px}`;
const FR_DOC_PHOTOS = 6;
const frFirm = () => String((DB.company && DB.company.name) || "SmartDesign").toUpperCase();
const frTitleOf = (kind) => ("client" === kind ? "Weekly Update" : FR_NAME[kind]);
const frHm = (h) => ("function" == typeof tkHm ? tkHm(h) : `${r2(h)} h`);
// rows of two columns; a record's own words are marked so they are never recased or translated
const frRows = (L, cls) => `<table class="frd-t${cls ? " " + cls : ""}"><tbody>${L.map((x) => `<tr${x.tot ? ' class="tot"' : ""}><td${x.app ? "" : " data-nocase"}>${frE(x.title)}</td>${x.mid != null ? `<td class="n" data-nocase>${frE(x.mid)}</td>` : ""}<td class="${x.num ? "n" : "r"}"${x.num ? " data-nocase" : ""}>${frE(x.sub || "")}</td></tr>`).join("")}</tbody></table>`;
const frNone = (t) => `<div class="frd-none">${t}</div>`;
// urls: { photoId: url } when the photos are already loaded (the PDF); else the screen fills them (pstFill)
function frDocHtml(D, u, urls) {
  const p = D.p,
    client = "client" === D.kind,
    cl = client && "function" == typeof msgClientOf ? msgClientOf(p) : null,
    sec = [],
    h = (k) => `<div class="frd-h">${FR_SECTIONS[k]}</div>`;
  D.log && (D.log.weather || D.log.notes) && sec.push(`<div class="frd-h">Daily Log</div>${D.log.weather ? `<div class="frd-note" data-nocase>${frE(D.log.weather)}</div>` : ""}${D.log.notes ? `<div class="frd-note" data-nocase>${frE(D.log.notes)}</div>` : ""}`);
  D.work && sec.push(h("work") + (D.work.length ? frRows(D.work) : frNone("Nothing marked done in this period")));
  if (D.photos) {
    const L = D.photos.slice(0, FR_DOC_PHOTOS),
      rows = [];
    for (let i = 0; i < L.length; i += 3)
      rows.push(
        `<tr>${[0, 1, 2]
          .map((j) => {
            const x = L[i + j];
            return x ? `<td><img ${urls ? `src="${frE(urls[x.id] || "")}"` : `data-pstimg="${frE(x.id)}|thumb"`} alt=""><div data-nocase>${frE([client ? frNoMoney(x.caption) : x.caption, fpShort(String(x.at || x.date || "").slice(0, 10))].filter(Boolean).join(", "))}</div></td>` : "<td></td>";
          })
          .join("")}</tr>`,
      );
    sec.push(h("photos") + (L.length ? `<table class="frd-ph"><tbody>${rows.join("")}</tbody></table>${D.photos.length > L.length ? `<div class="frd-none"><span>${D.photos.length - L.length}</span> <span>more on the job</span></div>` : ""}` : frNone("No photos in this period")));
  }
  D.next && sec.push(h("next") + (D.next.length ? frRows(D.next) : frNone("Nothing scheduled in the next two weeks")));
  D.decisions && sec.push(h("decisions") + (D.decisions.length ? frRows(D.decisions) : frNone("Nothing is waiting on you")));
  D.open && sec.push(h("open") + (D.open.length ? frRows(D.open) : frNone("Nothing open on the job")));
  D.hours &&
    sec.push(h("hours") + (D.hours.rows.length ? frRows(D.hours.rows.map((r) => ({ title: r.name, sub: frHm(r.h), num: !0 })).concat([{ title: "Total", app: !0, sub: frHm(D.hours.total), num: !0, tot: !0 }])) : frNone("No hours on the job in this period")));
  if (D.cost) {
    const C = D.cost,
      wait = C.waitH > 0 ? `<div class="frd-none" data-nocase>${frE(laborNotApprovedText(C.waitH, C.waitCost, "pm"))}</div>` : "";
    sec.push(h("cost") + (C.rows.length ? frRows(C.rows.map((r) => ({ title: r.name, mid: frHm(r.h), sub: money(r.cost), num: !0 })).concat([{ title: "Total", app: !0, mid: "", sub: money(C.total), num: !0, tot: !0 }])) : frNone("No approved hours in this period")) + wait);
  }
  D.plans && sec.push(h("plans") + (D.plans.length ? frRows(D.plans) : frNone("No sheet was revised in this period")));
  D.flags && sec.push(h("flags") + (D.flags.length ? frRows(D.flags) : frNone("Nothing was flagged in this period")));
  D.deliveries && sec.push(h("deliveries") + (D.deliveries.length ? frRows(D.deliveries) : frNone("No deliveries in this period")));
  const addr = (p.project && p.project.addr) || "",
    name = (p.project && p.project.name) || "";
  return `<div class="frd" data-fr-doc="${D.kind}"><div class="frd-top"><span class="frd-firm" data-nocase data-es-skip>${frE(frFirm())}</span><span class="frd-kind">${frTitleOf(D.kind)}</span></div><div class="frd-job" data-nocase>${frE(name)}</div><div class="frd-meta">${addr && addr !== name ? `<span data-nocase>${frE(addr)}</span> \u00b7 ` : ""}<span data-nocase>${frE(frPeriodText(D.kind, D.from))}</span>${cl ? ` \u00b7 <span>Prepared for</span> <span data-nocase>${frE(cl.name)}</span>` : ""}</div>${sec.join("")}<div class="frd-foot"><span>Prepared by</span> <span data-nocase>${frE(u.name || "")}</span> \u00b7 <span data-nocase>${frE(stampText(appNowIso()))}</span></div></div>`;
}
// a client report that still holds an amount or hours is not made (the check that fails loudly, not a hope)
const FR_CLIENT_BAD = /\$\s?\d|\b\d+(?:\.\d+)?\s?(?:h|hr|hrs|[Hh]ours?)\b|\b[Ll]abor [Cc]ost\b/;
const frReadsMoney = (html) => {
  const el = document.createElement("div");
  el.innerHTML = html;
  return /\$\s?\d/.test(el.textContent || "");
};
function frClientGuard(html) {
  const el = document.createElement("div");
  el.innerHTML = html;
  const m = FR_CLIENT_BAD.exec(el.textContent || "");
  return m ? m[0] : "";
}

// ---- the PDF: the platform's own writer (src/docview.js) over a page-width render of the document -------------------------
async function frPdfMake(html, title) {
  const fr = document.createElement("iframe");
  fr.setAttribute("aria-hidden", "true");
  fr.style.cssText = `position:fixed;left:-20000px;top:0;width:${DV_PDF.PX}px;height:1200px;border:0;opacity:0;pointer-events:none`;
  document.body.appendChild(fr);
  try {
    const doc = fr.contentDocument;
    doc.open();
    doc.write(`<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;background:#fff}${FR_DOC_CSS}</style></head><body>${html}</body></html>`);
    doc.close();
    const imgs = [...doc.images];
    await Promise.race([Promise.all(imgs.map((im) => (im.complete ? 0 : new Promise((ok) => (im.onload = im.onerror = ok))))), new Promise((ok) => setTimeout(ok, 2500))]);
    const root = doc.querySelector(".frd") || doc.body,
      L = dvPdfRead(doc, root);
    // a photo and its caption, and a heading with the row under it, are never cut by a page break
    const R0 = root.getBoundingClientRect();
    root.querySelectorAll(".frd-ph tr, .frd-h").forEach((el) => {
      const r = el.getBoundingClientRect(),
        nx = el.classList.contains("frd-h") && el.nextElementSibling,
        b = nx ? Math.min(nx.getBoundingClientRect().bottom, r.bottom + 60) : r.bottom;
      L.atoms.push([r.top - R0.top, b - R0.top]);
    });
    const out = dvPdfBuild(L, title, title);
    return { bytes: out.bytes, pages: out.pages };
  } finally {
    fr.remove();
  }
}
function frB64(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i += 8192) {
    const part = bytes.slice(i, i + 8192);
    let o = "";
    for (let j = 0; j < part.length; j++) o += String.fromCharCode(part.charCodeAt(j) & 255);
    s += o;
  }
  return btoa(s);
}

// ---- the reports made: files on the job --------------------------------------------------------------------------------------
const FR_CAT = "report",
  FR_CAT_COST = "report-cost";
try {
  // a report with labor cost is a money document: the platform keeps those out of a field person's Documents
  "undefined" != typeof FILE_MONEY_CATS && !FILE_MONEY_CATS.includes(FR_CAT_COST) && FILE_MONEY_CATS.push(FR_CAT_COST);
} catch (e) {}
const frSees = (f, u) => !!f && !!f.report && frMay(u) && (!f.report.cost || frMayCost(u));
const frFiles = (p, u) =>
  ((p && p.files) || [])
    .filter((f) => frSees(f, u))
    .slice()
    .sort((a, b) => String(b.report.madeAt || "").localeCompare(String(a.report.madeAt || "")));
function frFind(id) {
  for (const p of DB.projects || []) {
    const f = (p.files || []).find((x) => x.id === id && x.report);
    if (f) return { p: p, f: f };
  }
  return null;
}
const frSentTo = (f) => (f.report.sent || []).flatMap((s) => s.to || []);
async function frCreate() {
  const u = faMe(),
    p = frJob();
  if (frBusy || !frMay(u) || !p || !frS) return;
  const kind = frS.kind;
  if ("client" === kind && !frMayClient(u)) return void toast("A client report is made by the PM or the owner");
  frBusy = !0;
  try {
    const D = frData(u),
      urls = {};
    for (const x of (D.photos || []).slice(0, FR_DOC_PHOTOS)) {
      try {
        urls[x.id] = (await pstUrl(x.id, "thumb")) || "";
      } catch (e) {
        urls[x.id] = "";
      }
    }
    const html = frDocHtml(D, u, urls),
      shown = frDocHtml(D, u);
    if ("client" === kind) {
      const bad = frClientGuard(html);
      if (bad) return void toast(`Not made: a client report cannot hold hours or cost, and this one reads "${bad}"`);
    }
    if (!frMayCost(u) && frReadsMoney(html)) return void toast("Not made: this report reads a dollar amount. Tell the PM");
    const job = msgJobName(p),
      title = `${FR_NAME[kind]}, ${job}, ${frPeriodText(kind, D.from)}`,
      P = await frPdfMake(html, title),
      id = uid("f"),
      dataUrl = "data:application/pdf;base64," + frB64(P.bytes),
      ok = await putBlob(id, dataUrl),
      // a report with labor cost, or one that reads an amount anywhere, is a money document
      cost = !!(D.cost && D.cost.rows.length) || frReadsMoney(html),
      rec = {
        id: id,
        name: `${title.replace(/,/g, "").replace(/[^\w .-]+/g, " ").replace(/\s+/g, " ").trim()}.pdf`,
        type: "application/pdf",
        size: P.bytes.length,
        cat: cost ? FR_CAT_COST : FR_CAT,
        date: today(),
        by: u.name || "",
        link: null,
        notes: title,
        shareClient: !1,
        seen: !0,
        ai: null,
        persisted: ok,
        uploadedAt: appNowIso(),
        report: { kind: kind, from: D.from, to: D.to, sections: D.sections.slice(), pages: P.pages, cost: cost, byUid: u.id, by: u.name || "", madeAt: appNowIso(), sent: [], html: shown },
      };
    p.files = p.files || [];
    // the same report made again before it was sent replaces the one before (Edit, then Create PDF)
    p.files = p.files.filter((f) => !(f.report && f.report.kind === kind && f.report.from === D.from && f.report.to === D.to && f.report.byUid === u.id && !(f.report.sent || []).length));
    p.files.push(rec);
    S && S.id === p.id && S !== p && (S.files = p.files);
    try {
      audit("report", id, "made", "", "", title);
    } catch (e) {}
    save();
    frS.file = id;
    frS.to = null;
    frS.note = "";
    faGoOwn("frpdf");
    toast(`${FR_NAME[kind]} saved on ${job}, under Reports`, () => frOpenReport(id));
  } catch (e) {
    console.warn("report", e);
    toast("The PDF could not be made. Nothing was saved");
  } finally {
    frBusy = !1;
  }
}
// open a report made earlier: its page in the field app
function frOpenReport(id) {
  const R = frFind(id),
    u = faMe();
  if (!R || !frSees(R.f, u)) return void toast("That report is no longer here");
  frS = { uid: u.id, pid: R.p.id, kind: R.f.report.kind, at: R.f.report.from, inc: {}, file: id, to: null, note: "" };
  frSectionsFor(frS.kind, u).forEach((k) => (frS.inc[k] = (R.f.report.sections || []).includes(k)));
  faGoOwn("frpdf");
}
// the PDF itself, in the platform's file viewer
function frOpenPdf(id) {
  const R = frFind(id);
  if (!R) return;
  "function" == typeof setCurrent && (!S || S.id !== R.p.id) && setCurrent(R.p.id);
  openFile(id);
}
// start a new report: from the list, from a job, or from a reminder (kind and day set)
function frStart(o) {
  const u = faMe();
  if (!frMay(u)) return void toast("Reports are made by the PM, the foreman and the owner");
  o = o || {};
  const jobs = frJobs(u),
    pid = (o.pid && jobs.some((p) => p.id === o.pid) && o.pid) || (S && S.id && jobs.some((p) => p.id === S.id) && S.id) || (jobs[0] || {}).id || "";
  if (!pid) return void toast("You are not on a job yet");
  const kind = frKindsFor(u).some(([k]) => k === o.kind) ? o.kind : "daily";
  frS = { uid: u.id, pid: pid, kind: kind, at: o.at || today(), inc: frDefaults(kind, u), file: "", to: null, note: "" };
  faGoOwn("frmake");
}
function frOpenList(pid) {
  frListPid = pid || "";
  faGoOwn("reports");
}

// ---- who gets it, and the send ---------------------------------------------------------------------------------------------
// the people on the job who may get this report: a report with labor cost goes only to people who may see cost
function frPeople(R, u) {
  const cost = !!R.f.report.cost;
  return fpPeople(R.p).filter((x) => x.id !== u.id && (!cost || !("function" == typeof laborNoMoney && laborNoMoney(x.role))));
}
function frClientOf(R, u) {
  if ("client" !== R.f.report.kind || !frMayClient(u)) return null;
  return ("function" == typeof msgClientOf && msgClientOf(R.p)) || null;
}
function frChosen(R, u) {
  const T = (frS && frS.to) || {},
    cl = frClientOf(R, u),
    out = [];
  cl && T.client && out.push({ id: "client", name: cl.name, client: cl });
  frPeople(R, u).forEach((x) => T[x.id] && out.push({ id: x.id, name: x.name, user: x }));
  return out;
}
async function frSend() {
  const u = faMe(),
    R = frS && frS.file ? frFind(frS.file) : null;
  if (frBusy || !R || !frSees(R.f, u)) return;
  const to = frChosen(R, u);
  if (!to.length) return void toast("Choose who gets it first");
  const f = R.f,
    p = R.p,
    kind = f.report.kind,
    job = msgJobName(p),
    note = String((document.getElementById("fr-note") || {}).value || frS.note || "").trim(),
    what = `${FR_NAME[kind]}, ${job}, ${frPeriodText(kind, f.report.from)}`,
    text = note ? `${what}\n${note}` : what;
  frBusy = !0;
  try {
    for (const x of to) {
      if (x.client) {
        if (!frMayClient(u) || "client" !== kind || f.report.cost) continue;
        // the client's conversation on the job, the file shared with them, and the outbox's record of the send
        f.shareClient = !0;
        const T = msgJobT(p, "client"),
          m = msgLine(text, { files: [f.id], aud: "client" });
        (p.chat = p.chat || []).push(m);
        try {
          msgSeenSet(T, u), msgNotify(T.key, m.id);
        } catch (e) {}
        const email = x.client.email || "",
          o = { id: uid("ox"), kind: "report", to: { name: x.client.name, email: email }, subject: what, body: `${note ? note + "\n\n" : ""}Your report is in your portal, under Messages.`, about: { projectId: p.id, fileId: f.id, label: what }, aboutKey: `report|${f.id}`, forName: u.name || "", status: "sent", sentAt: today(), via: "portal", at: today(), by: u.name || "" };
        (DB.outbox = DB.outbox || []).push(o);
        if (window.SDP_CONFIG && email && "function" == typeof bnSend) {
          o.status = "approved";
          let mailed = !1;
          try {
            mailed = await bnSend(o);
          } catch (e) {}
          mailed ? (o.via = "email + portal") : ((o.status = "sent"), (o.via = "portal"));
        }
      } else {
        const T = msgDirectWith(x.user.id, !0);
        T && msgPostDm(T, text, { files: [f.id] });
      }
    }
    const names = to.map((x) => x.name);
    f.report.sent = f.report.sent || [];
    f.report.sent.push({ at: appNowIso(), byUid: u.id, by: u.name || "", to: names, note: note });
    try {
      audit("report", f.id, "sent", "", names.join(", "), what);
    } catch (e) {}
    save();
    frS.to = null;
    frS.note = "";
    const id = f.id,
      first = (n) => fpFirst(n);
    faBack();
    toast(`${FR_NAME[kind]} sent to ${1 === names.length ? names[0] : 2 === names.length ? `${first(names[0])} and ${first(names[1])}` : `${first(names[0])} and ${names.length - 1} others`}`, () => frOpenReport(id));
  } finally {
    frBusy = !1;
  }
}

// ---- the screens ---------------------------------------------------------------------------------------------------------------
const FR_OWN = { reports: "Reports", frmake: "Create Report", frpdf: "", frsend: "Send Report" };
const frOwns = (scr) => scr in FR_OWN;
try {
  Object.assign(FF_OWN, FR_OWN);
} catch (e) {}
const frBottom = (inner) => `<div class="fp-bottom fr-bottom">${inner}</div>`;
function frListHtml(u) {
  const jobs = frListPid ? [frJobOf(frListPid)].filter(Boolean) : frJobs(u),
    L = jobs.flatMap((p) => frFiles(p, u).map((f) => ({ p: p, f: f }))).sort((a, b) => String(b.f.report.madeAt || "").localeCompare(String(a.f.report.madeAt || ""))),
    one = frListPid ? frJobOf(frListPid) : null,
    rows = L.map(({ p, f }) => {
      const r = f.report,
        sent = frSentTo(f);
      return `<button type="button" class="fp-row" data-fr-open="${frE(f.id)}"><span class="fp-num">${frSvg("report", 20)}</span><span class="fp-mid"><span class="fp-rt"><span>${FR_NAME[r.kind]}</span></span><span class="fp-rs"><span data-nocase>${frE(msgJobName(p))}</span> \u00b7 ${frPeriodHtml(r.kind, r.from)}</span><span class="fp-rs"><span data-nocase>${frE(fpFirst(r.by))}</span> \u00b7 <span data-nocase>${frE(stampText(r.madeAt))}</span></span></span><span class="fp-tag${sent.length ? "" : " warn"}" data-fr-state="${sent.length ? "sent" : "not"}">${sent.length ? "Sent" : "Not Sent"}</span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`;
    }).join("");
  return `${one ? `<div class="fr-job" data-nocase>${frE(msgJobName(one))}</div>` : ""}${fpCard(`<span>Reports</span> ${fpCnt(L.length, " data-fr-n")}`, rows || fpEmpty("No reports made yet"), " data-fr-list")}${frMay(u) ? frBottom(`<button type="button" class="fp-btn fp-primary fp-wide" data-fr-new="${frE(frListPid)}" data-fa-primary>Create Report</button>`) : ""}`;
}
function frMakeHtml(u) {
  const p = frJob();
  if (!p || !frS) return fpCard("", fpEmpty("Choose a job first"));
  const kinds = frKindsFor(u),
    jobs = frJobs(u),
    P = frPeriod(frS.kind, frS.at),
    canNext = frPeriod(frS.kind, frStep(frS.kind, frS.at, 1)).from <= today(),
    secs = frSectionsFor(frS.kind, u),
    D = frData(u);
  const kindCard = fpCard(
    "<span>Kind</span>",
    kinds
      .map(
        ([k, l]) =>
          `<button type="button" class="fp-radio" data-fr-kind="${k}" role="radio" aria-checked="${k === frS.kind}"><span class="fp-dot${k === frS.kind ? " on" : ""}"></span><span class="fp-mid"><span class="fp-rt">${l}</span><span class="fp-rs">${
            "client" === k ? `<span>For</span> <span data-nocase>${frE((("function" == typeof msgClientOf && msgClientOf(p)) || {}).name || "the client")}</span>` : frPeriodHtml(k, frS.at)
          }</span></span></button>`,
      )
      .join(""),
    ' data-fr-kinds role="radiogroup" aria-label="Kind"',
  );
  const jobCard = fpCard(
    "",
    `${
      jobs.length > 1
        ? `<label class="fp-field fp-line"><span>Job</span><select id="fr-job" data-nocase>${jobs.map((j) => `<option value="${frE(j.id)}"${j.id === p.id ? " selected" : ""}>${frE(msgJobName(j))}</option>`).join("")}</select></label>`
        : `<div class="fp-field fp-line"><span>Job</span><span class="fr-val" data-nocase>${frE(msgJobName(p))}</span></div>`
    }<div class="fp-field fp-line fr-per"><span>Period</span><span class="fr-step"><button type="button" class="fa-ib" data-fr-step="-1" aria-label="Earlier">${frSvg("prev", 22, 2)}</button><span class="fr-val" data-fr-period="${P.from}|${P.to}">${frPeriodHtml(frS.kind, frS.at)}</span><button type="button" class="fa-ib" data-fr-step="1" aria-label="Later"${canNext ? "" : " disabled"}>${frSvg("next", 22, 2)}</button></span></div>`,
    " data-fr-what",
  );
  const incCard = fpCard(
    "<span>Include</span>",
    secs.map((k) => `<button type="button" class="fp-row fr-sw" data-fr-inc="${k}" role="switch" aria-checked="${!1 !== frS.inc[k]}"><span class="fp-mid"><span class="fp-rt">${FR_SECTIONS[k]}</span></span><span class="fr-tog${!1 !== frS.inc[k] ? " on" : ""}" aria-hidden="true"><i></i></span></button>`).join(""),
    " data-fr-include",
  );
  return `${kindCard}${jobCard}${incCard}<div class="fr-paper" data-fr-preview>${frDocHtml(D, u)}</div>${frBottom(`<button type="button" class="fp-btn fp-primary fp-wide" data-fr-create data-fa-primary>Create PDF</button>`)}`;
}
function frPdfHtml(u) {
  const R = frS && frS.file ? frFind(frS.file) : null;
  if (!R || !frSees(R.f, u)) return fpCard("", fpEmpty("That report is no longer here"));
  const f = R.f,
    r = f.report,
    sent = r.sent || [];
  return `<div class="fr-job"><span data-nocase>${frE(msgJobName(R.p))}</span> \u00b7 ${frPeriodHtml(r.kind, r.from)} \u00b7 <span data-fr-pages="${r.pages}"><span>${r.pages}</span> <span>${1 === r.pages ? "page" : "pages"}</span></span></div>${fpCard(
    "",
    sent.length
      ? sent.map((s) => `<div class="fp-row" data-fr-sent><span class="fp-mid"><span class="fp-rt"><span>Sent to</span> <span data-nocase>${frE((s.to || []).join(", "))}</span></span><span class="fp-rs"><span data-nocase>${frE(fpFirst(s.by))}</span> \u00b7 <span data-nocase>${frE(stampText(s.at))}</span></span></span></div>`).join("")
      : `<div class="fp-row" data-fr-notsent><span class="fp-mid"><span class="fp-rt">Not Sent</span><span class="fp-rs"><span>Saved on the job, under Reports</span></span></span></div>`,
    " data-fr-status",
  )}<div class="fr-acts"><button type="button" class="fp-btn" data-fr-pdf="${frE(f.id)}">Open PDF</button>${sent.length ? "" : `<button type="button" class="fp-btn" data-fr-edit>Edit</button>`}</div><div class="fr-paper" data-fr-made>${r.html || ""}</div>${frBottom(`<button type="button" class="fp-btn fp-primary fp-wide" data-fr-recip data-fa-primary>Choose Recipients</button>`)}`;
}
function frSendHtml(u) {
  const R = frS && frS.file ? frFind(frS.file) : null;
  if (!R || !frSees(R.f, u)) return fpCard("", fpEmpty("That report is no longer here"));
  const f = R.f,
    r = f.report,
    cl = frClientOf(R, u),
    P = frPeople(R, u),
    T = frS.to || (frS.to = {}),
    box = (id, name, sub, nocaseSub) =>
      `<button type="button" class="fp-row fr-pick" data-fr-to="${frE(id)}" role="checkbox" aria-checked="${!!T[id]}"><span class="fr-box${T[id] ? " on" : ""}" aria-hidden="true">${T[id] ? faSvg("check", 18, 2.4) : ""}</span><span class="fp-mid"><span class="fp-rt" data-nocase>${frE(name)}</span><span class="fp-rs"${nocaseSub ? " data-nocase" : ""}>${sub}</span></span></button>`,
    to = frChosen(R, u),
    label = !to.length ? "<span>Send</span>" : 1 === to.length ? `<span>Send to</span> <span data-nocase>${frE(fpFirst(to[0].name))}</span>` : `<span>Send to</span> <span>${to.length}</span>`;
  return `<div class="fr-job"><span>${FR_NAME[r.kind]}</span> \u00b7 <span data-nocase>${frE(msgJobName(R.p))}</span> \u00b7 <span>${r.pages}</span> <span>${1 === r.pages ? "page" : "pages"}</span></div>${cl ? fpCard("<span>Client</span>", box("client", cl.name, "<span>In their portal, PDF attached</span>"), " data-fr-client") : ""}${fpCard(
    "<span>On This Job</span>",
    P.length ? P.map((x) => box(x.id, x.name, `<span>${frE(fpRoleName(x))}</span>`)).join("") : fpEmpty("Nobody else is on this job"),
    " data-fr-people",
  )}${fpCard("", `<label class="fp-field"><span>Note</span><textarea id="fr-note" rows="2">${frE(frS.note || "")}</textarea></label>`)}${
    to.length ? `<div class="fr-tonames" data-fr-tonames><span>Goes To</span> <span data-nocase>${frE(to.map((x) => x.name).join(", "))}</span></div>` : ""
  }${frBottom(`<button type="button" class="fp-btn fp-primary fp-wide" data-fr-send data-fa-primary${to.length ? "" : " disabled"}>${label}</button>`)}`;
}
// the frame's hand-over (src/fieldfirst.js draws its own screens through these two)
{
  const baseT = ffTitle;
  ffTitle = function (scr) {
    if (!frOwns(scr)) return baseT.apply(this, arguments);
    if ("frpdf" === scr) return frS ? FR_NAME[frS.kind] || "Report" : "Report";
    return FR_OWN[scr];
  };
  const baseH = ffOwnHtml;
  ffOwnHtml = function (scr, u) {
    if (!frOwns(scr)) return baseH.apply(this, arguments);
    frCss();
    frS && frS.uid !== (u && u.id) && (frS = null); // another person on the device never sees the one before's report
    // a screen reached without a report in hand (Back after a sign-in) shows the list
    const body = "reports" === scr || !frMay(u) || !frS ? frListHtml(u) : "frmake" === scr ? frMakeHtml(u) : "frpdf" === scr ? frPdfHtml(u) : frSendHtml(u);
    return `<section data-fa-screen="${scr}" id="fr-${scr}" class="fr-scr" data-fr-root>${body}</section>`;
  };
}
// the bar is hidden on these screens, as on the project page: each has its own primary at the bottom
{
  const base = faDraw;
  faDraw = function () {
    const r = base.apply(this, arguments);
    try {
      const on = faOn() && frOwns(faScr);
      document.body.classList.toggle("fr-on", on);
      on && "function" == typeof pstFill && pstFill(document.getElementById("fa-page"));
    } catch (e) {}
    return r;
  };
}

// ---- the entries: the menu's Reports, and a Reports row on the project page's Documents --------------------------------------
{
  const base = faMenuGo;
  faMenuGo = function (k) {
    "reports" === k && (frListPid = "");
    return base.apply(this, arguments);
  };
}
try {
  FA_IC.report || (FA_IC.report = FR_IC.report);
  FA_MENU.some((x) => "reports" === x.k) || FA_MENU.push({ k: "reports", t: "Reports", ic: "report", to: () => (frMay(faMe()) ? { own: "reports" } : null) });
} catch (e) {}
{
  // a report is found under Reports, not in a folder
  const baseD = fpDocs;
  fpDocs = function (p) {
    const keep = p && p.files;
    if (!keep || !keep.some((f) => f && f.report)) return baseD.apply(this, arguments);
    p.files = keep.filter((f) => !(f && f.report));
    try {
      return baseD.apply(this, arguments);
    } finally {
      p.files = keep;
    }
  };
  const baseH = fpDocsHtml;
  fpDocsHtml = function (p) {
    const h = baseH.apply(this, arguments),
      u = faMe();
    if (!frMay(u)) return h;
    const n = frFiles(p, u).length;
    return (
      h +
      fpCard(
        "",
        `<button type="button" class="fp-row" data-fr-list="${frE(p.id)}"><span class="fp-mid"><span class="fp-rt">Reports</span></span><span class="fp-right" data-fr-docs-n="${n}">${n ? `<span>${n}</span> <span>${1 === n ? "item" : "items"}</span>` : "<span>None yet</span>"}</span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`,
        " data-fr-docs",
      )
    );
  };
}

// ---- the reminder: the Standard's duties, on the one task list -------------------------------------------------------------
// the month's last working day
function frMonthEnd(d) {
  const P = frPeriod("monthly", d);
  let x = P.to;
  for (let i = 0; i < 7 && !tdyWorking(x); i++) x = fpDay(x, -1);
  return x;
}
try {
  TDY_DUTY.monthreport || (TDY_DUTY.monthreport = { every: "Every month", title: (p, ym) => `Monthly report \u2014 ${shortName(p)}, ${tdyMonthName(ym)}`, cite: ["std", "communication", /Weekly client update/i], p: "client" });
} catch (e) {}
{
  const base = tdyRecurDue;
  tdyRecurDue = function () {
    const out = base.apply(this, arguments);
    try {
      // only while the field app's switch is on: with it off the platform's duties are as they were
      if (!faFlag()) return out;
      const td = today(),
        P = frPeriod("monthly", td),
        due = frMonthEnd(td);
      if (td < due) return out;
      tdyActiveJobs()
        .filter((p) => p.clientId && frActive(p, P.from, P.to))
        .forEach((p) => {
          let owner = "";
          try {
            owner = nsJobLead(p);
          } catch (e) {}
          owner && out.push({ duty: "monthreport", key: `monthreport:${p.id}:${td.slice(0, 7)}`, title: TDY_DUTY.monthreport.title(p, td.slice(0, 7)), owner: owner, due: due, projectId: p.id });
        });
    } catch (e) {
      console.warn("report duties", e);
    }
    return out;
  };
}
// the task record behind a row, when it is one of the two report reminders: { kind, at, pid }
function frDutyOf(key) {
  const id = String(key || "").split(":")[1] || "";
  if (!/^rd_(friday|monthreport)_/.test(id)) return null;
  for (const p of DB.projects || []) {
    const a = (p.actions || []).find((x) => x.id === id && x.recur);
    if (!a) continue;
    if ("friday" === a.recur.duty) return { kind: "weekly", at: a.due || today(), pid: p.id, rec: a };
    if ("monthreport" === a.recur.duty) return { kind: "monthly", at: a.due || today(), pid: p.id, rec: a };
  }
  return null;
}
// in the field app the reminder opens the report already filled in (before the task list's own listeners see the tap)
document.addEventListener(
  "click",
  (e) => {
    const t = e.target && e.target.closest ? e.target : null;
    if (!t) return;
    let on = !1;
    try {
      on = faOn();
    } catch (x) {}
    if (!on || t.closest("button, a, input, select, textarea, label")) return;
    const row = t.closest("[data-tkkey], [data-tkopen]");
    if (!row || !frMay(faMe())) return;
    const d = frDutyOf(row.dataset.tkkey || row.dataset.tkopen);
    if (!d || "done" === d.rec.status) return;
    e.preventDefault();
    e.stopPropagation();
    frStart({ kind: d.kind, at: d.at, pid: d.pid });
  },
  !0,
);

// ---- taps ----------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fa-page")) return;
  let b;
  // the project page's Documents: the Reports row
  if ((b = t.closest("[data-fr-list]"))) return e.preventDefault(), void frOpenList(b.dataset.frList);
  if (!t.closest("[data-fr-root]")) return;
  const u = faMe();
  if ((b = t.closest("[data-fr-new]"))) return e.preventDefault(), void frStart({ pid: b.dataset.frNew || "" });
  if ((b = t.closest("[data-fr-open]"))) return e.preventDefault(), void frOpenReport(b.dataset.frOpen);
  if ((b = t.closest("[data-fr-kind]"))) {
    e.preventDefault();
    const k = b.dataset.frKind;
    if (!frS || !frKindsFor(u).some(([x]) => x === k)) return;
    (frS.kind = k), (frS.inc = frDefaults(k, u, frS.inc));
    return void render();
  }
  if ((b = t.closest("[data-fr-step]"))) {
    e.preventDefault();
    if (!frS || b.disabled) return;
    const at = frStep(frS.kind, frS.at, +b.dataset.frStep || 0);
    frPeriod(frS.kind, at).from <= today() && (frS.at = at);
    return void render();
  }
  if ((b = t.closest("[data-fr-inc]"))) return e.preventDefault(), frS && (frS.inc[b.dataset.frInc] = !1 === frS.inc[b.dataset.frInc]), void render();
  if ((b = t.closest("[data-fr-create]"))) return e.preventDefault(), void frCreate();
  if ((b = t.closest("[data-fr-pdf]"))) return e.preventDefault(), void frOpenPdf(b.dataset.frPdf);
  if ((b = t.closest("[data-fr-edit]"))) {
    e.preventDefault();
    if (!frS) return;
    // back to Create Report with the same kind, job, period and choices
    frS.file = "";
    const top = faHist[faHist.length - 1];
    return void (top && "frmake" === top.scr ? faBack() : faGoOwn("frmake", !1));
  }
  if ((b = t.closest("[data-fr-recip]"))) return e.preventDefault(), frS && (frS.to = {}), void faGoOwn("frsend");
  if ((b = t.closest("[data-fr-to]"))) {
    e.preventDefault();
    if (!frS) return;
    const tx = document.getElementById("fr-note");
    tx && (frS.note = tx.value);
    frS.to = frS.to || {};
    frS.to[b.dataset.frTo] = !frS.to[b.dataset.frTo];
    return void render();
  }
  if ((b = t.closest("[data-fr-send]"))) return e.preventDefault(), void (b.disabled || frSend());
});
document.addEventListener("change", (e) => {
  const f = e.target;
  if (!f || "fr-job" !== f.id || !frS) return;
  frJobOf(f.value) && ((frS.pid = f.value), render());
});
document.addEventListener("input", (e) => {
  const f = e.target;
  f && "fr-note" === f.id && frS && (frS.note = f.value);
});

// ---- the look: the frame's colors; the paper is the firm's, the same in every look ------------------------------------------
const FR_CSS = `
body.fa-on.fr-on #fa-bar{display:none}
body.fa-on.fr-on #fa-page{bottom:0}
body.fa-on.fr-on #fa-page > section.fr-scr{background:var(--fa-ground);min-height:100%;padding:12px 12px 24px;display:flex;flex-direction:column;gap:12px}
.fr-job{font-size:13px;color:var(--fa-ink2);padding:0 2px;overflow-wrap:anywhere}
.fr-val{font-size:16px;color:var(--fa-ink2);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fr-step{display:inline-flex;align-items:center;gap:8px;min-width:0}
.fr-step .fa-ib[disabled]{opacity:.3}
.fr-per{padding:4px 0}
.fr-sw{min-height:52px}
.fr-tog{flex:none;width:46px;height:28px;border-radius:14px;background:var(--fa-rule);position:relative;display:block}
.fr-tog i{position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:11px;background:var(--fa-card);display:block}
.fr-tog.on{background:var(--fa-active)}
.fr-tog.on i{left:21px}
.fr-box{flex:none;width:26px;height:26px;border-radius:7px;border:2px solid var(--fa-ink3);display:flex;align-items:center;justify-content:center;color:var(--fa-on-primary)}
.fr-box.on{background:var(--fa-primary);border-color:var(--fa-primary)}
.fr-paper{background:#fff;border-radius:6px;padding:18px 16px;box-shadow:0 1px 6px var(--fa-shadow);overflow:hidden}
.fr-acts{display:flex;gap:12px}
.fr-acts .fp-btn{flex:1}
.fr-tonames{font-size:13px;color:var(--fa-ink2);padding:0 2px;overflow-wrap:anywhere}
.fr-bottom{margin-top:auto}
.fr-bottom .fp-btn[disabled]{opacity:.45}
.fr-scr .fp-radio .fp-rt{font-size:16px}
${FR_DOC_CSS}
`;
function frCss() {
  "function" == typeof fpCss && fpCss();
  if (document.getElementById("fr-css")) return;
  const s = document.createElement("style");
  (s.id = "fr-css"), (s.textContent = FR_CSS), document.head.appendChild(s);
}
/*<</fieldreports.js>>*/
