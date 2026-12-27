/* The field app's Change Order page (Alan, 12-18: "let's add RFI/RFQ and change order").

   Design gate (BACKLOG 1.16): no new store, no new list.
   - An ask is the field raise the office already answers (DB.field.raises, type "extra" or "clientq", through fSend),
     marked as asked from this page (r.coAsk = { cause, hours }).
   - The PM's "go ahead as an extra" puts it on the desk's Needs a Change Order list through the rule that is already
     there (PRED.needsChangeOrder: an extra answered as an extra, or a raise with coWanted), and the desk's Write the
     Change Order drafts the client's document from it (flWriteCO, opsRaiseCO), with the photos as exhibits.
   - The change order itself is the client's document (client.changeOrders). This page reads its status, never its
     amount. Nothing is priced or sent to a client from here.

   Designed from what its reader decides (docs/FIELD_APP.md, "The Change Order page"):
   - the person on site: extra work showed up; tell the PM before building it; may I build it; did the client approve;
   - the foreman any morning: which changes on this job are approved to build;
   - the PM: what is claimed, why, the photo, the hours, is work waiting; go ahead, no charge, hold, call me. */
let fcoOn = !1,
  fcoUid = "",
  fcoPid = "",
  fcoAt = "",
  fcoSheet = "",
  fcoPick = "",
  fcoScroll = 0,
  fcoWhat = "",
  fcoWhy = "",
  fcoWhere = "",
  fcoHours = "",
  fcoShots = [],
  fcoStop = !1,
  fcoDec = "",
  // where the ask came from, when it was started from a recorded walkthrough's moment or an answered question
  fcoSrc = null,
  fcoFresh = !1;
const FCO_ROLES = ["owner", "pm", "coord", "billing", "controller", "foreman", "designer", "design_mgr"],
  FCO_WHY = [
    ["client", "Client Asked"],
    ["hidden", "Hidden Condition"],
    ["plans", "Plans Changed"],
  ],
  // the PM's answers follow the Standard (docs/STANDARD.md, Money): "No extra work without a signed change order before
  // the work starts. Emergency safety work is the only exception, documented the same day." So an extra waits for the
  // client's signature (Price It First) unless the PM names it safety work (Safety, Start Now).
  FCO_DECS = [
    ["wait", "Price It First"],
    ["now", "Safety, Start Now"],
    ["nocharge", "No Charge"],
    ["hold", "Hold"],
    ["call", "Call Me"],
  ],
  // the decision in the words the Flag page already uses for the field (an extra answered at the desk reads as the
  // desk wrote it)
  FCO_SAY = { extra: "Go ahead as an extra", nocharge: "Do it, no charge", hold: "Hold. Do not go on", call: "Call me" };
