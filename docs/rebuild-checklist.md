# Quick Rebuild Checklist

> The [Ansible playbook](../ansible/README.md) runs this order automatically, from the Mac over SSH.

The order that has worked cleanly after a fresh OS install, most recently
on Debian 13 (December 2026). Deviating from it tends to reproduce the
exact problems listed in [troubleshooting.md](troubleshooting.md). Fedora
differences are in [os-base-setup.md](os-base-setup.md).

## Before you start
- The backup drive's restic password, and the Healthchecks.io ping URL,
  stored **outside** the server, in a password manager that doesn't run on
  it. A password vault hosted on the server can't help you rebuild that
  server.
- A static DHCP reservation in the router for the server's MAC address, so
  its LAN IP doesn't move.
- The backup drive unplugged during the OS install, so it can't be picked
  as an install target.

## Order
1. Install the OS minimal: no desktop, nothing in the software selection.
   Then, at the console, install `openssh-server` and continue over SSH.
   See [os-base-setup.md](os-base-setup.md).
2. Time sync, base packages and the shell.
3. Storage: join the extra SSDs to the root volume group **by serial
   path**, replace the swap partition with zram.
4. NVIDIA driver with kernel headers, Docker, and the NVIDIA Container
   Toolkit. See [docker-install.md](docker-install.md).
5. Backup drive: USB quirk if needed, `/etc/fstab` by UUID with `nofail`,
   restic password file. See [restic-backups.md](restic-backups.md).
6. Restore the newest snapshot into a **staging folder**, not over your
   home. Move the visible folders in, then only the hidden ones you need.
7. Check ownership read-only. Never run `chown -R` on the whole home; the
   exceptions are listed in [lessons.md](lessons.md).
8. Bring up the stacks with `up-all.sh`, which skips the services you
   start by hand. See [docker-install.md](docker-install.md).
9. DNS: AdGuard first, then the router's DHCP DNS (both fields) to the
   server, then a fallback for the server itself. See
   [os-base-setup.md](os-base-setup.md).
10. Tailscale, then the Cloudflare tunnel. See [tailscale.md](tailscale.md)
    and [cloudflare-tunnel.md](cloudflare-tunnel.md).
11. Samba and Wake-on-LAN. See [samba.md](samba.md).
12. Media: library and category folders, qBittorrent saving mode,
    Unpackerr. See the [qBittorrent](../services/qbittorrent/) and
    [Unpackerr](../services/unpackerr/) READMEs.
13. Steam, Moonshine and Proton. See [game-streaming.md](game-streaming.md).
14. Disk health alerts. See [disk-health-alerts.md](disk-health-alerts.md).
15. Unattended security updates and Timeshift.
16. Reboot test: no failed units, every service active, the backup drive
    mounted read-write, all containers up.
17. Last: delete the staging folder, then enable the restic timer and let
    the first run complete. See [restic-backups.md](restic-backups.md).

## A restore is not the same as a working system
After every restic restore, expect to check ownership, recreate
runtime-only folders (media library and download category folders), fix
paths that differ between distributions, and re-link anything that lived
outside the backed-up paths (`/usr/local/bin` scripts, `~/.steam` links).
Budget time for all of it.
