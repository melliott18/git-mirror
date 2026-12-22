# GitLab deployment

December 9, 2026, America/Los_Angeles. The owner authorized provisioning and
selected a dedicated Tailscale hostname for private HTTPS access.

The application runs in a dedicated Ubuntu 24.04 LTS VM, sized at 8 shared vCPU,
16 GiB RAM and a 120 GiB expandable virtual disk. GitLab CE 19.6.3 was selected
from its signed package repository. The planned CPU upgrade is not required for
this initial deployment; vCPUs share the current host CPU.

Homelab owns infrastructure and live task status:
[homelab#51](https://github.com/melliott18/homelab/issues/51),
[private runbook](https://github.com/melliott18/homelab/blob/main/docs/runbooks/gitlab.md), and
[private deployment record](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-12-09-gitlab.md).
These links require private repository access. Git Mirror owns the application
configuration below. Neither project is a submodule of the other.

## Configuration

- [Package repository setup](../scripts/gitlab/install-packages.sh) uses signed
  GitLab CE and Tailscale repositories. Review the current supported versions
  before a new installation; this script deliberately refuses existing sources.
- [GitLab template](../configs/gitlab/gitlab.rb.template) renders the verified
  private HTTPS URL. GitLab NGINX listens only on IPv4 localhost port 8088;
  Tailscale Serve terminates HTTPS for tailnet clients. Let's Encrypt in GitLab
  is disabled.
- Public registration is disabled and project/group/snippet defaults are private
  using [the defaults script](../scripts/gitlab/restrict-defaults.rb). Internal
  and public visibility are restricted to administrators.
- Container Registry, Pages, Kubernetes Agent Server and bundled Prometheus are
  disabled initially. Puma uses two workers; Sidekiq concurrency is ten.
- The dedicated host bridge permits necessary public egress and rejects guest
  access to host/private networks. The guest's
  [tailnet boundary](../configs/gitlab/tailscale-boundary.nft) permits incoming
  SSH/HTTPS and responses, and prevents new outbound tailnet connections.
  The verified Tailscale policy restricts inbound HTTPS/SSH access to the owner
  group using a dedicated GitLab tag and preserves existing server grants.
- SMTP is not configured; email invitations and password recovery are not
  validated. Establish owner access through the initial administrator account.
- The [mirror service](mirroring.md) runs in the GitLab VM. CI jobs run
  in separate guests. See the [GitHub runner](runner-pilot.md) and the
  [cshell GitLab runner](cshell-runner.md).
- The [internal CI link](cshell-runner.md#internal-https) uses a separate
  HTTPS listener for the runner. Both access paths reach the same
  loopback application endpoint. Preserve the external URL and remote
  access when maintaining the internal listener.

Use `gitlab-ctl reconfigure` after reviewing changes to `gitlab.rb`.
The installed GitLab version uses nested `gitlab_rails['nginx']` settings.
A bare IPv6 loopback value in `trusted_proxies` caused first-install YAML/Ruby
parsing failure; the template now specifies `127.0.0.1/32`. GitLab adds IPv6
localhost internally. Reconfiguration, rather than reinstalling or deleting
data, resumes a failed initial configuration. NGINX uses 8088 to avoid Puma's
default localhost 8080 listener; the initial port collision was corrected before
acceptance. NGINX status is also bound to localhost.

## Recovery and upgrades

[Local backup script](../scripts/gitlab/backup-local.sh) exports application data
and a separate protected configuration archive, including copied SSH host keys.
The [timer](../configs/gitlab/gitlab-local-backup.timer) targets 03:30 Pacific with
up to twenty minutes of jitter; seven-day retention is configured in GitLab.
The script refuses to start below 10 GiB free space, but future repository growth
requires capacity monitoring and a backup-size budget.

These exports share the VM's disk. A successful export is not independent
recovery. Homelab owns an independent destination and transport; validate a
restore before relying on this service for the only copy of private code.
Configuration archives contain secrets and must remain separately protected.
Do not commit archives, root passwords, tokens or Tailscale state.

A restore needs a compatible fresh VM, the **same GitLab version and CE edition**,
application archive, configuration/secrets archive, and SSH host keys. Restore
configuration with its permissions, reconfigure, follow GitLab's documented
application restore procedure, then validate repository refs, Git/LFS objects,
authentication, private access and background jobs. Re-enroll Tailscale if its
machine identity was not recovered. Do not restore over live work without an
explicit recovery operation and a preserved current backup.

Review required upgrade stops, release notes and a recent recoverable backup
before upgrading GitLab. Package availability alone is not upgrade approval.
The deployed GitLab package is on an APT hold; remove that hold only for a
reviewed upgrade. Ubuntu security updates and
periodic maintenance reboots need the normal Homelab operating workflow.

## Acceptance

Installation, full readiness and GitLab's sanitized application checks passed.
Authenticated Git clone/push/tag and a fresh-clone comparison passed. After a
guest cold restart, authenticated remote branch/tag refs still matched. The temporary test key was revoked. Initial
application/configuration backups passed archive and checksum checks, and their
repository bundle recovered the expected commit/tag/content on a separate local
Git repository. A protected one-time Mac copy exists; this does not establish a
full GitLab restore or recurring independent backup. Detailed evidence is in the
private deployment record. Dedicated Tailscale enrollment and owner-only
HTTPS/SSH policy are applied. Valid HTTPS and the browser sign-in page were
verified from the owner Mac. Authenticated HTTPS API access and a fresh Git SSH
clone passed through the private hostname after a Tailscale daemon restart;
temporary test credentials were revoked. On December 9 the owner reported skipping optional onboarding and
changing the root password, completing deployment acceptance (homelab#51).
This is owner-reported completion; the new password was not collected. Follow
the private runbook for access; credentials and private host addresses stay private.
The [December 21 host reboot](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-12-21-x570-board-reboot.md)
restored GitLab readiness and timers. The internal CI link was added later.
Verify that path after the next host boot. Full backup restoration remains
untested.

## Upstream references

- [Ubuntu package installation](https://docs.gitlab.com/install/package/ubuntu/)
- [External TLS termination](https://docs.gitlab.com/omnibus/settings/ssl/)
- [Configuration and SSH-key backups](https://docs.gitlab.com/omnibus/settings/backups/)
- [Application backups](https://docs.gitlab.com/administration/backup_restore/backup_gitlab/)
- [Restore prerequisites](https://docs.gitlab.com/administration/backup_restore/restore_gitlab/)
- [Private Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)
