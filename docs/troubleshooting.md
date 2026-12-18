# Troubleshooting Index

Every problem actually hit on this setup, with its cause.

## Networking and proxy
| Symptom | Cause and fix |
|---|---|
| `Bind for 0.0.0.0:XXXX failed: port is already allocated` | Change the host port, the left side of the colon. The container port stays. Check with `sudo ss -tlnp \| grep LISTEN` |
| Service unreachable from the LAN, Fedora | firewalld. `sudo firewall-cmd --permanent --add-port=N/tcp` then reload |
| Nginx Proxy Manager 502 Bad Gateway | Forward hostname must be the server's LAN IP, never `127.0.0.1`, which resolves to the proxy container itself. Or the service is bound only to `127.0.0.1` on the host. Test with `docker exec nginx-proxy-manager curl -I http://<lan-ip>:PORT` |
| Page loads but never streams or updates | Websockets Support is off on that proxy host |
| `SSL_ERROR_UNRECOGNIZED_NAME_ALERT` | The wildcard certificate is not attached to that proxy host |
| Cloudflare error 1033 | The tunnel connector is not running or not connected. Reinstall the service using the current tunnel's token |
| Cloudflare error 1016 | The proxy host exists in NPM but the tunnel route was deleted. Re-add the public hostname, or remove the NPM host |
| `all predefined address pools have been fully subnetted` | Docker ran out of networks, about 30 by default. Set `default-address-pools`, see [docker-install.md](docker-install.md) |

## Tailscale
| Symptom | Cause and fix |
|---|---|
| Works on wifi, fails on mobile data | Missing `--advertise-routes`, or the route was never approved in the admin console |
| Exit node not listed on a client | Not approved in the console, or not selected on that specific device |

