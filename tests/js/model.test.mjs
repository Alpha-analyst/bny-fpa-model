// Checks the browser model engine against values the Excel workbook recalculates to.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const root = new URL("../../", import.meta.url);
const Model = require(new URL("web/js/model.js", root).pathname);
const data = JSON.parse(readFileSync(new URL("web/data/model.json", root)));
const golden = JSON.parse(readFileSync(new URL("tests/fixtures/golden.json", root)));

const REL_TOL = 1e-9;

function close(actual, expected, where) {
  if (expected === null) return; // blank in the workbook
  assert.ok(Number.isFinite(actual), `${where}: expected ${expected}, got ${actual}`);
  const tol = REL_TOL * Math.max(1, Math.abs(expected));
  assert.ok(Math.abs(actual - expected) <= tol, `${where}: expected ${expected}, got ${actual}`);
}

for (const scenario of [0, 1, 2]) {
  for (const basis of [1, 2]) {
    const name = `s${scenario + 1}b${basis}`;
    test(`${name}: every line, check and peer rate matches the workbook`, () => {
      const out = Model.compute(data, Model.scenarioInputs(data, scenario), basis);
      const g = golden[name];
      for (const section of ["revenue", "expenses", "pnl"]) {
        for (const [key, values] of Object.entries(g[section])) {
          assert.ok(out[section][key], `${section}.${key} missing`);
          values.forEach((v, i) => close(out[section][key][i], v, `${name} ${section}.${key}[${i}]`));
        }
      }
      assert.equal(out.checks.length, 30);
      g.checks.forEach(([model, ref, status], i) => {
        close(out.checks[i].model, model, `${name} check ${i + 1} model`);
        close(out.checks[i].ref, ref, `${name} check ${i + 1} ref`);
        assert.equal(out.checks[i].pass ? "PASS" : "FAIL", status, `${name} check ${i + 1}`);
      });
      g.peers.forEach((v, i) => close(out.peers[i], v, `${name} peer ${i}`));
    });
  }
}

test("editing one driver changes the forecast but not the actuals", () => {
  const base = Model.scenarioInputs(data, 0);
  const a = Model.compute(data, base, 1);
  const b = Model.compute(data, { ...base, nim: base.nim + 0.001 }, 1);
  assert.equal(a.pnl.eps[4], b.pnl.eps[4]);
  assert.ok(b.pnl.eps[11] > a.pnl.eps[11]);
  assert.ok(b.checks.every((c) => c.pass));
});
