"""Regression tests for the ESP3 adapter fixes used by the LAN gateways.

These tests intentionally exercise the adapter contract at the integration boundary:
RPS commands must be converted for MGW-LAN and fragmented TCP reads must be accumulated
before ESP3 parsing. The latter is implemented by the external adapter, so the test also
guards the minimum dependency version and the relevant receive-loop ordering.
"""

import inspect
import unittest
from importlib.metadata import version

from eltakobus.message import RPSMessage
from esp2_gateway_adapter.esp3_serial_com import ESP3SerialCommunicator
from esp2_gateway_adapter.esp3_tcp_com import TCP2SerialCommunicator
from enocean.protocol.constants import PACKET
from enocean.protocol.packet import RORG


class TestEsp2GatewayAdapterRegressions(unittest.TestCase):
    def test_adapter_version_contains_lan_buffer_fix(self):
        """The integration must not regress to the adapter version with lost TCP frames."""
        installed = tuple(int(part) for part in version('esp2-gateway-adapter').split('.')[:3])
        self.assertGreaterEqual(installed, (0, 2, 23))

    def test_rps_outgoing_telegram_is_converted_for_esp3_lan(self):
        """An F6-02-01 command must become an outgoing ESP3 RPS radio packet."""
        message = RPSMessage(
            address=b'\xfe\xca\x78\xe8',
            status=0x30,
            data=b'\x70',
            outgoing=True,
        )

        packet = ESP3SerialCommunicator.convert_esp2_to_esp3_message(message)

        self.assertIsNotNone(packet)
        self.assertEqual(packet.packet_type, PACKET.RADIO_ERP1)
        self.assertEqual(packet.rorg, RORG.RPS)
        self.assertEqual(packet.data, [RORG.RPS, 0x70, 0xFE, 0xCA, 0x78, 0xE8, 0x30])
        self.assertEqual(packet.optional[0], PACKET.RADIO_SUB_TEL)

    def test_tcp_receive_loop_preserves_data_before_parsing(self):
        """The LAN receive loop must append each TCP chunk before calling parse()."""
        source = inspect.getsource(TCP2SerialCommunicator.run)
        append_position = source.index('self._buffer.extend(data)')
        parse_position = source.index('self.parse()', append_position)
        self.assertLess(append_position, parse_position)

    def test_serial_receive_loop_preserves_data_before_parsing(self):
        """The serial ESP3 receive loop follows the same fragmented-frame contract."""
        source = inspect.getsource(ESP3SerialCommunicator.run)
        append_position = source.index('self._buffer.extend(bytearray(data))')
        parse_position = source.index('self.parse()', append_position)
        self.assertLess(append_position, parse_position)
