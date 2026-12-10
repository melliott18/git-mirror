# GitHub mirroring pilot

December 9, 2026, America/Los_Angeles. One private repository, the existing CI
pilot identified in Homelab, is now mirrored to private GitLab. This is an
explicit allowlist pilot, not an automatic import of every accessible repository.
GitHub remains authoritative; only pushed GitHub commits are copied. GitLab-only
projects belong outside `github-mirrors/<owner>/<repository>`.

Private source identity, destination URL, deploy-key IDs and deployed selection
are in [Homelab's mirror record](../../homelab/docs/runbooks/gitlab-mirroring.md).
That sibling link requires the private checkout. Git Mirror owns the worker and
policy; Homelab owns the VM, access and independent recovery. The GitLab VM
acceptance issue [homelab#51](https://github.com/melliott18/homelab/issues/51) is
closed following the owner's login/password-change confirmation.

## Implemented behavior

- [Worker](../scripts/mirror/sync.py) runs as an unprivileged `git-mirror` OS user
  inside the existing GitLab VM. It fetches bare Git objects, without checking out
  or executing repository code. No extra VM or CI job was started.
- [Timer](../configs/mirror/git-mirror.timer) polls every five minutes with up to
  twenty seconds of jitter and catches up after downtime. Failed runs retry on
  the next timer tick. [Service](../configs/mirror/git-mirror.service) caps the
  worker at half a CPU core, 512 MiB RAM, 64 tasks and four minutes per run.
- Only enabled entries in the administrator-owned selection file are processed.
  [Example configuration](../configs/mirror/config.example.json) defaults to
  disabled. The live file and private identities must not enter this public repo.
- GitHub uses a separate read-only, repository-scoped deploy key over
  `ssh.github.com:443`. No broad GitHub account token resides on the VM. The
  deploy key remains attached to the selected source repository; it cannot
  silently acquire access to a replacement private repository at a reused path.
- GitLab uses a different write deploy key enabled only on the pilot destination,
  through loopback SSH. All destination branches are protected, allowing this
  key to push and disabling force pushes. Destination CI and shared runners are
  disabled. Setup used a temporary administrator API token, then revoked it.
- Host keys are pinned. [SSH configuration](../configs/mirror/ssh_config.example)
  enables strict checking and refuses prompts. Keys/configuration live under
  `/etc/git-mirror`, owned by root and readable only by the worker group.
- Source repository ID and source/destination mapping are recorded together in
  state. Changing that mapping requires explicit reconciliation. There is no
  unattended discovery, rename, transfer, project creation or project deletion.
- Copy explicit `refs/heads/*` and `refs/tags/*` only, preserving commit/object
  IDs. GitHub pull-request refs and GitLab internal refs are not copied.
- Fetch and push use atomic ref transactions. Source-cache refs may be replaced
  or pruned; GitLab refs are never pruned or force-replaced. A stale destination
  ref blocks that repository's sync and requires review. A rewritten branch or
  tag rejects the push atomically. Failed source fetches never trigger a push.
- Per-source locks prevent overlapping writes. The worker checks for 10 GiB free
  space before each repository and verifies destination refs after every push.
  This guard is not a disk quota; inspect growth before expanding the pilot.

GitLab Free's built-in pull mirroring is unavailable; it requires
[Premium or Ultimate](https://docs.gitlab.com/user/project/repository/mirror/pull/).
The external worker implements this project's conservative policy. GitHub's
[duplication guidance](https://docs.github.com/en/repositories/creating-and-managing-repositories/duplicating-a-repository)
requires separate LFS transfer; copying Git pointers alone is insufficient.

## Current boundaries

The worker scans reachable history for Git LFS pointers and refuses to push an
LFS repository until separate transfer and fresh-checkout validation are added.
The selected pilot contains no detected LFS pointers or `.gitmodules` files.
Submodules, if later encountered, retain their upstream URLs; dependencies are
not automatically imported or rewritten. Review them before expansion.

GitHub issues, PR discussions, release assets, Actions data and repository settings
are outside this mirror. Wikis require separate repositories. Polling can miss
history removed between observations. Preserving deleted destination refs does
not make this an independent backup or a complete event archive.

## Operation and recovery

On the GitLab guest, through Homelab's maintenance path:

```sh
sudo systemctl list-timers git-mirror.timer
sudo systemctl start git-mirror.service
sudo journalctl -u git-mirror.service -n 50 --no-pager
sudo -u git-mirror /usr/local/libexec/git-mirror-health
```

[Health command](../scripts/mirror/check-health.py) exits nonzero for failed,
missing or older-than-fifteen-minute success records. Per-source state in
`/var/lib/git-mirror/<source-id>/status.json` retains last attempt, last successful
verification and a redacted error code. No outbound alert delivery is configured;
connect this check to Homelab monitoring before relying on broad unattended use.
Git errors are redacted because stderr can expose credential-bearing remote URLs.

Stop scheduling with `sudo systemctl disable --now git-mirror.timer`; if a run is
active, stop `git-mirror.service` as well. Preserve destination projects and keys.
For retirement, revoke the exact source/destination deploy keys after stopping the
worker. Never delete GitLab-only projects or edit unrelated access rules.

The [backup helper](../scripts/gitlab/backup-local.sh) includes a protected snapshot
of `/etc/git-mirror` in GitLab configuration exports. Application exports include
the mirrored repository. Worker code/units are maintained here; bare fetch caches
can rebuild. A fresh recovery must restore the OS user, correct key permissions,
SSH trust, reviewed mapping, units and exact GitLab application version before
resuming. Reconcile preserved destination refs instead of bypassing failures.

Backups currently share the VM disk. Independent recurring copies, full restore,
physical-host boot recovery and alert delivery remain separate work. The first
pilot backup/configuration export succeeded, and the configuration archive was
checked for the mirror keys and mapping. Do not commit those archives or secrets.

## Verification and next rollout

- First import and repeat sync: all three upstream branches matched destination
  object IDs; the source has zero tags. Fresh bare GitLab clone passed `git fsck`.
- A real scheduled timer run completed successfully after enabling the unit.
- Simulated SSH transport failure reported failure, retained the last-success
  timestamp and recovered on retry. Destination refs still matched upstream.
- Source key was denied another private GitHub repository; destination key was
  denied a non-mirror GitLab project. Temporary administrator token revocation
  was verified by a subsequent denied API request.
- Local integration tests cover repeat/update, binary objects, annotated tags,
  pull-ref exclusion, outage/retry, deletion preservation, atomic rejection of
  rewritten branches/tags, LFS refusal, mapping changes and low-space refusal.
  Run `python3 -m unittest discover -s tests -v`.

Next: observe pilot operation, connect stale/failure alerts, confirm owners and
exceptions, then choose credentials/discovery for a larger allowlist. Implement
and validate LFS/submodule handling for repositories that need it. Native GitLab
CI remains a separate stage; existing GitHub Actions workflows are unchanged.
