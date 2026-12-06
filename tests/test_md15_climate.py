"""Regression tests for the bidirectional MD15 and an A5-10-06 thermostat."""

import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch

from eltakobus.eep import A5_10_06
from eltakobus.message import Regular4BSMessage, TeachIn4BSMessage2
from eltakobus.util import AddressExpression
from homeassistant.components.climate import HVACAction, HVACMode
from homeassistant.const import Platform, UnitOfTemperature
from voluptuous import Invalid

from custom_components.eltako import binary_sensor, button, climate, select, sensor
from custom_components.eltako.config.config_helpers import DEFAULT_GENERAL_SETTINGS, DeviceConf
from custom_components.eltako.config.schema import CONFIG_SCHEMA, ClimateSchema
from custom_components.eltako.const import CONF_ENABLE_TEACH_IN_BUTTONS
from custom_components.eltako.core.gateway import EnOceanGateway
from custom_components.eltako.eep_ext import A5_20_01, MD15Reply
from tests.mocks import GatewayMock


ACTUATOR = AddressExpression.parse("01-23-45-67")
THERMOSTAT = AddressExpression.parse("01-23-45-68")
SENDER = AddressExpression.parse("FF-10-20-10")
ENTRY = {
    "id": "01-23-45-67",
    "eep": "A5-20-01",
    "name": "Heating actuator",
    "sender": {"id": "FF-10-20-10", "eep": "A5-20-01"},
    "thermostat": {"id": "01-23-45-68", "eep": "A5-10-06"},
}


class TestMD15Climate(IsolatedAsyncioTestCase):
    def setUp(self):
        with patch.object(EnOceanGateway, "_init_bus"):
            self.gateway = GatewayMock(
                general_settings={**DEFAULT_GENERAL_SETTINGS, CONF_ENABLE_TEACH_IN_BUTTONS: True},
                dev_id=1, base_id=AddressExpression.parse("FF-10-20-00"),
            )
            self.other_gateway = GatewayMock(dev_id=2, base_id=AddressExpression.parse("FF-10-21-00"))
        self.gateway._callback_send_message_to_serial_bus = Mock()
        self.other_gateway._callback_send_message_to_serial_bus = Mock()
        self.sent = self.gateway._callback_send_message_to_serial_bus
        self.controller = climate.A5_20_01ClimateController(
            Platform.CLIMATE, self.gateway, ACTUATOR, "Heating actuator", A5_20_01, SENDER,
            UnitOfTemperature.CELSIUS, 5, 30, DeviceConf(ENTRY["thermostat"]), None,
        )
        self.controller.schedule_update_ha_state = Mock()
        self.controller.async_write_ha_state = Mock()

    def receive(self, gateway, message):
        self.controller._message_received_callback({"gateway": gateway, "esp2_msg": message})

    async def test_thermostat_setpoint_and_answer_on_actuator_wakeup(self):
        thermostat = A5_10_06(A5_10_06.HeaterMode.NORMAL, 17, current_temp=22).encode_message(THERMOSTAT[0])
        wakeup = Regular4BSMessage(ACTUATOR[0], 0, bytes.fromhex("19 30 9E 0C"))
        self.receive(self.other_gateway, thermostat)
        self.assertEqual(self.controller.native_target_temperature, 17)
        await self.controller.async_set_temperature(temperature=19)
        self.receive(self.gateway, thermostat)
        self.assertEqual(self.controller.native_target_temperature, 19)
        self.receive(self.other_gateway, wakeup)
        await asyncio.sleep(0)
        self.sent.assert_not_called()

        self.receive(self.gateway, wakeup)
        await asyncio.sleep(0)
        self.sent.assert_called_once()
        reply = self.sent.call_args.args[0]
        self.assertIsInstance(reply, MD15Reply)
        self.assertEqual(reply.address, SENDER[0])
        self.assertEqual(reply.data, bytes.fromhex("79 72 04 08"))
        self.assertIs(self.gateway._to_local_bus_message(reply), reply)
        self.assertEqual(self.controller.hvac_action, HVACAction.HEATING)
        self.assertAlmostEqual(self.controller.native_current_temperature, 22, delta=0.2)
        self.other_gateway._callback_send_message_to_serial_bus.assert_not_called()

        await self.controller.async_set_hvac_mode(HVACMode.OFF)
        self.receive(self.gateway, wakeup)
        await asyncio.sleep(0)
        self.assertEqual(self.sent.call_args.args[0].data[2], 0x14)

    async def test_teach_in_reply_uses_the_configured_gateway_and_sender(self):
        teach_in = TeachIn4BSMessage2(ACTUATOR[0], 0, bytes.fromhex("80 08 0A 87"))
        self.receive(self.other_gateway, teach_in)
        self.receive(self.gateway, teach_in)
        await asyncio.sleep(0)
        self.sent.assert_called_once()
        reply = self.sent.call_args.args[0]
        self.assertEqual((reply.address, reply.data, reply.status), (SENDER[0], bytes.fromhex("80 08 0A F0"), 0))

    async def test_configured_actuator_creates_climate_and_read_only_status(self):
        config = CONFIG_SCHEMA({"eltako": {"gateway": [{"id": 1, "devices": {
            "climate": [ENTRY], "sensor": [{"id": "01-23-45-67", "eep": "A5-20-01"}],
        }}]}})["eltako"]["gateway"][0]["devices"]
        entities = []
        for platform in (climate, sensor, binary_sensor, button, select):
            with (
                patch.object(platform, "get_gateway_from_hass", return_value=self.gateway),
                patch.object(platform, "get_device_config_for_gateway", return_value=config),
            ):
                await platform.async_setup_entry(self.gateway.hass, None, entities.extend)
        device_entities = [entity for entity in entities if entity.dev_id == ACTUATOR]
        self.assertFalse(any(isinstance(entity, select.ClimatePriority) for entity in device_entities))
        self.assertTrue(any(isinstance(entity, climate.A5_20_01ClimateController) for entity in device_entities))
        teach_in_button = next(entity for entity in device_entities if isinstance(entity, button.TeachInButton))
        await teach_in_button.async_press()
        await asyncio.sleep(0)
        self.assertEqual(self.sent.call_args.args[0].status, 0x80)
        reading = Regular4BSMessage(ACTUATOR[0], 0, bytes.fromhex("19 82 9E 0C"))
        values = {}
        for entity in device_entities:
            if isinstance(entity, (sensor.EltakoA52001Sensor, binary_sensor.EltakoBinarySensor)):
                entity.schedule_update_ha_state = Mock()
                entity.value_changed(reading)
                key = entity.entity_description.key
                values[key] = entity.native_value if isinstance(entity, sensor.EltakoA52001Sensor) else entity.is_on
        self.assertEqual(values['valve_position'], 25)
        self.assertEqual(values['temperature'], 24.8)
        self.assertTrue(values['low_battery'])
        self.assertTrue(values['window_open'])

        self.assertEqual(len(values), 6)

    def test_schema_rejects_an_incompatible_sender(self):
        invalid = {**ENTRY, "sender": {"id": "FF-10-20-10", "eep": "A5-10-06"}}
        with self.assertRaises(Invalid):
            ClimateSchema.ENTITY_SCHEMA(invalid)
