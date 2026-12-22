#!/usr/bin/env bash
# Start, stop or enter the diagnostic container of one edition, on the Docker host with the GPU.
#   run.sh studio|free up              create and start it (replaces a stopped one; its /home/resolve volume stays)
#   run.sh studio|free down            remove the container (the volume stays: docker volume rm resolve-diag-<edition>)
#   run.sh studio|free exec CMD...     run CMD inside as the unprivileged user
# Isolation: no network, no capabilities, no host folder; only the GPU and, for studio, the USB licence key.
set -euo pipefail
usage() { echo "usage: run.sh studio|free up|down|exec CMD..." >&2; exit 2; }
edition="${1:-}"; action="${2:-}"
[[ "$edition" == studio || "$edition" == free ]] || usage
name="resolve-diag-$edition"
case "$action" in
    up)
        other=resolve-diag-$([[ $edition == studio ]] && echo free || echo studio)
        # both editions may run side by side (synthetic checks), but they share the card: refuse a second one
        # that would start short of memory. Never take timings with both up.
        if [[ -n "$(docker ps -q --filter "name=^${other}\$")" ]]; then
            free_mb=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
            if (( free_mb < ${RESOLVE_DIAG_MIN_FREE_MB:-3000} )); then
                echo "$other is running and only ${free_mb} MB of VRAM are free: stop it first" >&2; exit 1
            fi
            echo "note: $other is also running; ${free_mb} MB of VRAM free" >&2
        fi
        usb=()
        if [[ "$edition" == studio ]]; then
            # the dongle's node changes when it is replugged: look it up every time
            read -r bus dev < <(lsusb -d "${RESOLVE_DONGLE_ID:-096e:0201}" | awk '{sub(":", "", $4); print $2, $4; exit}') \
                || { echo "no licence dongle found (lsusb -d ${RESOLVE_DONGLE_ID:-096e:0201})" >&2; exit 1; }
            usb=(--device "/dev/bus/usb/$bus/$dev")
        fi
        docker rm -f "$name" >/dev/null 2>&1 || true
        docker run -d --name "$name" --hostname "$name" --init --label "resolve-update=${RESOLVE_DIAG_LABEL:-0}" \
            --network none --cap-drop ALL --security-opt no-new-privileges \
            --device "${RESOLVE_DIAG_GPU:-nvidia.com/gpu=0}" "${usb[@]}" \
            --shm-size 2g --memory 20g --pids-limit 4096 \
            -v "${RESOLVE_DIAG_VOLUME:-$name}:/home/resolve" "${RESOLVE_DIAG_IMAGE:-resolve-diag-$edition:latest}" >/dev/null
        echo "$name up"
        ;;
    down) docker rm -f "$name" ;;
    exec) shift 2; [[ $# -gt 0 ]] || usage; docker exec -i "$name" "$@" ;;
    *) usage ;;
esac
