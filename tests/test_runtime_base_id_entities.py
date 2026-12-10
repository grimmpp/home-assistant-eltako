"""Regression tests for entities following a runtime FAM14 Base-ID change."""

import asyncio
import unittest
from unittest.mock import Mock

from homeassistant.const import Platform

from custom_components.eltako.light import EltakoDimmableLight
from eltakobus.eep import A5_38_08
from eltakobus.message import Regular4BSMessage
from eltakobus.util import AddressExpression
from tests.mocks import GatewayMock


class TestRuntimeBaseIdEntities(unittest.TestCase):
    def setUp(self):
        self.gateway = GatewayMock(base_id=AddressExpression.parse("FF-FB-0B-80"))
        self.device = AddressExpression.parse("00-00-00-07")
        self.entity = EltakoDimmableLight(
            Platform.LIGHT,
            self.gateway,
            self.device,
            "FUD14",
            A5_38_08,
            AddressExpression.parse("00-00-B0-07"),
            A5_38_08,
        )
        self.entity.value_changed = Mock()

    def test_local_entity_switches_to_reported_base_id(self):
        old_external = bytes.fromhex("FFFB0B87")
        new_base = AddressExpression.parse("FF-9E-9B-00")
        new_external = bytes.fromhex("FF9E9B07")

        self.assertEqual(self.entity.listen_to_addresses, [old_external])

        asyncio.run(self.entity._async_base_id_changed(new_base))

        self.assertEqual(self.entity.external_dev_id, "FF-9E-9B-07")
        self.assertEqual(self.entity.listen_to_addresses, [new_external])

        old_message = Regular4BSMessage(old_external, 0, bytes.fromhex("01 64 00 09"))
        new_message = Regular4BSMessage(new_external, 0, bytes.fromhex("01 64 00 09"))
        self.entity._message_received_callback({"esp2_msg": old_message})
        self.entity._message_received_callback({"esp2_msg": new_message})

        self.entity.value_changed.assert_called_once_with(new_message)

    def test_external_entity_is_not_rebased(self):
        external = AddressExpression.parse("01-23-45-67")
        entity = EltakoDimmableLight(
            Platform.LIGHT,
            self.gateway,
            external,
            "Wireless device",
            A5_38_08,
            external,
            A5_38_08,
        )
        original = list(entity.listen_to_addresses)

        asyncio.run(entity._async_base_id_changed(AddressExpression.parse("FF-9E-9B-00")))

        self.assertEqual(entity.listen_to_addresses, original)


if __name__ == "__main__":
    unittest.main()
