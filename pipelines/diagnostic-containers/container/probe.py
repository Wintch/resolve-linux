#!/usr/bin/env python3
"""Inside the diagnostic container: boot Resolve -nogui on a private Xvfb and report what the scripting API
answers. Exit 0 when the API answered, 1 when it did not (the tail of Resolve's output says why).
    probe.py [seconds to wait, default 150]
"""
import json
import os
import signal
import subprocess
import sys
import time

LOG = "/tmp/resolve-probe.log"
MODULES = "/opt/resolve/Developer/Scripting/Modules/"


def main():
    wait = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    os.environ.update(DISPLAY=":99", RESOLVE_SCRIPT_API="/opt/resolve/Developer/Scripting",
                      RESOLVE_SCRIPT_LIB="/opt/resolve/libs/Fusion/fusionscript.so")
    sys.path.append(MODULES)
    out = {"answered": False}
    with open(LOG, "wb") as log:
        xvfb = subprocess.Popen(["Xvfb", ":99", "-screen", "0", "1920x1080x24", "-nolisten", "tcp"],
                                stdout=log, stderr=log)
        time.sleep(1)
        resolve = subprocess.Popen(["/opt/resolve/bin/resolve", "-nogui"], stdout=log, stderr=log,
                                   start_new_session=True)
        try:
            import DaVinciResolveScript as dvr
            start = time.monotonic()
            while time.monotonic() - start < wait and resolve.poll() is None:
                app = dvr.scriptapp("Resolve")
                if app:
                    time.sleep(3)   # the object appears before the project manager is ready
                    pm = app.GetProjectManager()
                    out = {"answered": True, "seconds": round(time.monotonic() - start, 1),
                           "product": app.GetProductName(), "version": app.GetVersionString(),
                           "project_manager": bool(pm),
                           "project": pm.GetCurrentProject().GetName() if pm and pm.GetCurrentProject() else None,
                           "media_storage": app.GetMediaStorage().GetMountedVolumeList()}
                    break
                time.sleep(2)
            out["resolve_exit"] = resolve.poll()
        finally:
            for proc in (resolve, xvfb):
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM) if proc is resolve else proc.terminate()
                    try:
                        proc.wait(20)
                    except subprocess.TimeoutExpired:
                        proc.kill()
    if not out["answered"]:
        with open(LOG, errors="replace") as f:
            out["log_tail"] = f.read()[-3000:]
    print(json.dumps(out, indent=1))
    return 0 if out["answered"] else 1


if __name__ == "__main__":
    sys.exit(main())
