"""Representation of an Eltako gateway."""

import asyncio
import glob
import threading
import time
from collections import deque
from contextlib import contextmanager
from datetime import datetime, UTC
import os
from datetime import timedelta
from os.path import basename, normpath

import pytz
import serial

from eltakobus.serial import RS485SerialInterfaceV2
from eltakobus.message import (ESP2Message, EltakoDiscoveryRequest, EltakoMessage, EltakoPoll,
                               EltakoWrapped4BS, EltakoWrappedRPS, RPSMessage, Regular1BSMessage,
                               Regular4BSMessage, VLDMessage, prettify)
from eltakobus.util import AddressExpression, b2s
from eltakobus.eep import EEP
from eltakobus.device import request_memory_of_all_devices

from eltakobus.esp3_serial import ESP3SerialInterface, ESP3TCPInterface

from homeassistant.core import HomeAssistant, callback
from homeassistant.const import CONF_ID
from homeassistant.helpers.dispatcher import async_dispatcher_connect, dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceRegistry
from homeassistant.config_entries import ConfigEntry

from ..const import (DEFAULT_GATEWAY_MESSAGE_DELAY, DEFAULT_SENDER_ADDRESS_OFFSET, CONF_BASE_ID,
                     CONF_GATEWAY, CONF_SENDER_ADDRESS_OFFSET, DATA_ELTAKO, DOMAIN, ELTAKO_CONFIG,
                     ELTAKO_GLOBAL_EVENT_BUS_ID, GATEWAY_DEFAULT_NAME, GatewayDeviceType, LOGGER,
                     MANUFACTURER, SIGNAL_RECEIVE_MESSAGE, SIGNAL_SEND_MESSAGE, SIGNAL_SEND_MESSAGE_SERVICE,
                     TelegramDirection)
from ..config import config_helpers
from ..observation.enocean_logger import POLLING_MESSAGE_TYPES, get_telegram_logger, resolve_addresses
from ..observation.bus_members import note_telegram
from ..observation.device_activity import get_activity_tracker


class BusBusyError(RuntimeError):
    """Another operation has the bus for itself right now."""


# How long a command waits for a busy bus before it is dropped. A bus scan takes minutes; a
# switch command which arrives that late is worse than none, so it expires (and says so).
BUS_DEFER_SECONDS = 20
# an upper bound for the queue, so a long scan cannot pile up telegrams without end
BUS_DEFERRED_LIMIT = 64

# The base id request of a FAM14 locks the bus and disables the receive callback while it runs.
# If it does not answer, reception stays blocked - so it must not wait forever.
BASE_ID_REQUEST_TIMEOUT = 20


async def async_get_base_ids_of_registered_gateway(device_registry: DeviceRegistry) -> list[str]:
    base_id_list = []
    for d in device_registry.devices.values():
        if d.model and d.model.startswith(GATEWAY_DEFAULT_NAME):
            base_id_list.append( list(d.connections)[0][1] )
    return base_id_list


async def async_get_serial_path_of_registered_gateway(device_registry: DeviceRegistry) -> list[str]:
    serial_path_list = []
    for d in device_registry.devices.values():
        if d.model and d.model.startswith(GATEWAY_DEFAULT_NAME):
            serial_path_list.append( list(d.identifiers)[0][1] )
    return serial_path_list


