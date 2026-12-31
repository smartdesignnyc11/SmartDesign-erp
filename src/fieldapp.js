/*<<fieldapp.js>>*/
/* ==== the field app's frame (lane FA1, Alan 12-17: docs/FIELD_APP_PLAN.md "Build order", mock-ups 1, 6a, 19, 19a) =====
   Alan, 12-17: the field team's and the messaging parts of the ERP become their own phone app, a simple front over this
   same single-file app. "For now, don't remove anything from the main platform": everything here sits behind one
   switch (faOn), and with it off nothing here draws and nothing of the platform changes.

   What the frame is. A header (the menu, or Back on a page it hosts, and the title), Home (the person's assistant pinned
   first, then their chats), Projects, a small Settings (the look) and the five-item bar (Chats, Projects, the plus that
   opens Create, Clock, To Do). Every other page is the platform's own page, drawn between the header and the bar with a
   Back that returns where the person came from; the platform's own phone bars are hidden while the switch is on, so
   there is one bar, not two.

   The three looks (Alan 12-17): White and Black (the default: the main platform's html.mono values), Ink and Paper,
   Blue. Every color the frame draws is a named variable (--fa-*); the person's choice rides on their user record
   (u.faLook) through save(); on the hosted copy a field person's choice travels in their own row (cloudMineKeep, src/app.js).

   Design gate (BACKLOG §1.16, recorded in docs/LANES.md): the frame extends the message thread list (msgThreadsFor,
   msgRowsOf, msgUnread: one question, one number), the job list (the jobs the person may open: tdyActiveJobs and, for
   the field, the job's crew list msgFieldJob, the rule msgNewThread uses) and the existing pages. One new menu, FA_BAR
   and FA_MENU, used only while the switch is on; MENU[role] stays the main platform's menu. No new store, list or queue.
   Suite: tests/field_app_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
const FA_KEY = "sd.fieldapp";
// the switch: the person turned it on (here, or by a link with field=1, which keeps it), on a phone, signed in, not a client
// field=1 turns it on, field=0 turns it off; the link's word is then taken out of the address, so a reload keeps the
// person's own choice (Use the Full Platform stays off). faMem holds it where the browser keeps no storage.
let faMem = null;
(function faFromLink() {
  const m = /[?&]field=([01])(&|$)/.exec(location.search || "");
  if (!m) return;
  faMem = "1" === m[1];
  try {
    faMem ? localStorage.setItem(FA_KEY, "1") : localStorage.removeItem(FA_KEY);
  } catch (e) {}
  try {
    const q = (location.search || "").replace(/^\?/, "").split("&").filter((x) => x && !/^field=/.test(x)).join("&");
    history.replaceState(history.state, "", location.pathname + (q ? "?" + q : "") + location.hash);
  } catch (e) {}
})();
// The field app on its own (Alan, 12-30: "we need to separate the field app from the erp until we perfect it"). A build
// packaged as the field app (platform/field_test_site.py sets SD_FIELD_ONLY in the page) IS the field app: it is on for
// every person who can use it, at every screen width, with no switch and no way into the platform. The platform's
// build never has the word set, so nothing changes there (field.keepMain).
const faOnly = () => {
  try {
    return !0 === window.SD_FIELD_ONLY;
  } catch (e) {
    return !1;
  }
};
// who the field app is for: the firm's own people (not a client, not the acquisitions workspace)
const faCan = (u) => !!(u && u.id && u.role && "client" !== u.role && !u.clientId && !/^mb_/.test(String(u.role)));
function faFlag() {
  if (faOnly()) return !0;
  if (null !== faMem) return faMem;
  try {
    return "1" === localStorage.getItem(FA_KEY);
  } catch (e) {
    return !1;
  }
}
// the way out (Alan: nothing is removed from the main platform): the platform's own bars and menu come back
function faLeave() {
  if (faOnly()) return;
  faMem = !1;
  try {
    localStorage.removeItem(FA_KEY);
  } catch (e) {}
  (faHist = []), (faScr = "home"), (faHostView = ""), (faHostTitle = ""), (faMenuOn = !1), (faSheetOn = !1), (faUid = "");
  render();
  toast("You are on the full platform. A link with field=1 opens the field app again");
}
function faMe() {
  try {
    return ("function" == typeof currentUser && currentUser()) || null;
  } catch (e) {
    return null;
  }
}
function faOn() {
  if (!faFlag()) return !1;
  try {
    if (!faOnly() && !(vw() <= 760)) return !1;
  } catch (e) {
    return !1;
  }
  const u = faMe();
  if (!faCan(u)) return !1;
  if (document.getElementById("signin")?.classList.contains("on")) return !1;
  return "mb" !== (DB && DB.workspace);
}
const faMay = (v) => (ROLE_VIEWS[role()] || []).includes(v);

// ---- the looks: named colors only ---------------------------------------------------------------------------------
const FA_LOOKS = [
  ["mono", "White and Black"],
  ["paper", "Ink and Paper"],
  ["blue", "Blue"],
];
const faLookOf = (u) => (FA_LOOKS.some((x) => x[0] === (u && u.faLook)) ? u.faLook : "mono");
function faSetLook(name, open) {
  const u = faMe();
  if (!u || !FA_LOOKS.some((x) => x[0] === name)) return !1;
  const was = faLookOf(u);
  if (was === name) return !0;
  u.faLook = name;
  try {
    "function" == typeof audit && audit("user", u.id, "field app look", was, name);
  } catch (e) {}
  save();
  faApplyLook();
  render();
  toast(`Look: ${FA_LOOKS.find((x) => x[0] === name)[1]}`, open || (() => faGoOwn("settings")));
  return !0;
}
function faApplyLook() {
  const b = document.body,
    lk = faLookOf(faMe());
  FA_LOOKS.forEach(([k]) => b.classList.toggle("fa-look-" + k, k === lk));
}

// ---- icons: line-drawn, from the mock-ups ---------------------------------------------------------------------------
const FA_IC = {
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
  compose: '<path d="M12 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-6"/><path d="M17.5 3.5l3 3L12 15l-3.5.5L9 12z"/>',
  chats: '<path d="M4 6a2 2 0 012-2h12a2 2 0 012 2v9a2 2 0 01-2 2h-7l-4.5 3.5V17H6a2 2 0 01-2-2z"/>',
  projects: '<path d="M3.5 7.5a2 2 0 012-2h4l2 2.5h7a2 2 0 012 2V17a2 2 0 01-2 2h-13a2 2 0 01-2-2z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  todo: '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>',
  spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
  hours: '<path d="M12 8v4l3 2"/><circle cx="12" cy="12" r="8"/>',
  material: '<path d="M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8"/>',
  delivery: '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="1.8"/><circle cx="17" cy="18" r="1.8"/>',
  receipt: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6"/>',
  co: '<path d="M7 3h7l5 5v13H7zM14 3v5h5M10 14.5h6M13 11.5v6"/>',
  safety: '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/>',
  language: '<path d="M4 12h16M12 4c3 3 3 13 0 16M12 4c-3 3-3 13 0 16"/><circle cx="12" cy="12" r="8"/>',
  settings: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
  signout: '<path d="M14 4h5v16h-5M10 8l-4 4 4 4M6 12h9"/>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  document: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/>',
  request: '<path d="M3 7h18l-2 12H5z"/><path d="M8 7V5a4 4 0 018 0v2"/>',
  flag: '<path d="M5 21V4M5 4h12l-2 4 2 4H5"/>',
  meeting: '<rect x="9" y="3.5" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0013 0M12 18v3"/>',
  rfi: '<path d="M4.5 5h15v11h-8l-4 3.500V16h-3z"/><path d="M9.800 9a2.200 2.200 0 114 1.300c-.700.500-1.300.900-1.300 1.700M12.500 14.200v.100"/>',
  chev: '<path d="M9 5l7 7-7 7"/>',
  check: '<path d="M5 12.5l4.2 4.2L19 7"/>',
};
const faSvg = (k, n, w) => `<svg viewBox="0 0 24 24" width="${n || 24}" height="${n || 24}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FA_IC[k] || ""}</svg>`;

// ---- what the bar and the menu open, per person (only pages that exist and ROLE_VIEWS lets them open) ---------------
// the person's clock: the Clock page, else the foreman's Today (his Clock In sits at its top)
const faClockView = () => (faMay("time") && ["crew", "driver", "foreman"].includes(role()) ? "time" : faMay("ftoday") ? "ftoday" : faMay("time") ? "time" : "");
// To Do: the Tasks page, else where the field's tasks are drawn (the foreman's Today, the crew's Clock: Put on You)
// To Do: the Tasks page where the person has one (its badge is the Tasks badge, tkTasksBadgeN, the number that page
// marks); else the frame's own To Do, the list put on the person (tkMineOpen, src/taskfield.js), whose count is the badge
const faTodoPage = () => faMay("tkall");
const faMine = (u) => ("function" == typeof tkMineOpen ? tkMineOpen((u || faMe() || {}).id) : []);
// what waits on the person's yes or no (the one list of offers, tkOfferedToMe): not theirs until they accept, so not in
// faMine, but it needs them, so the To Do badge is their own open tasks plus these (lane FA2, review 12-17)
const faOffers = (u) => ("function" == typeof tkOfferedToMe ? tkOfferedToMe((u || faMe() || {}).id).filter((t) => !t.approval) : []);
function faTodoN() {
  try {
    return faTodoPage() ? ("function" == typeof tkTasksBadgeN ? tkTasksBadgeN() : 0) : faMine().length + faOffers().length;
  } catch (e) {
    return 0;
  }
}
// the bar (mock-up 1): five items, the plus in the middle
const FA_BAR = [
  ["chats", "Chats", "chats"],
  ["projects", "Projects", "projects"],
  ["plus", "Create", "plus"],
  ["clock", "Clock", "clock"],
  ["todo", "To Do", "todo"],
];
// the menu (mock-ups 19, 19a): each entry names the page it opens and, where the page holds several things, the part
const FA_MENU = [
  // the person's own week, drawn by the frame (lane FA4, src/fieldfirst.js): field roles with an employee record
  { k: "hours", t: "My Hours", ic: "hours", to: () => ("function" == typeof ffHoursMay && ffHoursMay(faMe()) ? { own: "hours" } : null) },
  { k: "req", t: "Material Requests", ic: "material", to: () => (faMay("req") ? { v: "req" } : null) },
  { k: "recv", t: "Deliveries", ic: "delivery", to: () => (faMay("recv") ? { v: "recv" } : faMay("fsite") ? { v: "fsite", at: "h:Deliveries" } : null) },
  // the driver's Documents page is his Receipts (MENU.driver); nobody else has a receipts page
  // it opens on his receipts (the page is the job's files; he came for the ones he snapped)
  { k: "receipts", t: "Receipts", ic: "receipt", to: () => ("driver" === role() && faMay("files") ? { v: "files", pre: () => "undefined" != typeof fileFilter && (fileFilter = "receipt") } : null) },
  // what waits on this person's yes (hours a foreman passed up, requests, raised problems): the phone's own Approvals
  // page, with its number. An office seat had no door to it in the field app: its To Do is the Tasks page (12-23).
  { k: "approvals", t: "Approvals", ic: "check", to: () => (faMay("mapprove") ? { v: "mapprove", n: "function" == typeof mApproveCount ? mApproveCount() : 0 } : null) },
  { k: "cos", t: "Change Orders", ic: "co", to: () => (faMay("jbill") && faMay("billing") ? { v: "billing", tab: "co" } : null) },
  { k: "safety", t: "Safety", ic: "safety", to: () => (faMay("fcrew") ? { v: "fcrew", at: "h:Safety" } : null) },
];
// what the plus creates (mock-up 5b's Create), only what exists and works today for the person
const FA_CREATE = [
  { k: "camera", t: "Camera", s: "A photo on the job", ic: "camera", may: () => faMay("files") || faInChat(), go: () => ("function" == typeof fcamOpen ? fcamOpen({ shoot: !0 }) : faOpenView("files", "Camera", null, () => faPress('[data-fm-shoot="photo"]', "#file-cam"))), chat: () => faChatFile(!0) }, // the field app's own Camera page (src/fieldcam.js)
  // in a chat only (mock-up 5b): a photo already on the phone, posted in the chat
  { k: "photos", t: "Photos", s: "From this phone", ic: "camera", only: "chat", may: () => faInChat(), chat: () => faChatFile(!1) },
  { k: "request", t: "Request Material", s: "Say what you need", ic: "request", may: () => faMay("req"), go: () => faOpenView("req", "Material Requests") },
  {
    k: "delivery",
    t: "Delivery",
    s: "Photo of the ticket",
    ic: "delivery",
    may: () => faMay("files") || faMay("recv"),
    // the field app's own Delivery page (src/fielddeliv.js); it opened the office's Files page or its Deliveries page
    go: () => ("function" == typeof fdlOpen ? fdlOpen() : faFieldRole() && faMay("files") ? faOpenView("files", "Delivery", null, () => faPress('[data-fm-shoot="ticket"]')) : faMay("recv") ? faOpenView("recv", "Deliveries") : faOpenView("files", "Delivery", null, () => faPress("#file-cam"))),
  },
  { k: "flag", t: "Flag", s: "A problem or a question", ic: "flag", may: () => faMay("fraise"), go: () => ("function" == typeof fgOpen ? fgOpen() : faOpenView("fraise", "Flag")) }, // the field app's own Flag page (src/fieldflag.js)
  { k: "document", t: "Document", s: "A file from this phone", ic: "document", may: () => faMay("files") || faInChat(), go: () => ("function" == typeof fdocOpen ? fdocOpen() : faOpenView("files", "Document", null, () => faPress("#file-up"))), chat: () => ("function" == typeof fdocOpen && fdocHere() ? fdocOpen() : faChatFile(!1)) }, // the field app's own Document page (src/fielddoc.js); in a chat with no job the file is posted in the chat
  // the field app's own Meeting page (src/fieldmeet.js): it records a walkthrough (Alan, 12-18)
  { k: "meeting", t: "Meeting", s: "Record a walkthrough", ic: "meeting", may: () => "function" == typeof fmeetMay && fmeetMay(), go: () => fmeetOpen() },
  // a question on the drawings or a price request, both through the PM first (src/fieldrfi.js)
  { k: "rfi", t: "RFI / RFQ", s: "A question or a price", ic: "rfi", may: () => "function" == typeof frqMay && frqMay(), go: () => frqOpen() },
  { k: "co", t: "Change Order", s: "Extra work, before it is built", ic: "co", may: () => "function" == typeof fcoMay && fcoMay(), go: () => fcoOpen() },
];
// the plus inside a chat (src/fieldchat.js): the same list; a photo or a file is posted in the chat, the rest open their
// page on the chat's job
const faInChat = () => "chat" === faScr;
function faChatFile(cam) {
  const f = document.getElementById("chat-file");
  if (!f) return toast("Photos cannot be added here");
  cam && f.setAttribute("capture", "environment");
  f.click();
  cam && setTimeout(() => f.removeAttribute("capture"), 1500);
}
const faFieldRole = () => ["foreman", "crew", "driver"].includes(role());
// press the page's own control for the action (a file picker opens from the person's own tap)
function faPress(...sels) {
  for (const s of sels) {
    const el = document.querySelector(".view.on " + s) || (s.startsWith("#") ? document.querySelector(s) : null);
    if (el) {
      try {
        el.click();
      } catch (e) {}
      return !0;
    }
  }
  return !1;
}

// ---- where the person is: one of the frame's own screens, or a platform page it hosts -------------------------------
let faScr = "home", // home | projects | settings | language | host
  faHostView = "",
  faHostTitle = "",
  faHist = [],
  faUid = "",
  faParked = "",
  faNav = !1,
  faAt = null,
  faMenuOn = !1,
  faSheetOn = !1,
  faWasOn = !1;
const FA_OWN_TITLE = { home: "Chats", projects: "Projects", settings: "Settings", language: "Language", todo: "To Do", clock: "Clock" };
function faPush() {
  // the field app's own chat screen (src/fieldchat.js) keeps which chat and which of its screens was up
  "chat" === faScr && "undefined" != typeof fcKey
    ? faHist.push({ scr: "chat", key: fcKey, sub: fcSub, mid: fcReadMid })
    : "project" === faScr && "function" == typeof fpSave
      ? faHist.push({ scr: "project", fp: fpSave() }) // the project page (src/fieldproject.js) keeps its tab and screen
      : faHist.push({ scr: faScr, view: faHostView, title: faHostTitle, key: "chat" === faHostView && "undefined" != typeof msgKey ? msgKey : null });
  faHist.length > 30 && faHist.shift();
}
// the platform under one of the frame's own screens rests on the person's first page, never on a conversation (an open
// conversation is read on every draw: a line arriving while Home is on the screen would be marked read)
function faPark() {
  const M = (typeof MENU === "object" && MENU[role()]) || {},
    h = M.home && faMay(M.home) ? M.home : (ROLE_VIEWS[role()] || [])[0] || view;
  "chat" === view || !faMay(view) ? (view = h) : 0;
  faParked = view;
}
function faGoOwn(scr, push) {
  !1 !== push && faScr !== scr && faPush();
  (faScr = scr), (faHostView = ""), (faHostTitle = ""), (faMenuOn = !1), (faSheetOn = !1);
  faPark();
  render();
  try {
    document.getElementById("fa-page").scrollTop = 0;
  } catch (e) {}
}
// open a platform page inside the frame; `at` is the part of the page to show (a selector, or h:<heading>)
function faOpenView(v, title, at, then, tab) {
  faPush();
  (faScr = "host"), (faHostView = v), (faHostTitle = title || ""), (faAt = at || null), (faMenuOn = !1), (faSheetOn = !1);
  faNav = !0;
  try {
    "co" === tab && "undefined" != typeof billTab && ((billTab = "co"), "undefined" != typeof docOpen && (docOpen = null));
    "function" == typeof setView ? setView(v) : ((view = v), render());
  } finally {
    faNav = !1;
  }
  faHostView = view;
  faAt || window.scrollTo(0, 0);
  if (then) then();
}
function faOpenChat(key, title) {
  if ("function" == typeof fcOpen) return fcOpen(key);
  faPush();
  (faScr = "host"), (faHostView = "chat"), (faHostTitle = title || ""), (faMenuOn = !1), (faSheetOn = !1);
  faNav = !0;
  try {
    msgOpen(key);
  } finally {
    faNav = !1;
  }
  faHostView = view;
}
function faBack() {
  const e = faHist.pop();
  (faMenuOn = !1), (faSheetOn = !1);
  if (!e) return faGoOwn("home", !1);
  if ("chat" === e.scr && "function" == typeof fcRestore) return fcRestore(e), faGoOwn("chat", !1);
  if ("project" === e.scr && "function" == typeof fpRestore) return fpRestore(e.fp), faGoOwn("project", !1);
  if ("host" !== e.scr) return faGoOwn(e.scr, !1);
  (faScr = "host"), (faHostView = e.view), (faHostTitle = e.title);
  faNav = !0;
  try {
    "chat" === e.view && e.key && "undefined" != typeof msgKey ? ((msgKey = e.key), (msgListMode = !1), (view = "chat"), render()) : "function" == typeof setView ? setView(e.view) : ((view = e.view), render());
  } finally {
    faNav = !1;
  }
  faHostView = view;
}
// the bar: each tab is a place of its own; Back still returns where the person was
function faTab(k) {
  (faMenuOn = !1), (faSheetOn = !1);
  if ("chats" === k) return faGoOwn("home");
  if ("projects" === k) return faGoOwn("projects");
  if ("plus" === k) return (faSheetOn = !0), faDraw();
  if ("clock" === k) {
    const v = faClockView();
    // the field app's own Clock page (src/fieldclockpage.js): the clock, one button, the week. The platform's page it
    // used to open here is unchanged, and the office seats still reach it from this page (Team Hours).
    if (v && "function" == typeof fckHtml) return faGoOwn("clock");
    return v ? faOpenView(v, "Clock") : toast("There is no clock for your role");
  }
  if ("todo" === k) return faTodoPage() ? faOpenView("tkall", "To Do") : faGoOwn("todo");
}
function faMenuGo(k) {
  faMenuOn = !1;
  if ("settings" === k || "language" === k || "help" === k) return faGoOwn(k);
  if ("signout" === k) return faSignOut();
  const it = FA_MENU.find((x) => x.k === k),
    to = it && it.to();
  if (!to) return faDraw();
  if (to.own) return faGoOwn(to.own);
  to.pre && to.pre();
  faOpenView(to.v, it.t, to.at, null, to.tab);
}
function faSignOut() {
  (faMenuOn = !1), (faHist = []), (faScr = "home"), (faUid = "");
  "function" == typeof signOut && signOut();
  faDraw();
}
// show the part of a hosted page the entry names: a selector, or a card's heading (English or the Spanish it reads as)
function faScrollTo(at) {
  if (!at) return;
  const root = document.querySelector(".view.on");
  if (!root) return;
  let el = null;
  if (at.startsWith("h:")) {
    const w = at.slice(2),
      ws = [w.toLowerCase(), ("function" == typeof esT ? String(esT(w) || "") : "").toLowerCase()].filter(Boolean);
    el = [...root.querySelectorAll("h2, h3, h4, .hd b")].find((h) => ws.includes(h.textContent.trim().toLowerCase()));
    el = el && (el.closest(".card") || el);
  } else el = root.querySelector(at);
  if (!el) return;
  const top = el.getBoundingClientRect().top + window.scrollY - 68;
  window.scrollTo(0, Math.max(0, top));
}

// ---- Home: the assistant first, then the person's chats -------------------------------------------------------------
const faAsstName = (u) => ("function" == typeof ffAsstName && ffAsstName(u)) || "My Assistant";
const faEsc = (s) => ("function" == typeof esc ? esc(s) : String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]));
function faWhen(w) {
  try {
    return w && /^\d{4}-\d{2}-\d{2}/.test(String(w)) ? msgRowWhen(String(w)) : "";
  } catch (e) {
    return "";
  }
}
// the avatar: a job's house number (603), else initials; a person is round, a job or a group is square
function faAvatar(T, title) {
  const num = /^\d+[A-Za-z]?/.exec(String(title || "")),
    ini = String(title || "")
      .split(/[\s,]+/)
      .filter((w) => /^[A-Za-z]/.test(w))
      .slice(0, 2)
      .map((w) => w[0].toUpperCase())
      .join("");
  const round = T && T.t && "direct" === T.kind;
  return `<span class="fa-av ${round ? "round" : ""} ${T && T.p ? "job" : ""}" aria-hidden="true" data-nocase>${faEsc(num ? num[0] : ini || "?")}</span>`;
}
// the assistant's last line, or what is coming up for the person (their next task with a date)
function faAsstLines(u) {
  const A = (DB.asst && DB.asst[u.id]) || {},
    L = (A.thread || []).filter((m) => m && String(m.text || "").trim()),
    last = L[L.length - 1];
  let coming = null;
  try {
    const td = today();
    coming = tkAll({ open: !0, uid: u.id })
      .filter((t) => t.ownerUid === u.id && t.due && t.due >= td && t.title)
      .sort((a, b) => String(a.due).localeCompare(String(b.due)))[0];
  } catch (e) {}
  // a calendar event the person made or is invited to (made from a chat message, src/fieldchat.js) comes up the same way
  try {
    const td = today(),
      ev = (((DB.calendar || {}).external || []).filter((e) => e && "cancelled" !== e.status && String(e.start || "").slice(0, 10) >= td && "function" == typeof fcEvMine && fcEvMine(e, u)).sort((a, b) => String(a.start).localeCompare(String(b.start))))[0];
    if (ev && (!coming || String(ev.start).slice(0, 10) <= coming.due)) coming = { title: ev.title, due: String(ev.start).slice(0, 10), at: "function" == typeof fcEvClock ? fcEvClock(ev.start) : "" };
  } catch (e) {}
  const text = last
    ? `${String(last.text)
        .replace(/[*_#`>|]+/g, "")
        .replace(/\s+/g, " ")
        .trim()}`
    : "";
  return { text: text, mine: !!last && "a" !== last.who, when: last ? faWhen(last.at) : "", coming: coming ? { title: coming.title, due: ("function" == typeof tkrDueSay ? tkrDueSay(coming.due) : coming.due) + (coming.at ? " " + coming.at : "") } : null };
}
function faHomeHtml(u) {
  const a = faAsstLines(u);
  let rows = [];
  try {
    rows = msgRowsOf(msgThreadsFor(u), u);
  } catch (e) {
    console.warn("field app chats", e);
  }
  // the person's name for their assistant (lane FA4: u.faAsst, given on the first day or in Settings)
  const an = faAsstName(u),
    asst = `<button type="button" class="fa-row fa-asst" data-fa-row="asst" aria-label="${faEsc(an)}"><span class="fa-av round ink" aria-hidden="true">${faSvg("spark", 22)}</span><span class="fa-mid"><span class="fa-l1"><span class="fa-rt"${an !== "My Assistant" ? " data-nocase" : ""}>${faEsc(an)}</span>${a.when ? `<span class="fa-tm">${faEsc(a.when)}</span>` : ""}</span>${
    a.text ? `<span class="fa-l2">${a.mine ? "<span>You</span>: " : ""}<span data-verbatim>${faEsc(a.text.slice(0, 140))}</span></span>` : a.coming ? "" : `<span class="fa-l2">Ask me anything about your work.</span>`
  }${a.coming ? `<span class="fa-l3">${faSvg("clock", 14, 2.2)}<span><span>Coming up:</span> <span data-nocase>${faEsc(a.coming.title)}</span>${a.coming.due ? `<span>, ${faEsc(a.coming.due)}</span>` : ""}</span></span>` : ""}</span></button>`;
  const chats = rows
    .map((x) => {
      const T = x.T,
        kind = "function" == typeof msgKindLabel ? msgKindLabel(T, u) : "",
        title = T.p && kind ? `${T.title} · ${kind}` : T.title,
        last = x.last ? `${msgMine(x.last, u) ? "<span>You</span>" : `<span data-nocase>${faEsc(msgFirst(x.last.by) || "Someone")}</span>`}: <span data-verbatim>${faEsc(String(msgPreview(x.last, u)).slice(0, 120))}</span>` : "No messages yet",
        n = x.un.n;
      return `<button type="button" class="fa-row ${n ? "un" : ""}" data-fa-row="chat" data-fa-thread="${faEsc(T.key)}">${faAvatar(T, T.title)}<span class="fa-mid"><span class="fa-l1"><span class="fa-rt" data-nocase>${faEsc(title)}</span><span class="fa-tm">${faEsc(faWhen(x.when))}</span></span><span class="fa-l2r"><span class="fa-l2">${last}</span>${
        n ? `<span class="fa-n" aria-label="${n} unread">${n}</span>` : ""
      }</span></span></button>`;
    })
    .join("");
  return asst + (chats || `<div class="fa-empty">No chats yet. One starts when you are put on a job or someone writes to you.</div>`);
}
// ---- Projects: the jobs the person may open -------------------------------------------------------------------------
function faJobs(u) {
  let L = [];
  try {
    L = "function" == typeof tdyActiveJobs ? tdyActiveJobs() : (DB.projects || []).filter((p) => p && !p.archived);
  } catch (e) {
    L = (DB.projects || []).slice();
  }
  return L.filter((p) => p && p.id && (!msgIsField(u) || msgFieldJob(p, u)));
}
function faProjectsHtml(u) {
  let mine = [];
  try {
    mine = faMine(u);
  } catch (e) {}
  const L = faJobs(u);
  return (
    L.map((p) => {
      const name = msgJobName(p),
        n = mine.filter((t) => t.projectId === p.id).length;
      return `<button type="button" class="fa-row" data-fa-job="${faEsc(p.id)}">${faAvatar({ p: p }, name)}<span class="fa-mid"><span class="fa-rt" data-nocase>${faEsc(name)}</span><span class="fa-l2">${n ? `${n} task${1 === n ? "" : "s"} for you` : "No tasks for you"}</span>${
        S && S.id === p.id ? `<span class="fa-l3 ok"><span class="fa-dot" aria-hidden="true"></span><span>Open now</span></span>` : ""
      }</span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`;
    }).join("") || `<div class="fa-empty">No projects yet. A project shows here once you are put on its crew.</div>`
  );
}
// ---- Settings: the look; Language -----------------------------------------------------------------------------------
function faSettingsHtml(u) {
  const cur = faLookOf(u);
  return `<div class="fa-sec">Look</div>${FA_LOOKS.map(
    ([k, l]) =>
      `<button type="button" class="fa-row fa-opt" data-fa-look="${k}" role="radio" aria-checked="${k === cur}"><span class="fa-sw fa-sw-${k}" aria-hidden="true"><i></i><b></b></span><span class="fa-mid"><span class="fa-rt">${l}</span></span>${k === cur ? `<span class="fa-tick">${faSvg("check", 20, 2.2)}</span>` : ""}</button>`,
  ).join("")}${"function" == typeof ffSettingsMore ? ffSettingsMore(u) : ""}${"function" == typeof fckSettingsHtml ? fckSettingsHtml(u) : ""}${faOnly() ? "" : `<div class="fa-sec">Platform</div><button type="button" class="fa-row fa-opt" data-fa-leave><span class="fa-mid"><span class="fa-rt">Use the Full Platform</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`}`;
}
// the frame's own To Do for the field: what is put on the person, each row the platform's own (it opens the sheet, Done)
function faTodoHtml(u) {
  const byDue = (a, b) => String(a.due || "9999").localeCompare(String(b.due || "9999")),
    L = faMine(u).slice().sort(byDue),
    O = faOffers(u).slice().sort(byDue),
    offers = O.length
      ? `<div class="fa-sec fa-todo-h" data-fa-offers><span>Offered to You</span> <span class="fa-cnt" data-fa-offers-n>${O.length}</span></div><div class="fa-todo">${O.map((t) => {
          const H = t.handoff || {},
            k = faEsc(t.key),
            meta = [`Offered by ${tkFirst(H.by || H.from || "someone")}`, t.project, "function" == typeof tkrDueSay ? tkrDueSay(t.due) : ""].filter(Boolean).map(faEsc).join('<span class="tk2-dot"> · </span>');
          return `<div class="tkr-row fa-offer" data-tkopen="${k}" role="button" tabindex="0"><div class="tkr-mid"><b>${faEsc(t.title || "")}</b><span class="tkr-m">${meta}</span></div><div class="fa-offer-acts"><button type="button" class="btn" data-tkoffacc="${k}">Accept</button><button type="button" class="btn" data-tkoffdec="${k}">Decline</button></div></div>`;
        }).join("")}</div>`
      : "",
    // what the person gave someone else stays in their sight until it is done (lane FA2: tkAssignedBy, src/taskfield.js)
    G = ("function" == typeof tkAssignedBy ? tkAssignedBy(u.id) : []).slice().sort(byDue),
    given = G.length
      ? `<div class="fa-sec fa-todo-h" data-fa-given><span>Assigned by You</span> <span class="fa-cnt">${G.length}</span></div><div class="fa-todo">${G.map((t) => tkRowOpenHtml(t, { meta: `Assigned by you to ${tkFirst(t.owner || t.assignee || "")}`, noDone: !0 })).join("")}</div>`
      : "",
    // what the clock asks of the person (lane FA4, src/fieldfirst.js): hours to approve, their own day's question
    clock = "function" == typeof ffTodoMore ? ffTodoMore(u) : "";
  if (!L.length && !O.length && !clock) return `<div class="fa-empty" data-fa-empty>Nothing needs you right now.</div>${given}`;
  // own tasks carry Done; an offer carries Accept and Decline, never Done (it is not theirs until they accept)
  return `${offers}${clock}${L.length ? `<div class="fa-sec fa-todo-h"><span>Put on You</span> <span class="fa-cnt" data-fa-count>${L.length}</span></div><div class="fa-todo">${L.map((t) => tkRowOpenHtml(t)).join("")}</div>` : ""}${given}`;
}
const faEsOpen = (u) => "function" == typeof esSetLang && ["foreman", "crew", "driver"].includes(u.role) && ("es" === u.lang || ("function" == typeof esReviewed && esReviewed()));
function faLanguageHtml(u) {
  const cur = "es" === u.lang ? "es" : "en";
  return [
    ["en", "English"],
    ["es", "Espa\u00f1ol"],
  ]
    .map(([k, l]) => `<button type="button" class="fa-row fa-opt" data-fa-lang="${k}" role="radio" aria-checked="${k === cur}"><span class="fa-mid"><span class="fa-rt" data-es-skip>${l}</span></span>${k === cur ? `<span class="fa-tick">${faSvg("check", 20, 2.2)}</span>` : ""}</button>`)
    .join("");
}
// ---- the menu (drawer) and the Create sheet -------------------------------------------------------------------------
const faMenuItems = () => FA_MENU.map((it) => ({ it: it, to: it.to() })).filter((x) => x.to);
function faMenuHtml(u) {
  const rn = ("undefined" != typeof ROLE_NAMES && ROLE_NAMES[u.role]) || u.role,
    job = S && S.id && (DB.projects || []).some((p) => p.id === S.id) ? msgJobName(S) : "",
    row = (k, ic, t, v, val) => `<button type="button" class="fa-mi" data-fa-item="${k}"${v ? ` data-fa-view="${faEsc(v)}"` : ""}>${faSvg(ic, 22)}<span class="fa-mt">${t}</span>${val ? `<span class="fa-mv">${val}</span>` : ""}</button>`,
    L = faMenuItems(),
    hours = L.filter((x) => "hours" === x.it.k),
    pages = L.filter((x) => "hours" !== x.it.k);
  return `<div class="fa-scrim" data-fa-close></div><nav class="fa-drawer" aria-label="Menu"><div class="fa-who"><span class="fa-av round big" aria-hidden="true" data-nocase>${faEsc(String(u.name || "?").charAt(0).toUpperCase())}</span><span class="fa-mid"><b data-nocase>${faEsc(u.name || "")}</b><span class="fa-l2"><span>${faEsc(String(rn).toLowerCase())}</span>${job ? ` · <span data-nocase>${faEsc(job)}</span>` : ""}</span></span></div>${
    hours.length ? `<div class="fa-hr"></div>${hours.map((x) => row(x.it.k, x.it.ic, x.it.t, x.to.v)).join("")}` : ""
  }${pages.length ? `<div class="fa-hr"></div>${pages.map((x) => row(x.it.k, x.it.ic, x.it.t, x.to.v, x.to.n ? `<span data-fa-n="${x.it.k}">${x.to.n}</span>` : "")).join("")}` : ""}<div class="fa-hr"></div>${faEsOpen(u) ? row("language", "language", "Language", "", `<span data-es-skip>${"es" === u.lang ? "Espa\u00f1ol" : "English"}</span>`) : ""}${row("settings", "settings", "Settings", "")}${row("help", "help", "Help", "")}${row(
    "signout",
    "signout",
    "Sign Out",
    "",
  )}</nav>`;
}
function faSheetHtml(u) {
  const job = S && S.id && (DB.projects || []).some((p) => p.id === S.id) ? msgJobName(S) : "",
    L = FA_CREATE.filter((x) => (!x.only || faInChat()) && x.may());
  return `<div class="fa-scrim" data-fa-close></div><div class="fa-sheet" role="dialog" aria-label="Create"><div class="fa-grab" aria-hidden="true"></div><div class="fa-sheet-h"><span class="fa-sheet-t">Create</span>${job ? `<span class="fa-sheet-s"><span>For</span> <span data-nocase>${faEsc(job)}</span></span>` : ""}</div><div class="fa-grid">${L.map(
    (x) => `<button type="button" class="fa-ci" data-fa-create="${x.k}">${faSvg(x.ic, 24, 1.7)}<span class="fa-cl"><b>${x.t}</b><span>${x.s}</span></span></button>`,
  ).join("")}</div></div>`;
}
// ---- the frame ------------------------------------------------------------------------------------------------------
function faEl(id, tag) {
  let e = document.getElementById(id);
  if (!e) {
    e = document.createElement(tag || "div");
    e.id = id;
    document.body.appendChild(e);
  }
  return e;
}
const faFfOwn = () => "function" == typeof ffOwns && ffOwns(faScr); // Help, My Hours, the assistant's name (src/fieldfirst.js)
function faTitleNow() {
  if (faFfOwn()) return ffTitle(faScr);
  if ("host" !== faScr) return FA_OWN_TITLE[faScr] || "";
  if (faHostTitle) return faHostTitle;
  const h = document.querySelector(".view.on .ph h2, .view.on h1, .view.on h2");
  return h ? h.textContent.trim() : "";
}
function faDraw() {
  const on = faOn(),
    b = document.body;
  if (!on) {
    // the field app on its own: a person it is not for (a client remembered on this phone) gets the name list, not the platform
    if (faOnly()) {
      const u = faMe(),
        si = document.getElementById("signin");
      b.classList.add("fa-only");
      if (u && u.id && !faCan(u) && si && !si.classList.contains("on") && "function" == typeof signOut) {
        try {
          signOut();
        } catch (e) {}
      }
    }
    if (faWasOn || b.classList.contains("fa-on")) {
      b.classList.remove("fa-on", "fa-own", "fa-host", "fa-over", "ff-on", ...FA_LOOKS.map(([k]) => "fa-look-" + k));
      ["fa-top", "fa-page", "fa-bar", "fa-menu", "fa-sheet", "ff-first"].forEach((id) => document.getElementById(id)?.remove());
      faWasOn = !1;
    }
    return;
  }
  faCss();
  faWasOn = !0;
  const u = faMe();
  b.classList.add("fa-on");
  faApplyLook();
  const own = "host" !== faScr,
    chat = "chat" === faScr && "function" == typeof fcDrawPage,
    proj = "project" === faScr && "function" == typeof fpDrawPage;
  b.classList.toggle("fa-own", own);
  b.classList.toggle("fa-host", !own);
  b.classList.toggle("fa-chat", chat);
  b.classList.toggle("fa-proj", proj);
  chat && fcCss();
  proj && fpCss();
  // the header: the menu on a top screen, Back on anything else
  const top = faEl("fa-top", "header"),
    back = "host" === faScr || "settings" === faScr || "language" === faScr || chat || proj || faFfOwn(),
    title = faTitleNow(),
    tools =
      "home" === faScr
        ? `<button type="button" class="fa-ib" data-fa-search aria-label="Search">${faSvg("search", 22)}</button><button type="button" class="fa-ib" data-fa-new aria-label="New Chat">${faSvg("compose", 22)}</button>`
        : "projects" === faScr
          ? `<button type="button" class="fa-ib" data-fa-search aria-label="Search">${faSvg("search", 22)}</button>`
          : "";
  const topHtml = `${back ? `<button type="button" class="fa-ib" data-fa-back aria-label="Back">${faSvg("back", 24, 2)}</button>` : `<button type="button" class="fa-ib" data-fa-menu aria-label="Menu" aria-expanded="${faMenuOn}">${faSvg("menu", 24)}</button>`}${chat ? fcTopHtml(u) : proj ? fpTopHtml(u) : `<div class="fa-title" ${"host" === faScr ? "data-nocase" : ""}>${faEsc(title)}</div>`}${tools}`;
  top.innerHTML !== topHtml && (top.innerHTML = topHtml);
  // the page: the frame's own screen, or nothing (the platform's page shows between the header and the bar)
  const pg = faEl("fa-page");
  if (chat) (pg.hidden = !1), fcDrawPage(pg, u);
  else if (proj) (pg.dataset.fcLast = ""), fpDrawPage(pg, u);
  else if (own) {
    pg.dataset.fcLast = "";
    const html = faFfOwn() ? ffOwnHtml(faScr, u) : "home" === faScr ? `<section data-fa-screen="home" id="fa-home">${faHomeHtml(u)}</section>` : "projects" === faScr ? `<section data-fa-screen="projects" id="fa-projects">${faProjectsHtml(u)}</section>` : "clock" === faScr && "function" == typeof fckHtml ? `<section data-fa-screen="clock" id="fa-clock">${fckHtml(u)}</section>` : "settings" === faScr ? `<section data-fa-screen="settings" id="fa-settings">${faSettingsHtml(u)}</section>` : "todo" === faScr ? `<section data-fa-screen="todo" id="fa-todo">${faTodoHtml(u)}</section>` : `<section data-fa-screen="language" id="fa-language">${faLanguageHtml(u)}</section>`;
    pg.innerHTML !== html && (pg.innerHTML = html);
    pg.hidden = !1;
  } else (pg.hidden = !0), pg.innerHTML && (pg.innerHTML = "");
  // the bar (Alan, 12-30, docs/design/field/bar_proposed_*.png): a solid band in the look's primary, the lit tab under a marker,
  // the plus a larger white square raised above it. The bar's height does not change. The plus is still marked as the
  // screen's lead action on the frame's own screens (data-fa-primary); it no longer changes color between screens.
  const bar = faEl("fa-bar", "nav"),
    tab = "host" === faScr ? (faHostView === faClockView() && "Clock" === faHostTitle ? "clock" : "To Do" === faHostTitle ? "todo" : "") : "clock" === faScr ? "clock" : "home" === faScr ? "chats" : "projects" === faScr || proj ? "projects" : "todo" === faScr ? "todo" : "",
    n = faTodoN(),
    item = (k, ic, t, extra) => `<button type="button" class="fa-tab ${tab === k ? "on" : ""}" data-fa-tab="${k}"${tab === k ? ' aria-current="page"' : ""}>${faSvg(ic, 26, 2)}<span>${t}</span>${extra || ""}</button>`;
  bar.setAttribute("aria-label", "Field app");
  const barHtml = FA_BAR.map(([k, t, ic]) =>
    "plus" === k
      ? `<button type="button" class="fa-tab fa-tab-plus" data-fa-tab="plus" aria-label="${t}" aria-expanded="${faSheetOn}"><span class="fa-plus ${own && "clock" !== faScr && !proj ? "" : "soft"}" ${own && "clock" !== faScr && !proj ? "data-fa-primary" : ""}>${faSvg(ic, 32, 2.4)}</span></button>`
      : item(k, ic, t, "todo" === k && n ? `<span class="fa-n fa-tn" aria-label="${n} to do">${n}</span>` : ""),
  ).join("");
  bar.innerHTML !== barHtml && (bar.innerHTML = barHtml);
  // the menu and the Create sheet
  const m = faEl("fa-menu");
  m.classList.toggle("on", faMenuOn);
  faMenuOn ? (m.innerHTML = faMenuHtml(u)) : m.innerHTML && (m.innerHTML = "");
  b.classList.toggle("fa-over", faMenuOn || faSheetOn);
  const sh = faEl("fa-sheet");
  sh.classList.toggle("on", faSheetOn);
  faSheetOn ? (sh.innerHTML = faSheetHtml(u)) : sh.innerHTML && (sh.innerHTML = "");
  // the first-day walkthrough over the frame, until the person has finished it (lane FA4, src/fieldfirst.js)
  "function" == typeof ffDraw && ffDraw(u);
}
// after every draw of the platform: follow the person, the page the platform moved to, and redraw the frame
function faAfterRender() {
  if (!faOn()) return faDraw();
  const u = faMe();
  if (u.id !== faUid) {
    // a new person on the device starts on Home
    (faUid = u.id), (faHist = []), (faScr = "home"), (faHostView = ""), (faHostTitle = ""), (faMenuOn = !1), (faSheetOn = !1);
    faParked = view;
    if ("chat" === view) return faGoOwn("home", !1);
  }
  if (!faNav && "chat" === view && "function" == typeof fcTake && fcTake()) return faDraw();
  if (!faNav) {
    if ("host" === faScr && view !== faHostView) {
      // the page moved on inside (a row, a link, a toast's Open): Back returns to the page it came from
      faPush(), (faHostView = view), (faHostTitle = "");
    } else if ("host" !== faScr && view !== faParked) {
      // something opened a page while a frame screen was up (a toast's Open link, a notification): it was drawn while
      // hidden, so it is drawn once more on the screen
      faPush(), (faScr = "host"), (faHostView = view), (faHostTitle = "");
      setTimeout(() => render(), 0);
    }
  }
  faDraw();
  if (faAt && "host" === faScr) {
    const at = faAt;
    faAt = null;
    faScrollTo(at);
  }
}
// the body says whether the platform's page is on the screen before the platform draws it: its passes that read what is
// visible (one primary per page, the phone rows) see the page as the person will
function faPreRender() {
  if (!faOn()) return;
  const own = "host" !== faScr;
  document.body.classList.add("fa-on");
  document.body.classList.toggle("fa-own", own);
  document.body.classList.toggle("fa-host", !own);
}
{
  const base = render;
  render = function () {
    try {
      faPreRender();
    } catch (e) {}
    const r = base.apply(this, arguments);
    try {
      faAfterRender();
    } catch (e) {
      console.warn("field app", e);
    }
    return r;
  };
}
if ("function" == typeof signOut) {
  const base = signOut;
  signOut = function () {
    const r = base.apply(this, arguments);
    try {
      (faUid = ""), faDraw();
    } catch (e) {}
    return r;
  };
}
window.addEventListener("resize", () => {
  try {
    faOn() !== faWasOn && render();
  } catch (e) {}
});
// ---- taps ---------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fa-top, #fa-page, #fa-bar, #fa-menu, #fa-sheet")) return;
  let b;
  if ((b = t.closest("[data-fa-close]"))) return e.preventDefault(), (faMenuOn = !1), (faSheetOn = !1), faDraw();
  if ((b = t.closest("[data-fa-back]"))) return e.preventDefault(), faBack();
  if ((b = t.closest("[data-fa-menu]"))) return e.preventDefault(), (faSheetOn = !1), (faMenuOn = !faMenuOn), faDraw();
  if ((b = t.closest("[data-fa-tab]"))) return e.preventDefault(), faTab(b.dataset.faTab);
  if ((b = t.closest("[data-fa-item]"))) return e.preventDefault(), faMenuGo(b.dataset.faItem);
  if ((b = t.closest("[data-fa-create]"))) {
    e.preventDefault();
    const x = FA_CREATE.find((y) => y.k === b.dataset.faCreate);
    return void (x && x.may() ? (faInChat() && x.chat ? ((faSheetOn = !1), faDraw(), x.chat()) : x.go ? x.go() : faDraw()) : faDraw());
  }
  if ((b = t.closest("[data-fa-row]"))) {
    e.preventDefault();
    if ("asst" === b.dataset.faRow) return faOpenView("pa", faAsstName(faMe()));
    const key = b.dataset.faThread,
      tt = b.querySelector(".fa-rt");
    return faOpenChat(key, tt ? tt.textContent.trim() : "");
  }
  if ((b = t.closest("[data-fa-job]"))) {
    e.preventDefault();
    const pid = b.dataset.faJob,
      name = (b.querySelector(".fa-rt") || {}).textContent || "";
    if ("function" == typeof fpOpen) return void fpOpen(pid); // the field app's own project page (src/fieldproject.js)
    faPush();
    (faScr = "host"), (faHostTitle = name.trim()), (faHostView = ""), (faNav = !0);
    try {
      "function" == typeof jpOpenJob ? jpOpenJob(pid) : (setCurrent(pid), render());
    } finally {
      faNav = !1;
    }
    return void ((faHostView = view), faDraw(), window.scrollTo(0, 0));
  }
  if ((b = t.closest("[data-fa-leave]"))) return e.preventDefault(), faLeave();
  if ((b = t.closest("[data-fa-look]"))) return e.preventDefault(), faSetLook(b.dataset.faLook);
  if ((b = t.closest("[data-fa-lang]"))) {
    e.preventDefault();
    const u = faMe();
    return void (u && esSetLang(u.id, b.dataset.faLang));
  }
  if ((b = t.closest("[data-fa-search]"))) return e.preventDefault(), "function" == typeof openPal && openPal();
  if ((b = t.closest("[data-fa-new]"))) return e.preventDefault(), "function" == typeof msgNewThread && msgNewThread();
});

// ---- the frame's look: injected once, the way src/yourday.js injects #yd-css ----------------------------------------
const FA_CSS = `
html{--fa-sat:env(safe-area-inset-top,0px);--fa-sab:env(safe-area-inset-bottom,0px)}
body.fa-on{--fa-ground:#F4F4F2;--fa-card:#FFFFFF;--fa-ink:#0E0E0E;--fa-ink2:#3A3A3A;--fa-ink3:#6B6B6B;--fa-rule:#E4E4E2;--fa-primary:#111111;--fa-on-primary:#FFFFFF;--fa-tint:#EFEFEF;--fa-pin:#F9F9F8;--fa-active:#0E0E0E;--fa-ok:#1E7F4E;--fa-warn:#A85F00;--fa-warn2:#FBF1DF;--fa-bad:#B3261E;--fa-scrim:rgba(14,14,14,.45);--fa-shadow:rgba(14,14,14,.22);--fa-top-h:calc(60px + var(--fa-sat,0px));--fa-bar-h:calc(76px + var(--fa-sab,0px))}
body.fa-on.fa-look-paper{--fa-ground:#F4F1EA;--fa-card:#FFFDF8;--fa-ink:#1B1A17;--fa-ink2:#47443D;--fa-ink3:#635F56;--fa-rule:#E3DED3;--fa-primary:#1B1A17;--fa-on-primary:#F4F1EA;--fa-tint:#EAE6DC;--fa-pin:#F8F5EE;--fa-active:#1B1A17;--fa-scrim:rgba(27,26,23,.45);--fa-shadow:rgba(27,26,23,.22)}
body.fa-on.fa-look-blue{--fa-ground:#F4F5F7;--fa-card:#FFFFFF;--fa-ink:#171C28;--fa-ink2:#3F4756;--fa-ink3:#5B6373;--fa-rule:#E6E8EC;--fa-primary:#2457A6;--fa-on-primary:#FFFFFF;--fa-tint:#E8EFFA;--fa-pin:#F7F9FC;--fa-active:#1A4382;--fa-scrim:rgba(23,28,40,.45);--fa-shadow:rgba(23,28,40,.25)}
body.fa-on header.topbar,body.fa-on .tabbar,body.fa-on .mtabs,body.fa-on .rail,body.fa-on .railscrim,body.fa-on #fab.m-fab,body.fa-on #tb-ask{display:none!important}
body.fa-on .main{padding-top:var(--fa-top-h);padding-bottom:calc(var(--fa-bar-h) + 16px)}
body.fa-on.fa-own .main{display:none}
/* the platform page's own floating controls belong to its page: not over the frame's screens, the menu or Create */
body.fa-on.fa-own #fsay,body.fa-on.fa-own .m-callbar,body.fa-on.fa-own .p2n-resume,body.fa-on.fa-over #fsay,body.fa-on.fa-over .m-callbar,body.fa-on.fa-over .p2n-resume{display:none!important}
body.fa-on .toast{bottom:calc(var(--fa-bar-h) + 12px)}
body.fa-on.msg-thread #v-chat .msg-main{top:var(--fa-top-h);bottom:max(var(--msg-kb,0px),var(--fa-bar-h));z-index:18}
body.fa-on #v-chat .msg-back{display:none}
#fa-top,#fa-bar,#fa-page,#fa-menu,#fa-sheet{font-family:Inter,system-ui,sans-serif;color:var(--fa-ink);box-sizing:border-box}
#fa-top *,#fa-bar *,#fa-page *,#fa-menu *,#fa-sheet *{box-sizing:border-box}
#fa-top{position:fixed;left:0;right:0;top:0;height:var(--fa-top-h);z-index:19;display:flex;align-items:center;gap:4px;padding:calc(8px + var(--fa-sat,0px)) 8px 6px;background:var(--fa-ground);border-bottom:1px solid var(--fa-rule)}
#fa-top .fa-title{flex:1;min-width:0;font-size:22px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--fa-ink)}
body.fa-host #fa-top .fa-title{font-size:18px}
.fa-ib{width:44px;height:44px;flex:none;border:0;background:none;color:var(--fa-ink);display:flex;align-items:center;justify-content:center;border-radius:22px;padding:0;cursor:pointer}
.fa-ib:active{background:var(--fa-tint)}
#fa-page{position:fixed;left:0;right:0;top:var(--fa-top-h);bottom:var(--fa-bar-h);z-index:19;overflow-y:auto;overflow-x:hidden;background:var(--fa-ground);-webkit-overflow-scrolling:touch}
#fa-page[hidden]{display:none}
#fa-page > section{background:var(--fa-card);min-height:100%}
.fa-row{width:100%;display:flex;gap:12px;align-items:center;padding:12px 16px;min-height:72px;border:0;border-bottom:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);text-align:left;font:inherit;cursor:pointer}
.fa-row:active{background:var(--fa-tint)}
.fa-row.fa-asst{background:var(--fa-pin)}
.fa-av{width:46px;height:46px;flex:none;border-radius:12px;background:var(--fa-tint);color:var(--fa-ink2);font-weight:700;font-size:14px;display:flex;align-items:center;justify-content:center;overflow:hidden}
.fa-av.job{color:var(--fa-active)}
.fa-av.round{border-radius:50%}
.fa-av.ink{background:var(--fa-ink);color:var(--fa-card)}
.fa-av.big{font-size:18px}
.fa-mid{flex:1;min-width:0;display:flex;flex-direction:column;gap:3px}
.fa-l1{display:flex;gap:8px;align-items:baseline;min-width:0}
.fa-rt{flex:1;min-width:0;font-size:16px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--fa-ink)}
.fa-tm{flex:none;font-size:12px;color:var(--fa-ink3)}
.fa-row.un .fa-tm{color:var(--fa-active);font-weight:600}
.fa-l2r{display:flex;gap:8px;align-items:center;min-width:0}
.fa-l2{flex:1;min-width:0;font-size:14px;color:var(--fa-ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fa-l3{display:flex;align-items:center;gap:5px;font-size:13px;font-weight:600;color:var(--fa-active);white-space:nowrap;overflow:hidden;min-width:0}
.fa-l3 > span{overflow:hidden;text-overflow:ellipsis}
.fa-l3 svg{flex:none}
.fa-l3.ok{color:var(--fa-ok)}
.fa-dot{width:8px;height:8px;border-radius:4px;background:var(--fa-ok);flex:none}
.fa-n{min-width:22px;height:22px;padding:0 6px;border-radius:11px;background:var(--fa-primary);color:var(--fa-on-primary);font-size:12px;font-weight:700;display:inline-flex;align-items:center;justify-content:center;flex:none}
.fa-chev{flex:none;color:var(--fa-ink3);display:flex}
.fa-empty{padding:28px 20px;font-size:15px;color:var(--fa-ink2);background:var(--fa-card)}
.fa-sec{padding:18px 16px 8px;font-size:13px;font-weight:700;color:var(--fa-ink3);background:var(--fa-ground)}
.fa-opt{min-height:64px}
.fa-todo{background:var(--fa-card);padding:0 16px}
.fa-todo-h{display:flex;align-items:center;gap:6px}
.fa-offer-acts{display:flex;gap:8px;flex:none}
.fa-offer-acts .btn{min-height:44px;padding:0 14px}
.fa-cnt{min-width:22px;height:22px;padding:0 6px;border-radius:11px;background:var(--fa-tint);color:var(--fa-ink);font-size:12px;display:inline-flex;align-items:center;justify-content:center}
.fa-tick{color:var(--fa-active);display:flex;flex:none}
.fa-sw{width:40px;height:40px;border-radius:50%;border:1px solid var(--fa-rule);display:flex;align-items:center;justify-content:center;gap:3px;flex:none;overflow:hidden}
.fa-sw i,.fa-sw b{width:14px;height:14px;border-radius:7px;display:block}
body.fa-on{--fa-mono-ground:#F4F4F2;--fa-mono-card:#FFFFFF;--fa-mono-rule:#E4E4E2;--fa-mono-primary:#111111;--fa-paper-ground:#F4F1EA;--fa-paper-tint:#EAE6DC;--fa-paper-primary:#1B1A17;--fa-blue-ground:#F4F5F7;--fa-blue-tint:#E8EFFA;--fa-blue-primary:#2457A6}
.fa-sw-mono{background:var(--fa-mono-ground)} .fa-sw-mono i{background:var(--fa-mono-card);border:1px solid var(--fa-mono-rule)} .fa-sw-mono b{background:var(--fa-mono-primary)}
.fa-sw-paper{background:var(--fa-paper-ground)} .fa-sw-paper i{background:var(--fa-paper-tint)} .fa-sw-paper b{background:var(--fa-paper-primary)}
.fa-sw-blue{background:var(--fa-blue-ground)} .fa-sw-blue i{background:var(--fa-blue-tint)} .fa-sw-blue b{background:var(--fa-blue-primary)}
#fa-bar{position:fixed;left:0;right:0;bottom:0;height:var(--fa-bar-h);z-index:19;display:flex;align-items:center;gap:8px;padding:6px 8px calc(14px + var(--fa-sab,0px));background:var(--fa-primary);color:var(--fa-on-primary)}
.fa-tab{flex:1 1 0;min-width:44px;height:56px;border:0;background:none;color:var(--fa-on-primary);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;position:relative;padding:0;font:inherit;cursor:pointer;border-radius:4px}
.fa-tab span{font-size:12px;font-weight:500;white-space:nowrap}
.fa-tab:not(.fa-tab-plus):not(.on) > svg,.fa-tab:not(.fa-tab-plus):not(.on) > span:not(.fa-tn){opacity:.74}
.fa-tab.on span{font-weight:700}
.fa-tab.on:before{content:"";position:absolute;top:-6px;left:24%;right:24%;height:3px;background:var(--fa-on-primary)}
.fa-tab.fa-tab-plus{flex:0 0 64px;margin:0 auto;overflow:visible}
.fa-plus{width:64px;height:64px;flex:none;border-radius:4px;background:var(--fa-card);color:var(--fa-ink);border:2.5px solid var(--fa-primary);box-shadow:0 4px 12px var(--fa-shadow);display:flex;align-items:center;justify-content:center;transform:translateY(-14px)}
.fa-tab-plus:active .fa-plus{background:var(--fa-tint)}
.fa-tab .fa-tn{position:absolute;top:1px;left:calc(50% + 7px);font-size:11px;min-width:19px;height:19px;padding:0 4px;border-radius:4px;background:var(--fa-card);color:var(--fa-ink);border:1.5px solid var(--fa-primary)}
#fa-menu,#fa-sheet{position:fixed;inset:0;z-index:62;display:none}
#fa-menu.on,#fa-sheet.on{display:block}
.fa-scrim{position:absolute;inset:0;background:var(--fa-scrim)}
.fa-drawer{position:absolute;top:0;left:0;bottom:0;width:316px;max-width:86vw;background:var(--fa-card);display:flex;flex-direction:column;padding-top:14px;overflow-y:auto;box-shadow:4px 0 18px var(--fa-shadow)}
.fa-who{display:flex;align-items:center;gap:12px;padding:6px 18px 12px}
.fa-who b{font-size:17px;font-weight:700;color:var(--fa-ink)}
.fa-who .fa-l2{font-size:13px;color:var(--fa-ink3);white-space:normal}
.fa-hr{height:1px;background:var(--fa-rule);margin:6px 18px;flex:none}
.fa-mi{width:100%;min-height:48px;border:0;background:none;display:flex;align-items:center;gap:14px;padding:0 18px;text-align:left;color:var(--fa-ink);font:inherit;cursor:pointer;flex:none}
.fa-mi:active{background:var(--fa-tint)}
.fa-mi svg{color:var(--fa-ink2);flex:none}
.fa-mt{flex:1;font-size:15px;font-weight:600}
.fa-mv{font-size:13px;color:var(--fa-ink3)}
.fa-sheet{position:absolute;left:0;right:0;bottom:0;background:var(--fa-card);border-radius:20px 20px 0 0;padding:10px 16px 28px;display:flex;flex-direction:column;gap:14px;max-height:86vh;overflow-y:auto}
.fa-grab{width:40px;height:4px;border-radius:2px;background:var(--fa-rule);align-self:center}
.fa-sheet-h{display:flex;flex-direction:column;gap:2px}
.fa-sheet-t{font-size:18px;font-weight:700;color:var(--fa-ink)}
.fa-sheet-s{font-size:13px;color:var(--fa-ink3)}
.fa-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.fa-ci{height:92px;border-radius:16px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;padding:11px 12px;text-align:left;font:inherit;cursor:pointer;min-width:0}
.fa-ci svg{color:var(--fa-active)}
.fa-ci:active{background:var(--fa-tint)}
.fa-cl{display:flex;flex-direction:column;gap:1px;min-width:0}
.fa-cl b{font-size:16px;font-weight:700}
.fa-cl span{font-size:12px;color:var(--fa-ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
`;
function faCss() {
  if (document.getElementById("fa-css")) return;
  const s = document.createElement("style");
  (s.id = "fa-css"), (s.textContent = FA_CSS), document.head.appendChild(s);
}
// The field app on its own: the name list shows only the people it is for, under its own name.
{
  const base = showSignIn;
  showSignIn = function () {
    const r = base.apply(this, arguments),
      trim = () => {
        if (!faOnly()) return;
        const si = document.getElementById("signin");
        if (!si) return;
        si.querySelectorAll("[data-signin]").forEach((b) => {
          faCan((DB.users || []).find((u) => u.id === b.dataset.signin)) || b.remove();
        });
        const n = si.querySelector(".brand .name"),
          p = si.querySelector(".box > p");
        n && (n.textContent = "SmartDesign Field");
        p && (p.textContent = "Pick your name once. This phone will remember you.");
      };
    return r && "function" == typeof r.then ? r.then((x) => (trim(), x)) : (trim(), r);
  };
}
