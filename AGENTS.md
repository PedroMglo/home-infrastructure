# Home infrastructure workload

This repository owns Home Assistant application code, initial configuration and
private workload data. Host units, global configuration, packages, firewall and
VPN changes belong to sysworkspace and require its versioned workflow.

main is production; dev owns tests and experiments in a separate worktree.
Never switch the running production checkout to dev. Never copy private production
data into dev. Development uses localhost:18124, subnet 10.204.0.0/24 and isolated
networking; production retains localhost:18123, subnet 10.203.0.0/24 and the
explicitly approved connected profile. Preserve the legacy resource identities.
Keep .state, .private, backups, authentication, addresses, inventory IP/MAC and
credentials out of Git. Keep native hooks and YubiKey signatures enabled.

No privileged/host networking, inbound LAN/Internet exposure, host policy changes
or unreviewed device passthrough. Production must stay running after safe checks.
Any disruptive networking activation needs a concrete plan, backup, recovery and
explicit approval. Preserve all user settings and other workloads. Autostart is
managed only through the versioned sysworkspace user unit, not a competing script.
Run the dev suite against production code before promoting production changes.
