"use strict";
// Toolbar popup: asks the content script in the active tab to check the page.
const status = document.getElementById("status");
const btn = document.getElementById("scan");

btn.addEventListener("click", async () => {
  btn.disabled = true;
  status.textContent = "";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || tab.id == null || !/^https?:/.test(tab.url || "")) {
      status.textContent = "This page cannot be read (only normal web pages).";
      return;
    }
    const res = await chrome.tabs.sendMessage(tab.id, { type: "aslirate-scan" });
    if (res && res.blocked) {
      status.textContent = "Not on login, account or payment pages.";
    } else {
      status.textContent = "Checking… the result opens on the page.";
      setTimeout(() => window.close(), 900);
    }
  } catch (e) {
    // no content script yet: the tab was open before the extension was installed
    status.textContent = "Reload the page, then try again.";
  } finally {
    btn.disabled = false;
  }
});
