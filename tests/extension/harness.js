// TEST ONLY. Stand-in for the chrome.* APIs so the real extension/content.js can run
// in an ordinary page served by tests/run_dev_server.py. Records what would be sent.
(function () {
  "use strict";
  window.__T = { sent: [], listeners: [], onMessage: null };
  // The real panel uses a closed shadow root; open it here so tests can inspect it.
  const orig = Element.prototype.attachShadow;
  Element.prototype.attachShadow = function (opts) { return orig.call(this, Object.assign({}, opts, { mode: "open" })); };

  const fake = {
    storage: { sync: { get: (defaults, cb) => cb(Object.assign({}, defaults, { lang: "en" })) } },
    runtime: {
      id: "harness-test",
      sendMessage: async (msg) => {
        const page = msg.type === "aslirate-page";
        window.__T.sent.push(page ? msg.sections : msg.text);
        if (page) window.__T.price = msg.price;
        const r = await fetch(page ? "/api/page" : "/api/check", { method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(page ? { sections: msg.sections, price: msg.price } : { text: msg.text }) });
        return { ok: r.ok, status: r.status, data: await r.json() };
      },
      onMessage: { addListener: (f) => { window.__T.listeners.push(f); window.__T.onMessage = f; } },
    },
  };
  Object.defineProperty(window, "chrome", { value: fake, configurable: true, writable: true });

  // deliver a message to every listener, like chrome.tabs.sendMessage from the popup
  window.__T.deliver = (msg) => new Promise((resolve) => {
    let answered = false;
    for (const f of window.__T.listeners) f(msg, {}, (r) => { if (!answered) { answered = true; resolve(r); } });
    setTimeout(() => resolve(undefined), 200);
  });
  window.__T.panel = () => {
    const host = document.querySelector("aslirate-panel");
    return host && host.shadowRoot ? host.shadowRoot.querySelector(".box") : null;
  };
})();
