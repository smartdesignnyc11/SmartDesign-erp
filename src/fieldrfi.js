/* The field app's RFI and RFQ page (Alan, 12-18: "let's add RFI/RFQ and change order"; 12-16: "They should have the
   option to create RFQ and RFI's and then send them"; who may: "Chen, Jeanette, PM, foreman, designer"; "Yes, they
   should go through a PM first").

   Design gate (BACKLOG 1.16): no new store, no new list.
   - An RFI is the field raise the office already answers (DB.field.raises, type "rfi", through fSend) and the job's
     issue (p.issues, type "rfi"), exactly as the Flag page made it. It goes to the PM only; the PM answers or passes it
     to the designer.
   - An RFQ is the office's request for quote (DB.rfqs, through rfqCreate). Asked for from here it carries r.ask and
     stays a draft until the PM approves (rfqPmHold / rfqPmOk / rfqPmBack in src/app.js, the same writers the desk uses).
   This file is a way in and a way to read.

   Designed from what its reader decides (docs/FIELD_APP.md, "The RFI and RFQ page"):
   - the asker: which job, a question or a price, the words, Send; later: was it answered, where does it stand;
   - the PM: what waits on me, is work stopped on it, answer or pass on; approve or send back.
   No money: no quote, budget or award figure is read on this page. */
let frqOn = !1,
  frqUid = "",
  frqPid = "",
  frqMode = "rfi",
  frqAt = "",
  frqSheet = "",
  frqPick = "",
  frqScroll = 0,
  // the question
  frqQ = "",
  frqSheetNo = "",
  frqWhere = "",
  frqSug = "",
  frqShots = [],
  frqStop = !1,
  // the price
  frqFor = "",
  frqKind = "mat",
  frqLines = [],
  frqNeed = "",
  frqNote = "",
  frqPhotos = [],
  frqEdit = "",
  frqLineAt = -1,
  // set when the form was filled or cleared by the page itself: the next draw does not read the boxes back
  frqFresh = !1;
const FRQ_ROLES = ["owner", "pm", "coord", "billing", "controller", "foreman", "designer", "design_mgr"],
  FRQ_STOP_HRS = 4;
