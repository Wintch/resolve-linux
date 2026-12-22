#!/usr/bin/env python3
"""Move the pinned versions forward, only if the regression suite passes.

    update.py check            what is pinned and what is newest (changes nothing)
    update.py preflight        is this host ready for `run`? (changes nothing)
    update.py run              check, build, test; on PASS commit and push, on FAIL change nothing
    update.py run --no-push    the same, but leave the commit on a local branch: for a first, watched run

check exits 0 (nothing newer), 10 (something newer) or 2 (could not tell). preflight and run exit 0 (fine),
1 (the new versions failed the tests) or 2 (could not run). The last line of `run` is always "RESULT: ...".

All work happens in a throwaway git worktree, so the checkout it runs from is never modified. Environment:
    RESOLVE_UPDATE_DIR   state folder outside the repo (lock, reports, installers)
    MAKERESOLVEDEB       path to the newest makeresolvedeb_*_multi.sh
    RESOLVE_EXTRAS       the Extras package folders Studio asks for (see ../diagnostic-containers/README.md)
    RESOLVE_UPDATE_GPU_ENTER, RESOLVE_UPDATE_GPU_LEAVE
                         optional executables run right before and after the only part that uses the GPU (the suite):
                         reserve and release it. If ENTER fails the suite is not run; LEAVE always runs after ENTER
Whoever schedules `run` tells the people who share the machine.
"""
import argparse
import datetime
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = "pipelines/diagnostic-containers/Dockerfile"
BASELINES = "pipelines/regression/baselines"
CHANGELOG = "pipelines/update/CHANGES.md"
MCP_REPO = "https://github.com/samuelgursky/davinci-resolve-mcp"
REMOTE = os.environ.get("RESOLVE_UPDATE_REMOTE", "gitea")
MIN_FREE_GB = int(os.environ.get("RESOLVE_UPDATE_MIN_FREE_GB", "60"))
CONTAINER = "resolve-diag-studio"
IMAGE = "resolve-diag-studio"
CANDIDATE = "candidate"
VOLUME = "resolve-diag-update"
RESOLVE_LOGS = "/home/resolve/.local/share/DaVinciResolve/logs"
OURS = "label=resolve-update=1"
SEED = os.environ.get("RESOLVE_UPDATE_SEED_VOLUME", "resolve-diag-studio")   # a home where the suite has already passed
CODE = ["pipelines/update/update.py"] + [f"pipelines/diagnostic-containers/{n}.sh" for n in ("build", "run", "check")]
# nothing that looks like one installation or a credential goes into the public history
PRIVATE = re.compile(r"\b(?:10(?:\.\d{1,3}){3}|(?:192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2})\b|/home/(?!resolve\b)\w+"
                     r"|[\w.+-]+@(?!users\.noreply)[\w-]+\.[a-z]{2,}|(?:ghp|github_pat)_[A-Za-z0-9_]{20,}|\bsk-[A-Za-z0-9_-]{20,}"
                     r"|BEGIN [A-Z ]*PRIVATE KEY")


class CannotRun(Exception):
    pass


def sh(argv, cwd=ROOT, timeout=600, log=None, check=True, env=None):
    """Run a command in its own process group; return (exit code, output). A timeout or a signal kills the group."""
    argv = [str(a) for a in argv]
    try:
        p = subprocess.Popen(argv, cwd=cwd, text=True, errors="replace", env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, start_new_session=True)
    except OSError as exc:
        raise CannotRun(f"{argv[0]}: {exc}")
    try:
        out = p.communicate(timeout=timeout)[0]
    except BaseException as exc:
        for sig in (signal.SIGTERM, signal.SIGKILL):   # ask first, then insist: nothing may outlive the cleanup
            try:
                os.killpg(p.pid, sig)
                p.wait(timeout=30)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                pass
        if log:
            try:
                partial = p.communicate(timeout=10)[0]
            except (OSError, ValueError, subprocess.TimeoutExpired):
                partial = "(output lost)"
            with open(log, "a") as f:
                f.write(f"$ {' '.join(argv)}\n{partial}\n[interrupted]\n")
        if isinstance(exc, subprocess.TimeoutExpired):
            raise CannotRun(f"{argv[0]} {argv[1] if len(argv) > 1 else ''}: no end after {timeout} s")
        raise
    if log:
        with open(log, "a") as f:
            f.write(f"$ {' '.join(argv)}\n{out}\n[exit {p.returncode}]\n")
    if check and p.returncode != 0:
        raise CannotRun(f"{' '.join(argv)} -> {p.returncode}: {out.strip()[-400:]}")
    return p.returncode, out


