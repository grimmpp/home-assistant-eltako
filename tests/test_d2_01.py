"""Tests for native D2-01 switching and metering."""

import unittest
import asyncio
from unittest import mock

from eltakobus import AddressExpression, EEP, Regular4BSMessage, VLDMessage
from eltakobus.error import NotImplementedError as EltakoNotImplementedError
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import Platform, UnitOfEnergy, UnitOfPower
from homeassistant.helpers.entity import Entity

from custom_components.eltako.sensor import (
    EltakoD2MeasurementSensor,
    SENSOR_DESC_D2_ENERGY,
    SENSOR_DESC_D2_POWER,
)
import custom_components.eltako.sensor as sensor_platform
from custom_components.eltako.switch import EltakoSwitch
from tests.mocks import GatewayMock


class TestD2Devices(unittest.TestCase):
    """Exercise addressed D2-01 messages and HA entity behavior."""

    def setUp(self):
        self.sent = []
        self.gateway = GatewayMock()
        self.device_id = AddressExpression.parse("05-1C-0D-4F")
        self.sender_id = AddressExpression.parse("FF-C3-32-2B")
        self.eep = EEP.find("D2-01-0E")

    def _send(self, message):
        self.sent.append(message)

    @staticmethod
    def _measurement_response(unit, value, channel=0):
        data = bytearray(6)
        # The bit layout is owned and validated by eltako14bus.  This helper
        # only creates realistic wire telegrams for integration tests.
        from eltakobus.eep import D2_01_0E
        D2_01_0E._put(data, 4, 4, D2_01_0E.MEASUREMENT_RESPONSE)
        D2_01_0E._put(data, 8, 3, unit)
        D2_01_0E._put(data, 11, 5, channel)
        D2_01_0E._put(data, 16, 32, value)
        return VLDMessage(bytes.fromhex("051C0D4F"), 0, bytes(data), outgoing=False)

    def test_power_query_is_native_addressed_vld(self):
        sensor = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_POWER, self.sender_id, "power",
        )
        sensor.send_message = self._send

        sensor._request_measurement()

        self.assertEqual(len(self.sent), 1)
        self.assertIsInstance(self.sent[0], VLDMessage)
        self.assertEqual(self.sent[0].data, bytes.fromhex("0620"))
        self.assertEqual(self.sent[0].address, self.sender_id[0])
        self.assertEqual(self.sent[0].destination, self.device_id[0])

    def test_energy_query_is_native_addressed_vld(self):
        sensor = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_ENERGY, self.sender_id, "energy",
        )
        sensor.send_message = self._send

        sensor._request_measurement()

        self.assertEqual(self.sent[0].data, bytes.fromhex("0600"))
        self.assertEqual(self.sent[0].destination, self.device_id[0])

    def test_power_and_energy_responses_are_normalized_for_home_assistant(self):
        power = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_POWER, self.sender_id, "power",
        )
        energy = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_ENERGY, self.sender_id, "energy",
        )
        with mock.patch.object(Entity, "schedule_update_ha_state"):
            power.value_changed(self._measurement_response(0x03, 123))
            energy.value_changed(self._measurement_response(0x02, 5))

        self.assertEqual(power.native_value, 123.0)
        self.assertEqual(energy.native_value, 5.0)
        self.assertEqual(power.entity_description.native_unit_of_measurement, UnitOfPower.WATT)
        self.assertEqual(energy.entity_description.native_unit_of_measurement, UnitOfEnergy.KILO_WATT_HOUR)
        self.assertEqual(power.entity_description.device_class, SensorDeviceClass.POWER)
        self.assertEqual(energy.entity_description.device_class, SensorDeviceClass.ENERGY)
        self.assertEqual(energy.entity_description.state_class, SensorStateClass.TOTAL_INCREASING)

    def test_energy_units_and_power_units_are_not_cross_applied(self):
        power = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_POWER, self.sender_id, "power",
        )
        energy = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_ENERGY, self.sender_id, "energy",
        )
        with mock.patch.object(Entity, "schedule_update_ha_state"):
            power.value_changed(self._measurement_response(0x02, 5))
            energy.value_changed(self._measurement_response(0x03, 123))

        self.assertIsNone(power.native_value)
        self.assertIsNone(energy.native_value)

    def test_malformed_and_unknown_measurements_do_not_change_state(self):
        sensor = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_POWER, self.sender_id, "power",
        )
        sensor._attr_native_value = 42.0
        malformed = VLDMessage(self.device_id[0], 0, b"\x07\x60", outgoing=False)

        with mock.patch.object(Entity, "schedule_update_ha_state"):
            sensor.value_changed(malformed)
            sensor.value_changed(VLDMessage(self.device_id[0], 0, b"\x01\x00\x00", outgoing=False))

        self.assertEqual(sensor.native_value, 42.0)

    def test_wrong_rorg_does_not_change_state(self):
        sensor = EltakoD2MeasurementSensor(
            Platform.SENSOR, self.gateway, self.device_id, "Smart plug", self.eep,
            SENSOR_DESC_D2_POWER, self.sender_id, "power",
        )
        sensor._attr_native_value = 42.0
        with mock.patch.object(Entity, "schedule_update_ha_state"):
            sensor.value_changed(Regular4BSMessage(
                address=self.device_id[0], data=b"\x00\x00\x00\x00", status=0,
                outgoing=False,
            ))
        self.assertEqual(sensor.native_value, 42.0)

    def test_switch_configuration_creates_power_and_energy_entities(self):
        entities = []
        config = {
            Platform.SWITCH: [{
                "id": str(self.device_id),
                "eep": "D2-01-0E",
                "name": "Smart plug",
                "sender": {"id": str(self.sender_id), "eep": "D2-01-0E"},
            }],
        }
        entry = mock.Mock()
        with mock.patch.object(sensor_platform, "get_gateway_from_hass", return_value=self.gateway), \
             mock.patch.object(sensor_platform, "get_device_config_for_gateway", return_value=config):
            asyncio.run(sensor_platform.async_setup_entry(
                self.gateway.hass, entry, entities.extend,
            ))

        d2_sensors = [entity for entity in entities if isinstance(entity, EltakoD2MeasurementSensor)]
        self.assertEqual({entity._measurement_kind for entity in d2_sensors}, {"power", "energy"})
        self.assertEqual(len(d2_sensors), 2)

    def test_d2_switch_status_query_is_addressed(self):
        switch = EltakoSwitch(
            Platform.SWITCH, self.gateway, self.device_id, "Smart plug", self.eep,
            self.sender_id, self.eep,
        )
        switch.send_message = self._send

        switch._request_d2_status()

        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0].data, bytes.fromhex("0300"))
        self.assertEqual(self.sent[0].address, self.sender_id[0])
        self.assertEqual(self.sent[0].destination, self.device_id[0])

    def test_no_metering_profile_rejects_measurement_commands(self):
        no_metering = EEP.find("D2-01-0D")

        with self.assertRaises((EltakoNotImplementedError, ValueError)):
            no_metering.build_measurement_query(self.sender_id[0], power=True)

        with self.assertRaises((EltakoNotImplementedError, ValueError)):
            no_metering.decode_message(self._measurement_response(0x03, 1))


