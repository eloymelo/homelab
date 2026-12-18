# Nextcloud All-in-One

Self-hosted file sync and collaboration. The mastercontainer manages the
other Nextcloud containers itself, so this compose file only defines the
one entry point.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8083 | TCP | Mastercontainer admin UI, HTTPS with a self-signed certificate |
| 11000 | TCP | Apache, the port the reverse proxy forwards to |

`APACHE_IP_BINDING=0.0.0.0` is what makes port 11000 reachable from the
reverse proxy container. `SKIP_DOMAIN_VALIDATION=true` is set because the
domain resolves to a LAN address internally, which AIO's own check
rejects.

## Usage
```bash
docker compose up -d
sudo firewall-cmd --permanent --add-port=8083/tcp   # Fedora
sudo firewall-cmd --reload
```

Then open the mastercontainer UI on 8083 and accept the self-signed
certificate.

## Ownership
The Nextcloud container runs as www-data, uid 33 and gid 0, not as your
normal user. This is a second exception to the PUID 1000 pattern, and it
has to be applied from inside the container, not from the host.

## Adding files manually
Copying files into the datadir is not enough, Nextcloud's database will
not know about them. All three steps are required:

```bash
# 1. put the files in place
sudo mkdir -p ~/nextcloud/ncdata/<user>/files/Example
sudo mv ~/staging/* ~/nextcloud/ncdata/<user>/files/Example/

# 2. fix ownership and permissions from inside the container
sudo docker exec nextcloud-aio-nextcloud chown -R 33:0 /mnt/ncdata/
sudo docker exec nextcloud-aio-nextcloud chmod -R 750 /mnt/ncdata/

# 3. rescan so the database picks them up
sudo docker exec --user www-data -it nextcloud-aio-nextcloud \
  php occ files:scan --all
```

Scanning a single user and path is faster than a full rescan:

```bash
sudo docker exec --user www-data nextcloud-aio-nextcloud \
  php occ files:scan <user> --path="Example" -v
```

## Other occ commands
```bash
sudo docker exec --user www-data -it nextcloud-aio-nextcloud php occ <command>
```

## Recovering from a failed install loop
If it repeats "The initial Nextcloud installation failed":

```bash
sudo rm ~/nextcloud/ncdata/install.failed
```

Then start the containers again from the AIO panel.

## Service Unavailable: PHP refuses Apache
Symptoms: every page shows Apache's `Service Unavailable`, the Nextcloud
container logs `Connection disallowed: IP address '…' has been dropped`
over and over, and the Apache container logs `AH01074: Failed writing
Environment`. All containers still report healthy, and restarting them
doesn't help.

Cause: PHP inside `nextcloud-aio-nextcloud` only accepts the addresses on
the `listen.allowed_clients` line of `/usr/local/etc/php-fpm.d/www.conf`.
AIO's start script only writes that line when `APACHE_PORT` is 443 or its
own Caddy add-on is present. Behind a reverse proxy on port 11000 it never
touches it, so the line should stay commented out, which allows every
container on the `nextcloud-aio` network. If an earlier start or AIO
version switched it on, it keeps that start's addresses forever, and the
next time Docker renumbers the containers (a reboot is enough) Apache is
locked out.

Check the line and the current addresses:

```bash
docker exec nextcloud-aio-nextcloud grep -n allowed_clients /usr/local/etc/php-fpm.d/www.conf
docker network inspect nextcloud-aio --format '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{"\n"}}{{end}}'
```

Fix: comment the line out again and reload PHP. No compose change is
needed, and a container recreated by an AIO update starts with it
commented out anyway.

```bash
docker exec --user root nextcloud-aio-nextcloud sed -i 's/^listen.allowed_clients/;listen.allowed_clients/' /usr/local/etc/php-fpm.d/www.conf
docker exec --user root nextcloud-aio-nextcloud killall -USR2 php-fpm
```

The line must now start with `;`. Adding Apache's current address to the
list instead only lasts until the next renumbering.

## Backup caveat
Only the datadir is covered by the restic backup, not the AIO
mastercontainer volume. After a rebuild you re-run the AIO wizard, point
it at the existing datadir, then run `files:scan --all`.

## Credentials
The generated database and admin passwords live inside the
mastercontainer:

```bash
docker exec nextcloud-aio-mastercontainer \
  cat /mnt/docker-aio-config/data/configuration.json
```

That file contains real credentials. Read it when you need to, never
copy its contents into this repo.
