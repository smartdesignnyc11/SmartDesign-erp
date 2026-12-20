/* The field app's Camera page (12-18). The plus walk (tests/field_plus_walk.py) found Camera still opening the office's
   Files page inside the frame; Alan: "We need to make sure that all the buttons on the plus menu take you to the right
   page."

   Design gate (BACKLOG 1.16): no new store, no new list.
   - A picture is a photo on the job: the office's own file record (uploadFiles, cat "photo") and its entry on the job's
     photo stream (DB.photos, written by the platform's own wrapper around uploadFiles), marked From the Field with the
     person's words, the place and their name. The project page's Photos tab, the office's Photos page and the reports
     read that stream. Every picture is made smaller on the way in (compressImage, pstStore).
   - Tell the Job Chat posts one line of the person's own in the job's chat with the pictures on it (the Document
     page's fdocTellChat).
   - A picture that is really a problem or extra work goes to the Flag page or the Change Order page with the pictures
     and the words on it.
   In a chat, Camera still posts the picture in the chat (src/fieldapp.js, faChatFile).

   Designed from what its reader decides (docs/FIELD_APP.md, "The Camera page"). Video is not here: it waits on Alan's
   calls on the clip cap and the speech-to-text account. */
let fcamOn = !1,
  fcamUid = "",
  fcamPid = "",
  fcamSheet = "",
  fcamPick = "",
  fcamScroll = 0,
  fcamFiles = [], // { f: File, url: preview }
  fcamWhat = "",
  fcamWhere = "",
  fcamTell = !1,
  fcamBusy = !1,
  fcamFresh = !1;
