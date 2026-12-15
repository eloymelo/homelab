# Sonarr

TV series collection manager. Same pipeline as Radarr, for shows.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8989 | TCP | Web UI |

## Usage
```bash
docker compose up -d
```

## Notes
- Same `/data` layout as Radarr, see [radarr](../radarr/README.md).
- Root folder under Settings, then Media Management, should be `/data/tv`.
- Add indexers through Prowlarr, not directly in Sonarr.
