# Cloudflare Tunnel

Cloudflare Tunnel is used as a reverse proxy to securely expose services to the internet without opening ports on the router.

The `cloudflared` daemon runs as a systemd service on the server and connects outbound to Cloudflare's network.

## Exposed Services

| Domain | Internal Service | Internal Address |
|--------|-----------------|------------------|
| nextcloud.your-domain.com | Nextcloud AIO | http://localhost:11000 |
| immich.your-domain.com | Immich | http://localhost:2283 |

## How It Works
```
Browser
    │
    ▼
Cloudflare (DNS + Tunnel)
    │  encrypted outbound connection
    ▼
cloudflared (systemd on server)
    │
    ▼
Internal service (localhost)
```

## Installation
Follow the install commands shown in the Cloudflare Zero Trust dashboard
(Networks, Tunnels, your tunnel, then your OS). They add Cloudflare's
package repository and install `cloudflared`; on Debian:

```bash
sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | \
  sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
echo 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' | \
  sudo tee /etc/apt/sources.list.d/cloudflared.list
sudo apt-get update && sudo apt-get install cloudflared
```

The dashboard's last step, `cloudflared service install <token>`, carries
the tunnel token. Anyone with it can run your tunnel, and typed on the
command line it lands in your shell history. Read it into a variable
instead. Run the `read` line **alone**, paste only the token and press
Enter (nothing shows):

```bash
read -rs CFTOKEN
```

```bash
sudo cloudflared service install "$CFTOKEN"; unset CFTOKEN
systemctl is-active cloudflared
systemctl list-timers --all --no-pager | grep -i cloudflared
```

The tunnel then shows **Healthy** in Zero Trust under Networks, Tunnels.
The install also creates `cloudflared-update.timer`, which keeps
cloudflared updated; distribution auto-updates usually don't cover
vendor repositories.

If a token was ever exposed, rotate it in the dashboard, then remove and
reinstall the service with the new one:

```bash
sudo cloudflared service uninstall
```

## Notes

- Tunnel configuration (public hostnames and their targets) is managed in
  the Cloudflare Zero Trust dashboard, not on the server.
- The service unit holds the token; it lives in `/etc/systemd/system/`,
  which restic backs up as part of `/etc`. Treat the backup accordingly.
