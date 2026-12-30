/*<<fieldfirst.js>>*/
/* ==== the field app's first day, Help, To Do's clock rows and My Hours (lane FA4, Alan 12-17: docs/FIELD_APP_PLAN.md
   "Three looks and the first day"; docs/FIELD_APP.md "The first-day walkthrough reviewed"; mock-ups Welcome1 to
   Welcome11 (20 to 20j), ToDo (9d), Hours (10), Clock (8), Menu and MenuCrew (19, 19a)) ==============================
   Everything here draws only while the field app is on (faOn, src/fieldapp.js); with the switch off nothing here runs
   and the platform is unchanged.

   1. The first-day walkthrough. The first time a person opens the field app it covers the frame, one page at a time:
      language (only where Spanish is open to that person: a field role, and the Spanish reviewed or already theirs,
      the rule the menu's Language row keeps, faEsOpen), look, the clock (field roles only; Allow Location opens the
      location notice, and only I Agree turns the automatic clock on and asks the browser), what the assistant does, its name, then the feature pages (chats, the plus
      button, plans and documents, To Do and hours, and for a foreman running the job), notifications last (Allow
      Notifications asks the browser on that tap only). Back goes a page back; Skip Tour is on the feature pages only
      and goes to notifications. The page reached is kept on the person, so closing the browser resumes there; once
      finished it never shows again. A feature page lists only what that person can open today (the plus page reads
      FA_CREATE's own may()); nothing not built is promised, except the assistant, which Alan asked to describe.
   2. Help (menu, every role): the same pages any time, and Start Again, which runs the whole walkthrough once more.
   3. To Do: the frame's To Do (faTodoHtml) gains what the clock already asks of the person, read from the clock's own
      functions, never copied: for a foreman, the hours waiting on the Crew page of each job (fHoursToApprove, the one
      list Crew > Hours to Approve draws; a row opens that page and its number is that page's rows); for anyone with a
      clock, the open lunch question on their own day (tkLunchSelfHtml, the card their Clock page shows; the row opens
      the Clock page on it). faTodoN, the badge, is unchanged: these rows are the clock's questions, not tasks.
   4. My Hours (menu, field roles with an employee record): the person's own week, Monday to Sunday, one line a day,
      hours only, approved against waiting. Drawn here, not the Clock page hosted: the Clock page shows only the days
      worked so far, no approved/waiting split, and carries the clock card and the entries table above and around it.
      The day's hours are the clock's own reading (timeHoursOf, late time on its day, as tkWeekHtml); the total is
      timeWeekOf, the number on the Clock page and in payroll's week.

   Design gate (BACKLOG §1.16): no new store, list or queue. The walkthrough's progress, finish stamp and the
   assistant's name ride on the person (u.faFirst, u.faAsst), beside the look FA1 keeps there (u.faLook), saved with
   save() and audited. The language is the person's own field (u.lang, esSetLang). Help is a menu row over the same
   pages. To Do's rows read fHoursToApprove and tkLunchSelfHtml (the clock's lists); My Hours reads DB.time through
   timeHoursOf and timeWeekOf. Suite: tests/field_first_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
const FF_IC = {
  arrive: '<path d="M12 21s-6.5-6.1-6.5-11a6.5 6.5 0 0113 0c0 4.9-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>',
  leave: '<path d="M14 4h5v16h-5"/><path d="M10 8l-4 4 4 4M6 12h9"/>',
  steps: '<path d="M8 4c1.7 0 2.5 1.6 2.5 3.5S9.6 12 8 12 5.5 9.4 5.5 7.5 6.3 4 8 4zM6 15h4v2a2 2 0 01-4 0zM16 8c1.7 0 2.5 1.6 2.5 3.5S17.6 16 16 16s-2.5-2.6-2.5-4.5S14.3 8 16 8zM14 19h4v1a2 2 0 01-4 0z"/>',
  write: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 12h7M9 16h5"/>',
  remind: '<path d="M6 16V11a6 6 0 0112 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 004 0"/>',
  ask: '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.5a2.5 2.5 0 014.8.9c0 1.7-2.4 2.1-2.4 3.6M12 17v.2"/>',
  follow: '<path d="M4 12a8 8 0 0113.7-5.6M20 12a8 8 0 01-13.7 5.6"/><path d="M18 3v4h-4M6 21v-4h4"/>',
  speak: '<path d="M4 6a2 2 0 012-2h12a2 2 0 012 2v8a2 2 0 01-2 2h-7l-4 3.5V16H6a2 2 0 01-2-2z"/><path d="M8.5 9h7M8.5 12h4"/>',
  tag: '<circle cx="12" cy="12" r="3.6"/><path d="M15.6 12v1.4a2.6 2.6 0 005.2 0V12a8.8 8.8 0 10-3.4 7"/>',
  read: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
  hold: '<path d="M8 13V5.5a1.5 1.5 0 013 0V11M11 10.5V4.5a1.5 1.5 0 013 0V11M14 10.5V6a1.5 1.5 0 013 0v7.5c0 4-2.5 6.5-6 6.5-2.7 0-4.2-1.2-5.6-3.4L4 14a1.5 1.5 0 012.5-1.6L8 14"/>',
  plans: '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/>',
  change: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/><path d="M9.5 14.5l2 2 3.5-4"/>',
  photo: '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.8"/><path d="M20.5 16l-5-5-8 8"/>',
  list: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4.5 6.5l1 1 2-2.2M4.5 12.5l1 1 2-2.2M4.5 18.5l1 1 2-2.2"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  today: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/><path d="M8.5 14.5h3"/>',
  sched: '<path d="M4 6h9M4 12h14M4 18h7"/><circle cx="17" cy="6" r="1.6"/><circle cx="14" cy="18" r="1.6"/>',
  crew: '<circle cx="9" cy="8" r="3.5"/><path d="M3 20c.6-3.4 3-5.5 6-5.5s5.4 2.1 6 5.5"/><circle cx="17" cy="9" r="2.6"/><path d="M16.5 14.6c2.3.3 4 2 4.5 4.9"/>',
  bell: '<path d="M6 16V11a6 6 0 0112 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 004 0"/>',
  help: '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.5a2.5 2.5 0 014.8.9c0 1.7-2.4 2.1-2.4 3.6M12 17v.2"/>',
  again: '<path d="M4 12a8 8 0 1 0 2.3-5.7"/><path d="M4 4v4h4"/>',
  name: '<path d="M4 7h16v10H4z"/><path d="M8 11h8M8 14h5"/>',
};
FA_IC.help = FF_IC.help;
const ffSvg = (k, n, w) => `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FF_IC[k] || FA_IC[k] || ""}</svg>`;
const ffE = (s) => faEsc(s);
const FF_FIELD = ["foreman", "crew", "driver"];
const ffRole = (u) => String((u && u.role) || "");
const ffFirst = (u) => String((u && u.name) || "").trim().split(/\s+/)[0] || "";

// ---- the assistant's name: on the person (u.faAsst); the frame says "My Assistant" until one is given ---------------------
const ffAsstName = (u) => String((u && u.faAsst) || "").trim().slice(0, 24);
function ffSetAsst(name, how) {
  const u = faMe();
  if (!u) return !1;
  const was = ffAsstName(u),
    now = String(name || "").replace(/\s+/g, " ").trim().slice(0, 24);
  if (was === now) return !0;
  now ? (u.faAsst = now) : delete u.faAsst;
  try {
    "function" == typeof audit && audit("user", u.id, "assistant name", was, now);
  } catch (e) {}
  ffSaveNow();
  toast(now ? `Your assistant is ${now}` : "Your assistant is My Assistant again", () => ffOpenSetting("name"));
  how !== "quiet" && render();
  return !0;
}
// a choice the person makes here is written at once, not after the save's pause, so closing the browser keeps it
function ffSaveNow() {
  try {
    "function" == typeof saveNow ? saveNow() : save();
  } catch (e) {
    save();
  }
}

// ---- the pages ---------------------------------------------------------------------------------------------------------
// who may see Spanish: the menu's own rule (faEsOpen): a field role, and the words reviewed or already theirs
const ffLangMay = (u) => !!u && ("function" == typeof faEsOpen ? faEsOpen(u) : !1);
const ffClockMay = (u) => !!u && FF_FIELD.includes(ffRole(u)) && !!faClockView();
const ffHoursMay = (u) => !!u && FF_FIELD.includes(ffRole(u)) && !!ffEmp();
// the person's own employee record: the clock's own reading of who is clocking (tkgEmp, myEmp)
function ffEmp() {
  try {
    return ("function" == typeof tkgEmp ? tkgEmp() : "function" == typeof myEmp ? myEmp() : null) || null;
  } catch (e) {
    return null;
  }
}
const FF_FEATURE = ["chats", "plus", "plans", "todo", "job"];
// the step counter is not built: the clock page tells a person their steps are counted only once something counts them
const FF_STEPS_BUILT = () => "function" == typeof tkSteps;
// each page: what it says and, for a row, whether this person has it today
const FF_PAGES = {
  lang: { name: "Language" },
  look: { name: "Look", title: "Pick your look", sub: "You can change it any time in Settings." },
  clock: {
    name: "The Clock",
    title: "Your clock runs itself",
    sub: "The app needs your location while you work.",
    rows: () =>
      [
        ["arrive", "Arrive at the site", "You are clocked in. No button."],
        ["leave", "Leave the site", "You are clocked out. A trip to the van at the curb does not count."],
      ].concat(FF_STEPS_BUILT() ? [["steps", "Steps", "Counted only while you are clocked in."]] : []),
    btn: "Allow Location",
  },
  asst: {
    name: "Your Assistant",
    title: "Meet your assistant",
    sub: "It works for you. Nothing is sent without your OK.",
    rows: [
      ["write", "It writes up your day", "Send photos and say what got done. No forms."],
      ["request", "It gets your materials", "Say what you need and when. It writes the request."],
      ["remind", "It reminds you", "Tasks, deliveries and inspections, before they are due."],
      ["ask", "Ask it anything", "The plans, a task, who to call."],
      ["follow", "It follows up", "When someone tags you or asks you for something."],
      ["speak", "It speaks your language", "Talk or type, in Spanish or English."],
    ],
  },
  name: { name: "Assistant Name", title: "Give it a name", sub: "You can change it any time in Settings." },
  chats: {
    name: "Chats",
    title: "One place to talk",
    sub: "Every job has its own chats.",
    rows: [
      ["chats", "Job chats", "Only your jobs. Photos and files."],
      ["tag", "Tag someone with @", "They are told right away."],
      ["read", "Who read it", "See who read your message and when."],
      ["hold", "Hold a message", "Make a task or a follow-up, or give it to someone."],
    ],
  },
  plus: {
    name: "The Plus Button",
    title: "One button on site",
    sub: "Tap the plus button from any screen.",
    // the plus sheet's own list (FA_CREATE), only what this person can make today
    rows: () => {
      const say = {
        camera: "Photos on the job.",
        request: "Say what you need and when.",
        delivery: "Take a photo of what arrived.",
        flag: "Safety, damage or a delay. The right person is told.",
        document: "A file from this phone.",
      };
      return FA_CREATE.filter((x) => !x.only && say[x.k] && (() => {
        try {
          return x.may();
        } catch (e) {
          return !1;
        }
      })()).map((x) => [x.ic, x.t, say[x.k]]);
    },
  },
  plans: {
    name: "Plans and Documents",
    title: "Always the latest plans",
    sub: "Every job's documents are on your phone.",
    rows: [
      ["plans", "Plans and documents", "By folder. Open any sheet."],
      ["change", "When a plan changes", "It shows first on the job's Today, to review."],
      ["photo", "Photos", "Every photo on the job, in one place."],
    ],
  },
  todo: {
    name: "To Do and Hours",
    title: "Nothing gets forgotten",
    sub: "Everything that needs you is in one place.",
    rows: (u) =>
      [
        ["todo", "To Do", "What needs you, in one list."],
        ["list", "Tasks", "Yours, with the date. Tap Done when it is done."],
        ffHoursMay(u) ? ["hours", "My Hours", "Your week, day by day. Check them any time."] : null,
        ["menu", "The menu", "Material requests, settings and help."],
      ].filter(Boolean),
  },
  job: {
    name: "Running the Job",
    title: "Running the job",
    sub: "For foremen and leads.",
    rows: () =>
      [
        ["today", "Today", "Each job opens on what needs you and who is on site."],
        ["sched", "Schedule", "See the timeline. Tap a bar for its tasks and photos."],
        ["crew", "Crew hours", "Approve them each day. Move hours between tasks."],
        faMay("req") ? ["material", "Material requests", "Your crew asks you. You send what is needed."] : null,
      ].filter(Boolean),
  },
  notify: {
    name: "Notifications",
    title: "Do not miss a change",
    sub: "The app tells you when something needs you.",
    rows: [
      ["change", "A plan changed", "You see what changed before you build it."],
      ["tag", "Someone tagged you", "So you can answer right away."],
      ["delivery", "A task or a delivery", "When something is given to you or arrives."],
    ],
    btn: "Allow Notifications",
  },
};
// the person's pages, in order
function ffPagesFor(u) {
  if (!u) return [];
  return [
    ffLangMay(u) ? "lang" : "",
    "look",
    ffClockMay(u) ? "clock" : "",
    "asst",
    "name",
    "chats",
    "plus",
    "plans",
    "todo",
    "foreman" === ffRole(u) ? "job" : "",
    "notify",
  ].filter(Boolean);
}
const ffRowsOf = (k, u) => {
  const R = FF_PAGES[k] && FF_PAGES[k].rows;
  return ("function" == typeof R ? R(u) : R) || [];
};

// ---- where the person is in it: on the person (u.faFirst = { page, at, done, runs }) --------------------------------------
const ffDone = (u) => !!(u && u.faFirst && u.faFirst.done);
const ffNeeds = (u) => !!u && !ffDone(u);
function ffPage(u) {
  const L = ffPagesFor(u),
    k = u && u.faFirst && u.faFirst.page;
  return L.includes(k) ? k : L[0];
}
function ffGo(k) {
  const u = faMe();
  if (!u || !ffPagesFor(u).includes(k)) return;
  u.faFirst = Object.assign({}, u.faFirst || {}, { page: k, at: appNowIso() });
  ffSaveNow();
  ffDraw(u);
  try {
    document.getElementById("ff-first").scrollTop = 0;
  } catch (e) {}
}
function ffStep(d) {
  const u = faMe(),
    L = ffPagesFor(u),
    i = L.indexOf(ffPage(u));
  if (d > 0 && i >= L.length - 1) return ffFinish();
  const k = L[Math.max(0, Math.min(L.length - 1, i + d))];
  k && ffGo(k);
}
function ffFinish() {
  const u = faMe();
  if (!u) return;
  const runs = ((u.faFirst && +u.faFirst.runs) || 0) + 1;
  u.faFirst = { page: "", at: appNowIso(), done: appNowIso(), runs: runs };
  try {
    "function" == typeof audit && audit("user", u.id, "first-day walkthrough", "", runs > 1 ? "seen again" : "finished");
  } catch (e) {}
  ffSaveNow();
  ffDraw(u);
  render();
  toast("You are set up. Help in the menu shows these pages again", () => faGoOwn("help"));
}
// Help > Start Again: the whole walkthrough once more, from its first page
function ffAgain() {
  const u = faMe();
  if (!u) return;
  u.faFirst = { page: ffPagesFor(u)[0], at: appNowIso(), done: "", runs: (u.faFirst && +u.faFirst.runs) || 0 };
  try {
    "function" == typeof audit && audit("user", u.id, "first-day walkthrough", "", "started again");
  } catch (e) {}
  ffSaveNow();
  faGoOwn("home", !1);
}
// a choice's Open: during the walkthrough, the page it was made on; after it, where it is changed (Settings, Language)
function ffOpenSetting(kind) {
  const u = faMe(),
    page = { look: "look", name: "name", lang: "lang", clock: "clock" }[kind];
  if (u && ffNeeds(u) && page && ffPagesFor(u).includes(page)) return ffGo(page);
  faGoOwn("lang" === kind ? "language" : "name" === kind ? "asstname" : "clock" === kind ? "clock" : "settings");
}

// ---- the pages drawn ---------------------------------------------------------------------------------------------------------
const ffRowsHtml = (L) =>
  L.length
    ? `<div class="ff-card">${L.map(([ic, t, s]) => `<div class="ff-row"><span class="ff-ic">${ffSvg(ic, 22)}</span><span class="ff-mid"><span class="ff-rt">${ffE(t)}</span><span class="ff-rs">${ffE(s)}</span></span></div>`).join("")}</div>`
    : "";
const ffHead = (t, s, skip) => `<div class="ff-head"${skip ? " data-es-skip" : ""}><div class="ff-t">${ffE(t)}</div>${s ? `<div class="ff-s">${ffE(s)}</div>` : ""}</div>`;
function ffLangHtml(u) {
  const cur = "es" === u.lang ? "es" : "en",
    opt = (k, t, s) =>
      `<button type="button" class="ff-opt${k === cur ? " on" : ""}" data-ff-lang="${k}" aria-pressed="${k === cur}" data-es-skip><span class="ff-mid"><span class="ff-ot">${t}</span><span class="ff-rs">${s}</span></span><span class="ff-radio${k === cur ? " on" : ""}" aria-hidden="true">${k === cur ? ffSvg("check", 16, 2.6) : ""}</span></button>`;
  // both languages, so the page reads before one is chosen (Spanish first, as drawn)
  return `<div class="ff-head" data-es-skip><div class="ff-t">Elige tu idioma</div><div class="ff-s">Choose your language</div></div>${opt("es", "Espa\u00f1ol", "Las pantallas en espa\u00f1ol")}${opt("en", "English", "The screens in English")}`;
}
// a small picture of each look, in that look's own named colors
const ffMini = (k) => `<span class="ff-mini ff-mini-${k}" aria-hidden="true"><i class="h"></i><span class="b"><i></i><i></i></span><i class="p"></i></span>`;
function ffLookHtml(u) {
  const cur = faLookOf(u),
    say = { mono: "Same as the office system", paper: "Black on warm paper", blue: "Blue on cool gray" };
  return `${ffHead(FF_PAGES.look.title, FF_PAGES.look.sub)}${FA_LOOKS.map(
    ([k, l]) =>
      `<button type="button" class="ff-opt ff-look${k === cur ? " on" : ""}" data-ff-look="${k}" aria-pressed="${k === cur}">${ffMini(k)}<span class="ff-mid"><span class="ff-ot">${ffE(l)}</span><span class="ff-rs">${ffE(say[k])}</span></span><span class="ff-radio${k === cur ? " on" : ""}" aria-hidden="true">${k === cur ? ffSvg("check", 16, 2.6) : ""}</span></button>`,
  ).join("")}`;
}
let ffDraft = null; // the name as it is being typed
const ffExLine = (u, n) => (n ? `Hi ${ffFirst(u) || "there"}. I am ${n}. Do you need any materials for tomorrow?` : `Hi ${ffFirst(u) || "there"}. I am your assistant. Do you need any materials for tomorrow?`);
function ffNameHtml(u, id) {
  const n = null !== ffDraft ? ffDraft : ffAsstName(u);
  return `${ffHead(FF_PAGES.name.title, FF_PAGES.name.sub)}<label class="ff-lab" for="${id}">Name</label><input id="${id}" class="ff-in" type="text" maxlength="24" autocomplete="off" enterkeyhint="done" placeholder="Sol" value="${ffE(n)}" data-nocase><div class="ff-ex" data-ff-ex><div class="ff-exh"><span class="ff-exav" aria-hidden="true">${ffSvg("spark", 18)}</span><span class="ff-mid"><b data-ff-exname${n ? " data-nocase" : ""}>${ffE(n || "My Assistant")}</b><span class="ff-rs">Your assistant</span></span></div><div class="ff-b a" data-ff-exline>${ffE(ffExLine(u, n))}</div><div class="ff-b me">Two boxes of 3 inch screws.</div><div class="ff-b a">I wrote the request. Send it?<span class="ff-chips" aria-hidden="true"><span>Send</span><span>Change</span></span></div></div>`;
}
function ffBodyHtml(k, u, id) {
  if ("lang" === k) return ffLangHtml(u);
  if ("look" === k) return ffLookHtml(u);
  if ("name" === k) return ffNameHtml(u, id || "ff-name");
  const P = FF_PAGES[k];
  return P ? ffHead(P.title, P.sub) + ffRowsHtml(ffRowsOf(k, u)) : "";
}
function ffPageHtml(u) {
  const L = ffPagesFor(u),
    k = ffPage(u),
    i = L.indexOf(k),
    P = FF_PAGES[k] || {},
    dots = L.map((x, j) => `<span class="${j === i ? "on" : ""}"></span>`).join(""),
    skip = FF_FEATURE.includes(k),
    next = P.btn || "Continue";
  return `<div class="ff-wrap" data-ff-page="${k}" data-ff-n="${i + 1}" data-ff-total="${L.length}"><div class="ff-top">${
    i > 0 ? `<button type="button" class="ff-back" data-ff-back aria-label="Back">${ffSvg("back", 24, 2)}</button>` : `<span class="ff-back" aria-hidden="true"></span>`
  }<div class="ff-dots" role="img" aria-label="Step ${i + 1} of ${L.length}" data-ff-steps>${dots}</div><span class="ff-back" aria-hidden="true"></span></div><div class="ff-body">${ffBodyHtml(k, u)}</div><div class="ff-acts"><button type="button" class="ff-btn ff-primary" data-ff-next data-fa-primary>${ffE(next)}</button>${
    skip ? `<button type="button" class="ff-btn ff-quiet" data-ff-skip>Skip Tour</button>` : "name" === k ? `<button type="button" class="ff-btn ff-quiet" data-ff-skipname>Skip Name</button>` : ""
  }</div></div>`;
}
let ffLast = "";
function ffDraw(u) {
  u = u || faMe();
  const on = "function" == typeof faOn && faOn() && ffNeeds(u),
    old = document.getElementById("ff-first");
  document.body.classList.toggle("ff-on", !!on);
  if (!on) {
    old && old.remove();
    ffLast = "";
    ffDraft = null;
    return;
  }
  ffCss();
  const el = old || faEl("ff-first");
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-modal", "true");
  el.setAttribute("aria-label", "First day");
  const html = ffPageHtml(u),
    typing = document.activeElement && "ff-name" === document.activeElement.id && el.querySelector('[data-ff-page="name"]') && "name" === ffPage(u);
  if (typing) return;
  if (html === ffLast && el.querySelector("[data-ff-page]")) return;
  el.innerHTML = html;
  ffLast = html;
}

// ---- Help: the pages again, and Start Again ---------------------------------------------------------------------------------
let ffHelpKey = "";
const ffHelpPages = (u) => ffPagesFor(u).filter((k) => !["lang", "look", "name"].includes(k));
function ffHelpHtml(u) {
  return `<div class="fa-sec">The App</div>${ffHelpPages(u)
    .map((k) => `<button type="button" class="fa-row fa-opt" data-ff-help="${k}"><span class="fa-mid"><span class="fa-rt">${ffE(FF_PAGES[k].name)}</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`)
    .join("")}<div class="fa-sec">First Day</div><button type="button" class="fa-row fa-opt" data-ff-again><span class="ff-ic sm">${ffSvg("again", 20)}</span><span class="fa-mid"><span class="fa-rt">Start Again</span><span class="fa-l2">Every first-day page, from the start</span></span></button>`;
}
function ffHelpPageHtml(u) {
  const k = ffHelpPages(u).includes(ffHelpKey) ? ffHelpKey : ffHelpPages(u)[0];
  return `<div class="ff-wrap ff-in-frame" data-ff-page="${k}"><div class="ff-body">${ffBodyHtml(k, u)}</div></div>`;
}

// ---- Settings: the assistant's name -------------------------------------------------------------------------------------------
function ffSettingsMore(u) {
  const n = ffAsstName(u);
  return `<div class="fa-sec">Assistant</div><button type="button" class="fa-row fa-opt" data-ff-asstname><span class="fa-mid"><span class="fa-rt">Assistant Name</span><span class="fa-l2"${n ? " data-nocase" : ""}>${ffE(n || "My Assistant")}</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`;
}
function ffAsstNameHtml(u) {
  return `<div class="ff-wrap ff-in-frame" data-ff-page="name"><div class="ff-body">${ffNameHtml(u, "ff-name2")}</div><div class="ff-acts"><button type="button" class="ff-btn ff-primary" data-ff-savename data-fa-primary>Save Name</button></div></div>`;
}

// ---- To Do: what the clock asks of the person (read from the clock; faTodoN is unchanged) ---------------------------------
// the foreman's hours to approve, per job: the rows Crew > Hours to Approve draws for that job (fHoursToApprove), less his own
function ffHoursToApprove(u) {
  if (!u || "foreman" !== ffRole(u) || !faMay("fcrew") || "function" != typeof fHoursToApprove) return [];
  return faJobs(u)
    .map((p) => {
      // only hours he can act on: his own sent day goes to the coordinator, and shows on his My Hours as waiting
      const me = (ffEmp() || {}).id,
        E = (fHoursToApprove(p).entries || []).filter((t) => t.empId !== me);
      return { p: p, n: E.length, people: new Set(E.map((t) => t.empId)).size };
    })
    .filter((x) => x.n);
}
// the person's own open question on their clock: the lunch question their Clock page asks (tkLunchSelfHtml)
function ffClockQuestion(u) {
  if (!u || !FF_FIELD.includes(ffRole(u)) || "function" != typeof tkLunchSelfHtml) return "";
  const emp = ffEmp(),
    h = emp ? tkLunchSelfHtml(emp) : "",
    m = /<b>([^<]+)<\/b>/.exec(h || "");
  return m ? m[1].replace(/&#39;/g, "'").replace(/&amp;/g, "&") : "";
}
function ffTodoMore(u) {
  const H = ffHoursToApprove(u),
    q = ffClockQuestion(u),
    N = H.reduce((a, x) => a + x.n, 0);
  let html = "";
  if (H.length)
    html += `<div class="fa-sec fa-todo-h" data-ff-hours><span>Hours to Approve</span> <span class="fa-cnt" data-ff-hrsn>${N}</span></div>${H.map(
      (x) =>
        `<button type="button" class="fa-row ff-todo-row" data-ff-hrsjob="${ffE(x.p.id)}"><span class="ff-ic sm">${ffSvg("crew", 20)}</span><span class="fa-mid"><span class="fa-rt" data-nocase>${ffE(msgJobName(x.p))}</span><span class="fa-l2" data-ff-hrsrow-n="${x.n}">${x.n} ${1 === x.n ? "entry" : "entries"} from ${x.people} ${1 === x.people ? "person" : "people"}</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`,
    ).join("")}`;
  if (q)
    html += `<div class="fa-sec fa-todo-h" data-ff-clockh><span>Your Clock</span> <span class="fa-cnt">1</span></div><button type="button" class="fa-row ff-todo-row" data-ff-clockq><span class="ff-ic sm">${ffSvg("clock", 20)}</span><span class="fa-mid"><span class="fa-rt">${ffE(q)}</span><span class="fa-l2">Answer on your Clock</span></span><span class="fa-chev">${faSvg("chev", 18, 2)}</span></button>`;
  return html;
}

// ---- My Hours: the person's own week, one line a day, hours only --------------------------------------------------------------
const ffLive = (t) => !!t && !/^(void|rejected)$/.test(String(t.status || ""));
const ffApproved = (t) => "approved" === t.status || !!t.payrollId;
// a day's hours as the clock reads them (tkWeekHtml): punches counted once where two overlap, late time on its day
function ffDayH(L) {
  return r2(timeHoursOf(L.filter((t) => !t.forDate)) + L.filter((t) => t.forDate).reduce((a, t) => a + hoursOf(t), 0));
}
function ffWeekOf(emp) {
  const td = today(),
    W = timeWeekOf(emp.id, td),
    L = (DB.time || []).filter((t) => t.empId === emp.id && ffLive(t)),
    days = [];
  let appr = 0;
  for (let i = 0; i < 7; i++) {
    const d = iso(addDays(parse(W.from), i)),
      D = L.filter((t) => timeWorkDay(t) === d),
      h = ffDayH(D),
      a = Math.min(h, ffDayH(D.filter(ffApproved)));
    appr += a;
    days.push({ d: d, h: h, a: r2(a), w: r2(Math.max(0, h - a)) });
  }
  appr = r2(appr);
  return { from: W.from, to: W.to, total: W.hours, appr: Math.min(appr, W.hours), wait: r2(Math.max(0, W.hours - appr)), days: days, td: td };
}
const FF_DAY = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const ffHm = (h) => ("function" == typeof tkHm ? tkHm(h) : `${r2(h)} h`);
const ffMd = (d) => ("function" == typeof tkMd ? tkMd(d) : fmt(d));
function ffHoursHtml(u) {
  const emp = ffEmp();
  if (!emp) return `<div class="fa-empty">Your hours show here once the office links you to your employee record.</div>`;
  const W = ffWeekOf(emp);
  return `<div class="ff-wk"><div class="ff-wkh" data-ff-week><b>Week of ${ffE(ffMd(W.from))} to ${ffE(ffMd(W.to))}</b></div>${W.days
    .map((x) => {
      const dn = new Date(`${x.d}T12:00:00`).getDay(),
        st = !x.h ? "" : !x.w ? "Approved" : !x.a ? "Waiting" : `${ffHm(x.a)} approved`;
      return `<div class="ff-day${x.d === W.td ? " today" : ""}" data-ff-day="${x.d}"><span class="ff-mid"><span class="ff-dn">${x.d === W.td ? "Today" : FF_DAY[dn]}</span><span class="ff-dd">${ffE(ffMd(x.d))}</span></span><span class="ff-dr"><b data-ff-h="${x.h}">${x.h ? ffE(ffHm(x.h)) : "No hours"}</b>${st ? `<span class="ff-st ${x.w ? "wait" : "ok"}" data-ff-st>${ffE(st)}</span>` : ""}</span></div>`;
    })
    .join("")}<div class="ff-day ff-tot"><span class="ff-mid"><span class="ff-dn">Total</span></span><span class="ff-dr"><b data-ff-total="${W.total}">${ffE(ffHm(W.total))}</b></span></div><div class="ff-day ff-sub"><span class="ff-mid"><span class="ff-dn">Approved</span></span><span class="ff-dr"><b data-ff-appr="${W.appr}">${ffE(ffHm(W.appr))}</b></span></div><div class="ff-day ff-sub"><span class="ff-mid"><span class="ff-dn">Waiting</span></span><span class="ff-dr"><b data-ff-wait="${W.wait}">${ffE(ffHm(W.wait))}</b></span></div></div>`;
}

// ---- the frame's hand-over points (src/fieldapp.js): own screens, their titles, Back, the overlay ----------------------------
const FF_OWN = { help: "Help", helppage: "", hours: "My Hours", asstname: "Assistant Name" };
const ffOwns = (scr) => scr in FF_OWN;
function ffTitle(scr) {
  if (!ffOwns(scr)) return "";
  if ("helppage" === scr) {
    const P = FF_PAGES[ffHelpKey];
    return P ? P.name : "Help";
  }
  return FF_OWN[scr];
}
function ffOwnHtml(scr, u) {
  ffCss();
  const body = "help" === scr ? ffHelpHtml(u) : "helppage" === scr ? ffHelpPageHtml(u) : "hours" === scr ? ffHoursHtml(u) : "asstname" === scr ? ffAsstNameHtml(u) : "";
  return `<section data-fa-screen="${scr}" id="ff-${scr}">${body}</section>`;
}

// ---- taps -----------------------------------------------------------------------------------------------------------------------
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#ff-first, #fa-page")) return;
  let b;
  if ((b = t.closest("[data-ff-lang]"))) {
    e.preventDefault();
    const u = faMe(),
      k = b.dataset.ffLang;
    if (!u || (u.lang || "en") === k) return;
    "function" == typeof esSetLang && esSetLang(u.id, k);
    ffSaveNow();
    return void toast("es" === k ? "Listo: la app est\u00e1 en espa\u00f1ol" : "Done: the app is in English", () => ffOpenSetting("lang"));
  }
  if ((b = t.closest("[data-ff-look]"))) return e.preventDefault(), void (faSetLook(b.dataset.ffLook, () => ffOpenSetting("look")) && ffSaveNow());
  if ((b = t.closest("[data-ff-back]"))) return e.preventDefault(), void ffStep(-1);
  if ((b = t.closest("[data-ff-skip]"))) return e.preventDefault(), void ffGo("notify");
  if ((b = t.closest("[data-ff-skipname]"))) return e.preventDefault(), (ffDraft = null), void ffStep(1);
  if ((b = t.closest("[data-ff-next]"))) {
    e.preventDefault();
    const k = ffPage(faMe());
    if ("clock" === k) {
      // "Your clock runs itself" is true only for a person who read the location notice and agreed, so Allow Location
      // opens that notice (tkGeoNotice, the one the Clock page uses). I Agree turns the automatic clock on and asks the
      // browser, on that tap; Not Now asks nothing and leaves the clock manual. Either way the walkthrough moves on.
      const me = faMe();
      if ("function" == typeof tkGeoNotice && "function" == typeof tkgAcked && me && !tkgAcked(me))
        return void tkGeoNotice({ laterNotify: !0, open: () => ffOpenSetting("clock"), after: () => ffStep(1) });
      // already agreed (the walkthrough seen again): the browser is asked here, on the person's tap
      try {
        "function" == typeof getGeo ? getGeo().catch(() => {}) : navigator.geolocation && navigator.geolocation.getCurrentPosition(() => {}, () => {});
      } catch (x) {}
    }
    if ("notify" === k) {
      try {
        "Notification" in window && "default" === Notification.permission && Promise.resolve(Notification.requestPermission()).catch(() => {});
      } catch (x) {}
    }
    if ("name" === k) {
      const f = document.getElementById("ff-name"),
        n = f ? f.value : ffDraft || "";
      ffDraft = null;
      String(n || "").trim() && ffSetAsst(n, "quiet");
    }
    return void ffStep(1);
  }
  if ((b = t.closest("[data-ff-help]"))) return e.preventDefault(), (ffHelpKey = b.dataset.ffHelp), void faGoOwn("helppage");
  if ((b = t.closest("[data-ff-again]"))) return e.preventDefault(), void ffAgain();
  if ((b = t.closest("[data-ff-asstname]"))) return e.preventDefault(), (ffDraft = null), void faGoOwn("asstname");
  if ((b = t.closest("[data-ff-savename]"))) {
    e.preventDefault();
    const f = document.getElementById("ff-name2");
    ffDraft = null;
    ffSetAsst(f ? f.value : "", "quiet");
    return void faBack();
  }
  if ((b = t.closest("[data-ff-hrsjob]"))) {
    e.preventDefault();
    const pid = b.dataset.ffHrsjob;
    "function" == typeof setCurrent && (!S || S.id !== pid) && setCurrent(pid);
    return void faOpenView("fcrew", "Hours to Approve", "h:Hours to approve");
  }
  if ((b = t.closest("[data-ff-clockq]"))) {
    e.preventDefault();
    const v = faClockView();
    return void (v ? ("function" == typeof fckHtml ? faGoOwn("clock") : faOpenView(v, "Clock", "[data-tklself]")) : 0);
  }
});
// the name as it is typed: the example line follows it (no redraw, so the keyboard stays up)
document.addEventListener("input", (e) => {
  const f = e.target;
  if (!f || ("ff-name" !== f.id && "ff-name2" !== f.id)) return;
  ffDraft = f.value;
  const root = f.closest(".ff-wrap"),
    n = String(f.value || "").trim(),
    u = faMe();
  if (!root) return;
  const nm = root.querySelector("[data-ff-exname]"),
    ln = root.querySelector("[data-ff-exline]");
  // with no name the heading is the app's own words, in the person's language; a name is theirs and is never translated
  nm &&
    (n ? nm.setAttribute("data-nocase", "") : nm.removeAttribute("data-nocase"),
    (nm.textContent = n || ("function" == typeof esOn && esOn() && "function" == typeof esT ? esT("My Assistant") : "My Assistant")));
  ln && (ln.textContent = ffExLine(u, n));
});
document.addEventListener("keydown", (e) => {
  const f = e.target;
  if ("Enter" !== e.key || !f || ("ff-name" !== f.id && "ff-name2" !== f.id)) return;
  e.preventDefault();
  const b = document.querySelector("ff-name" === f.id ? "#ff-first [data-ff-next]" : "#fa-page [data-ff-savename]");
  b && b.click();
});

// ---- the look: the frame's named colors only ---------------------------------------------------------------------------------
const FF_CSS = `
body.fa-on{--fa-mono-ink:#0E0E0E;--fa-mono-tint:#EFEFEF;--fa-paper-card:#FFFDF8;--fa-paper-ink:#1B1A17;--fa-paper-rule:#E3DED3;--fa-blue-card:#FFFFFF;--fa-blue-ink:#171C28;--fa-blue-rule:#E6E8EC}
#ff-first{position:fixed;inset:0;z-index:65;background:var(--fa-ground);color:var(--fa-ink);font-family:Inter,system-ui,sans-serif;overflow-y:auto;overflow-x:hidden;-webkit-overflow-scrolling:touch}
#ff-first *,#fa-page .ff-wrap *{box-sizing:border-box}
body.ff-on #fsay,body.ff-on .m-callbar,body.ff-on .p2n-resume{display:none!important}
/* a toast while the walkthrough is up sits under the page's top row, never over its buttons at the bottom */
body.ff-on #toast{top:64px!important;bottom:auto!important}
.ff-wrap{min-height:100%;display:flex;flex-direction:column;padding:0 16px;max-width:560px;margin:0 auto}
.ff-in-frame{min-height:0;padding:8px 16px 24px;background:var(--fa-ground)}
.ff-top{display:flex;align-items:center;justify-content:space-between;padding:calc(10px + var(--fa-sat,0px)) 0 2px;min-height:56px}
.ff-back{width:44px;height:44px;border:0;background:none;color:var(--fa-ink);display:flex;align-items:center;justify-content:center;border-radius:22px;padding:0;flex:none;cursor:pointer}
button.ff-back:active{background:var(--fa-tint)}
.ff-dots{display:flex;gap:6px;align-items:center;justify-content:center}
.ff-dots span{width:6px;height:6px;border-radius:3px;background:var(--fa-rule)}
.ff-dots span.on{width:22px;background:var(--fa-ink)}
.ff-body{display:flex;flex-direction:column;gap:12px}
.ff-head{display:flex;flex-direction:column;gap:6px;padding:10px 4px 6px}
.ff-t{font-size:26px;font-weight:700;line-height:1.2;color:var(--fa-ink)}
.ff-s{font-size:15px;line-height:1.4;color:var(--fa-ink2)}
.ff-card{background:var(--fa-card);border-radius:16px;padding:4px 16px}
.ff-row{display:flex;align-items:center;gap:14px;padding:12px 0;border-bottom:1px solid var(--fa-rule)}
.ff-row:last-child{border-bottom:0}
.ff-ic{width:44px;height:44px;border-radius:12px;background:var(--fa-tint);color:var(--fa-ink);display:flex;align-items:center;justify-content:center;flex:none}
.ff-ic.sm{width:40px;height:40px}
.ff-mid{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.ff-rt{font-size:16px;font-weight:600;line-height:1.3;color:var(--fa-ink)}
.ff-rs{font-size:14px;line-height:1.35;color:var(--fa-ink3)}
.ff-opt{width:100%;min-height:76px;border-radius:16px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);display:flex;align-items:center;gap:14px;padding:10px 16px;text-align:left;font:inherit;cursor:pointer}
.ff-opt.on{border:2px solid var(--fa-ink)}
.ff-ot{font-size:19px;font-weight:700}
.ff-look .ff-ot{font-size:17px}
.ff-radio{width:24px;height:24px;border-radius:12px;border:2px solid var(--fa-ink3);flex:none;display:flex;align-items:center;justify-content:center;color:var(--fa-card)}
.ff-radio.on{border:0;background:var(--fa-ink)}
.ff-mini{width:84px;height:66px;border-radius:10px;overflow:hidden;display:flex;flex-direction:column;flex:none;border:1px solid var(--fa-rule)}
.ff-mini .h{display:block;height:14px;margin:6px 30% 4px 6px;border-radius:3px}
.ff-mini .b{flex:1;display:flex;flex-direction:column;gap:4px;padding:5px 6px}
.ff-mini .b i{display:block;height:6px;border-radius:3px}
.ff-mini .p{display:block;height:10px;margin:0 22% 6px;border-radius:5px}
.ff-mini-mono{background:var(--fa-mono-ground)} .ff-mini-mono .h{background:var(--fa-mono-ink)} .ff-mini-mono .b{background:var(--fa-mono-card)} .ff-mini-mono .b i{background:var(--fa-mono-rule)} .ff-mini-mono .p{background:var(--fa-mono-primary)}
.ff-mini-paper{background:var(--fa-paper-ground)} .ff-mini-paper .h{background:var(--fa-paper-ink)} .ff-mini-paper .b{background:var(--fa-paper-card)} .ff-mini-paper .b i{background:var(--fa-paper-rule)} .ff-mini-paper .p{background:var(--fa-paper-primary)}
.ff-mini-blue{background:var(--fa-blue-ground)} .ff-mini-blue .h{background:var(--fa-blue-ink)} .ff-mini-blue .b{background:var(--fa-blue-card)} .ff-mini-blue .b i{background:var(--fa-blue-rule)} .ff-mini-blue .p{background:var(--fa-blue-primary)}
.ff-lab{font-size:13px;font-weight:700;color:var(--fa-ink3);padding:0 4px}
.ff-in{width:100%;height:54px;border-radius:14px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:18px;padding:0 16px}
.ff-in:focus{outline:2px solid var(--fa-ink);outline-offset:1px}
.ff-ex{background:var(--fa-card);border-radius:16px;padding:12px 14px;display:flex;flex-direction:column;gap:8px}
.ff-exh{display:flex;align-items:center;gap:10px;padding-bottom:6px;border-bottom:1px solid var(--fa-rule)}
.ff-exh b{font-size:15px}
.ff-exav{width:34px;height:34px;border-radius:17px;background:var(--fa-ink);color:var(--fa-card);display:flex;align-items:center;justify-content:center;flex:none}
.ff-b{max-width:86%;font-size:14px;line-height:1.35;padding:8px 11px;border-radius:14px;background:var(--fa-tint);color:var(--fa-ink);align-self:flex-start;overflow-wrap:anywhere}
.ff-b.me{align-self:flex-end;background:var(--fa-primary);color:var(--fa-on-primary)}
.ff-chips{display:flex;gap:8px;margin-top:8px}
.ff-chips span{font-size:13px;font-weight:600;padding:5px 12px;border-radius:12px;background:var(--fa-card);border:1px solid var(--fa-rule)}
.ff-acts{margin-top:auto;display:flex;flex-direction:column;gap:10px;padding:20px 0 22px}
.ff-in-frame .ff-acts{margin-top:8px}
.ff-btn{width:100%;height:54px;border-radius:14px;font:inherit;font-size:17px;font-weight:600;cursor:pointer}
.ff-primary{border:0;background:var(--fa-primary);color:var(--fa-on-primary)}
.ff-quiet{border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink)}
.ff-todo-row{min-height:64px}
.ff-wk{background:var(--fa-card);min-height:100%;padding:0 16px 16px}
.ff-wkh{padding:16px 0 10px;font-size:16px;color:var(--fa-ink)}
.ff-day{display:flex;align-items:center;gap:12px;min-height:56px;padding:8px 0;border-bottom:1px solid var(--fa-rule)}
.ff-day.today .ff-dn{color:var(--fa-active)}
.ff-dn{font-size:16px;font-weight:600;color:var(--fa-ink)}
.ff-dd{font-size:13px;color:var(--fa-ink3)}
.ff-dr{display:flex;flex-direction:column;align-items:flex-end;gap:2px;flex:none}
.ff-dr b{font-size:16px;font-weight:700;color:var(--fa-ink)}
.ff-st{font-size:12px;font-weight:600}
.ff-st.ok{color:var(--fa-ok)}
.ff-st.wait{color:var(--fa-warn)}
.ff-tot{border-bottom:2px solid var(--fa-ink)}
.ff-tot .ff-dn,.ff-tot b{font-size:17px;font-weight:700}
.ff-sub{min-height:44px}
.ff-sub .ff-dn{font-weight:500;color:var(--fa-ink2)}
`;
function ffCss() {
  if (document.getElementById("ff-css")) return;
  const s = document.createElement("style");
  (s.id = "ff-css"), (s.textContent = FF_CSS), document.head.appendChild(s);
}
