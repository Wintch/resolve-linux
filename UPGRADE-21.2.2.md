# Upgrade map: Resolve 21.2.2 and davinci-resolve-mcp v11.6.0

For anyone moving from Resolve Studio 21.2.1 with community server v7.1.2. Checked 2026-12-22.

**The regression suite passes on Studio 21.2.2 + community server v11.6.0 in a container** (RTX 3060 Ti, NVIDIA
595.112.13): 87 OK, 7 WARN, 4 SKIP and 1 FAIL, which is Resolve's own `RippleDeleteSilence`
([known results](pipelines/regression/README.md#known-results)).

## Versions

| | before | after |
|---|---|---|
| DaVinci Resolve Studio | 21.2.1 | 21.2.2 |
| community server | v7.1.2 | v11.6.0 |
| makeresolvedeb | 1.10.1 | 1.10.1 (still the newest) |
| vendor `ResolveMCP` | 19 tools | 19 tools, unchanged |

## Resolve 21.2.2 (vendor release notes, not tried here unless said)

[Studio readme](https://www.blackmagicdesign.com/support/content/readme/80ec658fb65a44f0b89513d6be9fd964), dated 2026-12-14.

- "Multiple scripting API improvements", with no detail. The suite's reading of the scripting stubs shows 103 entries
  added since the baseline ([stub_methods.json](pipelines/regression/baselines/stub_methods.json)).
- Blackmagic RAW 6.1, Nikon camera control, packed DCDM decode and encode.
- Fixes: ARRI RAW in ACES AMF exports, spanned BRAW numbering, an extra spatial audio track on iPhone clips, 5.1 LFE
  from nested timelines, XDCAM render jobs, playback of heavy comps, blank inspector on Fusion transitions.
- Linux: no change listed. The driver minimum stated is NVIDIA Studio 580.119.02.
- **Projects created or opened in 21.2.2 can no longer be opened in 20.3.2.** Back up before upgrading.

## Community server v7.1.2 to v11.6.0 (upstream changelog, not tried here)

Can break an existing caller:

- v8: page switches are refused during playback; saved edit-engine plans only run on an unchanged timeline;
  `execute_swap` requires `inherit_properties`; on macOS, a call that crashed the same Resolve build twice is refused.
- v9: changes are read back (`WRITE_NOT_APPLIED`, `OUTCOME_UNKNOWN`); `timeline` `set_current` with an unknown id is
  an error; empty selectors are refused; timeline marks count from the timeline start.
- v10: an action that picks a timeline by a name several timelines share is refused (`TIMELINE_NAME_AMBIGUOUS`); a
  render preset that would write outside the allowed folders is refused.
- v11: a `move_clips` that cannot place everything, or a batch with an unknown clip id, fails whole; a timeline built
  with only some of its clips is reported as a failure (`TIMELINE_BUILD_INCOMPLETE`) and left in place.

Useful on Linux: `resolve_control` `observe` (answers while a call is stuck), `timeline` `edit_as_copy` (trim, slip,
split on a copy), `media_pool` `create_multicam_clips`, and `RESOLVE_MCP_ISOLATED_CONNECTION=1` (off by default) for
a Resolve call that never returns. Upstream reports live checks on macOS only for this range.

## What was not checked

- Hardware (NVENC) rendering: the encoder stayed idle during the suite.
- The new actions themselves.
- The benchmark and render-flow scripts in [pipelines/mcp-benchmark](pipelines/mcp-benchmark/): read against the
  v11.6.0 source, with no breakage found, but not run.
- A native install: only the container.

## One thing a container needed

Resolve did not become scriptable in 120 s on a brand-new `/home/resolve` volume, with 21.2.1 as well as 21.2.2; on a
home where it had run before, it did. The cause was not found.
