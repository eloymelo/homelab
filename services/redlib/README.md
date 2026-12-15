# Redlib

Private front end for Reddit: no ads, no tracking, no account needed.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8082 | TCP | Web UI |

## Setup
```bash
cp .env.example .env
docker compose up -d
```

## Notes
- `.env` holds instance preferences, not secrets; each visitor can still
  change their own in the settings page.
- The container runs as `nobody` with a read-only filesystem and all
  capabilities dropped.
- Reddit rate-limits and blocks front ends from time to time. If pages
  fail to load, `docker compose pull && docker compose up -d` usually
  helps once upstream has a fix.
