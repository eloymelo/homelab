# Radarr

Movie collection manager. Searches through Prowlarr's indexers, hands
downloads to qBittorrent, then renames and moves finished files into the
Jellyfin library.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 7878 | TCP | Web UI |

## Usage
```bash
docker compose up -d
```

## The media layout
qBittorrent, Radarr, Sonarr and Bazarr all mount one folder, `~/media`,
at the same container path, `/data`:

```
~/media/
├── downloads/
│   ├── radarr/        qBittorrent category folders
│   ├── tv-sonarr/
│   └── lidarr/
├── movies/            Radarr's root folder, /data/movies
└── tv/                Sonarr's root folder, /data/tv
```

Because downloads and the library sit on one mount, an import is an
instant hardlink or move instead of a copy, and every app sees a file at
the same path. Lidarr mounts only `~/media/downloads` (as
`/data/downloads`) and keeps music in Navidrome's folder. Jellyfin mounts
`movies` and `tv` read from the same tree.

If the apps see downloads at different paths, the import step fails
silently, with no obvious error.

## Setup
- Settings, then Download Clients, then add qBittorrent with its host,
  port and credentials.
- Settings, then Media Management, then set the root folder to `/data/movies`.

Jellyfin should never watch the downloads folder directly. Radarr owns
the rename and move into `/data/movies`.
