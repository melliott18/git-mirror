#!/usr/bin/env bash
# Run only in the newly provisioned GitLab guest. Configuration is a separate step.
set -euo pipefail
[[ $EUID -eq 0 && $(hostname) == gitlab-01 ]]
. /etc/os-release
[[ $ID == ubuntu && $VERSION_CODENAME == noble ]]
for path in /etc/apt/sources.list.d/gitlab-ce.list /etc/apt/sources.list.d/tailscale.list; do
  [[ ! -e "$path" ]] || { echo "Existing repository: inspect before retry" >&2; exit 1; }
done
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://packages.gitlab.com/gitlab/gitlab-ce/gpgkey -o /etc/apt/keyrings/gitlab-ce.asc
printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/gitlab-ce.asc] https://packages.gitlab.com/gitlab/gitlab-ce/ubuntu/noble noble main' > /etc/apt/sources.list.d/gitlab-ce.list
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg -o /usr/share/keyrings/tailscale-archive-keyring.gpg
printf '%s\n' 'deb [signed-by=/usr/share/keyrings/tailscale-archive-keyring.gpg] https://pkgs.tailscale.com/stable/ubuntu noble main' > /etc/apt/sources.list.d/tailscale.list
chmod 0644 /etc/apt/keyrings/gitlab-ce.asc /usr/share/keyrings/tailscale-archive-keyring.gpg
apt-get update
DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l apt-get install -y tailscale
apt-cache policy gitlab-ce tailscale | sed -n '/^[^ ]/p; /Installed:/p; /Candidate:/p'
