/*<<fieldchat.js>>*/
/* ==== the field app's chat screen (lane FA2, Alan 12-16/17: docs/FIELD_APP.md pages 2, 3, 4, 5b, 12; mock-ups Chat,
   Options, Info, PlusChat, Mention, MentionFilter, ColorM_Chat) ==================================================
   The frame (src/fieldapp.js) used to open the platform's own conversation inside itself, which showed the thread's
   name twice and kept the platform's colors. This is the field app's own chat screen, drawn in #fa-page while the
   switch is on (faOn); with it off nothing here draws and the platform's chat is unchanged.

   What it is. One header (Back, the chat's name and what it belongs to; a tap opens Info), the lines, and the composer
   (the plus, the box, Send). A line is the platform's own line (msgLineHtml with its wrappers: the reader's version
   from msgTextFor, cards and photos through msgCardHtml, which never shows the field an amount; msgVisible decides who
   reads a line), restyled with the frame's --fa-* colors. Sending puts the words in the platform's box and calls the
   outermost sendChat, so every rule of a send still runs (the job's comm and proposal, the plans check, mentions,
   msgStamp, a direct or group thread's msgPostDm, notifications). Opening a thread marks it read with msgSeenSet (the
   platform's markers; p2nav's read rows for Who Read It), so Home's counts are the platform's own numbers.

   Hold a message (or tap the small button beside it): one sheet of what exists and works for that person: Make a
   Task, Follow Up (a dated task for the person doing it), Assign to Someone (the firm's people in the chat, never a client;
   msgMakeTask with the person chosen: down the chain it is theirs at once and the record keeps who assigned it; to the
   same rank or upward it is the platform's hand-off offer, by tkGivesAtOnce), Create (RFQ, Change Order where the person may
   make them), Flag, Reply, See Original (only where a translation is on the line), Who Read It (the sender, PMs,
   designers, the coordinator and the owner; from the read rows the platform keeps), with one nudge per message.

   Tagging: @ lists the people in this chat (fcPeople); letters after it narrow by first name only; Everyone is offered
   to foremen, PMs and the owner, and a line that tags Everyone names every person in the chat (msgMentionsOf).

   No signal: a line written while the phone is offline says Waiting until it has gone (the phone is back online and,
   on the hosted copy, the sync holds nothing back), then changes by itself. Which lines are waiting is a fact about
   this phone, so it is kept on the phone (localStorage), never in the shared records.

   Design gate (BACKLOG §1.16): extends the message thread and its lines (msgThreadsFor, msgVisible, msgLineHtml,
   sendChat), the one task list (msgMakeTask, tkMineOpen), the existing read markers (msgSeenSet, T.t.read,
   DB.msgReads) and mention handling (msgMentionsOf). The plus sheet is FA1's Create list (FA_CREATE). No new store,
   list, queue or menu item. Suite: tests/field_chat_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
let fcKey = "", // the open thread
  fcSub = "", // "" the conversation, "info" the chat's people, "read" Who Read It
  fcReadMid = "",
  fcLastKey = "",
  fcLastHtml = "",
  fcSeenIds = null,
  fcSheetMid = "",
  fcSheetStep = "",
  fcFollowWho = "", // Follow Up: who it is with, between the two steps of the sheet
  fcEvOpenId = "", // the calendar event the sheet shows
  fcHeldAt = 0;
const FC_WAIT_KEY = "sd.fc.waiting";
const FC_IC = {
  more: '<circle cx="6" cy="12" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="18" cy="12" r="1.4"/>',
  send: '<path d="M12 19V5"/><path d="M5.5 11.5L12 5l6.5 6.5"/>',
  task: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>',
  follow: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  assign: '<circle cx="9" cy="8" r="3.5"/><path d="M3 20c.6-3.4 3-5.5 6-5.5s5.4 2.1 6 5.5"/><path d="M16 11h6M19 8v6"/>',
  create: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M12.5 11v6M9.5 14h6"/>',
  flag: '<path d="M5 21V4M5 4h12l-2 4 2 4H5"/>',
  reply: '<path d="M9 14l-5-5 5-5"/><path d="M4 9h10a6 6 0 016 6v5"/>',
  translate: '<path d="M4 12h16M12 4c3 3 3 13 0 16M12 4c-3 3-3 13 0 16"/><circle cx="12" cy="12" r="8"/>',
  read: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5"/>',
  people: '<circle cx="9" cy="8" r="3.5"/><path d="M3 20c.6-3.4 3-5.5 6-5.5s5.4 2.1 6 5.5"/><circle cx="17" cy="9" r="2.6"/><path d="M16.5 14.6c2.3.3 4 2 4.5 4.9"/>',
  plans: '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/>',
  files: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/>',
  remind: '<path d="M6 16.5V11a6 6 0 0112 0v5.5l1.5 2h-15z"/><path d="M10 20.5a2.2 2.2 0 004 0"/>',
  cal: '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  note: '<path d="M6 3h12v18H6z"/><path d="M9 8h6M9 12h6M9 16h3.5"/>',
  punch: '<path d="M4 6.5l1.6 1.6L8.4 5M4 12.5l1.6 1.6 2.8-3.1M4 18.5l1.6 1.6 2.8-3.1"/><path d="M11.5 7h8.5M11.5 13h8.5M11.5 19h8.5"/>',
  rfi: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/><path d="M10.4 12.2a1.9 1.9 0 113 1.5c-.7.5-1 .9-1 1.7M12.4 18.2v.1"/>',
  bell: '<path d="M6 16.5V11a6 6 0 0112 0v5.5l1.5 2h-15z"/><path d="M10 20.5a2.2 2.2 0 004 0"/>',
  mute: '<path d="M6 16.5V11a6 6 0 019.3-5M18 11v5.5l1.5 2H8.5"/><path d="M10 20.5a2.2 2.2 0 004 0M4 4l16 16"/>',
  chev: '<path d="M9 5l7 7-7 7"/>',
};
const fcSvg = (k, n, w) => `<svg viewBox="0 0 24 24" width="${n || 22}" height="${n || 22}" fill="none" stroke="currentColor" stroke-width="${w || 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${FC_IC[k] || FA_IC[k] || ""}</svg>`;
const fcRoleOf = (u) => String((u && u.role) || ""),
  fcRoleName = (u) => String(("undefined" != typeof ROLE_NAMES && ROLE_NAMES[fcRoleOf(u)]) || fcRoleOf(u) || "").toLowerCase(),
  fcIni = (n) => (String(n || "?").trim().charAt(0) || "?").toUpperCase();
// who may tag Everyone (Alan 12-17: "only foremen, PMs and above")
const FC_EVERYONE_ROLES = ["foreman", "pm", "owner"];
// who opens Who Read It on any message (Alan 12-16: "the sender, plus PMs, designers, Jeanette, or higher")
const FC_READ_ROLES = ["pm", "designer", "coord", "owner"];
const fcOnScreen = () => {
  try {
    return faOn() && "chat" === faScr;
  } catch (e) {
    return !1;
  }
};
function fcT(u) {
  try {
    return fcKey ? msgThread(fcKey, u || msgMe()) : null;
  } catch (e) {
    return null;
  }
}
const fcMsg = (T, mid) => (T ? T.all().find((m) => m && m.id === mid) || null : null);

// ---- the people in a chat: a direct or group chat's members; a job's thread: its crew, its PM and the office people who
// wrote in it; a client thread: the client's people and the office people who wrote in it --------------------------------
function fcPeople(T) {
  const ids = [],
    add = (id) => id && !ids.includes(id) && msgUser(id) && ids.push(id);
  if (!T) return [];
  if (T.t) (T.t.members || []).forEach(add);
  else if (T.p) {
    if ("job" === T.kind) {
      msgTeam(T.p).forEach(add);
      try {
        const pm = "function" == typeof tkJobPm ? tkJobPm(T.p) : null;
        pm && add(pm.id);
      } catch (e) {}
    } else (DB.users || []).forEach((x) => x && msgIsClient(x) && x.clientId && x.clientId === T.p.clientId && add(x.id));
    T.all().forEach((m) => {
      const w = m && m.fromUid && msgUser(m.fromUid);
      w && ("client" === T.kind || !msgIsClient(w)) && add(w.id);
    });
  }
  return ids.map(msgUser).filter(Boolean);
}
// who a task can be given to from a chat: the firm's own people in it, never a client or anyone outside the staff
const fcStaff = (T, u) => fcPeople(T).filter((x) => x.id !== (u && u.id) && !msgIsClient(x) && "function" == typeof tkRankOf && tkRankOf(x) > 0);
const fcMayEveryone = (u) => FC_EVERYONE_ROLES.includes(fcRoleOf(u));
// a line that tags Everyone names every person in the chat, for the people who may tag everyone
{
  const base = msgMentionsOf;
  msgMentionsOf = function (text, T) {
    const out = base.apply(this, arguments);
    try {
      const u = msgMe();
      if (T && /(^|[^\w@])@everyone\b/i.test(String(text || "")) && fcMayEveryone(u)) fcPeople(T).forEach((x) => x.id !== u.id && !out.includes(x.id) && out.push(x.id));
    } catch (e) {}
    return out;
  };
}

// ---- the read rows the platform keeps (a direct or group thread's own row, a job team thread's DB.msgReads) ----------
function fcReadRow(T) {
  if (!T) return null;
  if (T.t) return T.t.read || {};
  if ("job" === T.kind) return (DB.msgReads && DB.msgReads[T.key]) || {};
  return null;
}
// who read a line and when, and who has not: the people in the chat other than its writer
function fcReaders(T, m) {
  const row = fcReadRow(T),
    all = T.all(),
    k = all.indexOf(m),
    by = m.fromUid || ((DB.users || []).find((x) => x.name === m.by) || {}).id || "",
    L = fcPeople(T).filter((x) => x.id !== by),
    read = [],
    not = [];
  L.forEach((x) => {
    const r = row && row[x.id];
    r && k > -1 && (+r.n || 0) > k ? read.push({ u: x, at: r.at || "" }) : not.push({ u: x });
  });
  read.sort((a, b) => String(a.at).localeCompare(String(b.at)));
  return { read: read, not: not, total: L.length };
}
function fcMayWhoRead(T, u, m) {
  if (!T || !m || m.system || !fcReadRow(T)) return !1;
  return msgMine(m, u) || FC_READ_ROLES.includes(fcRoleOf(u));
}

// ---- no signal: which of this phone's lines have not gone yet ---------------------------------------------------------
function fcWaitGet() {
  try {
    const v = JSON.parse(localStorage.getItem(FC_WAIT_KEY) || "[]");
    return Array.isArray(v) ? v : [];
  } catch (e) {
    return fcWaitMem;
  }
}
let fcWaitMem = [];
function fcWaitSet(L) {
  fcWaitMem = L;
  try {
    L.length ? localStorage.setItem(FC_WAIT_KEY, JSON.stringify(L)) : localStorage.removeItem(FC_WAIT_KEY);
  } catch (e) {}
}
function fcHeld() {
  // the phone is offline, or the hosted copy still holds edits it has not sent
  if (!1 === navigator.onLine) return !0;
  try {
    return "function" == typeof cloudOn && cloudOn() && "undefined" != typeof Cloud && Cloud.state && !!(Cloud.state.pending || Cloud.state.syncing);
  } catch (e) {
    return !1;
  }
}
function fcWaiting(id) {
  const L = fcWaitGet();
  if (!L.length) return !1;
  if (!fcHeld()) return fcWaitSet([]), !1;
  return L.includes(id);
}
function fcDelivered() {
  try {
    return "function" == typeof cloudOn && cloudOn() && Cloud.user && Cloud.user() && !Cloud.state.pending && !Cloud.state.syncing && !Cloud.state.err;
  } catch (e) {
    return !1;
  }
}

// ---- open, and the frame's hand-over ----------------------------------------------------------------------------------
function fcOpen(key, sub) {
  const u = msgMe(),
    T = msgThread(key, u);
  if (!T) return void toast("That conversation is not one you can open");
  ("chat" !== faScr || fcKey !== key || fcSub !== (sub || "")) && faPush();
  (faScr = "chat"), (faHostView = ""), (faHostTitle = ""), (faMenuOn = !1), (faSheetOn = !1);
  // the chat's job is the one the plus files to; the job switch clears the platform's open thread, so it comes first
  T.pid && (!S || S.id !== T.pid) && "function" == typeof setCurrent && setCurrent(T.pid);
  (fcKey = key), (fcSub = sub || ""), (msgKey = key), (msgListMode = !1);
  fcSheetClose();
  faPark();
  render();
  fcScrollEnd();
}
// Back to a chat from the frame's history
function fcRestore(e) {
  (fcKey = e.key || fcKey), (fcSub = e.sub || ""), (fcReadMid = e.mid || ""), (msgKey = fcKey), (msgListMode = !1);
}
// the platform opened a conversation while the switch is on (a toast's Open, a notification, a card): this screen
function fcTake() {
  if (!msgKey || !msgThread(msgKey)) return !1;
  const key = msgKey;
  setTimeout(() => fcOpen(key), 0);
  return !0;
}
function fcScrollEnd() {
  try {
    const l = document.getElementById("fc-list");
    l && (l.scrollTop = l.scrollHeight);
  } catch (e) {}
}

// ---- the header: the chat's name and what it belongs to, once ----------------------------------------------------------
function fcTopHtml(u) {
  const T = fcT(u);
  if (!T) return `<div class="fa-title"></div>`;
  if ("read" === fcSub) return `<div class="fa-title">Who Read It</div>`;
  if ("info" === fcSub) return `<div class="fa-title">Chat Info</div>`;
  const kind = msgKindLabel(T, u),
    n = fcPeople(T).length;
  return `<button type="button" class="fc-head" data-fc-info aria-label="Chat info"><span class="fc-hn" data-nocase>${faEsc(T.title)}${kind ? `<span class="fc-hk"> · ${faEsc(kind)}</span>` : ""}</span><span class="fc-hs"><span>${n} ${1 === n ? "person" : "people"}</span><span class="fc-dot"> · </span><span>tap for info</span></span></button>`;
}

// ---- the lines ---------------------------------------------------------------------------------------------------------
function fcLinesHtml(T, u, vis) {
  if (!vis.length) {
    const empty = { job: "Post an update and everyone on the job sees it.", client: "Write to the client here. They read everything in this conversation.", direct: "Say hello. Only the two of you read this.", group: "Say hello. Only the people in this group read it." }[T.kind];
    return `<div class="fc-empty"><b>No messages yet</b><span>${faEsc(empty || "")}</span></div>`;
  }
  let day = "",
    out = "";
  const sameAs = (a, b) => a && b && !a.system && !b.system && (a.fromUid || a.by) === (b.fromUid || b.by) && String(msgWhen(a)).slice(0, 10) === String(msgWhen(b)).slice(0, 10);
  vis.forEach((m, i) => {
    const d = String(msgWhen(m)).slice(0, 10),
      prev = vis[i - 1],
      next = vis[i + 1];
    d && d !== day && ((day = d), (out += `<div class="msg-day" role="separator"><span>${faEsc(msgDayLabel(d))}</span></div>`));
    let h = "";
    try {
      h = msgLineHtml(m, T, u, { first: !sameAs(prev, m) || (d && String(msgWhen(prev)).slice(0, 10) !== d), last: !sameAs(m, next), tick: !1, read: !1 });
    } catch (e) {
      console.warn("field chat line", e);
    }
    out += h;
  });
  return out;
}
// my lines' word: Waiting until it has gone; on my last line, Read by n of m (Read in a one-to-one), else Sent
function fcStatusOf(T, u, vis) {
  const st = {};
  let last = null;
  vis.forEach((m) => msgMine(m, u) && !m.system && (last = m));
  vis.forEach((m) => {
    if (!msgMine(m, u) || m.system) return;
    if (fcWaiting(m.id)) return void (st[m.id] = "Waiting");
    if (m !== last) return;
    const R = fcReadRow(T) ? fcReaders(T, m) : null;
    st[m.id] = R && R.read.length ? `Read by ${R.read.length} of ${R.total}` : fcDelivered() ? "Delivered" : "Sent";
  });
  return st;
}
function fcDecorate(list, T, u, st) {
  list.querySelectorAll(".cm[data-mid]").forEach((row) => {
    const mid = row.dataset.mid,
      m = fcMsg(T, mid);
    if (!m || m.system || row.classList.contains("sys")) return;
    row.querySelector(".fc-more") ||
      row.insertAdjacentHTML("beforeend", `<button type="button" class="fc-more" data-fc-more="${faEsc(mid)}" aria-label="Options for this message">${fcSvg("more", 20, 2)}</button>`);
    const marks = fcMarksHtml(T, u, m);
    if (marks) {
      let bl = row.querySelector(".msg-below");
      bl || ((row.querySelector(".msg-col") || row).insertAdjacentHTML("beforeend", `<div class="msg-below"></div>`), (bl = row.querySelector(".msg-below")));
      bl && bl.insertAdjacentHTML("beforeend", marks);
    }
    const s = st[mid],
      tm = row.querySelector(".msg-time");
    tm && s && !tm.querySelector(".fc-st") && tm.insertAdjacentHTML("afterbegin", `<span class="fc-st${"Waiting" === s ? " wait" : ""}" data-fc-st="${"Waiting" === s ? "waiting" : "sent"}">${faEsc(s)}</span><span class="fc-dot"> · </span>`);
  });
}

// ---- the conversation screen: drawn in place, so the box keeps what is being typed ----------------------------------------
function fcComposeHtml(T, u) {
  const ro = !msgIn(T, u);
  if (ro) return `<div class="fc-ro"><span>You are reading this as the owner. Add yourself on the full platform to write in it.</span></div>`;
  return `<div class="fc-at" id="fc-at" hidden></div><div class="fc-reply" id="fc-reply" hidden></div><div class="fc-compose" id="fc-compose"><button type="button" class="fc-plus" data-fc-plus aria-label="Add a photo, a request, a delivery or a flag" aria-expanded="false">${fcSvg("plus", 24, 2)}</button><label class="fc-box"><textarea id="fc-text" rows="1" placeholder="${faEsc(fcPlaceholder(T))}" aria-label="Message" enterkeyhint="send" autocomplete="off"></textarea></label><button type="button" class="fc-send" data-fc-send aria-label="Send">${fcSvg("send", 24, 2.2)}</button></div>`;
}
function fcPlaceholder(T) {
  try {
    return T.t ? `Message ${"group" === T.kind ? T.title : msgFirst(T.title)}` : "Message the team";
  } catch (e) {
    return "Message";
  }
}
function fcDrawPage(pg, u) {
  const T = fcT(u);
  if (!T) return void (pg.innerHTML = `<section data-fa-screen="chat" id="fc-chat"><div class="fa-empty">That conversation is not one you can open.</div></section>`);
  if ("info" === fcSub) return fcDrawSub(pg, "info", fcInfoHtml(T, u));
  if ("read" === fcSub) return fcDrawSub(pg, "read", fcReadHtml(T, u));
  let sec = document.getElementById("fc-chat");
  if (!sec || sec.dataset.fcKey !== T.key || !pg.contains(sec)) {
    pg.innerHTML = `<section data-fa-screen="chat" id="fc-chat" data-fc-key="${faEsc(T.key)}"><div class="fc-list" id="fc-list" role="log" aria-label="Messages"></div>${fcComposeHtml(T, u)}</section>`;
    sec = document.getElementById("fc-chat");
    (fcLastHtml = ""), (fcLastKey = T.key), (fcSeenIds = null);
  }
  const all = T.all(),
    vis = all.filter((m) => msgVisible(m, T, u));
  // a line of mine that appeared while the phone has no signal, or while the sync still holds edits, is waiting: it
  // never reads Sent before it has gone
  if (fcSeenIds && fcHeld()) {
    const add = vis.filter((m) => msgMine(m, u) && !fcSeenIds.has(m.id)).map((m) => m.id);
    add.length && fcWaitSet(fcWaitGet().concat(add.filter((x) => !fcWaitGet().includes(x))));
  }
  fcSeenIds = new Set(vis.map((m) => m.id));
  const st = fcStatusOf(T, u, vis),
    html = fcLinesHtml(T, u, vis),
    sig = html + "|" + JSON.stringify(st) + "|" + vis.map((m) => fcMarksHtml(T, u, m)).join(""),
    list = document.getElementById("fc-list");
  if (list && sig !== fcLastHtml) {
    const atEnd = list.scrollHeight - list.scrollTop - list.clientHeight < 80 || !fcLastHtml;
    list.innerHTML = html;
    fcDecorate(list, T, u, st);
    try {
      "function" == typeof pstFill && pstFill(list);
    } catch (e) {}
    try {
      "function" == typeof msgVoiceFill && msgVoiceFill(list);
    } catch (e) {}
    fcLastHtml = sig;
    atEnd && (list.scrollTop = list.scrollHeight);
  }
  fcReplyDraw(T);
  // read: the open conversation is seen while it is on the screen (the platform's own markers and read rows)
  try {
    msgIn(T, u) && msgSeenSet(T, u) && save();
  } catch (e) {}
}
function fcDrawSub(pg, kind, inner) {
  const html = `<section data-fa-screen="chat-${kind}" id="fc-${kind}">${inner}</section>`;
  pg.dataset.fcLast !== html && ((pg.innerHTML = html), (pg.dataset.fcLast = html));
  fcLastHtml = "";
}
function fcReplyDraw(T) {
  const b = document.getElementById("fc-reply");
  if (!b) return;
  const on = !!(msgReplyTo && T && msgReplyTo.key === T.key);
  b.hidden = !on;
  const h = on ? `<span class="fc-rq"><b>Replying to <span data-nocase>${faEsc(msgFirst(msgReplyTo.by))}</span></b><span data-verbatim>${faEsc(String(msgReplyTo.text || "").slice(0, 120))}</span></span><button type="button" class="fa-ib" data-fc-replyx aria-label="Cancel Reply">${fcSvg("x", 20, 2)}</button>` : "";
  b.dataset.h !== h && ((b.innerHTML = h), (b.dataset.h = h));
}

// ---- sending: the platform's one door ------------------------------------------------------------------------------------
function fcSend() {
  const tx = document.getElementById("fc-text"),
    raw = tx ? tx.value.trim() : "",
    u = msgMe(),
    T = fcT(u);
  if (!T || !tx) return;
  if (!raw) return toast("Write a message first"), void tx.focus();
  const pt = document.getElementById("chat-text"),
    to = document.getElementById("chat-to");
  if (!pt) return void toast("The message box is not ready; try again");
  to && (to.value = "");
  // the root sendChat signs the line with #chat-name, which only the platform's chat redraw fills;
  // the field screen never runs that redraw, so after a change of person the box held the last one's name
  const nm = document.getElementById("chat-name");
  nm && (nm.value = u.name || "");
  (msgKey = T.key), (msgListMode = !1);
  pt.value = raw;
  tx.value = "";
  fcAtClose(), fcGrow(tx);
  try {
    sendChat();
  } catch (e) {
    console.warn("field chat send", e), toast("That message did not send; it is back in the box"), (tx.value = raw);
  }
  // the platform's box is the platform's: nothing typed here is left in it
  setTimeout(() => {
    pt.value === raw && (pt.value = "");
  }, 0);
  (msgKey = T.key), fcSub || render();
  fcScrollEnd();
}
function fcGrow(t) {
  if (!t) return;
  if (!t.value) return void (t.style.height = "");
  t.style.height = "auto";
  t.style.height = Math.min(t.scrollHeight, 140) + "px";
}

// ---- tagging with @ -------------------------------------------------------------------------------------------------------
function fcAtQuery(tx) {
  const pos = tx.selectionStart == null ? tx.value.length : tx.selectionStart,
    m = /(^|\s)@([A-Za-z]*)$/.exec(tx.value.slice(0, pos));
  return m ? m[2] : null;
}
function fcAtClose() {
  const p = document.getElementById("fc-at");
  p && ((p.hidden = !0), (p.innerHTML = ""));
}
function fcAtDraw() {
  const tx = document.getElementById("fc-text"),
    p = document.getElementById("fc-at"),
    u = msgMe(),
    T = fcT(u);
  if (!tx || !p || !T) return;
  const q = fcAtQuery(tx);
  if (null === q) return fcAtClose();
  const ql = q.toLowerCase(),
    P = fcPeople(T).filter((x) => x.id !== u.id && msgFirst(x.name).toLowerCase().startsWith(ql)),
    all = fcPeople(T).filter((x) => x.id !== u.id).length,
    every = fcMayEveryone(u) && "everyone".startsWith(ql),
    head = ql ? `Names Starting With ${q.charAt(0).toUpperCase() + q.slice(1)}` : "Tag People in This Chat";
  if (!P.length && !every) return fcAtClose();
  p.innerHTML = `<div class="fc-at-h">${faEsc(head)}</div>${
    every ? `<button type="button" class="fc-at-r" data-fc-tag="Everyone"><span class="fc-av ev" aria-hidden="true">${fcSvg("people", 20)}</span><span class="fc-at-n"><span>Everyone</span><span class="fc-at-s"><span class="fc-dot"> · </span><span>all ${all}</span></span></span></button>` : ""
  }${P.map((x) => `<button type="button" class="fc-at-r" data-fc-tag="${faEsc(msgFirst(x.name))}"><span class="fc-av" aria-hidden="true" data-nocase>${faEsc(fcIni(x.name))}</span><span class="fc-at-n"><span data-nocase>${faEsc(msgFirst(x.name))}</span><span class="fc-at-s"><span class="fc-dot"> · </span><span>${faEsc(fcRoleName(x))}</span></span></span></button>`).join("")}`;
  p.hidden = !1;
}
function fcTag(name) {
  const tx = document.getElementById("fc-text");
  if (!tx) return;
  const pos = tx.selectionStart == null ? tx.value.length : tx.selectionStart,
    before = tx.value.slice(0, pos).replace(/@([A-Za-z]*)$/, "@" + name + " "),
    after = tx.value.slice(pos);
  tx.value = before + after;
  tx.focus();
  try {
    tx.setSelectionRange(before.length, before.length);
  } catch (e) {}
  fcAtClose(), fcGrow(tx);
}

// ---- hold a message: the sheet of what exists and works for this person -------------------------------------------------
function fcActions(T, u, m) {
  const L = [],
    inT = msgIn(T, u),
    key = T.key,
    mid = m.id,
    lang = (u && u.lang) || "en";
  if (inT && !msgIsClient(u)) {
    if (m.taskId) L.push({ k: "opentask", t: "Open Task", ic: "open", run: () => (fcSheetClose(), msgOpenTask(key, mid)) });
    else {
      // Alan 12-17: Make a Task opens the task's page at once; Follow Up is a task to follow up with a person outside
      // the chat (a vendor, a sub, an inspector); Remind Me is the person's own reminder about the message
      L.push({ k: "task", t: "Make a Task", ic: "task", run: () => (fcSheetClose(), msgMakeTask(key, mid, { open: !0 })) });
      L.push({ k: "follow", t: "Follow Up", ic: "follow", sub: "Vendor, sub, inspector", run: () => ((fcFollowWho = ""), (fcSheetStep = "fwho"), fcSheetDraw()) });
      fcStaff(T, u).length && L.push({ k: "assign", t: "Assign to Someone", ic: "assign", run: () => ((fcSheetStep = "assign"), fcSheetDraw()) });
    }
    const R = fcRemindOf(m, u);
    L.push({ k: "remind", t: "Remind Me", ic: "remind", sub: R ? fmt(R.due) : "", subData: !!R, run: () => ((fcSheetStep = "remind"), fcSheetDraw()) });
    const ev = m.eventId ? fcEvent(m.eventId) : null;
    ev ? L.push({ k: "event", t: "Open Event", ic: "cal", run: () => fcEventOpen(ev.id) }) : L.push({ k: "event", t: "Calendar Event", ic: "cal", run: () => ((fcSheetStep = "event"), fcSheetDraw()) });
    // Save to Job Notes names the job it goes to (mock-up 3); a message already saved opens its note
    if (T.p) {
      const saved = m.noteId && fcNotes(T.p).some((n) => n.id === m.noteId);
      L.push({ k: "note", t: saved ? "Open Job Note" : "Save to Job Notes", ic: "note", sub: fcJobName(T), subData: !0, run: () => (saved ? fcNotesOpen(T.p.id, m.noteId) : (fcSheetClose(), fcNoteSave(key, mid))) });
    }
    const C = fcCreateKinds(T, u);
    C.length && L.push({ k: "create", t: "Create", ic: "create", kinds: C });
    T.p && faMay("fraise") && L.push({ k: "flag", t: "Flag", ic: "flag", sub: "Safety, damage, delay", run: () => (fcSheetClose(), fcFlag(T)) });
    L.push({ k: "reply", t: "Reply", ic: "reply", run: () => (fcSheetClose(), msgReplyStart(key, mid), fcReplyDraw(T), document.getElementById("fc-text")?.focus()) });
  }
  // a translation is on the line: the reader can see the words as they were written, and back
  if (m.tr && m.tr[lang] && ("function" == typeof esLineLang ? esLineLang(m) : m.lang || "en") !== lang && "function" == typeof esTranslateLine) {
    const orig = "undefined" != typeof esTrShowOrig && esTrShowOrig.has(mid);
    L.push({ k: "translate", t: orig ? "See Translation" : "See Original", ic: "translate", run: () => (fcSheetClose(), esTranslateLine(mid)) });
  }
  fcMayWhoRead(T, u, m) && L.push({ k: "read", t: "Who Read It", ic: "read", run: () => (fcSheetClose(), faPush(), (fcSub = "read"), (fcReadMid = mid), render()) });
  return L;
}
// what can be made from a message: only the kinds that exist and the person may make. An RFI and an RFQ are for the
// coordinator, the PM, the foreman, the designer and the owner (Alan 12-16), and an RFI made here is a draft the PM
// sends (fcMake). A punch-list item is the field's own list (DB.field.punch). Report is not built.
function fcCreateKinds(T, u) {
  const out = [];
  if (!T.p) return out;
  fcMayRfx(u) && out.push({ k: "rfi", t: "RFI", run: () => fcMake("rfi") });
  fcMayRfx(u) && faMay("rfq") && "function" == typeof rfqStartFromLines && out.push({ k: "rfq", t: "RFQ", run: () => (fcSheetClose(), fcAtJob(T), rfqStartFromLines([], { pid: T.p.id })) });
  !msgIsField(u) && faMay("cos") && T.p.clientId && "function" == typeof newChangeOrderDialog && out.push({ k: "co", t: "Change Order", run: () => (fcSheetClose(), fcAtJob(T), newChangeOrderDialog({ clientId: T.p.clientId, projectId: T.p.id })) });
  out.push({ k: "punch", t: "Punch List", run: () => fcMake("punch") });
  return out;
}
const fcAtJob = (T) => T.pid && (!S || S.id !== T.pid) && "function" == typeof setCurrent && (setCurrent(T.pid), (msgKey = T.key));
function fcFlag(T) {
  fcAtJob(T);
  faOpenView("fraise", "Flag");
}
// ---- Follow Up, Remind Me, Calendar Event (Alan 12-17) ---------------------------------------------------------------------
// Design gate (BACKLOG §1.16): no new store. A follow-up and a reminder are tasks in the one task list (crCreateTask);
// a calendar event is a row in the app's one calendar (DB.calendar.external, the store Book It writes), sent to Google
// Calendar with invitations by the same call Book It uses (gaBook) when the person's Google is connected.

// who a follow-up may be with: the vendors and subs the job has an order with and the agencies that inspect it. Names
// only, never an amount.
function fcFollowPeople(T) {
  const out = [],
    seen = new Set(),
    add = (name, kind) => {
      const n = String(name || "").replace(/\s+/g, " ").trim(),
        k = n.toLowerCase();
      n && !seen.has(k) && (seen.add(k), out.push({ name: n, kind: kind }));
    };
  if (T && T.p) {
    (DB.pos || []).filter((po) => po.projectId === T.p.id && !["cancelled", "void"].includes(po.status)).forEach((po) => add(po.vendor, "subcontract" === po.type ? "Sub" : "Vendor"));
    [...new Set((T.p.inspections || []).filter((i) => i && "passed" !== i.status && i.agency).map((i) => i.agency))].forEach((a) => add(`${a} inspector`, "Inspector"));
  }
  return out.slice(0, 8);
}
// the person's own reminder on this message, while its task is still open
function fcRemindTask(r) {
  if (!r) return null;
  try {
    const L = "action" === r.kind ? ((DB.projects || []).find((p) => p.id === r.pid) || {}).actions || [] : "function" == typeof asFirmTasks ? asFirmTasks() : DB.tasks || [];
    return L.find((x) => x.id === r.taskId) || null;
  } catch (e) {
    return null;
  }
}
function fcRemindOf(m, u) {
  const r = m && u && m.remind && m.remind[u.id],
    rec = fcRemindTask(r);
  return rec && "done" !== rec.status && !rec.completedAt ? { r: r, rec: rec, due: rec.due || r.due } : null;
}
function fcRemind(key, mid, due) {
  const u = msgMe(),
    T = msgThread(key, u),
    m = T && T.all().find((x) => x.id === mid);
  if (!T || !m || !due || "function" != typeof crCreateTask) return;
  const say = (d) => (d === today() ? "today" : fmt(d)),
    open = (made) => () => ("function" == typeof crOpenTask ? crOpenTask(made) : null),
    was = fcRemindOf(m, u);
  if (was) {
    // one reminder a person a message: picking another day moves it
    const from = was.rec.due || "";
    was.rec.due = due;
    try {
      audit("task", was.rec.id, "due", from, due, "reminder moved");
    } catch (e) {}
    save(), render();
    return void toast(`Reminder moved to ${say(due)}`, open({ kind: was.r.kind, id: was.rec.id, projectId: was.r.pid || "", rec: was.rec }));
  }
  const text = String(m.text || "").replace(/\s+/g, " ").trim(),
    clip = "function" == typeof clipWords ? clipWords(text, 80) : text.slice(0, 80),
    made = crCreateTask({
      title: `Reminder: ${clip || `${m.by || "a"} message`}`,
      for: "me",
      assignee: "function" == typeof tkMe ? tkMe() : u.name,
      due: due,
      notes: `From ${m.by || "a message"} in ${T.title} (${T.sub}), ${m.t || ""}: "${String(m.text || "").slice(0, 400)}"`,
      source: { label: `${m.by || "a"}'s message in ${T.title}`, chat: { key: key, id: m.id } },
      area: msgIsField(u) ? "field" : "",
    });
  if (!made) return;
  made.rec && (made.rec.reminder = !0);
  (m.remind = m.remind || {})[u.id] = { taskId: made.id, kind: made.kind, pid: made.projectId || "", due: due, at: appNowIso() };
  try {
    audit("chat", m.id, "message-to-reminder", "", made.id, `${u.name || "Someone"}: reminder for ${due}`);
  } catch (e) {}
  save(), render();
  toast(`Reminder set for ${say(due)}. It is on your To Do`, open(made));
}
function fcRemindRemove(key, mid) {
  const u = msgMe(),
    T = msgThread(key, u),
    m = T && T.all().find((x) => x.id === mid),
    R = fcRemindOf(m, u);
  if (!R) return;
  try {
    const L = "action" === R.r.kind ? ((DB.projects || []).find((p) => p.id === R.r.pid) || {}).actions || [] : asFirmTasks(),
      i = L.indexOf(R.rec);
    i >= 0 && L.splice(i, 1);
    audit("chat", m.id, "reminder-removed", R.rec.id, "", `${u.name || "Someone"} removed their reminder`);
  } catch (e) {
    console.warn("reminder", e);
  }
  delete m.remind[u.id];
  save(), render();
  toast("Reminder removed");
}

// ---- a calendar event from a message
const FC_EV_OUTSIDE = ["foreman", "pm", "coord", "owner"]; // who may invite a person outside the firm by email
const fcEvStore = () => ((DB.calendar = DB.calendar || { external: [], map: {}, last: "", calendarId: "" }), (DB.calendar.external = DB.calendar.external || []));
const fcEvent = (id) => (id && fcEvStore().find((e) => e.id === id)) || null;
const fcEvMayOutside = (u) => FC_EV_OUTSIDE.includes(fcRoleOf(u));
const fcEvMine = (ev, u) => !!ev && !!u && (ev.owner === u.id || (ev.attendees || []).some((a) => a.uid === u.id));
const fcEvClock = (iso) => {
  try {
    return msgClock({ at: String(iso) });
  } catch (e) {
    return String(iso || "").slice(11, 16);
  }
};
// the day and hour the message's own words name ("tomorrow at 10", "Friday 2:30 pm", "el viernes a las 9"), so nobody
// types what the line already says; tomorrow at 10:00 when it names neither
function fcEvGuess(text) {
  const s = ` ${String(text || "").toLowerCase()} `,
    td = parse(today()),
    W = [
      /\b(sunday|domingo)\b/,
      /\b(mon|monday|lunes)\b/,
      /\b(tue|tues|tuesday|martes)\b/,
      /\b(wed|wednesday|mi[eé]rcoles)\b/,
      /\b(thu|thur|thurs|thursday|jueves)\b/,
      /\b(fri|friday|viernes)\b/,
      /\b(saturday|s[aá]bado)\b/,
    ];
  let day = "",
    from = "";
  const dm = s.match(/\b(\d{1,2})\/(\d{1,2})\b/),
    wd = W.findIndex((rx) => rx.test(s));
  // A day said in words wins over a number with a slash. 3/4 and 1/2 are sizes on a site far more often than days
  // ("need 3/4 pipe Friday"), and 12/2 is a wire: a fraction of an inch, or a number with an inch mark, a unit or a
  // wire word after it, is never read as a date.
  const frac = dm && ((+dm[1] < +dm[2] && [2, 4, 8, 16, 32, 64].includes(+dm[2])) || /^\s*("|”|''|in\b|inch|pulg|wire|romex|cable|mc\b|nm\b|bx\b|awg|gauge|cal\b)/.test(s.slice(dm.index + dm[0].length)));
  if (/\b(today|tonight|hoy)\b/.test(s)) day = today();
  else if (/\b(tomorrow|ma[nñ]ana)\b/.test(s)) day = iso(addDays(td, 1));
  else if (wd >= 0) day = iso(addDays(td, (wd - td.getDay() + 7) % 7 || 7));
  else if (dm && !frac && +dm[1] >= 1 && +dm[1] <= 12 && +dm[2] >= 1 && +dm[2] <= 31) {
    const y = String(today()).slice(0, 4),
      c = `${y}-${dm[1].padStart(2, "0")}-${dm[2].padStart(2, "0")}`;
    day = c >= today() ? c : `${+y + 1}${c.slice(4)}`;
  }
  const tm = s.match(/\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)(?=[\s.,;!?])/) || s.match(/\b(?:at|a las|a la)\s+(\d{1,2})(?::(\d{2}))?\b/);
  if (tm) {
    let h = +tm[1];
    const mm = tm[2] || "00",
      ap = (tm[3] || "").replace(/\./g, "");
    if (h >= 1 && h <= 23 && +mm < 60) {
      "pm" === ap && h < 12 && (h += 12), "am" === ap && 12 === h && (h = 0);
      // no am or pm said: a site's hours (7 to 11 is the morning, 12 to 6 the afternoon)
      !ap && h >= 1 && h <= 6 && (h += 12);
      from = `${String(h).padStart(2, "0")}:${mm}`;
    }
  }
  return { day: day || iso(addDays(td, 1)), from: from || "10:00", said: !!(day || from) };
}
const fcEvPlusHour = (hm) => {
  const [h, m] = String(hm || "10:00").split(":").map((x) => +x || 0);
  return `${String(Math.min(23, h + 1)).padStart(2, "0")}:${String(h >= 23 ? 59 : m).padStart(2, "0")}`;
};
function fcEventFormHtml(T, u, m) {
  const text = String(m.text || "").replace(/^To [^:]{1,40}:\s*/, "").replace(/\s+/g, " ").trim(),
    g = fcEvGuess(text),
    title = "function" == typeof clipWords ? clipWords(text, 60) : text.slice(0, 60),
    pj = (T.p && T.p.project) || {},
    where = [pj.name, pj.addr].map((x) => String(x || "").trim()).filter(Boolean).join(", "),
    P = fcPeople(T).filter((x) => x.id !== u.id && !msgIsClient(x)),
    by = P.find((x) => x.name === m.by),
    f = (id, label, input) => `<label class="fc-f" for="${id}"><span class="fc-fl">${label}</span>${input}</label>`;
  return `<div class="fc-sh-t">Calendar Event</div><div class="fc-ev">
${f("fc-ev-title", "Title", `<input type="text" id="fc-ev-title" maxlength="80" value="${faEsc(title)}" autocomplete="off">`)}
${f("fc-ev-day", "Day", `<input type="date" id="fc-ev-day" min="${faEsc(today())}" value="${faEsc(g.day)}">`)}
<div class="fc-f2">${f("fc-ev-from", "Starts", `<input type="time" id="fc-ev-from" value="${faEsc(g.from)}">`)}${f("fc-ev-to", "Ends", `<input type="time" id="fc-ev-to" value="${faEsc(fcEvPlusHour(g.from))}">`)}</div>
${f("fc-ev-where", "Where", `<input type="text" id="fc-ev-where" maxlength="120" value="${faEsc(where)}" autocomplete="off">`)}
${P.length ? `<div class="fc-f"><span class="fc-fl">People</span><div class="fc-evp" role="group" aria-label="People">${P.map((x) => `<button type="button" class="fc-chip${by && by.id === x.id ? " on" : ""}" aria-pressed="${!(!by || by.id !== x.id)}" data-fc-evp="${faEsc(x.id)}" data-nocase>${faEsc(msgFirst(x.name))}</button>`).join("")}</div></div>` : ""}
${fcEvMayOutside(u) ? f("fc-ev-out", "Outside Email", `<input type="text" id="fc-ev-out" inputmode="email" autocapitalize="off" autocomplete="off" maxlength="200" placeholder="name@company.com">`) : ""}
</div><button type="button" class="fc-primary fc-wide" data-fc-evsave>Save Event</button><button type="button" class="fc-sb fc-sb-x" data-fc-step="">Back</button>`;
}
// one line in the chat, written by the person and tagging the people invited: the mention handling tells them
function fcPost(T, text) {
  const u = msgMe(),
    pt = document.getElementById("chat-text"),
    to = document.getElementById("chat-to"),
    nm = document.getElementById("chat-name");
  if (!T || !pt) return null;
  to && (to.value = ""), nm && (nm.value = u.name || "");
  (msgKey = T.key), (msgListMode = !1), (msgReplyTo = null);
  pt.value = text;
  try {
    sendChat();
  } catch (e) {
    return console.warn("field chat post", e), null;
  }
  setTimeout(() => {
    pt.value === text && (pt.value = "");
  }, 0);
  const L = (msgThread(T.key, u) || T).all();
  return L.filter((x) => x.by === u.name && x.text === text).pop() || null;
}
function fcEventSave() {
  const u = msgMe(),
    T = fcT(u),
    m = fcMsg(T, fcSheetMid),
    v = (id) => String((document.getElementById(id) || {}).value || "").trim();
  if (!T || !m) return fcSheetClose();
  const title = v("fc-ev-title"),
    day = v("fc-ev-day"),
    from = v("fc-ev-from"),
    to = v("fc-ev-to") || fcEvPlusHour(from),
    where = v("fc-ev-where");
  if (!title) return toast("Give the event a title"), void document.getElementById("fc-ev-title")?.focus();
  if (!day || day < today()) return void toast("Pick a day from today on");
  if (!from) return void toast("Say when it starts");
  if (to <= from) return void toast("The end is before the start");
  const people = [...document.querySelectorAll("#fc-sheet [data-fc-evp].on")].map((b) => msgUser(b.dataset.fcEvp)).filter((x) => x && !msgIsClient(x)),
    out = fcEvMayOutside(u) ? v("fc-ev-out").split(/[\s,;]+/).filter(Boolean) : [];
  if (out.some((e) => !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e))) return toast("Check the email address"), void document.getElementById("fc-ev-out")?.focus();
  const ev = {
    id: uid("ev"),
    kind: "meeting",
    source: "erp",
    owner: u.id,
    who: u.name || "",
    title: title,
    start: `${day}T${from}:00`,
    end: `${day}T${to}:00`,
    where: where,
    status: "confirmed",
    projectId: T.pid || "",
    attendees: people.map((x) => ({ uid: x.id, name: x.name, email: x.email || "" })).concat(out.map((e) => ({ email: e, name: e, outside: !0 }))),
    chat: { key: T.key, id: m.id },
    createdAt: appNowIso(),
  };
  fcEvStore().push(ev);
  m.eventId = ev.id;
  const names = people.map((x) => msgFirst(x.name)),
    es = "es" === (u && u.lang),
    when = `${fmtL(day)}, ${fcEvClock(ev.start)} ${es ? "a" : "to"} ${fcEvClock(ev.end)}`;
  try {
    audit("calendar", ev.id, "event-from-message", "", title, `${u.name || "Someone"}: ${title}, ${day} ${from} to ${to}${ev.attendees.length ? "; invited " + ev.attendees.map((a) => a.name).join(", ") : ""}`);
  } catch (e) {}
  // Google Calendar, when this person's Google is connected: the event goes on their calendar and Google sends the
  // invitations (gaBook, the call Book It uses). The tap on Save Event is the person's approval of that send.
  const mail = ev.attendees.map((a) => a.email).filter(Boolean);
  let google = !1;
  try {
    google = "function" == typeof gcOn && gcOn() && "function" == typeof gaBook;
  } catch (e) {}
  if (google) {
    ev.gcal = "sending";
    gaBook({ title: title, start: ev.start, end: ev.end, where: where, who: mail, note: `From a message in ${T.title}`, why: "you made it from a message" })
      .then((r) => {
        (ev.gcal = "sent"), r && r.id && (ev.gcalId = r.id), r && r.htmlLink && (ev.link = r.htmlLink), save();
      })
      .catch(() => {
        (ev.gcal = "failed"), save(), toast("Google Calendar did not take the event. It is saved here", () => fcEventOpen(ev.id));
      });
  } else ev.gcal = out.length ? "not-connected" : ""; // the firm's people are told in the app either way
  fcSheetClose();
  // A client's conversation gets no line from this tap: what reaches a client is written and sent by a person. The
  // event is saved, the firm's people invited see it on their Home, and the toast says nothing was posted.
  const quiet = "client" === T.kind;
  const line = quiet ? null : fcPost(T, `${names.map((n) => "@" + n).join(" ")}${names.length ? " " : ""}${es ? "Evento de calendario" : "Calendar event"}: ${title}. ${when}${where ? ". " + where : ""}`);
  line && (line.eventId = ev.id);
  save(), render(), fcScrollEnd();
  const told = quiet ? ". Nothing was posted in the client's chat" : names.length ? `. ${names.join(", ")} told in this chat` : "",
    outSay = out.length ? (google ? `. Invitation sent to ${out.join(", ")}` : `. ${out.join(", ")} is not invited yet: connect Google Calendar to send it`) : "";
  toast(`Event saved for ${fmt(day)} at ${fcEvClock(ev.start)}${told}${outSay}`, () => fcEventOpen(ev.id));
}
function fcEventOpen(id) {
  if (!fcEvent(id)) return void toast("That event is no longer here");
  (fcEvOpenId = id), (fcSheetStep = "evopen");
  fcSheetDraw();
}
function fcEventViewHtml(u) {
  const ev = fcEvent(fcEvOpenId);
  if (!ev) return `<div class="fa-empty">That event is no longer here.</div>`;
  const off = "cancelled" === ev.status,
    A = ev.attendees || [],
    g = { sent: "On Google Calendar, invitations sent", sending: "Sending to Google Calendar", failed: "Google Calendar did not take it", "not-connected": "Outside invitations wait for Google Calendar to be connected" }[ev.gcal] || "",
    row = (k, val) => (val ? `<div class="fc-evr"><span class="fc-fl">${k}</span><span class="fc-evv" data-nocase>${val}</span></div>` : "");
  return `<div class="fc-sh-t" data-nocase>${faEsc(ev.title)}</div>${off ? `<div class="fc-sh-s bad">Cancelled</div>` : ""}<div class="fc-ev">
${row("Day", faEsc(fmtL(String(ev.start).slice(0, 10))))}${row("Time", `${faEsc(fcEvClock(ev.start))} <span>to</span> ${faEsc(fcEvClock(ev.end))}`)}${row("Where", faEsc(ev.where || ""))}${row("By", faEsc(ev.who || ""))}
${A.length ? `<div class="fc-evr"><span class="fc-fl">People</span><span class="fc-evv" data-nocase>${A.map((a) => faEsc(a.uid ? msgFirst(a.name) : a.email || a.name)).join(", ")}</span></div>` : ""}
${g ? `<div class="fc-evg">${g}</div>` : ""}</div>${!off && ev.owner === u.id ? `<button type="button" class="fc-sb fc-sb-x bad" data-fc-evcancel="${faEsc(ev.id)}">Cancel Event</button>` : ""}<button type="button" class="fc-sb fc-sb-x" data-fc-sheetx>Close</button>`;
}
function fcEventCancel(id) {
  const u = msgMe(),
    ev = fcEvent(id);
  if (!ev || ev.owner !== u.id || "cancelled" === ev.status) return;
  ev.status = "cancelled";
  (ev.cancelledAt = appNowIso()), (ev.cancelledBy = u.name || "");
  try {
    audit("calendar", ev.id, "event-cancelled", "confirmed", "cancelled", `${u.name || "Someone"} cancelled ${ev.title}`);
  } catch (e) {}
  // Google, where it went there: the same account that made it takes it off and Google tells the people invited
  try {
    ev.gcalId && "function" == typeof gcOn && gcOn() && "function" == typeof gcFetch && gcFetch(`/calendar/v3/calendars/primary/events/${encodeURIComponent(ev.gcalId)}?sendUpdates=all`, { method: "DELETE" }).then(() => ((ev.gcal = "cancelled"), save())).catch(() => {});
  } catch (e) {}
  fcSheetClose();
  const T = ev.chat && ev.chat.key ? msgThread(ev.chat.key, u) : null,
    names = (ev.attendees || []).filter((a) => a.uid).map((a) => msgFirst(a.name)),
    es = "es" === (u && u.lang);
  // nothing is posted into a client's conversation by a calendar tap (fcEventSave)
  const quiet = !!T && "client" === T.kind;
  T && !quiet && fcT(u) && fcT(u).key === T.key && fcPost(T, `${names.map((n) => "@" + n).join(" ")}${names.length ? " " : ""}${es ? "Cancelado" : "Cancelled"}: ${ev.title}. ${fmtL(String(ev.start).slice(0, 10))}, ${fcEvClock(ev.start)}`);
  save(), render();
  toast(`Cancelled ${ev.title}${names.length && !quiet ? ". " + names.join(", ") + " told in this chat" : ""}`, () => fcEventOpen(ev.id));
}
// the chip on a line that became an event (the root line renderer calls this; the field app only)
function fcEventChip(m) {
  try {
    const ev = faOn() ? fcEvent(m.eventId) : null;
    return ev ? `<button type="button" class="msg-mk on${"cancelled" === ev.status ? " off" : ""}" data-fc-evopen="${faEsc(ev.id)}">${fcSvg("cal", 16)}<span>${"cancelled" === ev.status ? "Event Cancelled" : "Open Event"}</span></button>` : "";
  } catch (e) {
    return "";
  }
}
// ---- Save to Job Notes, Create (RFI, Punch List) and Mute (lane FA-Chat, Alan's mock-up pages 2, 3 and 5b) ------------
// Design gate (BACKLOG §1.16): no new store. A job note is a line in the job's own log (p.log, the record the job page
// reads) with src "note" and the message it came from; an RFI is the job's issue record of type "rfi" (p.issues, the one
// jobpage's New RFI writes), made here as a draft the PM sends; a punch-list item is a row in DB.field.punch (the Field
// page's punch list); the PM's "send this" is a task in the one task list (crCreateTask); Mute is the person's own
// setting on their user row (u.chatMute), like their language. Nothing here is posted in a client's conversation and
// nothing reaches anyone outside the firm.
const FC_RFX_ROLES = ["coord", "pm", "foreman", "designer", "owner"]; // Alan 12-16: "Chen, Jeanette, PM, foreman, designer"
const FC_RFI_SEND = ["pm", "owner"]; // "they should go through a PM first"
const FC_RFI_OWNERS = ["Architect / designer", "Engineer", "SmartDesigns", "Client", "Sub"]; // the platform's own values (jpRfiNew)
const fcMayRfx = (u) => FC_RFX_ROLES.includes(fcRoleOf(u)),
  fcMayRfiSend = (u) => FC_RFI_SEND.includes(fcRoleOf(u)),
  fcJobOf = (pid) => (DB.projects || []).find((p) => p && p.id === pid) || null,
  fcJobName = (T) => String((T && T.p && T.p.project && T.p.project.name) || (T && T.title) || ""),
  fcWords = (m) => String((m && m.text) || "").replace(/^To [^:]{1,40}:\s*/, "").replace(/\s+/g, " ").trim(),
  fcNotes = (p) => ((p && p.log) || []).filter((l) => l && "note" === l.src && l.id && l.note),
  fcPhotosOf = (m) => (m.files || []).length + (m.cards || []).filter((c) => c && "photo" === c.kind && !(m.files || []).includes(c.fileId)).length;
