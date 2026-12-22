# Git Mirror

Git Mirror copies **46 approved GitHub repositories** to private GitLab
projects. Push reviewed changes to GitHub. At the top of every hour,
one [mirror batch](docs/mirroring.md) processes the selection in sequence.
New repositories require explicit enrollment. GitLab-only projects stay
outside the mirror namespace and have no automatic outbound copy.

[GitHub Actions](docs/runner-pilot.md) runs trusted jobs on a separate
runner VM. GitLab CI is disabled on mirrors by default. The
[cshell project runner](docs/cshell-runner.md) is the exception.

If a push has not appeared in GitLab, check the last successful sync.
Deleting a branch upstream can block updates to that entire project.
Follow the [stale ref procedure](docs/mirroring.md#review-stale-destination-refs)
before changing a destination.

## Start here

- [Shared project registry](https://github.com/melliott18/homelab/blob/main/docs/reference/projects.md) and
  [workflow](https://github.com/melliott18/homelab/blob/main/docs/reference/project-workflow.md) cover ownership and handoffs. Private Homelab access is required.
- [Project state](PROJECT_STATE.md) lists recent checks and remaining work.
- [Mirroring and CI plan](docs/plan.md) describes scope, topology and rollout.
- [GitLab deployment](docs/gitlab-deployment.md) covers configuration, backups and recovery.
- [Agent guide](AGENTS.md) explains maintenance and cross-project responsibilities.
- [Decisions](docs/decisions/README.md) and [results](docs/logs/README.md).

## Related project

[Homelab](https://github.com/melliott18/homelab) owns the physical host, VM
provisioning, network boundaries, storage, and independent backup destination.
Its local checkout is normally `../homelab`; read its `AGENTS.md` and
`PROJECT_STATE.md` before host work. The repository is private and requires access.

This project owns GitLab configuration, mirroring policy and automation, runner
configuration, CI migration, and service-level recovery procedures. Keep the
repositories separate with explicit cross-references for now. A Homelab submodule
is undecided; no submodule has been added.

This repository is public. Keep credentials, raw API/host output, private repository
names and workflow contents in ignored `local/` storage or appropriate private
Homelab records. Publish only reviewed summaries.
