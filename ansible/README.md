# One-command rebuild (Ansible)

This playbook takes the server from a fresh Debian 13 install back to the full setup:
packages, storage pool, NVIDIA, Docker, remote access, the restore from restic, every service,
backups and updates. It follows the rebuild guide step by step, runs from the Mac over SSH, and is
safe to run again: finished steps are skipped.

## Before the first run

These happen before Ansible can reach the server.

1. BIOS: Core Performance Boost off, Restore on AC Power Loss on, Secure Boot off, Wake-on-LAN on.
2. Install Debian 13 with the backup drive **unplugged**: hostname `athens`, empty root password,
   user `eloy`, guided LVM on the NVMe only, no software selected.
3. At the console: `sudo apt install -y openssh-server`, then plug the backup drive back in.
4. On the Mac, clear the old host key and copy your SSH key:

   ```bash
   ssh-keygen -R your-server-ip
   ssh-copy-id eloy@your-server-ip
   ```

5. On the Mac, install Ansible and the two collections it uses:

   ```bash
   brew install ansible
   cd ansible
   ansible-galaxy collection install -r requirements.yml
   ```

6. Copy the two example files and fill in this machine's values (both are ignored by git):

   ```bash
   cp inventory.example.yml inventory.yml
   cp host_vars/athens.example.yml host_vars/athens.yml
   ```

## Run it

```bash
ansible-playbook site.yml -K
```

`-K` asks for your sudo password. Then it asks four secrets, all hidden and never stored in the
repo. Press Enter to skip one you don't need on this run:

| Prompt | Used for |
|---|---|
| restic password | `/etc/restic/password`, only if it doesn't exist yet |
| cloudflared token | The tunnel service, only if it isn't installed |
| Samba password | The `eloy-home` share, only if the user isn't set |
| Tailscale auth key | Joining the tailnet; without one, run `tailscale up` by hand |

It stops to ask twice, before anything that can't be undone:

- before **erasing** the SATA SSDs that join the pool (type `erase`). It checks first that each one
  is a SATA disk with the serial in `host_vars`, so the USB backup drive can never be picked;
- before **restoring** a snapshot. It picks the newest one that holds your home and shows its date and
  size. Choose another with `-e restic_snapshot=<id>`.

It reboots by itself when needed: for the NVIDIA driver, the backup drive's USB quirk, and the
gaming groups. The restore takes hours (702 GiB took 2 h 27 min); leave the terminal open.

At the end it prints the steps left to do by hand.

## The parts, in order

Each part is also a tag, so `--tags docker` runs only that part.

| Tag | What it does |
|---|---|
| `base` | Full upgrade on the first run, base packages, time sync |
| `storage` | SATA SSDs into the LVM pool, swap volume removed, root grown, zram |
| `cpu` | `cpu-limit.service` (energy preference `power`) |
| `shell` | zsh, Oh My Zsh, Powerlevel10k and plugins |
| `nvidia` | Driver from NVIDIA's CUDA repository, reboot |
| `docker` | Docker, the address pool, NVIDIA Container Toolkit, GPU test |
| `remote_access` | Tailscale and cloudflared, installed and joined |
| `backup_drive` | USB quirk, mount by UUID, checks for the restic repository |
| `restore` | Snapshot into `~/staging`, folders moved home, Hugging Face CLI, owner report |
| `system_configs` | restic setup, power monitor and smartd alerts, from the old `/etc` in staging |
| `networking` | AdGuard first, fallback DNS, Samba, Wake-on-LAN |
| `services` | Media folders, Kiwix books and timer, `up-all.sh`, Nextcloud AIO, model files |
| `gaming` | Steam, Moonshine, GE-Proton, proton-cachyos (off with `install_gaming: false`) |
| `maintenance` | Timeshift (asks before deleting old snapshots) and unattended upgrades |

Two parts only run when asked for:

| Tag | When |
|---|---|
| `nextcloud_files` | After Nextcloud AIO's setup wizard: fixes the restored files' owner, rescans, keeps PHP's allowed clients off |
| `enable_backups` | The very last step, after `~/staging` is deleted: nightly restic timer and the first backup |

## What stays manual

- The router's DNS (both fields set to the server), and approving the exit node and route in the
  Tailscale admin console.
- Nextcloud AIO's setup wizard; then `--tags nextcloud_files`.
- qBittorrent's WebUI password, the Radarr and Sonarr searches, Jellyfin's library scan.
- The Powerlevel10k wizard at your first login, and the MesloLGS NF fonts on the Mac.
- PES 2021 and F1 25: their installers run in a VNC window, see the guide.
- Starting llama-swap (it's on the skip list on purpose).

## Notes

- `up-all.sh` is written from `up_all_skip` in `host_vars`, so change the skip list there, not on
  the server.
- The playbook keeps `~/staging` until you delete it; `enable_backups` refuses to start while it's
  there, so its leftovers never land in a snapshot.
- The playbook is checked (syntax, `ansible-lint` at the production profile, its expressions on
  sample data) but hasn't run on a real rebuild yet. The least certain parts are the Steam license
  answers given ahead of time (`steam/question`) and the first Moonshine start. If a step fails,
  finish it as in the guide and run the playbook again.
