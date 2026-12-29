import unittest
from unittest import mock
from homeassistant.helpers.entity import Entity
from eltakobus.eep import Regular1BSMessage
from eltakobus.util import b2s

from tests.test_binary_sensor_generic import TestBinarySensor

# mock update of Home Assistant
Entity.schedule_update_ha_state = mock.Mock(return_value=None)
# EltakoBinarySensor.hass.bus.fire is mocked by class HassMock


class TestBinarySensor_D5_00_01(unittest.TestCase):

    def test_binary_sensor_window_contact_triggered_via_FTS14EM(self):
        bs = TestBinarySensor().create_binary_sensor(eep_string="D5-00-01", device_class = "window", invert_signal =  False)

        # test if sensor object is newly created
        self.assertEqual(bs._attr_is_on, None)

        # test if state is set to no contact
        bs._attr_is_on = False
        self.assertEqual(bs._attr_is_on, False)

        bs._attr_is_on = True
        self.assertEqual(bs._attr_is_on, True)

        # EEP D5-00-01: contact bit 0 = open, 1 = closed; HA window: on = open
        for data, invert_signal, expected_is_on in (
                (b'\x08', False, True),     # open
                (b'\x09', False, False),    # closed
                (b'\x08', True, False),     # open, inverted
                (b'\x09', True, True)):     # closed, inverted
            with self.subTest(data=data, invert_signal=invert_signal):
                bs.invert_signal = invert_signal
                bs.value_changed(Regular1BSMessage(address=b'\x00\x00\x10\x08',
                                                   data=data, status=b'\x00'))
                self.assertIs(bs.is_on, expected_is_on)

    def test_event_reports_closed_contact_as_pressed(self):
        bs = TestBinarySensor().create_binary_sensor(eep_string="D5-00-01", device_class="window")

        for data, expected_pressed in ((b'\x09', True), (b'\x08', False)):
            with self.subTest(data=data):
                bs.value_changed(Regular1BSMessage(address=b'\x00\x00\x10\x08',
                                                   data=data, status=b'\x00'))
                event = bs.LAST_RECEIVED_TELEGRAMS[b2s(bs.dev_id)]
                self.assertIs(event['pressed'], expected_pressed)
                self.assertIs(event['is_on'], not expected_pressed)

    def test_teach_in_telegram_does_not_change_the_state(self):
        bs = TestBinarySensor().create_binary_sensor(eep_string="D5-00-01", device_class="window")

        bs.value_changed(Regular1BSMessage(address=b'\x00\x00\x10\x08',
                                           data=b'\x00', status=b'\x00'))
        self.assertIsNone(bs.is_on)
