# llama-swap

Serves local GGUF models through llama.cpp's `llama-server` with an
OpenAI-compatible API. It loads a model on the first request for it and
unloads it after `globalTTL` seconds idle, so the GPU is free otherwise.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 8086 | TCP | OpenAI-compatible API and llama-swap's web UI |

## Setup
Download the models first, see
[docs/local-ai-stack.md](../../docs/local-ai-stack.md). Then:

```bash
docker compose up -d
docker logs -f llama-swap
```

It's started by hand rather than at boot, to keep the GPU free for games
and transcoding.

## Config
`config/config.yaml` defines one entry per model:

| Model | Weights |
|---|---|
| `gemma4-26b-q4-mtp` | Gemma 4 26B-A4B UD-Q4_K_M, with an MTP Q8_0 draft model for speculative decoding |
| `gemma4-26b-iq3` | Gemma 4 26B-A4B UD-IQ3_S |

Both use a 128K context with a q8_0 KV cache, and `-fit on` so llama.cpp
sizes the GPU offload to fit the card. The models folder is mounted
read-only at `/models`; the paths in the config are inside the container.

Requires the NVIDIA Container Toolkit, see
[docs/docker-install.md](../../docs/docker-install.md).
