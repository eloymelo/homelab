# Paperless-ngx

Document archive with OCR, tagging and full-text search.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8010 | TCP | Web UI |

## Setup
```bash
cp .env.example .env
nano .env
mkdir -p ~/paperless/{redisdata,data,media,export,consume}
docker compose up -d
docker compose run --rm webserver createsuperuser
```

## Notes
- OCR runs in Portuguese and English (`PAPERLESS_OCR_LANGUAGE: por+eng`).
  `PAPERLESS_OCR_LANGUAGES` installs extra language packs at start.
- Drop files into `~/paperless/consume` to import them.
- Upstream's compose names the env file `docker-compose.env`. Here it's
  `.env`, so it ships as a `.env.example` and is gitignored.
- `PAPERLESS_URL` must match the address you use in the browser, or
  logins fail with a CSRF error.
