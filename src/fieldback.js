/* ---------------------------------------------------------------------------------------------------------------------
   The phone's own Back inside the field app (Alan, 12-30: "every page on the app that I open, I can either swipe back
   out of that page ... and the whole app is set for a web app").

   What was wrong. The field app kept its own list of where the person had been (faHist) and every page had its own
   Back button, but none of it was known to the phone. The edge swipe on an iPhone and the Back gesture on Android step
   through the browser's history, and the field app put nothing there: a swipe on any page left the app (or, installed
   on the home screen, did nothing), and on a platform page it was worse, because the platform's own history
   (rxPushHistory) put the old page back and the frame read that as a step forward.

   What this does. One rule for every page, sheet and menu: the phone's Back presses the same control the person would
   tap, the Back or Close of whatever is on top. Nothing here knows a page's inside; it asks the screen.
     - a step forward made by a tap adds one history entry (one per tap: Android skips an entry added without a tap);
     - the phone's Back takes one entry off and presses the top Back or Close once;
     - the app's own Back button takes one entry off as well, so the two never drift apart;
     - on the first screen with nothing open, no entry of ours is left, so a swipe there leaves the app as on any site.
   The entries carry their own count (history.state.fb), so there is no second counter to fall out of step.
   No new store, list, queue or menu. Suite: tests/field_back_walk.py.
--------------------------------------------------------------------------------------------------------------------- */
const FB_PAGES = "#ff-first, #ft-page, #fg-page, #frq-page, #fco-page, #fdoc-page, #fdl-page, #fmeet-page, #fcam-page";
const FB_BACKSEL = '[aria-label="Back"], [aria-label="Close"], [aria-label="Atrás"], [aria-label="Cerrar"], [data-fa-back], [data-fa-close], [data-ft-scrimx], [data-fc-sheetx], [data-fp-sheetx]';
const FB_CLOSE = /^(back|close|cancel|done|go back|atr[aá]s|cerrar|cancelar|listo|volver)\b/i;
let fbBusy = !1,
  fbSkip = 0,
  fbSkipT = 0,
  fbSig = "",
  fbTapAt = 0,
  fbTapBack = !1;
