"""Build and exercise the left table warmer in a separate ordinary Shipping client."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

from mess_wall_a2_client import OUT as PREVIOUS, BASE, LAB, SEED, game
from galley_open_client import prepare_playable
from galley_upper_client import use_host_shell
from meal_step_runtime_build import BASE as GALLEY, OUT as CABINET, RELEASE, observe
from service_wall_b3_client import background_scope

OUT = BASE / "mess-warming-c"
PATCH = OUT / "indicator-r1"
HERE = Path(__file__).resolve().parent
NAMES = ["meal-closed.png", "warmer-off.png", "warmer-on.png"]


def edit(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def source_pins():
    frozen = game.read(PREVIOUS / "observer/build.json")["sourceHashes"]
    root = LAB / "Plugins/WayfarerRuntime/Source"
    fallback = [game.read(folder / "acceptance-plan.json")["options"].get("baseline_sources", {})
                for folder in (RELEASE, observe.EV / "K01Bedding786/normal")]
    earlier = BASE.parent / "living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"
    pins = {}
    for key, sha in frozen.items():
        if (root / key).is_file() and game.digest(root / key) == sha:
            continue
        paths = [PREVIOUS / "observer-source" / Path(key).name, CABINET / "source" / key,
                 GALLEY / "source-final" / key, earlier / key]
        paths += [LAB / p[key] for p in fallback if key in p]
        pins[key] = next(p for p in paths if p.is_file() and game.digest(p) == sha)

    def change(relative, fn):
        key = "WayfarerRuntime/" + relative
        src = pins.get(key, root / key)
        assert game.digest(src) == frozen[key]
        dest = OUT / "source" / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(fn(src.read_text("utf-8")).encode("utf-8"))
        pins[key] = dest

    def header(s):
        s = edit(s, "    bool GalleyDoorIsOpen", """    bool WarmerAt(const FVector& Eye,const FVector& Forward,const AActor* Player) const;
    bool IsWarmerOn() const {return WarmerOn;}
    void ToggleWarmer();
    bool GalleyDoorIsOpen""")
        return edit(s, "    void MountGalleyDoors();", """    TWeakObjectPtr<UMaterialInstanceDynamic> WarmerLens;
    bool WarmerOn=false;
    void MountWarmer();
    void MountGalleyDoors();""")

    def bunk(s):
        anchor = "void AWayfarerCabinPresentation::MountGalleyDoors()\n{"
        return edit(s, anchor, anchor + "\n    MountWarmer();") + "\n" + (HERE / "mess_warmer_runtime.cpp.inc").read_text("utf-8")

    change("Public/WayfarerCabinPresentation.h", header)
    change("Private/WayfarerBunkPresentation.cpp", bunk)
    change("Private/WayfarerInteraction.cpp", lambda s: edit(s, "        const FString Galley=Cabin->GalleyDoorAt",
           '        if(Cabin->WarmerAt(Eye,Forward,Player))return TEXT("mess_warmer");\n        const FString Galley=Cabin->GalleyDoorAt'))
    change("Private/WayfarerGameRuntime.cpp", lambda s: edit(s, 'else if((Id==TEXT("galley_fridge")',
           'else if(Id==TEXT("mess_warmer")&&Cabin)Cabin->ToggleWarmer();else if((Id==TEXT("galley_fridge")'))
    change("Private/WayfarerClientHUD.cpp", lambda s: edit(s, '        if(Id==TEXT("galley_cabinet")',
           '        if(Id==TEXT("mess_warmer"))return FString();\n        if(Id==TEXT("galley_cabinet")'))
    change("Private/WayfarerAssets382Audit.inl", lambda s: edit(s, (HERE / "mess_wall_a2_observer.inl").read_text("utf-8"),
                                                             (HERE / "mess_warmer_observer.inl").read_text("utf-8")))
    wanted = dict(frozen, **{k: game.digest(v) for k,v in pins.items()})
    game.write(OUT / "runtime-source.json", {key: wanted[key] for key in wanted if wanted[key] != frozen[key]})
    return pins, wanted


def binary():
    root = OUT / "observer"
    spec = game.read(root / "build.json")
    exe = root / spec["binary"]
    assert spec["hostRestored"] and game.digest(exe) == spec["sha256"]
    return exe


def build():
    from Build516.benchmark import H
    pins, wanted = source_pins()
    folder = OUT / "observer"
    receipt = folder / "build.json"
    if not receipt.exists() or game.read(receipt)["sourceHashes"] != wanted:
        observe.exterior.observe_stop_request()
        game.guard.idle(H)
        with observe.exterior.reserve("build"):
            observe.build(folder, 754, isolated_sources=pins)
    assert game.read(receipt)["sourceHashes"] == wanted
    return binary()


def capture(height, hot_icon=False):
    variant = OUT / "hot-icon" if hot_icon else PATCH
    folder = (variant if hot_icon else OUT) / "shipping" / str(height)
    old = PREVIOUS / "shipping/after/720"
    ref = game.read(old / "captures.json")
    assert game.digest(old / "meal-closed.png") == ref["images"]["meal-closed.png"]
    old_aisle = next(r for r in ref["samples"] if r["file"] == "meal-closed.png")
    mounted = variant / "mounted"
    exe = binary()
    pins = dict(client=game.digest(exe), bundle=game.digest(mounted / "files.json"),
                seed=game.digest(SEED), reference=game.digest(old / "captures.json"))
    assert pins["seed"] == game.read(old / "inputs.json")["seed"]

    def check(metrics):
        assert all(metrics[k] for k in ("passed","normalEntry","normalSessionUnchanged","actualBoundE","returnedOff"))
        aisle, off, on = metrics["samples"]
        assert [r["file"] for r in (aisle,off,on)] == NAMES
        for k in ("cameraLocal","targetLocal","fov","rotation"):
            assert aisle[k] == old_aisle[k] and off[k] == on[k], k
        assert [r["lensIntensity"] for r in (aisle,off,on)] == [0,0,24]
    if not (folder / "captures.json").is_file():
        observe.exterior.observe_stop_request()
        game.capture("Distribution725", binary=exe, folder=folder, bundle_dir=mounted, height=height,
                     seed=SEED, base_version=809, fixed_step=True, expected_images=NAMES, distribution_check=check)
        game.write(folder / "inputs.json", pins)
    assert game.read(folder / "inputs.json") == pins
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    photos = game.read(folder / "captures.json")
    assert all(game.digest(folder / name) == photos["images"][name] for name in NAMES)
    return folder


def playable(hot_icon=False):
    variant = OUT / "hot-icon" if hot_icon else PATCH
    tag = game.digest(variant / "mounted/files.json")[:8]
    prepare_playable(binary(), output=variant, build_name="K01-Mess-Warming-C-" + tag)
    if hot_icon:
        link = variant / "试玩红隼保温递餐台.lnk"
    else:
        shutil.copy2(variant / "playable.json", OUT / "playable.json")
        link = OUT / "试玩红隼保温递餐台.lnk"
    receipt = game.read(variant / "playable.json")
    env = dict(os.environ, WF_WARMER_EXE=receipt["executable"], WF_WARMER_ARGS=receipt["arguments"],
               WF_WARMER_CWD=receipt["workingDirectory"], WF_WARMER_LINK=str(link))
    shortcut = """$ErrorActionPreference='Stop'
