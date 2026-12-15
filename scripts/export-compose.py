#!/usr/bin/env python3
"""Export compose stacks from the server into a sanitized folder for this repo.

For each stack folder under the home directory that holds a compose file, copy
the compose file(s) and selected config files into an export folder, with:

  * values of secret-looking keys replaced by CHANGE_ME
    (passwords, tokens, keys, salts, secrets, credentials in URLs);
  * long random-looking values replaced by CHANGE_ME, whatever the key;
  * the real domain, home path, user name and private IPs replaced by the
    repo's placeholders;
  * each .env turned into a .env.example with the same treatment.

It never prints a value. The report lists file names, key names and counts
only, so the output is safe to paste into a chat or an issue.

Run it as your normal user, on the server:

    python3 export-compose.py --domain example.com --user alice \
        librechat llama-swap paperless

With no stack names it exports every folder in ~ that holds a compose file.
Review the export folder before sharing it: the script catches the common
patterns, not every possible secret.
"""
import argparse
import ipaddress
import re
import sys
from pathlib import Path

COMPOSE_NAMES = ["docker-compose.yml", "docker-compose.yaml", "compose.yml",
                 "compose.yaml", "docker-compose.override.yml",
                 "docker-compose.override.yaml"]
EXTRA_PATTERNS = ["*.yaml", "*.yml", "config/*.yaml", "config/*.yml"]
MAX_EXTRA_BYTES = 200_000

SECRET_KEY = re.compile(
    r"(pass(word|wd)?|secret|token|api[_-]?key|apikey|private|salt|"
    r"credential|creds|auth|jwt|cookie|session|signature|encryption|"
    r"master[_-]?key|access[_-]?key|_key$|^key$|dsn|webhook|hc[_-]?ping|"
    r"ntfy[_-]?topic|license|(^|_)pin($|_)|passcode|otp)", re.I)
NOT_SECRET_KEY = re.compile(
    r"(expiry|expires|ttl|timeout|limit|policy|path|file|dir|enabled|"
    r"enable|allow|length|^author$|^auth(entication)?_?type$|method|mode|"
    r"provider|url|uri|header|name|user(name)?_field)$", re.I)
URL_CREDS = re.compile(r"(?P<scheme>[a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@", re.I)
RANDOMISH = re.compile(r"^[A-Za-z0-9+/=_\-.$]{24,}$")
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
KV_LINE = re.compile(
    r"^(?P<lead>\s*(?:#+\s*)?-?\s*)(?P<q>[\"']?)(?P<key>[A-Za-z_][A-Za-z0-9_.\-]*)(?P=q)"
    r"(?P<sep>\s*[:=]\s*)(?P<val>.*?)(?P<trail>(?:\s+#.*)?\s*)$")
PLACEHOLDER = "CHANGE_ME"


def looks_random(value: str) -> bool:
    v = value.strip().strip("\"'")
    if not RANDOMISH.match(v) or v.startswith("${") or "/" in v[:1]:
        return False
    if re.fullmatch(r"[a-z0-9.\-_]+", v) and not re.search(r"\d.*\d.*\d", v):
        return False  # plain lowercase words, image tags and the like
    classes = sum(bool(re.search(p, v)) for p in (r"[a-z]", r"[A-Z]", r"\d"))
    return classes >= 2 or re.fullmatch(r"[0-9a-f]{32,}", v) is not None


def is_private_ip(text: str) -> bool:
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return False
    cgnat = ipaddress.ip_network("100.64.0.0/10")  # Tailscale
    return (ip.is_private or ip in cgnat) and not ip.is_loopback \
        and text not in ("0.0.0.0",)