let fcNotesPid = "",
  fcNoteId = "",
  fcMadeKind = "",
  fcMadePid = "",
  fcMadeId = "";
function fcNoteSave(key, mid) {
  const u = msgMe(),
    T = msgThread(key, u),
    m = T && fcMsg(T, mid),
    p = T && T.p;
  if (!m || !p || msgIsClient(u) || !msgIn(T, u)) return;
  if (m.noteId && fcNotes(p).some((n) => n.id === m.noteId)) return void fcNotesOpen(p.id, m.noteId);
  const text = fcWords(m) || String(msgPreview(m, u) || ""),
    n = {
      id: uid("jn"),
      t: nowStamp(),
      ts: appNowIso(),
      msg: `Note from ${m.by || "a message"} in ${T.title}${m.t ? " (" + m.t + ")" : ""}: "${text.slice(0, 600)}"`,
      src: "note",
      by: u.name || "",
      note: { from: m.by || "", fromUid: m.fromUid || "", at: msgWhen(m) || "", said: m.t || "", text: text.slice(0, 2e3), files: (m.files || []).slice(), cards: (m.cards || []).filter((c) => c && "photo" === c.kind).map((c) => ({ kind: "photo", id: c.id || "", fileId: c.fileId || "" })), photos: fcPhotosOf(m) },
      chat: { key: T.key, id: m.id },
    };
  (p.log = p.log || []).unshift(n);
  m.noteId = n.id;
  try {
    audit("chat", m.id, "message-to-job-note", "", n.id, `${u.name || "Someone"} saved ${m.by || "a"} message to the notes of ${fcJobName(T)}`);
  } catch (e) {}
  save(), render();
  toast(`Saved to Job Notes on ${fcJobName(T)}`, () => fcNotesOpen(p.id, n.id));
}
function fcNotesOpen(pid, nid) {
  if (!fcJobOf(pid)) return void toast("That job is no longer here");
  (fcNotesPid = pid), (fcNoteId = nid || ""), (fcSheetStep = "notes");
  fcSheetDraw();
}
function fcNotesHtml(u) {
  const p = fcJobOf(fcNotesPid),
    L = p && !msgIsClient(u) ? fcNotes(p) : [];
  return `<div class="fc-sh-t">Job Notes</div><div class="fc-sh-s" data-nocase>${faEsc((p && p.project && p.project.name) || "")}</div><div class="fc-sh-l fc-notes">${
    L.map((n) => {
      const k = +n.note.photos || 0;
      return `<div class="fc-note${n.id === fcNoteId ? " on" : ""}" data-fc-note="${faEsc(n.id)}"><span class="fc-note-h"><b data-nocase>${faEsc(msgFirst(n.note.from) || "Someone")}</b><span data-nocase>${faEsc(n.note.said || n.t || "")}</span></span><span data-verbatim>${faEsc(n.note.text)}</span>${
        k ? `<span class="fc-note-p">${fcSvg("camera", 16)}<span>${k} ${1 === k ? "photo" : "photos"}</span></span>` : ""
      }<span class="fc-note-by"><span>Saved by</span> <span data-nocase>${faEsc(n.by || "")}</span></span></div>`;
    }).join("") || `<div class="fa-empty">No notes on this job yet.</div>`
  }</div><button type="button" class="fc-sb fc-sb-x" data-fc-sheetx>Close</button>`;
}
// Create, from the message on the sheet: one record of each kind a message, opened again if it is already made
function fcMake(kind) {
  const u = msgMe(),
    T = fcT(u),
    m = fcMsg(T, fcSheetMid),
    p = T && T.p;
  fcSheetClose();
  if (!m || !p || msgIsClient(u) || !msgIn(T, u)) return;
  const made = (m.made = m.made || {});
  if (made[kind]) return void fcMadeOpen(kind, p.id, made[kind]);
  const text = fcWords(m),
    title = ("function" == typeof clipWords ? clipWords(text, 120) : text.slice(0, 120)) || `${m.by || "A"} message`,
    from = `From ${m.by || "a"} message in ${T.title}${m.t ? ", " + m.t : ""}: "${text.slice(0, 400)}"`,
    chat = { key: T.key, id: m.id };
  if ("rfi" === kind) {
    if (!fcMayRfx(u)) return void toast("An RFI is made by the foreman, the coordinator, the designer or the PM");
    let pm = null;
    try {
      pm = tkJobPm(p);
    } catch (e) {}
    const mine = fcMayRfiSend(u),
      i = { id: uid("is"), title: title, type: "rfi", status: "draft", owner: FC_RFI_OWNERS[0], taskId: "", due: "function" == typeof addWork ? addWork(today(), 2) : "", notes: from, commId: "", by: u.name || "", at: appNowIso(), scope: null, chat: chat, draft: { by: u.id, pm: (pm && pm.id) || "", taskId: "" } };
    (p.issues = p.issues || []).push(i);
    made.rfi = i.id;
    // it lands with the PM: a task on the PM's own list, from the message (nobody is told outside the firm)
    if (!mine && pm && "function" == typeof crCreateTask) {
      try {
        const tk = crCreateTask({ title: `Send RFI: ${title}`.slice(0, 140), for: "p:" + p.id, assignee: pm.name, due: today(), notes: `${u.name || "Someone"} drafted this RFI in the field. Review it and send it. ${from}`, source: { label: `${m.by || "a"}'s message in ${T.title}`, chat: chat } });
        tk && (i.draft.taskId = tk.id);
      } catch (e) {
        console.warn("rfi draft task", e);
      }
    }
    try {
      audit("issue", i.id, "rfi-drafted", null, { title: title, by: u.name || "", pm: (pm && pm.name) || "" });
    } catch (e) {}
    save(), render();
    if (mine) return fcMadeOpen("rfi", p.id, i.id), void toast(`RFI draft made: ${title}`, () => fcMadeOpen("rfi", p.id, i.id));
    return void toast(pm ? `RFI draft made. It is with ${msgFirst(pm.name)} to send` : "RFI draft made. A PM sends it", () => fcMadeOpen("rfi", p.id, i.id));
  }
  if ("punch" === kind) {
    DB.field = DB.field || {};
    const x = { id: uid("fp"), projectId: p.id, room: "", item: title, assignee: "", status: "open", by: u.name || "", at: appNowIso(), photos: [], note: from, chat: chat };
    (DB.field.punch = DB.field.punch || []).push(x);
    made.punch = x.id;
    try {
      audit("punch", x.id, "punch-from-message", "", title, `${u.name || "Someone"} put it on the punch list of ${fcJobName(T)}`);
    } catch (e) {}
    save(), render();
    return void toast(`On the punch list: ${title}`, () => fcMadeOpen("punch", p.id, x.id));
  }
}
const fcMadeRec = (kind, pid, id) => {
  const p = fcJobOf(pid);
  return !p ? null : "rfi" === kind ? (p.issues || []).find((i) => i.id === id && "rfi" === i.type) || null : "punch" === kind ? ((DB.field && DB.field.punch) || []).find((x) => x.id === id && x.projectId === pid) || null : null;
};
function fcMadeOpen(kind, pid, id) {
  if (!fcMadeRec(kind, pid, id)) return void toast("That record is no longer here");
  (fcMadeKind = kind), (fcMadePid = pid), (fcMadeId = id), (fcSheetStep = "made");
  fcSheetDraw();
}
function fcMadeHtml(u) {
  const p = fcJobOf(fcMadePid),
    r = fcMadeRec(fcMadeKind, fcMadePid, fcMadeId);
  if (!p || !r || msgIsClient(u)) return `<div class="fa-empty">That record is no longer here.</div>`;
  const job = `<div class="fc-sh-s" data-nocase>${faEsc((p.project && p.project.name) || "")}</div>`,
    row = (k, val, raw) => (val ? `<div class="fc-evr"><span class="fc-fl w">${k}</span><span class="fc-evv"${raw ? "" : " data-nocase"}>${val}</span></div>` : ""),
    close = `<button type="button" class="fc-sb fc-sb-x" data-fc-sheetx>Close</button>`;
  if ("punch" === fcMadeKind)
    return `<div class="fc-sh-t">Punch List Item</div>${job}<div class="fc-ev">${row("Item", `<span data-verbatim>${faEsc(r.item)}</span>`)}${row("Status", { open: "Open", done: "Done", verified: "Verified" }[r.status] || "Open", !0)}${row("Added By", faEsc(r.by || ""))}</div>${close}`;
  const draft = "draft" === r.status,
    pm = r.draft && r.draft.pm ? msgUser(r.draft.pm) : null;
  if (draft && fcMayRfiSend(u)) {
    const f = (id, label, input) => `<label class="fc-f" for="${id}"><span class="fc-fl">${label}</span>${input}</label>`;
    return `<div class="fc-sh-t">RFI Draft</div>${job}<div class="fc-ev">
${f("fc-rfi-q", "Question", `<textarea id="fc-rfi-q" rows="3" maxlength="160">${faEsc(r.title)}</textarea>`)}
${f("fc-rfi-owner", "Who Owes the Answer", `<select id="fc-rfi-owner" data-nocase>${FC_RFI_OWNERS.map((o) => `<option value="${faEsc(o)}"${o === r.owner ? " selected" : ""} data-nocase>${faEsc(o)}</option>`).join("")}</select>`)}
${f("fc-rfi-due", "Answer Needed By", `<input type="date" id="fc-rfi-due" min="${faEsc(today())}" value="${faEsc(r.due || "")}">`)}
${row("Drafted By", faEsc(r.by || ""))}</div><button type="button" class="fc-primary fc-wide" data-fc-rfisend="${faEsc(r.id)}">Send RFI</button>${close}`;
  }
  const status = draft ? `<span>With</span> <span data-nocase>${faEsc(pm ? msgFirst(pm.name) : "a PM")}</span> <span>to send</span>` : "answered" === r.status ? "Answered" : `<span>Sent by</span> <span data-nocase>${faEsc(msgFirst(r.sentBy || r.by || ""))}</span>`;
  return `<div class="fc-sh-t">${draft ? "RFI Draft" : "RFI"}</div>${job}<div class="fc-ev">${row("Question", `<span data-verbatim>${faEsc(r.title)}</span>`)}${row("Status", status, !0)}${draft ? "" : row("Waiting On", faEsc(r.owner || ""))}${!draft && r.due ? row("Answer By", faEsc(fmt(r.due))) : ""}${row("Drafted By", faEsc(r.by || ""))}${r.answer ? row("Answer", `<span data-verbatim>${faEsc(r.answer)}</span>`) : ""}</div>${close}`;
}
// the PM's tap: the draft becomes the job's open RFI, with who owes the answer and by when (what jpRfiNew records)
function fcRfiSend(id) {
  const u = msgMe(),
    p = fcJobOf(fcMadePid),
    i = p && (p.issues || []).find((x) => x.id === id && "rfi" === x.type);
  if (!i || "draft" !== i.status) return fcSheetClose();
  if (!fcMayRfiSend(u)) return void toast("A PM sends an RFI");
  const v = (k) => String((document.getElementById(k) || {}).value || "").trim(),
    q = v("fc-rfi-q").replace(/\s+/g, " "),
    owner = FC_RFI_OWNERS.includes(v("fc-rfi-owner")) ? v("fc-rfi-owner") : i.owner,
    due = v("fc-rfi-due");
  if (!q) return toast("Write the question"), void document.getElementById("fc-rfi-q")?.focus();
  if (due && due < today()) return void toast("Pick a day from today on");
  (i.title = q.slice(0, 160)), (i.owner = owner), (i.due = due), (i.status = "open"), (i.sentBy = u.name || ""), (i.sentAt = appNowIso());
  const tk = i.draft && i.draft.taskId ? (p.actions || []).find((a) => a.id === i.draft.taskId) : null;
  tk && "done" !== tk.status && ((tk.status = "done"), (tk.completedAt = today()));
  try {
    "function" == typeof withProject && withProject(p, () => log(`RFI: ${i.title} → ${owner}${due ? ", answer by " + fmt(due) : ""}`, "manual", u.name || ""));
    audit("issue", i.id, "rfi-sent", "draft", "open", `${u.name || "Someone"} sent the RFI ${i.by ? i.by + " drafted" : ""}: ${i.title}; ${owner}${due ? ", by " + due : ""}`);
  } catch (e) {}
  fcSheetClose();
  save(), render();
  toast(`RFI sent: ${i.title}`, () => fcMadeOpen("rfi", p.id, i.id));
}
// the chips on a line that became a note, an RFI or a punch-list item: the firm's people only
function fcMarksHtml(T, u, m) {
  if (!T || !T.p || !m || msgIsClient(u) || !(m.noteId || m.made)) return "";
  const pid = faEsc(T.p.id),
    chip = (attr, ic, label) => `<button type="button" class="msg-mk on" ${attr}>${fcSvg(ic, 16)}<span>${label}</span></button>`;
  let h = "";
  m.noteId && fcNotes(T.p).some((n) => n.id === m.noteId) && (h += chip(`data-fc-noteopen="${pid}|${faEsc(m.noteId)}"`, "note", "Job Note"));
  const M = m.made || {},
    r = M.rfi ? fcMadeRec("rfi", T.p.id, M.rfi) : null;
  r && (h += chip(`data-fc-made="rfi|${pid}|${faEsc(r.id)}"`, "rfi", "draft" === r.status ? "RFI Draft" : "answered" === r.status ? "RFI Answered" : "RFI Sent"));
  M.punch && fcMadeRec("punch", T.p.id, M.punch) && (h += chip(`data-fc-made="punch|${pid}|${faEsc(M.punch)}"`, "punch", "Punch List"));
  return h;
}
// ---- Mute (mock-up 5b's Info): a muted chat raises no unread count for an ordinary line; a line that tags the person
// still does (Alan 12-17: "a tag notifies even when the chat is muted"). The field app only: with the switch off the
// platform counts as it always did.
const fcMuted = (T, u) => !!(T && u && u.chatMute && u.chatMute[T.key]);
function fcMuteToggle() {
  const u = msgMe(),
    T = fcT(u);
  if (!T || !u || !u.id || !msgIn(T, u)) return;
  const on = !fcMuted(T, u);
  u.chatMute = u.chatMute || {};
  on ? (u.chatMute[T.key] = appNowIso()) : delete u.chatMute[T.key];
  try {
    audit("chat", T.key, on ? "muted" : "unmuted", "", "", `${u.name || "Someone"} ${on ? "muted" : "unmuted"} ${T.title}`);
  } catch (e) {}
  save(), render();
  toast(on ? `Muted ${T.title}. A tag still reaches you` : `Unmuted ${T.title}`, () => fcOpen(T.key, "info"));
}
{
  const base = msgUnread;
  msgUnread = function (T, u) {
    const r = base.apply(this, arguments);
    try {
      if (r && r.n && faOn() && fcMuted(T, u || msgMe())) return { n: r.at, at: r.at, muted: !0, quiet: r.n - r.at };
    } catch (e) {}
    return r;
  };
}
// Home's row for a muted chat carries a small mark beside its time
{
  const base = faHomeHtml;
  faHomeHtml = function (u) {
    let h = base.apply(this, arguments);
    try {
      Object.keys((u && u.chatMute) || {}).forEach((key) => {
        const at = h.indexOf(`data-fa-thread="${faEsc(key)}"`),
          tm = at < 0 ? -1 : h.indexOf('<span class="fa-tm">', at);
        tm > -1 && (h = h.slice(0, tm) + `<span class="fc-mute" role="img" aria-label="Muted" data-fc-muted="${faEsc(key)}">${fcSvg("mute", 16, 2)}</span>` + h.slice(tm));
      });
    } catch (e) {}
    return h;
  };
}
function fcSheetHtml(T, u, m) {
  const head = `<div class="fa-grab" aria-hidden="true"></div>`,
    quote = `<div class="fc-sq"><b data-nocase>${faEsc(msgMine(m, u) ? "You" : msgFirst(m.by) || "Someone")}</b><span data-verbatim>${faEsc(String(msgPreview(m, u) || "").slice(0, 140))}</span></div>`;
  if ("assign" === fcSheetStep) {
    const P = fcStaff(T, u);
    return `${head}<div class="fc-sh-t">Assign to Someone</div>${quote}<div class="fc-sh-l">${P.map(
      (x) => `<button type="button" class="fc-sb" data-fc-assign="${faEsc(x.id)}"><span class="fc-av" aria-hidden="true" data-nocase>${faEsc(fcIni(x.name))}</span><span class="fc-sbt"><span data-nocase>${faEsc(x.name)}</span><span class="fc-sbs"><span class="fc-dot"> · </span><span>${faEsc(fcRoleName(x))}</span></span></span></button>`,
    ).join("")}</div><button type="button" class="fc-sb fc-sb-x" data-fc-step="">Back</button>`;
  }
  const td = parse(today()),
    d = (n) => iso(addDays(td, n)),
    days = [
      ["Tomorrow", d(1)],
      ["In 2 Days", d(2)],
      ["Next Week", d(7)],
    ],
    dayRows = (attr, pick) =>
      `${days.map(([l, v]) => `<button type="button" class="fc-sb" ${attr}="${v}"><span class="fc-sbt">${l}</span><span class="fc-sbv" data-nocase>${faEsc(fmt(v))}</span></button>`).join("")}<label class="fc-sb fc-date"><span class="fc-sbt">Pick a Date</span><input type="date" id="fc-${pick}" ${"data-fc-" + pick} min="${faEsc(today())}" aria-label="Pick a date"></label>`;
  // Follow Up, first: who it is with. The people the job already buys from or is inspected by, or a typed name.
  if ("fwho" === fcSheetStep) {
    const W = fcFollowPeople(T);
    return `${head}<div class="fc-sh-t">Follow Up With</div>${quote}<div class="fc-sh-l">${W.map((x) => `<button type="button" class="fc-sb" data-fc-fwho="${faEsc(x.name)}"><span class="fc-sbt" data-nocase>${faEsc(x.name)}</span><span class="fc-sbv">${x.kind}</span></button>`).join("")}<label class="fc-sb fc-date fc-who"><span class="fc-sbt">Someone Else</span><input type="text" id="fc-fwhoname" data-fc-fwhoname maxlength="60" placeholder="Name" autocomplete="off" aria-label="Name"></label></div><button type="button" class="fc-primary fc-wide" data-fc-fwhonext>Next</button><button type="button" class="fc-sb fc-sb-x" data-fc-step="">Back</button>`;
  }
  if ("follow" === fcSheetStep)
    return `${head}<div class="fc-sh-t">Follow Up</div>${fcFollowWho ? `<div class="fc-sh-s"><span>With</span> <span data-nocase>${faEsc(fcFollowWho)}</span></div>` : ""}${quote}<div class="fc-sh-l">${dayRows("data-fc-follow", "followpick")}</div><button type="button" class="fc-sb fc-sb-x" data-fc-step="fwho">Back</button>`;
  // Remind Me: the person's own reminder about this message, on the day they pick
  if ("remind" === fcSheetStep) {
    const R = fcRemindOf(m, u);
    return `${head}<div class="fc-sh-t">Remind Me</div>${R ? `<div class="fc-sh-s"><span>Set for</span> <span data-nocase>${faEsc(fmt(R.due))}</span></div>` : ""}${quote}<div class="fc-sh-l">${dayRows("data-fc-remind", "remindpick")}${R ? `<button type="button" class="fc-sb" data-fc-remindx><span class="fc-sbt">Remove Reminder</span></button>` : ""}</div><button type="button" class="fc-sb fc-sb-x" data-fc-step="">Back</button>`;
  }
  if ("event" === fcSheetStep) return `${head}${fcEventFormHtml(T, u, m)}`;
  if ("evopen" === fcSheetStep) return `${head}${fcEventViewHtml(u)}`;
  if ("notes" === fcSheetStep) return `${head}${fcNotesHtml(u)}`;
  if ("made" === fcSheetStep) return `${head}${fcMadeHtml(u)}`;
  const L = fcActions(T, u, m);
  return `${head}${quote}<div class="fc-sh-l">${L.map((a) =>
    a.kinds
      ? `<div class="fc-sb fc-create"><span class="fc-sbi">${fcSvg(a.ic)}</span><span class="fc-sbt">${a.t}</span><div class="fc-chips">${a.kinds.map((k) => `<button type="button" class="fc-chip" data-fc-createk="${k.k}">${k.t}</button>`).join("")}</div></div>`
      : `<button type="button" class="fc-sb" data-fc-act="${a.k}"><span class="fc-sbi">${fcSvg(a.ic)}</span><span class="fc-sbt">${a.t}</span>${a.sub ? `<span class="fc-sbv"${a.subData ? " data-nocase" : ""}>${faEsc(a.sub)}</span>` : ""}</button>`,
  ).join("")}</div>`;
}
function fcSheetOpen(mid) {
  const u = msgMe(),
    T = fcT(u),
    m = fcMsg(T, mid);
  if (!T || !m || m.system || "System" === m.by) return;
  (fcSheetMid = mid), (fcSheetStep = "");
  fcSheetDraw();
}
function fcSheetDraw() {
  const u = msgMe(),
    T = fcT(u),
    free = ["evopen", "notes", "made"].includes(fcSheetStep), // a step that shows a record, not a message
    m = free ? { id: "", by: "", text: "" } : fcMsg(T, fcSheetMid);
  if (!m || (!T && !free)) return fcSheetClose();
  let el = document.getElementById("fc-sheet");
  el || ((el = document.createElement("div")), (el.id = "fc-sheet"), document.body.appendChild(el));
  el.className = "on";
  el.innerHTML = `<div class="fa-scrim" data-fc-sheetx></div><div class="fa-sheet fc-sheet" role="dialog" aria-label="${"evopen" === fcSheetStep || "event" === fcSheetStep ? "Calendar event" : "Options on a message"}">${fcSheetHtml(T, u, m)}</div>`;
  document.body.classList.add("fa-over");
  // a toast still on the screen moves clear of the sheet that just opened
  try {
    const t = document.getElementById("toast");
    t && t.getClientRects().length && "function" == typeof toastPlace && toastPlace(t);
  } catch (e) {}
}
function fcSheetClose() {
  const el = document.getElementById("fc-sheet");
  el && el.remove();
  (fcSheetMid = ""), (fcSheetStep = ""), (fcFollowWho = ""), (fcEvOpenId = "");
  try {
    faMenuOn || faSheetOn || document.body.classList.remove("fa-over");
  } catch (e) {}
}

