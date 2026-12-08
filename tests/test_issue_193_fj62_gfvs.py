"""Regression tests for FJ62/FJ62NP GFVS teach-in (issue #193)."""

import asyncio
import unittest
from xml.etree import ElementTree

import voluptuous as vol
from eltakobus import AddressExpression, EEP, Regular4BSMessage
from homeassistant.const import CONF_ID, Platform

from custom_components.eltako.button import TeachInButton
from custom_components.eltako.catalog.device_catalog import describe_hw_type, get_device_templates
from custom_components.eltako.config.schema import CoverSchema
from custom_components.eltako.config.config_import import _pct14_bus_device
from custom_components.eltako.const import CONF_EEP, CONF_GFVS_EEP, CONF_SENDER
from tests.mocks import GatewayMock


class TestIssue193Fj62Gfvs(unittest.TestCase):
    """The normal H5 command profile and the GFVS A5 teach-in profile are distinct."""

    DEVICE_ID = AddressExpression.parse("FF-AA-80-05")
    SENDER_ID = AddressExpression.parse("FF-C7-3A-C1")

    def _config(self, **extra):
        config = {
            CONF_ID: "FF-AA-80-05",
            CONF_EEP: "G5-3F-7F",
            CONF_SENDER: {CONF_ID: "FF-C7-3A-C1", CONF_EEP: "H5-3F-7F"},
        }
        config.update(extra)
        return config

    def test_library_catalog_exposes_the_separate_gfvs_profile(self):
        device = describe_hw_type("FJ62NP-230V")
        self.assertEqual(device["eep"], "G5-3F-7F")
        self.assertEqual(device["sender_eep"], "H5-3F-7F")
        self.assertEqual(device["gfvs_eep"], "A5-3F-7F")

        template = next(t for t in get_device_templates("cover")
                        if t["hw_type"] == "FJ62NP-230V")
        self.assertEqual(template["gfvs_eep"], "A5-3F-7F")

    def test_cover_schema_accepts_gfvs_profile_but_keeps_it_optional(self):
        validated = CoverSchema.ENTITY_SCHEMA(self._config(gfvs_eep="A5-3F-7F"))
        self.assertEqual(validated[CONF_GFVS_EEP], "A5-3F-7F")
        self.assertNotIn(CONF_GFVS_EEP, CoverSchema.ENTITY_SCHEMA(self._config()))

        with self.assertRaises(vol.Invalid):
            CoverSchema.ENTITY_SCHEMA(self._config(gfvs_eep="H5-3F-7F"))

    def test_teach_in_button_uses_a5_gfvs_profile(self):
        button = TeachInButton(
            Platform.BUTTON,
            GatewayMock(),
            self.DEVICE_ID,
            "FJ62NP",
            EEP.find("G5-3F-7F"),
            self.SENDER_ID,
            EEP.find("H5-3F-7F"),
            EEP.find("A5-3F-7F"),
        )
        sent = []
        button.send_message = sent.append

        asyncio.run(button.async_press())

        self.assertEqual(len(sent), 1)
        self.assertIsInstance(sent[0], Regular4BSMessage)
        self.assertEqual(sent[0].address, self.SENDER_ID[0])
        self.assertEqual(sent[0].data, bytes.fromhex("FFF80D80"))
        self.assertEqual(sent[0].status, 0x80)

    def test_pct14_import_preserves_the_gfvs_profile(self):
        platform, imported = _pct14_bus_device(
            ElementTree.fromstring("<device><description>anonymous cover</description></device>"),
            "FJ62NP-230V", describe_hw_type("FJ62NP-230V"), 0x21, 0, 1
        )
        self.assertEqual(platform, "cover")
        self.assertEqual(imported[CONF_GFVS_EEP], "A5-3F-7F")

    def test_legacy_cover_without_gfvs_profile_still_uses_h5(self):
        """Existing configurations must retain their former teach-in behavior."""
        button = TeachInButton(
            Platform.BUTTON,
            GatewayMock(),
            self.DEVICE_ID,
            "Legacy cover",
            EEP.find("G5-3F-7F"),
            self.SENDER_ID,
            EEP.find("H5-3F-7F"),
        )
        sent = []
        button.send_message = sent.append

        asyncio.run(button.async_press())

        self.assertEqual(sent[0].data, bytes.fromhex("FFF80D80"))
        self.assertEqual(sent[0].org, 0x07)
