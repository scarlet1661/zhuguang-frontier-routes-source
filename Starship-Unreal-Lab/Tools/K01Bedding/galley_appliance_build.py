"""Build the isolated, playable B galley door preview against MAIN809 source hashes."""
import os
from pathlib import Path
import shutil
import sys

from upper_locker_camera import observe,game
from service_wall_client import STUDY
from service_wall_b3_client import background_scope
from galley_upper_client import use_host_shell

OUT=STUDY/"galley-dining-b/open-doors/runtime"
RELEASE=observe.EV/"K01Galley809/normal"
TOOLS=Path(__file__).resolve().parent


def sources():
    root=observe.LAB/"Plugins/WayfarerRuntime/Source"
    frozen=game.read(RELEASE/"static.json")["sourceHashes"]
    fallback=game.read(RELEASE/"acceptance-plan.json")["options"].get("baseline_sources",{})
    earlier=STUDY/"living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"
    older=game.read(observe.EV/"K01Bedding786/normal/acceptance-plan.json")["options"].get("baseline_sources",{})
    pins={}
    for n,h in frozen.items():
        if game.digest(root/n)==h:continue
        choices=[observe.LAB/m[n] for m in (fallback,older) if n in m]+[earlier/n]
        pins[n]=next(p for p in choices if p.is_file() and game.digest(p)==h)

    def stage(relative, substitutions=(), append=None, observer=False):
        key="WayfarerRuntime/"+relative
        original=pins.get(key,root/key)
        assert game.digest(original)==frozen[key]
        src=original.read_text("utf-8")
        if observer:
            start=src.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
            end=src.index("    if(!ActionsDone)",src.index("if(++Step==2)",start))
            src=src[:start]+(TOOLS/"galley_appliance_observer.inl").read_text("utf-8")+"\n"+src[end:]
        for before,after in substitutions:
            assert src.count(before)==1, (relative,before[:65])
            src=src.replace(before,after)
        if append:
            src+="\n"+(TOOLS/append).read_text("utf-8")
        dest=OUT/"source-final"/key
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(src.encode("utf-8"))
        pins[key]=dest

    stage("Public/WayfarerCabinPresentation.h",[
        ("class UFont;","class UFont;\nclass UBoxComponent;\nclass USpotLightComponent;"),
        ("    bool BunkDoorIsOpen", """    FString GalleyDoorAt(const FVector& Eye,const FVector& Forward,const AActor* Player) const;
    bool GalleyDoorIsOpen(const FString& Id) const;
    void ToggleGalleyDoor(const FString& Id);
    bool BunkDoorIsOpen"""),
        ("    FBunkDoor BunkDoors[2];","""    struct FGalleyDoor {
        TWeakObjectPtr<USceneComponent> Hinge;
        TWeakObjectPtr<UBoxComponent> Face, Pull;
        float Angle=0.f;
        bool Open=false;
    };
    FGalleyDoor GalleyDoors[2];
    TWeakObjectPtr<USpotLightComponent> GalleyColdLight;
    void MountGalleyDoors();
    void AdvanceGalleyDoors(float Delta);
    FBunkDoor BunkDoors[2];""")])
    stage("Private/WayfarerBunkPresentation.cpp",append="galley_appliance_doors.cpp.inc")
    stage("Private/WayfarerCabinPresentation.cpp",[
        ("    const bool HasBunkDoors=MountBunkDoors();","    MountGalleyDoors();\n    const bool HasBunkDoors=MountBunkDoors();"),
        ("    AdvanceBunkDoors(Game.Paused ? 0.f : Delta);","    AdvanceGalleyDoors(Game.Paused ? 0.f : Delta);\n    AdvanceBunkDoors(Game.Paused ? 0.f : Delta);")])
    stage("Private/WayfarerInteraction.cpp",[("    FVector BunkPoint=FVector::ZeroVector;","""    if(Cabin&&Game->Started&&!PursuitPractice.IsSet()&&!Player->HasVesselSeat()){
        const FString Galley=Cabin->GalleyDoorAt(Eye,Forward,Player);
        if(!Galley.IsEmpty())return Galley;
    }
    FVector BunkPoint=FVector::ZeroVector;""")])
    stage("Private/WayfarerGameRuntime.cpp",[('else if((Id==TEXT("bunk_left")','else if((Id==TEXT("galley_fridge")||Id==TEXT("galley_oven"))&&Cabin)Cabin->ToggleGalleyDoor(Id);else if((Id==TEXT("bunk_left")')])
    stage("Private/WayfarerClientHUD.cpp",[('        if((Id==TEXT("bunk_left")','''        if(Id==TEXT("galley_fridge") && Runtime->Cabin)return Runtime->Cabin->GalleyDoorIsOpen(Id)?TEXT("E 关冰箱"):TEXT("E 开冰箱");
        if(Id==TEXT("galley_oven") && Runtime->Cabin)return Runtime->Cabin->GalleyDoorIsOpen(Id)?TEXT("E 关烤箱"):TEXT("E 开烤箱");
        if((Id==TEXT("bunk_left")''')])
    stage("Private/WayfarerAssets382Audit.inl",observer=True)
    return pins,frozen


def build():
    pins,frozen=sources()
    from Build516.benchmark import H
    folder=OUT/"observer-final"
    wanted=dict(frozen,**{k:game.digest(p) for k,p in pins.items()})
    if not (folder/"build.json").is_file() or game.read(folder/"build.json")["sourceHashes"]!=wanted:
        observe.exterior.observe_stop_request()
        game.guard.idle(H)
        with observe.exterior.reserve("build"):
            observe.build(folder,754,isolated_sources=pins)
    report=game.read(folder/"build.json")
    binary=folder/report["binary"]
    assert report["hostRestored"] and report["sourceHashes"]==wanted and report["sha256"]==game.digest(binary)
    print(binary,flush=True)


if __name__=="__main__":
    if exe:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
    use_host_shell()
    with background_scope(OUT,task="K01 isolated playable oven and refrigerator"):
        if sys.argv[1:]==["prepare"]: sources()
        else: build()