// ---- Who Read It (mock-up 4) ---------------------------------------------------------------------------------------------
const fcClockOf = (at) => {
  try {
    return at ? msgClock({ at: String(at) }) : "";
  } catch (e) {
    return "";
  }
};
function fcReadHtml(T, u) {
  const m = fcMsg(T, fcReadMid);
  if (!m || !fcMayWhoRead(T, u, m)) return `<div class="fa-empty">Who read a message is shown to the person who sent it.</div>`;
  const R = fcReaders(T, m),
    row = (x, right, dim) => `<div class="fc-rr"><span class="fc-av${dim ? " dim" : ""}" aria-hidden="true" data-nocase>${faEsc(fcIni(x.name))}</span><span class="fc-rn" data-nocase>${faEsc(msgFirst(x.name))}</span><span class="fc-rt">${right}</span></div>`,
    N = m.nudge || null,
    mayNudge = msgIn(T, u) && R.not.length && !N;
  return `<div class="fc-rb ${msgMine(m, u) ? "me" : ""}"><span data-verbatim>${faEsc(String(msgPreview(m, u) || "").slice(0, 300))}</span><span class="fc-rbs"><span>Sent</span> <span data-nocase>${faEsc(msgClock(m))}</span>${msgMine(m, u) ? "" : ` · <span data-nocase>${faEsc(msgFirst(m.by))}</span>`}</span></div>
<div class="fc-card" data-fc-readby><div class="fc-ch ok">Read by ${R.read.length}</div>${R.read.map((x) => row(x.u, `<span data-nocase>${faEsc(fcClockOf(x.at))}</span>`)).join("") || `<div class="fc-none">Nobody yet</div>`}</div>
<div class="fc-card" data-fc-notread><div class="fc-ch bad"><span>Not Read Yet</span><span class="fc-dot"> · </span><span>${R.not.length}</span></div>${R.not.map((x) => row(x.u, "Not opened", !0)).join("") || `<div class="fc-none">Everyone has read it</div>`}</div>
${mayNudge ? `<button type="button" class="fc-primary" data-fc-nudge="${faEsc(m.id)}">Nudge ${R.not.length}</button>` : N ? `<div class="fc-nudged"><span>Nudged</span> <span data-nocase>${faEsc(fcClockOf(N.at))}</span></div>` : ""}`;
}
// one nudge per message: a reply to it that tags the people who have not read it (the existing mention handling tells them)
function fcNudge(mid) {
  const u = msgMe(),
    T = fcT(u),
    m = fcMsg(T, mid);
  if (!T || !m || m.nudge) return void toast("This message was already nudged");
  const R = fcReaders(T, m);
  if (!R.not.length) return void toast("Everyone has read it");
  const names = R.not.map((x) => msgFirst(x.u.name));
  m.nudge = { at: appNowIso(), by: u.name || "", to: R.not.map((x) => x.u.id) };
  try {
    audit("chat", m.id, "nudge", "", names.join(", "), `${u.name || "Someone"} nudged ${names.join(", ")}`);
  } catch (e) {}
  msgReplyTo = { key: T.key, id: m.id, by: m.by || "", text: String(msgPreview(m, u) || "").replace(/\s+/g, " ").trim() };
  const pt = document.getElementById("chat-text");
  if (!pt) return;
  (msgKey = T.key), (pt.value = `${names.map((n) => "@" + n).join(" ")} please read this`);
  try {
    sendChat();
  } catch (e) {
    console.warn("nudge", e);
  }
  save(), render();
  toast(`Nudged ${names.join(", ")}`, () => fcOpen(T.key));
}

