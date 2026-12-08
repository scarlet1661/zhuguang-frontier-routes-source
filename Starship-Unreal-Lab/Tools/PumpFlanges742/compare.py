"""Compare B2 to the released pump using the same seed, binary, repair and extraction cameras."""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/PumpFlanges742"
BASE = OUT.parent / "PumpShoulder741/normal/shipping"
ART = OUT / "comparison"
sys.path.insert(0, str(LAB / "Tools"))
from PumpMount739.compare import pair, digest, read

sys.path.insert(0, str(LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-casing-p1/source"))
from fbx_raw import model_mesh


@lru_cache
def triangles(path, node):
    m = model_mesh(str(path), node)
    return (np.asarray(m["vertices"]) * [100, -100, 100])[np.asarray(m["polygons"])]


def clearance():
    # Geometry lies in ship cm after applying the part origin. Compare the actual
    # triangle bounds of the whole rotating wheel to a box around the right assembly.
    rows = read(OUT / "geometry.json")["parts"]
    sides = {"left": [], "right": []}
    for row in rows.values():
        path = OUT / "fbx" / row["lods"][0]["file"]
        sides[row["side"]].append(triangles(path, path.stem) + row["originCm"])
    boxes = {}
    for side, pieces in sides.items():
        vertices = np.concatenate(pieces).reshape(-1, 3)
        boxes[side] = (vertices.min(0), vertices.max(0))
    neck = Path(read(OUT.parent / "PumpShoulder741/neck-r2/geometry.json")["lods"][0]["file"])
    case_x = triangles(neck, neck.stem)[:, :, 0] - 860.
    axial = [case_x.min() - boxes["left"][1][0], boxes["right"][0][0] - case_x.max()]
    assert min(axial) > 0.
    wheel = OUT.parent / "PumpHandwheel739"
    fit = read(wheel / "fit.json")
    origin = np.asarray(fit["centerShipCm"])
    names = ("rim", "hubAndSpokes", "fixedGland")
    meshes = [(LAB / "SourceData/FBX/batch_009.fbx", fit["existingRim"])]
    for name in ("SM_K01_C02_HandwheelB", "SM_K01_C02_ValveGlandB"):
        meshes.append((wheel / (name + ".fbx"), name))
    lower = {}
    for label, (path, node) in zip(names, meshes):
        tri = triangles(path, node)
        low = tri.min(axis=1)
        high = tri.max(axis=1)
        if label != "fixedGland":
            # Bound each triangle over a full turn, including the actual 45° travel.
            radius = np.hypot(tri[:, :, 0], tri[:, :, 2]).max(axis=1)
            low[:, 0] = low[:, 2] = -radius
            high[:, 0] = high[:, 2] = radius
        gap = np.maximum(np.maximum(low + origin - boxes["right"][1],
                                    boxes["right"][0] - (high + origin)), 0)
        d = float(np.linalg.norm(gap, axis=1).min())
        assert d > 0., label
        lower[label] = round(d, 3)
    return dict(casingAxialLowerBoundCm=dict(zip(sides, (round(float(x), 3) for x in axial))),
                rightWheelClearanceLowerBoundsCm=lower)


def compare_pose(name, h, old, new, folders):
    paths = [d / name for d in folders]
    shas = [digest(p) for p in paths]
    assert shas == [rec["images"][name] for rec in (old, new)]
    imgs = [Image.open(p).convert("RGB") for p in paths]
    assert all(im.size == (h * 16 // 9, h) for im in imgs)
    close = name == "pump-withdraw.png"
    rois = [(460, 322, 572, 473), (983, 380, 1135, 588)] if close else [(521, 280, 594, 371), (795, 307, 868, 414)]
    def scaled(rect):
        return tuple(round(n * h / 720) for n in rect)
    counts = {}
    for side, rect in zip(("left", "right"), rois):
        a, b = [np.asarray(im.crop(scaled(rect)), dtype=np.int16) for im in imgs]
        counts[side] = int((np.abs(a - b).max(axis=2) > 12).sum())
        assert counts[side] > 0, (side, name, h)
    green = (623, 474, 731, 493) if close else (615, 348, 681, 370)
    med = [np.median(np.asarray(im.crop(scaled(green))).reshape(-1, 3), axis=0).tolist() for im in imgs]
    assert max(abs(a-b) for a,b in zip(*med)) <= 3, (name, h, med)
    labels = ["调整前", "B2 隔离样件"]
    if h == 720 and not close:
        pair([im.crop((508, 251, 956, 451)) for im in imgs], labels, ART / "service-720.png")
    if h == 1080 and close:
        for side, rect in [("left", (655, 463, 941, 741)), ("right", (1436, 550, 1764, 888))]:
            pair([im.crop(rect) for im in imgs], labels, ART / (side + "-detail-1080.png"))
    return dict(originalAndB2Sha256=shas, regionDeltaAbove12=counts, centerPaintMedianRGB=med)


def main():
    ART.mkdir(exist_ok=True)
    geo = clearance()
    (ART / "clearance.json").write_text(json.dumps(geo, indent=2) + "\n", encoding="utf8")
    if "--geometry" in sys.argv:
        print(geo)
        return
    native = read(OUT / "reopen.json")
    assert native == read(OUT / "import.json") and len(native) == 14
    assert read(OUT / "host-restored.json")["canonicalUnchanged"]
    report = dict(testOnly=True, desktopVersion=741, clearance=geo, captures={})
    for h in (720, 1080):
        before, after = (BASE / str(h), OUT / "shipping" / str(h))
        old, new = [read(folder / "captures.json") for folder in (before, after)]
        assert new["testOnly"] and new["clientSha256"] == old["clientSha256"]
        assert old["samples"] == new["samples"] and digest(before / "crew-seed.json") == digest(after / "crew-seed.json")
        action = read(after / "phase-110.json")
        assert action["passed"] and action["actualPackagedClient"] and action["presentationMetrics"]["normalEntry"]
        assert not any(action[k] for k in ("personalSaveAccessed", "nativeWindow", "osInput"))
        check = {entry["name"]: entry["pass"] for entry in action["checks"]}
        assert check["C02 wheel turns 45 degrees and gland stays on the pipe"]
        fixed = read(after / "repaired.json")
        def installs(folder, name):
            return [row for row in read(folder / name)["economy"]["ledger"] if row.get("kind") == "pump_install"]
        assert fixed["voyage"]["event"] == "pump" and fixed["voyage"]["resolved"]
        assert len(installs(after, "repaired.json")) - len(installs(after, "stocked.json")) == 1
        assert installs(before, "repaired.json") == installs(after, "repaired.json")
        views = {name: compare_pose(name, h, old, new, (before, after))
                 for name in ("pump-ready.png", "pump-withdraw.png")}
        report["captures"][str(h)] = dict(views=views, client=new["clientSha256"], sameSeedAndCamera=True,
                                          handwheelDegrees=45, coolingRecovered=True, newPumpInstallEntries=1)
    (ART / "review.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(geo, "Compared two real Shipping views at each resolution.")


if __name__ == "__main__":
    main()