const fbVis = (el) => !!el && el.getClientRects().length > 0;
const fbIsOn = () => {
  try {
    return "function" == typeof faOn && faOn();
  } catch (e) {
    return !1;
  }
};
const fbAt = () => {
  try {
    return (history.state && history.state.fb) | 0;
  } catch (e) {
    return 0;
  }
};
// the full-screen pages that are open, the one on top last
function fbPages() {
  return [...document.querySelectorAll(FB_PAGES)]
    .filter(fbVis)
    .map((el, i) => ({ el, z: +getComputedStyle(el).zIndex || 0, i }))
    .sort((a, b) => a.z - b.z || a.i - b.i)
    .map((x) => x.el);
}
// anything else drawn over the frame (a platform dialog, a drawer, a sheet): the fixed layer at the middle of the screen
function fbLayer() {
  let top = null;
  try {
    for (let n = document.elementFromPoint(innerWidth / 2, innerHeight / 2); n && n !== document.body; n = n.parentElement) "fixed" === getComputedStyle(n).position && (top = n);
  } catch (e) {}
  return top && !top.matches("#fa-top, #fa-page, #fa-bar, #fa-menu, #fa-sheet, " + FB_PAGES) && !top.closest("#fa-page, .main") ? top : null;
}
function fbCloser(root) {
  return [...root.querySelectorAll("button, a, [role=button]")].find((b) => fbVis(b) && (FB_CLOSE.test(b.getAttribute("aria-label") || "") || FB_CLOSE.test((b.innerText || "").trim()) || b.matches("[data-close], .x, .close"))) || null;
}
// what the phone's Back presses now: a function, or null when there is nothing to go back to
function fbTarget() {
  // a platform dialog or sheet over everything (a hosted page opened it; it can sit over a field page as well)
  if (document.getElementById("mbm") && "function" == typeof mbCloseModal) return () => mbCloseModal();
  let el;
  if (fbVis((el = document.querySelector("#pal.on"))) && "function" == typeof closePal) return () => closePal();
  // a full-screen field page: its own sheet first, then its own Back (which steps inside the page before it closes)
  const P = fbPages().pop();
  if (P) {
    const x = [...P.querySelectorAll("[data-ft-scrimx]")].find(fbVis) || [...P.querySelectorAll('[aria-label="Back"], [aria-label="Atrás"], [data-ff-back]')].find(fbVis);
    return x ? () => x.click() : null; // the first page of the first-day walkthrough has no way back, by design
  }
  // the frame's own menu and sheets
  try {
    if (faMenuOn || faSheetOn) return () => ((faMenuOn = !1), (faSheetOn = !1), faDraw());
  } catch (e) {}
  if (document.getElementById("fc-sheet") && "function" == typeof fcSheetClose) return () => (fcSheetClose(), faDraw());
  if (document.getElementById("fp-sheet") && "function" == typeof fpSheetClose) return () => (fpSheetClose(), faDraw());
  try {
    if ("function" == typeof p2SheetOpen && p2SheetOpen()) return () => p2CloseSheets(!0);
  } catch (e) {}
  const L = fbLayer(),
    c = L && fbCloser(L);
  if (c) return () => c.click();
  // the frame: the page before, or Chats
  try {
    if (faHist.length > 0 || "home" !== faScr) return () => faBack();
  } catch (e) {}
  return null;
}
// the screen the person is on, as far as Back is concerned (a new one after a tap is a step forward)
function fbSigNow() {
  const g = (f) => {
    try {
      return f();
    } catch (e) {
      return "";
    }
  };
  return [
    fbPages()
      .map((el) => el.id + "~" + ((el.querySelector(".ft-tt, [data-ff-page]") || {}).innerText || "").trim().slice(0, 40) + "~" + (el.querySelector(".ft-scrim") ? "s" : ""))
      .join(","),
    g(() => [fgAt, fgSheet]),
    g(() => [frqAt, frqSheet]),
    g(() => [fcoAt, fcoSheet]),
    g(() => fdocSheet),
    g(() => [fdlAt, fdlNew, fdlSheet]),
    g(() => [fmeetAt, fmeetSheet]),
    g(() => fcamSheet),
    g(() => [ftKey, ftSheet, ftEdit]),
    g(() => faScr),
    g(() => faHist.length),
    g(() => ("host" === faScr ? view : "")),
    g(() => ("chat" === faScr ? fcKey + "/" + fcSub : "")),
    g(() => ("project" === faScr ? fpPid + "/" + fpSub + "/" + fpFolder : "")),
    g(() => faMenuOn + "/" + faSheetOn),
    document.getElementById("fc-sheet") ? "fc" : "",
    document.getElementById("fp-sheet") ? "fp" : "",
    document.getElementById("mbm") ? "mbm" : "",
    document.querySelector("#pal.on") ? "pal" : "",
  ].join("|");
}
function fbPush(n) {
  try {
    history.pushState({ fb: n }, "");
  } catch (e) {}
}
function fbGo(n) {
  try {
    fbSkip++, history.go(n), fbWait();
  } catch (e) {
    fbSkip = Math.max(0, fbSkip - 1);
  }
}
// A step of ours that the phone never answers (there was nothing left to go back to) must not hold the frame for good,
// so the wait ends after a second and a half. The wait is counted by timers, started once the phone is free to answer,
// never by the clock inside a draw: a draw that took longer than the wait (a slow phone, a big job) used to read as
// "no answer", a second step went out before the first had landed, and the two together left the app (12-30).
function fbWait() {
  clearTimeout(fbSkipT);
  fbSkipT = setTimeout(() => {
    fbSkipT = setTimeout(() => {
      if (fbSkip > 0) {
        fbSkip = 0;
        try {
          fbSync("draw");
        } catch (e) {}
      }
    }, 1500);
  }, 0);
}
// keep the phone's history in step with the screen; `kind` is "draw", "tap" or "pop"
function fbSync(kind) {
  if (fbBusy) return;
  // a step of ours is still on its way: the phone answers it first, then this runs again
  if (fbSkip > 0) return;
  const at = fbAt();
  if (!fbIsOn()) {
    // the full platform keeps its own history; nothing of ours stays under it
    fbSig = "";
    return void (at > 0 && fbGo(-at));
  }
  // the entry the field app started on carries the platform's page: Back onto it would redraw that page under the frame
  try {
    history.state && history.state.rx && history.replaceState({ fb: 0 }, "");
  } catch (e) {}
  const can = !!fbTarget(),
    sig = fbSigNow(),
    changed = sig !== fbSig,
    recent = fbTapAt > 0 && performance.now() - fbTapAt < 1500;
  fbSig = sig;
  if (!can) return void (at > 0 && fbGo(-at)); // the first screen, nothing open: a swipe leaves the app, as on any site
  if ("pop" === kind) return void (0 === at && fbPush(1)); // more to go back to than entries left: one is put back
  if (changed && recent && fbTapBack) return void (at > 1 && fbGo(-1)); // the app's own Back or Close took a step off
  (0 === at || (changed && recent)) && fbPush(at + 1);
}
// the platform's own history stays out of the field app: the frame decides where Back goes
if ("function" == typeof rxPushHistory) {
  const base = rxPushHistory;
  rxPushHistory = function () {
    if (fbIsOn()) return;
    return base.apply(this, arguments);
  };
}
{
  const base = render;
  render = function () {
    const r = base.apply(this, arguments);
    try {
      fbSync("draw");
    } catch (e) {}
    return r;
  };
}
// the phone's Back: before the platform's own listener, which is told nothing while the field app is on
window.addEventListener(
  "popstate",
  (e) => {
    if (!fbIsOn()) return;
    e.stopImmediatePropagation();
    if (fbSkip > 0) {
      fbSkip--, fbSkip || clearTimeout(fbSkipT);
      return void setTimeout(() => {
        try {
          fbSync("draw");
        } catch (x) {}
      }, 0);
    }
    const t = fbTarget();
    if (t) {
      fbBusy = !0;
      try {
        t();
      } catch (x) {
        console.warn("field back", x);
      } finally {
        fbBusy = !1;
      }
    }
    fbTapAt = 0;
    try {
      fbSync("pop");
    } catch (x) {}
  },
  !0,
);
// every tap: was it a Back or Close, and what is on the screen after it
document.addEventListener(
  "click",
  (e) => {
    if (fbBusy || !fbIsOn()) return;
    const t = e.target && e.target.closest ? e.target : null;
    (fbTapAt = performance.now()), (fbTapBack = !!(t && t.closest(FB_BACKSEL)));
    const run = () => {
      try {
        fbSync("tap");
      } catch (x) {}
    };
    setTimeout(run, 0), setTimeout(run, 400);
  },
  !0,
);
// a page that opens or closes without a draw of the platform (its own draw, an answer from the camera or a file)
try {
  new MutationObserver(() => {
    try {
      fbSync("draw");
    } catch (e) {}
  }).observe(document.body, { childList: !0 });
} catch (e) {}
