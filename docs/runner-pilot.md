# GitHub runner pilot

The private pilot workflow merged on October 14, 2026. Its first push to
the default branch passed on the registered local runner. GitHub job
metadata confirmed both the runner and merge revision. The
[private validation record](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-10-14-github-runner.md)
holds the workflow identity and verification details.

## Validation and scope

The pilot retained the existing quality checks and tool versions. A
deliberately failing test produced a failed GitHub job. The first run exposed
a missing dependency, `libatomic1`, which the installation now includes.
The runner reconnected after its VM restarted. A clean job and checks of
network restrictions passed afterward.

The pilot uses local package storage and disables checkout credential
persistence. GitHub still schedules jobs, records checks and stores logs.
The persistent runner is limited to trusted source. Keep unreviewed fork
contributions off this VM.

## Startup and recovery

Homelab verified a [guarded start on December 9](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-12-09-selected-workloads.md),
then enabled [guarded startup at host boot](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-12-17-vm-autostart.md)
on December 17. The host service checks available memory, the memory
guard and the firewall before starting the network and VM. Keep native
guest autostart disabled to preserve those checks.

The [December 21 host reboot](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-12-21-x570-board-reboot.md)
restored both GitHub runner listeners. Check each registration for active
work before stopping the shared VM. A listening runner alone does not
establish that a new workflow passed.

Use the [private runner runbook](https://github.com/melliott18/homelab/blob/main/docs/runbooks/github-runner.md)
for access, admission limits, maintenance and rollback. Apply the
[runner service limits](../configs/github-runner/resources.conf) to the
registered service inside its guest. Monitor disk and cache growth and
protect registration credentials separately. Independent recovery remains
unverified.
