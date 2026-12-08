"""Promote the photographed K-01 cabinet fronts and preserve their previous native assets."""
from contextlib import contextmanager
import os
import subprocess
import sys
from pathlib import Path
from scope import LAB, OUT, POSES, FRONTS
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
from prepare import game,observe_stop_request
from NoseCowl752.publish import replace_from
from Workflow import plan, acceptance
from Workflow.builds import digest,load,write
V=760
PREVIOUS=LAB/"Automation/Evidence/PilotSeat758"
BASE=PREVIOUS/"normal"
ROOT=OUT
NORMAL=OUT/"normal"
STAGE=LAB/"Builds/Wayfarer-Playable-760/Windows"
BUNDLE=OUT/"bundle"
GUIDE="开始游玩.txt"
BACKUP=OUT/"rollback-editor-758"

def sources():
    native=load(OUT/"native-ready.json")
    old=load(OUT/"original-source.json")
    review=load(OUT/"review.json")
    assert native.keys()==old.keys() and native==plan.CABIN_LOCKERS_760 and len(old)==2*len(FRONTS)==22
    assert review["nativeReopen"]==digest(OUT/"native-reopen.json") and load(OUT/"native-reopen.json")==load(OUT/"native-import.json")
    assert review["nativeReady"]==digest(OUT/"native-ready.json") and review["bundleManifest"]==digest(BUNDLE/"files.json")
    assert all(digest(OUT/"native"/n)==h for n,h in native.items())
    return {n:OUT/"native"/n for n in native},plan.cabin_lockers_bundle_760(LAB)

@contextmanager
def adopt_editor(files):
    old=load(OUT/"original-source.json")
    changed=[]
    try:
        for n,source in files.items():
            dst=LAB/n
            backup=BACKUP/n
            before,after=old[n],plan.CABIN_LOCKERS_760[n]
            at=digest(dst)
            if not backup.exists():
                assert at==before,n
                replace_from(dst,backup,None,before)
            assert digest(backup)==before,n
            if at!=after:
                assert at==before,n
                replace_from(source,dst,before,after)
                changed.append(n)
        write(BACKUP/"paths.json",old)
        yield
    except BaseException:
        if not (NORMAL/"installed.json").is_file():
            for n in reversed(changed):
                replace_from(BACKUP/n,LAB/n,plan.CABIN_LOCKERS_760[n],old[n])
        raise

def stage(previous,additions):
    changed=[*plan.CABIN_LOCKERS_760,"Tools/CabinLockers760/publish.py","Tools/Workflow/plan.py",
             "Tools/Workflow/acceptance.py","Tools/Workflow/test_acceptance.py","Tools/Flight275/playable.py"]
    scope=plan.create(changed,task="MAIN760",publish=True,surfaces=4,baseline_runtime=True,baseline=BASE/"static.json",
                      scope_review="Eleven K-01 hinged cabinet or drawer fronts in four rooms. Five actual camera placements cover both cockpit walls and the three living/service areas. Use the existing normal executable and all MAIN758 packages.")
    assert scope["sourceHashes"]==previous["sourceHashes"] and not scope["fullRegression"] and not scope["sourceDelta"]
    write(NORMAL/"acceptance-plan.json",scope)
    states=[(h,n) for h in (720,1080) for n,_,_ in POSES]+[(720,"entry-aisle"),(720,"entry-service")]
    write(NORMAL/"capture-plan.json",[dict(height=h,state=n) for h,n in states])
    lock=acceptance.freeze(NORMAL,V)
    assert not additions.keys() & previous["hashes"].keys()
    hashes=previous["hashes"] | additions
    for n,h in hashes.items():
        src=BUNDLE/Path(n).name if n in additions else Path(previous["root"])/n
        assert digest(src)==h,n
        if n==GUIDE:
            raw=src.read_bytes()
            assert raw.count(b"MAIN758")==1
            src=NORMAL/GUIDE
            new=raw.replace(b"MAIN758",b"MAIN760")
            if not src.exists():src.write_bytes(new)
            assert src.read_bytes()==new
            hashes[n]=digest(src)
        dst=plan.project_path(STAGE/n)
        assert dst.resolve().is_relative_to(STAGE.resolve()) and not dst.is_symlink()
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert os.path.samefile(src,dst) or digest(dst)==hashes[n],n
    assert {p.relative_to(STAGE).as_posix() for p in STAGE.rglob("*") if p.is_file()}==hashes.keys()
    write(NORMAL/"static.json",dict(previous,version=V,root=str(STAGE),exe=str(STAGE/game.exe),
          launcher=str(STAGE/"逐光.exe"),hashes=hashes))
    write(NORMAL/"plan.json",dict(version=V,testOnly=False,hostRestored=True,normalExecutableSHA=hashes[game.exe.as_posix()],
          acceptancePlanSHA256=lock["planSHA256"],cookManifestSHA256=digest(BUNDLE/"files.json"),previousBuildSHA256=digest(BASE/"static.json")))
    return scope,lock


