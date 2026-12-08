"""Tests for the additional sensor exposed by an A5-14-0A contact."""

import unittest
from unittest import mock

from eltakobus import AddressExpression, EEP, Regular4BSMessage
from homeassistant.const import Platform
from homeassistant.helpers.entity import Entity

from custom_components.eltako.sensor import EltakoBatteryVoltageSensor
from tests.mocks import GatewayMock


Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestSensorA5140A(unittest.TestCase):
    def test_supply_voltage_is_exposed_from_the_same_telegram(self):
        sensor = EltakoBatteryVoltageSensor(
            Platform.SENSOR,
            GatewayMock(),
            AddressExpression.parse("00-00-00-01"),
            "mTronic window",
            EEP.find("A5-14-0A"),
        )
        telegram = EEP.find("A5-14-0A")(3.1, 10, 0).encode_message(b"\x00\x00\x00\x01")

        sensor.value_changed(telegram)

        self.assertAlmostEqual(sensor.native_value, 3.1)
        self.assertEqual(sensor.native_unit_of_measurement, "V")

    def test_library_rejects_voltage_and_window_state_outside_the_eep_range(self):
        profile = EEP.find("A5-14-0A")
        for values in ((-0.1, 8, 0), (5.1, 8, 0), (3.0, 7, 0), (3.0, 15, 0)):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    profile(*values).encode_message(b"\x00\x00\x00\x01")

    def test_malformed_telegram_does_not_publish_a_voltage(self):
        sensor = EltakoBatteryVoltageSensor(
            Platform.SENSOR,
            GatewayMock(),
            AddressExpression.parse("00-00-00-01"),
            "mTronic window",
            EEP.find("A5-14-0A"),
        )
        malformed = Regular4BSMessage(address=b"\x00\x00\x00\x01", data=b"", status=0)

        sensor.value_changed(malformed)

        self.assertIsNone(sensor.native_value)

