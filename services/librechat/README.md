# LibreChat

Chat front end for the local models served by [llama-swap](../llama-swap/),
plus Ollama Cloud, with web search through [SearXNG](../searxng/).

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 3080 | TCP | Web UI and API |
| 3004 | TCP | Admin panel |

The admin panel defaults to 3003, which [Open WebUI](../open-webui/)
holds, so `ADMIN_PANEL_PORT` moves it to 3004.

## Setup
```bash
cp .env.example .env
nano .env
mkdir -p images logs skill uploads data/app mongodb_data meili_data vector_db
docker compose up -d
```

Fill in secrets with an editor rather than on the command line.

## Files
| File | Purpose |
|---|---|
| `docker-compose.yml` | LibreChat's stack: `api`, `admin-panel`, `mongodb`, `meilisearch`, `vectordb`, `rag_api` |
| `docker-compose.override.yml` | Mounts `librechat.yaml` into the API container |
| `librechat.yaml` | Endpoints (local llama-swap, Ollama Cloud) and web search |

## Notes
- The local endpoint points at `host.docker.internal:8086`, llama-swap's
  host port. llama-swap is started by hand, so the first message after a
  while waits for the model to load.
- If `CREDS_KEY`, `CREDS_IV`, `JWT_SECRET` or `JWT_REFRESH_SECRET` are
  blank, LibreChat generates them and keeps them in the file named by
  `LIBRECHAT_TEMP_CREDENTIALS_PATH` (`data/app/.env.temp` here). That's a
  bootstrap convenience; set permanent values for anything long-lived.
  Either way, back the file up: losing `CREDS_KEY` makes stored
  credentials unreadable.
- `POSTGRES_PASSWORD` is fixed when the vector database is first
  created. Changing it later means changing it inside the database too.
- `mongodb` runs with `--noauth`. That's safe only because it publishes
  no port; keep it that way.
