# Termix

Browser-based SSH client with saved connections. RDP and VNC need
Guacamole's `guacd` daemon as a second container; it's left out here
because nothing in this setup uses remote desktop.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8081 | TCP | Web UI |

The host port is 8081 because Scrutiny already holds 8080.

## Usage
```bash
docker compose up -d
```

## Notes
- `termix-data` holds saved connections and any stored credentials, so it
  belongs in the backup set.
