# Project state

**December 21, 2026.** All 46 enabled mirrors reported healthy after
the approved review of stale destination branches. The hourly dispatcher
remained enabled. This was a point-in-time check. For a blocked update
follow the [stale ref procedure](docs/mirroring.md#review-stale-destination-refs).
Names and operational evidence stay in the
[private Homelab record](https://github.com/melliott18/homelab/blob/main/docs/runbooks/gitlab-mirroring.md).

## Current operation

- **Mirrors.** Push to GitHub first. An hourly batch updates explicitly
  selected private GitLab destinations in sequence. Future repositories
  need review and enrollment. GitLab-only code stays separate.
  [Selection, monitoring and retry](docs/mirroring.md).
- **GitHub Actions.** The initial workflow merged and its default-branch
  push passed on the self-hosted runner. Both registered listeners returned
  after the December 21 reboot. [Runner evidence](docs/runner-pilot.md).
- **GitLab CI.** Only the cshell mirror has native CI enabled. The project
  runner reached GitLab over internal HTTPS and passed a full default-branch
  pipeline. After removal of its VPN client, the runner reconnected on a
  guest cold start. The later guarded startup check brought it online again
  without running a new pipeline. [Availability and verification](docs/cshell-runner.md).
- **GitLab access.** Owner access remains private. The December 21 host
  reboot restored GitLab readiness and timers before the internal CI link
  was added. [Deployment and recovery](docs/gitlab-deployment.md).

## Outstanding checks

1. After the next scheduled host reboot, verify the internal HTTPS listener,
   the cshell runner connection and a reviewed pipeline with artifact upload.
2. Establish recurring independent backups and test recovery on a separate
   target. Local exports share the GitLab VM disk. Include GitLab-only code
   in the restore check.
3. Before adding a source or workflow, review storage growth, job trust and
   capacity with Homelab. Keep private project details out of this repository.

See the [plan](docs/plan.md) for responsibilities and acceptance criteria
and the [dated records](docs/logs/README.md) for the original assessments,
deployment and rollout.
