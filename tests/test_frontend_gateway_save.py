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

    def test_edit_form_is_a_modal_with_a_backend_base_id_read_action(self):
        self.assertIn('renderModal({ title: `Edit gateway', self.source)
        self.assertIn('id="gateway-read-base-id"', self.source)
        self.assertIn('WS.GATEWAY_READ_BASE_ID', self.source)
        self.assertIn('Reads the value from the connected gateway or its bus FAM14.', self.source)

    def test_changing_bus_assignment_resolves_the_base_id_in_the_backend(self):
        self.assertIn('WS.GATEWAY_BUS_BASE_ID', self.source)
        self.assertIn('data-field="bus_gateway_id"', self.source)
        self.assertIn('editor.values.base_id = result.base_id', self.source)
        self.assertIn('base_id_inherited', self.source)
        self.assertIn('sender_address_offset', self.source)
        self.assertIn('sender_address_offset_inherited', self.source)


if __name__ == "__main__":
    unittest.main()
