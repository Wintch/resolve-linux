# update

Moves the pinned versions (DaVinci Resolve, the community MCP server, makeresolvedeb) to the newest ones, and keeps
them only if the [regression suite](../regression/) passes in the [diagnostic container](../diagnostic-containers/).
Meant to run daily by a scheduler and a small model. First complete run on 2026-12-22 (`run --no-push`, watched). Not scheduled yet: on a
shared GPU, agree first how the suite reserves it.

## For whoever runs it (person or model)

From the repository root:

```bash
python3 pipelines/update/update.py check      # 0 nothing newer: stop here. 10 newer: go on. 2: report it.
python3 pipelines/update/update.py run        # only through the wrapper that reserves the GPU
```

The last line of `run` is `RESULT: ...`. Report that line as it is.

| `run` exit code | Meaning | What to do |
|---|---|---|
| 0 | nothing new, or updated and pushed (the line says which) | report the line |
| 1 | the new versions failed the tests; nothing changed | send the line and the report it names to the operator |
| 2 or anything else | it could not run | send the line to the operator |

- Do not retry, and do not edit code, tests, baselines or pins to make it pass.
- Do not call `run` if the GPU could not be reserved.
- The first run took about half an hour (11 GB download, package, image build and the suite). Run it in the background and
  do not kill it on a short timeout.
- It pushes only to the private remote. Publishing further is a separate step that a person approves.

## Setup of the test host

The Docker GPU host of the diagnostic containers, with the Studio licence key plugged in, a checkout of this
repository, and push rights on the remote (`RESOLVE_UPDATE_REMOTE`, default `gitea`). `update.py preflight` says
what is missing. Environment:

| Variable | What |
|---|---|
| `RESOLVE_UPDATE_SEED_VOLUME` | Docker volume with a home where the suite has passed (default `resolve-diag-studio`); each run tests on a fresh copy of it. A brand-new home did not become scriptable in 120 s (seen on 21.2.1 and 21.2.2, cause not found) |
| `RESOLVE_UPDATE_DIR` | state folder outside the repository: reports, logs, installers (the last two versions are kept) |
| `MAKERESOLVEDEB` | path to the newest `makeresolvedeb_*_multi.sh`, downloaded by hand from [its author](https://www.danieltufvesson.com/makeresolvedeb) |
| `RESOLVE_EXTRAS` | the Extras package folders Studio asks for at start |
| `RESOLVE_UPDATE_MIN_FREE_GB` | free space required before starting (default 60, not measured) |

| `RESOLVE_UPDATE_GPU_ENTER` / `_LEAVE` | optional executables run right before and after the suite, the only part that uses the GPU: reserve and release it there. A failing ENTER stops the run |

The scheduler tells the people who share the machine.

## What gets recorded

A report with the upstream release notes and the log, in the state folder; when the suite does not pass, also Resolve's own log (`resolve-logs-run-*`, not for committing). On PASS, an entry in `CHANGES.md` here,
committed with the new pins and baselines.

## Limits

- It tests in a container without network, with `resolve -nogui`: not a desktop install, not the free edition,
  not the drivers of another machine.
- It does not watch NVIDIA driver releases or security bulletins: read those by hand.
- A release that removes something from the API fails on purpose, even if nothing of ours used it.
- A new major version is taken like any other: the suite is the only gate.
- The image build downloads the new server's Python and npm dependencies, so it runs code published hours earlier.
  The build gets neither the licence key nor any git credential; the test container has no network.
- A new Resolve may require Extras packages that `RESOLVE_EXTRAS` does not have: the suite then does not start.

Offline tests: `python3 pipelines/update/test_update.py`.
