# Diagnostic containers

DaVinci Resolve and the community MCP server in a Docker container, one image per edition, to try a release without touching the host's own install.

Needs: an NVIDIA GPU, its driver, the NVIDIA Container Toolkit (CDI), Docker with BuildKit, about 40 GB free while building.

```bash
# installer: free from the vendor's page, studio with ../resolve-update/download_resolve.sh
./build.sh free   DIR_WITH_FREE_ZIP   /path/to/makeresolvedeb_*_multi.sh
./build.sh studio DIR_WITH_STUDIO_ZIP /path/to/makeresolvedeb_*_multi.sh   # plus DIR/extras, see below
./run.sh free up
./run.sh free exec python3 /opt/resolve-linux/pipelines/diagnostic/probe.py   # does the scripting API answer?
./run.sh free down
./check.sh                                    # studio: the whole regression suite, ends in PASS or FAIL
```

| | |
|---|---|
| Isolation | no network, no capabilities, `no-new-privileges`, no host folder; only the GPU and, for Studio, the USB licence key's device node |
| State | `/home/resolve` is a volume per edition (`resolve-diag-<edition>`) |
| Both at once | allowed while enough VRAM is free (`RESOLVE_DIAG_MIN_FREE_MB`, 3000). Do not take timings with both up |
| Images | they contain Resolve: keep them on the machine that built them, never push them |

`check.sh` is the one command to run after changing Resolve, the server or the driver: it exits 0 only if nothing failed beyond the [known results](../regression/README.md#known-results). It takes a few minutes and uses the GPU and the licence key.

## Studio's required Extras packages

Studio 21.2.1 asks for two Extras packages at start and tries to download them. A container with no network cannot, and then **`resolve -nogui` exits a few seconds after starting** (segmentation fault on the way out, nothing on screen to say why). The GUI only shows "Missing Packages Detected" and carries on.

`build.sh` copies `DIR/extras/` into the image's `/opt/resolve/Extras`. Fill it with the two package folders from the `/opt/resolve/Extras` of an install that has already downloaded them; the log names them (`Missing pre-loaded package(s) [..]` in `ResolveDebug.txt`). On 21.2.1: `4-BBJ0l6...` (19 MB) and `9cx2Nhyv...` (2.3 GB). The free edition asks for none.

## Notes
- A minimal Debian image lacks libraries Qt's display plugin needs; Resolve then exits at once with code 0. The Dockerfile lists them and fails the build if one is missing.
- `-nogui` draws nothing. To see a dialog, start `resolve` without it on the Xvfb display and capture it (`ffmpeg -f x11grab ... -i :99`); `xdotool` clicks.
- The probe answers nothing in the free edition: it has no external scripting.
- Studio 21.2.1 with the dongle passed in: it opens, external scripting is on `Local` by default and `-nogui` answers in about 10 s (RTX 3060 Ti, driver 595.112.07, about 140 MB of video memory idle).
- No sound card in a container: without the null ALSA device the image sets up, a render with audio stays at 0 %.
- The other things a container needed are listed in [UPGRADE-21.2.1.md](../../UPGRADE-21.2.1.md#what-a-container-needed-none-of-it-visible-on-a-desktop-machine).