## Nextcloud
| Symptom | Cause and fix |
|---|---|
| `Service Unavailable` on every page; `docker logs nextcloud-aio-nextcloud` repeats `Connection disallowed: IP address '…' has been dropped`; restarts don't help | PHP's `listen.allowed_clients` holds old container addresses. Behind a reverse proxy (`APACHE_PORT=11000`) AIO never updates that line, so the first renumbering after a reboot locks Apache out. Comment the line out and reload PHP, see [services/nextcloud](../services/nextcloud/README.md#service-unavailable-php-refuses-apache) |

## Glance
| Symptom | Cause and fix |
|---|---|
| Reddit widget: `unexpected status code 403` with an HTML page as the response | Reddit blocks requests from the server's IP, for both JSON and RSS. Read the subreddit as RSS through Redlib, see [services/glance](../services/glance/README.md) |
| Redlib feed: `Error: RSS is disabled on this instance` | Add `REDLIB_ENABLE_RSS=on` and `REDLIB_FULL_URL` to Redlib's `.env`, then `docker compose up -d` |

## Media stack
| Symptom | Cause and fix |
|---|---|
| Jellyfin crash loop, `Access to the path '/cache/.jellyfin-cache' is denied` | The non-backed-up folders do not exist. `mkdir -p ~/jellyfin/cache ~/media/{movies,tv}` then fix ownership |
| Jellyfin shows titles with unreadable names | Files were moved in by hand. Rename folders to `Title (Year)`, or re-import through Radarr |
| Playback hangs with no error | Almost always a transcode failure. Get the real reason with `docker logs jellyfin --tail 300 \| grep -B2 -A2 "FFmpeg exited"`. The exit code line alone is not the reason, the failing ffmpeg command is logged just above it |
| `Cannot load libcuda.so.1` in Jellyfin | GPU passthrough missing from the compose file |
| `10 bit encode not supported` | The source is 10-bit HEVC and H.264 encoding cannot handle it on this GPU. Use `hevc_nvenc` instead |
| Prowlarr cannot connect to an indexer, DNS or SSL error | Usually host or AdGuard DNS. Test with `docker exec prowlarr nslookup google.com` |
| Prowlarr will not sync an indexer to an app | Check Sync Categories, try matching tags on both sides, or use a different indexer |
| Radarr reports `API Key is invalid` but curl with the same key works | Prowlarr is too old for the app's API version. `docker compose pull` |
| Radarr: `Path ... is not a valid Windows or Unix path` / `Root folder missing` for downloads | The qBittorrent category folders don't exist. Create `radarr`, `tv-sonarr` and `lidarr` under the downloads folder |
| qBittorrent WebUI rejects every password after a rebuild | No password is set in the config, so it generates a temporary one at each start. Read it with `docker logs qbittorrent`, then set a real one |
| Release grabbed and downloaded, never imported | It's packed as RAR. Run Unpackerr, see [services/unpackerr](../services/unpackerr/) |
| Imported movie is smaller than the release and won't play to the end | The extraction was interrupted. Delete it, re-extract, re-import |

## DNS
| Symptom | Cause and fix |
|---|---|
| AdGuard will not start, port 53 in use, Fedora | The `systemd-resolved` stub listener. See [os-base-setup.md](os-base-setup.md) |
| AdGuard settings do not persist, or filtering silently stops | `confdir` and `workdir` are owned by the wrong user. They must be `root:root` |
| Ads still appear although `dig` returns `0.0.0.0` | The browser is using its own DNS-over-HTTPS. Or they are YouTube or in-app ads, which DNS filtering cannot block |

## Backups
| Symptom | Cause and fix |
|---|---|
| `unknown flag: --exclude-xattr` | restic is older than 0.17, where `restore` gained the flag. Update restic, or drop the flag |
| Restore: `no space left on device` setting an extended attribute | A Wine attribute (`user.wine.sd`) too big for ext4. Harmless |
| Backup reports `0 unmodified` and re-reads everything | Normal for the first run after a restore: every inode is new. Almost nothing new is written; the next run is fast |
| Backup ran on an empty folder and filled the root disk | The drive wasn't mounted. Guard the script with `mountpoint -q` and a UUID check, and add `RequiresMountsFor=` to the service |
| `systemctl start restic-backup` sits there, or seems to do nothing in tmux | It's a oneshot: `start` waits for the whole run. Use `--no-block` and `tail -f` the log |
| `<path>: Is a directory` during backup | A `#` comment inside the backslash-continued path list broke line continuation. Delete the commented lines |
| `unable to locate cache directory` | `Environment=HOME=/root` is missing from the systemd service |

## Hardware and drivers
| Symptom | Cause and fix |
|---|---|
| Debian: `nvidia-smi` fails after installing `nvidia-open` | No kernel headers, so the module was never built. `sudo apt install linux-headers-amd64`, reinstall the driver, reboot |
| USB backup drive drops out or resets under load | A JMicron bridge misbehaving under UAS. Force usb-storage with a quirk, see [restic-backups.md](restic-backups.md) |
| `nvidia-smi: couldn't communicate with the NVIDIA driver` | The driver stack was removed as a cascading dependency. Reinstall the full package list and run `akmods --force` |
| `libnvidia-ml.so.1: cannot open shared object` in a container | Same root cause as above |
| `error running createRuntime hook #0: signal: segmentation fault` on start | The `nvidia` runtime's hook crashes (toolkit 1.20.2, driver 620.70.10); `--gpus all` still works. Replace `runtime: nvidia` with the `deploy` GPU block, see [docker-install.md](docker-install.md) |
| MCE or `[Hardware Error]` in dmesg | Count distinct events, not log lines: `sudo journalctl -k \| grep "mce: \[Hardware Error\]: Machine check events logged"`. A single event is often benign. Watch for recurrence, run memtest86+, and check for a BIOS update |

## Base system, Debian
| Symptom | Cause and fix |
|---|---|
| Clock hours off, TLS errors, `apt` complaining about release dates | A minimal install may ship without time sync. `sudo apt install systemd-timesyncd`, then `timedatectl` |
| Every lookup fails while the AdGuard container is down | The host uses AdGuard as its only resolver. Add a fallback in `/etc/resolv.conf.tail`, see [os-base-setup.md](os-base-setup.md) |
| zram size unchanged after editing its config | `restart` doesn't resize it. `systemctl stop` then `start` |

## Samba
| Symptom | Cause and fix |
|---|---|
| Finder lists the home folder twice | Debian's default `[homes]` share. Remove the block, see [samba.md](samba.md) |

## Game streaming
| Symptom | Cause and fix |
|---|---|
| Moonlight error 503, Steam log says `Installation cancelled` | `~/.steam` links missing after a restore. See [game-streaming.md](game-streaming.md) |
| Moonlight: RTSP handshake failed, Error 500 | A previous stream is still running. Quit the app in Moonlight first |
| Games fail with Shader 5.0, DX12 not supported, or a launcher failing to start | Moonshine's ferriscope Vulkan layer. Disable it, see [game-streaming.md](game-streaming.md) |
| "This application could not be started" before a Proton game | Proton's Xalia helper. Harmless; `PROTON_USE_XALIA=0` hides it |

## Shell
| Symptom | Cause and fix |
|---|---|
| zsh: `no such file or directory` on a pasted command with `<something>` in it | zsh reads `<` as a redirect. Replace the placeholder before running |
| Remote command over SSH uses the client's home path | The local shell expanded `~` first. Quote the remote command |

## macOS clients
| Symptom | Cause and fix |
|---|---|
| Finder: "The file couldn't be opened" over `sftp://` | Finder's SFTP is unreliable. Use Samba, see [samba.md](samba.md) |
| "The disk you attached was not readable" | The drive is ext4. Use anylinuxfs, see [restic-backups.md](restic-backups.md) |
