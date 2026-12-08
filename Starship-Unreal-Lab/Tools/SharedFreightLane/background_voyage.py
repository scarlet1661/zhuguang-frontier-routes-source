"""Record a whole two-cockpit voyage using the shipped Local-Two-Pilots.cmd and disposable profiles."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import time
import uuid
import zipfile

from build import LAB, OUT, runtime
from voyage import read


def record():
    recording = uuid.uuid4()
    folder = OUT / "voyages" / recording.hex[:12]
    folder.mkdir()
    print(folder, flush=True)
    runtime.prepare()
    with runtime.background_scope(folder, task="Background autopilot cockpit encounter"), runtime.acceptance_session(), runtime.reserve("texture"), ExitStack() as stack:
        root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="Two Pilots Voyage ", dir=LAB / "Builds")))
        with zipfile.ZipFile(OUT / "LAN/Wayfarer-Freight-LAN.zip") as kit:
            kit.extractall(root)
        binary = root / "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
        executable = runtime.digest(binary)
        assert executable == runtime.load(OUT / "isolated.json")["sha256"]
        base = root / "WayfarerCandidate/Automation/Verification"
        pilots = {label: base / ("save_package_" + uuid.uuid5(recording, pilot).hex)
                  for pilot, label in (("Pilot-A", "supply"), ("Pilot-B", "ore"))}
        (folder / "observation-path.txt").write_text(str(base), encoding="utf-8")
        log = stack.enter_context((folder / "launcher.log").open("wb"))
        proc = subprocess.Popen(["cmd.exe", "/d", "/c", "Local-Two-Pilots.cmd", "--record-voyage", recording.hex],
                                cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)

        def wait(condition):
            changed = time.monotonic()
            deadline = changed + 900
            previous = None
            while not condition():
                if (LAB / "Automation/stop-shipping-acceptance").exists():
                    raise RuntimeError("acceptance stopped")
                progress = []
                for role, state in pilots.items():
                    receipt = read(state / "phase-69.json")
                    if receipt and not receipt["passed"]:
                        raise RuntimeError((role, receipt["presentationMetrics"]))
                    progress.append(read(state / "progress.json"))
                if progress != previous:
                    previous, changed = progress, time.monotonic()
                if proc.poll() is not None or time.monotonic() - changed > 140 or time.monotonic() > deadline:
                    raise RuntimeError(("voyage stopped", proc.returncode, progress))
                time.sleep(.18)

        try:
            ore, supply = pilots["ore"], pilots["supply"]
            wait(lambda: read(ore / "loaded.json").get("leg") == 1)
            (ore / "depart").touch()
            wait(lambda: (ore / "holding.json").is_file() and (supply / "loaded.json").is_file())
            (supply / "depart").touch()
            wait(lambda: (supply / "background-arrival.json").is_file())
            (ore / "resume-route").touch()
            wait(lambda: all(read(state / "phase-69.json").get("passed") for state in pilots.values()))
            if proc.wait(timeout=40):
                raise RuntimeError("two-pilot launcher failed")
            metrics = {role: read(state / "phase-69.json")["presentationMetrics"] for role, state in pilots.items()}
            moved = read(supply / "background-progress.json")
            arrival = read(supply / "background-arrival.json")
            assert moved["metres"] > 10 and arrival["dock"] == "mine_surface" and not arrival["paused"]
            assert arrival["seated"] and all(m["frames"] > 0 and m["receipt"]["net"] > 0 for m in metrics.values())
            database = root / "LocalPilots" / ("replay-" + recording.hex) / "lane.sqlite"
            with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
                rows = [json.loads(r[0]) for r in db.execute("select pose from pilots")]
            db.close()
            assert len(rows) == 2 and all(rows)
            runtime.write(folder / "receipt.json", dict(executable=executable, launcher="Local-Two-Pilots.cmd",
                physicalComputers=1, clients=2, focusEvent="Slate application activation and lifecycle deactivation (offscreen)",
                databasePilots=len(rows), backgroundMovement=moved, backgroundArrival=arrival, voyages=metrics))
        finally:
            if proc.poll() is None:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], creationflags=subprocess.CREATE_NO_WINDOW,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                proc.wait(timeout=20)
            for role, state in pilots.items():
                evidence = folder / role
                evidence.mkdir()
                if state.is_dir():
                    for src in state.iterdir():
                        if src.suffix in (".json", ".jsonl", ".png") and "campaign" not in src.name:
                            shutil.copy2(src, evidence / src.name)
    return folder


if __name__ == "__main__":
    record()
