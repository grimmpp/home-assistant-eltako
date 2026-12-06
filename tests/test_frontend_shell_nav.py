"""Shell of the web UI redesign, PR 1 (docs/ui-redesign/requirements/spec.md §2).

* expert navigation in the groups Operate / Diagnose / Tools / System (§2.3),
* menu position top | side from `ui_menu_position`, overridable per browser (§2.4),
* Esc closes the topmost popup like its × (§2.5),
* ctx.openAdd as the one Add entry of every page (§2.6) - until the Add dialog exists it opens
  exactly the form and prefill of v2.2.4.

The pure helpers are unit tested with `node --test` (frontend/tests/*.test.mjs); this file runs
them inside the Python suite and checks the wiring in the sources. Skipped without node.
"""
import glob
import os
import re
import shutil
import subprocess
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(REPO, 'custom_components', 'eltako', 'frontend')
NODE = shutil.which('node')


def read(*parts):
    with open(os.path.join(FRONTEND, *parts), encoding='utf-8') as handle:
        return handle.read()


@unittest.skipIf(NODE is None, 'node is not installed')
class TestNodeUnitTests(unittest.TestCase):
    def test_frontend_node_tests_pass(self):
        files = sorted(glob.glob(os.path.join(FRONTEND, 'tests', '*.test.mjs')))
        self.assertTrue(files, msg='no node tests found')
        result = subprocess.run([NODE, '--test', *files], capture_output=True, text=True, timeout=120)
        self.assertEqual(0, result.returncode, msg=result.stdout + result.stderr)


class TestShellWiring(unittest.TestCase):
    def setUp(self):
        self.panel = read('eltako-panel.js')

    def test_the_groups_come_from_the_shared_helper(self):
        self.assertIn('from "./lib/shell.js"', self.panel)
        self.assertIn('navGroupsFor(pages)', self.panel)
        self.assertNotIn('const NAV_GROUPS', self.panel, msg='one definition only: lib/shell.js')

    def test_storage_keys_stay_and_the_new_one_is_prefixed(self):
        self.assertIn('"eltako-panel-mode"', self.panel)
        self.assertIn('"eltako-menu-position"', self.panel)

    def test_menu_position_is_applied_on_every_render(self):
        render = self.panel.split('  _render() {', 1)[1].split('\n  }\n', 1)[0]
        self.assertIn('dataset.menuPosition = this._menuPosition()', render)

    def test_header_keeps_every_v224_element(self):
        for part in ('menu-button-slot', 'mdi:access-point-network', 'ELTAKO EnOcean Tool',
                     'app-version', 'class="brand-logo"', 'eltako-watermark.svg'):
            self.assertIn(part, self.panel, msg=part)

    def test_escape_closes_the_topmost_popup_through_its_close_button(self):
        self.assertIn('window.addEventListener("keydown", this._onKeyDownBound)', self.panel)
        self.assertIn('window.removeEventListener("keydown", this._onKeyDownBound)', self.panel)
        handler = self.panel.split('  _onKeyDown(event) {', 1)[1].split('\n  }\n', 1)[0]
        self.assertIn('"Escape"', handler)
        self.assertIn('aside.modal-overlay', handler)
        self.assertIn("aria-label='Close'", handler)

    def test_ctx_offers_open_add(self):
        self.assertIn('openAdd: (options = {}) => this._openAdd(options)', self.panel)


class TestEveryAddEntryUsesOpenAdd(unittest.TestCase):
    """Spec §2.6: home, devices, statistics and telegrams call ctx.openAdd with their prefill."""

    def test_no_page_hands_over_by_itself_anymore(self):
        for name in ('statistics.js', 'telegrams.js', 'home.js'):
            source = read('pages', name)
            self.assertNotRegex(source, r'pendingNewDevice\s*=', msg=name)
            self.assertIn('ctx.openAdd(', source, msg=name)

    def test_the_pages_with_an_add_form_open_it_in_place(self):
        for name in ('home.js', 'devices_config.js'):
            self.assertRegex(read('pages', name), r'\n  openAdd\(ctx, options\) \{', msg=name)

    def test_devices_toolbar_and_bus_rows_go_through_open_add(self):
        devices = read('pages', 'devices_config.js')
        self.assertIn('getElementById("add-device").addEventListener("click", () => ctx.openAdd({}))', devices)
        bus = devices.split('button[data-add-bus]', 1)[1].split('});\n    });', 1)[0]
        self.assertIn('ctx.openAdd(', bus)
        self.assertIn('platform: platform || "light"', bus, msg='v2.2.4 default platform of a bus row')

    def test_the_device_page_still_consumes_the_hand_over(self):
        """Pages without an add form hand the prefill over exactly as in v2.2.4."""
        self.assertIn('ctx.state.pendingNewDevice && !ctx.state.editor', read('pages', 'devices_config.js'))
        self.assertIn('this.state.pendingNewDevice = {', read('eltako-panel.js'))


class TestStyles(unittest.TestCase):
    def setUp(self):
        self.styles = read('lib', 'styles.js')

    def test_side_rail_is_220px_and_collapses_below_700px(self):
        """Every side rule sits in the min-width query: below it the top bar is used as is."""
        block = self.styles.split('@media (min-width: 701px) {', 1)[1].split('\n  }\n', 1)[0]
        self.assertIn('grid-template-columns: 220px', block)
        outside = self.styles.replace(block, '')
        self.assertNotIn('data-menu-position="side"', outside)

    def test_group_labels_are_shown_in_both_layouts(self):
        top = re.search(r'\n  nav \.nav-group-label \{([^}]*)\}', self.styles).group(1)
        self.assertNotIn('display: none', top)
        self.assertIn('text-transform: uppercase', top)

    def test_the_logo_is_never_hidden_on_a_wide_screen(self):
        self.assertNotRegex(self.styles, r'header\.app-head \.brand-logo \{[^}]*display: none')
        self.assertNotRegex(self.styles, r'\.shell\[data-menu-position="side"\] \.topbar \.brand-logo \{[^}]*display: none')


class TestHelpCatalogIgnoresTheRequirementsPackage(unittest.TestCase):
    def test_ui_redesign_docs_are_not_offered_as_user_documentation(self):
        from custom_components.eltako.catalog import help_catalog
        sections = {document['section'] for document in help_catalog.scan_documentation()}
        self.assertNotIn('ui-redesign', sections)


if __name__ == '__main__':
    unittest.main()
