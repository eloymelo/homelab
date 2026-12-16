# Restic Backups and Healthchecks.io

Nightly deduplicated backups of the whole home directory and `/etc` to an
external drive, with a dead-man's switch that alerts if a run is missed or
fails. System snapshots with Timeshift sit on the same drive.

## Initialise the repository, first time only
```bash
sudo mkdir -p /media/backup/restic-repo
sudo restic init --repo /media/backup/restic-repo
```

Store the resulting password in a password manager immediately, and in
one that does **not** run on this server. The repository is unrecoverable
without it, and a vault hosted on the server is gone exactly when you need
the password. It must never appear in this repo, in a script committed
here, or in any documentation.

## The backup drive
Mount by UUID with `nofail`, so a missing drive doesn't block boot, and a
short device timeout:

```
UUID=<uuid> /media/backup ext4 defaults,nofail,x-systemd.device-timeout=10s 0 2
```

```bash
sudo mkdir -p /media/backup
sudo systemctl daemon-reload
sudo mount /media/backup
```

If the drive has no partition table and ext4 was written to the raw
device, use the whole disk's UUID.

### USB enclosures with a JMicron bridge
The JMS578 (`152d:0578`) misbehaves under UAS. Force plain
`usb-storage`:

```bash
echo 'options usb-storage quirks=152d:0578:u' | sudo tee /etc/modprobe.d/jmicron-no-uas.conf
sudo update-initramfs -u     # Debian; on Fedora: sudo dracut -f
sudo reboot
cat /sys/module/usb_storage/parameters/quirks        # 152d:0578:u
sudo dmesg | grep -i usb-storage                     # Quirks match for vid 152d pid 0578
```

Replace the ID with your bridge's, from `lsusb`. JMicron bridges also
often report a placeholder serial (`0123456789ABCDEF`), so their
`/dev/disk/by-id` names can collide; use UUIDs.

## Secrets live in root-only files
```
/etc/restic/              700 root
├── backup.sh             700
├── excludes              600
├── healthcheck.url       600
└── password              600
```

The password file is written by hand (paste from the password manager
into `nano`), never echoed on the command line where it would land in the
shell history.

## Healthchecks.io
Create a check with a period of 1 day and a grace time that covers the
longest run (the first run after a restore re-reads everything, see
below). Copy its ping URL into `/etc/restic/healthcheck.url`. That URL
contains a UUID which acts as a bearer token for the check, so treat it as
a secret.

## What gets backed up
Everything under the home directory and `/etc`, minus an exclude file.
Backing up the whole home rather than a list of folders means new services
are covered automatically, and compose files come along with their data.

`/etc/restic/excludes`:

```
# Secrets used to operate the backup
/etc/restic/password

# Steam: re-downloadable game files and caches (prefixes and saves ARE backed up)
/home/titan/.local/share/Steam/steamapps/common
/home/titan/.local/share/Steam/steamapps/downloading
/home/titan/.local/share/Steam/steamapps/shadercache
/home/titan/.local/share/Steam/steamapps/temp
/home/titan/.local/share/Steam/steamapps/workshop
/home/titan/.local/share/Steam/compatibilitytools.d

# Rebuildable caches
/home/titan/.cache
/home/titan/.npm/_cacache
/home/titan/.vscode-server

# Re-downloadable media, models and downloads
# (the Kiwix library gets its own one-copy mirror instead, see services/kiwix)
/home/titan/kiwix/data
/home/titan/media/movies
/home/titan/media/tv
/home/titan/media/downloads
/home/titan/downloads
/home/titan/models
```

Docker named volumes are not under the home directory and are not backed
up. Services whose data lives in named volumes (Nextcloud AIO's database,
for example) are set up fresh on a rebuild; only their files come back.

## Example backup script
An example for `/etc/restic/backup.sh`, not a copy of the script in use.
Adapt the paths, UUID and hostname. The important parts are the guards
before anything runs, and the failure ping:

