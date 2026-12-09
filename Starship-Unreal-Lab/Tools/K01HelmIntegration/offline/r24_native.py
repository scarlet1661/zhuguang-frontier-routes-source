"""Validate the default R24 pressing in a private R22 native host and ordinary Shipping client."""
import argparse
import ctypes
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
TOOLS = LAB / "Tools"
sys.path[:0] = [str(HERE.parent / "native"), str(HERE.parent), str(TOOLS)]
import reimport_modules as reimport
import r24_native_revision as revisions
import numpy as np
from Workflow.builds import digest, load, safe, write
from Workflow.resource_budget import acceptance_session, reserve, sample
from World277.owned import Owned

detail = reimport.detail
BASE = detail.EVIDENCE / "native-r22"
OUT = detail.EVIDENCE / "native-r24"
SOURCE = LAB / "Automation/Evidence/K01HelmOffline/R24/K01-R24.blend"
ASSEMBLY = SOURCE.with_name("assembly-A.json")
NORMAL = LAB / "Automation/Evidence/IntegratedDeparture/normal-r22"
PART = OUT / "detail"
GRIP = "R23 | sage grey extractor overmould"
HEADLINER = "Cabin | flax grey pin-grain headliner"
CONFIG = "WayfarerCandidate/Content/Vessels/K01/flightdeck.json"
PAKS = "WayfarerCandidate/Content/Paks/"
EXE = "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
STOP = LAB / "Automation/stop-shipping-acceptance"
HOLD = OUT / "hold-before-r2"
REJECTED = "5d2128b87ec6063b738b27c9374109ec91257f496e5539f5b977ee1d65b608d5"
guard = importlib.import_module("Verify-ShippingRuntime")


def check(value, message):
    if not value:
        raise ValueError(message)


def preflight():
    safe(OUT, LAB)
    check(not STOP.exists() and guard.normal_token(guard.kernel.GetCurrentProcess()), "Stop or elevated runner")
    original = load(BASE / "cooked.json")
    check(load(BASE / "reimport-verified.json")["geometry"] == digest(BASE / "K01-helm.glb")
          == original["glbSHA256"], "R22 native geometry differs")
    installed = load(NORMAL / "installed.json")
    stage = load(NORMAL / "static.json")
    check(installed["installed"] and stage["hashes"] == installed["hashes"], "R22 selection differs")
    sources = {CONFIG: BASE / "shipping-flightdeck.json"}
    for name, row in original["patch"].items():
        src = BASE / "cooked_patch" / name
        check(digest(src) == row["sha256"], src)
        sources[PAKS + name] = src
    for key in [EXE, *sources]:
        expected = installed["hashes"][key]
        check(digest(Path(installed["target"]) / key) == expected
              and digest(Path(stage["root"]) / key) == expected, key)
        if key in sources:
            check(digest(sources[key]) == expected, sources[key])
    files = [p for p in (BASE / "host/Content/K01HelmNative").rglob("*.uasset")]
    check(len(files) == original["cookedAssets"], "Incomplete native host")
    inventory = {k: sum(p.stat().st_size for p in (BASE / k).rglob("*") if p.is_file())
                 for k in ("host/Content", "host/Saved/Cooked", "textures", "cooked_patch")}
    free = shutil.disk_usage(BASE).free
    check(free > 4 * sum(inventory.values()), "Insufficient peak disk headroom")
    return dict(nativeAssets=len(files), modules=original["modules"], bytes=inventory, free=free,
                availableMemoryAndCommit=sample(), actualInstalledAndStagedSHA256={
                    k: installed["hashes"][k] for k in [EXE, *sources]}, normalToken=True)


