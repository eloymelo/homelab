# Local AI Stack

Since late 2026 the stack is **llama-swap + LibreChat**, both in Docker.
The earlier Ollama + Open WebUI setup is kept below for reference.

## Current: llama-swap and LibreChat
- **llama-swap** serves GGUF models through llama.cpp with an
  OpenAI-compatible API (port 8086), loading a model on the first request
  and unloading it after a timeout. It runs in Docker with GPU access.
- **LibreChat** (port 3080) is the chat front end, reaching llama-swap at
  `host.docker.internal:8086`. Its stack also runs
  `rag_api`, `vectordb`, `chat-mongodb` and `chat-meilisearch`.

Compose files and configs: [services/llama-swap](../services/llama-swap/)
and [services/librechat](../services/librechat/).

The configs and LibreChat's database live in the home directory and come
back with a restore. The models (about 28 GB) don't; they're excluded from
the backup and downloaded again.

### Models
With the Hugging Face CLI (public models need no login):

```bash
sudo apt install -y python3-venv
curl -LsSf https://hf.co/cli/install.sh | bash -s -- --force
hf version

mkdir -p ~/models/gemma-4-26b-a4b-it
hf download unsloth/gemma-4-26B-A4B-it-GGUF gemma-4-26B-A4B-it-UD-Q4_K_M.gguf --local-dir ~/models/gemma-4-26b-a4b-it
hf download unsloth/gemma-4-26B-A4B-it-GGUF gemma-4-26B-A4B-it-UD-IQ3_S.gguf --local-dir ~/models/gemma-4-26b-a4b-it
hf download unsloth/gemma-4-26B-A4B-it-GGUF MTP/mtp-gemma-4-26B-A4B-it-Q8_0.gguf --local-dir ~/models/gemma-4-26b-a4b-it
```

`python3-venv` must be installed **before** the CLI installer. If the
installer ran without it, it leaves a half-made environment in `~/.hf-cli`
and fails with `No module named pip`; `--force` rebuilds it.

Check that every model path in llama-swap's config exists:

```bash
ls -lh ~/models/gemma-4-26b-a4b-it ~/models/gemma-4-26b-a4b-it/MTP
grep -o '/models/[^ ]*\.gguf' ~/llama-swap/config/config.yaml
```

| Model in LibreChat | Weights |
|---|---|
| gemma4-26b-q4-mtp (default) | UD-Q4_K_M with the MTP Q8_0 draft model |
| gemma4-26b-iq3 | UD-IQ3_S |

### Running
llama-swap is started by hand (it's on the `up-all.sh` skip list), so the
GPU is free for games and transcoding the rest of the time:

```bash
cd ~/llama-swap && docker compose up -d     # stop with: docker compose stop
cd ~/librechat && docker compose up -d
```

The first reply is slow while the model loads onto the GPU
(`docker logs -f llama-swap`). If LibreChat fails with `port is already
allocated` on 3080, another stack took the port (it was Gitea once).

## Previous: Ollama with Open WebUI and SearXNG

Ollama runs natively rather than in Docker, since it needs direct GPU
access. Open WebUI runs as a container and talks to it over the host
gateway.

### Ollama
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Ollama binds `127.0.0.1` by default, which makes it unreachable from any
container. This override is required:

```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo nano /etc/systemd/system/ollama.service.d/override.conf
```

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
sudo ss -tlnp | grep 11434     # must show *:11434, not 127.0.0.1
```

`systemctl edit ollama.service` has been observed to silently fail to
write this file. Creating `override.conf` by hand is more reliable.

### Open WebUI
```bash
docker run -d -p 3003:8080 --gpus all \
  --add-host=host.docker.internal:host-gateway \
  -v open-webui:/app/backend/data \
  --name open-webui --restart always \
  ghcr.io/open-webui/open-webui:cuda
```

Connect it under Settings, then Ollama API, using
`http://host.docker.internal:11434`. Verify from inside the container:

```bash
docker exec -it open-webui curl http://host.docker.internal:11434/api/tags
```

Behind the reverse proxy, Websockets Support must be on. Without it,
responses hang on "loading" forever and never stream, which looks like a
model problem rather than a proxy one.

### SearXNG as the search backend
See [the SearXNG service](../services/searxng/) for the compose file.
JSON output is off by default and Open WebUI needs it.

In Open WebUI, under Admin Settings, then Web Search:

- Engine: `searxng`
- Query URL: `http://host.docker.internal:8888/search?q=<query>&format=json`

### NVIDIA driver, Fedora
For Debian, see [docker-install.md](docker-install.md).

```bash
sudo dnf install akmod-nvidia xorg-x11-drv-nvidia \
  xorg-x11-drv-nvidia-cuda xorg-x11-drv-nvidia-cuda-libs \
  xorg-x11-drv-nvidia-libs xorg-x11-drv-nvidia-power \
  xorg-x11-drv-nvidia-xorg-libs nvidia-modprobe \
  nvidia-persistenced nvidia-settings -y
sudo akmods --force --rebuild
sudo reboot
nvidia-smi
```

A warning worth repeating: `dnf remove` on an NVIDIA-adjacent package can
cascade and take the entire driver stack with it as unused dependencies.
This has actually happened here, triggered by removing two packages that
looked unrelated. The symptom is
`libnvidia-ml.so.1: cannot open shared object file` when starting GPU
containers, plus `nvidia-smi` failing outright.

Always read the full package list before confirming a removal, and audit
afterwards:

```bash
sudo dnf history list
sudo dnf history info <ID>
```
