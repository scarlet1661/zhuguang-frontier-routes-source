"""Promote the approved R7 helm onto the actual installed K-01 production baseline."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

import stage_client as helm

LAB = helm.LAB
sys.path.insert(0, str(LAB / "Tools"))
sys.path.insert(0, str(LAB / "Tools/Workflow"))
from Workflow.builds import digest, load, write

PRIOR = helm.EVIDENCE / "TitleDeparture1002/normal"
OUT = helm.EVIDENCE / "K01HelmDesktop"
NORMAL = OUT / "normal"
STAGE = LAB / "Builds/Wayfarer-Playable-1008/Windows"
NATIVE = helm.OUT / "native-r7-finish"
R7 = helm.OUT / "craft-r7"
CONTENT = Path("WayfarerCandidate/Content")
EXE = Path("WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe")
VIEWS = {720: ("outer_hub", ["forward", "departed"]), 1080: ("haven", ["pilot-workspace-clean"])}


def staged_link(src, dest, expected):
    if digest(src) != expected:
        raise ValueError(f"Source diverged from receipt: {src}")
    if dest.exists():
        if not os.path.samefile(src, dest) and digest(dest) != expected:
            raise ValueError(f"Conflicting candidate at {dest}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.link(src, dest)


def helm_files():
    files = {}
    for name, item in load(NATIVE / "cooked.json")["patch"].items():
        files[CONTENT / "Paks" / name] = (NATIVE / "cooked_patch" / name, item["sha256"])
    helm.NATIVE = NATIVE
    for name in ["flightdeck.json", "Deep-Space-LICENSE.txt"]:
        rel = CONTENT / "Vessels/K01" / name
        src = R7 / "playable/Windows" / rel
        if name == "flightdeck.json" and load(src) != helm.make_plan():
            raise ValueError("R7 runtime manifest no longer matches the accepted geometry")
        if name.endswith(".txt") and digest(src) != digest(helm.EVIDENCE / "K01HelmClayOptions/halcyon-source/LICENSE.txt"):
            raise ValueError("Source art licence mismatch")
        files[rel] = (src, digest(src))
    return files


def prepare():
    baseline = load(PRIOR / "installed.json")
    live = Path(baseline["target"])
    for name, expected in baseline["hashes"].items():
        rel = Path(name)
        if rel not in (EXE, EXE.with_suffix(".pdb")):
            staged_link(live / rel, STAGE / rel, expected)
    for rel, (src, expected) in helm_files().items():
        staged_link(src, STAGE / rel, expected)
    print("Baseline and R7 content staged", flush=True)


def stage():
    from Workflow.helm1008 import freeze_plan
    base = load(PRIOR / "static.json")
    built_path = OUT / "production/build.json"
    built = load(built_path)
    if not built["hostRestored"]:
        raise ValueError("Production source restore incomplete")
    files = dict(base["hashes"])
    for rel, (_, expected) in helm_files().items():
        files[rel.as_posix()] = expected
    for rel in [EXE, EXE.with_suffix(".pdb")]:
        src = built_path.parent / rel.name
        expected = digest(src)
        if rel == EXE and expected != built["sha256"]:
            raise ValueError("Production executable changed")
        staged_link(src, STAGE / rel, expected)
        files[rel.as_posix()] = expected
    missing = [name for name in files if not (STAGE / name).is_file()]
    if missing:
        raise ValueError(f"Candidate incomplete: {missing[:3]}")
    captures = [dict(height=h, state=view) for h, (_, views) in VIEWS.items() for view in views]
    lock = freeze_plan(LAB, captures)
    write(NORMAL / "static.json", dict(base, version=1008, root=str(STAGE),
          launcher=str(STAGE / "逐光.exe"), exe=str(STAGE / EXE), hashes=files, sourceHashes=built["sourceHashes"]))
    write(NORMAL / "plan.json", dict(version=1008, testOnly=False, hostRestored=True,
          normalExecutableSHA=built["sha256"], acceptancePlanSHA256=lock["planSHA256"], buildSHA256=digest(built_path)))


def capture(root, report, height):
    port, views = VIEWS[height]
    exe = root / EXE
    helm.CLIENT, helm.NATIVE, helm.REPORT = root, NATIVE, report
    helm.observe(exe, height, helm.angles(views), port)
    folder = (report if port == "outer_hub" else report / port) / str(height)
    run = load(folder / "phase-108.json")
    install = load(folder / "installation.json")
    metrics = run["presentationMetrics"]
    if not (run["actualPackagedClient"] and run["passed"] and all(c["pass"] for c in run["checks"])
            and not (run["personalSaveAccessed"] or run["osInput"] or run["nativeWindow"])
            and metrics["modules"] == 41 and not metrics["missing"]
            and install["client"] == digest(exe) and install["package"] == NATIVE.name):
        raise ValueError("Incomplete production cockpit evidence")
    if port == "haven" and not any(light["id"] == "light_part_01239" and light["intensity"] == 0
                                   for light in metrics["localLights"]):
        raise ValueError("Retired ceiling light still contributing")
    states = {sample["view"]: sample for sample in metrics["samples"]}
    departed = False
    if "departed" in views:
        departed = (states["forward"]["dock"] == port and not states["forward"]["cruise"]
                    and states["departed"]["seated"] and states["departed"]["cruise"] and not states["departed"]["dock"])
        if not departed:
            raise ValueError("Original flying seat did not transition to departure")
    return dict(passed=True, pid=None, testOnly=False, normalEntry=True, departed=departed, sha256=install["client"],
                resolution=[height*16//9, height], output=str(folder), actualPackagedClient=True,
                personalSaveAccessed=False, osInput=False, nativeWindows=0, helmActive=True,
                screenshots={view: view+".png" for view in views}, receipt=str(folder / "phase-108.json"))


def workflow(script, *args):
    subprocess.run([sys.executable, str(LAB / "Tools/Workflow" / script), *map(str, args)],
                   cwd=LAB, check=True, creationflags=subprocess.CREATE_NO_WINDOW)


def desktop_target():
    from versions import shortcuts
    target = Path(shortcuts().get("target", ""))
    live = Path(load(PRIOR / "installed.json")["target"])
    if target != live / EXE:
        raise ValueError(f"Desktop target mismatch: {target}")
    for link in load(PRIOR.parent / "desktop-installation.json")["links"]:
        if digest(Path(link["path"])) != link["sha256"]:
            raise ValueError(f"Desktop shortcut changed: {link['path']}")
    return live


def install(judgement):
    from Workflow.helm1008 import finish_receipts
    if not judgement:
        raise ValueError("Visual inspection required")
    desktop_target()
    finish_receipts(LAB, judgement)
    if not (NORMAL / "installed.json").exists():
        workflow("planned_release.py", "install", "--version", "1008", "--evidence", NORMAL,
                 "--previous-receipt", PRIOR / "installed.json")


def confirm():
    live = desktop_target()
    result = load(NORMAL / "installed.json")
    prior = load(PRIOR / "installed.json")
    if not result["installed"] or result["personalSaveAccessed"] or live != Path(result["target"]):
        raise ValueError("Installed desktop program was not verified")
    report = capture(live, OUT / "desktop-smoke", 1080)
    if report["sha256"] != result["hashes"][EXE.as_posix()]:
        raise ValueError("Desktop smoke did not use the installed executable")
    rollback = Path(result["rollback"])
    if any(digest(rollback / name) != expected for name, expected in prior["hashes"].items()):
        raise ValueError("Previous release backup differs from recorded production baseline")
    write(OUT / "desktop-smoke/client1080.json", report)
    desktop = load(PRIOR.parent / "desktop-installation.json")
    desktop.update(task="MAIN1008", version=1008, previousVersion=1002,
                   executableSha256=report["sha256"], rollback=str(rollback),
                   programReceipt=str(NORMAL / "installed.json"), freshDesktopCapture=True,
                   ordinaryClientSmoke=str(OUT / "desktop-smoke/client1080.json"),
                   visualReview=str(NORMAL / "visual-review.json"))
    write(OUT / "desktop-installation.json", desktop)
    workflow("versions.py", "--check")


def sync_editor():
    old_native = helm.OUT / "native-r6"
    source_dir = Path("host/Content/K01HelmNative")
    editor = LAB / "Content/K01HelmNative"
    installed = load(OUT / "desktop-smoke/client1080.json")
    if not installed["passed"] or installed["sha256"] != digest(desktop_target() / EXE):
        raise ValueError("Desktop smoke has not confirmed the installed build")
    for origin in (NATIVE / source_dir).rglob("*"):
        if not origin.is_file():
            continue
        rel = origin.relative_to(NATIVE / source_dir)
        dest = editor / rel
        previous = old_native / source_dir / rel
        if dest.exists() and digest(dest) != digest(origin):
            if not previous.is_file() or digest(dest) != digest(previous):
                raise ValueError(f"Local editor change: {dest}")
    document = LAB / "Content/Vessels/K01/flightdeck.json"
    helm.NATIVE = old_native
    old_plan = helm.make_plan()
    helm.NATIVE = NATIVE
    if load(document) not in (old_plan, helm.make_plan()):
        raise ValueError("Editor manifest contains local changes")
    helm.sync_editor_data(R7 / "shipping/720/installation.json")
    if digest(document) != digest(desktop_target() / CONTENT / "Vessels/K01/flightdeck.json"):
        raise ValueError("Editor assembly differs from the desktop release")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "stage", "capture", "install", "confirm", "sync-editor"))
    parser.add_argument("--judgement")
    options = parser.parse_args()
    if options.action == "capture":
        for height in VIEWS:
            write(NORMAL / f"client{height}.json", capture(STAGE, NORMAL / "shipping", height))
    elif options.action == "install":
        install(options.judgement)
    elif options.action == "confirm":
        confirm()
    elif options.action == "stage":
        stage()
    elif options.action == "sync-editor":
        sync_editor()
    else:
        prepare()
