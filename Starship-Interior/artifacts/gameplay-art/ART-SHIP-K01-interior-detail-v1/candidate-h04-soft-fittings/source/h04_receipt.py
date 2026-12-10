"""Writes replacement-table.json, receipt.json and SHA256SUMS.txt from what is on disk.

python -B h04_receipt.py

Refuses to write if the model, the check, the textures or the pictures do not belong together.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PACKAGE = Path(__file__).resolve().parents[1]
TICKET = "ZG-K01-HAB-H04-SOFT-FITTINGS"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf8"))


def main():
    model = PACKAGE / "K01-HAB-H04.blend"
    model_sha = digest(model)
    changes, check = load("changes-h04.json"), load("check.json")
    readback, textures = load("context/readback.json"), load("textures/textures.json")
    gaps = load("source/known-gaps.json")
    assert changes["ticket"] == check["ticket"] == TICKET
    assert changes["modelSHA256"] == check["modelSHA256"] == model_sha, "model, changes and check differ"
    assert check["passed"] and not check["failed"], check["failed"]
    assert "H04 CHECK PASSED" in (PACKAGE / "logs" / "check.log").read_text(encoding="utf8", errors="replace")
    for row in changes["parts"]:
        assert digest(PACKAGE / row["mesh"]) == row["meshSHA256"], row["mesh"]
    for name, row in textures["maps"].items():
        assert digest(PACKAGE / "textures" / name) == row["sha256"], name
    assert textures["scale"] == 1.0

    renders = {}
    for mode in ("before", "after", "clay"):
        record = load(f"renders/{mode}/frames.json")
        assert record["sourceSHA256"] == model_sha, f"{mode} pictures were made from another model"
        for name, frame in record["frames"].items():
            assert digest(PACKAGE / "renders" / mode / (name + ".png")) == frame["sha256"], (mode, name)
        on_disk = sorted(p.stem for p in (PACKAGE / "renders" / mode).glob("*.png"))
        assert on_disk == sorted(record["frames"]), (mode, on_disk)
        renders[mode] = dict(folder=f"renders/{mode}", frames=sorted(record["frames"]), renderer=record["renderer"])
    sheets = load("renders/compare/sheets.json")
    for sheet in sheets:
        assert (PACKAGE / sheet["sheet"]).is_file(), sheet["sheet"]
        for panel in sheet["panels"]:
            if not panel["file"].startswith("Starship-Unreal-Lab"):
                assert digest(PACKAGE / panel["file"]) == panel["sha256"], panel["file"]
    renders["compare"] = dict(folder="renders/compare", sheets=[s["sheet"] for s in sheets],
                              clientFramesCropped=sorted({p["file"].replace("\\", "/") + " sha256 " + p["sha256"]
                                                          for s in sheets for p in s["panels"] if p["file"].startswith("Starship-Unreal-Lab")}))
    renders["note"] = ("author CPU previews with the author's lights and only the readback parts as surroundings; "
                       "the two client frames are the main developer's H03R2 captures, cropped and not edited; "
                       "no picture here shows H04 in the client")

    parts = readback["parts"]
    by_replaced = {row["replaces"].split(" ")[0]: row for row in changes["parts"] if row["role"] == "replace"}
    hide = ("add the part id to the zone's retire list (changes.json 'retire' -> Tools/K01Interior/cook.py -> spec.json 'retire'); "
            "the client then hides that actor by id. cook.py currently accepts only one fixed retire set, so the main "
            "developer has to widen that gate for the four books; this package did not touch it")
    table = []
    for ident in changes["retire"]:
        old = parts[ident]
        new = by_replaced.get(ident)
        table.append(dict(
            oldPart=ident, oldWhat=old["what"], oldOwner=old["owner"], oldMesh=old["meshPath"], oldSlots=old["materialSlots"],
            oldBoundsShipCm=old["shipBoundsCm"], oldTriangles=old["triangles"], separateActor=True, islandsToCutOut=[],
            action="hide and replace" if new else "hide, nothing in its place (the two lines are woven stripes in the towel now)",
            hideMethod=hide,
            newMesh=new["mesh"] if new else None, newObject=new["object"] if new else None,
            newBoundsShipCm=new["boundsShipCm"] if new else None, newTriangles=new["triangles"] if new else None,
            placement="mesh vertices are ship centimetres stored as (X, -Y, Z); place at the ship origin with no rotation" if new else None,
            slots=new["slots"] if new else None))
    for row in changes["parts"]:
        if row["role"] == "new":
            table.append(dict(oldPart=None, action="add", newMesh=row["mesh"], newObject=row["object"], newBoundsShipCm=row["boundsShipCm"],
                              newTriangles=row["triangles"], slots=row["slots"],
                              placement="mesh vertices are ship centimetres stored as (X, -Y, Z); place at the ship origin with no rotation",
                              mountedOn="stands on the shelf tray of part_00155 and clamps its raised front edge; the tray is not changed"))
    kept = [dict(part=k, what=parts[k]["what"], owner=parts[k]["owner"], action="keep, untouched",
                 note={"part_01415": "the original towel rail; the towel hangs on it",
                       "part_00155": "the original shelf niche and tray",
                       "part_02638": "the round object beside the books. The order calls it tape; the script that built it "
                                     "(Tools/K01Bedding/reading_zone_b_niche.py, optic()) makes it the star optic pod with a lens. "
                                     "It is kept either way"}.get(k, ""))
            for k in ("part_01415", "part_00155", "part_02638", "part_00162")]
    (PACKAGE / "replacement-table.json").write_text(json.dumps(dict(
        ticket=TICKET, installed=False, frame=changes["frame"], replace=table, keep=kept,
        alreadyRetiredByMainDeveloper=dict(
            where="Starship-Unreal-Lab/Automation/Evidence/K01Interior1032/H06R3/spec.json",
            retire=["part_00201", "part_01416", "part_01417"],
            note="H06R3 (MAIN1032) hides the old towel and its two lines and hangs its own towel on the same rail. "
                 "Install either that towel or this one, never both")), indent=1, ensure_ascii=False), encoding="utf-8")

    towel = check["towel"]
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", installed=False, clientVerified=False,
        installedNote="Nothing was installed, imported into Unreal, cooked or run. Every measurement is offline, against "
                      "client mesh readbacks taken earlier by the main developer.",
        model=model.name, modelSHA256=model_sha,
        measuredAgainst=dict(what="client mesh readbacks copied to context/ (17 parts)", inputs=readback["inputs"],
                             state="H03R2 fit (K01Interior1030) plus the towel-rail probe of K01Interior1031"),
        retire=changes["retire"], replacementTable="replacement-table.json",
        parts=[dict(object=r["object"], role=r["role"], replaces=r["replaces"], mesh=r["mesh"], meshSHA256=r["meshSHA256"],
                    triangles=r["triangles"], boundsShipCm=r["boundsShipCm"], uvChannels=r["uvChannels"], slots=r["slots"]) for r in changes["parts"]],
        triangles=dict(added=changes["triangles"], retired=sum(parts[k]["triangles"] for k in changes["retire"]),
                       delta=changes["triangles"] - sum(parts[k]["triangles"] for k in changes["retire"])),
        towel=dict(flatPatternCm=towel["flatPatternCm"], thicknessCm=towel["thicknessCm"], frontDropCm=towel["frontDropBelowRailTopCm"],
                   backDropCm=towel["backDropBelowRailTopCm"], rail=check["rail"], restsOnRail=towel["restsOnRail"],
                   strainAgainstFlatPattern=towel["strainAgainstFlatPattern"], pattern=changes["towelPattern"],
                   editing="K01-HAB-H04.blend: shape key 'flat pattern 40 x 66 cm', point attribute flat_cm, vertex groups "
                           "'over rail (pin)', 'hem back', 'hem front', 'selvedge'; every dimension is a parameter of source/h04_build.py"),
        books=[dict(replaces=b["replaces"], kind=b["kind"], sizeCm=b["sizeCm"], textBlockThicknessCm=b["textBlockThicknessCm"],
                    leanDeg=b["leanDeg"], oldBoundsShipCm=b["oldBoundsShipCm"], boundsShipCm=b["boundsShipCm"]) for b in check["books"]],
        row=check["row"], keepers=check["keepers"],
        textures=dict(folder="textures", record="textures/textures.json", normalConvention=textures["normalConvention"],
                      ormChannels=textures["ormChannels"],
                      maps={k: dict(colourSpace=v["colourSpace"], pixels=v["pixels"], note=v["note"], sha256=v["sha256"]) for k, v in textures["maps"].items()},
                      sets={k: {kk: vv for kk, vv in v.items() if kk != "towel"} for k, v in textures["sets"].items()}),
        newFinishes=dict(
            newBaseColours=["T_H04_TowelLayout_BaseColor (unbleached cotton with two woven stripes; the stripe colour is mat_0018 lifted)"],
            newDetailSets=["T_H04_TowelWeave", "T_H04_TowelLayout", "T_H04_BookCloth", "T_H04_PageEdge"],
            existingFinishesUsed=sorted({s["baseFinish"] for r in changes["parts"] for s in r["slots"] if s["baseFinish"]}),
            note="book covers, pages, threads and the keepers keep the colour of an existing finish id; only detail maps are added on top"),
        checks=dict(file="check.json", log="logs/check.log", passed=check["passed"],
                    assertions=[dict(check=a["check"], passed=a["passed"]) for a in check["assertions"]],
                    threadScaleAtCameras=check["threadScale"]["atCameras"], notMeasured=check["notMeasured"],
                    disputedPart00152=check["disputedPart00152"]),
        renders=renders,
        supersededOrOverlapping="Main developer's H06R3 (MAIN1032) already replaced the towel on this rail. This towel is an "
                                "alternative for the same place; the books and keepers do not overlap anything in H06R3 that this package knows of.",
        knownGaps=gaps)
    (PACKAGE / "receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False), encoding="utf-8")

    lines = []
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rel = path.relative_to(PACKAGE).as_posix()
            assert not rel.startswith("work/") and "__pycache__" not in rel and not rel.endswith(".blend1"), rel
            lines.append(f"{digest(path)}  {rel}")
    (PACKAGE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files", "added", receipt["triangles"], "gaps", len(gaps), "frames",
          {k: len(v["frames"]) for k, v in renders.items() if isinstance(v, dict) and "frames" in v}, "sheets", len(sheets))


if __name__ == "__main__":
    main()
