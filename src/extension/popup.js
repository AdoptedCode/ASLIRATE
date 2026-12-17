"use strict";
// Toolbar popup: "Check this page".
// 1. Asks the background worker whether the AsliRate server is running (no page text).
// 2. Asks the content script in the active tab to check the page. If the tab was open
//    before the extension was installed or reloaded, the script is not there yet: it is
//    added to this one tab now (activeTab + scripting, only after this click).
const status = document.getElementById("status");
const btn = document.getElementById("scan");
const FILES = ["i18n.js", "detect.js", "content.js"];

function say(text, isError) {
  status.textContent = text;
  status.classList.toggle("err", !!isError);
}

async function serverUp() {
  try {
    const res = await chrome.runtime.sendMessage({ type: "aslirate-health" });
    return res || { ok: false, network: true };
  } catch (e) {
    return { ok: false, network: true };
  }
}

async function askTab(tabId) {
  try {
    return await chrome.tabs.sendMessage(tabId, { type: "aslirate-scan" });
  } catch (e) {
    return null;  // no content script in this tab yet
  }
}

btn.addEventListener("click", async () => {
  btn.disabled = true;
  say("");
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || tab.id == null || !/^https?:/.test(tab.url || "")) {
      say("This page cannot be read. Open a normal web page (http or https).", true);
      return;
    }
    const health = await serverUp();
    if (!health.ok) {
      say("The AsliRate server is not running at " + (health.url || "http://127.0.0.1:5000") +
          ". Start it with: python app.py (or change the address in Settings).", true);
      return;
    }
    let res = await askTab(tab.id);
    if (!res) {
      try {
        await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: FILES });
      } catch (e) {
        say("Chrome does not allow extensions to read this page.", true);
        return;
      }
      res = await askTab(tab.id);
    }
    if (!res) {
      say("Could not start the check. Reload the page and try again.", true);
    } else if (res.blocked) {
      say("AsliRate does nothing on login, account or payment pages.", true);
    } else {
      say("Checking… the result opens on the page.");
      setTimeout(() => window.close(), 1200);
    }
  } finally {
    btn.disabled = false;
  }
});
