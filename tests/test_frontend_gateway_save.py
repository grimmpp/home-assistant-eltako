"""Regression checks for the gateway editor save path."""
import os
import unittest


OVERVIEW = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "custom_components", "eltako", "frontend", "pages", "overview.js",
)


class TestFrontendGatewaySave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(OVERVIEW, encoding="utf-8") as handle:
            cls.source = handle.read()

    def test_saving_does_not_trigger_a_serial_port_probe(self):
        marker = "Do not scan every serial port again as part of saving."
        self.assertIn(marker, self.source)
        save_block = self.source[self.source.index("root.getElementById(\"gateway-save\")"):
                                 self.source.index("root.getElementById(\"gateway-save\")") + 2400]
        self.assertIn("ctx.state.gatewayForm = null;", save_block)
        self.assertNotIn("ctx.api.call(WS.GATEWAY_FORM)", save_block)
        self.assertIn("void ctx.loadIntegrationInfo()", save_block)
        self.assertNotIn("await ctx.loadIntegrationInfo()", save_block)
        self.assertIn("ctx.state.gatewaySaving = true", save_block)
        self.assertIn("Applying gateway settings", self.source)

    def test_removing_a_gateway_still_refreshes_the_form(self):
        start = self.source.index("root.querySelectorAll(\"button[data-remove-gateway]\")")
        remove_block = self.source[start:start + 900]
        self.assertIn("ctx.api.call(WS.GATEWAY_FORM)", remove_block)

    def test_gateway_table_separates_address_from_connection_state(self):
        self.assertIn("Serial port/IP address", self.source)
        self.assertIn('["Connection", `<span class="mono">${escapeHtml(gateway.connection)}',
                      self.source)

    def test_gateway_connection_state_is_refreshed_with_integration_info(self):
        self.assertIn("refreshMs: 5000", self.source)
        self.assertIn("ctx.loadIntegrationInfo()", self.source)
        self.assertNotIn("last_message_received", self.source)

    def test_gateway_type_selector_uses_backend_display_names(self):
        self.assertIn("label: t.display_name || t.device_type", self.source)
        self.assertIn("value: t.device_type", self.source)


if __name__ == "__main__":
    unittest.main()
