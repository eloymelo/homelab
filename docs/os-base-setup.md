# OS Base Setup

The server runs Debian 13 (trixie) since December 2026. It previously ran
Fedora Server; the Fedora notes are kept at the end.

## Debian 13

### Minimal install
In the installer:

- Hostname and user as you like; leave the root password **empty** so the
  first user gets `sudo`.
- Guided partitioning with LVM on the NVMe, all files in one partition.
- **Software selection: untick everything.** On this machine the selection
  step failed with `apt-get failed (100)`; installing nothing avoids it.

After the first boot, at the console:

```bash
sudo apt install -y openssh-server
```

Everything after that runs over SSH.

### Time sync
A minimal install has no time synchronisation. Here the clock drifted
three hours, and Debian's security repository then failed with a
signature error, `Not live until <date>`, so security updates silently
stopped.

```bash
sudo apt install -y systemd-timesyncd
sudo timedatectl set-ntp true
timedatectl        # System clock synchronized: yes, NTP service: active
```

### Base packages
```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y curl wget git gnupg ca-certificates restic \
  lm-sensors linux-cpupower tmux smartmontools
```

`swapon`, `zramctl`, `turbostat` and friends live in `/usr/sbin`, outside
a normal user's `PATH`. Run them with `sudo`.

### One storage pool, by serial
The extra SSDs join the installer's volume group, and root grows across
all of them. Device letters change between boots, so go by serial path,
and never add a USB disk: unplugging it would take down root.

```bash
lsblk -d -o NAME,SIZE,MODEL,SERIAL,TRAN
ls -l /dev/disk/by-id/ | grep -v -e part -e wwn

D=/dev/disk/by-id
DISKS=(
  $D/ata-<model>_<serial-1>
  $D/ata-<model>_<serial-2>
)
printf '%s\n' "${DISKS[@]}" | xargs -n1 readlink -f   # must list only SATA disks
sudo wipefs -a "${DISKS[@]}"
sudo pvcreate "${DISKS[@]}"
sudo vgextend <vg-name> "${DISKS[@]}"
sudo lvextend -r -l +100%FREE <vg-name>/root
```

Trade-off: no redundancy. If any one disk fails, root goes down, and the
nightly restic backup is the safety net.

### zram instead of the swap partition
```bash
sudo swapoff /dev/<vg-name>/swap_1
sudo lvremove -y <vg-name>/swap_1
sudo sed -i '/swap_1/d' /etc/fstab
echo 'RESUME=none' | sudo tee /etc/initramfs-tools/conf.d/resume
sudo update-initramfs -u

sudo apt install -y zram-tools
sudo sed -i -e 's/^#\?ALGO=.*/ALGO=zstd/' -e 's/^#\?PERCENT=.*/PERCENT=25/' \
  /etc/default/zramswap
sudo systemctl stop zramswap && sudo systemctl start zramswap
sudo zramctl
```

`systemctl restart zramswap` keeps the install-time device (lz4, 50%).
Only a full stop and start rebuilds it with the new settings.

### DNS for the server itself
Debian runs no DNS stub, so port 53 is free for AdGuard. Once the router
hands out only the server's address, the server asks its own AdGuard. At
boot, before Docker starts it, or whenever the container is down, the
server would then have no DNS at all, and couldn't even pull a fixed
image. dhcpcd appends `/etc/resolv.conf.tail` to the file it writes:

```bash
printf 'nameserver 1.1.1.1\noptions timeout:3\n' | sudo tee /etc/resolv.conf.tail
sudo dhcpcd -n <your-nic>
cat /etc/resolv.conf     # <server-ip>, then 1.1.1.1 and options timeout:3
```

AdGuard is always asked first; 1.1.1.1 answers only when AdGuard doesn't
reply within 3 seconds or returns a server error. Blocked domains don't
fall through, and other devices are unaffected.

On the router, set **both** DHCP DNS fields to the server. An empty
secondary field makes some routers hand out their own address instead.

### CPU energy preference
With boost off in the BIOS, a oneshot service sets the EPP to `power` at
every boot (Debian's default is `performance`):

```ini
# /etc/systemd/system/cpu-limit.service
[Unit]
Description=Set CPU EPP to power
After=multi-user.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=-/bin/sh -c 'echo 0 > /sys/devices/system/cpu/cpufreq/boost'
ExecStart=/bin/sh -c 'echo power | tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference'

[Install]
WantedBy=multi-user.target
```

### Wake-on-LAN
Debian uses `ifupdown`, which reads `ethernet-wol` through `ethtool`:

```bash
sudo apt install -y ethtool
sudo sed -i '/^iface <your-nic> inet dhcp/a\        ethernet-wol g' /etc/network/interfaces
grep -c 'ethernet-wol' /etc/network/interfaces    # must print 1
sudo ethtool -s <your-nic> wol g
```

### Unattended security updates
```bash
sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

It installs only Debian's own stable and security updates. Packages from
vendor repositories (NVIDIA, Docker, Tailscale) don't update on their own;
cloudflared installs its own update timer.

### Other differences from Fedora
- No firewall by default, so skip every `firewall-cmd` step.
- No SELinux, so skip every `restorecon` step.
- Use `apt` instead of `dnf`.

## Fedora (previous setup)

### Free port 53 before installing AdGuard
Fedora runs `systemd-resolved`, which binds port 53 and blocks AdGuard
from starting.

```bash
sudo mkdir -p /etc/systemd/resolved.conf.d/
echo -e "[Resolve]\nDNS=1.1.1.1\nDNSStubListener=no" | \
  sudo tee /etc/systemd/resolved.conf.d/no-stub.conf

sudo rm -f /etc/resolv.conf
echo "nameserver 1.1.1.1" | sudo tee /etc/resolv.conf

sudo systemctl restart systemd-resolved
```

Verify. Nothing should be listening on 53, though 5353 and 5355 are fine:

```bash
ss -tulpn | grep :53
```

### firewalld
Firewalld is enabled by default, so every new service port needs an
explicit rule:

```bash
sudo firewall-cmd --permanent --add-port=<PORT>/tcp
sudo firewall-cmd --reload
```

This is the most common reason a container starts fine but is
unreachable from another machine on the LAN. `firewall-cmd` refuses
`--add-port` and `--add-service` in the same command; run them separately.

### SELinux
See [selinux-notes.md](selinux-notes.md).
