import unittest
from custom_components.eltako.sensor import Platform
from unittest import mock
from tests.mocks import DEFAULT_GENERAL_SETTINGS, GatewayMock, LatestStateMock

from homeassistant.components.light import ColorMode
from homeassistant.helpers.entity import Entity

from eltakobus import AddressExpression, EEP, ESP2Message, F6_02_01, Regular4BSMessage
from custom_components.eltako.light import EltakoDimmableLight
from custom_components.eltako.const import CONF_FAST_STATUS_CHANGE


# mock update of Home Assistant
Entity.schedule_update_ha_state = mock.Mock(return_value=None)
# EltakoEntity.send_message = mock.Mock(return_value=None)

class TestDimmableLight(unittest.TestCase):

    def mock_send_message(self, msg: ESP2Message):
        self.last_sent_command = msg

    def create_switchable_light(self) -> EltakoDimmableLight:
        settings = DEFAULT_GENERAL_SETTINGS
        settings[CONF_FAST_STATUS_CHANGE] = True
        gateway = GatewayMock(settings)
        dev_id = AddressExpression.parse('00-00-00-01')
        dev_name = 'device name'
        eep_string = 'A5-38-08'

        sender_id = AddressExpression.parse('00-00-B0-01')
        sender_eep_string = 'A5-38-08'

        dev_eep = EEP.find(eep_string)
        sender_eep = EEP.find(sender_eep_string)

        light = EltakoDimmableLight(Platform.LIGHT, gateway, dev_id, dev_name, dev_eep, sender_id, sender_eep)
        return light

    def test_switchable_light_value_changed(self):
        light = self.create_switchable_light()
        light._attr_is_on = None
        self.assertEqual(light.is_on, None)
        self.assertIsNone(light.state)

        # status update message from relay
        #8b 05 70 00 00 00 00 00 00 01 30
        on_msg = Regular4BSMessage(address=b'\x00\x00\x00\x01', status=b'\x00', data=b'\x02\x64\x00\x09')
        # 8b 05 50 00 00 00 00 00 00 01 30
        off_msg = Regular4BSMessage(address=b'\x00\x00\x00\x01', status=b'\x00', data=b'\x02\x00\x00\x08')

        dimmed_msg = Regular4BSMessage(address=b'\x00\x00\x00\x01', status=b'\x00', data=b'\x02\x2d\x00\x09')

        light.value_changed(on_msg)
        self.assertEqual(light.is_on, True)
        self.assertEqual(light.brightness, 255)
        self.assertEqual(light.state, 'on')

        light.value_changed(on_msg)
        self.assertEqual(light.is_on, True)
        self.assertEqual(light.brightness, 255)
        self.assertEqual(light.state, 'on')

        light.value_changed(off_msg)
        self.assertEqual(light.is_on, False)
        self.assertEqual(light.brightness, 0)
        self.assertEqual(light.state, 'off')

        light.value_changed(off_msg)
        self.assertEqual(light.is_on, False)
        self.assertEqual(light.brightness, 0)
        self.assertEqual(light.state, 'off')

        light.value_changed(on_msg)
        self.assertEqual(light.is_on, True)
        self.assertEqual(light.brightness, 255)
        self.assertEqual(light.state, 'on')

        light.value_changed(dimmed_msg)
        self.assertEqual(light.is_on, True)
        self.assertEqual(light.brightness, 114)
        self.assertEqual(light.state, 'on')

        light._attr_is_on = None
        self.assertEqual(light.is_on, None)
        self.assertIsNone(light.state)



    def test_switchable_light_trun_on(self):
        light = self.create_switchable_light()
        light.send_message = self.mock_send_message

        # test if command is sent to eltako bus
        light.turn_on()
        self.assertEqual(light.brightness, 255)
        self.assertEqual(
            self.last_sent_command.body,
            b'k\x07\x02d\x00\t\x00\x00\xb0\x01\x00')

    def test_switchable_light_trun_off(self):
        light = self.create_switchable_light()
        light.send_message = self.mock_send_message

        # test if command is sent to eltako bus
        light.turn_off()
        self.assertEqual(light.brightness, 0)
        self.assertEqual(
            self.last_sent_command.body,
            b'k\x07\x02\x00\x00\x08\x00\x00\xb0\x01\x00')

    def test_dim_light(self):
        light = self.create_switchable_light()
        light.send_message = self.mock_send_message

        light.turn_on(brightness=100)
        self.assertEqual(light.brightness, 100)
        self.assertEqual(
            self.last_sent_command.body,
            b"k\x07\x02'\x00\t\x00\x00\xb0\x01\x00")

    def test_legacy_pushbutton_sender_keeps_on_off_compatibility_without_slider(self):
        """F6 sender configurations remain usable but cannot select absolute brightness."""
        light = self.create_switchable_light()
        light._sender_eep = EEP.find('F6-02-01')
        light._sender_id = AddressExpression.parse('00-00-B0-01 left')
        light.__init__(
            Platform.LIGHT, light.gateway, light.dev_id, light.dev_name, light.dev_eep,
            light._sender_id, light._sender_eep,
        )

        self.assertEqual(ColorMode.ONOFF, light.color_mode)
        self.assertEqual({ColorMode.ONOFF}, light.supported_color_modes)

        light.send_message = self.mock_send_message
        light.turn_on(brightness=64)

        self.assertEqual(True, light.is_on)
        self.assertEqual(
            F6_02_01(1, 0, 0, 0).encode_message(b'\x00\x00\xb0\x01').body,
            self.last_sent_command.body,
        )


    def test_initial_loading_on(self):
        sl = self.create_switchable_light()
        sl._attr_is_on = None

        sl.load_value_initially(LatestStateMock('on'))
        self.assertTrue(sl._attr_is_on)
        self.assertTrue(sl.is_on)
        self.assertEqual(sl.brightness, None)
        self.assertEqual(sl.state, 'on')

    def test_initial_loading_on_with_brightness(self):
        sl = self.create_switchable_light()
        sl._attr_is_on = None

        sl.load_value_initially(LatestStateMock('on', {'brightness': 100}))
        self.assertTrue(sl._attr_is_on)
        self.assertTrue(sl.is_on)
        self.assertEqual(sl.brightness, 100)
        self.assertEqual(sl.state, 'on')

    def test_initial_loading_dimmed(self):
        sl = self.create_switchable_light()
        sl._attr_is_on = None

        sl.load_value_initially(LatestStateMock('on', {'brightness': 100}))
        self.assertTrue(sl._attr_is_on)
        self.assertTrue(sl.is_on)
        self.assertEqual(sl.brightness, 100)
        self.assertEqual(sl.state, 'on')

    def test_initial_loading_off(self):
        sl = self.create_switchable_light()
        sl._attr_is_on = None

        sl.load_value_initially(LatestStateMock('off'))
        self.assertFalse(sl._attr_is_on)
        self.assertFalse(sl.is_on)
        self.assertEqual(sl.brightness, None)
        self.assertEqual(sl.state, 'off')

    def test_initial_loading_off_with_brightness(self):
        sl = self.create_switchable_light()
        sl._attr_is_on = None

        sl.load_value_initially(LatestStateMock('off', {'brightness': 0}))
        self.assertFalse(sl._attr_is_on)
        self.assertFalse(sl.is_on)
        self.assertEqual(sl.brightness, 0)
        self.assertEqual(sl.state, 'off')

    def test_initial_loading_None(self):
        sl = self.create_switchable_light()
        sl._attr_is_on = True

        sl.load_value_initially(LatestStateMock('bla'))
        self.assertIsNone(sl._attr_is_on)
        self.assertIsNone(sl.is_on)
        self.assertIsNone(sl.brightness)
        self.assertIsNone(sl.state)
