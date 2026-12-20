/* =====================================================================================================================
   The schedule from the signed contract (Alan's yes, 12-20; the spec is in docs/PLAN.md). Rides after
   src/companypages.js.

   What was wrong. A job with a signed contract and a schedule of values could have no schedule at all, and no screen
   built one (cycle walk J9: 214 Lincoln, 13 lines, an approved change order, 0 tasks). The foreman's measure had no task
   to land on, so nothing was measured, nothing was ready to bill and New Invoice opened blank.

   What it does. When a job has contract lines with no task, the app proposes the schedule: one task per contract line
   that carries labor, in line order, tied to its line, each starting when the one before ends, on working days. A line
   that is all material gets no task of its own: it rides on the task that uses it, so its need-by date on the Buy
   Board is that task's start. An approved change order with no task gets one. The PM or the owner changes the start
   date, the days and the order in the Build the Schedule sheet and presses Approve the Schedule. Nothing is created
   before that press. Asked again, it proposes only what is missing. A task whose line left the contract is flagged on
   the Schedule and never deleted.

   Design gate (BACKLOG 1.16). No new store, list or queue.
     - The task is the job's own (p.tasks), tied to its line by t.lineRef, the key the schedule of values carries
       (estimate:<doc>:<line>) and the measure already reads (pgTaskPctByRef); a change order's task by t.coId
       (czCoProgress).
     - A supply-only line stays the Buy Board's one row for that line (bbLineNeed). It is not copied into p.materials:
       that would make a second record of one need. The task that uses it names it (t.matLines), and the Buy Board's
       one date for a line (lineNeedBy, src/app.js) reads the task tied to the line before it falls back to the trade.
     - The row that says a signed job has no schedule is a detector in the catch registry (CATCH "noSchedule"), drawn
       as a row of the PM's Today (TD2_CATCH_ROWS) and of the job's At Risk (jpRisks, src/jobpage.js).

   The field cannot change the schedule (Alan): only the PM and the owner open the sheet or approve.
   ===================================================================================================================== */
const SB_CREW = 2, // people on a task when the days are read off a labor budget
  SB_DAY_H = 8,
  SB_DEFAULT_DAYS = 5;
