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

## Theme
The default theme, **Paper**, is a warm paper-and-ink palette with a
terracotta accent. Widget titles and page tabs use Literata, a serif
self-hosted from `assets/fonts` (SIL Open Font License, see
`LITERATA-OFL.txt`), so the browser makes no request to Google Fonts.
The theme picker also offers a light version and the previous Catppuccin
Mocha.

| File | Purpose |
|---|---|
| `config/glance.yml` | Theme colours and presets, pages |
| `assets/paper.css` | Fonts and small style tweaks |

Glance themes take HSL values (`hue saturation lightness`). To match
another palette, convert its hex colours to HSL.

## Notes
- The read-only Docker socket mount is what powers the
  `docker-containers` widget. Remove it if you do not use that widget.
- `config/home.yml` is a sanitized example: services monitor split into
  Infra / Media / Tools & AI tabs, containers, server stats and AdGuard
  DNS stats in one group, a Healthchecks backup panel, weather, releases
  and shortcuts. The live dashboard has more pages (study, writing, media,
  finance) that aren't included.
- The DNS and Backups widgets read credentials from `.env`:
  `ADGUARD_USER`, `ADGUARD_PASSWORD`, and `HC_API_KEY` (a **read-only**
  Healthchecks API key).
- Reddit refuses requests from home servers with a 403 (JSON and RSS
  alike), so the built-in `reddit` widget shows an error. Read the
  subreddit as RSS through [Redlib](../redlib/) instead, with RSS turned on
  there:

  ```yaml
  - type: rss
    title: r/selfhosted
    limit: 8
    collapse-after: 5
    cache: 30m
    feeds:
      - url: http://your-server-ip:8082/r/selfhosted.rss
  ```
  Several subreddits combine into one feed with `+`, for example
  `/r/linux+debian+selfhosted.rss`.
- `server-stats` reads CPU temperature from a named sensor
  (`k10temp-pci-00c3` on a Ryzen). Find yours with `sensors`, or remove
  the line.
