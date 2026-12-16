# LibreTranslate

Machine translation that runs entirely on the server, with a web page
like Google Translate and an API. Once the language models are
downloaded, it needs no internet.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 5000 | TCP | Web UI and API |

## Setup
The container runs as UID 1032, which must own the models folder:

```bash
mkdir -p ~/libretranslate/models
docker run --rm --entrypoint id libretranslate/libretranslate   # check the UID
sudo chown -R 1032:1032 ~/libretranslate/models
docker compose up -d
docker logs -f libretranslate
```

The first start downloads the models for the languages in
`LT_LOAD_ONLY` (English, Portuguese and Spanish here: six translation
pairs). Later starts load them from disk.

## Notes
- Each extra language costs roughly 200 MB of RAM. Add codes to
  `LT_LOAD_ONLY` and recreate the container; missing models download at
  the next start.
- The models folder is inside the home directory, so the nightly backup
  covers it. That matters offline: without internet they can't be
  downloaded again.
- For longer or more natural text, the local LLM in
  [LibreChat](../librechat/) translates better. LibreTranslate is the
  quick option.
