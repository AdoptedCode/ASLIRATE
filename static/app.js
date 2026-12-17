// ASLIRATE front end. Shows only pre-written strings sent by the server plus numbers.
// All user text is inserted with textContent (never innerHTML).
(function () {
  "use strict";

  const state = { ui: null, examples: [], compareExamples: [], lang: "en", last: null, lastCompare: null,
                  embedder: null, mode: "check" };
  const $ = (sel) => document.querySelector(sel);
  const FIELDS = ["loan_type", "lender_name", "principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type", "gst_pct", "cash_price"];
  const CMP_FIELDS = [["principal", "amount_label"], ["tenure_months", "tenure_label"], ["emi", "emi_label"],
                      ["quoted_rate_pct", "rate_label"]];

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
    renderCompareExamples();
    if (state.last) renderResult(state.last);
    if (state.lastCompare) renderCompare(state.lastCompare);
  }

  function setMode(mode) {
    state.mode = mode;
    $("#check-mode").hidden = mode !== "check";
    $("#compare-mode").hidden = mode !== "compare";
    document.querySelectorAll(".modes button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
  }

  function buildCompareForm() {
    document.querySelectorAll("#compare-form fieldset").forEach((fs) => {
      const side = fs.dataset.side;
      const ta = el("textarea", { id: side + "_text", rows: "6", "data-i18n-placeholder": "offer_placeholder" });
      fs.append(el("label", { class: "field" }, el("span", { "data-i18n": "offer_label" }), ta));
      const grid = el("div", { class: "grid" });
      CMP_FIELDS.forEach(([f, label]) => grid.append(el("label", { class: "field" },
        el("span", { "data-i18n": label }), el("input", { id: side + "_" + f, inputmode: "decimal", autocomplete: "off" }))));
      const sel = el("select", { id: side + "_rate_type" },
        el("option", { value: "", "data-i18n": "rate_type_unknown" }),
        el("option", { value: "flat", "data-i18n": "rate_type_flat" }),
        el("option", { value: "reducing", "data-i18n": "rate_type_reducing" }));
      grid.append(el("label", { class: "field" }, el("span", { "data-i18n": "rate_type_label" }), sel));
      fs.append(grid);
    });
  }

  function renderCompareExamples() {
    const box = $("#compare-example-buttons");
    box.replaceChildren();
    state.compareExamples.forEach((ex) => {
      const b = el("button", { type: "button", class: "chip" }, ex.title[state.lang] || ex.title.en);
      b.addEventListener("click", () => {
        for (const side of ["a", "b"]) {
          const o = ex[side];
          $("#" + side + "_text").value = o.text || "";
          for (const f of ["principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type"]) {
            $("#" + side + "_" + f).value = o[f] == null ? "" : String(o[f]);
          }
        }
        submitCompare();
      });
      box.append(b);
    });
  }

  async function submitCompare(ev) {
    if (ev) ev.preventDefault();
    const body = {};
    for (const side of ["a", "b"]) {
      const o = { text: $("#" + side + "_text").value };
      for (const f of ["principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type"]) o[f] = $("#" + side + "_" + f).value;
      body[side] = o;
    }
    const btn = $("#compare-btn");
    btn.disabled = true;
    btn.textContent = t("loading");
    $("#error").hidden = true;
    try {
      const res = await fetch("/api/compare", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await res.json();
      setStub(data.embedder);
      if (!res.ok) { showError(data.message); $("#compare-result").hidden = true; state.lastCompare = null; return; }
      state.lastCompare = data;
      renderCompare(data);
    } catch (e) {
      showError(null);
    } finally {
      btn.disabled = false;
      btn.textContent = t("compare_button");
    }
  }

  function flagItems(r) {
    const items = r.flags.map((f) => el("li", { class: f.severity }, el("strong", null, f.title), el("span", null, f.detail)))
      .concat(r.traps.map((x) => el("li", { class: "medium" }, el("strong", null, x.title))));
    return items.length ? items : [el("li", null, t("no_flags"))];
  }

  function renderCompare(data) {
    const c = data.text[state.lang];
    $("#compare-result").hidden = false;
    $("#cmp-verdict").className = "card verdict " + (c.cheaper === "a" || c.cheaper === "b" ? "green" : "amber");
    $("#cmp-summary").textContent = c.summary;
    $("#cmp-terms").textContent = c.terms_note;
    $("#cmp-h-a").textContent = c.headers[0];
    $("#cmp-h-b").textContent = c.headers[1];
    $("#cmp-table tbody").replaceChildren(...c.rows.map((row, i) => el("tr", null,
      el("th", null, row.label),
      el("td", { class: i === 2 && c.cheaper === "a" ? "win" : "" }, row.a),
      el("td", { class: i === 2 && c.cheaper === "b" ? "win" : "" }, row.b))));
    $("#cmp-only-a-label").textContent = c.only_a_label;
    $("#cmp-only-b-label").textContent = c.only_b_label;
    $("#cmp-only-a").replaceChildren(...c.only_a.map((x) => el("li", null, x)));
    $("#cmp-only-b").replaceChildren(...c.only_b.map((x) => el("li", null, x)));
    $("#cmp-flags-a").replaceChildren(...flagItems(c.a));
    $("#cmp-flags-b").replaceChildren(...flagItems(c.b));
    $("#cmp-aligned tbody").replaceChildren(...c.aligned.map((r) => el("tr", null,
      el("td", null, r.topic), el("td", null, r.a), el("td", null, r.b))));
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

    const lc = $("#lender-card");
    lc.hidden = !r.lender;
    if (r.lender) {
      $("#lender-line").textContent = r.lender.line;
      $("#lender-closest-label").textContent = r.lender.closest_label || "";
      $("#lender-closest").replaceChildren(...(r.lender.closest || []).map((x) => el("li", null, x)));
      $("#lender-note").textContent = r.lender.note;
      $("#lender-ask").textContent = r.lender.ask;
    }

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

  // Shareable verdict card as a PNG, drawn from the same pre-written text as "Copy verdict".
  function wrapLines(ctx, text, width) {
    const out = [];
    for (const para of String(text).split("\n")) {
      let line = "";
      for (const word of para.split(" ")) {
        const test = line ? line + " " + word : word;
        if (ctx.measureText(test).width > width && line) { out.push(line); line = word; } else line = test;
      }
      out.push(line);
    }
    return out;
  }

  function saveImage() {
    if (!state.last) return;
    const r = state.last.text[state.lang];
    const W = 1080, PAD = 64, FONT = '"Nirmala UI", "Noto Sans Devanagari", "Segoe UI", system-ui, sans-serif';
    const colours = { red: "#b42318", amber: "#9a5b00", green: "#1d6b3a" };
    const c = document.createElement("canvas");
    const ctx = c.getContext("2d");
    const blocks = [];
    const add = (text, size, weight, colour, gap) => blocks.push({ text, size, weight, colour, gap });
    add("ASLIRATE", 30, 800, "#0f5c4d", 18);
    add(r.verdict_label + " · " + r.based_on_text, 30, 700, colours[r.verdict] || "#17202a", 18);
    add(r.headline, 46, 800, "#17202a", 18);
    add(r.loan_type.line, 26, 400, "#5b6672", 26);
    const body = r.share_text.split("\n").slice(3, -1).join("\n");
    if (body) add(body, 28, 400, "#17202a", 26);
    add(r.disclaimer, 22, 400, "#5b6672", 0);
    // measure
    let h = PAD;
    for (const b of blocks) {
      ctx.font = `${b.weight} ${b.size}px ${FONT}`;
      b.lines = wrapLines(ctx, b.text, W - 2 * PAD);
      h += b.lines.length * b.size * 1.35 + b.gap;
    }
    const stub = state.embedder && state.embedder.is_stub;
    c.width = W;
    c.height = Math.ceil(h + PAD + (stub ? 70 : 0));
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = colours[r.verdict] || "#0f5c4d"; ctx.fillRect(0, 0, 16, c.height);
    let y = PAD;
    if (stub) {
      ctx.fillStyle = "#b42318"; ctx.fillRect(PAD, y - 10, W - 2 * PAD, 56);
      ctx.fillStyle = "#fff"; ctx.font = `800 28px ${FONT}`; ctx.textBaseline = "top";
      ctx.fillText(t("image_test_mode"), PAD + 16, y + 2);
      y += 70;
    }
    ctx.textBaseline = "top";
    for (const b of blocks) {
      ctx.font = `${b.weight} ${b.size}px ${FONT}`;
      ctx.fillStyle = b.colour;
      for (const line of b.lines) { ctx.fillText(line, PAD, y); y += b.size * 1.35; }
      y += b.gap;
    }
    c.toBlob((blob) => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "aslirate-verdict.png";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    }, "image/png");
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
    state.compareExamples = data.compare_examples || [];
    buildCompareForm();
    setStub(data.embedder);
    applyLabels();
    document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => {
      state.lang = b.dataset.lang;
      localStorage.setItem("aslirate_lang", state.lang);
      applyLabels();
    }));
    $("#offer-form").addEventListener("submit", submit);
    $("#compare-form").addEventListener("submit", submitCompare);
    document.querySelectorAll(".modes button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
    setMode("check");
    $("#copy-btn").addEventListener("click", copyCard);
    $("#image-btn").addEventListener("click", saveImage);
  }

  init();
})();
