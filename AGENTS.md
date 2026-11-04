# Home infrastructure workload

This repository owns only the isolated Home Assistant laboratory and its data.
Host/Fedora configuration belongs to sysworkspace; project runtime/data do not.
Keep .state, .private, backups, authentication, IP/MAC inventory and credentials out
of Git. Keep native signing and hooks. Never use privileged/host networking,
change host firewall/routes/VPNs, enable autostart or touch other workloads.
Start is manual and must pass isolation checks. Leave the lab stopped after tests.
