# Git mirroring and local CI plan

The [project state](../PROJECT_STATE.md) records the latest checks.
The [service runbook](mirroring.md) defines the deployed selection,
schedule, retry procedure and alert behavior.

## Outcomes

1. Mirror branches, tags and reachable Git history from explicitly selected
   GitHub repositories to private GitLab projects.
2. Host GitLab-only repositories separately, with no automatic publication
   to GitHub.
3. Run trusted jobs locally and preserve existing GitHub pull request checks.
4. Establish independent recovery for repositories, application state,
   configuration and credentials. A complete restore remains unverified.

## Ownership and topology

| Component | Operating responsibility |
| --- | --- |
| Host, virtualization, networking, power and shared capacity | Homelab provisions and monitors the infrastructure. |
| Private GitLab VM | Git Mirror maintains GitLab, its database, CI coordination and artifacts. |
| Mirror worker in the GitLab VM | Git Mirror maintains explicit source mappings and scoped transfers. |
| GitHub Actions runner VM | Homelab controls guest startup. Git Mirror owns the runner configuration. |
| cshell test VM | Homelab controls startup and network access. Git Mirror maintains the dedicated project runner. |
| Independent recovery | Homelab owns storage placement. Git Mirror owns exports, retention and restore tests. |

The [October assessment](assessment-2026-10-14.md) and
[sizing recheck](gitlab-sizing-2026-10-14.md) describe the original proposals.
The [December deployment](gitlab-deployment.md) superseded those budgets.
A general-purpose GitLab runner would require its own sizing and trust review.

## Mirroring policy

Push reviewed branches to GitHub. The worker copies branch and tag object
IDs from the approved source into `github-mirrors/<owner>/<repository>`.
Only configured entries participate. A repository inventory can inform a
review but cannot add a source automatically.

For a new source, review the destination, default branch, credentials,
reachable history, import size and any dependencies. Use separate scoped
keys, pin SSH identities and confirm that the private destination accepts
only the intended updates. Record the actual mapping privately. Verify
the source and destination refs, a fresh clone and the next scheduled run.

The worker rejects Git LFS pointers until a separate object transfer and
checkout test are available. Check submodule dependencies individually.
GitHub issues, review history, release assets, Actions artifacts and
settings need separate archival decisions. A wiki has its own repository.

The hourly worker never prunes destination refs. Review [destination-only
refs](mirroring.md#review-stale-destination-refs), divergent branches and
changed tags before attempting a correction. Polling can miss history
removed between batches, even when every scheduled check passes.

## Local CI

### Existing GitHub workflows

The [pilot workflow](runner-pilot.md) merged and passed on the local
runner. GitHub still handles scheduling, checks and results. Before moving
another job, review its triggers, runner labels, OS, tools, permissions,
service dependencies, secrets and artifact retention. Validate each
registration separately and preserve hosted jobs that require a different OS.

### Native GitLab CI

The [cshell runner](cshell-runner.md) handles the only CI-enabled mirror.
Eligible default-branch updates can trigger a pipeline after mirroring.
Keep CI configuration upstream. Independent commits to a mirror would
break the one-way update path. GitLab pipeline results do not supply
GitHub pull request status checks automatically.

For future GitLab-only jobs, define the pipeline in the owning project.
Review triggers and runner access independently of repository enrollment.

### Execution boundaries

- Keep runner VMs separate from GitLab, backups, and privileged host maintenance.
  Jobs receive no host-admin key, mirror credential, or broad tailnet identity.
- Start with one concurrent job per runner and bounded CPU, RAM, disk, duration,
  cache, logs, and artifact retention. Coordinate capacity across runner VMs.
- Prefer clean disposable job environments. Containers are not a sufficient trust
  boundary for hostile code; Docker daemon access or privileged execution can
  compromise the runner VM. VM network restrictions must remain effective.
- Start with reviewed owner-controlled revisions. Public fork PRs stay on hosted
  CI or a separately designed disposable runner pool with no sensitive access.
- Separate deployment credentials and privileged hardware/kernel tests from
  routine unit tests. Do not run arbitrary repository code on the hypervisor.
- A Linux VM cannot replace macOS jobs; inventory platform requirements first.

## Backup and availability

The [backup procedure](gitlab-deployment.md#recovery-and-upgrades) creates
local exports. Verify a recurring independent copy of repository and
database data, required artifacts, configuration and separately protected
secrets. Test restoration to a separate target with the matching GitLab
version and edition. Include a fresh clone, a GitLab-only repository,
private access, background jobs, scheduler health and runner access in
the acceptance checks. Coordinate any outage test with Homelab.

## Rollout and acceptance

| Milestone | Evidence and remaining checks |
| --- | --- |
| GitHub runner | [Default-branch cutover](runner-pilot.md) passed. Recheck registration health before maintenance. |
| GitLab | [Deployment](gitlab-deployment.md#acceptance) passed private access and Git checks. |
| Mirroring | [December 9 rollout](mirroring-rollout-2026-12-09.md) and hourly propagation passed. Use the [current selection](mirroring.md) for operations. |
| Native CI | [cshell qualification](cshell-runner.md#december-11-qualification) and [internal HTTPS](cshell-runner.md#december-21-internal-network-verification) passed. Verify the new link after the next host boot. |
| Recovery | Independent recurring backups and a full isolated restore remain open. |

## Project relationship

Keep this repository and [Homelab](https://github.com/melliott18/homelab) as sibling
checkouts with reciprocal README/agent-guide links. Homelab owns its operational
issues and infrastructure evidence; this project owns service behavior and CI.
A future `services/git-mirror` submodule could pin a deployment revision. It would
retain independent history and require explicit updates; it would not merge this
repository's history into Homelab. This decision remains deferred.

## References

Official documentation reviewed October 14, 2026:

- [GitLab installation requirements](https://docs.gitlab.com/install/requirements/)
- [GitLab Linux package](https://docs.gitlab.com/install/package/)
- [GitLab repository mirroring](https://docs.gitlab.com/user/project/repository/mirror/)
- [GitLab pull mirroring](https://docs.gitlab.com/user/project/repository/mirror/pull/)
- [GitHub Git and LFS mirroring](https://docs.github.com/en/repositories/creating-and-managing-repositories/duplicating-a-repository)
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [GitHub self-hosted runners](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners)
- [GitHub runner security guidance](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners)
- [GitLab compute minutes](https://docs.gitlab.com/ci/pipelines/compute_minutes/)
- [GitLab CI migration](https://docs.gitlab.com/ci/migration/github_actions/)
- [GitLab runner security](https://docs.gitlab.com/runner/security/)
- [GitLab backups](https://docs.gitlab.com/administration/backup_restore/backup_gitlab/)
- [Git submodules](https://git-scm.com/docs/gitsubmodules)