// ---- Info: the people in the chat, and what exists for it ---------------------------------------------------------------
function fcInfoHtml(T, u) {
  const P = fcPeople(T),
    kind = msgKindLabel(T, u),
    rows = [];
  T.p && faMay("plans") && rows.push(`<button type="button" class="fc-ir" data-fc-plans="${faEsc(T.p.id)}">${fcSvg("plans")}<span class="fc-irt">Current Plans</span><span class="fa-chev">${fcSvg("chev", 18, 2)}</span></button>`);
  T.p && faMay("files") && rows.push(`<button type="button" class="fc-ir" data-fc-files="${faEsc(T.p.id)}">${fcSvg("files")}<span class="fc-irt">Job Files</span><span class="fa-chev">${fcSvg("chev", 18, 2)}</span></button>`);
  "job" === T.kind && T.p && "function" == typeof msgMayAssign && msgMayAssign(u) && rows.push(`<button type="button" class="fc-ir" data-fc-crew="${faEsc(T.p.id)}">${fcSvg("people")}<span class="fc-irt">Change Crew</span><span class="fa-chev">${fcSvg("chev", 18, 2)}</span></button>`);
  if (T.p && !msgIsClient(u)) {
    const nn = fcNotes(T.p).length;
    rows.push(`<button type="button" class="fc-ir" data-fc-notes="${faEsc(T.p.id)}">${fcSvg("note")}<span class="fc-irt">Job Notes</span>${nn ? `<span class="fc-irn" data-nocase>${nn}</span>` : ""}<span class="fa-chev">${fcSvg("chev", 18, 2)}</span></button>`);
  }
  if (msgIn(T, u)) {
    const mu = fcMuted(T, u);
    rows.push(`<button type="button" class="fc-ir" data-fc-mute aria-pressed="${mu}">${fcSvg(mu ? "bell" : "mute")}<span class="fc-irt">${mu ? "Unmute Chat" : "Mute Chat"}</span>${mu ? `<span class="fc-irn">Muted</span>` : ""}</button>`);
  }
  return `<div class="fc-ih"><b data-nocase>${faEsc(T.title)}</b>${kind ? `<span>${faEsc(kind)}</span>` : ""}</div><div class="fc-card"><div class="fc-ch"><span>People</span><span class="fc-dot"> · </span><span>${P.length}</span></div>${P.map(
    (x) => `<div class="fc-rr"><span class="fc-av" aria-hidden="true" data-nocase>${faEsc(fcIni(x.name))}</span><span class="fc-rn"><span data-nocase>${faEsc(x.name)}</span>${x.id === u.id ? " <span>(you)</span>" : ""}</span><span class="fc-rt">${faEsc(fcRoleName(x))}</span></div>`,
  ).join("")}</div>${rows.length ? `<div class="fc-card fc-irs">${rows.join("")}</div>` : ""}`;
}

