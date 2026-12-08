import os
from unittest import IsolatedAsyncioTestCase, TestCase
from custom_components.eltako.config.config_helpers import DeviceConf, async_get_home_assistant_config
from custom_components.eltako.config.schema import (CONFIG_SCHEMA, BinarySensorSchema, GatewaySchema,
                                                     SensorSchema)
from custom_components.eltako.const import (CONF_AREA, CONF_BASE_ID, CONF_DEVICE_TYPE, CONF_EEP,
                                            CONF_FAST_STATUS_CHANGE, CONF_GATEWAY, CONF_GATEWAY_ID,
                                            CONF_GATEWAY_BUS_ID, CONF_GATEWAY_RECONNECT_TIMEOUT,
                                            CONF_GERNERAL_SETTINGS, CONF_LOG_ENOCEAN_TELEGRAMS,
                                            CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE,
                                            CONF_TELEGRAM_LOG_FILENAME, CONF_TELEGRAM_LOG_FORMAT, DOMAIN,
                                            GatewayDeviceType, TelegramLogFormat)
from custom_components.eltako.config import config_helpers
from homeassistant.const import CONF_DEVICE, CONF_DEVICES, CONF_ID, CONF_NAME, Platform

import yaml

async def get_config(filename: str) -> str:
    full_path = os.path.join( os.path.dirname(__file__), 'test_configs', filename)
    with open(full_path) as f:
        return yaml.safe_load( f )

async def get_config_basic_fam14(hass, domain):
    return await get_config('basic_fam14.yaml')

async def get_ha_config(hass, domain):
    return await get_config(os.path.join('..', '..', 'ha.yaml'))

class TestIdComparison(IsolatedAsyncioTestCase):

    async def test_config(self):
        config = await async_get_home_assistant_config(None, CONFIG_SCHEMA, get_config_basic_fam14)

        self.assertTrue(CONF_GERNERAL_SETTINGS in config)
        self.assertTrue(not config[CONF_GERNERAL_SETTINGS][CONF_FAST_STATUS_CHANGE])

        self.assertTrue(CONF_GATEWAY in config)
        self.assertTrue(config[CONF_GATEWAY][CONF_DEVICE] == GatewayDeviceType.GatewayEltakoFAM14)
        self.assertTrue(config[CONF_GATEWAY][CONF_BASE_ID] == 'FF-BC-C8-00')

        self.assertTrue(Platform.LIGHT in config)

    async def test_config_example(self):
        config = await async_get_home_assistant_config(None, CONFIG_SCHEMA, get_ha_config)
        self.assertTrue(CONF_GATEWAY in config)

        # The example configuration must be valid, otherwise Home Assistant would reject it.
        # (async_get_home_assistant_config returns the config unvalidated if the domain exists.)
        raw_config = await get_ha_config(None, DOMAIN)
        validated = CONFIG_SCHEMA(raw_config)[DOMAIN]

        # all documented general settings incl. telegram logging are validated and complete
        general_settings = validated[CONF_GERNERAL_SETTINGS]
        self.assertTrue(general_settings[CONF_LOG_ENOCEAN_TELEGRAMS])
        self.assertEqual(general_settings[CONF_TELEGRAM_LOG_FORMAT], TelegramLogFormat.JSONL.value)
        self.assertTrue(len(general_settings[CONF_TELEGRAM_LOG_FILENAME]) > 0)

