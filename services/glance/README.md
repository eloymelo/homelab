# Glance

Config-driven homepage dashboard with widgets for bookmarks, container
status, server stats and feeds.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8095 | TCP | Web UI |

## Setup
```bash
cp .env.example .env
mkdir -p config assets
docker compose up -d
```

The compose file declares `env_file: .env`, so the container will not
start if that file is missing, even when it has nothing in it.

## Notes
- The read-only Docker socket mount is what powers the
  `docker-containers` widget. Remove it if you do not use that widget.
- `config/glance.yml` and `config/home.yml` are a sanitized example: a
  service monitor, container list, server stats, feeds, weather and
  bookmarks. The live dashboard has more pages (media and finance) that
  aren't included.
- `server-stats` reads CPU temperature from a named sensor
  (`k10temp-pci-00c3` on a Ryzen). Find yours with `sensors`, or remove
  the line.
