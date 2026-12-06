// Unit tests of lib/wizards/catalog.js and the Add routing of lib/shell.js
import test from "node:test";
import assert from "node:assert/strict";

import { flattenCatalog, formatAddress, isSeries14, parseAddress, routeOf, searchCatalog,
         suggestSenderId, wirelessActuators } from "../lib/wizards/catalog.js";
import { normalizeAddOptions, routeAdd } from "../lib/shell.js";

const FORM = {
  platforms: [
    { platform: "light", label: "Light", device_types: [
      { value: "FSR61NP-230V|A5-38-08", hw_type: "FSR61NP-230V", description: "switch actuator", eep: "M5-38-08", sender_eep: "A5-38-08" },
      { value: "FSR14_2x|M5-38-08", hw_type: "FSR14_2x", description: "2 channel", eep: "M5-38-08", sender_eep: "A5-38-08" },
      { value: "FD2G14|A5-38-08", hw_type: "FD2G14", description: "DALI", eep: "A5-38-08", sender_eep: "A5-38-08" },
    ] },
    { platform: "cover", label: "Cover", device_types: [
      { value: "FSB61NP-230V|G5-3F-7F", hw_type: "FSB61NP-230V", description: "shutter", eep: "G5-3F-7F", sender_eep: "H5-3F-7F" },
    ] },
    { platform: "binary_sensor", label: "Binary sensor", device_types: [
      { value: "FT55|F6-02-01", hw_type: "FT55", description: "push button", eep: "F6-02-01" },
      { value: "A5-14 sensor|A5-14-09", hw_type: "A5-14 sensor", description: "window", eep: "A5-14-09" },
    ] },
  ],
};

test("series 14 is recognised from the type name", () => {
  for (const hw of ["FSR14_2x", "FD2G14", "F2L14", "FHK14", "FTS14EM", "DSZ14DRS", "F4SR14-LED", "FWG14MS"]) {
    assert.equal(isSeries14({ hw_type: hw }), true, hw);
  }
  for (const hw of ["FSR61NP-230V", "FSB71", "FUA12-230V", "FT55", "A5-14 sensor", "FSR70S"]) {
    assert.equal(isSeries14({ hw_type: hw }), false, hw);
  }
  // a backend category wins (spec 16.2)
  assert.equal(isSeries14({ hw_type: "FSR14_2x", category: "light" }), false);
});

test("routing of catalog entries (spec 5.1)", () => {
  const entries = flattenCatalog(FORM);
  const route = (hw) => routeOf(entries.find((e) => e.hw_type === hw));
  assert.equal(route("FSR61NP-230V"), "wireless_actuator");
  assert.equal(route("FSB61NP-230V"), "wireless_actuator");
  assert.equal(route("FSR14_2x"), "series14");
  assert.equal(route("FT55"), "sensor");
  assert.deepEqual(wirelessActuators(entries).map((e) => e.hw_type), ["FSB61NP-230V", "FSR61NP-230V"]);
});

test("search matches type, description and EEP, type prefix first", () => {
  const entries = flattenCatalog(FORM);
  assert.deepEqual(searchCatalog(entries, "fsr").map((e) => e.hw_type), ["FSR14_2x", "FSR61NP-230V"]);
  assert.deepEqual(searchCatalog(entries, "shutter").map((e) => e.hw_type), ["FSB61NP-230V"]);
  assert.deepEqual(searchCatalog(entries, "F6-02").map((e) => e.hw_type), ["FT55"]);
  assert.deepEqual(searchCatalog(entries, "", { platforms: ["cover"] }).map((e) => e.hw_type), ["FSB61NP-230V"]);
});

test("addresses parse and format", () => {
  assert.equal(parseAddress("ff-80-12-00"), 0xFF801200);
  assert.equal(parseAddress("FF-80-12"), null);
  assert.equal(formatAddress(0xFF801201), "FF-80-12-01");
});

test("sender suggestion: base id + free offset 1..127, bus 00-00-B0-xx (spec 17.1)", () => {
  assert.equal(suggestSenderId("05-12-9A-10", "FF-80-12-00", []), "FF-80-12-01");
  const used = [{ address: "05-12-9A-11", sender: { id: "FF-80-12-01" } }, { address: "FF-80-12-02" }];
  assert.equal(suggestSenderId("05-12-9A-10", "FF-80-12-00", used), "FF-80-12-03");
  assert.equal(suggestSenderId("00-00-00-24", null, []), "00-00-B0-24");
  assert.equal(suggestSenderId("00-00-00-24", null, [{ sender: { id: "00-00-B0-24" } }]), "00-00-B0-01");
  assert.equal(suggestSenderId("05-12-9A-10", null, []), "");
  const full = Array.from({ length: 127 }, (_, i) => ({ sender: { id: formatAddress(0xFF801200 + i + 1) } }));
  assert.equal(suggestSenderId("05-12-9A-10", "FF-80-12-00", full), "", "offsets 1..127 only");
});

test("openAdd routing: plain entry opens the dialog, prefilled hand-overs keep the v2.2.4 form", () => {
  assert.equal(routeAdd(normalizeAddOptions({})), "dialog");
  assert.equal(routeAdd(normalizeAddOptions({ address: "FE-F1-4A-2B",
    suggestion: { eep: "F6-02-01", platform: "binary_sensor", name: "FT55" } })), "form");
  assert.equal(routeAdd(normalizeAddOptions({ address: "00-00-00-24", gatewayId: 4, wizard: "series14",
    suggestion: { eep: "M5-38-08", platform: "light" } })), "form");
});
