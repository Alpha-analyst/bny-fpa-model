/* BNY FP&A model web app: scenario controls, live statements, peers, checks. Text only, never HTML. */
"use strict";

const Model = window.BnyModel;

const App = (() => {
  const PAGES = ["overview", "model", "peers", "checks", "about"];
  const CONTROLLED = new Set(["overview", "model", "peers"]);
  const BASES = [{ id: 1, name: "Consolidated" }, { id: 2, name: "Securities Services segment" }];
  const FY = { fy26: 10, fy27: 11 };
  const FIRST_FORECAST = 5;
  // Allowed range per driver, in the units the input shows (% for rates, $m for provision).
  const BOUNDS = { nim: [0, 5], tax_rate: [0, 50], provision: [-500, 2000] };
  const DEFAULT_BOUNDS = [-50, 50];

  const state = {
    data: null, tab: "overview", scenario: 0, basis: 1, inputs: null, stmt: "pnl", result: null,
  };

  // ------------------------------------------------------------ helpers
  function h(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "class") node.className = v;
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v);
    }
    for (const c of children.flat()) {
      if (c == null || c === false) continue;
      node.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return node;
  }
  const card = (...children) => h("div", { class: "card" }, ...children);
  const kpi = (label, value, note, noteClass) => h("div", { class: "kpi" },
    h("div", { class: "l" }, label), h("div", { class: "v" }, value),
    note ? h("div", { class: `note ${noteClass || ""}` }, note) : null);

  const nf = (dp) => new Intl.NumberFormat("en-US", { minimumFractionDigits: dp, maximumFractionDigits: dp });
  const NF = [0, 1, 2, 3].map(nf);
  const signed = (v, s) => (v < 0 ? `(${s})` : s);
  const FORMATS = {
    m: (v) => signed(v, NF[0].format(Math.abs(v))),
    tn: (v) => NF[2].format(v),
    bp: (v) => NF[2].format(v),
    k: (v) => NF[0].format(v),
    dollar: (v) => NF[Math.abs(v) < 100 ? 2 : 0].format(v),
    pct: (v) => `${NF[1].format(v * 100)}%`,
    pct2: (v) => `${NF[2].format(v * 100)}%`,
    dec1: (v) => NF[1].format(v),
    eps: (v) => `$${NF[2].format(v)}`,
  };
  const fmt = (kind, v) => (v == null || !Number.isFinite(v) ? "" : (FORMATS[kind] || FORMATS.m)(v));
  const money = (v) => `$${NF[0].format(v)}m`;
  const pctChg = (v) => `${v >= 0 ? "+" : "−"}${NF[1].format(Math.abs(v) * 100)}%`;

  const inputDef = (key) => state.data.inputs.find((i) => i.key === key);
  const preset = (scenario) => Model.scenarioInputs(state.data, scenario);
  const changedKeys = () => {
    const base = preset(state.scenario);
    return Object.keys(base).filter((k) => Math.abs(base[k] - state.inputs[k]) > 1e-12);
  };
  const isCustom = () => changedKeys().length > 0;
  const scenarioName = () => `${Model.SCENARIOS[state.scenario]}${isCustom() ? " (edited)" : ""}`;

  function recompute() {
    state.result = Model.compute(state.data, state.inputs, state.basis);
  }

  // ------------------------------------------------------------ charts
  function revenueChart(container, key, title, fmtKey) {
    const r = state.result;
    const row = key === "eps" ? r.pnl.eps : r.pnl[key];
    const q = state.data.quarters;
    const values = row.slice(0, 10);
    const baseline = isCustom() || state.scenario !== 0 ?
      Model.compute(state.data, preset(0), state.basis).pnl[key].slice(0, 10) : null;
    const legend = [{ name: "Actual", color: "--series-1" }, { name: `Forecast: ${scenarioName()}`, color: "--series-2" }];
    if (baseline) legend.push({ name: "Base case", color: "--text-primary", line: true });
    Charts.bars(container, {
      labels: q, values, height: 240, ariaLabel: title,
      color: (i) => (i < FIRST_FORECAST ? "--series-1" : "--series-2"),
      overlay: baseline ? { name: "Base case", values: baseline } : null,
      legendItems: legend,
      yFmt: (v) => fmt(fmtKey, v),
      tipTitle: (i) => `${q[i]} ${i < FIRST_FORECAST ? "actual" : "forecast"}`,
      tipRows: (i) => [[title, fmt(fmtKey, values[i])]].concat(baseline && i >= FIRST_FORECAST ?
        [["Base case", fmt(fmtKey, baseline[i])]] : []),
    });
  }

  // ------------------------------------------------------------ overview
  function scenarioTable() {
    const rows = [0, 1, 2].map((s) => ({ name: Model.SCENARIOS[s], r: Model.compute(state.data, preset(s), state.basis), s }));
    if (isCustom()) rows.push({ name: scenarioName(), r: state.result, s: -1 });
    const fy25 = state.data.annual.fy25_rev.value;
    const head = ["Scenario", "FY26E revenue", "vs FY25", "FY27E revenue", "FY26E EPS", "FY27E EPS"];
    return h("div", { class: "table-wrap" }, h("table", {},
      h("thead", {}, h("tr", {}, head.map((t, i) => h("th", { class: i ? "num" : "" }, t)))),
      h("tbody", {}, rows.map(({ name, r, s }) => h("tr", { class: (s === state.scenario && !isCustom()) || s === -1 ? "live" : "" },
        h("td", {}, name),
        h("td", { class: "num" }, money(r.pnl.total_rev[FY.fy26])),
        h("td", { class: "num" }, pctChg(r.pnl.total_rev[FY.fy26] / fy25 - 1)),
        h("td", { class: "num" }, money(r.pnl.total_rev[FY.fy27])),
        h("td", { class: "num" }, fmt("eps", r.pnl.eps[FY.fy26])),
        h("td", { class: "num" }, fmt("eps", r.pnl.eps[FY.fy27])))))));
  }

  function guidanceTable() {
    const g = state.result.guidance;
    return h("div", { class: "table-wrap" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Line", "FY25A", "FY26E", "Growth", "Guidance", "Versus guidance"].map((t, i) =>
        h("th", { class: i ? "num" : "" }, t)))),
      h("tbody", {}, g.lines.map((l) => h("tr", {},
        h("td", {}, l.label), h("td", { class: "num" }, money(l.fy25)), h("td", { class: "num" }, money(l.fy26)),
        h("td", { class: "num" }, pctChg(l.growth)),
        h("td", { class: "num" }, `${NF[1].format(l.lo * 100)}–${NF[1].format(l.hi * 100)}%`),
        h("td", { class: "num" }, h("span", { class: `badge ${l.status === "Within" ? "ok" : "flag"}` }, l.status)))))));
  }

  function overview(panel) {
    const r = state.result;
    const fy25 = state.data.annual.fy25_rev.value;
    const passed = r.checks.filter((c) => c.pass).length;
    const ol = r.guidance.operatingLeverage;
    const epsChart = h("div", { class: "chart" });
    const revChart = h("div", { class: "chart" });
    panel.replaceChildren(
      h("div", { class: "hero" },
        h("h2", {}, "What does BNY earn in 2026 and 2027, and what has to be true?"),
        h("p", {}, "A driver-based model built only from BNY's SEC filings. Each fee line is a volume times a rate, " +
          "net interest income is balance sheet times margin, and expenses are built from headcount and cost per head. " +
          "Pick a scenario above, or edit any of the 18 drivers, and every figure on these pages recalculates."),
        h("p", {}, "History (3Q25–3Q26) ties to the filings in 30 checks; the forecast runs 4Q26E–4Q27E."),
        h("div", { class: "cta" },
          h("button", { class: "primary", onclick: () => go("model") }, "Edit the drivers →"),
          h("button", { class: "ghost", onclick: () => go("checks") }, "See the 30 tie-out checks"))),
      h("div", { class: "kpis" },
        kpi("FY2026E total revenue", money(r.pnl.total_rev[FY.fy26]), `${pctChg(r.pnl.total_rev[FY.fy26] / fy25 - 1)} vs FY2025`),
        kpi("FY2026E diluted EPS", fmt("eps", r.pnl.eps[FY.fy26]), scenarioName()),
        kpi("FY2027E total revenue", money(r.pnl.total_rev[FY.fy27]),
          `${pctChg(r.pnl.total_rev[FY.fy27] / r.pnl.total_rev[FY.fy26] - 1)} vs FY2026E`),
        kpi("FY2027E diluted EPS", fmt("eps", r.pnl.eps[FY.fy27]),
          `${pctChg(r.pnl.eps[FY.fy27] / r.pnl.eps[FY.fy26] - 1)} vs FY2026E`),
        kpi("FY2026E operating leverage", `${ol >= 0 ? "+" : "−"}${NF[1].format(Math.abs(ol) * 100)} pts`,
          "Revenue growth minus expense growth", ol >= 0 ? "delta-up" : "delta-down"),
        kpi("Tie-out checks", `${passed} / ${r.checks.length}`, passed === r.checks.length ? "All pass" : "Failures",
          passed === r.checks.length ? "delta-up" : "delta-down")),
      h("div", { class: "grid2" },
        card(h("h2", {}, "Diluted EPS by quarter"), h("p", { class: "note" }, "Actuals from filings; forecast under the selected scenario."), epsChart),
        card(h("h2", {}, "Total revenue by quarter ($m)"), h("p", { class: "note" }, "Fees + investment and other revenue + NII."), revChart)),
      h("div", { class: "grid2" },
        card(h("h2", {}, "Scenarios side by side"), h("p", { class: "note" },
          "Preset driver values from the workbook's Inputs sheet. Highlighted row is the one on screen."), scenarioTable()),
        card(h("h2", {}, "FY2026E against company guidance"), h("p", { class: "note" },
          "Guidance is ex-notable items and taken from secondary sources, so treat the comparison as indicative."), guidanceTable())));
    revenueChart(epsChart, "eps", "Diluted EPS", "eps");
    revenueChart(revChart, "total_rev", "Total revenue", "m");
  }

  // ------------------------------------------------------------ model and drivers
  function toDisplay(def, v) { return def.fmt === "m" ? v : v * 100; }
  function fromDisplay(def, v) { return def.fmt === "m" ? v : v / 100; }

  function driverRow(def) {
    const [lo, hi] = BOUNDS[def.key] || DEFAULT_BOUNDS;
    const step = def.fmt === "m" ? 5 : def.fmt === "pct2" ? 0.01 : 0.1;
    const dp = def.fmt === "m" ? 0 : def.fmt === "pct2" ? 2 : 2;
    const id = `in-${def.key}`;
    const presetVal = preset(state.scenario)[def.key];
    const input = h("input", { id, type: "number", step, min: lo, max: hi, inputmode: "decimal",
      value: Number(toDisplay(def, state.inputs[def.key]).toFixed(dp)), "data-key": def.key,
      "aria-describedby": `${id}-meta` });
    const err = h("div", { class: "err", role: "alert" });
    const unit = def.fmt === "m" ? "$m" : def.unit;
    const row = h("div", { class: `driver${Math.abs(presetVal - state.inputs[def.key]) > 1e-12 ? " changed" : ""}` },
      h("label", { for: id }, def.label, def.key_assumption ? h("span", { class: "key-tag" }, "Key") : null),
      input,
      h("div", { class: "meta", id: `${id}-meta` },
        `${unit}. ${Model.SCENARIOS[state.scenario]} preset ${fmt(def.fmt === "m" ? "m" : def.fmt, presetVal)}. ${def.note}`),
      err);
    input.addEventListener("input", () => {
      const raw = input.value.trim();
      const v = Number(raw);
      if (raw === "" || !Number.isFinite(v) || v < lo || v > hi) {
        input.setAttribute("aria-invalid", "true");
        err.textContent = `Enter a number between ${lo} and ${hi}.`;
        return;
      }
      input.removeAttribute("aria-invalid");
      err.textContent = "";
      state.inputs = { ...state.inputs, [def.key]: fromDisplay(def, v) };
      row.classList.toggle("changed", Math.abs(presetVal - state.inputs[def.key]) > 1e-12);
      onModelChange();
    });
    return row;
  }

  function statementTable() {
    const section = { revenue: "revenue", expenses: "expenses", pnl: "pnl" }[state.stmt];
    const rows = state.result[section];
    const q = state.data.quarters;
    const cols = q.concat(["FY2026E", "FY2027E"]);
    const cls = (i) => (i >= 10 ? "num fy" : i >= FIRST_FORECAST ? "num fc" : "num");
    return h("div", { class: "stmt-wrap" }, h("table", { class: "stmt" },
      h("thead", {}, h("tr", {}, h("th", {}, "Line"), cols.map((c, i) => h("th", { class: cls(i) }, c)))),
      h("tbody", {}, state.data.layout[section].map((row) => {
        if (row.kind === "header") return h("tr", { class: "hdr" }, h("td", { colspan: 13 }, row.label));
        const vals = rows[row.key] || [];
        const tr = h("tr", { class: `${row.bold ? "bold" : ""}${row.note ? " has-note" : ""}` },
          h("td", row.note ? { title: row.note } : {}, row.label, row.unit ? h("span", { class: "unit" }, row.unit) : null),
          cols.map((_, i) => h("td", { class: cls(i) }, fmt(row.fmt, vals[i]))));
        return tr;
      }))));
  }

  function csvDownload() {
    const section = state.stmt;
    const cols = state.data.quarters.concat(["FY2026E", "FY2027E"]);
    const cell = (s) => (/[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s);
    const lines = [["Line", "Unit"].concat(cols).map(cell).join(",")];
    for (const row of state.data.layout[section]) {
      if (row.kind === "header") continue;
      const vals = state.result[section][row.key] || [];
      lines.push([row.label, row.unit].concat(cols.map((_, i) => (vals[i] == null ? "" : String(vals[i])))).map(cell).join(","));
    }
    const a = h("a", { href: URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" })),
      download: `bny-${section}-${Model.SCENARIOS[state.scenario].toLowerCase()}${isCustom() ? "-edited" : ""}.csv` });
    a.click();
    URL.revokeObjectURL(a.href);
  }

  function model(panel) {
    const defs = state.data.inputs;
    const ordered = defs.filter((d) => d.key_assumption).concat(defs.filter((d) => !d.key_assumption));
    const stmtSeg = h("div", { class: "seg", role: "group", "aria-label": "Statement" },
      [["pnl", "P&L and EPS"], ["revenue", "Revenue build"], ["expenses", "Expense build"]].map(([k, label]) =>
        h("button", { "aria-pressed": String(state.stmt === k), "data-stmt": k,
          onclick: () => { state.stmt = k; renderLive(); } }, label)));
    const epsChart = h("div", { class: "chart", id: "model-eps" });
    panel.replaceChildren(h("div", { class: "model-grid" },
      h("div", { class: "card drivers" }),
      h("div", { class: "live-col" })));
    panel.querySelector(".drivers").append(h("h2", {}, "Drivers"),
      h("button", { class: "ghost mobile-only", onclick: () =>
        document.getElementById("model-kpis").scrollIntoView({ behavior: "smooth" }) }, "Jump to results ↓"),
      h("p", { class: "note" }, "Rates in %, quarterly growth in % q/q. Edits apply on top of the selected scenario; " +
        "changed drivers are outlined. Key assumptions first."),
      ...ordered.map(driverRow));
    const live = panel.querySelector(".live-col");
    live.append(
      h("div", { class: "kpis", id: "model-kpis" }),
      card(h("div", { class: "section-title" }, h("h2", {}, "Diluted EPS by quarter"),
        h("span", { class: "note", id: "model-scn" })), epsChart),
      card(h("div", { class: "table-bar" }, stmtSeg,
        h("button", { class: "ghost", onclick: csvDownload }, "Download CSV")),
        h("p", { class: "note" }, "Shaded columns are forecasts; FY columns sum quarters (stocks take period-end, " +
          "averages take the mean). Dotted labels have a note on hover."),
        h("div", { id: "stmt" })));
    renderLive();
  }

  /** Re-render only the outputs on the Model page, so the focused input keeps focus while typing. */
  function renderLive() {
    const r = state.result;
    const fy25 = state.data.annual;
    const kp = document.getElementById("model-kpis");
    if (!kp) return;
    kp.replaceChildren(
      kpi("FY26E revenue", money(r.pnl.total_rev[FY.fy26]), `${pctChg(r.pnl.total_rev[FY.fy26] / fy25.fy25_rev.value - 1)} vs FY25`),
      kpi("FY26E expense", money(r.pnl.total_exp[FY.fy26]), `${pctChg(r.pnl.total_exp[FY.fy26] / fy25.fy25_exp.value - 1)} vs FY25`),
      kpi("FY26E EPS", fmt("eps", r.pnl.eps[FY.fy26])),
      kpi("FY27E EPS", fmt("eps", r.pnl.eps[FY.fy27]), `${pctChg(r.pnl.eps[FY.fy27] / r.pnl.eps[FY.fy26] - 1)} vs FY26E`));
    document.getElementById("model-scn").textContent = scenarioName();
    revenueChart(document.getElementById("model-eps"), "eps", "Diluted EPS", "eps");
    document.querySelectorAll("[data-stmt]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.stmt === state.stmt)));
    document.getElementById("stmt").replaceChildren(statementTable());
  }

  // ------------------------------------------------------------ peers
  function peerRows() {
    const r = state.result;
    const SHORT = ["BNY 3Q26, consolidated AUC/A", "BNY 3Q26, segment AUC/A", "State Street 3Q26",
      "Northern Trust 3Q26, all AS fees", "Northern Trust 3Q26, custody & admin"];
    const published = state.data.peers.map((p, i) => ({ ...p, short: SHORT[i] || p.label, rate: r.peers[i], live: false }));
    const live = [
      { label: `BNY model 4Q27E, consolidated AUC/A (${scenarioName()})`, short: "BNY 4Q27E model, consolidated", rate: r.revenue.as_rate_consol[9],
        fee: r.revenue.as_fee[9], auca: r.revenue.auca_consol[9] * 1000, live: true,
        caveat: "Forecast rate: 3Q26 implied rate × (1 + Asset Servicing fee rate change). Moves with the scenario and driver edits.",
        source: "This model" },
      { label: `BNY model 4Q27E, segment AUC/A (${scenarioName()})`, short: "BNY 4Q27E model, segment", rate: r.revenue.as_rate_seg[9],
        fee: r.revenue.as_fee[9], auca: r.revenue.auca_seg[9] * 1000, live: true,
        caveat: "Same forecast on the better-matched Securities Services denominator.", source: "This model" },
    ];
    return published.concat(live);
  }

  function peers(panel) {
    const rows = peerRows();
    const chart = h("div", { class: "chart" });
    const stt = rows[2].rate;
    const bnySeg = rows[1].rate;
    panel.replaceChildren(
      h("div", { class: "kpis" },
        kpi("BNY 3Q26, segment basis", `${fmt("bp", bnySeg)} bp`, "Asset Servicing fees ÷ Securities Services AUC/A"),
        kpi("State Street 3Q26", `${fmt("bp", stt)} bp`, "Servicing fees ÷ total AUC/A"),
        kpi("BNY 4Q27E, segment basis", `${fmt("bp", rows[6].rate)} bp`, scenarioName()),
        kpi("Change vs 3Q26", `${pctChg(rows[6].rate / bnySeg - 1)}`, "Asset Servicing fee-rate driver",
          rows[6].rate >= bnySeg ? "delta-up" : "delta-down")),
      card(h("h2", {}, "Annualised custody and asset servicing fee rates (basis points)"),
        h("p", { class: "note" }, "Rate = quarterly fee × 4 ÷ AUC/A. Published rows use 3Q26 filings; the two highlighted " +
          "BNY model rows are live and follow the scenario and drivers. None of these are like-for-like; read the caveats."),
        chart),
      card(h("h2", {}, "Detail and caveats"), h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, ["Measure", "Quarterly fee ($m)", "AUC/A ($bn)", "Rate (bp)", "Caveat", "Source"].map((t, i) =>
          h("th", { class: i > 0 && i < 4 ? "num" : "" }, t)))),
        h("tbody", {}, rows.map((p) => h("tr", { class: p.live ? "live" : "" },
          h("td", { class: "wrap" }, p.label), h("td", { class: "num" }, NF[1].format(p.fee)),
          h("td", { class: "num" }, NF[0].format(p.auca)), h("td", { class: "num" }, fmt("bp", p.rate)),
          h("td", { class: "wrap note" }, p.caveat), h("td", { class: "wrap note" }, p.source))))))));
    Charts.hbars(chart, {
      labels: rows.map((p) => p.short), values: rows.map((p) => p.rate), fmt: (v) => `${fmt("bp", v)} bp`,
      ariaLabel: "Fee rates in basis points",
      tipRows: (i) => [["Measure", rows[i].label], ["Rate", `${fmt("bp", rows[i].rate)} bp`], ["Fee", `$${NF[1].format(rows[i].fee)}m per quarter`],
        ["AUC/A", `$${NF[0].format(rows[i].auca)}bn`]],
    });
    chart.querySelectorAll("rect[rx='4']").forEach((bar, i) => {
      if (rows[i].live) bar.setAttribute("fill", "var(--series-2)");
    });
  }

  // ------------------------------------------------------------ checks
  function checks(panel) {
    const list = state.result.checks;
    const passed = list.filter((c) => c.pass).length;
    const all = passed === list.length;
    const valFmt = (c, v) => (c.tol < 0.1 ? NF[3].format(v) : NF[1].format(v));
    panel.replaceChildren(
      h("div", { class: `banner${all ? "" : " fail"}` },
        h("div", { class: "big" }, all ? "ALL PASS" : `${list.length - passed} FAIL`),
        h("div", {}, h("strong", {}, `${passed} of ${list.length} tie-outs pass. `),
          "Each rebuilds a reported figure from the model's own line items and compares it with the filing, within " +
          "$0.5m (or $0.005 for EPS). The same 30 checks sit on the workbook's Checks sheet and are recomputed here in the browser.")),
      card(h("h2", {}, "The 30 checks"), h("p", { class: "note" },
        "Checks cover the five actual quarters, the 3Q26 10-Q and FY2025 from the 10-K. They test history, so editing a " +
        "forecast driver should never break one: that is itself a check that drivers only touch forecast columns."),
        h("div", { class: "table-wrap" }, h("table", {},
          h("thead", {}, h("tr", {}, ["#", "Check", "Model", "Filing", "Difference", "Tolerance", "Result"].map((t, i) =>
            h("th", { class: i >= 2 && i <= 5 ? "num" : "" }, t)))),
          h("tbody", {}, list.map((c, i) => h("tr", {},
            h("td", {}, i + 1), h("td", { class: "wrap" }, c.label),
            h("td", { class: "num" }, valFmt(c, c.model)), h("td", { class: "num" }, valFmt(c, c.ref)),
            h("td", { class: "num" }, valFmt(c, c.diff)), h("td", { class: "num" }, `±${c.tol}`),
            h("td", {}, h("span", { class: `badge ${c.pass ? "ok" : "flag"}` }, c.pass ? "PASS" : "FAIL")))))))));
  }

  // ------------------------------------------------------------ about
  function about(panel) {
    const d = state.data;
    const pctOrM = (def, v) => fmt(def.fmt === "m" ? "m" : def.fmt, v);
    panel.replaceChildren(
      h("div", { class: "card prose" }),
      card(h("h2", {}, "Drivers and scenario values"), h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, ["Driver", "Base", "Bull", "Bear", "Rationale"].map((t, i) =>
          h("th", { class: i && i < 4 ? "num" : "" }, t)))),
        h("tbody", {}, d.inputs.map((def) => h("tr", {},
          h("td", { class: "wrap" }, def.label, def.key_assumption ? h("span", { class: "key-tag" }, "Key") : null),
          def.values.map((v) => h("td", { class: "num" }, pctOrM(def, v))),
          h("td", { class: "wrap note" }, def.note))))))),
      card(h("h2", {}, "Sources"), h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, h("th", {}, "Document"), h("th", {}, "Used for"))),
        h("tbody", {}, d.sources.map((s) => h("tr", {},
          h("td", { class: "wrap" }, h("a", { href: s.url, rel: "noopener noreferrer", target: "_blank" }, s.doc)),
          h("td", { class: "wrap note" }, s.use))))))));
    const prose = panel.querySelector(".prose");
    const p = (t) => h("p", {}, t);
    prose.append(
      h("h2", {}, "What this is"),
      p("A browser version of the Excel model in this repository (model/bny_fpa_model.xlsx). The workbook is the source " +
        "of truth: a script exports its historical data, drivers and layout to JSON, and model.js re-implements its " +
        "formulas. An automated test recalculates the workbook with the formulas engine for every scenario and basis " +
        "(6 cases) and requires every line, all 30 checks and every peer rate to match to 1e-9."),
      h("h2", {}, "Method"),
      h("ul", {},
        h("li", {}, "Asset Servicing fee = AUC/A × fee rate. The basis switch picks consolidated or Securities Services " +
          "segment AUC/A; both grow at the same rate, so it changes the rate shown, not the fee forecast."),
        h("li", {}, "Other fee lines: debt serviced × trailing-4Q rate (Issuer Services), clearing accounts × revenue per " +
          "account (Pershing), payment volume × fee, collateral × bp, AUM × bp. FX and small lines run at the trailing-4Q " +
          "average, FX shifted by scenario."),
        h("li", {}, "Net interest income = average interest-earning assets × NIM ÷ 4."),
        h("li", {}, "Expenses: staff = FTEs × cost per FTE; sub-custodian costs as a % of Asset Servicing fees; distribution " +
          "costs as a % of investment management fees; software and professional services grow; the rest run-rate."),
        h("li", {}, "P&L: provision and tax rate are drivers, NCI is nil in the forecast, preferred dividends run at the " +
          "trailing average, and buybacks shrink the diluted share count.")),
      h("h2", {}, "Limits"),
      h("ul", {},
        h("li", {}, "FY2026 guidance comes from secondary sources and is not verified against BNY's own materials."),
        h("li", {}, "Peer fee rates are not like-for-like: AUC/A definitions and fee scopes differ, as each caveat explains."),
        h("li", {}, "Notable items are not stripped out of history, so growth rates are on a reported basis."),
        h("li", {}, "A portfolio exercise, not investment advice.")),
      p(`History: ${d.quarters.slice(0, FIRST_FORECAST).join(", ")}. Forecast: ${d.quarters.slice(FIRST_FORECAST).join(", ")}.`));
  }

  // ------------------------------------------------------------ navigation and controls
  const RENDERERS = { overview, model, peers, checks, about };

  function render() {
    for (const name of PAGES) document.getElementById(`tab-${name}`).hidden = name !== state.tab;
    document.querySelectorAll(".tabs button").forEach((b) =>
      b.setAttribute("aria-selected", String(b.dataset.tab === state.tab)));
    document.getElementById("controls").hidden = !CONTROLLED.has(state.tab);
    syncControls();
    RENDERERS[state.tab](document.getElementById(`tab-${state.tab}`));
  }

  function go(tab) {
    state.tab = RENDERERS[tab] ? tab : "overview";
    if (location.hash.slice(1) !== state.tab) history.pushState(null, "", `#${state.tab}`);
    render();
    window.scrollTo(0, 0);
  }

  function syncControls() {
    document.querySelectorAll("#seg-scenario button").forEach((b) =>
      b.setAttribute("aria-pressed", String(Number(b.dataset.s) === state.scenario)));
    document.querySelectorAll("#seg-basis button").forEach((b) =>
      b.setAttribute("aria-pressed", String(Number(b.dataset.b) === state.basis)));
    const n = changedKeys().length;
    document.getElementById("custom-state").hidden = n === 0;
    document.getElementById("custom-count").textContent = `${n} driver${n === 1 ? "" : "s"} edited`;
  }

  /** A driver edit: recompute and refresh outputs without rebuilding the inputs. */
  function onModelChange() {
    recompute();
    syncControls();
    renderLive();
  }

  function setScenario(s) {
    state.scenario = s;
    state.inputs = preset(s);
    recompute();
    render();
  }

  function wireControls() {
    document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => go(b.dataset.tab)));
    const segS = document.getElementById("seg-scenario");
    Model.SCENARIOS.forEach((name, s) => segS.append(h("button", { "data-s": s, onclick: () => setScenario(s) }, name)));
    const segB = document.getElementById("seg-basis");
    BASES.forEach(({ id, name }) => segB.append(h("button", { "data-b": id,
      onclick: () => { state.basis = id; recompute(); render(); } }, name)));
    document.getElementById("reset-drivers").addEventListener("click", () => setScenario(state.scenario));
    let lastWidth = window.innerWidth;
    let timer;
    window.addEventListener("resize", () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        if (Math.abs(window.innerWidth - lastWidth) < 40) return;
        lastWidth = window.innerWidth;
        render();
      }, 200);
    });
    window.addEventListener("hashchange", () => {
      const tab = location.hash.slice(1);
      if (tab && tab !== state.tab) go(tab);
    });
  }

  function showError(message) {
    const status = document.getElementById("status");
    status.className = "status error";
    status.replaceChildren(h("p", {}, "The model data could not be loaded."), h("p", { class: "note" }, message),
      h("button", { class: "ghost", onclick: () => location.reload() }, "Retry"));
    document.getElementById("source-line").textContent = "Data unavailable";
  }

  function validate(data) {
    const need = ["quarters", "hist", "annual", "inputs", "guidance", "peers", "sources", "layout"];
    const missing = need.filter((k) => !(k in data));
    if (missing.length) throw new Error(`model.json is missing: ${missing.join(", ")}.`);
    if (data.quarters.length !== 10) throw new Error("model.json must have 10 quarters.");
  }

  async function init() {
    try {
      const res = await fetch("data/model.json");
      if (!res.ok) throw new Error(`Server returned HTTP ${res.status} for data/model.json.`);
      const data = await res.json();
      validate(data);
      state.data = data;
      state.inputs = preset(0);
      recompute();
    } catch (err) {
      showError(err instanceof Error ? err.message : String(err));
      return;
    }
    document.getElementById("source-line").textContent =
      `Built from BNY's SEC filings: ${state.data.quarters[0]}–${state.data.quarters[FIRST_FORECAST - 1]} actuals, ` +
      `${state.data.quarters[FIRST_FORECAST]}–${state.data.quarters[9]} forecast.`;
    document.getElementById("status").hidden = true;
    wireControls();
    go(location.hash.slice(1) || "overview");
  }

  return { init, state };
})();

App.init();
