"""Regression tests for upgrades from the v1.x gateway config-entry format."""

import attr
from unittest import IsolatedAsyncioTestCase, mock

from homeassistant.helpers.device_registry import DeviceIdentifierCollisionError

from custom_components.eltako.core import integration
from custom_components.eltako.config import config_helpers
from custom_components.eltako.core.gateway import AddressExpression
from custom_components.eltako.const import CONF_GATEWAY_DESCRIPTION


class LegacyEntry:
    def __init__(self, description: str, entry_id: str = 'entry-1'):
        self.entry_id = entry_id
        self.data = {CONF_GATEWAY_DESCRIPTION: description, 'serial_path': '/dev/ttyUSB0'}
        self.title = description
        self.unique_id = description


class ConfigEntries:
    def __init__(self):
        self.updated = None

    def async_update_entry(self, *, entry, data=None, title=None, unique_id=None):
        self.updated = (entry, data, title, unique_id)
        entry.data = dict(data or entry.data)
        if title is not None:
            entry.title = title
        if unique_id is not None:
            entry.unique_id = unique_id


class Hass:
    def __init__(self):
        self.config_entries = ConfigEntries()


class EntityRegistry:
    def __init__(self, entities=None):
        self.entities = {entity.entity_id: entity for entity in (entities or [])}

    def async_update_entity(self, entity_id, *, new_unique_id):
        self.entities[entity_id].unique_id = new_unique_id

    def async_remove(self, entity_id):
        self.entities.pop(entity_id, None)


class DeviceRegistry:
    def __init__(self, devices=None):
        self.devices = {device.id: device for device in (devices or [])}

    def async_update_device(self, device_id, *, new_identifiers):
        # like Home Assistant: an identifier may belong to one device only
        for other in self.devices.values():
            if other.id != device_id and other.identifiers & new_identifiers:
                raise DeviceIdentifierCollisionError(new_identifiers, other)
        self.devices[device_id].identifiers = new_identifiers


class RegistryEntity:
    platform = 'eltako'

    def __init__(self, unique_id, entity_id='switch.smart_plug'):
        self.entity_id = entity_id
        self.unique_id = unique_id


class RegistryDevice:
    def __init__(self, device_id='device-1', identifier='00-00-00-01', entry_id='entry-1'):
        self.id = device_id
        self.identifiers = {('eltako', identifier)}
        self.config_entries = {entry_id}