$s=New-Object -ComObject WScript.Shell
$l=$s.CreateShortcut($env:WF_WARMER_LINK)
$l.TargetPath=$env:WF_WARMER_EXE
$l.Arguments=$env:WF_WARMER_ARGS
$l.WorkingDirectory=$env:WF_WARMER_CWD
$l.Save()
$v=$s.CreateShortcut($env:WF_WARMER_LINK)
if(($v.TargetPath -ne $env:WF_WARMER_EXE) -or ($v.Arguments -ne $env:WF_WARMER_ARGS) -or ($v.WorkingDirectory -ne $env:WF_WARMER_CWD)){throw 'Shortcut verification failed'}
"""
    subprocess.run([env["WF_AUDIT_POWERSHELL"], "-NoProfile", "-NonInteractive", "-Command", shortcut],
                   check=True, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    return link


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare","build","capture","playable"))
    cli.add_argument("height", nargs="?", choices=(720,1080), type=int, default=720)
    cli.add_argument("--hot-icon", action="store_true", help="use the marked warmer overlay and preserve its predecessor")
    args = cli.parse_args()
    action = args.action
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 mess warmer isolated Shipping"):
        if action == "prepare":
            print(source_pins()[1][observe.OWNER])
        elif action == "build":
            print(build())
        elif action == "capture":
            print(capture(args.height,args.hot_icon))
        else:
            print(playable(args.hot_icon))
