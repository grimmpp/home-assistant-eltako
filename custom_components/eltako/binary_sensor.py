"""Support for Eltako binary sensors."""
from __future__ import annotations
from typing import Dict

from eltakobus.util import AddressExpression
from eltakobus.eep import (A5_07_01, A5_08_01, A5_14_01, A5_14_03, A5_14_05, A5_14_07, A5_14_08,
                           A5_14_09, A5_14_0A, A5_30_01, A5_30_03, D5_00_01, EEP,
                           F6_01_01, F6_02_01, F6_02_02, F6_05_01, F6_05_02, F6_10_00)

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant import config_entries
from homeassistant.const import CONF_DEVICE_CLASS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity import DeviceInfo, EntityDescription
from homeassistant.helpers.typing import ConfigType

import time

from .core.entity import ESP2Message, EltakoEntity, RestoreEntity, State, b2s, log_entities_to_be_added
from .const import CONF_INVERT_SIGNAL, DOMAIN, EVENT_BUTTON_PRESSED, LOGGER, MANUFACTURER, Platform
from .core.gateway import EnOceanGateway
from .eep_ext import A5_20_01
from .config.schema import CONF_EEP_SUPPORTED_BINARY_SENSOR
from .config import config_helpers
from .core.integration import get_gateway_from_hass, get_device_config_for_gateway

import json

