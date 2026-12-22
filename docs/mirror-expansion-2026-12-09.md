# GitHub mirror expansion assessment

December 9, 2026, America/Los_Angeles. At review time the private pilot
was the only enabled entry and passed a read-only health check. The
[subsequent rollout](mirroring-rollout-2026-12-09.md) records the approved
selection and results. The complete source list, private names and deployed
capacity observation are in the [private Homelab review](https://github.com/melliott18/homelab/blob/main/docs/reference/git-mirror-expansion-2026-12-09.md).
The [worker runbook](mirroring.md) owns current application behavior.

## Findings and proposed scope

The owner inventory contains **45 repositories: 18 public and 27 private**.
There are no forks, archived or disabled repositories in the snapshot. Every
repository has reachable Git history; nine zero-KiB metadata entries are actually
README-only repositories with one commit. They are optional low-value exclusions,
not empty repositories. Default recommendation: include all owned repos unless
the owner chooses these exceptions; no permanent exclusion is required by the
technical findings.

All advertised branches and tags were fetched into temporary local bare caches.
Reachable history covers 543 branch tips and two tags, totaling **1.65 GiB of
fetched Git objects**. No canonical LFS pointers, LFS attribute rules, submodule
configuration or historical gitlinks were detected. The current worker's LFS
refusal should remain in place for future content. Every refspec batch is below
its 64,000-byte guard. Nine repositories default to `master`; provisioning must
preserve each source default rather than assume the pilot's `main`.

Proposed rollout: keep the pilot, then add 33 other substantive repositories in
small batches after the worker changes below. Import the two largest repositories
separately with measured resource/time budgets. Include the nine README-only repos
unless explicitly excluded. The private matrix records all names and dispositions.
These categories total 45 and are recommendations, not deployed selections.

## Special handling

- The two largest histories account for most Git storage, with committed generated
  outputs, evidence or vendored archives. Qualify first imports under the worker's
  resource limits. Do not rewrite source history or discard files incidentally.
- Several repositories have many branches (up to 160). The conservative worker
  stops a repo when an upstream deletion leaves stale destination refs. Establish
  an explicit review/recovery process for branch retirement; do not enable blind
  pruning or force updates as an expansion shortcut.
- One repository has two draft releases with six assets totaling **864.2 MiB**, beyond
  its Git history. Git mirroring does not archive these release assets or metadata.
- The GitHub Pages repository can be mirrored as source, without moving its hosting,
  domain or deployment settings. A data-analysis repository references BigQuery;
  external cloud datasets are outside the Git copy.
- Keep all destinations private and GitLab CI disabled. Existing workflow files
  are copied as data; this expansion does not migrate tests or grant runner access.
- Both linked infrastructure/application checkouts contain unpublished deployment
  work. GitHub mirrors cannot preserve commits or ignored files that were never
  pushed. Publication and independent recovery remain separate tasks.

## Changes needed before bulk enablement

The current systemd unit gives the **whole serial batch four minutes**, while
individual Git commands time out after 120 seconds. Move to per-repository time
budgets/scheduling, initially with one active transfer, so a slow or failing repo
cannot repeatedly starve later entries. Batch/stream object inspection instead
of starting a Git process for each small blob on every poll. Connect failed/stale
health to actual alerts. Retain least-privilege source/destination credentials,
source IDs, explicit mapping and no destructive destination changes.

The observed guest has space for this dataset; no new VM allocation is indicated.
Use roughly 20 GiB as an initial planning allowance for source caches, destination
repos, seven daily exports and overhead, then measure actual growth. This is not
a guaranteed maximum; release assets, GitLab metadata and independent recovery
need separate accounting. Mac fetch times do not establish VM performance under
its current half-core/512-MiB worker limits.

## Evidence and limits

Owner-only connector pagination and paginated REST metadata matched all 45 IDs.
All 45 Git-history scans and release metadata queries completed. An initial local
CLI flag incompatibility was corrected before successful release-query retries.
Thirteen wiki-enabled repos exposed no accessible wiki Git refs; this does not
prove wiki content is absent through every permission path.

No repository code, workflows, hooks or builds ran. Temporary inspection caches
were deleted; user checkouts and the running mirror were unchanged. The scan
covers observed reachable branch/tag history, not PR-only/unreachable history,
unpushed local work, ignored files, external datasets or a full secret audit.
Private raw observations/checksums remain ignored locally; the curated inventory
is sufficient to review the proposed expansion with authorized Homelab access.

GitHub documents [separate LFS transfer](https://docs.github.com/en/repositories/creating-and-managing-repositories/duplicating-a-repository).
GitLab describes [repository mirroring](https://docs.gitlab.com/user/project/repository/mirror/)
as copying branches, tags and commits. No new mirroring or credential policy was
applied during this assessment. Changes to the review records remain local until
published through the repository workflow.
