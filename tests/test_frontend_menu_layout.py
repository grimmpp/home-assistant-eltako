"""Regression checks for the grouped expert navigation layout."""
import os
import unittest


STYLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "custom_components", "eltako", "frontend", "lib", "styles.js")


class TestGroupedNavigationLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(STYLES, encoding="utf-8") as handle:
            cls.source = handle.read()

    def test_top_menu_is_a_flat_wrapping_button_row(self):
        self.assertIn('.shell[data-menu-mode="expert"] nav { display: flex; flex-direction: row;', self.source)
        self.assertIn('flex-wrap: wrap;', self.source)
        self.assertIn('.shell[data-menu-mode="expert"] nav .nav-group { display: contents; }', self.source)

    def test_view_switch_has_a_slot_in_the_system_row(self):
        self.assertIn('.shell[data-menu-mode="expert"] nav .nav-view-global { margin-left: auto;', self.source)

    def test_logo_is_pinned_to_the_top_of_the_topbar(self):
        self.assertIn(".topbar .brand-logo {", self.source)
        self.assertIn("top: 12px; transform: none;", self.source)

    def test_side_menu_still_has_the_220px_layout_contract(self):
        self.assertIn('.shell[data-menu-position="side"] { display: grid;', self.source)
        self.assertIn("grid-template-columns: 220px minmax(0, 1fr)", self.source)

    def test_mobile_menu_flattens_groups_into_one_scrollable_bar(self):
        self.assertIn("nav .nav-group { display: contents; }", self.source)


if __name__ == "__main__":
    unittest.main()