const sbMay = () => "function" == typeof role && ["pm", "owner"].includes(role());
const sbJob = (pid) => (DB.projects || []).find((p) => p.id === pid) || null;
const sbJobName = (p) => (p && p.project && p.project.name) || "this job";
// the firm's average loaded hourly rate (rate plus burden) over the people on payroll: the days a labor budget buys
function sbRate() {
  const E = (DB.employees || []).filter((e) => !1 !== e.active && +e.rate > 0);
  return E.length ? E.reduce((a, e) => a + +e.rate * (1 + (+e.burden || 0) / 100), 0) / E.length : 0;
}
// the contract's lines on this job, in the schedule of values' own order (what bills is what is scheduled)
function sbContractLines(p) {
  const c = (DB.clients || []).find((x) => x.id === p.clientId);
  if (!c) return [];
  const out = [],
    seen = new Set();
  (c.sov || [])
    .filter((v) => "Contract" === v.source && /^estimate:/.test(String(v.lineRef || "")))
    .sort((a, b) => (a.order || 0) - (b.order || 0))
    .forEach((v) => {
      if (seen.has(v.lineRef)) return;
      const ref = findLine(v.lineRef);
      if (!ref || "converted" !== ref.doc.status || "design" === ref.doc.template) return;
      // the estimate's own job; one with no job named is the client's only job's
      if (ref.doc.projectId ? ref.doc.projectId !== p.id : (DB.projects || []).filter((x) => x.clientId === c.id && !x.archived).length > 1) return;
      if (lineUnpriced(ref.line)) return;
      seen.add(v.lineRef);
      out.push({ key: v.lineRef, c: c, d: ref.doc, l: ref.line });
    });
  return out;
}
const sbLineName = (l) => String(l.item || l.desc || "Contract line").trim();
const sbTradeOf = (l, d) => {
  const code = lineCode(l, d);
  return { code: code, trade: ((COST_CODES.find((x) => x[0] === code) || [])[2] || [])[0] || "close" };
};
// how many working days a line's labor takes, and what that rests on (said in the sheet: never a made-up figure
// presented as known)
function sbDays(l, d, key) {
  const hrs = "function" == typeof lineHoursBudget ? +lineHoursBudget(l) || 0 : 0;
  if (hrs > 0) return { days: Math.max(1, Math.ceil(hrs / (SB_CREW * SB_DAY_H))), from: "hours" };
  let M = null;
  try {
    M = rfqMatBudget(key, l, d);
  } catch (e) {}
  const rate = sbRate();
  if (M && M.split && +M.labor > 0 && rate > 0) return { days: Math.max(1, Math.ceil(+M.labor / (SB_CREW * SB_DAY_H * rate))), from: "labor" };
  return { days: SB_DEFAULT_DAYS, from: "default" };
}
const SB_FROM = { hours: "from the line's hours", labor: "from the line's labor budget, a crew of two", co: "the change order's days", default: "Set the Days" };
const sbIsMaterial = (key, l, d) => {
  try {
    return !!(rfqMatBudget(key, l, d) || {}).allMaterial;
  } catch (e) {
    return !1;
  }
};
// approved change orders on this job (the client's only job when none is named)
function sbChangeOrders(p) {
  const c = (DB.clients || []).find((x) => x.id === p.clientId);
  if (!c) return [];
  const one = (DB.projects || []).filter((x) => x.clientId === c.id && !x.archived).length <= 1;
  return (c.changeOrders || []).filter((co) => "approved" === co.status && (co.projectId ? co.projectId === p.id : one));
}
// the task the measure and the Buy Board already read for a cost code when no task is tied to the line: the first
// one of its trades still to do, else the last done
function sbTradeTask(T, code) {
  const trades = (COST_CODES.find((c) => c[0] === code) || [])[2] || [],
    L = T.filter((t) => trades.includes(t.trade)).sort((a, b) => String(a.start).localeCompare(String(b.start)));
  return L.find((t) => "done" !== t.status) || L[L.length - 1] || null;
}
// What the schedule is missing against the contract. rows: every contract line that carries labor, in line order, with
// the task it has (have) or would get; material lines sit under the row that uses them. cos: approved change orders with
// no task. orphans: tasks tied to a line or a change order that is no longer in the contract.
function sbPlan(p) {
  const L = sbContractLines(p),
    T = p.tasks || [],
    rows = [],
    loose = [];
  L.forEach((x) => {
    const tr = sbTradeOf(x.l, x.d),
      tied = T.find((t) => t.lineRef === x.key),
      // a task of the line's trade already measures it and dates what it buys (pgTaskPct and lineNeedBy fall back to
      // the trade): a job with a schedule built by hand is not missing one
      have = tied || sbTradeTask(T, tr.code);
    // permits and fees carry no labor: inspections are on Permits
    if ("14" === tr.code && !tied) return;
    if (!tied && sbIsMaterial(x.key, x.l, x.d)) {
      const m = { key: x.key, name: sbLineName(x.l), code: tr.code, tied: !!have || T.some((t) => (t.matLines || []).includes(x.key)) };
      // the nearest earlier task with its cost code, else the task before it
      const host = [...rows].reverse().find((r) => r.code === tr.code) || rows[rows.length - 1];
      host ? host.mats.push(m) : loose.push(m);
      return;
    }
    const dy = have ? { days: Math.max(1, workdays(have.start, have.end || have.start)), from: "have" } : sbDays(x.l, x.d, x.key);
    rows.push({ kind: "line", key: x.key, have: have || null, name: sbLineName(x.l), num: x.l.num || "", doc: x.d.number || "", code: tr.code, trade: tr.trade, days: dy.days, from: dy.from, mats: [] });
  });
  // a material line ahead of every task rides on the first one
  rows.length && loose.forEach((m) => rows[0].mats.unshift(m));
  // a change order is on the schedule when a task is tied to it, or when the task it names is there (the one
  // czCoProgress measures it by)
  const coHas = (co) => {
    if (T.some((t) => t.coId === co.id)) return !0;
    try {
      return !!czOn(p, () => thCoTask(co, p));
    } catch (e) {
      return !1;
    }
  };
  const cos = sbChangeOrders(p)
    .filter((co) => !coHas(co))
    .map((co) => {
      const l0 = (co.lines || [])[0],
        tr = l0 ? sbTradeOf(l0, co) : { code: "99", trade: "close" },
        d = +co.days > 0 ? Math.ceil(+co.days) : 0;
      return { kind: "co", key: "co:" + co.id, coId: co.id, have: null, name: `${co.number || "Change order"}${co.title ? " " + co.title : ""}`.trim(), num: "", doc: co.number || "", code: tr.code, trade: tr.trade, days: d || 1, from: d ? "co" : "default", mats: [] };
    });
  const keys = new Set(L.map((x) => x.key)),
    coIds = new Set(sbChangeOrders(p).map((co) => co.id)),
    orphans = T.filter((t) => (t.lineRef && /^estimate:/.test(t.lineRef) && !keys.has(t.lineRef)) || (t.coId && !coIds.has(t.coId)));
  const fresh = rows.filter((r) => !r.have),
    mats = rows.reduce((a, r) => a.concat(r.mats.filter((m) => !m.tied).map((m) => ({ m: m, row: r }))), []);
  return { p: p, lines: L.length, rows: rows, fresh: fresh, cos: cos, mats: mats, orphans: orphans, untied: T.filter((t) => "task" === (t.type || "task") && !t.lineRef && !t.coId).length, missing: fresh.length + cos.length + mats.length };
}
// a job still being built: an archived or closed job is not told to build a schedule
const sbLive = (p) => !!p && !p.archived && "closed" !== (p.project || {}).status;
const sbNeeds = (p) => {
  try {
    return sbLive(p) && sbPlan(p).missing > 0;
  } catch (e) {
    return !1;
  }
};
// in words, for the banner, Today and At Risk: one sentence, the same everywhere
function sbSay(P) {
  const n = P.fresh.length,
    parts = [];
  n && parts.push(`${n} contract line${1 === n ? " has" : "s have"} no task`);
  P.cos.length && parts.push(`${P.cos.length} approved change order${1 === P.cos.length ? " has" : "s have"} no task`);
  !n && !P.cos.length && P.mats.length && parts.push(`${P.mats.length} material line${1 === P.mats.length ? " is" : "s are"} tied to no task`);
  return parts.join(" and ");
}
// The day the schedule was owed: the day the contract was signed (order-by dates and the measure hang on it from
// then), or the day the oldest unscheduled change order was approved when only a change order is missing.
function sbDue(P) {
  try {
    const D = [];
    P.fresh.length &&
      [...new Set(sbContractLines(P.p).map((x) => x.d))].forEach((d) => D.push(ctDepositSigned((DB.clients || []).find((c) => c.id === P.p.clientId), d)));
    P.fresh.length ||
      sbChangeOrders(P.p)
        .filter((co) => P.cos.some((r) => r.coId === co.id))
        .forEach((co) => D.push(String(co.approvedOn || (co.clientApproval && co.clientApproval.ts) || co.date || "").slice(0, 10)));
    return D.filter(Boolean).sort()[0] || today();
  } catch (e) {
    return today();
  }
}
// The toast at signing, for the people who may build the schedule: it says the schedule is not built and offers the
// sheet. Returns false when there is nothing to build or the person may not, and the caller says what it said before.
function sbSignedToast(p, said, open) {
  if (!p || !sbMay() || !sbNeeds(p)) return !1;
  rcToast(`${said}. Its schedule is not built yet.`, [
    { label: "Build the Schedule", run: () => sbOpen(p.id) },
    { label: "Open", run: open },
  ]);
  return !0;
}
const SB_WHY = "Until the schedule is approved the field has no task to measure, so work done is not ready to bill (the Standard: invoice within 2 business days of a milestone).";