class TestConfigEntryMigration(IsolatedAsyncioTestCase):
    async def test_v1_gateway_description_is_migrated_without_losing_connection_data(self):
        entry = LegacyEntry('FAM14 - fam14 (Id: 1, BaseId: FF-AA-80-00)')
        hass = Hass()
        entities = EntityRegistry([
            RegistryEntity('eltako_gw1_00_00_00_01_temperature'),
            RegistryEntity('eltako_gw1_05_1c_0d_4f', 'sensor.smart_plug_power'),
        ])
        devices = DeviceRegistry([RegistryDevice()])

        with mock.patch.object(integration.er, 'async_get', return_value=entities), \
             mock.patch.object(integration.dr, 'async_get', return_value=devices):
            self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(entry.data[CONF_GATEWAY_DESCRIPTION], 'FAM14 - fam14 (Id: 1)')
        self.assertEqual(entry.data['serial_path'], '/dev/ttyUSB0')
        self.assertEqual(entry.title, 'FAM14 - fam14 (Id: 1)')
        self.assertEqual(entry.unique_id, 'FAM14 - fam14 (Id: 1)')
        self.assertEqual(
            entities.entities['switch.smart_plug'].unique_id,
            config_helpers.get_device_id(1, AddressExpression.parse('00-00-00-01'), 'temperature'))
        # A wireless v1 entity had the gateway id even though v2 treats radio as
        # one shared bus. Its entity_id remains unchanged while only unique_id moves.
        wireless = entities.entities['sensor.smart_plug_power']
        self.assertEqual(wireless.unique_id, 'eltako_05_1c_0d_4f')
        self.assertEqual(devices.devices['device-1'].identifiers,
                         {('eltako', 'FF-AA-80-01')})

    async def test_v1_wireless_entity_uses_the_same_id_as_runtime_v2(self):
        entry = LegacyEntry('FAM14 - fam14 (Id: 1, BaseId: FF-AA-80-00)')
        hass = Hass()
        entities = EntityRegistry([
            RegistryEntity('eltako_gw1_01_a6_fe_78_temperature', 'sensor.wireless')])

        with mock.patch.object(integration.er, 'async_get', return_value=entities), \
             mock.patch.object(integration.dr, 'async_get', return_value=DeviceRegistry()):
            self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(
            entities.entities['sensor.wireless'].unique_id,
            config_helpers.get_device_id(1, AddressExpression.parse('01-A6-FE-78'), 'temperature'))

    async def test_v1_gateway_reconnect_button_key_is_normalized(self):
        entry = LegacyEntry('FAM14 - fam14 (Id: 1, BaseId: FF-AA-80-00)')
        hass = Hass()
        entities = EntityRegistry([
            RegistryEntity(
                'eltako_gw1_ff_aa_80_00_gateway_1serial_reconnection',
                'button.reconnect')])

        with mock.patch.object(integration.er, 'async_get', return_value=entities), \
             mock.patch.object(integration.dr, 'async_get', return_value=DeviceRegistry()):
            self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(
            entities.entities['button.reconnect'].unique_id,
            config_helpers.get_device_id(
                1, AddressExpression.parse('FF-AA-80-00'), 'gateway_1_serial_reconnection'))

    async def test_previous_v2_external_bus_id_is_repaired_without_duplicate(self):
        # This is the upgrade path from the first v2 migration: the old entity
        # already has an external-address ID and a new local-address entity was
        # created beside it during the failed update.
        entry = LegacyEntry('FAM14 - fam14 (Id: 1)')
        hass = Hass()
        hass.config = object()
        entities = EntityRegistry([
            RegistryEntity('eltako_gw_1_ff_de_4f_85', 'light.original'),
            RegistryEntity('eltako_gw_1_00_00_00_05', 'light.duplicate'),
        ])

        with mock.patch.object(
            integration.config_helpers,
            'async_find_gateway_config_by_id',
            new=mock.AsyncMock(return_value={'base_id': 'FF-DE-4F-80'})), \
             mock.patch.object(integration.er, 'async_get', return_value=entities), \
             mock.patch.object(integration.dr, 'async_get', return_value=DeviceRegistry()):
            self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(set(entities.entities), {'light.original'})
        self.assertEqual(
            entities.entities['light.original'].unique_id,
            config_helpers.get_device_id(
                1, AddressExpression.parse('00-00-00-05')))

    async def test_current_gateway_description_is_left_unchanged(self):
        entry = LegacyEntry('FAM14 - fam14 (Id: 1)')
        hass = Hass()

        with mock.patch.object(integration.er, 'async_get', return_value=EntityRegistry()), \
             mock.patch.object(integration.dr, 'async_get', return_value=DeviceRegistry()):
            self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(entry.data[CONF_GATEWAY_DESCRIPTION], 'FAM14 - fam14 (Id: 1)')
        self.assertIsNone(hass.config_entries.updated)


class FrozenEntityRegistry:
    """Like HA's registry: entries are frozen attrs instances, updates return a new one."""

    def __init__(self, entries):
        self.entities = {entry.entity_id: entry for entry in entries}

    def async_update_entity(self, entity_id, *, new_unique_id):
        if any(e.unique_id == new_unique_id for e in self.entities.values()):
            raise ValueError("Unique id already in use")
        updated = attr.evolve(self.entities[entity_id], unique_id=new_unique_id)
        self.entities[entity_id] = updated
        return updated

    def async_remove(self, entity_id):
        self.entities.pop(entity_id, None)


@attr.s(frozen=True, slots=True)
class FrozenRegistryEntry:
    entity_id = attr.ib()
    unique_id = attr.ib()
    platform = attr.ib(default='eltako')


class TestMigrationWithFrozenRegistryEntries(IsolatedAsyncioTestCase):
    """HA 2026.12: RegistryEntry is frozen; the migration must not assign to it."""

    async def test_frozen_entries_are_migrated(self):
        entry = LegacyEntry('FGW14-USB - fgw14usb (Id: 1, BaseId: FF-9A-18-00)')
        entities = FrozenEntityRegistry([
            FrozenRegistryEntry('cover.eltako_gw1_00_00_00_1a', 'eltako_gw1_00_00_00_1a'),
            FrozenRegistryEntry('binary_sensor.eltako_gw1_01_a6_fe_78', 'eltako_gw1_01_a6_fe_78'),
        ])
        with mock.patch.object(integration.er, 'async_get', return_value=entities), \
             mock.patch.object(integration.dr, 'async_get', return_value=DeviceRegistry()):
            self.assertTrue(await integration.async_migrate_entry(Hass(), entry))

        self.assertEqual(entities.entities['cover.eltako_gw1_00_00_00_1a'].unique_id,
                         'eltako_gw_1_00_00_00_1a')
        self.assertEqual(entities.entities['binary_sensor.eltako_gw1_01_a6_fe_78'].unique_id,
                         'eltako_01_a6_fe_78')


