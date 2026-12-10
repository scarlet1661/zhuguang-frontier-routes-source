"""Trial of R32 with the footwell light-function box widened to 90 cm across the ship (native-r32f).

Carry the cooked R29b native cockpit to the author's add-only R32 windscreen and deck rework.

Base is native-r29b (source 335531a4...), the scene R32 was rebuilt on. R32 replaces R31: native-r31
(built on native-r29) is neither read nor written here. Frozen inputs come from r32_intake.py.
"""
import argparse
import ctypes
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
TOOLS = LAB / "Tools"
sys.path[:0] = [str(HERE.parent / "native"), str(HERE.parent), str(TOOLS)]
import reimport_modules as reimport
import r24_native_revision as revisions
from Workflow.builds import digest, load, safe, write
from Workflow.resource_budget import acceptance_session, reserve, sample
from World277.owned import Owned

detail = reimport.detail
EVIDENCE = detail.EVIDENCE
BASE = EVIDENCE / "native-r29b"
# Footwell mask trials. The reopen readback only accepts native-rNN[a-z] folder names, so each trial gets a letter.
TRIALS = {"f": dict(K01_FOOTWELL_HALF_Y="90"), "g": dict(K01_FOOTWELL_HALF_Y="72"),
          "h": dict(K01_FOOTWELL_HALF_Y="55", K01_FOOTWELL_FLOOR="90,41"),
          "i": dict(K01_FOOTWELL_HALF_Y="55", K01_FOOTWELL_FLOOR="90,41,31,8"),
          "j": dict(K01_FOOTWELL_HALF_Y="55", K01_FOOTWELL_FLOOR="90,41,31,8"),  # j repeats i: capture-variation baseline
          # k is i photographed from the R33 round's camera table: the "before" side for R33's new views.
          "k": dict(K01_FOOTWELL_HALF_Y="55", K01_FOOTWELL_FLOOR="90,41,31,8")}
TRIAL = os.environ.get("K01_FOOTWELL_TRIAL", "f")
os.environ.pop("K01_FOOTWELL_FLOOR", None)
os.environ.update(TRIALS[TRIAL])
OUT = EVIDENCE / ("native-r32" + TRIAL)
FOOTWELL = ("Materials", "M_K01_FootwellWindowTransmission")
SOURCE = LAB / "Automation/Evidence/K01HelmOffline/R32/K01-R32.blend"
ASSEMBLY = SOURCE.with_name("assembly-A.json")
CHANGES = SOURCE.with_name("changes-r32.json")
CHECK = SOURCE.with_name("check.json")
NORMAL = LAB / "Automation/Evidence/IntegratedDeparture/normal-r22"
PART = OUT / "detail"
CONFIG = "WayfarerCandidate/Content/Vessels/K01/flightdeck.json"
PAKS = "WayfarerCandidate/Content/Paks/"
EXE = "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
STOP = LAB / "Automation/stop-shipping-acceptance"
REFERENCE = SOURCE.with_name("cameras.json")  # camera table written with the source, no renders needed
if TRIAL == "k":  # written by hand from R33/cameras.json with this source's hash; see the handoff page
    REFERENCE = SOURCE.with_name("cameras-r33-views.json")
BASE_SOURCE = "335531a4aea11830892d9eeb262a0b6e5e49fdbc9dbdfd558d0ad9a51466e3b1"
guard = importlib.import_module("Verify-ShippingRuntime")
UV_TOLERANCE = 2 ** -16


def check(value, message):
    if not value:
        raise ValueError(message)


def triangle_arrays(geo, record):
    """Every triangle corner's exported attributes, independent of native material grouping."""
    rows = []
    materials = []
    for finish, start, count in record["primitiveRanges"]:
        if not count:
            continue
        primitive = geo.primitives[(record["module"], finish)]
        index = geo.array(primitive["indices"]).ravel()[3 * start:3 * (start + count)].reshape(-1, 3)
        columns = {key: geo.array(accessor) for key, accessor in primitive["attributes"].items()}
        for triangle in index:
            corner = []
            for vertex in triangle:
                corner.append(b"".join(columns[key][vertex].tobytes() for key in sorted(columns)))
            rows.append(b"".join(corner))
            materials.append(finish)
    return rows, materials


def object_signatures(geo, record):
    rows, materials = triangle_arrays(geo, record)
    geometry = hashlib.sha256(b"".join(sorted(rows))).hexdigest()
    assignment = hashlib.sha256(b"".join(g + b"\0" + m.encode() for g, m in sorted(zip(rows, materials)))).hexdigest()
    return geometry, assignment


