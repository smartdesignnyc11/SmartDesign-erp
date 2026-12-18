/* The field app's Delivery page (Alan, 12-18: "When you click the delivery page it takes you to the same place as when
   you click document. That page needs a lot of work").

   What the plus menu's Delivery opened: for a foreman, the office's Files page with the camera up for a ticket photo,
   which filed a picture and counted nothing; for crew and drivers, the office's Deliveries page. This page replaces
   both inside the field app only; the office pages stay on the platform.

   Design gate (BACKLOG 1.16): no new store, no new list. A delivery is an order (DB.pos) being received. The count, the
   claims and the receipt go through the office sheet's own rule, lifted out of the sheet for both to use
   (puReceiveSort, puReceiveWrite in src/purchasing.js). The ticket's photo goes to the job's photos tied to the order
   (pstAddFile, as the foreman's check-in does). A delivery with no order behind it goes to the coordinator as a field
   raise (fSend, type delivery), as fArrivedNoOrder does: nothing is received against nothing.

   Designed from what its reader decides (docs/FIELD_APP.md, "The Delivery page"):
   - the person at the door when the truck pulls up: is this ours, what should be on it, is it all here and good, where
     does it go;
   - the foreman in the morning: what is coming today;
   - anybody later: what was checked in today, and where it was put.
   No money: a line's price, a receipt's amount and a claim's value are never read here. */
let fdlOn = !1,
  fdlUid = "",
  fdlPid = "",
  fdlAt = "",
  fdlNew = !1,
  fdlRows = {},
  fdlShot = null,
  fdlWhere = "",
  fdlWhat = "",
  fdlErr = "",
  fdlSheet = "",
  fdlBusy = !1,
  fdlScroll = 0;
