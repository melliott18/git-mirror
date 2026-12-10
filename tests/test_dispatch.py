import importlib.util
from pathlib import Path
import unittest
s = importlib.util.spec_from_file_location('dispatch', Path(__file__).parents[1] / 'scripts/mirror/dispatch.py')
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)

class DispatchTest(unittest.TestCase):
    def test_hour_boundary_and_disabled(self):
        repos = [{'source_id': 1, 'enabled': True}, {'source_id': 2, 'enabled': False}]
        self.assertIsNone(m.choose_due(repos, {'1': 7100}, 7199))
        self.assertEqual(m.choose_due(repos, {'1': 7100}, 7200), '1')
        self.assertIsNone(m.choose_due(repos, {'1': 7201}, 7250))

    def test_oldest_first_and_one_attempt_per_batch(self):
        repos = [{'source_id': 1, 'enabled': True}, {'source_id': 2, 'enabled': True}]
        attempts = {'1': 7000, '2': 6000}
        self.assertEqual(m.choose_due(repos, attempts, 7200), '2')
        attempts['2'] = 10900  # Slow/failing job finishes after the next hour.
        self.assertEqual(m.choose_due(repos, attempts, 7200), '1')
        attempts['1'] = 11000
        self.assertIsNone(m.choose_due(repos, attempts, 7200))

    def test_reject_unit_name_injection(self):
        with self.assertRaises(ValueError):
            m.choose_due([{'source_id': '1;reboot', 'enabled': True}], {}, 7200)

    def test_reject_non_hourly_override(self):
        with self.assertRaises(ValueError):
            m.choose_due([{'source_id': 1, 'enabled': True, 'interval_seconds': 900}], {}, 7200)
