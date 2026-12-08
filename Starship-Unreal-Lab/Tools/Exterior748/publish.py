"""Promote the eleven photographed exterior meshes and the exact ordinary Shipping container."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from review import BASE, LAB, OUT
from prepare import game, observe_stop_request, release
from Workflow import acceptance, plan

read, write, sha = game.read, game.write, game.digest
FIT = OUT / "face-fit"
BUNDLE = FIT / "bundle"
NORMAL = OUT / "normal"
PROGRAM = LAB / "Builds/Wayfarer-Playable-748/Windows"
BACKUP = OUT / "rollback-editor-747"
FINAL = OUT / "shipping/final"
ORIGINALS = OUT / "original-native.json"
FRAMES = {"radiator":("stern-rear-before","stern-rear-after"),
          "shoulder":("haven-glass",),
          "door":("front-before","front-after","rear-before","rear-after")}


def approved():
    assert sha(ORIGINALS) == "fd8c8b7bf7f78179d1ee06a07572e4b417e1fa6748dae8fa08b4c9aa87eb6cf4"
    second = read(FIT/"native-ready.json")
    assert read(OUT/"native-ready.json") | second == plan.EXTERIOR_748
    assert read(ORIGINALS).keys() == plan.EXTERIOR_748.keys()
    for folder in (OUT,FIT):
        assert read(folder/"reopen.json") == read(folder/"import.json")
        for name, new in read(folder/"reopen.json").items():
            old = read(folder/"stock.json")[name]
            assert all(new[k] == old[k] for k in ("materials","collision","screens"))
            assert len(new["lods"]) == len(old["lods"])
            for a,b in zip(new["lods"],old["lods"]):
                assert a["uv"] == b["uv"]
    files = {name:(FIT if name in second else OUT)/"native"/name for name in plan.EXTERIOR_748}
    assert all(sha(path)==plan.EXTERIOR_748[name] for name,path in files.items())
    bundles = plan.exterior_bundle_748(LAB)
    assert all(sha(BUNDLE/Path(n).name)==v for n,v in bundles.items())
    return files,bundles


def adopt(files):
    before = read(ORIGINALS)
    for name in files:
        asset, backup = LAB/name, BACKUP/name
        assert sha(asset) in (before[name],plan.EXTERIOR_748[name])
        if not backup.exists():
            assert sha(asset)==before[name]
            backup.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(asset,backup)
        assert sha(backup)==before[name]
    write(BACKUP/"paths.json",before)
    changed=[]
    try:
        for name,source in files.items():
            asset = LAB/name
            if sha(asset) == plan.EXTERIOR_748[name]:
                continue
            temp = asset.with_suffix(".stage748")
            assert not temp.exists()
            try:
                shutil.copy2(source,temp)
                assert sha(temp)==plan.EXTERIOR_748[name] and sha(asset)==before[name]
                os.replace(temp,asset)
                changed.append(name)
            finally:
                temp.unlink(missing_ok=True)
    except BaseException:
        for name in reversed(changed):
            asset = LAB/name
            assert sha(asset)==plan.EXTERIOR_748[name]
            temp=asset.with_suffix(".restore748")
            assert not temp.exists()
            shutil.copy2(BACKUP/name,temp)
            os.replace(temp,asset)
        raise


def stage():
    files,bundles = approved()
    comparisons = read(OUT/"review/shipping-comparison.json")
    assert set(comparisons)==FRAMES.keys()
    assert all(row["changedOver8"]>0 for part in comparisons.values() for row in part.values())
    prior = read(BASE/"static.json")
    assert prior["version"]==747 and prior["passed"] and not prior["testOnly"]
    game.guard.idle(LAB)
    adopt(files)
    paths = [*files,*sorted(Path(__file__).parent.glob("*.py")),Path(plan.__file__),Path(acceptance.__file__),Path(release.playable.__file__)]
    scope = plan.create(paths,task="MAIN748",publish=True,surfaces=3,baseline=BASE/"static.json",baseline_runtime=True,
        scope_review="Eleven original mesh paths only. Both resolutions photographed with the MAIN747 ordinary runtime, the final combined exterior container, and identical per-ship seeds. Seven observer originals per resolution including native control poses.")
    assert scope["sourceHashes"]==prior["sourceHashes"] and not scope["fullRegression"] and not scope["sourceDelta"]
    NORMAL.mkdir(exist_ok=True)
    write(NORMAL/"acceptance-plan.json",scope)
    write(NORMAL/"capture-plan.json",[dict(height=h,state=n) for h in (720,1080) for names in FRAMES.values() for n in names])
    lock=acceptance.freeze(NORMAL,748)
    sources={n:(Path(prior["root"])/n,v) for n,v in prior["hashes"].items()}
    guide="开始游玩.txt"
    raw=sources[guide][0].read_bytes()
    assert sha(sources[guide][0])==sources[guide][1] and raw.count(b"MAIN747")==1
    new=raw.replace(b"MAIN747",b"MAIN748")
    g=NORMAL/guide
    if not g.exists():g.write_bytes(new)
    assert g.read_bytes()==new
    sources[guide]=(g,sha(g))
    assert not bundles.keys() & sources.keys()
    sources.update({n:(BUNDLE/Path(n).name,v) for n,v in bundles.items()})
    for name,(source,expected) in sources.items():
        target=PROGRAM/name
        assert target.resolve().is_relative_to(PROGRAM.resolve()) and not target.is_symlink()
        assert not {"saved","userdir","playerdata","verification"} & {p.lower() for p in Path(name).parts}
        if not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(source,target)
        assert sha(target)==expected,name
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob("*") if p.is_file()}==sources.keys()
    write(NORMAL/"static.json",dict(prior,version=748,root=str(PROGRAM),exe=str(PROGRAM/game.exe),
          launcher=str(PROGRAM/"逐光.exe"),hashes={n:v for n,(_,v) in sources.items()}))
    write(NORMAL/"plan.json",dict(version=748,testOnly=False,hostRestored=True,
          normalExecutableSHA=prior["hashes"][game.exe.as_posix()],acceptancePlanSHA256=lock["planSHA256"],
          cookManifestSHA256=sha(BUNDLE/"files.json"),previousBuildSHA256=sha(BASE/"static.json")))


def verify():
    scope=read(NORMAL/"acceptance-plan.json")
    binary=read(NORMAL/"plan.json")["normalExecutableSHA"]
    reviewed=read(OUT/"review/shipping-comparison.json")
    files,bundles=approved()
    assert all(sha(LAB/n)==plan.EXTERIOR_748[n] for n in files)
    # Every runtime and asset in the staged program is the byte-identical file used in the
    # photographed client; the program's text guide has the new release number.
    tested=LAB/"Builds/Wayfarer-Exterior748-Acceptance/Windows"
    assert all(sha(tested/n)==v for n,v in read(NORMAL/"static.json")["hashes"].items() if n!="开始游玩.txt")
    images=[]
    for h in (720,1080):
        receipt=NORMAL/f"client{h}.json"
        measures={}
        for part,names in FRAMES.items():
            folder=FINAL/str(h)/part
            cap=read(folder/"captures.json")
            phase=read(folder/"phase-108.json")
            assert cap["ordinaryClient"] and not cap["testOnlyContent"] and cap["clientSHA256"]==binary
            assert cap["loadedContentFiles"]==read(BUNDLE/"files.json")
            assert sha(folder/"phase-108.json")==cap["receiptSHA256"] and phase["actualPackagedClient"] and phase["passed"]
            assert phase["presentationMetrics"]["normalEntry"] and all(x["pass"] for x in phase["checks"])
            assert not any(phase[k] for k in ("osInput","nativeWindow","personalSaveAccessed"))
            assert cap["safety"]["exitCode"]==cap["safety"]["windows"]==cap["safety"]["endpoints"]==0
            original=read(OUT/"shipping/before"/str(h)/part/"captures.json")
            assert all(original[k]==cap[k] for k in ("clientSHA256","seedSHA256","cameras"))
            observation=reviewed[part][str(h)]
            assert sha(Path(observation["after"]))==observation["afterSHA256"]
            assert sha(Path(observation["before"]))==observation["beforeSHA256"]
            measures[part]=dict(capture=sha(folder/"captures.json"),phase=cap["receiptSHA256"],region=observation["roi"])
            assert {p.stem for p in folder.glob("*.png")}==set(names)
            for n in names:
                p=folder/(n+".png")
                images.append(dict(height=h,state=n,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
        write(receipt,dict(passed=True,normalEntry=True,testOnly=False,sha256=binary,output=str(FINAL/str(h)),pid=None,
              resolution=[h*16//9,h],osInput=False,nativeWindows=0,personalSaveAccessed=False,observations=measures))
    tests=["test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work","test_acceptance.ReleaseGate.test_old_client"]
    run=subprocess.run([sys.executable,"-B","-m","unittest","-v",*tests],cwd=LAB/"Tools/Workflow",capture_output=True,
                       check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/"workflow-tests.log").write_bytes(run.stdout+run.stderr)
    write(NORMAL/"workflow.json",dict(passed=True,inputHashes=scope["inputs"],logSHA256=sha(NORMAL/"workflow-tests.log")))
    write(NORMAL/"native.json",dict(passed=True,sourceHashes=scope["sourceHashes"],meshHashes=plan.EXTERIOR_748,
          firstReopen=sha(OUT/"reopen.json"),finalReopen=sha(FIT/"reopen.json"),containers=bundles))
    write(NORMAL/"visual-review.json",dict(passed=True,sha256=binary,images=images,reviewedBy="Codex",playerReview="pending",
          findings=["Five fin shadows remain distinct at whole-ship scale.",
                    "The cover and its yellow trim sit inside the pressed shoulder; the rear lip tapers.",
                    "The corrected forward door shows one uninterrupted depressed sheet with a stronger lower fold."],
          comparison=str(OUT/"review/shipping-comparison.json")))
    routes={"workflow-tests":"workflow","focused-native":"native","normal-entry":"client720",
            "affected-client-720":"client720","affected-client-1080":"client1080"}
    checks={}
    for name in scope["requiredChecks"]:
        p=NORMAL/(routes[name]+".json")
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=["/normalEntry" if name=="normal-entry" else "/passed"])
    write(NORMAL/"acceptance.json",dict(planSHA256=sha(NORMAL/"acceptance-plan.json"),checks=checks,visualReview=str(NORMAL/"visual-review.json")))
    write(NORMAL/"acceptance-verified.json",acceptance.verify(NORMAL,748))


def install():
    prior=read(BASE.parent/"desktop-installation.json")
    assert all(sha(Path(x["path"]))==x["sha256"] for x in prior["links"])
    game.guard.idle(LAB)
    if not (NORMAL/"installed.json").exists():
        subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/planned_release.py"),"install","--version","748",
                        "--evidence",str(NORMAL),"--previous-receipt",str(BASE/"installed.json")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    done=read(NORMAL/"installed.json")
    assert done["installed"] and done["version"]==748 and not done["personalSaveAccessed"]
    for key,ref in (("target",NORMAL),("rollback",BASE)):
        assert all(sha(Path(done[key])/n)==v for n,v in read(ref/"static.json")["hashes"].items())
    assert Path(done["target"])/game.exe==Path(prior["executable"])
    assert all(sha(Path(x["path"]))==x["sha256"] for x in prior["links"])
    write(OUT/"desktop-installation.json",dict(task="MAIN748",version=748,links=prior["links"],executable=prior["executable"],
          executableSha256=sha(Path(prior["executable"])),desktopChanged=True,shortcutRewritten=False,personalSaveAccessed=False,
          programReceipt=str(NORMAL/"installed.json"),rollback=done["rollback"],editorAssetRollback=str(BACKUP/"paths.json")))
    subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/versions.py")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)


if __name__=="__main__":
    observe_stop_request()
    for action in sys.argv[1:]:
        {"stage":stage,"verify":verify,"install":install}[action]()
        print("MAIN748",action,"complete",flush=True)