SIGNALS = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)


def ignore_signals():
    for sig in SIGNALS:
        signal.signal(sig, signal.SIG_IGN)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "version-check"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except OSError as exc:
        raise CannotRun(f"{url}: {exc}")


def key(version):
    """'v7.1.2' -> (7, 1, 2). '21.2' and '21.2.0' are the same release."""
    nums = [int(n) for n in re.findall(r"\d+", version)]
    return tuple(nums + [0] * (3 - len(nums)))


def tag_commits(ls_remote):
    """`git ls-remote --tags` output -> {vX.Y.Z: commit it points to}."""
    tags = {}
    for line in ls_remote.splitlines():
        m = re.fullmatch(r"([0-9a-f]{40})\trefs/tags/(v\d+\.\d+\.\d+)(\^\{\})?", line)
        # an annotated tag has a second, peeled line: that is the commit
        if m and (m.group(3) or m.group(2) not in tags):
            tags[m.group(2)] = m.group(1)
    if not tags:
        raise CannotRun("no version tags in the MCP repository")
    return tags


def pins(root=ROOT, docker=None, versions=None):
    docker = docker or (root / DOCKERFILE).read_text()
    mcp = re.search(r"^ARG MCP_TAG=(\S+)$", docker, re.M)
    commit = re.search(r"^ARG MCP_COMMIT=([0-9a-f]{40})$", docker, re.M)
    package = json.loads(versions or (root / BASELINES / "versions.json").read_text())["resolve_package"]
    resolve = re.search(r" (\d+(?:\.\d+)+)-mrd(\d+(?:\.\d+)+)$", package)
    if not (mcp and commit and resolve):
        raise CannotRun("cannot read the pinned versions from the Dockerfile and baselines/versions.json")
    return {"resolve": resolve.group(1), "mcp": mcp.group(1), "makeresolvedeb": resolve.group(2)}, commit.group(1)


def published_pins():
    """The pins on the remote's main: `run` never updates the checkout it starts from."""
    sh(["git", "fetch", REMOTE, "main"], timeout=120)
    show = lambda path: sh(["git", "show", f"{REMOTE}/main:{path}"])[1]
    return pins(docker=show(DOCKERFILE), versions=show(f"{BASELINES}/versions.json"))


def latest():
    listing = sh(["bash", ROOT / "pipelines/resolve-update/download_resolve.sh", "--list"], timeout=90)[1]
    releases = re.findall(r"^(\d+\.\d+\.\d+)\t", listing, re.M)
    makers = re.findall(r"makeresolvedeb_(\d+\.\d+\.\d+)", fetch("https://www.danieltufvesson.com/makeresolvedeb"))
    if not releases or not makers:
        raise CannotRun("a version listing came back empty: the source page probably changed")
    tags = tag_commits(sh(["git", "ls-remote", "--tags", MCP_REPO], timeout=90)[1])
    return {"resolve": max(releases, key=key), "mcp": max(tags, key=key), "makeresolvedeb": max(makers, key=key)}, tags


def newer(current, found):
    return {name: (current[name], found[name]) for name in current if key(found[name]) > key(current[name])}


def set_mcp_pin(text, tag, commit):
    text, a = re.subn(r"^ARG MCP_TAG=.*$", f"ARG MCP_TAG={tag}", text, flags=re.M)
    text, b = re.subn(r"^ARG MCP_COMMIT=.*$", f"ARG MCP_COMMIT={commit}", text, flags=re.M)
    if (a, b) != (1, 1):
        raise CannotRun("the Dockerfile no longer has exactly one MCP_TAG and one MCP_COMMIT")
    return text


def summary(news):
    lines = ["| component | before | after |", "|---|---|---|"]
    lines += [f"| {n} | {a} | {b} |" for n, (a, b) in news.items()]
    if "mcp" in news:
        lines += ["", "MCP server changes: {}/compare/{}...{}".format(MCP_REPO, *news["mcp"])]
    if "resolve" in news:
        lines += ["", "Resolve notes: https://www.blackmagicdesign.com/support/family/davinci-resolve-and-fusion"]
    return "\n".join(lines)


def release_notes(news):
    """The upstream release texts, for the private report only (they are other people's words)."""
    if "mcp" not in news:
        return ""
    old, new = news["mcp"]
    try:
        releases = json.loads(fetch(MCP_REPO.replace("github.com", "api.github.com/repos") + "/releases?per_page=100"))
        return "".join(f"\n\n### {r['tag_name']}\n\n{(r.get('body') or '')[:3000]}" for r in releases
                       if key(old) < key(r["tag_name"]) <= key(new))
    except (CannotRun, ValueError, KeyError, TypeError) as exc:
        return f"\n\n(release notes not fetched: {exc})"


