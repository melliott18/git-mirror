#!/usr/bin/env python3
"""Start one due repository, oldest attempt first. Run as the root scheduler."""
import fcntl
import json
from pathlib import Path
import re
import subprocess
import time


def choose_due(items, attempts, timestamp):
    due = []
    for item in items:
        ident = str(item['source_id'])
        if not re.fullmatch(r'[1-9][0-9]*', ident):
            raise ValueError('invalid source ID')
        interval = int(item.get('interval_seconds', 3600))
        if interval < 60:
            raise ValueError('invalid interval')
        last = attempts.get(ident, 0)
        if item.get('enabled', False) and timestamp - last >= interval:
            due.append((last, ident))
    return min(due)[1] if due else None


def main():
    state = Path('/var/lib/git-mirror-scheduler')
    with (state / 'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        active = subprocess.check_output(['systemctl', 'list-units', 'git-mirror@*.service',
                     '--state=activating,active,deactivating', '--no-legend', '--plain'],text=True)
        if active.strip():
            return
        config = json.loads(Path('/etc/git-mirror/config.json').read_text())
        ledger = state / 'attempts.json'
        attempts = json.loads(ledger.read_text()) if ledger.exists() else {}
        timestamp = time.time()
        ident = choose_due(config['repositories'], attempts, timestamp)
        if ident:
            attempts[ident] = timestamp
            tmp = ledger.with_suffix('.tmp'); tmp.write_text(json.dumps(attempts)+'\n');tmp.replace(ledger)
            subprocess.run(['systemctl', 'start', '--no-block', f'git-mirror@{ident}.service'],check=True)


if __name__ == '__main__':
    main()
