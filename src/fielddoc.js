/* The field app's Document page (Alan, 12-18: "when you press document, it takes you to the delivery page or at least
   what I think is the delivery page... That page needs a lot of work").

   What the plus menu's Document opened: the office's Files page (a drop zone, a type filter, a grid of every file on
   the job), the same page Delivery opened. This page replaces it inside the field app only; the office page stays on the
   platform ("For now, don't remove anything from the main platform").

   Design gate (BACKLOG 1.16): no new store, no new list. A document is a file on the job (p.files), saved through
   uploadFiles, the door the office uses. One field is added to the file, folder: which of Alan's nine folders it is in
   (src/fieldproject.js read the folder off the file's name each time; it reads this field first now). The rows under
   Added by You open the job's folder, the one list of documents.

   Designed from what its reader decides (docs/FIELD_APP.md, "The Document page"):
   - the person holding a paper or a file: which job, the file, what to call it, which folder, does the job get told;
   - the same person later: where is the thing I added.
   A file from the field is never an issued sheet (those have a number and a revision and come through New Revision), is
   not a job photo, is not shared with the client, and no money document is filed here. */
let fdocOn = !1,
  fdocUid = "",
  fdocPid = "",
  fdocFiles = [],
  fdocName = "",
  fdocNameHand = !1,
  fdocFolder = "",
  fdocFolderHand = !1,
  fdocTell = !0,
  fdocSheet = "",
  fdocPick = "",
  fdocBusy = !1,
  fdocScroll = 0;
