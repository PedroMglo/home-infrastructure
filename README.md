# Home Assistant isolated laboratory

Workload repository for the sysworkspace domestic infrastructure module.
Use `sysworkspace home lab plan|start|status|stop|backup|restore`; mutations require
`--execute`. `restore` also requires the exact `--backup` archive. Direct interface:
`python3 lab.py ACTION`. No automatic startup or systemd unit.

The pinned official 2026.10.4 image runs rootless, on an internal network, with
127.0.0.1:18123 as its only published endpoint; 2 CPUs, 2 GiB and no USB devices,
host sockets, host networking or privileged mode. Port conflicts fail rather than
selecting an unexpected endpoint. Startup is gated by a disposable probe that
checks localhost forwarding and denied IPv4 LAN/Internet and IPv6 Internet egress.
This is a UI/configuration lab; Matter, Thread, Zigbee and LAN discovery are not
represented as working here. Minimal YAML intentionally omits default_config and
automatic discovery/cloud integrations. Coordinates are neutral lab placeholders,
not inventory of the home.

Image updates require an explicit lab.json review and new digest. The command
never follows a mutable stable tag. The seed is only copied when no runtime YAML
exists; later YAML edits are private project data and are not silently replaced.
The lab stays stopped after delivery. `status` is an explicit runtime query.

Private state lives in .state/config (including possible future auth/database
files). Inventory schema 1 lives in .private/devices.json. Backups are local 0600
archives plus checksum/image metadata in backups/. They contain sensitive data;
keep them private, use encryption for any off-machine copy, and never commit them.
Backup/restore require a stopped container. Restore validates paths, types,
checksums and image, stages extraction, and creates an automatic pre-restore backup.
A backup from a different image is refused rather than silently migrating data.

To remove the lab: stop it, identify its exact labelled container/network using
lab.py constants, retain/export private backups, then remove only those resources
and this project as an explicit cleanup. Never use system prune. Other Podman and
Docker workloads are outside this repository's scope.

Official reference: https://www.home-assistant.io/installation/linux/
