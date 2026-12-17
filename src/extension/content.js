// ASLIRATE content script.
// 1. Watches the page (MutationObserver, debounced) for loan / EMI wording.
// 2. Shows a small prompt. Nothing is read or sent until the user clicks "Check".
// 3. On click: takes the visible text of that one section, masks identifiers,
//    asks the background worker to send it to the user's own ASLIRATE backend,
//    and shows the result panel. Page text is never stored or logged.
// Does nothing on login / account / payment pages (detect.js: looksSensitive).
(function () {
  "use strict";
  if (window.top !== window) return;               // top frame only
  // Run once per page. A copy left over from before the extension was reloaded is dead
  // (its chrome.runtime is gone), so a fresh copy may then take over.
  const alive = () => { try { return !!(chrome.runtime && chrome.runtime.id); } catch (e) { return false; } };
  if (window.__aslirateAlive && window.__aslirateAlive()) return;
  window.__aslirateAlive = alive;

  const D = window.ASLIRATE_DETECT;
  const I18N = window.ASLIRATE_I18N;
  const SCAN_DEBOUNCE_MS = 800;
  const MAX_SCANS = 30;

  let lang = "en";
  let backendUrl = "";
  let dismissed = false;
  let scans = 0;
  let host = null;          // shadow host element
  let shadow = null;
  let section = null;       // the element offered for checking
  let lastData = null;      // last response, kept in memory only while the panel is open

  const t = (k) => (I18N[lang] || I18N.en)[k] || I18N.en[k] || "";

  function settings() {
    return new Promise((resolve) => {
      try {
        chrome.storage.sync.get({ lang: "", backendUrl: "http://127.0.0.1:5000" }, (s) => resolve(s || {}));
      } catch (e) {
        resolve({});
      }
    });
  }

  function detectLang() {
    const n = (navigator.language || "en").slice(0, 2);
    return n === "hi" || n === "mr" ? n : "en";
  }

  // ---------------------------------------------------------------- UI shell
  const CSS = `
    :host { all: initial; }
    .box { position: fixed; right: 16px; bottom: 16px; z-index: 2147483647; max-width: 380px;
      font: 14px/1.45 system-ui, "Segoe UI", "Noto Sans", "Noto Sans Devanagari", "Nirmala UI", sans-serif;
      color: #17202a; background: #fff; border: 1px solid #d8dde3; border-radius: 12px;
      box-shadow: 0 8px 28px rgba(0,0,0,.18); padding: 12px 14px; }
    .panel { max-height: 70vh; overflow: auto; width: 360px; }
    .row { display: flex; gap: 8px; align-items: center; justify-content: space-between; }
    .brand { font-weight: 800; letter-spacing: .04em; color: #0f5c4d; }
    button { font: inherit; border-radius: 8px; padding: 6px 12px; cursor: pointer; border: 1px solid #d8dde3; background: #fff; }
    button.primary { background: #0f5c4d; color: #fff; border-color: #0f5c4d; font-weight: 600; }
    .muted { color: #5b6672; font-size: 12px; }
    .stub { color: #8a5a00; background: #fff6dc; padding: 4px 8px; border-radius: 6px; margin: 8px 0; font-size: 12px; }
    .pill { display: inline-block; border-radius: 999px; padding: 2px 10px; font-weight: 700; font-size: 12px; }
    .red { background: #fde8e6; color: #b42318; } .amber { background: #fff3d6; color: #9a5b00; } .green { background: #e3f4e8; color: #1d6b3a; }
    h2 { font-size: 17px; margin: 8px 0; }
    h3 { font-size: 13px; margin: 12px 0 4px; color: #5b6672; text-transform: uppercase; letter-spacing: .03em; }
    ul { margin: 0; padding-left: 18px; } li { margin: 4px 0; }
    .ask { color: #0f5c4d; font-size: 12px; }
    .err { color: #b42318; font-weight: 600; }
    details { margin: 10px 0; } summary { cursor: pointer; font-size: 12px; }
    pre.read { white-space: pre-wrap; font: 12px/1.4 system-ui, sans-serif; background: #f4f6f8; border-radius: 8px; padding: 8px; max-height: 180px; overflow: auto; }
    select { font: inherit; border-radius: 6px; border: 1px solid #d8dde3; padding: 2px 4px; }
  `;

  function mount() {
    if (host && !host.isConnected) document.documentElement.append(host);  // page removed it
    if (host) return;
    host = document.createElement("aslirate-panel");
    shadow = host.attachShadow({ mode: "closed" });
    const style = document.createElement("style");
    style.textContent = CSS;
    shadow.append(style);
    document.documentElement.append(host);
  }

  function unmount() {
    if (host) host.remove();
    host = shadow = null;
    lastData = null;
  }

  function el(tag, cls, ...kids) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    for (const k of kids) if (k != null) n.append(typeof k === "string" ? document.createTextNode(k) : k);
    return n;
  }

  function setBox(box) {
    mount();
    const old = shadow.querySelector(".box");
    if (old) old.remove();
    shadow.append(box);
  }

  function langSelect() {
    const s = el("select");
    for (const [v, label] of [["en", "EN"], ["hi", "हिन्दी"], ["mr", "मराठी"]]) {
      const o = el("option", null, label);
      o.value = v;
      if (v === lang) o.selected = true;
      s.append(o);
    }
    s.addEventListener("change", () => {
      lang = s.value;
      if (lastData) showResult(lastData); else if (!dismissed && section) showPrompt();
    });
    return s;
  }

  // ---------------------------------------------------------------- prompt
  function showPrompt() {
    const check = el("button", "primary", t("check"));
    const later = el("button", null, t("dismiss"));
    check.addEventListener("click", () => runPageCheck(() => {
      // the page may have re-drawn the box since the prompt appeared
      if (!section || !section.isConnected) section = D.findOfferSections(document.body, 1)[0] || null;
      return section ? [section] : [];
    }));
    later.addEventListener("click", () => { dismissed = true; unmount(); });
    setBox(el("div", "box",
      el("div", "row", el("span", "brand", "AsliRate"), langSelect()),
      el("p", null, t("prompt")),
      el("div", "row", check, later),
      el("p", "muted", t("privacy"))));
  }

  // ---------------------------------------------------------------- check + result
  async function runCheck(getText) {
    const text = (getText() || "").trim();
    if (!text) {
      showMessage(t("nothing"));
      return;
    }
    await send({ type: "aslirate-check", text });
  }

  // Blocks go to the server, where Param 2 (plus fixed rules) picks the one that reads
  // like an offer. The product price under the page title goes too, because shopping
  // sites show the price and the EMI plans in different places.
  async function runPageCheck(getBlocks, withHidden) {
    let sections = getBlocks()
      .map((s) => D.extractVisibleText(s)).filter((x) => x.trim().length > 20);
    if (withHidden) {   // "Check this page": collapsed EMI plans count too
      const room = Math.max(4, 20 - sections.length);
      sections = sections.slice(0, 20 - Math.min(room, 6)).concat(D.findHiddenOfferSections(document.body, Math.min(room, 6)));
    }
    if (!sections.length) {
      showMessage(t("nothing"));
      return;
    }
    await send({ type: "aslirate-page", sections, price: D.findPagePrice(document) });
  }

  async function send(message) {
    showMessage(t("checking"));
    let res;
    try {
      res = await chrome.runtime.sendMessage(message);
    } catch (e) {
      res = { ok: false, network: true };
    }
    if (!res || !res.ok) {
      if (res && res.data && res.data.message) showMessage(res.data.message[lang] || res.data.message.en, true);
      else showMessage(t("server_error").replace("{url}", (res && res.url) || backendUrl), true);
      return;
    }
    showResult(res.data);
  }

  function closeButton() {
    const b = el("button", null, t("close"));
    b.addEventListener("click", () => { dismissed = true; unmount(); });
    return b;
  }

  function showMessage(msg, isError) {
    setBox(el("div", "box panel",
      el("div", "row", el("span", "brand", "AsliRate"), closeButton()),
      el("p", isError ? "err" : null, msg)));
  }

  function showResult(data) {
    lastData = data;
    const r = data.text[lang] || data.text.en;
    const box = el("div", "box panel",
      el("div", "row", el("span", "brand", "AsliRate"), el("span", null, langSelect(), " ", closeButton())));
    if (data.embedder && data.embedder.is_stub) {
      box.append(el("div", "stub", t("test_mode")));
    }
    box.append(el("div", null, el("span", "pill " + r.verdict, r.verdict_label), " ", el("span", "muted", r.based_on_text)));
    box.append(el("h2", null, r.headline));
    if (r.cost_error) box.append(el("p", "err", r.cost_error));
    if (r.page_hint) box.append(el("p", "ask", r.page_hint));
    if (data.page && data.page.price_line) box.append(el("p", "muted", t("price_used") + " " + data.page.price_line.replace(/^[^:]*:\s*/, "")));
    if (r.loan_type) box.append(el("p", "muted", r.loan_type.line));

    box.append(el("h3", null, t("flags")));
    const fl = el("ul");
    for (const f of r.flags.filter((x) => x.severity !== "info")) {
      fl.append(el("li", null, el("strong", null, f.title), el("div", "ask", t("ask") + ": " + f.ask)));
    }
    box.append(r.flags.some((x) => x.severity !== "info") ? fl : el("p", "muted", t("none")));

    box.append(el("h3", null, t("patterns")));
    if (r.traps.length) {
      const tl = el("ul");
      for (const x of r.traps) tl.append(el("li", null, x.title));
      box.append(tl);
    } else {
      box.append(el("p", "muted", t("none")));
    }

    box.append(el("h3", null, t("missing") + " (" + r.missing.length + ")"));
    const ml = el("ul");
    for (const m of r.missing) ml.append(el("li", null, m.label));
    box.append(r.missing.length ? ml : el("p", "muted", t("none")));

    if (r.partners && r.partners.offers && r.partners.offers.length) {
      box.append(el("h3", null, r.partners.title));
      const pl = el("ul");
      for (const o of r.partners.offers) {
        if (!/^https:\/\//.test(o.url)) continue;
        const a = el("a", null, o.lender + (o.product ? " · " + o.product : ""));
        a.href = o.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        pl.append(el("li", null, a, el("div", "muted", o.apr_line)));
      }
      box.append(pl, el("p", "muted", r.partners.disclosure));
    }
    if (data.page && data.page.checked_text) {
      const det = el("details", null, el("summary", "muted", t("read_text")), el("pre", "read", data.page.checked_text));
      box.append(det);
    }
    box.append(el("p", "muted", r.disclaimer));
    box.append(el("p", "muted", t("limits")));
    setBox(box);
  }

  // ---------------------------------------------------------------- scanning
  let timer = null;
  function scheduleScan() {
    if (dismissed || host || scans >= MAX_SCANS) return;
    clearTimeout(timer);
    timer = setTimeout(scan, SCAN_DEBOUNCE_MS);
  }

  function scan() {
    scans++;
    if (!alive()) { stop(); unmount(); return; }
    if (dismissed || host) return;
    if (D.looksSensitive(document, location)) { stop(); unmount(); return; }
    const sections = D.findOfferSections(document.body, 1);
    if (sections.length) {
      section = sections[0];
      showPrompt();
    }
  }

  let observer = null;
  function stop() {
    if (observer) observer.disconnect();
    observer = null;
    clearTimeout(timer);
  }

  // Toolbar popup: "Check this page".
  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || msg.type !== "aslirate-scan") return;
    if (D.looksSensitive(document, location)) { sendResponse({ blocked: true }); return; }
    dismissed = true;
    stop();
    runPageCheck(() => D.findCandidateSections(document.body, 20), true);
    sendResponse({ started: true });
  });

  // Right-click "Check with AsliRate" on selected text (fallback).
  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || msg.type !== "aslirate-check-selection") return;
    if (D.looksSensitive(document, location)) { sendResponse({ blocked: true }); return; }
    const sel = D.maskIdentifiers(String(msg.text || "")).slice(0, D.MAX_SEND);
    dismissed = true;      // no further prompts on this page
    stop();
    runCheck(() => sel);
    sendResponse({ started: true });
  });

  settings().then((s) => {
    lang = s.lang || detectLang();
    backendUrl = s.backendUrl || "http://127.0.0.1:5000";
    if (D.looksSensitive(document, location)) return;
    scan();
    observer = new MutationObserver(scheduleScan);  // late-loading EMI boxes
    observer.observe(document.documentElement, { childList: true, subtree: true });
    setTimeout(stop, 60000);  // stop watching after a minute
  });
})();