const FDL_CONDS = [
  ["good", "Good"],
  ["short", "Short"],
  ["damaged", "Damaged"],
  ["wrong", "Wrong"],
];
const fdlE = (s) => esc(s == null ? "" : s);
const fdlFirst = (n) => ("function" == typeof tkFirst ? tkFirst(n) : String(n || "").split(" ")[0]);
const fdlMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const fdlJobs = () => {
  try {
    return faJobs(fdlMe());
  } catch (e) {
    return [];
  }
};
const fdlJob = () => (DB.projects || []).find((p) => p.id === fdlPid) || null;
const fdlJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
const fdlNum = (n) => String(r2(+n || 0));
const fdlLeft = (l) => puReceiveLeft(l);
const fdlPo = () => (DB.pos || []).find((x) => x.id === fdlAt) || null;
const fdlOpenLines = (po) => (po.lines || []).filter((l) => fdlLeft(l) > 0);
// the job's orders with something still to come (a subcontract's progress is measured on its bill, never received):
// late first, then by the day they are expected
function fdlComing(p) {
  if (!p) return [];
  const td = today(),
    late = (po) => (po.expected && po.expected < td ? 0 : 1);
  return (DB.pos || [])
    .filter((po) => po.projectId === p.id && ["issued", "partial"].includes(po.status) && !("function" == typeof poIsSub && poIsSub(po)) && fdlOpenLines(po).length)
    .sort((a, b) => late(a) - late(b) || String(a.expected || "9999").localeCompare(String(b.expected || "9999")));
}
// the day an order is expected, in words
function fdlDayHtml(po) {
  const td = today(),
    d = po.expected || "";
  if (!d) return `<span>No day yet</span>`;
  if (d < td) return `<span class="bad">Late</span><span data-nocase>${fdlE(fpShort(d))}</span>`;
  if (d === td) return `<span class="ok">Today</span>`;
  if (d === iso(addDays(parse(td), 1))) return `<span>Tomorrow</span>`;
  return `<span data-nocase>${fdlE(fpShort(d))}</span>`;
}
const fdlItems = (L) => {
  const n = L.map((l) => l.item || l.desc || "").filter(Boolean);
  return n.slice(0, 2).join(", ") + (n.length > 2 ? ` +${n.length - 2}` : "");
};
// what was checked in on this job today: the receipts, newest first
function fdlToday(p) {
  if (!p) return [];
  const td = today();
  return (DB.pos || [])
    .filter((po) => po.projectId === p.id)
    .flatMap((po) => (po.receipts || []).filter((r) => r.date === td).map((r) => ({ po: po, r: r })))
    .reverse();
}
const fdlHere = () => ("function" == typeof fgHere ? fgHere() : "");
// the camera: outside the page, so a redraw does not drop it while it is open
function fdlInput() {
  if (document.getElementById("fdl-cam")) return;
  const i = document.createElement("input");
  (i.type = "file"), (i.id = "fdl-cam"), (i.accept = "image/*"), (i.hidden = !0), i.setAttribute("aria-hidden", "true"), (i.tabIndex = -1), i.setAttribute("capture", "environment");
  document.body.appendChild(i);
}
const fdlShotClear = () => {
  try {
    fdlShot && fdlShot.url && URL.revokeObjectURL(fdlShot.url);
  } catch (e) {}
  fdlShot = null;
};
const fdlFormClear = () => {
  fdlShotClear(), (fdlRows = {}), (fdlWhere = ""), (fdlWhat = ""), (fdlErr = ""), (fdlScroll = 0);
};
// ---- open, close ------------------------------------------------------------------------------------------------------
function fdlOpen(o) {
  const O = o || {},
    me = fdlMe(),
    jobs = fdlJobs();
  if (!me.id) return null;
  try {
    "function" == typeof fInit && fInit();
  } catch (e) {}
  (fdlOn = !0), (fdlUid = me.id), (fdlAt = ""), (fdlNew = !1), (fdlSheet = ""), (fdlBusy = !1);
  fdlFormClear();
  const want = O.pid || fdlHere() || (S && S.id) || "";
  fdlPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === fdlPid) ? fdlPid : (jobs[0] || {}).id || "";
  if (O.po) {
    const po = (DB.pos || []).find((x) => x.id === O.po);
    po && jobs.some((p) => p.id === po.projectId) && ((fdlPid = po.projectId), (fdlAt = po.id));
  }
  ftCss(), "function" == typeof fgCss && fgCss(), fdlCss(), fdlInput();
  fdlToastDown();
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("fdl-page");
  el || ((el = document.createElement("div")), (el.id = "fdl-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  fdlDraw();
  return el;
}
function fdlClose() {
  const el = document.getElementById("fdl-page");
  el && el.remove();
  document.getElementById("fdl-cam")?.remove();
  document.getElementById("ft-page") || document.getElementById("fg-page") || document.getElementById("fdoc-page") || document.body.classList.remove("ft-open");
  (fdlOn = !1), (fdlAt = ""), (fdlNew = !1), (fdlSheet = "");
  fdlFormClear();
  // the page's own short line leaves with the page
  document.getElementById("toast")?.getAttribute("data-plain") && fdlToastDown();
  try {
    render();
  } catch (e) {}
}
function fdlBack() {
  if (fdlSheet) return (fdlSheet = ""), void fdlDraw();
  if (fdlAt || fdlNew) return (fdlAt = ""), (fdlNew = !1), fdlFormClear(), void fdlDraw();
  fdlClose();
}
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(fdlOn && document.getElementById("fdl-page") && (t.classList.add("toast-up"), !0)));
const fdlSaid = (m) => ftSaid(m);
function fdlToastDown() {
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
}
// ---- the count ---------------------------------------------------------------------------------------------------------
const fdlRow = (id) => fdlRows[id] || (fdlRows[id] = { raw: "", k: "good", sh: !1, bad: "" });
// Good, Short, Damaged, Wrong on a line; Short goes with Damaged or Wrong (the office sheet's rule: 870 of 900 came and
// 30 of those were crushed)
function fdlCond(id, k) {
  const r = fdlRow(id),
    was = r.k;
  if ("good" === k) (r.k = "good"), (r.sh = !1);
  else if ("short" === k) ["damaged", "wrong"].includes(was) ? (r.sh = !r.sh) : ((r.k = "short" === was ? "good" : "short"), (r.sh = !1));
  else (r.sh = "short" === was || !!r.sh), (r.k = was === k ? (r.sh ? "short" : "good") : k), "short" === r.k && (r.sh = !1);
}
const fdlCondOn = (r, c) => c === r.k || ("short" === c && !!r.sh);
const fdlAsksBad = (l, r) => ["damaged", "wrong"].includes(r.k) || ("function" == typeof puLotLine && puLotLine(l) && "short" === r.k);
// the office's checks, said in a few words on a phone
const FDL_SAY = { uncounted: "Count this line", none: "Count what came", over: "More than is to come", pieces: "Say how many", noshort: "Nothing is short", howmany: "Say how many", badover: "More than came", nothing: "Count what came" };
function fdlCheckIn() {
  if (fdlBusy) return null;
  const po = fdlPo(),
    me = fdlMe();
  if (!po) return null;
  if (!fdlShot) return fdlSaid("Take the ticket's photo first"), null;
  const L = fdlOpenLines(po),
    rows = L.map((l) => {
      const r = fdlRow(l.id);
      return { l: l, k: r.k, sh: "short" === r.k || !!r.sh, raw: String(r.raw || "").trim(), badRaw: String(r.bad || "").trim() };
    }),
    C = puReceiveSort(rows);
  if (C.err) {
    fdlErr = C.err.x ? C.err.x.l.id : (L[0] || {}).id || "";
    fdlDraw();
    const box = document.querySelector(`#fdl-page [data-fdl-${"bi" === C.err.f ? "bad" : "q"}="${fdlErr}"]`);
    box && box.focus({ preventScroll: !1 });
    return fdlSaid(FDL_SAY[C.err.c] || "Count what came"), null;
  }
  const where = String(fdlWhere || "").replace(/\s+/g, " ").trim(),
    shot = fdlShot.f,
    slipName = shot.name || `ticket-${today()}.jpg`,
    n0 = (po.receipts || []).length;
  (fdlBusy = !0), (fdlErr = "");
  (!S || S.id !== po.projectId) && setCurrent(po.projectId);
  puReceiveWrite(po, C.came, C.claims, where ? `staged ${where}` : "", slipName);
  if (where) {
    po.staged = where;
    const r = (po.receipts || []).length > n0 ? po.receipts[po.receipts.length - 1] : null;
    r && (r.where = where);
    const p = (DB.projects || []).find((x) => x.id === po.projectId);
    C.came.forEach(({ l }) => {
      const m = l.materialId && p && (p.materials || []).find((x) => x.id === l.materialId);
      m && (m.staged = where);
    });
  }
  save();
  // the ticket is the paper the bill is matched to: kept on the job, tied to the order
  try {
    pstAddFile(shot, { projectId: po.projectId, taskId: "", source: "receiving", caption: `Delivery — ${po.vendor} (${po.number})`, ref: { kind: "po", id: po.id, label: po.number } }).catch((e) => console.warn("field delivery: ticket", e));
  } catch (e) {
    console.warn("field delivery: ticket", e);
  }
  const claimed = C.claims.length > 0;
  (fdlBusy = !1), (fdlAt = ""), fdlFormClear();
  fdlToastDown();
  if (!fdlOn) return po;
  fdlDraw();
  fdlSaid(claimed ? "Checked in. Problem reported" : "Checked in");
  return po;
}
// a delivery nobody expected: to the coordinator, with the ticket; nothing is received
function fdlSendNew() {
  const p = fdlJob(),
    what = String((document.getElementById("fdl-what") || {}).value || fdlWhat || "").replace(/\s+/g, " ").trim(),
    where = String((document.getElementById("fdl-where") || {}).value || fdlWhere || "").replace(/\s+/g, " ").trim(),
    me = fdlMe();
  if (!p) return fdlSaid("Pick the job"), null;
  if (!fdlShot) return fdlSaid("Take the ticket's photo first"), null;
  if (!what) return document.getElementById("fdl-what")?.focus(), fdlSaid("Say what came"), null;
  const f = fdlShot.f;
  fdlBusy = !0;
  const rd = new FileReader();
  rd.onload = () => {
    const url = String(rd.result || "");
    (!S || S.id !== p.id) && setCurrent(p.id);
    const r = fSend({ type: "delivery", projectId: p.id, title: `Came with no order: ${what}`, note: `Checked by ${me.name}${where ? `, staged ${where}` : ""}. Find the order or raise one, so the bill has something to match.`, photos: url ? [url] : [] });
    try {
      url && fSavePhotos([url], `Delivery with no order: ${what}`, null);
      log(`A delivery came with no order behind it: ${what} — ${me.name} told the coordinator${where ? ` · staged ${where}` : ""}`, "field", me.name);
    } catch (e) {}
    save();
    const to = fPerson((r && r.to) || "coord");
    (fdlBusy = !1), (fdlNew = !1), fdlFormClear();
    fdlToastDown();
    if (!fdlOn) return;
    fdlDraw();
    fdlSaid(`Sent to ${to ? fdlFirst(to.name) : "the office"}`);
  };
  rd.onerror = () => ((fdlBusy = !1), fdlSaid("The photo could not be read"));
  rd.readAsDataURL(f);
  return !0;
}
// ---- drawing ------------------------------------------------------------------------------------------------------------
function fdlTicketHtml() {
  return fdlShot
    ? `<div class="fdl-ticket"><span class="fg-ph"><button type="button" class="ft-shot" data-fdl-shot aria-label="Open Photo"><img src="${fdlE(fdlShot.url)}" alt=""></button><button type="button" class="fg-px" data-fdl-unshot aria-label="Remove Photo">${ftSvg("x", 14, 2.2)}</button></span><span class="fdl-tl">Ticket</span></div>`
    : `<button type="button" class="fdl-cam" data-fdl-cam>${ftSvg("photo", 24)}<span class="fdl-cl"><span class="fdl-c1">Take Photo</span><span class="fdl-c2">The ticket</span></span></button>`;
}
function fdlLineHtml(l) {
  const r = fdlRow(l.id),
    left = fdlLeft(l),
    u = l.unit || "",
    asks = fdlAsksBad(l, r);
  return `<div class="fdl-line${fdlErr === l.id ? " err" : ""}" data-fdl-line="${fdlE(l.id)}">
    <div class="fdl-it" data-nocase>${fdlE(l.item || l.desc || "")}</div>
    <div class="fdl-ls"><span data-n="${fdlE(fdlNum(l.received))}">${fdlE(fdlNum(l.received))} of ${fdlE(fdlNum(l.qty))} in</span><span>${fdlE(fdlNum(left))} to come</span></div>
    <div class="fdl-cnt"><input type="text" inputmode="decimal" class="fdl-q" data-fdl-q="${fdlE(l.id)}" aria-label="How many came" placeholder="${fdlE(fdlNum(left))}" value="${fdlE(r.raw)}" autocomplete="off"><span class="fdl-u" data-nocase>${fdlE(u)}</span><button type="button" class="fdl-all" data-fdl-all="${fdlE(l.id)}">All Here</button></div>
    <div class="fdl-conds" role="group" aria-label="Condition">${FDL_CONDS.map(([k, t]) => `<button type="button" class="fdl-cond${fdlCondOn(r, k) ? " on" : ""}${"good" === k ? "" : " prob"}" aria-pressed="${fdlCondOn(r, k)}" data-fdl-cond="${k}"><span>${t}</span></button>`).join("")}</div>
    <label class="fdl-badw"${asks ? "" : " hidden"}><span class="fdl-bl">How Many</span><input type="text" inputmode="decimal" class="fdl-q" data-fdl-bad="${fdlE(l.id)}" aria-label="How Many" value="${fdlE(r.bad)}" autocomplete="off"></label>
  </div>`;
}
function fdlDraw() {
  const el = document.getElementById("fdl-page"),
    me = fdlMe();
  if (!el) return;
  if (!fdlOn || !me.id || me.id !== fdlUid || !("function" == typeof faOn && faOn())) return fdlClose();
  const was = el.querySelector(".ft-body");
  was && (fdlScroll = was.scrollTop);
  const p = fdlJob(),
    jobs = fdlJobs(),
    po = fdlAt ? fdlPo() : null;
  fdlAt && !po && (fdlAt = "");
  let body = "",
    bar = "",
    title = "Delivery";
  if (po) {
    const L = fdlOpenLines(po);
    body = `<div class="fdl-head"><div class="fdl-v" data-nocase>${fdlE(po.vendor)}</div><div class="fdl-hs"><span data-nocase>${fdlE(po.number)}</span><span class="fdl-day">${fdlDayHtml(po)}</span></div></div>
    ${fdlTicketHtml()}
    ${L.map(fdlLineHtml).join("")}
    <label class="fdoc-f"><span class="fdoc-l">Where It Is</span><input type="text" id="fdl-where" class="fdl-in" maxlength="80" autocomplete="off" placeholder="Cellar, by the stairs" value="${fdlE(fdlWhere)}"></label>`;
    bar = `<button type="button" class="ft-primary" data-fdl-checkin${fdlBusy ? " disabled" : ""}><span>Check In</span></button>`;
  } else if (fdlNew) {
    const to = fPerson("coord");
    title = "Not on the List";
    body = `<div class="fg-job" aria-disabled="true">${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fdlE(fdlJobName(p))}</span></div>
    ${fdlTicketHtml()}
    <label class="fdoc-f"><span class="fdoc-l">What Came</span><textarea id="fdl-what" class="fg-ta" rows="2" placeholder="What is on the truck, and who brought it">${fdlE(fdlWhat)}</textarea></label>
    <label class="fdoc-f"><span class="fdoc-l">Where It Is</span><input type="text" id="fdl-where" class="fdl-in" maxlength="80" autocomplete="off" placeholder="Cellar, by the stairs" value="${fdlE(fdlWhere)}"></label>`;
    bar = `<button type="button" class="ft-primary" data-fdl-send${fdlBusy ? " disabled" : ""}>${to ? `<span data-x="${fdlE(fdlFirst(to.name))}">Send to ${fdlE(fdlFirst(to.name))}</span>` : "<span>Send</span>"}</button>`;
  } else {
    const C = fdlComing(p),
      D = fdlToday(p);
    body = `<button type="button" class="fg-job" data-fdl-open="job"${jobs.length > 1 ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fdlE(fdlJobName(p))}</span>${jobs.length > 1 ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
    <div class="ft-h"><span>Coming</span>${C.length ? `<span data-nocase>${C.length}</span>` : ""}</div>
    ${
      C.length
        ? `<div class="ft-card fg-rows" data-fdl-coming>${C.map((x) => `<button type="button" class="fg-row" data-fdl-po="${fdlE(x.id)}"><span class="fg-ri">${fgSvg("truck", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${fdlE(x.vendor)}</span><span class="fg-rs"><span data-nocase>${fdlE(fdlItems(fdlOpenLines(x)))}</span></span><span class="fg-rs st">${fdlDayHtml(x)}${"partial" === x.status ? `<span class="warn">Part in</span>` : ""}</span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`).join("")}</div>`
        : `<div class="ft-card fdl-none" data-fdl-coming><span>Nothing is on order for this job</span></div>`
    }
    <button type="button" class="fdl-newb" data-fdl-new>${ftSvg("plus", 20)}<span>Not on the List</span></button>
    ${
      D.length
        ? `<div class="ft-h"><span>Checked In Today</span><span data-nocase>${D.length}</span></div><div class="ft-card fdl-dones" data-fdl-today>${D.map(({ po: x, r }) => `<div class="fdl-done"><span class="fg-rt" data-nocase>${fdlE(x.vendor)}</span><span class="fdl-dls">${(r.lines || []).map((l) => `<span class="fdl-dl" data-nocase><b>${fdlE(`${fdlNum(l.qty)} ${l.unit || ""}`.trim())}</b> ${fdlE(l.item || "")}</span>`).join("")}</span><span class="fg-rs"><span data-nocase>${fdlE(fdlFirst(r.by))}</span>${r.where || x.staged ? `<span data-nocase>${fdlE(r.where || x.staged)}</span>` : ""}</span></div>`).join("")}</div>`
        : ""
    }`;
  }
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-fdl-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt">${title}</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
${bar ? `<div class="ft-bar">${bar}</div>` : ""}
${
  fdlSheet
    ? `<div class="ft-scrim${"shot" === fdlSheet ? " dark" : ""}" data-fdl-scrim><div class="ft-sheet${"shot" === fdlSheet ? " bare" : ""}" role="dialog">${
        "job" === fdlSheet
          ? `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">Job</div><div class="fg-list">${jobs.map((j) => `<button type="button" class="fg-opt${j.id === fdlPid ? " on" : ""}" data-fdl-job="${fdlE(j.id)}"><span data-nocase>${fdlE(fdlJobName(j))}</span>${j.id === fdlPid ? ftSvg("check", 20) : ""}</button>`).join("")}</div>`
          : "shot" === fdlSheet && fdlShot
            ? `<img class="fg-big" src="${fdlE(fdlShot.url)}" alt=""><button type="button" class="ft-second" data-fdl-scrimx>Close</button>`
            : ""
      }</div></div>`
    : ""
}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = fdlScroll);
  const ta = document.getElementById("fdl-what");
  ta && "function" == typeof ftGrow && ftGrow(ta);
}
// a condition tap changes one line without a redraw taking the keyboard or the scroll
function fdlLineSync(id) {
  const box = document.querySelector(`#fdl-page [data-fdl-line="${id}"]`),
    po = fdlPo(),
    l = po && (po.lines || []).find((x) => x.id === id);
  if (!box || !l) return;
  const r = fdlRow(id);
  box.querySelectorAll("[data-fdl-cond]").forEach((c) => {
    const on = fdlCondOn(r, c.dataset.fdlCond);
    c.classList.toggle("on", on), c.setAttribute("aria-pressed", String(on));
  });
  const w = box.querySelector(".fdl-badw");
  w && (w.hidden = !fdlAsksBad(l, r));
  const q = box.querySelector("[data-fdl-q]");
  q && q.value !== r.raw && (q.value = r.raw);
  box.classList.remove("err");
}
// ---- taps ----------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fdl-page")) return;
  let b;
  if (t.matches("[data-fdl-scrim]") || t.closest("[data-fdl-scrimx]")) return (fdlSheet = ""), void fdlDraw();
  if (t.closest("[data-fdl-back]")) return void fdlBack();
  if ((b = t.closest("[data-fdl-open]"))) return (fdlSheet = b.dataset.fdlOpen), void fdlDraw();
  if ((b = t.closest("[data-fdl-job]"))) return (fdlPid = b.dataset.fdlJob), (fdlSheet = ""), (fdlScroll = 0), void fdlDraw();
  if ((b = t.closest("[data-fdl-po]"))) return (fdlAt = b.dataset.fdlPo), (fdlNew = !1), fdlFormClear(), void fdlDraw();
  if (t.closest("[data-fdl-new]")) return (fdlNew = !0), (fdlAt = ""), fdlFormClear(), void fdlDraw();
  if (t.closest("[data-fdl-cam]")) return fdlInput(), void document.getElementById("fdl-cam").click();
  if (t.closest("[data-fdl-unshot]")) return fdlShotClear(), void fdlDraw();
  if (t.closest("[data-fdl-shot]")) return (fdlSheet = "shot"), void fdlDraw();
  if ((b = t.closest("[data-fdl-all]"))) {
    const po = fdlPo(),
      l = po && (po.lines || []).find((x) => x.id === b.dataset.fdlAll);
    if (!l) return;
    fdlRow(l.id).raw = fdlNum(fdlLeft(l));
    (fdlErr = ""), fdlLineSync(l.id);
    return;
  }
  if ((b = t.closest("[data-fdl-cond]"))) {
    const id = b.closest("[data-fdl-line]").dataset.fdlLine;
    fdlCond(id, b.dataset.fdlCond);
    (fdlErr = ""), fdlLineSync(id);
    return;
  }
  if (t.closest("[data-fdl-checkin]")) return void fdlCheckIn();
  if (t.closest("[data-fdl-send]")) return void fdlSendNew();
});
document.addEventListener("input", (e) => {
  const t = e.target;
  if (!t || !t.closest || !t.closest("#fdl-page")) return;
  if (t.dataset.fdlQ) return void (fdlRow(t.dataset.fdlQ).raw = t.value);
  if (t.dataset.fdlBad) return void (fdlRow(t.dataset.fdlBad).bad = t.value);
  if ("fdl-where" === t.id) return void (fdlWhere = t.value);
  if ("fdl-what" === t.id) return (fdlWhat = t.value), void ("function" == typeof ftGrow && ftGrow(t));
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (!t || "fdl-cam" !== t.id) return;
  const f = t.files && t.files[0];
  t.value = "";
  if (!fdlOn || !f) return;
  fdlShotClear();
  let url = "";
  try {
    url = URL.createObjectURL(f);
  } catch (err) {}
  fdlShot = { f: f, url: url };
  fdlDraw();
});
function fdlCss() {
  if (document.getElementById("fdl-css")) return;
  const s = document.createElement("style");
  (s.id = "fdl-css"), (s.textContent = FDL_CSS), document.head.appendChild(s);
  "function" == typeof fdocCss && fdocCss();
}
const FDL_CSS = `
#fdl-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#fdl-page *{box-sizing:border-box}
.fdl-head{display:flex;flex-direction:column;gap:4px;padding:0 2px}
.fdl-v{font-size:22px;line-height:1.25;font-weight:700;letter-spacing:-.01em;overflow-wrap:anywhere}
.fdl-hs{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;font-size:15px;color:var(--fa-ink2)}
.fdl-day{display:inline-flex;gap:6px}
.fdl-cam{display:flex;align-items:center;gap:12px;width:100%;min-height:64px;border:1px dashed var(--fa-ink3);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;text-align:left;padding:8px 14px;cursor:pointer}
.fdl-cam>svg{flex:none;color:var(--fa-ink2)}
.fdl-cl{display:flex;flex-direction:column;gap:2px}
.fdl-c1{font-size:16px;font-weight:600}
.fdl-c2{font-size:13px;color:var(--fa-ink3)}
.fdl-ticket{display:flex;align-items:center;gap:14px}
.fdl-tl{font-size:15px;font-weight:600;color:var(--fa-ink2)}
.fdl-line{display:flex;flex-direction:column;gap:10px;background:var(--fa-card);border:1.500px solid transparent;border-radius:14px;padding:14px}
.fdl-line.err{border-color:var(--fa-bad,#B3261E)}
.fdl-it{font-size:17px;font-weight:600;line-height:1.3;overflow-wrap:anywhere}
.fdl-ls{display:flex;flex-wrap:wrap;gap:0 6px;font-size:14px;color:var(--fa-ink2);margin-top:-6px}
.fdl-ls>span+span::before{content:"\\00b7";margin-right:6px;color:var(--fa-ink3)}
.fdl-cnt{display:flex;align-items:center;gap:10px}
#fdl-page .fdl-q{width:104px;min-height:52px;border:1px solid var(--fa-rule);border-radius:12px;background:var(--fa-ground);color:var(--fa-ink);font:inherit;font-size:22px;font-weight:700;text-align:center;padding:0 8px;outline:none;font-variant-numeric:tabular-nums}
#fdl-page .fdl-q:focus{border-color:var(--fa-ink)}
#fdl-page .fdl-q::placeholder{color:var(--fa-ink3);font-weight:500;opacity:.7}
.fdl-u{flex:1;min-width:0;font-size:15px;color:var(--fa-ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fdl-all{flex:none;min-height:48px;border:1.500px solid var(--fa-ink);border-radius:24px;background:none;color:var(--fa-ink);font:inherit;font-size:15px;font-weight:700;padding:0 16px;cursor:pointer}
.fdl-conds{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.fdl-cond{min-height:44px;border:1px solid var(--fa-rule);border-radius:12px;background:var(--fa-ground);color:var(--fa-ink2);font:inherit;font-size:13px;font-weight:600;letter-spacing:-.01em;padding:0 1px;cursor:pointer;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fdl-cond.on{border-color:var(--fa-ok,#1B6B3A);background:var(--fa-ok,#1B6B3A);color:#fff}
.fdl-cond.prob.on{border-color:var(--fa-bad,#B3261E);background:var(--fa-bad,#B3261E);color:#fff}
.fdl-badw{display:flex;align-items:center;gap:12px}
.fdl-badw[hidden]{display:none}
.fdl-bl{font-size:15px;font-weight:600;color:var(--fa-ink2)}
#fdl-page .fdl-in{width:100%;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;padding:0 14px;outline:none}
#fdl-page .fdl-in:focus{border-color:var(--fa-ink)}
.fdl-newb{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:52px;border:1px dashed var(--fa-ink3);border-radius:14px;background:none;color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;cursor:pointer}
.fdl-none{padding:16px 14px;font-size:16px;color:var(--fa-ink2)}
.fdl-dones{padding:0 14px}
.fdl-done{display:flex;flex-direction:column;gap:2px;padding:12px 0;border-bottom:1px solid var(--fa-rule)}
.fdl-done:last-child{border-bottom:0}
.fdl-dls{display:flex;flex-direction:column;gap:2px;margin:2px 0}
.fdl-dl{font-size:15px;line-height:1.35;color:var(--fa-ink2);overflow-wrap:anywhere}
.fdl-dl b{color:var(--fa-ink);font-weight:600}
#fdl-page .warn{color:var(--fa-warn,#A85F00);font-weight:600}
#fdl-page .bad{color:var(--fa-bad,#B3261E);font-weight:700}
#fdl-page .ok{color:var(--fa-ok,#1B6B3A);font-weight:700}
#fdl-page div.fg-job{cursor:default}
`;
