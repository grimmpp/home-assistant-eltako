"""The product search in the Add wizard must narrow the rendered list immediately."""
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
const { AddWizard } = await import(`${process.argv[2]}/lib/wizards/add_wizard.js`);

const form = {
  platforms: [{ platform: 'sensor', label: 'Sensor', fields: [], device_types: [
    { value: 'temperature', hw_type: 'Temperature sensor', label: 'Temperature sensor',
      description: 'temperature', eep: 'A5-10-03' },
    { value: 'humidity', hw_type: 'Humidity sensor', label: 'Humidity sensor',
      description: 'humidity', eep: 'A5-04-01' },
  ] }],
  gateways: [{ id: 1, name: 'FAM14', type: 'fam14', base_id: 'FF-AA-80-00' }],
};
const outlet = parseHtml('<div id="wizard-outlet"></div>');
const context = { state: {}, api: {
  lastError: null,
  async call(type) {
    if (type === 'eltako/devices/form') return form;
    if (type === 'eltako/devices/list') return { devices: [] };
    if (type === 'eltako/telegram_log/recent') return { telegrams: [] };
    return {};
  },
}, isBusy: () => false, busyReason: () => '', refreshActivity: async () => {} };
const host = {
  context: () => context,
  outlet: () => outlet,
  legacy: () => {},
  openGatewayWizard: () => {},
  applyBusyLocks: () => {},
  reloadPage: async () => {},
};
const wizard = new AddWizard(host);
await wizard.open('sensor', { step: 1 });
const input = outlet.querySelector('input[data-wz-field="query"]');
const before = outlet.querySelectorAll('#wz-sensors button[data-wz-action="select-product"]').length;
input.value = 'humidity';
await Promise.all((outlet.listeners.input || []).map((listener) => listener({ target: input })));
const after = outlet.querySelectorAll('#wz-sensors button[data-wz-action="select-product"]').length;
console.log(JSON.stringify({ before, after, query: wizard.s.query,
  labels: outlet.querySelectorAll('#wz-sensors button').map((button) => button.textContent) }));
"""


@unittest.skipUnless(NODE, "node is not installed")
class TestWizardProductFilter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "wizard_filter.mjs")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(SCRIPT)
            result = subprocess.run([NODE, path, FRONTEND], capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise AssertionError(f"node failed:\n{result.stderr}")
        cls.result = json.loads(result.stdout)

    def test_typing_reduces_the_list_immediately(self):
        self.assertEqual(2, self.result["before"])
        self.assertEqual(1, self.result["after"])
        self.assertEqual("humidity", self.result["query"])
        self.assertIn("Humidity sensor", self.result["labels"][0])

