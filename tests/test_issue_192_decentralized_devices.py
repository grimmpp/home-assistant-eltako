"""End-to-end regression coverage for decentralized devices from issue #192."""

import unittest
from unittest import mock

from eltakobus import AddressExpression, EEP, RPSMessage, Regular4BSMessage
from homeassistant.const import CONF_ID, Platform
from homeassistant.helpers.entity import Entity, EntityDescription

from custom_components.eltako.binary_sensor import EltakoBinarySensor
from custom_components.eltako.catalog.device_catalog import describe_hw_type, get_device_templates
from custom_components.eltako.config.schema import BinarySensorSchema, LightSchema
from custom_components.eltako.const import CONF_EEP, CONF_SENDER
from custom_components.eltako.light import EltakoSwitchableLight
from tests.mocks import GatewayMock, HassMock


Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestIssue192DecentralizedDevices(unittest.TestCase):
    """Verify configuration, catalog and runtime behavior without a bus address."""

    DECENTRALIZED_ID = "FF-12-34-56"

    def test_catalog_uses_the_real_profile_for_all_reported_devices(self):
        self.assertEqual(describe_hw_type("FTTB")["eep"], "A5-07-01")
        self.assertEqual(describe_hw_type("FZS65")["eep"], "F6-05-02")
        for hw_type in ("FSR71", "FSR61NP"):
            device = describe_hw_type(hw_type)
            self.assertEqual(device["eep"], "M5-38-08")
            self.assertEqual(device["sender_eep"], "A5-38-08")

    def test_backend_templates_offer_the_correct_profiles(self):
        occupancy = next(t for t in get_device_templates("binary_sensor") if t["hw_type"] == "FTTB")
        smoke = next(t for t in get_device_templates("binary_sensor") if t["hw_type"] == "FZS65")
        fsr = next(t for t in get_device_templates("light") if t["hw_type"] == "FSR71")
        self.assertEqual(occupancy["eep"], "A5-07-01")
        self.assertEqual(smoke["eep"], "F6-05-02")
        self.assertEqual((fsr["eep"], fsr["sender_eep"]), ("M5-38-08", "A5-38-08"))

    def test_decentralized_profiles_validate_without_a_bus_address(self):
        BinarySensorSchema.ENTITY_SCHEMA({CONF_ID: self.DECENTRALIZED_ID, CONF_EEP: "A5-07-01"})
        BinarySensorSchema.ENTITY_SCHEMA({CONF_ID: self.DECENTRALIZED_ID, CONF_EEP: "F6-05-02"})
        LightSchema.ENTITY_SCHEMA({
            CONF_ID: self.DECENTRALIZED_ID,
            CONF_EEP: "M5-38-08",
            CONF_SENDER: {CONF_ID: "FF-12-34-57", CONF_EEP: "A5-38-08"},
        })

    def _binary_sensor(self, eep, description=None, *, invert_signal=False):
        sensor = EltakoBinarySensor(
            Platform.BINARY_SENSOR,
            GatewayMock(),
            AddressExpression.parse(self.DECENTRALIZED_ID),
            "decentralized device",
            EEP.find(eep),
            None,
            invert_signal,
            description,
        )
        sensor.hass = HassMock()
        return sensor

    def test_tf_ttb_a5_07_01_handles_presence_and_invalid_frames(self):
        sensor = self._binary_sensor("A5-07-01")
        sensor.value_changed(Regular4BSMessage(
            AddressExpression.parse(self.DECENTRALIZED_ID)[0], 0, bytes.fromhex("0096C809")
        ))
        self.assertTrue(sensor.is_on)

        # A5-07-01 occupancy off; the decentralized sender address is retained.
        sensor.value_changed(Regular4BSMessage(
            AddressExpression.parse(self.DECENTRALIZED_ID)[0], 0, bytes.fromhex("00960A09")
        ))
        self.assertFalse(sensor.is_on)

        sensor.value_changed(RPSMessage(
            AddressExpression.parse(self.DECENTRALIZED_ID)[0], 0x30, b"\x00"
        ))
        self.assertFalse(sensor.is_on)

    def test_smoke_detector_defaults_to_a_non_inverted_state(self):
        address = AddressExpression.parse(self.DECENTRALIZED_ID)[0]
        normal = EEP.find("F6-05-02")(0x00).encode_message(address)
        for channel in ("alarm", "low_battery"):
            with self.subTest(channel=channel):
                sensor = self._binary_sensor(
                    "F6-05-02", EntityDescription(key=channel), invert_signal=None,
                )
                sensor.value_changed(normal)
                self.assertIs(sensor.is_on, False)

    def test_smoke_detector_reports_alarm_and_low_battery_separately(self):
        address = AddressExpression.parse(self.DECENTRALIZED_ID)[0]
        alarm = self._binary_sensor("F6-05-02", EntityDescription(key="alarm", name="Smoke alarm"))
        battery = self._binary_sensor("F6-05-02", EntityDescription(key="low_battery", name="Low battery"))

        profile = EEP.find("F6-05-02")
        sequence = (
            ("normal", profile.NORMAL, False, False),
            ("battery warning without smoke", profile.LOW_BATTERY, False, True),
            ("smoke detected", profile.ALARM, True, False),
            ("battery warning during smoke alarm", profile.LOW_BATTERY, True, True),
            ("all clear", profile.NORMAL, False, False),
        )
        for step, status, smoke_on, battery_on in sequence:
            with self.subTest(step=step):
                telegram = profile(status).encode_message(address)
                alarm.value_changed(telegram)
                battery.value_changed(telegram)
                self.assertIs(alarm.is_on, smoke_on)
                self.assertIs(battery.is_on, battery_on)

    def test_fsr_status_is_decoded_and_a5_command_is_sent(self):
        gateway = GatewayMock()
        device_id = AddressExpression.parse(self.DECENTRALIZED_ID)
        sender_id = AddressExpression.parse("FF-12-34-57")
        light = EltakoSwitchableLight(
            Platform.LIGHT, gateway, device_id, "FSR71", EEP.find("M5-38-08"),
            sender_id, EEP.find("A5-38-08"),
        )
        sent = []
        light.send_message = sent.append

        light.value_changed(EEP.find("M5-38-08")(1).encode_message(device_id[0]))
        self.assertTrue(light.is_on)
        light.value_changed(EEP.find("M5-38-08")(0).encode_message(device_id[0]))
        self.assertFalse(light.is_on)

        light.turn_on()
        self.assertEqual(sent[-1].org, 0x07)
        self.assertEqual(sent[-1].data[0], 0x01)
        self.assertEqual(sent[-1].address, sender_id[0])

    def test_malformed_smoke_telegram_does_not_replace_last_state(self):
        sensor = self._binary_sensor("F6-05-02", EntityDescription(key="alarm", name="Smoke alarm"))
        address = AddressExpression.parse(self.DECENTRALIZED_ID)[0]
        sensor.value_changed(EEP.find("F6-05-02")(0x10).encode_message(address))
        self.assertTrue(sensor.is_on)
        sensor.value_changed(Regular4BSMessage(address, 0, b"\x10\x00\x00\x00"))
        self.assertTrue(sensor.is_on)