class TestD2MultiChannelSwitch(unittest.TestCase):
    """NodOn SIN-2-2-01 and other two-channel D2-01-12 actuators."""

    def setUp(self):
        self.sent = []
        self.gateway = GatewayMock()
        self.device_id = AddressExpression.parse("01-9D-48-16")
        self.sender_id = AddressExpression.parse("FF-B6-85-D0")
        self.eep = EEP.find("D2-01-12")

    def _send(self, message):
        self.sent.append(message)

    def _switch(self, channel):
        switch = EltakoSwitch(
            Platform.SWITCH, self.gateway, self.device_id, "Bathroom", self.eep,
            self.sender_id, self.eep, channel=channel, channel_count=2,
        )
        switch.send_message = self._send
        return switch

    def _status(self, channel, output_value):
        from eltakobus.eep import D2_01_0E
        data = bytearray(3)
        D2_01_0E._put(data, 4, 4, D2_01_0E.STATUS_RESPONSE)
        D2_01_0E._put(data, 11, 5, channel)
        D2_01_0E._put(data, 17, 7, output_value)
        return VLDMessage(self.device_id[0], 0, bytes(data), outgoing=False)

    def test_setup_creates_one_switch_per_channel(self):
        import custom_components.eltako.switch as switch_platform
        entities = []
        config = {Platform.SWITCH: [{
            "id": str(self.device_id), "eep": "D2-01-12", "name": "Bathroom",
            "sender": {"id": str(self.sender_id), "eep": "D2-01-12"},
        }]}
        with mock.patch.object(switch_platform, "get_gateway_from_hass", return_value=self.gateway), \
             mock.patch.object(switch_platform, "get_device_config_for_gateway", return_value=config):
            asyncio.run(switch_platform.async_setup_entry(self.gateway.hass, mock.Mock(), entities.extend))
        switches = [e for e in entities if isinstance(e, EltakoSwitch)]
        self.assertEqual([s._channel for s in switches], [0, 1])
        self.assertEqual(len({s.unique_id for s in switches}), 2)

    def test_channel_0_keeps_single_channel_unique_id(self):
        single = EltakoSwitch(Platform.SWITCH, self.gateway, self.device_id, "Bathroom",
                              self.eep, self.sender_id, self.eep)
        self.assertEqual(self._switch(0).unique_id, single.unique_id)
        self.assertNotEqual(self._switch(1).unique_id, single.unique_id)
        self.assertEqual(self._switch(1).name, "Channel 2")

    def test_commands_and_status_query_use_the_channel(self):
        from eltakobus.eep import D2_01_0E
        switch = self._switch(1)
        with mock.patch.object(Entity, "schedule_update_ha_state"):
            switch.turn_on()
            switch._request_d2_status()
        on = self.eep.decode_message(self.sent[0])
        self.assertEqual(on.command, D2_01_0E.SET_OUTPUT)
        self.assertEqual(on.channel, 1)
        self.assertEqual(on.output_value, 100)
        self.assertEqual(self.sent[0].destination, self.device_id[0])
        self.assertEqual(self.eep.decode_message(self.sent[1]).channel, 1)

    def test_status_of_other_channel_is_ignored(self):
        ch0, ch1 = self._switch(0), self._switch(1)
        with mock.patch.object(Entity, "schedule_update_ha_state"):
            for s in (ch0, ch1):
                s.value_changed(self._status(1, 100))
        self.assertIsNone(ch0.is_on)
        self.assertTrue(ch1.is_on)

    def test_single_channel_profiles_are_unchanged(self):
        from custom_components.eltako.switch import d2_01_channel_count
        self.assertEqual(d2_01_channel_count(EEP.find("D2-01-0E")), 1)
        self.assertEqual(d2_01_channel_count(EEP.find("D2-01-0F")), 1)
        self.assertEqual(d2_01_channel_count(EEP.find("D2-01-12")), 2)
        self.assertEqual(d2_01_channel_count(EEP.find("M5-38-08")), 1)
