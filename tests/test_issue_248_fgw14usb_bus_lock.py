"""Issue #248: FGW14-USB - no actions and no status after the update from 1.5.10 to 2.2.x.

1.5.10 never locked the bus. 2.x treated the FGW14-USB like a FAM14:

* the automatic bus scan ran for it (discovery and memory requests for up to 64 positions,
  10 s each) - the FGW14-USB is not allowed to access the memories, nothing answers, and for
  the whole time the bus is taken: commands wait, the receive callback is switched off
* the bus was locked first, and unlocked **only** when a FAM confirmed the lock. Through an
  FGW14-USB that confirmation does not arrive (PROBABLY_LOCKED), so the unlock was never sent -
  a FAM14 which received the lock stops polling: no status, no reaction, until power cycle
* the configuration check reported "never answered on the bus" for every actuator which had
  not sent a status yet - an FGW14-USB does not poll, so that is normal there

The tests below pin each of those, plus the address translation of an FGW14-USB with the base
id of its FAM14 (FF-AA-80-00), which was correct and has to stay so.
"""
import asyncio
import logging
from unittest import TestCase, mock

from eltakobus import locking
from eltakobus.message import EltakoBusUnlock, RPSMessage
from eltakobus.util import AddressExpression

from custom_components.eltako.const import GatewayDeviceType
from custom_components.eltako.core import gateway as gateway_module
from custom_components.eltako.observation import bus_members
from tests.mocks import GatewayMock

FAM14 = GatewayDeviceType.GatewayEltakoFAM14
FGW14USB = GatewayDeviceType.GatewayEltakoFGW14USB


def make_gateway(dev_type=FGW14USB) -> GatewayMock:
    """A gateway with base id FF-AA-80-00 - the setup of the reporter."""
    gateway = GatewayMock(base_id=AddressExpression.parse('FF-AA-80-00'))
    gateway._attr_dev_type = dev_type
    return gateway


class RecordingBus:
    """Records every request; answers nothing unless told otherwise."""

    def __init__(self, answer=None):
        self.requests = []
        self.answer = answer
        self.callback_func = mock.Mock(name='receive callback')
        self.callbacks = []

    def is_active(self):
        return True

    def set_callback(self, callback):
        self.callbacks.append(callback)

    async def exchange(self, request, expected=None, retries=0, timeout=0):
        self.requests.append(request)
        return self.answer(request) if callable(self.answer) else None


class TestOnlyAFam14MayTouchTheMemories(TestCase):

    def test_capability(self):
        self.assertTrue(GatewayDeviceType.can_access_bus_memory(FAM14))
        self.assertTrue(GatewayDeviceType.can_access_bus_memory(GatewayDeviceType.EltakoFAM14))
        self.assertFalse(GatewayDeviceType.can_access_bus_memory(FGW14USB))
        self.assertFalse(GatewayDeviceType.can_access_bus_memory(GatewayDeviceType.GatewayEltakoFAMUSB))
        self.assertFalse(GatewayDeviceType.can_access_bus_memory(GatewayDeviceType.EnOceanUSB300))
        # still a bus gateway: status and commands go over the bus as before
        self.assertTrue(GatewayDeviceType.is_bus_gateway(FGW14USB))

    def test_refusal_names_the_reason(self):
        self.assertIsNone(bus_members.memory_access_refusal(make_gateway(FAM14)))
        self.assertIn("only a FAM14", bus_members.memory_access_refusal(make_gateway(FGW14USB)))
        self.assertIn("no RS485 bus", bus_members.memory_access_refusal(
            make_gateway(GatewayDeviceType.EnOceanUSB300)))

    def test_no_scan_thread_and_the_bus_stays_free(self):
        gateway = make_gateway()

        self.assertFalse(bus_members.start_bus_scan_thread(None, gateway, [1, 2, 3]))
        self.assertFalse(gateway.is_bus_busy)

    def test_the_scan_itself_never_locks_through_an_fgw14_usb(self):
        gateway = make_gateway()
        gateway._bus = RecordingBus()
        lock = mock.AsyncMock(return_value=locking.PROBABLY_LOCKED)

        with mock.patch('eltakobus.locking.lock_bus', lock):
            asyncio.run(bus_members._scan_bus(gateway, list(range(1, 65))))

        lock.assert_not_called()
        self.assertEqual([], gateway._bus.requests)
        self.assertEqual([], gateway._bus.callbacks)    # reception was never switched off

    def test_no_teach_in_through_an_fgw14_usb(self):
        gateway = make_gateway()
        gateway._bus = RecordingBus()
        hass = mock.Mock()
        hass.data = {}

        result = asyncio.run(bus_members._async_write_teach_in_jobs(
            hass, gateway, [{'address': '00-00-00-01', 'position': 1}], "teaching in"))

        self.assertEqual(bus_members.MEMORY_ACCESS_NOT_SUPPORTED, result[0]['status'])
        self.assertFalse(gateway.is_bus_busy)
        self.assertEqual([], gateway._bus.requests)

    def test_no_memory_line_is_deleted_through_an_fgw14_usb(self):
        gateway = make_gateway()
        gateway._bus = RecordingBus()

        result = asyncio.run(bus_members.async_delete_memory_line(None, gateway, 1, 3, 'FF-00-00-01'))

        self.assertEqual(bus_members.MEMORY_ACCESS_NOT_SUPPORTED, result['error'])
        self.assertFalse(gateway.is_bus_busy)
        self.assertEqual([], gateway._bus.requests)


