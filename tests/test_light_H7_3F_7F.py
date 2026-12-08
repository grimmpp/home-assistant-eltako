"""Home Assistant behavior for the library-owned H7-3F-7F free light profile."""

import unittest
from unittest import mock

from eltakobus import AddressExpression, Regular4BSMessage
from eltakobus.eep import Free3F7FCommand, Free3F7FDeviceType, H7_3F_7F
from eltakobus.esp3 import ESP3MessageAdapter
from eltakobus.teach_in import (build_teach_in_confirmation_message,
                                build_teach_in_message)
from homeassistant.const import CONF_ID, Platform
from homeassistant.helpers.entity import Entity

from custom_components.eltako.catalog.device_catalog import DEVICE_CATALOG
from custom_components.eltako.config.schema import LightSchema
from custom_components.eltako.const import CONF_EEP, CONF_FAST_STATUS_CHANGE, CONF_SENDER
from custom_components.eltako.light import EltakoFreeColorLight
from tests.mocks import DEFAULT_GENERAL_SETTINGS, GatewayMock

ATTR_RGBW_COLOR = "rgbw_color"
ATTR_RGBWW_COLOR = "rgbww_color"


Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestH7FreeColorLight(unittest.TestCase):
    def create_light(self, device_type="FRGBW"):
        settings = dict(DEFAULT_GENERAL_SETTINGS)
        settings[CONF_FAST_STATUS_CHANGE] = True
        return EltakoFreeColorLight(
            Platform.LIGHT, GatewayMock(settings), AddressExpression.parse("00-00-00-01"),
            "free light", H7_3F_7F, AddressExpression.parse("00-00-B0-01"), H7_3F_7F,
            device_type,
        )

    def test_rgbw_turn_on_sends_one_library_encoded_telegram_per_channel(self):
        light = self.create_light()
        sent = []
        light.send_message = sent.append

        light.turn_on(**{ATTR_RGBW_COLOR: (255, 128, 64, 32)})

        self.assertEqual(4, len(sent))
        decoded = [H7_3F_7F.decode_message(message) for message in sent]
        self.assertEqual([0, 1, 2, 3], [int(message.channel) for message in decoded])
        self.assertEqual([1023, 514, 257, 128], [message.dim_value for message in decoded])
        self.assertEqual((255, 128, 64, 32), light.rgbw_color)

    def test_fwwkw_uses_only_warm_and_cold_white_channels(self):
        light = self.create_light("FWWKW")
        sent = []
        light.send_message = sent.append

        light.turn_on(**{ATTR_RGBWW_COLOR: (0, 0, 0, 200, 50)})

        self.assertEqual(2, len(sent))
        decoded = [H7_3F_7F.decode_message(message, Free3F7FDeviceType.FWWKW)
                   for message in sent]
        self.assertEqual([0, 1], [int(message.channel) for message in decoded])
        self.assertEqual((0, 0, 0, 200, 50), light.rgbww_color)

    def test_received_absolute_values_update_the_matching_channel(self):
        light = self.create_light()
        message = H7_3F_7F(
            command=Free3F7FCommand.ABSOLUTE_CHANNEL_2,
            channel=2, dim_value=512,
        ).encode_message(AddressExpression.parse("00-00-00-01")[0])
        received = Regular4BSMessage(message.address, message.status, message.data, False)

        light.value_changed(received)

        self.assertEqual(128, light.rgbw_color[2])
        self.assertTrue(light.is_on)

    def test_h7_telegram_uses_library_esp3_conversion(self):
        light = self.create_light()
        sent = []
        light.send_message = sent.append

        light.turn_on(**{ATTR_RGBW_COLOR: (255, 0, 0, 0)})

        packet = ESP3MessageAdapter().convert_esp2_to_esp3(sent[0])
        self.assertIsNotNone(packet)
        self.assertEqual([0xA5, 0xFF, 0xC0, 0x00, 0x10, 0x00, 0x00, 0xB0, 0x01, 0x00], packet.data)
        self.assertEqual([3, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00], packet.optional)

    def test_h7_channel_values_are_clamped_at_home_assistant_boundaries(self):
        light = self.create_light()
        sent = []
        light.send_message = sent.append

        light.turn_on(**{ATTR_RGBW_COLOR: (-10, 300, 0, 255)})

        decoded = [H7_3F_7F.decode_message(message) for message in sent]
        self.assertEqual([0, 1023, 0, 1023], [message.dim_value for message in decoded])
        self.assertEqual((0, 255, 0, 255), light.rgbw_color)

    def test_malformed_or_wrong_profile_telegram_does_not_change_state(self):
        light = self.create_light()
        light.value_changed(Regular4BSMessage(
            AddressExpression.parse("00-00-00-01")[0], 0, b"\x00\x00\x02\x10", False))

        self.assertEqual((0, 0, 0, 0), light.rgbw_color)
        self.assertFalse(light.is_on)

    def test_library_teach_in_messages_are_used_for_the_profile(self):
        address = AddressExpression.parse("00-00-B0-01")[0]
        self.assertEqual("fff80d87", build_teach_in_message(address, "H7-3F-7F").data.hex())
        self.assertEqual("fff80d86",
                         build_teach_in_confirmation_message(address, "H7-3F-7F").data.hex())

    def test_catalog_and_schema_offer_the_three_products(self):
        products = {row["hw_type"]: row for row in DEVICE_CATALOG
                    if row.get("hw_type") in {"FRGBW14", "FRGBW71L", "FWWKW71L"}}
        self.assertEqual({"FRGBW14", "FRGBW71L", "FWWKW71L"}, set(products))
        self.assertTrue(all(row["platform"] == "light" and row["eep"] == "H7-3F-7F"
                            and row["sender_eep"] == "H7-3F-7F" for row in products.values()))
        config = {
            CONF_ID: "FF-EE-DD-01", CONF_EEP: "H7-3F-7F",
            CONF_SENDER: {CONF_ID: "FF-EE-DD-02", CONF_EEP: "H7-3F-7F"},
        }
        validated = LightSchema.ENTITY_SCHEMA(config)
        self.assertEqual("FRGBW", validated["h7_device_type"])
