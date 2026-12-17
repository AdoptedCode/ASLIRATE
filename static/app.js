// ASLIRATE front end. Shows only pre-written strings sent by the server plus numbers.
// All user text is inserted with textContent (never innerHTML).
(function () {
  "use strict";

  const state = { ui: null, examples: [], lang: "en", last: null, embedder: null };
  const $ = (sel) => document.querySelector(sel);
  const FIELDS = ["loan_type", "principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type", "gst_pct", "cash_price"];

  function t(key) {
    return (state.ui && state.ui[state.lang] && state.ui[state.lang][key]) || "";
  }

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") node.className = v; else node.setAttribute(k, v);
    }
    for (const c of children) {
      if (c == null) continue;
      node.append(typeof c === "string" ? document.createTextNode(c) : c);
    }
    return node;
  }

  function applyLabels() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((n) => { n.placeholder = t(n.dataset.i18nPlaceholder); });
    document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
    renderExamples();
    if (state.last) renderResult(state.last);
  }

  function renderExamples() {
    const box = $("#example-buttons");
    box.replaceChildren();
    state.examples.forEach((ex) => {
      const b = el("button", { type: "button", class: "chip" }, ex.title[state.lang] || ex.title.en);
      b.addEventListener("click", () => loadExample(ex));
      box.append(b);
    });
  }

  function loadExample(ex) {
    $("#text").value = ex.text || "";
    FIELDS.forEach((f) => {
      if (f === "gst_pct") return;
      const v = ex[f];
      $("#" + f).value = v == null ? "" : String(v);
    });
    submit();
  }

  function showError(messageByLang) {
    const box = $("#error");
    box.textContent = (messageByLang && (messageByLang[state.lang] || messageByLang.en)) || t("error_input");
    box.hidden = false;
  }

  async function submit(ev) {
    if (ev) ev.preventDefault();
    const body = { text: $("#text").value };
    FIELDS.forEach((f) => { body[f] = $("#" + f).value; });
    const btn = $("#check-btn");
    btn.disabled = true;
    btn.textContent = t("loading");
    $("#error").hidden = true;
    try {
      const res = await fetch("/api/check", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      const data = await res.json();
      setStub(data.embedder);
      if (!res.ok) { showError(data.message); $("#result").hidden = true; state.last = null; return; }
      state.last = data;
      renderResult(data);
    } catch (e) {
      showError(null);
    } finally {
      btn.disabled = false;
      btn.textContent = t("check_button");
    }
  }

  function setStub(info) {
    if (!info) return;
    state.embedder = info;
    $("#stub-banner").hidden = !info.is_stub;
  }

  function fill(tbody, rows) {
    tbody.replaceChildren(...rows);
  }

  function renderResult(data) {
    const r = data.text[state.lang];
    const report = data.report;
    $("#result").hidden = false;

    const v = $("#verdict");
    v.className = "card verdict " + r.verdict;
    $("#verdict-label").textContent = r.verdict_label;
    $("#headline").textContent = r.headline;
    const ce = $("#cost-error");
    ce.hidden = !r.cost_error;
    ce.textContent = r.cost_error || "";

    $("#loan-type-line").textContent = r.loan_type.line;
    $("#checklist-title").textContent = r.loan_type.checklist_title;

    const traps = $("#traps");
    if (r.traps.length) {
      traps.replaceChildren(...r.traps.map((x) => el("li", { class: "medium" },
        el("strong", null, x.title), el("span", null, x.detail),
        x.evidence ? el("div", { class: "small" }, "“" + x.evidence + "”") : null,
        el("div", { class: "ask" }, el("b", null, t("ask_label") + ": "), x.ask))));
    } else {
      traps.replaceChildren(el("li", null, t("no_traps")));
    }

    $("#cost-grid").replaceChildren(...r.cost_rows.map((row) =>
      el("div", null, el("dt", null, row.label), el("dd", null, row.value))));

    // flags
    const flags = $("#flags");
    if (r.flags.length) {
      flags.replaceChildren(...r.flags.map((f) => el("li", { class: f.severity },
        el("strong", null, f.title), el("span", null, f.detail),
        el("div", { class: "ask" }, el("b", null, t("ask_label") + ": "), f.ask))));
    } else {
      flags.replaceChildren(el("li", null, t("no_flags")));
    }

    // fees
    fill($("#fees-table tbody"), r.fees.map((f) => el("tr", null,
      el("td", null, f.name, f.clause ? el("div", { class: "small" }, f.clause) : null),
      el("td", { class: "numcell" }, f.amount),
      el("td", { class: "numcell" }, f.gst, f.gst_note ? el("div", { class: "small" }, f.gst_note) : null),
      el("td", { class: "numcell" }, f.total),
      el("td", null, f.in_quoted_rate),
      el("td", null, f.in_apr))));
    $("#fees-table").hidden = !r.fees.length;
    $("#no-fees").hidden = !!r.fees.length;
    $("#contingent-wrap").hidden = !r.contingent.length;
    $("#contingent").replaceChildren(...r.contingent.map((c) => el("li", null, c.name + ": " + c.clause)));

    // missing / found
    $("#missing").replaceChildren(...r.missing.map((m) => el("li", null,
      el("strong", null, m.label), el("div", { class: "ask" }, el("b", null, t("ask_label") + ": "), m.ask))));
    $("#found").replaceChildren(...r.found.map((f) => el("li", null, f.label + (f.clause ? " — " + f.clause : ""))));

    // clauses
    fill($("#clauses-table tbody"), r.clauses.map((c) => el("tr", null,
      el("td", null, c.text), el("td", null, c.category), el("td", { class: "numcell" }, c.score),
      el("td", { class: "small" }, c.nearest))));

    // schedule
    const rupee = (x) => "₹" + Number(x).toLocaleString("en-IN");
    $("#schedule-card").hidden = !report.schedule.length;
    fill($("#schedule-table tbody"), report.schedule.map((s) => el("tr", null,
      el("td", null, String(s.no)), el("td", null, rupee(s.outstanding)), el("td", null, rupee(s.principal)),
      el("td", null, rupee(s.interest)), el("td", null, rupee(s.instalment)))));
  }

  async function copyCard() {
    if (!state.last) return;
    const text = state.last.text[state.lang].share_text;
    try {
      await navigator.clipboard.writeText(text);
      const b = $("#copy-btn");
      b.textContent = t("copied");
      setTimeout(() => { b.textContent = t("copy_card"); }, 1500);
    } catch (e) { /* clipboard blocked: ignore */ }
  }

  async function init() {
    const saved = localStorage.getItem("aslirate_lang");
    if (saved === "en" || saved === "hi" || saved === "mr") state.lang = saved;
    const res = await fetch("/api/ui");
    const data = await res.json();
    state.ui = data.ui;
    state.examples = data.examples || [];
    setStub(data.embedder);
    applyLabels();
    document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => {
      state.lang = b.dataset.lang;
      localStorage.setItem("aslirate_lang", state.lang);
      applyLabels();
    }));
    $("#offer-form").addEventListener("submit", submit);
    $("#copy-btn").addEventListener("click", copyCard);
  }

  init();
})();
