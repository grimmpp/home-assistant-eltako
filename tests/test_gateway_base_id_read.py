"""Tests for the manual Base-ID read operation used by the gateway editor."""
from unittest import IsolatedAsyncioTestCase, mock

from tests.mocks import GatewayMock

from custom_components.eltako.config.gateway_config import async_read_gateway_base_id
from custom_components.eltako.const import DATA_ELTAKO


class TestManualBaseIdRead(IsolatedAsyncioTestCase):

    async def test_reads_and_persists_the_current_base_id(self):
        gateway = GatewayMock()
        gateway._bus.send_base_id_request = mock.AsyncMock(return_value=b"\xff\x91\x90\x80")
        gateway._bus.send_version_request = mock.AsyncMock()
        hass = gateway.hass
        hass.data[DATA_ELTAKO] = {"gateway_1": gateway}

        with mock.patch(
            "custom_components.eltako.config.gateway_config.async_update_gateway_base_id",
            new=mock.AsyncMock(return_value=True),
        ) as persist:
            result = await async_read_gateway_base_id(hass, gateway.dev_id)

        self.assertEqual(result["base_id"], "FF-91-90-80")
        self.assertEqual(result["source_gateway_id"], gateway.dev_id)
        gateway._bus.send_base_id_request.assert_awaited_once()
        persist.assert_awaited_once_with(hass, gateway.dev_id, "FF-91-90-80")

    async def test_reads_the_fam14_when_a_bus_gateway_is_selected(self):
        fam14 = GatewayMock(dev_id=1)
        fam14._bus.send_base_id_request = mock.AsyncMock(return_value=b"\xff\xa2\x24\x00")
        fam14._bus.send_version_request = mock.AsyncMock()
        fgw14usb = GatewayMock(dev_id=2, bus_gateway_id=1)
        fgw14usb._bus.send_base_id_request = mock.AsyncMock()
        hass = fam14.hass
        hass.data[DATA_ELTAKO] = {"fam14": fam14, "fgw14usb": fgw14usb}

        with mock.patch(
            "custom_components.eltako.config.gateway_config.async_update_gateway_base_id",
            new=mock.AsyncMock(),
        ):
            result = await async_read_gateway_base_id(hass, 2)

        self.assertEqual(result["gateway_id"], 2)
        self.assertEqual(result["source_gateway_id"], 1)
        fam14._bus.send_base_id_request.assert_awaited_once()
        fgw14usb._bus.send_base_id_request.assert_not_awaited()

    async def test_reports_disconnected_gateway_without_querying_it(self):
        gateway = GatewayMock()
        gateway._bus._is_active = False
        gateway._bus.send_base_id_request = mock.AsyncMock()
        hass = gateway.hass
        hass.data[DATA_ELTAKO] = {"gateway_1": gateway}

        with self.assertRaisesRegex(RuntimeError, "not connected"):
            await async_read_gateway_base_id(hass, gateway.dev_id)
        gateway._bus.send_base_id_request.assert_not_awaited()

    async def test_rejects_a_connected_gateway_which_reports_zero(self):
        gateway = GatewayMock()
        gateway._bus.send_base_id_request = mock.AsyncMock(return_value=b"\x00\x00\x00\x00")
        gateway._bus.send_version_request = mock.AsyncMock()
        hass = gateway.hass
        hass.data[DATA_ELTAKO] = {"gateway_1": gateway}

        with self.assertRaisesRegex(RuntimeError, "did not report"):
            await async_read_gateway_base_id(hass, gateway.dev_id)
