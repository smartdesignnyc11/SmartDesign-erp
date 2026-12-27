/* The field app's Flag page (Alan, 12-18: "Flag also takes you to a random page that I have no idea what that page is
   for exactly").

   What the plus menu's Flag opened: the office's Raise page (material, dump run and problems on one page, a blue Say It
   over the bottom bar). This page replaces it inside the field app only; the office page stays on the platform ("For
   now, don't remove anything from the main platform").

   Design gate (BACKLOG 1.16): no new store, no new list. A flag is a field raise (DB.field.raises), sent through fSend,
   the record the office already answers (fAnswerRaise) and escalates. Photos are filed on the job by fSavePhotos, a
   drawing question opens the job's issue as the office dialog does. This file is a way in and a way to read.

   Designed from what its reader decides (docs/FIELD_APP.md, "The Flag page"):
   - the person with a problem: what kind (that sets who gets it and how fast), which job, the words, a photo, Send;
   - the same person later: was it answered, what were they told, who do they call, is it late.
   So, top to bottom: answers waiting for this person, the job, what it is, the words, a photo, one button; then what
   they are still waiting on, on every job. No money: the price a PM puts on an answer (coAmount) is never read here. */
let fgOn = !1,
  fgUid = "",
  fgPid = "",
  fgKind = "",
  fgText = "",
  fgShots = [],
  fgAt = "",
  fgSheet = "",
  fgPick = "",
  fgOrig = !1,
  fgScroll = 0;
const fgTrBusy = new Set(),
  fgTrTried = new Set();
