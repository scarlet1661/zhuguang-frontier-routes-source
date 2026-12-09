"""Coarse wall-clock comparison of cooked cockpit rounds in the released Shipping client, no rebuild.

    perf_ab.py native-r25 native-r30 --rounds 5        alternating A-B-A-B..., 1080p

The released client has no frame timer. Its phase-108 cockpit observer holds each camera for 60
rendered frames and then writes one screenshot, so the time between two consecutive screenshots of
one launch is about 60 frames plus one screenshot write. This script launches the same EXE with the
frame cap removed and no fixed time step, mounts one round at a time exactly as the acceptance step
does, and records those intervals from the screenshot modification times.

What this is: a same-machine, same-EXE relative number per camera. What it is not: frame time,
GPU time or draw calls. The screenshot write is inside every interval, the observer drives the
simulation itself, rendering is off screen, and no player input or movement is involved.
Screenshots are deleted after their times are read. Nothing is written into any native-rNN folder.
"""
import argparse
import importlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(LAB / "Tools")]
import stage_client as helm
from Workflow.builds import digest, load, write
from Workflow.resource_budget import acceptance_session, reserve, sample
from World277.owned import Owned

guard = importlib.import_module("Verify-ShippingRuntime")
EVIDENCE = LAB / "Automation/Evidence/K01HelmIntegration"
NORMAL = LAB / "Automation/Evidence/IntegratedDeparture/normal-r22"
OUT = EVIDENCE / "perf-wallclock"
STOP = LAB / "Automation/stop-shipping-acceptance"
CONFIG = "WayfarerCandidate/Content/Vessels/K01/flightdeck.json"
PAKS = "WayfarerCandidate/Content/Paks/"
EXE = "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
# Scene centimetres (+Y to port), as in the rounds' camera tables; mirrored to UE below.
STANDING = {"pilot": ([725, 0, 187], [872, 0, 118], 96), "whole": ([493, 77, 171], [784, -15, 144], 94),
            "windscreen": ([669, 15, 175], [828, 82, 218], 85), "rear": ([644, 0, 174], [444, 50, 144], 94),
            "deck-aft": ([640, 40, 168], [530, 130, 2], 78), "sill-port": ([728, 6, 181], [748, 205, 112], 74)}
PASSES = 3
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201}


def check(value, message):
    if not value:
        raise ValueError(message)


def views():
    seated = helm.angles(["pilot-workspace-clean"])[0]
    one = [dict(seated, name="seat")]
    for name, (eye, aim, fov) in STANDING.items():
        eye, aim = ([x, -y, z] for x, y, z in (eye, aim))
        one.append(dict(name=name, eye=eye, target=aim, fov=fov, standing=True, clean=True))
    shots = [dict(one[1], name="warm-up")]  # absorbs loading; its interval is not reported
    for index in range(PASSES):
        shots += [dict(v, name=f"{v['name']}.{index}") for v in one]
    return shots


def desktop_five():
    installed = load(NORMAL / "installed.json")
    cooked = load(EVIDENCE / "native-r25/cooked.json")
    keys = [EXE, CONFIG, *(PAKS + n for n in cooked["patch"])]
    return {k: digest(Path(installed["target"]) / k) for k in keys}, {k: installed["hashes"][k] for k in keys}


