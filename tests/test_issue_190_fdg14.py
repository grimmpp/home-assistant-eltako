"""Regression coverage for FDG14 DALI group control (issue #190).

FDG14 groups use the same A5-38-08 direct dimming profile as the other Eltako
dimmers.  The actuator address identifies the DALI group feedback (group 0 is
the first of the 16 bus addresses); the sender address is the taught-in GFVS
control address and must not be replaced with the actuator address.
"""

import unittest
from unittest import mock

from eltakobus import AddressExpression, EEP, Regular4BSMessage
from eltakobus.eep import A5_38_08, CentralCommandDimming
from homeassistant.const import CONF_ID, Platform
from homeassistant.helpers.entity import Entity

from custom_components.eltako.catalog.device_catalog import describe_hw_type
from custom_components.eltako.config.schema import LightSchema
from custom_components.eltako.const import CONF_EEP, CONF_SENDER
from custom_components.eltako.light import EltakoDimmableLight
from tests.mocks import GatewayMock


Entity.schedule_update_ha_state = mock.Mock(return_value=None)


class TestIssue190Fdg14(unittest.TestCase):
    """The configuration from issue #190 must control and track one DALI group."""

    CONFIG = {
        CONF_ID: "00-00-00-21",  # FDG14 group 0, bus address 33
        CONF_EEP: "A5-38-08",
        CONF_SENDER: {CONF_ID: "00-00-C2-A0", CONF_EEP: "A5-38-08"},
    }

    def test_fdg14_is_catalogued_as_a_dimmable_light(self):
        """FDG14 is selectable with the correct profile and 16-group span."""
        fdg14 = describe_hw_type("FDG14")

        self.assertEqual("light", fdg14["platform"])
        self.assertEqual("A5-38-08", fdg14["eep"])
        self.assertEqual("A5-38-08", fdg14["sender_eep"])
        self.assertEqual(16, fdg14["address_count"])
        self.assertEqual(32, fdg14["pct14_key_function"])

        validated = LightSchema.ENTITY_SCHEMA(self.CONFIG)
        self.assertEqual(self.CONFIG[CONF_ID], validated[CONF_ID])
        self.assertEqual(self.CONFIG[CONF_EEP], validated[CONF_EEP])
        self.assertEqual(self.CONFIG[CONF_SENDER], validated[CONF_SENDER])

    def test_fdg14_command_uses_taught_in_sender_not_group_address(self):
        """A DALI command is sent with the configured GFVS sender address."""
        gateway = GatewayMock()
        light = EltakoDimmableLight(
            Platform.LIGHT,
            gateway,
            AddressExpression.parse(self.CONFIG[CONF_ID]),
            "FDG14 group 0",
            EEP.find(self.CONFIG[CONF_EEP]),
            AddressExpression.parse(self.CONFIG[CONF_SENDER][CONF_ID]),
            EEP.find(self.CONFIG[CONF_SENDER][CONF_EEP]),
        )
        sent = []
        light.send_message = sent.append

        light.turn_on(brightness=128)

        self.assertEqual(1, len(sent))
        expected = A5_38_08(
            command=0x02,
            dimming=CentralCommandDimming(50, 0, 1, 0, 0, 1),
        ).encode_message(AddressExpression.parse("00-00-C2-A0")[0])
        self.assertEqual(expected.body, sent[0].body)
        self.assertEqual(AddressExpression.parse("00-00-C2-A0")[0], sent[0].address)
        self.assertNotEqual(AddressExpression.parse("00-00-00-21")[0], sent[0].address)

    def test_fdg14_group_feedback_updates_the_light(self):
        """The FDG14 group feedback address updates brightness and on/off state."""
        gateway = GatewayMock()
        light = EltakoDimmableLight(
            Platform.LIGHT,
            gateway,
            AddressExpression.parse(self.CONFIG[CONF_ID]),
            "FDG14 group 0",
            EEP.find(self.CONFIG[CONF_EEP]),
            AddressExpression.parse(self.CONFIG[CONF_SENDER][CONF_ID]),
            EEP.find(self.CONFIG[CONF_SENDER][CONF_EEP]),
        )

        feedback = Regular4BSMessage(
            address=AddressExpression.parse("00-00-00-21")[0],
            status=b"\x00",
            data=b"\x02\x32\x00\x09",  # 50%, on, feedback telegram
        )
        light.value_changed(feedback)

        self.assertTrue(light.is_on)
        self.assertEqual(127, light.brightness)


if __name__ == "__main__":
    unittest.main()
