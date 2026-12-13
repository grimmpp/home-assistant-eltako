"""Add flow part 1 (docs/ui-redesign/requirements/spec.md §5): the rules that must hold.

* nothing is written before the confirm button of a wizard (§5.7, §5.10),
* bus actions carry data-busy-block (rule 4),
* the dialog renders outside the page content and pauses the page refresh (isEditing, §5),
* prefilled hand-overs keep the v2.2.4 form with the same data (§5.10),
* "Enter manually (expert)" exists in the dialog and in Wizard B (§5).

The behaviour itself is covered by the node tests (frontend/tests/wizard_catalog.test.mjs,
run from test_frontend_shell_nav.py) and by the end-to-end run in the standalone runtime.
"""
import os
import unittest

FRONTEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        'custom_components', 'eltako', 'frontend')


def read(*parts):
    with open(os.path.join(FRONTEND, *parts), encoding='utf-8') as handle:
        return handle.read()


class TestNothingIsWrittenBeforeConfirm(unittest.TestCase):
    def test_import_previews_with_dry_run_and_writes_only_in_apply(self):
        source = read('lib', 'wizards', 'import_wizard.js')
        self.assertIn('dry_run: true', source)
        apply = source.split('async apply(w) {', 1)[1]
        before_apply = source.split('async apply(w) {', 1)[0]
        self.assertNotIn('dry_run: false', before_apply)
        self.assertNotIn('CONFIG_REMOVE_ALL', before_apply)
        self.assertIn('dry_run: false', apply)

    def test_remove_all_only_after_the_understand_checkbox(self):
        source = read('lib', 'wizards', 'import_wizard.js')
        self.assertIn('const ok = s.replace ? !!s.understood : true;', source)
        self.assertIn('if (s.mode === "restore" && s.replace)', source)

    def test_the_confirm_button_names_the_effect(self):
        source = read('lib', 'wizards', 'import_wizard.js')
        self.assertIn('importButton: (n) => `Import ${n} device', source)


class TestBusLocks(unittest.TestCase):
    def test_bus_actions_carry_data_busy_block(self):
        self.assertRegex(read('lib', 'wizards', 'import_wizard.js'), r'data-wz-action="apply"\s+data-busy-block="bus"')
        self.assertRegex(read('lib', 'wizards', 'add_wizard.js'), r'data-wz-action="start" data-busy-block="any"')


class TestShellIntegration(unittest.TestCase):
    def setUp(self):
        self.panel = read('eltako-panel.js')

    def test_own_outlet_outside_the_content(self):
        self.assertIn('<div id="wizard-outlet"></div>', self.panel)
        self.assertIn('${WIZARD_STYLES}', self.panel)

    def test_page_refresh_pauses_while_the_wizard_is_open(self):
        self.assertEqual(2, self.panel.count('if (this._addWizard.isOpen) return;'))

    def test_escape_reaches_the_wizard_first(self):
        handler = self.panel.split('  _onKeyDown(event) {', 1)[1].split('\n  }\n', 1)[0]
        self.assertIn('this._addWizard.onKeyDown(event)', handler)

    def test_prefilled_hand_overs_keep_the_v224_form(self):
        self.assertIn('if (routeAdd(normalized) === "dialog")', self.panel)
        self.assertIn('this._legacyAdd(normalized);', self.panel)

    def test_identified_possible_devices_open_the_manual_wizard_prefilled(self):
        self.assertIn('normalized.wizard === "manual"', self.panel)
        self.assertIn('this._addWizard.open("manual"', self.panel)
        self.assertIn('...(suggestion.eep ? { eep: suggestion.eep } : {})', self.panel)


class TestExpertPathStaysReachable(unittest.TestCase):
    def test_manual_entry_in_dialog_and_wizard_b(self):
        self.assertIn('data-wz-action="manual"', read('lib', 'wizards', 'add_wizard.js'))
        self.assertIn('data-wz-action="manual"', read('lib', 'wizards', 'actuator_wizard.js'))

    def test_strings_are_collected_per_module(self):
        for name in ('add_wizard.js', 'import_wizard.js', 'actuator_wizard.js'):
            self.assertRegex(read('lib', 'wizards', name), r'\nconst STRINGS = \{', msg=name)

    def test_sensor_and_series14_paths_are_real_wizard_views(self):
        source = read('lib', 'wizards', 'add_wizard.js')
        self.assertIn('const SENSOR_VIEW = {', source)
        self.assertIn('const SERIES14_VIEW = {', source)
        self.assertIn('w.go("sensor", { step: 0 })', source)
        self.assertIn('w.go("series14", { step: 0 })', source)
        self.assertIn('WS.DEVICE_ADD', source)

    def test_manual_entry_is_a_real_backend_driven_wizard(self):
        source = read('lib', 'wizards', 'add_wizard.js')
        self.assertIn('const MANUAL_VIEW = {', source)
        self.assertIn('renderFields(platform.fields || [], values)', source)
        self.assertIn('readFields(fields)', source)
        self.assertIn('data-wz-field="gatewayId"', source)
        self.assertIn('data-wz-field="deviceType"', source)
        self.assertIn('w.go("manual")', source)

    def test_product_filters_update_their_result_list_without_reopening_the_wizard(self):
        source = read('lib', 'wizards', 'add_wizard.js')
        self.assertIn('id="wz-sensors"', source)
        self.assertIn('id="wz-series14"', source)
        self.assertIn('rerenderSearch(w, "#wz-sensors")', source)
        self.assertIn('rerenderSearch(w, "#wz-series14")', source)

    def test_gateway_is_part_of_the_add_wizard(self):
        source = read('lib', 'wizards', 'add_wizard.js')
        panel = read('eltako-panel.js')
        devices = read('pages', 'devices_config.js')
        self.assertIn('tile("g2"', source)
        self.assertIn('gatewayPreset', source)
        self.assertIn('normalized.wizard === "gateway"', panel)
        self.assertIn('ctx.openAdd({ wizard: "gateway"', devices)


class TestExpertTableLayout(unittest.TestCase):
    def test_action_cells_remain_table_cells(self):
        styles = read('lib', 'styles.js')
        self.assertIn('td.actions { white-space: nowrap; vertical-align: top; }', styles)
        self.assertNotIn('td.actions { white-space: nowrap; display: flex;', styles)


if __name__ == '__main__':
    unittest.main()
