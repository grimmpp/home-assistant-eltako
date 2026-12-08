"""The bulk gateway action must use the same backend as the per-device picker."""
import os
import unittest


class TestFrontendBulkSenderProgramming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "custom_components", "eltako", "frontend", "pages", "devices_config.js",
        )
        with open(path, encoding="utf-8") as handle:
            cls.source = handle.read()

    def test_bulk_programming_uses_the_per_device_backend_operation(self):
        start = self.source.index("data-program-gateway")
        block = self.source[start:self.source.index("// which gateway switches", start)]
        self.assertIn("WS.DEVICE_SENDER_GATEWAY", block)
        self.assertNotIn("WS.BUS_PROGRAM_GATEWAY", block)
        self.assertIn("result.buses", block)

    def test_bulk_programming_reports_partial_failures(self):
        self.assertIn("WARNING: Not all senders were programmed", self.source)
        self.assertIn("already_taught_in", self.source)
        self.assertIn("failed/skipped", self.source)

    def test_bus_can_set_the_default_controller_with_the_same_verification(self):
        self.assertIn('data-default-controller=', self.source)
        self.assertIn('button[data-default-controller]', self.source)
        self.assertIn('Default controller:', self.source)
        self.assertIn('Missing sender entries are taught in', self.source)

    def test_bus_gateways_are_valid_programming_targets(self):
        self.assertIn('const programTargets = gateways;', self.source)
        self.assertIn('00-00-B0-xx', self.source)


if __name__ == "__main__":
    unittest.main()
