# October 14 GitLab sizing recheck

At 17:34 PDT on October 14, 2026, a read-only review revisited the
[initial capacity assessment](assessment-2026-10-14.md) after another
guest started. The combined guest and container limits could exceed
available host memory. A quiet sample could not establish room for
continuous operation.

The proposal kept GitLab in a dedicated VM, CI in a separate guest and
initial imports serial. The review recommended resolving peak demand
through additional memory or agreed workload limits before provisioning.
It did not change any allocations or enable a service.

The [December deployment](gitlab-deployment.md) followed a capacity
upgrade and superseded the October proposal. Current sizing and workload
admission belong to Homelab. The [original private assessment](https://github.com/melliott18/homelab/blob/main/docs/logs/2026-10-14-gitlab-sizing.md)
retains the measurements and alternatives.
