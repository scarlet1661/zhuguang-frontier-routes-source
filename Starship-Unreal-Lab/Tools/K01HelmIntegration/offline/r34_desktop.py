"""Stage the R34 cockpit round as desktop release MAIN1025, photograph the staged program and close its acceptance.

  stage    build Builds/Wayfarer-Playable-1025/Windows from the installed R22 program plus the four R34 files,
           write normal-r34/static.json and freeze the release plan
  photos   photograph the staged program in a private copy with an isolated synthetic save (background, no window)
  finish   bind the photographs, the main developer judgement and the Max review into the acceptance receipts

Installing is a separate, explicit step:
  Tools/Workflow/planned_release.py install --version 1025 --evidence <normal-r34> --previous-receipt <normal-r22/installed.json>
"""
import argparse
import ctypes
import os
from pathlib import Path
import shutil
import sys

import r34_native as native_round

LAB = native_round.LAB
sys.path.insert(0, str(LAB / "Tools/Workflow"))
import cockpit1025 as policy
from Workflow.builds import digest, load, write
from Workflow.resource_budget import acceptance_session, reserve

NORMAL = LAB / policy.NORMAL
STAGE = LAB / policy.STAGE
PHOTOS = LAB / policy.PHOTOS
check = native_round.check


def stage():
    selections = policy.replacements(LAB)
    baseline = load(LAB / policy.BASE / "static.json")
    installed = load(LAB / policy.BASE / "installed.json")
    source, live = Path(baseline["root"]), Path(installed["target"])
    check(not STAGE.exists() or (NORMAL / "static.json").is_file(), "Unknown existing stage")
    hashes = {}
    for key, expected in baseline["hashes"].items():
        rel = Path(key)
        check(not rel.is_absolute() and not {"..", "saved", "playerdata", "userdata", "verification"}
              .intersection(s.lower() for s in rel.parts), key)
        origin, sha = selections.get(key, (source / key, expected))
        copy = key in selections  # release files never share an inode with the evidence folder
        if digest(origin) != sha:
            # Known: the staged 1012 folder holds a later lane_berths.py; the installed program has the released one.
            check(key == "server/lane_berths.py" and key not in selections, origin)
            origin, copy = live / key, True
            check(digest(origin) == sha == installed["hashes"][key], origin)
        dest = STAGE / key
        if dest.exists():
            check(digest(dest) == sha, ("Conflicting staged file", key))
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin, dest) if copy else os.link(origin, dest)
        hashes[key] = sha
    static = dict(baseline, version=policy.VERSION, root=str(STAGE), exe=str(STAGE / policy.EXE),
                  launcher=str(STAGE / "逐光.exe"), hashes=hashes)
    target = NORMAL / "static.json"
    check(not target.exists() or load(target) == static, "Staged program receipt changed")
    write(target, static)
    plan, lock = policy.freeze(LAB)
    print(dict(staged=len(hashes), replaced=sorted(selections), checks=plan["requiredChecks"],
               budget=plan["captureBudget"], planSHA256=lock["planSHA256"]), flush=True)


def photos():
    import r8_capture as camera
    static = load(NORMAL / "static.json")
    policy.verify_program(LAB, static, load(NORMAL / "plan.json"))
    camera.OUT = native_round.OUT  # private client copies live beside the round, never in the release folder
    table = {n for names in policy.VIEWS.values() for n in names} - {"pilot-workspace-clean"}
    native_round.room_cameras(camera, sorted(table))
    for height, names in policy.VIEWS.items():
        shot = camera.photograph(static, native_round.OUT, "haven", height, list(names), PHOTOS)
        folder = PHOTOS / "haven" / str(height)
        check({p.name for p in folder.glob("*.png")} == {n + ".png" for n in names}, "Unplanned photograph")
        write(folder / "staged-program.json", dict(root=str(STAGE), rawSHA256=shot["rawSHA256"],
                                                    staticSHA256=digest(NORMAL / "static.json")))
    check(all(digest(STAGE / k) == h for k, h in static["hashes"].items()), "Staged program changed while photographing")
    native_round.postflight()  # the desktop R22 selection is still untouched


def finish(judgement):
    review = dict(
        status="reviewed", maxReviewed=True,
        scheme="mutual: Max authored the R32 to R34 parts and finishes, the main developer reviewed them on client "
               "photographs; the main developer authored the footwell deck mask, Max reviewed it",
        maxReviewOfMainDeveloperWork=dict(ticket="ZG-ART-K01-R32I-FOOTWELL-DECK-SLAB-FINAL",
                                          receipt=str(LAB / policy.MASK_REVIEW), sha256=digest(LAB / policy.MASK_REVIEW)),
        maxClientReviews=["ZG-ART-K01-R30-CLIENT", "ZG-ART-K01-R31-CLIENT", "ZG-ART-K01-R32-CLIENT"],
        mainDeveloperReviewOfMaxWork="Docs/开发交接/当前.md MAIN1024, MAIN1025")
    policy.finish(LAB, judgement, review)
    print(load(NORMAL / "acceptance-verified.json"), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("stage", "photos", "finish"))
    parser.add_argument("--judgement", default="")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    guard = native_round.guard
    check(guard.normal_token(guard.kernel.GetCurrentProcess()) and not native_round.STOP.exists(), "Stop or elevated token")
    if args.step == "stage":
        stage()
    elif args.step == "finish":
        finish(args.judgement)
    elif args.worker:
        photos()
    else:
        logs = NORMAL / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        native_round.__file__ = str(Path(__file__).resolve())  # the monitored worker re-enters this script
        with acceptance_session(), reserve("cook", timeout=60):
            native_round.monitored("photos", logs)


if __name__ == "__main__":
    main()
