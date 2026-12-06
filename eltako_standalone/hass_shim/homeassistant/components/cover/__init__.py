"""Cover platform mirroring homeassistant.components.cover."""

from __future__ import annotations

from enum import IntFlag, StrEnum

import voluptuous as vol

from ...helpers.entity import Entity

ATTR_POSITION = "position"
ATTR_TILT_POSITION = "tilt_position"
ATTR_CURRENT_POSITION = "current_position"
ATTR_CURRENT_TILT_POSITION = "current_tilt_position"


class CoverDeviceClass(StrEnum):
    AWNING = "awning"
    BLIND = "blind"
    CURTAIN = "curtain"
    DAMPER = "damper"
    DOOR = "door"
    GARAGE = "garage"
    GATE = "gate"
    SHADE = "shade"
    SHUTTER = "shutter"
    WINDOW = "window"


class CoverState(StrEnum):
    """Cover states used by the integration's restore-state compatibility layer."""

    OPEN = "open"
    CLOSED = "closed"
    OPENING = "opening"
    CLOSING = "closing"


DEVICE_CLASSES_SCHEMA = vol.All(vol.Lower, vol.Coerce(CoverDeviceClass))


class CoverEntityFeature(IntFlag):
    OPEN = 1
    CLOSE = 2
    SET_POSITION = 4
    STOP = 8
    OPEN_TILT = 16
    CLOSE_TILT = 32
    STOP_TILT = 64
    SET_TILT_POSITION = 128


class CoverEntity(Entity):
    @property
    def current_cover_position(self):
        return getattr(self, "_attr_current_cover_position", None)

    @property
    def current_cover_tilt_position(self):
        return getattr(self, "_attr_current_cover_tilt_position", None)

    @property
    def is_opening(self):
        return getattr(self, "_attr_is_opening", None)

    @property
    def is_closing(self):
        return getattr(self, "_attr_is_closing", None)

    @property
    def is_closed(self):
        return getattr(self, "_attr_is_closed", None)

    @property
    def state(self):
        if self.is_opening:
            return "opening"
        if self.is_closing:
            return "closing"
        closed = self.is_closed
        if closed is None:
            return None
        return "closed" if closed else "open"

    @property
    def state_attributes(self) -> dict | None:
        attributes = {}
        if self.current_cover_position is not None:
            attributes[ATTR_CURRENT_POSITION] = self.current_cover_position
        if self.current_cover_tilt_position is not None:
            attributes[ATTR_CURRENT_TILT_POSITION] = self.current_cover_tilt_position
        return attributes or None
