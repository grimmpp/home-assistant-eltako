""""Remove all" must not leave the removed devices behind (bug report on the web ui redesign).

Three leftovers made the lists inconsistent after removing everything:

* the telegram statistics still knew the removed devices, so they showed up at once as
  "Unknown devices" / "Newly discovered" (EnOceanTelegramLogger.forget_addresses),
* `known` was decided once per telegram: a device added after it was heard stayed "newly
  discovered" next to its own card, a removed one stayed "known" (_reconcile_known),
* bus positions and memory images of a removed gateway stayed in the store and reappeared at
  a later gateway with the same id (BusMemberRegistry.forget_gateway).
"""
from unittest import TestCase

from tests.test_enocean_logger import HassDataMock, get_general_settings

from custom_components.eltako.const import CONF_LOG_ENOCEAN_TELEGRAMS
from custom_components.eltako.observation.bus_members import BusMemberRegistry
from custom_components.eltako.observation.enocean_logger import DeviceStatistics, EnOceanTelegramLogger


def logger_with(*entries):
    logger = EnOceanTelegramLogger(HassDataMock(), get_general_settings(**{CONF_LOG_ENOCEAN_TELEGRAMS: True}))
    for address, local, known, role in entries:
        statistics = DeviceStatistics(address)
        statistics.local_address = local
        statistics.known = known
        statistics.role = role
        logger._statistics[address] = statistics
    return logger


class TestForgetAddresses(TestCase):
    def test_removed_addresses_are_forgotten_by_address_and_local_address(self):
        logger = logger_with(('FF-D0-10-02', '00-00-00-02', True, 'device'),
                             ('05-3A-1D-AD', None, True, 'device'),
                             ('FE-F1-4A-2B', None, False, None))
        logger._teach_in_profiles['05-3A-1D-AD'] = 'A5-04-02'

        self.assertEqual(2, logger.forget_addresses(['00-00-00-02', '05-3a-1d-ad']))
        self.assertEqual(['FE-F1-4A-2B'], list(logger._statistics))
        self.assertNotIn('05-3A-1D-AD', logger._teach_in_profiles)

    def test_nothing_to_forget(self):
        logger = logger_with(('FE-F1-4A-2B', None, False, None))
        self.assertEqual(0, logger.forget_addresses([]))
        self.assertEqual(0, logger.forget_addresses(None))
        self.assertEqual(1, len(logger._statistics))


class TestKnownFollowsTheConfiguration(TestCase):
    def test_added_later_becomes_known_and_removed_becomes_unknown(self):
        logger = logger_with(('05-3A-1D-AD', None, False, None),         # heard before it was added
                             ('FF-D0-10-02', '00-00-00-02', False, None),  # bus device, local key
                             ('05-00-00-01', None, True, 'device'),        # removed since
                             ('00-00-00-09', None, False, 'bus_message'))  # poll traffic
        logger._reconcile_known({
            '05-3A-1D-AD': {'name': 'Bad', 'eep': 'A5-04-02', 'area': 'Bad', 'role': 'device'},
            '00-00-00-02': {'name': 'FWG14MS', 'eep': 'A5-13-01', 'area': None, 'role': 'device'},
        })
        stats = logger._statistics
        self.assertTrue(stats['05-3A-1D-AD'].known)
        self.assertEqual('Bad', stats['05-3A-1D-AD'].name)
        self.assertTrue(stats['FF-D0-10-02'].known)
        self.assertFalse(stats['05-00-00-01'].known)
        self.assertEqual('bus_message', stats['00-00-00-09'].role)

    def test_statistics_rebuild_the_map_when_it_is_old(self):
        logger = logger_with(('05-3A-1D-AD', None, False, None))
        calls = []
        logger.refresh_device_map = lambda: calls.append(1) or {}
        logger._device_map_built_at = 0.0
        logger.get_statistics()
        self.assertEqual([1], calls)


class TestForgetGateway(TestCase):
    def test_bus_data_of_a_removed_gateway_is_dropped(self):
        registry = BusMemberRegistry()
        registry._members = {0: {5: {'bus_address': 5}}, 1: {7: {'bus_address': 7}}}
        registry._memory = {(0, 5): {1: b'x'}, (1, 7): {1: b'y'}}
        registry._signatures = {(0, 5): ('FSR14', 128)}
        registry._replies = {(0, 5): object()}
        registry._last_discovery = {0: 5, 1: 7}
        registry._auto_scanned = {0, 1}

        self.assertTrue(registry.forget_gateway(0))
        self.assertEqual([1], list(registry._members))
        self.assertEqual([(1, 7)], list(registry._memory))
        self.assertEqual({}, registry._signatures)
        self.assertEqual({}, registry._replies)
        self.assertEqual({1: 7}, registry._last_discovery)
        self.assertEqual({1}, registry._auto_scanned)
        self.assertFalse(registry.forget_gateway(42))