const FDOC_IC = {
  folder: '<path d="M3.500 7a2 2 0 0 1 2-2h4l2 2.500h7a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
  file: '<path d="M6 3.500h8l4 4v13H6z"/><path d="M14 3.500v4h4"/>',
  files: '<path d="M8 3.500h7l4 4v10H8z"/><path d="M15 3.500v4h4M5 7v13.500h10"/>',
};
const fdocSvg = (k, n, w) => (FDOC_IC[k] ? `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FDOC_IC[k]}</svg>` : ftSvg(k, n, w));
const fdocE = (s) => esc(s == null ? "" : s);
const fdocMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const fdocJobs = () => {
  try {
    return faJobs(fdocMe());
  } catch (e) {
    return [];
  }
};
const fdocJob = () => (DB.projects || []).find((p) => p.id === fdocPid) || null;
const fdocJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
// Alan's nine, in his order, and Other
const fdocFolders = () => FP_FOLDERS.concat([["other", "Other"]]);
const fdocFolderName = (k) => (fdocFolders().find(([x]) => x === k) || ["", "Other"])[1];
// the folder the name's words point to (the Documents tab's own word list); nothing when no word fits
const fdocGuess = (name) => {
  const k = String(name || "").trim() ? fpFolderOfFile({ name: name, notes: "" }) : "other";
  return "other" === k ? "" : k;
};
// a file's own name, when it has a real one: a camera's "IMG_4411.jpg" or "image.jpg" names nothing
function fdocNameOf(f, cam) {
  const base = String((f && f.name) || "")
    .replace(/\.[a-z0-9]{1,5}$/i, "")
    .replace(/[_]+/g, " ")
    .trim();
  if (cam || /^(img|image|photo|picture|pxl|dsc|scan|screenshot|file|document|doc)?[\s\-\d().]*$/i.test(base)) return "";
  return base.slice(0, 80);
}
const fdocExt = (f) => {
  const m = /\.[a-z0-9]{1,5}$/i.exec(String(f.name || ""));
  if (m) return m[0].toLowerCase();
  const t = String(f.type || "");
  return /pdf/.test(t) ? ".pdf" : /png/.test(t) ? ".png" : /image/.test(t) ? ".jpg" : "";
};
const fdocSize = (n) => (n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB");
const fdocLimit = () => ("undefined" != typeof FILE_LIMIT ? FILE_LIMIT : 4194304);
// this person's documents on their jobs, newest first: the files the Documents tab lists, added by them
function fdocMine() {
  const me = fdocMe(),
    out = [];
  fdocJobs().forEach((p) => {
    const by = fpDocs(p);
    Object.keys(by).forEach((k) => by[k].forEach((x) => "file" === x.kind && x.f.by === me.name && (x.f.folder || x.f.fromField) && out.push({ f: x.f, p: p, k: k })));
  });
  return out.sort((a, b) => String(b.f.uploadedAt || b.f.date || "").localeCompare(String(a.f.uploadedAt || a.f.date || "")));
}
// the job the person is looking at when they press the plus: the job's chat, or the job's page
function fdocHere() {
  try {
    if ("chat" === faScr && "undefined" != typeof fcKey) return (/^job:(.+)$/.exec(fcKey || "") || [])[1] || "";
    if ("project" === faScr && "undefined" != typeof fpPid) return fpPid || "";
  } catch (e) {}
  return "";
}
// the two doors a file comes in by: the camera, and the phone's own files. They live outside the page so a redraw
// does not drop a picker that is open.
function fdocInputs() {
  [
    ["fdoc-cam", "image/*", !0],
    ["fdoc-file", "image/*,application/pdf,.pdf,.doc,.docx,.xls,.xlsx,.dwg,.dxf,.txt", !1],
  ].forEach(([id, accept, cam]) => {
    if (document.getElementById(id)) return;
    const i = document.createElement("input");
    (i.type = "file"), (i.id = id), (i.accept = accept), (i.hidden = !0), i.setAttribute("aria-hidden", "true"), (i.tabIndex = -1);
    cam ? i.setAttribute("capture", "environment") : (i.multiple = !0);
    document.body.appendChild(i);
  });
}
// ---- open, close ------------------------------------------------------------------------------------------------------
function fdocOpen(o) {
  const O = o || {},
    me = fdocMe(),
    jobs = fdocJobs();
  if (!me.id) return null;
  (fdocOn = !0), (fdocUid = me.id), (fdocSheet = ""), (fdocPick = ""), (fdocBusy = !1), (fdocScroll = 0);
  const want = O.pid || fdocHere() || (S && S.id) || "";
  fdocPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === fdocPid) ? fdocPid : (jobs[0] || {}).id || "";
  ftCss(), fdocCss(), fdocInputs();
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("fdoc-page");
  el || ((el = document.createElement("div")), (el.id = "fdoc-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  fdocDraw();
  return el;
}
function fdocClose(quiet) {
  const el = document.getElementById("fdoc-page");
  el && el.remove();
  ["fdoc-cam", "fdoc-file"].forEach((id) => document.getElementById(id)?.remove());
  document.getElementById("ft-page") || document.getElementById("fg-page") || document.body.classList.remove("ft-open");
  (fdocOn = !1), (fdocSheet = "");
  // the page's own short line leaves with the page
  document.getElementById("toast")?.getAttribute("data-plain") && fdocToastDown();
  if (quiet) return;
  try {
    render();
  } catch (e) {}
}
function fdocBack() {
  if (fdocSheet) return (fdocSheet = ""), (fdocPick = ""), void fdocDraw();
  fdocClose();
}
// the page's short lines show at the top, clear of the boxes the person types in (as on the Flag page)
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(fdocOn && document.getElementById("fdoc-page") && (t.classList.add("toast-up"), !0)));
const fdocSaid = (m) => ftSaid(m);
const fdocToastDown = () => {
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
};
// ---- the file ----------------------------------------------------------------------------------------------------------
function fdocTake(list, cam) {
  const L = [...(list || [])];
  let big = null;
  L.forEach((f) => {
    if (fdocFiles.length >= 8) return;
    const img = /^image\//.test(f.type || "");
    // a photo is made smaller on the way in; any other file is kept as it is, so the platform's limit is checked here
    if (!img && f.size > fdocLimit()) return void (big = f);
    let url = "";
    try {
      img && (url = URL.createObjectURL(f));
    } catch (e) {}
    fdocFiles.push({ f: f, url: url, cam: !!cam, img: img });
  });
  // the name: the first file's own, when it has one and the person has not typed theirs
  if (!fdocNameHand && !fdocName && fdocFiles.length) fdocName = fdocNameOf(fdocFiles[0].f, fdocFiles[0].cam);
  fdocFolderHand || (fdocFolder = fdocGuess(fdocName));
  fdocOn && fdocDraw();
  big && fdocSaid("This file is too big. The limit is 4 MB");
}
function fdocDrop(i) {
  const x = fdocFiles.splice(i, 1)[0];
  try {
    x && x.url && URL.revokeObjectURL(x.url);
  } catch (e) {}
  fdocFiles.length || fdocNameHand || ((fdocName = ""), fdocFolderHand || (fdocFolder = ""));
  fdocDraw();
}
function fdocClear() {
  fdocFiles.forEach((x) => {
    try {
      x.url && URL.revokeObjectURL(x.url);
    } catch (e) {}
  });
  (fdocFiles = []), (fdocName = ""), (fdocNameHand = !1), (fdocFolder = ""), (fdocFolderHand = !1), (fdocScroll = 0);
}
// one line in the job's chat, written by the person, with the files on it: the PM and the foreman know without a call
function fdocTellChat(p, text, ids) {
  try {
    const u = msgMe(),
      pt = document.getElementById("chat-text"),
      to = document.getElementById("chat-to"),
      nm = document.getElementById("chat-name");
    if (!pt || !msgThread(`job:${p.id}`, u)) return !1;
    to && (to.value = ""), nm && (nm.value = u.name || "");
    (msgKey = `job:${p.id}`), (msgListMode = !1), (msgReplyTo = null);
    pt.value = text;
    sendChat(ids);
    setTimeout(() => {
      pt.value === text && (pt.value = "");
    }, 0);
    return !0;
  } catch (e) {
    return console.warn("field document: chat line", e), !1;
  }
}
async function fdocSave() {
  if (fdocBusy) return null;
  const p = fdocJob(),
    inp = document.getElementById("fdoc-name"),
    name = String(inp ? inp.value : fdocName)
      .replace(/\s+/g, " ")
      .trim(),
    me = fdocMe();
  if (!p) return fdocSaid("Pick the job"), null;
  if (!fdocFiles.length) return fdocSaid("Add the file"), null;
  if (!name) return inp && inp.focus(), fdocSaid("Name it"), null;
  if (!fdocFolder) return fdocSaid("Pick the folder"), null;
  (fdocName = name), (fdocBusy = !0), fdocDraw();
  const folder = fdocFolder,
    tell = fdocTell,
    was = { key: "undefined" != typeof msgKey ? msgKey : "", list: "undefined" != typeof msgListMode ? msgListMode : !1 },
    taken = new Set((p.files || []).map((f) => String(f.name || "").toLowerCase())),
    g = guessCat(name, ""),
    // never a photo, a receipt or a ticket: those have their own pages, and the Documents tab leaves them out
    cat = "inspection" === g ? g : ["arch", "lpc", "interior", "millwork", "cd", "mep", "sprink", "struct"].includes(folder) ? "drawing" : "other";
  let added = [];
  try {
    (!S || S.id !== p.id) && setCurrent(p.id);
    added = (await uploadFiles(fdocFiles.map((x) => x.f), { cat: cat, notes: "" })) || [];
  } catch (e) {
    console.warn("field document: save", e);
  }
  fdocBusy = !1;
  if (!added.length) return fdocToastDown(), fdocOn && fdocDraw(), fdocSaid("The file could not be saved"), null;
  added.forEach((rec, i) => {
    const ext = fdocExt(rec),
      base = i ? `${name} ${i + 1}` : name;
    let nm = base + ext,
      n = 2;
    for (; taken.has(nm.toLowerCase()); ) nm = `${base} (${n++})${ext}`;
    taken.add(nm.toLowerCase());
    (rec.name = nm), (rec.folder = folder), (rec.cat = cat), (rec.by = me.name || rec.by), (rec.fromField = !0), (rec.shareClient = !1);
  });
  try {
    log(`Document filed from the field: ${added[0].name}${added.length > 1 ? ` and ${added.length - 1} more` : ""} in ${fdocFolderName(folder)}`, "field", me.name);
  } catch (e) {}
  save();
  if (tell) {
    const es = "es" === (("function" == typeof esLangOf && esLangOf(me)) || "en"),
      fn = es && "function" == typeof esT ? esT(fdocFolderName(folder)) : fdocFolderName(folder);
    fdocTellChat(p, es ? `Agregué un documento: ${name} (${fn})` : `Added a document: ${name} (${fn})`, added.map((r) => r.id));
    // the chat line is sent from behind this page: the person stays where they were
    try {
      (msgKey = was.key), (msgListMode = was.list);
    } catch (e) {}
  }
  fdocClear();
  fdocToastDown();
  if (!fdocOn) return added;
  fdocDraw();
  const fn = "function" == typeof esOn && esOn() && "function" == typeof esT ? esT(fdocFolderName(folder)) : fdocFolderName(folder);
  fdocSaid(`Saved in ${fn}`);
  return added;
}
// a row under Added by You opens the folder it is in, on the job
function fdocGoFolder(pid, k) {
  fdocClose(!0);
  fpOpen(pid, "docs");
  fpGo("folder", { folder: k });
}
// ---- drawing ------------------------------------------------------------------------------------------------------------
function fdocSheetHtml() {
  const head = (t) => `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">${t}</div>`;
  if ("job" === fdocSheet)
    return `${head("Job")}<div class="fg-list">${fdocJobs()
      .map((p) => `<button type="button" class="fg-opt${p.id === fdocPid ? " on" : ""}" data-fdoc-job="${fdocE(p.id)}"><span data-nocase>${fdocE(fdocJobName(p))}</span>${p.id === fdocPid ? ftSvg("check", 20) : ""}</button>`)
      .join("")}</div>`;
  if ("shot" === fdocSheet) return `<img class="fg-big" src="${fdocE(fdocPick)}" alt=""><button type="button" class="ft-second" data-fdoc-scrimx>Close</button>`;
  return "";
}
function fdocDraw() {
  const el = document.getElementById("fdoc-page"),
    me = fdocMe();
  if (!el) return;
  if (!fdocOn || !me.id || me.id !== fdocUid || !("function" == typeof faOn && faOn())) return fdocClose();
  const was = el.querySelector(".ft-body");
  was && (fdocScroll = was.scrollTop);
  const n0 = document.getElementById("fdoc-name"),
    hadFocus = n0 && document.activeElement === n0,
    caret = hadFocus ? n0.selectionStart : -1;
  const p = fdocJob(),
    jobs = fdocJobs(),
    mine = fdocMine().slice(0, 6),
    has = fdocFiles.length > 0;
  const fileHtml = has
    ? `<div class="fdoc-files">${fdocFiles
        .map((x, i) =>
          x.img && x.url
            ? `<span class="fg-ph"><button type="button" class="ft-shot" data-fdoc-shot="${i}" aria-label="Open Photo"><img src="${fdocE(x.url)}" alt=""></button><button type="button" class="fg-px" data-fdoc-drop="${i}" aria-label="Remove File">${ftSvg("x", 14, 2.2)}</button></span>`
            : `<span class="fdoc-fc"><span class="fdoc-fi">${fdocSvg("file", 22)}</span><span class="fdoc-fm"><span class="fdoc-fn" data-nocase>${fdocE(x.f.name)}</span><span class="fdoc-fs" data-nocase>${fdocE(fdocSize(x.f.size || 0))}</span></span><button type="button" class="fdoc-fx" data-fdoc-drop="${i}" aria-label="Remove File">${ftSvg("x", 16, 2.2)}</button></span>`,
        )
        .join("")}<button type="button" class="fg-add" data-fdoc-cam>${ftSvg("photo", 22)}<span>Add Page</span></button></div>`
    : `<div class="fdoc-pick"><button type="button" class="fdoc-src" data-fdoc-cam>${ftSvg("photo", 26)}<span>Take Photo</span></button><button type="button" class="fdoc-src" data-fdoc-choose>${fdocSvg("files", 26)}<span>Choose File</span></button></div>`;
  const body = `<button type="button" class="fg-job" data-fdoc-open="job"${jobs.length > 1 ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fdocE(fdocJobName(p))}</span>${jobs.length > 1 ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
  ${fileHtml}
  <label class="fdoc-f"><span class="fdoc-l">Name</span><input type="text" id="fdoc-name" class="fdoc-in" maxlength="80" autocomplete="off" autocapitalize="sentences" placeholder="Name the document" value="${fdocE(fdocName)}"></label>
  <div class="fdoc-f"><span class="fdoc-l">Folder</span><div class="fdoc-folders" role="radiogroup" aria-label="Folder">${fdocFolders()
    .map(([k, l]) => `<button type="button" class="fdoc-fo${k === fdocFolder ? " on" : ""}" role="radio" aria-checked="${k === fdocFolder}" data-fdoc-folder="${k}"><span>${l}</span></button>`)
    .join("")}</div></div>
  <button type="button" class="fdoc-tell" role="switch" aria-checked="${fdocTell}" data-fdoc-tell><span class="fdoc-tl">Tell the Job Chat</span><span class="fdoc-sw${fdocTell ? " on" : ""}" aria-hidden="true"><i></i></span></button>
  ${
    mine.length
      ? `<div class="ft-h"><span>Added by You</span></div><div class="ft-card fg-rows" data-fdoc-mine>${mine
          .map(
            (x) =>
              `<button type="button" class="fg-row" data-fdoc-row="${fdocE(x.f.id)}" data-pid="${fdocE(x.p.id)}" data-k="${fdocE(x.k)}"><span class="fg-ri">${fdocSvg("file", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${fdocE(String(x.f.name || "").replace(/\.[a-z0-9]{1,5}$/i, ""))}</span><span class="fg-rs"><span>${fdocFolderName(x.k)}</span><span data-nocase>${fdocE(fdocJobName(x.p))}</span><span data-nocase>${fdocE("function" == typeof fpShort ? fpShort(x.f.date) : fmt(x.f.date))}</span></span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`,
          )
          .join("")}</div>`
      : ""
  }`;
  const ready = has && !!String(fdocName).trim() && !!fdocFolder;
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-fdoc-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt">Document</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
<div class="ft-bar"><button type="button" class="ft-primary${ready && !fdocBusy ? "" : " idle"}" data-fdoc-save${fdocBusy ? " disabled" : ""}><span>${fdocBusy ? "Saving" : "Save Document"}</span></button></div>
${fdocSheet ? `<div class="ft-scrim${"shot" === fdocSheet ? " dark" : ""}" data-fdoc-scrim><div class="ft-sheet${"shot" === fdocSheet ? " bare" : ""}" role="dialog">${fdocSheetHtml()}</div></div>` : ""}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = fdocScroll);
  if (hadFocus) {
    const n1 = document.getElementById("fdoc-name");
    if (n1) {
      n1.focus({ preventScroll: !0 });
      try {
        n1.setSelectionRange(caret, caret);
      } catch (e) {}
    }
  }
}
// the folder chips and the button follow the name as it is typed, without a redraw taking the keyboard away
function fdocSync() {
  const el = document.getElementById("fdoc-page");
  if (!el) return;
  el.querySelectorAll("[data-fdoc-folder]").forEach((b) => {
    const on = b.dataset.fdocFolder === fdocFolder;
    b.classList.toggle("on", on), b.setAttribute("aria-checked", String(on));
  });
  const s = el.querySelector("[data-fdoc-save]");
  s && s.classList.toggle("idle", !(fdocFiles.length && String(fdocName).trim() && fdocFolder) || fdocBusy);
}
// ---- taps ----------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fdoc-page")) return;
  let b;
  if (t.matches("[data-fdoc-scrim]") || t.closest("[data-fdoc-scrimx]")) return (fdocSheet = ""), (fdocPick = ""), void fdocDraw();
  if (t.closest("[data-fdoc-back]")) return void fdocBack();
  if ((b = t.closest("[data-fdoc-open]"))) return (fdocSheet = b.dataset.fdocOpen), void fdocDraw();
  if ((b = t.closest("[data-fdoc-job]"))) return (fdocPid = b.dataset.fdocJob), (fdocSheet = ""), void fdocDraw();
  if (t.closest("[data-fdoc-cam]")) return fdocInputs(), void document.getElementById("fdoc-cam").click();
  if (t.closest("[data-fdoc-choose]")) return fdocInputs(), void document.getElementById("fdoc-file").click();
  if ((b = t.closest("[data-fdoc-drop]"))) return void fdocDrop(+b.dataset.fdocDrop);
  if ((b = t.closest("[data-fdoc-shot]"))) return (fdocSheet = "shot"), (fdocPick = (fdocFiles[+b.dataset.fdocShot] || {}).url || ""), void fdocDraw();
  if ((b = t.closest("[data-fdoc-folder]"))) return (fdocFolder = b.dataset.fdocFolder), (fdocFolderHand = !0), void fdocSync();
  if (t.closest("[data-fdoc-tell]")) return (fdocTell = !fdocTell), void fdocDraw();
  if (t.closest("[data-fdoc-save]")) return void fdocSave();
  if ((b = t.closest("[data-fdoc-row]"))) return void fdocGoFolder(b.dataset.pid, b.dataset.k);
});
document.addEventListener("input", (e) => {
  const t = e.target;
  if (!t || "fdoc-name" !== t.id) return;
  (fdocName = t.value), (fdocNameHand = !0);
  fdocFolderHand || (fdocFolder = fdocGuess(fdocName));
  fdocSync();
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (!t || ("fdoc-cam" !== t.id && "fdoc-file" !== t.id)) return;
  const L = [...(t.files || [])];
  t.value = "";
  fdocOn && L.length && fdocTake(L, "fdoc-cam" === t.id);
});
function fdocCss() {
  if (document.getElementById("fdoc-css")) return;
  const s = document.createElement("style");
  (s.id = "fdoc-css"), (s.textContent = FDOC_CSS), document.head.appendChild(s);
  "function" == typeof fgCss && fgCss();
}
const FDOC_CSS = `
#fdoc-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#fdoc-page *{box-sizing:border-box}
.fdoc-pick{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.fdoc-src{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;min-height:104px;border:1px dashed var(--fa-ink3);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;cursor:pointer}
.fdoc-src>svg{color:var(--fa-ink2)}
.fdoc-files{display:flex;flex-wrap:wrap;gap:10px 8px;align-items:center}
.fdoc-fc{display:flex;align-items:center;gap:10px;width:100%;min-height:60px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);padding:8px 8px 8px 12px}
.fdoc-fi{flex:none;display:flex;color:var(--fa-ink2)}
.fdoc-fm{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.fdoc-fn{font-size:16px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fdoc-fs{font-size:13px;color:var(--fa-ink3)}
.fdoc-fx{flex:none;width:40px;height:40px;border:0;border-radius:20px;background:none;color:var(--fa-ink2);display:flex;align-items:center;justify-content:center;cursor:pointer}
.fdoc-f{display:flex;flex-direction:column;gap:6px}
.fdoc-l{font-size:13px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--fa-ink3);padding:0 2px}
#fdoc-page .fdoc-in{width:100%;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;padding:0 14px;outline:none}
#fdoc-page .fdoc-in:focus{border-color:var(--fa-ink)}
.fdoc-folders{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.fdoc-fo{display:flex;align-items:center;min-height:48px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:15px;font-weight:600;line-height:1.2;padding:6px 12px;text-align:left;cursor:pointer}
.fdoc-fo.on{border-color:var(--fa-primary);background:var(--fa-primary);color:var(--fa-on-primary)}
.fdoc-tell{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;min-height:52px;border:0;border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;padding:0 14px;text-align:left;cursor:pointer}
.fdoc-sw{flex:none;width:46px;height:28px;border-radius:14px;background:var(--fa-ink3);position:relative;transition:background .15s}
.fdoc-sw i{position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:11px;background:var(--fa-card);transition:left .15s}
.fdoc-sw.on{background:var(--fa-ok,#1B6B3A)}
.fdoc-sw.on i{left:21px}
#fdoc-page .ft-primary.idle{opacity:.55}
@media (prefers-reduced-motion:reduce){.fdoc-sw,.fdoc-sw i{transition:none}}
`;