```bash
#!/usr/bin/env bash
set -uo pipefail

repo=/media/backup/restic-repo
password=/etc/restic/password
excludes=/etc/restic/excludes
healthcheck=/etc/restic/healthcheck.url
backup_uuid=<uuid-of-the-backup-filesystem>
log=/var/log/restic-backup.log
export HOME=/root RESTIC_REPOSITORY=$repo RESTIC_PASSWORD_FILE=$password

hc_url=$(<"$healthcheck")
ping() { curl -fsS -m 10 --retry 5 -o /dev/null "$hc_url${1:-}" || true; }
fail() { echo "$(date -Is) ERROR: $*" >> "$log"; ping /fail; exit 1; }

mountpoint -q /media/backup || fail "backup drive not mounted"
[[ "$(findmnt -nr -o UUID -T /media/backup)" == "$backup_uuid" ]] \
  || fail "unexpected filesystem at /media/backup"

dry=(); [[ "${1:-}" == "--dry-run" ]] && dry=(--dry-run)
echo "$(date -Is) Starting restic backup ${dry[*]}" >> "$log"
restic backup "${dry[@]}" /home/titan /etc \
  --exclude-file="$excludes" --host <hostname> --tag daily >> "$log" 2>&1 \
  || fail "restic backup exit $?"

echo "$(date -Is) Backup completed." >> "$log"
if [[ ${#dry[@]} -eq 0 ]]; then ping; fi
```

The two guards matter: if the drive isn't mounted, `/media/backup` is an
empty folder on the root filesystem, and a backup there would silently
fill root.

## systemd service and timer
`/etc/systemd/system/restic-backup.service`

```ini
[Unit]
Description=Back up the server with restic
RequiresMountsFor=/media/backup

[Service]
Type=oneshot
Environment=HOME=/root
ExecStart=/usr/bin/bash /etc/restic/backup.sh
```

`Environment=HOME=/root` is mandatory. Without it restic fails with
`unable to open cache: unable to locate cache directory`.

`/etc/systemd/system/restic-backup.timer`

```ini
[Unit]
Description=Daily restic backup

[Timer]
OnCalendar=*-*-* 03:00:00
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl daemon-reload
sudo /etc/restic/backup.sh --dry-run
sudo systemctl enable --now restic-backup.timer
systemctl list-timers restic-backup.timer --no-pager
```

`Persistent=true` means a run missed while the machine was off fires on
the next boot rather than being skipped silently.

To start a run by hand without tying up the terminal (a oneshot `start`
otherwise waits for the whole backup):

```bash
sudo systemctl start --no-block restic-backup.service
sudo tail -f /var/log/restic-backup.log
```

## After a restore, the first backup is slow
Every restored file has a new inode, so restic reports `0 unmodified` and
re-reads everything: about 40 minutes for 640 GiB here. It writes almost
nothing new, because the data deduplicates against the snapshot you
restored from. The next run takes seconds again.

## Verification
```bash
systemctl list-timers restic-backup.timer --no-pager
sudo tail -n 15 /var/log/restic-backup.log
sudo restic -r /media/backup/restic-repo -p /etc/restic/password snapshots --compact --latest 3
sudo restic -r /media/backup/restic-repo -p /etc/restic/password check
```

`--latest 3` shows the newest three per host and path set, so snapshots
from older hostnames still appear.

## Restore into a staging folder
Restore into a separate folder, then move what you need into place. That
keeps the new system's own files (fresh shell config, new SSH keys) from
being overwritten, and leaves the old `/etc` available as a reference.

```bash
tmux new -s restore
sudo restic -r /media/backup/restic-repo -p /etc/restic/password snapshots --compact
sudo restic -r /media/backup/restic-repo -p /etc/restic/password restore <ID> \
  --target /home/titan/staging --exclude-xattr security.selinux
```

- `--exclude-xattr` exists on `restore` in current restic (0.17 and
  later). `security.selinux` skips Fedora's SELinux labels when restoring
  a Fedora snapshot onto Debian.
