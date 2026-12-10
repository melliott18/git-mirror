#!/usr/bin/env python3
"""Record cgroup peak and systemd termination, including OOM/timeouts before Python cleanup."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys
ident=sys.argv[1]
if not re.fullmatch(r'[1-9][0-9]*',ident):raise SystemExit(1)
p=Path('/var/lib/git-mirror')/ident/'status.json'
p.parent.mkdir(mode=0o700,exist_ok=True)
try:s=json.loads(p.read_text())
except (OSError,ValueError):s={}
result=os.environ.get('SERVICE_RESULT','unknown')
s['service_result']=result
s['service_finished']=dt.datetime.now(dt.timezone.utc).isoformat()
if result!='success':
 s['status']='failed';s['error']=s.get('error') or 'service_'+result
try:
 rel=next(x.split(':',2)[2] for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::'))
 peak=Path('/sys/fs/cgroup')/rel.lstrip('/')/'memory.peak'
 s['cgroup_memory_peak_bytes']=int(peak.read_text())
except (OSError,ValueError,StopIteration):pass
tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(s,indent=2)+'\n');tmp.replace(p)
