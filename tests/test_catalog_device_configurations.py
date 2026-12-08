"""Configuration and entity-construction tests for catalogued Eltako devices.

The protocol tests prove that an EEP can decode bytes.  These tests use the product rows as
the source of truth and go through the Home Assistant configuration schemas and entity
constructors, including sender configuration for actuators.
"""

import asyncio
import unittest
from unittest import mock

from eltakobus import AddressExpression, EEP, Regular4BSMessage
from homeassistant.const import CONF_ID, Platform
from homeassistant.helpers.entity import Entity

from custom_components.eltako.binary_sensor import EltakoBinarySensor
from custom_components.eltako.catalog.device_catalog import DEVICE_CATALOG
from custom_components.eltako.climate import ClimateController
from custom_components.eltako.config.schema import (
    BinarySensorSchema,
    ClimateSchema,
    CoverSchema,
    FanSchema,
    LightSchema,
    SensorSchema,
    SwitchSchema,
    CONF_EEP_SUPPORTED_BINARY_SENSOR,
)
from custom_components.eltako.const import CONF_EEP, CONF_SENDER
from custom_components.eltako.core.entity import EltakoEntity
from custom_components.eltako.cover import EltakoCover
from custom_components.eltako.fan import EltakoFan
from custom_components.eltako.light import (EltakoDimmableLight, EltakoFreeColorLight,
                                             EltakoSwitchableLight)
from custom_components.eltako.sensor import EltakoSensor, SENSOR_DESC_TEMPERATURE
from custom_components.eltako.switch import EltakoSwitch
from custom_components.eltako.simulation.core.telegrams import encode_state_telegram
from tests.mocks import GatewayMock


Entity.schedule_update_ha_state = mock.Mock(return_value=None)


PLATFORM_SCHEMAS = {
    "binary_sensor": BinarySensorSchema,
    "sensor": SensorSchema,
    "light": LightSchema,
    "switch": SwitchSchema,
    "cover": CoverSchema,
    "climate": ClimateSchema,
    "fan": FanSchema,
}

SUPPORTED_BINARY_EEPS = set(CONF_EEP_SUPPORTED_BINARY_SENSOR)


def supported_catalog_rows():
    """Yield catalog products which can be configured by this integration today."""
    for row in DEVICE_CATALOG:
        platform = row.get("platform")
        eep = row.get("eep")
        if not eep or platform not in PLATFORM_SCHEMAS:
            continue
        if platform == "binary_sensor":
            supported = eep in SUPPORTED_BINARY_EEPS
        elif platform == "climate":
            supported = eep in ClimateSchema.CONF_CLIMATE_EEP
        else:
            supported = eep in PLATFORM_SCHEMAS[platform].CONF_EEP_SUPPORTED
        if supported:
            yield row


def device_config(row):
    """Build the smallest realistic configuration for one catalog row."""
    config = {CONF_ID: "FF-EE-DD-01", CONF_EEP: row["eep"]}
    platform = row["platform"]
    sender_eep = row.get("sender_eep")
    if platform in {"light", "switch", "cover", "climate", "fan"}:
        sender_eep = sender_eep or ("H5-3F-7F" if platform == "cover" else "A5-10-06" if platform == "climate" else "A5-38-08")
        config[CONF_SENDER] = {CONF_ID: "FF-EE-DD-02", CONF_EEP: sender_eep}
    return config


def construct_entity(row, config):
    gateway = GatewayMock()
    device_id = AddressExpression.parse(config[CONF_ID])
    eep = EEP.find(config[CONF_EEP])
    sender = config.get(CONF_SENDER)
    sender_id = AddressExpression.parse(sender[CONF_ID]) if sender else None
    sender_eep = EEP.find(sender[CONF_EEP]) if sender else None
    platform = row["platform"]

    if platform == "binary_sensor":
        return EltakoBinarySensor(Platform.BINARY_SENSOR, gateway, device_id, row["hw_type"], eep, None, False)
    if platform == "sensor":
        return EltakoSensor(Platform.SENSOR, gateway, device_id, row["hw_type"], eep, SENSOR_DESC_TEMPERATURE)
    if platform == "light":
        if config[CONF_EEP] == "A5-38-08":
            entity_class = EltakoDimmableLight
        elif config[CONF_EEP] == "H7-3F-7F":
            return EltakoFreeColorLight(Platform.LIGHT, gateway, device_id, row["hw_type"], eep,
                                        sender_id, sender_eep,
                                        "FWWKW" if row["hw_type"] == "FWWKW71L" else "FRGBW")
        else:
            entity_class = EltakoSwitchableLight
        return entity_class(Platform.LIGHT, gateway, device_id, row["hw_type"], eep, sender_id, sender_eep)
    if platform == "switch":
        return EltakoSwitch(Platform.SWITCH, gateway, device_id, row["hw_type"], eep, sender_id, sender_eep)
    if platform == "cover":
        return EltakoCover(Platform.COVER, gateway, device_id, row["hw_type"], eep, sender_id, sender_eep, None, None, None, None)
    if platform == "fan":
        return EltakoFan(Platform.FAN, gateway, device_id, row["hw_type"], eep, sender_id, sender_eep)
    if platform == "climate":
        return ClimateController(
            Platform.CLIMATE, gateway, device_id, row["hw_type"], eep,
            sender_id, sender_eep, "°C", 5, 35, None, None, None,
        )
    raise AssertionError(f"Unhandled platform {platform}")


