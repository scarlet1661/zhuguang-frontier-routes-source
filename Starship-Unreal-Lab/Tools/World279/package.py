"""Incremental, unpublished candidate using the completed MAIN278 build host."""
import ctypes, os, shutil, sys, uuid
from pathlib import Path
sys.dont_write_bytecode=True
import native
from shipping import base,flight,LAB,E,HOST,SOURCE,guard,sha,read,write
HERE=native.HERE
OUT=native.OUT
BASE_DEST=LAB/"Builds"/("World279-test-"+HOST.name)
DEST=Path(str(BASE_DEST)+"-r2") if (OUT/"plan.json").exists() and read(OUT/"plan.json").get("revision")==2 else BASE_DEST
MARKER=HOST/"world279-shipping-marker.json"
CHANGES=("Private/WayfarerFlightVisuals.cpp","Private/WayfarerWorldReference.cpp","Public/WayfarerWorldReference.h")

def prepare():
    assert not MARKER.exists() and not DEST.exists()
    native.idle(HOST)
    old=read(E/"World278-20261101/plan.json")
    assert old==read(HOST/"world278-shipping-marker.json") and old["hostHashes"]==flight.hashes(HOST)
    assert read(E/"World278-20261101/container-review.json")["verified"]
    changed={(SOURCE/"WayfarerRuntime"/rel).as_posix() for rel in CHANGES}
    assert all(sha(LAB/n)==h for n,h in old["production"].items() if n.replace("\\","/") not in changed)
    current=flight.hashes(LAB)
    assert current.keys()==old["sourceHashes"].keys()
    assert {k for k,v in old["sourceHashes"].items() if v!=current[k]}=={"WayfarerRuntime/"+r for r in CHANGES}
    module=HOST/SOURCE/"WayfarerRuntime"
    audit=module/"Private/WayfarerRuntimeAuditCommandlet.cpp"
    cfg=HOST/"Config/DefaultGame.ini";backup=OUT/"previous-host"
    assets=read(OUT/"native-assets.json")
    assert all(not (HOST/n).exists() and sha(native.HOST/n)==h for n,h in assets.items())
    oldConfig=cfg.read_text("utf-8-sig")
    assert oldConfig.count("WorldReferences=True")==1 and "InertialStars=" not in oldConfig
    oldAudit=audit.read_text("utf-8-sig")
    needle="    if(!IsRunningCommandlet()"
    assert oldAudit.count(needle)==1
    newAudit=base.replace_once(oldAudit,'#include "FileHelpers.h"','#include "FileHelpers.h"\n#include "StarScene.inl"')
    newAudit=base.replace_once(newAudit,needle,'    if(FParse::Param(FCommandLine::Get(),TEXT("star279-test")))return RunStarScene279();\n'+needle)
    expected="ObserveWorld278(R,*PC)"
    obs=module/"Private/Observe.inl";assert expected in (module/"Private/FlightRuntime.inl").read_text("utf8")
    observer=obs.read_text("utf-8-sig");anchor="    List Disks;"
    observer=base.replace_once(observer,anchor,'    Check(TEXT("inertial field owns the sky in valid flight"),!Plan.Valid||(B(Actor,"starFieldVisible")&&I(Actor,"legacyStarsSuppressed")==650));\n'+anchor)
    backup.mkdir()
    for rel in (*CHANGES,"Private/WayfarerRuntimeAuditCommandlet.cpp","Private/Observe.inl"):
        dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(module/rel,dest)
    shutil.copy2(cfg,backup/cfg.name)
    for n,h in assets.items():base.checked_copy(native.HOST/n,HOST/n,h)
    for rel in CHANGES:shutil.copy2(LAB/SOURCE/"WayfarerRuntime"/rel,module/rel)
    shutil.copy2(HERE/"StarScene.inl",module/"Private/StarScene.inl")
    audit.write_text(newAudit,"utf-8");obs.write_text(observer,"utf-8")
    cfg.write_text(oldConfig.replace("WorldReferences=True","WorldReferences=True\nInertialStars=True")+'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World279")\n',"utf-8")
    plan=dict(task="MAIN279",testOnly=True,desktopEligible=False,candidate=str(DEST),host=str(HOST),assets=assets,
              code=flight.hashes(LAB),hostCode=flight.hashes(HOST),config=sha(cfg),fixture=uuid.uuid4().hex)
    write(OUT/"plan.json",plan);write(MARKER,plan)

