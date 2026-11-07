# Home Assistant isolated laboratory

Workload repository for the sysworkspace domestic infrastructure module.
Use `sysworkspace home lab plan|start|status|stop|backup|restore`; mutations require
`--execute`. `restore` also requires the exact `--backup` archive. Direct interface:
`python3 lab.py ACTION`. No automatic startup or systemd unit.

By default the pinned official 2026.10.4 image runs rootless, on an internal network, with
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
and never committed. In this Home Assistant version map tiles are fetched by the server. The isolated
profile blocks those requests, so a circle without streets is expected until
Internet access is explicitly enabled. The earlier browser-only explanation was
incorrect.


## Private postal address

Open http://127.0.0.1:18123/casa-lab/casa (Casa in the sidebar). Fill in street,
number, floor, postal code, locality, municipality and country. Values are private
Home Assistant input_text state, not YAML seed values or Git content. The seed
initialization copies only missing declared files and preserves existing data.
The postal address does not automatically move zone.home. Use the GPS editor to
set the marker; postal-to-GPS geocoding would require an explicitly approved
external service. No full address is sent to a geocoder by this configuration.

## Explicit network profiles

The default is `network_profile: isolated` (also when omitted from lab.json).
`connected` is prepared as an opt-in alternative: rootless bridge with outbound
Internet **and LAN** access, while the web interface remains bound only to
127.0.0.1:18123. It does not change host routes, VPNs, firewall or autostart.
Internet requests follow the host's existing routing/VPN policy. This is not an
Internet-only firewall and it is not a guarantee of reachability or leak testing.

Switching profiles is an explicit operation, not automatic reconciliation:
stop the exact labelled lab, create a private backup, remove only its stopped
container and its now-unused labelled network, change lab.json, and start the lab.
The new profile is checked before activation; on failure stop/remove only the new
lab resources, restore the previous lab.json and recreate the previous profile.
Never replace the network while attached workloads exist or use prune. Do not
activate connected mode without the user's approval of the outbound access.

Met.no, Radio Browser and Google Translate TTS need Internet access. They may be
added by onboarding even though the YAML seed omits automatic cloud integrations.
A service/entity count is not itself an error. Backup and Shopping list can remain
local. In the isolated profile, keep cloud entries disabled through the native UI
if retries are unwanted; do not delete private config-entry storage manually.

Connected startup refuses to proceed unless the observed IPv4 route uses proton0
and the IPv6 route uses Proton or an observed blocking path. This is a snapshot,
not a full leak test; the host VPN/kill switch remains responsible during runtime.

A local startup automation initializes only unknown postal-address helpers to
empty strings; it preserves values already restored by Home Assistant. No
geocoding or automatic GPS update is performed.


## Validated configuration (2026-11-07)

lab.json currently selects connected mode, explicitly authorized for map tiles
and weather. The web port remains localhost-only, and a recorded comparison found
host IPv4/IPv6 routes and rules unchanged across the transition. Map tiles fetched
successfully and streets rendered in the authenticated browser. The Casa form
rendered with six initially empty postal fields. GPS remains managed by Home
Assistant's native home-zone editor. No postal address is included in source.

The first transition hit a false busy-port result caused by recent TCP connections;
the port preflight now uses SO_REUSEADDR while still refusing an active listener.
A private pre-transition backup and local transition journal support recovery.
Checks: Home Assistant check_config, local HTTP, localhost binding, fourteen unit
tests and Ruff. This does not certify every integration or guarantee all future
VPN/provider behavior. The host VPN/kill switch remains essential during runtime.