def state_dir():
    value = os.environ.get("RESOLVE_UPDATE_DIR", "")
    state = Path(value)
    if not value or not state.is_absolute() or state.resolve().is_relative_to(ROOT):
        raise CannotRun("set RESOLVE_UPDATE_DIR to an absolute folder outside the repository")
    state.mkdir(parents=True, exist_ok=True)
    return state.resolve()


def need_env(name):
    value = os.environ.get(name)
    if not value or not Path(value).exists():
        raise CannotRun(f"set {name} to an existing path")
    return Path(value).resolve()


def take_lock(state):
    lock = open(state / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise CannotRun("another run holds the lock")
    return lock


def containers(*filters):
    argv = ["docker", "ps"]
    for f in filters:
        argv += ["--filter", f]
    return set(sh(argv + ["-q"])[1].split())


def refuse_if_in_use():
    """A test container that does not carry our label belongs to a person."""
    name = f"name=^{CONTAINER}$"
    if containers(name) - containers(name, OURS):
        raise CannotRun(f"{CONTAINER} is running: someone is using it")


def drop_ours(log=None):
    """Remove only the containers this script started (also those left by a killed run); the lock is held."""
    left = sh(["docker", "ps", "-aq", "--filter", OURS], log=log, check=False)[1].split()
    if left:
        sh(["docker", "rm", "-f", *left], log=log, check=False)
    sh(["docker", "volume", "rm", "-f", VOLUME], log=log, check=False)


def preflight():
    """Everything that can be known before downloading 11 GB."""
    state = state_dir()
    need_env("MAKERESOLVEDEB")
    need_env("RESOLVE_EXTRAS")
    for tool in ("docker", "lsusb", "nvidia-smi", "git"):
        if not shutil.which(tool):
            raise CannotRun(f"{tool} not found: this is not the GPU test host")
    sh(["lsusb", "-d", os.environ.get("RESOLVE_DONGLE_ID", "096e:0201")])
    sh(["nvidia-smi", "-L"])
    refuse_if_in_use()
    # Resolve on a brand-new home did not become scriptable: each run starts from a copy of one that works
    if SEED == VOLUME:   # the temporary volume is removed before the copy
        raise CannotRun(f"RESOLVE_UPDATE_SEED_VOLUME cannot be {VOLUME}")
    if sh(["docker", "volume", "inspect", SEED], check=False)[0] != 0:
        raise CannotRun(f"no volume {SEED} to start from: run check.sh with it once, or set RESOLVE_UPDATE_SEED_VOLUME")
    root = sh(["docker", "info", "--format", "{{.DockerRootDir}}"])[1].strip()
    for path in (state, Path(root)):
        free = shutil.disk_usage(path if path.exists() else path.anchor).free // 10**9
        if free < MIN_FREE_GB:
            raise CannotRun(f"only {free} GB free for {path}, need {MIN_FREE_GB}")
    if not sh(["git", "config", "user.email"], check=False)[1].strip():
        raise CannotRun("git has no identity here")
    sh(["git", "ls-remote", "--exit-code", REMOTE, "refs/heads/main"], timeout=90)
    return state


def gpu_hook(name, log, timeout):
    """Run the site's GPU reservation hook, if one is set."""
    path = os.environ.get(name)
    if path:
        sh([path], timeout=timeout, log=log)


def build_and_test(tree, state, target, log):
    """Build the candidate image from the worktree and run the suite in it: True on PASS (baselines updated)."""
    maker = need_env("MAKERESOLVEDEB")
    if f"_{target['makeresolvedeb']}_" not in maker.name:
        raise CannotRun(f"MAKERESOLVEDEB is {maker.name}: download makeresolvedeb {target['makeresolvedeb']} first")
    pipe = tree / "pipelines"
    installers = state / f"resolve-{target['resolve']}-mrd{target['makeresolvedeb']}"
    installers.mkdir(exist_ok=True)
    done = installers / "download.ok"
    if not done.exists():   # an interrupted download is resumed, not mistaken for a complete one
        sh(["bash", pipe / "resolve-update/download_resolve.sh", "--studio", "--version", target["resolve"], installers],
           timeout=4 * 3600, log=log)
        done.touch()
    shutil.rmtree(installers / "extras", ignore_errors=True)
    shutil.copytree(need_env("RESOLVE_EXTRAS"), installers / "extras")
    env = {**os.environ, "RESOLVE_DIAG_CANDIDATE": CANDIDATE, "RESOLVE_DIAG_IMAGE": f"{IMAGE}:{CANDIDATE}",
           "RESOLVE_DIAG_VOLUME": VOLUME, "RESOLVE_DIAG_LABEL": "1",
           "CHECK_LOG": str(state / "check.log")}
    sh(["bash", pipe / "diagnostic-containers/build.sh", "studio", installers, maker], cwd=tree, timeout=2 * 3600,
       log=log, env=env)
    refuse_if_in_use()   # again: hours may have passed, and check.sh replaces a container of that name
    sh(["docker", "volume", "rm", "-f", VOLUME], log=log)   # nothing carried over from an earlier run
    # no GPU here; the original is mounted read-only and the copy is compared with it
    sh(["docker", "run", "--rm", "--network", "none", "--label", "resolve-update=1", "--user", "0",
        "--entrypoint", "sh", "-v", f"{SEED}:/from:ro", "-v", f"{VOLUME}:/to", f"{IMAGE}:{CANDIDATE}",
        "-c", "cp -a /from/. /to/ && cd /from && find . -type f -exec sha256sum {} + >/tmp/sums && "
              "cd /to && sha256sum -c --quiet /tmp/sums"], timeout=900, log=log)   # files only: a socket never compares
    gpu_hook("RESOLVE_UPDATE_GPU_ENTER", log, 3600)
    passed = False
    try:
        rc, out = sh(["bash", pipe / "diagnostic-containers/check.sh", "--keep"], cwd=tree, timeout=3600, log=log,
                     check=False, env=env)
        if rc == 1:
            return False
        if rc != 0 or not re.search(r"^PASS$", out, re.M):
            raise CannotRun(f"the suite did not run as a whole (check.sh exit {rc})")
        # record the new API surface from inside the same container
        sh(["docker", "exec", CONTAINER, "sh", "-c",
            "cp -r /opt/resolve-linux/pipelines /tmp/p && cd /tmp/p/regression && "
            "export PYTHONPATH=/opt/resolve/Developer/Scripting/Modules/ && "
            "./run.sh --offline --update-baselines"], log=log)
        sh(["docker", "cp", f"{CONTAINER}:/tmp/p/regression/baselines/.", tree / BASELINES], log=log)
        passed = True
        return True
    finally:
        try:
            if not passed:   # the container and its volume go next, and Resolve's own log with them
                try:
                    sh(["docker", "cp", f"{CONTAINER}:{RESOLVE_LOGS}", state / f"resolve-logs-{log.stem}"],
                       timeout=60, log=log, check=False)
                except (CannotRun, OSError) as exc:   # only a diagnostic: it must not replace the verdict
                    print(f"Resolve's log was not saved: {exc}", flush=True)
        finally:
            try:
                drop_ours(log)
            finally:
                gpu_hook("RESOLVE_UPDATE_GPU_LEAVE", log, 300)


def commit_and_push(tree, news, push, log):
    names = ", ".join(f"{n} {b}" for n, (_, b) in news.items())
    changelog = tree / CHANGELOG
    old = changelog.read_text() if changelog.exists() else "# Version updates\n"
    title, _, rest = old.partition("\n")
    changelog.write_text(f"{title}\n\n## {datetime.date.today()}: {names}\n\n{summary(news)}\n\n"
                         f"Regression suite: PASS in the diagnostic container.\n{rest}")
    sh(["git", "add", DOCKERFILE, BASELINES, CHANGELOG], cwd=tree, log=log)
    diff = sh(["git", "diff", "--cached", "-U0"], cwd=tree)[1]
    hit = PRIVATE.search("\n".join(l for l in diff.splitlines() if l.startswith("+")))
    if hit:
        raise CannotRun("the change contains something that looks private: not committed; see the diff by hand")
    sh(["git", "commit", "-m", f"Update to {names}: regression suite passes in the diagnostic container"],
       cwd=tree, log=log)
    if not push:
        branch = f"update/{datetime.datetime.now():%Y%m%d-%H%M%S}"
        sh(["git", "branch", branch], cwd=tree, log=log)
        return f"passed, not pushed: review branch {branch}"
    ignore_signals()   # from the push to the end of the cleanup, an interruption would misreport what happened
    # a plain push is refused if main moved meanwhile: then nothing is published and the next run starts over
    sh(["git", "push", REMOTE, "HEAD:main"], cwd=tree, timeout=120, log=log)
    return "updated and pushed " + sh(["git", "rev-parse", "HEAD"], cwd=tree)[1].strip()


def prune(state, keep=2):
    """Installers take tens of GB: keep the newest folders this script made."""
    made = sorted((d for d in state.glob("resolve-*-mrd*") if d.is_dir()), key=lambda d: d.stat().st_mtime)
    for d in made[:-keep]:
        shutil.rmtree(d, ignore_errors=True)


def run(push):
    state = preflight()
    lock = take_lock(state)
    stamp = f"{datetime.datetime.now():%Y-%m-%d_%H%M%S}"
    log, report, tree = state / f"run-{stamp}.log", state / f"report-{stamp}.md", state / "worktree"
    drop_ours(log)   # left over by a killed run, like the worktree (which git keeps locked if it died half-way)
    sh(["git", "worktree", "remove", "--force", "--force", tree], check=False)
    shutil.rmtree(tree, ignore_errors=True)
    sh(["git", "worktree", "prune"], check=False)
    sh(["git", "fetch", REMOTE, "main"], timeout=120, log=log)
    # this script runs from the checkout, the scripts it calls from main: an old checkout must not mix them
    if sh(["git", "diff", "--quiet", f"{REMOTE}/main", "--", *CODE], check=False)[0] != 0:
        raise CannotRun(f"this checkout's update code differs from {REMOTE}/main: update the checkout first")
    sh(["git", "worktree", "add", "--detach", tree, f"{REMOTE}/main"], log=log)
    try:
        current, pinned_commit = pins(tree)
        found, tags = latest()
        if tags.get(current["mcp"]) not in (None, pinned_commit):
            raise CannotRun(f"the upstream tag {current['mcp']} moved to another commit: a person has to look")
        news = newer(current, found)
        if not news:
            return 0, "nothing new"
        target = {**current, **{n: b for n, (_, b) in news.items()}}   # never a downgrade
        head = f"# Version update {stamp}\n\n{summary(news)}\n"
        notes = release_notes(news)

        def write(result):
            report.write_text(f"{head}\n**{result}**\n\nLog: {log}\n{notes}\n")

        write("Not finished.")
        print(f"report: {report}", flush=True)
        try:
            if "mcp" in news:
                path = tree / DOCKERFILE
                path.write_text(set_mcp_pin(path.read_text(), target["mcp"], tags[target["mcp"]]))
            if not build_and_test(tree, state, target, log):
                write("FAIL: the new versions failed the tests. Nothing changed.")
                return 1, f"tests failed, report {report}"
            result = commit_and_push(tree, news, push, log)
            if push:   # only now does the tested image take the usual names
                for tag in ("latest", re.sub(r"^(\d+\.\d+)\.0$", r"\1", target["resolve"])):   # build.sh's name
                    sh(["docker", "tag", f"{IMAGE}:{CANDIDATE}", f"{IMAGE}:{tag}"], log=log, check=False)
            write("PASS: " + result)
            return 0, result
        except BaseException as exc:
            write(f"Could not run: {exc!r}")
            raise
    finally:
        ignore_signals()
        drop_ours()
        sh(["git", "worktree", "remove", "--force", tree], check=False)
        sh(["docker", "image", "rm", f"{IMAGE}:{CANDIDATE}"], check=False)
        prune(state)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "preflight", "run"])
    ap.add_argument("--no-push", action="store_true", help="run: keep the result on a local branch")
    args = ap.parse_args()
    def interrupted(number, _frame):
        ignore_signals()   # a second signal must not cut the cleanup short
        raise KeyboardInterrupt(signal.Signals(number).name)

    for sig in SIGNALS:
        signal.signal(sig, interrupted)
    try:
        if args.command == "check":
            (current, _), (found, _) = published_pins(), latest()
            news = newer(current, found)
            print(json.dumps({"pinned": current, "newest": found, "newer": sorted(news)}, indent=1))
            return 10 if news else 0
        if args.command == "preflight":
            preflight()
            print("ready")
            return 0
        code, result = run(push=not args.no_push)
    except KeyboardInterrupt as exc:
        code, result = 2, f"could not run: interrupted by {exc}"
    except Exception as exc:   # anything unexpected is "could not run", never "the tests failed"
        code, result = 2, f"could not run: {exc}"
    print("RESULT: " + " ".join(result.split()))   # one line: it is what the runner reports
    return code


if __name__ == "__main__":
    sys.exit(main())
