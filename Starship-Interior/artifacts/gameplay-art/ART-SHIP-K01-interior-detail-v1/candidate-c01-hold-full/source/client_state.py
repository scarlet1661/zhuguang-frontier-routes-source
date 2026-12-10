"""What the client shows today that import-manifest.json (MAIN-124) does not: client-state.json.

python -B client_state.py <x0> <x1>          (reads Starship-Unreal-Lab, writes only into this package)

The client never adds habitat furniture as new objects: later installs re-model manifest parts in place
(same part id, new mesh, shipped as override paks). Their editable sources are mostly gone, but every
install left a receipt (geometry.json: pivot + bounds per part). This script collects

* parts   - every manifest part of the X range whose mesh was replaced (all receipts found, oldest to
            newest, and the union of their boxes with the manifest box), parts the runtime hides, and parts
            the installed flight deck retires;
* zones   - volumes that are not manifest parts: meshes spawned by code, door swings of the galley
            appliances, the star projection on the berth ceiling, the installed flight-deck modules.

New parts may not be fixed to a listed part (its real shape is unknown here) and may not enter a listed
box. The boxes are conservative: a replaced part that was joined out of many pieces has one large box.
"""
import json
import re
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
LAB = HERE.parents[5] / "Starship-Unreal-Lab"
EVID = LAB / "Automation/Evidence"
RUNTIME = "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/"

ZONES = [
    dict(name="star projection on the berth ceiling", kind="surface kept bare",
         lo=[148.0, -312.0, 250.5], hi=[285.0, -153.0, 256.0],
         source="Automation/Evidence/K01BeddingStudy/shelf-and-ceiling-a/optics.json (receiver part_02253, centre "
                "216.3 / -233.4 / 255, axisU about +Y) and projection-focus/plate.json (span 145 x 120 cm): the star map "
                "is drawn in the emissive channel of the ceiling plate's own material, so nothing may cover that plate here"),
    dict(name="spares bench: service worktop, display drawer, rails, hose and stock core", kind="spawned by code",
         lo=[-176.0, 175.0, 78.0], hi=[-115.0, 296.0, 131.0],
         source=RUNTIME + "WayfarerPumpCorePresentation.cpp lines 16-18 and 73-99: Rack(-145,255,96), "
                "DrawerMount(-154.85,236.12,93.66), worktop swapped into part_02652; meshes not readable here, box is "
                "the worktop box of the manifest grown by the drawer pull toward the aisle"),
    dict(name="galley fridge leaf swing", kind="moving",
         lo=[-191.0, -234.0, 44.0], hi=[-116.0, -158.0, 153.0],
         source=RUNTIME + "WayfarerBunkPresentation.cpp line 106: hinge (-153.7,-196.45,46.4), vertical axis, 88 deg; "
                "leaf box from galley/model/geometry.json component B02"),
    dict(name="galley oven door fold-down", kind="moving",
         lo=[-137.0, -264.0, 19.0], hi=[-66.0, -127.0, 89.0],
         source=RUNTIME + "WayfarerBunkPresentation.cpp line 108: hinge (-101.7,-195.7,21.0), fore-aft axis, 87 deg; "
                "door box from component B05 (height 67 cm)"),
    dict(name="starboard serving cabinet door swing", kind="moving",
         lo=[317.0, 136.0, 5.0], hi=[397.0, 215.0, 83.0],
         source=RUNTIME + "WayfarerBunkPresentation.cpp line 110: hinge (388.4,208.2,6.0), vertical axis, 84 deg; "
                "door box from handle-curve/model/geometry.json part_01362"),
    dict(name="installed flight deck (K01HelmNative modules, R34)", kind="other package",
         lo=[453.0, -400.0, -50.0], hi=[1000.0, 400.0, 400.0],
         source="Content/Vessels/K01/flightdeck.json modules (58 meshes, X 438..922 per "
                "Automation/Evidence/K01HelmIntegration/native-r34/source-map.json); the habitat order stops at the "
                "aft face of the flight-deck door frame"),
]
HIDDEN = {  # runtime hides
    "part_00204": "WayfarerBunkPresentation.cpp lines 32-34 (hidden once the bunk doors are mounted)",
    "part_00205": "same", "part_01401": "same", "part_01402": "same", "part_01403": "same", "part_01404": "same",
    "part_01405": "same", "part_01406": "same", "part_01407": "same", "part_01408": "same",
    "part_02651": "WayfarerCabinPresentation.cpp line 174 (hidden when the pump core is set up)",
    "part_02652": "WayfarerPumpCorePresentation.cpp line 83 (mesh swapped for the service worktop)",
}


