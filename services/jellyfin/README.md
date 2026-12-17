# Jellyfin

Media server for movies and TV.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8096 | TCP | Web UI |

## Usage
```bash
docker compose up -d
```

## NVIDIA GPU passthrough
The `deploy` block and the two `NVIDIA_*` variables are required for
hardware transcoding. They are not in Jellyfin's stock compose file.
Install the NVIDIA Container Toolkit on the host first, see
[docker-install.md](../../docs/docker-install.md).

```bash
docker exec jellyfin nvidia-smi -L     # should list the GPU
```

The GPU is requested with Compose's `deploy` block, the same thing
`docker run --gpus all` does, not with `runtime: nvidia`. On this server
(toolkit 1.20.2, driver 620.70.10) every container started through the
`nvidia` runtime failed with
`error running createRuntime hook #0: signal: segmentation fault`,
while `--gpus all` and the `deploy` block worked. Jellyfin was the only
stack using the runtime line.

To confirm the GPU transcodes, force a transcode (player gear icon,
Quality, 720p at 4 Mbps; Playback Info should say Transcoding) and watch
the `enc` and `dec` columns, which should be above 0:

```bash
nvidia-smi dmon -s u -c 5
```

Without passthrough, transcoding fails with `Cannot load libcuda.so.1`,
but only for files that actually need transcoding. Anything the client
can direct play still works, which makes a missing GPU config look like
a random per-file problem rather than a configuration gap.

If you are on a host with no NVIDIA GPU, remove the `deploy` block and
the two `NVIDIA_*` variables.

## Folders that are not in backup
Only `config` is worth backing up. After a restore, recreate the rest
before starting the container, or Jellyfin crash-loops with
`Access to the path '/cache/.jellyfin-cache' is denied`:

```bash
mkdir -p ~/jellyfin/cache ~/media/{movies,tv}
mkdir -p ~/media/downloads/{radarr,tv-sonarr,lidarr}
sudo chown -R $USER:$USER ~/jellyfin ~/media
```

The libraries live in `~/media` (see [radarr](../radarr/README.md)) and are
excluded from the backup, since they can be downloaded again.

## Folder naming
Jellyfin matches metadata from the folder name, not the file name:

```
Movie Name (Year)/
    Movie Name (Year).mkv
```

Let Radarr and Sonarr handle renaming and moving. Raw release names
moved in by hand will not match correctly.

## Transcoding notes
Some 10-bit HEVC sources cannot be encoded to H.264 on certain
GPU and driver combinations, reported as `10 bit encode not supported`.
Switching the target to `hevc_nvenc` is the fix. In the Jellyfin UI,
under Playback and Transcoding, confirm that HEVC 10-bit hardware
decoding and HEVC encoding are both enabled.
