// ASLIRATE background service worker (Manifest V3).
// - Sends the section text it is given to the user's own ASLIRATE backend
//   (POST {backendUrl}/api/check). The API key lives only in that backend.
// - Adds the right-click "Check with AsliRate" item for selected text.
// - Answers the popup's "is the server running?" question (GET /api/health).
// Page text is passed straight through: never stored, never logged.
"use strict";

const DEFAULTS = { backendUrl: "http://127.0.0.1:5000", lang: "" };
const TIMEOUT_MS = 90000;
const MENU_ID = "aslirate-check-selection";

function getSettings() {
  return new Promise((resolve) => chrome.storage.sync.get(DEFAULTS, (s) => resolve(s || DEFAULTS)));
}

function post(path, payload) {
  return request(path, payload, TIMEOUT_MS);
}

async function request(path, payload, timeoutMs) {
  const { backendUrl } = await getSettings();
  const url = String(backendUrl || DEFAULTS.backendUrl).replace(/\/+$/, "");
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url + path, {
      method: payload ? "POST" : "GET",
      headers: payload ? { "Content-Type": "application/json" } : {},
      body: payload ? JSON.stringify(payload) : undefined,
      signal: ctrl.signal,
      credentials: "omit",
      cache: "no-store",
    });
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    return { ok: res.ok, status: res.status, data, url };
  } catch (e) {
    return { ok: false, network: true, url };
  } finally {
    clearTimeout(timer);
  }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg && msg.type === "aslirate-health" && !sender.tab) {   // from the toolbar popup
    request("/api/health", null, 4000).then(sendResponse);
    return true;
  }
  if (!msg || !sender.tab) return;
  if (msg.type === "aslirate-check") {
    post("/api/check", { text: String(msg.text || "").slice(0, 6000) }).then(sendResponse);
    return true; // async response
  }
  if (msg.type === "aslirate-page" && Array.isArray(msg.sections)) {
    const sections = msg.sections.slice(0, 20).map((s) => String(s).slice(0, 6000));
    const price = String(msg.price || "").slice(0, 100);
    post("/api/page", { sections, price }).then(sendResponse);
    return true;
  }
});

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: MENU_ID, title: "Check with AsliRate", contexts: ["selection"] });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== MENU_ID || !tab || tab.id == null) return;
  chrome.tabs.sendMessage(tab.id, { type: "aslirate-check-selection", text: info.selectionText || "" })
    .catch(() => { /* no content script on this page (e.g. browser pages, PDFs): nothing to do */ });
});