class TestALockIsAlwaysUndone(TestCase):
    """Before the fix the bus was unlocked only after a lock which a FAM had confirmed."""

    def _scan(self, lock):
        gateway = make_gateway(FAM14)
        gateway._bus = RecordingBus()
        unlock = mock.AsyncMock(return_value=locking.UNLOCKED)
        with mock.patch('eltakobus.locking.lock_bus', lock), \
             mock.patch('eltakobus.locking.unlock_bus', unlock):
            try:
                asyncio.run(bus_members._scan_bus(gateway, [1]))
            except RuntimeError:
                pass
        unlocks = [r for r in gateway._bus.requests if isinstance(r, EltakoBusUnlock)]
        return gateway, unlock, unlocks

    def test_a_confirmed_lock_is_unlocked_by_the_library(self):
        gateway, unlock, unlocks = self._scan(mock.AsyncMock(return_value=locking.LOCKED))

        unlock.assert_awaited_once()
        self.assertEqual([], unlocks)
        self.assertIs(gateway._bus.callback_func, gateway._bus.callbacks[-1])   # reception back

    def test_an_unconfirmed_lock_is_unlocked_too(self):
        """The core of #248: PROBABLY_LOCKED - the FAM14 may still have locked the bus."""
        gateway, unlock, unlocks = self._scan(mock.AsyncMock(return_value=locking.PROBABLY_LOCKED))

        unlock.assert_not_called()      # the library would repeat 20 x 3 s
        self.assertGreaterEqual(len(unlocks), 1)
        self.assertLessEqual(len(unlocks), bus_members.UNCONFIRMED_UNLOCK_ATTEMPTS)
        self.assertIs(gateway._bus.callback_func, gateway._bus.callbacks[-1])

    def test_a_lock_which_raises_half_way_is_unlocked(self):
        gateway, _unlock, unlocks = self._scan(mock.AsyncMock(side_effect=RuntimeError("serial died")))

        self.assertGreaterEqual(len(unlocks), 1)
        self.assertIs(gateway._bus.callback_func, gateway._bus.callbacks[-1])

    def test_the_unconfirmed_unlock_stops_at_the_first_fam_answer(self):
        bus = RecordingBus(answer=lambda request: mock.Mock(is_fam=True))

        asyncio.run(bus_members._unlock_bus(make_gateway(FAM14), bus, locking.PROBABLY_LOCKED))

        self.assertEqual(1, len(bus.requests))

    def test_nothing_to_undo_when_no_lock_was_sent(self):
        bus = RecordingBus()

        asyncio.run(bus_members._unlock_bus(make_gateway(FAM14), bus, None))

        self.assertEqual([], bus.requests)


class TestAWaitingCommandIsVisible(TestCase):

    def test_the_first_waiting_command_is_a_warning(self):
        """'I switched and nothing happened' must be explainable at the default log level."""
        gateway = make_gateway(FAM14)
        gateway.try_acquire_bus("bus scan")
        msg = RPSMessage(b'\x00\x00\xB0\x17', 0x30, b'\x30', True)

        with self.assertLogs('eltako', level=logging.INFO) as logs:
            gateway._defer_message(msg)
            gateway._defer_message(msg)

        levels = [record.levelno for record in logs.records if 'waits' in record.getMessage()]
        self.assertEqual([logging.WARNING, logging.INFO], levels)


