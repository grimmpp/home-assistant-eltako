"""Issue #240: device registry migration with two gateways on the same RS485 bus.

An FGW14-USB (Id 1) and a FAM14 (Id 0) both have devices with local addresses
(00-00-00-xx). Migrating the FGW14 entry must expand only its own devices with its base ID,
and an identifier that already exists must not abort the migration.
"""

from unittest import IsolatedAsyncioTestCase, mock

from homeassistant.helpers.device_registry import DeviceIdentifierCollisionError

from custom_components.eltako.const import CONF_GATEWAY_DESCRIPTION
from custom_components.eltako.core import integration

FGW14 = 'FGW14-USB - fgw14usb (Id: 1, BaseId: FF-AA-61-80)'


class Entry:
    def __init__(self, description, entry_id):
        self.entry_id = entry_id
        self.data = {CONF_GATEWAY_DESCRIPTION: description}
        self.title = description
        self.unique_id = description


class ConfigEntries:
    def async_update_entry(self, *, entry, data=None, title=None, unique_id=None):
        entry.data = dict(data or entry.data)


class Hass:
    def __init__(self):
        self.config_entries = ConfigEntries()


class EntityRegistry:
    entities = {}


class Device:
    def __init__(self, device_id, identifier, entry_id, name=None):
        self.id = device_id
        self.identifiers = {('eltako', identifier)}
        self.config_entries = {entry_id}
        self.name = name


class DeviceRegistry:
    """Like Home Assistant: an identifier may belong to one device only."""

    def __init__(self, devices):
        self.devices = {device.id: device for device in devices}

    def async_update_device(self, device_id, *, new_identifiers):
        for other in self.devices.values():
            if other.id != device_id and other.identifiers & new_identifiers:
                raise DeviceIdentifierCollisionError(new_identifiers, other)
        self.devices[device_id].identifiers = new_identifiers


class TestDeviceMigrationWithTwoGateways(IsolatedAsyncioTestCase):

    async def _migrate(self, devices):
        with mock.patch.object(integration.er, 'async_get', return_value=EntityRegistry()), \
             mock.patch.object(integration.dr, 'async_get', return_value=devices):
            return await integration.async_migrate_entry(Hass(), Entry(FGW14, 'fgw14-entry'))

    async def test_devices_of_another_gateway_are_not_expanded(self):
        devices = DeviceRegistry([
            Device('fgw14-device', '00-00-00-05', 'fgw14-entry'),
            Device('fam14-device', '00-00-00-05', 'fam14-entry'),
        ])

        self.assertTrue(await self._migrate(devices))

        self.assertEqual(devices.devices['fgw14-device'].identifiers, {('eltako', 'FF-AA-61-85')})
        self.assertEqual(devices.devices['fam14-device'].identifiers, {('eltako', '00-00-00-05')})

    async def test_identifier_collision_is_skipped_and_migration_continues(self):
        """The colliding device keeps its old identifier and is left for the user to delete;
        the warning says which device it is and what to do."""
        devices = DeviceRegistry([
            # created by the v2 runtime during an earlier, failed upgrade
            Device('runtime-device', 'FF-AA-61-83', 'fgw14-entry'),
            Device('legacy-device', '00-00-00-03', 'fgw14-entry', name='Kitchen light'),
            Device('other-device', '00-00-00-04', 'fgw14-entry'),
        ])

        with self.assertLogs(integration.LOGGER, 'WARNING') as logs:
            self.assertTrue(await self._migrate(devices))

        self.assertEqual(devices.devices['legacy-device'].identifiers, {('eltako', '00-00-00-03')})
        self.assertEqual(devices.devices['runtime-device'].identifiers, {('eltako', 'FF-AA-61-83')})
        self.assertEqual(devices.devices['other-device'].identifiers, {('eltako', 'FF-AA-61-84')})
        warning = '\n'.join(logs.output)
        for expected in ('legacy-device', 'Kitchen light', 'FF-AA-61-83', 'device page'):
            self.assertIn(expected, warning)
