"""Minimal fan platform used by the standalone Home Assistant shim."""

from __future__ import annotations

from enum import IntFlag

from ...helpers.entity import Entity


class FanEntityFeature(IntFlag):
    """Feature flags consumed by the Eltako fan entity."""

    TURN_ON = 1
    TURN_OFF = 2
    SET_SPEED = 4


class FanEntity(Entity):
    """Small compatibility base for standalone fan entities."""

    @property
    def percentage(self):
        return getattr(self, "_attr_percentage", None)

    @property
    def is_on(self):
        percentage = self.percentage
        return percentage is not None and percentage > 0

    @property
    def state(self):
        return "on" if self.is_on else "off"
