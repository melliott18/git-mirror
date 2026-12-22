# GitHub mirroring

The worker mirrors **46 explicitly approved repositories** from GitHub to
private GitLab projects. The [December 9 rollout](mirroring-rollout-2026-12-09.md)
covered 45 repositories. A December 12 addition brought the selection to 46.

GitHub is authoritative for each mirror. Push changes there first.
Keep GitLab-only projects outside `github-mirrors/<owner>/<repository>`.
The worker has no automatic discovery or enrollment step. Adding a source
requires a reviewed mapping and a dedicated key pair for each side. The
[example configuration](../configs/mirror/config.example.json) shows a
disabled entry. Keep the actual selection outside Git.

The [private Homelab deployment record](https://github.com/melliott18/homelab/blob/main/docs/runbooks/gitlab-mirroring.md)
owns deployed names, IDs and infrastructure evidence. Git Mirror owns the code
and policy here. The [expansion assessment](mirror-expansion-2026-12-09.md) records
the inventory and excludes release assets, metadata, external datasets and Pages
hosting from the Git-copy scope. GitHub issues/PRs/settings and Actions artifacts
are not Git objects; wikis require separate Git repositories.

## Scheduling and resources

The [calendar timer](../configs/mirror/git-mirror-dispatch.timer) starts a batch
at minute `00` of every hour (`OnCalendar=*-*-* *:00:00`, one-second accuracy,
no randomized delay). The [dispatcher](../scripts/mirror/dispatch.py) then starts
one [repository service](../configs/mirror/git-mirror@.service) at a time, oldest
attempt first. Every enabled repository gets at most one attempt per calendar
hour. A failure is recorded and the batch continues with the next repository.
The batch's hour is fixed when it starts, so an overrun does not restart finished
repositories. An active batch cannot overlap another batch; a missed hour waits
for the next top-of-hour trigger. A dispatcher start outside minute `00` is
skipped, including old-systemd reactivation after an overrun. The timer does not
start a catch-up batch at boot.

Only the batch starts at `:00`; later repositories follow in sequence. The worker's
global transfer lock also prevents overlap with a manual repository job.

- Every enabled repository gets the same hourly schedule, thirty-minute
  service deadline, 25-minute Git command timeout and two-hour freshness limit.
  There are no repository-specific schedule or timeout exceptions.
  The shared timeout allows slow transfers and cache rebuilds within one budget.
- Each job retains half-core CPU quota, 512 MiB memory, 64 tasks and low I/O
  priority. Git packing uses one thread and a 64 MiB window-memory budget.
- [Result recorder](../scripts/mirror/record-result.py) captures service failure,
  timeout/OOM outcome and cgroup memory peak. This accounts for the mirror job,
  not GitLab's separate Gitaly/database services or the whole VM.

The dispatcher has its own systemd state directory and enabled timer; after guest
startup it waits for the next top-of-hour batch. GitLab and the timers
returned after the [December 21 reboot](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-12-21-x570-board-reboot.md).
The old whole-batch timer is disabled. Old deployed files are retained only for
rollback with their matching older worker, not as an alternate current scheduler.

## Scope, credentials and preservation

[Worker](../scripts/mirror/sync.py) runs as an unprivileged OS account inside the
GitLab VM. It fetches bare objects without checking out or executing source code,
hooks or workflows. Source object inspection uses bounded binary batches.

Every GitHub repository uses a separate read-only deploy key over SSH/443; every
GitLab destination uses a separate write deploy key scoped to that project. Strict
SSH host-key checking is required. GitLab pushes use loopback SSH. Keys and live
private selection live under root-owned `/etc/git-mirror`, readable only by the
worker group. The owner's broad GitHub credential stays on the Mac. Temporary
administrator setup tokens must be revoked after provisioning and verification.

Every destination is private. CI is disabled by default. The documented
exception is [cshell](cshell-runner.md), which uses a dedicated project
runner and internal HTTPS. Shared runners remain disabled. Branch protection
allows the matching mirror key to push and disallows forced updates.
Provisioning preserves the source default branch, including `master` where used.
Source IDs, URLs and destinations are bound in local state; changing a binding
requires reconciliation. The worker cannot create or delete destination projects.

Only explicit branch and tag refs are copied; original Git object IDs remain
unchanged. GitHub pull-request refs and GitLab internal refs are excluded. Source
cache refs may be pruned/replaced. Destination pruning, forced branch updates and
replacement tags remain disabled. A stale destination ref blocks that repository
for review; a rejected divergent update is atomic. A failed fetch cannot push.
A 10 GiB free-space guard precedes each sync; it is not a disk quota.

No LFS pointers or submodules were found in the reviewed histories. The worker
continues to refuse LFS pointers until separate object transfer and fresh-checkout
validation are implemented. Copied submodule URLs would retain their upstream
locations; dependencies are not automatically enrolled. Periodic polling can miss
history removed between observations and is not a complete GitHub event archive.

## Review stale destination refs

A branch or tag that exists only on GitLab makes the worker report
`stale_destination_refs_require_review` **before pushing anything for
that repository**. This can hold back an unrelated update to its default
branch. The dispatcher continues with the other repositories. A freshness
alert instead measures time since the last successful sync.

1. Check the failed service and its status file using the [operating
   checks](#operation-and-rollback). Verify the configured source and
   destination and confirm that both sides are reachable with the intended
   credentials. Compare the full advertised branch and tag names and object
   IDs on each side. A failed fetch gives no basis for removing a ref.
2. For each destination-only ref, check for an upstream deletion or rename,
   an access change, or history that is still needed. Preserve any unique
   history before considering removal. Verify that a retired branch tip is
   reachable in the current upstream history. If it is missing or a tag
   differs, preserve the destination and investigate. Keep the names and
   evidence private.
3. Obtain approval for the exact remediation. Recheck both sides and the
   expected object ID immediately before any change. Stop if they differ.
   Do not enable automatic pruning, force updates or blanket deletion.
4. Let the next batch run or use the controlled retry below. Verify matching
   branch and tag IDs, a fresh successful result and healthy monitoring.
   Check that the dispatch timer is still enabled. Record any unresolved
   differences in the private operations record.

A rejected branch rewrite or retag also needs review. The worker uses an
atomic push, so a rejection prevents partial publication. Do not write an
independent commit on a mirror to resolve a difference.

## Failure alerts

[Health exporter](../scripts/mirror/check-health.py) checks each enabled source
using its own stale threshold. Homelab pulls numeric health through the existing
QEMU guest agent every minute; this adds no network listener, private-network
access grant or host-admin key to the worker. The host's Prometheus evaluates:

- `GitMirrorSyncFailed`: recorded failure persists five minutes.
- `GitMirrorStale`: no sufficiently recent success persists two minutes beyond
  that source's threshold.
- `GitMirrorMonitoringUnavailable`: collector failure, missing metrics or an
  overdue host collection persists three minutes.

Alerts use Homelab's existing owner-email receiver with recovery notifications,
plus its private monitoring UI. Source IDs identify repos without exporting private
names in metric labels. Map IDs through the private deployment record. Host-wide
power, Internet or monitoring loss cannot reliably notify through that same host;
independent outage monitoring remains separate. SMTP failure is visible in the
existing monitoring stack but cannot reliably email its own failure.

## Operation and rollback

Through Homelab's guest maintenance path, replacing SOURCE_ID with a listed numeric ID:

```sh
sudo systemctl status git-mirror-dispatch.timer
sudo systemctl status git-mirror@SOURCE_ID.service
sudo journalctl -u git-mirror@SOURCE_ID.service -n 50 --no-pager
sudo -u git-mirror /usr/local/libexec/git-mirror-health
```

The host collector is `git-mirror-collector.timer`. Per-repository state lives in
`/var/lib/git-mirror/<source-id>/status.json`; root-owned scheduling attempts live
in `/var/lib/git-mirror-scheduler/attempts.json`. Remote error details are redacted.

To pause all scheduling, stop/disable `git-mirror-dispatch.timer` and stop
`git-mirror-dispatch.service` to halt the batch. An active repo service can finish
or be stopped explicitly. To pause a repo, atomically set its
trusted config entry `enabled` to false and stop that repo's unit if necessary.
Pausing never deletes destination data or revokes unrelated credentials. Planned
long maintenance needs a targeted, time-limited monitoring silence.

For a manual retry, wait for the active batch and transfers to finish.
Pause the dispatch timer and confirm the dispatcher is idle before
starting just the affected unit. Restore the timer on success or failure
and verify the next scheduled time. The global lock rejects concurrent
transfers. Preserve projects, caches, configuration and keys during rollback.
Restore the matching worker, units and configuration together. Keep the
legacy whole-batch service disabled.

The [backup helper](../scripts/gitlab/backup-local.sh) includes protected mirror
keys/configuration in GitLab configuration exports, and application exports include
repositories. Bare source caches can rebuild. Recreate the OS user, permissions,
SSH trust, scheduler and services before resuming a restored deployment. Recover
GitLab with its compatible version and edition. Exports currently share the VM
disk: independent recurring copies and full restore remain separate work.

## Validation references

Run `python3 -m unittest discover -s tests -v` for local Git integration and
scheduler/health tests. They cover selected-repo isolation, disabled entries,
binary objects, annotated tags, scope, outage/retry, deletion preservation,
atomic force/retag rejection, mapping changes, LFS refusal, low space and fair
scheduling. Homelab owns Prometheus rule tests and live notification evidence.

GitHub documents [separate LFS transfer](https://docs.github.com/en/repositories/creating-and-managing-repositories/duplicating-a-repository).
GitLab [built-in pull mirroring](https://docs.gitlab.com/user/project/repository/mirror/pull/)
requires Premium/Ultimate; this CE deployment uses the external worker above.
