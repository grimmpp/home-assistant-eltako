import unittest
from unittest import mock
from homeassistant.helpers.entity import Entity
from eltakobus.eep import Regular4BSMessage

from tests.test_binary_sensor_generic import TestBinarySensor

# mock update of Home Assistant
Entity.schedule_update_ha_state = mock.Mock(return_value=None)
# EltakoBinarySensor.hass.bus.fire is mocked by class HassMock


class TestBinarySensor_A5_08_01(unittest.TestCase):
    """Test occupancy state decoding, including inverted sensors."""

    def test_occupancy_sensor(self):
        bs = TestBinarySensor().create_binary_sensor(eep_string="A5-08-01")

        self.assertEqual(bs._attr_is_on, None)

        msg = Regular4BSMessage (address=b'\xFF\xFF\x00\x80', data=b'\xaa\x80\x76\x0f', status=0x00)

        bs.value_changed(msg)
        self.assertEqual(bs._attr_is_on, True)

        msg.data = b'\xaa\x80\x76\x0d'
        bs.value_changed(msg)
        self.assertEqual(bs._attr_is_on, False)

    def test_invert_signal_applies_after_decoding_pir_status(self):
        for invert_signal, expected_motion, expected_clear in ((False, True, False),
                                                                (True, False, True)):
            with self.subTest(invert_signal=invert_signal):
                bs = TestBinarySensor().create_binary_sensor(
                    eep_string="A5-08-01", invert_signal=invert_signal)

                motion = Regular4BSMessage(
                    address=b'\xFF\xFF\x00\x80', data=b'\xaa\x80\x76\x0f', status=0x00)
                clear = Regular4BSMessage(
                    address=b'\xFF\xFF\x00\x80', data=b'\xaa\x80\x76\x0d', status=0x00)

                bs.value_changed(motion)
                self.assertEqual(bs._attr_is_on, expected_motion)
                bs.value_changed(clear)
                self.assertEqual(bs._attr_is_on, expected_clear)