// ---- the sheet --------------------------------------------------------------------------------------------------------
let sbD = null; // the draft the sheet is showing: { pid, start, list: [row | co], hosts: { matKey: rowKey } }
function sbStartFor(p, P) {
  const td = nextWork(today()),
    tiedEnd = (p.tasks || [])
      .filter((t) => t.lineRef || t.coId)
      .map((t) => t.end || t.start)
      .sort()
      .pop(),
    st = (p.project && p.project.start) || "";
  if (tiedEnd) return nextWork(addWork(tiedEnd, 1) > td ? addWork(tiedEnd, 1) : td);
  return nextWork(st && st > td ? st : td);
}
// the dates of the draft: each new task starts the working day after the one before ends
function sbDates(D) {
  let s = nextWork(D.start || today());
  return D.list.map((r) => {
    const days = Math.max(1, Math.round(+r.days || 1)),
      start = s,
      end = addWork(start, days - 1);
    s = addWork(end, 1);
    return { key: r.key, start: start, end: end, days: days };
  });
}
const SB_IC = {
  up: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>',
  down: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>',
};
function sbBodyHtml(D) {
  const p = sbJob(D.pid),
    P = sbPlan(p),
    dates = sbDates(D),
    at = (k) => dates.find((x) => x.key === k),
    // where a material line may ride: a task in the draft, or one already on the schedule
    hosts = D.list.map((r) => ({ key: r.key, name: r.name })).concat(P.rows.filter((r) => r.have).map((r) => ({ key: r.key, name: r.name + " (on the schedule)" }))),
    matsOn = (k) => P.mats.filter((x) => (D.hosts[x.m.key] || x.row.key) === k),
    matHtml = (k) =>
      matsOn(k)
        .map(
          (x) =>
            `<div class="sb-mat" data-sb-mat="${esc(x.m.key)}"><span class="sb-mat-n"><b>Material</b> ${esc(x.m.name)} <span class="muted">· needed when this starts</span></span>${hosts.length > 1 ? `<label class="sb-mat-mv"><span class="muted">Used By</span><select data-sb-host="${esc(x.m.key)}" aria-label="Used by, ${esc(x.m.name)}">${hosts.map((h) => `<option value="${esc(h.key)}" ${h.key === k ? "selected" : ""}>${esc(h.name)}</option>`).join("")}</select></label>` : ""}</div>`,
        )
        .join(""),
    last = dates[dates.length - 1],
    target = (p.project && p.project.target) || "",
    over = last && target && last.end > target ? workdays(target, last.end) - 1 : 0,
    haveMats = P.rows.filter((r) => r.have && matsOn(r.key).length);
  return `<p class="small sb-lead">${esc(sbJobName(p))} · ${P.lines} contract line${1 === P.lines ? "" : "s"}. ${esc(SB_WHY)} Nothing goes on the schedule until you approve.</p>
  ${D.list.length ? `<label class="sb-start"><span>Start Date</span><input type="date" data-sb-start value="${esc(D.start)}"></label>` : ""}
  <div class="sb-list">${D.list
    .map((r, i) => {
      const d = at(r.key);
      return `<div class="sb-row" data-sb-row="${esc(r.key)}"><div class="sb-main"><div class="sb-n"><b>${esc(r.name)}</b></div><div class="small muted">${"co" === r.kind ? "Change order" : `${esc(r.doc)}${r.num ? " · line " + esc(String(r.num)) : ""}`} · ${esc(codeName(r.code))}</div><div class="small sb-when" data-sb-when>${esc(fmt(d.start))} to ${esc(fmt(d.end))}</div></div>
      <div class="sb-side"><label class="sb-days"><span class="small muted">Days</span><input type="number" min="1" max="250" step="1" inputmode="numeric" data-sb-days="${esc(r.key)}" value="${d.days}" aria-label="Days, ${esc(r.name)}"></label>
      <span class="sb-ord"><button type="button" class="btn sb-ib" data-sb-up="${esc(r.key)}" aria-label="Move Up, ${esc(r.name)}" title="Move Up" ${i ? "" : "disabled"}>${SB_IC.up}</button><button type="button" class="btn sb-ib" data-sb-down="${esc(r.key)}" aria-label="Move Down, ${esc(r.name)}" title="Move Down" ${i < D.list.length - 1 ? "" : "disabled"}>${SB_IC.down}</button></span></div>
      <div class="small sb-from${"default" === r.from && !r.daysSet ? " warn-t" : " muted"}" data-sb-from>${"default" === r.from && !r.daysSet ? `<b>${SB_FROM.default}</b>: this line carries no labor budget, so ${SB_DEFAULT_DAYS} days is a placeholder` : r.daysSet ? "Days set by you" : esc(SB_FROM[r.from] || "")}</div>${matHtml(r.key)}</div>`;
    })
    .join("")}</div>
  ${haveMats.map((r) => `<div class="sb-row sb-have"><div class="sb-main"><div class="sb-n"><b>${esc(r.name)}</b></div><div class="small muted">Already on the schedule · ${esc(fmt(r.have.start))} to ${esc(fmt(r.have.end || r.have.start))}</div></div>${matHtml(r.key)}</div>`).join("")}
  ${P.untied ? `<p class="small muted sb-note">${P.untied} task${1 === P.untied ? "" : "s"} already on the schedule ${1 === P.untied ? "is" : "are"} tied to no contract line. ${1 === P.untied ? "It stays as it is" : "They stay as they are"}.</p>` : ""}
  <p class="small sb-sum" data-sb-sum>${D.list.length ? `${D.list.length} task${1 === D.list.length ? "" : "s"}, ${esc(fmt(dates[0].start))} to ${esc(fmt(last.end))}` : "No new task"}${P.mats.length ? ` · ${P.mats.length} material line${1 === P.mats.length ? "" : "s"} tied to the task that uses ${1 === P.mats.length ? "it" : "them"}` : ""}.${over > 0 ? ` <b class="warn-t">Ends ${over} working day${1 === over ? "" : "s"} past the target finish, ${esc(fmt(target))}.</b>` : ""}</p>`;
}
function sbDraw() {
  const m = document.getElementById("mbm"),
    box = m && m.querySelector("[data-sb-body]");
  if (!box || !sbD) return;
  box.innerHTML = sbBodyHtml(sbD);
  const D = sbD,
    row = (k) => D.list.find((r) => r.key === k),
    move = (k, by) => {
      const i = D.list.findIndex((r) => r.key === k),
        j = i + by;
      if (i < 0 || j < 0 || j >= D.list.length) return;
      const x = D.list[i];
      (D.list[i] = D.list[j]), (D.list[j] = x), sbDraw();
      const b = document.querySelector(`#mbm [data-sb-${by < 0 ? "up" : "down"}="${CSS.escape(k)}"]`);
      b && !b.disabled && b.focus();
    };
  const st = box.querySelector("[data-sb-start]");
  st && (st.onchange = () => (st.value && ((D.start = nextWork(st.value)), sbDraw())));
  box.querySelectorAll("[data-sb-days]").forEach(
    (i) =>
      (i.onchange = () => {
        const r = row(i.dataset.sbDays),
          n = Math.round(+i.value);
        if (!r) return;
        n >= 1 && n <= 250 ? ((r.days = n), (r.daysSet = !0)) : toast("Days are a whole number from 1 to 250");
        sbDraw();
      }),
  );
  box.querySelectorAll("[data-sb-up]").forEach((b) => (b.onclick = () => move(b.dataset.sbUp, -1)));
  box.querySelectorAll("[data-sb-down]").forEach((b) => (b.onclick = () => move(b.dataset.sbDown, 1)));
  box.querySelectorAll("[data-sb-host]").forEach((s) => (s.onchange = () => ((D.hosts[s.dataset.sbHost] = s.value), sbDraw())));
}
function sbOpen(pid) {
  const p = sbJob(pid || (S && S.id));
  if (!p) return;
  if (!sbMay()) return void toast("The PM or the owner builds and approves the schedule");
  const P = sbPlan(p);
  if (!P.missing) return void toast(`${sbJobName(p)}: every contract line and approved change order has its task`);
  sbD = { pid: p.id, start: sbStartFor(p, P), list: P.fresh.concat(P.cos).map((r) => Object.assign({}, r, { mats: void 0 })), hosts: {} };
  const m = mbModal("Build the Schedule", '<div data-sb-body class="sb-body"></div>', { submit: "Approve the Schedule", onSubmit: () => sbApprove() });
  m && m.classList.add("sb-modal");
  sbDraw();
  return m;
}
// Approve: the tasks are made here and nowhere else. Read again from the records, so a second approval (two people, a
// double press) makes only what is still missing.
function sbApprove() {
  const D = sbD,
    p = D && sbJob(D.pid);
  if (!p) return !1;
  if (!sbMay()) return toast("The PM or the owner builds and approves the schedule"), !1;
  const P = sbPlan(p),
    still = new Set(P.fresh.concat(P.cos).map((r) => r.key)),
    list = D.list.filter((r) => still.has(r.key));
  if (list.some((r) => !(+r.days >= 1))) return toast("Every task needs at least one day"), !1;
  const dates = sbDates({ start: D.start, list: list }),
    by = (S && S.project && S.project.userName) || ("function" == typeof paMe ? paMe().name : "") || "",
    made = [],
    idOf = {};
  let prev = "";
  // on a design-build job the first build task waits on the studio's hand-off, as the template's first tasks did
  const gate = (p.tasks || []).some((t) => "sp_done" === t.id) && !(p.tasks || []).some((t) => t.lineRef || t.coId) ? "sp_done" : "";
  list.forEach((r, i) => {
    const d = dates[i],
      t = { id: uid("t"), name: r.name, trade: r.trade, start: d.start, end: d.end, owner: "Crew", status: "planned", type: "task", deps: prev ? [prev] : gate ? [gate] : [], weekendOk: !1, notes: "default" === r.from && !r.daysSet ? `${SB_DEFAULT_DAYS} days is a placeholder: this line carries no labor budget. Set the days.` : "", actualStart: "", actualEnd: "", matLines: [], from: "contract", fromBy: by, fromAt: appNowIso() };
    "co" === r.kind ? (t.coId = r.coId) : (t.lineRef = r.key);
    p.tasks.push(t), made.push(t), (idOf[r.key] = t), (prev = t.id);
  });
  // each material line rides on the task chosen for it: one in this approval, or one already on the schedule
  const onSched = {};
  P.rows.forEach((r) => r.have && (onSched[r.key] = r.have));
  let tiedN = 0;
  P.mats.forEach((x) => {
    const hk = D.hosts[x.m.key] || x.row.key,
      host = idOf[hk] || onSched[hk] || idOf[x.row.key] || onSched[x.row.key];
    if (!host) return;
    (host.matLines = host.matLines || []).includes(x.m.key) || (host.matLines.push(x.m.key), tiedN++);
  });
  if (!made.length && !tiedN) return toast("Nothing was missing: the schedule already has it"), !0;
  const first = made.length ? made[0].start : "",
    last = made.length ? made[made.length - 1].end : "",
    said = `${made.length} task${1 === made.length ? "" : "s"}${made.length ? `, ${fmt(first)} to ${fmt(last)}` : ""}${tiedN ? `${made.length ? ", " : ""}${tiedN} material line${1 === tiedN ? "" : "s"} tied` : ""}`;
  // a job with no target finish takes the schedule's end; one that has it is never moved from here
  let targetSet = "";
  made.length && p.project && !p.project.target && ((p.project.target = last), (targetSet = last));
  // the baseline is the schedule the contract was approved with: taken here, once, never at signing on an empty job
  try {
    made.length && !p.baseline && "function" == typeof opsSetBaseline && opsSetBaseline(p, today(), "schedule approved from the contract");
  } catch (e) {}
  try {
    withProject(p, () => log(`Schedule approved from the contract by ${by || "the PM"}: ${said}${targetSet ? `. Target finish set to ${fmt(targetSet)}` : ""}`, "manual", by));
  } catch (e) {}
  try {
    audit("schedule", p.id, "approved-from-contract", null, { tasks: made.map((t) => ({ id: t.id, name: t.name, start: t.start, end: t.end, lineRef: t.lineRef || "", coId: t.coId || "" })), materials: tiedN, start: first, end: last }, `Schedule approved from the contract: ${said}`, { by: by, role: role() });
  } catch (e) {}
  sbD = null;
  save(), render();
  toast(`Schedule approved for ${sbJobName(p)}: ${said}`, () => ("function" == typeof setCurrent && setCurrent(p.id), setView("sched")));
  return !0;
}