def main():
    x0, x1 = float(sys.argv[1]), float(sys.argv[2])
    manifest = json.loads((LAB / "SourceData/import-manifest.json").read_text(encoding="utf8"))
    rows = {r["id"]: r for kind in ("parts", "labels") for r in manifest[kind]}
    parts = {}
    receipts = 0
    for path in sorted(EVID.rglob("geometry.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        assets = doc.get("assets") if isinstance(doc, dict) else None
        if not isinstance(assets, dict):
            continue
        for pid, a in assets.items():
            if pid not in rows or not isinstance(a, dict) or "bounds" not in a or "pivot" not in a:
                continue
            lo = [a["pivot"][i] + a["bounds"][0][i] for i in range(3)]
            hi = [a["pivot"][i] + a["bounds"][1][i] for i in range(3)]
            parts.setdefault(pid, []).append(dict(
                receipt=path.relative_to(LAB).as_posix(), written=time.strftime("%Y-%m-%d %H:%M", time.localtime(path.stat().st_mtime)),
                stamp=path.stat().st_mtime, lo=[round(v, 2) for v in lo], hi=[round(v, 2) for v in hi], triangles=a.get("triangles")))
            receipts += 1
    out = {}
    for pid, items in parts.items():
        row = rows[pid]
        items.sort(key=lambda r: r["stamp"])
        lo = [min([r["lo"][i] for r in items] + [row["boundsMin"][i]]) for i in range(3)]
        hi = [max([r["hi"][i] for r in items] + [row["boundsMax"][i]]) for i in range(3)]
        if hi[0] < x0 or lo[0] > x1:
            continue
        for r in items:
            del r["stamp"]
        out[pid] = dict(state="replaced", name=row["name"], manifestMin=row["boundsMin"], manifestMax=row["boundsMax"],
                        keepOutMin=[round(v, 2) for v in lo], keepOutMax=[round(v, 2) for v in hi],
                        latestReceipt=items[-1], receipts=len(items), allReceipts=[r["receipt"] for r in items])
    for pid, why in HIDDEN.items():
        row = rows.get(pid)
        if row and not (row["boundsMax"][0] < x0 or row["boundsMin"][0] > x1) and pid not in out:
            out[pid] = dict(state="hidden or swapped by code", name=row["name"], manifestMin=row["boundsMin"],
                            manifestMax=row["boundsMax"], keepOutMin=row["boundsMin"], keepOutMax=row["boundsMax"], source=why)
    deck = json.loads((LAB / "Content/Vessels/K01/flightdeck.json").read_text(encoding="utf-8-sig"))
    retired = 0
    for pid in deck["retire"]:
        row = rows.get(pid)
        if row and not (row["boundsMax"][0] < x0 or row["boundsMin"][0] > x1) and pid not in out:
            out[pid] = dict(state="retired by the installed flight deck", name=row["name"], manifestMin=row["boundsMin"],
                            manifestMax=row["boundsMax"], keepOutMin=row["boundsMin"], keepOutMax=row["boundsMax"],
                            source="Content/Vessels/K01/flightdeck.json retire")
            retired += 1
    # labels the runtime hides or rewrites: read the ids named in the sign tables, mark only those in range
    hidden_labels = set()
    for name in ("WayfarerFreightArt.h", "WayfarerSigns226.inl", "WayfarerCabinPresentation.cpp"):
        for path in (LAB / "Plugins/WayfarerRuntime/Source").rglob(name):
            hidden_labels |= set(re.findall(r"text_part_\d+", path.read_text(encoding="utf-8", errors="replace")))
    labels = 0
    for pid in sorted(hidden_labels):
        row = rows.get(pid)
        if row and not (row["boundsMax"][0] < x0 or row["boundsMin"][0] > x1) and pid not in out:
            out[pid] = dict(state="label named in the runtime sign tables (may be hidden or rewritten)", name=row["name"],
                            manifestMin=row["boundsMin"], manifestMax=row["boundsMax"], keepOutMin=row["boundsMin"],
                            keepOutMax=row["boundsMax"], source="WayfarerFreightArt.h / WayfarerSigns226.inl / WayfarerCabinPresentation.cpp")
            labels += 1
    extra = PKG / "source" / "zones.json"            # zones of this bay, written by the author with their sources
    zones = [z for z in ZONES + (json.loads(extra.read_text(encoding="utf-8")) if extra.is_file() else [])
             if not (z["hi"][0] < x0 or z["lo"][0] > x1)]
    doc = dict(
        frame="ship cm, +X nose, +Y starboard, Z up", xRange=[x0, x1], manifestVersion=manifest.get("version"),
        how="parts: union of the manifest box and every receipt box found for that part id (which receipt is live in the "
            "client was not established part by part, so all of them are kept out); zones: see each source",
        counts=dict(replaced=sum(1 for v in out.values() if v["state"] == "replaced"), receiptsRead=receipts,
                    hiddenOrSwapped=sum(1 for v in out.values() if v["state"].startswith("hidden")), retiredByFlightDeck=retired,
                    labels=labels, zones=len(zones)),
        notFound="editable sources (.blend / .fbx) of the galley-dining, bunk, bedding and locker installs; the cooked paks "
                 "were not opened. A current-mesh export from the editor would replace these boxes with real shapes.",
        parts=dict(sorted(out.items())), zones=zones)
    (PKG / "client-state.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("CLIENT STATE", doc["counts"])


main()
