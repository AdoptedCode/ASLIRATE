// AsliRate home page: language, tilt on the product preview, scroll reveals.
// All text is pre-written (server /api/ui) and set with textContent.
(function () {
  "use strict";
  const REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let ui = null;
  let lang = "en";

  function moveThumb(seg) {
    const thumb = seg && seg.querySelector(".seg-thumb");
    const on = seg && seg.querySelector('button[aria-pressed="true"]');
    if (!thumb || !on) return;
    thumb.style.left = "4px";
    thumb.style.width = on.offsetWidth + "px";
    thumb.style.transform = "translateX(" + (on.offsetLeft - 4) + "px)";
  }

  function apply() {
    const t = (k) => (ui && ui[lang] && ui[lang][k]) || "";
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
    document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
    requestAnimationFrame(() => document.querySelectorAll(".seg").forEach(moveThumb));
  }

  // Product preview tilts toward the pointer.
  function tilt() {
    const stage = document.querySelector(".hstage");
    const device = document.getElementById("device");
    if (!stage || !device || REDUCED) return;
    stage.addEventListener("pointermove", (e) => {
      const r = stage.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      device.style.transform = `rotateY(${-14 + x * 12}deg) rotateX(${8 - y * 10}deg) rotateZ(-2deg)`;
    });
    stage.addEventListener("pointerleave", () => { device.style.transform = ""; });
  }

  function reveals() {
    const items = document.querySelectorAll(".reveal-on-scroll");
    document.querySelectorAll(".steps li, .feats .feat").forEach((n, i) => n.style.setProperty("--d", (i % 3) * 0.08 + "s"));
    if (REDUCED || !("IntersectionObserver" in window)) { items.forEach((n) => n.classList.add("in")); return; }
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }), { threshold: 0.15 });
    items.forEach((n) => io.observe(n));
  }

  async function init() {
    try { const s = localStorage.getItem("aslirate_lang"); if (s === "hi" || s === "mr") lang = s; } catch (e) { /* ignore */ }
    document.querySelectorAll(".dv-bars i").forEach((b, i) => b.style.setProperty("--d", i * 0.05 + "s"));
    tilt();
    reveals();
    try {
      const res = await fetch("/api/ui");
      ui = (await res.json()).ui;
    } catch (e) { return; }
    apply();
    document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => {
      lang = b.dataset.lang;
      try { localStorage.setItem("aslirate_lang", lang); } catch (e) { /* ignore */ }
      apply();
    }));
    window.addEventListener("resize", () => document.querySelectorAll(".seg").forEach(moveThumb));
  }

  init();
})();
