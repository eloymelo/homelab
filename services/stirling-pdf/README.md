# Stirling-PDF

PDF toolbox in the browser: merge, split, convert, OCR, sign, compress.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8085 | TCP | Web UI |

## Usage
```bash
docker compose up -d
```

## Notes
- On first start it writes its full configuration to
  `config/settings.yml`. That file isn't in this repo: it's generated,
  long, and holds secret slots. Put your own overrides in
  `config/custom_settings.yml`.