def restore_trough_uvs(before, after, originals, fixes, names, path):
    # The two untouched R22 heel surrounds were authored before another save/load.
    # Flipping Blender V to glTF (1-V) gives a 2^-24 absolute step near zero,
    # which can exceed four local ULPs. Only restore bytes; never accept drifting UVs.
    troughs = names & {"Heel trough | pressed stainless perimeter", "Heel trough | pressed stainless perimeter.001"}
    retained = ORIGINAL_UV_RESTORE(before, after, originals, fixes, names - troughs, path)
    for name in sorted(troughs):
        left, right = originals[name], fixes[name]
        for (a, start, size), (b, target_start, target_size) in zip(
                sorted(left["primitiveRanges"]), sorted(right["primitiveRanges"]), strict=True):
            check((a, size) == (b, target_size), name)
            p = before.primitives[left["module"], a]
            q = after.primitives[right["module"], b]
            i = before.array(p["indices"]).ravel()[3 * start:3 * (start + size)]
            j = after.array(q["indices"]).ravel()[3 * target_start:3 * (target_start + size)]
            check(p["attributes"].keys() == q["attributes"].keys(), name)
            for k in p["attributes"]:
                old = before.array(p["attributes"][k])[i]
                values = after.array(q["attributes"][k])
                if old.tobytes() == values[j].tobytes():
                    continue
                check(k == "TEXCOORD_0" and np.all(np.abs(old - values[j]) <= 2**-24), (name, k))
                values[j] = old
        check(before.fingerprint(left) == after.fingerprint(right), name)
        retained.append(name)
    with path.open("r+b") as stream:
        stream.seek(12)
        stream.seek(28 + struct.unpack("<I", stream.read(4))[0])
        stream.write(after.binary)
    return retained


ORIGINAL_UV_RESTORE = reimport.preserve_unedited_uvs


def prepare():
    proof = load(ASSEMBLY)
    assembly_hash = digest(ASSEMBLY)
    check(proof["variant"] == "A" and Path(proof["source"]).resolve(strict=True) == SOURCE and digest(SOURCE) == proof["sha256"],
          "The assembly is not for this R24 scene")
    # The normal reimport checks every per-object attribute, then the R22 material
    # catalog. Only the new named overmould requires the incremental-finish branch.
    try:
        reimport.preserve_unedited_uvs = restore_trough_uvs
        modules, receipt = reimport.prepare(BASE, OUT, ASSEMBLY)
    except ValueError as err:
        if str(err) != "A material in the update does not use the original native finish":
            raise
        original = load(BASE / "materials-source.json")
        patch = load(PART / "materials-source.json")
        check(patch.keys() - original.keys() == {GRIP, HEADLINER}
              and all(original[k]["code"] == patch[k]["code"] for k in original.keys() & patch.keys()),
              "Unexpected new cockpit finish")
        old_geo, new_geo = reimport.Geometry(BASE), reimport.Geometry(PART)
        codes = {patch[key]["code"] for key in (GRIP, HEADLINER)}
        matching = [m for m in new_geo.doc["materials"] if m["name"] in codes]
        check({m["name"] for m in matching} == codes, "Missing new GLB material")
        old_geo.doc["materials"].extend(matching)
        reimport.merge_glb(old_geo, new_geo, OUT / "K01-helm.glb")
        reimport.measure(PART)
        write(OUT / "degenerate-source.json", {**load(BASE / "degenerate-source.json"),
                                              **load(PART / "degenerate-source.json")})
        modules = {r["module"] for r in proof["changes"]}
        old = {r["object"]: old_geo.fingerprint(r) for r in load(BASE / "source-map.json")["objects"]
               if r["module"] in modules}
        new = {r["object"]: new_geo.fingerprint(r) for r in load(PART / "source-map.json")["objects"]}
        changed = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
        check(changed == {r["object"] for r in proof["changes"]}, "Incorrect source change set")
        detail.prepare_finishes(BASE, OUT, PART, SOURCE)
        receipt = dict(originalGeometry=load(BASE / "cooked.json")["glbSHA256"], source=proof["sha256"],
                       edits=proof["changes"], changedObjects=sorted(changed),
                       exactlyPreservedObjectsInTouchedModules=len(old.keys() & new.keys() - changed))
    finally:
        reimport.preserve_unedited_uvs = ORIGINAL_UV_RESTORE
    check({r["name"] for r in load(PART / "runtime.json")["modules"]} == modules, "Native module identity")
    check(digest(ASSEMBLY) == assembly_hash and digest(SOURCE) == receipt["source"], "Source changed during export")
    receipt.update(assemblySHA256=assembly_hash, geometry=digest(OUT / "K01-helm.glb"),
                   runtimeSHA256=digest(OUT / "runtime.json"))
    write(OUT / "prepared.json", receipt)


