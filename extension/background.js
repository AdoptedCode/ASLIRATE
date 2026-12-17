// ASLIRATE background service worker (Manifest V3).
// - Sends the section text it is given to the user's own ASLIRATE backend
//   (POST {backendUrl}/api/check). The API key lives only in that backend.
// - Adds the right-click "Check with TrueRate" item for selected text.
// Page text is passed straight through: never stored, never logged.
"use strict";

const DEFAULTS = { backendUrl: "http://127.0.0.1:5000", lang: "" };
const TIMEOUT_MS = 90000;
const MENU_ID = "aslirate-check-selection";

function getSettings() {
  return new Promise((resolve) => chrome.storage.sync.get(DEFAULTS, (s) => resolve(s || DEFAULTS)));
}

async function checkText(text) {
  const { backendUrl } = await getSettings();
  const url = String(backendUrl || DEFAULTS.backendUrl).replace(/\/+$/, "");
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(url + "/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: String(text).slice(0, 6000) }),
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
  if (!msg || msg.type !== "aslirate-check" || !sender.tab) return;
  checkText(msg.text || "").then(sendResponse);
  return true; // async response
});

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: MENU_ID, title: "Check with TrueRate", contexts: ["selection"] });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== MENU_ID || !tab || tab.id == null) return;
  chrome.tabs.sendMessage(tab.id, { type: "aslirate-check-selection", text: info.selectionText || "" })
    .catch(() => { /* no content script on this page (e.g. browser pages, PDFs): nothing to do */ });
});
