"""Regression checks for the backend-owned gateway connection state."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from custom_components.eltako.core.websocket import _get_configured_gateways, _is_gateway_connected


class TestGatewayConnectionStatus(unittest.TestCase):
    def _gateway(self, active):
        return SimpleNamespace(
            _bus=SimpleNamespace(is_active=lambda: active), dev_name="Test gateway", dev_id=1,
            dev_type="fam-usb", config_entry_id="entry", unique_id="gateway-1",
            baud_rate=9600, serial_path="/dev/test", base_id=bytes.fromhex("FF010203"),
            model="test", is_auto_reconnect_enabled=True, message_delay=0.01,
            reconnect_timeout=10, bus_gateway_id=None, native_protocol="ESP2", is_simulated=False,
        )

    def test_active_bus_is_reported_as_connected(self):
        gateway = self._gateway(True)
        self.assertTrue(_is_gateway_connected(gateway))
        with patch("custom_components.eltako.core.websocket.get_gateways", return_value=[gateway]):
            result = _get_configured_gateways(SimpleNamespace(data={}))
        self.assertEqual(result[0]["connection"], "True")

    def test_inactive_bus_is_reported_as_disconnected(self):
        gateway = self._gateway(False)
        self.assertFalse(_is_gateway_connected(gateway))
        with patch("custom_components.eltako.core.websocket.get_gateways", return_value=[gateway]):
            result = _get_configured_gateways(SimpleNamespace(data={}))
        self.assertEqual(result[0]["connection"], "False")

    def test_connection_does_not_depend_on_last_telegram_timestamp(self):
        gateway = self._gateway(True)
        gateway.last_message_received_at = None
        with patch("custom_components.eltako.core.websocket.get_gateways", return_value=[gateway]):
            result = _get_configured_gateways(SimpleNamespace(data={}))
        self.assertEqual(result[0]["connection"], "True")


if __name__ == "__main__":
    unittest.main()
