"""Regression tests for the native ESP3 transport used by LAN gateways."""

import unittest

from eltakobus.message import RPSMessage
from eltakobus.esp3 import ESP3MessageAdapter
from eltakobus.esp3_frame import ESP3FrameParser
from eltakobus.esp3_frame import ESP3_PACKET_RADIO_ERP1


class TestEsp2GatewayAdapterRegressions(unittest.TestCase):
    def test_rps_outgoing_telegram_is_converted_for_esp3_lan(self):
        """An F6-02-01 command must become an outgoing ESP3 RPS radio packet."""
        message = RPSMessage(
            address=b'\xfe\xca\x78\xe8',
            status=0x30,
            data=b'\x70',
            outgoing=True,
        )

        packet = ESP3MessageAdapter().convert_esp2_to_esp3(message)

        self.assertIsNotNone(packet)
        self.assertEqual(packet.packet_type, ESP3_PACKET_RADIO_ERP1)
        self.assertEqual(packet.rorg, 0xF6)
        self.assertEqual(packet.data, [0xF6, 0x70, 0xFE, 0xCA, 0x78, 0xE8, 0x30])
        self.assertEqual(packet.optional[0], 3)

    def test_parser_accepts_fragmented_native_frame(self):
        from eltakobus.esp3_frame import ESP3Frame
        raw = ESP3Frame(ESP3_PACKET_RADIO_ERP1, b"\xf6\x70\xfe\xca\x78\xe8\x30", b"\x03\xff\xff\xff\xff\x40\x00").to_bytes()
        parser = ESP3FrameParser()
        self.assertEqual(parser.feed(raw[:4]), [])
        self.assertEqual(parser.feed(raw[4:]), [ESP3Frame.from_bytes(raw)])
