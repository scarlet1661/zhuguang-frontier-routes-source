"""Carry verified native packages across the R24 r2 -> r3 geometry-only revision."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace

from Workflow.builds import digest, load, write
from reimport_modules import Geometry, merge_glb


R2 = "32c6b8dffb1217d0c0e346d3e9bc1adc241fce9b385bd9f0ec02681ced697d9c"
CONTENT = Path("host/Content/K01HelmNative")
RECEIPTS = ("prepared.json", "native-import.json", "native-reopened.json", "detail/native-import.json",
            "detail/native-surface-bindings.json", "detail/material-plan.json", "detail/isolated-surfaces.json")


def require(value, message):
    if not value:
        raise ValueError(message)


def module_geometry(folder):
    geo = Geometry(folder)
    runtime = {r["asset"].split(".")[-1]: r for r in load(folder / "runtime.json")["modules"]}
    result = {}
    for mesh in geo.doc["meshes"]:
        row = runtime[mesh["name"]]
        signature = hashlib.sha256(json.dumps(row, sort_keys=True).encode())
        for primitive in mesh["primitives"]:
            signature.update(geo.doc["materials"][primitive["material"]]["name"].encode())
            for key, idx in [("indices", primitive["indices"]), *sorted(primitive["attributes"].items())]:
                arr = geo.array(idx)
                signature.update(str((key, arr.dtype.str, arr.shape)).encode())
                signature.update(arr.tobytes())
        result[row["name"]] = signature.hexdigest()
    require(len(result) == len(runtime), "Incomplete module geometry")
    return result


def checkpoint(base, out):
    file = out / "r2-checkpoint.json"
    previous = load(out / "active-r2.json")
    proof = load(out / "prepared.json")
    native = load(out / "native-import.json")
    readback = load(out / "native-reopened.json")
    require(previous["source"] == proof["source"] == R2 and previous["assemblySHA256"] == proof["assemblySHA256"]
            and proof["geometry"] == digest(out / "K01-helm.glb")
            and native["preparedSHA256"] == digest(out / "prepared.json")
            and native["deltaSHA256"] == digest(out / "detail/native-import.json")
            and native["passed"] and readback["passed"] and not (out / "cooked.json").exists(),
            "Expect the uncooked, reopened R24 r2")
    modules = load(out / "runtime.json")["modules"]
    measured = {m["asset"] for m in readback["modules"]}
    geometry = module_geometry(out)
    packages = {p.relative_to(out / CONTENT).as_posix(): digest(p)
                for p in (out / CONTENT).rglob("*") if p.is_file()}
    module_files = {}
    for row in modules:
        mesh = "Meshes/" + row["asset"].split(".")[-1] + ".uasset"
        module_files[row["name"]] = mesh
        if row["asset"] not in measured:
            require(digest(base / CONTENT / mesh) == packages[mesh], mesh)
    require(measured == {r["asset"] for r in load(out / "detail/runtime.json")["modules"]},
            "R2 module membership differs from its reread")
    snapshot = dict(source=R2, geometry=proof["geometry"], modules=geometry, moduleFiles=module_files,
                    reread=sorted(measured), packages=packages, receipts={k: digest(out / k) for k in RECEIPTS})
    if file.exists():
        require(load(file) == snapshot, "R2 host was modified after its checkpoint")
    else:
        write(file, snapshot)
    return snapshot


def activate(out, selected):
    """Move only prior receipts, after the author hands off r3. No host clone or data deletion."""
    snap = load(out / "r2-checkpoint.json")
    require(snap["source"] == R2 and selected["source"] != R2, "R2 is closed to further acceptance")
    active = out / "active-r3.json"
    if active.exists():
        require(load(active) == selected, "A different r3 source or assembly is active")
        return
    require(all(digest(out / CONTENT / k) == h for k, h in snap["packages"].items()),
            "The private host changed before r3 activation")
    archive = out / "r2-receipts"
    for k, h in snap["receipts"].items():
        src, dst = out / k, archive / k
        if dst.exists():
            require(not src.exists() and digest(dst) == h, "Unexpected partially archived receipt: " + k)
            continue
        require(digest(src) == h, src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)
    write(active, selected)


def select_modules(out):
    snap = load(out / "r2-checkpoint.json")
    prepared = load(out / "prepared.json")
    cumulative = {r["name"] for r in load(out / "detail/runtime.json")["modules"]}
    fingerprints = module_geometry(out)
    require(fingerprints.keys() == snap["modules"].keys(), "New or removed runtime attachment")
    changed = {k for k, h in fingerprints.items() if snap["modules"][k] != h}
    return dict(source=prepared["source"], preparedSHA256=digest(out / "prepared.json"),
                reimport=sorted(changed & cumulative), restoreR22=sorted(changed - cumulative),
                reused=sorted(fingerprints.keys() - changed))


def subset(folder, dest, names):
    """Compact an ordinary exporter GLB to the selected nodes without regenerating its buffers."""
    geo = Geometry(folder)
    rt = load(folder / "runtime.json")
    rows = [r for r in rt["modules"] if r["name"] in names]
    stems = {r["asset"].split(".")[-1] for r in rows}
    meshes = [m for m in geo.doc["meshes"] if m["name"] in stems]
    require(len(meshes) == len(names) == len(rows), "Delta GLB module names")
    geo.doc.update(meshes=meshes, nodes=[dict(name=m["name"], mesh=i) for i, m in enumerate(meshes)],
                   scenes=[dict(nodes=list(range(len(meshes))))])
    dest.mkdir(exist_ok=True)
    merge_glb(geo, SimpleNamespace(doc={"meshes":[]}), dest / "K01-helm.glb")
    write(dest / "runtime.json", dict(rt, modules=rows))
    return stems


def confirm_coatings(out, part, archive):
    import build_detail as tools
    from split_swatches import split
    plans = load(archive / "detail/material-plan.json")
    require(load(part / "material-plan.json") == plans, "R3 modifies a native finish parameter")
    mapping = load(archive / "detail/isolated-surfaces.json")
    current = load(part / "isolated-surfaces.json")
    if current == mapping:
        return
    source = Path(load(out / "source-map.json")["sourceFile"])
    previous = source.parent / "iterations" / R2[:12] / source.name
    require(digest(source) == load(out / "prepared.json")["source"] and digest(previous) == R2, "Finish sources differ")
    with tempfile.TemporaryDirectory(prefix="finish-sampling-", dir=out) as scratch:
        path = Path(scratch)
        write(path / "materials-source.json", load(part / "new-finishes/materials-source.json"))
        probe = Path(__file__).with_name("r24_native_finish_probe.py")
        for blend, script in [(previous, probe), (source, tools.TOOLS / "bake_coatings.py")]:
            subprocess.run([tools.BLENDER, "-b", blend, "-t", "4", "--python-exit-code", "1", "-P", script, "--", path],
                           check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.run([sys.executable, tools.TOOLS / "pack_finishes.py", path], check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        split(path)
        require(load(path / "isolated-surfaces.json") == mapping and load(path / "material-plan.json") == plans,
                "R3 changes the actual finish sampled at the original position")
        for maps in mapping.values():
            for name in maps.values():
                require(digest(path / "textures" / name) == digest(out / "textures" / name), name)
        write(out / "coating-readback-r3.json", dict(source=digest(source), original=R2,
              fixedSamples=load(path / "materials-source.json"), movedSampleMaps=current, verifiedMaps=mapping))
    write(out / "isolated-surfaces.json", {**load(out / "isolated-surfaces.json"), **mapping})
    write(part / "isolated-surfaces.json", mapping)


def import_changed(base, out, host, ue_script):
    part, dest = out / "detail", out / "r3-delta"
    snap = load(out / "r2-checkpoint.json")
    plan = select_modules(out)
    archive = out / "r2-receipts"
    for k, h in snap["receipts"].items():
        require(digest(archive / k) == h, archive / k)
    dirty_paths = {snap["moduleFiles"][n] for n in plan["reimport"] + plan["restoreR22"]}
    root = out / CONTENT
    require({p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} == snap["packages"].keys(),
            "Unexpected native host member")
    def check_retained():
        for k, h in snap["packages"].items():
            if k not in dirty_paths:
                require(digest(root / k) == h, "Retained native package changed: " + k)
    check_retained()
    confirm_coatings(out, part, archive)
    for n in plan["restoreR22"]:
        mesh = snap["moduleFiles"][n]
        target = root / mesh
        original = base / CONTENT / mesh
        require(digest(target) in {snap["packages"][mesh], digest(original)}, "Unrecognized mesh to restore")
        tmp = target.with_suffix(".restoring")
        shutil.copyfile(original, tmp)
        os.replace(tmp, target)
    measurements = {r["name"]: r for r in load(archive / "native-import.json")["meshes"]}
    if plan["reimport"]:
        subset(part, dest, plan["reimport"])
        write(dest / "materials-source.json", load(part / "materials-source.json"))
        require(module_geometry(dest) == {n: h for n, h in module_geometry(part).items() if n in plan["reimport"]},
                "Selected GLB changed a module")
        for k in ("material-plan.json", "isolated-surfaces.json"):
            write(dest / k, {})
        write(dest / "baseline-modules.json", [r["asset"] for r in load(out / "runtime.json")["modules"]
                                               if r["name"] not in plan["reimport"]])
        write(dest / "degenerate-source.json", load(part / "degenerate-source.json"))
        host.env["K01_DETAIL_IMPORT"] = str(dest)
        report = dest / "native-import.json"
        mtime = report.stat().st_mtime_ns if report.exists() else 0
        host.run("r3-module-import", [host.engine, host.project, "-run=pythonscript",
                 f"-script={ue_script}", "-NoShaderCompile", *host.flags])
        actual = load(report)
        require(report.stat().st_mtime_ns > mtime and actual["passed"]
                and {r["name"] for r in actual["meshes"]} == set(plan["reimport"]), "Incomplete r3 reimport")
        measurements.update({r["name"]:r for r in actual["meshes"]})
    check_retained()
    total = load(part / "runtime.json")["modules"]
    old_report = load(archive / "detail/native-import.json")
    combined = dict(old_report, meshes=[measurements[r["name"]] for r in total],
                    materials=len(load(part / "materials-source.json")), sources=len(load(part / "material-plan.json")))
    write(part / "native-surface-bindings.json", load(archive / "detail/native-surface-bindings.json"))
    write(out / "revision-delta.json", dict(plan, checkpointSHA256=digest(out / "r2-checkpoint.json")))
    write(part / "native-import.json", combined)
