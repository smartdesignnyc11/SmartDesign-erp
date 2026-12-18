/* The field app's Meeting page (Alan, 12-18: "I want to add meeting to the plus sign menu. The menu triggers the
   recording feature"; 12-16: "Another important feature is being able to record our walkthroughs... The PM or I can
   then create reports, tasks, change orders, and punch lists from these recorded meetings").

   What existed: a two-minute voice note in a chat, the office's Meeting Mode (a walk of the task board on a desk) and
   the Meeting Review (a transcript turned into proposals). Nothing recorded a walkthrough on site, and the plus menu
   had no Meeting.

   Design gate (BACKLOG 1.16): no new store, no new list. A recorded walkthrough is a meeting (DB.meetings, kind
   "walk", source "field-recording"), so it is on the office's Meetings list under its job. The sound is kept where
   voice notes and files are kept (putBlob), in parts of five minutes, each saved as it closes, so a dead phone loses
   the last part at most. A photo taken during it is a job photo tied to the meeting (pstAddFile). A task made from a
   moment is a task in the one task list (crCreateTask) with the link back. A transcript, when the speech-to-text
   account is connected, is the meeting's own transcript record (DB.meetText), read by the Meeting Review.

   Designed from what its reader decides (docs/FIELD_APP.md, "The Meeting page"):
   - the person starting it: which job, who is here, start;
   - everyone in the room: is this being recorded (no start without Everyone Knows; the screen says Recording);
   - the person walking, eyes up: is it still recording; a photo; one tap when something is agreed;
   - the PM or Alan afterward: where is it, hear the moment, make the task.
   Who may open a recording: the staff who were there, the job's PM and the owner (the transcript's rule). No money. */
let fmeetOn = !1,
  fmeetUid = "",
  fmeetPid = "",
  fmeetAt = "", // the recording on screen (a meeting's id)
  fmeetWho = new Set(),
  fmeetGuests = [],
  fmeetClientOn = !1,
  fmeetKnows = !1,
  fmeetSheet = "",
  fmeetEdit = "",
  fmeetBig = "",
  fmeetBusy = !1,
  fmeetScroll = 0,
  fmeetLive = null, // the recorder while it runs
  fmeetCam = null; // the camera's stream while its sheet is up
