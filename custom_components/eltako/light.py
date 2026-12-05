"""Support for Eltako light sources."""
from __future__ import annotations

from typing import Any

from eltakobus.util import AddressExpression
from eltakobus.eep import (A5_38_08, CentralCommandDimming, CentralCommandSwitching, EEP, F6_02_01,
                           F6_02_02, Free3F7FCommand, Free3F7FDeviceType, H7_3F_7F, M5_38_08)

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
)
from homeassistant import config_entries
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType

from .config import config_helpers

from .core.integration import get_gateway_from_hass, get_device_config_for_gateway
from .config.config_helpers import DeviceConf
from .core.entity import (EltakoEntity, RestoreEntity, State, log_entities_to_be_added,
                          validate_actuators_dev_and_sender_id)
from .core.gateway import EnOceanGateway
from .const import CONF_FAST_STATUS_CHANGE, CONF_H7_DEVICE_TYPE, CONF_SENDER, LOGGER

ATTR_RGBW_COLOR = "rgbw_color"
ATTR_RGBWW_COLOR = "rgbww_color"


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: config_entries.ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Eltako light platform."""
    gateway: EnOceanGateway = get_gateway_from_hass(hass, config_entry)
    config: ConfigType = get_device_config_for_gateway(hass, config_entry, gateway)

    entities: list[EltakoEntity] = []

    platform = Platform.LIGHT
    if platform in config:
        for entity_config in config[platform]:
            try:
                dev_conf = DeviceConf(entity_config)
                sender_config = config_helpers.get_device_conf(entity_config, CONF_SENDER)

                if dev_conf.eep in [A5_38_08]:
                    entities.append(EltakoDimmableLight(platform, gateway, dev_conf.id, dev_conf.name, dev_conf.eep, sender_config.id, sender_config.eep, dev_conf.area))
                elif dev_conf.eep in [M5_38_08]:
                    entities.append(EltakoSwitchableLight(platform, gateway, dev_conf.id, dev_conf.name, dev_conf.eep, sender_config.id, sender_config.eep, dev_conf.area))
                elif dev_conf.eep in [H7_3F_7F]:
                    entities.append(EltakoFreeColorLight(
                        platform, gateway, dev_conf.id, dev_conf.name, dev_conf.eep,
                        sender_config.id, sender_config.eep,
                        dev_conf.get(CONF_H7_DEVICE_TYPE, "FRGBW"), dev_conf.area))

            except Exception as e:   # noqa: BLE001 - one bad device configuration must not stop the platform
                LOGGER.warning("[%s %s] Could not load configuration", platform, str(dev_conf.id))
                LOGGER.critical(e, exc_info=True)

    validate_actuators_dev_and_sender_id(entities)
    log_entities_to_be_added(entities, platform)
    async_add_entities(entities)


class AbstractLightEntity(EltakoEntity, LightEntity, RestoreEntity):

    def load_value_initially(self, latest_state:State):
        # LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] latest state - state: {latest_state.state}")
        # LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] latest state - attributes: {latest_state.attributes}")
        try:
            if 'unknown' == latest_state.state:
                self._attr_is_on = None
            else:
                if latest_state.state in ['on', 'off']:
                    self._attr_is_on = 'on' == latest_state.state
                else:
                    self._attr_is_on = None

                self._attr_brightness = latest_state.attributes.get('brightness', None)

        except Exception as e:
            self._attr_is_on = None
            raise e

        self.schedule_update_ha_state()

        LOGGER.debug(f"[{Platform.LIGHT} {self.dev_id}] value initially loaded: [is_on: {self.is_on}, brightness: {self.brightness}, state: {self.state}]")


class EltakoFreeColorLight(AbstractLightEntity):
    """RGBW or warm-white/cold-white light using the library's H7-3F-7F profile."""

    def __init__(self, platform: str, gateway: EnOceanGateway, dev_id: AddressExpression,
                 dev_name: str, dev_eep: EEP, sender_id: AddressExpression, sender_eep: EEP,
                 device_type: str = "FRGBW", dev_area: str = None):
        super().__init__(platform, gateway, dev_id, dev_name, dev_eep, dev_area=dev_area)
        self._sender_id = sender_id
        self._sender_eep = sender_eep
        self._device_type = Free3F7FDeviceType(device_type)
        self._values = [0, 0, 0, 0]
        if self._device_type is Free3F7FDeviceType.FRGBW:
            self._attr_color_mode = ColorMode.RGBW
            self._attr_supported_color_modes = {ColorMode.RGBW}
            self._attr_rgbw_color = tuple(self._values)
        else:
            self._attr_color_mode = ColorMode.RGBWW
            self._attr_supported_color_modes = {ColorMode.RGBWW}
            self._attr_rgbww_color = (0, 0, 0, 0, 0)

    @staticmethod
    def _to_profile_value(value: int) -> int:
        return round(max(0, min(255, int(value))) * 1023 / 255)

    @staticmethod
    def _to_ha_value(value: int) -> int:
        return round(max(0, min(1023, int(value))) * 255 / 1023)

    @property
    def _channel_count(self) -> int:
        return 4 if self._device_type is Free3F7FDeviceType.FRGBW else 2

    def _set_values(self, values: tuple[int, ...]) -> None:
        self._values = [max(0, min(255, int(value))) for value in values] + [0] * (4 - len(values))
        if self._device_type is Free3F7FDeviceType.FRGBW:
            self._attr_rgbw_color = tuple(self._values[:4])
        else:
            self._attr_rgbww_color = (0, 0, 0, self._values[0], self._values[1])
        self._attr_brightness = max(self._values[:self._channel_count], default=0)
        self._attr_is_on = self._attr_brightness > 0

    def _send_absolute_values(self, values: tuple[int, ...]) -> None:
        address, _ = self._sender_id
        for channel, value in enumerate(values[:self._channel_count]):
            command = Free3F7FCommand(int(Free3F7FCommand.ABSOLUTE_CHANNEL_0) + channel)
            message = H7_3F_7F(
                device_type=self._device_type, command=command, channel=channel,
                dim_value=self._to_profile_value(value),
            ).encode_message(address)
            self.send_message(message)

    def turn_on(self, **kwargs: Any) -> None:
        """Set RGBW or warm/cold-white values through H7-3F-7F absolute commands."""
        color_key = ATTR_RGBW_COLOR if self._device_type is Free3F7FDeviceType.FRGBW else ATTR_RGBWW_COLOR
        color = kwargs.get(color_key)
        if color is not None:
            values = tuple(color[:4]) if self._device_type is Free3F7FDeviceType.FRGBW else tuple(color[3:5])
        elif ATTR_BRIGHTNESS in kwargs:
            values = tuple([kwargs[ATTR_BRIGHTNESS]] * self._channel_count)
        else:
            values = tuple(self._values[:self._channel_count]) or tuple([255] * self._channel_count)
        self._send_absolute_values(values)
        self._set_values(values)
        if not self.general_settings[CONF_FAST_STATUS_CHANGE]:
            return
        self.schedule_update_ha_state()

    def turn_off(self, **kwargs: Any) -> None:
        """Set every available channel to zero."""
        values = tuple([0] * self._channel_count)
        self._send_absolute_values(values)
        self._set_values(values)
        if self.general_settings[CONF_FAST_STATUS_CHANGE]:
            self.schedule_update_ha_state()

    def value_changed(self, msg) -> None:
        """Apply one absolute channel status telegram; malformed frames are ignored."""
        try:
            decoded = self.dev_eep.decode_message(msg, device_type=self._device_type)
            if decoded.command not in (
                    Free3F7FCommand.ABSOLUTE_CHANNEL_0,
                    Free3F7FCommand.ABSOLUTE_CHANNEL_1,
                    Free3F7FCommand.ABSOLUTE_CHANNEL_2,
                    Free3F7FCommand.ABSOLUTE_CHANNEL_3):
                return
            if decoded.channel >= self._channel_count:
                return
            values = list(self._values)
            values[decoded.channel] = self._to_ha_value(decoded.dim_value)
            self._set_values(tuple(values[:self._channel_count]))
            self.schedule_update_ha_state()
        except Exception as e:  # noqa: BLE001 - malformed radio input must not stop entities
            LOGGER.warning("[%s %s] Could not decode H7-3F-7F message: %s",
                           Platform.LIGHT, str(self.dev_id), str(e))

