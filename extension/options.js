"use strict";
const DEFAULTS = { backendUrl: "http://127.0.0.1:5000", lang: "" };
const LOCAL = /^http:\/\/(127\.0\.0\.1|localhost):5000$/;

function $(id) { return document.getElementById(id); }

chrome.storage.sync.get(DEFAULTS, (s) => {
  $("backendUrl").value = s.backendUrl;
  $("lang").value = s.lang;
});

$("save").addEventListener("click", async () => {
  let url = $("backendUrl").value.trim().replace(/\/+$/, "") || DEFAULTS.backendUrl;
  let origin;
  try {
    origin = new URL(url).origin;
  } catch (e) {
    $("status").textContent = "Please enter a full address such as http://127.0.0.1:5000";
    return;
  }
  if (!LOCAL.test(origin)) {
    // Ask Chrome for permission to reach a server other than the local default.
    const granted = await chrome.permissions.request({ origins: [origin + "/*"] });
    if (!granted) {
      $("status").textContent = "Permission to reach " + origin + " was not granted.";
      return;
    }
  }
  chrome.storage.sync.set({ backendUrl: origin, lang: $("lang").value }, () => {
    $("status").textContent = "Saved.";
  });
});