def restore_roundoff_uvs(before, after, originals, fixes, names, path):
    """Restore exact installed UV bytes where Blender's save/load only rounded TEXCOORD_0."""
    restored = []
    after.binary = bytearray(after.binary)
    for name in sorted(names):
        left, right = originals[name], fixes[name]
        largest = 0.0
        for (a, start, size), (b, target, target_size) in zip(
                sorted(left["primitiveRanges"]), sorted(right["primitiveRanges"]), strict=True):
            check((a, size) == (b, target_size), ("Unexpected material partition", name))
            p = before.primitives[(left["module"], a)]
            q = after.primitives[(right["module"], b)]
            check(p["attributes"].keys() == q["attributes"].keys(), ("Attribute set changed", name))
            i = before.array(p["indices"]).ravel()[3 * start:3 * (start + size)]
            j = after.array(q["indices"]).ravel()[3 * target:3 * (target + size)]
            check(np.array_equal(before.array(p["attributes"]["POSITION"])[i],
                                 after.array(q["attributes"]["POSITION"])[j]), ("Positions changed", name))
            check(np.array_equal(before.array(p["attributes"]["NORMAL"])[i],
                                 after.array(q["attributes"]["NORMAL"])[j]), ("Normals changed", name))
            original = before.array(p["attributes"]["TEXCOORD_0"])[i]
            values = after.array(q["attributes"]["TEXCOORD_0"])
            difference = float(np.abs(original - values[j]).max()) if len(j) else 0.0
            largest = max(largest, difference)
            if difference:
                check(difference <= UV_TOLERANCE, ("UV change exceeds float roundoff", name, difference))
                values[np.unique(j)] = original.reshape(-1, 2)[
                    np.unique(j, return_index=True)[1]]
        restored.append(dict(object=name, maxUVAbsoluteDelta=largest))
    with path.open("r+b") as stream:
        stream.seek(12)
        stream.seek(28 + struct.unpack("<I", stream.read(4))[0])
        stream.write(after.binary)
    return restored


def preflight():
    safe(OUT, LAB)
    check(not STOP.exists() and guard.normal_token(guard.kernel.GetCurrentProcess()), "Stop or elevated runner")
    cooked = load(BASE / "cooked.json")
    check(cooked["source"] == BASE_SOURCE, "R29b base source differs")
    check(load(BASE / "reimport-verified.json")["geometry"] == digest(BASE / "K01-helm.glb")
          == cooked["glbSHA256"], "R29b base geometry differs")
    for name, row in cooked["patch"].items():
        check(digest(BASE / "cooked_patch" / name) == row["sha256"], name)
    installed = load(NORMAL / "installed.json")
    stage = load(NORMAL / "static.json")
    check(installed["installed"] and stage["hashes"] == installed["hashes"], "R22 desktop selection differs")
    desktop = {key: installed["hashes"][key] for key in [EXE, CONFIG, *(PAKS + n for n in cooked["patch"])]}
    for key, expected in desktop.items():
        check(digest(Path(installed["target"]) / key) == expected
              and digest(Path(stage["root"]) / key) == expected, key)
    files = [p for p in (BASE / "host/Content/K01HelmNative").rglob("*.uasset")]
    check(len(files) == cooked["cookedAssets"], "Incomplete R29b native host")
    inventory = {k: sum(p.stat().st_size for p in (BASE / k).rglob("*") if p.is_file())
                 for k in ("host/Content", "host/Saved/Cooked", "textures", "cooked_patch")}
    free = shutil.disk_usage(BASE).free
    check(free > 4 * sum(inventory.values()), "Insufficient peak disk headroom")
    check(digest(SOURCE) == load(ASSEMBLY)["sha256"] == load(CHANGES)["sha256"], "R32 source identities differ")
    assembly = load(ASSEMBLY)
    check(assembly["variant"] == "A" and Path(assembly["source"]).resolve(strict=True) == SOURCE
          and assembly["baseSourceSHA256"] == BASE_SOURCE
          and Path(assembly["baseSource"]).resolve(strict=True) == (SOURCE.parent.parent / "R29b/K01-R29b.blend"), "R32 assembly is not for the cooked R29b base")
    check(digest(SOURCE.parent.parent / "R29b/K01-R29b.blend") == BASE_SOURCE, "R29b editable base differs")
    return dict(nativeAssets=len(files), modules=cooked["modules"], bytes=inventory, free=free,
                availableMemoryAndCommit=sample(), desktopR22FiveSHA256=desktop, normalToken=True)


