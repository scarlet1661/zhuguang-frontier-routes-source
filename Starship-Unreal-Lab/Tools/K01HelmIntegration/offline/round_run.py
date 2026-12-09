"""Run one cockpit detail round end to end and time every stage.

    round_run.py r29b --base R25/K01-R25.blend --views sill-port sill-starboard door-low under-shelf rear wall

Order: build + self-check (one Blender launch) -> native import, cook and both client captures in
one acceptance session (`all`, so no artist render can slip in between steps) -> client sheet ->
offline comparison renders -> offline sheet. Client acceptance does not wait for offline renders.
Stage times go to Automation/Evidence/K01HelmOffline/<ROUND>/round-timing.json.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
OFFLINE = LAB / "Automation/Evidence/K01HelmOffline"


def run(label, command, timings, retry_on=None, tries=1):
    started = time.monotonic()
    for attempt in range(tries):
        result = subprocess.run(command, cwd=LAB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        text = result.stdout.decode("utf8", "replace")
        if result.returncode == 0:
            break
        if not retry_on or retry_on not in text or attempt + 1 == tries:
            print(text[-3000:])
            raise SystemExit(f"{label} failed")
        time.sleep(20)
    timings.append(dict(stage=label, seconds=round(time.monotonic() - started, 1), attempts=attempt + 1))
    print(f"{label:22s} {timings[-1]['seconds']:7.1f} s", flush=True)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round", help="lower-case round tag, e.g. r29b")
    parser.add_argument("--base", required=True, help="base .blend relative to K01HelmOffline")
    parser.add_argument("--views", nargs="+", required=True, help="offline comparison cameras")
    parser.add_argument("--resume-native-from", choices=["prepare", "import_meshes", "reopen", "cook", "shipping"],
                        help="skip the build and continue an interrupted native round at this step")
    args = parser.parse_args()
    tag = args.round
    folder = OFFLINE / ("R" + tag[1:])
    blender = [sys.executable, "-X", "utf8", str(LAB / "Tools/blender_budget.py"), "--background"]
    tail = ["--python-exit-code", "1", "--python"]
    timings = []
    began = time.monotonic()
    native = [sys.executable, "-X", "utf8", str(HERE / f"{tag}_native.py")]
    steps = ["prepare", "import_meshes", "reopen", "cook", "shipping"]
    logs = LAB / f"Automation/Evidence/K01HelmIntegration/native-{tag}/logs"

    def engine_probe_stop(since_wall):
        """Step stopped by the safety monitor on the engine's own short-lived `zen.exe service status`.

        Every cook launches that probe; the 0.35 s monitor sample only sometimes meets it. The monitor
        is left as strict as it was: the stopped step is run again and must pass with nothing seen.
        """
        # Only stop records written by the attempt that just failed; an older one must not excuse a real failure.
        stops = sorted((p for p in (logs.glob("*-stop.json") if logs.is_dir() else ())
                        if p.stat().st_mtime >= since_wall - 0.5), key=lambda p: p.stat().st_mtime)
        if not stops:
            return None
        record = json.loads(stops[-1].read_bytes())
        # Only the engine's own status probe: named zen.exe, ordinary token, no window, not listening.
        if (record.get("process") != "zen.exe" or not record.get("normalToken") or record.get("windows")
                or any(e.get("state") == 2 for e in record.get("endpoints", []))):
            return None
        step = stops[-1].name.rsplit("-", 2)[0]
        done = logs / (stops[-1].name.replace("-stop.json", "-safety.json"))
        return None if done.exists() or step not in steps else step

    if args.resume_native_from:
        pending = steps[steps.index(args.resume_native_from):]
    else:
        run("build + self-check", [*blender, str(OFFLINE / args.base), *tail, str(HERE / f"{tag}_cabin.py")],
            timings)
        pending = ["all"]
    probes = waits = 0
    while pending:
        step = pending[0]
        started = time.monotonic()
        started_wall = time.time()
        result = subprocess.run([*native, step], cwd=LAB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        spent = round(time.monotonic() - started, 1)
        timings.append(dict(stage="native " + step, seconds=spent, exit=result.returncode))
        print(f"{'native ' + step:22s} {spent:7.1f} s  exit {result.returncode}", flush=True)
        if result.returncode == 0:
            pending = pending[1:]
            continue
        text = result.stdout.decode("utf8", "replace")
        stopped = engine_probe_stop(started_wall)
        if "deferred by CPU-work lane" in text and waits < 20:
            waits += 1
            time.sleep(min(60, 15 * waits))
        elif stopped and probes < 3:
            probes += 1
            pending = steps[steps.index(stopped):]
        else:
            print(text[-3000:])
            raise SystemExit("native round failed")
    run("client sheet", [sys.executable, "-X", "utf8", str(HERE / f"{tag}_compare.py"), "client"], timings)
    accepted = round(time.monotonic() - began, 1)
    source = next(folder.glob("K01-*.blend"))
    run("offline renders", [*blender, str(source), *tail, str(HERE / f"{tag}_cabin.py"), "--", *args.views],
        timings)
    run("offline sheet", [sys.executable, "-X", "utf8", str(HERE / f"{tag}_compare.py"), "offline"], timings)
    total = round(time.monotonic() - began, 1)
    record = dict(round=tag, stages=timings, secondsToClientAcceptance=accepted, secondsTotal=total,
                  offlineViews=args.views, engineProbeRetries=probes, resumedFrom=args.resume_native_from)
    (folder / "round-timing.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