const FMEET_ROLES = ["owner", "pm", "coord", "foreman", "designer", "design_mgr"];
const FMEET_KINDS = [
  ["photo", "Photo"],
  ["task", "Task"],
  ["change", "Change Order"],
  ["punch", "Punch Item"],
];
const FMEET_IC = {
  mic: '<rect x="9" y="3.500" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3"/>',
  play: '<path d="M8 5.500v13l10.500-6.500z"/>',
  pause: '<path d="M8.500 5.500v13M15.500 5.500v13"/>',
  punch: '<rect x="5" y="4.500" width="14" height="16" rx="2"/><path d="M8.500 9.500h7M8.500 13h7M8.500 16.500h4"/>',
  change: '<path d="M7 3.500h7l4 4v13H7z"/><path d="M14 3.500v4h4M9.500 14.500h6M12.500 11.500v6"/>',
};
const fmeetSvg = (k, n, w) => (FMEET_IC[k] ? `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FMEET_IC[k]}</svg>` : ftSvg(k, n, w));
const fmeetKindIc = (k, n) => ("photo" === k ? ftSvg("photo", n) : "task" === k ? ftSvg("check", n) : fmeetSvg(k, n));
const fmeetKindSay = (k) => (FMEET_KINDS.find((x) => x[0] === k) || ["", "Note"])[1];
const fmeetE = (s) => esc(s == null ? "" : s);
const fmeetFirst = (n) => ("function" == typeof tkFirst ? tkFirst(n) : String(n || "").split(" ")[0]);
const fmeetMe = () => ("function" == typeof faMe ? faMe() : currentUser()) || {};
const fmeetMay = () => FMEET_ROLES.includes(role());
const fmeetJobs = () => {
  try {
    return faJobs(fmeetMe());
  } catch (e) {
    return [];
  }
};
const fmeetJob = () => (DB.projects || []).find((p) => p.id === fmeetPid) || null;
const fmeetJobName = (p) => (p ? ("function" == typeof msgJobName ? msgJobName(p) : p.name || p.address || "") : "");
const fmeetHere = () => ("function" == typeof fgHere ? fgHere() : "");
const fmeetPartLen = () => Math.max(1e3, +window.fmeetPartMs || 3e5); // five minutes a part
const fmeetLead = () => (null == window.fmeetLeadSec ? 10 : Math.max(0, +window.fmeetLeadSec || 0)); // a moment plays from ten seconds before
// minutes and seconds (hours past the first)
const fmeetDur = (s) => {
  s = Math.max(0, Math.floor(+s || 0));
  const h = Math.floor(s / 3600),
    m = Math.floor((s % 3600) / 60),
    ss = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${ss}` : `${m}:${ss}`;
};
// the job's people, the person recording first
function fmeetPeople(p) {
  const me = fmeetMe();
  let L = [];
  try {
    L = p && "function" == typeof fpPeople ? fpPeople(p) : [];
  } catch (e) {}
  L = L.filter((u) => u.id !== me.id);
  return (me.id ? [me] : []).concat(L);
}
const fmeetClient = (p) => {
  const c = p && p.clientId ? (DB.clients || []).find((x) => x.id === p.clientId) : null;
  return (c && c.name) || "";
};
const fmeetOf = (id) => (DB.meetings || []).find((m) => m.id === id && "walk" === m.kind && m.rec) || null;
// who may open a recording: the staff who were there, the job's PM and the owner
function fmeetCan(m, u) {
  const me = u || fmeetMe();
  if (!m || !m.rec || !me.id) return !1;
  if ("owner" === me.role) return !0;
  if (m.rec.by === me.id || (m.rec.members || []).includes(me.id)) return !0;
  try {
    const p = (DB.projects || []).find((x) => x.id === m.projectId),
      pm = p && "function" == typeof tkJobPm ? tkJobPm(p) : null;
    return !!(pm && pm.id === me.id);
  } catch (e) {
    return !1;
  }
}
// the job's recordings this person may open, newest first
function fmeetRecs(p) {
  if (!p) return [];
  return (DB.meetings || [])
    .filter((m) => "walk" === m.kind && m.rec && m.projectId === p.id && m.endedAt && fmeetCan(m))
    .sort((a, b) => String(b.startedAt || "").localeCompare(String(a.startedAt || "")));
}
// a recording a phone left open (it died, the page was closed): what was saved is the meeting
function fmeetSweep() {
  let n = 0;
  (DB.meetings || []).forEach((m) => {
    if ("walk" !== m.kind || !m.rec || m.endedAt || (fmeetLive && fmeetLive.mid === m.id)) return;
    if (m.rec.by !== fmeetMe().id) return;
    const P = m.rec.parts || [];
    m.rec.dur = P.reduce((s, x) => Math.max(s, (+x.from || 0) + (+x.dur || 0)), 0);
    m.rec.cut = !0;
    m.endedAt = appNowIso();
    m.status = "ended";
    m.summary = fmeetSummary(m);
    n++;
  });
  n && save();
}
const fmeetSummary = (m) => {
  const K = m.rec.marks || [],
    n = (k) => K.filter((x) => x.kind === k).length,
    bits = [`${fmeetDur(m.rec.dur)} recorded`];
  n("photo") && bits.push(`${n("photo")} ${1 === n("photo") ? "photo" : "photos"}`);
  K.length - n("photo") && bits.push(`${K.length - n("photo")} ${1 === K.length - n("photo") ? "moment" : "moments"} marked`);
  return bits.join(", ") + (m.rec.cut ? ". The recording stopped before it was ended." : ".");
};
// ---- open, close ------------------------------------------------------------------------------------------------------
function fmeetOpen(o) {
  const O = o || {},
    me = fmeetMe(),
    jobs = fmeetJobs();
  if (!me.id) return null;
  if (!fmeetMay()) return toast("Meetings are recorded by a foreman or the office"), null;
  "function" == typeof mtInit && mtInit();
  (fmeetOn = !0), (fmeetUid = me.id), (fmeetSheet = ""), (fmeetEdit = ""), (fmeetBig = ""), (fmeetBusy = !1), (fmeetScroll = 0);
  if (!fmeetLive) {
    fmeetAt = "";
    const want = O.pid || fmeetHere() || (S && S.id) || "";
    fmeetPid = jobs.some((p) => p.id === want) ? want : jobs.some((p) => p.id === fmeetPid) ? fmeetPid : (jobs[0] || {}).id || "";
    fmeetFormClear();
    fmeetSweep();
    if (O.meeting || O.at) {
      const m = fmeetOf(O.meeting || O.at);
      m && fmeetCan(m) && ((fmeetAt = m.id), (fmeetPid = m.projectId || fmeetPid));
    }
  }
  ftCss(), "function" == typeof fgCss && fgCss(), "function" == typeof fdocCss && fdocCss(), fmeetCss();
  fmeetToastDown();
  try {
    "function" == typeof faDraw && ((faSheetOn = !1), (faMenuOn = !1), faDraw());
  } catch (e) {}
  let el = document.getElementById("fmeet-page");
  el || ((el = document.createElement("div")), (el.id = "fmeet-page"), el.setAttribute("role", "dialog"), el.setAttribute("aria-modal", "true"), document.body.appendChild(el));
  document.body.classList.add("ft-open");
  fmeetDraw();
  return el;
}
function fmeetFormClear() {
  fmeetWho = new Set([fmeetMe().id].filter(Boolean));
  (fmeetGuests = []), (fmeetClientOn = !1), (fmeetKnows = !1);
}
function fmeetClose() {
  if (fmeetLive) return; // a running recording is ended first (fmeetBack asks)
  fmeetCamOff();
  fmeetPlayStop();
  const el = document.getElementById("fmeet-page");
  el && el.remove();
  document.getElementById("ft-page") || document.getElementById("fg-page") || document.getElementById("fdoc-page") || document.getElementById("fdl-page") || document.body.classList.remove("ft-open");
  (fmeetOn = !1), (fmeetAt = ""), (fmeetSheet = ""), (fmeetEdit = ""), (fmeetBig = "");
  document.getElementById("toast")?.getAttribute("data-plain") && fmeetToastDown();
  try {
    render();
  } catch (e) {}
}
function fmeetBack() {
  if ("cam" === fmeetSheet) return void fmeetCamClose();
  if (fmeetSheet) return (fmeetSheet = ""), (fmeetEdit = ""), (fmeetBig = ""), void fmeetDraw();
  if (fmeetLive) return (fmeetSheet = "leave"), void fmeetDraw();
  if (fmeetAt) return fmeetPlayStop(), (fmeetAt = ""), (fmeetScroll = 0), void fmeetDraw();
  fmeetClose();
}
// the page's short line goes above the bottom bar's button; a recording's page has no bar, so there it stays at the bottom
// and never covers Back
"undefined" != typeof TOAST_PLACES && TOAST_PLACES.push((t) => !!(fmeetOn && document.getElementById("fmeet-page") && !document.getElementById("ft-page") && (fmeetLive || !fmeetAt) && (t.classList.add("toast-up"), !0)));
const fmeetSaid = (m) => ftSaid(m);
function fmeetToastDown() {
  try {
    const tt = document.getElementById("toast");
    tt && (DOMTokenList.prototype.remove.call(tt.classList, "on", "act", "toast-up"), clearTimeout(tt._t));
  } catch (e) {}
}
// the task page closes over this one: the page is still open underneath
if ("function" == typeof ftClose) {
  const base = ftClose;
  ftClose = function () {
    const r = base.apply(this, arguments);
    fmeetOn && document.getElementById("fmeet-page") && (document.body.classList.add("ft-open"), fmeetDraw());
    return r;
  };
}
// ---- the recorder -------------------------------------------------------------------------------------------------------
// how far in the recording is, in milliseconds: a timer on this device, never stored as a date
const fmeetEl = () => (fmeetLive ? fmeetLive.acc + (fmeetLive.paused ? 0 : performance.now() - fmeetLive.t0) : 0);
const fmeetCanRecord = () => !!(window.MediaRecorder && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
function fmeetPartStart() {
  const R = fmeetLive;
  if (!R || !R.stream) return;
  let mr;
  try {
    mr = new MediaRecorder(R.stream, { audioBitsPerSecond: 32e3 });
  } catch (e) {
    mr = new MediaRecorder(R.stream);
  }
  const chunks = [],
    from = fmeetEl();
  mr.ondataavailable = (e) => e.data && e.data.size && chunks.push(e.data);
  mr.onstop = () => {
    const job = fmeetPartSave(R.mid, chunks, from / 1e3, (null == mr._to ? fmeetEl() : mr._to) / 1e3, mr.mimeType || "audio/webm");
    R.saves.push(job);
  };
  mr.start(1e3);
  (R.mr = mr), (R.partFrom = from);
}
// one part of the sound, saved: the blob to the store, the part on the meeting
async function fmeetPartSave(mid, chunks, from, to, mime) {
  const m = fmeetOf(mid);
  if (!m || !chunks.length || to - from < 0.2) return;
  const blob = new Blob(chunks, { type: mime }),
    id = uid("mtp"),
    url = await new Promise((res) => {
      const fr = new FileReader();
      (fr.onload = () => res(String(fr.result || ""))), (fr.onerror = () => res("")), fr.readAsDataURL(blob);
    });
  if (!url) return;
  try {
    await putBlob(id, url);
  } catch (e) {
    console.warn("meeting part", e);
  }
  (m.rec.parts = m.rec.parts || []).push({ id: id, from: r2(from), dur: r2(to - from), mime: String(mime).split(";")[0] });
  m.rec.parts.sort((a, b) => a.from - b.from);
  m.rec.dur = Math.max(+m.rec.dur || 0, r2(to));
  save();
}
// close this part and open the next on the same microphone
function fmeetPartRoll() {
  const R = fmeetLive;
  if (!R || R.paused || !R.mr) return;
  const old = R.mr;
  old._to = fmeetEl();
  fmeetPartStart();
  try {
    "inactive" !== old.state && old.stop();
  } catch (e) {}
}
function fmeetTick() {
  const R = fmeetLive;
  if (!R) return;
  const c = document.querySelector("#fmeet-page [data-fmeet-clock]");
  c && (c.textContent = fmeetDur(fmeetEl() / 1e3));
  !R.paused && fmeetEl() - R.partFrom >= fmeetPartLen() && fmeetPartRoll();
}
async function fmeetWake() {
  try {
    fmeetLive && navigator.wakeLock && "visible" === document.visibilityState && (fmeetLive.wake = await navigator.wakeLock.request("screen"));
  } catch (e) {}
}
document.addEventListener("visibilitychange", () => {
  fmeetLive && "visible" === document.visibilityState && fmeetWake();
});
async function fmeetStart() {
  const me = fmeetMe(),
    p = fmeetJob();
  if (fmeetBusy || fmeetLive) return;
  if (!p) return void fmeetSaid("Pick the job");
  if (!fmeetKnows) return void fmeetSaid("Tell everyone first");
  if (!fmeetCanRecord()) return void fmeetSaid("This phone cannot record here");
  fmeetBusy = !0;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: !0, noiseSuppression: !0 } });
  } catch (e) {
    fmeetBusy = !1;
    return void fmeetSaid("Allow the microphone");
  }
  const P = fmeetPeople(p).filter((u) => fmeetWho.has(u.id)),
    client = fmeetClientOn ? fmeetClient(p) : "",
    names = P.map((u) => u.name)
      .concat(client ? [client] : [])
      .concat(fmeetGuests),
    m = {
      id: uid("mt"),
      kind: "walk",
      source: "field-recording",
      title: `Walkthrough · ${fmeetJobName(p)}`,
      date: today(),
      startedAt: appNowIso(),
      endedAt: "",
      attendees: names,
      agenda: [],
      screenLog: [],
      changes: [],
      created: [],
      minutes: null,
      decisions: [],
      projectId: p.id,
      clientId: p.clientId || "",
      status: "recording",
      createdAt: today(),
      proposals: [],
      steps: [],
      summary: "",
      presenter: me.name || "",
      presenterUid: me.id || "",
      rec: { by: me.id, told: !0, members: P.map((u) => u.id), client: client, guests: fmeetGuests.slice(), parts: [], marks: [], dur: 0 },
    };
  ("function" == typeof mtInit ? mtInit() : (DB.meetings = DB.meetings || [])).push(m);
  try {
    audit("meeting", m.id, "recording", "", m.startedAt, `${me.name || "Someone"} with ${names.length} here`);
  } catch (e) {}
  save();
  fmeetLive = { mid: m.id, stream: stream, mr: null, acc: 0, t0: performance.now(), paused: !1, lost: !1, partFrom: 0, saves: [], timer: 0, wake: null };
  fmeetPartStart();
  fmeetLive.timer = setInterval(fmeetTick, 250);
  stream.getAudioTracks().forEach((t) => (t.onended = () => fmeetLost()));
  fmeetWake();
  (fmeetBusy = !1), (fmeetScroll = 0);
  fmeetDraw();
}
// the microphone was taken away (a phone call, the permission): what was recorded is kept, and it waits
function fmeetLost() {
  const R = fmeetLive;
  if (!R || R.ending || R.lost) return;
  fmeetPauseSet(!0);
  R.lost = !0;
  const old = R.mr;
  if (old) {
    old._to = fmeetEl();
    try {
      "inactive" !== old.state && old.stop();
    } catch (e) {}
  }
  R.mr = null;
  fmeetDraw();
}
function fmeetPauseSet(on) {
  const R = fmeetLive;
  if (!R || R.paused === on) return;
  if (on) {
    (R.acc = fmeetEl()), (R.paused = !0);
    try {
      R.mr && "recording" === R.mr.state && R.mr.pause();
    } catch (e) {}
  } else {
    (R.t0 = performance.now()), (R.paused = !1);
    try {
      R.mr && "paused" === R.mr.state && R.mr.resume();
    } catch (e) {}
  }
}
async function fmeetPauseTap() {
  const R = fmeetLive;
  if (!R || fmeetBusy) return;
  if (!R.paused) return fmeetPauseSet(!0), void fmeetDraw();
  if (R.lost) {
    fmeetBusy = !0;
    try {
      R.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: !0, noiseSuppression: !0 } });
    } catch (e) {
      fmeetBusy = !1;
      return void fmeetSaid("Allow the microphone");
    }
    fmeetBusy = !1;
    R.stream.getAudioTracks().forEach((t) => (t.onended = () => fmeetLost()));
    (R.lost = !1), (R.t0 = performance.now()), (R.paused = !1);
    fmeetPartStart();
  } else fmeetPauseSet(!1);
  fmeetDraw();
}
async function fmeetEnd() {
  const R = fmeetLive,
    m = R && fmeetOf(R.mid);
  if (!R || R.ending) return;
  (R.ending = !0), (fmeetBusy = !0), (fmeetSheet = "");
  fmeetCamOff();
  const to = fmeetEl();
  (R.acc = to), (R.paused = !0);
  clearInterval(R.timer);
  const mr = R.mr;
  if (mr && "inactive" !== mr.state) {
    mr._to = to;
    await new Promise((res) => {
      const was = mr.onstop;
      mr.onstop = () => {
        was && was();
        res();
      };
      try {
        mr.stop();
      } catch (e) {
        res();
      }
    });
  }
  try {
    await Promise.all(R.saves);
  } catch (e) {}
  try {
    R.stream && R.stream.getTracks().forEach((t) => ((t.onended = null), t.stop()));
  } catch (e) {}
  try {
    R.wake && R.wake.release();
  } catch (e) {}
  fmeetLive = null;
  if (m) {
    m.rec.dur = r2(to / 1e3);
    m.endedAt = appNowIso();
    m.status = "ended";
    m.summary = fmeetSummary(m);
    try {
      audit("meeting", m.id, "recorded", m.startedAt, m.endedAt, m.summary);
    } catch (e) {}
    try {
      "function" == typeof setCurrent && S && S.id !== m.projectId && setCurrent(m.projectId);
      log(`Meeting recorded: ${fmeetDur(m.rec.dur)}`);
    } catch (e) {}
    save();
    fmeetAt = m.id;
  }
  (fmeetBusy = !1), (fmeetScroll = 0);
  fmeetFormClear();
  fmeetDraw();
  fmeetSaid("Meeting saved");
}
// ---- moments ------------------------------------------------------------------------------------------------------------
function fmeetMark(kind) {
  const R = fmeetLive,
    m = R && fmeetOf(R.mid);
  if (!m) return null;
  const k = { id: uid("mk"), t: Math.round(fmeetEl() / 100) / 10, kind: kind, text: "", by: fmeetMe().id || "" };
  m.rec.marks.push(k);
  save();
  return k;
}
const fmeetCur = () => fmeetOf(fmeetLive ? fmeetLive.mid : fmeetAt);
const fmeetMarkOf = (id) => {
  const m = fmeetCur();
  return (m && (m.rec.marks || []).find((k) => k.id === id)) || null;
};
// ---- the camera, inside the page so the recording keeps going -----------------------------------------------------------
async function fmeetCamOpen() {
  if (!fmeetLive) return;
  (fmeetSheet = "cam"), fmeetDraw();
  try {
    fmeetCam = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: !1 });
  } catch (e) {
    fmeetCam = null;
    (fmeetSheet = ""), fmeetDraw();
    return void fmeetSaid("Allow the camera");
  }
  const v = document.getElementById("fmeet-video");
  if (!v || "cam" !== fmeetSheet) return void fmeetCamOff();
  v.srcObject = fmeetCam;
  try {
    await v.play();
  } catch (e) {}
}
function fmeetCamOff() {
  try {
    fmeetCam && fmeetCam.getTracks().forEach((t) => t.stop());
  } catch (e) {}
  fmeetCam = null;
}
function fmeetCamClose() {
  fmeetCamOff();
  (fmeetSheet = ""), fmeetDraw();
}
async function fmeetSnap() {
  const v = document.getElementById("fmeet-video"),
    R = fmeetLive,
    m = R && fmeetOf(R.mid);
  if (!v || !m || fmeetBusy || !v.videoWidth) return;
  const t = Math.round(fmeetEl() / 100) / 10,
    sc = Math.min(1, 1920 / Math.max(v.videoWidth, v.videoHeight)),
    cv = document.createElement("canvas");
  (cv.width = Math.round(v.videoWidth * sc)), (cv.height = Math.round(v.videoHeight * sc));
  cv.getContext("2d").drawImage(v, 0, 0, cv.width, cv.height);
  fmeetBusy = !0;
  v.classList.add("flash"), setTimeout(() => v.classList.remove("flash"), 160);
  try {
    const blob = await new Promise((res) => cv.toBlob(res, "image/jpeg", 0.86)),
      file = new File([blob], `${uid("walk")}.jpg`, { type: "image/jpeg" }),
      rec = await pstAddFile(file, { projectId: m.projectId, source: "meeting", caption: `Walkthrough, ${fmeetDur(t)}`, ref: { kind: "meeting", id: m.id, label: m.title } });
    m.rec.marks.push({ id: uid("mk"), t: t, kind: "photo", text: "", photoId: rec.id, by: fmeetMe().id || "" });
    save();
    const n = document.querySelector("#fmeet-page [data-fmeet-snaps]");
    n && ((n.textContent = String(m.rec.marks.filter((k) => "photo" === k.kind).length)), (n.hidden = !1));
  } catch (e) {
    console.warn("meeting photo", e);
    fmeetSaid("The photo could not be saved");
  }
  fmeetBusy = !1;
}
const fmeetUrls = {};
function fmeetThumbs() {
  document.querySelectorAll("#fmeet-page img[data-fmeet-ph], #meetings-body img[data-fmeet-ph]").forEach((img) => {
    const id = img.dataset.fmeetPh,
      kind = img.dataset.fmeetFull ? "full" : "thumb",
      k = `${kind}:${id}`;
    if (img.getAttribute("src")) return;
    if (fmeetUrls[k]) return void (img.src = fmeetUrls[k]);
    "function" == typeof pstUrl &&
      Promise.resolve(pstUrl(id, kind))
        .then((u) => {
          u && ((fmeetUrls[k] = u), img.isConnected && !img.getAttribute("src") && (img.src = u));
        })
        .catch(() => {});
  });
}
// ---- hearing it -----------------------------------------------------------------------------------------------------------
const fmeetP = { mid: "", audio: null, i: -1, base: 0, pos: 0, urls: {} };
const fmeetPlaying = () => !!(fmeetP.audio && fmeetP.i >= 0 && !fmeetP.audio.paused && !fmeetP.audio.ended);
const fmeetPlayAt = () => (fmeetP.audio && fmeetP.i >= 0 ? fmeetP.base + (fmeetP.audio.currentTime || 0) : fmeetP.pos || 0);
function fmeetPlaySync() {
  const m = fmeetOf(fmeetP.mid) || fmeetCur(),
    at = fmeetPlayAt(),
    on = fmeetPlaying();
  document.querySelectorAll("[data-fmeet-now]").forEach((n) => (n.textContent = fmeetDur(at)));
  document.querySelectorAll("[data-fmeet-seek]").forEach((s) => document.activeElement !== s && (s.value = String(at)));
  document.querySelectorAll("[data-fmeet-play]").forEach((b) => {
    b.setAttribute("aria-pressed", String(on));
    b.setAttribute("aria-label", on ? "Pause" : "Play");
    const ic = b.querySelector("[data-fmeet-pic]");
    ic && ic.dataset.fmeetPic !== (on ? "pause" : "play") && ((ic.dataset.fmeetPic = on ? "pause" : "play"), (ic.innerHTML = fmeetSvg(on ? "pause" : "play", 26)));
  });
  return m;
}
function fmeetPlayStop() {
  try {
    fmeetP.audio && fmeetP.audio.pause();
  } catch (e) {}
  (fmeetP.i = -1), (fmeetP.pos = 0), (fmeetP.mid = "");
}
async function fmeetSeek(mid, sec, play) {
  const m = fmeetOf(mid),
    P = fmeetP,
    parts = (m && m.rec.parts) || [];
  if (!m || !fmeetCan(m)) return;
  if (!parts.length) return void fmeetSaid("No sound was saved");
  sec = Math.max(0, Math.min(+sec || 0, Math.max(0, (+m.rec.dur || 0) - 0.05)));
  let i = 0;
  parts.forEach((x, n) => x.from <= sec + 0.001 && (i = n));
  const part = parts[i];
  if (!P.audio) {
    P.audio = new Audio();
    P.audio.preload = "auto";
    ["timeupdate", "play", "pause"].forEach((ev) => P.audio.addEventListener(ev, fmeetPlaySync));
    P.audio.addEventListener("ended", () => {
      const M = fmeetOf(P.mid),
        nx = M && M.rec.parts[P.i + 1];
      nx ? fmeetSeek(M.id, nx.from, !0) : ((P.pos = 0), (P.i = -1), fmeetPlaySync());
    });
  }
  if (P.mid !== m.id || P.i !== i) {
    let url = P.urls[part.id];
    if (!url) {
      try {
        url = await getBlob(part.id);
      } catch (e) {}
      if (!url) return void fmeetSaid("The sound is not on this phone yet");
      P.urls[part.id] = url;
    }
    P.audio.pause();
    (P.mid = m.id), (P.i = i), (P.base = part.from);
    P.audio.src = url;
    await new Promise((res) => {
      if (P.audio.readyState >= 1) return res();
      const done = () => (P.audio.removeEventListener("loadedmetadata", done), P.audio.removeEventListener("error", done), res());
      P.audio.addEventListener("loadedmetadata", done), P.audio.addEventListener("error", done), setTimeout(done, 3e3);
    });
  }
  try {
    P.audio.currentTime = Math.max(0, sec - part.from);
  } catch (e) {}
  if (play)
    try {
      await P.audio.play();
    } catch (e) {}
  fmeetPlaySync();
}
function fmeetPlayTap(mid) {
  const P = fmeetP;
  if (fmeetPlaying()) return P.audio.pause(), void fmeetPlaySync();
  if (P.audio && P.mid === mid && P.i >= 0 && !P.audio.ended) return void P.audio.play().catch(() => {});
  fmeetSeek(mid, 0, !0);
}
// ---- a task from a moment -------------------------------------------------------------------------------------------------
const fmeetTaskKey = (k) => (k && k.task ? `${k.task.kind}:${k.task.id}:${k.task.pid || ""}` : "");
function fmeetTaskRec(k) {
  try {
    const R = k && k.task && "function" == typeof tkResolve ? tkResolve(fmeetTaskKey(k)) : null;
    return R || null;
  } catch (e) {
    return null;
  }
}
function fmeetTask(mid, kid) {
  const m = fmeetOf(mid),
    k = m && (m.rec.marks || []).find((x) => x.id === kid);
  if (!m || !k || !fmeetCan(m) || "function" != typeof crCreateTask) return;
  if (k.task && fmeetTaskRec(k)) return void fmeetTaskOpen(mid, kid);
  const title = String(k.text || "").trim() || `${fmeetKindSay(k.kind)} from the walkthrough at ${fmeetDur(k.t)}`,
    made = crCreateTask({ title: title, for: `p:${m.projectId}`, notes: "", source: { field: !0, label: `${m.title}, ${fmeetDur(k.t)}`, meeting: m.id, mark: k.id, at: k.t, photoId: k.photoId || "" } });
  if (!made) return;
  k.task = { kind: made.kind, id: made.id, pid: made.projectId || "" };
  try {
    audit("meeting", m.id, "moment-to-task", "", made.id, `${fmeetMe().name || "Someone"}: ${title}`);
  } catch (e) {}
  save();
  try {
    fmeetP.audio && fmeetP.audio.pause();
  } catch (e) {}
  "function" == typeof crOpenTask && crOpenTask(Object.assign({}, made, { fresh: !0 }));
}
function fmeetTaskOpen(mid, kid) {
  const m = fmeetOf(mid),
    k = m && (m.rec.marks || []).find((x) => x.id === kid),
    R = fmeetTaskRec(k);
  if (!R) return void toast("That task is no longer here");
  try {
    fmeetP.audio && fmeetP.audio.pause();
  } catch (e) {}
  "function" == typeof faOn && faOn() && "function" == typeof ftOpen ? ftOpen(R.key) : "function" == typeof crOpenTask && crOpenTask({ kind: k.task.kind, id: k.task.id, projectId: k.task.pid, rec: R.rec });
}
// ---- a change order ask from a moment ----------------------------------------------------------------------------------
// a moment marked Change Order opens the Change Order page with its words; the ask keeps the link back (r.src) and the
// moment keeps the ask (k.co), so one moment makes one ask
const fmeetCoRec = (k) => (k && k.co ? ((DB.field && DB.field.raises) || []).find((r) => r.id === k.co) || null : null);
function fmeetCo(mid, kid) {
  const m = fmeetOf(mid),
    k = m && (m.rec.marks || []).find((x) => x.id === kid);
  if (!m || !k || !fmeetCan(m) || "function" != typeof fcoOpen) return;
  try {
    fmeetP.audio && fmeetP.audio.pause();
  } catch (e) {}
  const r = fmeetCoRec(k);
  if (r) return void fcoOpen({ pid: m.projectId, at: r.id });
  fcoOpen({ pid: m.projectId, text: String(k.text || "").trim() || `Change from the walkthrough at ${fmeetDur(k.t)}`, src: { meeting: m.id, mark: k.id, at: k.t } });
}
// ---- the page ----------------------------------------------------------------------------------------------------------------
// one moment's row: while recording a tap adds words; afterward it plays, and it can become a task
function fmeetMarkHtml(m, k, live) {
  const R = k.task ? fmeetTaskRec(k) : null,
    words = String(k.text || "").trim(),
    main = `<span class="fmeet-kt"><span class="fmeet-t" data-nocase>${fmeetDur(k.t)}</span><span class="fmeet-k">${fmeetKindSay(k.kind)}</span></span>${words ? `<span class="fmeet-w" data-nocase>${fmeetE(words)}</span>` : ""}`,
    ph = k.photoId ? `<img class="fmeet-ph" data-fmeet-ph="${fmeetE(k.photoId)}" alt="">` : "";
  if (live) return `<button type="button" class="fmeet-m" data-fmeet-m="${fmeetE(k.id)}"><span class="fg-ri">${fmeetKindIc(k.kind, 20)}</span><span class="fmeet-mm">${main}</span>${ph}</button>`;
  return `<div class="fmeet-m" data-fmeet-m="${fmeetE(k.id)}"><button type="button" class="fmeet-pl" data-fmeet-mplay="${fmeetE(k.id)}" aria-label="Play">${fmeetSvg("play", 20)}</button><span class="fmeet-mm">${main}${
    R ? `<button type="button" class="fmeet-tk" data-fmeet-mopen="${fmeetE(k.id)}">${ftSvg("check", 16)}<span>Open Task</span></button>` : `<button type="button" class="fmeet-tk mk" data-fmeet-mtask="${fmeetE(k.id)}">${ftSvg("plus", 16)}<span>Make Task</span></button>`
  }${"change" === k.kind && "function" == typeof fcoMay && fcoMay() ? (fmeetCoRec(k) ? `<button type="button" class="fmeet-tk" data-fmeet-mco="${fmeetE(k.id)}">${ftSvg("check", 16)}<span>Open Change Order</span></button>` : `<button type="button" class="fmeet-tk mk" data-fmeet-mco="${fmeetE(k.id)}">${ftSvg("plus", 16)}<span>Make Change Order</span></button>`) : ""}</span>${k.photoId ? `<button type="button" class="fmeet-phb" data-fmeet-big="${fmeetE(k.photoId)}" aria-label="Photo">${ph}</button>` : ""}</div>`;
}
const fmeetWhoLine = (m) => (m.attendees || []).map((n) => `<span data-nocase>${fmeetE(n)}</span>`).join("");
function fmeetDraw() {
  const el = document.getElementById("fmeet-page"),
    me = fmeetMe();
  if (!el) return;
  if (!fmeetOn || !me.id || me.id !== fmeetUid || !("function" == typeof faOn && faOn())) {
    if (fmeetLive) return; // never drops a running recording
    return fmeetClose();
  }
  if ("cam" === fmeetSheet && document.getElementById("fmeet-video")) return; // the camera's picture is not redrawn under it
  const was = el.querySelector(".ft-body");
  was && (fmeetScroll = was.scrollTop);
  const jobs = fmeetJobs(),
    p = fmeetJob(),
    live = fmeetLive ? fmeetOf(fmeetLive.mid) : null,
    rec = !live && fmeetAt ? fmeetOf(fmeetAt) : null;
  fmeetAt && !rec && !live && (fmeetAt = "");
  let body = "",
    bar = "",
    title = "Meeting";
  if (live) {
    const K = (live.rec.marks || []).slice().reverse(),
      paused = fmeetLive.paused;
    body = `<div class="fmeet-live${paused ? " paused" : ""}"><span class="fmeet-dot" aria-hidden="true"></span><span class="fmeet-state" data-fmeet-state>${paused ? "Paused" : "Recording"}</span><span class="fmeet-clock" data-fmeet-clock data-nocase>${fmeetDur(fmeetEl() / 1e3)}</span></div>
    <div class="fg-job" aria-disabled="true">${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fmeetE(fmeetJobName((DB.projects || []).find((x) => x.id === live.projectId)))}</span></div>
    <div class="fmeet-marks">${FMEET_KINDS.map(([k, t]) => `<button type="button" class="fmeet-mk" data-fmeet-mark="${k}">${fmeetKindIc(k, 26)}<span>${t}</span></button>`).join("")}</div>
    ${K.length ? `<div class="ft-h"><span>Moments</span><span data-nocase>${K.length}</span></div><div class="ft-card fmeet-list" data-fmeet-marks>${K.map((k) => fmeetMarkHtml(live, k, !0)).join("")}</div>` : ""}`;
    bar = `<button type="button" class="ft-second" data-fmeet-pause>${paused ? "Resume" : "Pause"}</button><button type="button" class="ft-primary" data-fmeet-end${fmeetBusy ? " disabled" : ""}><span>End Meeting</span></button>`;
  } else if (rec) {
    const K = (rec.rec.marks || []).slice().sort((a, b) => a.t - b.t);
    body = `<div class="fmeet-head"><div class="fmeet-hj" data-nocase>${fmeetE(fmeetJobName((DB.projects || []).find((x) => x.id === rec.projectId)))}</div><div class="fmeet-hs"><span data-nocase>${fmeetE("function" == typeof fpShort ? fpShort(rec.date) : rec.date)}</span><span data-nocase>${fmeetDur(rec.rec.dur)}</span></div><div class="fmeet-hw">${fmeetWhoLine(rec)}</div></div>
    <div class="fmeet-player"><button type="button" class="fmeet-pb" data-fmeet-play aria-pressed="false" aria-label="Play"><span data-fmeet-pic="play">${fmeetSvg("play", 26)}</span></button><div class="fmeet-pr"><input type="range" class="fmeet-seek" data-fmeet-seek min="0" max="${fmeetE(rec.rec.dur || 0)}" step="0.1" value="0" aria-label="Place"><div class="fmeet-pt"><span data-fmeet-now data-nocase>0:00</span><span data-nocase>${fmeetDur(rec.rec.dur)}</span></div></div></div>
    <div class="ft-h"><span>Moments</span>${K.length ? `<span data-nocase>${K.length}</span>` : ""}</div>
    ${K.length ? `<div class="ft-card fmeet-list" data-fmeet-moments>${K.map((k) => fmeetMarkHtml(rec, k, !1)).join("")}</div>` : `<div class="ft-card fmeet-none"><span>No moments were marked</span></div>`}`;
  } else {
    const P = fmeetPeople(p),
      client = fmeetClient(p),
      L = fmeetRecs(p);
    body = `<button type="button" class="fg-job" data-fmeet-open="job"${jobs.length > 1 ? "" : " disabled"}>${ftSvg("pin", 20)}<span class="fg-jn" data-nocase>${fmeetE(fmeetJobName(p))}</span>${jobs.length > 1 ? `<span class="fg-rc">${ftSvg("chev", 16)}</span>` : ""}</button>
    <div class="fdoc-f"><span class="fdoc-l">Who Is Here</span><div class="fmeet-who">${P.map((u) => `<button type="button" class="fmeet-chip${fmeetWho.has(u.id) ? " on" : ""}" data-fmeet-who="${fmeetE(u.id)}" aria-pressed="${fmeetWho.has(u.id)}"><span data-nocase>${fmeetE(fmeetFirst(u.name))}</span></button>`).join("")}${
      client ? `<button type="button" class="fmeet-chip${fmeetClientOn ? " on" : ""}" data-fmeet-client aria-pressed="${fmeetClientOn}"><span data-nocase>${fmeetE(client)}</span></button>` : ""
    }${fmeetGuests.map((n, i) => `<button type="button" class="fmeet-chip on" data-fmeet-guest="${i}" aria-pressed="true"><span data-nocase>${fmeetE(n)}</span>${ftSvg("x", 14)}</button>`).join("")}</div>
    <div class="fmeet-add"><input type="text" id="fmeet-name" class="fmeet-in" maxlength="60" autocomplete="off" autocapitalize="words" placeholder="Someone else's name"><button type="button" class="fmeet-addb" data-fmeet-add>${ftSvg("plus", 18)}<span>Add Name</span></button></div></div>
    <button type="button" class="fdoc-tell" role="switch" aria-checked="${fmeetKnows}" data-fmeet-knows><span class="fdoc-tl">Everyone Knows</span><span class="fdoc-sw${fmeetKnows ? " on" : ""}" aria-hidden="true"><i></i></span></button>
    ${
      L.length
        ? `<div class="ft-h"><span>Recorded</span><span data-nocase>${L.length}</span></div><div class="ft-card fg-rows" data-fmeet-recs>${L.map((m) => {
            const by = (DB.users || []).find((u) => u.id === m.rec.by),
              n = (m.rec.marks || []).length;
            return `<button type="button" class="fg-row" data-fmeet-rec="${fmeetE(m.id)}"><span class="fg-ri">${fmeetSvg("mic", 20)}</span><span class="fg-rm"><span class="fg-rt" data-nocase>${fmeetE("function" == typeof fpShort ? fpShort(m.date) : m.date)}</span><span class="fg-rs"><span data-nocase>${fmeetDur(m.rec.dur)}</span>${by ? `<span data-nocase>${fmeetE(fmeetFirst(by.name))}</span>` : ""}${n ? `<span data-n="${n}">${n} ${1 === n ? "moment" : "moments"}</span>` : ""}</span></span><span class="fg-rc">${ftSvg("chev", 16)}</span></button>`;
          }).join("")}</div>`
        : ""
    }`;
    bar = `<button type="button" class="ft-primary${fmeetKnows ? "" : " idle"}" data-fmeet-start${fmeetBusy ? " disabled" : ""}>${fmeetSvg("mic", 20)}<span>Start Recording</span></button>`;
  }
  const mk = fmeetEdit ? fmeetMarkOf(fmeetEdit) : null;
  el.innerHTML = `<div class="ft-top"><button type="button" class="ft-ib" data-fmeet-back aria-label="Back">${ftSvg("back", 24)}</button><div class="ft-tt"><span class="fg-tt">${title}</span></div><span class="ft-ib" aria-hidden="true"></span></div>
<div class="ft-body">${body}</div>
${bar ? `<div class="ft-bar">${bar}</div>` : ""}
${
  fmeetSheet
    ? `<div class="ft-scrim${"cam" === fmeetSheet || "big" === fmeetSheet ? " dark" : ""}" data-fmeet-scrim><div class="ft-sheet${"cam" === fmeetSheet || "big" === fmeetSheet ? " bare" : ""}" role="dialog">${
        "job" === fmeetSheet
          ? `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">Job</div><div class="fg-list">${jobs.map((j) => `<button type="button" class="fg-opt${j.id === fmeetPid ? " on" : ""}" data-fmeet-job="${fmeetE(j.id)}"><span data-nocase>${fmeetE(fmeetJobName(j))}</span>${j.id === fmeetPid ? ftSvg("check", 20) : ""}</button>`).join("")}</div>`
          : "leave" === fmeetSheet
            ? `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st">Still Recording</div><div class="fmeet-two"><button type="button" class="ft-second" data-fmeet-endnow>End Meeting</button><button type="button" class="ft-primary" data-fmeet-keep>Keep Recording</button></div>`
            : "words" === fmeetSheet && mk
              ? `<div class="ft-sg" aria-hidden="true"></div><div class="ft-st"><span data-nocase>${fmeetDur(mk.t)}</span> <span>${fmeetKindSay(mk.kind)}</span></div><textarea id="fmeet-words" class="fg-ta" rows="2" maxlength="200" placeholder="What was agreed">${fmeetE(mk.text || "")}</textarea><div class="fmeet-two"><button type="button" class="ft-second" data-fmeet-wdrop>Remove</button><button type="button" class="ft-primary" data-fmeet-wsave>Save</button></div>`
              : "cam" === fmeetSheet
                ? `<div class="fmeet-cam"><video id="fmeet-video" playsinline autoplay muted></video><div class="fmeet-camb"><button type="button" class="ft-second" data-fmeet-camx>Done</button><button type="button" class="fmeet-shut" data-fmeet-snap aria-label="Take Photo"><i></i></button><span class="fmeet-snaps" data-fmeet-snaps data-nocase hidden></span></div></div>`
                : "big" === fmeetSheet && fmeetBig
                  ? `<img class="fg-big" data-fmeet-ph="${fmeetE(fmeetBig)}" data-fmeet-full="1" alt=""><button type="button" class="ft-second" data-fmeet-scrimx>Close</button>`
                  : ""
      }</div></div>`
    : ""
}`;
  const b = el.querySelector(".ft-body");
  b && (b.scrollTop = fmeetScroll);
  fmeetThumbs();
  rec && fmeetPlaySync();
  const ta = document.getElementById("fmeet-words");
  ta && "function" == typeof ftGrow && ftGrow(ta);
}
// ---- taps ---------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t) return;
  let b;
  // the office's meeting page: the same player and the same moments
  if ((b = t.closest("#meetings-body [data-fmeet-oplay]"))) return void fmeetPlayTap(b.dataset.fmeetOplay);
  if ((b = t.closest("#meetings-body [data-fmeet-omark]"))) {
    const m = fmeetOf(b.dataset.fmeetOmeet),
      k = m && (m.rec.marks || []).find((x) => x.id === b.dataset.fmeetOmark);
    return void (k && fmeetSeek(m.id, Math.max(0, k.t - fmeetLead()), !0));
  }
  if (!t.closest("#fmeet-page")) return;
  if ("cam" !== fmeetSheet && (t.matches("[data-fmeet-scrim]") || t.closest("[data-fmeet-scrimx]"))) return void fmeetBack();
  if (t.closest("[data-fmeet-back]")) return void fmeetBack();
  if ((b = t.closest("[data-fmeet-open]"))) return (fmeetSheet = b.dataset.fmeetOpen), void fmeetDraw();
  if ((b = t.closest("[data-fmeet-job]"))) return (fmeetPid = b.dataset.fmeetJob), (fmeetSheet = ""), (fmeetScroll = 0), fmeetFormClear(), void fmeetDraw();
  if ((b = t.closest("[data-fmeet-who]"))) {
    const id = b.dataset.fmeetWho;
    if (id === fmeetMe().id) return; // the person recording is always here
    fmeetWho.has(id) ? fmeetWho.delete(id) : fmeetWho.add(id);
    return void fmeetDraw();
  }
  if (t.closest("[data-fmeet-client]")) return (fmeetClientOn = !fmeetClientOn), void fmeetDraw();
  if ((b = t.closest("[data-fmeet-guest]"))) return fmeetGuests.splice(+b.dataset.fmeetGuest, 1), void fmeetDraw();
  if (t.closest("[data-fmeet-add]")) return void fmeetAddName();
  if (t.closest("[data-fmeet-knows]")) return (fmeetKnows = !fmeetKnows), void fmeetDraw();
  if (t.closest("[data-fmeet-start]")) return void fmeetStart();
  if ((b = t.closest("[data-fmeet-rec]"))) {
    const m = fmeetOf(b.dataset.fmeetRec);
    return void (m && fmeetCan(m) && ((fmeetAt = m.id), (fmeetScroll = 0), fmeetDraw()));
  }
  if ((b = t.closest("[data-fmeet-mark]"))) {
    if ("photo" === b.dataset.fmeetMark) return void fmeetCamOpen();
    return fmeetMark(b.dataset.fmeetMark), void fmeetDraw();
  }
  if (t.closest("[data-fmeet-snap]")) return void fmeetSnap();
  if (t.closest("[data-fmeet-camx]")) return void fmeetCamClose();
  if (t.closest("[data-fmeet-pause]")) return void fmeetPauseTap();
  if (t.closest("[data-fmeet-end]") || t.closest("[data-fmeet-endnow]")) return void fmeetEnd();
  if (t.closest("[data-fmeet-keep]")) return (fmeetSheet = ""), void fmeetDraw();
  if (t.closest("[data-fmeet-wsave]") || t.closest("[data-fmeet-wdrop]")) {
    const k = fmeetMarkOf(fmeetEdit),
      m = fmeetCur(),
      ta = document.getElementById("fmeet-words");
    if (k && m) {
      if (t.closest("[data-fmeet-wdrop]")) "photo" === k.kind ? (k.text = "") : (m.rec.marks = m.rec.marks.filter((x) => x.id !== k.id));
      else k.text = String((ta && ta.value) || "").replace(/\s+/g, " ").trim().slice(0, 200);
      save();
    }
    return (fmeetSheet = ""), (fmeetEdit = ""), void fmeetDraw();
  }
  if (t.closest("[data-fmeet-play]")) return void (fmeetAt && fmeetPlayTap(fmeetAt));
  if ((b = t.closest("[data-fmeet-mplay]"))) {
    const k = fmeetMarkOf(b.dataset.fmeetMplay);
    return void (k && fmeetSeek(fmeetAt, Math.max(0, k.t - fmeetLead()), !0));
  }
  if ((b = t.closest("[data-fmeet-mtask]"))) return void fmeetTask(fmeetAt, b.dataset.fmeetMtask);
  if ((b = t.closest("[data-fmeet-mco]"))) return void fmeetCo(fmeetAt, b.dataset.fmeetMco);
  if ((b = t.closest("[data-fmeet-mopen]"))) return void fmeetTaskOpen(fmeetAt, b.dataset.fmeetMopen);
  if ((b = t.closest("[data-fmeet-big]"))) return (fmeetBig = b.dataset.fmeetBig), (fmeetSheet = "big"), void fmeetDraw();
  // while recording, a tap on a moment adds words
  if (fmeetLive && (b = t.closest("button[data-fmeet-m]"))) return (fmeetEdit = b.dataset.fmeetM), (fmeetSheet = "words"), void fmeetDraw();
});
function fmeetAddName() {
  const i = document.getElementById("fmeet-name"),
    n = String((i && i.value) || "").replace(/\s+/g, " ").trim().slice(0, 60);
  if (!n) return void (i && i.focus());
  fmeetGuests.some((x) => x.toLowerCase() === n.toLowerCase()) || fmeetGuests.push(n);
  fmeetDraw();
}
document.addEventListener("keydown", (e) => {
  "Enter" === e.key && e.target && "fmeet-name" === e.target.id && (e.preventDefault(), fmeetAddName());
});
document.addEventListener("input", (e) => {
  const t = e.target;
  if (!t || !t.matches) return;
  if (t.matches("[data-fmeet-seek]")) {
    const mid = t.dataset.fmeetSeek || fmeetAt;
    return void (mid && fmeetSeek(mid, +t.value || 0, fmeetPlaying()));
  }
  "fmeet-words" === t.id && "function" == typeof ftGrow && ftGrow(t);
});
// ---- the office's meeting page: the recording and its moments, for the people who may open it -----------------------------------
function fmeetOfficeHtml(m) {
  const by = (DB.users || []).find((u) => u.id === m.rec.by),
    K = (m.rec.marks || []).slice().sort((a, b) => a.t - b.t),
    head = `<div class="hd"><h3>Recording</h3><span class="grow"></span><span class="small muted">${esc(fmeetDur(m.rec.dur))}${by ? ` · recorded by ${esc(by.name)}` : ""}</span></div>`;
  if (!fmeetCan(m, "function" == typeof tdyMe ? tdyMe() : null)) return `<div class="card" data-fmeet-office>${head}<div class="small muted">Open to the people who were there, the job's PM and the owner.</div></div>`;
  return `<div class="card" data-fmeet-office>${head}
  <div class="row" style="gap:10px;align-items:center;margin-bottom:10px"><button type="button" class="btn sm" data-fmeet-oplay="${esc(m.id)}" data-fmeet-play aria-pressed="false" aria-label="Play"><span data-fmeet-pic="play">${fmeetSvg("play", 16)}</span></button><input type="range" data-fmeet-seek="${esc(m.id)}" min="0" max="${esc(m.rec.dur || 0)}" step="0.1" value="0" aria-label="Place" style="flex:1;min-width:0"><span class="small muted"><span data-fmeet-now>0:00</span> / ${esc(fmeetDur(m.rec.dur))}</span></div>
  ${
    K.length
      ? `<table class="tbl"><thead><tr><th style="width:70px">Time</th><th style="width:120px">Moment</th><th>Words</th><th style="width:150px">Task</th><th style="width:64px"></th></tr></thead><tbody>${K.map((k) => {
          const R = k.task ? fmeetTaskRec(k) : null;
          return `<tr><td><button type="button" class="btn sm ghost" data-fmeet-omark="${esc(k.id)}" data-fmeet-omeet="${esc(m.id)}">${esc(fmeetDur(k.t))}</button></td><td>${esc(fmeetKindSay(k.kind))}</td><td>${esc(k.text || "")}</td><td>${R ? esc(`${R.x.title}`.slice(0, 60)) : ""}</td><td>${k.photoId ? `<img data-fmeet-ph="${esc(k.photoId)}" alt="" style="width:48px;height:48px;object-fit:cover;border-radius:6px">` : ""}</td></tr>`;
        }).join("")}</tbody></table>`
      : `<div class="small muted">No moments were marked.</div>`
  }
  ${m.rec.cut ? `<div class="small muted" style="margin-top:8px">The recording stopped before it was ended. What was saved is here.</div>` : ""}</div>`;
}
if ("function" == typeof mtMeetingHtml) {
  const base = mtMeetingHtml;
  mtMeetingHtml = function (m) {
    const h = base.apply(this, arguments);
    if (!m || "walk" !== m.kind || !m.rec) return h;
    const card = fmeetOfficeHtml(m),
      at = String(h).indexOf('<div class="card');
    return at >= 0 ? h.slice(0, at) + card + h.slice(at) : h + card;
  };
}
if ("function" == typeof renderMeetings) {
  const base = renderMeetings;
  renderMeetings = function () {
    const r = base.apply(this, arguments);
    try {
      document.querySelector("#meetings-body [data-fmeet-office]") && (fmeetThumbs(), fmeetPlaySync());
    } catch (e) {}
    return r;
  };
}
function fmeetCss() {
  if (document.getElementById("fmeet-css")) return;
  const s = document.createElement("style");
  (s.id = "fmeet-css"), (s.textContent = FMEET_CSS), document.head.appendChild(s);
}
const FMEET_CSS = `
#fmeet-page{position:fixed;inset:0;z-index:64;background:var(--fa-ground,#F4F4F2);color:var(--fa-ink,#0E0E0E);display:flex;flex-direction:column;font-size:16px}
#fmeet-page *{box-sizing:border-box}
#fmeet-page div.fg-job{cursor:default}
.fmeet-who{display:flex;flex-wrap:wrap;gap:8px}
.fmeet-chip{display:inline-flex;align-items:center;gap:6px;min-height:44px;border:1px solid var(--fa-rule);border-radius:22px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:600;padding:0 16px;cursor:pointer;max-width:100%}
.fmeet-chip>span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fmeet-chip.on{border-color:var(--fa-primary);background:var(--fa-primary);color:var(--fa-on-primary)}
.fmeet-add{display:flex;gap:8px;margin-top:4px}
#fmeet-page .fmeet-in{flex:1;min-width:0;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:17px;padding:0 14px;outline:none}
#fmeet-page .fmeet-in:focus{border-color:var(--fa-ink)}
.fmeet-addb{flex:none;display:inline-flex;align-items:center;gap:6px;min-height:52px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:15px;font-weight:600;padding:0 14px;cursor:pointer;white-space:nowrap}
#fmeet-page .ft-primary{display:flex;align-items:center;justify-content:center;gap:8px}
#fmeet-page .ft-primary.idle{opacity:.55}
.fmeet-live{display:flex;align-items:center;gap:10px;min-height:92px;border-radius:14px;background:var(--fa-bad,#B3261E);color:#fff;padding:0 18px}
.fmeet-live.paused{background:var(--fa-ink2,#555)}
.fmeet-dot{flex:none;width:14px;height:14px;border-radius:7px;background:#fff;animation:fmeet-blink 1.2s ease-in-out infinite}
.fmeet-live.paused .fmeet-dot{animation:none;opacity:.5}
@keyframes fmeet-blink{50%{opacity:.25}}
@media (prefers-reduced-motion:reduce){.fmeet-dot{animation:none}}
.fmeet-state{flex:1;min-width:0;font-size:20px;font-weight:700}
.fmeet-clock{flex:none;font-size:34px;font-weight:700;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.fmeet-marks{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.fmeet-mk{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;min-height:96px;border:1px solid var(--fa-rule);border-radius:14px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;font-weight:700;line-height:1.2;text-align:center;padding:8px;cursor:pointer}
.fmeet-mk:active{background:var(--fa-tint)}
.fmeet-mk>svg{color:var(--fa-ink2)}
.fmeet-list{padding:0 14px}
.fmeet-m{display:flex;align-items:center;gap:12px;width:100%;border:0;border-bottom:1px solid var(--fa-rule);border-radius:0;background:none;color:var(--fa-ink);font:inherit;text-align:left;padding:12px 0}
button.fmeet-m{cursor:pointer}
.fmeet-m:last-child{border-bottom:0}
.fmeet-mm{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:4px}
.fmeet-kt{display:flex;align-items:baseline;gap:8px}
.fmeet-t{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}
.fmeet-k{font-size:15px;font-weight:600;color:var(--fa-ink2)}
.fmeet-w{font-size:16px;line-height:1.35;overflow-wrap:anywhere}
.fmeet-ph{flex:none;width:52px;height:52px;border-radius:10px;object-fit:cover;background:var(--fa-tint);display:block}
.fmeet-phb{flex:none;border:0;padding:0;background:none;border-radius:10px;cursor:pointer}
.fmeet-pl{flex:none;width:44px;height:44px;border:1px solid var(--fa-rule);border-radius:22px;background:var(--fa-card);color:var(--fa-ink);display:flex;align-items:center;justify-content:center;cursor:pointer}
.fmeet-tk{display:inline-flex;align-items:center;gap:6px;min-height:36px;border:1px solid var(--fa-rule);border-radius:18px;background:var(--fa-ground);color:var(--fa-ink);font:inherit;font-size:14px;font-weight:600;padding:0 12px;cursor:pointer;margin-top:2px}
.fmeet-tk:not(.mk){border-color:transparent;background:var(--fa-tint);color:var(--fa-ok,#1B6B3A)}
.fmeet-none{padding:16px 14px;font-size:16px;color:var(--fa-ink2)}
.fmeet-head{display:flex;flex-direction:column;gap:4px;padding:0 2px}
.fmeet-hj{font-size:22px;line-height:1.25;font-weight:700;letter-spacing:-.01em;overflow-wrap:anywhere}
.fmeet-hs,.fmeet-hw{display:flex;flex-wrap:wrap;gap:0 6px;font-size:15px;color:var(--fa-ink2)}
.fmeet-hs>span+span::before,.fmeet-hw>span+span::before{content:"\\00b7";margin-right:6px;color:var(--fa-ink3)}
.fmeet-player{display:flex;align-items:center;gap:12px;background:var(--fa-card);border-radius:14px;padding:12px 14px}
.fmeet-pb{flex:none;width:56px;height:56px;border:0;border-radius:28px;background:var(--fa-primary);color:var(--fa-on-primary);display:flex;align-items:center;justify-content:center;cursor:pointer}
.fmeet-pb>span{display:flex}
.fmeet-pr{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px}
.fmeet-seek{width:100%;min-height:32px;accent-color:var(--fa-ink);margin:0}
.fmeet-pt{display:flex;justify-content:space-between;font-size:13px;color:var(--fa-ink2);font-variant-numeric:tabular-nums}
.fmeet-two{display:flex;gap:10px}
.fmeet-two>*{flex:1}
.fmeet-cam{display:flex;flex-direction:column;gap:14px;width:100vw;max-width:100%;padding:0 12px}
.fmeet-cam video{width:100%;max-height:68vh;border-radius:14px;background:#000;object-fit:cover;display:block}
.fmeet-cam video.flash{opacity:.35}
.fmeet-camb{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:12px}
.fmeet-camb .ft-second{justify-self:start;flex:none;padding:0 18px}
.fmeet-shut{width:76px;height:76px;border:4px solid #fff;border-radius:38px;background:none;padding:4px;cursor:pointer}
.fmeet-shut i{display:block;width:100%;height:100%;border-radius:50%;background:#fff}
.fmeet-snaps{justify-self:end;min-width:36px;height:36px;border-radius:18px;background:#fff;color:#111;font-size:15px;font-weight:700;display:flex;align-items:center;justify-content:center;padding:0 10px}
.fmeet-snaps[hidden]{display:none}
`;
