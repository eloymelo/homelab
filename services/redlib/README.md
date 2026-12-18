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
- RSS is on (`REDLIB_ENABLE_RSS=on`): any subreddit is available as a feed
  at `/r/<subreddit>.rss`. `REDLIB_FULL_URL` must be the address you open
  Redlib at, or the links inside the feed won't work. Glance uses this to
  show a subreddit, because Reddit blocks the server's own requests.
- The container runs as `nobody` with a read-only filesystem and all
  capabilities dropped.
- Reddit rate-limits and blocks front ends from time to time. If pages
  fail to load, `docker compose pull && docker compose up -d` usually
  helps once upstream has a fix.