// ---- the Schedule page: the banner, and tasks whose line left the contract -------------------------------------------
const sbBlueBack = (v) => v.querySelectorAll("[data-sb-was]").forEach((x) => (x.classList.add("primary"), delete x.dataset.sbWas));
function sbBanner() {
  const v = document.getElementById("v-sched"),
    old = document.getElementById("sb-banner");
  old && old.remove();
  if (!v || "sched" !== view || !S || !S.id) return void (v && sbBlueBack(v));
  let P = null;
  try {
    P = sbPlan(S);
  } catch (e) {
    return;
  }
  // the office only: the crew and the client open the Schedule too, and this is about billing
  if (!["pm", "owner", "coord", "billing", "controller"].includes(role())) return void sbBlueBack(v);
  const can = sbMay(),
    need = P.missing > 0 && sbLive(S),
    html =
      (need
        ? `<div class="sb-b-main"><div><b>${esc(P.lines ? "The contract is signed and " : "")}${esc(sbSay(P))}.</b> <span class="small">${esc(SB_WHY)}</span></div>${can ? '<button type="button" class="btn primary" data-sb-open>Build the Schedule</button>' : '<span class="small muted">The PM or the owner builds it.</span>'}</div>`
        : "") +
      (P.orphans.length
        ? `<div class="small sb-b-orph" data-sb-orph><b>${P.orphans.length} task${1 === P.orphans.length ? " is" : "s are"} tied to a line or change order no longer in the contract:</b> ${esc(P.orphans.map((t) => t.name).join(", "))}. ${1 === P.orphans.length ? "It is kept and measures" : "They are kept and measure"} nothing toward billing; retire ${1 === P.orphans.length ? "it" : "them"} or tie ${1 === P.orphans.length ? "it" : "them"} to a current line.</div>`
        : "");
  // one blue button: while the schedule is not built, building it is the safe next step, not adding one task
  need && can ? v.querySelectorAll(".ph .btn.primary").forEach((x) => (x.classList.remove("primary"), (x.dataset.sbWas = "1"))) : sbBlueBack(v);
  if (!html) return;
  const el = document.createElement("div");
  (el.id = "sb-banner"), (el.className = "card sb-banner no-print"), (el.innerHTML = html);
  const anchor = v.querySelector("#track-cards") || v.querySelector(".ph");
  anchor && anchor.parentNode ? anchor.parentNode.insertBefore(el, anchor) : v.appendChild(el);
  const b = el.querySelector("[data-sb-open]");
  b && (b.onclick = () => sbOpen(S.id));
}
{
  const base = render;
  render = function () {
    const r = base.apply(this, arguments);
    try {
      sbBanner();
    } catch (e) {
      console.warn("schedule banner", e);
    }
    return r;
  };
}

