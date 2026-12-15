# Syncthing

Continuous file sync between devices, peer to peer.

## Ports
Host networking, so no mappings. Syncthing listens on:

| Port | Protocol | Purpose |
|------|----------|---------|
| 8384 | TCP | Web UI |
| 22000 | TCP and UDP | Sync traffic |
| 21027 | UDP | Local discovery |

## Usage
```bash
mkdir -p ~/syncthing/{state,data}
docker compose up -d
```

## Notes
- Host networking is what makes local discovery work; with bridge
  networking devices on the LAN don't find each other.
- Set a GUI username and password on first visit. `STGUIADDRESS=0.0.0.0`
  makes the UI reachable from the LAN.
- Shared folders go under `~/syncthing/data`, which the container sees as
  `/data`.