// ---- taps ------------------------------------------------------------------------------------------------------------------
document.addEventListener(
  "click",
  (e) => {
    // the click a finger's lift makes after a long press lands on the sheet's backdrop: it must not close the sheet
    if (fcHeldAt && Date.now() - fcHeldAt < 800 && e.target && e.target.closest && e.target.closest("#fc-sheet [data-fc-sheetx]")) return e.preventDefault(), void e.stopPropagation();
  },
  !0,
);
document.addEventListener("click", (e) => {
  const t = e.target && e.target.closest ? e.target : null;
  if (!t || !t.closest("#fa-top, #fa-page, #fc-sheet")) return;
  let b;
  if ((b = t.closest("[data-fc-info]"))) return e.preventDefault(), faPush(), (fcSub = "info"), void render();
  if ((b = t.closest("[data-fc-send]"))) return e.preventDefault(), void fcSend();
  if ((b = t.closest("[data-fc-plus]"))) return e.preventDefault(), fcSheetClose(), (faSheetOn = !0), void faDraw();
  if ((b = t.closest("[data-fc-more]"))) return e.preventDefault(), void fcSheetOpen(b.dataset.fcMore);
  if ((b = t.closest("[data-fc-tag]"))) return e.preventDefault(), void fcTag(b.dataset.fcTag);
  if ((b = t.closest("[data-fc-replyx]"))) return e.preventDefault(), (msgReplyTo = null), void fcReplyDraw(fcT());
  if ((b = t.closest("[data-fc-sheetx]"))) return e.preventDefault(), void fcSheetClose();
  if ((b = t.closest("[data-fc-step]"))) return e.preventDefault(), (fcSheetStep = b.dataset.fcStep), void fcSheetDraw();
  if ((b = t.closest("[data-fc-nudge]"))) return e.preventDefault(), void fcNudge(b.dataset.fcNudge);
  if ((b = t.closest("[data-fc-act]"))) {
    e.preventDefault();
    const u = msgMe(),
      T = fcT(u),
      m = fcMsg(T, fcSheetMid),
      a = m && fcActions(T, u, m).find((x) => x.k === b.dataset.fcAct);
    return void (a && a.run ? a.run() : fcSheetClose());
  }
  if ((b = t.closest("[data-fc-createk]"))) {
    e.preventDefault();
    const u = msgMe(),
      T = fcT(u),
      k = T && fcCreateKinds(T, u).find((x) => x.k === b.dataset.fcCreatek);
    return void (k ? k.run() : fcSheetClose());
  }
  if ((b = t.closest("[data-fc-assign]"))) {
    e.preventDefault();
    const T = fcT(),
      mid = fcSheetMid;
    fcSheetClose();
    const u = msgMe(),
      to = fcStaff(T, u).find((x) => x.id === b.dataset.fcAssign);
    if (!T || !to) return void toast("That person cannot take a task from this chat");
    // down the chain it is theirs at once; to the same rank or upward it is offered (tkGivesAtOnce, the one rule)
    return void msgMakeTask(T.key, mid, { toUid: to.id, offer: !("function" == typeof tkGivesAtOnce && tkGivesAtOnce(u, to)) });
  }
  if ((b = t.closest("[data-fc-fwho]"))) return e.preventDefault(), (fcFollowWho = b.dataset.fcFwho), (fcSheetStep = "follow"), void fcSheetDraw();
  if ((b = t.closest("[data-fc-fwhonext]"))) {
    e.preventDefault();
    const n = String((document.getElementById("fc-fwhoname") || {}).value || "").replace(/\s+/g, " ").trim();
    if (!n) return toast("Pick who it is with, or type a name"), void document.getElementById("fc-fwhoname")?.focus();
    return (fcFollowWho = n.slice(0, 60)), (fcSheetStep = "follow"), void fcSheetDraw();
  }
  if ((b = t.closest("[data-fc-follow]"))) {
    e.preventDefault();
    const T = fcT(),
      mid = fcSheetMid,
      who = fcFollowWho;
    fcSheetClose();
    return void (T && msgMakeTask(T.key, mid, { due: b.dataset.fcFollow, follow: !0, followWith: who }));
  }
  if ((b = t.closest("[data-fc-remindx]"))) {
    e.preventDefault();
    const T = fcT(),
      mid = fcSheetMid;
    fcSheetClose();
    return void (T && fcRemindRemove(T.key, mid));
  }
  if ((b = t.closest("[data-fc-remind]"))) {
    e.preventDefault();
    const T = fcT(),
      mid = fcSheetMid;
    fcSheetClose();
    return void (T && fcRemind(T.key, mid, b.dataset.fcRemind));
  }
  if ((b = t.closest("[data-fc-evp]"))) return e.preventDefault(), b.classList.toggle("on"), void b.setAttribute("aria-pressed", String(b.classList.contains("on")));
  if ((b = t.closest("[data-fc-evsave]"))) return e.preventDefault(), void fcEventSave();
  if ((b = t.closest("[data-fc-evcancel]"))) return e.preventDefault(), void fcEventCancel(b.dataset.fcEvcancel);
  if ((b = t.closest("[data-fc-evopen]"))) return e.preventDefault(), void fcEventOpen(b.dataset.fcEvopen);
  if ((b = t.closest("[data-fc-mute]"))) return e.preventDefault(), void fcMuteToggle();
  if ((b = t.closest("[data-fc-notes]"))) return e.preventDefault(), void fcNotesOpen(b.dataset.fcNotes, "");
  if ((b = t.closest("[data-fc-noteopen]"))) return e.preventDefault(), void fcNotesOpen(...b.dataset.fcNoteopen.split("|"));
  if ((b = t.closest("[data-fc-made]"))) return e.preventDefault(), void fcMadeOpen(...b.dataset.fcMade.split("|"));
  if ((b = t.closest("[data-fc-rfisend]"))) return e.preventDefault(), void fcRfiSend(b.dataset.fcRfisend);
  // Current Plans opens the project page's Documents (src/fieldproject.js) when it is in the build
  if ((b = t.closest("[data-fc-plans]"))) return e.preventDefault(), fcAtJob(fcT() || {}), void ("function" == typeof fpOpen ? fpOpen(b.dataset.fcPlans, "docs") : faOpenView("plans", "Current Plans"));
  if ((b = t.closest("[data-fc-files]"))) return e.preventDefault(), fcAtJob(fcT() || {}), void faOpenView("files", "Job Files");
  if ((b = t.closest("[data-fc-crew]"))) return e.preventDefault(), void msgTeamEdit(b.dataset.fcCrew);
});
document.addEventListener("change", (e) => {
  const f = e.target;
  if (!f || !f.matches || !f.value) return;
  const follow = f.matches("#fc-sheet [data-fc-followpick]"),
    remind = f.matches("#fc-sheet [data-fc-remindpick]");
  if (!follow && !remind) return;
  const T = fcT(),
    mid = fcSheetMid,
    v = f.value,
    who = fcFollowWho;
  if (v < today()) return void toast("Pick a day from today on");
  fcSheetClose();
  T && (follow ? msgMakeTask(T.key, mid, { due: v, follow: !0, followWith: who }) : fcRemind(T.key, mid, v));
});
document.addEventListener("input", (e) => {
  if (!e.target || "fc-text" !== e.target.id) return;
  fcGrow(e.target), fcAtDraw();
});
document.addEventListener("keydown", (e) => {
  if (!e.target || "fc-text" !== e.target.id) return;
  if ("Enter" === e.key && !e.shiftKey && !e.isComposing) return e.preventDefault(), void fcSend();
  "Escape" === e.key && fcAtClose();
});
// the long press: half a second, the finger did not move; the lift that follows does not reach the sheet
{
  let timer = 0,
    at = null,
    held = !1;
  const off = () => (clearTimeout(timer), (timer = 0));
  document.addEventListener(
    "touchstart",
    (e) => {
      const line = e.target && e.target.closest && e.target.closest("#fc-list .cm[data-mid]");
      held = !1;
      if (!line || e.target.closest("button, a, audio, input, textarea")) return;
      const t = e.touches[0];
      at = [t.clientX, t.clientY];
      off();
      timer = setTimeout(() => {
        timer = 0;
        held = !0;
        fcHeldAt = Date.now(); // wall clock: a press timer (the release of a long press is not a tap on the sheet)
        fcSheetOpen(line.dataset.mid);
        try {
          navigator.vibrate && navigator.vibrate(10);
        } catch (x) {}
      }, 500);
    },
    { passive: !0 },
  );
  document.addEventListener("touchmove", (e) => at && timer && Math.hypot(e.touches[0].clientX - at[0], e.touches[0].clientY - at[1]) > 8 && off(), { passive: !0 });
  document.addEventListener(
    "touchend",
    (e) => {
      off();
      // the press opened the sheet: the lift is not a tap (no click reaches the backdrop)
      held && e.cancelable && e.preventDefault();
      held = !1;
    },
    { passive: !1 },
  );
  document.addEventListener("touchcancel", off, { passive: !0 });
  document.addEventListener("contextmenu", (e) => {
    const line = e.target && e.target.closest && e.target.closest("#fc-list .cm[data-mid]");
    if (!line) return;
    e.preventDefault();
    document.getElementById("fc-sheet") || ((fcHeldAt = Date.now()), fcSheetOpen(line.dataset.mid)); // wall clock: a press timer
  });
}
// the signal comes back (or goes): the lines say so by themselves
["online", "offline"].forEach((ev) =>
  window.addEventListener(ev, () =>
    setTimeout(() => {
      try {
        fcOnScreen() && ((fcLastHtml = ""), render());
      } catch (e) {}
    }, 300),
  ),
);
// on the hosted copy a line waits for the sync too: look again while one is waiting
setInterval(() => {
  try {
    fcOnScreen() && fcWaitGet().length && !fcHeld() && ((fcLastHtml = ""), render());
  } catch (e) {}
}, 5e3);