- A Wine attribute (`user.wine.sd`) on one Steam prefix folder may be too
  big for ext4 and fail with "no space left on device". Harmless.
- If the drive is mounted read-only, add `--no-lock`.

Then move the visible folders in (`-n` never overwrites), and only the
hidden folders you actually want:

```bash
sudo bash -c 'mv -n -- /home/titan/staging/home/titan/[!.]*/ /home/titan/'
sudo bash -c 'cd /home/titan/staging/home/titan && mv -n -- .config .local /home/titan/'
```

`mv -n` skips a folder that already exists instead of merging it, so check
`ls -A ~` first. Restic restores each file's original owner; never
`chown -R` the whole home afterwards. Check read-only instead:

```bash
sudo find /home/titan -path /home/titan/staging -prune -o \
  \( ! -user titan -o ! -group titan \) -printf '%u:%g %P\n' |
  awk -F'[ /]' '{print $1, $2}' | sort | uniq -c | sort -rn
```

Container-owned folders show up there, and that's expected (see
[lessons.md](lessons.md)).

Delete the staging folder before the first real backup, or its leftovers
land in the next snapshot. Everything in it is still in the snapshot you
restored from.

## Retention
Currently none, by choice: every snapshot is kept, and nightly runs only
add what changed. Revisit when the drive passes about 80%. When you do,
mind two traps:

- `forget` groups by host **and** paths. Snapshots taken with a different
  path list, or under an older hostname, form their own groups and survive
  a policy that looks like it covers them. `--group-by host` merges paths.
- Protect snapshots you want to keep forever with a tag and
  `--keep-tag keep`.

```bash
sudo restic -r /media/backup/restic-repo -p /etc/restic/password forget \
  --host <hostname> --group-by host \
  --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --keep-tag keep \
  --dry-run
```

Drop `--dry-run` and add `--prune` only after reading what it would
delete.

## System snapshots with Timeshift
Restic covers the home directory and `/etc`; Timeshift covers the rest of
the system, so a broken update can be rolled back. It uses rsync mode on
the same backup drive and excludes everything restic already has.

```bash
systemctl is-active cron || sudo apt install -y cron
sudo apt install -y timeshift
```

`/etc/timeshift/timeshift.json` (the relevant keys):

```json
{
  "backup_device_uuid" : "<uuid-of-the-backup-filesystem>",
  "do_first_run" : "false",
  "btrfs_mode" : "false",
  "schedule_monthly" : "true",
  "schedule_weekly" : "true",
  "schedule_daily" : "true",
  "schedule_hourly" : "false",
  "schedule_boot" : "false",
  "count_monthly" : "3",
  "count_weekly" : "4",
  "count_daily" : "7",
  "exclude" : [
    "/home/titan/**",
    "/root/**",
    "/var/lib/docker/**",
    "/var/lib/containerd/**"
  ]
}
```

```bash
sudo timeshift --create --comments "Baseline after rebuild"
sudo timeshift --list
```

The first `--create` installs `/etc/cron.d/timeshift-hourly`, which runs
the daily, weekly and monthly checks. A baseline takes about 30 seconds
and 5 GB. When rebuilding, delete any `timeshift` folder an older install
left on the drive first.

## Reading the backup drive from macOS
macOS cannot read ext4. Skip macFUSE, which needs Recovery Mode and
reduced security. Use anylinuxfs, which works through a microVM and needs
no kernel extensions:

```bash
brew tap nohajc/anylinuxfs
brew install anylinuxfs
sudo anylinuxfs list                # must be sudo, or the filesystem shows as Unknown
sudo anylinuxfs mount /dev/diskN    # whole disk, no partition suffix

brew install restic
mkdir -p ~/restic-restored
sudo restic -r /Volumes/diskN/restic-repo restore <ID> \
  --target ~/restic-restored --include "/path/inside/backup"
sudo chown -R $(whoami) ~/restic-restored
```
