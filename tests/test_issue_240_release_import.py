"""Regression test for the v2.2.10 release import failure (issue #240)."""

import importlib
import unittest


class TestIssue240ReleaseImport(unittest.TestCase):
    """The schema module must import successfully in a clean HA installation."""

    def test_schema_imports_and_validates_gfvs_cover_profile(self):
        schema = importlib.import_module("custom_components.eltako.config.schema")

        validated = schema.CoverSchema.ENTITY_SCHEMA({
            "id": "FF-AA-80-01",
            "eep": "G5-3F-7F",
            "sender": {"id": "FF-AA-80-02", "eep": "H5-3F-7F"},
            "gfvs_eep": "A5-3F-7F",
        })

        self.assertEqual(validated["gfvs_eep"], "A5-3F-7F")
