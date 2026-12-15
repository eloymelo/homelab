# Game Streaming

Goal: stream Steam and Proton games from the server to a laptop, with no
desktop environment installed on the server.

## What did not work
Documented so the same paths are not retried.

| Approach | Outcome |
|---|---|
| Sunshine with bare KMS capture | Pairs and encodes correctly, NVENC works, but Steam never renders. There is no compositor for OpenGL or Vulkan to draw into, producing endless `graphics.cpp:620` GL errors |
| Sway | wlroots and the proprietary NVIDIA driver are a poor match |
| Wolf, games-on-whales | Its own documentation flags the NVIDIA container-toolkit path as not recommended |
| SteamOS on desktop | AMD GPUs only as of 2026, which rules out an NVIDIA card |
| KDE with X11 | Works today, but upcoming Plasma releases drop X11 entirely, so it is not worth building on |

## Moonshine, the approach that worked
Moonshine spins up an isolated Wayland compositor per stream, so it needs
no monitor, no dummy plug and no persistent desktop session. The steps
below are for Debian 13; Fedora differences are noted after them.

1. Steam needs `contrib`, `non-free` and 32-bit packages:
   ```bash
   sudo sed -i 's/main non-free-firmware/main contrib non-free non-free-firmware/' /etc/apt/sources.list
   sudo dpkg --add-architecture i386
   sudo apt update
   sudo apt install -y steam-installer mangohud
   ```
   Debian's Steam launcher is `/usr/games/steam`, not `/usr/bin/steam`.

2. Install Moonshine from the latest release's `.deb`, checking it
   against the release's `SHA256SUMS`:
   ```bash
   cd /tmp
   curl -s https://api.github.com/repos/hgaiser/moonshine/releases/latest | \
     grep -E '"(tag_name|browser_download_url)"'
   wget <the _amd64.deb URL> <the SHA256SUMS URL>
   sha256sum -c SHA256SUMS --ignore-missing
   sudo apt install -y ./moonshine_*_amd64.deb
   ```

3. Groups, lingering and the service. Since 0.20 it's a system service,
   `moonshine@<user>`; lingering is what lets it run with no login:
   ```bash
   sudo usermod -aG input,render,moonshine $USER
   sudo loginctl enable-linger $USER
   sudo systemctl enable --now moonshine@$USER
   sudo reboot
   ```

4. Point the Steam entries in `~/.config/moonshine/config.toml` at the
   right launcher. A config restored from Fedora says `/usr/bin/steam`:
   ```bash
   sed -i 's|/usr/bin/steam|/usr/games/steam|g' ~/.config/moonshine/config.toml
   sudo systemctl restart moonshine@$USER
   ```
   The scanner entry looks like this:
   ```toml
   [[application_scanner]]
   type = "steam"
   library = "$HOME/.local/share/Steam"
   command = ["/usr/games/steam", "-bigpicture", "steam://rungameid/{game_id}"]
   ```

5. Pair with Moonlight. Headless pairing means no notification appears;
   follow the Moonshine log (`journalctl -u moonshine@$USER -f`) for the
   pairing link, or use the control panel on `https://127.0.0.1:47990`
   through an SSH tunnel (`ssh -L 47990:localhost:47990 <user>@<host>`).
   Pairing data lives in `~/.config/moonshine`, so after a restore the
   client connects without a new PIN.

6. Launch Steam once through Moonlight and log in. This creates
   `libraryfolders.vdf`, without which the scanner sees no games.

7. Set resolution in the Moonlight client, not on the server. Moonshine
   sizes its virtual compositor to whatever the client requests.

**Fedora:** Steam comes from RPM Fusion (`sudo dnf install steam`, after
adding the free and nonfree release packages), Moonshine from the
release's `.rpm`, and the launcher is `/usr/bin/steam`. Open 47984,
47989, 47990 and 48010/tcp and 47998 to 48000/udp in firewalld.

### Steam after a restore: the `~/.steam` links
Debian's launcher decides Steam is installed by looking at
`~/.steam/steam`. If `~/.steam` wasn't restored, the launcher tries a
first install, has no display to show its dialog on, and quits with
`Installation cancelled`. Moonlight then shows error 503. Recreate the
links to the restored Steam folder:

```bash
rmdir ~/.steam/debian-installation 2>/dev/null   # left by a failed first launch
mkdir -p ~/.steam
ln -sfn ~/.local/share/Steam ~/.steam/steam
ln -sfn ~/.local/share/Steam ~/.steam/root
/usr/games/steam 2>&1 | head -3    # Starting SteamRT3 Steam, not Installation cancelled
```

`-sfn` replaces a link instead of creating a new one inside the folder it
points to.

### Moonshine's Vulkan layer breaks Direct3D games here
The package installs an implicit Vulkan layer,
`VK_LAYER_FERRISCOPE_wsi_x86_64`, that loads into every game Moonshine
starts and handles Xwayland bypass, HDR and frame pacing. On Debian 13
with Moonshine 0.22 it makes every Direct3D game tested fail to create its
GPU device. The Proton log (`PROTON_LOG=1 %command%`) shows:

