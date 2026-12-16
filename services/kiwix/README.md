# Kiwix

An offline library: Wikipedia, dictionaries, books, first-aid and repair
guides, served over the local network from ZIM archives. It keeps working
when the internet is down, which is the point.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8199 | TCP | Web UI, with search across every book |

## Files
| File | Purpose |
|---|---|
| `docker-compose.yml` | The Kiwix server; serves every `.zim` file in `data/` |
| `books.txt` | Which books to keep, one per line as `category/name` |
| `kiwix-sync.py` | Downloads, verifies and updates the books |
| `systemd/` | Monthly update job, plus a copy to the backup drive |

## kiwix-sync.py
```bash
python3 ~/kiwix/kiwix-sync.py list                 # every book: latest version, size, whether you have it
python3 ~/kiwix/kiwix-sync.py find wiktionary pt   # look up real book names on the mirror
python3 ~/kiwix/kiwix-sync.py sync                 # download what's missing or outdated
```

`sync` downloads each book that is on in `books.txt`, resumes interrupted
downloads, checks the file against the official SHA-256 from
download.kiwix.org, then deletes the older version. ZIM files that aren't
in `books.txt` are never touched. Lines starting with `# ` are books that
are off: `list` still shows their size, `sync` skips them.

`list` before `sync` is the useful habit: it shows the exact download
size and the free space before anything is fetched.

## Setup
```bash
mkdir -p ~/kiwix && cp -r . ~/kiwix/ && cd ~/kiwix
python3 kiwix-sync.py list
nano books.txt                      # turn books on

mkdir -p ~/.config/systemd/user
cp systemd/kiwix-sync.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user start --no-block kiwix-sync.service   # first download, in the background
journalctl --user -u kiwix-sync -f
```

The server needs at least one book before it can start. Once the first
one has arrived:

```bash
docker compose up -d
systemctl --user enable --now kiwix-sync.timer           # monthly updates
```

The user service keeps running after logout only with lingering on
(`sudo loginctl enable-linger $USER`).

## Monthly update and backup copy
The timer runs on the 5th of each month at 04:30, after the nightly
backup. After updating, it mirrors `~/kiwix/data` to
`/media/backup/kiwix` with `rsync --delete`: always exactly one copy, no
history. If the backup drive isn't mounted, the copy is skipped with an
error instead of filling the main disk.

```bash
sudo mkdir -p /media/backup/kiwix
sudo chown $USER:$USER /media/backup/kiwix
```

The books are excluded from restic (`/home/titan/kiwix/data` in
`/etc/restic/excludes`). Restic keeps every version, and each monthly
update can be a new 100+ GB file, so the repository would grow without
end. The plain copy gives the same protection for a dead disk at a fixed
size.

## Mirrors
download.kiwix.org sends each download to a mirror, and their speeds vary
a lot: the same file once came at 32 KB/s from the default address and
9 MB/s from dotsrc. To compare them, time a 10-second download of the
same file from each (use any current file name that `list` shows):

```bash
for m in https://download.kiwix.org/zim https://mirror.download.kiwix.org/zim https://ftp.fau.de/kiwix/zim https://mirrors.dotsrc.org/kiwix/zim
do
  printf '%-45s ' "$m"
  curl -s -L -r 0-200000000 -o /dev/null --max-time 10 -w '%{speed_download}\n' "$m/wikipedia/wikipedia_en_all_mini_2026-09.zim" | awk '{printf "%.0f KB/s\n", $1/1024}'
done
```

Use a specific mirror for one run, then switch back:

```bash
systemctl --user set-environment KIWIX_MIRROR=https://mirrors.dotsrc.org/kiwix/zim
systemctl --user start --no-block kiwix-sync.service
# when it's done:
systemctl --user unset-environment KIWIX_MIRROR
```

Checksums always come from download.kiwix.org, whichever mirror served
the file.

## What's in books.txt
About 265 GB with everything on:

| Group | Books |
|---|---|
| Encyclopedia | Wikipedia PT and EN with pictures |
| Words | Wiktionary PT and EN |
| Health and survival | Wikipedia Medicine, MDWiki, zimgit medicine / post-disaster / water / food / knots, TruePrepper, Appropedia, Energypedia |
| Repair | iFixit, Restarters |
| Reading | Wikibooks, Wikisource PT, Gutenberg PT, Gutenberg EN (philosophy and religion, English and American literature, fiction), Wikiquote |
| Places | Wikivoyage, CIA World Factbook, Gardenology, ScoutWiki |
| Tech | Ask Ubuntu, Unix, Super User, Server Fault, Arch Wiki, Docker/Bash/Python docs |
| Video | TED-Ed, TED Brazil, Crash Course |

## Troubleshooting
| Symptom | Cause |
|---|---|
| `not found on the mirror` | The name in `books.txt` is wrong. Use `find` to look up the real one |
| `download failed (curl exit 56)` | The connection dropped. curl retries and resumes by itself; if it gives up, run `sync` again |
| Download crawls | A slow mirror. Compare mirrors as above |
| Container restarts in a loop at first start | `data/` has no `.zim` yet |
