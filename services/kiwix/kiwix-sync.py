#!/usr/bin/env python3
"""Keep a set of Kiwix ZIM files up to date.

  kiwix-sync.py list   show every book in books.txt (on or off): latest version,
                       size, and whether you already have it. Downloads nothing.
  kiwix-sync.py find CATEGORY [TEXT]
                       list the book names the mirror has in a category
                       (e.g. find wiktionary pt), to use in books.txt.
  kiwix-sync.py sync   download the latest version of every book that is ON,
                       verify its checksum, then delete the older version.

books.txt: one book per line as category/name, e.g. wikipedia/wikipedia_pt_all_maxi.
A line starting with "# " followed by category/name is a book that is OFF: `list`
still shows it, `sync` skips it. Remove the "# " to turn a book on.
ZIM files in the data folder that aren't in books.txt are never touched.
"""
import os, re, shutil, subprocess, sys, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
PARTIAL = DATA / ".partial"
BOOKS = HERE / "books.txt"
MIRROR = os.environ.get("KIWIX_MIRROR", "https://download.kiwix.org/zim")
CONTAINER = "kiwix"
SPARE = 5 * 1024**3  # keep at least 5 GB free after a download

def books():
    on, off = [], []
    for line in BOOKS.read_text().splitlines():
        s = line.strip()
        m = re.fullmatch(r"([a-z0-9_]+)/([\w.\-]+)", s)
        if m:
            on.append(m.groups()); continue
        m = re.fullmatch(r"#\s*([a-z0-9_]+)/([\w.\-]+)", s)
        if m:
            off.append(m.groups())
    return on, off

def curl(*args):
    r = subprocess.run(["curl", "-sSL", "--fail", "--max-time", "60", *args],
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None

_listing = {}
def latest(category, name):
    if category not in _listing:
        _listing[category] = curl(f"{MIRROR}/{category}/") or ""
    found = re.findall(rf'href="({re.escape(name)}_(\d{{4}}-\d{{2}})\.zim)"', _listing[category])
    if not found:
        return None
    return max(found, key=lambda f: f[1])[0]

def remote_size(category, filename):
    head = curl("-I", f"{MIRROR}/{category}/{filename}")
    sizes = re.findall(r"(?im)^content-length:\s*(\d+)", head or "")
    return int(sizes[-1]) if sizes else None

def local_versions(name):
    return sorted(DATA.glob(f"{name}_????-??.zim"))

def human(n):
    if n is None:
        return "?"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit in ("GB", "TB") else f"{n:.0f} {unit}"
        n /= 1024

def cmd_list():
    on, off = books()
    total_new = 0
    print(f"{'':4}{'book':42}{'latest':10}{'size':>10}  have")
    for state, group in (("ON", on), ("off", off)):
        for category, name in group:
            fn = latest(category, name)
            if not fn:
                print(f"{state:4}{name:42}{'not found on the mirror':>20}")
                continue
            size = remote_size(category, fn)
            have = local_versions(name)
            mark = "latest" if (DATA / fn).exists() else (have[-1].stem[-7:] if have else "-")
            if state == "ON" and not (DATA / fn).exists() and size:
                total_new += size
            print(f"{state:4}{name:42}{fn[-11:-4]:10}{human(size):>10}  {mark}")
    free = shutil.disk_usage(DATA).free
    print(f"\nTo download for books that are ON: {human(total_new)}   Free in {DATA}: {human(free)}")

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def cmd_sync():
    on, _ = books()
    PARTIAL.mkdir(parents=True, exist_ok=True)
    changed = False
    for category, name in on:
        fn = latest(category, name)
        if not fn:
            print(f"{name}: not found on the mirror, skipped"); continue
        if (DATA / fn).exists():
            print(f"{name}: up to date ({fn})"); continue
        size = remote_size(category, fn) or 0
        part = PARTIAL / fn
        have = part.stat().st_size if part.exists() else 0
        if shutil.disk_usage(DATA).free - (size - have) < SPARE:
            print(f"{name}: not enough free space for {human(size)}, skipped"); continue
        print(f"{name}: downloading {fn} ({human(size)})")
        url = f"{MIRROR}/{category}/{fn}"
        quiet = [] if sys.stdout.isatty() else ["-sS"]  # no progress bar in the journal
        r = subprocess.run(["curl", *quiet, "-L", "--fail", "-C", "-", "--retry", "10", "--retry-all-errors",
                            "--retry-delay", "10", "-o", str(part), url])
        if r.returncode == 33:  # mirror can't resume: start over next time
            part.unlink(missing_ok=True)
            print(f"{name}: this mirror can't resume downloads; partial file deleted, run sync again"); continue
        if r.returncode != 0:
            print(f"{name}: download failed (curl exit {r.returncode}); run sync again to resume"); continue
        expected = (curl(f"https://download.kiwix.org/zim/{category}/{fn}.sha256") or "").split()  # official checksum, whatever the mirror
        if expected and re.fullmatch(r"[0-9a-f]{64}", expected[0]):
            print(f"{name}: verifying checksum…")
            if sha256_of(part) != expected[0]:
                print(f"{name}: CHECKSUM MISMATCH, file deleted"); part.unlink(); continue
        else:
            print(f"{name}: no checksum published, kept without verifying")
        part.rename(DATA / fn)
        for old in local_versions(name):
            if old.name != fn:
                print(f"{name}: removing old {old.name}"); old.unlink()
        changed = True
    if changed:
        r = subprocess.run(["docker", "restart", CONTAINER], capture_output=True)
        print("Kiwix restarted with the new files." if r.returncode == 0
              else "New files are in place; start Kiwix with: cd ~/kiwix && docker compose up -d")

def cmd_find():
    if len(sys.argv) < 3:
        sys.exit("usage: kiwix-sync.py find CATEGORY [TEXT]")
    category, text = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
    page = curl(f"{MIRROR}/{category}/")
    if page is None:
        sys.exit(f"No category '{category}' on the mirror.")
    names = {}
    for name, date in re.findall(r'href="([\w.\-]+?)_(\d{4}-\d{2})\.zim"', page):
        if text in name:
            names[name] = max(date, names.get(name, ""))
    for name in sorted(names):
        print(f"{category}/{name:50} latest {names[name]}")

if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    {"list": cmd_list, "sync": cmd_sync, "find": cmd_find}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
