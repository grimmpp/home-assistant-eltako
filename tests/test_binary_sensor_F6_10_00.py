import unittest

from unittest import mock

from eltakobus import RPSMessage
from homeassistant.helpers.entity import Entity

from tests.test_binary_sensor_generic import TestBinarySensor


Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestBinarySensorF61000(unittest.TestCase):
    """FTKE-style F6-10-00 contacts expose only open/closed."""

    def test_contact_maps_all_f6_window_positions_to_binary_states(self):
        # F6-10-00 is normally binary for FTKE/FFTE/FTK. The Eltako
        # window-handle extension adds 0xD0 = tilted. A binary contact must
        # continue to treat that extension as open, not fail or lose updates.
        positions = (
            ("closed", b"\xf0", False),
            ("open (C0)", b"\xc0", True),
            ("open (E0)", b"\xe0", True),
            ("tilted", b"\xd0", True),
        )
        for invert_signal, inverted in ((None, False), (False, False), (True, True)):
            contact = TestBinarySensor().create_binary_sensor(
                "F6-10-00", device_class="window", invert_signal=invert_signal,
            )
            for position, data, expected_is_on in positions:
                with self.subTest(invert_signal=invert_signal, position=position):
                    contact.value_changed(RPSMessage(b"\xfe\xda\x65\x6d", 0x20, data))
                    self.assertIs(contact.is_on, expected_is_on != inverted)
