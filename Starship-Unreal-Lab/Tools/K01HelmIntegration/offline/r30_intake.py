"""Freeze the author's R30 candidate beside the other editable rounds and write the pipeline manifests.

The author package (Starship-Interior/artifacts/.../candidate-r30-windscreen-deck) is read only. The
scene, its change list and its self-check are copied byte for byte into
Automation/Evidence/K01HelmOffline/R30; assembly-A.json and cameras.json are derived here and say so.
R30 was built on R29 (bb26be4a...), so the native base is native-r29, not the later native-r29b.
"""
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from Workflow.builds import digest, load, write

PACKAGE = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-cockpit-detail-v1/candidate-r30-windscreen-deck"
OFFLINE = LAB / "Automation/Evidence/K01HelmOffline"
OUT = OFFLINE / "R30"
BASE = OFFLINE / "R29/K01-R29.blend"
SOURCE_SHA = "e264cb449ce5100a1a60b0442cd7adb32a9b3c637d1fef1c24318bf9bd4b53d7"
BASE_SHA = "bb26be4ae453a96b43e7a94ab25b7ff2af305d790cb8ce6f6c7d4f764617f967"
COPIES = ("K01-R30.blend", "changes-r30.json", "check.json")


def main():
    if digest(BASE) != BASE_SHA or digest(PACKAGE / "K01-R30.blend") != SOURCE_SHA:
        raise ValueError("Frozen R30 scene or its R29 base differs")
    sums = {}
    for line in (PACKAGE / "SHA256SUMS.txt").read_text(encoding="utf8").split("\n"):
        if line.strip():
            value, name = line.split(None, 1)
            sums[name.strip().lstrip("*").replace("\\", "/")] = value.lower()
    for name, value in sums.items():
        if digest(PACKAGE / name) != value:
            raise ValueError(("Author package file differs from its list", name))
    changes, check = load(PACKAGE / "changes-r30.json"), load(PACKAGE / "check.json")
    added = [row["object"] for row in changes["changes"]]
    if (changes["sha256"] != SOURCE_SHA or changes["baseSourceSHA256"] != BASE_SHA or changes["slots"]
            or {row["action"] for row in changes["changes"]} != {"add"}
            or check["modelSHA256"] != SOURCE_SHA or check["baseSHA256"] != BASE_SHA or check["newParts"] != added):
        raise ValueError("Author change list or self-check is not for this add-only R30 scene")
    OUT.mkdir(exist_ok=True)
    for name in COPIES:
        target = OUT / name
        if target.exists():
            if digest(target) != digest(PACKAGE / name):
                raise ValueError(("A different frozen copy already exists", name))
        else:
            shutil.copy2(PACKAGE / name, target)
    source = OUT / "K01-R30.blend"
    write(OUT / "assembly-A.json", dict(
        source=str(source), sha256=SOURCE_SHA, baseSource=str(BASE), baseSourceSHA256=BASE_SHA,
        changes=changes["changes"], variant="A", defaultVariant="A", requiresSelectionBeforeExport=False,
        derivedBy="r30_intake.py from the author's changes-r30.json; the author package has no A/B choice"))
    # Client cameras: every R29 client view plus the author's R30 views, in scene centimetres.
    old = load(OFFLINE / "R29/renders/frames.json")["frames"]
    new = load(PACKAGE / "renders/r30-after/frames.json")
    if new["sourceSHA256"] != SOURCE_SHA:
        raise ValueError("Author camera table belongs to another source")
    frames = {}
    for name, row in {**old, **new["frames"]}.items():
        key = dict(eye=row["eye"], aim=row["aim"], fov=row["fov"])
        if name in old and name in new["frames"] and key != {k: old[name][k] for k in key}:
            raise ValueError(("R29 and R30 disagree on a shared camera", name))
        frames[name] = key
    write(OUT / "cameras.json", dict(sourceSHA256=SOURCE_SHA, frames=frames))
    write(OUT / "intake.json", dict(
        ticket="ZG-K01-R30-WINDSCREEN-DECK-DETAIL.1", package=str(PACKAGE),
        packageListSHA256=digest(PACKAGE / "SHA256SUMS.txt"), packageFiles=len(sums),
        copied={name: digest(OUT / name) for name in COPIES},
        authorScripts={name: sums["source/" + name] for name in ("r30_detail.py", "r30_cabin.py", "r30_check.py")},
        baseSource=str(BASE), baseSourceSHA256=BASE_SHA, nativeBase="native-r29",
        notIncluded="R29b (335531a4...) revises the R29 extinguisher pin, first-aid tray and axe; R30 was built "
                    "on R29 and does not contain those revisions",
        cameras=sorted(frames), intakeScriptSHA256=digest(Path(__file__).resolve())))
    print("R30 frozen", SOURCE_SHA, len(added), "parts,", len(frames), "cameras")


if __name__ == "__main__":
    main()