def paths():
    plan=read(OUT/"plan.json")
    assert plan==read(MARKER) and plan["testOnly"] and not plan["desktopEligible"] and plan["candidate"]==str(DEST)
    assert sha(HOST/"Config/DefaultGame.ini")==plan["config"] and all(sha(HOST/n)==h for n,h in plan["assets"].items())
    assert flight.hashes(HOST)==plan["hostCode"] and flight.hashes(LAB)==plan["code"]
    return HOST,DEST

def precision_fix():
    native.idle(HOST)
    p=read(OUT/"plan.json");module=HOST/SOURCE/"WayfarerRuntime"
    assert p==read(MARKER) and p["hostCode"]==flight.hashes(HOST) and DEST==BASE_DEST
    failed=read(OUT/"scene/star279-first.json")
    assert not failed["passed"] and .43<failed["maxDepthErrorCm"]<.45
    rel="Private/WayfarerWorldReference.cpp"
    current=flight.hashes(LAB)
    assert current.keys()==p["code"].keys() and [k for k,h in current.items() if h!=p["code"][k]]==["WayfarerRuntime/"+rel]
    old=(module/rel).read_text("utf-8-sig")
    assert base.replace_once(old,"PI*.5","UE_DOUBLE_HALF_PI")== (LAB/SOURCE/"WayfarerRuntime"/rel).read_text("utf-8-sig")
    dest=Path(str(BASE_DEST)+"-r2");assert not dest.exists()
    backup=OUT/"revision1";backup.mkdir()
    for name in ("static.json","plan.json","container-review.json"):shutil.copy2(OUT/name,backup/name)
    shutil.copy2(module/rel,backup/"WayfarerWorldReference.cpp")
    shutil.copy2(LAB/SOURCE/"WayfarerRuntime"/rel,module/rel)
    shutil.copy2(HERE/"StarScene.inl",module/"Private/StarScene.inl")
    p.update(revision=2,candidate=str(dest),fixture=uuid.uuid4().hex,code=current,hostCode=flight.hashes(HOST))
    write(OUT/"plan.json",p);write(MARKER,p)

def build():
    paths();native.idle(HOST)
    if DEST.exists():raise RuntimeError("This revision already has an archive. Retain it and prepare a new revision.")
    base.paths=paths;base.OUT=OUT;base.build()

def scene():
    paths();native.idle(HOST)
    plan=read(OUT/"plan.json")
    env=os.environ.copy();env.update(WAYFARER_STAR_FIXTURE=plan["fixture"],WAYFARER_STARS_FIXED="MAIN279",WAYFARER_COMMANDLET="1")
    args=[str(base.ENGINE/"Binaries/Win64/UnrealEditor-Cmd.exe"),str(HOST/"WayfarerCandidate.uproject"),"-run=WayfarerRuntimeAudit","-star279-test",*native.FLAGS]
    for phase in ("first","reload"):
        if phase=="reload":args.append("-star279-reload")
        folder=HOST/"Automation/Verification"/("save_star279_"+plan["fixture"])
        target=(folder if plan.get("revision")==2 else HOST)/("star279-"+phase+".json")
        evidence=OUT/("scene-r2" if plan.get("revision")==2 else "scene")
        assert not target.exists(),"Stale result"
        code=native.hidden(args,HOST,env,phase,evidence)
        if target.exists():shutil.copy2(target,evidence/target.name)
        assert code==0 and read(target)["passed"],phase
    print("Five port frames and two-process synthetic load passed.",flush=True)
if __name__=="__main__":
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    {"prepare":prepare,"fix":precision_fix,"build":build,"scene":scene}[sys.argv[1]]()
