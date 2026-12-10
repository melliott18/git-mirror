#!/usr/bin/env python3
"""Conservative, explicitly allowlisted branch/tag copier. Never executes source code."""
import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


class SyncError(Exception):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def git(repo, *args, input=None):
    # All configuration and remotes are local administrator inputs. Do not load
    # global hooks, filters, credential helpers, or repository-provided code.
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_LFS_SKIP_SMUDGE': '1'}
    p = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-C', str(repo), *args],
                       input=input, capture_output=True, text=True, errors="replace", env=env, timeout=120)
    if p.returncode:
        # Git stderr can contain credential-bearing URLs. Keep it out of logs.
        raise SyncError('git_' + args[0] + '_failed')
    return p.stdout


def parse_refs(output):
    return {ref: oid for oid, ref in (line.split() for line in output.splitlines())
            if ref.startswith(('refs/heads/', 'refs/tags/')) and not ref.endswith('^{}')}


def remote_refs(cache, remote):
    return parse_refs(git(cache, 'ls-remote', '--refs', remote, 'refs/heads/*', 'refs/tags/*'))


def inspect_objects(cache):
    objects = git(cache, 'rev-list', '--objects', '--all')
    ids = [line.split(' ', 1)[0] for line in objects.splitlines()]
    if not ids:
        return False
    meta = git(cache, 'cat-file', '--batch-check', input='\n'.join(ids) + '\n')
    for line in meta.splitlines():
        oid, kind, size = line.split()
        if kind == 'blob' and int(size) <= 1024:
            blob = git(cache, 'cat-file', 'blob', oid)
            if blob.startswith('version https://git-lfs.github.com/spec/v1\n'):
                # Fail closed until explicit LFS transport/checkout validation is
                # implemented. Never report a pointer-only copy as a full mirror.
                raise SyncError('lfs_requires_separate_transfer_setup')
    return any(line.endswith(' .gitmodules') for line in objects.splitlines())


def sync_one(item, state_root, min_free_bytes):
    ident = str(item['source_id'])
    if not re.fullmatch(r'[1-9][0-9]*', ident):
        raise SyncError('invalid_source_id')
    dest = item['destination']
    source = item['source']
    if not all(isinstance(x, str) and x and not x.startswith('-') for x in (source, dest)):
        raise SyncError('invalid_remote')
    state = state_root / ident
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / 'lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SyncError('already_running')
        status_file = state / 'status.json'
        status = json.loads(status_file.read_text()) if status_file.exists() else {}
        status.update(last_attempt=now(), status='running')
        try:
            binding = {'source_id': ident, 'source': source, 'destination': dest}
            binding_file = state / 'binding.json'
            if binding_file.exists() and json.loads(binding_file.read_text()) != binding:
                raise SyncError('identity_or_mapping_changed_requires_review')
            if not binding_file.exists():
                binding_file.write_text(json.dumps(binding) + '\n')
            if shutil.disk_usage(state).free < min_free_bytes:
                raise SyncError('insufficient_free_disk')
            cache = state / 'cache.git'
            if not cache.exists():
                cache.mkdir(mode=0o700)
                git(cache, 'init', '--bare')
            for name, url in [('source', source), ('destination', dest)]:
                git(cache, 'config', 'remote.' + name + '.url', url)
            # Replacing/pruning only disposable source-cache refs is safe. Never
            # prune or force a ref on the destination, including after a failure.
            git(cache, 'fetch', '--atomic', '--prune', '--no-tags', 'source',
                '+refs/heads/*:refs/heads/*', '+refs/tags/*:refs/tags/*')
            wanted = parse_refs(git(cache, 'for-each-ref', '--format=%(objectname) %(refname)',
                                    'refs/heads/', 'refs/tags/'))
            submodules = inspect_objects(cache)
            before = remote_refs(cache, 'destination')
            # A deletion upstream requires review, not automatic destruction.
            if set(before) - set(wanted):
                raise SyncError('stale_destination_refs_require_review')
            if wanted:
                specs = [f'{oid}:{ref}' for ref, oid in sorted(wanted.items())]
                if sum(len(x) + 1 for x in specs) > 64000:
                    raise SyncError('ref_batch_too_large_requires_review')
                # --atomic prevents partial updates on divergence/tag replacement.
                git(cache, 'push', '--atomic', '--porcelain', 'destination', *specs)
            actual = remote_refs(cache, 'destination')
            if wanted != actual:
                raise SyncError('destination_ref_verification_failed')
            status.update(status='ok', last_success=now(), error=None,
                          branch_count=sum(r.startswith('refs/heads/') for r in wanted),
                          tag_count=sum(r.startswith('refs/tags/') for r in wanted),
                          submodules_present=submodules, lfs_present=False)
        except (SyncError, subprocess.TimeoutExpired) as exc:
            status.update(status='failed', error=str(exc) if isinstance(exc, SyncError) else 'command_timeout')
            raise SyncError(status['error']) from None
        finally:
            tmp = state / 'status.json.tmp'
            tmp.write_text(json.dumps(status, indent=2) + '\n')
            tmp.replace(status_file)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='/etc/git-mirror/config.json')
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    os.umask(0o077)
    root = Path(config['state_dir'])
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    items = config['repositories']
    ids = [str(x['source_id']) for x in items]
    if len(ids) != len(set(ids)):
        raise SyncError('duplicate_source_id')
    failed = False
    for item in items:
        if not item.get('enabled', False):
            continue
        try:
            sync_one(item, root, config.get('min_free_bytes', 10 * 1024**3))
            print(f"source_id={item['source_id']} status=ok", flush=True)
        except SyncError as exc:
            failed = True
            print(f"source_id={item['source_id']} status=failed error={exc}", flush=True)
    return int(failed)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        # Administrator config/IO failure. Keep unknown exceptions redacted.
        print('mirror_configuration_or_io_failure', file=sys.stderr)
        sys.exit(1)
