"""Freeze the author's R31 rework beside the other editable rounds and write the pipeline manifests.

The author package (Starship-Interior/artifacts/.../candidate-r31-windscreen-deck-rework) is read only.
The scene, its change list and its self-check are copied byte for byte into
Automation/Evidence/K01HelmOffline/R31; assembly-A.json and cameras.json are derived here and say so.
R31 rebuilds the R30 parts on R29b (335531a4...), so the native base is native-r29b.
"""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from Workflow.builds import digest, load, write

PACKAGE = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-cockpit-detail-v1/candidate-r31-windscreen-deck-rework"
OFFLINE = LAB / "Automation/Evidence/K01HelmOffline"
OUT = OFFLINE / "R31"
BASE = OFFLINE / "R29b/K01-R29b.blend"
BASE_SHA = "335531a4aea11830892d9eeb262a0b6e5e49fdbc9dbdfd558d0ad9a51466e3b1"
COPIES = ("K01-R31.blend", "changes-r31.json", "check.json")
TICKET = "ZG-K01-R31-WINDSCREEN-DECK-REWORK"


def main():
    if digest(BASE) != BASE_SHA:
        raise ValueError("R29b base differs")
    sums = {}
    for line in (PACKAGE / "SHA256SUMS.txt").read_text(encoding="utf8").split("\n"):
        if line.strip():
            value, name = line.split(None, 1)
            sums[name.strip().lstrip("*").replace("\\", "/")] = value.lower()
    for name, value in sums.items():
        if digest(PACKAGE / name) != value:
            raise ValueError(("Author package file differs from its list", name))
    receipt, changes, check = (load(PACKAGE / n) for n in ("receipt.json", "changes-r31.json", "check.json"))
    source_sha = digest(PACKAGE / "K01-R31.blend")
    added = [row["object"] for row in changes["changes"]]
    if (receipt["ticket"] != TICKET or receipt["installed"] or receipt["modelSHA256"] != source_sha
            or receipt["baseSHA256"] != BASE_SHA or receipt["newFinishes"]
            or changes["sha256"] != source_sha or changes["baseSourceSHA256"] != BASE_SHA or changes["slots"]
            or {row["action"] for row in changes["changes"]} != {"add"} or len(set(added)) != len(added)
            or check["modelSHA256"] != source_sha or check["baseSHA256"] != BASE_SHA or check["newParts"] != added):
        raise ValueError("Author receipt, change list or self-check is not for an add-only R31 scene on R29b")
    OUT.mkdir(exist_ok=True)
    for name in COPIES:
        target = OUT / name
        if target.exists():
            if digest(target) != digest(PACKAGE / name):
                raise ValueError(("A different frozen copy already exists", name))
        else:
            shutil.copy2(PACKAGE / name, target)
    source = OUT / "K01-R31.blend"
    write(OUT / "assembly-A.json", dict(
        source=str(source), sha256=source_sha, baseSource=str(BASE), baseSourceSHA256=BASE_SHA,
        changes=changes["changes"], variant="A", defaultVariant="A", requiresSelectionBeforeExport=False,
        derivedBy="r31_intake.py from the author's changes-r31.json; the author package has no A/B choice"))
    # Client cameras: every R30 client view plus the author's R31 table, in scene centimetres.
    old = load(OFFLINE / "R30/cameras.json")["frames"]
    new = load(PACKAGE / "cameras.json")
    if new["sourceSHA256"] != source_sha:
        raise ValueError("Author camera table belongs to another source")
    frames = dict(old)
    for name, row in new["frames"].items():
        key = dict(eye=list(row["eye"]), aim=list(row["aim"]), fov=row["fov"])
        if name in old and key != old[name]:
            raise ValueError(("R30 and R31 disagree on a shared camera", name))
        frames[name] = key
    write(OUT / "cameras.json", dict(sourceSHA256=source_sha, frames=frames))
    write(OUT / "intake.json", dict(
        ticket=TICKET + ".1", package=str(PACKAGE), packageListSHA256=digest(PACKAGE / "SHA256SUMS.txt"),
        packageFiles=len(sums), copied={name: digest(OUT / name) for name in COPIES},
        authorScripts={name: value for name, value in sums.items() if name.startswith("source/")},
        baseSource=str(BASE), baseSourceSHA256=BASE_SHA, nativeBase="native-r29b", replaces="native-r30",
        cameras=sorted(frames), intakeScriptSHA256=digest(Path(__file__).resolve())))
    print("R31 frozen", source_sha, len(added), "parts,", len(frames), "cameras")


if __name__ == "__main__":
    main()