class TestAddressesOfAnFgw14Usb(TestCase):
    """Base id FF-AA-80-00 (the FAM14), actuators 00-00-00-01..24, senders 00-00-B0-xx."""

    def test_an_outgoing_local_sender_stays_local(self):
        gateway = make_gateway()
        msg = RPSMessage(b'\x00\x00\xB0\x17', 0x30, b'\x30', True)

        self.assertEqual(msg.serialize(), gateway._to_local_bus_message(msg).serialize())

    def test_an_external_sender_becomes_local(self):
        gateway = make_gateway()
        msg = RPSMessage(b'\xFF\xAA\x80\x17', 0x30, b'\x30', True)

        local = gateway._to_local_bus_message(msg)

        self.assertEqual(b'\x00\x00\x00\x17', bytes(local.body[-5:-1]))

    def test_the_esp2_frame_and_its_checksum(self):
        """Golden frame of the spec: checksum = low byte of the sum of bytes 3..13."""
        frame = RPSMessage(bytes.fromhex('FEF14A2B'), 0x30, b'\x30').serialize()

        self.assertEqual(bytes.fromhex('A55A0B0530000000FEF14A2B30D4'), frame)
        self.assertEqual(sum(frame[2:13]) & 0xFF, frame[13])

    def test_a_received_status_reaches_the_device_and_the_global_bus(self):
        gateway = make_gateway()
        status = RPSMessage(b'\x00\x00\x00\x17', 0x30, b'\x70')
        sent = []

        with mock.patch.object(gateway_module, 'dispatcher_send',
                               lambda hass, signal, data: sent.append((signal, data))), \
             mock.patch.object(gateway, '_record_telegram'), \
             mock.patch.object(gateway, 'report_message_stats'), \
             mock.patch.object(gateway.hass.bus, 'fire', create=True):
            gateway._handle_received_message(status)

        local = [data['esp2_msg'] for signal, data in sent if signal != gateway_module.ELTAKO_GLOBAL_EVENT_BUS_ID]
        global_ = [data['esp2_msg'] for signal, data in sent if signal == gateway_module.ELTAKO_GLOBAL_EVENT_BUS_ID]
        self.assertEqual(b'\x00\x00\x00\x17', bytes(local[0].body[-5:-1]))
        self.assertEqual(b'\xFF\xAA\x80\x17', bytes(global_[0].body[-5:-1]))


class TestARemovedGatewayLeavesNoPortBehind(TestCase):
    """Found while testing #248: gateway 5 was removed, a new FGW14-USB got the id 5 again and
    configured on /dev/ttyUSB4 - and was opened on /dev/ttyUSB3, the FAM14 of the old gateway 5,
    because the port identity of the removed gateway was still stored under that id."""

    def _hass(self):
        from custom_components.eltako.const import (DATA_ELTAKO, DATA_PORT_FINGERPRINTS,
                                                   DATA_PORT_STICK_IDS)
        from custom_components.eltako.tools import gateway_scan
        store = mock.Mock()
        store.async_save = mock.AsyncMock()
        hass = mock.Mock()
        hass.data = {DATA_ELTAKO: {
            gateway_scan.DATA_PORT_FINGERPRINT_STORE: store,
            DATA_PORT_FINGERPRINTS: {'5': {'usb_serial': 'AQ028YCS', 'device': '/dev/ttyUSB3'}},
            DATA_PORT_STICK_IDS: {'AQ028YCS/FT232R USB UART': {'device': '/dev/ttyUSB3'}},
        }}
        return hass, store

    def test_the_identity_of_a_removed_gateway_is_forgotten(self):
        from custom_components.eltako.const import DATA_ELTAKO, DATA_PORT_FINGERPRINTS, DATA_PORT_STICK_IDS
        from custom_components.eltako.tools import gateway_scan
        hass, store = self._hass()

        self.assertTrue(asyncio.run(gateway_scan.async_forget_gateway_identity(hass, 5)))

        self.assertNotIn('5', hass.data[DATA_ELTAKO][DATA_PORT_FINGERPRINTS])
        self.assertIn('AQ028YCS/FT232R USB UART', hass.data[DATA_ELTAKO][DATA_PORT_STICK_IDS])
        store.async_save.assert_awaited_once()

    def test_without_the_old_identity_the_configured_port_is_used(self):
        from custom_components.eltako.tools import gateway_scan
        ports = [{'device': '/dev/ttyUSB3', 'serial_number': 'AQ028YCS', 'free': True},
                 {'device': '/dev/ttyUSB4', 'serial_number': 'A10MAMIG', 'free': True}]
        with mock.patch.object(gateway_scan.os.path, 'exists', return_value=True):
            stale = gateway_scan.choose_port(ports, '/dev/ttyUSB4',
                                             {'usb_serial': 'AQ028YCS'}, 'fgw14usb')
            fresh = gateway_scan.choose_port(ports, '/dev/ttyUSB4', None, 'fgw14usb')

        self.assertEqual('/dev/ttyUSB3', stale[0])     # what happened with the stale identity
        self.assertEqual('/dev/ttyUSB4', fresh[0])

    def test_removing_a_gateway_forgets_its_port(self):
        from custom_components.eltako.config import gateway_config
        forget = mock.AsyncMock(return_value=True)
        with mock.patch.object(gateway_config, 'get_ui_gateways', return_value=[{'id': 5}]), \
             mock.patch.object(gateway_config, '_async_save', mock.AsyncMock()), \
             mock.patch('custom_components.eltako.observation.bus_members.get_registry', return_value=None), \
             mock.patch('custom_components.eltako.tools.gateway_scan.async_forget_gateway_identity', forget):
            self.assertTrue(asyncio.run(gateway_config.async_remove_gateway(mock.Mock(), 5)))

        forget.assert_awaited_once_with(mock.ANY, 5)
