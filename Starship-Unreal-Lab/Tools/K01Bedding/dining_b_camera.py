"""Photograph the galley and the crew desk from the same positions in both isolated states."""
import os
from pathlib import Path
import re
import shutil
import sys

import upper_locker_camera as camera
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope
from service_wall_client import SEED, STUDY, game

OUT = STUDY / "galley-dining-b"
PREVIOUS = STUDY / "galley-berth-pocket-c/board-rack-b/bundle"
RELEASE = camera.EV / "K01Galley809/normal/static.json"
VIEWS = (
    ("galley.png", (-61, 32, 141), (-64, -211, 115), 76),
    ("meal.png", (145, 24, 145), (233, 249, 80), 68),
    ("hob.png", (-4, -52, 153), (-99, -230, 96), 68),
)

def vecs(index):
    return ",".join("FVector(" + ",".join(map(str, row[index])) + ")" for row in VIEWS)

def prepare():
    source = camera.SOURCE
    assert game.digest(source) == game.read(source.parent.parent / "observer/build.json")["sourceHashes"][camera.observe.OWNER]
    base = source.read_text("utf-8")
    start = base.index("        const FVector Eyes[]=")
    end = base.index("        const FVector Eye=", start)
    names = ",".join('TEXT("' + row[0] + '")' for row in VIEWS)
    angles = ",".join(str(row[3]) for row in VIEWS)
    block = (f"        const FVector Eyes[]={{{vecs(1)}}};\n"
             f"        const FVector Aims[]={{{vecs(2)}}};\n"
             f"        const TCHAR* Names[]={{{names}}};\n"
             f"        const float Fovs[]={{{angles}}};\n")
    start_mode = base.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end_mode = base.index("    if(!ActionsDone)", base.index("if(++Step==2)", start))
    code = base[start_mode:start] + block + base[end:end_mode]
    for match, replacement in (("SetFieldOfView(76)", "SetFieldOfView(Fovs[Step])"),
                               ('{"fov",76}', '{"fov",Fovs[Step]}'),
                               ("if(++Step==2)", f"if(++Step=={len(VIEWS)})")):
        assert code.count(match) == 1
        code = code.replace(match, replacement)
    part_ids = [178,179,180,181,1343,1344,1345,1346,1347,1348,1362,1363,1364]
    code, count = re.subn(r"const TCHAR\* Ids\[\]=\{[^;]+;", "const TCHAR* Ids[]={"+
                          ",".join(f'TEXT("part_{i:05d}")' for i in part_ids)+"};", code)
    assert count == 1
    pins = game.read(camera.RELEASE / "acceptance-plan.json")["options"].get("baseline_sources", {})
    owner = camera.observe.OWNER
    original = (camera.observe.LAB / pins[owner] if owner in pins else
                camera.observe.LAB / "Plugins/WayfarerRuntime/Source" / owner)
    assert game.digest(original) == game.read(camera.RELEASE / "static.json")["sourceHashes"][owner]
    native = original.read_text("utf-8")
    a = native.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    b = native.index("    if(!ActionsDone)",native.index("if(++Step==2)",a))
    path = OUT / "observer-source" / source.name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes((native[:a]+code+native[b:]).encode("utf-8"))
    return path

def photograph(state, height=720):
    bundle = {"before":PREVIOUS,"after":OUT/"bundle","finish":OUT/"finish/mounted"}[state]
    folder = OUT / "shipping" / state / str(height)
    build = game.read(OUT / "observer/build.json")
    binary = OUT / "observer" / build["binary"]
    assert build["hostRestored"] and game.digest(binary) == build["sha256"]
    pins = dict(native=build["sha256"], packet=game.digest(bundle / "files.json"),
                base=game.digest(RELEASE), seed=game.digest(SEED))

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for sample,(name,eye,aim,fov) in zip(metrics["samples"], VIEWS, strict=True):
            assert sample["file"] == name and sample["fov"] == fov and not sample["seated"]
            assert sample["cameraLocal"] == "X=%.3f Y=%.3f Z=%.3f" % eye
            assert sample["visible"]["part_00180"]
        if state != "before":
            baseline = game.read(OUT / "shipping/before" / str(height) / "captures.json")["samples"]
            for before,after in zip(baseline,metrics["samples"],strict=True):
                assert all(before[k] == after[k] for k in ("cameraLocal","rotation","fov","file"))

    if not (folder/"captures.json").is_file():
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=bundle,
                     height=height,base_version=809,seed=SEED,fixed_step=True,
                     distribution_check=check,expected_images=[row[0] for row in VIEWS])
        game.write(folder / "inputs.json", pins)
    assert game.read(folder / "inputs.json") == pins
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safe = game.read(folder / "client-safety.json")
    assert safe["windows"] == safe["endpoints"] == safe["exitCode"] == 0
    frames = game.read(folder / "captures.json")["images"]
    assert all(game.digest(folder/name) == sha for name,sha in frames.items())
    print(state,frames,flush=True)

if __name__ == "__main__":
    action = sys.argv[1]
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    with background_scope(OUT,task="K01 isolated galley and crew desk"):
        if action == "build":
            print(camera.observer(prepared=prepare(),output=OUT),flush=True)
        elif action in ("before","after","finish"):
            photograph(action, int(sys.argv[2]) if len(sys.argv) > 2 else 720)
        else:
            raise SystemExit("build | before | after | finish")
