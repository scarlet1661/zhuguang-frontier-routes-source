"""Stage the mess wall and both photographic prints above the playable fine seat."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

from galley_open_client import BASE, LAB, RELEASE, SEED, exterior, game, prepare_playable
from galley_dining_b_finish_stage import stage_dependencies
from galley_upper_client import use_host_shell
from meal_flush_client import shipping_binary
from service_wall_b3_client import background_scope, packet
from CargoDeck753.prepare import run_editor


OUT = BASE / "mess-backwall-a2"
PRIOR = BASE / "seat-b-fine"
PRINTS = OUT / "prints"
PRINT_ROOT = "/Game/Wayfarer/K01MessA2/"
HERE = Path(__file__).resolve().parent


def build_observer():
    from meal_step_runtime_build import BASE as galley_runtime, OUT as mess_runtime, observe
    from Build516.benchmark import H
    saved = game.read(mess_runtime / "observer/build.json")["sourceHashes"]
    stock = LAB / "Plugins/WayfarerRuntime/Source"
    maps = [game.read(path / "acceptance-plan.json")["options"].get("baseline_sources", {})
            for path in (RELEASE.parent, observe.EV / "K01Bedding786/normal")]
    earlier = BASE.parent / "living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"
    pins = {}
    for key, sha in saved.items():
        if (stock / key).is_file() and game.digest(stock / key) == sha:
            continue
        options = [mess_runtime / "source" / key, galley_runtime / "source-final" / key, earlier / key]
        options.extend(LAB / m[key] for m in maps if key in m)
        pins[key] = next(path for path in options if path.is_file() and game.digest(path) == sha)
    original = pins.get(observe.OWNER, stock / observe.OWNER).read_text("utf-8")
    old = (HERE / "meal_step_runtime_observer.inl").read_text("utf-8")
    new = (HERE / "mess_wall_a2_observer.inl").read_text("utf-8")
    assert original.count(old) == 1
    src = OUT / "observer-source" / Path(observe.OWNER).name
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(original.replace(old,new).encode("utf-8"))
    pins[observe.OWNER] = src
    wanted = dict(saved, **{observe.OWNER: game.digest(src)})
    folder = OUT / "observer"
    receipt = folder / "build.json"
    if not receipt.is_file():
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve("build"):
            observe.build(folder, 754, isolated_sources=pins)
    report = game.read(receipt)
    assert report["hostRestored"] and report["sourceHashes"] == wanted
    binary = folder / report["binary"]
    assert game.digest(binary) == report["sha256"]
    return binary


def stage():
    model = OUT / "model"
    spec = model / "geometry.json"
    parts = game.read(spec)["assets"]
    paths = [row["asset"] for row in parts.values()]
    assert set(parts) == {"part_00195", "part_00196", "part_00197", "part_01376"}
    print_files = {}
    for rel, sha in game.read(PRINTS / "native-ready.json").items():
        name = "/Game/" + Path(rel).relative_to("Content").with_suffix("").as_posix()
        source = PRINTS / "native" / rel
        assert game.digest(source) == sha
        print_files[name] = source
    assert set(print_files) == {PRINT_ROOT + prefix + "_K01_Print" + n for n in ("02", "03") for prefix in ("T", "M")}
    slots = {part: {s: row.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s)
                    for s in row["slots"]} for part, row in parts.items()}
    files = exterior.dependencies(dict(enumerate(paths + sorted({p for d in slots.values() for p in d.values()}))))
    assert all(exterior.relative(p) in files or p in print_files for d in slots.values() for p in d.values())
    input_pin = dict(model=game.digest(spec), prints=game.digest(PRINTS / "native-ready.json"),
                     nativeCommandlet=game.digest(LAB / "Tools/CargoDeck753/native.py"), stock={})
    cabinets = LAB / "Automation/Evidence/K01CabinLockers760"
    cabinet_files = game.read(cabinets / "native-ready.json")
    cabinet_specs = game.read(cabinets / "native-reopen.json")
    (OUT / "fbx").mkdir(parents=True, exist_ok=True)
    shutil.copy2(spec, OUT / "geometry.json")
    for key, row in parts.items():
        rel = exterior.relative(row["asset"])
        input_pin["stock"][key] = game.digest(files[rel])
        if key in cabinet_specs:
            assert input_pin["stock"][key] == cabinet_files[rel.as_posix()]
            assert row["sourceTriangles"] == sum(cabinet_specs[key]["lods"][0]["counts"])
            assert row["sourceSlots"] == [group[0] for group in cabinet_specs[key]["materials"]]
        fbx = model / "fbx" / (rel.stem + ".fbx")
        assert row["sha256"] == game.digest(fbx)
        shutil.copy2(fbx, OUT / "fbx" / fbx.name)
    ready = OUT / "native-ready.json"
    if not (OUT / "bundle/files.json").exists():
        exterior.OUT = OUT
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with stage_dependencies(files, print_files):
            if ready.exists():
                assert game.read(OUT / "input-hashes.json") == input_pin
                for rel, sha in game.read(ready).items():
                    src = OUT / "native" / rel
                    assert game.digest(src) == sha
                    shutil.copy2(src,game.host / rel)
            else:
                run_editor("import", OUT)
                run_editor("reopen", OUT)
                checked = game.read(OUT / "native-reopen.json")
                assert checked == game.read(OUT / "native-import.json")
                saved = {}
                for key,row in parts.items():
                    assert dict(checked[key]["materials"]) == slots[key]
                    rel = exterior.relative(row["asset"])
                    dest = OUT / "native" / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(game.host / rel, dest)
                    saved[rel.as_posix()] = game.digest(dest)
                game.write(OUT / "input-hashes.json", input_pin)
                game.write(ready, saved)
            game.write(OUT / "asset.json", dict(asset=paths[0],cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(paths[0][6:]),"K01MessWall-" + game.digest(ready)[:12],assets_only=True,
                        extra_assets=paths[1:] + list(print_files),container_name="z"*57 + "K01MessWallA2_818_P")
    assert game.read(OUT / "input-hashes.json") == input_pin
    return packet(PRIOR / "mounted", OUT / "bundle", OUT / "mounted")


def capture(state, height):
    report = game.read(OUT / "observer/build.json")
    binary = OUT / "observer" / report["binary"]
    assert report["hostRestored"] and game.digest(binary) == report["sha256"]
    folder = OUT / "shipping" / state / str(height)
    mounted = (PRIOR if state == "before" else OUT) / "mounted"
    names = ["meal-closed.png", "photo-pocket.png"]
    old = game.read(PRIOR / "shipping/720/captures.json")["samples"][0]
    assert game.digest(PRIOR / "shipping/720/meal-closed.png") == game.read(PRIOR / "shipping/720/captures.json")["images"][names[0]]
    pins = dict(client=game.digest(binary), bundle=game.digest(mounted / "files.json"), seed=game.digest(SEED))
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        aisle, close = metrics["samples"]
        assert all(aisle[k] == old[k] for k in ("file","cameraLocal","targetLocal","rotation","fov"))
        assert close["cameraLocal"] == "X=129.000 Y=202.000 Z=133.000" and close["targetLocal"] == "X=153.000 Y=292.000 Z=117.000" and close["fov"] == 48
        for row in (aisle, close):
            for n in ("02","03"):
                owner = "M_K01_Print" + n
                expected = PRINT_ROOT + owner + "." + owner if state == "after" else ""
                assert row["print" + n] == expected, (row,expected)
    if not (folder / "captures.json").exists():
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=mounted,height=height,seed=SEED,
                     base_version=809,fixed_step=True,expected_images=names,distribution_check=check)
        game.write(folder / "inputs.json", pins)
    assert game.read(folder / "inputs.json") == pins
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safe = game.read(folder / "client-safety.json")
    assert safe["exitCode"] == safe["windows"] == safe["endpoints"] == 0
    assert all(game.digest(folder / name) == sha for name,sha in game.read(folder / "captures.json")["images"].items())
    return folder


def playable():
    tag = game.digest(OUT / "mounted/files.json")[:8]
    prepare_playable(shipping_binary(),output=OUT,build_name="K01-Mess-Wall-A2-" + tag)
    env = dict(os.environ, WF_MESS_RECEIPT=str(OUT / "playable.json"),
               WF_MESS_LINK=str(OUT / "试玩红隼餐区照片墙.lnk"))
    shortcut = """$ErrorActionPreference='Stop'
