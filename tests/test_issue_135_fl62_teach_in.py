"""Regression coverage for FL62/FJ62 teach-in over native ESP3 gateways."""

import asyncio
import unittest
from eltakobus import AddressExpression, EEP, Regular4BSMessage
from eltakobus.esp3 import ESP3MessageAdapter
from eltakobus.esp3_frame import ESP3_PACKET_RADIO_ERP1
from homeassistant.const import Platform

from custom_components.eltako.button import TeachInButton
from custom_components.eltako.catalog.device_catalog import find_hw_type
from custom_components.eltako.catalog.teach_in import (
    get_teach_in_payload,
    supports_teach_in_button,
)
from tests.mocks import GatewayMock


class TestIssue135Fl62TeachIn(unittest.TestCase):
    """The former esp2-gateway-adapter failure must not regress for FL62."""

    SENDER_ID = AddressExpression.parse("FF-C7-3A-C1")

    def test_fl62_catalog_uses_the_a5_38_08_sender_profile(self):
        fl62 = find_hw_type("FL62")

        self.assertEqual("M5-38-08", fl62["eep"])
        self.assertEqual("A5-38-08", fl62["sender_eep"])
        self.assertTrue(supports_teach_in_button(fl62["sender_eep"]))

    def test_fl62_teach_in_button_builds_the_expected_eltako_telegram(self):
        button = TeachInButton(
            Platform.BUTTON,
            GatewayMock(),
            AddressExpression.parse("FF-AA-80-05"),
            "FL62",
            EEP.find("M5-38-08"),
            self.SENDER_ID,
            EEP.find("A5-38-08"),
        )
        sent = []
        button.send_message = sent.append

        asyncio.run(button.async_press())

        self.assertEqual(len(sent), 1)
        self.assertIsInstance(sent[0], Regular4BSMessage)
        self.assertEqual(sent[0].address, self.SENDER_ID[0])
        self.assertEqual(sent[0].data, bytes.fromhex("E0400D80"))
        self.assertEqual(sent[0].status, 0x80)

    def test_fl62_teach_in_converts_to_a_valid_native_esp3_radio_packet(self):
        """The old 'Cannot convert to esp2 message' path must not be used on send."""
        message = Regular4BSMessage(
            address=self.SENDER_ID[0],
            data=get_teach_in_payload("A5-38-08"),
            status=0x80,
            outgoing=True,
        )

        packet = ESP3MessageAdapter().convert_esp2_to_esp3(message)

        self.assertIsNotNone(packet)
        self.assertEqual(packet.packet_type, ESP3_PACKET_RADIO_ERP1)
        self.assertEqual(packet.rorg, 0xA5)
        self.assertEqual(packet.data, [0xA5, 0xE0, 0x40, 0x0D, 0x80, *self.SENDER_ID[0], 0x80])
        self.assertEqual(packet.optional[0], 3)

    def test_fl62_teach_in_payload_is_stable_across_the_native_transport(self):
        """USB300, LAN and other native ESP3 transports share the same radio frame."""
        payload = get_teach_in_payload("A5-38-08")
        message = Regular4BSMessage(self.SENDER_ID[0], 0, payload, True)
        adapter = ESP3MessageAdapter()

        first = adapter.convert_esp2_to_esp3(message)
        second = adapter.convert_esp2_to_esp3(message)

        self.assertEqual(first.packet_type, second.packet_type)
        self.assertEqual(first.data, second.data)
        self.assertEqual(first.optional, second.optional)
        self.assertEqual(first.data[1:], [0xE0, 0x40, 0x0D, 0x80, *self.SENDER_ID[0], 0x00])