def private_host():
    os.environ["K01_NATIVE_OUT"] = str(OUT)
    import build_native as host
    # Use the project's offline commandlet settings for both the editor and UnrealPak;
    # R22's default -trace=none alone still started the UE trace control listener.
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
    host = private_host()
    host.env["K01_DETAIL_IMPORT"] = str(PART)
    report = PART / "native-import.json"
    if (OUT / "active-r3.json").is_file():
        revisions.import_changed(BASE, OUT, host, detail.TOOLS / "ue_import.py")
    else:
        check(not report.exists(), "A previous native import exists")
        host.run("module-repair-import", [host.engine, host.project, "-run=pythonscript",
                 f"-script={detail.TOOLS / 'ue_import.py'}", "-NoShaderCompile", *host.flags])
    result = load(report)
    revised = {r["name"]: r for r in result["meshes"]}
    check(result["passed"] and revised.keys() == {r["name"] for r in load(PART / "runtime.json")["modules"]},
          "Incomplete native delta")
    full = load(BASE / "native-import.json")
    full["meshes"] = [revised.get(r["name"], r) for r in full["meshes"]]
    finishes = load(PART / "material-plan.json")
    full["materials"] += len(finishes)
    full["sources"] += len(finishes)
    write(OUT / "native-surface-bindings.json", {**load(BASE / "native-surface-bindings.json"),
                                               **load(PART / "native-surface-bindings.json")})
    full["preparedSHA256"] = digest(OUT / "prepared.json")
    full["deltaSHA256"] = digest(report)
    write(OUT / "native-import.json", full)


def baseline():
    if not (OUT / "host").exists():
        detail.clone(BASE, OUT)
    else:
        check(load(OUT / "detail-baseline.json")["glb"] == digest(OUT / "K01-helm.glb")
              and not PART.exists() and not (OUT / "r22-private-baseline.json").exists(),
              "Expected only the untouched private baseline")
    host = private_host()
    host.env["K01_READ_R22_BASELINE"] = "1"
    host.run("r22-private-baseline", [host.engine, host.project, "-run=pythonscript",
             f"-script={HERE / 'r24_native_reopen.py'}", "-NoShaderCompile",
             *host.flags])
    check(load(OUT / "r22-private-baseline.json")["passed"], "Incomplete R22 private host baseline")


def reopen():
    host = private_host()
    check(load(PART / "native-import.json")["passed"] and not (OUT / "native-reopened.json").exists(),
          "Need saved delta and a fresh reopening")
    host.run("module-repair-reopen", [host.engine, host.project, "-run=pythonscript",
             f"-script={HERE / 'r24_native_reopen.py'}", "-NoShaderCompile",
             *host.flags])
    check(load(OUT / "native-reopened.json")["passed"], "Saved static mesh readback did not pass")


