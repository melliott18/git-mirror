#!/usr/bin/env bash
# Local recovery exports only; independent copies and restore tests are separate.
set -euo pipefail
[[ $EUID -eq 0 ]]
exec 9>/run/gitlab-local-backup.lock
flock -n 9
(( $(df -B1 --output=avail /var/opt/gitlab/backups | tail -1) >= 10 * 1024 * 1024 * 1024 ))
umask 077
install -d -m 0700 /etc/gitlab/recovery/ssh-host-keys
for key in /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub; do
  [[ ! -f "$key" ]] || install -m 0600 "$key" /etc/gitlab/recovery/ssh-host-keys/
done
gitlab-backup create CRON=1
gitlab-ctl backup-etc --delete-old-backups
