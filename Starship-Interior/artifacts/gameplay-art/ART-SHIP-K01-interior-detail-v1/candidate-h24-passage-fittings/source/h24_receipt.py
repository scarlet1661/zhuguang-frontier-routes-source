"""Writes receipt.json and SHA256SUMS.txt from what is on disk. Plain Python, no Blender.

python -B h24_receipt.py

Refuses to write if the library, the change list, the check and the dry run do not belong together.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PACKAGE = Path(__file__).resolve().parents[1]
TICKET = "ZG-K01-HAB-H24-PASSAGE-FITTINGS"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf8"))


def main():
    library = PACKAGE / "K01-HAB-H24-passage.blend"
    ident = digest(library)
    change, check, gaps, base = load("changes-h24.json"), load("check.json"), load("source/known-gaps.json"), load("context/baseline.json")
    assert change["ticket"] == check["ticket"] == TICKET and change["installed"] is False
    assert change["librarySHA256"] == check["librarySHA256"] == ident, "library, changes and check differ"
    assert change["baseline"]["modelSHA256"] == base["sourceSHA256"]
    assert change["delete"] == [] and len(change["append"]) == len(change["changes"]) == check["inventory"]["objects"]
    assert not check["fails"] and not check["static"]["crossings"], (check["fails"], check["static"]["crossings"])
    assert check["triangles"] == change["triangles"]
    assert "H24 CHECK PASSED" in (PACKAGE / "logs/check.log").read_text(encoding="utf8", errors="replace")
    dry = (PACKAGE / "logs/append-dry-run.log").read_text(encoding="utf8", errors="replace")
    assert "baseline not saved" in dry and f'"added": {len(change["append"])}' in dry
    dry_line = next(line for line in dry.splitlines() if line.startswith("H24 APPEND DRY RUN"))
    stamps = [(PACKAGE / n).stat().st_mtime for n in ("K01-HAB-H24-passage.blend", "changes-h24.json", "check.json", "logs/append-dry-run.log")]
    assert stamps == sorted(stamps), stamps
    assert not (PACKAGE / "renders").exists()

    seats = [s["gapCm"] for c in check["contacts"] for s in c["seats"]]
    rows = [{k: r[k] for k in ("object", "zone", "finish", "uvLayer", "shells", "triangles", "boundsMin", "boundsMax", "support", "contact", "motion")} for r in change["changes"]]
    measured = {c["object"]: dict(seats=c["seats"], alsoTouching=c["alsoTouching"], nearestOtherExisting=c["nearestOtherExisting"], gapToItCm=c["gapToItCm"]) for c in check["contacts"]}
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
        installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was opened read-only (context survey, append dry run) "
                      "and never saved. Every measurement is offline. In-client capture is the integrator's.",
        library=library.name, librarySHA256=ident, collection=change["collection"], frame=change["frame"], baseline=change["baseline"],
        changeList="changes-h24.json", changeListSHA256=digest(PACKAGE / "changes-h24.json"),
        deleteOldObjects=change["delete"], keepUntouched=change["keep"], appendNewObjects=len(change["append"]), zones=change["zones"],
        doors=change["doors"], finishesNotInBaselineFile=change["finishesNotInBaselineFile"], finishNote=change["finishNote"],
        rows=rows, measuredContacts=measured, contactNote=check["contactNote"], triangles=change["triangles"],
        howToAppend=dict(script="source/h24_append.py", call="append_h24(package_dir, parts, collection)",
                         does="appends the library objects at their stored world coordinates, points them at the session's finishes of the same name, adds their rows; "
                              "deletes nothing, saves nothing", dryRunLog="logs/append-dry-run.log", dryRun=dry_line),
        completed=[
            "light troughs: a glare frame on each of the four tray bezels and an opal diffuser plate on its lip, under the bare light strips",
            "door feet: kick shoe with fixings on all four door posts, toe rail stop ends that carry the bulkhead toe rail to the posts, end ramps at the raised hold door threshold",
            "head seams: cornice angle with fixings over the open slot at the top of the forward bulkhead, both sides of the door; cover strip over the open joint "
            "between the aft bulkhead lining and its header band",
            "air returns: fixing seat bosses and quarter-turn studs on the four H14 air return bezels, which had none",
            "raceway: fifteen hanger saddles with fixings under the port aisle raceway, which was drawn without support",
            "independent check (integrity, static interference, door openings and leaf travel, keep-outs, seats and contacts), append dry run, rebuild scripts",
        ],
        notDone=["no renders or previews of any kind (the order forbids costly rendering; capture is the integrator's)",
                 "aft door head pocket, forward door head, bulkhead outboard of |Y| 200 and the side wall to cove seams: not built, see knownGaps",
                 "no seats added to the H02 service covers and H02 return-air grilles: they already carry corner fasteners",
                 "no ramp at the flight deck door: its threshold is below the deck surface", "no collision change, no LODs, no door mechanism or clear width change"],
        checks=dict(file="check.json", sha256=digest(PACKAGE / "check.json"), log="logs/check.log", passed=True, inventory=check["inventory"], integrity=check["integrity"],
                    testedAgainst=check["testedAgainst"], static=check["static"], doorsAndKeepOuts=check["doorsAndKeepOuts"], doorClearWidth=check["doorClearWidth"],
                    headroom=check["headroom"], seats=dict(claimed=len(seats), largestGapCm=max(seats), allWithinTheirLimit=True)),
        renders=[], knownGaps=gaps)
    (PACKAGE / "receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = []
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rel = path.relative_to(PACKAGE).as_posix()
            assert "__pycache__" not in rel and not rel.endswith(".blend1") and not rel.startswith("work/"), rel
            lines.append(f"{digest(path)}  {rel}")
    (PACKAGE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files; library", ident[:12], "triangles", receipt["triangles"], "gaps", len(gaps), "seats", len(seats), "largest gap", max(seats))


if __name__ == "__main__":
    main()