def state_telegram(row, config):
    """Build a received device telegram, including profiles with decode-only codecs."""
    try:
        return encode_state_telegram(config[CONF_ID], row["eep"])
    except Exception:  # noqa: BLE001 - some library profiles intentionally decode only
        capabilities = EEP.find(row["eep"]).capabilities()
        if capabilities.get("encodable", True):
            raise
        # The library explicitly marks this profile decode-only. Keep the device
        # test on the receive path with a valid frame; do not hide errors for
        # profiles which the library claims are encodable.
        return Regular4BSMessage(
            address=AddressExpression.parse(config[CONF_ID])[0],
            data=b"\x00\x00\x00\x00",
            status=0,
        )


class TestCatalogDeviceConfigurations(unittest.TestCase):
    def test_every_supported_catalog_device_passes_its_platform_schema(self):
        rows = list(supported_catalog_rows())
        self.assertGreater(len(rows), 0)

        for row in rows:
            with self.subTest(device=row["hw_type"], platform=row["platform"], eep=row["eep"]):
                validated = PLATFORM_SCHEMAS[row["platform"]].ENTITY_SCHEMA(device_config(row))
                self.assertEqual(row["eep"], validated[CONF_EEP])
                if row["platform"] in {"light", "switch", "cover", "climate", "fan"}:
                    self.assertEqual("FF-EE-DD-02", validated[CONF_SENDER][CONF_ID])

    def test_every_supported_catalog_device_constructs_a_home_assistant_entity(self):
        rows = list(supported_catalog_rows())
        for row in rows:
            with self.subTest(device=row["hw_type"], platform=row["platform"], eep=row["eep"]):
                config = PLATFORM_SCHEMAS[row["platform"]].ENTITY_SCHEMA(device_config(row))
                entity = construct_entity(row, config)
                self.assertEqual(config[CONF_ID], str(entity.dev_id))
                self.assertEqual(row["eep"], entity.dev_eep.eep_string)
                self.assertIsNotNone(entity.device_info)

    def test_every_supported_catalog_device_processes_a_realistic_state_telegram(self):
        """A catalogued device is usable, not merely constructible from YAML."""
        for row in supported_catalog_rows():
            with self.subTest(device=row["hw_type"], platform=row["platform"], eep=row["eep"]):
                config = PLATFORM_SCHEMAS[row["platform"]].ENTITY_SCHEMA(device_config(row))
                entity = construct_entity(row, config)
                telegram = state_telegram(row, config)

                # The receive path calls value_changed for every configured device.  This
                # assertion intentionally covers the complete catalog rather than checking
                # only that the EEP decoder works in isolation.
                entity.value_changed(telegram)
                self.assertIsNotNone(entity.unique_id)

    def test_every_supported_actuator_can_send_a_command_using_its_catalog_sender(self):
        """Configured actuators use the catalog sender to create an outgoing telegram."""
        actuator_rows = [
            row for row in supported_catalog_rows()
            if row["platform"] in {"light", "switch", "cover", "climate", "fan"}
        ]
        self.assertTrue(actuator_rows)

        for row in actuator_rows:
            with self.subTest(device=row["hw_type"], platform=row["platform"], eep=row["eep"]):
                config = PLATFORM_SCHEMAS[row["platform"]].ENTITY_SCHEMA(device_config(row))
                entity = construct_entity(row, config)
                with mock.patch.object(EltakoEntity, "send_message") as send_message:
                    if row["platform"] in {"light", "switch", "fan"}:
                        entity.turn_on()
                    elif row["platform"] == "cover":
                        entity.open_cover()
                    else:
                        asyncio.run(entity.async_set_temperature(temperature=21))

                self.assertGreaterEqual(send_message.call_count, 1)

    def test_actuator_configuration_without_sender_is_rejected(self):
        actuator_rows = [row for row in supported_catalog_rows() if row["platform"] in {"light", "switch", "cover", "climate", "fan"}]
        self.assertTrue(actuator_rows)
        for row in actuator_rows:
            with self.subTest(device=row["hw_type"], platform=row["platform"]):
                invalid = device_config(row)
                invalid.pop(CONF_SENDER)
                with self.assertRaises(Exception):  # noqa: B017 - voluptuous error type varies by platform
                    PLATFORM_SCHEMAS[row["platform"]].ENTITY_SCHEMA(invalid)

