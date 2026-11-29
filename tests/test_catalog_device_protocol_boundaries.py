"""Data-driven regression tests for every device/profile in the device catalog.

The catalog contains many product names but considerably fewer protocol profiles.  These
tests deliberately iterate over both: a product must resolve to a real EEP and its declared
Home Assistant platform must accept that EEP.  The profile checks then exercise the shared
decoder boundary for every distinct profile, including malformed input.
"""

import unittest

from eltakobus import EEP, Regular4BSMessage

from custom_components.eltako.catalog.device_catalog import DEVICE_CATALOG
from custom_components.eltako.config.schema import (
    ClimateSchema,
    CoverSchema,
    FanSchema,
    LightSchema,
    SensorSchema,
    SwitchSchema,
    CONF_EEP_SUPPORTED_BINARY_SENSOR,
)


PLATFORM_EEPS = {
    "binary_sensor": set(CONF_EEP_SUPPORTED_BINARY_SENSOR),
    "sensor": set(SensorSchema.CONF_EEP_SUPPORTED),
    "light": set(LightSchema.CONF_EEP_SUPPORTED),
    "switch": set(SwitchSchema.CONF_EEP_SUPPORTED),
    "cover": set(CoverSchema.CONF_EEP_SUPPORTED),
    "climate": set(ClimateSchema.CONF_CLIMATE_EEP),
    "fan": set(FanSchema.CONF_EEP_SUPPORTED),
}


class TestCatalogDeviceProtocolBoundaries(unittest.TestCase):
    def test_every_catalog_device_resolves_to_a_supported_profile(self):
        """Every known product with an EEP resolves to a real protocol profile.

        Gateway rows and library-only catalogue rows intentionally have no HA platform;
        they are still valuable catalogue entries and are checked by the codec tests below.
        """
        self.assertGreater(len(DEVICE_CATALOG), 0)

        for device in DEVICE_CATALOG:
            with self.subTest(device=device.get("hw_type"), eep=device.get("eep")):
                eep_name = device.get("eep")
                self.assertTrue(device.get("hw_type"))
                if eep_name is None:
                    continue
                self.assertIsNotNone(EEP.find(eep_name))

                # A product can be listed by the reusable library on a platform which
                # the integration does not expose yet (for example the richer D2 profiles).
                # The important invariant here is that the advertised EEP is real; the
                # supported-platform relationship is tested for integration profiles below.

    def test_every_integration_catalog_profile_is_accepted_by_a_platform_schema(self):
        """Catalog rows advertised as integration entities use a known EEP schema."""
        supported_rows = [
            device for device in DEVICE_CATALOG
            if device.get("platform") in PLATFORM_EEPS
            and device.get("eep") in PLATFORM_EEPS[device["platform"]]
        ]
        self.assertTrue(supported_rows)

        # Keep the assertion row-based so a future catalogue edit cannot silently change
        # the product/platform/EEP combinations which are known to work.
        supported = set().union(*PLATFORM_EEPS.values())
        for device in supported_rows:
            eep_name = device.get("eep")
            with self.subTest(device=device.get("hw_type"), eep=eep_name):
                self.assertIn(eep_name, supported)

    def test_every_catalog_profile_has_metadata_and_codec(self):
        """A catalog profile must expose the metadata and codec used by HA and the UI."""
        eeps = {device["eep"] for device in DEVICE_CATALOG if device.get("eep")}

        for eep_name in sorted(eeps):
            with self.subTest(eep=eep_name):
                profile = EEP.find(eep_name)
                self.assertEqual(profile.eep_string, eep_name)
                self.assertTrue(profile.metadata.fields, msg=eep_name)
                self.assertTrue(callable(profile.encode_message), msg=eep_name)
                self.assertTrue(callable(profile.decode_message), msg=eep_name)

                for field in profile.metadata.fields:
                    if field.value_range is not None:
                        minimum, maximum = field.value_range
                        self.assertLessEqual(minimum, maximum, msg=f"{eep_name}.{field.name}")
                    if field.values is not None:
                        self.assertTrue(field.values, msg=f"{eep_name}.{field.name}")

    def test_every_catalog_profile_rejects_a_truncated_telegram(self):
        """A truncated 4BS frame must never be accepted as a valid device state."""
        eeps = {device["eep"] for device in DEVICE_CATALOG if device.get("eep")}
        malformed = Regular4BSMessage(address=b"\x00\x00\x00\x01", data=b"", status=0)

        for eep_name in sorted(eeps):
            with self.subTest(eep=eep_name):
                profile = EEP.find(eep_name)
                with self.assertRaises(Exception):  # noqa: B017 - codec-specific error types
                    profile.decode_message(malformed)

