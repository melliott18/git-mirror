# cshell GitLab runner

Supplementary native GitLab CI for the private cshell mirror. The application
owns `.gitlab-ci.yml`, the `Dockerfile` `ci` target, tests, JUnit and development
packaging under [CSH-146](https://github.com/melliott18/cshell/issues/310).
Homelab owns the test VM, private connectivity and network restrictions. Existing
GitHub Actions are retained, including macOS and extended qualification jobs.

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
256 processes and no services, privileged mode, job Docker socket, or host mounts.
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
Set root-owned `network.env` beside it with
`CSHELL_GITLAB_HOST_ENTRY=hostname:tailnet-ipv4` for manager DNS.
Create an authentication token through GitLab's current project-runner workflow,
not a legacy registration token. Start with the runner paused and the service
disabled until private HTTPS and job network restrictions have been verified.
Do not store a GitLab admin token, GitHub key, maintenance SSH key or Tailscale
authentication key in a job environment or container mount.

Homelab must supply the `cshell-ci` Docker network and allow only private GitLab
HTTPS plus the needed public build traffic. Runner/job DNS or `extra_hosts`
must resolve the same certificate-validated private hostname. Never disable TLS
verification or expose GitLab publicly to make a job connect.

## Activation and rollback

After connectivity is verified, register the runner and validate the rendered
configuration. Enable CI for this project only and keep other mirrors unchanged.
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

## Current result

The project-only runner has been created paused and its private configuration
is staged on the existing VM. The manager remains disabled. CI is enabled only for the cshell project, with
shared/group runners disabled and keep-latest-artifacts off. A manually queued
pipeline for the reviewed application branch awaits enrollment/activation.
Private Tailscale tag enrollment and end-to-end GitLab execution are not yet
verified. Detailed infrastructure evidence
and remaining user action belong to Homelab's cshell CI record.

## References

- [Runner registration](https://docs.gitlab.com/runner/register/)
- [Docker executor](https://docs.gitlab.com/runner/executors/docker/)
- [Resource and image restrictions](https://docs.gitlab.com/runner/configuration/advanced-configuration/)