// ---- the look: the frame's colors only ---------------------------------------------------------------------------------
const FC_CSS = `
body.fa-on.fa-chat #fa-bar{display:none}
body.fa-on.fa-chat #fa-page{bottom:var(--msg-kb,0px);background:var(--fa-ground)}
body.fa-on.fa-chat #fa-page > section{background:var(--fa-ground)}
#fc-chat{display:flex;flex-direction:column;height:100%;min-height:0!important}
.fc-head{flex:1;min-width:0;min-height:44px;border:0;background:none;text-align:left;padding:0;display:flex;flex-direction:column;justify-content:center;gap:2px;color:var(--fa-ink);font:inherit;cursor:pointer}
.fc-hn{font-size:16px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--fa-ink)}
.fc-hk{font-weight:700}
.fc-hs{font-size:12px;font-weight:500;color:var(--fa-active);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fc-list{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden;padding:12px 8px 8px 12px;display:flex;flex-direction:column;gap:8px;-webkit-overflow-scrolling:touch}
.fc-list .cm{display:flex;align-items:center;gap:4px;max-width:100%;padding:0;background:transparent;border-radius:0;align-self:stretch;font-size:15px;position:relative;-webkit-touch-callout:none;user-select:none;-webkit-user-select:none}
.fc-list .cm.me{flex-direction:row-reverse;justify-content:flex-start}
.fc-list .cm.sys{justify-content:center}
.fc-list .msg-col{display:flex;flex-direction:column;gap:4px;min-width:0;max-width:300px;align-items:flex-start}
.fc-list .cm.me .msg-col{align-items:flex-end;max-width:290px}
.fc-list .msg-av,.fc-list .msg-tools,.fc-list .msg-tick,.fc-list .msg-rxpick{display:none!important}
.fc-list .msg-bub::before,.fc-list .msg-bub::after{display:none!important}
.fc-list .msg-bub{background:var(--fa-card);color:var(--fa-ink);border:0;border-radius:4px 16px 16px 16px;padding:9px 12px;box-shadow:none;display:flex;flex-direction:column;gap:4px;line-height:1.35;max-width:100%;overflow-wrap:anywhere}
.fc-list .cm.me .msg-bub{background:var(--fa-tint);color:var(--fa-ink);border-radius:16px 4px 16px 16px}
.fc-list .msg-bub .who b{font-size:12px;font-weight:700;color:var(--fa-active)}
.fc-list .msg-tx{font-size:15px}
.fc-list .msg-time{font-size:11px;color:var(--fa-ink3);display:block;text-align:left;margin:0}
.fc-list .cm.me .msg-time{color:var(--fa-active);font-weight:600;text-align:right}
.fc-list .msg-at,.fc-list .cm.me .msg-at{color:var(--fa-active);text-decoration:none;font-weight:700}
.fc-list .msg-card{background:var(--fa-card);border:1px solid var(--fa-rule);color:var(--fa-ink);border-radius:10px;min-height:44px}
.fc-list .msg-card .muted,.fc-list .msg-card .small{color:var(--fa-ink2)}
.fc-list .cm.me .msg-quote{background:var(--fa-card);border-left-color:var(--fa-active)}
.fc-list .cm.me .msg-quote span,.fc-list .cm.me .msg-bub .st,.fc-list .cm.me .msg-bub .st a{color:var(--fa-ink2)}
.fc-list .msg-quote{border-left:3px solid var(--fa-active);background:var(--fa-ground);color:var(--fa-ink);border-radius:6px;padding:4px 8px;display:flex;flex-direction:column;text-align:left;font:inherit;font-size:13px}
.fc-list .msg-mk{min-height:32px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-active);border-radius:16px;font-size:12px;font-weight:600;padding:0 10px;display:inline-flex;align-items:center;gap:4px}
.fc-list .msg-day{align-self:center;font-size:12px;color:var(--fa-ink3);padding:4px 0}
.fc-list .msg-day span{background:var(--fa-ground)}
.fc-st{font-weight:600;color:var(--fa-active)}
.fc-st.wait{color:var(--fa-warn)}
.fc-more{width:44px;height:44px;flex:none;border:0;background:none;color:var(--fa-ink3);border-radius:22px;display:flex;align-items:center;justify-content:center;padding:0;cursor:pointer}
.fc-more:active{background:var(--fa-tint)}
.fc-empty{margin:auto 8px;padding:24px 12px;display:flex;flex-direction:column;gap:4px;text-align:center;color:var(--fa-ink2);font-size:14px}
.fc-empty b{color:var(--fa-ink);font-size:15px}
.fc-compose{display:flex;align-items:flex-end;gap:8px;padding:8px 10px 12px;background:var(--fa-card);border-top:1px solid var(--fa-rule);flex:none}
.fc-plus{width:44px;height:44px;flex:none;border-radius:22px;border:0;background:var(--fa-tint);color:var(--fa-ink);display:flex;align-items:center;justify-content:center;padding:0;cursor:pointer}
.fc-box{flex:1;min-width:0;display:flex}
#fc-text{flex:1;min-width:0;min-height:44px;max-height:140px;box-sizing:border-box;border-radius:22px;border:1px solid var(--fa-rule);background:var(--fa-card);color:var(--fa-ink);padding:11px 16px;font:inherit;font-size:16px;line-height:20px;resize:none;outline:none}
#fc-text:focus{border-color:var(--fa-ink3)}
.fc-send{width:48px;height:48px;flex:none;border-radius:24px;border:0;background:var(--fa-primary);color:var(--fa-on-primary);display:flex;align-items:center;justify-content:center;padding:0;cursor:pointer}
.fc-ro{padding:12px 16px;background:var(--fa-card);border-top:1px solid var(--fa-rule);font-size:14px;color:var(--fa-ink2)}
.fc-reply{display:flex;align-items:center;gap:8px;padding:6px 8px 6px 14px;background:var(--fa-card);border-top:1px solid var(--fa-rule);flex:none}
.fc-reply[hidden],.fc-at[hidden]{display:none}
.fc-rq{flex:1;min-width:0;display:flex;flex-direction:column;border-left:3px solid var(--fa-active);padding-left:8px;font-size:13px;color:var(--fa-ink2)}
.fc-rq b{color:var(--fa-ink);font-size:13px}
.fc-rq span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fc-at{background:var(--fa-card);border-top:1px solid var(--fa-rule);border-radius:16px 16px 0 0;padding:10px 14px 4px;flex:none;max-height:46vh;overflow-y:auto}
.fc-at-h{font-size:13px;font-weight:700;color:var(--fa-ink2);padding-bottom:6px}
.fc-at-r{width:100%;min-height:52px;border:0;border-top:1px solid var(--fa-rule);background:none;display:flex;align-items:center;gap:12px;padding:0;text-align:left;color:var(--fa-ink);font:inherit;cursor:pointer}
.fc-at-n{flex:1;min-width:0;font-size:16px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fc-at-s,.fc-sbs{font-weight:400;color:var(--fa-ink3);font-size:13px}
.fc-av{width:36px;height:36px;flex:none;border-radius:18px;background:var(--fa-tint);color:var(--fa-active);font-size:14px;font-weight:700;display:flex;align-items:center;justify-content:center}
.fc-av.ev{color:var(--fa-ink)}
.fc-av.dim{color:var(--fa-ink2)}
#fc-sheet{position:fixed;inset:0;z-index:62}
.fc-sheet{gap:12px}
.fc-sq{display:flex;flex-direction:column;gap:2px;font-size:14px;color:var(--fa-ink2);background:var(--fa-ground);border-radius:12px;padding:8px 12px}
.fc-sq b{font-size:12px;color:var(--fa-ink)}
.fc-sq span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.fc-sh-t{font-size:17px;font-weight:700;color:var(--fa-ink)}
.fc-sh-l{display:flex;flex-direction:column}
.fc-sb{width:100%;min-height:48px;border:0;border-bottom:1px solid var(--fa-rule);background:none;color:var(--fa-ink);font:inherit;font-size:16px;text-align:left;display:flex;align-items:center;gap:14px;padding:0 4px;cursor:pointer;box-sizing:border-box}
.fc-sb:active{background:var(--fa-tint)}
.fc-sbi{display:flex;color:var(--fa-ink2);flex:none}
.fc-sbt{flex:1;min-width:0}
.fc-sbv{margin-left:auto;font-size:14px;color:var(--fa-ink3);flex:none}
.fc-sb-x{justify-content:center;border-bottom:0;color:var(--fa-ink2)}
.fc-create{flex-wrap:wrap;padding:10px 4px 12px;cursor:default}
.fc-create .fc-sbt{flex:1 1 auto}
.fc-chips{display:flex;flex-wrap:wrap;gap:8px;width:100%;padding-left:36px}
.fc-chip{min-height:44px;padding:0 14px;border:1px solid var(--fa-rule);border-radius:22px;background:var(--fa-card);color:var(--fa-active);font:inherit;font-size:13px;font-weight:600;cursor:pointer}
.fc-date input{min-height:40px;border:1px solid var(--fa-rule);border-radius:10px;background:var(--fa-card);color:var(--fa-ink);font:inherit;padding:0 8px}
#fc-read,#fc-info{padding:16px;display:flex;flex-direction:column;gap:16px;background:var(--fa-ground)}
.fc-rb{align-self:flex-start;max-width:290px;background:var(--fa-card);border-radius:4px 16px 16px 16px;padding:9px 12px;display:flex;flex-direction:column;gap:4px;font-size:15px;line-height:1.35;color:var(--fa-ink);overflow-wrap:anywhere}
.fc-rb.me{align-self:flex-end;background:var(--fa-tint);border-radius:16px 4px 16px 16px}
.fc-rbs{font-size:11px;color:var(--fa-active);font-weight:600;text-align:right}
.fc-card{background:var(--fa-card);border-radius:14px;padding:4px 16px}
.fc-ch{font-size:13px;font-weight:600;color:var(--fa-ink2);padding:12px 0 6px}
.fc-ch.ok{color:var(--fa-ok)}
.fc-ch.bad{color:var(--fa-bad)}
.fc-rr{display:flex;align-items:center;gap:12px;min-height:52px;border-bottom:1px solid var(--fa-rule)}
.fc-rr:last-child{border-bottom:0}
.fc-rn{flex:1;min-width:0;font-size:16px;color:var(--fa-ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fc-rt{font-size:14px;color:var(--fa-ink2);flex:none}
.fc-none{font-size:14px;color:var(--fa-ink3);padding:4px 0 14px}
.fc-wide{width:100%}
.fc-sh-s{font-size:14px;color:var(--fa-ink2);margin-top:-6px}
.fc-who input{flex:1;min-width:0;max-width:60%;margin-left:auto}
.fc-ev{display:flex;flex-direction:column;gap:10px}
.fc-f{display:flex;flex-direction:column;gap:4px;min-width:0;flex:1}
.fc-fl{font-size:12px;font-weight:600;color:var(--fa-ink2)}
.fc-f input{min-height:44px;width:100%;box-sizing:border-box;border:1px solid var(--fa-rule);border-radius:10px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;padding:0 10px}
.fc-f2{display:flex;gap:10px}
.fc-evp{display:flex;flex-wrap:wrap;gap:8px}
.fc-chip.on{background:var(--fa-active);border-color:var(--fa-active);color:var(--fa-on-primary)}
.fc-evr{display:flex;gap:12px;align-items:baseline;border-bottom:1px solid var(--fa-rule);padding:8px 0}
.fc-evr .fc-fl{width:64px;flex:none}
.fc-evv{font-size:16px;color:var(--fa-ink);min-width:0;overflow-wrap:anywhere}
.fc-evg{font-size:13px;color:var(--fa-ink2)}
.fc-list .msg-mk.off{color:var(--fa-ink3);text-decoration:line-through}
.fc-primary{min-height:48px;border-radius:12px;border:0;background:var(--fa-primary);color:var(--fa-on-primary);font:inherit;font-size:16px;font-weight:600;cursor:pointer}
.fc-nudged{font-size:14px;color:var(--fa-ink2);text-align:center}
.fc-ih{display:flex;flex-direction:column;gap:2px;padding:0 4px}
.fc-ih b{font-size:18px;color:var(--fa-ink)}
.fc-ih span{font-size:13px;color:var(--fa-ink3)}
.fc-irs{padding:0 8px}
.fc-ir{width:100%;min-height:52px;border:0;border-bottom:1px solid var(--fa-rule);background:none;color:var(--fa-ink);font:inherit;font-size:16px;display:flex;align-items:center;gap:12px;text-align:left;padding:0 8px;cursor:pointer}
.fc-ir:last-child{border-bottom:0}
.fc-ir svg{color:var(--fa-ink2);flex:none}
.fc-irt{flex:1}
.fc-irn{font-size:14px;color:var(--fa-ink2);flex:none}
.fc-mute{display:inline-flex;align-items:center;color:var(--fa-ink3);flex:none;margin:0 6px 0 4px}
.fc-notes{max-height:52vh;overflow-y:auto;gap:8px}
.fc-note{display:flex;flex-direction:column;gap:4px;border:1px solid var(--fa-rule);border-radius:12px;background:var(--fa-card);padding:10px 12px;min-width:0;overflow-wrap:anywhere;font-size:15px;color:var(--fa-ink)}
.fc-note.on{border-color:var(--fa-active)}
.fc-note-h{display:flex;gap:8px;align-items:baseline;justify-content:space-between;font-size:13px;color:var(--fa-ink2)}
.fc-note-h b{color:var(--fa-ink);font-size:14px}
.fc-note-p{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:var(--fa-ink2)}
.fc-note-by{font-size:12px;color:var(--fa-ink3)}
.fc-f textarea,.fc-f select{min-height:44px;width:100%;box-sizing:border-box;border:1px solid var(--fa-rule);border-radius:10px;background:var(--fa-card);color:var(--fa-ink);font:inherit;font-size:16px;padding:8px 10px}
.fc-evr .fc-fl.w{width:92px}
`;
function fcCss() {
  if (document.getElementById("fc-css")) return;
  const s = document.createElement("style");
  (s.id = "fc-css"), (s.textContent = FC_CSS), document.head.appendChild(s);
}
/*<</fieldchat.js>>*/
