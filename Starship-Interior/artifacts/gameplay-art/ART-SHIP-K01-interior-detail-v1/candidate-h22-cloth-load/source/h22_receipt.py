"""Writes receipt.json and SHA256SUMS.txt from what is on disk. Plain Python, no Blender.

python -B h22_receipt.py

Refuses to write if the library, the change list, the weights, the check and the dry run do not belong together.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PACKAGE = Path(__file__).resolve().parents[1]
TICKET = "ZG-K01-HAB-H22-CLOTH-LOAD"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf8"))


def main():
    library = PACKAGE / "K01-HAB-H22-cloth.blend"
    ident = digest(library)
    change, check, gaps, base = load("changes-h22.json"), load("check.json"), load("source/known-gaps.json"), load("context/baseline.json")
    assert change["ticket"] == check["ticket"] == TICKET and change["installed"] is False
    assert change["librarySHA256"] == check["librarySHA256"] == ident, "library, changes and check differ"
    assert change["baseline"]["modelSHA256"] == base["sourceSHA256"]
    assert len(change["append"]) == len(change["changes"]) == check["inventory"]["objects"]
    assert not check["fails"] and not check["rest"]["crossings"] and not any(check["rest"]["clothAgainstItself"]["trianglePairs"].values())
    assert check["triangles"] == change["triangles"]
    for spec in change["weights"].values():
        assert check["weightFiles"][spec["file"]] == digest(PACKAGE / spec["file"]), spec["file"]
    assert "H22 CHECK PASSED" in (PACKAGE / "logs/check.log").read_text(encoding="utf8", errors="replace")
    dry = (PACKAGE / "logs/append-dry-run.log").read_text(encoding="utf8", errors="replace")
    assert "baseline not saved" in dry and f'"added": {len(change["append"])}' in dry
    dry_line = next(line for line in dry.splitlines() if line.startswith("H22 APPEND DRY RUN"))
    for gone in change["delete"]:
        assert gone["object"] in dry_line
    stamps = [(PACKAGE / n).stat().st_mtime for n in ("K01-HAB-H22-cloth.blend", "changes-h22.json", "check.json", "logs/append-dry-run.log")]
    assert stamps == sorted(stamps), stamps
    assert not (PACKAGE / "renders").exists() and not (PACKAGE / "work").exists()

    contacts = [s["gapCm"] for c in check["contacts"] for s in c["contacts"]]
    keys = ("object", "zone", "finish", "materialSlots", "uvLayer", "shells", "vertices", "triangles", "boundsMin", "boundsMax", "vertexGroups", "support", "contact", "motion")
    rows = [{k: r[k] for k in keys} for r in change["changes"]]
    sway = check["curtainSway"]
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
        installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was opened read-only (context survey, append dry run) "
                      "and never saved. Every measurement is offline. The linkage of the weights and any in-client capture are the integrator's.",
        library=library.name, librarySHA256=ident, collection=change["collection"], frame=change["frame"], baseline=change["baseline"],
        changeList="changes-h22.json", changeListSHA256=digest(PACKAGE / "changes-h22.json"),
        deleteOldObjects=change["delete"], keepUntouched=change["keep"], appendNewObjects=len(change["append"]),
        finishesNotInBaselineFile=change["finishesNotInBaselineFile"], rows=rows, measured=change["measured"],
        weights={k: dict(v, sha256=digest(PACKAGE / v["file"])) for k, v in change["weights"].items()},
        limits=dict(
            curtainSway=dict(recommendedDegrees=sway["recommendedLimitDegrees"], pivot=sway["pivot"],
                             testedClearDegrees={f"{p['mode']} {p['sign']:+d}": p["largestClearDegrees"] for p in sway["poses"]}),
            cushionPress=dict(recommendedCm=check["cushionPress"]["recommendedLimitCm"],
                              poses=[{k: p[k] for k in ("depthCm", "footprint", "newCrossings", "trianglesTurnedOver", "foamLeftOverBoardCm")} for p in check["cushionPress"]["poses"]]),
            backrestLean=dict(recommendedCm=check["backrestLean"]["recommendedLimitCm"],
                              poses=[{k: p[k] for k in ("leanCm", "lowerEdgeLiftCm", "newCrossings", "trianglesTurnedOver")} for p in check["backrestLean"]["poses"]])),
        triangles=change["triangles"],
        howToAppend=dict(script="source/h22_append.py", call="append_h22(package_dir, parts, collection)",
                         does="deletes the three baseline objects of the delete list with their rows, appends the five library objects at their stored world coordinates, "
                              "points them at the session's finishes of the same name, adds their rows; saves nothing", dryRunLog="logs/append-dry-run.log", dryRun=dry_line),
        completed=[
            "measured the existing curtain, towel, backrest and stool cushion from the baseline file and the client readback (changes-h22.json: measured, weights; check.json: restPose)",
            "curtain: same-position replacement of the baseline gather and piped seam - header on clips and hooks from the five pins, radiating folds into the belt, "
            "folds clamped between the belt's faces, free fall to a hemmed foot; one closed double skin with turned hems and header tape",
            "towel: same-position replacement - wrapped over the bar, the two plies closing and hanging face to face, turned end hems with stitch line, woven borders, "
            "overlocked selvedges as separate beads",
            "weights and limits: curtain foot sway (vertex group and file), stool cushion press, backrest lean and lower edge (files keyed to the existing meshes)",
            "independent check (integrity, rest pose crossings, cloth against itself, keep-outs, contacts, cloth lengths, limit poses), append dry run, rebuild scripts",
        ],
        notDone=["no renders or previews of any kind (the order forbids costly rendering; capture is the integrator's)",
                 "backrest part_00153 and the stool cushion: not replaced and not edited, weights and limits only (see keepUntouched and knownGaps)",
                 "no linkage: the client implements the sway and the press from the weights", "no cloth simulation, no LODs, no collision change",
                 "tabletop, meals, galley metal, door heads, H18 bedding and mattress, table and stool structure: untouched"],
        checks=dict(file="check.json", sha256=digest(PACKAGE / "check.json"), log="logs/check.log", passed=True, inventory=check["inventory"], integrity=check["integrity"],
                    testedAgainst=check["testedAgainst"], rest=check["rest"], keepOutsEntered=sorted(check["keepOuts"]["entered"]), cloth=check["cloth"],
                    contacts=dict(claimed=len(contacts), largestGapCm=max(contacts), allWithinTheirLimit=True)),
        renders=[], knownGaps=gaps)
    (PACKAGE / "receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = []
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rel = path.relative_to(PACKAGE).as_posix()
            assert "__pycache__" not in rel and not rel.endswith(".blend1"), rel
            lines.append(f"{digest(path)}  {rel}")
    (PACKAGE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files; library", ident[:12], "triangles", receipt["triangles"], "gaps", len(gaps), "contacts", len(contacts), "largest gap", max(contacts))


if __name__ == "__main__":
    main()