def cook():
    clearance = load(SOURCE.parent / "clearance-r24-source.json")
    final_path = SOURCE.parent / "clearance.json"
    final, closeout = load(final_path), load(SOURCE.parent / "clearance-contact-closeout.json")
    check(final["stage"] == "final" and closeout["stage"] == "contact-closeout"
          and final["modelSHA256"] == closeout["modelSHA256"] == digest(SOURCE)
          and final["manifestSHA256"] == closeout["manifestSHA256"] == digest(ASSEMBLY)
          and final["candidateGLB"] == closeout["candidateGLB"] == digest(OUT / "K01-helm.glb")
          and closeout["finalAuditSHA256"] == digest(final_path) and not final["confirmedOrUnresolvedBlockers"]
          and not closeout["confirmedOrUnresolvedBlockers"], "Awaiting the current final GLB contact closeout")
    check(clearance["stage"] == "r24-source" and clearance["modelSHA256"] == digest(SOURCE)
          and clearance["manifestSHA256"] == digest(ASSEMBLY)
          and not clearance["frontRoofHeader"]["candidateInterference"]
          and not clearance["confirmedOrUnresolvedBlockers"],
          "Awaiting this revision's retained-hull clearance before cook")
    host = private_host()
    check(load(OUT / "native-reopened.json")["passed"], "Need separate process readback")
    sys.argv = [str(host.tools / "build_native.py"), "--reuse-import", "--iterate"]
    host.main()
    changed = {("Meshes", r["asset"].split(".")[-1]) for r in load(PART / "runtime.json")["modules"]}
    materials = load(PART / "native-surface-bindings.json")
    added = {("Textures", v) for channels in materials.values() for v in channels.values()}
    added |= {("Materials", "MI_" + r[2:]) for r in load(PART / "material-plan.json")}
    report = load(OUT / "prepared.json")
    report["originalAssets"] = {}
    for folder in ("host/Content/K01HelmNative", "host/Saved/Cooked/Windows/K01Native/Content/K01HelmNative"):
        left, right = BASE / folder, OUT / folder
        old = {p.relative_to(left) for p in left.rglob("*") if p.is_file()}
        new = {p.relative_to(right) for p in right.rglob("*") if p.is_file()}
        updated = {p for p in old & new if digest(left / p) != digest(right / p)}
        key = lambda p: (p.parent.as_posix(), p.stem)
        expected_add = added - {key(p) for p in old}
        check(not old - new and {key(p) for p in updated} == changed
              and {key(p) for p in new - old} == expected_add, ("Unscoped native asset change", folder, updated, new-old))
        report["originalAssets"][folder] = dict(unchanged=len(old)-len(updated),
            updated=sorted(p.as_posix() for p in updated), added=sorted(p.as_posix() for p in new-old))
    cooked = load(OUT / "cooked.json")
    check(cooked["source"] == report["source"] == digest(SOURCE)
          and cooked["glbSHA256"] == report["geometry"] == digest(OUT / "K01-helm.glb")
          and report["assemblySHA256"] == digest(ASSEMBLY), "Cook identity")
    report.update(passed=True, finishMaterials=materials, preparedSHA256=digest(OUT / "prepared.json"),
                  cookedSHA256=digest(OUT / "cooked.json"), reopenedSHA256=digest(OUT / "native-reopened.json"))
    write(OUT / "reimport-verified.json", report)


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
    after = preflight()["actualInstalledAndStagedSHA256"]
    check(after == load(OUT / "preflight.json")["actualInstalledAndStagedSHA256"] and len(after) == 5,
          "Desktop or staged R22 selection changed during acceptance")
    write(OUT / "postflight.json", dict(passed=True, actualInstalledAndStagedSHA256=after))
    return after


def room_cameras(camera, names):
    reference = SOURCE.parent / "before/frames.json"
    viewpoints = load(reference)["frames"]
    for name in names:
        v = viewpoints[name]
        check(v["sha256"] == digest(reference.parent / (name + ".png")), "Offline camera original differs")
        eye, aim = ([x, -y, z] for x, y, z in (v["eye"], v["aim"]))
        camera.JOINTS[name] = (eye, aim, v["fov"])
    return reference


