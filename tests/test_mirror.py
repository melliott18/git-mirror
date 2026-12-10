"""Local bare repositories exercise preservation and failure recovery, without network."""
import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('mirror', Path(__file__).parents[1] / 'scripts/mirror/sync.py')
mirror = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mirror)


def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args], stderr=subprocess.PIPE, text=True).strip()


class MirrorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src, self.dst = self.root / 'source', self.root / 'destination.git'
        self.src.mkdir(); self.dst.mkdir()
        git(self.src, 'init', '-b', 'main')
        git(self.src, 'config', 'user.name', 'Mirror test')
        git(self.src, 'config', 'user.email', 'test@example.invalid')
        git(self.dst, 'init', '--bare')
        self.commit('first')
        git(self.src, 'tag', '-a', 'v1', '-m', 'annotated tag')
        git(self.src, 'update-ref', 'refs/pull/1/head', 'HEAD')
        self.item = {'source_id': 123, 'source': str(self.src), 'destination': str(self.dst)}

    def commit(self, content):
        (self.src / 'file').write_text(content)
        git(self.src, 'add', 'file'); git(self.src, 'commit', '-m', content)
        return git(self.src, 'rev-parse', 'HEAD')

    def run_sync(self):
        mirror.sync_one(self.item, self.root / 'state', 0)

    def refs(self):
        return git(self.dst, 'show-ref')

    def test_import_repeat_update_and_ref_scope(self):
        (self.src / 'binary').write_bytes(b'\xff\x00')
        git(self.src, 'add', 'binary'); git(self.src, 'commit', '-m', 'binary')
        self.run_sync(); self.run_sync()
        self.assertEqual(git(self.src, 'rev-parse', 'v1'), git(self.dst, 'rev-parse', 'v1'))
        self.assertNotIn('refs/pull/', self.refs())
        new = self.commit('next'); self.run_sync()
        self.assertEqual(new, git(self.dst, 'rev-parse', 'main'))

    def test_source_failure_preserves_destination_and_recovers(self):
        self.run_sync(); before = self.refs()
        self.src.rename(self.root / 'offline')
        with self.assertRaisesRegex(mirror.SyncError, 'fetch_failed'): self.run_sync()
        self.assertEqual(before, self.refs())
        status = json.loads((self.root / 'state/123/status.json').read_text())
        self.assertEqual(status['status'], 'failed'); self.assertIn('last_success', status)
        (self.root / 'offline').rename(self.src); self.run_sync()

    def test_upstream_deletion_preserved_and_reported(self):
        git(self.src, 'branch', 'keep'); self.run_sync(); before = self.refs()
        git(self.src, 'branch', '-D', 'keep')
        with self.assertRaisesRegex(mirror.SyncError, 'stale_destination'): self.run_sync()
        self.assertEqual(before, self.refs())

    def test_force_replacement_rejected_atomically(self):
        self.run_sync(); before = self.refs()
        git(self.src, 'checkout', '--orphan', 'rewrite')
        self.commit('unrelated')
        git(self.src, 'branch', '-f', 'main', 'HEAD')
        git(self.src, 'tag', 'new-tag')
        with self.assertRaisesRegex(mirror.SyncError, 'push_failed'): self.run_sync()
        self.assertEqual(before, self.refs())

    def test_retag_rejected_atomically(self):
        self.run_sync(); before = self.refs()
        self.commit('new'); git(self.src, 'tag', '-f', 'v1')
        with self.assertRaisesRegex(mirror.SyncError, 'push_failed'): self.run_sync()
        self.assertEqual(before, self.refs())

    def test_lfs_pointer_rejected_before_destination_write(self):
        self.commit('version https://git-lfs.github.com/spec/v1\noid sha256:' + 'a'*64 + '\nsize 42\n')
        with self.assertRaisesRegex(mirror.SyncError, 'lfs_requires'): self.run_sync()
        self.assertEqual(git(self.dst, 'for-each-ref'), '')

    def test_identity_mapping_change_rejected(self):
        self.run_sync()
        self.item['destination'] = str(self.root / 'other.git')
        with self.assertRaisesRegex(mirror.SyncError, 'identity_or_mapping'): self.run_sync()

    def test_health_rejects_stale_or_failed_last_success(self):
        self.run_sync()
        config = self.root / 'config.json'
        config.write_text(json.dumps({'state_dir': str(self.root / 'state'),
                                     'repositories': [{**self.item, 'enabled': True}]}))
        command = ['python3', str(Path(__file__).parents[1] / 'scripts/mirror/check-health.py'),
                   '--config', str(config)]
        def health():
            return subprocess.run(command, capture_output=True, text=True).returncode
        self.assertEqual(health(), 0)
        path = self.root / 'state/123/status.json'
        status = json.loads(path.read_text()); status['status'] = 'failed'
        path.write_text(json.dumps(status)); self.assertEqual(health(), 1)
        status['status'] = 'running'; status['last_attempt'] = mirror.now(); status['error'] = 'git_fetch_failed'
        path.write_text(json.dumps(status)); self.assertEqual(health(), 1)
        status['status'] = 'ok'; status['error'] = None
        status['last_success'] = '2000-01-01T00:00:00+00:00'
        path.write_text(json.dumps(status)); self.assertEqual(health(), 1)
        path.unlink(); self.assertEqual(health(), 1)

    def test_cli_only_runs_selected_repository(self):
        config = self.root / 'selected.json'
        config.write_text(json.dumps({'state_dir': str(self.root / 'state'), 'min_free_bytes': 0,
            'repositories': [{**self.item, 'enabled': True},
                             {'source_id': 456, 'enabled': True, 'source': '/missing', 'destination': '/missing'}]}))
        command = ['python3', str(Path(__file__).parents[1] / 'scripts/mirror/sync.py'),
                   '--config', str(config), '--source-id', '123']
        subprocess.run(command, check=True, capture_output=True)
        self.assertFalse((self.root / 'state/456').exists())
        config.write_text(json.dumps({'state_dir': str(self.root / 'state'),
            'repositories': [{**self.item, 'enabled': False}]}))
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_low_disk_preserves_refs(self):
        self.run_sync(); before = self.refs()
        with self.assertRaisesRegex(mirror.SyncError, 'insufficient_free_disk'):
            mirror.sync_one(self.item, self.root / 'state', 10**18)
        self.assertEqual(before, self.refs())


if __name__ == '__main__': unittest.main()
