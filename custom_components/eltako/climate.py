"""Support for Eltako Temperature Control sources."""
from __future__ import annotations

import asyncio
import math
import time

from eltakobus.util import AddressExpression, b2s
from eltakobus.eep import A5_10_06, EEP
from eltakobus.message import ESP2Message

from homeassistant.components.climate import (
    ClimateEntity,
    HVACAction,
    HVACMode,
    ClimateEntityFeature,
    PRESET_SLEEP,
    PRESET_HOME,
    PRESET_ECO
)
from homeassistant import config_entries
from homeassistant.const import Platform, CONF_TEMPERATURE_UNIT
from homeassistant.core import HomeAssistant, Event
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.event import async_track_state_change_event

from .core.gateway import EnOceanGateway
from .core.entity import (EltakoEntity, RPSMessage, RestoreEntity, State, log_entities_to_be_added,
                          validate_actuators_dev_and_sender_id)
from .const import (CONF_COOLING_MODE, CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE,
                    CONF_OFF_TEMPERATURE, CONF_ROOM_SENSOR, CONF_ROOM_THERMOSTAT, CONF_SENDER, CONF_SENSOR,
                    CONF_SWITCH_BUTTON, EVENT_BUTTON_PRESSED, EVENT_CLIMATE_COOLING_SELECTED,
                    EVENT_CLIMATE_COOLING_STATE_CHANGED, EVENT_CLIMATE_PRIORITY_SELECTED, LOGGER)
from .config.config_helpers import DeviceConf
from .config import config_helpers
from .core.integration import get_gateway_from_hass, get_device_config_for_gateway


