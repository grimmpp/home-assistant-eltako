"""Known live telegrams offer a direct Home Assistant entity link."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

from tests.frontend_dom_stub import DOM_STUB

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(REPO, "custom_components", "eltako", "frontend")
NODE = shutil.which("node")

SCRIPT = DOM_STUB + r"""
const { page } = await import(`${process.argv[2]}/pages/telegrams.js`);
globalThis.window = { eltakoStandalone: false, dispatchEvent: () => {} };
globalThis.history = { pushed: null, pushState(_state, _title, path) { this.pushed = path; } };
globalThis.CustomEvent = class { constructor(type, init = {}) { this.type = type; Object.assign(this, init); } };

const ctx = {
  state: {
    telegrams: [
      { seq: 1, timestamp: '2026-08-10T09:00:00Z', direction: 'incoming', gateway_id: 1,
        gateway_name: 'FAM-USB', known: true, device_name: 'Kitchen light', entity_ids: ['light.kitchen_light'],
        address: 'FF-EE-DD-CC', local_address: null, eep: 'F6-02-01', msg_type: 'RPS',
        ha_device_id: 'device-registry-id',
        data: '50 00', raw: '', decoded: null, simulated: false, rssi_dbm: -70 },
      { seq: 2, timestamp: '2026-08-10T09:00:01Z', direction: 'incoming', gateway_id: 1,
        gateway_name: 'FAM-USB', known: false, entity_ids: [], address: 'FF-EE-DD-CE',
        local_address: null, eep: null, msg_type: 'RPS', data: '00 00', raw: '', decoded: null,
        simulated: false, rssi_dbm: -71 },
    ],
    logInfo: { enabled: true }, telegramFilter: '', gatewayFilter: 'all', directionFilter: 'all',
    onlyUnknown: false, paused: false, sendForm: null, unknownDetails: null, statistics: { unknown_devices: [] },
  },
};

const root = parseHtml(page.render(ctx));
const link = root.querySelector('button[data-ha-device="device-registry-id"]');
const entityLink = root.querySelector('button[data-ha-entity="light.kitchen_light"]');
const unknownLink = root.querySelector('button[data-ha-device="unknown-device"]');
page.afterRender(ctx, root);
await link.click();
console.log(JSON.stringify({
  text: link.textContent,
  path: history.pushed,
  hasEntityLink: Boolean(entityLink),
  unknownHasLink: Boolean(unknownLink),
}));
"""


@unittest.skipUnless(NODE, "node is not installed")
class TestTelegramEntityLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "telegram_entity_link.mjs")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(SCRIPT)
            result = subprocess.run([NODE, path, FRONTEND], capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise AssertionError(f"node failed:\n{result.stderr}")
        cls.result = json.loads(result.stdout)

    def test_known_device_opens_complete_home_assistant_device(self):
        self.assertEqual("open in HA", self.result["text"])
        self.assertEqual("/config/devices/device/device-registry-id", self.result["path"])
        self.assertFalse(self.result["hasEntityLink"])

    def test_unknown_telegram_has_no_entity_link(self):
        self.assertFalse(self.result["unknownHasLink"])
