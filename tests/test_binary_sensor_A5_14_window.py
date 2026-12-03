"""Regression tests for binary window contacts."""

import unittest
from unittest import mock

from eltakobus import Regular4BSMessage
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.const import Platform
from eltakobus import AddressExpression, EEP
from custom_components.eltako.binary_sensor import EltakoBinarySensor
from custom_components.eltako.sensor import EltakoA514WindowPositionSensor, EltakoFieldSensor, SENSOR_DESC_VOLTAGE
from tests.mocks import GatewayMock

from tests.test_binary_sensor_generic import TestBinarySensor


# The entity normally schedules a Home Assistant state update after each telegram.
Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestBinarySensorA514Window(unittest.TestCase):
    """A5-14 contacts report only a binary closed/open state."""

    def test_contact_has_no_tilt_state_and_remains_binary(self):
        contact = TestBinarySensor().create_binary_sensor(
            eep_string="A5-14-09", device_class="window", invert_signal=False
        )

        closed = Regular4BSMessage(
            address=b"\x00\x00\x00\x01", data=b"\x00\x00\x00\x08", status=0
        )
        open_contact = Regular4BSMessage(
            address=b"\x00\x00\x00\x01", data=b"\x00\x00\x00\x00", status=0
        )

        contact.value_changed(closed)
        self.assertFalse(contact.is_on)
        contact.value_changed(open_contact)
        self.assertTrue(contact.is_on)

    def test_mtronic_tilt_is_open_for_binary_automations(self):
        contact = TestBinarySensor().create_binary_sensor(
            eep_string="A5-14-0A", device_class="window", invert_signal=False,
            description=EntityDescription(key="window", name="Window"),
        )
        tilted = EEP.find("A5-14-0A")(3.1, 0x0A, 0).encode_message(b"\x00\x00\x00\x01")

        contact.value_changed(tilted)

        self.assertTrue(contact.is_on)
        self.assertIn(contact.state, ("on", "open"))

    def test_mtronic_position_sensor_preserves_tilt_state(self):
        sensor = EltakoA514WindowPositionSensor(
            Platform.SENSOR, GatewayMock(), AddressExpression.parse("00-00-00-01"),
            "mTronic", EEP.find("A5-14-0A"),
        )
        tilted = EEP.find("A5-14-0A")(3.1, 0x0A, 0).encode_message(b"\x00\x00\x00\x01")

        sensor.value_changed(tilted)

        self.assertEqual(sensor.native_value, "tilted")

    def test_supply_voltage_is_a_voltage_sensor_not_a_battery_sensor(self):
        sensor = EltakoFieldSensor(
            Platform.SENSOR, GatewayMock(), AddressExpression.parse("00-00-00-01"),
            "mTronic", EEP.find("A5-14-0A"), SENSOR_DESC_VOLTAGE, "supply_voltage",
        )
        telegram = EEP.find("A5-14-0A")(3.1, 0x08, 0).encode_message(b"\x00\x00\x00\x01")

        sensor.value_changed(telegram)

        self.assertAlmostEqual(sensor.native_value, 3.1)
        self.assertEqual(sensor.device_class, "voltage")

    def test_all_library_a514_profiles_have_valid_contact_entities(self):
        profile_values = {
            "A5-14-01": {"contact": "contact"},
            "A5-14-03": {"contact": "contact", "vibration": "vibration"},
            "A5-14-05": {"vibration": "vibration"},
            "A5-14-07": {"door_contact": "door", "lock_contact": "lock"},
            "A5-14-08": {"door_contact": "door", "lock_contact": "lock", "vibration": "vibration"},
        }
        for eep_name, fields in profile_values.items():
            with self.subTest(eep=eep_name):
                profile = EEP.find(eep_name)
                telegram = profile(supply_voltage=3.0, **{
                    key: 1 for key in fields if key in ("contact", "door_contact", "lock_contact", "vibration")
                }).encode_message(b"\x00\x00\x00\x01")
                for field, key in fields.items():
                    sensor = EltakoBinarySensor(
                        Platform.BINARY_SENSOR, GatewayMock(),
                        AddressExpression.parse("00-00-00-01"), eep_name, profile,
                        None, False, EntityDescription(key=key, name=key),
                    )
                    sensor.value_changed(telegram)
                    self.assertTrue(sensor.is_on, msg=f"{eep_name}/{field}")

