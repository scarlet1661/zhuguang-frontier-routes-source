"""Publish the K-01 B2 pilot seat using the five native assets and the single photographed overlay."""
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
from prepare import game,observe_stop_request
from NoseCowl752.publish import replace_from
from Workflow import acceptance,plan
from Workflow.builds import digest,load,write

V=758
PREVIOUS=LAB/"Automation/Evidence/BunkCurtain755"
BASE=PREVIOUS/"normal"
ROOT=LAB/"Automation/Evidence/PilotSeat758"
NORMAL=ROOT/"normal"
STAGE=LAB/"Builds/Wayfarer-Playable-758/Windows"
STUDY=LAB/"Automation/Evidence/K01PilotSeatStudy"
FIRST=STUDY/"open-frame-b2"
FIT=FIRST/"shoulder-fit"
BUNDLE=FIT/"one-package/bundle"
GUIDE="开始游玩.txt"
BACKUP=ROOT/"rollback-editor-755"
MESH="Content/Wayfarer/Meshes/batch_000_part_000"
OLD={MESH+"64.uasset":"20346fc4bf982f94f6e02307493ff594efcb3e92ed5635e3e22f81cf0ba2e8d5",
     MESH+"69.uasset":"4acbeea6d9b447ab01baf144740ba3517870f74d65beb8888d241b876fa93839"}


def sources():
    record=load(FIT/"review.json")
    pins=load(FIT/"one-package/packed-sources.json")
    pins={"Content/"+name.removeprefix("/Game/")+".uasset":h for name,h in pins.items()}
    assert pins==plan.PILOT_SEAT_758 and record["nativeMeshes"]=={n:pins[n] for n in OLD}
    assert record["revision"]=="B2" and record["pilotEyeCm"]==[725,0,187]
    assert min(record["shoulderComparisonPixels"].values())>=60
    for directory in (FIRST,FIT/"hardware"):
        assert load(directory/"native-reopen.json")==load(directory/"native-import.json")
    files={}
    for name,sha in pins.items():
        root=FIRST if name==MESH+"64.uasset" else FIT/"hardware" if name in OLD else STUDY/"open-frame-b"
        src=root/"native"/name
        assert digest(src)==sha and load(root/"native-ready.json")[name]==sha,name
        files[name]=src
    bundles=plan.pilot_seat_bundle_758(LAB)
    assert all(digest(BUNDLE/Path(n).name)==v for n,v in bundles.items())
    return files,bundles


@contextmanager
def adopt_editor(files):
    changed=[]
    try:
        # Loadable textures, their material, then both meshes that reference it.
        for name in sorted(files,key=lambda n:(n in OLD,Path(n).name.startswith("M_"),n)):
            src,dst=files[name],LAB/name
            before,after=OLD.get(name),plan.PILOT_SEAT_758[name]
            now=digest(dst) if dst.exists() else None
            if before is not None:
                saved=BACKUP/name
                if not saved.exists():
                    assert now==before,name
                    replace_from(dst,saved,None,before)
                assert digest(saved)==before,name
            if now!=after:
                assert now==before,name
                replace_from(src,dst,before,after)
                changed.append(name)
        write(BACKUP/"paths.json",{n:OLD.get(n) for n in files})
        yield
    except BaseException:
        if not (NORMAL/"installed.json").exists():
            for n in reversed(changed):
                dst=LAB/n
                assert digest(dst)==plan.PILOT_SEAT_758[n],n
                if n in OLD:replace_from(BACKUP/n,dst,plan.PILOT_SEAT_758[n],OLD[n])
                else:dst.unlink()
        raise


