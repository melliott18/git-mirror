#!/usr/bin/env python3
"""Drain one calendar-hour batch, with one isolated repository job at a time."""
import fcntl
import json
from pathlib import Path
import re
import subprocess
import time


def choose_due(items, attempts, timestamp):
    boundary = int(timestamp // 3600) * 3600
    due = []
    for item in items:
        ident = str(item['source_id'])
        if not re.fullmatch(r'[1-9][0-9]*', ident):
            raise ValueError('invalid source ID')
        if int(item.get('interval_seconds', 3600)) != 3600:
            raise ValueError('calendar batches require an hourly interval')
        last = attempts.get(ident)
        if item.get('enabled', False) and (last is None or last < boundary):
            due.append((last or 0, ident))
    return min(due)[1] if due else None


def main():
    state = Path('/var/lib/git-mirror-scheduler')
    with (state / 'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Freeze the boundary: a slow batch never rolls into another hour's work.
        batch_time = time.time()
        # Older systemd versions can replay a missed calendar event immediately
        # after a long batch finishes. Only admit starts during minute 00.
        if batch_time % 3600 >= 60:
            print('Skipped late calendar activation', flush=True)
            return
        ledger = state / 'attempts.json'
        attempts = json.loads(ledger.read_text()) if ledger.exists() else {}
        while True:
            active = subprocess.check_output(['systemctl', 'list-units', 'git-mirror@*.service',
                         '--state=activating,active,deactivating', '--no-legend', '--plain'], text=True)
            if active.strip():
                time.sleep(5)
                continue
            config = json.loads(Path('/etc/git-mirror/config.json').read_text())
            ident = choose_due(config['repositories'], attempts, batch_time)
            if ident is None:
                return
            attempts[ident] = time.time()
            tmp = ledger.with_suffix('.tmp')
            tmp.write_text(json.dumps(attempts) + '\n')
            tmp.replace(ledger)
            # Blocking start waits for the oneshot. A failed repo does not stop
            # the rest of the batch; its status is handled by the normal alerts.
            result = subprocess.run(['systemctl', 'start', f'git-mirror@{ident}.service'])
            print(f'source_id={ident} service_exit={result.returncode}', flush=True)


if __name__ == '__main__':
    main()
