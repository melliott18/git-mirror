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

    def test_failed_job_does_not_stop_remaining_batch(self):
        import json
        import subprocess
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / 'state'; state.mkdir()
            config = Path(tmp) / 'config.json'
            config.write_text(json.dumps({'repositories': [
                {'source_id': 1, 'enabled': True}, {'source_id': 2, 'enabled': True}]}))
            def mapped_path(value):
                return state if value == '/var/lib/git-mirror-scheduler' else config
            with patch.object(m, 'Path', side_effect=mapped_path), \
                 patch.object(m.time, 'time', side_effect=[7200, 7201, 7202]), \
                 patch.object(m.subprocess, 'check_output', return_value=''), \
                 patch.object(m.subprocess, 'run', side_effect=[
                     subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]) as run:
                m.main()
            self.assertEqual([c.args[0][-1] for c in run.call_args_list],
                             ['git-mirror@1.service', 'git-mirror@2.service'])
            self.assertEqual(json.loads((state / 'attempts.json').read_text()),
                             {'1': 7201, '2': 7202})

    def test_late_calendar_reactivation_does_not_dispatch(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(m, 'Path', return_value=Path(tmp)), \
                 patch.object(m.time, 'time', return_value=7260), \
                 patch.object(m.subprocess, 'run') as run:
                m.main()
            run.assert_not_called()
            self.assertFalse((Path(tmp) / 'attempts.json').exists())
