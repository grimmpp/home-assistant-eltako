import unittest
from tests.mocks import GatewayMock
from unittest import mock
from homeassistant.helpers.entity import Entity
from homeassistant.const import Platform
from custom_components.eltako.core import entity as entity_module
from custom_components.eltako.core.entity import EltakoEntity
from custom_components.eltako.const import DATA_ELTAKO, ELTAKO_CONFIG
from eltakobus import AddressExpression, F6_02_01
from eltakobus.message import EltakoWrappedRPS

from custom_components.eltako.config import config_helpers
from homeassistant import core

# mock update of Home Assistant
Entity.schedule_update_ha_state = mock.Mock(return_value=None)
# EltakoEntity.send_message = mock.Mock(return_value=None)

class TestEntityProperties(unittest.TestCase):


    def test_entity_properties(self):
        pl = Platform.BINARY_SENSOR
        gw = GatewayMock()
        address = AddressExpression.parse('FE-34-21-01')
        name = "Switch"

        ee = EltakoEntity(pl, gw, address, name, F6_02_01)

        self.assertEqual(ee.dev_name, config_helpers.get_device_name(name, address, gw.general_settings))

        self.assertEqual(len(ee.listen_to_addresses),1)
        self.assertEqual(ee.listen_to_addresses[0], b'\xfe4!\x01')

        self.assertEqual(ee.dev_name, 'Switch')
        self.assertEqual(ee.unique_id, 'eltako_fe_34_21_01')
        self.assertEqual(ee.entity_id, 'binary_sensor.eltako_fe_34_21_01')

        self.assertTrue( core.valid_domain(ee._attr_ha_platform) )
        self.assertTrue( core.valid_entity_id(ee.entity_id ) )
        self.assertTrue( core.validate_state(ee.state))

    def test_entity_id_of_a_gateway_level_entity_is_valid(self):
        """Gateway entities use 00-00-00-00 as device id and may have no description key, so the
        unique id ends with '_'. Home Assistant rejects that as entity id ('sets an invalid
        entity ID: select.eltako_gw_10_'), only the entity id is sanitized - the unique id is the
        identity in the entity registry and must not change."""
        gw = GatewayMock(dev_id=10)
        ee = EltakoEntity(Platform.SELECT, gw, AddressExpression.parse('00-00-00-00'), "Repeater_Mode")

        self.assertTrue(ee.unique_id.endswith('_'))
        self.assertTrue(core.valid_entity_id(ee.entity_id), ee.entity_id)
        self.assertEqual(ee.entity_id, 'select.eltako_gw_10')

    def test_entity_area_default(self):
        """When no area is provided, suggested_area in DeviceInfo is None."""
        gw = GatewayMock()
        address = AddressExpression.parse('FE-34-21-01')

        ee = EltakoEntity(Platform.BINARY_SENSOR, gw, address, "Switch", F6_02_01)

        self.assertIsNone(ee._attr_dev_area)
        self.assertIsNone(ee.device_info["suggested_area"])

    def test_entity_area_set(self):
        """When an area is provided, it is exposed via device_info.suggested_area."""
        gw = GatewayMock()
        address = AddressExpression.parse('FE-34-21-01')

        ee = EltakoEntity(Platform.BINARY_SENSOR, gw, address, "Switch", F6_02_01, dev_area="Living Room")

        self.assertEqual(ee._attr_dev_area, "Living Room")
        self.assertEqual(ee.device_info["suggested_area"], "Living Room")

    def test_configured_area_looks_up_the_external_device_identifier(self):
        """A bus device is registered under its external address, so the area lookup uses it too."""
        gw = GatewayMock(base_id=AddressExpression.parse('FF-AB-50-00'))
        ee = EltakoEntity(Platform.BINARY_SENSOR, gw,
                          AddressExpression.parse('00-00-00-1B'), 'Bus sensor', F6_02_01,
                          dev_area='Living Room')
        lookups, updates = [], []
        area = type('Area', (), {'id': 'area-1'})()
        device = type('Device', (), {'id': 'dev-1', 'area_id': None})()

        class AreaRegistry:
            def async_get_area_by_name(self, name):
                return area

        class DevRegistry:
            def async_update_device(self, device_id, *, area_id):
                updates.append((device_id, area_id))

        def lookup(registry, identifier, config_entry_id):
            lookups.append(identifier)
            return device

        with mock.patch.object(entity_module.ar, 'async_get', return_value=AreaRegistry()), \
             mock.patch.object(entity_module.dr, 'async_get', return_value=DevRegistry()), \
             mock.patch.object(entity_module, 'get_device_by_identifier', new=lookup):
            ee._assign_device_to_area('Living Room')

        self.assertEqual(lookups, [('eltako', 'FF-AB-50-1B')])
        self.assertEqual(updates, [('dev-1', 'area-1')])

    def test_local_device_identifier_uses_the_external_bus_address(self):
        """A local address is unique after the bus base id has been added."""
        gw = GatewayMock(base_id=AddressExpression.parse('FF-AB-50-00'))
        entity = EltakoEntity(Platform.BINARY_SENSOR, gw,
                              AddressExpression.parse('00-00-00-1B'), "Bus sensor", F6_02_01)

        self.assertEqual(entity.listen_to_addresses, [b'\xff\xab\x50\x1b'])
        self.assertEqual(entity.device_info["identifiers"], {("eltako", "FF-AB-50-1B")})

    def test_same_local_address_on_different_buses_is_not_merged(self):
        """Two buses may use the same local device address."""
        first = GatewayMock(dev_id=1, base_id=AddressExpression.parse('FF-AB-50-00'))
        second = GatewayMock(dev_id=2, base_id=AddressExpression.parse('FF-CD-20-00'))
        first_entity = EltakoEntity(Platform.BINARY_SENSOR, first,
                                    AddressExpression.parse('00-00-00-1B'), "Bus sensor", F6_02_01)
        second_entity = EltakoEntity(Platform.BINARY_SENSOR, second,
                                     AddressExpression.parse('00-00-00-1B'), "Bus sensor", F6_02_01)

        self.assertNotEqual(first_entity.device_info["identifiers"],
                            second_entity.device_info["identifiers"])

    def test_gateway_on_same_bus_uses_the_canonical_bus_base_id(self):
        """FGW/TCP transports must normalize local telegrams with the FAM14 base id."""
        fam = GatewayMock(dev_id=1, base_id=AddressExpression.parse('FF-AB-50-00'))
        transport = GatewayMock(dev_id=2, base_id=AddressExpression.parse('00-00-00-00'),
                                bus_gateway_id=1)
        transport.hass = fam.hass
        transport.hass.data.setdefault(DATA_ELTAKO, {})["gateway_1"] = fam
        entity = EltakoEntity(Platform.BINARY_SENSOR, transport,
                              AddressExpression.parse('00-00-00-1B'), "Bus sensor", F6_02_01)

        self.assertEqual(entity.device_info["identifiers"], {("eltako", "FF-AB-50-1B")})

    def test_all_transports_on_one_bus_use_the_same_base_id(self):
        fam = GatewayMock(dev_id=1, base_id=AddressExpression.parse('FF-AB-50-00'))
        first = GatewayMock(dev_id=2, base_id=AddressExpression.parse('00-00-00-00'),
                            bus_gateway_id=1)
        second = GatewayMock(dev_id=3, base_id=AddressExpression.parse('00-00-00-00'),
                             bus_gateway_id=1)
        for transport in (first, second):
            transport.hass = fam.hass
        fam.hass.data.setdefault(DATA_ELTAKO, {}).update({"gateway_1": fam,
                                                          "gateway_2": first,
                                                          "gateway_3": second})

        self.assertEqual(first.base_id, fam.base_id)
        self.assertEqual(second.base_id, fam.base_id)

    def test_local_and_external_receive_addresses_are_both_correlated(self):
        gw = GatewayMock(base_id=AddressExpression.parse('FF-AB-50-00'))
        entity = EltakoEntity(Platform.BINARY_SENSOR, gw,
                              AddressExpression.parse('00-00-00-1B'), "Bus sensor", F6_02_01)
        entity.value_changed = mock.Mock()

        entity._message_received_callback({
            'esp2_msg': EltakoWrappedRPS(address=b'\x00\x00\x00\x1b', status=0x30, data=b'\x70')
        })
        entity._message_received_callback({
            'esp2_msg': EltakoWrappedRPS(address=b'\xff\xab\x50\x1b', status=0x30, data=b'\x70')
        })

        self.assertEqual(entity.value_changed.call_count, 2)

    def test_secondary_gateway_can_resolve_persisted_bus_base_before_fam14_starts(self):
        """The configured bus base id is used when the canonical gateway is not loaded yet."""
        transport = GatewayMock(dev_id=2, base_id=AddressExpression.parse('00-00-00-00'),
                                bus_gateway_id=1)
        transport.hass.data.setdefault(DATA_ELTAKO, {})[ELTAKO_CONFIG] = {
            "gateway": [{"id": 1, "base_id": "FF-AB-50-00"}],
        }
        entity = EltakoEntity(Platform.BINARY_SENSOR, transport,
                              AddressExpression.parse('00-00-00-1B'), "Bus sensor", F6_02_01)

        self.assertEqual(entity.device_info["identifiers"], {("eltako", "FF-AB-50-1B")})

    def test_decentralized_device_does_not_get_a_bus_base_id(self):
        """An already external address remains unchanged and needs no bus mapping."""
        gw = GatewayMock(base_id=AddressExpression.parse('FF-AB-50-00'))
        entity = EltakoEntity(Platform.BINARY_SENSOR, gw,
                              AddressExpression.parse('05-1E-83-15'), "Radio sensor", F6_02_01)

        self.assertEqual(entity.device_info["identifiers"], {("eltako", "05-1E-83-15")})
