// ASLIRATE front end. Shows only pre-written strings sent by the server plus numbers.
// All user text is inserted with textContent (never innerHTML).
(function () {
  "use strict";

  const state = { ui: null, examples: [], compareExamples: [], lang: "en", last: null, lastCompare: null,
                  embedder: null, mode: "check", view: "simple" };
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

  const REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Sliding highlight behind the selected button of a segmented control.
  function moveThumb(seg) {
    const thumb = seg && seg.querySelector(".seg-thumb");
    const on = seg && seg.querySelector('button[aria-pressed="true"]');
    if (!thumb || !on) return;
    thumb.style.width = on.offsetWidth + "px";
    thumb.style.transform = "translateX(" + (on.offsetLeft - 4) + "px)";
    thumb.style.left = "4px";
  }
  function moveThumbs() { document.querySelectorAll(".seg").forEach(moveThumb); }

  function applyTheme(theme) {
    if (theme) document.documentElement.dataset.theme = theme;
    else delete document.documentElement.dataset.theme;
    const dark = document.documentElement.dataset.theme === "dark";
    $("#theme-btn").setAttribute("aria-label", t(dark ? "theme_light" : "theme_dark"));
    $("#theme-btn").setAttribute("aria-pressed", String(dark));
  }

  // Counts a formatted value ("45.04%", "₹12,190") up from zero, then sets the exact text.
  function countUp(node, finalText, animate) {
    node.textContent = finalText;
    const m = /\d[\d,]*(?:\.(\d+))?/.exec(finalText || "");
    if (!animate || REDUCED || !m) return;
    const target = parseFloat(m[0].replace(/,/g, ""));
    const decimals = m[1] ? m[1].length : 0;
    const before = finalText.slice(0, m.index), after = finalText.slice(m.index + m[0].length);
    const fmt = (x) => x.toLocaleString("en-IN", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    const dur = 1100, t0 = performance.now();
    const step = (now) => {
      const k = Math.min(1, (now - t0) / dur);
      const e = 1 - Math.pow(1 - k, 4);             // ease-out quart
      node.textContent = k < 1 ? before + fmt(target * e) + after : finalText;
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  // Re-runs the rise animation on the given blocks, one after another.
  function reveal(nodes) {
    if (REDUCED) return;
    Array.from(nodes).filter((n) => !n.hidden).forEach((n, i) => {
      n.classList.remove("reveal");
      void n.offsetWidth;
      n.style.setProperty("--i", i);
      n.classList.add("reveal");
    });
  }

  // Summary view (default) or all details; remembered between visits.
  function applyView(animate) {
    const full = state.view === "full";
    $("#compare-result").dataset.view = full ? "full" : "simple";
    const cb = $("#cmp-view-toggle");
    cb.setAttribute("aria-expanded", String(full));
    cb.querySelector(".vt-label").textContent = t(full ? "view_less" : "view_more");
    $("#view-toggle .vt-label").textContent = t("view_more");
    if (animate && full) {
      const box = state.mode === "compare" ? $("#compare-result") : $("#result");
      reveal(box.querySelectorAll(":scope > .adv, :scope .kpi.adv"));
    }
  }

  let lastFocus = null;
  function openDrawer() {
    const d = $("#details-drawer"), scrim = $("#drawer-scrim");
    lastFocus = document.activeElement;
    d.hidden = false; scrim.hidden = false;
    requestAnimationFrame(() => { d.classList.add("open"); scrim.classList.add("open"); });
    $("#view-toggle").setAttribute("aria-expanded", "true");
    if (state.last) {
      renderKfs(state.last.text[state.lang], true);
    }
    setTimeout(() => $("#drawer-close").focus(), 50);
  }
  function closeDrawer() {
    const d = $("#details-drawer"), scrim = $("#drawer-scrim");
    if (d.hidden) return;
    d.classList.remove("open"); scrim.classList.remove("open");
    $("#view-toggle").setAttribute("aria-expanded", "false");
    setTimeout(() => { d.hidden = true; scrim.hidden = true; }, REDUCED ? 0 : 450);
    if (lastFocus) lastFocus.focus();
  }

  function toggleView() {
    if (state.mode === "check") { openDrawer(); return; }
    state.view = state.view === "full" ? "simple" : "full";
    try { localStorage.setItem("aslirate_view", state.view); } catch (e) { /* storage blocked */ }
    applyView(true);
  }

  // Up to three things to check: serious flags first, then patterns, then other flags.
  function renderTopIssues(r) {
    const flags = r.flags.filter((f) => f.severity !== "info");
    const items = flags.filter((f) => f.severity === "high").map((f) => ({ cls: "high", title: f.title, ask: f.ask }))
      .concat(r.traps.map((x) => ({ cls: "medium", title: x.title, ask: x.ask })))
      .concat(flags.filter((f) => f.severity !== "high").map((f) => ({ cls: f.severity, title: f.title, ask: f.ask })))
      .slice(0, 3);
    $("#top-issues").replaceChildren(...(items.length ? items.map((i) => el("li", { class: i.cls },
      el("strong", null, i.title),
      i.ask ? el("div", { class: "ask" }, el("b", null, t("ask_label") + ": "), i.ask) : null))
      : [el("li", { class: "ok" }, el("span", null, t("top_issues_none")))]));
  }

  // Other lenders' lower published rates: pre-written lines from the server; https links only.
  function renderPartners(p) {
    const panel = $("#partners-panel");
    panel.hidden = !p || !p.offers || !p.offers.length;
    if (panel.hidden) return;
    $("#partners-title").textContent = p.title;
    $("#partners-sub").textContent = p.sub;
    $("#partners-disclosure").textContent = p.disclosure;
    const https = (u) => /^https:\/\//.test(u || "");
    $("#partners-list").replaceChildren(...p.offers.filter((o) => https(o.url)).map((o) => {
      const a = el("a", { class: "offer-cta", target: "_blank", rel: "noopener noreferrer" }, o.button);
      a.href = o.url;
      const src = https(o.source_url) ? el("a", { class: "offer-src", target: "_blank", rel: "noopener noreferrer" }, o.source_label) : null;
      if (src) src.href = o.source_url;
      return el("article", { class: "offer" },
        el("div", { class: "offer-name" }, o.lender, o.product ? el("span", { class: "offer-product" }, " · " + o.product) : null),
        a,
        el("div", { class: "offer-row" }, el("span", { class: "offer-apr" }, o.apr),
          o.saving ? el("span", { class: "offer-save" }, o.saving) : null),
        el("div", { class: "offer-meta offer-vs" }, o.apr_line),
        el("div", { class: "offer-meta" }, o.terms + " · " + o.lender_line + (src ? " · " : ""), src));
    }));
  }

  function showSkeleton(on) {
    $("#skeleton").hidden = !on;
    if (on) { $("#empty-state").hidden = true; $("#result").hidden = true; }
  }

  function applyLabels() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((n) => { n.placeholder = t(n.dataset.i18nPlaceholder); });
    document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
    applyTheme(document.documentElement.dataset.theme);
    applyView(false);
    requestAnimationFrame(moveThumbs);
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
    moveThumb($(".seg.modes"));
    document.body.classList.toggle("glance", mode === "check");
    if (mode !== "check") closeDrawer();
    const shown = $(mode === "check" ? "#check-mode" : "#compare-mode");
    if (!REDUCED) { shown.classList.remove("mode-enter"); void shown.offsetWidth; shown.classList.add("mode-enter"); }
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
      renderCompare(data, true);
      $("#compare-result").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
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

  function renderCompare(data, animate) {
    const c = data.text[state.lang];
    $("#compare-result").hidden = false;
    $("#cmp-verdict").className = "panel verdict " + (c.cheaper === "a" || c.cheaper === "b" ? "green" : "amber");
    const aprRow = c.rows[2];
    countUp($("#duel-a-value"), aprRow ? aprRow.a : "–", animate);
    countUp($("#duel-b-value"), aprRow ? aprRow.b : "–", animate);
    $("#duel-a").classList.toggle("winner", c.cheaper === "a");
    $("#duel-b").classList.toggle("winner", c.cheaper === "b");
    if (animate) reveal(Array.from($("#compare-result").children).filter((n) => getComputedStyle(n).display !== "none"));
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
    const sel = $("#example-select");
    const keep = sel.value;
    sel.replaceChildren(el("option", { value: "" }, "—"),
      ...state.examples.map((ex) => el("option", { value: ex.id }, ex.title[state.lang] || ex.title.en)));
    sel.value = keep;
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
    showSkeleton(true);
    try {
      const res = await fetch("/api/check", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      const data = await res.json();
      setStub(data.embedder);
      showSkeleton(false);
      if (!res.ok) {
        showError(data.message); $("#result").hidden = true; $("#empty-state").hidden = false;
        state.last = null; return;
      }
      state.last = data;
      renderResult(data, true);
      if (window.innerWidth <= 1080) $("#result").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
    } catch (e) {
      showSkeleton(false);
      $("#empty-state").hidden = !!state.last;
      showError(null);
    } finally {
      btn.disabled = false;
      btn.textContent = t("check_button");
    }
  }

  // "Check a link": the server reads the page; the text it checked fills the box above.
  async function checkLink() {
    const url = $("#url-input").value.trim();
    const btn = $("#url-btn"), note = $("#url-note");
    if (!url) { $("#url-input").focus(); return; }
    btn.disabled = true;
    btn.textContent = t("url_loading");
    note.hidden = true;
    $("#error").hidden = true;
    showSkeleton(true);
    try {
      const res = await fetch("/api/url", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url }),
      });
      const data = await res.json();
      setStub(data.embedder);
      showSkeleton(false);
      if (!res.ok) {
        showError(data.message); $("#result").hidden = true; $("#empty-state").hidden = false;
        state.last = null; return;
      }
      $("#text").value = data.page.checked_text || "";
      FIELDS.forEach((f) => { if (f !== "gst_pct") $("#" + f).value = ""; });
      const hint = data.text[state.lang] && data.text[state.lang].page_hint;
      note.textContent = t("url_read_from").replace("{host}", data.page.host || "") + (hint ? " " + hint : "");
      note.hidden = false;
      state.last = data;
      renderResult(data, true);
      if (window.innerWidth <= 1080) $("#result").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
    } catch (e) {
      showSkeleton(false);
      $("#empty-state").hidden = !!state.last;
      showError(null);
    } finally {
      btn.disabled = false;
      btn.textContent = t("url_button");
    }
  }

  function setStub(info) {
    if (!info) return;
    state.embedder = info;
    const pill = $("#stub-banner");
    pill.hidden = !info.is_stub;
    pill.title = t("stub_banner");
  }

  function fill(tbody, rows) {
    tbody.replaceChildren(...rows);
  }

  function renderKpis(r, animate) {
    const rows = {};
    r.cost_rows.forEach((row) => { rows[row.key] = row; });
    const kpis = $("#result .kpis");
    kpis.hidden = !r.cost_rows.length;
    if (!r.cost_rows.length) return;
    $("#kpi-apr-label").textContent = rows.apr_with_gst.label;
    countUp($("#kpi-apr-value"), rows.apr_with_gst.value, animate);
    $("#kpi-apr-quoted").textContent = t("quoted_vs").replace("{quoted}", rows.quoted.value);
    document.querySelectorAll(".kpi[data-key]").forEach((k) => {
      const row = rows[k.dataset.key];
      k.hidden = !row;
      if (!row) return;
      k.querySelector(".kpi-label").textContent = row.label;
      countUp(k.querySelector(".kpi-value"), row.value, animate);
    });
  }

  const inr = (x) => "₹" + Math.round(Number(x)).toLocaleString("en-IN");

  // Bar chart of the repayment schedule: principal (ink) under interest (orange) per instalment.
  // Long loans are grouped by year so bars stay readable.
  function renderChart(schedule, animate) {
    const chart = $("#chart");
    const axis = chart.nextElementSibling && chart.nextElementSibling.classList.contains("chart-x")
      ? chart.nextElementSibling : null;
    if (axis) axis.remove();
    if (!schedule.length) { chart.replaceChildren(); return; }
    let groups = schedule.map((s) => ({ label: String(s.no), p: s.principal, i: s.interest }));
    if (schedule.length > 36) {
      groups = [];
      for (let y = 0; y * 12 < schedule.length; y++) {
        const part = schedule.slice(y * 12, y * 12 + 12);
        groups.push({ label: part[0].no + "–" + part[part.length - 1].no,
                      p: part.reduce((a, s) => a + s.principal, 0), i: part.reduce((a, s) => a + s.interest, 0) });
      }
    }
    const max = Math.max(...groups.map((g) => g.p + g.i)) || 1;
    const nodes = [];
    [1, 0.75, 0.5, 0.25].forEach((f) => {
      nodes.push(el("div", { class: "grid-line", style: "top:" + (100 - f * 100) + "%" }));
      nodes.push(el("div", { class: "grid-label", style: "top:" + (100 - f * 100) + "%" }, inr(max * f)));
    });
    groups.forEach((g, idx) => {
      const tip = el("div", { class: "tip" }, t("sch_no") + " " + g.label + " · " + t("sch_principal") + " " + inr(g.p) +
                     " · " + t("sch_interest") + " " + inr(g.i));
      const bi = el("span", { class: "bar-i", style: "height:" + (g.i / max * 100) + "%" });
      const bp = el("span", { class: "bar-p", style: "height:" + (g.p / max * 100) + "%" });
      const delay = Math.min(idx * 28, 700) + "ms";
      bi.style.transitionDelay = bp.style.transitionDelay = delay;
      const side = idx < groups.length / 3 ? " start" : idx >= groups.length * 2 / 3 ? " end" : "";
      nodes.push(el("div", { class: "bar" + side }, tip, bi, bp));
    });
    chart.style.setProperty("--bar-gap", groups.length > 24 ? "3px" : "6px");
    chart.setAttribute("aria-label", t("chart_title"));
    chart.classList.toggle("grown", !animate || REDUCED);
    chart.replaceChildren(...nodes);
    chart.after(el("div", { class: "chart-x" }, el("span", null, groups[0].label),
                   el("span", null, groups[groups.length - 1].label)));
    if (animate && !REDUCED) requestAnimationFrame(() => requestAnimationFrame(() => chart.classList.add("grown")));
  }

  function renderKfs(r, animate) {
    const found = r.found.length, total = r.found.length + r.missing.length;
    $("#kfs-progress").textContent = t("kfs_progress").replace("{found}", found).replace("{total}", total);
    const bar = $("#kfs-bar");
    const pct = total ? (found / total * 100) : 0;
    if (animate && !REDUCED) { bar.style.width = "0"; requestAnimationFrame(() => requestAnimationFrame(() => { bar.style.width = pct + "%"; })); }
    else bar.style.width = pct + "%";
  }

  function renderResult(data, animate) {
    const r = data.text[state.lang];
    const report = data.report;
    $("#result").hidden = false;
    $("#empty-state").hidden = true;
    renderKpis(r, animate);
    renderKfs(r, animate);
    renderTopIssues(r);
    renderPartners(r.partners);
    $("#result").classList.toggle("no-offers", !(r.partners && r.partners.offers && r.partners.offers.length));
    const vl = $("#verdict-lender");
    vl.hidden = !r.lender;
    vl.textContent = r.lender ? r.lender.line : "";

    const v = $("#verdict");
    v.className = "panel verdict " + r.verdict;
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
    $("#schedule-details").hidden = !report.schedule.length;
    $("#result").classList.toggle("no-chart", !report.schedule.length);
    renderChart(report.schedule, animate);
    if (animate) reveal(Array.from($("#result").children).filter((n) => getComputedStyle(n).display !== "none"));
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
    const savedView = localStorage.getItem("aslirate_view");
    if (savedView === "full" || savedView === "simple") state.view = savedView;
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
    $("#url-btn").addEventListener("click", checkLink);
    $("#url-input").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); checkLink(); } });
    $("#compare-form").addEventListener("submit", submitCompare);
    document.querySelectorAll(".modes button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
    setMode("check");
    $("#copy-btn").addEventListener("click", copyCard);
    $("#image-btn").addEventListener("click", saveImage);
    $("#view-toggle").addEventListener("click", toggleView);
    $("#drawer-close").addEventListener("click", closeDrawer);
    $("#drawer-scrim").addEventListener("click", closeDrawer);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });
    $("#example-select").addEventListener("change", (e) => {
      const ex = state.examples.find((x) => x.id === e.target.value);
      if (ex) loadExample(ex);
    });
    $("#cmp-view-toggle").addEventListener("click", toggleView);
    $("#theme-btn").addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem("aslirate_theme", next); } catch (e) { /* storage blocked */ }
    });
    window.addEventListener("resize", moveThumbs);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(moveThumbs);
    // /app?example=<id> runs that example straight away (used by the home page)
    const exId = new URLSearchParams(location.search).get("example");
    const ex = exId && state.examples.find((e) => e.id === exId);
    if (ex) loadExample(ex);
  }

  init();
})();
