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
automatic discovery/cloud integrations. Home name, coordinates and regional settings are managed privately in the UI;
the seed does not override them.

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

HTTP settings are managed by Home Assistant under Settings > System > Network.
After migration, remove the obsolete `http:` YAML block from existing runtime
configuration and restart the lab. The seed omits it. Container port 8123 is
published only on host localhost:18123 by lab.py, independently of these UI settings.
Reference: https://www.home-assistant.io/integrations/http/#migrating-from-yaml

## Set your home location

Open http://127.0.0.1:18123 and go to Settings > System > Home information
(called General in some versions). Fill in the home name, location and regional
settings there. Use the home/zone editor to position the house marker and radius.
The native Map dashboard is available at http://127.0.0.1:18123/map.
Do not edit zone.home through the generic entity settings panel or add a fake
unique_id: it is a special built-in zone. Private .storage settings are preserved
and never committed. Map tiles are loaded by the browser and may need Internet
access even though the laboratory container itself has no external egress.
