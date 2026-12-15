# Actual Budget

Self-hosted personal budgeting, envelope method.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 5006 | TCP | Web UI |

## Usage
```bash
docker compose up -d
```

Open the web UI and set a server password on first visit.

## Notes
- Runs the published `actual-server` image. Budget data lives in
  `./actual-data` next to the compose file, which the home-directory
  backup covers.
- The web app needs HTTPS when opened from anything other than
  `localhost`, so reach it through the reverse proxy rather than the bare
  port.