def photograph_r22():
    import math
    import r8_capture as camera
    folder = OUT / "before-r22"
    stage = load(NORMAL / "static.json")
    mount = preflight()["actualInstalledAndStagedSHA256"]
    camera.OUT = folder
    names = ["whole", "rear", "wall"]
    room_cameras(camera, names)
    seed = LAB / "Automation/Evidence/Access698/normal/shipping/720/haven/crew-seed.json"
    native = load(BASE / "cooked.json")
    identity = dict(revision="R22", stageSHA256=digest(NORMAL / "static.json"),
                    nativeCookSHA256=digest(BASE / "cooked.json"), source=native["source"], geometry=native["glbSHA256"],
                    mountedSHA256=mount, syntheticSeedSHA256=digest(seed), port="haven", height=1080, views=camera.frames(names))
    lock = folder / "source.json"
    if lock.exists():
        check(load(lock) == identity, "Baseline camera or program changed")
    else:
        check(not (folder / "haven").exists(), "Unidentified existing images")
        write(lock, identity)
    dest = folder / "haven/1080"
    original = camera.helm.observe
    def observed(exe, height, views, port):
        root = camera.helm.CLIENT
        check(root.parent == folder and exe == root / EXE, "Expected isolated linked client only")
        for k, h in stage["hashes"].items():
            if Path(k).suffix.lower() != ".pdb":
                check(digest(root / k) == h, k)
        original(exe, height, views, port)
        check(all(digest(root / k) == h for k, h in mount.items()), "Baseline files changed while capturing")
        write(dest / "mounted.json", dict(sourceSHA256=digest(lock), mountedSHA256=mount,
              rawSHA256=digest(dest / "phase-108.json"), syntheticSeedSHA256=digest(seed)))
    camera.helm.observe = observed
    shot = camera.photograph(stage, BASE, "haven", 1080, names, folder)
    raw = load(dest / "phase-108.json")
    actual = load(dest / "mounted.json")
    check(actual == dict(sourceSHA256=digest(lock), mountedSHA256=mount, rawSHA256=shot["rawSHA256"],
                         syntheticSeedSHA256=digest(seed)) and actual["rawSHA256"] == digest(dest / "phase-108.json"),
          "Baseline photograph identity differs")
    samples = raw["presentationMetrics"]["samples"]
    check([s["view"] for s in samples] == names and not any(s["cruise"] or s["seated"] or s["dock"]!="haven"
                                                           for s in samples), "Unexpected fixture state")
    for s in samples:
        eye, aim, fov = camera.JOINTS[s["view"]]
        delta = np.subtract(aim, eye)
        yaw = math.degrees(math.atan2(delta[1], delta[0]))
        pitch = math.degrees(math.atan2(delta[2], math.hypot(*delta[:2])))
        values = lambda text: [float(field.split("=")[1]) for field in text.split()]
        check(values(s["eye"]) == eye and s["fov"] == fov and
              np.allclose(values(s["rotation"]), [pitch, yaw, 0], atol=.005, rtol=0), s["view"])
    check(preflight()["actualInstalledAndStagedSHA256"] == mount, "R22 installation no longer matches")
    write(folder / "baseline.json", dict(passed=True, originalProgram=True, source=identity, capture=shot,
          installedAndStagedUnchanged=mount, ordinaryClient=True, personalSaveAccessed=False))