def _get_cooling_components(entity_config: ConfigType) -> tuple[DeviceConf | None, DeviceConf | None]:
    """Build the optional cooling-mode sensor and sender from one climate config."""
    cooling_config = entity_config.get(CONF_COOLING_MODE)
    if not cooling_config:
        return None, None

    cooling_switch = config_helpers.get_device_conf(
        cooling_config, CONF_SENSOR, [CONF_SWITCH_BUTTON]
    )
    cooling_sender = config_helpers.get_device_conf(cooling_config, CONF_SENDER)
    return cooling_switch, cooling_sender

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: config_entries.ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Eltako Temperature Control platform."""
    gateway: EnOceanGateway = get_gateway_from_hass(hass, config_entry)
    config: ConfigType = get_device_config_for_gateway(hass, config_entry, gateway)

    entities: list[EltakoEntity] = []

    platform = Platform.CLIMATE
    if platform in config:
        for entity_config in config[platform]:

            try:
                dev_conf = DeviceConf(entity_config, [CONF_TEMPERATURE_UNIT, CONF_MAX_TARGET_TEMPERATURE, CONF_MIN_TARGET_TEMPERATURE])
                sender = config_helpers.get_device_conf(entity_config, CONF_SENDER)
                thermostat = config_helpers.get_device_conf(entity_config, CONF_ROOM_THERMOSTAT)
                room_sensor_entity_id = entity_config.get(CONF_ROOM_SENSOR)
                off_temperature = entity_config.get(CONF_OFF_TEMPERATURE)

                cooling_switch, cooling_sender = _get_cooling_components(entity_config)

                if dev_conf.eep in [A5_10_06]:
                    ###### This way it is decouple from the order how devices will be loaded.
                    climate_entity = ClimateController(platform, gateway, dev_conf.id, dev_conf.name, dev_conf.eep,
                                                       sender.id, sender.eep,
                                                       dev_conf.get(CONF_TEMPERATURE_UNIT),
                                                       dev_conf.get(CONF_MIN_TARGET_TEMPERATURE), dev_conf.get(CONF_MAX_TARGET_TEMPERATURE),
                                                       thermostat, cooling_switch, cooling_sender,
                                                       dev_conf.area,
                                                       room_sensor_entity_id, off_temperature)
                    entities.append(climate_entity)

                    # subscribe for cooling switch events
                    if cooling_switch is not None:
                        event_id = config_helpers.get_bus_event_type(gateway.dev_id, EVENT_BUTTON_PRESSED, cooling_switch.id,
                                                                     config_helpers.convert_button_pos_from_hex_to_str(cooling_switch.get(CONF_SWITCH_BUTTON)))
                        LOGGER.debug(f"Subscribe for listening to cooling switch events: {event_id}")
                        hass.bus.async_listen(event_id, climate_entity.async_handle_cooling_switch_event)

                    # subscribe for prio config — only meaningful when a physical thermostat is wired up
                    if thermostat is not None:
                        event_id = config_helpers.get_bus_event_type(gateway.base_id, EVENT_CLIMATE_PRIORITY_SELECTED, dev_conf.id)
                        LOGGER.debug(f"Subscribe for listening to priority change events: {event_id}")
                        hass.bus.async_listen(event_id, climate_entity.async_handle_priority_events)

                    if cooling_switch is not None:
                        event_id = config_helpers.get_bus_event_type(gateway.base_id, EVENT_CLIMATE_COOLING_SELECTED, dev_conf.id)
                        LOGGER.debug(f"Subscribe for listening to HA cooling selection: {event_id}")
                        hass.bus.async_listen(event_id, climate_entity.async_handle_cooling_selection)

            except Exception as e:   # noqa: BLE001 - one bad device configuration must not stop the platform
                LOGGER.warning("[%s] Could not load configuration", platform)
                LOGGER.critical(e, exc_info=True)
                continue

    validate_actuators_dev_and_sender_id(entities)
    log_entities_to_be_added(entities, platform)
    async_add_entities(entities)


def validate_ids_of_climate(entities:list[EltakoEntity]):
    for e in entities:
        e.validate_dev_id()
        e.validate_sender_id()
        if hasattr(e, "cooling_sender_id"):
            e.validate_sender_id(e.cooling_sender_id)
class ClimateController(EltakoEntity, ClimateEntity, RestoreEntity):
    """Representation of an Eltako heating and cooling actor.

    An A5-10-06 controller is supervised by the actuator. A status telegram
    carries both the requested operating mode and the current relay/heating
    information; a single telegram is therefore not interchangeable with a
    separate mode command. When no physical thermostat (for example a FUTH) is
    configured, Home Assistant takes over the thermostat role and must send the
    status telegram periodically. If those telegrams stop, the actuator
    eventually disables home-automation control. The periodic update below is
    intentional and is not merely a state-refresh optimisation.

    Commands sent by Home Assistant are requests only. The entity must wait
    for the actuator's status telegram before applying the resulting HVAC mode,
    preset, target temperature, or actuator mode. This keeps the displayed
    state truthful when the actuator does not receive or accept a command.
    """

    _update_frequency = 55 # sec
    _attr_actuator_mode: A5_10_06.HeaterMode = None
    _hvac_mode_from_heating = HVACMode.HEAT

    COOLING_SWITCH_SIGNAL_FREQUENCY_IN_MIN: int = 15 # FTS14EM signals are repeated every 15min

    _attr_hvac_action = None
    _attr_hvac_mode = HVACMode.OFF
    _attr_fan_mode = None
    _attr_fan_modes = None
    _attr_is_aux_heat = None
    _attr_preset_mode = None
    _attr_preset_modes = None
    _attr_swing_mode = None
    _attr_swing_modes = None
    _attr_current_temperature = None
    _attr_target_temperature = None
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.PRESET_MODE
    _attr_preset_modes = [PRESET_HOME, # normal mode
                            PRESET_SLEEP, # night set back -4°K
                            PRESET_ECO # -2°K
                            ]
    _attr_preset_mode = PRESET_HOME


    def __init__(self, platform: str, gateway: EnOceanGateway, dev_id: AddressExpression, dev_name: str, dev_eep: EEP,
                 sender_id: AddressExpression, sender_eep: EEP,
                 temp_unit, min_temp: int, max_temp: int,
                 thermostat: DeviceConf, cooling_switch: DeviceConf, cooling_sender: DeviceConf, dev_area: str=None,
                 room_sensor_entity_id: str=None, off_temperature: float=None):
        """Initialize the Eltako heating and cooling source."""
        super().__init__(platform, gateway, dev_id, dev_name, dev_eep, dev_area=dev_area)
        self._on_state = False
        self._sender_id = sender_id
        self._sender_eep = sender_eep
        self.off_temperature = off_temperature
        self._last_on_temp = None
        self._current_temperature_warning_logged = False

        self.thermostat = thermostat
        if self.thermostat:
            # AddressExpression is the official (raw address, discriminator)
            # tuple-like address object. The dispatcher compares raw bytes.
            self.listen_to_addresses.append(self.thermostat.id[0])

        self.room_sensor_entity_id = room_sensor_entity_id
        self._room_sensor_temp = None

        self.cooling_switch = cooling_switch
        self.cooling_switch_last_signal_timestamp = 0
        # None means that the Eltako cooling input decides. A boolean is an explicit
        # selection made by the Home Assistant cooling switch.
        self._cooling_override: bool | None = None

        self.cooling_sender = cooling_sender

        if self.cooling_switch:
            self._attr_hvac_modes = [HVACMode.HEAT, HVACMode.COOL, HVACMode.OFF]
        else:
            self._attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]

        self._attr_temperature_unit = temp_unit
        # self._attr_target_temperature_high = max_temp
        # self._attr_target_temperature_low = min_temp
        self._attr_max_temp = max_temp
        self._attr_min_temp = min_temp
        # Many A5-10-06 actuators (FTR65HS, FTAF65D, FTR86B, FUTH65D, FUTH55D) only honor
        # priority byte 0x0F (ACTUATOR_ACK). Use it when there is no physical thermostat
        # so commands from HA actually reach the heater.
        if self.thermostat is None:
            self._attr_priority = A5_10_06.ControllerPriority.ACTUATOR_ACK
        else:
            self._attr_priority = A5_10_06.ControllerPriority.AUTO
        self._attr_actuator_mode = A5_10_06.HeaterMode.NORMAL

        # self._loop = asyncio.get_event_loop()
        # self._update_task = asyncio.ensure_future(self._wrapped_update(), loop=self._loop)


    async def async_added_to_hass(self) -> None:
        """Run when entity about to be added to hass."""
        await super().async_added_to_hass()
        if self.room_sensor_entity_id:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, [self.room_sensor_entity_id], self._async_room_sensor_changed
                )
            )
            # seed an initial current temperature from the sensor's existing state
            state = self.hass.states.get(self.room_sensor_entity_id)
            if state and state.state not in ["unknown", "unavailable"]:
                try:
                    self._room_sensor_temp = float(state.state)
                    self._attr_current_temperature = self._room_sensor_temp
                except ValueError:
                    LOGGER.warning(f"[climate {self.dev_id}] Could not convert state {state.state} to float for {self.room_sensor_entity_id}")

    async def _async_room_sensor_changed(self, event: Event):
        """Handle room sensor state changes."""
        new_state = event.data.get("new_state")
        if new_state is None or new_state.state in ["unknown", "unavailable"]:
            return

        try:
            self._room_sensor_temp = float(new_state.state)
            self._attr_current_temperature = self._room_sensor_temp

            if self._attr_actuator_mode is None:
                self._attr_actuator_mode = A5_10_06.HeaterMode.NORMAL

            self._send_command(self._attr_actuator_mode, self.target_temperature, self._attr_priority)

            self.schedule_update_ha_state()
            LOGGER.debug(f"[climate {self.dev_id}] Room sensor {self.room_sensor_entity_id} changed to {self._room_sensor_temp}")
        except ValueError:
            LOGGER.warning(f"[climate {self.dev_id}] Could not convert state {new_state.state} to float for {self.room_sensor_entity_id}")


    def load_value_initially(self, latest_state:State):
        LOGGER.debug(f"[climate {self.dev_id}] eneity unique_id: {self.unique_id}")
        LOGGER.debug(f"[climate {self.dev_id}] latest state - state: {latest_state.state}")
        LOGGER.debug(f"[climate {self.dev_id}] latest state - attributes: {latest_state.attributes}")

        try:
            self.hvac_modes = []
            for m_str in latest_state.attributes.get('hvac_modes', []):
                for m_enum in HVACMode:
                    if m_str == m_enum.value:
                        self.hvac_modes.append(m_enum)

            self._attr_current_temperature = latest_state.attributes.get('current_temperature', None)
            self._attr_target_temperature = latest_state.attributes.get('temperature', self._attr_min_temp)
            self._attr_preset_mode = latest_state.attributes.get('preset_mode', None)

            self._attr_hvac_mode = HVACMode.OFF
            if latest_state.state is not None:
                for m_enum in HVACMode:
                    if latest_state.state == m_enum.value:
                        self._attr_hvac_mode = m_enum
                        break

        except Exception as e:   # noqa: BLE001 - a state restored from a previous run may no longer fit
            self._attr_hvac_mode = None
            self._attr_current_temperature = None
            self._attr_target_temperature = None
            LOGGER.warning(f"[climate {self.dev_id}] Cannot restore last state '{latest_state.state}': {e}")

        self.schedule_update_ha_state()

        LOGGER.debug(f"[climate {self.dev_id}] value initially loaded: [state: {self.state}, modes: [{self.hvac_modes}], current temp: {self.current_temperature}, target temp: {self.target_temperature}]")


    async def _wrapped_update(self, *args) -> None:
        while True:
            try:
                # LOGGER.debug(f"[climate {self.dev_id}] Wait {self._update_frequency}s for next status update.")
                await asyncio.sleep(self._update_frequency)

                # fakes physical switch and sends frequently in cooling state.
                if self.cooling_switch:
                    await self._async_check_if_cooling_is_activated()

                    await self._async_send_mode_cooling()

                # Without a physical thermostat, HA must act as the thermostat:
                # the A5-10-06 status telegram carries the mode and the heating/
                # cooling relay information and is also the actuator keep-alive.
                # The actuator disables HA control when this telegram stops.
                if self.thermostat is None:
                    await self._async_send_command(self._attr_actuator_mode, self.target_temperature, self._attr_priority)

            except Exception as e:   # noqa: BLE001 - a state restored from a previous run may no longer fit
                LOGGER.exception(e)
                # FIXME should I just restart with back-off?


    async def async_handle_cooling_switch_event(self, call):
        """Receives signal from cooling switches if defined in configuration."""
        # LOGGER.debug(f"[climate {self.dev_id}] Event received: {call.data}")

        LOGGER.debug(f"[climate {self.dev_id}] Cooling Switch {call.data['switch_address']} for button {hex(call.data['data'])} timestamp set.")
        self.cooling_switch_last_signal_timestamp = time.time()
        self._cooling_override = None

        await self._async_check_if_cooling_is_activated()

    async def async_handle_cooling_selection(self, call):
        """Handle an explicit heating/cooling selection from Home Assistant."""
        self._cooling_override = bool(call.data.get("cooling", False))
        await self._async_check_if_cooling_is_activated()

    async def async_handle_priority_events(self, call):
        LOGGER.debug(f"[climate {self.dev_id}] Event received: {call.data}")

        self._attr_priority = A5_10_06.ControllerPriority.find_by_description(call.data['priority'])
        if self._attr_priority == A5_10_06.ControllerPriority.THERMOSTAT:
            # A thermostat-priority telegram must not contain a synthetic
            # 40 °C target.  That value was historically used as a protocol
            # fallback and made F4HK14 report 40 °C after selecting the wall
            # thermostat.  eltako14bus 2.0.9 provides the dedicated encoder
            # for this priority-only command.
            address, _ = self._sender_id
            current_temperature = self.current_temperature
            if current_temperature is None or not math.isfinite(float(current_temperature)):
                current_temperature = 40
            message = A5_10_06.encode_priority_command(
                address,
                A5_10_06.ControllerPriority.THERMOSTAT,
                current_temp=current_temperature,
            )
            self.send_message(message)
        else:
            self._send_command(self._attr_actuator_mode, self.target_temperature, self._attr_priority)  # send temperature update with new prio


    async def async_set_hvac_mode(self, hvac_mode):
        """Request a new HVAC mode; the actuator status confirms the state."""

        # HVACMode.OFF is an absolute Home Assistant service target, not a
        # toggle. A second OFF request must not unexpectedly turn heating back
        # on while the actuator confirmation telegram is still pending.
        if hvac_mode == HVACMode.OFF:
            if hvac_mode != self.hvac_mode:
                self._send_mode_off()
            return

        # mode can only be selected when active. e.g. heating can be selected if in heating mode. cooling would be inactive. cooling and heating mode needs to be switched via rocker swtich.
        elif hvac_mode == self._get_mode():
            # Heating/cooling selection is derived from the dedicated cooling
            # input. The A5-10-06 status telegram confirms the actuator mode,
            # but cannot distinguish the external cooling selection.
            self._attr_hvac_mode = hvac_mode
            self._send_set_normal_mode()


    async def async_set_temperature(self, **kwargs) -> None:
        """Set new target temperature."""

        new_target_temp = kwargs['temperature']
        LOGGER.debug(f"[climate {self.dev_id}] target temperature changed: to {new_target_temp} (Mode: {self._attr_actuator_mode})")

        if self._attr_actuator_mode in [None, A5_10_06.HeaterMode.OFF]:
            self._attr_actuator_mode = A5_10_06.HeaterMode.NORMAL

        self._send_command(self._attr_actuator_mode, new_target_temp, self._attr_priority)



    async def _async_send_command(self, mode: A5_10_06.HeaterMode, target_temp: float, priority:A5_10_06.ControllerPriority) -> None:
        """Send command to set target temperature."""
        self._send_command(mode, target_temp, priority)

    def _send_command(self, mode: A5_10_06.HeaterMode, target_temp: float, priority:A5_10_06.ControllerPriority) -> None:
        """Send command to set target temperature."""
        address, _ = self._sender_id
        try:
            target_temp = float(target_temp)
        except (TypeError, ValueError):
            target_temp = None

        if target_temp is not None and math.isfinite(target_temp) and 0 <= target_temp <= 40:
            # Prefer the configured HA room sensor, otherwise use the last
            # valid temperature reported by the actuator/thermostat itself.
            current_temp = self._room_sensor_temp
            if current_temp is None:
                current_temp = self.current_temperature
            if current_temp is None:
                # A5-10-06 requires an encoded current temperature even when
                # HA has not received a sensor/thermostat telegram yet. Keep
                # the protocol-compatible legacy value, but make the missing
                # measurement visible instead of presenting it as real data.
                current_temp = 40
                if not self._current_temperature_warning_logged:
                    LOGGER.warning(
                        "[climate %s] No valid current temperature is available; "
                        "using the protocol fallback of %s °C for the outgoing "
                        "A5-10-06 telegram.",
                        self.dev_id,
                        current_temp,
                    )
                    self._current_temperature_warning_logged = True
            else:
                try:
                    current_temp = float(current_temp)
                except (TypeError, ValueError):
                    current_temp = None

                if current_temp is None or not math.isfinite(current_temp) or not 0 <= current_temp <= 40:
                    if not self._current_temperature_warning_logged:
                        LOGGER.warning(
                            "[climate %s] Invalid current temperature %r; "
                            "using the protocol fallback of 40 °C for the outgoing "
                            "A5-10-06 telegram.",
                            self.dev_id,
                            self._room_sensor_temp,
                        )
                        self._current_temperature_warning_logged = True
                    current_temp = 40
                else:
                    self._current_temperature_warning_logged = False

            self._update_hvac_action(mode, target_temp, current_temp)

            LOGGER.debug(
                "[climate %s] Send status update: target temp: %s, current temp: %s, "
                "mode: %s, priority: '%s'",
                self.dev_id,
                target_temp,
                current_temp,
                mode,
                priority.description,
            )
            msg = A5_10_06(mode, target_temp, current_temp=current_temp, priority=priority).encode_message(address)
            self.send_message(msg)
        else:
            LOGGER.debug(
                "[climate %s] Cannot send A5-10-06 telegram: invalid target "
                "temperature %r; waiting for a valid state.",
                self.dev_id,
                target_temp,
            )
            #This is always the case when there was no sensor signal after HA started.

    def _update_hvac_action(self, mode: A5_10_06.HeaterMode, target_temp: float,
                            current_temp: float) -> None:
        """Reflect the effective heating demand in Home Assistant.

        A5-10-06 carries mode, target temperature, current temperature and
        controller priority. The current eltako14bus API does not have a
        separate wire-level idle flag, so the HA action is derived from these
        decoded values instead of being sent as a fourth boolean argument.
        """
        if mode == A5_10_06.HeaterMode.OFF:
            self._attr_hvac_action = HVACAction.OFF
        elif target_temp <= current_temp:
            self._attr_hvac_action = HVACAction.IDLE
        else:
            self._attr_hvac_action = HVACAction.HEATING


    def _send_set_normal_mode(self) -> None:
        # When off_temperature is configured, on/off is expressed by sending a target
        # temperature instead of RPS button telegrams (which the actuator cannot query back).
        if self.off_temperature is not None:
            target_temp = self._last_on_temp if self._last_on_temp else self._attr_min_temp
            self._attr_target_temperature = target_temp
            self._send_command(A5_10_06.HeaterMode.NORMAL, target_temp, self._attr_priority)
            self.schedule_update_ha_state()
            return

        LOGGER.debug(f"[climate {self.dev_id}] Send signal to set mode: Normal")
        address, _ = self._sender_id
        self.send_message(RPSMessage(address, 0x30, b'\x70', True))


    def _send_mode_off(self) -> None:
        if self.off_temperature is not None:
            if self._attr_hvac_mode != HVACMode.OFF:
                self._last_on_temp = self.target_temperature
            self._attr_target_temperature = self.off_temperature
            self._attr_hvac_mode = HVACMode.OFF
            self._attr_hvac_action = HVACAction.OFF
            self._send_command(A5_10_06.HeaterMode.NORMAL, self.off_temperature, self._attr_priority)
            self.schedule_update_ha_state()
            return

        LOGGER.debug(f"[climate {self.dev_id}] Send signal to set mode: OFF")
        address, _ = self._sender_id
        self.send_message(RPSMessage(address, 0x30, b'\x10', True))


    def _send_mode_night(self) -> None:
        if self.off_temperature is not None:
            return

        LOGGER.debug(f"[climate {self.dev_id}] Send signal to set mode: Night")
        address, _ = self._sender_id
        self.send_message(RPSMessage(address, 0x30, b'\x50', True))


    def _send_mode_setback(self) -> None:
        if self.off_temperature is not None:
            return

        LOGGER.debug(f"[climate {self.dev_id}] Send signal to set mode: Temperature Setback")
        address, _ = self._sender_id
        self.send_message(RPSMessage(address, 0x30, b'\x30', True))


    async def _async_send_mode_cooling(self) -> None:
        """fake physical switch and send cooling status."""
        if self.cooling_sender:
            LOGGER.debug(f"[climate {self.dev_id}] Send command for cooling")
            self.send_message(RPSMessage(self.cooling_sender.id[0], 0x30, b'\x50', True))


    def _get_mode(self) -> HVACMode:

        if self._cooling_override is not None:
            return HVACMode.COOL if self._cooling_override else HVACMode.HEAT

        # if no cooling switch is define return mode from config
        if self.cooling_switch is None:
            return self._hvac_mode_from_heating

        # does cooling signal stays within the time range?
        else:
            # LOGGER.debug(f"[climate {self.dev_id}] Cooling mode switch last_received_signal:{self.cooling_switch_last_signal_timestamp}")
            if (time.time() - self.cooling_switch_last_signal_timestamp) / 60.0 <= self.COOLING_SWITCH_SIGNAL_FREQUENCY_IN_MIN:
                LOGGER.debug(f"[climate {self.dev_id}] Cooling mode is active.")
                return HVACMode.COOL

        # is cooling signal timed out?
        return HVACMode.HEAT


    async def _async_check_if_cooling_is_activated(self) -> None:
        # LOGGER.debug(f"[climate {self.dev_id}] Check if cooling switch is activated.")
        new_mode = self._get_mode()
        if new_mode != self._hvac_mode_from_heating:
            self._hvac_mode_from_heating = new_mode
            await self.async_set_hvac_mode(self._hvac_mode_from_heating)

        self.hass.bus.fire(
            config_helpers.get_bus_event_type(
                self.gateway.base_id, EVENT_CLIMATE_COOLING_STATE_CHANGED, self.dev_id
            ),
            {"cooling": new_mode == HVACMode.COOL},
        )

        LOGGER.debug(f"[climate {self.dev_id}] {new_mode} mode is activated.")


    def value_changed(self, msg: ESP2Message) -> None:
        """Update the internal state of this device."""

        if msg.address == self.dev_id[0] or msg.address == self._external_dev_id[0]:
            LOGGER.debug(f"[climate {self.dev_id}] Change state triggered by actuator: {self.dev_id}")
            self.change_temperature_values(msg)

        if self.thermostat:
            thermostat_address, _ = self.thermostat.id
            LOGGER.debug(f"thermostat address: {b2s(thermostat_address)}, message address: {b2s(msg.address)}")
            if msg.address == thermostat_address:
                LOGGER.debug(f"[climate {self.dev_id}] Change state triggered by thermostat: {self.thermostat.id}")
                self.change_temperature_values(msg)


    def _send_command_to_change_mode_(self, preset_mode=None):
        preset_mode = preset_mode if preset_mode is not None else self.preset_mode
        if self.hvac_mode != HVACMode.OFF:
            if preset_mode == PRESET_HOME:
                self._send_set_normal_mode()
            elif preset_mode == PRESET_ECO:
                self._send_mode_setback()
            elif preset_mode == PRESET_SLEEP:
                self._send_mode_night()
        else:
            self._send_mode_off()

    async def async_set_preset_mode(self, preset_mode):
        """Request a new preset; the actuator status confirms the state."""

        if preset_mode not in (PRESET_HOME, PRESET_ECO, PRESET_SLEEP):
            LOGGER.warning("[climate %s] Unsupported preset mode %r", self.dev_id, preset_mode)
            return
        # Keep the displayed preset unchanged until the actuator confirms it.
        self._send_command_to_change_mode_(preset_mode)


    def change_temperature_values(self, msg: ESP2Message) -> None:
        try:
            if msg.org == 0x07:
                decoded = self.dev_eep.decode_message(msg)
        except Exception as e:   # noqa: BLE001 - a malformed telegram must not kill the entity
            LOGGER.warning(f"[climate {self.dev_id}] Could not decode message: %s", str(e))
            return

        if  msg.org == 0x07 and self.dev_eep in [A5_10_06]:

            self._attr_actuator_mode = decoded.mode
            LOGGER.debug(f"Decoded mode: {decoded.mode}, target temp: {decoded.target_temperature}, current temp: {decoded.current_temperature}, priority: {decoded.priority.description}")
            self._attr_current_temperature = decoded.current_temperature

            self._update_hvac_action(decoded.mode, decoded.target_temperature,
                                     decoded.current_temperature)

            if decoded.mode == A5_10_06.HeaterMode.OFF:
                self._attr_hvac_mode = HVACMode.OFF
            else:
                self._attr_hvac_mode = HVACMode.HEAT

            if decoded.mode == A5_10_06.HeaterMode.NORMAL:
                self._attr_preset_mode = PRESET_HOME
            elif decoded.mode == A5_10_06.HeaterMode.STAND_BY_2_DEGREES:
                self._attr_preset_mode = PRESET_ECO
            elif decoded.mode == A5_10_06.HeaterMode.NIGHT_SET_BACK_4_DEGREES:
                self._attr_preset_mode = PRESET_SLEEP

            if decoded.mode != A5_10_06.HeaterMode.OFF:
                # show target temp in 0.5 steps
                self._attr_target_temperature =  round( 2*decoded.target_temperature, 0)/2

            # When off_temperature is configured, reaching that target means the actuator is off.
            if self.off_temperature is not None and self._attr_target_temperature == self.off_temperature:
                self._attr_hvac_mode = HVACMode.OFF
                self._attr_hvac_action = HVACAction.OFF

        if msg.org == 0x05:
            heater_mode = A5_10_06.HeaterMode( int.from_bytes(msg.data, byteorder='big') )
            LOGGER.debug(f"[climate {self.dev_id}] Heater running in mode: {heater_mode} (data={b2s(msg.data)})")
            if A5_10_06.HeaterMode.OFF.value == msg.data:
                self._attr_hvac_mode = HVACMode.OFF
            else:
                self._attr_hvac_mode = HVACMode.HEAT
                self._attr_hvac_action = HVACAction.HEATING

                if A5_10_06.HeaterMode.NORMAL == heater_mode:
                    self._attr_preset_mode = PRESET_HOME
                elif A5_10_06.HeaterMode.STAND_BY_2_DEGREES == heater_mode:
                    self._attr_preset_mode = PRESET_ECO
                elif A5_10_06.HeaterMode.NIGHT_SET_BACK_4_DEGREES == heater_mode:
                    self._attr_preset_mode = PRESET_SLEEP

        LOGGER.debug(f"[climate {self.dev_id}] Change to hvac_mode: {self.hvac_mode}, preset_mode: {self.preset_mode}, hvac_action: {self.hvac_action}")
        self.schedule_update_ha_state()