$r=Get-Content -Raw -Encoding utf8 -LiteralPath $env:WF_MESS_RECEIPT|ConvertFrom-Json
$s=New-Object -ComObject WScript.Shell
$l=$s.CreateShortcut($env:WF_MESS_LINK)
$l.TargetPath=$r.executable
$l.Arguments=$r.arguments
$l.WorkingDirectory=$r.workingDirectory
$l.Save()
$v=$s.CreateShortcut($env:WF_MESS_LINK)
if(($v.TargetPath -ne $r.executable) -or ($v.Arguments -ne $r.arguments) -or ($v.WorkingDirectory -ne $r.workingDirectory)){throw 'Shortcut did not retain the isolated launch profile'}
"""
    subprocess.run([os.environ["WF_AUDIT_POWERSHELL"], "-NoProfile", "-NonInteractive", "-Command", shortcut],
                   env=env, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return env["WF_MESS_LINK"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","stage","before","after","playable"))
    parser.add_argument("height",nargs="?",type=int,default=720,choices=(720,1080))
    args = parser.parse_args()
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    with background_scope(OUT,task="K01 mess wall isolated Shipping"):
        if args.action == "build":
            print(build_observer(), flush=True)
        elif args.action == "stage":
            print(stage(), flush=True)
        elif args.action == "playable":
            print(playable(),flush=True)
        else:
            print(capture(args.action,args.height), flush=True)
