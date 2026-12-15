# Unpackerr

Extracts releases that arrive packed as RAR archives, so Radarr and
Sonarr can import them. Without it those downloads finish and then sit in
the queue forever. It has no web UI and no ports: it polls Radarr and
Sonarr for queued items, extracts them next to the archive, and Radarr or
Sonarr import the result. It deletes the extracted copy once the import
is done; the archive stays for seeding.

## Setup
```bash
mkdir -p ~/unpackerr/config
cp .env.example .env
nano .env
docker compose up -d
docker logs -f unpackerr
```

Fill in the API keys in `.env` with an editor rather than on the command
line, so they don't land in the shell history.

The log should list both apps as connected, then report queue checks
every couple of minutes.

## Paths
The downloads folder must be mounted at the same container path the *arr
apps use (`/downloads` here). Unpackerr reports paths back to them as it
sees them; a mismatch means the import never finds the files.

## Notes
- The first pass extracts every packed item already in the queue, which
  can take a while on large releases.
- If an extraction is interrupted (a restart, Ctrl+C on a manual
  `unrar`), the result is truncated and won't play to the end. Delete the
  extracted file and let Unpackerr run again.
