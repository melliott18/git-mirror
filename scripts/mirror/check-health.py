#!/usr/bin/env python3
"""Exit nonzero for a failed, missing, or older-than-15-minute enabled mirror."""
import argparse
import datetime as dt
import json
from pathlib import Path
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', default='/etc/git-mirror/config.json')
    p.add_argument('--max-age-seconds', type=int, default=900)
    args = p.parse_args()
    c = json.loads(Path(args.config).read_text())
    failed = False
    for item in c['repositories']:
        if not item.get('enabled', False):
            continue
        try:
            s = json.loads((Path(c['state_dir']) / str(item['source_id']) / 'status.json').read_text())
            age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(s['last_success'])).total_seconds()
            ok = s['status'] == 'ok' and 0 <= age <= args.max_age_seconds
        except (OSError, ValueError, KeyError):
            ok = False
        print(f"source_id={item['source_id']} health={'ok' if ok else 'failed_or_stale'}")
        failed |= not ok
    return int(failed)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        print('mirror_health_configuration_failure', file=sys.stderr)
        sys.exit(1)
