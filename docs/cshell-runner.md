# cshell GitLab runner

Supplementary native GitLab CI for the private cshell mirror. The application
owns `.gitlab-ci.yml`, the `Dockerfile` `ci` target, tests, JUnit and development
packaging under [CSH-146](https://github.com/melliott18/cshell/issues/310).
Homelab owns the test VM, private connectivity and network restrictions. Existing
GitHub Actions are retained, including macOS and extended qualification jobs.

## Runner availability

The test VM hosts the only cshell project runner. At host boot, Homelab's
startup service checks available memory, networking and firewall rules before
starting the VM. The guest then starts `cshell-gitlab-runner.service`, which
connects to GitLab over [internal HTTPS](#internal-https).

An eligible push can create a pipeline after the [hourly mirror](mirroring.md)
updates GitLab. A push cannot wake a stopped VM. If a job stays pending,
check the runner in GitLab. For a stopped test VM, follow the
[private startup procedure](https://github.com/melliott18/homelab/blob/main/docs/runbooks/cshell-ci.md).
Keep CI jobs and runner credentials off the production VM.

## Execution contract

Use a project runner assigned only to the cshell mirror, locked, protected,
`run_untagged=false`, tag `cshell-homelab`, and maximum job timeout 5400 seconds.
Keep shared/instance and group runners disabled. Mirror wildcard protection
means all mirrored branches are protected: this is not a code-review gate.
Only owner-controlled default-branch pushes run automatically; a maintainer must
review a branch before starting it through the UI/API. Public fork refs and
GitHub PR merge refs are not imported. Never register this runner on public GitHub.

The [runner configuration](../configs/gitlab-runner/cshell.toml.example) admits
only the administrator-provisioned toolchain image, one job, 2 CPUs, 2 GiB RAM,
a hard 256-task limit for build UID 10001 and no services, privileged mode, job Docker socket, or host mounts.
The runner manager alone owns Docker access and its authentication file. Its
[service](../configs/gitlab-runner/cshell-gitlab-runner.service) adds a 256 MiB
manager cap. The VM remains the trusted execution boundary; this is not a
hostile-code runner. Root capabilities needed by the checkout/artifact helper
must be validated separately from the non-root build image.

Provision `cshell-ci:bookworm-v1` from the reviewed application Dockerfile's `ci`
target. Record the source SHA and image ID. The source baked into `/work` is not
used: GitLab clones each job into its own workspace. No registry is required.
Keep the image restricted to this single project; `pull_policy=never` fails if
it is missing. Administrators must update the image for dependency/Dockerfile
changes; bump the image version in both repos together when changing its contract.
Pull the matching runner and helper images before using the `never` pull policy.

Credentials must stay in root-owned mode-0600 `/etc/cshell-gitlab-runner/config.toml`.
For a new runner, obtain the authentication token through GitLab's project-runner
workflow. Start with the runner paused and the service disabled until private
HTTPS and job network restrictions have been verified.
Do not store a GitLab admin token, GitHub key, maintenance SSH key or Tailscale
authentication key in a job environment or container mount.

The process bound uses the supported `[runners.docker.ulimit]` `nproc` setting.
It counts Linux tasks for the real UID, including any other same-UID processes
on the guest; it is not a per-container cgroup PID quota. Keep manual UID-10001
test workloads separate from CI runs. The root checkout/artifact helper is not
subject to this UID limit; it retains the configured CPU/RAM limits. Runner
19.6 ignores a `pids_limit` key, so the earlier template entry was removed after
live inspection. Never infer runtime enforcement merely from TOML parsing.

## Internal HTTPS

Keep the existing GitLab HTTPS URL and certificate verification. Use the
internal IPv4 address from the [private Homelab runbook](https://github.com/melliott18/homelab/blob/main/docs/runbooks/cshell-ci.md)
for both mappings below. Replace the placeholders outside Git.

- **Manager** — Set `CSHELL_GITLAB_HOST_ENTRY=GITLAB_PRIVATE_HOST:INTERNAL_IPV4`
  in root-owned `/etc/cshell-gitlab-runner/network.env`. The service passes
  this value to Docker with `--add-host`.
- **Helper and build containers** — Set
  `extra_hosts = ["GITLAB_PRIVATE_HOST:INTERNAL_IPV4"]` under `[runners.docker]`
  in `config.toml`. These containers do not inherit the manager's host mapping.

Homelab restricts the `cshell-ci` Docker network to GitLab HTTPS and the
required public build traffic. Keep remote access to GitLab over Tailscale.
Leave GitLab's external URL, runner registration and token unchanged. Never
expose GitLab publicly or disable TLS verification to make a job connect.

For a migration, pause the runner, let active work finish and stop the manager.
Apply both mappings and the updated unit, reload systemd and preserve the
Homelab firewall dependency. With the runner VM disconnected from Tailscale,
restart the manager and resume the runner. Verify a reviewed pipeline checks
out the expected commit and uploads its logs, JUnit report and package over the
internal connection. Check remote GitLab access separately. If verification
fails, pause and drain the runner, restore the previous mappings, unit and
Homelab network rules, reconnect and recheck access. Retire the runner VM's
Tailscale enrollment only after the checks pass.

## Activation and rollback

After connectivity is verified, register the runner and validate the rendered
configuration. Use the GitLab UI or the scoped
[state helper](../scripts/gitlab-runner/set-cshell-runner-state.rb) to pause/resume;
the helper calls GitLab's update service to notify the runner queue. A direct
model update alone can leave the work-poll cache unchanged. Enable CI for this project only and keep other mirrors unchanged.
Publish the application branch upstream, allow the existing mirror worker to
transfer it, then lint and run the reviewed SHA manually. A mirror branch must
never receive independent GitLab commits. Verify a successful real job, a
failed report, artifact upload, container cleanup and runner reconnection before
declaring the pipeline operational. The application gate packages a development
binary; it does not deploy a service or publish an application container.

To pause: pause the project runner in GitLab, drain/cancel its job, then stop and
disable `cshell-gitlab-runner.service`. Do not stop Docker or other test workloads.
Revoke the project-runner token when retiring it; preserve application logs and
needed artifacts. Remove only task-owned resources after checking they are idle.
Do not use a global Docker prune. GitHub CI and hourly mirroring remain available.

Job artifacts expire after seven days. Disable GitLab's keep-latest-successful-
artifacts setting for this project if seven-day retention is intended as a bound.
Monitor VM disk and GitLab artifact storage; no disk quota or independent backup
is established by an expiration setting. The default GitLab job token reaches
only its existing allowed projects; do not expand cross-project access.

## Qualification fixture

After a full application pipeline succeeds, run the operator-only
[failure probe](../configs/gitlab-runner/failure-probe.yml) as a GitLab pipeline
configuration override against the same reviewed application revision. On the
qualified GitLab 19.6 installation, an administrator supplies this YAML as
`content:` to `Ci::CreatePipelineService#execute` through `gitlab-rails runner`;
this is an internal maintenance interface, not a normal UI/API config field. Set
`CSHELL_ARTIFACT_JOB_ID` to its successful `linux-regression` job and
`CSHELL_ARTIFACT_COMMIT` to its full SHA. Do not replace the application's tracked
CI configuration or create independent commits in its GitLab mirror.

The probe uses its own short-lived job token to download that job's artifact
archive over verified HTTPS. It checks the aggregate JUnit, package source SHA
and binary checksum, then confirms the hard `nproc` limit and deliberately exits
through the report wrapper with an underlying status of 23. Expected acceptance
is a **failed** pipeline with a retained failed JUnit/log and artifact-verification
JSON, and no `unexpected-success.txt`. A green result is not acceptance. This
fixture is a maintenance check, not a recurring application test.

## December 21 internal network verification

The main pipeline at `065addb05bf61158c81904d6906f9e8a4b620e01` passed
with the runner VPN stopped. All three JUnit suites passed. The package
matched the earlier successful run on that commit. The helper and build
containers used the internal address with the original HTTPS hostname.
After removing the runner's Tailscale enrollment and client, a cold start
verified automatic reconnection and a successful container HTTPS check.
The runner VM returned to its original powered-off state at the end of that
check. See [runner availability](#runner-availability) for the current policy.

## December 11 qualification

The initial qualification used Tailscale on the runner VM. The manager service
was enabled and HTTPS checks passed from the guest, helper and build containers.
CI was enabled only for cshell, with shared/group runners disabled and
keep-latest-artifacts off. Two full application pipelines passed; the second
followed a clean manager restart and used the corrected hard `nproc` bound.
Runtime inspection confirmed the intended non-root user, CPU/RAM limits and
absence of a job Docker socket. Detailed private evidence belongs to Homelab.

Application source `b764b8bf30eeeaefdae2c6e51a94ccf86f547237` passed all three
aggregate gates (499.9 seconds), 3,950 runtime cases and 113 harness tests with
one existing platform skip. Successful artifacts expire after seven days.
The [application integration record](https://github.com/melliott18/cshell/blob/main/docs/tickets/CSH-146-homelab-ci.md)
documents the subsequent automatic default-branch run.

The separate qualification probe retrieved the successful archive using its own
short-lived job token, verified source/binary identity, and deliberately failed
with an underlying exit 23. GitLab retained its failed JUnit/log and verification
JSON; the following marker step did not execute. All job containers were removed
and the runner remained online. The expected red qualification pipeline is not
an application regression.

## References

- [Runner registration](https://docs.gitlab.com/runner/register/)
- [Docker executor](https://docs.gitlab.com/runner/executors/docker/)
- [Resource and image restrictions](https://docs.gitlab.com/runner/configuration/advanced-configuration/)