// Safety first, then what stops work, then the rest: the Standard's order of decision
const FG_KINDS = [
  { k: "incident", t: "Safety", ic: "warn", ph: "What happened, and where", red: !0 },
  { k: "blocker", t: "Work Is Blocked", ic: "stop", ph: "What is holding the work, and what you need" },
  { k: "extra", t: "Hidden Condition", ic: "eye", ph: "What you found, and where" },
  { k: "noshow", t: "Sub No-Show", ic: "people", ph: "Who did not show" },
  { k: "delivery", t: "Delivery Problem", ic: "truck", ph: "What came wrong, short or damaged" },
  { k: "insp", t: "Inspection", ic: "insp", ph: "Which inspection, and what happened" },
  { k: "clientq", t: "Client Asked", ic: "chat", ph: "What the client asked" },
  { k: "rfi", t: "Drawing Question", ic: "sheet", ph: "The question, and the sheet if you know it" },
];
const FG_IC = {
  stop: '<circle cx="12" cy="12" r="8.500"/><path d="M6.200 6.200l11.600 11.600"/>',
  eye: '<path d="M2.500 12s3.500-6.500 9.500-6.500S21.500 12 21.500 12s-3.500 6.500-9.500 6.500S2.500 12 2.500 12z"/><circle cx="12" cy="12" r="2.800"/>',
  people: '<circle cx="9" cy="8.500" r="3"/><path d="M3 19.500c.800-3.400 3-5 6-5s5.200 1.600 6 5"/><path d="M16 5.800a3 3 0 0 1 0 5.400M18 14.800c1.600.700 2.600 2.200 3 4.700"/>',
  truck: '<path d="M2.500 6.500h11v10h-11zM13.500 10h4l3 3.500v3h-7"/><circle cx="7" cy="17.500" r="1.800"/><circle cx="17" cy="17.500" r="1.800"/>',
  insp: '<rect x="5" y="4.500" width="14" height="16" rx="2"/><path d="M9 3.500h6v3H9zM8.500 13l2.500 2.500 4.500-5"/>',
  sheet: '<path d="M6 3.500h8l4 4v13H6z"/><path d="M14 3.500v4h4M9 13h6M9 16.500h4"/>',
};
const fgSvg = (k, n, w) => (FG_IC[k] ? `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FG_IC[k]}</svg>` : ftSvg(k, n, w));
const fgE = (s) => esc(s == null ? "" : s);
const fgFirst = (n) => ("function" == typeof tkFirst ? tkFirst(n) : String(n || "").split(" ")[0]);
const fgMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const fgKindOf = (k) => FG_KINDS.find((x) => x.k === k) || null;
const fgJobs = () => {
  try {
    return faJobs(fgMe());
  } catch (e) {
    return [];
  }
};
const fgJob = () => (DB.projects || []).find((p) => p.id === fgPid) || null;
const fgJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
// this person's flags: the raises they sent, on any job (a phase report is the daily report's, not a flag)
function fgMine() {
  const me = fgMe();
  // a question made on the RFI page and an ask made on the Change Order page each have their own list
  const rfiPage = "function" == typeof frqMay && frqMay();
  return ((DB.field && DB.field.raises) || []).filter((r) => r && r.by === me.name && fgKindOf(r.type) && !(rfiPage && "rfi" === r.type) && !(r.coAsk && "function" == typeof fcoMay && fcoMay()) && !("function" == typeof fIsPhaseReport && fIsPhaseReport(r)));
}
const fgOpenOnes = (L) => L.filter((r) => "closed" !== r.status);
const fgLate = (r) => !["answered", "closed"].includes(r.status) && !!r.dueBy && r.dueBy < today();
// who a kind goes to, with real names: the person it is sent to, and who is copied (the PM is copied on everything,
// as fSend does)
// a drawing question from the field goes through the PM first (Alan, 12-16: "they should go through a PM first"); the
// office's own dialog sends it to the designer with the PM copied
const fgToKey = (k) => ("rfi" === k ? "pm" : (F_TYPES[k] || {}).to);
function fgRoute(k) {
  const t = F_TYPES[k] || {},
    key = fgToKey(k),
    to = fPerson(key),
    cc = "rfi" === k ? [] : [...(t.cc || [])];
  "pm" === key || cc.includes("pm") || cc.push("pm");
  return { to: to, toName: to ? fgFirst(to.name) : "", cc: cc.map((c) => fPerson(c)).filter(Boolean).map((p) => fgFirst(p.name)), hrs: t.hrs || 24 };
}
// when an answer is due, in words: hours for what is urgent, the day for the rest (a working day, as fSend sets it)
function fgDueSay(k) {
  const h = (F_TYPES[k] || {}).hrs || 24;
  if (h < 24) return 1 === h ? `<span>Answer within 1 hour</span>` : `<span data-n="${h}">Answer within ${h} hours</span>`;
  const d = new Date(appNowMs() + 36e5 * h),
    day = isWork(iso(d)) ? iso(d) : nextWork(iso(d));
  return `<span>Answer by</span> <span data-nocase>${fgE(fmt(day))}</span>`;
}
const fgWhen = (at) => ("function" == typeof ftWhen ? ftWhen(at) : String(at || "").slice(11, 16));
const FG_DECIS = { extra: "Go ahead as an extra", nocharge: "Do it, no charge", hold: "Hold. Do not go on", call: "Call me" };
// where a flag stands, for the person who sent it
function fgStateHtml(r) {
  const p = fPerson(r.to),
    n = p ? fgFirst(p.name) : "";
  if ("answered" === r.status) return `<span class="ok">Answered</span>`;
  if ("closed" === r.status) return `<span>Closed</span>`;
  const late = fgLate(r) ? `<span class="bad">Late</span>` : "";
  if (r.escalated) return `${late}<span class="warn">No answer yet</span>`;
  if ("seen" === r.status) return `${late}<span>Seen by</span> <span data-nocase>${fgE(n)}</span>`;
  return `${late}<span class="warn">Not seen yet</span>`;
}
// ---- the reader's language: what the other person wrote (the answer) goes through the chat's translator and is kept
// on the flag (r.tr[lang][the words as written]), as on a task
const fgLang = () => {
  try {
    return esLangOf(esUser());
  } catch (e) {
    return "en";
  }
};
function fgTx(r, text, by, U) {
  const s = String(text || "");
  let theirs = "en";
  try {
    theirs = esLangOf((by && tdyUserOf(by)) || null);
  } catch (e) {}
  if (!s.trim() || theirs === U.lang) return s;
  const got = ((r.tr || {})[U.lang] || {})[s];
  if (got) return (U.has = !0), fgOrig ? s : got;
  U.miss.includes(s) || U.miss.push(s);
  return s;
}
async function fgTranslate(id, texts, to, quiet) {
  const f = "function" == typeof esTranslator ? esTranslator() : null,
    es = "es" === to,
    L = texts.slice(0, 12);
  if (!f) return quiet || toast(es ? "Para traducir hace falta la app de la empresa en línea" : "Translating needs the firm's app online (the AI door)"), !1;
  if (fgTrBusy.has(id) || !L.length) return !1;
  fgTrBusy.add(id);
  L.forEach((t) => fgTrTried.add(`${id}|${to}|${t}`));
  try {
    const outs = await Promise.all(L.map((t) => f(t, to))),
      r = (DB.field.raises || []).find((x) => x.id === id);
    if (r) {
      const M = ((r.tr = r.tr || {})[to] = r.tr[to] || {});
      L.forEach((t, i) => outs[i] && String(outs[i]).trim() && (M[t] = String(outs[i]).trim()));
      save();
    }
    return !0;
  } catch (e) {
    quiet || toast((es ? "No se pudo traducir: " : "Could not translate: ") + String(e.message || e).slice(0, 80));
    return !1;
  } finally {
    fgTrBusy.delete(id);
    fgOn && fgDraw();
  }
}
// the job the person is looking at when they press the plus: the job's chat, or the job's page
function fgHere() {
  try {
    if ("chat" === faScr && "undefined" != typeof fcKey) return (/^job:(.+)$/.exec(fcKey || "") || [])[1] || "";
    if ("project" === faScr && "undefined" != typeof fpPid) return fpPid || "";
  } catch (e) {}
  return "";
}
// ---- open, close ------------------------------------------------------------------------------------------------------
function fgOpen(o) {
  const O = o || {},
    me = fgMe(),
    jobs = fgJobs();
  if (!me.id) return null;
  try {
    "function" == typeof fInit && fInit();
  } catch (e) {}
  const r0 = O.id ? (DB.field.raises || []).find((x) => x.id === O.id) : null;
  (fgOn = !0), (fgUid = me.id), (fgAt = r0 ? r0.id : ""), (fgSheet = ""), (fgPick = ""), (fgOrig = !1), (fgScroll = 0);
  if (!r0) {
    // the job: the one named by where it was opened from, else the job last open if it is theirs, else their first
    const want = O.pid || fgHere() || (S && S.id) || "";
    fgPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === fgPid) ? fgPid : (jobs[0] || {}).id || "";
    O.kind && fgKindOf(O.kind) && (fgKind = O.kind);
    // opened with words or pictures from another page (the RFI page, the Camera page): they are on the form
    (O.text || O.shots) && ((fgText = String(O.text || "")), (fgShots = (O.shots || []).slice(0, 6)));
  }
  ftCss(), fgCss();
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("fg-page");
  el || ((el = document.createElement("div")), (el.id = "fg-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  fgDraw();
  return el;
}
function fgClose() {
  const el = document.getElementById("fg-page");
  el && el.remove();
  document.getElementById("ft-page") || document.body.classList.remove("ft-open");
  (fgOn = !1), (fgAt = ""), (fgSheet = "");
  // the page's own short line leaves with the page
  try {
    const tt = document.getElementById("toast");
    tt && tt.getAttribute("data-plain") && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  try {
    render();
  } catch (e) {}
}
function fgBack() {
  if (fgSheet) return (fgSheet = ""), (fgPick = ""), void fgDraw();
  if (fgAt) return (fgAt = ""), (fgOrig = !1), (fgScroll = 0), void fgDraw();
  fgClose();
}
// One short line, as on the task page, at the top of the screen. At the bottom it sat over the box the person has to
// type in and over the rows they tap: their tap only dismissed the line (the walk typed into nothing, twice).
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(fgOn && document.getElementById("fg-page") && (t.classList.add("toast-up"), !0)));
const fgSaid = (m) => ftSaid(m);
// ---- what the person can do ---------------------------------------------------------------------------------------------
function fgSend() {
  const K = fgKindOf(fgKind),
    p = fgJob(),
    ta = document.getElementById("fg-text"),
    text = String(ta ? ta.value : fgText).trim();
  if (!p) return fgSaid("Pick the job"), null;
  if (!K) return fgSaid("Pick what it is"), null;
  if (!text) return ta && ta.focus(), fgSaid("Say what happened"), null;
  // the first line is what the office reads in its list; anything under it is the note
  const lines = text.split(/\n+/).map((x) => x.trim()).filter(Boolean),
    title = lines[0],
    note = lines.slice(1).join(" "),
    shots = fgShots.slice();
  setCurrent(p.id);
  const r = fSend(Object.assign({ type: K.k, projectId: p.id, title: title, note: note, photos: shots }, "rfi" === K.k ? { to: "pm", cc: [] } : {}));
  try {
    shots.length && fSavePhotos(shots, `${K.t}: ${title}`, null);
    // a drawing question is also the job's open issue, as the office's own dialog makes it
    "rfi" === K.k &&
      (p.issues = p.issues || []).push({ id: uid("is"), title: title, type: "rfi", status: "open", owner: "Architect / designer", taskId: "", due: r.dueBy, notes: `${note} (raised from the field by ${r.by})`.trim(), commId: "", raiseId: r.id });
  } catch (e) {}
  save();
  const R = fgRoute(K.k);
  (fgKind = ""), (fgText = ""), (fgShots = []), (fgScroll = 0);
  ta && (ta.value = "");
  // fSend's own toast offers Open to an office page and holds itself up for six seconds: it comes down now
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  fgDraw();
  // the flag is on this page, under Waiting: one short line says where it went, with no Open over the page it opens
  fgSaid(`Sent to ${R.toName || "the office"}`);
  return r;
}
function fgGotIt(id) {
  const r = (DB.field.raises || []).find((x) => x.id === id);
  if (!r || "answered" !== r.status) return;
  (r.status = "closed"), (r.closedAt = fNow());
  if ("rfi" === r.type) {
    const p = (DB.projects || []).find((x) => x.id === r.projectId),
      is = p && (p.issues || []).find((i) => i.raiseId === r.id);
    is && (is.status = "closed");
  }
  try {
    log(`Field has it: ${r.title}`, "field", fWho());
  } catch (e) {}
  save(), (fgAt = ""), fgDraw(), fgSaid("Closed");
}
// still waiting: the owner is copied, as the office's own button does
function fgBump(id) {
  const r = (DB.field.raises || []).find((x) => x.id === id);
  if (!r || ["answered", "closed"].includes(r.status)) return;
  (r.bumps = (r.bumps || 0) + 1), (r.bumpedAt = fNow()), (r.status = "sent"), (r.escalated = !0), (r.cc = r.cc || []), r.cc.includes("owner") || "owner" === r.to || r.cc.push("owner");
  try {
    log(`Bumped: ${r.title} — still waiting`, "field", fWho());
  } catch (e) {}
  save(), fgDraw();
  const o = fPerson("owner");
  fgSaid(o && "owner" !== r.to ? `${fgFirst(o.name)} is copied now` : "Sent again");
}
// talked to them: what was said on the phone is kept on the flag, so the office sees the call happened
function fgTalked(id, note) {
  const r = (DB.field.raises || []).find((x) => x.id === id);
  if (!r) return;
  if (!String(note || "").trim()) return fgSaid("Say what they told you");
  (r.calls = r.calls || []).push({ at: fNow(), by: fWho(), note: String(note).trim() });
  try {
    const who = fPerson(r.to);
    log(`Called ${who ? who.name : r.to} about: ${r.title} — ${String(note).trim()}`, "field", fWho());
  } catch (e) {}
  save(), (fgSheet = ""), fgDraw(), fgSaid("Saved");
}
function fgCall(p) {
  const ph = String((p && p.phone) || "").replace(/[^\d+]/g, "");
  if (ph) return void ftDial(ph);
  fgMessage(p, !0);
}
function fgMessage(p, noPhone) {
  const T = p && p.id && "function" == typeof msgDirectWith ? msgDirectWith(p.id, !0) : null,
    k = T && (T.key || T.id);
  if (!k) return void toast("That chat cannot be opened here");
  save(), fgClose(), faOpenChat(k, p.name);
  noPhone && toast(`No phone number is on file for ${fgFirst(p.name)}. This is your chat`);
}
// ---- drawing ------------------------------------------------------------------------------------------------------------
function fgRowHtml(r) {
  const K = fgKindOf(r.type),
    p = (DB.projects || []).find((x) => x.id === r.projectId);
  return `<button type="button" class="fg-row" data-fg-flag="${fgE(r.id)}"><span class="fg-ri${K.red ? " red" : ""}">${fgSvg(K.ic, 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${fgE(r.title)}</span><span class="fg-rs"><span>${K.t}</span><span data-nocase>${fgE(fgJobName(p))}</span></span><span class="fg-rs st">${fgStateHtml(r)}</span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`;
}
function fgAnswerHtml(r, U, big) {
  const dec = FG_DECIS[r.decision] || "",
    a = fgTx(r, r.answer || "", r.answeredBy || "", U);
  return `<div class="fg-ans${big ? " big" : ""}"><div class="fg-ah"><span data-nocase>${fgE(fgFirst(r.answeredBy || ""))}</span> <span>answered</span>${r.answeredAt ? ` <span class="fg-at" data-nocase>${fgE(fgWhen(r.answeredAt))}</span>` : ""}</div>${dec ? `<div class="fg-ad"><span>${dec}</span></div>` : ""}${a ? `<div class="fg-aa" data-nocase>${fgE(a)}</div>` : ""}</div>`;
}
function fgTrBtn(r, U) {
  const es = "es" === U.lang;
  if (U.has) return `<button type="button" class="ft-trb" data-fg-orig data-nocase>${fgOrig ? (es ? "Ver Traducción" : "See Translation") : es ? "Traducido · Ver Original" : "Translated · See Original"}</button>`;
  if (U.miss.length) return `<button type="button" class="ft-trb" data-fg-translate="${fgE(r.id)}" data-nocase${fgTrBusy.has(r.id) ? " disabled" : ""}>${fgTrBusy.has(r.id) ? (es ? "Traduciendo" : "Translating") : es ? "Traducir" : "Translate"}</button>`;
  return "";
}
function fgSheetHtml() {
  const head = (t) => `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">${t}</div>`;
  if ("job" === fgSheet)
    return `${head("Job")}<div class="fg-list">${fgJobs()
      .map((p) => `<button type="button" class="fg-opt${p.id === fgPid ? " on" : ""}" data-fg-job="${fgE(p.id)}"><span data-nocase>${fgE(fgJobName(p))}</span>${p.id === fgPid ? ftSvg("check", 20) : ""}</button>`)
      .join("")}</div>`;
  if ("talk" === fgSheet) {
    const r = (DB.field.raises || []).find((x) => x.id === fgAt),
      p = r && fPerson(r.to);
    return `${head(`<span>Talked to</span> <span data-nocase>${fgE(p ? fgFirst(p.name) : "")}</span>`)}<textarea id="fg-talk" class="fg-ta" rows="3" placeholder="What they told you"></textarea><button type="button" class="ft-primary" data-fg-talkset>Save</button>`;
  }
  if ("shot" === fgSheet) return `<img class="fg-big" ${shotImg(fgPick, "full")} alt=""><button type="button" class="ft-second" data-fg-scrimx>Close</button>`;
  if ("closed" === fgSheet)
    return `${head("Closed")}<div class="fg-list">${fgMine()
      .filter((r) => "closed" === r.status)
      .sort((a, b) => String(b.closedAt || b.at).localeCompare(String(a.closedAt || a.at)))
      .slice(0, 12)
      .map(fgRowHtml)
      .join("")}</div>`;
  return "";
}
function fgDetailHtml(r, U) {
  const K = fgKindOf(r.type),
    p = (DB.projects || []).find((x) => x.id === r.projectId),
    to = fPerson(r.to),
    open = !["answered", "closed"].includes(r.status),
    cc = (r.cc || []).map((c) => fPerson(c)).filter(Boolean).map((x) => fgFirst(x.name)),
    calls = (r.calls || []).filter((c) => c && c.note);
  const body = `<div class="fg-pills"><span class="fg-pill${K.red ? " red" : ""}">${fgSvg(K.ic, 16)}<span>${K.t}</span></span><span class="fg-pst">${fgStateHtml(r)}</span></div>
  <div class="fg-title" data-nocase>${fgE(r.title)}</div>
  <div class="ft-where">${ftSvg("pin", 18)}<span class="ft-bit" data-nocase>${fgE(fgJobName(p))}</span></div>
  ${"answered" === r.status || ("closed" === r.status && (r.answer || r.decision)) ? fgAnswerHtml(r, U, !0) + fgTrBtn(r, U) : ""}
  ${r.note ? `<div class="ft-say mine" data-nocase>${fgE(r.note)}</div>` : ""}
  ${(r.photos || []).length ? `<div class="ft-shots">${r.photos.map((s) => `<button type="button" class="ft-shot" data-fg-shot="${fgE(s)}" aria-label="Open Photo"><img ${shotImg(s)} alt=""></button>`).join("")}</div>` : ""}
  ${to ? `<div class="ft-who2"><div class="ft-w2t"><span class="ft-w2l">${open ? "With" : "Answered By"}</span><span class="ft-w2n" data-nocase>${fgE(fgFirst(open ? to.name : r.answeredBy || to.name))}</span>${cc.length && open ? `<span class="ft-w2s"><span data-nocase>${fgE(cc.join(", "))}</span> <span>copied</span></span>` : ""}</div><div class="ft-w2b"><button type="button" class="ft-pillb" data-fg-call>${ftSvg("phone", 18)}<span>Call</span></button><button type="button" class="ft-pillb" data-fg-msg>${ftSvg("chat", 18)}<span>Message</span></button></div></div>` : ""}
  <div class="ft-card">
    <div class="ft-row"><span class="ft-ri">${ftSvg("send", 20)}</span><span class="ft-rl">Sent</span><span class="ft-rv" data-nocase>${fgE(`${fmt(String(r.at).slice(0, 10))}, ${fgWhen(r.at)}`)}</span></div>
    ${open ? `<div class="ft-row"><span class="ft-ri">${ftSvg("clock", 20)}</span><span class="ft-rl">Answer Due</span><span class="ft-rv${fgLate(r) ? " bad" : ""}" data-nocase>${fgE(fmt(r.dueBy))}</span></div>` : ""}
  </div>
  ${calls.length ? `<div class="ft-h"><span>Calls</span></div><div class="fg-calls">${calls.map((c) => `<div class="fg-call"><span class="fg-cw" data-nocase>${fgE(fgWhen(c.at))}</span><span data-nocase>${fgE(c.note)}</span></div>`).join("")}</div>` : ""}`;
  const bar =
    "answered" === r.status
      ? `<button type="button" class="ft-primary" data-fg-gotit="${fgE(r.id)}">Got It</button>`
      : open
        ? `<button type="button" class="ft-second" data-fg-open="talk">Talked to Them</button><button type="button" class="ft-primary" data-fg-bump="${fgE(r.id)}">Still Waiting</button>`
        : "";
  return { body: body, bar: bar };
}
function fgDraw() {
  const el = document.getElementById("fg-page"),
    me = fgMe();
  if (!el) return;
  if (!fgOn || !me.id || me.id !== fgUid || !("function" == typeof faOn && faOn())) return fgClose();
  const was = el.querySelector(".ft-body"),
    U = { lang: fgLang(), has: !1, miss: [] };
  was && (fgScroll = was.scrollTop);
  const ta0 = document.getElementById("fg-text");
  ta0 && (fgText = ta0.value);
  let body = "",
    bar = "",
    title = "Flag";
  const at = fgAt ? (DB.field.raises || []).find((x) => x.id === fgAt) : null;
  if (fgAt && !at) fgAt = "";
  if (at) {
    const D = fgDetailHtml(at, U);
    (body = D.body), (bar = D.bar);
  } else {
    const mine = fgMine(),
      ans = mine.filter((r) => "answered" === r.status).sort((a, b) => String(b.answeredAt || "").localeCompare(String(a.answeredAt || ""))),
      wait = fgOpenOnes(mine)
        .filter((r) => "answered" !== r.status)
        .sort((a, b) => (fgLate(b) ? 1 : 0) - (fgLate(a) ? 1 : 0) || String(b.at).localeCompare(String(a.at))),
      closed = mine.filter((r) => "closed" === r.status).length,
      p = fgJob(),
      K = fgKindOf(fgKind),
      R = K ? fgRoute(K.k) : null;
    body = `${ans
      .map((r) => {
        const pj = (DB.projects || []).find((x) => x.id === r.projectId);
        return `<div class="fg-acard"><button type="button" class="fg-aq" data-fg-flag="${fgE(r.id)}"><span class="fg-rt" data-nocase>${fgE(r.title)}</span><span class="fg-rs"><span data-nocase>${fgE(fgJobName(pj))}</span></span></button>${fgAnswerHtml(r, U)}<button type="button" class="ft-second fg-got" data-fg-gotit="${fgE(r.id)}">Got It</button></div>`;
      })
      .join("")}
    <button type="button" class="fg-job" data-fg-open="job"${fgJobs().length > 1 ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fgE(fgJobName(p))}</span>${fgJobs().length > 1 ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
    <div class="fg-kinds" role="radiogroup" aria-label="What Is It">${FG_KINDS.map((k) => `<button type="button" class="fg-kind${k.k === fgKind ? " on" : ""}${k.red ? " red" : ""}" role="radio" aria-checked="${k.k === fgKind}" data-fg-kind="${k.k}">${fgSvg(k.ic, 22)}<span>${k.t}</span></button>`).join("")}</div>
    ${R ? `<div class="fg-goes"><span class="fg-g1"><span>Goes to</span> <b data-nocase>${fgE(R.toName)}</b>${R.cc.length ? `<span class="fg-cc"><span data-nocase>${fgE(R.cc.join(", "))}</span> <span>copied</span></span>` : ""}</span><span class="fg-g2">${fgDueSay(K.k)}</span></div>` : ""}
    <textarea id="fg-text" class="fg-ta" rows="3" placeholder="${K ? K.ph : "What happened"}">${fgE(fgText)}</textarea>
    <div class="fg-photos">${fgShots.map((s, i) => `<span class="fg-ph"><button type="button" class="ft-shot" data-fg-shot="${fgE(s)}" aria-label="Open Photo"><img src="${fgE(s)}" alt=""></button><button type="button" class="fg-px" data-fg-unshot="${i}" aria-label="Remove Photo">${ftSvg("x", 14, 2.2)}</button></span>`).join("")}<button type="button" class="fg-add" data-fg-cam>${ftSvg("photo", 22)}<span>Add Photo</span></button></div>
    ${wait.length ? `<div class="ft-h"><span>Waiting</span><span data-nocase>${wait.length}</span></div><div class="ft-card fg-rows">${wait.map(fgRowHtml).join("")}</div>` : ""}
    ${closed ? `<button type="button" class="ft-histrow" data-fg-open="closed">${ftSvg("check", 20)}<span class="ft-rl">Closed</span><span class="ft-hn" data-nocase>${closed}</span><span class="ft-rc">${ftSvg("chev", 16)}</span></button>` : ""}`;
    bar = `${K && K.red && R && R.to ? `<button type="button" class="ft-second" data-fg-callto="${fgE(K.k)}">${ftSvg("phone", 18)}<span>Call</span> <span data-nocase>${fgE(R.toName)}</span></button>` : ""}<button type="button" class="ft-primary${K ? "" : " idle"}" data-fg-send>${R && R.toName ? `<span data-x="${fgE(R.toName)}">Send to ${fgE(R.toName)}</span>` : "<span>Send Flag</span>"}</button>`;
  }
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-fg-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt">${title}</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
${bar ? `<div class="ft-bar">${bar}</div>` : ""}
${fgSheet ? `<div class="ft-scrim${"shot" === fgSheet ? " dark" : ""}" data-fg-scrim><div class="ft-sheet${"shot" === fgSheet ? " bare" : ""}" role="dialog">${fgSheetHtml()}</div></div>` : ""}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = fgScroll);
  const ta = document.getElementById("fg-text");
  ta && ftGrow(ta);
  // the answer in the reader's language: fetched once when there is a translator, else the button asks
  if ("function" == typeof esTranslator && esTranslator())
    (at ? [at] : fgMine().filter((r) => "answered" === r.status)).forEach((r) => {
      const U2 = { lang: U.lang, has: !1, miss: [] };
      fgTx(r, r.answer || "", r.answeredBy || "", U2);
      const need = U2.miss.filter((t) => !fgTrTried.has(`${r.id}|${U.lang}|${t}`));
      need.length && fgTranslate(r.id, need, U.lang, !0);
    });
}
// ---- taps ----------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fg-page")) return;
  let b;
  if (t.matches("[data-fg-scrim]")) return (fgSheet = ""), (fgPick = ""), void fgDraw();
  if (t.closest("[data-fg-scrimx]")) return (fgSheet = ""), (fgPick = ""), void fgDraw();
  if (t.closest("[data-fg-back]")) return void fgBack();
  if ((b = t.closest("[data-fg-open]"))) return (fgSheet = b.dataset.fgOpen), void fgDraw();
  if ((b = t.closest("[data-fg-job]"))) return (fgPid = b.dataset.fgJob), (fgSheet = ""), void fgDraw();
  if ((b = t.closest("[data-fg-kind]"))) {
    // a drawing question has its own page now (src/fieldrfi.js): one list for a question
    if ("rfi" === b.dataset.fgKind && "function" == typeof frqOpen && frqMay()) {
      const pid = fgPid,
        ta0 = document.getElementById("fg-text"),
        words = String(ta0 ? ta0.value : fgText).trim();
      return (fgText = ""), fgClose(), void frqOpen({ pid: pid, mode: "rfi", text: words });
    }
    fgKind = b.dataset.fgKind === fgKind ? "" : b.dataset.fgKind;
    fgDraw();
    const ta = document.getElementById("fg-text");
    return void (fgKind && ta && !ta.value && ta.focus({ preventScroll: !0 }));
  }
  if ((b = t.closest("[data-fg-unshot]"))) return fgShots.splice(+b.dataset.fgUnshot, 1), void fgDraw();
  if ((b = t.closest("[data-fg-shot]"))) return (fgSheet = "shot"), (fgPick = b.dataset.fgShot), void fgDraw();
  if (t.closest("[data-fg-cam]"))
    return void mReadPhoto((url) => {
      url && fgShots.length < 6 && fgShots.push(url);
      fgOn && fgDraw();
    }, "environment");
  if (t.closest("[data-fg-send]")) return void fgSend();
  if ((b = t.closest("[data-fg-callto]"))) return void fgCall(fgRoute(b.dataset.fgCallto).to);
  if ((b = t.closest("[data-fg-gotit]"))) return void fgGotIt(b.dataset.fgGotit);
  if ((b = t.closest("[data-fg-bump]"))) return void fgBump(b.dataset.fgBump);
  if (t.closest("[data-fg-talkset]")) return void fgTalked(fgAt, (document.getElementById("fg-talk") || {}).value || "");
  if ((b = t.closest("[data-fg-flag]"))) return (fgAt = b.dataset.fgFlag), (fgSheet = ""), (fgOrig = !1), (fgScroll = 0), void fgDraw();
  if (t.closest("[data-fg-orig]")) return (fgOrig = !fgOrig), void fgDraw();
  if ((b = t.closest("[data-fg-translate]"))) {
    const r = (DB.field.raises || []).find((x) => x.id === b.dataset.fgTranslate),
      U = { lang: fgLang(), has: !1, miss: [] };
    r && fgTx(r, r.answer || "", r.answeredBy || "", U);
    return void (r && fgTranslate(r.id, U.miss, U.lang).then(() => fgOn && fgDraw()));
  }
  if (t.closest("[data-fg-call]") || t.closest("[data-fg-msg]")) {
    const r = (DB.field.raises || []).find((x) => x.id === fgAt),
      p = r && fPerson(r.to);
    return void (p && (t.closest("[data-fg-call]") ? fgCall(p) : fgMessage(p)));
  }
});
document.addEventListener("input", (e) => {
  const t = e.target;
  t && "fg-text" === t.id && ((fgText = t.value), ftGrow(t));
});
function fgCss() {
  if (document.getElementById("fg-css")) return;
  const s = document.createElement("style");
  (s.id = "fg-css"), (s.textContent = FG_CSS), document.head.appendChild(s);
}
const FG_CSS = `
#fg-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#fg-page *{box-sizing:border-box}
.fg-tt{font-size:17px;font-weight:700}
.fg-job{display:flex;align-items:center;gap:10px;width:100%;min-height:52px;border:0;border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;font-weight:600;padding:0 14px;text-align:left;cursor:pointer}
.fg-job:disabled{opacity:1;cursor:default}
.fg-job>svg{flex:none;color:var(--fa-ink2)}
.fg-jn{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fg-rc{flex:none;display:flex;color:var(--fa-ink3)}
.fg-kinds{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.fg-kind{display:flex;align-items:center;gap:10px;min-height:56px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:15px;font-weight:600;line-height:1.2;padding:8px 12px;text-align:left;cursor:pointer}
.fg-kind>svg{flex:none;color:var(--fa-ink2)}
.fg-kind.red>svg{color:var(--fa-bad,#B3261E)}
.fg-kind.on{border-color:var(--fa-primary);background:var(--fa-primary);color:var(--fa-on-primary)}
.fg-kind.on>svg{color:inherit}
.fg-kind.red.on{border-color:var(--fa-bad,#B3261E);background:var(--fa-bad,#B3261E);color:#fff}
.fg-goes{display:flex;flex-direction:column;gap:2px;padding:0 2px;font-size:15px;color:var(--fa-ink2)}
.fg-g1{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 6px}
.fg-g1 b{color:var(--fa-ink);font-size:17px}
.fg-cc{display:inline-flex;gap:4px;font-size:14px}
.fg-cc::before{content:"\\00b7";margin-right:2px;color:var(--fa-ink3)}
.fg-g2{font-size:14px}
#fg-page .fg-ta{width:100%;min-height:92px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;line-height:1.35;padding:12px 14px;resize:none;outline:none;overflow:hidden}
#fg-page .fg-ta:focus{border-color:var(--fa-ink)}
.fg-photos{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch}
.fg-ph{position:relative;width:84px;height:84px}
.fg-ph .ft-shot{width:84px;height:84px;display:block}
.fg-px{position:absolute;top:-6px;right:-6px;width:26px;height:26px;border-radius:13px;border:2px solid var(--fa-ground);background:var(--fa-ink);color:var(--fa-ground);display:flex;align-items:center;justify-content:center;padding:0;cursor:pointer}
.fg-add{display:inline-flex;align-items:center;gap:8px;min-height:48px;border:1px dashed var(--fa-ink3);border-radius:14px;background:none;color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;padding:0 16px;cursor:pointer}
.fg-rows{padding:0 14px}
.fg-row{display:flex;align-items:center;gap:12px;width:100%;border:0;border-bottom:1px solid var(--fa-rule);border-radius:0;background:none;color:var(--fa-ink);font:inherit;text-align:left;padding:12px 0;cursor:pointer}
.fg-row:last-child{border-bottom:0}
.fg-ri{flex:none;width:36px;height:36px;border-radius:18px;background:var(--fa-tint);color:var(--fa-ink2);display:flex;align-items:center;justify-content:center}
.fg-ri.red{color:var(--fa-bad,#B3261E)}
.fg-rm{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.fg-rt{font-size:16px;font-weight:600;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.fg-rs{display:flex;flex-wrap:wrap;gap:0 6px;font-size:13px;color:var(--fa-ink3)}
.fg-rs>span+span::before{content:"\\00b7";margin-right:6px}
.fg-rs.st{font-size:14px;color:var(--fa-ink2);gap:0 8px}
.fg-rs.st>span+span::before{content:none}
#fg-page .warn{color:var(--fa-warn,#A85F00);font-weight:600}
#fg-page .bad{color:var(--fa-bad,#B3261E);font-weight:700}
#fg-page .ok{color:var(--fa-ok,#1B6B3A);font-weight:700}
.fg-acard{display:flex;flex-direction:column;gap:10px;background:var(--fa-card);border:1.500px solid var(--fa-ink);border-radius:14px;padding:12px 14px}
.fg-aq{display:flex;flex-direction:column;gap:2px;border:0;background:none;color:inherit;font:inherit;text-align:left;padding:0;cursor:pointer}
.fg-ans{display:flex;flex-direction:column;gap:4px;border-left:4px solid var(--fa-primary);padding:2px 0 2px 12px}
.fg-ans.big{background:var(--fa-card);border-radius:4px 14px 14px 4px;padding:12px 14px}
.fg-ah{font-size:14px;color:var(--fa-ink2)}
.fg-ad{font-size:19px;font-weight:700;line-height:1.25}
.fg-aa{font-size:16px;line-height:1.35;overflow-wrap:anywhere}
.fg-ans.big .fg-aa{font-size:17px}
#fg-page .fg-got{flex:none;width:100%;min-height:46px}
.fg-pills{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px}
.fg-pill{display:inline-flex;align-items:center;gap:6px;min-height:30px;border:1.500px solid var(--fa-ink2);border-radius:15px;padding:0 12px;font-size:14px;font-weight:700;color:var(--fa-ink2)}
.fg-pill.red{border-color:var(--fa-bad,#B3261E);color:var(--fa-bad,#B3261E)}
.fg-pst{display:flex;gap:8px;font-size:15px;color:var(--fa-ink2)}
.fg-title{font-size:22px;line-height:1.25;font-weight:700;letter-spacing:-.01em;overflow-wrap:anywhere}
.fg-calls{display:flex;flex-direction:column;gap:8px}
.fg-call{display:flex;gap:10px;background:var(--fa-card);border-radius:12px;padding:10px 12px;font-size:15px;line-height:1.35}
.fg-cw{flex:none;color:var(--fa-ink3);font-size:13px;padding-top:2px}
.fg-list{display:flex;flex-direction:column;overflow-y:auto;min-height:0}
.fg-opt{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:52px;border:0;border-bottom:1px solid var(--fa-rule);border-radius:0;background:none;color:var(--fa-ink);font:inherit;font-size:17px;text-align:left;padding:0 2px;cursor:pointer}
.fg-opt:last-child{border-bottom:0}
.fg-opt.on{font-weight:700}
.fg-big{max-width:100%;max-height:70vh;border-radius:12px;display:block;margin:0 auto}
#fg-page .ft-primary.idle{opacity:.55}
#fg-page .ft-bar .ft-second{display:inline-flex;align-items:center;justify-content:center;gap:6px}
#fg-page .ft-rv.bad{color:var(--fa-bad,#B3261E)}
`;