def shipping():
    import r8_capture as camera
    report = load(OUT / "reimport-verified.json")
    prepared = load(OUT / "prepared.json")
    cooked = load(OUT / "cooked.json")
    assembly = load(ASSEMBLY)
    check(assembly["variant"] == "A" and digest(SOURCE) == assembly["sha256"] == prepared["source"]
          == cooked["source"] == report["source"] and Path(assembly["source"]).resolve() == SOURCE
          and digest(ASSEMBLY) == prepared["assemblySHA256"] == report["assemblySHA256"]
          and assembly["changes"] == prepared["edits"] == report["edits"]
          and digest(OUT / "prepared.json") == report["preparedSHA256"]
          and digest(OUT / "cooked.json") == report["cookedSHA256"]
          and digest(OUT / "native-reopened.json") == report["reopenedSHA256"]
          and digest(OUT / "runtime.json") == prepared["runtimeSHA256"]
          and digest(OUT / "K01-helm.glb") == prepared["geometry"] == cooked["glbSHA256"] == report["geometry"],
          "Current assembly, native and cooked revision differ")
    base = load(NORMAL / "static.json")
    source = Path(base["root"])
    changed = {r["module"] for r in report["edits"]}
    old = load(source / CONFIG)
    modules = load(OUT / "runtime.json")["modules"]
    for a, b in zip(old["modules"], modules, strict=True):
        check(b == (dict(a, triangles=b["triangles"]) if a["name"] in changed else a), a["name"])
    config = OUT / "shipping-flightdeck.json"
    write(config, dict(old, modules=modules))
    delta = {CONFIG: (config, digest(config))}
    for name, record in cooked["patch"].items():
        delta[PAKS + name] = (OUT / "cooked_patch" / name, record["sha256"])
    check(report["passed"] and len(delta) == 4 and delta.keys() <= base["hashes"].keys(), "Invalid private mount")
    camera.OUT = OUT
    names1080 = ["whole", "rear", "overhead", "windscreen", "wall", "feet", "pilot-workspace-clean"]
    reference = room_cameras(camera, names1080[:-1])
    viewpoints = load(reference)["frames"]
    with tempfile.TemporaryDirectory(prefix="staged-", dir=OUT) as temporary:
        root = Path(temporary)
        hashes = {}
        retained_sources = {}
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
                retained_sources[k] = dict(path=str(src), sha256=h)
            dst = root / k
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            hashes[k] = h
        stage = dict(root=str(root), exe=str(root / EXE), hashes=hashes)
        mount = {k: hashes[k] for k in [EXE, *delta]}
        identity = dict(source=prepared["source"], assemblySHA256=digest(ASSEMBLY), reimportSHA256=digest(OUT / "reimport-verified.json"),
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
        for height, names in [(1080, names1080),
                              (720, ["pilot-workspace-clean"])]:
            selected = camera.photograph(stage, OUT, "haven", height, names, folder)
            dest = folder / "haven" / str(height)
            raw = load(dest / "phase-108.json")
            observed = load(dest / "mounted.json")
            check(observed["inputsSHA256"] == digest(lock) and observed["files"] == mount
                  and observed["rawSHA256"] == selected["rawSHA256"] == digest(dest / "phase-108.json")
                  and observed["images"] == selected["screenshots"] == {n + ".png": digest(dest / (n + ".png")) for n in names},
                  "Camera evidence is not tied to the mounted payload")
            results[str(height)] = dict(raw=selected["rawSHA256"], images=observed["images"])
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
        write(OUT / "isolated-shipping.json", dict(passed=True, client=hashes[EXE], baseline="normal-r22",
              geometry=report["geometry"], replaced={k: h for k, (_, h) in delta.items()},
              currentInputs=identity, cameraFolder=folder.name, captures=results, unchangedR22SHA256=after,
              matchedProgramSources=retained_sources,
              comparisonCameras=names1080[:-1], referenceSHA256=digest(reference),
              playerChoice=None, testAssembly="A", desktopInstalled=False))


STEPS = dict(prepare=prepare, import_meshes=native_import, reopen=reopen, cook=cook, shipping=shipping)


def resume_steps(identity):
    check(HOLD.is_file() and identity not in (REJECTED, revisions.R2) and all(load(SOURCE.parent / name)["sha256"] == identity
          for name in ("assembly-A.json", "assembly-B.json", "changes-r24.json")),
          "Need synchronized revised source and manifests")
    selected = dict(source=identity, assemblySHA256=digest(ASSEMBLY))
    revisions.activate(OUT, selected)
    if not (OUT / "prepared.json").exists():
        return list(STEPS)
    prepared = load(OUT / "prepared.json")
    check(prepared["source"] == identity and prepared["assemblySHA256"] == selected["assemblySHA256"]
          and prepared["geometry"] == digest(OUT / "K01-helm.glb"), "Prepared geometry is not this repair")
    if not (PART / "native-import.json").exists():
        return ["import_meshes", "reopen", "cook", "shipping"]
    if not (OUT / "native-import.json").is_file():
        return ["import_meshes", "reopen", "cook", "shipping"]
    native = load(OUT / "native-import.json")
    check(native.get("passed") and native.get("preparedSHA256") == digest(OUT / "prepared.json")
          and native.get("deltaSHA256") == digest(PART / "native-import.json"), "Partial or mismatched native import")
    if not (OUT / "native-reopened.json").exists():
        return ["reopen", "cook", "shipping"]
    reopened = load(OUT / "native-reopened.json")
    check(reopened["passed"] and reopened.get("source") == identity and reopened.get("geometry") == prepared["geometry"]
          and reopened.get("assemblySHA256") == selected["assemblySHA256"], "Readback belongs to another revision")
    return ["shipping"] if (OUT / "reimport-verified.json").exists() else ["cook", "shipping"]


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
        end = time.monotonic() + 1800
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
            proc.wait()
            raise
        finally:
            owned.close()
        write(logs / f"{step}-{attempt}-safety.json", dict(samples=samples, normalToken=True,
              observedPids=owned.history, exitCode=proc.returncode, windows=0, endpoints=0, unrelatedConsent=sorted(separate)))
        check(proc.returncode == 0, (step, log.name))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", choices=["preflight", "baseline", "before-r22", "checkpoint-r2", "resume-r2", "resume-r3", "all", *STEPS])
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check(guard.normal_token(guard.kernel.GetCurrentProcess()) and not STOP.exists(), "Stop or elevated token")
    if args.step == "before-r22":
        if args.worker:
            photograph_r22()
        else:
            logs = OUT / "before-r22/logs"
            logs.mkdir(parents=True, exist_ok=True)
            with acceptance_session(), reserve("build", timeout=60):
                monitored("before-r22", logs)
        return
    if args.step == "checkpoint-r2":
        snap = revisions.checkpoint(BASE, OUT)
        print("Recorded native r2 package identities:", len(snap["packages"]), "modules:", len(snap["modules"]))
        return
    if args.step == "resume-r2":
        raise ValueError("R2 retained for readback only; cooking and capture are closed")
    if args.step not in ("baseline", "preflight"):
        record = OUT / "active-r3.json"
        check(args.step == "resume-r3" or (args.worker and record.is_file()),
              "Only the explicit r3 resume can launch native acceptance")
        identity = digest(SOURCE)
        check(identity not in (REJECTED, revisions.R2), "Rejected R24 revision: do not cook or capture")
        if args.step != "resume-r3":
            check(load(record) == {"source":identity, "assemblySHA256":digest(ASSEMBLY)}, "R3 input changed")
    if args.worker:
        (baseline if args.step == "baseline" else STEPS[args.step])()
        return
    inventory = preflight()
    print(inventory, flush=True)
    if args.step == "preflight":
        return
    if args.step != "baseline":
        check(SOURCE.is_file() and ASSEMBLY.is_file(), "Awaiting R24 editable source and cumulative A manifest")
        check(digest(SOURCE) == load(ASSEMBLY)["sha256"], "Updated R24 source and assembly differ")
    if args.step in ("prepare", "all") and (OUT / "host").exists():
        check((OUT / "r22-private-baseline.json").exists() and not (OUT / "prepared.json").exists()
              and not (OUT / "native-reopened.json").exists(), "Host already contains a previous R24 attempt")
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    if args.step == "baseline":
        write(OUT / "preflight.json", inventory)
    steps = list(STEPS) if args.step == "all" else [args.step]
    try:
        with acceptance_session(), reserve("cook", timeout=60):
            if args.step == "resume-r3":
                steps = resume_steps(digest(SOURCE))
            for step in steps:
                monitored(step)
    except BaseException:
        if args.step != "baseline" and not STOP.exists():
            postflight()
        raise


if __name__ == "__main__":
    main()
