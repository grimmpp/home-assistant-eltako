"""Regression tests for the Eltako F3Z14D A5-12-01 meter telegrams."""

import unittest
from unittest.mock import Mock

from homeassistant.const import Platform
from homeassistant.helpers.entity import Entity

from custom_components.eltako.sensor import (
    EltakoMeterSensor,
    SENSOR_DESC_ELECTRICITY_CUMULATIVE,
    SENSOR_DESC_ELECTRICITY_CURRENT,
)
from eltakobus.eep import EEP
from eltakobus.message import Regular4BSMessage
from eltakobus.util import AddressExpression
from tests.mocks import GatewayMock


Entity.schedule_update_ha_state = Mock(return_value=None)


class TestF3Z14DA51201(unittest.TestCase):
    address = AddressExpression.parse("00-00-00-50")

    def create_sensor(self, description, tariff=0):
        sensor = EltakoMeterSensor(
            Platform.SENSOR,
            GatewayMock(),
            self.address,
            "F3Z14D",
            EEP.find("A5-12-01"),
            description,
            tariff=tariff,
        )
        sensor.schedule_update_ha_state = Mock()
        return sensor

    def telegram(self, db0, reading=123456):
        return Regular4BSMessage(
            self.address[0],
            0,
            bytes(((reading >> 16) & 0xFF, (reading >> 8) & 0xFF, reading & 0xFF, db0)),
        )

    def test_normal_tariff_cumulative_reading(self):
        """F3Z14D DB0=0x09 is a normal-tariff reading in 0.1 kWh."""
        sensor = self.create_sensor(SENSOR_DESC_ELECTRICITY_CUMULATIVE, tariff=0)

        sensor.value_changed(self.telegram(0x09))

        self.assertEqual(sensor.native_value, 12345.6)
        sensor.schedule_update_ha_state.assert_called_once()

    def test_off_peak_tariff_is_not_mixed_into_normal_tariff(self):
        """DB0=0x19 belongs to tariff/channel 1, not the normal tariff."""
        normal = self.create_sensor(SENSOR_DESC_ELECTRICITY_CUMULATIVE, tariff=0)
        off_peak = self.create_sensor(SENSOR_DESC_ELECTRICITY_CUMULATIVE, tariff=1)

        message = self.telegram(0x19)
        normal.value_changed(message)
        off_peak.value_changed(message)

        self.assertIsNone(normal.native_value)
        self.assertEqual(off_peak.native_value, 12345.6)
        normal.schedule_update_ha_state.assert_not_called()
        off_peak.schedule_update_ha_state.assert_called_once()

    def test_normal_tariff_instantaneous_power(self):
        """F3Z14D DB0=0x0C is instantaneous power in watts."""
        sensor = self.create_sensor(SENSOR_DESC_ELECTRICITY_CURRENT, tariff=0)

        sensor.value_changed(self.telegram(0x0C))

        self.assertEqual(sensor.native_value, 123456)
        sensor.schedule_update_ha_state.assert_called_once()

    def test_power_up_teach_in_is_not_exposed_as_a_meter_reading(self):
        """F3Z14D's 0x48080D80 teach-in payload must not become a reading."""
        sensor = self.create_sensor(SENSOR_DESC_ELECTRICITY_CUMULATIVE, tariff=0)

        sensor.value_changed(self.telegram(0x80, reading=0x48080D))

        self.assertIsNone(sensor.native_value)
        sensor.schedule_update_ha_state.assert_not_called()

    def test_malformed_org_is_ignored(self):
        sensor = self.create_sensor(SENSOR_DESC_ELECTRICITY_CUMULATIVE, tariff=0)
        message = self.telegram(0x09)
        message.org = 0x06

        sensor.value_changed(message)

        self.assertIsNone(sensor.native_value)
        sensor.schedule_update_ha_state.assert_not_called()


if __name__ == "__main__":
    unittest.main()
