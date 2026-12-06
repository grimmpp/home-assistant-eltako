"""Outgoing telegrams are routed to individual gateways."""

from pathlib import Path
from unittest import IsolatedAsyncioTestCase, mock

from eltakobus.eep import EEP
from eltakobus.message import Regular4BSMessage
from eltakobus.util import AddressExpression
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send

from custom_components.eltako.const import (CONF_EEP, CONF_GATEWAY_ID, DATA_ADDITIONAL_SENDERS,
                                           DATA_ELTAKO, DOMAIN, GatewayDeviceType)
from custom_components.eltako.core import entity as entity_module, gateway as gateway_module
from custom_components.eltako.light import EltakoDimmableLight
from tests.mocks import GatewayMock


class TestGatewaySendRouting(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.hass = HomeAssistant(str(Path.cwd()))
        self.hass.data[DATA_ELTAKO] = {}
        self._use_async_dispatcher(entity_module)
        self._use_async_dispatcher(gateway_module)

    def _use_async_dispatcher(self, module):
        # Both entry points are called on the test loop. Use HA's dispatcher directly.
        patcher = mock.patch.object(module, "dispatcher_send", async_dispatcher_send)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def _gateway(self, gateway_id, base_id, dev_type=GatewayDeviceType.GatewayEltakoFGW14USB,
                       *, bus_gateway_id=None):
        gateway = GatewayMock(dev_id=gateway_id, base_id=AddressExpression.parse(base_id),
                              bus_gateway_id=bus_gateway_id)
        gateway.hass = self.hass
        gateway._attr_dev_type = dev_type
        gateway._bus.start = mock.Mock()
        gateway._bus.stop = mock.Mock()
        gateway._bus.join = mock.Mock()
        gateway._bus.send = mock.AsyncMock()
        gateway._record_telegram = mock.Mock()
        await gateway.async_setup()
        self.hass.data[DATA_ELTAKO][f"gateway_{gateway_id}"] = gateway
        self.addCleanup(gateway.unload)
        return gateway

    def _light(self, gateway, address, sender):
        eep = EEP.find("A5-38-08")
        return EltakoDimmableLight(
            Platform.LIGHT, gateway, AddressExpression.parse(address), "Test light", eep,
            AddressExpression.parse(sender), eep,
        )

    async def _send_from_light(self, light):
        command = Regular4BSMessage(
            address=light._sender_id[0], status=0, data=b"\x02\x64\x00\x09", outgoing=True,
        )
        light.send_message(command)
        await self.hass.async_block_till_done()

    async def _call_send_action(self, action, sender):
        await self.hass.services.async_call(
            DOMAIN, action, {"id": sender, "eep": "F6-02-01", "command": 1}, blocking=True,
        )
        await self.hass.async_block_till_done()

    async def test_same_local_addresses_on_separate_buses(self):
        first = await self._gateway(1, "FF-AA-80-00")
        second = await self._gateway(2, "FF-BB-00-00")
        for selected, other in ((first, second), (second, first)):
            with self.subTest(gateway=selected.dev_id):
                light = self._light(selected, "00-00-00-01", "00-00-B0-01")
                await self._send_from_light(light)
                selected._bus.send.assert_awaited_once()
                self.assertEqual(selected._bus.send.call_args.args[0].address, b"\x00\x00\xb0\x01")
                other._bus.send.assert_not_awaited()
                selected._bus.send.reset_mock()

    async def test_bus_actuator_can_use_its_configured_radio_sender(self):
        bus = await self._gateway(1, "FF-AA-80-00")
        radio = await self._gateway(2, "FF-BB-00-00", GatewayDeviceType.USB300)
        light = self._light(bus, "00-00-00-01", "FF-BB-00-01")
        await self._send_from_light(light)
        bus._bus.send.assert_not_awaited()
        radio._bus.send.assert_awaited_once()
        self.assertEqual(radio._bus.send.call_args.args[0].address, b"\xff\xbb\x00\x01")

    async def test_bus_actuator_uses_connected_gateway_on_same_bus_only(self):
        primary = await self._gateway(1, "FF-AA-80-00", GatewayDeviceType.GatewayEltakoFAM14)
        unrelated = await self._gateway(2, "FF-BB-00-00")
        bridge = await self._gateway(3, "00-00-00-00", GatewayDeviceType.LAN_ESP2, bus_gateway_id=1)
        light = self._light(primary, "00-00-00-01", "00-00-B0-01")
        await self._send_from_light(light)
        primary._bus.send.assert_awaited_once()
        bridge._bus.send.assert_not_awaited()
        primary._bus.send.reset_mock()

        primary._bus._is_active = False
        await self._send_from_light(light)
        bridge._bus.send.assert_awaited_once()
        primary._bus.send.assert_not_awaited()
        unrelated._bus.send.assert_not_awaited()

    async def test_wireless_device_sends_once_per_taught_in_gateway(self):
        first = await self._gateway(1, "FF-AA-80-00", GatewayDeviceType.USB300)
        second = await self._gateway(2, "FF-BB-00-00", GatewayDeviceType.USB300)
        unrelated = await self._gateway(3, "FF-CC-00-00", GatewayDeviceType.USB300)
        device_id = "FE-01-00-01"
        self.hass.data[DATA_ELTAKO][DATA_ADDITIONAL_SENDERS] = {
            ("light", device_id): [
                {"id": "FF-BB-00-01", CONF_EEP: "A5-38-08", CONF_GATEWAY_ID: 2},
            ],
        }
        await self._send_from_light(self._light(first, device_id, "FF-AA-80-01"))
        first._bus.send.assert_awaited_once()
        second._bus.send.assert_awaited_once()
        unrelated._bus.send.assert_not_awaited()
        self.assertEqual(first._bus.send.call_args.args[0].address, b"\xff\xaa\x80\x01")
        self.assertEqual(second._bus.send.call_args.args[0].address, b"\xff\xbb\x00\x01")

    async def test_send_action_selects_gateway_and_is_removed_on_unload(self):
        first = await self._gateway(1, "FF-AA-80-00")
        second = await self._gateway(2, "FF-BB-00-00")
        await self._call_send_action("gateway_1_send_message", "00-00-B0-01")
        first._bus.send.assert_awaited_once()
        second._bus.send.assert_not_awaited()
        first.unload()
        self.assertFalse(self.hass.services.has_service(DOMAIN, "gateway_1_send_message"))
        self.assertTrue(self.hass.services.has_service(DOMAIN, "gateway_2_send_message"))

    async def test_legacy_action_rejects_ambiguous_local_sender(self):
        first = await self._gateway(1, "FF-AA-80-00")
        second = await self._gateway(2, "FF-BB-00-00")
        with self.assertRaisesRegex(HomeAssistantError, "select it explicitly"):
            await self._call_send_action("eltako_send_message_service", "00-00-B0-01")
        first._bus.send.assert_not_awaited()
        second._bus.send.assert_not_awaited()

    async def test_legacy_action_can_select_unique_sender(self):
        first = await self._gateway(1, "FF-AA-80-00", GatewayDeviceType.USB300)
        second = await self._gateway(2, "FF-BB-00-00", GatewayDeviceType.USB300)
        await self._call_send_action("eltako_send_message_service", "FF-AA-80-01")
        first._bus.send.assert_awaited_once()
        second._bus.send.assert_not_awaited()

    async def test_legacy_action_keeps_working_with_one_gateway(self):
        gateway = await self._gateway(1, "FF-AA-80-00")
        await self._call_send_action("eltako_send_message_service", "00-00-B0-01")
        gateway._bus.send.assert_awaited_once()
