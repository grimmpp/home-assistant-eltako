"""Regression tests for binary window contacts."""

import unittest
from unittest import mock

from eltakobus import Regular4BSMessage
from homeassistant.helpers.entity import Entity

from tests.test_binary_sensor_generic import TestBinarySensor


# The entity normally schedules a Home Assistant state update after each telegram.
Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestBinarySensorA514Window(unittest.TestCase):
    """A5-14 contacts report only a binary closed/open state."""

    def test_contact_has_no_tilt_state_and_remains_binary(self):
        contact = TestBinarySensor().create_binary_sensor(
            eep_string="A5-14-09", device_class="window", invert_signal=False
        )

        closed = Regular4BSMessage(
            address=b"\x00\x00\x00\x01", data=b"\x00\x00\x00\x08", status=0
        )
        open_contact = Regular4BSMessage(
            address=b"\x00\x00\x00\x01", data=b"\x00\x00\x00\x00", status=0
        )

        contact.value_changed(closed)
        self.assertFalse(contact.is_on)
        contact.value_changed(open_contact)
        self.assertTrue(contact.is_on)