// ---- Today and At Risk: a signed job with no schedule -----------------------------------------------------------------
"undefined" != typeof CATCH &&
  CATCH.push({
    name: "noSchedule",
    label: "No Schedule From the Contract",
    rows() {
      if (!sbMay()) return [];
      const mine = (p) => ("function" == typeof labMine ? labMine(p) : !0);
      return (DB.projects || [])
        .filter((p) => sbLive(p) && ("owner" === role() || mine(p)))
        .map((p) => {
          let P = null;
          try {
            P = sbPlan(p);
          } catch (e) {}
          // a material line alone is not a row here: the Buy Board already lists it
          return P && P.fresh.length + P.cos.length
            ? { key: "nosched:" + p.id, what: `${sbJobName(p)}: no schedule from the contract`, sub: `${sbSay(P)}. ${SB_WHY}`, amount: 0, due: sbDue(P), verb: "Build the Schedule", run: () => sbOpen(p.id) }
            : null;
        })
        .filter(Boolean);
    },
  });
// It ranks by the Standard's sixth principle, the dates we committed to (a signed job with no schedule has none),
// under the PM's own standard: the rolling three-week look-ahead. With no entry it ranked last, under every to-do.
"undefined" != typeof STD_MAP && (STD_MAP.noSchedule = STD_MAP.noSchedule || { p: "schedule", c: ["pb", "pm", "standards", /Rolling three-week look-ahead/i] });
// the PM's row on Today, not behind the quiet line: it is his one tap, and billing waits on it
"undefined" != typeof TD2_CATCH_ROWS && (TD2_CATCH_ROWS.pm = (TD2_CATCH_ROWS.pm || []).concat([["noSchedule", /^nosched:/]]));
// the job's At Risk row (jpRisks, src/jobpage.js)
function sbRiskRows() {
  if (!sbMay() || !S || !S.id) return [];
  let P = null;
  try {
    P = sbPlan(S);
  } catch (e) {}
  return P && sbLive(S) && P.fresh.length + P.cos.length ? [{ go: ["sched", S.id], t: `No schedule from the contract: ${sbSay(P)}`, why: SB_WHY, when: "" }] : [];
}

