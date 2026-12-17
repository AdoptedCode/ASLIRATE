// TEST ONLY. Stand-in for the chrome.* APIs so the real extension/content.js can run
// in an ordinary page served by tests/run_dev_server.py. Records what would be sent.
(function () {
  "use strict";
  window.__T = { sent: [], onMessage: null };
  // The real panel uses a closed shadow root; open it here so tests can inspect it.
  const orig = Element.prototype.attachShadow;
  Element.prototype.attachShadow = function (opts) { return orig.call(this, Object.assign({}, opts, { mode: "open" })); };

  const fake = {
    storage: { sync: { get: (defaults, cb) => cb(Object.assign({}, defaults, { lang: "en" })) } },
    runtime: {
      sendMessage: async (msg) => {
        window.__T.sent.push(msg.text);
        const r = await fetch("/api/check", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: msg.text }) });
        return { ok: r.ok, status: r.status, data: await r.json() };
      },
      onMessage: { addListener: (f) => { window.__T.onMessage = f; } },
    },
  };
  Object.defineProperty(window, "chrome", { value: fake, configurable: true, writable: true });

  window.__T.panel = () => {
    const host = document.querySelector("aslirate-panel");
    return host && host.shadowRoot ? host.shadowRoot.querySelector(".box") : null;
  };
})();
