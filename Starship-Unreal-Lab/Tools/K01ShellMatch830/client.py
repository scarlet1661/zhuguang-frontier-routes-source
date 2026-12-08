"""Ordinary isolated Kestrel assembly, camera-locked Shipping capture and playable."""
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
EV = LAB / "Automation/Evidence"
OUT = EV / "K01ShellMatch830"
BASE = EV / "K01FacetedShell828/final/photography/after-overlay"
NORMAL = EV / "VesselSwitch821/normal"
ORIGINAL = EV / "K01LowRidgeA1/observer-haven/WayfarerAssets382Audit.inl"
SEED = EV / "Surface577/terminal-r10/shipping/720/crew-seed.json"
FILES = ["stern-whole.png", "haven-glass.png"]
sys.path[:0] = [str(LAB / "Tools/Exterior748"), str(LAB / "Tools/K01Bedding")]
from outlet827_stage import game, exterior, use_host_shell, background_scope
from meal_step_runtime_build import observe
from service_wall_b3_client import packet
from galley_open_client import prepare_playable


def build():
    from Build516.benchmark import H
    folder = OUT / "observer"
    folder.mkdir(parents=True, exist_ok=True)
    hashes = game.read(NORMAL/"static.json")["sourceHashes"].copy()
    pins = {n:LAB/p for n,p in game.read(NORMAL/"acceptance-plan.json")["options"]["baseline_sources"].items()}
    src = LAB / "Plugins/WayfarerRuntime/Source"
    assert all(game.digest(pins.get(n, src/n)) == h for n,h in hashes.items())
    def pin(key, code):
        path = folder/Path(key).name
        path.write_bytes(code.encode("utf8"))
        pins[key] = path
        hashes[key] = game.digest(path)

    key = "WayfarerRuntime/Private/WayfarerExteriorPresentation411.h"
    code = pins.get(key,src/key).read_text("utf8")
    marker = '    UE_LOG(LogTemp,Display,TEXT("K01 exterior: MAIN588'
    assert code.count(marker) == 1
    pin(key,code.replace('#include "EngineUtils.h"', '#include "EngineUtils.h"\n#include "Misc/PackageName.h"')
                .replace(marker,(HERE/"configure.inl").read_text("utf8")+ "\n"+marker))
    audit = ORIGINAL.read_text("utf8")
    # The cameras come from the earlier two-view observer. Its D2 shoulder swap
    # belongs to an uninstalled experiment and must not be applied to either view.
    audit = audit[:audit.index('        static bool ShoulderPreviewApplied=')] + audit[audit.index('        const bool Close=Step==1;'):]
    anchor = '            Name=Close?TEXT("haven-glass.png")'
    extra = '''            for(TActorIterator<AActor> It(R.GetWorld());It;++It) if(It->ActorHasTag(TEXT("part_02484"))){
                TArray<UStaticMeshComponent*> Children;It->GetComponents(Children);
                for(auto* C:Children) if(C->GetFName()==FName(TEXT("K01ForwardShell829")) && C->GetStaticMesh()){
                    Meshes->SetObjectField(TEXT("forward829"),Make({{"mesh",C->GetStaticMesh()->GetPathName()},
                        {"triangles",int(C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles())},
                        {"visible",C->IsVisible()&&!It->IsHidden()},{"collision",int(C->GetCollisionEnabled())}}));
                }
            }
            for (const TCHAR* ShoeId : {TEXT("part_02190"),TEXT("part_02201"),TEXT("part_02218"),TEXT("part_02229")}) {
                for(TActorIterator<AActor> It(R.GetWorld()); It; ++It) if (It->ActorHasTag(FName(ShoeId))) {
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    if (C && C->GetStaticMesh()) Meshes->SetObjectField(ShoeId, Make({{"mesh",C->GetStaticMesh()->GetPathName()},
                        {"triangles",int(C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles())},{"collision",int(C->GetCollisionEnabled())}}));
                }
            }
'''
    assert audit.count(anchor) == 1
    pin(observe.OWNER,audit.replace(anchor,extra+anchor))
    record = folder/"build.json"
    if not record.is_file() or game.read(record)["sourceHashes"] != hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve("build"):
            observe.build(folder,809,isolated_sources=pins)
    meta=game.read(record)
    exe=folder/meta["binary"]
    assert meta["hostRestored"] and meta["sourceHashes"]==hashes and meta["sha256"]==game.digest(exe)
    return exe


