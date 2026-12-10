# Upgrade map: Resolve 21.2.1 and davinci-resolve-mcp v5.14.38

Checked 2026-12-10. **The regression suite passes on Studio 21.2.1 + community server v5.14.38 in a container** ([diagnostic-containers](pipelines/diagnostic-containers/), RTX 3060 Ti, driver 595.112.07, `-nogui`): 90 OK, 4 WARN, 4 SKIP, 1 FAIL, and the failure is the Resolve bug already [known](pipelines/regression/README.md#known-results) on 21.2. Not repeated with 21.2.1 installed natively: the rest of the repo is still measured on 21.2.

| | Before | Validated now (container) |
|---|---|---|
| DaVinci Resolve Studio | 21.2 | 21.2.1 |
| [davinci-resolve-mcp](https://github.com/samuelgursky/davinci-resolve-mcp) | v5.2.11 | v5.14.38 |

## Resolve 21.2.1 (vendor release notes)
Studio: more of the AI assistant features (transcription, silence removal, clip organization, timeline rendering), an audio volume keyframe command, up to 2,048 bus channels, ambisonics. Both editions: audio sync and silence removal across transitions, some Resolve FX.

## What changed in the servers
- Community: 37 compound tools in both versions, many more actions (753 documented). No longer advertised in `media_pool_item_markers`: `set_name`, `link_full_resolution_media`, `monitor_growing_file`, `replace_clip_preserve_sub_clip`. Nothing in this repo called them.
- Vendor `ResolveMCP`: 18 -> 19 tools. `get_scripting_docs` is now `get_docs`; `describe_timeline` is new.
- Scripting stub: the `Database` calls of `ProjectManager` are renamed to `ProjectLibrary` ones. Nothing in this repo called them.
- The [local patches](pipelines/mcp-benchmark/patches/) are still needed and apply.
- The Node server (`drx` codec) now writes only under the system temp dir (or `RESOLVE_ADVANCED_OUTPUT_DIR`).
- The community server writes its log inside its own checkout (`logs/`): that folder has to be writable.

### Behaviour changes that matter unattended
- `media_pool.append_to_timeline` first duplicates the timeline into an `Archive` bin. Archiving an empty timeline under `-nogui` is untested.
- All community server processes on a machine share one lock; a call waits 30 s and returns `RESOLVE_BUSY`. A call stuck on a `-nogui` dialog blocks the others.
- Confirm tokens cover more actions (relink, unlink, clip replace, `timeline_versioning.prune`).
- Several output paths are confined to the temp dir or `DAVINCI_RESOLVE_MCP_OUTPUT_DIR`. `render.set_settings` is not.
- The update check calls GitHub at start (not new); `DAVINCI_RESOLVE_MCP_UPDATE_MODE=never` stops it.

### Security
v5.2.11 is affected by advisories fixed later, including GHSA-3rvw-8897-xq63 (5.6.0: `setup` could point the audit log at any file) and several arbitrary-write fixes (5.10.0, 5.14.13-15). Upgrade.

## Results so far
**Free 21.2.1, in a container** (RTX 3060 Ti, driver 595):
- Installs with makeresolvedeb 1.10.1 and starts in CUDA mode, with no first-run wizard; a project can be created.
- **No external scripting** (see [FREE-EDITION.md](FREE-EDITION.md)), so neither MCP server can drive it.
- About 136 MiB of VRAM with an empty project open.

**Studio 21.2.1, in a container** (same machine, USB licence key passed in): opens, external scripting is `Local` by default, `-nogui` answers in 5-10 s, the vendor `ResolveMCP` is there, renders (DNxHR, ProRes, H.264) complete. `TimelineItem.RippleDeleteSilence` still deletes the whole audio item.

### What a container needed, none of it visible on a desktop machine
| Symptom | Cause | In the image |
|---|---|---|
| `-nogui` exits a few seconds after starting | two required Extras packages cannot be downloaded without network | copied in at build time |
| a render with audio stays at 0 % (video only completes) | no audio device | null ALSA device in `/etc/asound.conf` |
| the shared session never quits its own Resolve | Resolve leaves `/proc/<pid>/environ` unreadable, so its `DISPLAY` is unknown | the launcher and the regression library also match it by session id |
| two "Resolve" processes | a `resolve monitor` child with the same command line | the library counts only the parent |
| community server dies at start | its `logs/` folder was not writable | owned by the test user |
| "Word Highlight" subtitles fail | no Segoe UI Black | a renamed Noto Sans Black, made at build time |

Under the virtual display the log also fills with `Failed to register OpenGL object for CUDA interop` and an unanswered "Your GPU memory is full" message; the renders and the suite complete anyway. The same lines are in the logs of a native 21.2 run on that machine under a virtual display.

## Not covered yet
- 21.2.1 installed natively, and drivers or cards other than the one above.
- Moving a project exported by the free edition into Studio (what free reads and exports is measured: [FREE-EDITION.md](FREE-EDITION.md#scripting-from-inside-resolve)).
- The GUI under the virtual display (`--gui-xvfb`), the SSH dispatcher and the desktop-bound `headless` backend: skipped in a container.
- `media_pool.append_to_timeline` archiving an empty timeline under `-nogui`.
