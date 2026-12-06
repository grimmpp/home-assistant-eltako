"""A v1 YAML gateway without message_delay must not hand None to the serial thread."""

from unittest import TestCase, mock

from eltakobus.util import AddressExpression

from tests.mocks import DEFAULT_GENERAL_SETTINGS, ConfigEntryMock, HassMock
from custom_components.eltako.const import DEFAULT_GATEWAY_MESSAGE_DELAY, GatewayDeviceType
from custom_components.eltako.core.gateway import EnOceanGateway


class TestGatewayMessageDelayDefault(TestCase):
    def _gateway(self, message_delay):
        # Same isolation as tests.mocks.GatewayMock: no serial bus, no registry, no handlers.
        with mock.patch.object(EnOceanGateway, '_init_bus', return_value=None), \
             mock.patch.object(EnOceanGateway, '_register_device', return_value=None), \
             mock.patch.object(EnOceanGateway, 'add_connection_state_changed_handler',
                               return_value=None):
            return EnOceanGateway(DEFAULT_GENERAL_SETTINGS, HassMock(), 1,
                                  GatewayDeviceType.GatewayEltakoFGW14USB, '/dev/ttyUSB0', 57600,
                                  5100, AddressExpression.parse('FF-9A-18-00'), 'FGW14-USB',
                                  message_delay=message_delay, config_entry=ConfigEntryMock())

    def test_missing_message_delay_uses_the_schema_default(self):
        self.assertEqual(self._gateway(None)._message_delay, DEFAULT_GATEWAY_MESSAGE_DELAY)

    def test_configured_message_delay_is_kept(self):
        self.assertEqual(self._gateway(0.05)._message_delay, 0.05)
        self.assertEqual(self._gateway(0)._message_delay, 0)