def evidence(scope,lock,previous):
    ordinary=previous["hashes"][game.exe.as_posix()]
    entry=NORMAL/"shipping/720"
    identity=load(entry/"program-content.json")
    cap=load(entry/"captures.json")
    phase=load(entry/"phase-110.json")
    assert identity["executable"]==cap["clientSha256"]==ordinary and identity["cookedFiles"]==load(BUNDLE/"files.json")
    assert digest(entry/"phase-110.json")==identity["phaseSHA256"] and digest(entry/"captures.json")==identity["clientSHA256"]
    assert phase["passed"] and phase["presentationMetrics"]["normalEntry"] and phase["presentationMetrics"]["normalSessionUnchanged"]
    assert not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    safe=load(entry/"client-safety.json")
    assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    normal_entry=NORMAL/"entry720.json"
    write(normal_entry,dict(passed=True,normalEntry=True,testOnly=False,testOnlyContentAtCapture=True,sha256=ordinary,
          output=str(entry),pid=None,resolution=[1280,720],osInput=False,nativeWindows=0,personalSaveAccessed=False,
          packageIdentity=str(entry/"program-content.json"),seedSHA256=identity["seedSHA256"]))
    images=[]
    def add(h,state,path,expected,rec):
        assert digest(path)==expected,path
        images.append(dict(height=h,state=state,path=str(path),sha256=expected,sourceReceipt=str(rec)))
    assert set(cap["images"])=={"aisle.png","service.png"}
    for n,v in cap["images"].items():add(720,"entry-"+Path(n).stem,entry/n,v,normal_entry)
    receipts={"normal-entry":normal_entry,"focused-native":NORMAL/"native.json","workflow-tests":NORMAL/"workflow.json"}
    checked=load(OUT/"review.json")
    for h in (720,1080):
        folder=OUT/"shipping/after"/str(h)
        capture=load(folder/"captures.json")
        assert capture["clientSha256"]==checked["observerSHA256"] and capture["images"]==checked["captures"][str(h)]["after"]
        rec=NORMAL/f"cabin-observer-{h}.json"
        for n,_,_ in POSES:add(h,n,folder/(n+".png"),capture["images"][n+".png"],rec)
        write(rec,dict(passed=True,testOnly=True,height=h,output=str(folder),observerSHA256=capture["clientSha256"],
                       captureSHA256=digest(folder/"captures.json"),reviewSHA256=digest(OUT/"review.json")))
        receipts[f"affected-client-{h}"]=rec
    write(receipts["focused-native"],dict(passed=True,sourceHashes=scope["sourceHashes"],files=plan.CABIN_LOCKERS_760,
        nativeReopen=digest(OUT/"native-reopen.json"),geometry=digest(OUT/"geometry.json"),doors=len(FRONTS)))
    result=subprocess.run([sys.executable,"-B","-m","unittest","-v","test_acceptance.Routing.test_760_cabin_fronts_identity",
          "test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work","test_acceptance.ReleaseGate.test_old_client"],
          cwd=LAB/"Tools/Workflow",capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    log=NORMAL/"workflow-tests.log"
    log.write_bytes(result.stdout+result.stderr)
    result.check_returncode()
    write(receipts["workflow-tests"],dict(passed=True,inputHashes=scope["inputs"],logSHA256=digest(log)))
    assert receipts.keys()==scope["requiredChecks"].keys(),scope["requiredChecks"]
    checks={k:dict(receipt=str(p),sha256=digest(p),assertions=["/normalEntry" if k=="normal-entry" else "/passed"]) for k,p in receipts.items()}
    visual=NORMAL/"visual-review.json"
    write(visual,dict(passed=True,sha256=ordinary,images=images,playerReview="A recessed paddle on all K-01 cabinet fronts",selectedReview=str(OUT/"review.json"),normalEntry=str(normal_entry)))
    write(NORMAL/"acceptance.json",dict(planSHA256=lock["planSHA256"],checks=checks,visualReview=str(visual)))


def publish():
    observe_stop_request()
    NORMAL.mkdir(parents=True,exist_ok=True)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",0)
    game.guard.idle(LAB)
    previous=load(BASE/"static.json")
    old=load(BASE/"installed.json")
    shortcut=load(PREVIOUS/"desktop-installation.json")
    assert old["installed"] and previous["version"]==old["version"]==shortcut["version"]==758
    assert old["hashes"]==previous["hashes"]
    assert all(digest(Path(r["path"]))==r["sha256"] for r in shortcut["links"])
    files,additions=sources()
    with adopt_editor(files):
        if not (NORMAL/"installed.json").exists():
            scope,lock=stage(previous,additions)
            evidence(scope,lock,previous)
            observe_stop_request()
            game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",1)
            subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/planned_release.py"),"install","--version",str(V),
                           "--evidence",str(NORMAL),"--previous-receipt",str(BASE/"installed.json")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        done=load(NORMAL/"installed.json")
        live=Path(done["target"])
        assert done["version"]==V and done["installed"] and not done["personalSaveAccessed"]
        assert done["hashes"]==load(NORMAL/"static.json")["hashes"]
        assert all(digest(live/n)==h for n,h in done["hashes"].items())
        assert all(digest(Path(done["rollback"])/n)==h for n,h in old["hashes"].items())
        assert live/game.exe==Path(shortcut["executable"]) and digest(live/game.exe)==shortcut["executableSha256"]
        assert all(digest(Path(r["path"]))==r["sha256"] for r in shortcut["links"])
        write(ROOT/"desktop-installation.json",dict(task="MAIN760",version=V,installed=True,desktopChanged=True,previousVersion=758,
              executable=str(live/game.exe),executableSha256=digest(live/game.exe),links=shortcut["links"],shortcutRewritten=False,
              personalSaveAccessed=False,rollback=done["rollback"],editorAssetRollback=str(BACKUP/"paths.json"),
              acceptedViews=str(OUT/"review.json"),normalEntry=str(NORMAL/"entry720.json"),programReceipt=str(NORMAL/"installed.json")))
    subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/versions.py")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print("MAIN760 desktop and MAIN758 rollback verified.",flush=True)


if __name__=="__main__":
    publish()

