# Docker Install

## Debian
Docker's official repository, as in Docker's own install guide:

```bash
# Add Docker's official GPG key:
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Add the repository to Apt sources:
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo groupadd docker      # may say the group exists already; that's fine
sudo usermod -aG docker $USER
```

## Fedora
```bash
sudo dnf install dnf-plugins-core -y
sudo dnf config-manager --add-repo \
  https://download.docker.com/linux/fedora/docker-ce.repo
sudo dnf install docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin -y
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

## After either
Log out and back in, or run `newgrp docker`, then confirm the group
change took effect:

```bash
docker ps
```

If that still needs `sudo`, the group membership has not applied to your
current session yet.

## NVIDIA driver and Container Toolkit (Debian)
Only needed for GPU containers (Jellyfin transcoding, local AI) and game
streaming. The driver comes from NVIDIA's CUDA repository.

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/debian13/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt update
sudo apt install -y linux-headers-amd64 nvidia-open
rm cuda-keyring_1.1-1_all.deb
sudo reboot
nvidia-smi
```

`linux-headers-amd64` is what a minimal install lacks: without kernel
headers the driver module is never built. The meta-package also pulls the
headers for every future kernel, so updates keep working.

```bash
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | \
  sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt update
sudo apt install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

docker run --rm --gpus all ubuntu nvidia-smi
```

The Fedora driver install is in [local-ai-stack.md](local-ai-stack.md).

## Bringing every stack up after a restore
One compose folder per service under the home directory. A small script
starts all of them except those you start by hand, for example services
that hold the GPU or need a first-run setup:

```bash
#!/usr/bin/env bash
# ~/scripts/up-all.sh: start every compose stack in ~/ except SKIP.
# --dry-run only lists.
set -euo pipefail
SKIP=(llama-swap nextcloud)
DRY=0; [[ "${1:-}" == "--dry-run" ]] && DRY=1
for dir in "$HOME"/*/; do
  name=$(basename "$dir")
  [[ " ${SKIP[*]} " == *" $name "* ]] && { echo "skip $name"; continue; }
  compose=""
  for f in docker-compose.yml docker-compose.yaml compose.yml compose.yaml; do
    [[ -f "$dir$f" ]] && { compose="$f"; break; }
  done
  [[ -z "$compose" ]] && continue
  echo "up $name"
  (( DRY )) || (cd "$dir" && docker compose up -d)
done
```

Check for crashed or looping containers afterwards:

```bash
docker ps -a --filter status=exited --filter status=restarting \
  --format '{{.Names}}\t{{.Status}}'
```
