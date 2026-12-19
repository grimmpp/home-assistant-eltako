"""Regression tests for upgrades from the v1.x gateway config-entry format."""

from unittest import IsolatedAsyncioTestCase, mock

from attr.exceptions import FrozenInstanceError

from custom_components.eltako.core import integration
from custom_components.eltako.config import config_helpers
from custom_components.eltako.core.gateway import AddressExpression
from custom_components.eltako.const import CONF_GATEWAY_DESCRIPTION


class LegacyEntry:
    def __init__(self, description: str):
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
        self.devices[device_id].identifiers = new_identifiers


class RegistryEntity:
    platform = 'eltako'

    def __init__(self, unique_id, entity_id='switch.smart_plug'):
        self.entity_id = entity_id
        self.unique_id = unique_id


class FrozenRegistryEntity:
    platform = 'eltako'

    def __init__(self, unique_id, entity_id='switch.smart_plug'):
        self.entity_id = entity_id
        self._unique_id = unique_id

    @property
    def unique_id(self):
        return self._unique_id

    @unique_id.setter
    def unique_id(self, _value):
        raise FrozenInstanceError()


class RegistryDevice:
    def __init__(self):
        self.id = 'device-1'
        self.identifiers = {('eltako', '00-00-00-01')}


class TestConfigEntryMigration(IsolatedAsyncioTestCase):
    async def test_migration_uses_registry_return_value_for_immutable_entries(self):
        """Current HA RegistryEntry objects are immutable after an update."""
        old_entity = FrozenRegistryEntity(
            'eltako_gw1_00_00_00_01_temperature', 'sensor.immutable')

        class ImmutableEntityRegistry(EntityRegistry):
            def async_update_entity(self, entity_id, *, new_unique_id):
                replacement = RegistryEntity(new_unique_id, entity_id)
                self.entities[entity_id] = replacement
                return replacement

        entities = ImmutableEntityRegistry([old_entity])
        hass = Hass()

        with mock.patch.object(integration.er, 'async_get', return_value=entities), \
             mock.patch.object(integration.dr, 'async_get', return_value=DeviceRegistry()):
            integration._migrate_legacy_registry_ids(
                hass, 1, AddressExpression.parse('FF-AA-80-00'))

        self.assertEqual(
            entities.entities['sensor.immutable'].unique_id,
            config_helpers.get_device_id(
                1, AddressExpression.parse('00-00-00-01'), 'temperature'))

    async def test_migration_ignores_device_identifier_collision(self):
        """A pre-existing multi-gateway device must not abort config migration."""
        class CollidingDeviceRegistry(DeviceRegistry):
            def async_update_device(self, device_id, *, new_identifiers):
                raise integration.dr.DeviceIdentifierCollisionError(set(), None)

        hass = Hass()
        with mock.patch.object(integration.er, 'async_get', return_value=EntityRegistry()), \
             mock.patch.object(
                 integration.dr, 'async_get',
                 return_value=CollidingDeviceRegistry([RegistryDevice()])):
            integration._migrate_legacy_registry_ids(
                hass, 1, AddressExpression.parse('FF-AA-80-00'))

    async def test_zero_prefix_base_id_does_not_expand_external_device_ids_twice(self):
        """A base ID starting with 00-00 must migrate v1 local IDs once and leave v2 external IDs alone."""
        base = AddressExpression.parse('00-00-B0-00')
        old_device = RegistryDevice()
        old_device.identifiers = {('eltako', '00-00-00-28')}
        external_device = RegistryDevice()
        external_device.id = 'device-2'
        external_device.identifiers = {('eltako', '00-00-B0-1A')}
        devices = DeviceRegistry([old_device, external_device])
        hass = Hass()

        with mock.patch.object(integration.er, 'async_get', return_value=EntityRegistry()), \
             mock.patch.object(integration.dr, 'async_get', return_value=devices):
            integration._migrate_legacy_registry_ids(hass, 1, base)
            integration._migrate_legacy_registry_ids(hass, 1, base)

        self.assertEqual(devices.devices['device-1'].identifiers, {('eltako', '00-00-B0-28')})
        self.assertEqual(devices.devices['device-2'].identifiers, {('eltako', '00-00-B0-1A')})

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

    async def test_historical_gateway_sensor_ids_are_migrated_to_zero_address(self):
        """Repair the IDs written by the early v2 migration without changing entity IDs."""
        base = AddressExpression.parse('FF-AA-80-00')
        zero = AddressExpression.parse('00-00-00-00')
        sensor_keys = (
            'id', 'base_id', 'address', 'serial_path', 'message_delay',
            'usb_protocol', 'auto_connect_enabled', 'last_message_received',
            'received_messages_per_session',
        )
        for key in sensor_keys:
            with self.subTest(key=key):
                self.assertEqual(
                    integration._v2_unique_id_from_v1(
                        f'eltako_ff_aa_80_00_{key}', 'eltako_gw1_', 1, base,
                        domain='sensor'),
                    config_helpers.get_device_id(1, zero, key))

    async def test_sensor_with_gateway_base_address_is_not_migrated_by_suffix_only(self):
        """A configured device may use the same address; unknown suffixes stay unchanged."""
        base = AddressExpression.parse('FF-AA-80-00')
        self.assertEqual(
            integration._v2_unique_id_from_v1(
                'eltako_gw1_ff_aa_80_00_temperature', 'eltako_gw1_', 1, base,
                domain='sensor'),
            config_helpers.get_device_id(1, base, 'temperature'))

    async def test_gateway_sensor_migration_is_idempotent(self):
        """A second migration pass must leave the current runtime ID unchanged."""
        current = config_helpers.get_device_id(
            1, AddressExpression.parse('00-00-00-00'), 'last_message_received')
        self.assertIsNone(
            integration._v2_unique_id_from_v1(
                current, 'eltako_gw1_', 1, AddressExpression.parse('FF-AA-80-00'),
                domain='sensor'))