(() => {
  const css = `
.sb-banner{margin:0 0 12px;padding:12px 14px;border-left:3px solid var(--amber,#b7791f)}
.sb-b-main{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.sb-b-main>div{flex:1 1 280px;min-width:0}
.sb-b-orph{margin-top:8px}
.sb-b-main+.sb-b-orph{padding-top:8px;border-top:1px solid var(--rule,#e3e5ea)}
.sb-body{display:flex;flex-direction:column;gap:10px;min-width:0}
.sb-lead,.sb-sum,.sb-note{margin:0}
.sb-start{display:flex;flex-direction:column;gap:4px;max-width:220px}
.sb-start input{min-height:40px}
.sb-list{display:flex;flex-direction:column;gap:8px}
.sb-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 12px;padding:10px 12px;border:1px solid var(--rule,#e3e5ea);border-radius:10px;min-width:0}
.sb-row .sb-main{min-width:0}
.sb-row .sb-n{overflow-wrap:anywhere}
.sb-side{display:flex;gap:12px;align-items:flex-end}
.sb-days{display:flex;flex-direction:column;gap:2px}
.sb-days input{width:72px;min-height:40px}
.sb-ord{display:flex;gap:8px}
.sb-ib{min-width:40px;min-height:40px;padding:0;display:inline-flex;align-items:center;justify-content:center}
.sb-from,.sb-mat{grid-column:1 / -1}
.sb-mat{display:flex;gap:8px 12px;align-items:center;justify-content:space-between;flex-wrap:wrap;padding-top:8px;border-top:1px dashed var(--rule,#e3e5ea)}
.sb-mat-n{flex:1 1 200px;min-width:0;overflow-wrap:anywhere}
.sb-mat-mv{display:flex;gap:6px;align-items:center;min-width:0}
.sb-mat-mv select{max-width:220px;min-height:40px}
.sb-have{background:var(--soft,#f7f8fa)}
.warn-t{color:var(--amber-ink,#8a5a00)}
@media (max-width:760px){
  .sb-row{grid-template-columns:minmax(0,1fr)}
  .sb-side{justify-content:space-between}
  .sb-mat-mv,.sb-mat-mv select{width:100%;max-width:none}
  .sb-mat-mv{flex-direction:column;align-items:stretch}
  .sb-b-main .btn{width:100%}
}`;
  const s = document.createElement("style");
  (s.id = "sb-css"), (s.textContent = css), document.head.appendChild(s);
})();
