"""Regression tests for serialising gateway sends (PR #217)."""

import asyncio
from unittest import TestCase, mock
from unittest.mock import AsyncMock

from eltakobus.message import RPSMessage
from eltakobus.util import AddressExpression

from tests.mocks import GatewayMock
from custom_components.eltako.const import GatewayDeviceType
from custom_components.eltako.core import gateway as gateway_module


class TestGatewayMessageDelay(TestCase):
    def test_concurrent_sends_are_serialized_and_spaced(self):
        gateway = GatewayMock()
        gateway._message_delay = 0.02
        starts = []
        active = 0
        max_active = 0

        async def send(_message):
            nonlocal active, max_active
            active += 1
            max_active = max(max_active, active)
            starts.append(asyncio.get_running_loop().time())
            await asyncio.sleep(0)
            active -= 1

        gateway._bus.send = AsyncMock(side_effect=send)

        async def scenario():
            await asyncio.gather(
                *(gateway._send_message_serialized(index) for index in range(4))
            )

        asyncio.run(scenario())

        self.assertEqual(max_active, 1)
        self.assertEqual(len(starts), 4)
        self.assertTrue(
            all(later - earlier >= 0.018 for earlier, later in zip(starts, starts[1:]))
        )

    def test_first_send_after_idle_does_not_wait_for_message_delay(self):
        gateway = GatewayMock()
        gateway._message_delay = 0.5
        gateway._bus.send = AsyncMock()

        async def scenario():
            started = asyncio.get_running_loop().time()
            await gateway._send_message_serialized("message")
            return asyncio.get_running_loop().time() - started

        elapsed = asyncio.run(scenario())

        self.assertLess(elapsed, 0.1)
        gateway._bus.send.assert_awaited_once_with("message")

    def test_lock_is_released_after_a_send_failure(self):
        gateway = GatewayMock()
        gateway._message_delay = 0
        calls = []

        async def send(message):
            calls.append(message)
            if message == "bad":
                raise RuntimeError("send failed")

        gateway._bus.send = AsyncMock(side_effect=send)

        async def scenario():
            with self.assertRaises(RuntimeError):
                await gateway._send_message_serialized("bad")
            await gateway._send_message_serialized("good")

        asyncio.run(scenario())

        self.assertEqual(calls, ["bad", "good"])

    def test_invalid_message_delay_is_treated_as_zero(self):
        gateway = GatewayMock()
        gateway._message_delay = "not-a-number"
        gateway._bus.send = AsyncMock()

        asyncio.run(gateway._send_message_serialized("message"))

        gateway._bus.send.assert_awaited_once_with("message")

    def test_dispatcher_callback_uses_the_serialized_sender(self):
        gateway = GatewayMock()
        gateway._record_telegram = mock.Mock()
        gateway.hass.create_task = mock.Mock()
        message = RPSMessage(
            address=b"\xff\xaa\x80\x01",
            status=0x30,
            data=b"\x50",
            outgoing=True,
        )

        with mock.patch.object(gateway_module, "dispatcher_send"):
            gateway._callback_send_message_to_serial_bus(message)

        scheduled = gateway.hass.create_task.call_args.args[0]
        gateway._bus.send = AsyncMock()
        asyncio.run(scheduled)

        gateway._bus.send.assert_awaited_once()
        sent = gateway._bus.send.await_args.args[0]
        self.assertEqual(sent.body[-5:-1], b'\x00\x00\x00\x01')
        self.assertNotEqual(sent.serialize(), message.serialize())

    def test_dispatcher_callback_keeps_a_local_sender_local(self):
        gateway = GatewayMock()
        gateway._record_telegram = mock.Mock()
        gateway.hass.create_task = mock.Mock()
        message = RPSMessage(
            address=b'\x00\x00\x00\x01',
            status=0x30,
            data=b'\x50',
            outgoing=True,
        )

        with mock.patch.object(gateway_module, "dispatcher_send"):
            gateway._callback_send_message_to_serial_bus(message)

        scheduled = gateway.hass.create_task.call_args.args[0]
        gateway._bus.send = AsyncMock()
        asyncio.run(scheduled)

        gateway._bus.send.assert_awaited_once_with(message)

    def test_fgw14usb_keeps_a_legacy_non_radio_controller_sender_unchanged(self):
        """Issue #265: 00-01-00-xx is not a radio Base-ID range of an FGW14-USB.

        Installations upgraded from v1 may have these sender addresses already taught into
        their actuators.  The wired gateway must not turn one into the actuator's own local
        address before putting it on the RS485 bus.
        """
        gateway = GatewayMock(base_id=AddressExpression.parse('00-01-00-00'))
        gateway._attr_dev_type = GatewayDeviceType.GatewayEltakoFGW14USB
        gateway._record_telegram = mock.Mock()
        gateway.hass.create_task = mock.Mock()
        message = RPSMessage(
            address=b'\x00\x01\x00\x01',
            status=0x30,
            data=b'\x50',
            outgoing=True,
        )

        with mock.patch.object(gateway_module, "dispatcher_send"):
            gateway._callback_send_message_to_serial_bus(message)

        scheduled = gateway.hass.create_task.call_args.args[0]
        gateway._bus.send = AsyncMock()
        asyncio.run(scheduled)

        gateway._bus.send.assert_awaited_once_with(message)

    def test_wireless_usb_gateway_keeps_its_external_sender(self):
        gateway = GatewayMock()
        gateway._attr_dev_type = GatewayDeviceType.GatewayEltakoFAMUSB
        gateway._record_telegram = mock.Mock()
        gateway.hass.create_task = mock.Mock()
        message = RPSMessage(
            address=b'\xff\xc0\x02\x01',
            status=0x30,
            data=b'\x50',
            outgoing=True,
        )

        with mock.patch.object(gateway_module, "dispatcher_send"):
            gateway._callback_send_message_to_serial_bus(message)

        scheduled = gateway.hass.create_task.call_args.args[0]
        gateway._bus.send = AsyncMock()
        asyncio.run(scheduled)

        gateway._bus.send.assert_awaited_once_with(message)

    def test_bus_gateway_does_not_localize_an_external_sender_outside_its_range(self):
        gateway = GatewayMock()
        gateway._record_telegram = mock.Mock()
        gateway.hass.create_task = mock.Mock()
        message = RPSMessage(
            address=b'\xff\xcc\x02\x01',
            status=0x30,
            data=b'\x50',
            outgoing=True,
        )

        with mock.patch.object(gateway_module, "dispatcher_send"):
            gateway._callback_send_message_to_serial_bus(message)

        scheduled = gateway.hass.create_task.call_args.args[0]
        gateway._bus.send = AsyncMock()
        asyncio.run(scheduled)

        gateway._bus.send.assert_awaited_once_with(message)

