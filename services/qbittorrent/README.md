# qBittorrent

Download client for the *arr stack.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8091 | TCP | Web UI |
| 6881 | TCP/UDP | Peer traffic |

The web UI port is set in two places, `WEBUI_PORT` and the port mapping.
Both have to agree.

## Usage
```bash
docker compose up -d
```

## First run
Until a password is set, the image generates a new temporary one at
every start, which is why a restored config without a password rejects
the old one. Read it from the logs and change it in the web UI
immediately:

```bash
docker logs qbittorrent | grep -i password
```

## Categories and save paths
Radarr, Sonarr and Lidarr each tag their downloads with a category
(`radarr`, `tv-sonarr`, `lidarr` by default). Under Options, Downloads,
set **Default Torrent Management Mode** to **Automatic**, so each
category saves into its own subfolder of `/data/downloads` (set the
default save path to `/data/downloads`). Create those folders after a
fresh setup, or the apps report the download path as missing:

```bash
mkdir -p ~/media/downloads/{radarr,tv-sonarr,lidarr}
```

The whole `~/media` folder is mounted at `/data`, the same as in Radarr
and Sonarr, see [radarr](../radarr/README.md).

Releases packed as RAR archives need [Unpackerr](../unpackerr/) before
they can be imported.

## Firewall (Fedora)
```bash
sudo firewall-cmd --permanent --add-port=6881/tcp
sudo firewall-cmd --permanent --add-port=6881/udp
sudo firewall-cmd --reload
```

## On VPNs
A mesh VPN such as Tailscale connects your own devices to each other. It
does not anonymize torrent traffic, and peers still see your home IP
address. Actual anonymization requires routing the client through a
commercial VPN that permits P2P, usually via a container such as Gluetun.
Most free VPNs block P2P outright.