class EnOceanGateway:
    """Representation of an Eltako gateway.

    The gateway is responsible for receiving the Eltako frames,
    creating devices if needed, and dispatching messages to platforms.
    """

    def __init__(self, general_settings:dict, hass: HomeAssistant,
                 dev_id: int, dev_type: GatewayDeviceType, serial_path: str, baud_rate: int, port: int, base_id: AddressExpression, dev_name: str, auto_reconnect: bool=True, message_delay:float=None,
                 config_entry: ConfigEntry = None, reconnect_timeout: float = 10.0,
                 bus_gateway_id: int | None = None,
                 sender_address_offset: AddressExpression | None = None):

        """Initialize the Eltako gateway."""

        self._loop = asyncio.get_event_loop()
        self._bus_task = None
        self._send_lock = asyncio.Lock()
        self._last_message_sent_at = None
        self.baud_rate = baud_rate
        self._auto_reconnect = auto_reconnect
        # YAML gateways from v1 may omit this value. Never pass None to the
        # serial implementation, where it would reach time.sleep(None).
        self._message_delay = (DEFAULT_GATEWAY_MESSAGE_DELAY
                               if message_delay is None else message_delay)
        self._reconnect_timeout = reconnect_timeout
        self._bus_gateway_id = bus_gateway_id
        self._attr_sender_address_offset = sender_address_offset or AddressExpression.parse(
            DEFAULT_SENDER_ADDRESS_OFFSET
        )
        self.port = port
        self._attr_dev_type = dev_type
        self._attr_serial_path = serial_path
        self._attr_identifier = basename(normpath(serial_path))
        self.hass: HomeAssistant = hass
        self.dispatcher_disconnect_handle = None
        self.general_settings = general_settings
        self._attr_dev_id = dev_id
        self._attr_base_id = base_id
        self.config_entry_id = config_entry.entry_id

        self._last_message_received_handler = None
        self._last_message_received_at = None
        self._connection_state_handlers = []
        self._base_id_change_handlers = []
        self._repeater_mode_change_handlers = []
        self._received_message_count_handler = None

        self._attr_model = GATEWAY_DEFAULT_NAME + " - " + self.dev_type.upper()

        if GatewayDeviceType.is_esp2_gateway(self.dev_type):
            self.native_protocol = 'ESP2'
        else:
            self.native_protocol = 'ESP3'
        self._original_dev_name = dev_name
        self._attr_dev_name = config_helpers.get_gateway_name(self._original_dev_name, self.dev_type.value, self.dev_id)

        # Exclusive access to the RS485 bus. Reading the memory of the devices, writing a
        # teach-in and the base id request of a FAM14 all lock the bus in the library and
        # switch the receive callback off while they run. Nothing else may talk on the bus
        # then - a telegram in between disturbs the answers of the devices and can make a scan
        # fail halfway through. See exclusive_bus_access() below.
        self._bus_lock = threading.Lock()
        self._bus_busy_reason = None
        # Generation of the current bus lock. Every acquisition gets a new number and a release
        # which names an older one is ignored. Without it the late `finally` of an operation
        # which was cancelled - its thread can sit in a serial read for minutes - would release
        # the bus of whoever took it in the meantime. See cancel_bus_operation().
        self._bus_generation = 0
        # Set by cancel_bus_operation(): the long running loops check it between two bus
        # requests and stop instead of running to the end.
        self._bus_cancelled = threading.Event()
        # commands which arrived while the bus was busy: (time, message). They are sent when it
        # is free again, as long as they are not older than BUS_DEFER_SECONDS.
        self._deferred_messages: deque = deque(maxlen=BUS_DEFERRED_LIMIT)
        self._reading_memory_of_devices_is_running = threading.Event()

        # guards the base id/version query, see query_for_base_id_and_version()
        self._base_id_query_lock = asyncio.Lock()
        self._base_id_query_done = False

        # set while the configured device file (e.g. /dev/ttyUSB3) does not exist, see
        # _start_bus(): the bus thread is then not started at all
        self._missing_port_logged = False
        self._port_watch_unsub = None
        self._bus_started = False

        self._init_bus()

        self._register_device()

        self.add_connection_state_changed_handler(self.query_for_base_id_and_version)
        self.add_connection_state_changed_handler(self.connection_state_changed)


    async def connection_state_changed(self, connected):
        self._reading_memory_of_devices_is_running.clear()

    async def query_for_base_id_and_version(self, connected):
        """Ask the gateway for its base id and version once per connection.

        This must not run twice in parallel: reading the base id of a FAM14 locks the bus and
        switches the receive callback off for the duration of the request
        (see eltakobus.serial.request_fam14_base_id). Both are only restored in its `finally`
        block, so a second concurrent request deadlocks and leaves the callback disabled -
        which silently stops *all* telegram reception.

        The connection state event can fire more than once for one connection, therefore the
        query is guarded by a lock and a flag.
        """
        if not connected:
            self._base_id_query_done = False     # query again after a reconnect
            return

        # ESP2 gateways which cannot report a base id of their own: a FGW14-USB uses the base
        # id of the FAM14 on its bus, the reverse network bridge has none at all.
        # A FAM14 needs the special (bus locking) request, a FAM-USB answers the normal one,
        # and an ESP2 gateway reached over tcp (`lan-gw-esp2`, e.g. a serial gateway published
        # with socat) forwards that request to whatever hangs behind it - all of them are
        # queried, so the base id never has to be entered by hand.
        if GatewayDeviceType.is_esp2_gateway(self.dev_type) and self.dev_type not in (
                GatewayDeviceType.GatewayEltakoFAM14, GatewayDeviceType.GatewayEltakoFAMUSB,
                GatewayDeviceType.LAN_ESP2):
            return

        if self._base_id_query_done or self._base_id_query_lock.locked():
            LOGGER.debug("[Gateway] [Id: %d] Base id/version query already done or running - skipped.",
                         self.dev_id)
            return

        async with self._base_id_query_lock:
            if self._base_id_query_done:
                return

            # the request of a FAM14 locks the bus and switches the receive callback off, so it
            # is one of the operations which need the bus for themselves
            if not self.try_acquire_bus("base id / version request"):
                self._base_id_query_done = False    # try again after the next connect
                return
            self._base_id_query_done = True

            LOGGER.debug("[Gateway] [Id: %d] Query for base id and version info.", self.dev_id)
            try:
                reported_base_id = await asyncio.wait_for(
                    self._bus.send_base_id_request(), timeout=BASE_ID_REQUEST_TIMEOUT)
                # ESP2 reports the base id through an 0x8B98 telegram, which is
                # handled by _handle_received_message. ESP3 returns the four
                # bytes directly from the common command; persist and publish
                # that result here so USB300/LAN gateways no longer stay at
                # 00-00-00-00 after an update.
                if isinstance(reported_base_id, (bytes, bytearray)) and len(reported_base_id) == 4:
                    self._attr_base_id = AddressExpression((bytes(reported_base_id), None))
                    self._fire_base_id_change_handlers(self.base_id)
                await asyncio.wait_for(self._bus.send_version_request(), timeout=BASE_ID_REQUEST_TIMEOUT)
            except asyncio.TimeoutError:
                self._base_id_query_done = False
                LOGGER.warning("[Gateway] [Id: %d] Base id/version request did not answer within %d s. "
                               "Telegram reception can be blocked in this state - use the "
                               "'serial reconnection' button of the gateway to recover.",
                               self.dev_id, BASE_ID_REQUEST_TIMEOUT)
            except Exception as e:  # noqa: BLE001
                self._base_id_query_done = False
                LOGGER.warning("[Gateway] [Id: %d] Cannot query base id/version: %s", self.dev_id, e)
            finally:
                self.release_bus()



    def add_base_id_change_handler(self, handler):
        self._base_id_change_handlers.append(handler)

    def remove_base_id_change_handler(self, handler):
        """Remove a listener registered for runtime Base-ID changes."""
        try:
            self._base_id_change_handlers.remove(handler)
        except ValueError:
            pass

    def _fire_base_id_change_handlers(self, base_id: AddressExpression):
        for handler in self._base_id_change_handlers:
            self.hass.create_task(
                handler(base_id)
            )

    def add_repeater_mode_change_handler(self, handler):
        self._repeater_mode_change_handlers.append(handler)

    def _fire_repeater_mode_change_handlers(self, mode: int):
        for handler in self._repeater_mode_change_handlers:
            self.hass.create_task(
                handler(mode)
            )

    def add_connection_state_changed_handler(self, handler):
        self._connection_state_handlers.append(handler)
        self._fire_connection_state_changed_event(self._bus.is_active())


    def _fire_connection_state_changed_event(self, status):
        for handler in self._connection_state_handlers:
            self.hass.create_task(
                handler(status)
            )


    def set_last_message_received_handler(self, handler):
        self._last_message_received_handler = handler


    def _fire_last_message_received_event(self):
        self._last_message_received_at = datetime.now(UTC)
        if self._last_message_received_handler:
            self.hass.create_task(
                self._last_message_received_handler(self._last_message_received_at.replace(tzinfo=pytz.UTC))
            )

    @property
    def last_message_received_at(self):
        """UTC timestamp of the last telegram received from this gateway."""
        return self._last_message_received_at


    def set_received_message_count_handler(self, handler):
        self._received_message_count_handler = handler


    def _fire_received_message_count_event(self):
        self._received_message_count += 1
        if self._received_message_count_handler:
            self.hass.create_task(
                self._received_message_count_handler( self._received_message_count ),
            )

    def report_message_stats(self, data=None):
        """Received message from bus in HA loop. (Actions needs to run outside bus thread!)"""
        self._fire_received_message_count_event()
        self._fire_last_message_received_event()


    def _record_telegram(self, msg: ESP2Message, direction: TelegramDirection) -> None:
        """Hand over the telegram to the telegram logger, the bus member registry and the
        device activity tracker.

        The bus member registry and the activity tracker run independently of the telegram
        logging setting: the bus member registry holds the channel layout of multi channel
        devices, and the long term information of the tracker (has this device ever reported?
        how often?) is needed exactly when something does not work.
        """
        telegram_logger = get_telegram_logger(self.hass)
        if telegram_logger is not None:
            telegram_logger.record_message(self, msg, direction.value)

        try:
            telegram = prettify(msg) if type(msg) is ESP2Message else msg
        except Exception as e:  # noqa: BLE001 - a telegram which cannot be parsed must not break the bus
            LOGGER.debug("[Gateway] [Id: %s] Cannot prettify telegram: %s", self.dev_id, e)
            return

        note_telegram(self.hass, self, telegram)

        activity_tracker = get_activity_tracker(self.hass)
        if activity_tracker is not None:
            try:
                if isinstance(telegram, POLLING_MESSAGE_TYPES):
                    return
                address, _local_address = resolve_addresses(self, telegram)
                if address:
                    data = getattr(telegram, 'data', None)
                    activity_tracker.record(
                        address, direction.value, type(telegram).__name__, gateway=self,
                        data=b2s(bytes(data)) if isinstance(data, (bytes, bytearray)) else None)
            except Exception as e:  # noqa: BLE001 - tracking must never break the bus
                LOGGER.debug("[Gateway] [Id: %s] Cannot track device activity: %s", self.dev_id, e)


    # pyserial validates the baud rate even for a socket url, where it is meaningless (the
    # real rate is set on the device by whoever publishes it). -1 of the LAN types is rejected
    # with "Not a valid baudrate", which crashed the reader thread in an endless retry loop.
    DEFAULT_BAUD_RATE_FOR_URL = 57600

    def _esp2_connection(self) -> tuple[str, int]:
        """(url, baud rate) RS485SerialInterfaceV2 is opened with.

        An ESP2 gateway reached over the network (`lan-gw-esp2`) has no device file: its
        configuration provides a host and a port. pyserial opens a tcp connection for the url
        `socket://<host>:<port>`, so the same serial interface serves both cases.

        This makes a serial gateway usable from a container which cannot access usb: publish
        the port on the host (`dev/share-serial.sh` runs socat) and configure the gateway as
        `lan-gw-esp2` with that host and port.
        """
        path = str(self.serial_path or "")
        baud_rate = self.baud_rate

        if GatewayDeviceType.is_lan_gateway(self.dev_type):
            if '://' not in path:       # not already a pyserial url like socket://host:5100
                path = f"socket://{path}:{self.port}"
            if not baud_rate or baud_rate <= 0:
                baud_rate = self.DEFAULT_BAUD_RATE_FOR_URL

        return path, baud_rate

    def _init_bus(self):
        self._received_message_count = 0
        self._fire_received_message_count_event()

        if GatewayDeviceType.is_esp2_gateway(self.dev_type):
            url, baud_rate = self._esp2_connection()
            LOGGER.debug("[Gateway] [Id: %s] ESP2 connection: %s (baud rate %s)",
                         self.dev_id, url, baud_rate)
            self._bus = RS485SerialInterfaceV2(url,
                                               baud_rate=baud_rate,
                                               callback=self._callback_receive_message_from_serial_bus,
                                               delay_message=self._message_delay,
                                               auto_reconnect=self._auto_reconnect,
                                               reconnection_timeout=self._reconnect_timeout)

        elif GatewayDeviceType.is_lan_gateway(self.dev_type) and not GatewayDeviceType.is_esp2_gateway(self.dev_type):
            self._bus = ESP3TCPInterface(host=self.serial_path,
                                               port=self.port,
                                               callback=self._callback_receive_message_from_serial_bus,
                                               esp2_translation_enabled=True,
                                               auto_reconnect=self._auto_reconnect,
                                               reconnection_timeout=self._reconnect_timeout)
        else:
            self._bus = ESP3SerialInterface(filename=self.serial_path,
                                               callback=self._callback_receive_message_from_serial_bus,
                                               esp2_translation_enabled=True,
                                               auto_reconnect=self._auto_reconnect,
                                               reconnection_timeout=self._reconnect_timeout)

        self._bus.set_status_changed_handler(self._fire_connection_state_changed_event)


    def _register_device(self) -> None:
        device_registry = dr.async_get(self.hass)
        device_registry.async_get_or_create(
            config_entry_id=self.config_entry_id,
            identifiers={(DOMAIN, self.serial_path)},
            manufacturer=MANUFACTURER,
            name= self.dev_name,
            model=self.model,
        )


    ### address validation functions

    def validate_sender_id(self, sender_id: AddressExpression, device_name: str = "") -> bool:
        if GatewayDeviceType.is_transceiver(self.dev_type):
            return self.sender_id_validation_by_transmitter(sender_id, device_name)
        elif GatewayDeviceType.is_bus_gateway(self.dev_type):
            return self.sender_id_validation_by_bus_gateway(sender_id, device_name)
        return False


    def sender_id_validation_by_transmitter(self, sender_id: AddressExpression, device_name: str = "") -> bool:
        # Without a known base id there is nothing to compare against (it is queried from the
        # gateway right after the connection is established). Validating against the
        # placeholder 00-00-00-00 would mark every correct sender id as wrong.
        if self.base_id is None or self.base_id[0][0] != 0xFF:
            LOGGER.debug(f"{device_name}: Base id of gateway '{self.dev_name}' is not available yet - "
                         f"sender id {b2s(sender_id[0])} not validated.")
            return True

        result = config_helpers.compare_enocean_ids(self.base_id[0], sender_id[0])
        if not result:
            LOGGER.warning(f"{device_name}: Sender id {b2s(sender_id[0])} is not in the base id range of "
                           f"gateway '{self.dev_name}' ({getattr(self.dev_type, 'value', self.dev_type)}); expected "
                           f"{b2s(self.base_id[0])[0:8]}-XX. Telegrams with a foreign sender id are "
                           f"not transmitted by the gateway.")
        return result


    def sender_id_validation_by_bus_gateway(self, sender_id: AddressExpression, device_name: str = "") -> bool:
        return True # because no sender telegram is leaving the bus into wireless, only status update of the actuators and those ids are bease on the baseId.


    def validate_dev_id(self, dev_id: AddressExpression, device_name: str = "") -> bool:
        if GatewayDeviceType.is_transceiver(self.dev_type):
            return self.dev_id_validation_by_transmitter(dev_id, device_name)
        elif GatewayDeviceType.is_bus_gateway(self.dev_type):
            return self.dev_id_validation_by_bus_gateway(dev_id, device_name)
        return False


    def dev_id_validation_by_transmitter(self, dev_id: AddressExpression, device_name: str = "") -> bool:
        # Wireless devices are identified by their EnOcean chip id, which can have any prefix.
        # Only FF-XX-XX-XX is a base id range. What cannot be received over the air is a local
        # address of the RS485 bus.
        result = not config_helpers.compare_enocean_ids(b'\x00\x00\x00\x00', dev_id[0], len=2)
        if not result:
            LOGGER.warning(f"{device_name}: Device id {b2s(dev_id[0])} is not a wireless address; gateway "
                           f"'{self.dev_name}' ({getattr(self.dev_type, 'value', self.dev_type)}) is a wireless transceiver and expects "
                           f"the EnOcean id of the device, like 05-96-2C-01 or FF-XX-XX-XX. Local bus addresses (00-00-XX-XX) only work with a bus gateway "
                           f"(FAM14, FGW14-USB).")
        return result


    def dev_id_validation_by_bus_gateway(self, dev_id: AddressExpression, device_name: str = "") -> bool:
        result = config_helpers.compare_enocean_ids(b'\x00\x00\x00\x00', dev_id[0], len=2)
        if not result:
            LOGGER.warning(f"{device_name}: Device id {b2s(dev_id[0])} is not a local bus address; gateway "
                           f"'{self.dev_name}' ({getattr(self.dev_type, 'value', self.dev_type)}) is a bus gateway and expects "
                           f"00-00-XX-XX.")
        return result



    ### -----------------------------------------------------------------------------------
    ### exclusive access to the bus
    ### -----------------------------------------------------------------------------------

    @property
    def is_bus_busy(self) -> bool:
        """True while an operation has the bus for itself (scan, teach-in, base id request)."""
        return self._bus_busy_reason is not None

    @property
    def bus_busy_reason(self) -> str | None:
        """What is occupying the bus right now, for the log and the web ui."""
        return self._bus_busy_reason

    @property
    def bus_generation(self) -> int:
        """Number of the current bus lock - pass it to release_bus() from a background thread."""
        return self._bus_generation

    @property
    def is_bus_cancelled(self) -> bool:
        """True after cancel_bus_operation(): a running loop must stop at its next step."""
        return self._bus_cancelled.is_set()

    def try_acquire_bus(self, reason: str) -> bool:
        """Take the bus for one operation. False if somebody else already has it.

        Deliberately non-blocking: two scans in parallel are not a queueing problem but a
        mistake, and the caller can say so ('already_running') instead of hanging.
        """
        if not self._bus_lock.acquire(blocking=False):
            LOGGER.warning("[Gateway] [Id: %s] '%s' was refused - the bus is busy with '%s'.",
                           self.dev_id, reason, self._bus_busy_reason)
            return False
        self._bus_busy_reason = reason
        self._bus_generation += 1
        # a cancel belongs to the operation which was running, never to the next one
        self._bus_cancelled.clear()
        # the flag is what the web ui and the detection have always looked at
        self._reading_memory_of_devices_is_running.set()
        LOGGER.info("[Gateway] [Id: %s] '%s' has the bus (generation %d) - other telegrams wait.",
                    self.dev_id, reason, self._bus_generation)
        return True

    def release_bus(self, generation: int | None = None) -> None:
        """Give the bus back and send what was waiting for it.

        `generation` is the number try_acquire_bus produced for *this* operation. A release
        which names an older one is ignored: an operation which was cancelled still runs its
        own `finally` afterwards, and without this check it would take the bus away from the
        one which started in the meantime.
        """
        if generation is not None and generation != self._bus_generation:
            LOGGER.debug("[Gateway] [Id: %s] A release of bus generation %s arrived while %s "
                         "has the bus - ignored.", self.dev_id, generation, self._bus_generation)
            return
        if self._bus_busy_reason is None:
            return
        reason = self._bus_busy_reason
        self._bus_busy_reason = None
        self._reading_memory_of_devices_is_running.clear()
        try:
            self._bus_lock.release()
        except RuntimeError:        # never acquired - nothing to release
            pass
        LOGGER.info("[Gateway] [Id: %s] '%s' released the bus.", self.dev_id, reason)
        self._send_deferred_messages()

    def cancel_bus_operation(self) -> dict:
        """Stop whatever holds the bus and give the bus back - the emergency exit of the web ui.

        Two steps, because two different failures have to be cured:

        1. the **cancel flag** asks the running loop to stop between two bus requests. That is
           the clean end: the scan unlocks the bus in the library and reception continues.
        2. the lock is released **anyway**. A scan which hangs in a serial read does not reach
           its own `finally` for minutes, and until then every command of Home Assistant is
           queued and eventually dropped - which is exactly what "the bus hangs" looks like.

        Calling it while nothing runs is allowed and does nothing beyond arming the flag: from
        the outside a hanging operation cannot be told apart from none, so the signal must be
        sendable whenever somebody believes the bus is stuck. The generation counter makes sure
        the cancelled operation cannot release the bus of the next one when it finally ends.
        """
        reason = self._bus_busy_reason
        self._bus_cancelled.set()
        waiting = len(self._deferred_messages)
        if reason is None:
            LOGGER.info("[Gateway] [Id: %s] Cancel requested - the bus was already free.",
                        self.dev_id)
            return {'gateway_id': self.dev_id, 'was_busy': False, 'reason': None,
                    'released': False, 'messages_waiting': waiting}

        LOGGER.warning("[Gateway] [Id: %s] '%s' was cancelled from the web ui - the bus is "
                       "released now, %d message(s) were waiting for it.",
                       self.dev_id, reason, waiting)
        self.release_bus()
        return {'gateway_id': self.dev_id, 'was_busy': True, 'reason': reason,
                'released': True, 'messages_waiting': waiting}

    @contextmanager
    def exclusive_bus_access(self, reason: str):
        """`with gateway.exclusive_bus_access('bus scan'):` - raises BusBusyError if occupied."""
        if not self.try_acquire_bus(reason):
            raise BusBusyError(f"The bus of gateway {self.dev_id} is busy with "
                               f"'{self._bus_busy_reason}'.")
        generation = self._bus_generation
        try:
            yield self
        finally:
            self.release_bus(generation)

    def _defer_message(self, msg: ESP2Message) -> None:
        """Remember a command which arrived while the bus was busy."""
        self._deferred_messages.append((time.monotonic(), msg))
        # the first command which has to wait is a warning: "I switched and nothing happened"
        # must be explainable from the log at the default level (issue #248)
        log = LOGGER.warning if len(self._deferred_messages) == 1 else LOGGER.info
        log("[Gateway] [Id: %s] The bus is busy with '%s' - message %s waits (%d in the "
            "queue).", self.dev_id, self._bus_busy_reason, msg, len(self._deferred_messages))

    def _send_deferred_messages(self) -> None:
        """Send what waited for the bus. Runs after an exclusive operation finished.

        A command which waited longer than BUS_DEFER_SECONDS is dropped instead of sent: a
        switch command which arrives minutes late is worse than none, and a bus scan takes
        minutes. What was dropped is logged - it never disappears silently.
        """
        waiting, self._deferred_messages = list(self._deferred_messages), deque(
            maxlen=BUS_DEFERRED_LIMIT)
        if not waiting:
            return

        now = time.monotonic()
        fresh = [msg for queued_at, msg in waiting if now - queued_at <= BUS_DEFER_SECONDS]
        expired = len(waiting) - len(fresh)
        if expired:
            LOGGER.warning("[Gateway] [Id: %s] %d message(s) waited longer than %d s for the bus "
                           "and were dropped.", self.dev_id, expired, BUS_DEFER_SECONDS)
        if not fresh:
            return

        LOGGER.info("[Gateway] [Id: %s] Sending %d message(s) which waited for the bus.",
                    self.dev_id, len(fresh))
        # this can run in the thread of the scan - the sending itself belongs to the event loop
        for msg in fresh:
            try:
                self.hass.add_job(self._callback_send_message_to_serial_bus, msg)
            except Exception as e:  # noqa: BLE001 - one message must not stop the others
                LOGGER.warning("[Gateway] [Id: %s] Cannot send the waiting message %s: %s",
                               self.dev_id, msg, e)

    async def read_memory_of_all_bus_members(self):
        if self.is_bus_busy:
            LOGGER.info("[Gateway] [Id: %s] Reading the device memories was skipped - the bus is "
                        "busy with '%s'.", self.dev_id, self.bus_busy_reason)
            return
        await asyncio.to_thread(asyncio.run, self._read_memory_of_all_bus_members())


    async def _read_memory_of_all_bus_members(self):
        if not GatewayDeviceType.can_access_bus_memory(self.dev_type):
            LOGGER.warning("[Gateway] [Id: %s] Reading the device memories was skipped - only a "
                           "FAM14 can read them.", self.dev_id)
            return
        if not self.try_acquire_bus("reading the device memories"):
            return
        generation = self._bus_generation
        try:
            await request_memory_of_all_devices(self._bus)
        except Exception as e:   # noqa: BLE001 - a telegram must never kill the receiving thread
            LOGGER.exception(f"[Gateway] [Id: {self.dev_id}] {e}")
        finally:
            self.release_bus(generation)




    def reconnect(self):
        try:
            LOGGER.info("[Gateway] [Id: %d] Connection Restart", self.dev_id)
            self._bus.stop()
            if self._bus_started:
                self._bus.join(10)    # wait until thread is really stopped
            self._bus_started = False
            LOGGER.debug("[Gateway] [Id: %d] Connection stopped", self.dev_id)
            self._init_bus()
            if self._start_bus():
                self.request_repeater_mode()
            else:
                self.hass.loop.call_soon_threadsafe(self._watch_missing_port)
        except Exception as e:   # noqa: BLE001 - a telegram must never kill the receiving thread
            LOGGER.exception(f"[Gateway] [Id: {self.dev_id}] {e}")


    # How often a gateway whose device file is missing looks for it again.
    MISSING_PORT_RECHECK = timedelta(seconds=60)

    def _missing_device_file(self) -> str | None:
        """The configured device file if it does not exist, else None.

        Only a local device path (/dev/...) is checked. A network gateway, a pyserial url
        (socket://, rfc2217://) and the simulator have no file which could be missing.
        """
        path = str(self.serial_path or "")
        if (GatewayDeviceType.is_lan_gateway(self.dev_type) or '://' in path
                or not path.startswith('/dev/')):
            return None
        return None if os.path.exists(path) else path

    def _start_bus(self) -> bool:
        """Start the bus thread, unless the device file of the gateway does not exist.

        Started on a missing file the library retries every 10 seconds and logs a complete
        traceback each time - a gateway with a wrong or placeholder port (an imported .eodm
        file has none, see config_import) filled the log with thousands of them. One warning
        says the same, the port is looked for again by _watch_missing_port().
        """
        missing = self._missing_device_file()
        if missing:
            if not self._missing_port_logged:
                LOGGER.warning("[Gateway] [Id: %s] Serial port %s does not exist - the gateway "
                               "stays disconnected. Correct the port in the gateway settings or "
                               "plug the gateway in; it is looked for again every %d seconds.",
                               self.dev_id, missing, self.MISSING_PORT_RECHECK.total_seconds())
                self._missing_port_logged = True
            return False
        if self._missing_port_logged:
            LOGGER.info("[Gateway] [Id: %s] Serial port %s is available now - connecting.",
                        self.dev_id, self.serial_path)
            self._missing_port_logged = False
        self._bus.start()
        self._bus_started = True
        return True

    def _watch_missing_port(self) -> None:
        """Look for the missing device file every MISSING_PORT_RECHECK, start once it exists."""
        if self._port_watch_unsub is not None:
            return

        @callback
        def _check(_now=None):
            if self._bus_started or self._start_bus():
                self._stop_watching_port()

        self._port_watch_unsub = async_track_time_interval(self.hass, _check,
                                                           self.MISSING_PORT_RECHECK)

    def _stop_watching_port(self) -> None:
        if self._port_watch_unsub is not None:
            self._port_watch_unsub()
            self._port_watch_unsub = None

    async def async_setup(self):
        """Initialized serial bus and register callback function on HA event bus."""
        if not self._start_bus():
            self._watch_missing_port()

        LOGGER.debug("[Gateway] [Id: %d] Was started.", self.dev_id)

        # receive messages from HA event bus
        event_id = config_helpers.get_bus_event_type(gateway_id=self.dev_id, function_id=SIGNAL_SEND_MESSAGE)
        LOGGER.debug("[Gateway] [Id: %s] Register gateway bus for message event_id %s", self.dev_id, event_id)
        self.dispatcher_disconnect_handle = async_dispatcher_connect(
            self.hass, event_id, self._callback_send_message_to_serial_bus
        )

        # Register home assistant service for sending arbitrary telegrams.
        #
        # The service will be registered for each gateway, as the user
        # might have different gateways that cause the eltako relays
        # only to react on them.
        service_name = config_helpers.get_bus_event_type(gateway_id=self.dev_id, function_id=SIGNAL_SEND_MESSAGE_SERVICE)
        LOGGER.debug("[Gateway] [Id: %s] Register send message service %s", self.dev_id, service_name)
        self.hass.services.async_register(DOMAIN, service_name, self.async_service_send_message)


    # Names accepted for the sender address of the send message service. 'id' is the
    # documented one, the others are what users intuitively enter (and what other
    # integrations call it) - accepting them saves a lot of guessing.
    SENDER_ID_SERVICE_FIELDS = ("id", "sender_id", "sender", "address")

    @classmethod
    def get_sender_id_of_service_call(cls, data: dict) -> AddressExpression:
        """Read the sender address out of the data of a send message service call.

        Accepts every field name of SENDER_ID_SERVICE_FIELDS and both notations of an
        address: 'FF-A7-96-82' (string) and 0xFFA79682 (number, e.g. when the yaml editor
        turns the unquoted value into an int). Raises ValueError if there is none.
        """
        for field in cls.SENDER_ID_SERVICE_FIELDS:
            value = data.get(field, None)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                continue

            if isinstance(value, bool):     # bool is an int - and never an address
                raise ValueError(f"Field '{field}' of the sender id is not an address: {value}")

            if isinstance(value, int):
                value = b2s(value.to_bytes(4, 'big'))

            return AddressExpression.parse(str(value).strip())

        raise ValueError(f"No sender id given. Use one of the fields: "
                         f"{', '.join(cls.SENDER_ID_SERVICE_FIELDS)}")

    # Command Section
    async def async_service_send_message(self, event, raise_exception=False) -> None:
        """Send an arbitrary message with the provided eep."""
        LOGGER.debug(f"[Service Send Message: {event.service}] Received event data: {event.data}")

        try:
            sender_id:AddressExpression = self.get_sender_id_of_service_call(event.data)
        except Exception as e:
            LOGGER.error(f"[Service Send Message: {event.service}] No valid sender id defined. ({e}) "
                         f"Given data: {dict(event.data)}")
            if raise_exception:
                raise e
            return

        # Only a warning: the telegram is sent anyway (a foreign sender id can be intended,
        # e.g. for a FTS14EM input). But it is the usual reason for 'nothing happens':
        # a wireless transceiver only transmits sender ids of its own base id range.
        self.validate_sender_id(sender_id, f"[Service Send Message: {event.service}]")

        sender_eep_str = event.data.get("eep", None)
        try:
            sender_eep:EEP = EEP.find(sender_eep_str)
        except Exception as e:
            LOGGER.error(f"[Service Send Message: {event.service}] No valid eep defined. "
                         f"(Given eep: {sender_eep_str})")
            if raise_exception:
                raise e
            return


        # prepare all arguements for eep constructor
        import inspect
        sig = inspect.signature(sender_eep.__init__)
        eep_init_args = [param.name for param in sig.parameters.values() if param.kind == param.POSITIONAL_OR_KEYWORD]
        knargs = {filter_key:event.data[filter_key] for filter_key in eep_init_args if filter_key in event.data and filter_key != 'self'}
        LOGGER.debug(f"[Service Send Message: {event.service}] Provided EEP ({sender_eep.__name__}) args: {knargs})")
        uknargs = {filter_key:0 for filter_key in eep_init_args if filter_key not in event.data and filter_key != 'self'}
        LOGGER.debug(f"[Service Send Message: {event.service}] Missing EEP ({sender_eep.__name__}) args: {uknargs})")
        eep_args = knargs
        eep_args.update(uknargs)

        # The protocol library models these two A5-10-06 fields as enums. Service data comes
        # from YAML/JSON and therefore contains primitive numbers; convert them at the boundary
        # instead of requiring callers to know the library's internal Python types.
        if sender_eep_str == 'A5-10-06':
            from eltakobus import A5_10_06

            for field, enum_type in (
                ('mode', A5_10_06.HeaterMode),
                ('priority', A5_10_06.ControllerPriority),
            ):
                if field in eep_args and not isinstance(eep_args[field], enum_type):
                    try:
                        eep_args[field] = enum_type(eep_args[field])
                    except ValueError:
                        # ControllerPriority uses a protocol ``code`` which is intentionally
                        # different from the enum value. Keep unknown values unchanged so the
                        # normal encoder error handling below reports them without raising here.
                        eep_args[field] = next(
                            (member for member in enum_type
                             if getattr(member, 'code', None) == eep_args[field]),
                            eep_args[field],
                        )

        try:
            eep:EEP = sender_eep(**eep_args)
        except Exception as e:
            LOGGER.error(f"[Service Send Message: {event.service}] Cannot build telegram of eep "
                         f"{sender_eep_str} with the given values {eep_args}: {e}")
            if raise_exception:
                raise e
            return

        try:
            # create message
            msg = eep.encode_message(sender_id[0])
            LOGGER.debug(f"[Service Send Message: {event.service}] Generated message: {msg} Serialized: {msg.serialize().hex()}")
            # send message
            self.send_message(msg)
        except Exception as e:
            LOGGER.error(f"[Service Send Message: {event.service}] Cannot send message.", exc_info=True, stack_info=True)
            if raise_exception:
                raise e



    def send_message(self, msg: ESP2Message):
        """Put message on RS485 bus. First the message is put onto HA event bus so that other automations can react on messages."""
        event_id = config_helpers.get_bus_event_type(gateway_id=self.dev_id, function_id=SIGNAL_SEND_MESSAGE)
        dispatcher_send(self.hass, event_id, msg)
        dispatcher_send(self.hass, ELTAKO_GLOBAL_EVENT_BUS_ID, {'gateway':self, 'esp2_msg': msg})


    def unload(self):
        """Disconnect callbacks established at init time."""
        self._stop_watching_port()
        if self.dispatcher_disconnect_handle:
            self._reading_memory_of_devices_is_running.clear()
            self._bus.stop()
            if self._bus_started:   # join() of a never started thread raises
                self._bus.join()
            LOGGER.debug("[Gateway] [Id: %d] Was stopped.", self.dev_id)
            self.dispatcher_disconnect_handle()
            self.dispatcher_disconnect_handle = None

    def request_repeater_mode(self):
        # this goes past _callback_send_message_to_serial_bus straight onto the bus, so it needs
        # its own check - it is a question to the gateway and cannot be queued sensibly
        if self.is_bus_busy:
            LOGGER.info("[Gateway] [Id: %s] The repeater mode request was skipped - the bus is "
                        "busy with '%s'.", self.dev_id, self.bus_busy_reason)
            return
        self.hass.create_task(
            self._bus.send_repeater_mode_request()
        )

    def set_repeater_mode(self, mode):
        if self.is_bus_busy:
            raise BusBusyError(f"The repeater mode cannot be set: the bus of gateway "
                               f"{self.dev_id} is busy with '{self.bus_busy_reason}'.")
        self.hass.create_task(
            self._bus.send_repeater_mode(mode)
        )

    def _callback_send_message_to_serial_bus(self, msg):
        """Send one telegram. Called from the dispatcher and by the deferred queue.

        While an exclusive operation has the bus (a scan, a teach-in, the base id request of a
        FAM14), nothing else may be put on it: the devices answer the running operation, and a
        telegram in between disturbs those answers. Such a command is therefore queued and sent
        when the bus is free again - see _send_deferred_messages.
        """
        if self.is_bus_busy and isinstance(msg, (ESP2Message, VLDMessage)):
            self._defer_message(msg)
            return

        if self._bus.is_active():
            if isinstance(msg, (ESP2Message, VLDMessage)):
                bus_msg = msg if isinstance(msg, VLDMessage) else self._to_local_bus_message(msg)
                serialized = getattr(bus_msg, 'serialize', None)
                serialized_text = serialized().hex() if callable(serialized) else repr(bus_msg)
                LOGGER.debug("[Gateway] [Id: %d] Send message: %s - Serialized: %s",
                             self.dev_id, bus_msg, serialized_text)

                # record outgoing telegram for logging and analysis
                self._record_telegram(bus_msg, TelegramDirection.OUTGOING)

                # put message on serial bus
                self.hass.create_task(
                    self._send_message_serialized(bus_msg)
                )
                dispatcher_send(self.hass, ELTAKO_GLOBAL_EVENT_BUS_ID, {'gateway':self, 'esp2_msg': msg})
        else:
            LOGGER.warning("[Gateway] [Id: %d] Serial port %s is not available!!! message (%s) was not sent.", self.dev_id, self.serial_path, msg)

    def _to_local_bus_message(self, msg: ESP2Message) -> ESP2Message:
        """Translate an external sender address to the local address used on an RS485 bus.

        FAM14/FGW14 telegrams use ``00-00-00-xx`` on the wire.  Home Assistant and the
        global EnOcean view use the external address (bus base id plus the local offset).
        A wireless gateway must keep external addresses, therefore this conversion only
        applies to bus gateways and gateways explicitly attached to a bus gateway.
        """
        if not (GatewayDeviceType.is_bus_gateway(self.dev_type) or self.bus_gateway_id is not None):
            return msg

        base_id = self.base_id
        if base_id is None or int.from_bytes(base_id[0], 'big') == 0:
            return msg
        # A FGW14-USB is a wired bus transport and has no radio Base-ID of its own.
        # Older configurations can contain a value such as 00-01-00-00 from a previous
        # sender-address convention.  Treating that value as a real Base-ID makes
        # 00-01-00-xx look like an external address and rewrites it to 00-00-00-xx - the
        # actuator address itself.  Only a genuine EnOcean Base-ID (the FF range) may be
        # used for this external-to-local conversion; configured bus controller senders
        # must otherwise be transmitted unchanged.
        if base_id[0][0] != 0xFF:
            return msg
        raw_address = getattr(msg, 'address', None)
        if not isinstance(raw_address, (bytes, bytearray)) or len(raw_address) != 4:
            return msg

        address = AddressExpression((bytes(raw_address), None))
        if address.is_local_address():
            return msg

        base = int.from_bytes(base_id[0], 'big')
        external = int.from_bytes(address[0], 'big')
        offset = external - base
        if not 0 <= offset <= 0x7F:
            return msg

        body = bytearray(msg.body)
        body[-5:-1] = offset.to_bytes(4, 'big')
        return ESP2Message(bytes(body))

    async def _send_message_serialized(self, msg):
        """Send one message while respecting the gateway's half-duplex spacing.

        Home Assistant schedules each dispatcher callback independently. Without a
        lock, a burst of commands can overlap on the same ESP3/ESP2 gateway. The
        configured delay is measured between completed sends, so a slow send never
        causes the next command to start too early. The lock is released even when
        the underlying communicator raises, allowing later commands to proceed.
        """
        async with self._send_lock:
            delay = self._message_delay
            try:
                delay = max(0.0, float(delay)) if delay is not None else 0.0
            except (TypeError, ValueError):
                LOGGER.warning(
                    "[Gateway] [Id: %d] Invalid message_delay %r; treating it as 0.",
                    self.dev_id,
                    delay,
                )
                delay = 0.0

            loop = asyncio.get_running_loop()
            if self._last_message_sent_at is not None:
                remaining = self._last_message_sent_at + delay - loop.time()
                if remaining > 0:
                    await asyncio.sleep(remaining)

            if isinstance(msg, VLDMessage):
                destination = getattr(msg, 'destination', None)
                if destination is None:
                    raise ValueError("An outbound VLD telegram requires a destination ID")
                await self._bus.send(msg.to_esp3_frame(destination=destination))
            else:
                await self._bus.send(msg)
            self._last_message_sent_at = loop.time()


    def _callback_receive_message_from_serial_bus(self, message:ESP2Message):
        """Handle Eltako device's callback.

        This is the callback function called by python-enocan whenever there
        is an incoming message.

        This function runs in the serial reader thread of the library. An exception escaping
        from here kills that thread (see eltakobus.serial.run) - the connection then looks
        active while no telegram is received anymore. Therefore everything is wrapped.
        """
        try:
            self._handle_received_message(message)
        except Exception as e:  # noqa: BLE001 - the reader thread must survive anything
            LOGGER.error("[Gateway] [Id: %s] Error while handling received message %s: %s",
                         self.dev_id, message, e, exc_info=True)


    def _handle_received_message(self, message:ESP2Message):
        """Process one received telegram. Never call directly, see the callback above."""

        # record every incoming telegram (including bus polling) for logging and analysis.
        # The telegram logger itself decides what is relevant and is called first so that
        # nothing gets lost by the filters below.
        self._record_telegram(message, TelegramDirection.INCOMING)

        if type(message) not in [EltakoPoll]:
            LOGGER.debug("[Gateway] [Id: %d] Received message: %s", self.dev_id, message)
            local_message = None
            self.report_message_stats()

            message_body = getattr(message, 'body', b'')

            # received base id (ESP2/control telegrams only; native VLD has no body)
            if message_body[:2] == b'\x8b\x98':
                LOGGER.debug("[Gateway] [Id: %d] Received base id: %s", self.dev_id, b2s(message.body[2:6]))
                self._attr_base_id = AddressExpression( (message.body[2:6], None) )
                self._fire_base_id_change_handlers(self.base_id)

            # received repeater mode
            if message_body[:2] == b'\x8b\x99':
                LOGGER.debug("[Gateway] [Id: %d] Received Repeater mode: Filter %s, Repeater Level %s", self.dev_id, b2s(message.body[2:3]), b2s(message.body[3:4]))
                self._fire_repeater_mode_change_handlers( int.from_bytes(message.body[3:4]) )

            # A serial/TCP bridge attached to an FGW14 cannot report a base id. When it is
            # configured as a member of another bus gateway, use that gateway as the canonical
            # address space so entities configured under the FAM14 can consume the telegram.
            global_gateway = self._bus_gateway_for_global_events()
            global_base_id = self.base_id

            # only send messages to HA when the canonical base id is known
            if int.from_bytes(global_base_id[0]) != 0:

                # Send message on local bus. Only devices configure to this gateway will receive those message.
                event_id = config_helpers.get_bus_event_type(gateway_id=self.dev_id, function_id=SIGNAL_RECEIVE_MESSAGE)
                dispatcher_send(self.hass, event_id, {'gateway':self, 'esp2_msg': message})

                if type(message) not in [EltakoDiscoveryRequest]:
                    # Send message on global bus with external/outside address
                    global_msg = prettify(message)
                    # do not change discovery and memory message addresses, base id will be sent upfront so that the receive known to whom the message belong
                    if type(message) in [EltakoWrappedRPS, EltakoWrapped4BS, RPSMessage, Regular1BSMessage, Regular4BSMessage, EltakoMessage]:
                        # The address is the last 4 bytes before the status byte of the 11 byte body.
                        address = AddressExpression((message.body[-5:-1], None))
                        if address.is_local_address():
                            local_message = message
                            address = address.add(global_base_id)
                            body = bytearray(message.body)
                            body[-5:-1] = bytearray(address[0])
                            global_msg = prettify(ESP2Message( bytes(body) ))

                    # VLD telegrams already carry an external ESP3 address and cannot be
                    # represented by ESP2's fixed 11-byte body; forward them unchanged.
                    if isinstance(message, VLDMessage):
                        global_msg = message
                    LOGGER.debug("[Gateway] [Id: %d] Forwared message (%s) in global bus", self.dev_id, global_msg)
                    dispatcher_send(self.hass, ELTAKO_GLOBAL_EVENT_BUS_ID,
                                    {'gateway': global_gateway or self, 'esp2_msg': global_msg})

                    # events are only fired for frontend
                    self.hass.bus.fire(ELTAKO_GLOBAL_EVENT_BUS_ID, {'gateway': {'name': self.dev_name, 'id': self.dev_id}, 'msg': config_helpers.telegram2json(global_msg, local_message)})

    def _bus_gateway_for_global_events(self):
        """Return the gateway whose address space owns this gateway's bus telegrams."""
        # Some diagnostic/test doubles are created without running __init__.
        # Treat the absent optional mapping exactly like the configured None
        # value instead of failing while processing an otherwise valid telegram.
        if getattr(self, '_bus_gateway_id', None) is None:
            return None
        candidate = self.hass.data.get(DATA_ELTAKO, {}).get(f"gateway_{self._bus_gateway_id}")
        if candidate is self or not isinstance(candidate, EnOceanGateway):
            return None
        return candidate


    @property
    def unique_id(self) -> str:
        """Return the unique id of the gateway."""
        return self.serial_path


    @property
    def serial_path(self) -> str:
        """Return the serial path of the gateway."""
        return self._attr_serial_path


    @property
    def dev_name(self) -> str:
        """Return the device name of the gateway."""
        return self._attr_dev_name


    @property
    def dev_id(self) -> int:
        """Return the device id of the gateway."""
        return self._attr_dev_id

    @property
    def dev_type(self) -> GatewayDeviceType:
        """Return the device type of the gateway."""
        return self._attr_dev_type


    @property
    def base_id(self) -> AddressExpression:
        """Return the effective base id of this gateway's address space.

        A gateway attached to another bus gateway inherits that gateway's base id.  Keeping
        the inheritance in this property means all existing send, receive and device lookup
        paths use the same base-id value; decentralized gateways without a bus mapping simply
        return their own configured base id.
        """
        bus_gateway = self._bus_gateway_for_global_events()
        if bus_gateway is not None:
            return bus_gateway.base_id

        # The referenced gateway may not have completed setup yet. Resolve its persisted base
        # id so startup order does not change the address space of a secondary gateway.
        bus_gateway_id = getattr(self, '_bus_gateway_id', None)
        if bus_gateway_id is not None:
            config = self.hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
            for gateway in config.get(CONF_GATEWAY, []) or []:
                try:
                    if int(gateway.get(CONF_ID, -1)) != int(bus_gateway_id):
                        continue
                except (TypeError, ValueError):
                    continue
                configured_base_id = gateway.get(CONF_BASE_ID)
                if configured_base_id:
                    try:
                        return AddressExpression.parse(configured_base_id)
                    except (TypeError, ValueError):
                        pass
                break
        return self._attr_base_id


    @property
    def sender_address_offset(self) -> AddressExpression:
        """Effective local sender offset for commands to wired bus devices.

        This is the effective sender range for every gateway. A gateway attached to a bus
        inherits the configured local offset of that bus. A decentralized/wireless gateway
        uses its own Base-ID because the radio hardware only permits Base-ID .. Base-ID + 127.
        The configured offset field is therefore only meaningful for bus gateways.
        """
        bus_gateway = self._bus_gateway_for_global_events()
        if bus_gateway is not None:
            return bus_gateway.sender_address_offset

        bus_gateway_id = getattr(self, '_bus_gateway_id', None)
        if bus_gateway_id is not None:
            config = self.hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
            for gateway in config.get(CONF_GATEWAY, []) or []:
                try:
                    if int(gateway.get(CONF_ID, -1)) != int(bus_gateway_id):
                        continue
                except (TypeError, ValueError):
                    continue
                configured = gateway.get(CONF_SENDER_ADDRESS_OFFSET)
                if configured:
                    try:
                        return AddressExpression.parse(configured)
                    except (TypeError, ValueError):
                        pass
                break

        if not GatewayDeviceType.is_bus_gateway(self.dev_type):
            # FAM-USB, USB300 and a TCP gateway without a bus assignment transmit in their
            # own radio address range. Do not use the local 00-00-B0-00 default here.
            try:
                if self.base_id and int.from_bytes(self.base_id[0], 'big') != 0:
                    return self.base_id
            except (AttributeError, TypeError, ValueError):
                pass
        return self._attr_sender_address_offset


    @property
    def model(self) -> str:
        """Return the model of the gateway."""
        return self._attr_model


    @property
    def identifier(self) -> str:
        """Return the identifier of the gateway."""
        return self._attr_identifier

    @property
    def message_delay(self) -> str:
        """Return the message delay of single telegrams to be sent."""
        return str(self._message_delay)

    @property
    def is_auto_reconnect_enabled(self) -> str:
        """Return if auto connected is enabled."""
        return str(self._auto_reconnect)

    @property
    def reconnect_timeout(self) -> str:
        """Return the delay before an automatic reconnect is attempted."""
        return str(self._reconnect_timeout)

    @property
    def bus_gateway_id(self) -> int | None:
        """Return the gateway whose address space receives this gateway's bus telegrams."""
        return self._bus_gateway_id


def detect() -> list[str]:
    """Return a list of candidate paths for USB Eltako gateways.

    This method is currently a bit simplistic, it may need to be
    improved to support more configurations and OS.
    """
    globs_to_test = ["/dev/serial/by-id/*", "/dev/serial/by-path/*"]
    found_paths = []
    for current_glob in globs_to_test:
        found_paths.extend(glob.glob(current_glob))

    return found_paths


def validate_path(path: str, baud_rate: int):
    """Return True if the provided path points to a valid serial port, False otherwise."""
    try:
        serial.serial_for_url(path, baud_rate, timeout=0.1)
        return True
    except serial.SerialException as exception:
        LOGGER.warning("Gateway path %s is invalid: %s", path, str(exception))
        return False
