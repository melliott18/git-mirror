# Project state

December 21, 2026. Homelab enabled guarded autostart for the
[cshell test VM](docs/cshell-runner.md#runner-availability) and started it
through the same service. The runner reconnected to GitLab. A temporary
container using the job image reached GitLab over verified HTTPS. All six
restricted paths remained blocked. This check did not run a new pipeline or
reboot the physical host. Confirm runner availability after the next host boot.
The [private runbook](../homelab/docs/runbooks/cshell-ci.md) update depends
on Homelab's local `feature/cshell-production` branch.

Earlier December 21. The [cshell runner](docs/cshell-runner.md#internal-https)
reaches GitLab over internal HTTPS. A full main pipeline passed with the
runner VPN stopped. After its retirement, a cold start confirmed automatic
runner reconnection and certificate validation. The VM was returned to its
original off state. GitLab retains remote Tailscale access.
[Private verification record](../homelab/docs/logs/2026-12-21-cshell-internal.md).

December 11: supplementary cshell native GitLab CI is active on its dedicated
project runner. Private enrollment, real checkout/test/artifact uploads and
manager restart/reconnection pass. The separate expected-failure probe also
verified HTTPS artifact download, retained failed JUnit/logs and cleanup. The final full rerun used the corrected,
live-verified hard build-UID task limit. Application integration remains in a
draft PR; automatic main runs begin after merge and hourly mirroring.
[Runner contract and qualification](docs/cshell-runner.md),
[application task](https://github.com/melliott18/cshell/issues/310).

December 9 calendar revision: the mirror batch now starts at the top of every
hour and drains all 45 repos serially, with no per-repo schedule exceptions.
The Homelab foundation and both original GitLab PRs are merged. The 22:00 Pacific
calendar batch completed all 45 repos by 22:02:03; both original merged main SHAs
were verified in GitLab. Follow-up calendar publication is eligible next hour.
Scheduled propagation evidence is recorded on the original PRs.
[Current operation](docs/mirroring.md). Earlier interval/draft notes are historical.

December 9 merge review: the Homelab foundation is merged through
[homelab#53](https://github.com/melliott18/homelab/pull/53); the infrastructure
[homelab#52](https://github.com/melliott18/homelab/pull/52) and application
[git-mirror#1](https://github.com/melliott18/git-mirror/pull/1) are reviewed for
integration into main. All 13 application tests passed. Hourly propagation
acceptance will be recorded on both PRs after merge. Earlier draft/stacking
notes below describe publication before this review.

December 9 publication: GitLab and hourly mirroring changes are pushed to
`feature/gitlab-mirroring` in [draft PR #1](https://github.com/melliott18/git-mirror/pull/1),
targeting `main`. Infrastructure/monitoring is in the private companion
[homelab#52](https://github.com/melliott18/homelab/pull/52), stacked on its published
management-desktop foundation. Earlier local-only statements describe the rollout
before publication; unrelated working-tree edits remain excluded.

December 9 schedule revision: all 45 mirrors now share an hourly interval,
a two-hour stale threshold and identical timeout budgets. Repository-specific
exceptions were removed at the owner’s request. [Current policy](docs/mirroring.md).

December 9 full rollout: all 45 owner-approved GitHub repositories are enabled
with separate repository jobs and a serial fair scheduler. All 543 branches and
two tags match; both large destinations passed fresh-clone integrity checks.
Owner-email firing and resolved alerts are verified. Destinations remain private
and CI disabled; no destructive ref updates or new VM/network grants. See the
[rollout record](docs/mirroring-rollout-2026-12-09.md) and [service runbook](docs/mirroring.md).
All reviewed code/docs are local commits; independent recovery and native GitLab CI
remain separate. Earlier review/pilot snapshots follow.

December 9 expansion review: all 45 owned GitHub repositories were inspected
across reachable branch/tag history. No LFS/submodules or mandatory exclusions
were found; nine README-only repos are optional exceptions. Two large histories
need separately qualified imports, and GitHub-only assets need separate archival.
Per-repository scheduling and failure alerts precede bulk enablement. See the
[assessment and private inventory link](docs/mirror-expansion-2026-12-09.md).
Only the existing pilot is enabled; this review changed no credentials or services.
Review records are committed locally, not published.

December 9 mirroring update: the existing private CI pilot is now copied from
GitHub to private GitLab every five minutes. All three branch tips match; fresh
clone integrity, outage/retry and a scheduled run passed. Scoped deploy keys
limit access to the pilot; destination CI is disabled. No deletions or forced
replacement. LFS repositories stop for separate transfer setup. See the
[mirror service record](docs/mirroring.md) and its private Homelab deployment
link. Expansion, monitoring alerts, independent recovery and native GitLab CI
remain follow-up. Homelab deployment issue #51 is closed after the owner reported
completing login and changing the root password. New commits remain local.

Earlier deployment and planning snapshots follow.

December 9 deployment update: GitLab CE 19.6.3 is installed in the dedicated
8-vCPU / 16-GiB / 120-GiB Ubuntu VM. Application readiness and authenticated
Git clone/push/tag checks passed. Dedicated Tailscale enrollment, owner-only
HTTPS/SSH policy and private HTTPS are configured and verified from the owner
Mac. The owner reports completing first login and changing the initial root
password on December 9; deployment acceptance is complete. Detailed verification and recovery limits are in the deployment record.
Mirroring and a native GitLab runner remain follow-up work. See
[application deployment](docs/gitlab-deployment.md) and
[homelab#51](https://github.com/melliott18/homelab/issues/51) for acceptance and
remaining work. Infrastructure and recovery evidence belong to the private
Homelab runbook. Earlier recommendations below are historical, not current
provisioning status. Reviewed changes are committed locally; unrelated existing
working-tree edits remain separate.

December 9 update: Homelab verified the owner's 128 GB RAM upgrade. The October
memory-capacity blocker below is superseded. GitLab and mirroring remain planned;
this inspection did not provision or start services. Recommended initial GitLab
allocation: **8 shared vCPU, 16 GiB RAM, 120 GiB expandable SSD-backed disk**.
Retain the existing 4 GiB GitHub runner and plan a separate 4 GiB GitLab runner,
initially one job each. The existing GitHub runner was stopped at inspection;
its October CI success does not establish current availability.

Homelab's `PROJECT_STATE.md` owns current allocations and the full host budget.
The sibling checkout is required for local access; [Homelab](https://github.com/melliott18/homelab)
is private. The upgrade makes GitLab plus local CI feasible without the earlier
memory-constrained GitLab trial. Still agree finite workload limits, preserve host
headroom, and validate CPU/I/O behavior; assigned vCPUs share physical cores.
Independent backups, restore, private access and startup recovery remain required.
[GitLab's current baseline](https://docs.gitlab.com/install/requirements/) is
8 vCPU/16 GB. These recommendations are not deployed resource reservations.

This update is committed locally; the matching private Homelab capacity record
is also local on its working branch, not yet published. Existing uncommitted
October assessment/cutover edits remain separate. Earlier dated context follows.

Updated October 14, 2026, America/Los_Angeles.

The owner requested a 24/7 GitLab VM on the Homelab server, one-way copies of
GitHub repositories subject to exceptions, separate GitLab-only private projects,
and local CI that does not depend on hosted compute-minute allowances. The owner
selected the GitHub runner first, using the private project identified in Homelab.
The isolated runner VM is deployed; see [pilot status](docs/runner-pilot.md).
GitLab and mirroring remain future work.

## Design direction

- GitLab Free in a dedicated Ubuntu VM; an outbound scheduled worker mirrors
  GitHub branches, tags, reachable history, and separately transferred LFS objects.
- GitLab-only projects are outside the mirror namespace and worker permissions.
- Local GitHub Actions runners preserve existing workflows and PR checks during
  migration. Local GitLab Runner supports GitLab-only projects and fully local CI.
- Runners execute in separate VMs from GitLab and host administration. Public
  untrusted contributions require a separate disposable execution design.
- Sibling repositories with reciprocal documentation; submodule decision deferred.

See the [plan](docs/plan.md) and [dated assessment](docs/assessment-2026-10-14.md)
for VM proposals, pilot selection, validation criteria, and open decisions.

## Completed assessment

October 14 read-only inspection found 30.28 GiB host RAM, at least 23.35 GiB
available across the preceding sampled 24 hours, and 1.19 TiB free disk space.
Existing container limits still permit more peak demand than a combined GitLab
and runner allocation can accommodate; reconcile workload budgets before rollout.

The GitHub scan covered 44 owned repositories and found 14 default-branch workflow
files in eight repositories. Recommended pilot: the private TypeScript project
identified in Homelab's private CI inventory. Begin with a 2-vCPU/4-GiB runner,
then a 4-vCPU/8-GiB GitLab trial; defer the separate GitLab runner until validation.
The runner allocation is now deployed; the GitLab allocation remains a proposal.
Both projects now contain reciprocal
links, and detailed private evidence remains outside this public repository.

## Ownership and recovery dependencies

[Homelab](https://github.com/melliott18/homelab) owns server/VM/network/storage
changes. Read `../homelab/AGENTS.md` and `../homelab/PROJECT_STATE.md` before host work.
Its existing recovery and host-autostart work must be coordinated with GitLab;
local snapshots on the same physical disk do not provide independent backups.

## Next steps

1. Validate and merge the pilot workflow, then observe normal job/resource behavior.
2. Confirm GitHub owner scope and repository exceptions; inspection visibility is
   not authorization to mirror every accessible organization or collaborator repo.
3. Define private hostname/access, scoped credentials, backup destination,
   deletion/force-push behavior, and runner trust boundary before deployment.
4. Reconcile peak workload memory budgets before adding GitLab or another runner.

Repository visibility and branch protection remain unchanged. Infrastructure and
pilot workflow changes are recorded separately from the initial assessment.