const FCAM_MAX = 8;
const fcamE = (s) => esc(s == null ? "" : s);
const fcamMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const fcamJobs = () => {
  try {
    return faJobs(fcamMe());
  } catch (e) {
    return [];
  }
};
const fcamJob = () => (DB.projects || []).find((p) => p.id === fcamPid) || null;
const fcamJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
const fcamMayFlag = () => "function" == typeof fgOpen && "function" == typeof faMay && faMay("fraise");
const fcamMayCo = () => "function" == typeof fcoOpen && "function" == typeof fcoMay && fcoMay();
// today's pictures on the job, newest first: what is already recorded before the wall is closed
function fcamToday(pid) {
  const ok = (x) => ("function" == typeof fpPhotoOk ? fpPhotoOk(x) : "receipt" !== x.source);
  return (("function" == typeof pstAll ? pstAll() : DB.photos) || [])
    .filter((x) => x && x.projectId === pid && x.date === today() && ok(x))
    .slice()
    .sort((a, b) => String(b.at || "").localeCompare(String(a.at || "")))
    .slice(0, 12);
}
// the two doors a picture comes in by: the camera, and the phone's own pictures. They live outside the page so a
// redraw does not drop a picker that is open.
function fcamInputs() {
  [
    ["fcam-cam", !0],
    ["fcam-lib", !1],
  ].forEach(([id, cam]) => {
    if (document.getElementById(id)) return;
    const i = document.createElement("input");
    (i.type = "file"), (i.id = id), (i.accept = "image/*"), (i.hidden = !0), i.setAttribute("aria-hidden", "true"), (i.tabIndex = -1);
    cam ? i.setAttribute("capture", "environment") : (i.multiple = !0);
    i.addEventListener("change", () => {
      const L = [...(i.files || [])];
      i.value = "";
      fcamTake(L);
    });
    document.body.appendChild(i);
  });
}
function fcamShoot(lib) {
  fcamInputs();
  try {
    document.getElementById(lib ? "fcam-lib" : "fcam-cam").click();
  } catch (e) {}
}
// ---- open, close ----------------------------------------------------------------------------------------------------------
function fcamOpen(o) {
  const O = o || {},
    me = fcamMe(),
    jobs = fcamJobs();
  if (!me.id) return null;
  fcamUid && fcamUid !== me.id && fcamClear();
  (fcamOn = !0), (fcamUid = me.id), (fcamSheet = ""), (fcamPick = ""), (fcamBusy = !1), (fcamScroll = 0), (fcamFresh = !0);
  const want = O.pid || ("function" == typeof fgHere ? fgHere() : "") || (S && S.id) || "";
  fcamPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === fcamPid) ? fcamPid : (jobs[0] || {}).id || "";
  ftCss(), "function" == typeof fgCss && fgCss(), "function" == typeof fdocCss && fdocCss(), fcamCss(), fcamInputs();
  fcamToastDown();
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("fcam-page");
  el || ((el = document.createElement("div")), (el.id = "fcam-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  fcamDraw();
  // the shutter is one tap from the plus: the phone's camera opens with the page (inside the person's own tap)
  O.shoot && fcamFiles.length < FCAM_MAX && fcamShoot(!1);
  return el;
}
function fcamToastDown() {
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
}
function fcamClear() {
  fcamFiles.forEach((x) => {
    try {
      x.url && URL.revokeObjectURL(x.url);
    } catch (e) {}
  });
  (fcamFiles = []), (fcamWhat = ""), (fcamWhere = ""), (fcamTell = !1), (fcamScroll = 0), (fcamFresh = !0);
}
function fcamClose(quiet) {
  const el = document.getElementById("fcam-page");
  el && el.remove();
  ["fcam-cam", "fcam-lib"].forEach((id) => document.getElementById(id)?.remove());
  document.querySelector("#ft-page,#fg-page,#fco-page") || document.body.classList.remove("ft-open");
  (fcamOn = !1), (fcamSheet = "");
  document.getElementById("toast")?.getAttribute("data-plain") && fcamToastDown();
  if (quiet) return;
  try {
    render();
  } catch (e) {}
}
// pictures taken and not saved are never dropped by a stray Back
function fcamBack() {
  if (fcamSheet) return (fcamSheet = ""), (fcamPick = ""), void fcamDraw();
  if (fcamFiles.length && !fcamBusy) return (fcamSheet = "leave"), void fcamDraw();
  fcamClose();
}
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(fcamOn && document.getElementById("fcam-page") && (t.classList.add("toast-up"), !0)));
// ---- the pictures ---------------------------------------------------------------------------------------------------------
function fcamTake(list) {
  let over = !1;
  [...(list || [])].forEach((f) => {
    if (!/^image\//.test(f.type || "")) return;
    if (fcamFiles.length >= FCAM_MAX) return void (over = !0);
    let url = "";
    try {
      url = URL.createObjectURL(f);
    } catch (e) {}
    fcamFiles.push({ f: f, url: url });
  });
  fcamOn && fcamDraw();
  over && ftSaid("Eight photos at a time. Save these first");
}
function fcamDrop(i) {
  const x = fcamFiles.splice(i, 1)[0];
  try {
    x && x.url && URL.revokeObjectURL(x.url);
  } catch (e) {}
  fcamDraw();
}
function fcamKeep() {
  const g = (id) => document.getElementById(id);
  g("fcam-what") && (fcamWhat = g("fcam-what").value);
  g("fcam-where") && (fcamWhere = g("fcam-where").value);
}
// a phone's camera names every picture the same ("image.jpg"), and the platform pairs a file with its record by name:
// each picture gets its own name before it is filed, so two pictures stay two pictures
function fcamNamed(p, words) {
  const taken = new Set((p.files || []).map((f) => String(f.name || "").toLowerCase())),
    base = (words || "Field photo").replace(/[\\/:*?"<>|]+/g, " ").replace(/\s+/g, " ").trim().slice(0, 60) || "Field photo";
  return fcamFiles.map((x) => {
    const ext = /png$/i.test(x.f.type || "") ? ".png" : /webp$/i.test(x.f.type || "") ? ".webp" : ".jpg";
    let n = 1,
      nm = `${base} ${today()}${ext}`;
    for (; taken.has(nm.toLowerCase()); ) nm = `${base} ${today()} (${++n})${ext}`;
    taken.add(nm.toLowerCase());
    try {
      return new File([x.f], nm, { type: x.f.type || "image/jpeg", lastModified: x.f.lastModified || 0 });
    } catch (e) {
      return x.f;
    }
  });
}
async function fcamSave() {
  if (fcamBusy) return null;
  fcamKeep();
  const p = fcamJob(),
    me = fcamMe(),
    words = String(fcamWhat).replace(/\s+/g, " ").trim(),
    where = String(fcamWhere).replace(/\s+/g, " ").trim();
  if (!p) return ftSaid("Pick the job"), null;
  if (!fcamFiles.length) return ftSaid("Take a photo first"), null;
  (fcamBusy = !0), (fcamSheet = ""), fcamDraw();
  const tell = fcamTell,
    was = { key: "undefined" != typeof msgKey ? msgKey : "", list: "undefined" != typeof msgListMode ? msgListMode : !1 };
  let added = [];
  try {
    (!S || S.id !== p.id) && setCurrent(p.id);
    added = (await uploadFiles(fcamNamed(p, words), { cat: "photo", notes: words })) || [];
  } catch (e) {
    console.warn("field camera: save", e);
  }
  fcamBusy = !1;
  if (!added.length) return fcamToastDown(), fcamOn && fcamDraw(), ftSaid("The photos could not be saved"), null;
  const ids = new Set(added.map((r) => r.id));
  added.forEach((rec) => {
    (rec.by = me.name || rec.by), (rec.fromField = !0), (rec.shareClient = !1);
  });
  // the stream's entry for each picture: from the field, with the words, the place and the name
  try {
    (("function" == typeof pstAll ? pstAll() : DB.photos) || []).forEach((x) => {
      x && x.ref && "file" === x.ref.kind && ids.has(x.ref.id) && ((x.source = "field"), (x.caption = words), (x.area = where || x.area || ""), (x.by = me.name || x.by), (x.share = !1));
    });
  } catch (e) {}
  try {
    log(`${added.length} photo${added.length > 1 ? "s" : ""} from the field${words ? `: ${words}` : ""}${where ? ` (${where})` : ""}`, "field", me.name);
  } catch (e) {}
  save();
  if (tell && "function" == typeof fdocTellChat) {
    const es = "es" === (("function" == typeof esLangOf && esLangOf(me)) || "en"),
      line = words ? (where ? `${words} (${where})` : words) : es ? (added.length > 1 ? "Fotos de la obra" : "Foto de la obra") : added.length > 1 ? "Photos from the job" : "Photo from the job";
    fdocTellChat(p, line, added.map((r) => r.id));
    // the chat line is sent from behind this page: the person stays where they were
    try {
      (msgKey = was.key), (msgListMode = was.list);
    } catch (e) {}
  }
  fcamClear();
  fcamToastDown();
  if (!fcamOn) return added;
  fcamDraw();
  ftSaid(`Saved to ${fcamJobName(p)}`);
  return added;
}
// the picture is really a problem, or extra work: the Flag page or the Change Order page opens with the pictures (made
// smaller) and the words, and they stop waiting here
async function fcamUse(kind) {
  if (fcamBusy || !fcamFiles.length) return;
  fcamKeep();
  const pid = fcamPid,
    words = String(fcamWhat).trim(),
    where = String(fcamWhere).trim();
  (fcamBusy = !0), fcamDraw();
  let shots = [];
  try {
    shots = (await Promise.all(fcamFiles.slice(0, 6).map((x) => compressImage(x.f).then((r) => r.dataUrl).catch(() => "")))).filter(Boolean);
  } catch (e) {}
  fcamBusy = !1;
  if (!shots.length) return fcamDraw(), void ftSaid("The photos could not be read");
  fcamClear();
  fcamClose(!0);
  "co" === kind ? fcoOpen({ pid: pid, text: words, where: where, shots: shots }) : fgOpen({ pid: pid, text: words, shots: shots });
}
// ---- drawing ----------------------------------------------------------------------------------------------------------------
function fcamSheetHtml() {
  const head = (t) => `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">${t}</div>`;
  if ("job" === fcamSheet)
    return `${head("Job")}<div class="fg-list">${fcamJobs()
      .map((p) => `<button type="button" class="fg-opt${p.id === fcamPid ? " on" : ""}" data-fcam-job="${fcamE(p.id)}"><span data-nocase>${fcamE(fcamJobName(p))}</span>${p.id === fcamPid ? ftSvg("check", 20) : ""}</button>`)
      .join("")}</div>`;
  if ("leave" === fcamSheet) return `${head("Photos Not Saved")}<button type="button" class="ft-second" data-fcam-scrimx>Keep Going</button><button type="button" class="ft-second fcam-bad" data-fcam-discard>Discard Photos</button>`;
  if ("shot" === fcamSheet) return `<img class="fg-big" src="${fcamE(fcamPick)}" alt=""><button type="button" class="ft-second" data-fcam-scrimx>Close</button>`;
  return "";
}
function fcamDraw() {
  const el = document.getElementById("fcam-page"),
    me = fcamMe();
  if (!el) return;
  if (!fcamOn || !me.id || me.id !== fcamUid || !("function" == typeof faOn && faOn())) return fcamClose();
  const was = el.querySelector(".ft-body");
  was && (fcamScroll = was.scrollTop);
  fcamFresh ? (fcamFresh = !1) : fcamKeep();
  const p = fcamJob(),
    jobs = fcamJobs(),
    has = fcamFiles.length > 0,
    T = fcamPid ? fcamToday(fcamPid) : [],
    uses = has ? [fcamMayFlag() && ["flag", "Flag a Problem", "flag"], fcamMayCo() && ["co", "Extra Work", "plus"]].filter(Boolean) : [];
  const body = `<button type="button" class="fg-job" data-fcam-open="job"${jobs.length > 1 ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fcamE(fcamJobName(p))}</span>${jobs.length > 1 ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
  ${has ? `<div class="fg-photos" data-fcam-shots>${fcamFiles.map((x, i) => `<span class="fg-ph"><button type="button" class="ft-shot" data-fcam-shot="${i}" aria-label="Open Photo"><img src="${fcamE(x.url)}" alt=""></button><button type="button" class="fg-px" data-fcam-drop="${i}" aria-label="Remove Photo">${ftSvg("x", 14, 2.2)}</button></span>`).join("")}</div>` : ""}
  <div class="fcam-pick"><button type="button" class="fcam-src" data-fcam-take>${ftSvg("photo", 26)}<span>Take Photo</span></button><button type="button" class="fcam-src" data-fcam-phone>${ftSvg("plus", 26)}<span>From Phone</span></button></div>
  <label class="fdoc-f"><span class="fdoc-l">What It Shows</span><input type="text" id="fcam-what" class="fcam-in" maxlength="120" autocomplete="off" autocapitalize="sentences" placeholder="A few words" value="${fcamE(fcamWhat)}"></label>
  <label class="fdoc-f"><span class="fdoc-l">Where</span><input type="text" id="fcam-where" class="fcam-in" maxlength="60" autocomplete="off" autocapitalize="sentences" placeholder="Room or wall" value="${fcamE(fcamWhere)}"></label>
  <button type="button" class="fdoc-tell" role="switch" aria-checked="${fcamTell}" data-fcam-tell><span class="fdoc-tl">Tell the Job Chat</span><span class="fdoc-sw${fcamTell ? " on" : ""}" aria-hidden="true"><i></i></span></button>
  ${uses.length ? `<div class="fcam-uses">${uses.map(([k, t, ic]) => `<button type="button" class="ft-pillb" data-fcam-use="${k}"${fcamBusy ? " disabled" : ""}>${ftSvg(ic, 18)}<span>${t}</span></button>`).join("")}</div>` : ""}
  ${T.length ? `<div class="ft-h"><span>Today on This Job</span><span data-nocase>${T.length}</span></div><div class="fcam-grid" data-fcam-today>${T.map((x) => `<button type="button" class="fcam-ph" data-fcam-photo="${fcamE(x.id)}" aria-label="Open Photo"><img data-pstimg="${fcamE(x.id)}|thumb" alt=""></button>`).join("")}</div>` : ""}`;
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-fcam-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt">Camera</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
<div class="ft-bar"><button type="button" class="ft-primary${has && !fcamBusy ? "" : " idle"}" data-fcam-save${fcamBusy ? " disabled" : ""}><span>${fcamBusy ? "Saving" : "Save Photos"}</span></button></div>
${fcamSheet ? `<div class="ft-scrim${"shot" === fcamSheet ? " dark" : ""}" data-fcam-scrim><div class="ft-sheet${"shot" === fcamSheet ? " bare" : ""}" role="dialog">${fcamSheetHtml()}</div></div>` : ""}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = fcamScroll);
  try {
    "function" == typeof pstFill && pstFill(el);
  } catch (e) {}
}
// ---- taps -------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fcam-page")) return;
  let b;
  if (t.closest("[data-fcam-discard]")) return fcamClear(), void fcamClose();
  if (t.matches("[data-fcam-scrim]") || t.closest("[data-fcam-scrimx]")) return (fcamSheet = ""), (fcamPick = ""), void fcamDraw();
  if (t.closest("[data-fcam-back]")) return void fcamBack();
  if ((b = t.closest("[data-fcam-open]"))) return (fcamSheet = b.dataset.fcamOpen), void fcamDraw();
  if ((b = t.closest("[data-fcam-job]"))) return (fcamPid = b.dataset.fcamJob), (fcamSheet = ""), void fcamDraw();
  if (t.closest("[data-fcam-take]")) return void (fcamFiles.length >= FCAM_MAX ? ftSaid("Eight photos at a time. Save these first") : fcamShoot(!1));
  if (t.closest("[data-fcam-phone]")) return void (fcamFiles.length >= FCAM_MAX ? ftSaid("Eight photos at a time. Save these first") : fcamShoot(!0));
  if ((b = t.closest("[data-fcam-drop]"))) return void fcamDrop(+b.dataset.fcamDrop);
  if ((b = t.closest("[data-fcam-shot]"))) return (fcamSheet = "shot"), (fcamPick = (fcamFiles[+b.dataset.fcamShot] || {}).url || ""), void fcamDraw();
  if (t.closest("[data-fcam-tell]")) return (fcamTell = !fcamTell), void fcamDraw();
  if ((b = t.closest("[data-fcam-use]"))) return void fcamUse(b.dataset.fcamUse);
  if (t.closest("[data-fcam-save]")) return void fcamSave();
  if ((b = t.closest("[data-fcam-photo]"))) {
    const ids = [...document.querySelectorAll("#fcam-page [data-fcam-photo]")].map((x) => x.dataset.fcamPhoto);
    return void ("function" == typeof pstLightbox && pstLightbox(b.dataset.fcamPhoto, ids));
  }
});
document.addEventListener("input", (e) => {
  const t = e.target;
  t && t.closest && t.closest("#fcam-page") && fcamKeep();
});
function fcamCss() {
  if (document.getElementById("fcam-css")) return;
  const s = document.createElement("style");
  (s.id = "fcam-css"), (s.textContent = FCAM_CSS), document.head.appendChild(s);
}
const FCAM_CSS = `
#fcam-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#fcam-page *{box-sizing:border-box}
.fcam-pick{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.fcam-src{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;min-height:96px;border:1px solid var(--fa-rule);border-radius:16px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:700;cursor:pointer;padding:10px}
#fcam-page .fcam-in{width:100%;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;padding:0 14px;outline:none;-webkit-appearance:none;appearance:none}
#fcam-page .fcam-in:focus{border-color:var(--fa-ink)}
.fcam-uses{display:flex;flex-wrap:wrap;gap:8px}
.fcam-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.fcam-ph{aspect-ratio:1;border:0;border-radius:10px;overflow:hidden;background:var(--fa-tint);padding:0;cursor:pointer}
.fcam-ph img{width:100%;height:100%;object-fit:cover;display:block}
#fcam-page .ft-primary.idle{opacity:.55}
#fcam-page .ft-sheet .ft-second{width:100%;margin-top:8px}
#fcam-page .fcam-bad{color:var(--fa-bad,#B3261E)}
`;
