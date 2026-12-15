/*
 * BNY driver-based model: a line-for-line port of the Excel workbook's formulas.
 * Columns 0-4 are actuals (3Q25..3Q26), 5-9 forecasts (4Q26E..4Q27E), 10 FY2026E, 11 FY2027E.
 * Tested against the workbook's recalculated values (tests/fixtures/golden.json).
 * Works in the browser (window.BnyModel) and in Node (module.exports).
 */
"use strict";

(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BnyModel = factory();
})(typeof self !== "undefined" ? self : this, function () {
  const HIST = [0, 1, 2, 3, 4];
  const FCST = [5, 6, 7, 8, 9];
  const LAST = 4;
  const T4 = [1, 2, 3, 4]; // trailing four actual quarters: 4Q25..3Q26
  const FY26 = [2, 3, 4, 5]; // 1Q26, 2Q26, 3Q26, 4Q26E
  const FY27 = [6, 7, 8, 9];

  const sum = (xs) => xs.reduce((a, b) => a + b, 0);
  const avg = (xs) => sum(xs) / xs.length;
  const pick = (row, idx) => idx.map((i) => row[i]);
  const blank = () => new Array(12).fill(null);

  /** Build one row: hist(i) for actuals, fcst(i, row) for forecasts (row lets it read i-1). */
  function series(hist, fcst) {
    const row = blank();
    for (const i of HIST) row[i] = hist(i);
    for (const i of FCST) row[i] = fcst(i, row);
    return row;
  }

  function fy(row, kind) {
    const out = row.slice();
    const agg = { flow: sum, avg, stock: (xs) => xs[xs.length - 1] }[kind];
    if (agg) {
      out[10] = agg(pick(row, FY26));
      out[11] = agg(pick(row, FY27));
    }
    return out;
  }

  /** Default live inputs for a scenario (0 = Base, 1 = Bull, 2 = Bear). */
  function scenarioInputs(data, scenario) {
    const out = {};
    for (const inp of data.inputs) out[inp.key] = inp.values[scenario];
    return out;
  }

  function revenue(H, x, basis) {
    const r = {};
    const grow = (key, rate) => series((i) => H[key][i], (i, row) => row[i - 1] * (1 + x[rate]));
    const held = (histFn, factor = 1) => series(histFn, (i, row) => row[LAST] * factor);
    const runrate = (key, adj = 0) => series((i) => H[key][i], () => avg(pick(H[key], T4)) * (1 + adj));
    const orc = 1 + x.other_rate_chg;

    r.auca_consol = grow("auca_consol", "auca_g");
    r.auca_seg = grow("auca_seg", "auca_g");
    r.as_rate_consol = held((i) => (H.as_fee[i] * 4) / (H.auca_consol[i] * 100), 1 + x.as_rate_chg);
    r.as_rate_seg = held((i) => (H.as_fee[i] * 4) / (H.auca_seg[i] * 100), 1 + x.as_rate_chg);
    r.debt_serv = grow("debt_serv", "debt_g");
    const isTrail = sum(pick(H.is_fee, T4)) / avg(pick(H.debt_serv, T4)) / 100;
    r.is_rate = series((i) => (H.is_fee[i] * 4) / (H.debt_serv[i] * 100), () => isTrail * orc);
    r.clear_accts = grow("clear_accts", "accts_g");
    r.ws_rate = held((i) => (H.ws_fee[i] * 4000) / H.clear_accts[i], orc);
    r.pay_vol = grow("pay_vol", "payvol_g");
    r.pt_rate = held((i) => (H.pt_fee[i] * 1e6) / H.pay_vol[i], orc);
    r.collat = grow("collat", "collat_g");
    r.cc_rate = held((i) => (H.cc_fee[i] * 40) / H.collat[i], orc);
    r.aum = grow("aum", "aum_g");
    r.im_rate = held((i) => (H.im_fee[i] * 40) / H.aum[i], orc);
    r.aiea = grow("aiea", "aiea_g");
    r.nim = series((i) => H.nim[i], () => x.nim);

    r.as_fee = series((i) => H.as_fee[i], (i) => (basis === 1 ?
      (r.auca_consol[i] * 100 * r.as_rate_consol[i]) / 4 :
      (r.auca_seg[i] * 100 * r.as_rate_seg[i]) / 4));
    r.is_fee = series((i) => H.is_fee[i], (i) => (r.debt_serv[i] * 100 * r.is_rate[i]) / 4);
    r.ss_fx = runrate("ss_fx", x.fx_adj);
    r.ss_other = runrate("ss_other");
    r.ws_fee = series((i) => H.ws_fee[i], (i) => (r.clear_accts[i] * r.ws_rate[i]) / 4000);
    r.pt_fee = series((i) => H.pt_fee[i], (i) => (r.pay_vol[i] * r.pt_rate[i]) / 1e6);
    r.cc_fee = series((i) => H.cc_fee[i], (i) => (r.collat[i] * r.cc_rate[i]) / 40);
    r.mws_fx = runrate("mws_fx", x.fx_adj);
    r.mws_other = runrate("mws_other");
    r.im_fee = series((i) => H.im_fee[i], (i) => (r.aum[i] * r.im_rate[i]) / 40);
    r.perf_fee = runrate("perf_fee");
    r.dist_fee = runrate("dist_fee");
    r.iwm_other = runrate("iwm_other");
    r.other_seg_fee = runrate("other_seg_fee");
    r.inv_other = runrate("inv_other");
    r.nii = series((i) => H.nii[i], (i) => (r.aiea[i] * r.nim[i]) / 4);

    const add = (...keys) => r[keys[0]].map((_, i) => sum(keys.map((k) => r[k][i])));
    r.ss_total = add("as_fee", "is_fee", "ss_fx", "ss_other");
    r.mws_total = add("ws_fee", "pt_fee", "cc_fee", "mws_fx", "mws_other");
    r.iwm_total = add("im_fee", "perf_fee", "dist_fee", "iwm_other");
    r.fee_total = add("ss_total", "mws_total", "iwm_total", "other_seg_fee");
    r.total_rev = add("fee_total", "inv_other", "nii");
    return r;
  }

  function expenses(H, x, rev) {
    const e = {};
    const runrate = (key) => series((i) => H[key][i], () => avg(pick(H[key], T4)));
    e.fte = series((i) => H.fte[i], (i, row) => row[i - 1] * (1 + x.fte_g));
    e.cost_fte = series((i) => (H.staff[i] * 1000) / H.fte[i], (i, row) => row[i - 1] * (1 + x.wage_g));
    const subTrail = sum(pick(H.subcust, T4)) / sum(pick(rev.as_fee, T4));
    e.subcust_pct = series((i) => H.subcust[i] / rev.as_fee[i], () => subTrail);
    const distTrail = sum(pick(H.dist_exp, T4)) / sum(pick(rev.im_fee, T4));
    e.dist_pct = series((i) => H.dist_exp[i] / rev.im_fee[i], () => distTrail);
    e.staff = series((i) => H.staff[i], (i) => (e.fte[i] * e.cost_fte[i]) / 1000);
    e.software = series((i) => H.software[i], (i, row) => row[i - 1] * (1 + x.software_g));
    e.prof = series((i) => H.prof[i], (i, row) => row[i - 1] * (1 + x.prof_g));
    e.subcust = series((i) => H.subcust[i], (i) => e.subcust_pct[i] * rev.as_fee[i]);
    e.occupancy = runrate("occupancy");
    e.dist_exp = series((i) => H.dist_exp[i], (i) => e.dist_pct[i] * rev.im_fee[i]);
    for (const k of ["bizdev", "bank_assess", "amort", "other_exp"]) e[k] = runrate(k);
    const lines = ["staff", "software", "prof", "subcust", "occupancy", "dist_exp", "bizdev",
      "bank_assess", "amort", "other_exp"];
    e.total_exp = e.staff.map((_, i) => sum(lines.map((k) => e[k][i])));
    return e;
  }

  function pnl(H, x, rev, exp) {
    const p = {};
    p.fee_rev = rev.fee_total.slice();
    p.inv_other = rev.inv_other.slice();
    p.nii = rev.nii.slice();
    p.total_rev = rev.total_rev.slice();
    p.provision = series((i) => H.total_rev_rep[i] - H.total_exp_rep[i] - H.pretax[i], () => x.provision);
    p.total_exp = exp.total_exp.slice();
    p.pretax = p.total_rev.map((v, i) => (i < 10 ? v - p.provision[i] - p.total_exp[i] : null));
    p.tax = series((i) => H.tax[i], (i) => p.pretax[i] * x.tax_rate);
    p.ni = p.pretax.map((v, i) => (i < 10 ? v - p.tax[i] : null));
    p.nci = series((i) => H.nci[i], () => 0);
    p.pref = series((i) => H.pref[i], () => avg(pick(H.pref, T4)));
    p.ni_common = p.ni.map((v, i) => (i < 10 ? v + p.nci[i] + p.pref[i] : null));
    p.dil_shares = series((i) => H.dil_shares[i], (i, row) => row[i - 1] * (1 + x.share_g));
    return p;
  }

  const RATIOS = {
    eps: (p, i) => (p.ni_common[i] * 1000) / p.dil_shares[i],
    tax_rate: (p, i) => p.tax[i] / p.pretax[i],
    fee_mix: (p, i) => p.fee_rev[i] / p.total_rev[i],
    margin: (p, i) => p.pretax[i] / p.total_rev[i],
    eff: (p, i) => p.total_exp[i] / p.total_rev[i],
  };

  /** Apply FY columns per the layout's row kinds, then fill ratio rows for all 12 columns. */
  function finish(rows, layout) {
    const out = {};
    for (const row of layout) {
      if (!row.key || !rows[row.key]) continue;
      out[row.key] = fy(rows[row.key], row.kind);
    }
    return out;
  }

  function checks(data, rev, exp, p) {
    const H = {};
    for (const [k, v] of Object.entries(data.hist)) H[k] = v.values;
    const A = (k) => data.annual[k].value;
    const out = [];
    data.quarters.slice(0, 5).forEach((q, i) => {
      out.push([`${q} total revenue: sum of driver lines = reported`, rev.total_rev[i], H.total_rev_rep[i], 0.5]);
      out.push([`${q} fee revenue: sum of segment lines = reported`, rev.fee_total[i], H.fee_total_rep[i], 0.5]);
      out.push([`${q} noninterest expense: sum of lines = reported`, exp.total_exp[i], H.total_exp_rep[i], 0.5]);
      out.push([`${q} net income to common: rebuilt = reported`, p.ni_common[i], H.ni_common_rep[i], 0.5]);
      out.push([`${q} diluted EPS: rebuilt = reported`, p.eps[i], H.eps_rep[i], 0.005]);
    });
    out.push(["3Q26 NII = 10-Q XBRL", rev.nii[4], A("q3_nii_10q"), 0.5]);
    out.push(["3Q26 noninterest expense = 10-Q XBRL", exp.total_exp[4], A("q3_exp_10q"), 0.5]);
    out.push(["3Q26 net income to common = 10-Q XBRL", p.ni_common[4], A("q3_nic_10q"), 0.5]);
    out.push(["3Q26 diluted EPS = 10-Q XBRL", p.eps[4], A("q3_eps_10q"), 0.005]);
    out.push(["FY2025 revenue: 9M25 + 4Q25 = 10-K XBRL", A("nm25_rev") + rev.total_rev[1], A("fy25_rev"), 0.5]);
    return out.map(([label, model, ref, tol]) =>
      ({ label, model, ref, diff: model - ref, tol, pass: Math.abs(model - ref) <= tol }));
  }

  function guidance(data, p) {
    const g = Object.fromEntries(data.guidance.map((x) => [x.key, x.value]));
    const A = (k) => data.annual[k].value;
    const line = (label, fy25, fy26, lo, hi) => {
      const growth = fy26 / fy25 - 1;
      return { label, fy25, fy26, growth, lo, hi,
        status: growth < lo ? "Below" : growth > hi ? "Above" : "Within" };
    };
    const rev = line("Total revenue", A("fy25_rev"), p.total_rev[10], g.g_rev_lo, g.g_rev_hi);
    const nii = line("Net interest income", A("fy25_nii"), p.nii[10], g.g_nii - 0.005, g.g_nii + 0.005);
    const exp = line("Total noninterest expense", A("fy25_exp"), p.total_exp[10], g.g_exp_lo, g.g_exp_hi);
    return { lines: [rev, nii, exp], operatingLeverage: rev.growth - exp.growth };
  }

  /**
   * Run the model.
   * @param {object} data  web/data/model.json
   * @param {object} x     live inputs keyed by driver (see scenarioInputs)
   * @param {number} basis 1 = consolidated AUC/A, 2 = Securities Services segment AUC/A
   */
  function compute(data, x, basis = 1) {
    const H = {};
    for (const [k, v] of Object.entries(data.hist)) H[k] = v.values;
    const rev = revenue(H, x, basis);
    const exp = expenses(H, x, rev);
    const raw = pnl(H, x, rev, exp);
    const p = finish(raw, data.layout.pnl);
    for (const [k, f] of Object.entries(RATIOS)) p[k] = p.total_rev.map((_, i) => f(p, i));
    const result = {
      revenue: finish(rev, data.layout.revenue),
      expenses: finish(exp, data.layout.expenses),
      pnl: p,
    };
    result.expenses.exp_per_fte = result.expenses.total_exp.map((v, i) =>
      (i < 10 ? (v * 4000) / result.expenses.fte[i] : null));
    result.checks = checks(data, result.revenue, result.expenses, p);
    result.peers = data.peers.map((peer) => (peer.fee * 4 * 10) / peer.auca);
    result.guidance = guidance(data, p);
    return result;
  }

  return { compute, scenarioInputs, SCENARIOS: ["Base", "Bull", "Bear"] };
});
