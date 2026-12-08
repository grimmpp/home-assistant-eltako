"""Regression tests for gateways without an explicit message delay."""

from unittest import TestCase, mock

from eltakobus.util import AddressExpression

from custom_components.eltako.const import DEFAULT_GATEWAY_MESSAGE_DELAY, GatewayDeviceType
from custom_components.eltako.core.gateway import EnOceanGateway
from tests.mocks import DEFAULT_GENERAL_SETTINGS, ConfigEntryMock, HassMock


class TestGatewayMessageDelayDefault(TestCase):
    def _gateway(self, message_delay):
        with mock.patch.object(EnOceanGateway, '_init_bus', return_value=None), \
             mock.patch.object(EnOceanGateway, '_register_device', return_value=None), \
             mock.patch.object(EnOceanGateway, 'add_connection_state_changed_handler',
                               return_value=None):
            return EnOceanGateway(
                DEFAULT_GENERAL_SETTINGS, HassMock(), 1,
                GatewayDeviceType.GatewayEltakoFGW14USB, '/dev/ttyUSB0', 57600,
                5100, AddressExpression.parse('FF-AA-80-00'), 'FGW14-USB',
                message_delay=message_delay, config_entry=ConfigEntryMock())

    def test_missing_message_delay_uses_the_schema_default(self):
        self.assertEqual(
            self._gateway(None)._message_delay, DEFAULT_GATEWAY_MESSAGE_DELAY)

    def test_explicit_message_delay_is_preserved_including_zero(self):
        self.assertEqual(self._gateway(0.05)._message_delay, 0.05)
        self.assertEqual(self._gateway(0)._message_delay, 0)