def stage(previous,additions):
    changed=[*plan.PILOT_SEAT_758,"Tools/PilotSeat756/publish.py","Tools/Workflow/plan.py",
             "Tools/Workflow/acceptance.py","Tools/Workflow/test_acceptance.py","Tools/Flight275/playable.py"]
    scope=plan.create(changed,task="MAIN758",publish=True,surfaces=2,baseline_runtime=True,baseline=BASE/"static.json",
                      scope_review="K-01 B2 rear cushion and load frame only; carry the verified single container of two meshes and the three original seat weave resources. Both resolutions and actual seating were photographed. Keep the ordinary MAIN755 executable and all baseline packages.")
    assert scope["sourceHashes"]==previous["sourceHashes"] and not scope["fullRegression"] and not scope["sourceDelta"]
    write(NORMAL/"acceptance-plan.json",scope)
    states=[(h,n) for h in (720,1080) for n in ("aisle","rear-quarter","pilot-eye")]+[(720,"entry-aisle"),(720,"entry-service")]
    write(NORMAL/"capture-plan.json",[dict(height=h,state=n) for h,n in states])
    lock=acceptance.freeze(NORMAL,V)
    assert not additions.keys() & previous["hashes"].keys()
    hashes=previous["hashes"] | additions
    for n,h in hashes.items():
        src=BUNDLE/Path(n).name if n in additions else Path(previous["root"])/n
        assert digest(src)==h,n
        if n==GUIDE:
            raw=src.read_bytes()
            assert raw.count(b"MAIN755")==1
            src=NORMAL/GUIDE
            new=raw.replace(b"MAIN755",b"MAIN758")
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
    checked=load(FIT/"review.json")
    counts={k:v["to"] for k,v in checked["geometry"].items()}
    for h in (720,1080):
        folder=FIT/"shipping/after"/str(h)
        capture=load(folder/"captures.json")
        assert capture["testOnly"] and capture["clientSha256"]==checked["observerSHA256"]
        assert capture["images"]==checked["captures"][str(h)]["after"]
        samples={s["file"]:s for s in capture["samples"]}
        assert all(s["chair"]==counts for s in samples.values())
        assert samples["pilot-eye.png"]["seated"] and not samples["aisle.png"]["seated"]
        assert digest(folder/"pilot-eye.png")==capture["images"]["pilot-eye.png"]
        safe=load(folder/"client-safety.json")
        assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
        rec=NORMAL/f"seat-observer-{h}.json"
        for n in ("aisle","rear-quarter","pilot-eye"):
            add(h,n,folder/(n+".png"),capture["images"][n+".png"],rec)
        write(rec,dict(passed=True,testOnly=True,height=h,output=str(folder),observerSHA256=capture["clientSha256"],
                       captureSHA256=digest(folder/"captures.json"),seated=True,reviewSHA256=digest(FIT/"review.json")))
        receipts[f"affected-client-{h}"]=rec
    write(receipts["focused-native"],dict(passed=True,sourceHashes=scope["sourceHashes"],files=plan.PILOT_SEAT_758,
          upholsteryReopen=digest(FIRST/"native-reopen.json"),frameReopen=digest(FIT/"hardware/native-reopen.json"),
          packedSources=digest(FIT/"one-package/packed-sources.json"),seatedEyeCm=checked["pilotEyeCm"]))
    result=subprocess.run([sys.executable,"-B","-m","unittest","-v","test_acceptance.Routing.test_758_final_pilot_seat_identity",
          "test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work","test_acceptance.ReleaseGate.test_old_client"],
          cwd=LAB/"Tools/Workflow",capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    log=NORMAL/"workflow-tests.log"
    log.write_bytes(result.stdout+result.stderr)
    result.check_returncode()
    write(receipts["workflow-tests"],dict(passed=True,inputHashes=scope["inputs"],logSHA256=digest(log)))
    assert receipts.keys()==scope["requiredChecks"].keys(),scope["requiredChecks"]
    checks={k:dict(receipt=str(p),sha256=digest(p),assertions=["/normalEntry" if k=="normal-entry" else "/passed"]) for k,p in receipts.items()}
    visual=NORMAL/"visual-review.json"
    write(visual,dict(passed=True,sha256=ordinary,images=images,playerReview="B2 shoulder-fit selected",selectedReview=str(FIT/"review.json"),normalEntry=str(normal_entry)))
    write(NORMAL/"acceptance.json",dict(planSHA256=lock["planSHA256"],checks=checks,visualReview=str(visual)))


def publish():
    observe_stop_request()
    NORMAL.mkdir(parents=True,exist_ok=True)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",0)
    game.guard.idle(LAB)
    previous=load(BASE/"static.json")
    old=load(BASE/"installed.json")
    shortcut=load(PREVIOUS/"desktop-installation.json")
    assert old["installed"] and previous["version"]==old["version"]==shortcut["version"]==755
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
        write(ROOT/"desktop-installation.json",dict(task="MAIN758",version=V,installed=True,desktopChanged=True,previousVersion=755,
              executable=str(live/game.exe),executableSha256=digest(live/game.exe),links=shortcut["links"],shortcutRewritten=False,
              personalSaveAccessed=False,rollback=done["rollback"],editorAssetRollback=str(BACKUP/"paths.json"),
              acceptedViews=str(FIT/"review.json"),normalEntry=str(NORMAL/"entry720.json"),programReceipt=str(NORMAL/"installed.json")))
    subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/versions.py")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print("MAIN758 desktop and MAIN755 rollback verified.",flush=True)


if __name__=="__main__":
    publish()