A5_07_02 = EEP.find("A5-07-02")
A5_07_03 = EEP.find("A5-07-03")
A5_14_EEPS = (A5_14_01, A5_14_03, A5_14_05, A5_14_07, A5_14_08, A5_14_09, A5_14_0A)

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: config_entries.ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Binary Sensor platform for Eltako."""
    gateway: EnOceanGateway = get_gateway_from_hass(hass, config_entry)
    config: ConfigType = get_device_config_for_gateway(hass, config_entry, gateway)

    entities: list[EltakoEntity] = []

    platform = Platform.BINARY_SENSOR

    for platform_id in [Platform.BINARY_SENSOR, Platform.SENSOR]:
        if platform_id in config:
            for entity_config in config[platform_id]:
                try:
                    dev_conf = config_helpers.DeviceConf(entity_config, [CONF_DEVICE_CLASS, CONF_INVERT_SIGNAL])
                    # F6-10-00 is also used by binary FTKE/FFTE/FTK contacts. A
                    # sensor-domain entry is handled by sensor.py as a tri-state
                    # window handle; do not create a second binary entity for it.
                    if platform_id == Platform.SENSOR and dev_conf.eep == F6_10_00:
                        continue
                    if dev_conf.eep.eep_string in CONF_EEP_SUPPORTED_BINARY_SENSOR:
                        if dev_conf.eep == A5_20_01:
                            for key, name, device_class in (
                                ("low_battery", "Low Battery", BinarySensorDeviceClass.BATTERY),
                                ("window_open", "Window Open", BinarySensorDeviceClass.WINDOW),
                                ("temperature_failure", "Temperature Sensor Failure", BinarySensorDeviceClass.PROBLEM),
                                ("service_mode", "Service Mode", None),
                            ):
                                entities.append(EltakoBinarySensor(
                                    platform, gateway, dev_conf.id, dev_conf.name, dev_conf.eep,
                                    device_class, False, EntityDescription(key=key, name=name), dev_conf.area,
                                ))
                        elif dev_conf.eep == A5_30_03:
                            name = "Digital Input 0"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="0", name=name), dev_conf.area ))
                            name = "Digital Input 1"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="1", name=name), dev_conf.area ))
                            name = "Digital Input 2"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="2", name=name), dev_conf.area ))
                            name = "Digital Input 3"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="3", name=name), dev_conf.area ))
                            name = "Status of Wake"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="wake", name=name), dev_conf.area ))
                        elif dev_conf.eep == A5_30_01:
                            name = "Digital Input"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="0", name=name), dev_conf.area ))
                            name = "Low Battery"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="low_battery", name=name), dev_conf.area ))
                        elif dev_conf.eep in [F6_05_01, F6_05_02]:
                            name = "Water detected" if dev_conf.eep == F6_05_01 else "Smoke alarm"
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                EntityDescription(key="alarm", name=name), dev_conf.area))
                            if dev_conf.eep == F6_05_02:
                                entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, "Low battery", dev_conf.eep,
                                                                    dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                    EntityDescription(key="low_battery", name="Low battery"), dev_conf.area))
                        elif dev_conf.eep in A5_14_EEPS:
                            configured_class = dev_conf.get(CONF_DEVICE_CLASS)
                            invert = dev_conf.get(CONF_INVERT_SIGNAL)
                            if dev_conf.eep in [A5_14_09, A5_14_0A]:
                                entities.append(EltakoBinarySensor(
                                    platform_id, gateway, dev_conf.id, dev_conf.name, dev_conf.eep,
                                    configured_class, invert,
                                    EntityDescription(key="window", name=dev_conf.name or "Window"), dev_conf.area))
                                entities.append(EltakoBinarySensor(
                                    platform_id, gateway, dev_conf.id, "Alarm", dev_conf.eep,
                                    BinarySensorDeviceClass.PROBLEM, invert,
                                    EntityDescription(key="alarm", name="Alarm"), dev_conf.area))
                            elif dev_conf.eep in [A5_14_01, A5_14_03]:
                                entities.append(EltakoBinarySensor(
                                    platform_id, gateway, dev_conf.id, dev_conf.name, dev_conf.eep,
                                    configured_class or BinarySensorDeviceClass.WINDOW, invert,
                                    EntityDescription(key="contact", name=dev_conf.name or "Contact"), dev_conf.area))
                                if dev_conf.eep == A5_14_03:
                                    entities.append(EltakoBinarySensor(
                                        platform_id, gateway, dev_conf.id, "Vibration", dev_conf.eep,
                                        BinarySensorDeviceClass.VIBRATION, invert,
                                        EntityDescription(key="vibration", name="Vibration"), dev_conf.area))
                            elif dev_conf.eep == A5_14_05:
                                entities.append(EltakoBinarySensor(
                                    platform_id, gateway, dev_conf.id, "Vibration", dev_conf.eep,
                                    BinarySensorDeviceClass.VIBRATION, invert,
                                    EntityDescription(key="vibration", name="Vibration"), dev_conf.area))
                            else:
                                entities.append(EltakoBinarySensor(
                                    platform_id, gateway, dev_conf.id, "Door", dev_conf.eep,
                                    configured_class or BinarySensorDeviceClass.DOOR, invert,
                                    EntityDescription(key="door", name="Door"), dev_conf.area))
                                entities.append(EltakoBinarySensor(
                                    platform_id, gateway, dev_conf.id, "Lock", dev_conf.eep,
                                    BinarySensorDeviceClass.LOCK, invert,
                                    EntityDescription(key="lock", name="Lock"), dev_conf.area))
                                if dev_conf.eep == A5_14_08:
                                    entities.append(EltakoBinarySensor(
                                        platform_id, gateway, dev_conf.id, "Vibration", dev_conf.eep,
                                        BinarySensorDeviceClass.VIBRATION, invert,
                                        EntityDescription(key="vibration", name="Vibration"), dev_conf.area))
                        else:
                            entities.append(EltakoBinarySensor(platform_id, gateway, dev_conf.id, dev_conf.name, dev_conf.eep,
                                                                dev_conf.get(CONF_DEVICE_CLASS), dev_conf.get(CONF_INVERT_SIGNAL),
                                                                None, dev_conf.area))

                except Exception as e:   # noqa: BLE001 - one bad device configuration must not stop the platform
                    LOGGER.warning("[%s] Could not load configuration for platform_id %s", platform, platform_id)
                    LOGGER.critical(e, exc_info=True)

    # is connection active sensor for gateway (serial connection)
    entities.append(GatewayConnectionState(platform, gateway))

    # dev_id validation not possible because there can be bus sensors as well as decentralized sensors.
    log_entities_to_be_added(entities, platform)
    async_add_entities(entities)


class AbstractBinarySensor(EltakoEntity, RestoreEntity, BinarySensorEntity):

    def load_value_initially(self, latest_state:State):
        try:
            if 'unknown' == latest_state.state:
                self._attr_is_on = None
            else:
                if latest_state.state in ['on', 'off']:
                    self._attr_is_on = 'on' == latest_state.state
                else:
                    self._attr_is_on = None

        except Exception as e:
            self._attr_is_on = None
            raise e

        self.schedule_update_ha_state()

        LOGGER.debug(f"[{Platform.BINARY_SENSOR} {self.dev_id}] value initially loaded: [is_on: {self.is_on}, state: {self.state}]")

class EltakoBinarySensor(AbstractBinarySensor):
    """Representation of Eltako binary sensors such as wall switches.

    Supported EEPs (EnOcean Equipment Profiles):
    - F6-02-01 (Light and Blind Control - Application Style 2)
    - F6-02-02 (Light and Blind Control - Application Style 1)
    - D5-00-01
    """

    LAST_RECEIVED_TELEGRAMS:Dict[str,Dict] = {}

    def __init__(self, platform: str, gateway: EnOceanGateway, dev_id: AddressExpression, dev_name:str, dev_eep: EEP,
                 device_class: str, invert_signal: bool, description: EntityDescription=None, dev_area: str=None):
        """Initialize the Eltako binary sensor."""
        if description:
            self.entity_description = EntityDescription(
                key=description.key,
                name=description.name
                )
            self._channel = description.key
        else:
            self._channel = None

        super().__init__(platform, gateway, dev_id, dev_name, dev_eep, self._channel, dev_area=dev_area)
        self.invert_signal = invert_signal
        self._attr_device_class = device_class

        if device_class is None or device_class == '':
            if dev_eep in [A5_07_01, A5_08_01]:
                self._attr_device_class = BinarySensorDeviceClass.OCCUPANCY
                self._attr_icon = 'mdi:motion-sensor'
            if dev_eep in [A5_07_02, A5_07_03]:
                self._attr_device_class = BinarySensorDeviceClass.MOTION
                self._attr_icon = 'mdi:motion-sensor'
            if dev_eep in [D5_00_01]:
                self._attr_device_class = BinarySensorDeviceClass.WINDOW
            if dev_eep == F6_10_00:
                self._attr_device_class = BinarySensorDeviceClass.WINDOW
            if dev_eep in [A5_14_09, A5_14_0A]:
                self._attr_device_class = BinarySensorDeviceClass.WINDOW
            if dev_eep == F6_05_01:
                self._attr_device_class = BinarySensorDeviceClass.MOISTURE
            if dev_eep == F6_05_02 and self._channel == "alarm":
                self._attr_device_class = BinarySensorDeviceClass.SMOKE


    def value_changed(self, msg: ESP2Message):
        """Fire an event with the data that have changed.

        This method is called when there is an incoming message associated
        with this platform.

        Example message data:
        - 2nd button pressed
            ['0xf6', '0x10', '0x00', '0x2d', '0xcf', '0x45', '0x30']
        - button released
            ['0xf6', '0x00', '0x00', '0x2d', '0xcf', '0x45', '0x20']
        """

        try:
            decoded = self.dev_eep.decode_message(msg)
            LOGGER.debug("decoded : %s", json.dumps(decoded.__dict__))
            # LOGGER.debug("msg : %s, data: %s", type(msg), msg.data)
        except Exception:   # noqa: BLE001 - a malformed telegram must not kill the entity
            LOGGER.warning("[%s %s] Could not decode message for eep %s does not fit to message type %s (org %s)",
                            Platform.BINARY_SENSOR, str(self.dev_id), self.dev_eep.eep_string, type(msg).__name__, str(msg.org) )
            return

        telegram_received_time = time.time()

        event_id = config_helpers.get_bus_event_type(self.gateway.dev_id, EVENT_BUTTON_PRESSED, msg.address)
        event_data = {
            "id": event_id,
            "gateway": {
                "name": self.gateway.dev_name,
                "id": self.gateway.dev_id
            },
            "entity_id": self.entity_id,
            "data": int.from_bytes(msg.data, "big"),
            "eep": self.dev_eep.eep_string,
            "switch_address": b2s(msg.address),
            "pressed_buttons": [],
            "prev_pressed_buttons": [],
            "pressed": False,
            "two_buttons_pressed": False,
            "rocker_first_action": None,
            "rocker_second_action": None,
            "push_telegram_received_time_in_sec": telegram_received_time,
            "release_telegram_received_time_in_sec": -1,
            "push_duration_in_sec": -1,
        }


        # wall switches
        if self.dev_eep in [F6_02_01, F6_02_02]:
            # LOGGER.debug("[Binary Sensor][%s] Received msg for processing eep %s telegram.", b2s(self.dev_id), self.dev_eep.eep_string)
            pressed_buttons = []
            pressed = decoded.energy_bow == 1
            two_buttons_pressed = decoded.second_action == 1
            fa = decoded.rocker_first_action
            sa = decoded.rocker_second_action

            push_telegram_received_time = telegram_received_time
            release_telegram_received_time = -1
            pushed_duration = -1

            # Data is only available when button is pressed.
            # Button cannot be identified when releasing it.
            # if at least one button is pressed
            if pressed:
                if fa == 0:
                    pressed_buttons += ["LB"]
                if fa == 1:
                    pressed_buttons += ["LT"]
                if fa == 2:
                    pressed_buttons += ["RB"]
                if fa == 3:
                    pressed_buttons += ["RT"]
            if two_buttons_pressed:
                if sa == 0:
                    pressed_buttons += ["LB"]
                if sa == 1:
                    pressed_buttons += ["LT"]
                if sa == 2:
                    pressed_buttons += ["RB"]
                if sa == 3:
                    pressed_buttons += ["RT"]

            # fire first event for the entire switch
            event_data.update({
                "pressed_buttons": pressed_buttons,
                "pressed": pressed or two_buttons_pressed,
                "two_buttons_pressed": two_buttons_pressed,
                "rocker_first_action": decoded.rocker_first_action,
                "rocker_second_action": decoded.rocker_second_action,
            })


            # send event id containing button positions
            # event_id = config_helpers.get_bus_event_type(self.gateway.dev_id, EVENT_BUTTON_PRESSED, msg.address, '-'.join(prev_pressed_buttons+pressed_buttons))
            # event_data['id'] = event_id
            # LOGGER.debug("[%s %s] Send event: %s, pressed_buttons: '%s'", Platform.BINARY_SENSOR, str(self.dev_id), event_id, json.dumps(prev_pressed_buttons+pressed_buttons))
            # self.hass.bus.fire(event_id, event_data)


            # Show status change in HA. It will only for the moment when the button is pushed down.
            # Change first button status so that automations can request it after event was fired.
            # != is XOR
            self._attr_is_on = self.invert_signal != (len(pressed_buttons) > 0)

        # switch / single button
        elif self.dev_eep in [F6_01_01]:

            # extend event data
            event_data['pressed'] = decoded.button_pushed

            # Show status change in HA. It will only for the moment when the button is pushed down.
            self._attr_is_on = self.invert_signal != ( decoded.button_pushed )
            self.schedule_update_ha_state()

            return

        elif self.dev_eep in [D5_00_01]:
            # LOGGER.debug("[Binary Sensor][%s] Received msg for processing eep %s telegram.", b2s(self.dev_id), self.dev_eep.eep_string)
            # learn button: 0=pressed, 1=not pressed
            if decoded.learn_button == 0:
                return

            event_data['pressed'] = decoded.contact == 1

            self._attr_is_on = self.invert_signal != (decoded.contact == 1)

        elif self.dev_eep == F6_10_00:
            # FTKE/FFTE/FTK use the F6 profile as a binary contact:
            # 0xF0 = closed, 0xE0 = open. If a handle-style telegram with a
            # tilt position is received, binary semantics intentionally map it
            # to open rather than exposing a third state.
            self._attr_is_on = self.invert_signal != (decoded.handle_position > 0)

        elif self.dev_eep in [A5_08_01]:
            # Occupancy Sensor
            # LOGGER.debug("[Binary Sensor][%s] Received msg for processing eep %s telegram.", b2s(self.dev_id), self.dev_eep.eep_string)
            if decoded.learn_button == 0:
                return

            event_data['pressed'] = decoded.pir_status == 1

            self._attr_is_on = self.invert_signal != decoded.pir_status == 1

        elif self.dev_eep in [A5_07_01]:
            # LOGGER.debug("[Binary Sensor][%s] Received msg for processing eep %s telegram.", b2s(self.dev_id), self.dev_eep.eep_string)

            event_data['pressed'] = decoded.pir_status == 1

            self._attr_is_on = self.invert_signal != decoded.pir_status_on == 1

        elif self.dev_eep in [A5_07_02, A5_07_03]:
            self._attr_is_on = self.invert_signal != decoded.motion_detected

        elif self.dev_eep in [A5_30_01]:

            if self.description_key == "low_battery":
                event_data['pressed'] = decoded.low_battery
                self._attr_is_on = self.invert_signal != decoded.low_battery
            else:
                event_data['pressed'] = decoded._contact_closed
                self._attr_is_on = self.invert_signal != decoded._contact_closed

        elif self.dev_eep in [A5_14_09, A5_14_0A]:
            if self.description_key == "alarm":
                self._attr_is_on = self.invert_signal != bool(decoded.alarm)
            else:
                self._attr_is_on = self.invert_signal != (decoded.window_state != 0x08)

        elif self.dev_eep in [A5_14_01, A5_14_03]:
            if self.description_key == "vibration":
                self._attr_is_on = self.invert_signal != bool(decoded.vibration)
            else:
                self._attr_is_on = self.invert_signal != bool(decoded.contact)

        elif self.dev_eep == A5_14_05:
            self._attr_is_on = self.invert_signal != bool(decoded.vibration)

        elif self.dev_eep in [A5_14_07, A5_14_08]:
            if self.description_key == "lock":
                self._attr_is_on = self.invert_signal != bool(decoded.lock_contact)
            elif self.description_key == "vibration":
                self._attr_is_on = self.invert_signal != bool(decoded.vibration)
            else:
                self._attr_is_on = self.invert_signal != bool(decoded.door_contact)

        elif self.dev_eep == F6_05_01:
            self._attr_is_on = self.invert_signal != decoded.water_detected

        elif self.dev_eep == A5_20_01:
            if not decoded.learn_button:
                return
            field = "temperature_sensor_failure" if self.description_key == "temperature_failure" else self.description_key
            self._attr_is_on = getattr(decoded, field)

        elif self.dev_eep == F6_05_02:
            if decoded.status not in (F6_05_02.NORMAL, F6_05_02.ALARM, F6_05_02.LOW_BATTERY):
                return
            if self.description_key == "low_battery":
                self._attr_is_on = self.invert_signal != decoded.low_battery
            elif not decoded.low_battery:
                self._attr_is_on = self.invert_signal != decoded.smoke_alarm
            else:
                return


        elif self.dev_eep in [A5_30_03]:

            if self.description_key == "0":
                if decoded.digital_input_0:
                    event_data['pressed_buttons'] = [self.description_key]
                    event_data['pressed'] = True
                self._attr_is_on = self.invert_signal != decoded.digital_input_0

            elif self.description_key == "1":
                if decoded.digital_input_1:
                    event_data['pressed_buttons'] = [self.description_key]
                    event_data['pressed'] = True
                self._attr_is_on = self.invert_signal != decoded.digital_input_1

            elif self.description_key == "2":
                if decoded.digital_input_2:
                    event_data['pressed_buttons'] = [self.description_key]
                    event_data['pressed'] = True
                self._attr_is_on = self.invert_signal != decoded.digital_input_2

            elif self.description_key == "3":
                if decoded.digital_input_3:
                    event_data['pressed_buttons'] = [self.description_key]
                    event_data['pressed'] = True
                self._attr_is_on = self.invert_signal != decoded.digital_input_3

            elif self.description_key == "wake":
                if decoded.status_of_wake:
                    event_data['pressed_buttons'] = [self.description_key]
                    event_data['pressed'] = True
                self._attr_is_on = self.invert_signal != decoded.status_of_wake
            else:
                raise Exception("[%s %s] EEP %s Unknown description key for A5-30-03", Platform.BINARY_SENSOR, str(self.dev_id), A5_30_03.eep_string)

        else:
            LOGGER.warning("[%s %s] EEP %s not found for data processing.", Platform.BINARY_SENSOR, str(self.dev_id), self.dev_eep.eep_string)
            return

        self.schedule_update_ha_state()

        # prepare event data
        LOGGER.debug("Fire event for binary sensor.")
        event_data['is_on'] = self.is_on
        prev_pressed_buttons = self.LAST_RECEIVED_TELEGRAMS.get( b2s(self.dev_id), {'pressed_buttons':[]})['pressed_buttons']
        if event_data['pressed_buttons'] == [] and prev_pressed_buttons != []:
            event_data['prev_pressed_buttons'] = prev_pressed_buttons
        # when button released
        if not event_data['pressed'] and self.dev_eep in [F6_02_01, F6_02_02]:
            push_telegram_received_time = self.LAST_RECEIVED_TELEGRAMS.get(
                b2s(self.dev_id), {}
            ).get('push_telegram_received_time_in_sec', -1)
            release_telegram_received_time = telegram_received_time

            if push_telegram_received_time == -1:
                LOGGER.warning(
                    "[%s %s] EEP %s: No previous push telegram found; "
                    "push duration is unavailable.",
                    Platform.BINARY_SENSOR,
                    b2s(self.dev_id),
                    self.dev_eep.eep_string,
                )
            else:
                pushed_duration = float(release_telegram_received_time - push_telegram_received_time)
                event_data.update({
                    "push_telegram_received_time_in_sec": push_telegram_received_time,
                    "release_telegram_received_time_in_sec": release_telegram_received_time,
                    "push_duration_in_sec": pushed_duration,
                })

        self.LAST_RECEIVED_TELEGRAMS[b2s(self.dev_id)] = event_data
        self.hass.bus.fire(event_id, event_data)
        legacy_event_id = config_helpers.get_legacy_bus_event_type(
            self.gateway.dev_id, EVENT_BUTTON_PRESSED, msg.address)
        if legacy_event_id != event_id:
            legacy_event_data = dict(event_data)
            legacy_event_data['id'] = legacy_event_id
            self.hass.bus.fire(legacy_event_id, legacy_event_data)

class GatewayConnectionState(AbstractBinarySensor):
    """Protocols last time when message received"""

    _attr_is_actuator_entity = False

    def __init__(self, platform: str, gateway: EnOceanGateway):
        key = "Gateway_Connection_State"

        self._attr_icon = "mdi:connection"
        self._attr_name = "Connected"

        super().__init__(platform, gateway, gateway.base_id, dev_name="Connected", description_key=key)
        self.gateway.add_connection_state_changed_handler(self.async_value_changed)

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.gateway.serial_path)},
            name= self.gateway.dev_name,
            manufacturer=MANUFACTURER,
            model=self.gateway.model,
        )

    async def async_value_changed(self, connected:bool) -> None:
        try:
            self.value_changed(connected)
        except AttributeError:
            # Home Assistant is not ready yet
            pass

    def value_changed(self, connected: bool) -> None:
        """Update the current value."""
        LOGGER.debug("[%s] [Gateway Id %s] connected %s", Platform.BINARY_SENSOR, str(self.gateway.dev_id), str(connected) )

        self._attr_is_on = connected
        self.schedule_update_ha_state()