const FCO_IC = {
  co: '<path d="M6 3.500h8l4 4v13H6z"/><path d="M14 3.500v4h4M12 10.500v6M9 13.500h6"/>',
  stop: '<circle cx="12" cy="12" r="8.500"/><path d="M6.200 6.200l11.600 11.600"/>',
};
const fcoSvg = (k, n, w) => (FCO_IC[k] ? `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FCO_IC[k]}</svg>` : fgSvg(k, n, w));
const fcoE = (s) => esc(s == null ? "" : s);
const fcoFirst = (n) => ("function" == typeof tkFirst ? tkFirst(n) : String(n || "").split(" ")[0]);
const fcoMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const fcoMay = () => FCO_ROLES.includes(role());
const fcoBoss = (u) => ["owner", "pm"].includes((u || fcoMe()).role);
const fcoJobs = () => {
  try {
    return faJobs(fcoMe());
  } catch (e) {
    return [];
  }
};
const fcoJob = () => (DB.projects || []).find((p) => p.id === fcoPid) || null;
const fcoJobOf = (pid) => (DB.projects || []).find((p) => p.id === pid) || null;
const fcoJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
const fcoRaise = (id) => ((DB.field && DB.field.raises) || []).find((x) => x.id === id) || null;
const fcoWhen = (at) => ("function" == typeof ftWhen ? ftWhen(at) : String(at || "").slice(11, 16));
const fcoWhyOf = (r) => (FCO_WHY.find((w) => w[0] === ((r.coAsk || {}).cause || ("clientq" === r.type ? "client" : "hidden"))) || FCO_WHY[1])[1];
// ---- what is a change on a job ------------------------------------------------------------------------------------------
// an ask from this page, or a field finding the PM turned into an extra (from the Flag page or the desk)
const fcoIsChange = (r) => !!r && ["extra", "clientq"].includes(r.type) && !!(r.coAsk || r.coWanted || r.coId || ("extra" === r.type && "extra" === r.decision));
const fcoOpenAsk = (r) => !["answered", "closed"].includes(r.status);
const fcoLate = (r) => {
  if (!fcoOpenAsk(r)) return !1;
  try {
    return fWorkHours(r.at) > fAllowHours(r.stopped ? 4 : (F_TYPES[r.type] || {}).hrs || 24);
  } catch (e) {
    return !1;
  }
};
function fcoDocOf(r) {
  try {
    const x = r && r.coId && clCoOf(r.coId);
    return x && !["void", "superseded"].includes(x.d.status) ? x.d : null;
  } catch (e) {
    return null;
  }
}
const fcoApproved = (d) => !!d && !["draft", "sent", "rejected", ""].includes(d.status || "");
// how an extra may start: "signed" (after the client signs), "now" (safety work), or "" (answered at the desk)
const fcoStart = (r) => ("extra" === r.decision && r.coAsk && r.coAsk.start) || "";
// the PM's answer in the field's words
function fcoSayOf(r) {
  const st = fcoStart(r);
  if ("now" === st) return "Start now. Safety work";
  if ("signed" === st) return fcoApproved(fcoDocOf(r)) ? "The client signed. Go ahead" : "It is an extra. Do not start until the client signs";
  return FCO_SAY[r.decision] || "";
}
// where the client's document stands, in the field's words: never a figure
function fcoDocState(d) {
  const s = d ? d.status : "draft";
  if ("sent" === s) return `<span class="warn">With the Client</span>`;
  if ("rejected" === s) return `<span class="bad">Not Approved</span>`;
  if ("draft" === s || !s) return `<span>Being Priced</span>`;
  return `<span class="ok">Approved</span>`;
}
function fcoState(r) {
  const pm = fPerson(r.to) || fPerson("pm"),
    n = pm ? fcoFirst(pm.name) : "";
  if (fcoOpenAsk(r)) return `${r.stopped ? `<span class="bad">Stopped</span>` : ""}${fcoLate(r) ? `<span class="bad">Late</span>` : ""}<span data-x="${fcoE(n)}">Waiting on ${fcoE(n)}</span>`;
  const d = fcoDocOf(r),
    st = fcoStart(r),
    // may it be built: said in so many words on the row, since "Being Priced" alone does not say stop
    may = fcoApproved(d) ? "" : "now" === st ? `<span class="ok">Start Now</span>` : "signed" === st && !(d && "rejected" === d.status) ? `<span class="bad">Do Not Start</span>` : "";
  if (d) return may + fcoDocState(d);
  if ("hold" === r.decision) return `<span class="bad">Hold</span>`;
  if ("call" === r.decision) return `<span class="warn" data-x="${fcoE(fcoFirst(r.answeredBy || n))}">Call ${fcoE(fcoFirst(r.answeredBy || n))}</span>`;
  if ("nocharge" === r.decision) return `<span>No Charge</span>`;
  if ("extra" === r.decision || r.coWanted) return may + fcoDocState(null);
  return `<span>Answered</span>`;
}
// the job's changes: the asks, and the client's change orders nobody asked for from the field
function fcoLog(pid) {
  const p = fcoJobOf(pid),
    R = ((DB.field && DB.field.raises) || []).filter((r) => r.projectId === pid && fcoIsChange(r)).sort((a, b) => String(b.at).localeCompare(String(a.at)));
  let D = [];
  try {
    const c = p && clientOf(p);
    D = ((c && c.changeOrders) || []).filter((d) => d.projectId === pid && !["void", "superseded"].includes(d.status) && !R.some((r) => r.coId === d.id));
  } catch (e) {}
  return { asks: R, docs: D };
}
function fcoForMe(me) {
  return ((DB.field && DB.field.raises) || [])
    .filter((r) => r.coAsk && fcoOpenAsk(r) && r.by !== me.name && ((fPerson(r.to) || {}).id === me.id || ("owner" === me.role && (r.escalated || fcoLate(r)))))
    .sort((a, b) => (b.stopped ? 1 : 0) - (a.stopped ? 1 : 0) || String(a.at).localeCompare(String(b.at)));
}
// ---- what the person can do --------------------------------------------------------------------------------------------
function fcoSend() {
  const p = fcoJob(),
    me = fcoMe(),
    ta = document.getElementById("fco-what"),
    text = String(ta ? ta.value : fcoWhat).trim();
  if (!p) return ftSaid("Pick the job"), null;
  if (!text) return ta && ta.focus(), ftSaid("Say what changed"), null;
  if (!fcoWhy) return ftSaid("Say why it changed"), null;
  const lines = text.split(/\n+/).map((x) => x.trim()).filter(Boolean),
    title = lines[0],
    note = lines.slice(1).join(" "),
    shots = fcoShots.slice(),
    hours = Math.max(0, +String(fcoHours).replace(",", ".") || 0),
    pm = fPerson("pm"),
    src = fcoSrc;
  setCurrent(p.id);
  const r = fSend({ type: "client" === fcoWhy ? "clientq" : "extra", projectId: p.id, title: title, note: note, photos: shots, where: fcoWhere.trim(), stopped: fcoStop, coAsk: { cause: fcoWhy, hours: hours, uid: me.id } });
  try {
    shots.length && fSavePhotos(shots, `Extra work: ${title}`, null);
  } catch (e) {}
  if (src) {
    r.src = src;
    try {
      const m = (DB.meetings || []).find((x) => x.id === src.meeting),
        k = m && m.rec && (m.rec.marks || []).find((x) => x.id === src.mark);
      k && (k.co = r.id);
      const q = src.rfi && fcoRaise(src.rfi);
      q && (q.coRef = r.id);
    } catch (e) {}
  }
  // a PM's or the owner's own ask is an extra as it is made: it goes straight to the desk's list to be priced, and
  // waits for the client's signature like any other
  if (fcoBoss(me)) {
    r.coAsk.start = "signed";
    (r.status = "answered"), (r.decision = "extra"), (r.answer = ""), (r.answeredBy = me.name), (r.answeredAt = fNow()), "clientq" === r.type && (r.coWanted = !0);
  }
  save();
  (fcoWhat = ""), (fcoWhy = ""), (fcoWhere = ""), (fcoHours = ""), (fcoShots = []), (fcoStop = !1), (fcoSrc = null), (fcoScroll = 0), (fcoFresh = !0);
  fcoToastDown();
  fcoDraw();
  ftSaid(fcoBoss(me) ? "Saved" : `Sent to ${pm ? fcoFirst(pm.name) : "the PM"}`);
  return r;
}
// the PM's decision, written as the desk's own answer writes it (fAnswerRaise)
function fcoDecide(id, dec, words) {
  const r = fcoRaise(id),
    me = fcoMe(),
    a = String(words || "").trim();
  if (!r || !fcoOpenAsk(r)) return !1;
  if (!((fPerson(r.to) || {}).id === me.id || fcoBoss(me))) return ftSaid("This one is not yours to answer"), !1;
  if (!FCO_DECS.some((x) => x[0] === dec)) return ftSaid("Pick an answer"), !1;
  const extra = "wait" === dec || "now" === dec;
  (r.status = "answered"), (r.answer = a), (r.decision = extra ? "extra" : dec), (r.answeredBy = me.name), (r.answeredAt = fNow());
  extra && ((r.coAsk = r.coAsk || {}), (r.coAsk.start = "now" === dec ? "now" : "signed"));
  // an extra on a client's ask is wanted as a change order, as the desk's own tick sets it; no charge is not
  extra ? "clientq" === r.type && (r.coWanted = !0) : "nocharge" === dec && (r.coWanted = !1);
  try {
    log(`${F_TYPES[r.type].n} answered → ${r.by}: ${fcoSayOf(r)}. ${a}`, "field", me.name);
    // the Standard's one exception is on the record the day it is used
    "now" === dec && audit("field", r.id, "extra-started-as-safety", "", "", `${me.name}: ${r.title}. Started before a signed change order as safety work. ${a}`);
  } catch (e) {}
  save(), (fcoSheet = ""), (fcoDec = ""), (fcoAt = ""), (fcoScroll = 0), fcoDraw();
  ftSaid(`Answer sent to ${fcoFirst(r.by)}`);
  return !0;
}
function fcoGotIt(id) {
  fgGotIt(id);
  (fcoAt = ""), fcoDraw();
}
// ---- open, close ----------------------------------------------------------------------------------------------------------
function fcoOpen(o) {
  const O = o || {},
    me = fcoMe(),
    jobs = fcoJobs();
  if (!me.id || !fcoMay()) return null;
  try {
    "function" == typeof fInit && fInit();
  } catch (e) {}
  fcoUid && fcoUid !== me.id && ((fcoWhat = ""), (fcoWhy = ""), (fcoWhere = ""), (fcoHours = ""), (fcoShots = []), (fcoStop = !1), (fcoSrc = null));
  (fcoOn = !0), (fcoUid = me.id), (fcoAt = O.at || ""), (fcoSheet = ""), (fcoPick = ""), (fcoDec = ""), (fcoScroll = 0);
  const want = O.pid || ("function" == typeof fgHere ? fgHere() : "") || (S && S.id) || "";
  fcoPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === fcoPid) ? fcoPid : (jobs[0] || {}).id || "";
  // started from a walkthrough's moment, an answered question or the Camera page: its words, its pictures, the link back
  (O.text || O.shots) && ((fcoWhat = String(O.text || "")), (fcoWhy = O.why || ""), (fcoWhere = O.where || ""), (fcoHours = ""), (fcoStop = !1), (fcoShots = (O.shots || []).slice(0, 6)), (fcoSrc = O.src || null));
  fcoFresh = !0;
  ftCss(), fgCss(), "function" == typeof fdocCss && fdocCss(), "function" == typeof frqCss && frqCss(), fcoCss();
  fcoToastDown();
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("fco-page");
  el || ((el = document.createElement("div")), (el.id = "fco-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  fcoDraw();
  return el;
}
function fcoToastDown() {
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
}
function fcoClose() {
  const el = document.getElementById("fco-page");
  el && el.remove();
  document.querySelector("#ft-page,#fmeet-page,#frq-page") || document.body.classList.remove("ft-open");
  (fcoOn = !1), (fcoAt = ""), (fcoSheet = "");
  try {
    const tt = document.getElementById("toast");
    tt && tt.getAttribute("data-plain") && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  try {
    render();
  } catch (e) {}
  // back on the walkthrough or the question it was started from
  try {
    document.getElementById("fmeet-page") && "function" == typeof fmeetDraw && fmeetDraw();
    document.getElementById("frq-page") && "function" == typeof frqDraw && frqDraw();
  } catch (e) {}
}
function fcoBack() {
  if (fcoSheet) return (fcoSheet = ""), (fcoPick = ""), (fcoDec = ""), void fcoDraw();
  if (fcoAt) return (fcoAt = ""), (fcoScroll = 0), void fcoDraw();
  fcoClose();
}
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(fcoOn && document.getElementById("fco-page") && (t.classList.add("toast-up"), !0)));
// ---- drawing ----------------------------------------------------------------------------------------------------------------
function fcoRowHtml(r, mine) {
  const d = fcoDocOf(r);
  return `<button type="button" class="fg-row" data-fco-row="${fcoE(r.id)}"><span class="fg-ri${r.stopped && fcoOpenAsk(r) ? " red" : ""}">${fcoSvg("co", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${fcoE(r.title)}</span><span class="fg-rs">${d ? `<span data-nocase>${fcoE(d.number)}</span>` : ""}<span>${fcoWhyOf(r)}</span>${r.where ? `<span data-nocase>${fcoE(r.where)}</span>` : ""}</span><span class="fg-rs st">${mine ? fcoState(r) : `${r.stopped ? `<span class="bad">Stopped</span>` : ""}${fcoLate(r) ? `<span class="bad">Late</span>` : ""}<span>From</span> <span data-nocase>${fcoE(fcoFirst(r.by))}</span>`}</span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`;
}
// a change order the desk wrote with no ask from the field: the same rule, not started until the client has approved it
const fcoDocRowHtml = (d) =>
  `<div class="fg-row fco-doc"><span class="fg-ri">${fcoSvg("co", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${fcoE(d.title || d.number)}</span><span class="fg-rs"><span data-nocase>${fcoE(d.number)}</span></span><span class="fg-rs st">${["draft", "sent", ""].includes(d.status || "") ? `<span class="bad">Do Not Start</span>` : ""}${fcoDocState(d)}</span></span></div>`;
function fcoAnswerHtml(r, big) {
  const dec = fcoSayOf(r);
  return `<div class="fg-ans${big ? " big" : ""}"><div class="fg-ah"><span data-nocase>${fcoE(fcoFirst(r.answeredBy || ""))}</span> <span>answered</span>${r.answeredAt ? ` <span class="fg-at" data-nocase>${fcoE(fcoWhen(r.answeredAt))}</span>` : ""}</div>${dec ? `<div class="fg-ad"><span>${dec}</span></div>` : ""}${r.answer ? `<div class="fg-aa" data-nocase>${fcoE(r.answer)}</div>` : ""}</div>`;
}
function fcoSheetHtml() {
  const head = (t) => `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">${t}</div>`;
  if ("job" === fcoSheet)
    return `${head("Job")}<div class="fg-list">${fcoJobs()
      .map((p) => `<button type="button" class="fg-opt${p.id === fcoPid ? " on" : ""}" data-fco-job="${fcoE(p.id)}"><span data-nocase>${fcoE(fcoJobName(p))}</span>${p.id === fcoPid ? ftSvg("check", 20) : ""}</button>`)
      .join("")}</div>`;
  if ("decide" === fcoSheet) {
    const r = fcoRaise(fcoAt);
    return `${head("Answer")}<div class="frq-sq" data-nocase>${fcoE(r ? r.title : "")}</div><div class="fco-decs" role="radiogroup" aria-label="Answer">${FCO_DECS.map(([k, t]) => `<button type="button" class="fco-dec${k === fcoDec ? " on" : ""}" role="radio" aria-checked="${k === fcoDec}" data-fco-dec="${k}"><span>${t}</span>${k === fcoDec ? ftSvg("check", 20) : ""}</button>`).join("")}</div><textarea id="fco-say" class="frq-ta sm" rows="2" placeholder="Tell the field what to do"></textarea><button type="button" class="ft-primary" data-fco-decsend>Send Answer</button>`;
  }
  if ("shot" === fcoSheet) return `<img class="fg-big" ${shotImg(fcoPick, "full")} alt=""><button type="button" class="ft-second" data-fco-scrimx>Close</button>`;
  return "";
}
function fcoDetail(r) {
  const me = fcoMe(),
    p = fcoJobOf(r.projectId),
    to = fPerson(r.to),
    open = fcoOpenAsk(r),
    mine = r.by === me.name,
    turn = open && ((to || {}).id === me.id || fcoBoss(me)) && !mine,
    d = fcoDocOf(r),
    hours = +((r.coAsk || {}).hours || 0);
  if (turn && "sent" === r.status && (to || {}).id === me.id) (r.status = "seen"), (r.seenAt = fNow()), save();
  const body = `<div class="fg-pills"><span class="fg-pill">${fcoSvg("co", 16)}<span>Change Order</span></span>${r.stopped && open ? `<span class="fg-pill red">${fcoSvg("stop", 16)}<span>Work Is Stopped</span></span>` : ""}<span class="fg-pst" data-fco-state>${mine || !open ? fcoState(r).replace('<span class="bad">Stopped</span>', "") : `<span>From</span> <span data-nocase>${fcoE(fcoFirst(r.by))}</span>`}</span></div>
  <div class="fg-title" data-nocase>${fcoE(r.title)}</div>
  <div class="ft-where">${ftSvg("pin", 18)}<span class="ft-bit" data-nocase>${fcoE(fcoJobName(p))}</span></div>
  ${!open && (r.decision || r.answer) ? fcoAnswerHtml(r, !0) : ""}
  ${r.note ? `<div class="ft-say mine" data-nocase>${fcoE(r.note)}</div>` : ""}
  <div class="ft-card">
    <div class="ft-row"><span class="ft-ri">${ftSvg("flag", 20)}</span><span class="ft-rl">Why</span><span class="ft-rv">${fcoWhyOf(r)}</span></div>
    ${r.where ? `<div class="ft-row"><span class="ft-ri">${ftSvg("pin", 20)}</span><span class="ft-rl">Where</span><span class="ft-rv" data-nocase>${fcoE(r.where)}</span></div>` : ""}
    ${hours > 0 ? `<div class="ft-row"><span class="ft-ri">${ftSvg("clock", 20)}</span><span class="ft-rl">Hours It Adds</span><span class="ft-rv" data-nocase>${fcoE(String(hours))}</span></div>` : ""}
    ${d ? `<div class="ft-row"><span class="ft-ri">${fcoSvg("co", 20)}</span><span class="ft-rl">Change Order</span><span class="ft-rv" data-nocase>${fcoE(d.number)}</span></div>` : ""}
  </div>
  ${(r.photos || []).length ? `<div class="ft-shots">${r.photos.map((s) => `<button type="button" class="ft-shot" data-fco-shot="${fcoE(s)}" aria-label="Open Photo"><img ${shotImg(s)} alt=""></button>`).join("")}</div>` : ""}
  <div class="ft-card">
    <div class="ft-row"><span class="ft-ri">${ftSvg("person", 20)}</span><span class="ft-rl">Asked By</span><span class="ft-rv" data-nocase>${fcoE(r.by)}</span></div>
    <div class="ft-row"><span class="ft-ri">${ftSvg("send", 20)}</span><span class="ft-rl">Sent</span><span class="ft-rv" data-nocase>${fcoE(`${fmt(String(r.at).slice(0, 10))}, ${fcoWhen(r.at)}`)}</span></div>
  </div>`;
  const bar = "answered" === r.status && mine && !fcoBoss(me) ? `<button type="button" class="ft-primary" data-fco-gotit="${fcoE(r.id)}">Got It</button>` : turn ? `<button type="button" class="ft-primary" data-fco-open="decide">Answer</button>` : open && mine ? `<button type="button" class="ft-primary" data-fco-bump="${fcoE(r.id)}">Still Waiting</button>` : "";
  return { body: body, bar: bar };
}
function fcoKeep() {
  const g = (id) => document.getElementById(id);
  g("fco-what") && (fcoWhat = g("fco-what").value);
  g("fco-where") && (fcoWhere = g("fco-where").value);
  g("fco-hours") && (fcoHours = g("fco-hours").value);
}
function fcoDraw() {
  const el = document.getElementById("fco-page"),
    me = fcoMe();
  if (!el) return;
  if (!fcoOn || !me.id || me.id !== fcoUid || !("function" == typeof faOn && faOn())) return fcoClose();
  const was = el.querySelector(".ft-body");
  was && (fcoScroll = was.scrollTop);
  fcoFresh ? (fcoFresh = !1) : fcoKeep();
  let body = "",
    bar = "";
  const at = fcoAt ? fcoRaise(fcoAt) : null;
  if (fcoAt && !at) fcoAt = "";
  if (at) {
    const D = fcoDetail(at);
    (body = D.body), (bar = D.bar);
  } else {
    const p = fcoJob(),
      pm = fPerson("pm"),
      forMe = fcoForMe(me),
      L = fcoLog(fcoPid),
      ans = fcoBoss(me) ? [] : ((DB.field && DB.field.raises) || []).filter((r) => r.by === me.name && fcoIsChange(r) && "answered" === r.status).sort((a, b) => String(b.answeredAt || "").localeCompare(String(a.answeredAt || ""))),
      n = L.asks.length + L.docs.length;
    body = `${forMe.length ? `<div class="ft-h"><span>Waiting on You</span><span data-nocase>${forMe.length}</span></div><div class="ft-card fg-rows" data-fco-foryou>${forMe.map((r) => fcoRowHtml(r, !1)).join("")}</div>` : ""}
    ${ans.map((r) => `<div class="fg-acard fco-acard"><button type="button" class="fg-aq" data-fco-row="${fcoE(r.id)}"><span class="fg-rt" data-nocase>${fcoE(r.title)}</span><span class="fg-rs"><span data-nocase>${fcoE(fcoJobName(fcoJobOf(r.projectId)))}</span></span></button>${fcoAnswerHtml(r)}<button type="button" class="ft-second frq-got" data-fco-gotit="${fcoE(r.id)}">Got It</button></div>`).join("")}
    <button type="button" class="fg-job" data-fco-open="job"${fcoJobs().length > 1 ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fcoE(fcoJobName(p))}</span>${fcoJobs().length > 1 ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
    <label class="fdoc-f"><span class="fdoc-l">What Changed</span><textarea id="fco-what" class="frq-ta" rows="3" placeholder="The extra work, in your words">${fcoE(fcoWhat)}</textarea></label>
    <div class="fco-whys" role="radiogroup" aria-label="Why">${FCO_WHY.map(([k, t]) => `<button type="button" class="fco-why${k === fcoWhy ? " on" : ""}" role="radio" aria-checked="${k === fcoWhy}" data-fco-why="${k}"><span>${t}</span></button>`).join("")}</div>
    <label class="fdoc-f"><span class="fdoc-l">Where</span><input type="text" id="fco-where" class="frq-in" maxlength="80" autocomplete="off" autocapitalize="sentences" placeholder="Room or wall" value="${fcoE(fcoWhere)}"></label>
    <label class="fdoc-f"><span class="fdoc-l">Hours It Adds</span><input type="number" id="fco-hours" class="frq-in" inputmode="decimal" min="0" step="any" placeholder="Crew hours" value="${fcoE(fcoHours)}"></label>
    <div class="fg-photos">${fcoShots.map((s, i) => `<span class="fg-ph"><button type="button" class="ft-shot" data-fco-shot="${fcoE(s)}" aria-label="Open Photo"><img src="${fcoE(s)}" alt=""></button><button type="button" class="fg-px" data-fco-unshot="${i}" aria-label="Remove Photo">${ftSvg("x", 14, 2.2)}</button></span>`).join("")}<button type="button" class="fg-add" data-fco-cam>${ftSvg("photo", 22)}<span>Add Photo</span></button></div>
    <button type="button" class="fdoc-tell" role="switch" aria-checked="${fcoStop}" data-fco-stop><span class="fdoc-tl">Work Is Stopped</span><span class="fdoc-sw${fcoStop ? " on bad" : ""}" aria-hidden="true"><i></i></span></button>
    ${n ? `<div class="ft-h"><span>On This Job</span><span data-nocase>${n}</span></div><div class="ft-card fg-rows" data-fco-log>${L.asks.map((r) => fcoRowHtml(r, !0)).join("")}${L.docs.map(fcoDocRowHtml).join("")}</div>` : ""}`;
    bar = `<button type="button" class="ft-primary" data-fco-send>${fcoBoss(me) ? "<span>Save</span>" : pm ? `<span data-x="${fcoE(fcoFirst(pm.name))}">Send to ${fcoE(fcoFirst(pm.name))}</span>` : "<span>Send</span>"}</button>`;
  }
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-fco-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt">Change Order</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
${bar ? `<div class="ft-bar">${bar}</div>` : ""}
${fcoSheet ? `<div class="ft-scrim${"shot" === fcoSheet ? " dark" : ""}" data-fco-scrim><div class="ft-sheet${"shot" === fcoSheet ? " bare" : ""}" role="dialog">${fcoSheetHtml()}</div></div>` : ""}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = fcoScroll);
  el.querySelectorAll("textarea.frq-ta").forEach((t) => ftGrow(t));
}
// ---- taps -------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fco-page")) return;
  let b;
  if (t.matches("[data-fco-scrim]") || t.closest("[data-fco-scrimx]")) return (fcoSheet = ""), (fcoPick = ""), (fcoDec = ""), void fcoDraw();
  if (t.closest("[data-fco-back]")) return void fcoBack();
  if ((b = t.closest("[data-fco-open]"))) return (fcoSheet = b.dataset.fcoOpen), (fcoDec = ""), void fcoDraw();
  if ((b = t.closest("[data-fco-job]"))) return (fcoPid = b.dataset.fcoJob), (fcoSheet = ""), void fcoDraw();
  if ((b = t.closest("[data-fco-why]"))) return (fcoWhy = b.dataset.fcoWhy === fcoWhy ? "" : b.dataset.fcoWhy), void fcoDraw();
  if (t.closest("[data-fco-stop]")) return (fcoStop = !fcoStop), void fcoDraw();
  if ((b = t.closest("[data-fco-dec]"))) {
    // the words typed so far stay in the box while the choice changes
    const say = (document.getElementById("fco-say") || {}).value || "";
    fcoDec = b.dataset.fcoDec;
    fcoDraw();
    const ta = document.getElementById("fco-say");
    return void (ta && (ta.value = say));
  }
  if (t.closest("[data-fco-decsend]")) return void fcoDecide(fcoAt, fcoDec, (document.getElementById("fco-say") || {}).value || "");
  if ((b = t.closest("[data-fco-unshot]"))) return fcoShots.splice(+b.dataset.fcoUnshot, 1), void fcoDraw();
  if ((b = t.closest("[data-fco-shot]"))) return (fcoSheet = "shot"), (fcoPick = b.dataset.fcoShot), void fcoDraw();
  if (t.closest("[data-fco-cam]"))
    return void mReadPhoto((url) => {
      url && fcoShots.length < 6 && fcoShots.push(url);
      fcoOn && fcoDraw();
    }, "environment");
  if (t.closest("[data-fco-send]")) return void fcoSend();
  if ((b = t.closest("[data-fco-gotit]"))) return void fcoGotIt(b.dataset.fcoGotit);
  if ((b = t.closest("[data-fco-bump]"))) return fgBump(b.dataset.fcoBump), void fcoDraw();
  if ((b = t.closest("[data-fco-row]"))) return (fcoAt = b.dataset.fcoRow), (fcoSheet = ""), (fcoScroll = 0), void fcoDraw();
});
document.addEventListener("input", (e) => {
  const t = e.target;
  if (!t || !t.closest || !t.closest("#fco-page")) return;
  fcoKeep();
  t.matches && t.matches("textarea.frq-ta") && ftGrow(t);
});
function fcoCss() {
  if (document.getElementById("fco-css")) return;
  const s = document.createElement("style");
  (s.id = "fco-css"), (s.textContent = FCO_CSS), document.head.appendChild(s);
}
const FCO_CSS = `
#fco-page{position:fixed;inset:0;z-index:65;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#fco-page *{box-sizing:border-box}
.fco-whys{display:flex;flex-wrap:wrap;gap:8px}
.fco-why{display:inline-flex;align-items:center;min-height:46px;border:1px solid var(--fa-rule);border-radius:23px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:15px;font-weight:600;padding:0 16px;cursor:pointer}
.fco-why.on{border-color:var(--fa-primary);background:var(--fa-primary);color:var(--fa-on-primary)}
.fco-decs{display:flex;flex-direction:column}
.fco-dec{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:52px;border:0;border-bottom:1px solid var(--fa-rule);border-radius:0;background:none;color:var(--fa-ink);font:inherit;font-size:17px;text-align:left;padding:0 2px;cursor:pointer}
.fco-dec:last-child{border-bottom:0}
.fco-dec.on{font-weight:700}
div.fco-doc{cursor:default}
#fco-page .frq-ta{width:100%;min-height:92px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;line-height:1.35;padding:12px 14px;resize:none;outline:none;overflow:hidden}
#fco-page .frq-ta.sm{min-height:64px}
#fco-page .frq-ta:focus,#fco-page .frq-in:focus{border-color:var(--fa-ink)}
#fco-page .frq-in{width:100%;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;padding:0 14px;outline:none;-webkit-appearance:none;appearance:none}
#fco-page .warn{color:var(--fa-warn,#A85F00);font-weight:600}
#fco-page .bad{color:var(--fa-bad,#B3261E);font-weight:700}
#fco-page .ok{color:var(--fa-ok,#1B6B3A);font-weight:700}
#fco-page .fdoc-sw.on.bad{background:var(--fa-bad,#B3261E)}
#fco-page .frq-got{flex:none;width:100%;min-height:46px}
`;
