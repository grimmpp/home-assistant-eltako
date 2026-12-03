"""Regression tests for upgrades from the v1.x gateway config-entry format."""

from unittest import IsolatedAsyncioTestCase

from custom_components.eltako.core import integration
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


class TestConfigEntryMigration(IsolatedAsyncioTestCase):
    async def test_v1_gateway_description_is_migrated_without_losing_connection_data(self):
        entry = LegacyEntry('FAM14 - fam14 (Id: 1, BaseId: FF-AA-80-00)')
        hass = Hass()

        self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(entry.data[CONF_GATEWAY_DESCRIPTION], 'FAM14 - fam14 (Id: 1)')
        self.assertEqual(entry.data['serial_path'], '/dev/ttyUSB0')
        self.assertEqual(entry.title, 'FAM14 - fam14 (Id: 1)')
        self.assertEqual(entry.unique_id, 'FAM14 - fam14 (Id: 1)')

    async def test_current_gateway_description_is_left_unchanged(self):
        entry = LegacyEntry('FAM14 - fam14 (Id: 1)')
        hass = Hass()

        self.assertTrue(await integration.async_migrate_entry(hass, entry))

        self.assertEqual(entry.data[CONF_GATEWAY_DESCRIPTION], 'FAM14 - fam14 (Id: 1)')
        self.assertIsNone(hass.config_entries.updated)
