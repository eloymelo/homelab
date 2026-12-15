# Shelfmark

Search and download ebooks and audiobooks into the
[Audiobookshelf](../audiobookshelf/) library.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8084 | TCP | Web UI |

## Usage
```bash
mkdir -p ~/shelfmark/config
docker compose up -d
```

## Notes
- Books go to `~/audiobookshelf/books`, which Audiobookshelf mounts at
  `/books`.
- For torrent downloads, the downloads folder must be mounted at the
  same host and container path as in the download client: here
  `~/media/downloads` at `/data/downloads`, as in
  [qBittorrent](../qbittorrent/README.md).
