# Wallos

Subscription tracker: what you pay, how often, and when it renews.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8282 | TCP | Web UI |

## Usage
```bash
docker compose up -d
```

## Notes
- The database and uploaded logos live in `./db` and `./logos` next to
  the compose file.
- Create the first account on first visit; that account is the admin.