def shoot(state, assets=None, height=1080):
    assert state in ("before","after")
    assert height in (720,1080)
    exe=build()
    dest=OUT/"shipping"/state/str(height)
    overlay=BASE if state=="before" else packet(BASE,assets/"bundle",assets/"mounted")
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        assert [r["file"] for r in m["samples"]]==FILES
        prior=game.read(EV/"K01LowRidgeA1/photography/before/1080/captures.json")["samples"]
        for row,old in zip(m["samples"],prior,strict=True):
            assert all(row[k]==old[k] for k in ("camera","rotation","fov","exposure","external"))
            parts=row["meshParts"]
            assert ("forward829" in parts)==(state=="after")
            for name in ("part_02484","part_02487","part_02488"):
                assert parts[name]["mesh"].startswith("/Game/K01ShellMatch830/")==(state=="after")
                assert parts[name]["collision"]==0
            if state=="after":
                models=game.read(assets/"reopen.json")
                for part,name in (("forward829","SM_K01_ForwardShell829"),*((i,i) for i in ("part_02484","part_02487","part_02488","part_02190","part_02201","part_02218","part_02229"))):
                    assert parts[part]["mesh"].startswith("/Game/K01ShellMatch830/")
                    assert parts[part]["triangles"]==models[name]["triangles"] and parts[part]["collision"]==0
                assert parts["forward829"]["visible"]
    mounted_inputs={"assets":str(assets),"package":game.digest(assets/"bundle/files.json")} if assets else None
    existing=(dest/"captures.json").is_file()
    if existing and mounted_inputs:
        assert (dest/"inputs.json").is_file() and game.read(dest/"inputs.json")==mounted_inputs, "Capture belongs to another package"
    if not existing:
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=exe,folder=dest,bundle_dir=overlay,seed=SEED,height=height,
                     base_version=821,fixed_step=True,expected_images=FILES,distribution_check=check)
    phase=game.read(dest/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    saf=game.read(dest/"client-safety.json")
    assert saf["exitCode"]==saf["endpoints"]==saf["windows"]==0
    ledger=game.read(dest/"captures.json")
    assert game.digest(exe)==ledger["clientSha256"] and all(game.digest(dest/k)==h for k,h in ledger["images"].items())
    if mounted_inputs and not existing:
        game.write(dest/"inputs.json",mounted_inputs)
    print(dest,flush=True)


def playable(assets):
    prepare_playable(build(),output=OUT,build_name="K01-Shell-Match-830-"+assets.name,
                     release_manifest=NORMAL/"static.json",overlay=assets/"mounted")
    receipt=OUT/"playable.json"
    data=game.read(receipt)
    release=game.read(EV/"K01Breakfast826/normal/static.json")
    src=Path(release["root"])/"逐光.exe"
    launcher=Path(data["workingDirectory"])/src.name
    assert game.digest(src)==release["hashes"][src.name]
    if not launcher.exists():shutil.copy2(src,launcher)
    assert game.digest(launcher)==game.digest(src)
    local_save=Path(data["isolatedSave"])
    assert local_save.is_relative_to(launcher.parent) and local_save.stat().st_nlink==1
    assert "WayfarerDesktopProfile".encode("utf-16le") not in launcher.read_bytes()
    game.write(receipt,dict(data,launcher=str(launcher),launcherSha256=game.digest(src),
                            content="K-01 MAIN830 reference fit, independent of MAIN829",installedOnDesktop=False))


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    if exe:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
    use_host_shell()
    with background_scope(OUT,task="K01 complete hinge-free shell"):
        mode=sys.argv[1]
        if mode=="build":print(build())
        elif mode=="before":shoot(mode)
        elif mode=="after":shoot(mode,Path(sys.argv[2]).resolve())
        elif mode=="playable":playable(Path(sys.argv[2]).resolve())
