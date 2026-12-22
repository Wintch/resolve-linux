#!/usr/bin/env bash
# Does this Studio image still work? One command for a person or a bot, on the Docker host with the GPU:
# start the container, build the fixture project, run the regression suite, remove the container.
#   check.sh            exit 0 = PASS: nothing failed, or only failures listed in KNOWN
#                       exit 1 = checks failed; exit 2 = the suite did not run as a whole
#   check.sh --keep     leave the container up afterwards, to look at it
# Build the image first (build.sh studio ...). Free has no external scripting, so there is no suite for it.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# "module :: check" of failures that are Resolve's own, described in ../regression/README.md#known-results
KNOWN='t40_api212 :: RippleDeleteSilence'
log="${CHECK_LOG:-$(mktemp -t resolve-check.XXXXXX.log)}"

[[ "${1:-}" == --keep ]] || trap '"$here/run.sh" studio down >/dev/null' EXIT
"$here/run.sh" studio up || { echo "FAIL: the container did not start"; exit 2; }

"$here/run.sh" studio exec sh -c '
    export RESOLVE_SCRIPT_API=/opt/resolve/Developer/Scripting RESOLVE_SCRIPT_LIB=/opt/resolve/libs/Fusion/fusionscript.so
    export PYTHONPATH=/opt/resolve/Developer/Scripting/Modules/
    cd /opt/resolve-linux/pipelines/mcp-benchmark
    py=$RESOLVE_MCP_COMMUNITY_REPO/venv/bin/python
    RESOLVE_XVFB_NOGUI=1 timeout 600 $py resolve_xvfb_stdio.py $RESOLVE_MCP_COMMUNITY_REPO -- $py setup_bench_project.py || exit 3
    sleep 15
    cd ../regression && timeout 2400 ./run.sh' >"$log" 2>&1
rc=$?

sed -n '/^module /,/^total /p' "$log"
failed="$(sed -n '/^FAIL:/,/^WARN:\|^reports:/s/^  \([^ ]* :: [^:]*\):.*/\1/p' "$log")"
new="$(grep -vxF "$KNOWN" <<<"$failed" | grep . || true)"
echo "log: $log"
# rc 1 = the suite ran and something failed; anything else non-zero = it did not run as a whole
if [[ $rc -eq 0 ]] || { [[ $rc -eq 1 && -n "$failed" && -z "$new" ]]; }; then
    [[ -n "$failed" ]] && echo "known failures: $failed"
    echo PASS
    exit 0
fi
echo "FAIL (exit $rc)"
[[ -n "$new" ]] && echo "$new" || tail -15 "$log"
[[ $rc -eq 1 && -n "$new" ]] && exit 1
exit 2