def launch(native, height, log, probe=None, samples=0, cvars=(), lamp_floor=0, keep=None):
    """One monitored launch of the released EXE with this round mounted; returns seconds per camera hold."""
    base = load(NORMAL / "static.json")
    source = Path(base["root"])
    cooked = load(native / "cooked.json")
    check(load(native / "isolated-shipping.json")["passed"]
          and load(native / "isolated-shipping.json")["geometry"] == cooked["glbSHA256"], "Round was not accepted")
    delta = {CONFIG: (native / "shipping-flightdeck.json", None)}
    for name, record in cooked["patch"].items():
        delta[PAKS + name] = (native / "cooked_patch" / name, record["sha256"])
    if probe:
        delta[EXE] = (Path(probe["exe"]), probe["sha256"])
    with tempfile.TemporaryDirectory(prefix="client-", dir=OUT) as temporary:
        root = Path(temporary)
        if lamp_floor:  # diagnostic: the cockpit's own small rect lights removed from the mounted plan
            plan = load(native / "shipping-flightdeck.json")
            plan["lamps"] = [lamp for lamp in plan["lamps"] if lamp["cd"] >= lamp_floor]
            write(root / "diagnostic-flightdeck.json", plan)
            delta[CONFIG] = (root / "diagnostic-flightdeck.json", None)
        for k, h in base["hashes"].items():
            rel = Path(k)
            check(not rel.is_absolute() and not {"..", "saved", "playerdata", "userdata", "automation"}
                  .intersection(s.lower() for s in rel.parts), k)
            if rel.suffix.lower() == ".pdb":
                continue
            src, expected = delta.get(k, (source / k, h))
            from_desktop = False
            if k not in delta and digest(src) != h:
                check(k == "server/lane_berths.py", src)
                installed = load(NORMAL / "installed.json")
                src = Path(installed["target"]) / k
                check(installed["hashes"][k] == digest(src) == h, src)
                from_desktop = True
            if expected and k in delta:
                check(digest(src) == expected, src)
            dst = root / k
            dst.parent.mkdir(parents=True, exist_ok=True)
            if from_desktop or k in delta:
                shutil.copyfile(src, dst)  # no shared inode with the desktop installation or a native round
            else:
                os.link(src, dst)
        key = uuid.uuid4().hex
        fixture = root / "WayfarerCandidate/Automation/Verification" / ("save_package_" + key)
        user = fixture / "UserData"
        config = user / "Saved/Config/Windows/Engine.ini"
        config.parent.mkdir(parents=True)
        config.write_text("[SystemSettings]\nt.MaxFPS=0\n" + "".join(c + "\n" for c in cvars), encoding="ascii")
        shutil.copy2(LAB / "Automation/Evidence/Access698/normal/shipping/720/haven/crew-seed.json",
                     fixture / "crew-seed.json")
        shots = views()
        write(fixture / "helm-views.json", {"views": shots})
        cmd = [str(root / EXE), "-WayfarerPackageAudit", f"-WayfarerAuditId={key}", "-WayfarerAuditPhase=108",
               "-K01HelmInspect", f"-UserDir={user}", "-RenderOffScreen", "-windowed", "-ForceRes",
               f"-ResX={height * 16 // 9}", f"-ResY={height}", "-unattended", "-nosplash", "-nosound", "-NoAudio",
               "-NoLoadingScreen", "-NoCrashDialog", "-NoEpicPortal", "-notraceserver"]
        if samples:
            cmd.append(f"-K01HelmPerfSamples={samples}")
        with log.open("ab") as stream:
            proc = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            owned = Owned(proc.pid)
            end = time.monotonic() + 420
            try:
                while proc.poll() is None or owned.active():
                    check(not STOP.exists() and time.monotonic() < end, "Stop requested or timeout")
                    snapshot = guard.processes()
                    owned.discover(guard._last_process_metadata)
                    for pid, (handle, _) in owned.active().items():
                        normal, windows, endpoints = guard.normal_token(handle), guard.windows(pid), guard.endpoints(pid)
                        check(normal and not windows and not endpoints,
                              dict(pid=pid, process=snapshot.get(pid), windows=windows, endpoints=endpoints))
                    time.sleep(.35)
            except BaseException:
                owned.stop()
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)
                raise
            finally:
                owned.close()
        raw = load(fixture / "phase-108.json")
        check(proc.returncode == 0 and raw["actualPackagedClient"] and raw["passed"]
              and all(c["pass"] for c in raw["checks"])
              and not any(raw[k] for k in ("osInput", "nativeWindow", "personalSaveAccessed"))
              and raw["presentationMetrics"]["modules"] == cooked["modules"]
              and not raw["presentationMetrics"]["missing"], "Incomplete ordinary client run")
        stamps = [(fixture / (s["name"] + ".png")).stat().st_mtime_ns for s in shots]
        if keep:  # first pass of every camera, for a same-camera visual comparison of two clients
            keep.mkdir(parents=True, exist_ok=True)
            for s in shots:
                if s["name"].endswith(".0"):
                    shutil.copyfile(fixture / (s["name"] + ".png"), keep / (s["name"][:-2] + ".png"))
        check(stamps == sorted(stamps), "Screenshots are out of order")
        holds = {}
        for shot, before, after in zip(shots[1:], stamps, stamps[1:]):
            holds.setdefault(shot["name"].rsplit(".", 1)[0], []).append((after - before) / 1e9)
        if samples:
            raw_samples = raw["presentationMetrics"]["samples"]
            check(len(raw_samples) == len(shots) and raw_samples[0]["view"] == "warm-up", "Unexpected sample layout")
            rows = {}
            for sample in raw_samples[1:]:
                check(sample["perf"]["sampleFrames"] >= samples - 2, sample)
                rows.setdefault(sample["view"].rsplit(".", 1)[0], []).append(sample["perf"])
            return holds, rows
        return holds, {}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--height", type=int, choices=(720, 1080), default=1080)
    parser.add_argument("--label", default="")
    parser.add_argument("--drop-lamps-below", type=float, default=0, help="Diagnostic only: omit cockpit lamps under this many candela")
    parser.add_argument("--cvar", action="append", default=[], help="Diagnostic only: extra name=value for the fixture Engine.ini")
    parser.add_argument("--client-b", default="", help="Folder under K01HelmIntegration with another measurement client for B; "
                        "A keeps perf-client, so a == b compares two clients on one round")
    parser.add_argument("--keep-shots", action="store_true", help="Keep round 0 first-pass screenshots of both sides")
    parser.add_argument("--samples", type=int, default=0,
                        help="Frames sampled inside the engine per camera hold; needs the measurement-only client")
    args = parser.parse_args()
    check(guard.normal_token(guard.kernel.GetCurrentProcess()) and not STOP.exists(), "Stop or elevated token")
    natives = [EVIDENCE / args.a, EVIDENCE / args.b]
    names = [args.a, args.b + ("@" + args.client_b if args.client_b else "")]
    check(names[0] != names[1] and (not args.client_b or args.samples), "Nothing to compare")
    before, expected = desktop_five()
    check(before == expected, "Desktop R22 selection differs before measuring")
    OUT.mkdir(exist_ok=True)
    tag = f"{args.a}-vs-{names[1].replace('@', '+')}-{args.height}"
    log = OUT / (tag + ".log")
    runs = []
    probe = None
    if args.samples:
        probes = []
        for folder in ("perf-client", args.client_b or "perf-client"):
            probe = load(EVIDENCE / folder / "build.json")
            probe["exe"] = str(EVIDENCE / folder / probe["binary"])
            check(digest(Path(probe["exe"])) == probe["sha256"] and probe["r22ReferenceExeSHA256"] == expected[EXE]
                  and "WayfarerRuntime/Private/HelmInstallAudit.inl" in probe["diffProof"].get(
                      "onlyChangedFiles", [probe["diffProof"]["onlyChangedFile"]]), "Measurement client")
            probes.append(probe)
        check(probes[0]["diffProof"]["perfInlSHA256"] == probes[1]["diffProof"]["perfInlSHA256"],
              "The two measurement clients use different observers")
        probe = probes[0]
    else:
        probes = [None, None]
    with acceptance_session(), reserve("cook", timeout=600):
        for index in range(args.rounds):
            for side in ((0, 1) if index % 2 == 0 else (1, 0)):  # A-B, B-A, ... against drift
                started = time.monotonic()
                native = natives[side]
                keep = OUT / (tag + ("-" + args.label if args.label else "") + "-shots") / names[side].replace("@", "+")
                holds, engine = launch(native, args.height, log, probes[side], args.samples, args.cvar, args.drop_lamps_below,
                                       keep if args.keep_shots and index == 0 else None)
                runs.append(dict(round=index, native=names[side], holdSeconds=holds, engine=engine, memoryAndCommit=sample(),
                                 launchSeconds=round(time.monotonic() - started, 1)))
                print(index, names[side], {k: round(statistics.median(v) / 60 * 1000, 2) for k, v in holds.items()},
                      flush=True)
    after, _ = desktop_five()
    check(after == before, "Desktop R22 selection changed while measuring")
    summary = {}
    for name in runs[0]["holdSeconds"]:
        row = {}
        for side in names:
            values = [v for r in runs if r["native"] == side for v in r["holdSeconds"][name]]
            per_run = [statistics.median(r["holdSeconds"][name]) for r in runs if r["native"] == side]
            row[side] = dict(samples=len(values), medianHoldMs=round(statistics.median(values) * 1000, 2),
                                    minHoldMs=round(min(values) * 1000, 2), maxHoldMs=round(max(values) * 1000, 2),
                                    perRunMedianHoldMs=[round(v * 1000, 2) for v in per_run],
                                    upperBoundFrameMs=round(statistics.median(values) / 60 * 1000, 3))
        a, b = (row[n]["medianHoldMs"] for n in names)
        row["deltaHoldMs"] = round(b - a, 2)
        row["deltaPercent"] = round((b - a) / a * 100, 2)
        paired = [y - x for x, y in zip(row[names[0]]["perRunMedianHoldMs"], row[names[1]]["perRunMedianHoldMs"])]
        row["pairedDeltaHoldMs"] = [round(v, 2) for v in paired]
        row["independentSamples"] = len(paired)
        summary[name] = row
    metrics = {}
    if args.samples:
        keys = ["wallFrameMsMedian", "wallFrameMsP95", "gpuMsMedian", "renderThreadMsMedian", "gameThreadMsMedian",
                "auditSimMsMedian", "drawCallsMedian", "primitivesMedian"]
        for name in runs[0]["engine"]:
            metrics[name] = {}
            for key in keys:
                per = {n: [statistics.median(p[key] for p in r["engine"][name]) for r in runs if r["native"] == n]
                       for n in names}
                paired = [b - a for a, b in zip(per[names[0]], per[names[1]])]
                mean = statistics.fmean(paired)
                half = (statistics.stdev(paired) / len(paired) ** .5 * T95.get(len(paired) - 1, 1.96)) if len(paired) > 1 else None
                metrics[name][key] = {**{k: round(statistics.median(v), 3) for k, v in per.items()},
                                      "pairedMeanDelta": round(mean, 3),
                                      "ci95": None if half is None else [round(mean - half, 3), round(mean + half, 3)],
                                      "rounds": len(paired)}
    write(OUT / (tag + ("-" + args.label if args.label else "") + ".json"), dict(
        method="Seconds between consecutive screenshots of the phase-108 cockpit observer: 60 held frames plus one "
               "screenshot write. t.MaxFPS=0, no fixed time step, RenderOffScreen. Not frame time, GPU time or draw calls.",
        releasedClient=expected[EXE], height=args.height, rounds=args.rounds, passesPerLaunch=PASSES,
        order="A-B on even rounds, B-A on odd rounds: " + " ".join(names),
        frameCap="t.MaxFPS=0 written to the fixture Engine.ini; whether another cap (60) still applied was not verified",
        geometry={s: load(n / "cooked.json")["glbSHA256"] for s, n in zip(names, natives)},
        compiledTriangles={s: load(n / "cooked.json")["compiledTriangles"] for s, n in zip(names, natives)},
        summary=summary, engineMetrics=metrics, engineSamplesPerHold=args.samples, diagnosticCvars=args.cvar, diagnosticLampFloorCd=args.drop_lamps_below,
        measurementClient=probe and dict(sha256=probe["sha256"], onlyChangedFile=probe["diffProof"]["onlyChangedFile"]),
        measurementClientB=args.client_b and dict(sha256=probes[1]["sha256"], onlyChangedFiles=probes[1]["diffProof"]["onlyChangedFiles"]),
        summary_note="holdSeconds include the sampled frames when engineSamplesPerHold > 0", runs=runs, desktopR22FiveUnchanged=True,
        personalSaveAccessed=False,  # the client's own report under an isolated -UserDir; not independently observed
        scriptSHA256=digest(Path(__file__).resolve())))
    print(json.dumps(metrics or summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
