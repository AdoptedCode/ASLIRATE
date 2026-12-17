// ASLIRATE extension: page detection and text extraction. Pure DOM logic, no network.
//
// Privacy rules enforced here:
// - looksSensitive(): login, sign-up, account, OTP, banking or payment pages -> do nothing.
// - extractVisibleText(): only visible text nodes; never input/textarea/select/option
//   values, contenteditable areas, buttons, scripts or hidden text (except findHiddenOfferSections,
//   used only by "Check this page": collapsed parts with EMI wording and an amount).
// - maskIdentifiers(): long digit runs (account, card, phone numbers), e-mail
//   addresses and UPI-style IDs are replaced before anything leaves the page.
// Nothing here stores or logs page text.
(function (root) {
  "use strict";

  // Loan / EMI wording (English, Hindi, Marathi). STRONG must be present, plus MONEY.
  const STRONG = new RegExp([
    "\\bno[\\s-]*cost\\s*emi\\b", "\\bemis?\\b",
    // shopping shorthand: "₹20,535/m", "₹20,535 x 3m", "₹4,917 per month"
    "\\d\\s*/\\s*m(?:o|onth)?\\b", "[x×]\\s*\\d{1,3}\\s*m(?:onths?)?\\b", "per\\s*month", "equated monthly", "processing\\s+fee",
    "interest\\s+rate", "rate\\s+of\\s+interest", "loan\\s+amount", "\\bapr\\b", "\\btenure\\b",
    "ईएमआई", "ईएमआय", "प्रक्रिया\\s*शुल्क", "प्रोसेसिंग\\s*(?:शुल्क|फीस)", "ब्याज\\s*दर",
    "व्याजदर", "व्याज\\s*दर", "किस्त", "हप्ता", "ऋण\\s*राशि", "कर्ज\\s*रक्कम",
  ].join("|"), "i");
  const MONEY = /₹|\brs\.?\s*\d|\binr\b|\bper\s*month\b|\/\s*month|\/\s*mo\b|\d\s*%|प्रति\s*माह|दरमहा|रुपये|रुपए|महीने|महिने/i;

  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "TEXTAREA", "INPUT", "SELECT",
    "OPTION", "BUTTON", "IFRAME", "CANVAS", "SVG", "IMG", "VIDEO", "AUDIO", "OBJECT", "EMBED"]);

  const SENSITIVE_URL = /(log[\s_-]?in|sign[\s_-]?in|sign[\s_-]?up|register|auth|oauth|sso|account|my-?profile|password|passcode|otp|verify|kyc|net-?banking|ibanking|wallet|checkout\/pay|payment|billing)/i;
  const SENSITIVE_TITLE = /(log\s?in|sign\s?in|sign\s?up|my account|password|otp|net\s?banking|लॉग\s*इन|पासवर्ड|खाता)/i;

  const MIN_SECTION = 40;
  const MAX_SECTION = 4000;
  const MAX_SEND = 6000;

  function looksSensitive(doc, loc) {
    doc = doc || document;
    loc = loc || doc.location;
    if (doc.querySelector('input[type="password"], input[autocomplete="current-password"], input[autocomplete="one-time-code"], input[autocomplete^="cc-"]')) {
      return true;
    }
    const path = ((loc && loc.pathname) || "") + " " + ((loc && loc.hostname) || "");
    if (SENSITIVE_URL.test(path)) return true;
    if (SENSITIVE_TITLE.test(doc.title || "")) return true;
    return false;
  }

  function isSkipped(el) {
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      if (SKIP_TAGS.has(n.tagName)) return true;
      if (n.isContentEditable) return true;
      if (n.getAttribute && (n.getAttribute("aria-hidden") === "true" || n.hidden)) return true;
    }
    return false;
  }

  function isVisible(el) {
    if (!el || !el.isConnected) return false;
    if (typeof el.checkVisibility === "function") {
      return el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
    }
    const st = (el.ownerDocument.defaultView || window).getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden" || st.opacity === "0") return false;
    return el.getClientRects().length > 0;
  }

  function* textNodes(rootEl) {
    const doc = rootEl.ownerDocument || document;
    const walker = doc.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        const p = node.parentElement;
        if (!p || isSkipped(p) || !isVisible(p)) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    let n;
    while ((n = walker.nextNode())) yield n;
  }

  function isBlock(el) {
    const d = (el.ownerDocument.defaultView || window).getComputedStyle(el).display;
    return !(d === "inline" || d === "inline-block" || d === "contents");
  }

  // Visible text of one section, with line breaks at block boundaries.
  function extractVisibleText(el) {
    const parts = [];
    let lastBlock = null;
    for (const node of textNodes(el)) {
      let block = node.parentElement;
      while (block && block !== el && !isBlock(block)) block = block.parentElement;
      if (lastBlock !== null && block !== lastBlock) parts.push("\n");
      else if (parts.length) parts.push(" ");
      parts.push(node.nodeValue.replace(/\s+/g, " ").trim());
      lastBlock = block;
    }
    const text = parts.join("").replace(/[ \t]+\n/g, "\n").replace(/\n{2,}/g, "\n").trim();
    return maskIdentifiers(dropCounters(text)).slice(0, MAX_SEND);
  }

  // Animated price counters render every digit 0-9 as its own line ("0\n1\n2\n…").
  // Runs of six or more one-character lines are dropped.
  function dropCounters(text) {
    const out = [];
    let run = [];
    for (const line of text.split("\n")) {
      if (line.trim().length <= 1) { run.push(line); continue; }
      if (run.length < 6) out.push(...run);
      run = [];
      out.push(line);
    }
    if (run.length < 6) out.push(...run);
    return out.filter((l) => l.trim()).join("\n");
  }

  // The product price shown under the page title (shopping pages), e.g. "₹59,900".
  // Struck-out prices (MRP) are skipped. Returns "" when none is found.
  const PRICE_ONLY = /^(?:₹|rs\.?|inr)\s?\d[\d,]*(?:\.\d{1,2})?$/i;
  function struck(el) {
    for (let n = el, i = 0; n && n.nodeType === 1 && i < 4; n = n.parentElement, i++) {
      if (n.tagName === "DEL" || n.tagName === "S" || n.tagName === "STRIKE") return true;
      const deco = (n.ownerDocument.defaultView || window).getComputedStyle(n).textDecorationLine || "";
      if (deco.includes("line-through")) return true;
    }
    return false;
  }
  function findPagePrice(doc) {
    doc = doc || document;
    const h1 = Array.from(doc.querySelectorAll("h1")).find((h) => isVisible(h));
    if (!h1) return "";
    let seen = 0;
    for (const node of textNodes(doc.body)) {
      if (!(h1.compareDocumentPosition(node) & Node.DOCUMENT_POSITION_FOLLOWING) || h1.contains(node)) continue;
      if (++seen > 300) break;
      const p = node.parentElement;
      for (const cand of [node.nodeValue, p.textContent, p.parentElement && p.parentElement.textContent]) {
        const v = String(cand || "").replace(/\s+/g, "");
        if (v.length <= 16 && PRICE_ONLY.test(v)) {
          if (struck(p)) break;
          return v;
        }
      }
    }
    return "";
  }

  function maskIdentifiers(text) {
    return text
      .replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)*/g, "[id removed]")               // e-mail / UPI ID
      .replace(/(?:\d[ -]?){9,}\d/g, "[number removed]")                       // account / card / phone
      .replace(/\b[A-Z]{4}0[A-Z0-9]{6}\b/g, "[code removed]");                  // IFSC-like codes
  }

  // Visible text of an element for detection only (not sent anywhere).
  // Form-field values and hidden text are excluded, as in extractVisibleText.
  function plainText(el) {
    const raw = el.innerText || "";
    if (raw.length > MAX_SECTION * 2) return raw;          // too big anyway; skip the walk
    let out = "";
    for (const n of textNodes(el)) out += n.nodeValue + " ";
    return out;
  }

  // Smallest visible blocks that contain loan wording AND a money/rate marker.
  function findOfferSections(rootEl, limit) {
    rootEl = rootEl || document.body;
    limit = limit || 5;
    const found = [];
    for (const node of textNodes(rootEl)) {
      if (!STRONG.test(node.nodeValue)) continue;
      let el = node.parentElement;
      while (el && el !== rootEl && plainText(el).length < MIN_SECTION) el = el.parentElement;
      let tries = 0;
      while (el && el !== rootEl && !MONEY.test(plainText(el)) && tries < 4) {
        el = el.parentElement;
        tries++;
      }
      if (!el || el === rootEl || el === rootEl.ownerDocument.documentElement) continue;  // never the whole page
      if (!MONEY.test(plainText(el))) continue;
      const len = plainText(el).length;
      if (len > MAX_SECTION) continue;
      if (found.some((f) => f === el || f.contains(el))) continue;
      for (let i = found.length - 1; i >= 0; i--) if (el.contains(found[i])) found.splice(i, 1);
      found.push(el);
      if (found.length >= limit) break;
    }
    return found;
  }

  // For "Check this page": loan-worded blocks first, then other visible blocks with an
  // amount or a rate, so the server (Param 2) can pick the one that reads like an offer.
  function findCandidateSections(rootEl, limit) {
    rootEl = rootEl || document.body;
    limit = limit || 20;
    const out = findOfferSections(rootEl, limit);
    if (out.length >= limit) return out;
    for (const node of textNodes(rootEl)) {
      if (!MONEY.test(node.nodeValue)) continue;
      let el = node.parentElement;
      while (el && el !== rootEl && plainText(el).length < MIN_SECTION * 2) el = el.parentElement;
      if (!el || el === rootEl || el === rootEl.ownerDocument.documentElement) continue;
      if (plainText(el).length > MAX_SECTION) continue;
      if (out.some((f) => f === el || f.contains(el) || el.contains(f))) continue;
      out.push(el);
      if (out.length >= limit) break;
    }
    return out;
  }

  // For "Check this page": parts of the page that are in the document but not shown
  // (collapsed EMI tables, "View all plans" sheets that loaded hidden). Only the
  // topmost hidden element of each part, with EMI wording and an amount. Form fields,
  // scripts and editable areas are still skipped. Line breaks at block tags.
  const BLOCK_TAGS = new Set(["P", "DIV", "LI", "TR", "TD", "TH", "TABLE", "SECTION", "ARTICLE", "UL", "OL",
    "H1", "H2", "H3", "H4", "H5", "H6", "BR", "DT", "DD", "HEADER", "FOOTER"]);
  function hiddenText(el) {
    const out = [];
    (function walk(n) {
      for (let c = n.firstChild; c; c = c.nextSibling) {
        if (c.nodeType === 3) { out.push(c.nodeValue); continue; }
        if (c.nodeType !== 1 || SKIP_TAGS.has(c.tagName) || c.isContentEditable) continue;
        const block = BLOCK_TAGS.has(c.tagName);
        if (block) out.push("\n");
        walk(c);
        if (block) out.push("\n");
      }
    })(el);
    const text = out.join("").replace(/[ \t\u00a0]+/g, " ").replace(/ *\n */g, "\n").replace(/\n{2,}/g, "\n").trim();
    return maskIdentifiers(dropCounters(text)).slice(0, MAX_SEND);
  }
  function findHiddenOfferSections(rootEl, limit) {
    rootEl = rootEl || document.body;
    limit = limit || 6;
    const out = [];
    for (const el of rootEl.querySelectorAll("div, section, table, ul, ol, aside, span")) {
      if (out.length >= limit) break;
      const raw = el.textContent || "";
      if (raw.length < MIN_SECTION || raw.length > MAX_SECTION * 2) continue;
      if (!STRONG.test(raw) || !MONEY.test(raw)) continue;
      if (isSkipped(el) && !(el.hidden || el.getAttribute("aria-hidden") === "true")) continue;
      if (el.closest("input, textarea, select, [contenteditable]")) continue;
      if (isVisible(el)) continue;
      const parent = el.parentElement;
      if (parent && !isVisible(parent) && parent !== rootEl) continue;   // not the topmost hidden one
      if (out.some((f) => f.contains(el))) continue;
      out.push(el);
    }
    return out.map(hiddenText).filter((t) => t.length >= MIN_SECTION);
  }

  root.ASLIRATE_DETECT = { looksSensitive, findOfferSections, findCandidateSections, extractVisibleText, maskIdentifiers,
    findPagePrice, dropCounters, findHiddenOfferSections, hiddenText,
    STRONG, MONEY, MAX_SEND };
})(typeof window !== "undefined" ? window : globalThis);
