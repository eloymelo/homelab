# Scrutiny

Web dashboard for disk SMART data, with history. Alerts go through
smartd instead, see [docs/disk-health-alerts.md](../../docs/disk-health-alerts.md).

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8080 | TCP | Web UI and API |

## Setup
List your disks and put one line per disk under `devices:`:

```bash
lsblk -d -o NAME,SIZE,MODEL,TRAN
mkdir -p ~/scrutiny/{config,influxdb}
docker compose up -d
```

## Notes
- `SYS_RAWIO` lets smartctl talk to the disks; `SYS_ADMIN` is needed for
  NVMe drives.
- USB drives usually work (smartctl detects most bridges as `sat`); some
  enclosures don't pass SMART through at all.
- Device letters can change between boots. If a disk is missing from the
  dashboard after a reboot or a hardware change, check `lsblk` against
  the list.
