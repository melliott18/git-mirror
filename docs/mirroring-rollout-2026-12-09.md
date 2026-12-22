# All-repository mirror rollout

December 9, 2026, America/Los_Angeles. The owner approved all 45 reviewed GitHub
repositories, including the nine README-only repositories. **All 45 were enabled**
in the existing GitLab VM; no additional VM, memory allocation or network grant
was needed. At deployment every destination was private with CI and shared runners disabled.
The [service runbook](mirroring.md) owns current operation; the
[private Homelab deployment map](https://github.com/melliott18/homelab/blob/main/docs/runbooks/gitlab-mirroring.md)
contains source/destination IDs and infrastructure evidence.

## Calendar alignment after review

The owner subsequently requested a batch at the top of each hour. The deployed
calendar timer starts at `:00`; one dispatcher drains all 45 repositories serially
with a fixed batch-hour boundary. Failed repositories do not stop later jobs.
Missed triggers are not replayed immediately at boot; late reactivation is skipped. Six scheduler cases and
ten Git/health integration tests passed (16 total); live propagation evidence
is recorded on the merged PRs. The earlier interval schedule below is superseded.

The first calendar batch started at 22:00:00 Pacific on December 9 and finished
at 22:02:03. All 45 repository attempts succeeded. The merged Git Mirror main
commit `d7702fc` was verified in GitLab after its 22:00:11 success; the companion
Homelab merge was verified after its 22:02:01 success. Both destination main SHAs
matched GitHub. This acceptance covers those original PR merges; newly published
calendar follow-up commits remain eligible for the next scheduled batch.

## Schedule revision after rollout

The owner subsequently selected hourly mirroring for all 45 repositories, with
no special schedule or timeout treatment. Current settings are 3600-second
intervals, 7200-second stale thresholds, 1800-second service deadlines and
1500-second command timeouts for every repo. The two instance-specific timeout
overrides were removed. Failure and recovery alerts remain enabled. The shared
time budget retains room for slow transfers or cache rebuilds. Earlier import
measurements and acceptance below remain historical evidence. All 45 live
configuration entries and effective unit timeouts were verified, with no instance
overrides. Health remained clear and the deployed dispatcher's hourly deadline
boundary check passed without resetting the live ledger. All 13 local tests
passed; a complete elapsed hourly cycle was not awaited.

## Initial implementation

The original whole-batch timer is disabled. A dispatcher starts one oldest-due
repository at a time, with a separate systemd unit and time budget for every source.
Ordinary repos are due every five minutes; the two large histories every fifteen.
The serial queue can delay a due job. Failure retries consume only the failed
repo's interval/budget, leaving other repos eligible. The worker retains a
half-core CPU quota, 512 MiB memory cap, a 10 GiB disk-space guard and no destructive
ref replacement. Bounded object batches replace per-blob Git subprocesses.

Each source has a read-only GitHub deploy key, each destination a project-scoped
GitLab write key. Correct default branches and wildcard branch protection were
verified. A temporary administrative setup token was revoked and subsequent API
access was denied. No broad GitHub credential was copied onto the server.

Homelab collects numeric source-ID health through the existing QEMU guest agent,
then evaluates failure, stale-success and collector-loss rules in Prometheus.
Existing owner-email routing supplies firing and recovery notifications. No
SMTP secret, new listener or private-network access grant was needed in GitLab.

## Acceptance

- Forty-two additional ordinary repositories passed five staged batches; the two
  largest imported individually. Together with the existing pilot, all 45 passed
  independent GitHub-versus-GitLab comparisons: **543 branches and two tags**.
- Source default branches, private visibility, disabled CI/shared runners and
  matching deploy-key protection passed API verification for all 45 projects.
- The large imports took approximately 96 and 52 seconds. Cgroup peaks were about
  514 MiB under the configured 512 MiB cap; both units completed. These are job
  measurements, not total Gitaly/database or all-workload resource benchmarks.
  During one large import the observed OOM-kill count was zero and guest available
  memory exceeded 11 GiB. No allocation increase was applied.
- Separate fresh bare clones of both large destinations passed `git fsck --full`;
  their temporary verification copies were removed.
- Thirteen local integration/scheduling/health tests passed. They verify safe
  outage/retry, atomic rejection of rewritten refs, disabled and selected-source
  behavior, stale/failure detection, failure persistence during retries and fair
  due selection. Prometheus rule tests and configuration validation passed.
- A synthetic failure using reserved test source ID 0 traversed the actual rule
  and owner-email route. Firing and resolved emails were verified in the inbox;
  the test metric was removed. No real repository was deliberately broken.

All 45 also completed a successful scheduler-dispatched pass. Final monitoring
reported zero failed/stale sources and a healthy collector. A new application and
configuration backup completed; archive inspection confirmed all repositories,
all 45 enabled configuration entries and 90 repository keys. Secret contents were
not exposed. See the private deployment continuation for detailed evidence.

Physical-host reboot, long-term soak, independent recurring backups and a complete
GitLab restore remain separate. Local backup exports share the VM disk. Polling
mirrors do not preserve every transient GitHub event.

## Remaining boundaries

Only this approved owner inventory is enabled; future repositories need enrollment.
LFS pointers still stop the worker until explicit object transfer is implemented.
No LFS/submodules were found in the reviewed histories. Releases/assets, GitHub
metadata, Pages hosting, external datasets and unpushed local changes remain
outside scope. GitLab-native CI was not enabled by mirroring.

The [original rollout](https://github.com/melliott18/git-mirror/pull/1)
and [calendar follow-up](https://github.com/melliott18/git-mirror/pull/2)
merged. The [current runbook](mirroring.md) covers later enrollment and
the project-specific CI exception.