class TestGatewayEntitiesMatchRuntimeIds(IsolatedAsyncioTestCase):
    """v1 registered all gateway entities under the base ID; v2 gateway sensors use 00-00-00-00."""

    BASE = 'FF-9A-18-00'

    def _migrate(self, unique_id, domain, base_id=BASE):
        return integration._v2_unique_id_from_v1(
            unique_id, 'eltako_gw1_', 1,
            AddressExpression.parse(base_id) if base_id else None, domain=domain)

    def test_gateway_sensors_use_the_runtime_address(self):
        zero = AddressExpression.parse('00-00-00-00')
        for v1_key, runtime_key in [('last_message_received', 'Last Message Received'),
                                    ('received_messages_per_session', 'Received Messages per Session'),
                                    ('serial_path', 'Serial Path'),
                                    ('message_delay', 'Message Delay'),
                                    ('id', 'Id')]:
            with self.subTest(key=v1_key):
                self.assertEqual(
                    self._migrate(f'eltako_gw1_ff_9a_18_00_{v1_key}', 'sensor'),
                    config_helpers.get_device_id(1, zero, runtime_key))

    def test_gateway_connection_state_and_buttons_keep_the_base_id(self):
        base = AddressExpression.parse(self.BASE)
        self.assertEqual(
            self._migrate('eltako_gw1_ff_9a_18_00_gateway_connection_state', 'binary_sensor'),
            config_helpers.get_device_id(1, base, 'Gateway_Connection_State'))
        self.assertEqual(
            self._migrate('eltako_gw1_ff_9a_18_00_gateway_1serial_reconnection', 'button'),
            config_helpers.get_device_id(1, base, 'gateway_1_serial_reconnection'))

    def test_sensor_of_a_device_is_not_treated_as_gateway_sensor(self):
        self.assertEqual(self._migrate('eltako_gw1_00_00_00_01_temperature', 'sensor'),
                         'eltako_gw_1_00_00_00_01_temperature')

    def test_gateway_sensor_ids_written_by_2_2_5_to_2_2_10_are_repaired(self):
        self.assertEqual(self._migrate('eltako_ff_9a_18_00_last_message_received', 'sensor'),
                         'eltako_gw_1_last_message_received')
        # without a base ID the old ID cannot be recognised and is left alone
        self.assertIsNone(self._migrate('eltako_ff_9a_18_00_last_message_received', 'sensor',
                                        base_id=None))


class TestDeviceMigrationWithTwoGateways(IsolatedAsyncioTestCase):
    """Issue #240: FGW14-USB (Id 1) and FAM14 (Id 0) on the same RS485 bus.

    The device loop must expand local addresses only for devices of the migrated entry, and
    an identifier that already exists must not abort the migration.
    """

    FGW14 = 'FGW14-USB - fgw14usb (Id: 1, BaseId: FF-AA-61-80)'

    async def _migrate(self, devices, entry):
        with mock.patch.object(integration.er, 'async_get', return_value=EntityRegistry()), \
             mock.patch.object(integration.dr, 'async_get', return_value=devices):
            return await integration.async_migrate_entry(Hass(), entry)

    async def test_devices_of_another_gateway_are_not_expanded(self):
        devices = DeviceRegistry([
            RegistryDevice('fgw14-device', '00-00-00-05', 'fgw14-entry'),
            RegistryDevice('fam14-device', '00-00-00-05', 'fam14-entry'),
        ])

        self.assertTrue(await self._migrate(devices, LegacyEntry(self.FGW14, 'fgw14-entry')))

        self.assertEqual(devices.devices['fgw14-device'].identifiers,
                         {('eltako', 'FF-AA-61-85')})
        self.assertEqual(devices.devices['fam14-device'].identifiers,
                         {('eltako', '00-00-00-05')})

    async def test_identifier_collision_is_skipped_and_migration_continues(self):
        devices = DeviceRegistry([
            # created by the v2 runtime during an earlier, failed upgrade
            RegistryDevice('runtime-device', 'FF-AA-61-83', 'fgw14-entry'),
            RegistryDevice('legacy-device', '00-00-00-03', 'fgw14-entry'),
            RegistryDevice('other-device', '00-00-00-04', 'fgw14-entry'),
        ])

        with self.assertLogs(integration.LOGGER, 'WARNING') as logs:
            self.assertTrue(await self._migrate(devices, LegacyEntry(self.FGW14, 'fgw14-entry')))

        self.assertEqual(devices.devices['legacy-device'].identifiers,
                         {('eltako', '00-00-00-03')})
        self.assertEqual(devices.devices['other-device'].identifiers,
                         {('eltako', 'FF-AA-61-84')})
        self.assertIn('legacy-device', '\n'.join(logs.output))
