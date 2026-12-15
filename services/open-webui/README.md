# Open WebUI

The previous chat front end, from before [LibreChat](../librechat/), still
installed. Apache Tika handles text extraction from uploaded documents.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 3003 | TCP | Web UI |
| 9998 | TCP | Tika, bound to 127.0.0.1 only |

## Setup
The data lives in a named Docker volume declared `external`, so create it
once before the first start:

```bash
docker volume create open-webui
docker compose up -d
```

## Notes
- Named volumes live under `/var/lib/docker`, outside the home-directory
  backup. Export anything you need from the UI before a rebuild.
- The container uses its own DNS servers (`1.1.1.1`, `9.9.9.9`) rather
  than the host's.