def export_modules():
    proof = load(ASSEMBLY)
    assembly_hash = digest(ASSEMBLY)
    check(proof["variant"] == "A" and Path(proof["source"]).resolve(strict=True) == SOURCE
          and digest(SOURCE) == proof["sha256"] and proof["source"] == str(SOURCE), "The assembly is not for this R32 scene")
    if not (OUT / "detail-baseline.json").exists():
        detail.clone(BASE, OUT)
    check(load(OUT / "detail-baseline.json")["glb"] == digest(BASE / "K01-helm.glb"), "Invalid private working copy")
    changes = load(CHANGES)
    selected = {row["module"] for row in changes["changes"]}
    if PART.exists():
        exported = load(PART / "source-map.json")
        check(exported["sha256"] == digest(SOURCE)
              and {row["name"] for row in load(PART / "runtime.json")["modules"]} == selected,
              "A previous R32 module export belongs to another source")
        check(digest(ASSEMBLY) == assembly_hash, "Assembly changed during the pending export")
        return changes, selected
    (OUT / "logs").mkdir(exist_ok=True)
    with (OUT / "logs/module-repair-export.log").open("w", encoding="utf8") as log:
        subprocess.run([detail.BLENDER, "-b", SOURCE, "-t", "4", "--python-exit-code", "1", "-P",
                        detail.TOOLS / "export_repaired_modules.py", "--", PART], cwd=detail.LAB,
                       env={**os.environ, "K01_REPAIR_MANIFEST": str(CHANGES),
                            "K01_REPAIR_BASEMAP": str(BASE / "source-map.json")},
                       stdout=log, stderr=subprocess.STDOUT, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    runtime = load(PART / "runtime.json")
    check({row["name"] for row in runtime["modules"]} == selected, "Exported module set differs from changes")
    check(digest(ASSEMBLY) == assembly_hash and digest(SOURCE) == proof["sha256"], "Source changed during export")
    return changes, selected


def analyse(changes, selected):
    before = {o["object"]: o for o in load(BASE / "source-map.json")["objects"] if o["module"] in selected}
    after = {o["object"]: o for o in load(PART / "source-map.json")["objects"]}
    check({o["module"] for o in after.values()} == selected, "Unexpected exported object module")
    old, new = reimport.Geometry(BASE), reimport.Geometry(PART)
    added = {row["object"] for row in changes["changes"] if row["action"] == "add"}
    edited = {row["object"] for row in changes["changes"] if row["action"] != "add"}
    check(set(after) - set(before) == added, "Added object set differs from changes")
    check(set(before) - set(after) == set(), "An installed R29b object disappeared")
    slots = changes["slots"]
    check(edited == set(slots), "Every edited object needs recorded material slots, and only those")
    # Compare every untouched attribute before deciding whether the save only rounded UVs.
    mismatch = {name for name in before
                if object_signatures(new, after[name])[0] != object_signatures(old, before[name])[0]}
    # Positions and normals are exact; only TEXCOORD_0 may carry float roundoff. Prove before restoring.
    candidates = set()
    for name in mismatch:
        left, right = before[name], after[name]
        tolerance_ok = True
        for (a, start, size), (b, target, target_size) in zip(
                sorted(left["primitiveRanges"]), sorted(right["primitiveRanges"]), strict=True):
            if (a, size) != (b, target_size):
                tolerance_ok = False
                break
            p = old.primitives[(left["module"], a)]
            q = new.primitives[(right["module"], b)]
            i = old.array(p["indices"]).ravel()[3 * start:3 * (start + size)]
            j = new.array(q["indices"]).ravel()[3 * target:3 * (target + size)]
            if not (np.array_equal(old.array(p["attributes"]["POSITION"])[i],
                                   new.array(q["attributes"]["POSITION"])[j])
                    and np.array_equal(old.array(p["attributes"]["NORMAL"])[i],
                                       new.array(q["attributes"]["NORMAL"])[j])):
                tolerance_ok = False
                break
            difference = float(np.abs(old.array(p["attributes"]["TEXCOORD_0"])[i]
                                        - new.array(q["attributes"]["TEXCOORD_0"])[j]).max())
            if difference > UV_TOLERANCE:
                tolerance_ok = False
                break
        if tolerance_ok:
            candidates.add(name)
        else:
            raise ValueError(("Geometry change exceeds UV float roundoff", name))
    restored = restore_roundoff_uvs(old, new, before, after, candidates, PART / "K01-helm.glb") if candidates else []
    reimport.measure(PART)
    new = reimport.Geometry(PART)
    signatures = {name: object_signatures(new, after[name]) for name in after}
    changed_geometry = [name for name in before if signatures[name][0] != object_signatures(old, before[name])[0]]
    check(not changed_geometry, ("Material pass changed installed geometry", changed_geometry[:10]))
    assignment_changed = [name for name in before
                          if signatures[name][1] != object_signatures(old, before[name])[1]]
    check(set(assignment_changed) <= edited, "An unlisted object changed material assignment")
    slot_only = sorted(edited - set(assignment_changed))
    added_materials = set()
    for name in added:
        added_materials |= {finish for finish, _, count in after[name]["primitiveRanges"] if count}
        check(after[name]["primitiveRanges"], ("New part has no material faces", name))
    for name in edited:
        used = {finish for finish, _, count in after[name]["primitiveRanges"] if count}
        if name in slots:
            check(used <= set(slots[name]["after"]), ("New material slot name", name, used - set(slots[name]["after"])))
            if "before" in slots[name]:
                old_used = {finish for finish, _, count in before[name]["primitiveRanges"] if count}
                check(old_used <= set(slots[name]["before"]), ("Old material slot name", name))
        else:
            # R26 only redistributes existing finishes on the same object; no slot may be invented.
            check(used <= {finish for finish, _, count in before[name]["primitiveRanges"] if count},
                  ("An edited object uses a finish it did not have", name, used))
    # Existing native finishes only; record the actual difference set and never relax the catalog.
    base_materials = load(BASE / "materials-source.json")
    part_materials = load(PART / "materials-source.json")
    fresh = {name: row for name, row in part_materials.items() if name not in base_materials}
    r22_materials = load(EVIDENCE / "native-r22/materials-source.json")
    for name, row in fresh.items():
        check(name in r22_materials and r22_materials[name]["code"] == row["code"],
              ("A new finish is not an existing R22 material instance", name))
    check(all(base_materials[name]["code"] == row["code"] for name, row in part_materials.items()
              if name in base_materials), "An existing finish changed code")
    module_hashes = {}
    for module in selected:
        rows = sorted((name, signatures[name][0], signatures[name][1])
                      for name in after if after[name]["module"] == module)
        module_hashes[module] = hashlib.sha256(
            b"".join(n.encode() + g.encode() + m.encode() for n, g, m in rows)).hexdigest()
    return dict(before=before, after=after, restored=restored, assignment_changed=assignment_changed,
                slot_only=slot_only, fresh=fresh, module_hashes=module_hashes,
                added_materials=sorted(added_materials), added=sorted(added), edited=sorted(edited))


def merge(changes, selected, analysis):
    base_runtime, part_runtime = load(BASE / "runtime.json"), load(PART / "runtime.json")
    part_rows = {row["name"]: row for row in part_runtime["modules"]}
    for row in base_runtime["modules"]:
        if row["name"] in selected:
            replacement = part_rows[row["name"]]
            check((row["asset"], row["role"]) == (replacement["asset"], replacement["role"]), "Changed native mount or role")
            row.update(replacement)
    base_runtime["retiredLegacyLights"] = sorted(
        set(base_runtime.get("retiredLegacyLights", [])) | set(part_runtime.get("retiredLegacyLights", [])))
    write(OUT / "runtime.json", base_runtime)
    base_source = load(BASE / "source-map.json")
    by_name = {o["object"]: o for o in base_source["objects"]}
    records = []
    for record in base_source["objects"]:
        records.append(analysis["after"].get(record["object"], record) if record["module"] in selected else record)
    present = {o["object"] for o in records}
    records.extend(o for o in analysis["after"].values() if o["object"] not in present)
    base_source.update(objects=records, sourceFile=str(SOURCE), sha256=digest(SOURCE),
                       triangles=sum(o["triangles"] for o in records))
    write(OUT / "source-map.json", base_source)
    base_materials = load(BASE / "materials-source.json")
    write(OUT / "materials-source.json", {**base_materials, **analysis["fresh"]})
    for name in ("material-plan.json", "isolated-surfaces.json", "native-surface-bindings.json",
                 "seat-fabric-materials.json", "seat-fabric-source.json"):
        source = BASE / name
        if source.is_file() and not (OUT / name).exists():
            shutil.copy2(source, OUT / name)
    for name, value in (("material-plan.json", {}), ("isolated-surfaces.json", {})):
        write(OUT / name, {**load(BASE / name), **value})
    write(OUT / "native-surface-bindings.json", load(BASE / "native-surface-bindings.json"))
    write(OUT / "degenerate-source.json", {**load(BASE / "degenerate-source.json"),
                                           **load(PART / "degenerate-source.json")})
    old, new = reimport.Geometry(BASE), reimport.Geometry(PART)
    extra = [m for m in new.doc["materials"] if m["name"] not in {x["name"] for x in old.doc["materials"]}]
    old.doc["materials"].extend(extra)
    check({m["name"] for m in new.doc["materials"]} <= {m["name"] for m in old.doc["materials"]},
          "A selected module uses an unknown native material")
    reimport.merge_glb(old, new, OUT / "K01-helm.glb")
    merged = reimport.Geometry(OUT)
    check(len(merged.doc["meshes"]) == len(base_runtime["modules"]), "Merged native module count")
    base_geo = revisions.module_geometry(BASE)
    part_geo = revisions.module_geometry(PART)
    merged_geo = revisions.module_geometry(OUT)
    for module in base_runtime["modules"]:
        name = module["name"]
        if name in selected:
            check(merged_geo[name] == part_geo[name], ("Merged delta differs", name))
        else:
            check(merged_geo[name] == base_geo[name], ("Untouched module changed", name))
    receipt = dict(source=digest(SOURCE), assemblySHA256=digest(ASSEMBLY), changesSHA256=digest(CHANGES),
                   baseSource=BASE_SOURCE, baseGeometry=digest(BASE / "K01-helm.glb"),
                   edits=changes["changes"], changedObjects=analysis["edited"],
                   addedObjects=analysis["added"], materialOnlyEdits=len(analysis["edited"]),
                   selectedModules=sorted(selected), geometry=digest(OUT / "K01-helm.glb"),
                   runtimeSHA256=digest(OUT / "runtime.json"), uvRestored=analysis["restored"],
                   materialAssignmentChanged=analysis["assignment_changed"],
                   materialSlotOnly=sorted(analysis["slot_only"]),
                   finishNames=sorted(load(PART / "materials-source.json")),
                   newFinishNames=sorted(analysis["fresh"]),
                   addedNativeMaterials=[m["name"] for m in extra],
                   addedPartFinishes=analysis["added_materials"],
                   moduleGeometryChanged=sorted(selected))
    write(OUT / "prepared.json", receipt)
    return receipt


def prepare():
    changes, selected = export_modules()
    analysis = analyse(changes, selected)
    merge(changes, selected, analysis)


def private_host():
    os.environ["K01_NATIVE_OUT"] = str(OUT)
    import build_native as host
    run = host.run
    host.flags = [s for s in host.flags if s not in ("-trace=none", "-DDC=NoShared")]
    host.flags += ["-DDC=InstalledNoZenLocalFallback", "-DDC-ForceMemoryCache", "-NoAudio",
                   "-NoLoadingScreen", "-stdout", "-FullStdOutLogOutput"]
    def offline_run(task, args):
        return run(task, [*args, "-traceautostart=0", "-notracethreading",
                          "-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities"])
    host.run = offline_run
    return host


def native_import():
    prepared = load(OUT / "prepared.json")
    selected = set(prepared["selectedModules"])
    check(not (PART / "native-import.json").exists(), "A previous R32 native import exists")
    write(PART / "material-plan.json", {})
    write(PART / "isolated-surfaces.json", {})
    write(PART / "baseline-modules.json",
          [row["asset"] for row in load(OUT / "runtime.json")["modules"] if row["name"] not in selected])
    host = private_host()
    host.env["K01_DETAIL_IMPORT"] = str(PART)
    host.run("r32-module-import", [host.engine, host.project, "-run=pythonscript",
             f"-script={detail.TOOLS / 'ue_import.py'}", "-NoShaderCompile", *host.flags])
    report = load(PART / "native-import.json")
    check(report["passed"] and {r["name"] for r in report["meshes"]} == selected, "Incomplete R32 native delta import")
    full = load(BASE / "native-import.json")
    revised = {r["name"]: r for r in report["meshes"]}
    full["meshes"] = [revised.get(r["name"], r) for r in full["meshes"]]
    full["materials"] += len(prepared["newFinishNames"])
    full["sources"] += len(prepared["newFinishNames"])
    full["preparedSHA256"] = digest(OUT / "prepared.json")
    full["deltaSHA256"] = digest(PART / "native-import.json")
    check(load(PART / "native-surface-bindings.json") == {}, "New finish surface bindings are not reconciled")
    write(OUT / "native-import.json", full)
    write(OUT / "native-surface-bindings.json", {**load(BASE / "native-surface-bindings.json"),
                                                **load(PART / "native-surface-bindings.json")})
    return report


def reopen():
    host = private_host()
    check(load(OUT / "native-import.json")["passed"] and not (OUT / "native-reopened.json").exists(),
          "Need the saved delta and a fresh reopening")
    host.run("r32-module-reopen", [host.engine, host.project, "-run=pythonscript",
             f"-script={HERE / 'native_reopen_round.py'}", "-NoShaderCompile", *host.flags])
    report = load(OUT / "native-reopened.json")
    check(report["passed"], "Saved static mesh readback did not pass")


def cook():
    source_check = load(CHECK)
    changes = load(CHANGES)
    added = [r["object"] for r in changes["changes"] if r["action"] == "add"]
    check(source_check["modelSHA256"] == digest(SOURCE)
          and source_check.get("materialOnlyEdits", 0) == sum(1 for r in changes["changes"] if r["action"] == "edit")
          and source_check["newParts"] == added,
          "R32 self-check belongs to another source")
    check(not source_check["newPartContacts"] or not any(source_check["newPartContacts"].values()),
          "A new part has a source contact")
    check(not source_check["doorSweepHits"], "A new part hits the door sweep")
    route = load(EVIDENCE / "fit/entry-clearance.json")
    radius = route["realCapsule"]["radius"]
    check(all(v >= radius for v in source_check["walkingCapsuleClearanceCm"].values()),
          "A new part reaches the walking capsule")
    host = private_host()
    check(load(OUT / "native-reopened.json")["passed"], "Need separate process readback")
    sys.argv = [str(host.tools / "build_native.py"), "--reuse-import", "--iterate", "--add-footwell-light"]
    host.main()
    prepared = load(OUT / "prepared.json")
    changed = {("Meshes", r["asset"].split(".")[-1]) for r in load(PART / "runtime.json")["modules"]} | {FOOTWELL}
    materials = load(OUT / "native-surface-bindings.json")
    added = {("Textures", v) for channels in materials.values() for v in channels.values()}
    expected_add = set()
    for folder in ("host/Content/K01HelmNative", "host/Saved/Cooked/Windows/K01Native/Content/K01HelmNative"):
        left, right = BASE / folder, OUT / folder
        old = {p.relative_to(left) for p in left.rglob("*") if p.is_file()}
        new = {p.relative_to(right) for p in right.rglob("*") if p.is_file()}
        updated = {p for p in old & new if digest(left / p) != digest(right / p)}
        key = lambda p: (p.parent.as_posix(), p.stem)
        check(not old - new and {key(p) for p in updated} == changed
              and {key(p) for p in new - old} == expected_add,
              ("Unscoped native asset change", folder, updated, new - old))
        prepared.setdefault("originalAssets", {})[folder] = dict(
            unchanged=len(old) - len(updated), updated=sorted(p.as_posix() for p in updated),
            added=sorted(p.as_posix() for p in new - old))
    cooked = load(OUT / "cooked.json")
    check(cooked["source"] == prepared["source"] == digest(SOURCE)
          and cooked["glbSHA256"] == prepared["geometry"] == digest(OUT / "K01-helm.glb"), "Cook identity")
    prepared.update(passed=True, finishMaterials={}, preparedSHA256=digest(OUT / "prepared.json"),
                    cookedSHA256=digest(OUT / "cooked.json"), reopenedSHA256=digest(OUT / "native-reopened.json"),
                    materialAssignmentChanged=load(OUT / "prepared.json")["materialAssignmentChanged"])
    write(OUT / "reimport-verified.json", prepared)


def capture_directory(parent, identity):
    folder = parent / "shipping"
    if folder.exists() and (not (folder / "inputs.json").is_file() or load(folder / "inputs.json") != identity):
        key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        folder = parent / ("shipping-" + key)
    lock = folder / "inputs.json"
    if folder.exists():
        check(lock.is_file() and load(lock) == identity, "Existing photos belong to another revision")
    else:
        write(lock, identity)
    return folder


def postflight():
    before = load(OUT / "preflight.json")["desktopR22FiveSHA256"]
    installed = load(NORMAL / "installed.json")
    after = {key: digest(Path(installed["target"]) / key) for key in before}
    check(after == before and len(after) == 5, "Desktop R22 selection changed during acceptance")
    stage = load(NORMAL / "static.json")
    check(all(digest(Path(stage["root"]) / k) == h for k, h in before.items()), "Staged R22 selection changed")
    write(OUT / "postflight.json", dict(passed=True, desktopR22FiveSHA256=after))
    return after


def room_cameras(camera, names):
    reference = REFERENCE
    table = load(reference)
    check(table["sourceSHA256"] == digest(SOURCE), "Camera table belongs to another source")
    viewpoints = table["frames"]
    for name in names:
        v = viewpoints[name]
        eye, aim = ([x, -y, z] for x, y, z in (v["eye"], v["aim"]))
        camera.JOINTS[name] = (eye, aim, v["fov"])
    return reference


def shipping():
    import r8_capture as camera
    report = load(OUT / "reimport-verified.json")
    prepared = load(OUT / "prepared.json")
    cooked = load(OUT / "cooked.json")
    assembly = load(ASSEMBLY)
    changes = load(CHANGES)
    check(assembly["variant"] == "A" and digest(SOURCE) == assembly["sha256"] == prepared["source"]
          == cooked["source"] == report["source"] and Path(assembly["source"]).resolve() == SOURCE
          and digest(ASSEMBLY) == prepared["assemblySHA256"] == report["assemblySHA256"]
          and changes["changes"] == prepared["edits"] == report["edits"]
          and {(r["object"], r["module"]) for r in prepared["edits"]}
          <= {(r["object"], r["module"]) for r in assembly["changes"]}
          and digest(OUT / "prepared.json") == report["preparedSHA256"]
          and digest(OUT / "cooked.json") == report["cookedSHA256"]
          and digest(OUT / "native-reopened.json") == report["reopenedSHA256"]
          and digest(OUT / "runtime.json") == prepared["runtimeSHA256"]
          and digest(OUT / "K01-helm.glb") == prepared["geometry"] == cooked["glbSHA256"] == report["geometry"],
          "Current assembly, native and cooked revision differ")
    base = load(NORMAL / "static.json")
    source = Path(base["root"])
    selected = set(prepared["selectedModules"])
    old = load(source / CONFIG)
    modules = load(OUT / "runtime.json")["modules"]
    verified = load(BASE / "runtime.json")["modules"]
    check(len(old["modules"]) == len(modules) == len(verified), "Native module list length")
    for a, b, r24 in zip(old["modules"], modules, verified, strict=True):
        check((a["name"], a["asset"], a["role"]) == (b["name"], b["asset"], b["role"]), a["name"])
        if a["name"] in selected:
            check({k: v for k, v in a.items() if k != "triangles"} == {k: v for k, v in b.items() if k != "triangles"},
                  ("Selected module changed beyond triangles", a["name"]))
        else:
            check(b == r24, ("Untouched module differs from the cooked R29b host", a["name"]))
    config = OUT / "shipping-flightdeck.json"
    write(config, dict(old, modules=modules))
    delta = {CONFIG: (config, digest(config))}
    for name, record in cooked["patch"].items():
        delta[PAKS + name] = (OUT / "cooked_patch" / name, record["sha256"])
    check(report["passed"] and len(delta) == 4 and delta.keys() <= base["hashes"].keys(), "Invalid private mount")
    camera.OUT = OUT
    names = ["whole", "rear", "wall", "overhead", "windscreen", "feet", "sill-port", "sill-starboard",
             "panel-port", "bin-starboard", "door-low", "under-shelf", "fastener", "joint",
             "pilot", "visor", "compass", "lamp", "deck-aft", "cover"]
    names += sorted(set(load(REFERENCE)["frames"]) - set(names)) + ["pilot-workspace-clean"]  # author's new views
    reference = room_cameras(camera, names[:-1])
    viewpoints = load(reference)["frames"]
    with tempfile.TemporaryDirectory(prefix="staged-", dir=OUT) as temporary:
        root = Path(temporary)
        hashes = {}
        retained = {}
        for k, h in base["hashes"].items():
            rel = Path(k)
            check(not rel.is_absolute() and not {"..", "saved", "playerdata", "userdata", "automation"}
                  .intersection(s.lower() for s in rel.parts), k)
            if rel.suffix.lower() == ".pdb":
                continue
            src, h = delta.get(k, (source / k, h))
            if digest(src) != h:
                check(k == "server/lane_berths.py" and k not in delta, src)
                installed = load(NORMAL / "installed.json")
                src = Path(installed["target"]) / k
                check(installed["hashes"][k] == digest(src) == h, src)
                retained[k] = dict(path=str(src), sha256=h)
            dst = root / k
            dst.parent.mkdir(parents=True, exist_ok=True)
            if k in retained or k in delta:
                shutil.copyfile(src, dst)  # never share an inode with the desktop installation
            else:
                os.link(src, dst)
            hashes[k] = h
        stage = dict(root=str(root), exe=str(root / EXE), hashes=hashes)
        mount = {k: hashes[k] for k in [EXE, *delta]}
        identity = dict(source=prepared["source"], assemblySHA256=digest(ASSEMBLY),
                        reimportSHA256=digest(OUT / "reimport-verified.json"),
                        preparedSHA256=report["preparedSHA256"], cookedSHA256=report["cookedSHA256"],
                        geometry=report["geometry"], files=mount, referenceSHA256=digest(reference))
        folder = capture_directory(OUT, identity)
        lock = folder / "inputs.json"
        original_observe = camera.helm.observe
        def verify_mounted(exe, height, views, port):
            actual_root = camera.helm.CLIENT
            check(exe == actual_root / EXE and actual_root.parent == OUT, "Expected actual private client")
            actual = {k: digest(actual_root / k) for k in mount}
            check(actual == mount, "Incorrect mounted payload at launch")
            original_observe(exe, height, views, port)
            check({k: digest(actual_root / k) for k in actual} == actual, "Actual private client payload changed")
            dest = folder / port / str(height)
            write(dest / "mounted.json", dict(inputsSHA256=digest(lock), files=actual,
                  rawSHA256=digest(dest / "phase-108.json"), images=load(dest / "installation.json")["views"]))
        camera.helm.observe = verify_mounted
        results = {}
        for height in (1080, 720):
            shot = camera.photograph(stage, OUT, "haven", height, names, folder)
            dest = folder / "haven" / str(height)
            raw = load(dest / "phase-108.json")
            observed = load(dest / "mounted.json")
            check(observed["inputsSHA256"] == digest(lock) and observed["files"] == mount
                  and observed["rawSHA256"] == shot["rawSHA256"] == digest(dest / "phase-108.json")
                  and observed["images"] == shot["screenshots"]
                  == {n + ".png": digest(dest / (n + ".png")) for n in names},
                  "Camera evidence is not tied to the mounted payload")
            results[str(height)] = dict(raw=shot["rawSHA256"], images=observed["images"])
            checked = {c["name"] for c in raw["checks"] if c["pass"]}
            check({"ordinary title continue", "capsule sweeps the open original cabin doorway",
                   "original seat and automatic K01 installation", "leave and retake original seat"} <= checked,
                  "Missing normal cockpit entry or seat check")
            for v in raw["presentationMetrics"]["samples"]:
                if v["view"] in viewpoints:
                    eye, _, fov = camera.JOINTS[v["view"]]
                    xyz = [float(s.split("=")[1]) for s in v["eye"].split()]
                    check(xyz == eye and abs(v["fov"] - fov) < .001, "Mismatch with matched offline camera")
        check(digest(SOURCE) == identity["source"] and digest(ASSEMBLY) == identity["assemblySHA256"],
              "Editable source changed while photographing")
        after = postflight()
        write(OUT / "isolated-shipping.json", dict(
            passed=True, client=hashes[EXE], baseline="normal-r22", geometry=report["geometry"],
            replaced={k: h for k, (_, h) in delta.items()}, currentInputs=identity,
            cameraFolder=folder.name, captures=results, unchangedR22SHA256=after,
            matchedProgramSources=retained, comparisonCameras=names, referenceSHA256=digest(reference),
            playerChoice=None, testAssembly="A", desktopInstalled=False,
            nativeScriptSHA256=digest(Path(__file__).resolve()),
            materialOnlyEdits=prepared["materialOnlyEdits"], addedObjects=prepared["addedObjects"],
            selectedModules=prepared["selectedModules"]))


STEPS = dict(prepare=prepare, import_meshes=native_import, reopen=reopen, cook=cook, shipping=shipping)


def monitored(step, logs=None):
    check(not STOP.exists(), "Stop requested")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), step, "--worker"]
    logs = logs or OUT / "logs"
    attempt = len(list(logs.glob(step + "-*-worker.log"))) + 1
    with (logs / f"{step}-{attempt}-worker.log").open("xb") as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW, env=env, cwd=LAB)
        owned = Owned(proc.pid)
        samples = 0
        separate = set()
        end = time.monotonic() + 3600
        try:
            while proc.poll() is None or owned.active():
                check(not STOP.exists() and time.monotonic() < end, "Stop requested or timeout")
                snapshot = guard.processes()
                owned.discover(guard._last_process_metadata)
                active = owned.active()
                for pid, (handle, _) in active.items():
                    normal, windows, endpoints = guard.normal_token(handle), guard.windows(pid), guard.endpoints(pid)
                    if not normal or windows or endpoints:
                        record = dict(pid=pid, process=snapshot.get(pid), normalToken=normal,
                                      windows=windows, endpoints=endpoints)
                        write(logs / f"{step}-{attempt}-stop.json", record)
                        raise RuntimeError(record)
                for pid, name in snapshot.items():
                    if name != "consent.exe":
                        continue
                    current, chain = pid, set()
                    while current and current not in chain:
                        chain.add(current)
                        current = guard._last_process_metadata.get(current, {}).get("parent")
                    check(not chain.intersection(active), "Owned authorization request")
                    separate.add(pid)
                samples += 1
                time.sleep(.35)
        except BaseException:
            owned.stop()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
            raise
        finally:
            owned.close()
        write(logs / f"{step}-{attempt}-safety.json", dict(samples=samples, normalToken=True,
              observedPids=owned.history, exitCode=proc.returncode, windows=0, endpoints=0,
              unrelatedConsent=sorted(separate)))
        check(proc.returncode == 0, (step, log.name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["preflight", "all", *STEPS])
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check(guard.normal_token(guard.kernel.GetCurrentProcess()) and not STOP.exists(), "Stop or elevated token")
    if args.worker:
        STEPS[args.step]()
        return
    inventory = preflight()
    print(inventory, flush=True)
    if args.step == "preflight":
        return
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    write(OUT / "preflight.json", inventory)
    steps = list(STEPS) if args.step == "all" else [args.step]
    try:
        with acceptance_session(), reserve("cook", timeout=60):
            for step in steps:
                monitored(step)
    except BaseException:
        if not STOP.exists():
            postflight()
        raise


if __name__ == "__main__":
    main()
