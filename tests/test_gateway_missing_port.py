"""A gateway whose device file does not exist (wrong port, placeholder of an import).

Started on a missing file the library retries every 10 seconds and logs a full traceback each
time - 10,000 of them in one day on a test installation. The gateway now stays stopped, warns
once, looks for the file every minute and connects when it appears.
"""
import os
import tempfile
from unittest import TestCase, mock

import yaml

from custom_components.eltako.config import config_check
from custom_components.eltako.const import DATA_ELTAKO, ELTAKO_CONFIG
from custom_components.eltako.core import gateway as gateway_module
from custom_components.eltako.core.gateway import (AddressExpression, ConfigEntry, DOMAIN,
                                                   EnOceanGateway, GatewayDeviceType, asyncio)
from tests.mocks import DEFAULT_GENERAL_SETTINGS, HassMock

MISSING = "/dev/ttyUSB-imported-4"


def make_gateway(serial_path, dev_type=GatewayDeviceType.GatewayEltakoFAM14):
    conf = ConfigEntry(version=1, minor_version=0, domain=DOMAIN, title="gateway", data={},
                       source=None, options=None, unique_id=None, discovery_keys=[],
                       subentries_data=None)
    with mock.patch.object(EnOceanGateway, '_register_device'), \
         mock.patch.object(EnOceanGateway, '_init_bus'), \
         mock.patch.object(EnOceanGateway, 'add_connection_state_changed_handler'), \
         mock.patch.object(asyncio, 'get_event_loop', return_value=None):
        gw = EnOceanGateway(DEFAULT_GENERAL_SETTINGS, HassMock(), dev_id=4, dev_type=dev_type,
                            serial_path=serial_path, baud_rate=57600, port=5100,
                            base_id=AddressExpression.parse('FF-A4-27-00'), dev_name="GW",
                            config_entry=conf)
    gw._bus = mock.MagicMock()
    return gw


class TestMissingDeviceFile(TestCase):

    def test_a_missing_device_file_does_not_start_the_bus(self):
        gw = make_gateway(MISSING)
        with self.assertLogs('eltako', level='WARNING') as logs:
            self.assertFalse(gw._start_bus())
            self.assertFalse(gw._start_bus())
        gw._bus.start.assert_not_called()
        self.assertEqual(len(logs.records), 1, "warned once, not on every attempt")
        self.assertIn(MISSING, logs.output[0])

    def test_the_bus_starts_once_the_file_exists(self):
        with tempfile.NamedTemporaryFile(dir="/tmp") as f:
            gw = make_gateway(MISSING)
            with mock.patch.object(gateway_module.os.path, 'exists', return_value=False):
                self.assertFalse(gw._start_bus())
            gw._attr_serial_path = f.name
            with mock.patch.object(gateway_module.os.path, 'exists', return_value=True):
                self.assertTrue(gw._start_bus())
        gw._bus.start.assert_called_once()

    def test_setup_watches_the_port_and_stops_when_it_is_found(self):
        gw = make_gateway(MISSING)
        unsub = mock.Mock()
        with mock.patch.object(gateway_module, 'async_track_time_interval',
                               return_value=unsub) as track, \
             mock.patch.object(gateway_module, 'async_dispatcher_connect'):
            gw.hass.services = mock.Mock()
            asyncio.run(gw.async_setup())
            track.assert_called_once()
            check = track.call_args.args[1]
            check()                                  # still missing
            gw._bus.start.assert_not_called()
            unsub.assert_not_called()
            with mock.patch.object(gateway_module.os.path, 'exists', return_value=True):
                check()                              # plugged in
        gw._bus.start.assert_called_once()
        unsub.assert_called_once()

    def test_unload_of_a_never_started_bus_does_not_join(self):
        gw = make_gateway(MISSING)
        gw.dispatcher_disconnect_handle = mock.Mock()
        gw.unload()
        gw._bus.stop.assert_called_once()
        gw._bus.join.assert_not_called()

    def test_network_and_simulated_gateways_are_not_checked(self):
        self.assertIsNone(make_gateway("simulator-1")._missing_device_file())
        self.assertIsNone(make_gateway("socket://10.0.0.5:5100")._missing_device_file())
        self.assertIsNone(make_gateway("10.0.0.5", GatewayDeviceType.LAN_ESP2)._missing_device_file())


class TestConfigCheckReportsTheMissingPort(TestCase):

    def check(self, serial_path):
        config = yaml.safe_load(f"""
gateway:
- id: 4
  device_type: fam14
  base_id: FF-A4-27-00
  serial_path: {serial_path}
""")
        hass = mock.Mock()
        hass.data = {DATA_ELTAKO: {ELTAKO_CONFIG: config}}
        return [f for f in config_check.check_configuration(hass)["findings"]
                if f["check"] == "serial_port_missing"]

    def test_placeholder_of_an_import(self):
        findings = self.check(MISSING)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["severity"], config_check.SEVERITY_WARNING)
        self.assertIn("placeholder", findings[0]["message"])

    def test_an_existing_port_is_fine(self):
        self.assertEqual(self.check(os.devnull), [])