class TestDeviceConfig(TestCase):

    def test_f6_window_devices_can_be_binary_or_multistate(self):
        """F6-10-00 supports binary contacts and tri-state window handles."""
        sensor = SensorSchema.ENTITY_SCHEMA({CONF_ID: "05-1E-83-15", CONF_EEP: "F6-10-00"})
        self.assertEqual(sensor[CONF_EEP], "F6-10-00")

        binary_sensor = BinarySensorSchema.ENTITY_SCHEMA({CONF_ID: "05-1E-83-15", CONF_EEP: "F6-10-00"})
        self.assertEqual(binary_sensor[CONF_EEP], "F6-10-00")

    CONFIG1 = {
        CONF_ID: "FF-AA-80-01",
        CONF_EEP: "A5-10-06",
        CONF_NAME: "My Device",
        CONF_GATEWAY_ID: 123123,
        CONF_MAX_TARGET_TEMPERATURE: 25,
        CONF_MIN_TARGET_TEMPERATURE: 16,
    }

    CONFIG2 = {
        CONF_ID: "FF-AA-80-01",
        CONF_EEP: "A5-10-06",
    }

    CONFIG3 = {
        CONF_ID: "FF-AA-80-01",
        CONF_EEP: "A5-10-06",
        CONF_MAX_TARGET_TEMPERATURE: 25,
        CONF_MIN_TARGET_TEMPERATURE: 16,
    }

    CONFIG_GW = {
        CONF_ID: 123123,
        CONF_DEVICE_TYPE: GatewayDeviceType.GatewayEltakoFAMUSB.value,
        CONF_BASE_ID: "FF-BB-80-00",
    }

    def test_device_config1_1(self):
        CONFIG = self.CONFIG1
        dev_config = DeviceConf(CONFIG, [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE])

        for k in [CONF_ID, CONF_EEP, CONF_NAME, CONF_GATEWAY_ID, CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertIsNotNone(dev_config[k], f"{k} is not expected to be None.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNotNone(dev_config.get(k), "{f} is not expected to be None.")

        self.assertEqual(CONFIG[CONF_ID], str(dev_config.id).upper())
        self.assertEqual(CONFIG[CONF_EEP], dev_config.eep.eep_string)
        self.assertEqual(CONFIG[CONF_NAME], dev_config.name)
        self.assertEqual(CONFIG[CONF_GATEWAY_ID], dev_config.gateway_id)
        self.assertEqual(CONFIG[CONF_MAX_TARGET_TEMPERATURE], dev_config.max_target_temperature)
        self.assertEqual(CONFIG[CONF_MIN_TARGET_TEMPERATURE], dev_config.min_target_temperature)

    def test_device_config1_2(self):
        CONFIG = self.CONFIG1
        dev_config = DeviceConf(CONFIG)

        for k in [CONF_ID, CONF_EEP, CONF_NAME, CONF_GATEWAY_ID]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertIsNotNone(dev_config[k], f"{k} is not expected to be None.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNotNone(dev_config.get(k), "{f} is not expected to be None.")

        self.assertTrue(CONF_MAX_TARGET_TEMPERATURE in dev_config)
        self.assertTrue(CONF_MIN_TARGET_TEMPERATURE in dev_config)

        self.assertFalse(hasattr(dev_config, CONF_MAX_TARGET_TEMPERATURE))
        self.assertFalse(hasattr(dev_config, CONF_MIN_TARGET_TEMPERATURE))

        self.assertEqual(CONFIG[CONF_MAX_TARGET_TEMPERATURE], dev_config[CONF_MAX_TARGET_TEMPERATURE])
        self.assertEqual(CONFIG[CONF_MIN_TARGET_TEMPERATURE], dev_config[CONF_MIN_TARGET_TEMPERATURE])

        self.assertEqual(CONFIG[CONF_ID], str(dev_config.id).upper())
        self.assertEqual(CONFIG[CONF_EEP], dev_config.eep.eep_string)
        self.assertEqual(CONFIG[CONF_NAME], dev_config.name)
        self.assertEqual(CONFIG[CONF_GATEWAY_ID], dev_config.gateway_id)

    def test_device_config2_1(self):
        CONFIG = self.CONFIG2
        dev_config = DeviceConf(CONFIG, [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE])

        for k in [CONF_ID, CONF_EEP]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertIsNotNone(dev_config[k], f"{k} is not expected to be None.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNotNone(dev_config.get(k), "{f} is not expected to be None.")

        for k in [CONF_NAME, CONF_BASE_ID]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNone(dev_config[k], f"{k} is expected to be None.")
            self.assertIsNone(dev_config.get(k), f"{k} is expected to be None.")

        for k in [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE]:
            self.assertFalse(k in dev_config, f"{k} is not expected to be in config.")
            self.assertIsNone(dev_config.get(k), f"{k} is expected to be None.")

        self.assertEqual(CONFIG[CONF_ID], str(dev_config.id).upper())
        self.assertEqual(CONFIG[CONF_EEP], dev_config.eep.eep_string)

    def test_device_configGW(self):
        CONFIG = self.CONFIG_GW
        dev_config = DeviceConf(CONFIG, [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE])

        for k in [CONF_ID, CONF_BASE_ID, CONF_DEVICE_TYPE]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertIsNotNone(dev_config[k], f"{k} is not expected to be None.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNotNone(dev_config.get(k), f"{k} is not expected to be None.")

        for k in [CONF_NAME, CONF_EEP]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNone(dev_config[k], f"{k} is expected to be None.")
            self.assertIsNone(dev_config.get(k), f"{k} is expected to be None.")

        for k in [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE]:
            self.assertFalse(k in dev_config, f"{k} is not expected to be in config.")
            self.assertIsNone(dev_config.get(k), f"{k} is expected to be None.")

        self.assertEqual(CONFIG[CONF_ID], dev_config.id)
        self.assertEqual(CONFIG[CONF_BASE_ID], str(dev_config.base_id).upper())
        self.assertEqual(CONFIG[CONF_DEVICE_TYPE], dev_config.device_type)

    def test_device_config3_1(self):
        CONFIG = self.CONFIG3
        dev_config = DeviceConf(CONFIG, [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE])

        for k in [CONF_ID, CONF_EEP]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertIsNotNone(dev_config[k], f"{k} is not expected to be None.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNotNone(dev_config.get(k), f"{k} is not expected to be None.")

        for k in [CONF_NAME, CONF_BASE_ID]:
            self.assertTrue(k in dev_config, f"{k} is expected to be in config.")
            self.assertTrue(hasattr(dev_config, k), f"{k} is expected to be an attribute in config.")
            self.assertIsNone(dev_config[k], f"{k} is expected to be None.")
            self.assertIsNone(dev_config.get(k), f"{k} is expected to be None.")

        for k in [CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE]:
            self.assertTrue(k in dev_config)
            self.assertEqual(CONFIG[k], dev_config[k])
            self.assertTrue(hasattr(dev_config, k))
            self.assertEqual(CONFIG[k], dev_config.get(k))

        self.assertEqual(CONFIG[CONF_ID], str(dev_config.id).upper())
        self.assertEqual(CONFIG[CONF_EEP], dev_config.eep.eep_string)

    config_str = """
general_settings:
  fast_status_change: False
  show_dev_id_in_dev_name: True
gateway:
  - id: 1
    device_type: fgw14usb
    base_id: FF-AA-00-00
    name: GW1
    devices:
      light:
      - id: 00-00-00-01
        eep: M5-38-08
        name: "FSR14_4x - 1"
        sender:
          id: 00-00-B0-01
          eep: A5-38-08

  - id: 2
    device_type: fam-usb
    base_id: FF-BB-00-00
    name: GW2
    devices:
    sensor:
    - id: 05-1E-83-15
      eep: A5-13-01
      name: "Weather Station"
"""

    def test_config_validation(self):
        config = yaml.safe_load(self.config_str)
        CONFIG_SCHEMA(config)

    def test_device_config_area(self):
        """DeviceConf parses the optional area attribute."""
        with_area = {
            CONF_ID: "FF-AA-80-01",
            CONF_EEP: "A5-10-06",
            CONF_AREA: "Kitchen",
        }
        dev_config = DeviceConf(with_area)
        self.assertTrue(CONF_AREA in dev_config)
        self.assertTrue(hasattr(dev_config, "area"))
        self.assertEqual(dev_config.area, "Kitchen")
        self.assertEqual(dev_config[CONF_AREA], "Kitchen")

    def test_device_config_area_default_none(self):
        """When area is not configured, DeviceConf.area is None."""
        dev_config = DeviceConf({
            CONF_ID: "FF-AA-80-01",
            CONF_EEP: "A5-10-06",
        })
        self.assertTrue(CONF_AREA in dev_config)
        self.assertIsNone(dev_config.area)
        self.assertIsNone(dev_config[CONF_AREA])

    config_str_with_area = """
general_settings:
  fast_status_change: False
gateway:
  - id: 1
    device_type: fgw14usb
    base_id: FF-AA-00-00
    name: GW1
    devices:
      light:
      - id: 00-00-00-01
        eep: M5-38-08
        name: "Ceiling Light"
        area: "Living Room"
        sender:
          id: 00-00-B0-01
          eep: A5-38-08
      sensor:
      - id: 05-1E-83-15
        eep: A5-13-01
        name: "Weather Station"
        area: "Garden"
      binary_sensor:
      - id: 00-00-00-02
        eep: F6-02-01
        name: "Wall Switch"
        area: "Hallway"
      switch:
      - id: 00-00-00-03
        eep: M5-38-08
        name: "Outlet"
        area: "Office"
        sender:
          id: 00-00-B0-03
          eep: A5-38-08
      cover:
      - id: 00-00-00-04
        eep: G5-3F-7F
        name: "Blinds"
        area: "Bedroom"
        sender:
          id: 00-00-B0-04
          eep: H5-3F-7F
      climate:
      - id: 00-00-00-05
        eep: A5-10-06
        name: "Thermostat"
        area: "Hall"
        temperature_unit: "°C"
        sender:
          id: 00-00-B0-05
          eep: A5-10-06
"""

    def test_config_validation_with_area(self):
        """area is accepted on every device platform."""
        config = yaml.safe_load(self.config_str_with_area)
        validated = CONFIG_SCHEMA(config)

        devices = validated[CONF_GATEWAY][0][CONF_DEVICES]
        self.assertEqual(devices[Platform.LIGHT][0][CONF_AREA], "Living Room")
        self.assertEqual(devices[Platform.SENSOR][0][CONF_AREA], "Garden")
        self.assertEqual(devices[Platform.BINARY_SENSOR][0][CONF_AREA], "Hallway")
        self.assertEqual(devices[Platform.SWITCH][0][CONF_AREA], "Office")
        self.assertEqual(devices[Platform.COVER][0][CONF_AREA], "Bedroom")
        self.assertEqual(devices[Platform.CLIMATE][0][CONF_AREA], "Hall")

    def test_config_validation_example_file(self):
        filename = os.path.join(os.getcwd(), 'ha.yaml')
        with open(filename, 'r') as file:
            config = yaml.safe_load(file)
            CONFIG_SCHEMA(config[str(DOMAIN)])

        self.assertTrue(config_helpers.config_check_gateway(config[DOMAIN]))

        g_conf = config_helpers.find_gateway_config_by_id(config[DOMAIN], 1)
        GatewaySchema.ENTITY_SCHEMA(g_conf)

    def test_gateway_reconnect_timeout_defaults_to_ten_seconds(self):
        gateway = GatewaySchema.ENTITY_SCHEMA({
            'id': 1,
            'device_type': GatewayDeviceType.GatewayEltakoFAM14.value,
            'base_id': 'FF-AA-00-00',
        })

        self.assertEqual(gateway[CONF_GATEWAY_RECONNECT_TIMEOUT], 10.0)

    def test_gateway_bus_gateway_id_is_coerced_to_integer(self):
        gateway = GatewaySchema.ENTITY_SCHEMA({
            'id': 2,
            'device_type': GatewayDeviceType.LAN_ESP2.value,
            'address': '192.168.1.50',
            'bus_gateway_id': '1',
        })

        self.assertEqual(gateway[CONF_GATEWAY_BUS_ID], 1)
