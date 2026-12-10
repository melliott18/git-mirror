#!/usr/bin/env python3
"""Check every enabled repository, or expose bounded numeric Prometheus metrics."""
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys
import time


def health(config, max_age=None):
    timestamp = time.time()
    rows = []
    for item in config['repositories']:
        if not item.get('enabled', False):
            continue
        ident = str(item['source_id'])
        if not re.fullmatch(r'[1-9][0-9]*', ident):
            raise ValueError('invalid source ID')
        limit = max_age or int(item.get('stale_after_seconds', 7200))
        success = 0; failed = 0; valid = True
        try:
            s = json.loads((Path(config['state_dir']) / ident / 'status.json').read_text())
            if s.get('last_success'):
                success = dt.datetime.fromisoformat(s['last_success']).timestamp()
            failed = int(s.get('status') == 'failed' or bool(s.get('error')))
            valid = s.get('status') in ('ok', 'running', 'failed')
            if s.get('status') == 'running':
                attempt = dt.datetime.fromisoformat(s['last_attempt']).timestamp()
                failed = int(failed or timestamp - attempt > int(item.get('job_timeout_seconds', 1800)))
        except (OSError, ValueError, KeyError, TypeError):
            valid = False
        grace = float(item.get('activated_at', 0))
        stale = int(not valid or timestamp - (success or grace) > limit or success > timestamp)
        rows.append({'id':ident,'failed':failed,'stale':stale,'success':success,'limit':limit})
    return timestamp, rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--config',default='/etc/git-mirror/config.json')
    p.add_argument('--max-age-seconds',type=int)
    p.add_argument('--prometheus',action='store_true')
    args=p.parse_args()
    config=json.loads(Path(args.config).read_text())
    timestamp,rows=health(config,args.max_age_seconds)
    if args.prometheus:
        for row in rows:
            labels='{source_id="'+row['id']+'"}'
            for metric,key in [('failed','failed'),('stale','stale'),('last_success_timestamp_seconds','success')]:
                print('git_mirror_'+metric+labels+' '+str(row[key]))
        print('git_mirror_expected_repositories '+str(len(rows)))
        print('git_mirror_observation_timestamp_seconds '+str(timestamp))
        return 0
    for row in rows:
        ok=not(row['failed'] or row['stale'])
        print(f"source_id={row['id']} health={'ok' if ok else 'failed_or_stale'}")
    return int(any(x['failed'] or x['stale'] for x in rows))


if __name__ == '__main__':
    try:sys.exit(main())
    except Exception:
        print('mirror_health_configuration_failure',file=sys.stderr);sys.exit(1)
