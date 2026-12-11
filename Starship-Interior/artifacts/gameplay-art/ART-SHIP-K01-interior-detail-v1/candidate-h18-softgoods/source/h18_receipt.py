"""Writes receipt.json and SHA256SUMS.txt from what is on disk.

python -B h18_receipt.py

Refuses to write if the library, the change list, the check and the pictures do not belong together.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PACKAGE = Path(__file__).resolve().parents[1]
TICKET = "ZG-K01-HAB-H18-SOFTGOODS"
BASELINE = "c5b9481e47a8128f04aced5495b5fd1bd7c39e87c90e2b3873fdafb86895b1d4"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf8"))


def main():
    library = PACKAGE / "K01-HAB-H18-softgoods.blend"
    ident = digest(library)
    change, check, gaps = load("changes-h18.json"), load("check.json"), load("source/known-gaps.json")
    assert change["ticket"] == TICKET and change["installed"] is False
    assert change["librarySHA256"] == check["librarySHA256"] == ident, "library, changes and check differ"
    assert change["baseline"]["modelSHA256"] == BASELINE
    assert not check["fails"] and not check["crossings"], (check["fails"], check["crossings"])
    assert "H18 CHECK PASSED" in (PACKAGE / "logs/check.log").read_text(encoding="utf8", errors="replace")
    for name, sha in change["inputs"].items():
        assert digest(PACKAGE / name) == sha, name
    dry = (PACKAGE / "logs/append-dry-run.log").read_text(encoding="utf8", errors="replace")
    assert "baseline not saved" in dry

    renders = {}
    for folder in ("renders/before", "renders/after", "renders/clay", "renders/sheet-in-twill/after"):
        record = load(folder + "/frames.json")
        assert record["librarySHA256"] == ident, f"{folder} pictures were made from another library"
        for name, frame in record["frames"].items():
            assert digest(PACKAGE / folder / (name + ".png")) == frame["sha256"], (folder, name)
        on_disk = sorted(p.stem for p in (PACKAGE / folder).glob("*.png"))
        assert on_disk == sorted(record["frames"]), (folder, on_disk)
        renders[folder] = dict(frames=sorted(record["frames"]), renderer=record["renderer"])
    sheets = load("renders/compare/sheets.json")
    for sheet in sheets:
        assert (PACKAGE / sheet["sheet"]).is_file(), sheet["sheet"]
        for panel in sheet["panels"]:
            if not panel["file"].startswith("Starship-Unreal-Lab"):
                assert digest(PACKAGE / panel["file"]) == panel["sha256"], panel["file"]
    renders["renders/compare"] = dict(
        sheets=[s["sheet"] for s in sheets],
        clientFramesCropped=sorted({p["file"].replace("\\", "/") + " sha256 " + p["sha256"]
                                    for s in sheets for p in s["panels"] if p["file"].startswith("Starship-Unreal-Lab")}))
    renders["note"] = ("author CPU previews, author lights, surroundings are client readback parts and the baseline objects in the "
                       "berth box; the client frames in the comparison sheets are the main developer's captures of the baseline "
                       "bedding, cropped and not edited; no picture here shows H18 in the client")

    duvet, pillow, sheet, curtain = check["duvet"], check["pillow"], check["sheet"], check["curtain"]
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
        installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was opened read-only twice "
                      "(survey, append dry run) and never saved; its hash is unchanged. Every measurement is offline.",
        library=library.name, librarySHA256=ident, collection=change["collection"], frame=change["frame"],
        baseline=change["baseline"],
        deleteOldObjects=change["delete"], keepUntouched=change["keep"],
        appendNewObjects=change["append"], materialMap=change["materialMap"], rows=change["changes"],
        triangles=change["triangles"],
        howToAppend=dict(script="source/h18_append.py", call="append_h18(package_dir, parts, collection)",
                         does="removes the four old objects and their rows, appends the library objects at their stored world "
                              "coordinates, points them at the session's finishes of the same name, adds four rows; saves nothing",
                         dryRunLog="logs/append-dry-run.log"),
        completed=[
            "duvet rebuilt as a draped quilt: cloth-solved hang over the aisle side and foot, rounded soft corner in place of the hard foot fold, "
            "two-layer binding, quilting ditches on the plaid lines, loft between them",
            "pillow rebuilt as a pressure-filled bag settled on the sheet: flattened underside, head dent, hemmed open end with a visible insert",
            "fitted sheet added (the baseline had none): follows the measured mattress, gathered pleats at the four corners, elastic casing above the bed-base rim",
            "contacts measured against the client readback of the mattress, bed base, wall pad and the kept curtain; no crossings among 48 readback parts, "
            "154 kept baseline objects and the four new objects",
            "append library with only the four replacement objects, original world coordinates, UV layer 'Surface', existing finish names",
            "append helper dry-run on the baseline without saving; rebuild scripts; author previews before/after/clay at 1920x1080 and original-size comparison sheets",
        ],
        measured=dict(
            sheet=dict(distanceToMattressCm=sheet["vertexDistanceToMattress"], hemZ=sheet["hemZ"], hemAboveBedBaseRimCm=sheet["hemAboveRim"],
                       boundsMin=check["integrity"]["H18 | Sleep | fitted sheet"]["boundsMin"],
                       boundsMax=check["integrity"]["H18 | Sleep | fitted sheet"]["boundsMax"]),
            pillow=dict(undersideGapToSheetCm=pillow["undersideGapToSheet"], shareOfUndersideWithin0p5cm=pillow["shareOfUndersideWithin0p5"],
                        heightAboveSheetCm=pillow["heightAboveSheet"], planCm=pillow["planCm"],
                        boundsMin=check["integrity"]["H18 | Sleep | pillowcase"]["boundsMin"],
                        boundsMax=check["integrity"]["H18 | Sleep | pillowcase"]["boundsMax"],
                        boundsDeltaVsOld=dict(min=pillow["boundsDeltaMin"], max=pillow["boundsDeltaMax"]), rest=pillow["rest"]),
            duvet=dict(undersideGapToSheetWhereLyingCm=duvet["undersideGapToSheetWhereLying"], shareLyingWithin0p5cm=duvet["shareLyingWithin0p5"],
                       aisleHangGapToMattressSideCm=duvet["aisleHangGapToMattressSide"], footHangGapToMattressEndCm=duvet["footHangGapToMattressEnd"],
                       aisleHangLeanFromVerticalDeg=duvet["aisleHangLeanFromVerticalDeg"], hemZ=duvet["hemZ"],
                       hemAboveBedBaseRimCm=duvet["hemAboveBedBaseRim"], thicknessCm=duvet["thicknessCm"], strainPercent=duvet["strainPercent"],
                       bendBetweenNeighbourFacesDeg=duvet["bendBetweenNeighbourFacesDeg"], clearanceUnderWallPadCm=duvet["clearanceUnderWallPad"],
                       boundsMin=check["integrity"]["H18 | Sleep | duvet"]["boundsMin"], boundsMax=check["integrity"]["H18 | Sleep | duvet"]["boundsMax"],
                       boundsDeltaVsOld=dict(min=duvet["boundsDeltaMin"], max=duvet["boundsDeltaMax"]),
                       plaidLinesX=duvet["plaidLinesX"], plaidLinesY=duvet["plaidLinesY"], rest=duvet["rest"]),
            curtainKept=curtain,
            duvetHemTurning=dict(log="logs/hem.log", script="source/h18_hem.py",
                                 lines=[line.strip() for line in (PACKAGE / "logs/hem.log").read_text(encoding="utf-8-sig", errors="replace").splitlines() if line.strip()]),
            gravity="solved with gravity along -Z of the ship frame; hangs lean " + str(duvet["aisleHangLeanFromVerticalDeg"]["median"]) +
                    " deg (median) from vertical where they rest against the mattress side"),
        checks=dict(file="check.json", log="logs/check.log", passed=True, crossings=check["crossings"], testedAgainst=check["testedAgainst"],
                    inventory=check["inventory"],
                    integrity={k: {kk: v[kk] for kk in ("material", "uvLayers", "triangles", "nonManifoldEdges", "looseVertices", "volumeCm3",
                                                        "identityTransform", "uvWithin10pctOfRepeat")} for k, v in check["integrity"].items()}),
        unchanged=["bed base, mattress, wall pad, shelf and books, lamp panel", "curtain and its hardware", "all collision", "every finish and texture"],
        renders=renders,
        knownGaps=gaps)
    (PACKAGE / "receipt.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False), encoding="utf-8")

    lines = []
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rel = path.relative_to(PACKAGE).as_posix()
            assert not rel.startswith("work/") and "__pycache__" not in rel and not rel.endswith(".blend1"), rel
            lines.append(f"{digest(path)}  {rel}")
    (PACKAGE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files; triangles", receipt["triangles"], "gaps", len(gaps), "frames",
          {k: len(v["frames"]) for k, v in renders.items() if isinstance(v, dict) and "frames" in v}, "sheets", len(sheets))


if __name__ == "__main__":
    main()