class EltakoDimmableLight(AbstractLightEntity):
    """Representation of an Eltako light source."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, platform:str, gateway: EnOceanGateway, dev_id: AddressExpression, dev_name: str, dev_eep: EEP, sender_id: AddressExpression, sender_eep: EEP, dev_area: str=None):
        """Initialize the Eltako light source."""
        super().__init__(platform, gateway, dev_id, dev_name, dev_eep, dev_area=dev_area)
        self._sender_id = sender_id
        self._sender_eep = sender_eep

        # Keep legacy pushbutton sender configurations working, but do not expose
        # them as dimmable lights. F6-02-01/F6-02-02 can only send a button press
        # and release; they cannot carry the absolute brightness requested by the
        # Home Assistant slider. Showing a slider would therefore make the light
        # continue dimming instead of stopping at the selected value.
        if self._sender_eep in [F6_02_01, F6_02_02]:
            self._attr_color_mode = ColorMode.ONOFF
            self._attr_supported_color_modes = {ColorMode.ONOFF}


    def turn_on(self, **kwargs: Any) -> None:
        """Turn the light source on or sets a specific dimmer value."""
        brightness = kwargs.get(ATTR_BRIGHTNESS, 255)

        address, _ = self._sender_id

        if self._sender_eep == A5_38_08:
            dimming = CentralCommandDimming(int(brightness / 255.0 * 100.0), 0, 1, 0, 0, 1)
            msg = A5_38_08(command=0x02, dimming=dimming).encode_message(address)
            self.send_message(msg)

        elif self._sender_eep in [F6_02_01, F6_02_02]:
            address, discriminator = self._sender_id
            # in PCT14 function 02 'direct  pushbutton top on' needs to be configured
            if discriminator == "left":
                action = 1  # 0x30
            elif discriminator == "right":
                action = 3  # 0x70
            else:
                action = 1

            pressed_msg = F6_02_01(action, 1, 0, 0).encode_message(address)
            self.send_message(pressed_msg)

            released_msg = F6_02_01(action, 0, 0, 0).encode_message(address)
            self.send_message(released_msg)

        else:
            LOGGER.warning("[%s %s] Sender EEP %s not supported.", Platform.LIGHT, str(self.dev_id), self._sender_eep.eep_string)
            return

        if self.general_settings[CONF_FAST_STATUS_CHANGE]:
            if self._sender_eep == A5_38_08:
                self._attr_brightness = brightness
            self._attr_is_on = True
            self.schedule_update_ha_state()


    def turn_off(self, **kwargs: Any) -> None:
        """Turn the light source off."""
        address, _ = self._sender_id

        if self._sender_eep == A5_38_08:
            dimming = CentralCommandDimming(0, 0, 1, 0, 0, 0)
            msg = A5_38_08(command=0x02, dimming=dimming).encode_message(address)
            self.send_message(msg)

        elif self._sender_eep in [F6_02_01, F6_02_02]:
            address, discriminator = self._sender_id
            # in PCT14 function 02 'direct  pushbutton top on' needs to be configured
            if discriminator == "left":
                action = 0  # 0x10
            elif discriminator == "right":
                action = 2  # 0x50
            else:
                action = 0

            pressed_msg = F6_02_01(action, 1, 0, 0).encode_message(address)
            self.send_message(pressed_msg)

            released_msg = F6_02_01(action, 0, 0, 0).encode_message(address)
            self.send_message(released_msg)

        else:
            LOGGER.warning("[%s %s] Sender EEP %s not supported.", Platform.LIGHT, str(self.dev_id), self._sender_eep.eep_string)
            return

        if self.general_settings[CONF_FAST_STATUS_CHANGE]:
            self._attr_brightness = 0
            self._attr_is_on = False
            self.schedule_update_ha_state()


    def value_changed(self, msg):
        """Update the internal state of this device.

        Dimmer devices like Eltako FUD61 send telegram in different RORGs.
        We only care about the 4BS (0xA5).
        """
        try:
            if msg.org == 0x07:
                decoded:A5_38_08 = self.dev_eep.decode_message(msg)
            elif msg.org == 0x05:
                LOGGER.debug("[Dimmable Light] Ignore on/off message with org=0x05")
                return

        except Exception as e:   # noqa: BLE001 - a malformed telegram must not kill the entity
            LOGGER.warning("[Dimmable Light] Could not decode message: %s %s", type(e), str(e))
            return

        if self.dev_eep in [A5_38_08]:
            if decoded.command == 0x01:
                if decoded.switching.learn_button != 1:
                    return

                self._attr_is_on = decoded.switching.switching_command
            elif decoded.command == 0x02:
                if decoded.dimming.learn_button != 1:
                    return

                if decoded.dimming.dimming_range == 0:
                    self._attr_brightness = int((decoded.dimming.dimming_value / 100.0) * 255.0)
                elif decoded.dimming.dimming_range == 1:
                    self._attr_brightness = decoded.dimming.dimming_value

                self._attr_is_on = decoded.dimming.switching_command
            else:
                return

            self.schedule_update_ha_state()

        else:
            LOGGER.warning("[%s %s] Device EEP %s not supported.", Platform.LIGHT, str(self.dev_id), self.dev_eep.eep_string)


class EltakoSwitchableLight(AbstractLightEntity):
    """Representation of an Eltako light source."""

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    def __init__(self, platform: str, gateway: EnOceanGateway, dev_id: AddressExpression, dev_name: str, dev_eep: EEP, sender_id: AddressExpression, sender_eep: EEP, dev_area: str=None):
        """Initialize the Eltako light source."""
        super().__init__(platform, gateway, dev_id, dev_name, dev_eep, dev_area=dev_area)
        self._sender_id = sender_id
        self._sender_eep = sender_eep


    def turn_on(self, **kwargs: Any) -> None:
        """Turn the light source on or sets a specific dimmer value."""
        address, _ = self._sender_id

        if self._sender_eep == A5_38_08:
            switching = CentralCommandSwitching(0, 1, 0, 0, 1)
            msg = A5_38_08(command=0x01, switching=switching).encode_message(address)
            self.send_message(msg)

        elif self._sender_eep in [F6_02_01, F6_02_02]:
            address, discriminator = self._sender_id
            # in PCT14 function 02 'direct  pushbutton top on' needs to be configured
            if discriminator == "left":
                action = 1  # 0x30
            elif discriminator == "right":
                action = 3  # 0x70
            else:
                action = 1

            pressed_msg = F6_02_01(action, 1, 0, 0).encode_message(address)
            self.send_message(pressed_msg)

            released_msg = F6_02_01(action, 0, 0, 0).encode_message(address)
            self.send_message(released_msg)

        else:
            LOGGER.warning("[%s %s] Sender EEP %s not supported.", Platform.LIGHT, str(self.dev_id), self._sender_eep.eep_string)
            return

        if self.general_settings[CONF_FAST_STATUS_CHANGE]:
            self._attr_is_on = True
            self.schedule_update_ha_state()


    def turn_off(self, **kwargs: Any) -> None:
        """Turn the light source off."""
        address, _ = self._sender_id

        if self._sender_eep == A5_38_08:
            switching = CentralCommandSwitching(0, 1, 0, 0, 0)
            msg = A5_38_08(command=0x01, switching=switching).encode_message(address)
            self.send_message(msg)

        elif self._sender_eep in [F6_02_01, F6_02_02]:
            address, discriminator = self._sender_id
            # in PCT14 function 02 'direct  pushbutton top on' needs to be configured
            if discriminator == "left":
                action = 0  # 0x10
            elif discriminator == "right":
                action = 2  # 0x50
            else:
                action = 0

            pressed_msg = F6_02_01(action, 1, 0, 0).encode_message(address)
            self.send_message(pressed_msg)

            released_msg = F6_02_01(action, 0, 0, 0).encode_message(address)
            self.send_message(released_msg)

        else:
            LOGGER.warning("[%s %s] Sender EEP %s not supported.", Platform.LIGHT, str(self.dev_id), self._sender_eep.eep_string)
            return

        if self.general_settings[CONF_FAST_STATUS_CHANGE]:
            self._attr_is_on = False
            self.schedule_update_ha_state()


    def value_changed(self, msg):
        """Update the internal state of this device."""
        try:
            decoded = self.dev_eep.decode_message(msg)
        except Exception as e:   # noqa: BLE001 - a malformed telegram must not kill the entity
            LOGGER.warning("[%s %s] Could not decode message: %s", Platform.LIGHT, str(self.dev_id), str(e))
            return

        if self.dev_eep in [M5_38_08]:
            # the eep decodes the state as a single bit (0/1), not as a bool
            self._attr_is_on = bool(decoded.state)
            self.schedule_update_ha_state()

        else:
            LOGGER.warning("[%s %s] Device EEP %s not supported.", Platform.LIGHT, str(self.dev_id), self.dev_eep.eep_string)
