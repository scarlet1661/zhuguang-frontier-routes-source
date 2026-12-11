"""Writes receipt.json and SHA256SUMS.txt from what is on disk.

python -B h21_receipt.py

Refuses to write if the library, the change list, the check, the dry run and the pictures do not belong together.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PACKAGE = Path(__file__).resolve().parents[1]
TICKET = "ZG-K01-HAB-H21-GALLEY-FABRICATION"
BASELINE = "3792b0136b9f4ef3179e1ea94280bfb42059591285cfa5d9c9c52b3f0164ec24"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf8"))


def main():
    library = PACKAGE / "K01-HAB-H21-galley.blend"
    ident = digest(library)
    change, check, gaps = load("changes-h21.json"), load("check.json"), load("source/known-gaps.json")
    assert change["ticket"] == TICKET and change["installed"] is False
    assert change["librarySHA256"] == check["librarySHA256"] == ident, "library, changes and check differ"
    assert change["baseline"]["modelSHA256"] == BASELINE
    assert change["delete"] == [] and len(change["append"]) == len(change["changes"]) == check["inventory"]["objects"]
    assert not check["fails"] and not check["static"]["crossings"], (check["fails"], check["static"]["crossings"])
    assert all(not s["hits"] for s in check["sweeps"].values())
    assert check["triangles"] == change["triangles"]
    assert "H21 CHECK PASSED" in (PACKAGE / "logs/check.log").read_text(encoding="utf8", errors="replace")
    dry = (PACKAGE / "logs/append-dry-run.log").read_text(encoding="utf8", errors="replace")
    assert "baseline not saved" in dry and f'"added": {len(change["append"])}' in dry and '"newMaterials": []' in dry

    base = load("context/baseline.json")
    renders = {}
    for folder in ("renders/before", "renders/after", "renders/mark"):
        record = load(folder + "/frames.json")
        want = base["sourceSHA256"] if folder.endswith("before") else ident
        assert record["sourceSHA256"] == want, f"{folder} pictures were made from another library"
        for name, frame in record["frames"].items():
            assert digest(PACKAGE / folder / (name + ".png")) == frame["sha256"], (folder, name)
        on_disk = sorted(p.stem for p in (PACKAGE / folder).glob("*.png"))
        assert on_disk == sorted(record["frames"]), (folder, on_disk)
        renders[folder] = dict(frames=sorted(record["frames"]), renderer=record["renderer"], source=record["source"])
    renders["note"] = ("author CPU previews in flat author colours per finish name with author lights; surroundings are the client readback "
                       "parts and the baseline objects in the galley box; 'mark' paints every H21 object orange; no picture here shows "
                       "H21 in the client")

    doors = {}
    for name, sweep in check["sweeps"].items():
        doors[name] = dict(posesTested=sweep["poses"], overlapHits=len(sweep["hits"]), h21PartsInReach=sweep["h21PartsInReach"],
                           closedGapCm=sweep["closed"]["gapCm"], tightestGapCm=sweep["tightest"]["gapCm"],
                           tightestAtDeg=sweep["tightest"]["atDeg"], tightestBetween=[sweep["tightest"]["leafPart"], sweep["tightest"]["h21Part"]],
                           closedGapByPartCm=sweep["closedGapByPartCm"])
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
        installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was opened read-only (context "
                      "survey, append dry runs) and never saved; its hash is unchanged. Every measurement is offline.",
        library=library.name, librarySHA256=ident, collection=change["collection"], frame=change["frame"],
        baseline=change["baseline"],
        deleteOldObjects=change["delete"], keepUntouched=change["keep"],
        appendNewObjects=len(change["append"]), appendList="changes-h21.json: append, materialMap, changes",
        zones=change["zones"], zoneNote=change["zoneNote"], movesWith=change["movesWith"], triangles=change["triangles"],
        howToAppend=dict(script="source/h21_append.py", call="append_h21(package_dir, parts, collection)",
                         does="appends the library objects at their stored world coordinates, points them at the session's finishes "
                              "of the same name, adds their rows; deletes nothing; saves nothing",
                         dryRunLog="logs/append-dry-run.log"),
        completed=[
            "upper cabinet, both bays: folded stop rail with hemmed edge top and bottom behind the inset leaf, seal track with a "
            "pull-out bulb seal, landing tab and strike plate under each of the leaf's existing buffers, four countersunk screws per rail",
            "upper cabinet centre post: meeting seal in its own track",
            "upper cabinet shelves: pressed front hem under the shelf edge, back ledger with three screws",
            "hinge seats: two countersunk screws in finishing washers per hinge through the jamb into the existing fixed channel "
            "(upper cabinet 8, locker separator 4)",
            "hob to worktop: sealant fillet round the existing threshold",
            "dials: flanged shaft sleeve between lock ring and knob",
            "oven: returned liner edge inside the cavity mouth",
            "independent check: integrity, static interference, five door sweeps per degree with margins, oven draw margins, dial gaps, "
            "locker service room measurements",
            "append helper dry-run on the baseline without saving; rebuild scripts; author previews before / after / marked",
        ],
        blocked=[dict(item="fridge liner trim (冰箱内衬收边)",
                      blocker="the K baseline has no author geometry in the fridge column: only the client hull part_00199 and the client "
                              "door part_01335, and no author zone moves with the cold leaf, so there is no liner to trim",
                      remaining="the whole fridge interior (liner, shelves, door seal, door-side fittings) and its attachment to the cold "
                                "leaf motion")],
        notDone=["no part added on any of the five door leaves: the existing H08C door-back structure is kept as it is",
                 "no collision, material, glass, light or motion change", "no LODs"],
        doorMargins=doors, sweepNote=check["sweepNote"],
        measured=dict(ovenDraw=check["ovenDraw"], dials=check["dials"], serviceRoom=check["serviceRoom"]),
        checks=dict(file="check.json", log="logs/check.log", passed=True, inventory=check["inventory"], integrity=check["integrity"],
                    testedAgainst=check["testedAgainst"], static=check["static"]),
        renders=renders,
        knownGaps=gaps)
    (PACKAGE / "receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = []
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rel = path.relative_to(PACKAGE).as_posix()
            assert not rel.startswith("work/") and "__pycache__" not in rel and not rel.endswith(".blend1"), rel
            lines.append(f"{digest(path)}  {rel}")
    (PACKAGE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files; triangles", receipt["triangles"], "gaps", len(gaps), "frames",
          {k: len(v["frames"]) for k, v in renders.items() if isinstance(v, dict)})


if __name__ == "__main__":
    main()
