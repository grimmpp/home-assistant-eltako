// Unit tests of lib/shell.js - run with: node --test custom_components/eltako/frontend/tests/
import test from "node:test";
import assert from "node:assert/strict";

import { NAV_GROUPS, navGroupsFor, normalizeAddOptions, resolveMenuPosition } from "../lib/shell.js";

const pages = (...ids) => ids.map((id) => ({ id }));

test("expert groups follow spec 2.3 order", () => {
  assert.deepEqual(NAV_GROUPS.map((g) => g.label), ["Operate", "Diagnose", "Tools", "System"]);
  assert.deepEqual(NAV_GROUPS[0].pages, ["overview", "devices", "buses", "control", "configurations"]);
  assert.deepEqual(NAV_GROUPS[1].pages, ["telegrams", "radio", "reception", "statistics", "logs"]);
});

test("groups without a visible page are hidden", () => {
  // Tests hidden (enable_test_page off) and Simulation absent -> no Tools group
  const groups = navGroupsFor(pages("overview", "devices", "telegrams", "settings", "help", "about"));
  assert.deepEqual(groups.map((g) => g.id), ["operate", "diagnose", "system"]);
  assert.deepEqual(groups[0].pages.map((p) => p.id), ["overview", "devices"]);
});

test("standalone-only pages appear only when present", () => {
  const ha = navGroupsFor(pages("overview", "devices"));
  assert.deepEqual(ha[0].pages.map((p) => p.id), ["overview", "devices"]);
  const standalone = navGroupsFor(pages("configurations", "control", "devices", "overview"));
  assert.deepEqual(standalone[0].pages.map((p) => p.id), ["overview", "devices", "control", "configurations"]);
});

test("a page missing from NAV_GROUPS is never dropped", () => {
  const groups = navGroupsFor(pages("overview", "brand-new"));
  assert.equal(groups.at(-1).id, "more");
  assert.deepEqual(groups.at(-1).pages.map((p) => p.id), ["brand-new"]);
});

test("menu position: browser value wins, backend setting next, default top", () => {
  assert.equal(resolveMenuPosition(null, {}), "top");
  assert.equal(resolveMenuPosition(null, undefined), "top");
  assert.equal(resolveMenuPosition(null, { ui_menu_position: "side" }), "side");
  assert.equal(resolveMenuPosition("top", { ui_menu_position: "side" }), "top");
  assert.equal(resolveMenuPosition("side", { ui_menu_position: "top" }), "side");
  assert.equal(resolveMenuPosition("bottom", { ui_menu_position: "bogus" }), "top");
});

test("openAdd options are normalized without losing prefill", () => {
  assert.deepEqual(normalizeAddOptions(), {
    product: null, address: "", gatewayId: null,
    suggestion: { eep: "", platform: "", name: "" }, wizard: null,
  });
  const bus = normalizeAddOptions({ address: "00-00-00-24", gatewayId: "4", wizard: "series14",
                                    suggestion: { eep: "M5-38-08", platform: "light" } });
  assert.equal(bus.gatewayId, 4);
  assert.equal(bus.address, "00-00-00-24");
  assert.deepEqual(bus.suggestion, { eep: "M5-38-08", platform: "light", name: "" });
  assert.equal(normalizeAddOptions({ gatewayId: 0 }).gatewayId, 0);
  assert.equal(normalizeAddOptions({ gatewayId: "x" }).gatewayId, null);
});
