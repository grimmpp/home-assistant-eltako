import unittest
from custom_components.eltako.sensor import A5_10_03, EltakoTargetTemperatureSensor, EltakoTemperatureSensor
from unittest import mock
from tests.mocks import GatewayMock
from homeassistant.helpers.entity import Entity
from homeassistant.const import Platform
from eltakobus import AddressExpression, EEP, Regular4BSMessage
from custom_components.eltako.config.schema import SensorSchema
from custom_components.eltako.const import CONF_TEMPERATURE_OFFSET
import voluptuous as vol

# mock update of Home Assistant
Entity.schedule_update_ha_state = mock.Mock(return_value=None)
# EltakoBinarySensor.hass.bus.fire is mocked by class HassMock


class TestSensor_A5_10_03(unittest.TestCase):

    msg = Regular4BSMessage (address=b'\xFF\xFF\x00\x80', data=b'\x00\x80\x76\x00', status=0x00)

    def create_temp_sensor(self) -> EltakoTemperatureSensor:
        gateway = GatewayMock()
        dev_id = AddressExpression.parse("FF-FF-00-80")
        dev_name = "device name"
        dev_eep = EEP.find("A5-10-03")
        s = EltakoTemperatureSensor(Platform.SENSOR, gateway, dev_id, dev_name, dev_eep)
        return s

    def create_target_temp_sensor(self, temperature_offset: float = 0.0) -> EltakoTargetTemperatureSensor:
        gateway = GatewayMock()
        dev_id = AddressExpression.parse("FF-FF-00-80")
        dev_name = "device name"
        dev_eep = EEP.find("A5-10-03")
        s = EltakoTargetTemperatureSensor(
            Platform.SENSOR, gateway, dev_id, dev_name, dev_eep,
            temperature_offset=temperature_offset,
        )
        return s

    def test_temp_sensor(self):
        ts = self.create_temp_sensor()

        self.assertEqual(ts.native_value, None)
        ts.value_changed(self.msg)

        print(A5_10_03.decode_message(self.msg).current_temperature)

        self.assertEqual(ts.native_value, 21.49019607843137)

    def test_target_temp_sensor(self):
        ts = self.create_target_temp_sensor()

        self.assertEqual(ts.native_value, None)
        ts.value_changed(self.msg)

        self.assertEqual(ts.native_value, 19)

    def test_positive_target_temperature_offset_is_applied_only_to_setpoint(self):
        """A calibrated A5-10-03 setpoint can be corrected without changing room temperature."""
        target = self.create_target_temp_sensor(temperature_offset=8.0)
        measured = self.create_temp_sensor()

        target.value_changed(self.msg)
        measured.value_changed(self.msg)

        self.assertEqual(target.native_value, 27)
        self.assertAlmostEqual(
            measured.native_value,
            A5_10_03.decode_message(self.msg).current_temperature,
        )

    def test_negative_target_temperature_offset_is_applied(self):
        target = self.create_target_temp_sensor(temperature_offset=-3.0)

        target.value_changed(self.msg)

        self.assertEqual(target.native_value, 16)

    def test_target_temperature_offset_defaults_to_zero(self):
        target = self.create_target_temp_sensor()

        target.value_changed(self.msg)

        self.assertEqual(target.native_value, 19)

    def test_sensor_schema_accepts_bounded_positive_and_negative_offsets(self):
        base = {
            'id': '05-28-52-4C',
            'eep': 'A5-10-03',
        }

        self.assertEqual(
            SensorSchema.ENTITY_SCHEMA({**base, CONF_TEMPERATURE_OFFSET: 8}),
            {**base, CONF_TEMPERATURE_OFFSET: 8.0, 'name': '', 'language': 'en',
             'meter_tariffs': [1], 'voc_type_indexes': [0]},
        )
        validated_negative = SensorSchema.ENTITY_SCHEMA({**base, CONF_TEMPERATURE_OFFSET: -8})
        self.assertEqual(validated_negative[CONF_TEMPERATURE_OFFSET], -8.0)

    def test_sensor_schema_rejects_invalid_temperature_offsets(self):
        base = {'id': '05-28-52-4C', 'eep': 'A5-10-03'}

        for offset in (-50.1, 50.1, float('nan'), float('inf'), float('-inf'), 'not-a-number'):
            with self.subTest(offset=offset), self.assertRaises(vol.Invalid):
                SensorSchema.ENTITY_SCHEMA({**base, CONF_TEMPERATURE_OFFSET: offset})