class Sanitizer:
    def __init__(self, domain, user, home):
        self.domain = domain
        self.user = user
        self.home = home
        self.report = []
        self.env_mode = False
        self.counts = {}

    def note(self, msg):
        self.report.append(msg)

    def scrub_text(self, text, where):
        counts = {}

        def sub(pattern, repl, s, label, flags=0):
            new, n = re.subn(pattern, repl, s, flags=flags)
            if n:
                counts[label] = counts.get(label, 0) + n
            return new

        text = sub(URL_CREDS, lambda m: m.group("scheme") + PLACEHOLDER + ":" + PLACEHOLDER + "@",
                   text, "credentials in URLs")
        if self.home:
            text = sub(re.escape(self.home), "/home/titan", text, "home path")
        if self.domain:
            text = sub(re.escape(self.domain), "your-domain.com", text, "domain", re.I)
        text = sub(r"\b[\w-]+\.ts\.net\b", "your-tailnet.ts.net", text, "tailnet name")
        text = sub(EMAIL_RE, "you@example.com", text, "e-mail addresses")

        def ip_repl(m):
            return "your-server-ip" if is_private_ip(m.group(0)) else m.group(0)
        new = IP_RE.sub(ip_repl, text)
        if new != text:
            counts["private IPs"] = counts.get("private IPs", 0) + \
                sum(1 for m in IP_RE.finditer(text) if is_private_ip(m.group(0)))
            text = new
        if self.user:
            text = sub(r"\b" + re.escape(self.user) + r"\b", "titan", text, "user name", re.I)
        for label, n in counts.items():
            self.note(f"  {where}: replaced {n} x {label}")
        return text

    def scrub_values(self, text, where):
        out = []
        block_indent = None  # inside a multi-line value under a secret key
        for line in text.splitlines(keepends=True):
            body = line.rstrip("\n")
            if block_indent is not None:
                indent = len(body) - len(body.lstrip())
                if body.strip() and indent <= block_indent:
                    block_indent = None
                else:
                    if body.strip():
                        out.append(" " * indent + PLACEHOLDER + "\n")
                    else:
                        out.append(line)
                    continue
            m = KV_LINE.match(body)
            if m and SECRET_KEY.search(m.group("key")) and \
                    re.fullmatch(r"[|>][-+]?", m.group("val").strip()):
                block_indent = len(body) - len(body.lstrip())
                self.note(f"  {where}: {m.group('key')} (multi-line) -> {PLACEHOLDER}")
                out.append(line)
                continue
            if m and m.group("val").strip() not in ("", "|", ">", "[]", "{}"):
                key, val = m.group("key"), m.group("val")
                bare = val.strip().strip("\"'")
                if bare.startswith("${") or bare == PLACEHOLDER:
                    out.append(line)
                    continue
                reason = None
                trivial = re.fullmatch(r"(true|false|yes|no|on|off|null|none|\d+[smhdw]?)", bare, re.I)
                secret_key = SECRET_KEY.search(key) and not NOT_SECRET_KEY.search(key)
                if secret_key and bare:
                    trivial = re.fullmatch(r"(true|false|yes|no|on|off)", bare, re.I)  # a numeric PIN is still a secret
                if self.env_mode and not trivial:
                    reason = "env value"
                elif secret_key and not trivial:
                    reason = "secret-looking key"
                elif looks_random(bare):
                    reason = "random-looking value"
                if reason:
                    self.counts[reason] = self.counts.get(reason, 0) + 1
                    q = val[0] if val[:1] in "\"'" else ""
                    body = (m.group("lead") + m.group("q") + key + m.group("q") +
                            m.group("sep") + q + PLACEHOLDER + q + m.group("trail"))
                    if reason != "env value":
                        self.note(f"  {where}: {key} -> {PLACEHOLDER} ({reason})")
                    line = body + ("\n" if line.endswith("\n") else "")
            out.append(line)
        return "".join(out)

    def process(self, src: Path, dst: Path, where: str, env=False):
        text = src.read_text(errors="replace")
        self.env_mode = env
        if env:
            # Keep only KEY=VALUE lines, commented or not; drop prose comments.
            kept = [l for l in text.splitlines(keepends=True) if KV_LINE.match(l.rstrip("\n"))]
            text = "".join(kept)
        self.counts = {}
        text = self.scrub_values(text, where)
        if self.counts.get("env value"):
            self.note(f"  {where}: {self.counts['env value']} value(s) -> {PLACEHOLDER}"
                      " (all non-trivial .env values)")
        self.env_mode = False
        text = self.scrub_text(text, where)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text)


def leftovers(export: Path, needles):
    """Second pass: report file:line for anything still suspicious, no values."""
    hits = []
    for f in sorted(export.rglob("*")):
        if not f.is_file():
            continue
        for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
            low = line.lower()
            for label, needle in needles:
                if needle and needle.lower() in low:
                    hits.append(f"  {f.relative_to(export)}:{n} contains the {label}")
            if re.search(r"sha256:[0-9a-f]{64}", line):
                line = re.sub(r"sha256:[0-9a-f]{64}", "", line)  # image digests are public
            # Judge the value, not the key name in front of it.
            value_part = re.sub(r"^\s*(?:#+\s*)?-?\s*[\"']?[A-Za-z_][A-Za-z0-9_.\-]*[\"']?\s*[:=]", "", line)
            for tok in re.findall(r"[A-Za-z0-9+/_\-]{24,}={0,2}", value_part):
                if looks_random(tok) and not re.fullmatch(r"[A-Z0-9_]+", tok):
                    m = KV_LINE.match(line)
                    key = m.group("key") if m else "(no key)"
                    hits.append(f"  {f.relative_to(export)}:{n} key {key}: long random-looking string")
                    break
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stacks", nargs="*", help="stack folder names under ~ (default: all)")
    ap.add_argument("--domain", help="your real domain, replaced by your-domain.com")
    ap.add_argument("--user", help="your user name, replaced by titan")
    ap.add_argument("--out", default=str(Path.home() / "homelab-export"))
    args = ap.parse_args()

    home = Path.home()
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty. Move or delete it first.")
    s = Sanitizer(args.domain, args.user or home.name, str(home))

    dirs = [home / n for n in args.stacks] if args.stacks else sorted(
        d for d in home.iterdir() if d.is_dir() and not d.name.startswith("."))
    exported = 0
    for d in dirs:
        composes = [d / n for n in COMPOSE_NAMES if (d / n).is_file()]
        if not composes:
            if args.stacks:
                s.note(f"{d.name}: no compose file, skipped")
            continue
        exported += 1
        s.note(f"{d.name}:")
        for c in composes:
            s.process(c, out / d.name / c.name, f"{d.name}/{c.name}")
        env = d / ".env"
        if env.is_file():
            s.process(env, out / d.name / ".env.example", f"{d.name}/.env -> .env.example", env=True)
        for pat in EXTRA_PATTERNS:
            for f in d.glob(pat):
                rel = f.relative_to(d)
                if f.name in COMPOSE_NAMES or not f.is_file() or f.stat().st_size > MAX_EXTRA_BYTES:
                    continue
                s.process(f, out / d.name / rel, f"{d.name}/{rel}")

    print("\n".join(s.report))
    needles = [("domain", args.domain), ("user name", args.user or home.name),
               ("home path", str(home))]
    hits = leftovers(out, needles) if out.exists() else []
    print(f"\nExported {exported} stack(s) to {out}")
    if hits:
        print("Check these by hand before sharing (values not shown):")
        print("\n".join(hits))
    else:
        print("Second pass found nothing suspicious. Still read the files before sharing.")


if __name__ == "__main__":
    main()
