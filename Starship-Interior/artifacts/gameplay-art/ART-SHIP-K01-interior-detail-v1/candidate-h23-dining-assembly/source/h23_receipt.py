"""Writes receipt.json and SHA256SUMS.txt from what is on disk. Plain Python, no Blender.

python -B h23_receipt.py

Refuses to write if the library, the change list, the check and the dry run do not belong together. It changes
nothing else: the library, changes-h23.json and check.json stay as the interrupted order left them.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PACKAGE = Path(__file__).resolve().parents[1]
TICKET, ORIGINAL = "ZG-K01-HAB-H23-DINING-FINISH", "ZG-K01-HAB-H23-DINING-ASSEMBLY"
BASELINE = "3792b0136b9f4ef3179e1ea94280bfb42059591285cfa5d9c9c52b3f0164ec24"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf8"))


def main():
    library = PACKAGE / "K01-HAB-H23-dining.blend"
    ident = digest(library)
    change, check, gaps = load("changes-h23.json"), load("check.json"), load("source/known-gaps.json")
    assert change["ticket"] == ORIGINAL and change["installed"] is False
    assert change["librarySHA256"] == check["librarySHA256"] == ident, "library, changes and check differ"
    assert change["baseline"]["modelSHA256"] == BASELINE
    assert change["delete"] == [] and len(change["append"]) == len(change["changes"]) == check["inventory"]["objects"]
    assert not check["fails"] and not check["static"]["crossings"], (check["fails"], check["static"]["crossings"])
    assert check["triangles"] == change["triangles"]
    assert "H23 CHECK PASSED" in (PACKAGE / "logs/check.log").read_text(encoding="utf8", errors="replace")
    dry = (PACKAGE / "logs/append-dry-run.log").read_text(encoding="utf8", errors="replace")
    assert "baseline not saved" in dry and f'"added": {len(change["append"])}' in dry
    dry_line = next(line for line in dry.splitlines() if line.startswith("H23 APPEND DRY RUN"))
    stamps = {n: (PACKAGE / n).stat().st_mtime for n in ("K01-HAB-H23-dining.blend", "changes-h23.json", "check.json", "logs/append-dry-run.log")}
    assert stamps["K01-HAB-H23-dining.blend"] <= stamps["changes-h23.json"] <= stamps["check.json"] <= stamps["logs/append-dry-run.log"], stamps

    previews = {}
    for record in sorted(PACKAGE.glob("work/*/*/frames.json")):
        frames = json.loads(record.read_text(encoding="utf8"))
        folder = record.parent.relative_to(PACKAGE).as_posix()
        previews[folder] = dict(frames=sorted(frames["frames"]), madeFrom="this library" if frames["sourceSHA256"] == ident else
                                ("the baseline" if frames["sourceSHA256"] == BASELINE else "an earlier build of the library, since changed"))
    rows = [dict(object=r["object"], zone=r["zone"], finish=r["finish"], uvLayer=r["uvLayer"], triangles=r["triangles"], boundsMin=r["boundsMin"],
                 boundsMax=r["boundsMax"], support=r["support"], contact=r["contact"], motion=r["motion"]) for r in change["changes"]]
    measured = {c["object"]: {k: c[k] for k in ("restsOn", "restGapCm", "nearestOld", "gapToOldCm", "nearestH23", "gapToH23Cm") if k in c} for c in check["contacts"]}
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", originalTicket=ORIGINAL, author="Claude", installed=False, clientVerified=False,
        scopeOfThisOrder="freeze and hand over what the interrupted order left: README, known gaps, this receipt and SHA256SUMS.txt were written; "
                         "the library, changes-h23.json and check.json were not changed; Blender was not run; nothing was rendered; nothing was deleted",
        installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was opened read-only by the original order "
                      "(context survey, append dry run) and never saved. Every measurement is offline. In-client capture is the integrator's.",
        library=library.name, librarySHA256=ident, collection=change["collection"], frame=change["frame"], baseline=change["baseline"],
        changeList="changes-h23.json (ticket field inside it is the original order's and was left as it is)", changeListSHA256=digest(PACKAGE / "changes-h23.json"),
        deleteOldObjects=change["delete"], keepUntouched=change["keep"], appendNewObjects=len(change["append"]),
        hideInClientPart=change["hide"], hideEvidence=change["hideEvidence"], hideCheck=check["hide"],
        finishesNotInBaselineFile=change["finishesNotInBaselineFile"], finishNote=change["finishNote"],
        rows=rows, measuredContacts=measured, contactNote=check["contactNote"], triangles=change["triangles"],
        howToAppend=dict(script="source/h23_append.py", call="append_h23(package_dir, parts, collection)",
                         does="appends the library objects at their stored world coordinates, points them at the session's finishes of the same "
                              "name, adds their rows, returns the hide list; deletes nothing, hides nothing, saves nothing",
                         dryRunLog="logs/append-dry-run.log", dryRun=dry_line),
        completed=[
            "bowl with a real wall and turned foot ring on the old bowl's centre and rim size; rice bed eaten down on the near right side, fried egg "
            "bitten through with the rice, whole yolk, three greens, one seared cube and a cut half, 214 loose grains",
            "mug with a real wall, rolled lip, foot ring and separate handle; drink half gone with a meniscus, tide line where it stood when full",
            "fork with a forged section and four tines, tail on the tray liner, neck on the bowl rim",
            "edge returns carrying the H03 satin strip round both table corners and along the table ends",
            "link seats, pin heads, rivets and a hat stiffener under the stool pan where the locking links push up",
            "hide list for the old tableware inside part_00180, with the component evidence",
            "independent check (integrity, hide list, static interference, contacts, wall thickness), append dry run, rebuild scripts",
        ],
        notReplacedKeptAsIs=["table top, tray, tray liner and feet, stool pan and cushion, tie rods (part_00180 triangles 0-9873)",
                             "tablet and stand (part_00193, 00194, 01365-01370)", "hot plate, gratin and its dish, wall unit (part_00197)"],
        notDone=["no final previews: the original order's render run was interrupted at its first frame and this order does not render",
                 "the old tableware is not hidden by anything in this package: the hide list has to be applied by the integrator",
                 "no stowage item added", "gratin dish and tray not rebuilt", "no collision change, no LODs",
                 "seat cushion deformation, lights, material mapping and game code are the integrator's"],
        checks=dict(file="check.json", sha256=digest(PACKAGE / "check.json"), log="logs/check.log", passed=True, ranBy="the original order, before the interruption; not re-run",
                    inventory=check["inventory"], integrity={k: v for k, v in check["integrity"].items() if k != "uvRange"},
                    testedAgainst=check["testedAgainst"], static=check["static"], keepOutZones=check["keepOutZones"],
                    tableware=check["tableware"], sightAndReach=check["sightAndReach"]),
        authorWorkPictures=dict(folders=previews, note="working pictures made while modelling, flat author colours and author lights; not review renders, "
                                                       "kept because this order deletes nothing"),
        knownGaps=gaps)
    (PACKAGE / "receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = []
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rel = path.relative_to(PACKAGE).as_posix()
            assert "__pycache__" not in rel and not rel.endswith(".blend1"), rel
            lines.append(f"{digest(path)}  {rel}")
    (PACKAGE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files; library", ident[:12], "triangles", receipt["triangles"], "gaps", len(gaps), "work pictures", previews)


if __name__ == "__main__":
    main()