const FRQ_IC = {
  rfq: '<path d="M4 6.500h16v11H4z"/><path d="M7.500 10.500h6M7.500 13.500h4M16.500 10v4.500"/>',
  stop: '<circle cx="12" cy="12" r="8.500"/><path d="M6.200 6.200l11.600 11.600"/>',
};
const frqSvg = (k, n, w) => (FRQ_IC[k] ? `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FRQ_IC[k]}</svg>` : fgSvg(k, n, w));
const frqE = (s) => esc(s == null ? "" : s);
const frqFirst = (n) => ("function" == typeof tkFirst ? tkFirst(n) : String(n || "").split(" ")[0]);
const frqMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const frqMay = () => FRQ_ROLES.includes(role());
const frqJobs = () => {
  try {
    return faJobs(frqMe());
  } catch (e) {
    return [];
  }
};
const frqJob = () => (DB.projects || []).find((p) => p.id === frqPid) || null;
const frqJobOf = (pid) => (DB.projects || []).find((p) => p.id === pid) || null;
const frqJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
// the PM a request waits on: the job's lead when there is one, else the firm's PM
function frqPm(p) {
  let u = null;
  try {
    u = "function" == typeof tkJobPm ? tkJobPm(p) : null;
  } catch (e) {}
  if (!u) {
    const x = fPerson("pm") || fPerson("owner");
    u = x ? { id: x.id, name: x.name } : null;
  }
  return u;
}
const frqBoss = (u) => ["owner", "pm"].includes((u || frqMe()).role);
const frqCoord = () => fPerson("coord");
const frqRaise = (id) => ((DB.field && DB.field.raises) || []).find((x) => x.id === id) || null;
const frqRfq = (id) => ("function" == typeof rfqById ? rfqById(id) : null);
const frqWhen = (at) => ("function" == typeof ftWhen ? ftWhen(at) : String(at || "").slice(11, 16));
// ---- the question -------------------------------------------------------------------------------------------------------
const frqRfis = () => ((DB.field && DB.field.raises) || []).filter((r) => r && "rfi" === r.type);
const frqRfiOpen = (r) => !["answered", "closed"].includes(r.status);
// a stopped question is late after four working hours; the rest after their day, as the Flag page counts
function frqRfiLate(r) {
  if (!frqRfiOpen(r)) return !1;
  if (r.stopped)
    try {
      return fWorkHours(String(r.at).replace(" ", "T")) > FRQ_STOP_HRS;
    } catch (e) {
      return !1;
    }
  return !!r.dueBy && r.dueBy < today();
}
function frqStopDue() {
  const d = new Date(appNowMs() + 36e5 * FRQ_STOP_HRS);
  return isWork(iso(d)) ? iso(d) : nextWork(iso(d));
}
// whose turn a question is: the person its "to" names
const frqRfiWith = (r) => fPerson(r.to);
function frqRfiForMe(me) {
  return frqRfis()
    .filter((r) => frqRfiOpen(r) && ((frqRfiWith(r) || {}).id === me.id || ("owner" === me.role && (r.escalated || frqRfiLate(r)))))
    .sort((a, b) => (b.stopped ? 1 : 0) - (a.stopped ? 1 : 0) || (frqRfiLate(b) ? 1 : 0) - (frqRfiLate(a) ? 1 : 0) || String(a.at).localeCompare(String(b.at)));
}
const frqRfiMine = (me) => frqRfis().filter((r) => r.by === me.name);
function frqRfiState(r, mine) {
  const p = frqRfiWith(r),
    n = p ? frqFirst(p.name) : "",
    stop = r.stopped && frqRfiOpen(r) ? `<span class="bad">Stopped</span>` : "",
    late = frqRfiLate(r) ? `<span class="bad">Late</span>` : "";
  if ("answered" === r.status) return `<span class="ok">Answered</span>`;
  if ("closed" === r.status) return `<span>Closed</span>`;
  if (!mine) return `${stop}${late}<span>From</span> <span data-nocase>${frqE(frqFirst(r.by))}</span>`;
  if ("seen" === r.status) return `${stop}${late}<span>Seen by</span> <span data-nocase>${frqE(n)}</span>`;
  return `${stop}${late}<span class="warn">Not seen yet</span>`;
}
function frqSendRfi() {
  const p = frqJob(),
    ta = document.getElementById("frq-q"),
    text = String(ta ? ta.value : frqQ).trim(),
    me = frqMe();
  if (!p) return ftSaid("Pick the job"), null;
  if (!text) return ta && ta.focus(), ftSaid("Write the question"), null;
  const lines = text.split(/\n+/).map((x) => x.trim()).filter(Boolean),
    title = lines[0],
    note = lines.slice(1).join(" "),
    shots = frqShots.slice(),
    where = frqWhere.trim(),
    sug = frqSug.trim(),
    pm = fPerson("pm");
  setCurrent(p.id);
  const r = fSend(Object.assign({ type: "rfi", projectId: p.id, title: title, note: note, sheet: frqSheetNo, photos: shots, to: "pm", cc: [], where: where, guess: sug, stopped: frqStop }, frqStop ? { dueBy: frqStopDue() } : {}));
  try {
    shots.length && fSavePhotos(shots, `Drawing Question: ${title}`, null);
    // the job's open issue, as the office's own dialog and the Flag page make it
    (p.issues = p.issues || []).push({ id: uid("is"), title: title, type: "rfi", status: "open", owner: "Architect / designer", taskId: "", due: r.dueBy, notes: [note, frqSheetNo && `Sheet ${frqSheetNo}`, where && `Where: ${where}`, sug && `The field suggests: ${sug}`, frqStop && "Work is stopped", `(raised from the field by ${r.by})`].filter(Boolean).join(" · "), commId: "", raiseId: r.id });
  } catch (e) {}
  save();
  (frqQ = ""), (frqSheetNo = ""), (frqWhere = ""), (frqSug = ""), (frqShots = []), (frqStop = !1), (frqScroll = 0), (frqFresh = !0);
  frqToastDown();
  frqDraw();
  ftSaid(`Sent to ${pm ? frqFirst(pm.name) : "the PM"}`);
  return r;
}
// the answer, written as the office's own Answer writes it (fAnswerRaise): the question answered, the job's issue too
function frqAnswer(id, text) {
  const r = frqRaise(id),
    me = frqMe(),
    a = String(text || "").trim();
  if (!r || !frqRfiOpen(r)) return !1;
  if (!((frqRfiWith(r) || {}).id === me.id || frqBoss(me))) return ftSaid("This one is not yours to answer"), !1;
  if (!a) return ftSaid("Write the answer"), !1;
  (r.status = "answered"), (r.answer = a), (r.decision = ""), (r.answeredBy = me.name), (r.answeredAt = fNow());
  const p = frqJobOf(r.projectId),
    is = p && (p.issues || []).find((i) => i.raiseId === r.id);
  is && ((is.status = "answered"), (is.notes = `${is.notes} — Answer: ${a}`));
  try {
    log(`${F_TYPES.rfi.n} answered → ${r.by}: ${a}`, "field", me.name);
  } catch (e) {}
  save(), (frqSheet = ""), (frqAt = ""), (frqScroll = 0), frqDraw();
  ftSaid(`Answer sent to ${frqFirst(r.by)}`);
  return !0;
}
// passed on: the designer has it, the PM stays copied
function frqFwd(id) {
  const r = frqRaise(id),
    me = frqMe(),
    d = fPerson("designer");
  if (!r || !frqRfiOpen(r) || "pm" !== r.to || !d || !frqBoss(me)) return !1;
  (r.to = "designer"), (r.cc = ["pm"]), (r.status = "sent"), (r.fwd = { by: me.name, at: fNow() });
  try {
    log(`${F_TYPES.rfi.n} passed to ${d.name}: ${r.title}`, "field", me.name);
  } catch (e) {}
  save(), (frqAt = ""), (frqScroll = 0), frqDraw();
  ftSaid(`Sent to ${frqFirst(d.name)}`);
  return !0;
}
// an answer that changes the work becomes a change order ask on the Change Order page (src/fieldco.js): the ask keeps
// the question it came from (r.src.rfi) and the question keeps the ask (coRef), so one answer makes one ask
const frqCoOf = (r) => (r && r.coRef ? ((DB.field && DB.field.raises) || []).find((x) => x.id === r.coRef) || null : null);
function frqMco(id) {
  const r = ((DB.field && DB.field.raises) || []).find((x) => x.id === id);
  if (!r || "function" != typeof fcoOpen) return;
  const c = frqCoOf(r);
  if (c) return void fcoOpen({ pid: r.projectId, at: c.id });
  fcoOpen({ pid: r.projectId, text: String(r.answer || r.title || "").trim(), why: "plans", where: r.where || "", src: { rfi: r.id } });
}
function frqGotIt(id) {
  fgGotIt(id);
  (frqAt = ""), frqDraw();
}
// ---- the price ----------------------------------------------------------------------------------------------------------
const frqAsks = () => ("function" == typeof rfqInit ? rfqInit() : []).filter((r) => r && r.ask);
const frqHold = (r) => "function" == typeof rfqPmHold && rfqPmHold(r);
const frqRfqDone = (r) => ["awarded", "closed"].includes(r.status);
function frqRfqForMe(me) {
  return frqAsks()
    .filter((r) => frqHold(r) && !r.ask.backAt && (r.ask.pmUid === me.id || ("pm" === me.role && !r.ask.pmUid)))
    .sort((a, b) => String(a.needBy || "9").localeCompare(String(b.needBy || "9")) || String(a.ask.at).localeCompare(String(b.ask.at)));
}
const frqRfqMine = (me) => frqAsks().filter((r) => r.ask.uid === me.id);
// where a request stands, in the asker's words: never a figure
function frqRfqState(r) {
  const pm = frqFirst(r.ask.pm || ""),
    co = frqCoord(),
    asked = (r.vendors || []).length,
    got = (r.quotes || []).filter((q) => 1 === (q.round || 1)).length;
  if (frqHold(r)) return r.ask.backAt ? `<span class="warn">Sent Back</span>` : `<span data-x="${frqE(pm)}">Waiting on ${frqE(pm)}</span>`;
  if ("purchasing" === r.status || "draft" === r.status) return `<span data-x="${frqE(co ? frqFirst(co.name) : "")}">With ${frqE(co ? frqFirst(co.name) : "")}</span>`;
  if ("foreman-review" === r.status) return `<span>Foreman Review</span>`;
  if (["sent", "quoting"].includes(r.status)) return `<span>Out to Vendors</span><span data-nocase>${Math.min(got, asked)}/${asked}</span>`;
  if (["leveled", "negotiating"].includes(r.status)) return `<span>Quotes In</span>`;
  if ("awarded" === r.status) return `<span class="ok">Awarded</span>`;
  return `<span>Closed</span>`;
}
function frqSources() {
  try {
    return frqPid && "function" == typeof rfqLineSources ? rfqLineSources(frqPid) : [];
  } catch (e) {
    return [];
  }
}
// the request's lines as the office keeps them: a line from the job carries its link and its budget (never read here)
function frqBuildLines(need) {
  const S0 = frqSources(),
    lines = [],
    budgets = {};
  frqLines.forEach((l) => {
    const s = l.src ? S0.find((x) => x.key === l.src) : null;
    if (s) {
      const link = { line: "selection" === s.kind ? s.line || "" : s.key, estimateLineId: "estimate" === s.kind ? s.lineId : "", estimateId: "estimate" === s.kind ? s.docId : "", coLineId: "co" === s.kind ? s.lineId : "", coId: "co" === s.kind ? s.docId : "", invoiceLineId: "invoice" === s.kind ? s.lineId : "", invoiceId: "invoice" === s.kind ? s.docId : "", selId: s.selId || "" };
      budgets[s.key] = { key: s.key, label: `${s.docNo || "Selection"} · ${s.item}`, budget: s.budget, whole: null == s.budgetWhole ? null : s.budgetWhole, note: s.budgetNote || "" };
      lines.push(Object.assign({ key: "line", item: s.item, spec: s.spec, qty: +l.qty || s.qty, unit: l.unit || s.unit, derivation: `from ${s.docNo || "the selection"}, asked for from the field`, assumption: "", needBy: need, costCode: s.code, budget: s.budget, fromLine: s.key, ai: !1 }, link));
    } else lines.push({ key: "hand", item: l.item, spec: "", qty: +l.qty || 1, unit: l.unit || "ea", needBy: need, costCode: "", ai: !1, line: "", estimateLineId: "", coLineId: "", fromLine: l.src || "" });
  });
  return { lines: lines, budgets: budgets };
}
function frqSendRfq() {
  const p = frqJob(),
    me = frqMe(),
    title = frqFor.trim();
  if (!p) return ftSaid("Pick the job"), null;
  if (!title) {
    const i = document.getElementById("frq-for");
    return i && i.focus(), ftSaid("Say what it is for"), null;
  }
  if (!frqLines.length) return ftSaid("Add a line"), null;
  if (frqNeed && frqNeed < today()) return ftSaid("Needed on site is in the past"), null;
  const pm = frqPm(p),
    sub = "sub" === frqKind,
    B = frqBuildLines(frqNeed),
    photos = frqPhotos.slice();
  let r = frqEdit ? frqRfq(frqEdit) : null;
  if (r && !(frqHold(r) && r.ask.uid === me.id)) r = null;
  if (r) {
    // sent back, fixed, sent again: the same request
    (r.title = title), (r.needBy = frqNeed || ""), (r.lines = B.lines.map((l, i) => Object.assign({ id: `L${i + 1}` }, l))), (r.budgets = Object.keys(B.budgets).length ? B.budgets : null);
    (r.ask.note = frqNote.trim()), (r.ask.backAt = ""), (r.ask.at = appNowIso()), (r.ask.again = (r.ask.again || 0) + 1);
    rfqHist(r, "sent again to the PM", `by ${me.name}, after: ${r.ask.backNote || ""}`);
  } else {
    r = rfqCreate({
      projectId: p.id,
      title: title,
      category: sub ? "Subcontract" : "Materials",
      shippable: !sub,
      by: me.name,
      needBy: frqNeed || "",
      orderBy: frqNeed && "function" == typeof addWork ? addWork(frqNeed, -("undefined" != typeof RFQ_LEAD_ASSUMED ? RFQ_LEAD_ASSUMED : 2)) : "",
      budgets: Object.keys(B.budgets).length ? B.budgets : null,
      facts: [`asked for from the field by ${me.name}`],
      lines: B.lines,
    });
    if (!r) return null;
    r.ask = { by: me.name, uid: me.id, at: appNowIso(), pm: pm ? pm.name : "", pmUid: pm ? pm.id : "", note: frqNote.trim(), okAt: "", okBy: "", backAt: "", backBy: "", backNote: "", photos: [] };
    rfqHist(r, "asked for from the field", `by ${me.name}; ${frqBoss(me) ? "needs no second read" : `waits on ${pm ? pm.name : "the PM"}`}`);
  }
  (r.sub = sub), sub && (r.shippable = !1);
  // the photos go to the job's photo stream, tied to the request
  photos.forEach((u) => {
    try {
      pstAddFile(u, { projectId: p.id, source: "rfq", caption: `${r.number}: ${title}`, ref: { kind: "rfq", id: r.id, label: r.number } })
        .then((ph) => ph && (r.ask.photos.push(ph.id), save()))
        .catch(() => {});
    } catch (e) {}
  });
  // a PM's or the owner's own ask needs no second read
  const own = frqBoss(me);
  own && rfqPmOk(r, !0);
  save();
  const co = frqCoord();
  (frqFor = ""), (frqKind = "mat"), (frqLines = []), (frqNeed = ""), (frqNote = ""), (frqPhotos = []), (frqEdit = ""), (frqScroll = 0), (frqFresh = !0);
  frqToastDown();
  frqDraw();
  ftSaid(`Sent to ${own ? (co ? frqFirst(co.name) : "purchasing") : pm ? frqFirst(pm.name) : "the PM"}`);
  return r;
}
function frqOk(id) {
  const r = frqRfq(id);
  if (!r || !rfqPmOk(r, !0)) return !1;
  const co = frqCoord();
  (frqAt = ""), (frqScroll = 0), frqDraw();
  ftSaid(`Sent to ${co ? frqFirst(co.name) : "purchasing"}`);
  return !0;
}
function frqBackSend(id, note) {
  const r = frqRfq(id);
  if (!String(note || "").trim()) return ftSaid("Say what to change"), !1;
  if (!r || !rfqPmBack(r, note, !0)) return !1;
  (frqSheet = ""), (frqAt = ""), (frqScroll = 0), frqDraw();
  ftSaid(`Sent to ${frqFirst(r.ask.by)}`);
  return !0;
}
// sent back: the request goes into the form again
function frqEditLoad(id) {
  const r = frqRfq(id),
    me = frqMe();
  if (!r || !frqHold(r) || r.ask.uid !== me.id) return;
  (frqEdit = r.id), (frqMode = "rfq"), (frqPid = r.projectId), (frqFor = r.title), (frqKind = r.sub ? "sub" : "mat"), (frqNeed = r.needBy || ""), (frqNote = r.ask.note || ""), (frqPhotos = []);
  frqLines = (r.lines || []).map((l) => ({ src: l.fromLine || "", item: l.item, qty: +l.qty || 1, unit: l.unit || "ea" }));
  (frqAt = ""), (frqSheet = ""), (frqScroll = 0), (frqFresh = !0), frqDraw();
}
// ---- open, close ----------------------------------------------------------------------------------------------------------
function frqOpen(o) {
  const O = o || {},
    me = frqMe(),
    jobs = frqJobs();
  if (!me.id || !frqMay()) return null;
  try {
    "function" == typeof fInit && fInit();
  } catch (e) {}
  // another person on this phone starts clean; nobody inherits a half-written request
  frqUid && frqUid !== me.id && ((frqQ = ""), (frqSheetNo = ""), (frqWhere = ""), (frqSug = ""), (frqShots = []), (frqStop = !1), (frqFor = ""), (frqKind = "mat"), (frqLines = []), (frqNeed = ""), (frqNote = ""), (frqPhotos = []), (frqEdit = ""));
  (frqOn = !0), (frqUid = me.id), (frqAt = O.at || ""), (frqSheet = ""), (frqPick = ""), (frqScroll = 0);
  // the question is first unless a price request is half written
  frqMode = O.mode ? ("rfq" === O.mode ? "rfq" : "rfi") : frqEdit || frqFor.trim() || frqLines.length ? "rfq" : "rfi";
  if (!frqEdit) {
    const want = O.pid || ("function" == typeof fgHere ? fgHere() : "") || (S && S.id) || "";
    frqPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === frqPid) ? frqPid : (jobs[0] || {}).id || "";
  }
  O.text && (frqQ = String(O.text));
  frqFresh = !0;
  ftCss(), fgCss(), "function" == typeof fdocCss && fdocCss(), frqCss();
  frqToastDown();
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("frq-page");
  el || ((el = document.createElement("div")), (el.id = "frq-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  frqDraw();
  return el;
}
function frqToastDown() {
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
}
function frqClose() {
  const el = document.getElementById("frq-page");
  el && el.remove();
  document.querySelector("#ft-page,#fco-page") || document.body.classList.remove("ft-open");
  (frqOn = !1), (frqAt = ""), (frqSheet = "");
  try {
    const tt = document.getElementById("toast");
    tt && tt.getAttribute("data-plain") && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  try {
    render();
  } catch (e) {}
}
function frqBack() {
  if (frqSheet) return (frqSheet = ""), (frqPick = ""), (frqLineAt = -1), void frqDraw();
  if (frqAt) return (frqAt = ""), (frqScroll = 0), void frqDraw();
  frqClose();
}
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(frqOn && document.getElementById("frq-page") && (t.classList.add("toast-up"), !0)));
function frqCall(p) {
  const ph = String((p && p.phone) || "").replace(/[^\d+]/g, "");
  if (ph) return void ftDial(ph);
  frqMessage(p, !0);
}
function frqMessage(p, noPhone) {
  const T = p && p.id && "function" == typeof msgDirectWith ? msgDirectWith(p.id, !0) : null,
    k = T && (T.key || T.id);
  if (!k) return void toast("That chat cannot be opened here");
  save(), frqClose(), faOpenChat(k, p.name);
  noPhone && toast(`No phone number is on file for ${frqFirst(p.name)}. This is your chat`);
}
// ---- drawing ----------------------------------------------------------------------------------------------------------------
function frqRowRfi(r, mine) {
  const p = frqJobOf(r.projectId);
  return `<button type="button" class="fg-row" data-frq-row="rfi:${frqE(r.id)}"><span class="fg-ri${r.stopped && frqRfiOpen(r) ? " red" : ""}">${frqSvg("sheet", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${frqE(r.title)}</span><span class="fg-rs"><span data-nocase>RFI</span>${r.sheet ? `<span data-nocase>${frqE(r.sheet)}</span>` : ""}<span data-nocase>${frqE(frqJobName(p))}</span></span><span class="fg-rs st">${frqRfiState(r, mine)}</span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`;
}
function frqRowRfq(r, mine) {
  const p = frqJobOf(r.projectId),
    n = (r.lines || []).length;
  return `<button type="button" class="fg-row" data-frq-row="rfq:${frqE(r.id)}"><span class="fg-ri">${frqSvg("rfq", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${frqE(r.title)}</span><span class="fg-rs"><span data-nocase>RFQ</span><span data-nocase>${frqE(frqJobName(p))}</span></span><span class="fg-rs st">${mine ? frqRfqState(r) : `<span>From</span> <span data-nocase>${frqE(frqFirst(r.ask.by))}</span><span data-n="${n}">${1 === n ? "1 line" : `${n} lines`}</span>`}</span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`;
}
const frqLineSay = (l) => `<span class="frq-ln" data-nocase>${frqE(l.item)}</span><span class="frq-lq" data-nocase>${frqE(String(+l.qty || 1))} ${frqE(l.unit || "ea")}</span>`;
function frqAnswerHtml(r, big) {
  return `<div class="fg-ans${big ? " big" : ""}"><div class="fg-ah"><span data-nocase>${frqE(frqFirst(r.answeredBy || ""))}</span> <span>answered</span>${r.answeredAt ? ` <span class="fg-at" data-nocase>${frqE(frqWhen(r.answeredAt))}</span>` : ""}</div>${r.answer ? `<div class="fg-aa" data-nocase>${frqE(r.answer)}</div>` : ""}</div>`;
}
function frqSheetHtml() {
  const head = (t) => `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">${t}</div>`;
  if ("job" === frqSheet)
    return `${head("Job")}<div class="fg-list">${frqJobs()
      .map((p) => `<button type="button" class="fg-opt${p.id === frqPid ? " on" : ""}" data-frq-job="${frqE(p.id)}"><span data-nocase>${frqE(frqJobName(p))}</span>${p.id === frqPid ? ftSvg("check", 20) : ""}</button>`)
      .join("")}</div>`;
  if ("sheet" === frqSheet) {
    let L = [];
    try {
      L = plSheets(frqPid, { current: !0 }).slice().sort((a, b) => String(a.number).localeCompare(String(b.number), void 0, { numeric: !0 }));
    } catch (e) {}
    return `${head("Sheet")}<div class="fg-list"><button type="button" class="fg-opt${frqSheetNo ? "" : " on"}" data-frq-sheet=""><span>No Sheet</span>${frqSheetNo ? "" : ftSvg("check", 20)}</button>${L.map((s) => `<button type="button" class="fg-opt${String(s.number) === frqSheetNo ? " on" : ""}" data-frq-sheet="${frqE(s.number)}"><span class="frq-so" data-nocase><b>${frqE(s.number)}</b> ${frqE(s.title || "")}</span>${String(s.number) === frqSheetNo ? ftSvg("check", 20) : ""}</button>`).join("")}</div>`;
  }
  if ("joblines" === frqSheet) {
    const L = frqSources();
    return `${head("From the Job")}<div class="fg-list">${
      L.map((s) => {
        const on = frqLines.some((l) => l.src === s.key);
        return `<button type="button" class="fg-opt${on ? " on" : ""}" data-frq-src="${frqE(s.key)}" aria-pressed="${on}"><span class="frq-so" data-nocase><b>${frqE(s.item)}</b> ${frqE(String(s.qty))} ${frqE(s.unit)}${s.docNo ? ` · ${frqE(s.docNo)}` : ""}</span>${on ? ftSvg("check", 20) : ""}</button>`;
      }).join("") || `<div class="frq-none">No lines on this job yet</div>`
    }</div><button type="button" class="ft-primary" data-frq-srcdone>Done</button>`;
  }
  if ("line" === frqSheet) {
    const l = frqLineAt >= 0 ? frqLines[frqLineAt] : null,
      lock = !!(l && l.src);
    return `${head(l ? "Line" : "Add Line")}<label class="fdoc-f"><span class="fdoc-l">Item</span><input type="text" id="frq-item" class="frq-in" maxlength="120" autocomplete="off" autocapitalize="sentences" value="${frqE(l ? l.item : "")}"${lock ? " disabled" : ""}></label>
    <div class="frq-two"><label class="fdoc-f"><span class="fdoc-l">How Many</span><input type="number" id="frq-qty" class="frq-in" inputmode="decimal" min="0" step="any" value="${frqE(l ? String(l.qty) : "")}"></label><label class="fdoc-f"><span class="fdoc-l">Unit</span><input type="text" id="frq-unit" class="frq-in" maxlength="12" autocomplete="off" autocapitalize="none" value="${frqE(l ? l.unit : "ea")}"></label></div>
    <div class="frq-sbar">${l ? `<button type="button" class="ft-second" data-frq-linedrop>Remove</button>` : ""}<button type="button" class="ft-primary" data-frq-lineadd>${l ? "Save" : "Add Line"}</button></div>`;
  }
  if ("answer" === frqSheet) {
    const r = frqRaise(frqAt.slice(4));
    return `${head("Answer")}<div class="frq-sq" data-nocase>${frqE(r ? r.title : "")}</div><textarea id="frq-ans" class="frq-ta" rows="3" placeholder="What to build"></textarea><button type="button" class="ft-primary" data-frq-anssend>Send Answer</button>`;
  }
  if ("back" === frqSheet) return `${head("Send Back")}<textarea id="frq-backnote" class="frq-ta" rows="3" placeholder="What to change"></textarea><button type="button" class="ft-primary" data-frq-backsend>Send Back</button>`;
  if ("shot" === frqSheet) return `<img class="fg-big" ${shotImg(frqPick, "full")} alt=""><button type="button" class="ft-second" data-frq-scrimx>Close</button>`;
  if ("closed" === frqSheet) {
    const me = frqMe();
    return `${head("Closed")}<div class="fg-list">${frqRfiMine(me)
      .filter((r) => "closed" === r.status)
      .sort((a, b) => String(b.closedAt || b.at).localeCompare(String(a.closedAt || a.at)))
      .slice(0, 12)
      .map((r) => frqRowRfi(r, !0))
      .concat(frqRfqMine(me).filter(frqRfqDone).slice(-12).reverse().map((r) => frqRowRfq(r, !0)))
      .join("")}</div>`;
  }
  return "";
}
function frqRfiDetail(r) {
  const me = frqMe(),
    p = frqJobOf(r.projectId),
    to = frqRfiWith(r),
    open = frqRfiOpen(r),
    mine = r.by === me.name,
    turn = open && ((to || {}).id === me.id || frqBoss(me)) && !mine,
    des = fPerson("designer"),
    facts = [r.sheet && ["sheet", "Sheet", r.sheet], r.where && ["pin", "Where", r.where]].filter(Boolean);
  if (turn && "sent" === r.status && (to || {}).id === me.id) (r.status = "seen"), (r.seenAt = fNow()), save();
  const body = `<div class="fg-pills"><span class="fg-pill">${frqSvg("sheet", 16)}<span data-nocase>RFI</span></span>${r.stopped && open ? `<span class="fg-pill red">${frqSvg("stop", 16)}<span>Work Is Stopped</span></span>` : ""}<span class="fg-pst" data-frq-state>${frqRfiState(r, mine).replace('<span class="bad">Stopped</span>', "")}</span></div>
  <div class="fg-title" data-nocase>${frqE(r.title)}</div>
  <div class="ft-where">${ftSvg("pin", 18)}<span class="ft-bit" data-nocase>${frqE(frqJobName(p))}</span></div>
  ${"answered" === r.status || ("closed" === r.status && r.answer) ? frqAnswerHtml(r, !0) : ""}
  ${("answered" === r.status || ("closed" === r.status && r.answer)) && "function" == typeof fcoMay && fcoMay() ? `<div class="frq-mco"><button type="button" class="ft-pillb" data-frq-mco="${frqE(r.id)}">${frqSvg("sheet", 18)}<span>${frqCoOf(r) ? "Open Change Order" : "Make Change Order"}</span></button></div>` : ""}
  ${r.note ? `<div class="ft-say mine" data-nocase>${frqE(r.note)}</div>` : ""}
  ${facts.length ? `<div class="ft-card">${facts.map((f) => `<div class="ft-row"><span class="ft-ri">${frqSvg(f[0], 20)}</span><span class="ft-rl">${f[1]}</span><span class="ft-rv" data-nocase>${frqE(f[2])}</span></div>`).join("")}</div>` : ""}
  ${r.guess ? `<div class="ft-h"><span>What We Suggest</span></div><div class="ft-say mine" data-nocase>${frqE(r.guess)}</div>` : ""}
  ${(r.photos || []).length ? `<div class="ft-shots">${r.photos.map((s) => `<button type="button" class="ft-shot" data-frq-shot="${frqE(s)}" aria-label="Open Photo"><img ${shotImg(s)} alt=""></button>`).join("")}</div>` : ""}
  ${mine && to && open ? `<div class="ft-who2"><div class="ft-w2t"><span class="ft-w2l">With</span><span class="ft-w2n" data-nocase>${frqE(frqFirst(to.name))}</span></div><div class="ft-w2b"><button type="button" class="ft-pillb" data-frq-call>${ftSvg("phone", 18)}<span>Call</span></button><button type="button" class="ft-pillb" data-frq-msg>${ftSvg("chat", 18)}<span>Message</span></button></div></div>` : ""}
  <div class="ft-card">
    <div class="ft-row"><span class="ft-ri">${ftSvg("person", 20)}</span><span class="ft-rl">Asked By</span><span class="ft-rv" data-nocase>${frqE(r.by)}</span></div>
    <div class="ft-row"><span class="ft-ri">${ftSvg("send", 20)}</span><span class="ft-rl">Sent</span><span class="ft-rv" data-nocase>${frqE(`${fmt(String(r.at).slice(0, 10))}, ${frqWhen(r.at)}`)}</span></div>
    ${open ? `<div class="ft-row"><span class="ft-ri">${ftSvg("clock", 20)}</span><span class="ft-rl">Answer Due</span><span class="ft-rv${frqRfiLate(r) ? " bad" : ""}" data-nocase>${frqE(fmt(r.dueBy))}</span></div>` : ""}
  </div>`;
  const bar =
    "answered" === r.status && mine
      ? `<button type="button" class="ft-primary" data-frq-gotit="${frqE(r.id)}">Got It</button>`
      : turn
        ? `${"pm" === r.to && des && frqBoss(me) ? `<button type="button" class="ft-second" data-frq-fwd="${frqE(r.id)}"><span data-x="${frqE(frqFirst(des.name))}">Send to ${frqE(frqFirst(des.name))}</span></button>` : ""}<button type="button" class="ft-primary" data-frq-open="answer">Answer</button>`
        : open && mine
          ? `<button type="button" class="ft-primary" data-frq-bump="${frqE(r.id)}">Still Waiting</button>`
          : "";
  return { body: body, bar: bar };
}
function frqRfqDetail(r) {
  const me = frqMe(),
    p = frqJobOf(r.projectId),
    mine = r.ask.uid === me.id,
    hold = frqHold(r),
    turn = hold && !r.ask.backAt && (r.ask.pmUid === me.id || frqBoss(me)) && (!mine || frqBoss(me)),
    ph = (r.ask.photos || []).slice(0, 6);
  const body = `<div class="fg-pills"><span class="fg-pill">${frqSvg("rfq", 16)}<span data-nocase>RFQ</span></span><span class="fg-pst" data-frq-state>${frqRfqState(r)}</span></div>
  <div class="fg-title" data-nocase>${frqE(r.title)}</div>
  <div class="ft-where">${ftSvg("pin", 18)}<span class="ft-bit" data-nocase>${frqE(frqJobName(p))}</span></div>
  ${hold && r.ask.backAt ? `<div class="fg-ans big"><div class="fg-ah"><span data-nocase>${frqE(frqFirst(r.ask.backBy || r.ask.pm))}</span> <span>sent it back</span></div><div class="fg-aa" data-nocase>${frqE(r.ask.backNote)}</div></div>` : ""}
  <div class="ft-h"><span>Lines</span><span data-nocase>${(r.lines || []).length}</span></div>
  <div class="ft-card frq-lines">${(r.lines || []).map((l) => `<div class="frq-line">${frqLineSay(l)}</div>`).join("")}</div>
  ${r.ask.note ? `<div class="ft-say mine" data-nocase>${frqE(r.ask.note)}</div>` : ""}
  ${ph.length ? `<div class="ft-shots">${ph.map((id) => `<span class="ft-shot"><img data-frq-ph="${frqE(id)}" alt=""></span>`).join("")}</div>` : ""}
  <div class="ft-card">
    <div class="ft-row"><span class="ft-ri">${ftSvg("box", 20)}</span><span class="ft-rl">Kind</span><span class="ft-rv">${r.sub ? "Subcontractor" : "Material"}</span></div>
    ${r.needBy ? `<div class="ft-row"><span class="ft-ri">${ftSvg("day", 20)}</span><span class="ft-rl">Needed on Site</span><span class="ft-rv" data-nocase>${frqE(fmt(r.needBy))}</span></div>` : ""}
    <div class="ft-row"><span class="ft-ri">${ftSvg("person", 20)}</span><span class="ft-rl">Asked By</span><span class="ft-rv" data-nocase>${frqE(r.ask.by)}</span></div>
    ${r.ask.okAt ? `<div class="ft-row"><span class="ft-ri">${ftSvg("check", 20)}</span><span class="ft-rl">Approved By</span><span class="ft-rv" data-nocase>${frqE(r.ask.okBy)}</span></div>` : ""}
  </div>`;
  const bar = turn
    ? `<button type="button" class="ft-second" data-frq-open="back">Send Back</button><button type="button" class="ft-primary" data-frq-ok="${frqE(r.id)}">Approve</button>`
    : hold && r.ask.backAt && mine
      ? `<button type="button" class="ft-primary" data-frq-edit="${frqE(r.id)}">Edit</button>`
      : "";
  return { body: body, bar: bar };
}
function frqFormRfi(p) {
  const dup = frqSheetNo ? frqRfis().filter((r) => r.projectId === frqPid && frqRfiOpen(r) && String(r.sheet) === frqSheetNo) : [],
    me = frqMe();
  return `<textarea id="frq-q" class="frq-ta" rows="3" placeholder="What do you need to know">${frqE(frqQ)}</textarea>
    <div class="ft-card"><button type="button" class="ft-row" data-frq-open="sheet"><span class="ft-ri">${frqSvg("sheet", 20)}</span><span class="ft-rl">Sheet</span><span class="ft-rv" data-nocase>${frqE(frqSheetNo)}</span><span class="fg-rc">${ftSvg("chev", 16)}</span></button></div>
    ${dup.length ? `<div class="frq-dup"><div class="ft-h"><span>Asked Already</span></div><div class="ft-card fg-rows">${dup.map((r) => frqRowRfi(r, r.by === me.name)).join("")}</div></div>` : ""}
    <label class="fdoc-f"><span class="fdoc-l">Where</span><input type="text" id="frq-where" class="frq-in" maxlength="80" autocomplete="off" autocapitalize="sentences" placeholder="Room or wall" value="${frqE(frqWhere)}"></label>
    <label class="fdoc-f"><span class="fdoc-l">What We Suggest</span><textarea id="frq-sug" class="frq-ta sm" rows="2">${frqE(frqSug)}</textarea></label>
    <div class="fg-photos">${frqShots.map((s, i) => `<span class="fg-ph"><button type="button" class="ft-shot" data-frq-shot="${frqE(s)}" aria-label="Open Photo"><img src="${frqE(s)}" alt=""></button><button type="button" class="fg-px" data-frq-unshot="${i}" aria-label="Remove Photo">${ftSvg("x", 14, 2.2)}</button></span>`).join("")}<button type="button" class="fg-add" data-frq-cam>${ftSvg("photo", 22)}<span>Add Photo</span></button></div>
    <button type="button" class="fdoc-tell" role="switch" aria-checked="${frqStop}" data-frq-stop><span class="fdoc-tl">Work Is Stopped</span><span class="fdoc-sw${frqStop ? " on bad" : ""}" aria-hidden="true"><i></i></span></button>
    <div class="frq-due">${frqStop ? `<span data-n="${FRQ_STOP_HRS}">Answer within ${FRQ_STOP_HRS} hours</span>` : fgDueSay("rfi")}</div>`;
}
function frqFormRfq(p) {
  const has = frqSources().length > 0;
  return `<label class="fdoc-f"><span class="fdoc-l">What Is It For</span><input type="text" id="frq-for" class="frq-in" maxlength="100" autocomplete="off" autocapitalize="sentences" value="${frqE(frqFor)}"></label>
    <div class="frq-seg sm" role="radiogroup" aria-label="Kind">${[["mat", "Material"], ["sub", "Subcontractor"]].map(([k, t]) => `<button type="button" class="frq-sg${k === frqKind ? " on" : ""}" role="radio" aria-checked="${k === frqKind}" data-frq-kind="${k}"><span>${t}</span></button>`).join("")}</div>
    <div class="ft-h"><span>Lines</span>${frqLines.length ? `<span data-nocase>${frqLines.length}</span>` : ""}</div>
    ${frqLines.length ? `<div class="ft-card frq-lines" data-frq-lines>${frqLines.map((l, i) => `<button type="button" class="frq-line" data-frq-line="${i}">${frqLineSay(l)}<span class="fg-rc">${ftSvg("chev", 16)}</span></button>`).join("")}</div>` : ""}
    <div class="frq-adds">${has ? `<button type="button" class="fg-add" data-frq-open="joblines">${ftSvg("job", 20)}<span>From the Job</span></button>` : ""}<button type="button" class="fg-add" data-frq-open="line">${ftSvg("plus", 20)}<span>Add Line</span></button></div>
    <label class="fdoc-f"><span class="fdoc-l">Needed on Site</span><input type="date" id="frq-need" class="frq-in" min="${frqE(today())}" value="${frqE(frqNeed)}"></label>
    <label class="fdoc-f"><span class="fdoc-l">Note</span><textarea id="frq-note" class="frq-ta sm" rows="2">${frqE(frqNote)}</textarea></label>
    <div class="fg-photos">${frqPhotos.map((s, i) => `<span class="fg-ph"><button type="button" class="ft-shot" data-frq-shot="${frqE(s)}" aria-label="Open Photo"><img src="${frqE(s)}" alt=""></button><button type="button" class="fg-px" data-frq-unshot="${i}" aria-label="Remove Photo">${ftSvg("x", 14, 2.2)}</button></span>`).join("")}<button type="button" class="fg-add" data-frq-cam>${ftSvg("photo", 22)}<span>Add Photo</span></button></div>`;
}
function frqKeep() {
  const g = (id) => document.getElementById(id);
  g("frq-q") && (frqQ = g("frq-q").value);
  g("frq-where") && (frqWhere = g("frq-where").value);
  g("frq-sug") && (frqSug = g("frq-sug").value);
  g("frq-for") && (frqFor = g("frq-for").value);
  g("frq-need") && (frqNeed = g("frq-need").value);
  g("frq-note") && (frqNote = g("frq-note").value);
}
function frqDraw() {
  const el = document.getElementById("frq-page"),
    me = frqMe();
  if (!el) return;
  if (!frqOn || !me.id || me.id !== frqUid || !("function" == typeof faOn && faOn())) return frqClose();
  const was = el.querySelector(".ft-body");
  was && (frqScroll = was.scrollTop);
  frqFresh ? (frqFresh = !1) : frqKeep();
  let body = "",
    bar = "";
  const kind = frqAt.slice(0, 3),
    at = frqAt ? ("rfi" === kind ? frqRaise(frqAt.slice(4)) : frqRfq(frqAt.slice(4))) : null;
  if (frqAt && (!at || ("rfq" === kind && !at.ask))) frqAt = "";
  if (frqAt) {
    const D = "rfi" === kind ? frqRfiDetail(at) : frqRfqDetail(at);
    (body = D.body), (bar = D.bar);
  } else {
    const p = frqJob(),
      pm = frqPm(p),
      co = frqCoord(),
      mineI = frqRfiMine(me),
      mineQ = frqRfqMine(me),
      forI = frqRfiForMe(me).filter((r) => r.by !== me.name),
      forQ = frqRfqForMe(me).filter((r) => r.ask.uid !== me.id),
      ans = mineI.filter((r) => "answered" === r.status).sort((a, b) => String(b.answeredAt || "").localeCompare(String(a.answeredAt || ""))),
      back = mineQ.filter((r) => frqHold(r) && r.ask.backAt && r.id !== frqEdit),
      waitI = mineI.filter(frqRfiOpen).sort((a, b) => (frqRfiLate(b) ? 1 : 0) - (frqRfiLate(a) ? 1 : 0) || String(b.at).localeCompare(String(a.at))),
      waitQ = mineQ.filter((r) => !frqRfqDone(r) && !(frqHold(r) && r.ask.backAt)),
      closed = mineI.filter((r) => "closed" === r.status).length + mineQ.filter(frqRfqDone).length,
      toName = "rfq" === frqMode && frqBoss(me) ? (co ? frqFirst(co.name) : "") : frqFirst((("rfi" === frqMode ? fPerson("pm") : pm) || {}).name || "");
    body = `${forI.length + forQ.length ? `<div class="ft-h"><span>Waiting on You</span><span data-nocase>${forI.length + forQ.length}</span></div><div class="ft-card fg-rows" data-frq-foryou>${forI.map((r) => frqRowRfi(r, !1)).join("")}${forQ.map((r) => frqRowRfq(r, !1)).join("")}</div>` : ""}
    ${ans.map((r) => `<div class="fg-acard frq-acard"><button type="button" class="fg-aq" data-frq-row="rfi:${frqE(r.id)}"><span class="fg-rt" data-nocase>${frqE(r.title)}</span><span class="fg-rs"><span data-nocase>${frqE(frqJobName(frqJobOf(r.projectId)))}</span></span></button>${frqAnswerHtml(r)}<button type="button" class="ft-second frq-got" data-frq-gotit="${frqE(r.id)}">Got It</button></div>`).join("")}
    ${back.map((r) => `<div class="fg-acard frq-acard"><button type="button" class="fg-aq" data-frq-row="rfq:${frqE(r.id)}"><span class="fg-rt" data-nocase>${frqE(r.title)}</span><span class="fg-rs"><span data-nocase>${frqE(frqJobName(frqJobOf(r.projectId)))}</span></span></button><div class="fg-ans"><div class="fg-ah"><span data-nocase>${frqE(frqFirst(r.ask.backBy || r.ask.pm))}</span> <span>sent it back</span></div><div class="fg-aa" data-nocase>${frqE(r.ask.backNote)}</div></div><button type="button" class="ft-second frq-got" data-frq-edit="${frqE(r.id)}">Edit</button></div>`).join("")}
    <button type="button" class="fg-job" data-frq-open="job"${frqJobs().length > 1 && !frqEdit ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${frqE(frqJobName(p))}</span>${frqJobs().length > 1 && !frqEdit ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
    <div class="frq-seg" role="tablist">${[["rfi", "RFI", "Question"], ["rfq", "RFQ", "Price"]].map(([k, a, t]) => `<button type="button" class="frq-sg${k === frqMode ? " on" : ""}" role="tab" aria-selected="${k === frqMode}" data-frq-mode="${k}"${frqEdit && k !== frqMode ? " disabled" : ""}><b data-nocase>${a}</b><span class="frq-dot" aria-hidden="true">·</span><span>${t}</span></button>`).join("")}</div>
    ${"rfq" === frqMode ? frqFormRfq(p) : frqFormRfi(p)}
    ${waitI.length + waitQ.length ? `<div class="ft-h"><span>Waiting</span><span data-nocase>${waitI.length + waitQ.length}</span></div><div class="ft-card fg-rows" data-frq-mine>${waitI.map((r) => frqRowRfi(r, !0)).join("")}${waitQ.map((r) => frqRowRfq(r, !0)).join("")}</div>` : ""}
    ${closed ? `<button type="button" class="ft-histrow" data-frq-open="closed">${ftSvg("check", 20)}<span class="ft-rl">Closed</span><span class="ft-hn" data-nocase>${closed}</span><span class="ft-rc">${ftSvg("chev", 16)}</span></button>` : ""}`;
    bar = `<button type="button" class="ft-primary" data-frq-send>${toName ? `<span data-x="${frqE(toName)}">Send to ${frqE(toName)}</span>` : "<span>Send</span>"}</button>`;
  }
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-frq-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt" data-nocase>RFI / RFQ</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
${bar ? `<div class="ft-bar">${bar}</div>` : ""}
${frqSheet ? `<div class="ft-scrim${"shot" === frqSheet ? " dark" : ""}" data-frq-scrim><div class="ft-sheet${"shot" === frqSheet ? " bare" : ""}" role="dialog">${frqSheetHtml()}</div></div>` : ""}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = frqScroll);
  el.querySelectorAll("textarea.frq-ta").forEach((t) => ftGrow(t));
  // the request's photos come from the photo stream
  el.querySelectorAll("img[data-frq-ph]").forEach((im) => {
    try {
      pstUrl(im.dataset.frqPh, "thumb")
        .then((u) => u && (im.src = u))
        .catch(() => {});
    } catch (e) {}
  });
}
// ---- taps -------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#frq-page")) return;
  let b;
  if (t.matches("[data-frq-scrim]") || t.closest("[data-frq-scrimx]")) return (frqSheet = ""), (frqPick = ""), (frqLineAt = -1), void frqDraw();
  if (t.closest("[data-frq-back]")) return void frqBack();
  if ((b = t.closest("[data-frq-open]"))) return (frqLineAt = -1), (frqSheet = b.dataset.frqOpen), void frqDraw();
  if ((b = t.closest("[data-frq-job]"))) return (frqPid = b.dataset.frqJob), (frqSheet = ""), (frqSheetNo = ""), (frqLines = frqLines.filter((l) => !l.src)), void frqDraw();
  if ((b = t.closest("[data-frq-mode]"))) return (frqMode = "rfq" === b.dataset.frqMode ? "rfq" : "rfi"), void frqDraw();
  if ((b = t.closest("[data-frq-sheet]"))) return (frqSheetNo = b.dataset.frqSheet || ""), (frqSheet = ""), void frqDraw();
  if (t.closest("[data-frq-stop]")) return (frqStop = !frqStop), void frqDraw();
  if ((b = t.closest("[data-frq-kind]"))) return (frqKind = "sub" === b.dataset.frqKind ? "sub" : "mat"), void frqDraw();
  if ((b = t.closest("[data-frq-src]"))) {
    const k = b.dataset.frqSrc,
      i = frqLines.findIndex((l) => l.src === k),
      s = frqSources().find((x) => x.key === k);
    i >= 0 ? frqLines.splice(i, 1) : s && frqLines.push({ src: s.key, item: s.item, qty: +s.qty || 1, unit: s.unit || "ea" });
    return void frqDraw();
  }
  if (t.closest("[data-frq-srcdone]")) return (frqSheet = ""), void frqDraw();
  if ((b = t.closest("[data-frq-line]"))) return (frqLineAt = +b.dataset.frqLine), (frqSheet = "line"), void frqDraw();
  if (t.closest("[data-frq-lineadd]")) {
    const item = String((document.getElementById("frq-item") || {}).value || "").trim(),
      qty = +String((document.getElementById("frq-qty") || {}).value || "").replace(",", "."),
      unit = String((document.getElementById("frq-unit") || {}).value || "").trim() || "ea";
    if (!item) return void ftSaid("Say what it is");
    if (!(qty > 0)) return void ftSaid("Say how many");
    const l = frqLineAt >= 0 ? frqLines[frqLineAt] : null;
    l ? ((l.src || (l.item = item)), (l.qty = qty), (l.unit = unit)) : frqLines.push({ src: "", item: item, qty: qty, unit: unit });
    return (frqSheet = ""), (frqLineAt = -1), void frqDraw();
  }
  if (t.closest("[data-frq-linedrop]")) return frqLineAt >= 0 && frqLines.splice(frqLineAt, 1), (frqSheet = ""), (frqLineAt = -1), void frqDraw();
  if ((b = t.closest("[data-frq-unshot]"))) return ("rfq" === frqMode ? frqPhotos : frqShots).splice(+b.dataset.frqUnshot, 1), void frqDraw();
  if ((b = t.closest("[data-frq-shot]"))) return (frqSheet = "shot"), (frqPick = b.dataset.frqShot), void frqDraw();
  if (t.closest("[data-frq-cam]"))
    return void mReadPhoto((url) => {
      const L = "rfq" === frqMode ? frqPhotos : frqShots;
      url && L.length < 6 && L.push(url);
      frqOn && frqDraw();
    }, "environment");
  if (t.closest("[data-frq-send]")) return void ("rfq" === frqMode ? frqSendRfq() : frqSendRfi());
  if ((b = t.closest("[data-frq-mco]"))) return void frqMco(b.dataset.frqMco);
  if ((b = t.closest("[data-frq-gotit]"))) return void frqGotIt(b.dataset.frqGotit);
  if ((b = t.closest("[data-frq-bump]"))) return fgBump(b.dataset.frqBump), void frqDraw();
  if ((b = t.closest("[data-frq-edit]"))) return void frqEditLoad(b.dataset.frqEdit);
  if ((b = t.closest("[data-frq-fwd]"))) return void frqFwd(b.dataset.frqFwd);
  if ((b = t.closest("[data-frq-ok]"))) return void frqOk(b.dataset.frqOk);
  if (t.closest("[data-frq-anssend]")) return void frqAnswer(frqAt.slice(4), (document.getElementById("frq-ans") || {}).value || "");
  if (t.closest("[data-frq-backsend]")) return void frqBackSend(frqAt.slice(4), (document.getElementById("frq-backnote") || {}).value || "");
  if ((b = t.closest("[data-frq-row]"))) return (frqAt = b.dataset.frqRow), (frqSheet = ""), (frqScroll = 0), void frqDraw();
  if (t.closest("[data-frq-call]") || t.closest("[data-frq-msg]")) {
    const r = frqRaise(frqAt.slice(4)),
      p = r && frqRfiWith(r);
    return void (p && (t.closest("[data-frq-call]") ? frqCall(p) : frqMessage(p)));
  }
});
document.addEventListener("input", (e) => {
  const t = e.target;
  if (!t || !t.closest || !t.closest("#frq-page")) return;
  frqKeep();
  t.matches && t.matches("textarea.frq-ta") && ftGrow(t);
});
function frqCss() {
  if (document.getElementById("frq-css")) return;
  const s = document.createElement("style");
  (s.id = "frq-css"), (s.textContent = FRQ_CSS), document.head.appendChild(s);
}
const FRQ_CSS = `
#frq-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#frq-page *{box-sizing:border-box}
.frq-seg{display:grid;grid-template-columns:1fr 1fr;gap:4px;background:var(--fa-tint);border-radius:14px;padding:4px}
.frq-sg{display:flex;align-items:center;justify-content:center;gap:6px;min-height:48px;border:0;border-radius:11px;background:none;color:var(--fa-ink2);font:inherit;font-size:16px;font-weight:600;padding:0 8px;cursor:pointer}
.frq-sg b{font-weight:700}
.frq-sg.on{background:var(--fa-card);color:var(--fa-ink);box-shadow:0 1px 2px rgba(0,0,0,.12)}
.frq-sg:disabled{opacity:.4}
.frq-seg.sm .frq-sg{min-height:44px;font-size:15px}
.frq-dot{color:var(--fa-ink3)}
#frq-page .frq-ta{width:100%;min-height:92px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;line-height:1.35;padding:12px 14px;resize:none;outline:none;overflow:hidden}
#frq-page .frq-ta.sm{min-height:64px}
#frq-page .frq-ta:focus,#frq-page .frq-in:focus{border-color:var(--fa-ink)}
#frq-page .frq-in{width:100%;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;padding:0 14px;outline:none;-webkit-appearance:none;appearance:none}
#frq-page .frq-in:disabled{opacity:1;color:var(--fa-ink2);background:var(--fa-tint)}
.frq-two{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.frq-two>*{min-width:0}
.frq-sbar{display:flex;gap:10px}
.frq-sbar .ft-second{flex:0 1 auto;padding:0 16px}
.frq-due{font-size:14px;color:var(--fa-ink2);padding:0 2px;margin-top:-6px}
.frq-adds{display:flex;flex-wrap:wrap;gap:8px}
.frq-lines{padding:0 14px}
.frq-line{display:flex;align-items:center;gap:12px;width:100%;min-height:52px;border:0;border-bottom:1px solid var(--fa-rule);border-radius:0;background:none;color:var(--fa-ink);font:inherit;font-size:16px;text-align:left;padding:10px 0}
button.frq-line{cursor:pointer}
.frq-line:last-child{border-bottom:0}
.frq-ln{flex:1;min-width:0;font-weight:600;line-height:1.3;overflow-wrap:anywhere}
.frq-lq{flex:none;color:var(--fa-ink2);font-weight:600;white-space:nowrap}
.frq-so{flex:1;min-width:0;line-height:1.3;overflow-wrap:anywhere;font-size:16px}
.frq-so b{font-weight:700}
.frq-none{padding:16px 2px;color:var(--fa-ink2)}
.frq-sq{font-size:16px;font-weight:600;line-height:1.3;color:var(--fa-ink2);overflow-wrap:anywhere}
.frq-dup{display:flex;flex-direction:column;gap:8px}
#frq-page .warn{color:var(--fa-warn,#A85F00);font-weight:600}
#frq-page .bad{color:var(--fa-bad,#B3261E);font-weight:700}
#frq-page .ok{color:var(--fa-ok,#1B6B3A);font-weight:700}
#frq-page .fdoc-sw.on.bad{background:var(--fa-bad,#B3261E)}
.frq-mco{display:flex}
#frq-page .frq-got{flex:none;width:100%;min-height:46px}
#frq-page .ft-bar .ft-second{display:inline-flex;align-items:center;justify-content:center;gap:6px}
#frq-page .ft-rv.bad{color:var(--fa-bad,#B3261E)}
#frq-page .fg-opt{min-height:52px;height:auto;padding:10px 2px}
#frq-page span.ft-shot{display:block}
`;
