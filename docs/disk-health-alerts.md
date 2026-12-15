# Disk Health Alerts, smartd and ntfy

The storage pool spans several disks with no redundancy, so a failing disk
should announce itself before it takes data with it. `smartd` watches
every disk's SMART data and runs a script on trouble; the script sends a
push notification through [ntfy](https://ntfy.sh).

## Install
```bash
sudo apt install -y smartmontools curl
```

## The ntfy topic is a secret
On the public ntfy.sh server, anyone who knows a topic name can read and
post to it. Pick a long random name, subscribe to it in the ntfy phone
app, and keep it in a root-only file rather than in the script:

```bash
sudo touch /etc/ntfy-topic
sudo chmod 600 /etc/ntfy-topic
sudo nano /etc/ntfy-topic       # paste the topic name, save
```

Keep a copy in your password manager. If the topic ever leaks, pick a new
one and resubscribe.

## The alert script
`/usr/local/bin/smartd-ntfy`, mode 755:

```bash
#!/usr/bin/env bash
# Called by smartd with SMARTD_* variables set. Sends one push via ntfy.
set -u
topic=$(tr -d '[:space:]' < /etc/ntfy-topic)
curl -fsS -m 15 --retry 3 -o /dev/null \
  -H "Title: $(hostname): disk ${SMARTD_DEVICE:-?} ${SMARTD_FAILTYPE:-alert}" \
  -H "Priority: high" \
  -H "Tags: warning,floppy_disk" \
  -d "${SMARTD_MESSAGE:-smartd reported a problem}" \
  "https://ntfy.sh/$topic"
```

For a self-hosted ntfy server, change the URL.

## Configure smartd
In `/etc/smartd.conf`, comment out the default `DEVICESCAN` line and add:

```
DEVICESCAN -a -o on -S on -n standby,q -s (S/../.././02|L/../../6/03) -W 4,45,55 -m <nomailer> -M exec /usr/local/bin/smartd-ntfy
```

| Option | Meaning |
|---|---|
| `-a` | Monitor all SMART attributes and the health status |
| `-o on -S on` | Enable automatic offline testing and attribute autosave |
| `-n standby,q` | Don't wake sleeping disks for a check |
| `-s (S/../.././02\|L/../../6/03)` | Short self-test daily at 02:00, long test Saturdays at 03:00 |
| `-W 4,45,55` | Report temperature changes of 4 °C, note 45 °C, alert at 55 °C |
| `-m <nomailer>` | No mail; `<nomailer>` is a literal smartd keyword, not a placeholder |
| `-M exec` | Run the script instead of sending mail |

Avoid scheduling the long test at the same time as the nightly backup.

```bash
sudo systemctl restart smartmontools
systemctl status smartmontools --no-pager
```

## Test it
Add `-M test` to the line, restart, and check that a notification
arrives:

```bash
sudo sed -i 's|-M exec|-M test -M exec|' /etc/smartd.conf
sudo systemctl restart smartmontools
sudo sed -i 's|-M test -M exec|-M exec|' /etc/smartd.conf
sudo systemctl restart smartmontools
```

Each disk sends one test message. If nothing arrives, run the script by
hand as root with `SMARTD_DEVICE=test SMARTD_MESSAGE=hello` set.

## Checking a disk by hand
```bash
sudo smartctl -H /dev/sdX                 # overall health
sudo smartctl -A /dev/sdX                 # attributes
sudo smartctl -l selftest /dev/sdX        # self-test history
```

Attributes worth watching: `Reallocated_Sector_Ct`,
`Current_Pending_Sector` and `Offline_Uncorrectable`. Any non-zero value
that grows is a reason to replace the disk.
