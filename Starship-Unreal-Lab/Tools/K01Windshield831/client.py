"""Windshield in the normal MAIN830 ship assembly; isolated Shipping photography."""
import argparse
import os
import shutil
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
EV=LAB/"Automation/Evidence"
OUT=EV/"K01Windshield831"
PREV=EV/"K01ShellMatch830"
BASE=PREV/"assets/539f2259009c"
NORMAL=EV/"VesselSwitch821/normal"
SEED=EV/"Surface577/terminal-r10/shipping/720/crew-seed.json"
NAME="SM_K01_ForwardShell829"
sys.path[:0]=[str(LAB/"Tools/Exterior748"),str(LAB/"Tools/K01Bedding")]
from outlet827_stage import game,exterior,use_host_shell,background_scope
from meal_step_runtime_build import observe
from service_wall_b3_client import packet
from galley_open_client import prepare_playable

def build():
    from Build516.benchmark import H
    folder=OUT/"observer"
    folder.mkdir(parents=True,exist_ok=True)
    baseline=game.read(PREV/"observer/build.json")
    present="WayfarerRuntime/Private/WayfarerExteriorPresentation411.h"
    hashes=baseline["sourceHashes"].copy()
    opts=game.read(NORMAL/"acceptance-plan.json")["options"]
    pins={name:LAB/p for name,p in opts["baseline_sources"].items()}
    src=LAB/"Plugins/WayfarerRuntime/Source"
    for key in (present,observe.OWNER):
        pins[key]=PREV/"observer"/Path(key).name
    assert all(game.digest(pins.get(key,src/key))==sha for key,sha in hashes.items())
    def replace_pin(key,code):
        path=folder/Path(key).name
        raw=code.encode("utf8")
        if not path.is_file() or path.read_bytes()!=raw:
            path.write_bytes(raw)
        pins[key]=path
        hashes[key]=game.digest(path)
    code=pins[present].read_text("utf8")
    old=f'UStaticMesh* Forward = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/K01ShellMatch830/Meshes/{NAME}"));'
    new=f'''const TCHAR* NewWindshield = TEXT("/Game/K01Windshield831/Meshes/{NAME}");
        UStaticMesh* Forward = LoadObject<UStaticMesh>(nullptr, FPackageName::DoesPackageExist(NewWindshield) ? NewWindshield : TEXT("/Game/K01ShellMatch830/Meshes/{NAME}"));'''
    assert code.count(old)==1
    replace_pin(present,code.replace(old,new))
    audit=pins[observe.OWNER].read_text("utf8")
    start=audit.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {')
    end=audit.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){',start)
    replace_pin(observe.OWNER,audit[:start]+(HERE/"observer.inl").read_text("utf8")+"\n"+audit[end:])
    record=folder/"build.json"
    if not record.is_file() or game.read(record)["sourceHashes"]!=hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve("build"):
            observe.build(folder,809,isolated_sources=pins)
    receipt=game.read(record)
    exe=folder/receipt["binary"]
    assert receipt["hostRestored"] and receipt["sourceHashes"]==hashes and receipt["sha256"]==game.digest(exe)
    return exe

def shoot(state,assets=None,height=None):
    if height is None:
        for h in (1080,720):
            shoot(state,assets,h)
        return
    assert state in ("before","after") and height in (720,1080)
    after=state=="after"
    assert (assets is not None)==after
    exe=build()
    folder=OUT/"shipping"/state/str(height)
    overlay=packet(BASE/"mounted",assets/"bundle",assets/"mounted") if after else BASE/"mounted"
    inputs=dict(source=str(assets if after else BASE),overlaySHA256=game.digest(overlay/"files.json"))
    forward_count=game.read((assets if after else BASE)/"reopen.json")[NAME]["triangles"]
    frames=(["haven-glass.png"] if after else [])+["windshield-close.png","pilot-eye.png"]
    old_wide=game.read(PREV/"shipping/after"/str(height)/"captures.json")["samples"][1]
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        rows=metrics["samples"]
        assert [r["file"] for r in rows]==frames
        for row in rows:
            assert row["vpHeight"]==height and row["vpWidth"]==height*16//9
            assert row["external"]==(row["file"]!="pilot-eye.png")
            expected={"forward",*(f"part_{i:05}" for i in (1821,1822,1823,1838,1839,2484,2487,2488))}
            parts=row["meshParts"]
            assert set(parts)==expected,(expected-set(parts),row["file"])
            key="K01Windshield831" if after else "K01ShellMatch830"
            f=parts["forward"]
            assert f["collision"]==0 and f["triangles"]==forward_count and f["mesh"]==f"/Game/{key}/Meshes/{NAME}.{NAME}"
            for name in ("part_02484","part_02487","part_02488"):
                assert parts[name]["mesh"]==old_wide["meshParts"][name]["mesh"]
            if row["file"]=="haven-glass.png": old=old_wide
            elif after:
                before=game.read(OUT/"shipping/before"/str(height)/"captures.json")
                old=next(b for b in before["samples"] if b["file"]==row["file"])
                assert all(parts[p]==old["meshParts"][p] for p in expected-{"forward"})
            else: old=None
            if old:
                for k in ("file","camera","rotation","fov","external","exposure"):
                    assert old[k]==row[k],(k,old[k],row[k])
            if row["file"]=="pilot-eye.png":
                assert row["seated"] and row["fov"]==76
    if not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=exe,folder=folder,bundle_dir=overlay,seed=SEED,height=height,
                     base_version=821,fixed_step=True,expected_images=frames,distribution_check=check)
        game.write(folder/"inputs.json",inputs)
    else: assert game.read(folder/"inputs.json")==inputs,"capture belongs to different mounted bytes"
    phase=game.read(folder/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    safe=game.read(folder/"client-safety.json")
    assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    images=game.read(folder/"captures.json")
    assert images["clientSha256"]==game.digest(exe) and all(game.digest(folder/n)==sha for n,sha in images["images"].items())
    print(folder,flush=True)
    return folder

def playable(assets):
    prior=game.read(PREV/"playable.json")
    launch=Path(prior["launcher"])
    assert launch.is_file() and game.digest(launch)==prior["launcherSha256"]
    mounted=packet(BASE/"mounted",assets/"bundle",assets/"mounted")
    prepare_playable(build(),output=OUT,build_name="K01-Windshield-831-"+assets.name,release_manifest=NORMAL/"static.json",overlay=mounted)
    path=OUT/"playable.json"; receipt=game.read(path)
    launcher=Path(receipt["workingDirectory"])/launch.name
    if not launcher.exists(): shutil.copy2(launch,launcher)
    assert game.digest(launcher)==prior["launcherSha256"]
    save=Path(receipt["isolatedSave"])
    assert save.is_relative_to(launcher.parent) and save.stat().st_nlink==1
    game.write(path,dict(receipt,launcher=str(launcher),launcherSha256=prior["launcherSha256"],installedOnDesktop=False))
    return launcher

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","before","after","playable"))
    parser.add_argument("assets",nargs="?",type=Path)
    parser.add_argument("--height",choices=(720,1080),type=int)
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    with background_scope(OUT,task="K01 isolated windshield viewpoints"):
        if args.mode=="build":print(build())
        elif args.mode=="before":shoot("before",height=args.height)
        else:
            assets=args.assets.resolve(strict=True)
            if args.mode=="after":shoot("after",assets,args.height)
            else: print(playable(assets))