```
Failed to create Vulkan device: VK_ERROR_INITIALIZATION_FAILED
D3D11InternalCreateDevice: Failed to create D3D11 device
```

Each game then fails in its own way: "GPU: Shader 5.0" (PES 2021),
"Rockstar Games Launcher failed to initialize" (Red Dead Redemption 2),
"DX12 is not supported" (Insurgency: Sandstorm), or a silent exit
(F1 25). Fedora with the same Moonshine and NVIDIA driver versions didn't
have this; the Vulkan loader version was ruled out, and the real cause is
still unknown.

The layer is turned off for every game through the user session's
environment, which Moonshine's game launches inherit:

```bash
echo 'DISABLE_FERRISCOPE_WSI=1' > ~/.config/environment.d/ferriscope.conf
sudo reboot
systemctl --user show-environment | grep -i ferriscope
```

The cost is the layer's HDR passthrough and frame pacing. To test a later
Moonshine release, remove the file, reboot and launch a Direct3D game. For
a single game, `DISABLE_FERRISCOPE_WSI=1 %command%` in its Steam launch
options does the same.

### Proton
- GE-Proton: take only the `-x86_64` assets from the latest release (a
  plain glob also matches the aarch64 build), verify with its
  `.sha512sum`, and extract into
  `~/.local/share/Steam/compatibilitytools.d/`.
- A "This application could not be started" box before a game is Proton's
  Xalia accessibility helper crashing. Harmless: click No, or put
  `PROTON_USE_XALIA=0` in the launch options.
- Mods with Windows installers, and Sider: see
  [pes2021-sider-headless](https://github.com/eloymelo/pes2021-sider-headless).

### Moonlight client settings
| Setting | Recommendation |
|---|---|
| Codec | AV1 if the client decodes it in hardware (Apple M3 and later); otherwise HEVC. At 150 Mbps on a LAN all three look alike; the difference shows on Wi-Fi or over Tailscale |
| FPS | The game's real frame rate. The bitrate is spread over every frame sent, so 144 FPS for a 60 FPS game halves the detail per frame |
| Bitrate | The slider's maximum on a wired LAN |
| Frame pacing | On, to smooth stutter |
| HDR | Off while the ferriscope layer is disabled |

Quit the running app in Moonlight before changing codec, resolution or
FPS. Those only apply to a new stream, and Moonshine refuses a second
stream while one is active: Moonlight then reports "Starting RTSP
handshake failed: Error 500" and blames the firewall.

### Troubleshooting
| Symptom | Cause |
|---|---|
| `503 Application failed to start`, log says `steam not found in PATH` | Steam isn't installed, or the config still points at `/usr/bin/steam` on Debian |
| `503`, log says the application exited within 2 s with exit code 1 | The `~/.steam` links are missing (see above). Set `stderr = "journal"` on the application in `config.toml` to see the app's own error |
| `Failed to list Steam libraries` | Harmless until you log into Steam once |
| `Failed to show PIN notification: ServiceUnknown` | Harmless. There is no notification daemon on a headless box |
| RTSP handshake failed, Error 500 | A stream is still running. Quit the app in Moonlight, or restart `moonshine@<user>` |
| Stream stuck at low resolution | Set it client-side in Moonlight |
| Game errors about the GPU, Direct3D or a launcher failing to initialize | The ferriscope layer, see above |

```bash
systemctl status moonshine@$USER
journalctl -u moonshine@$USER -n 100 --no-pager -f
moonshine healthcheck
```

A manual `moonshine healthcheck` while the service runs reports "Ports
FAIL" (the service holds them) and a sleep-inhibit warning; both are
harmless.

## Fallback that also worked, Sunshine with Xorg, Openbox and picom
Only worth using if Moonshine is unavailable, since it needs a persistent
X session. The missing piece for a long time was picom. Without a
compositor, Steam Big Picture renders black even though the process is
alive and streaming.

```bash
sudo dnf install openbox xorg-x11-server-Xorg xorg-x11-xinit picom -y
```

`/etc/X11/Xwrapper.config`:
```
allowed_users=anybody
needs_root_rights=yes
```

`~/start-openbox.sh`:
```bash
#!/bin/bash
export DISPLAY=:0
Xorg :0 vt7 -novtswitch -sharevts &
sleep 3
openbox &
sleep 1
picom --backend glx &      # the backend must be explicit on Fedora
sleep 1
sunshine
```

This path requires a dummy DisplayPort plug, after which Sunshine
captures through NvFBC. Stop the systemd user unit first to avoid an RTSP
port clash on 48010:

```bash
systemctl --user stop app-dev.lizardbyte.app.Sunshine.service
```

Match the Sunshine package to the exact OS release. A package built for a
different Fedora version produces dependency errors that look like broken
software but are only a version mismatch. Note that the service is a user
unit, not a system one:

```bash
systemctl --user enable --now app-dev.lizardbyte.app.Sunshine.service
```

For CSRF errors in the web UI, set this in
`~/.config/sunshine/sunshine.conf`:

```
csrf_allowed_origins=https://<server-ip>:47990
```
