# Scripts

## export-compose.py
Copies compose stacks from the server into a sanitized folder, ready to
add under `services/`. Secret-looking values become `CHANGE_ME`, each
`.env` becomes a `.env.example`, and the real domain, home path, user
name, e-mail addresses and private IPs become the repo's placeholders. It
prints key names and counts only, never values.

```bash
python3 export-compose.py --domain example.com librechat llama-swap paperless
ls -R ~/homelab-export
```

With no stack names it exports every folder in the home directory that
holds a compose file. It also copies small YAML configs next to the
compose file (`config/*.yaml` included), such as llama-swap's model list.

It catches the common patterns, not every possible secret. Read every
exported file before committing it, and look at anything the second pass
lists under "Check these by hand".
