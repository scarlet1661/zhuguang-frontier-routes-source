"""Promote the player-approved satin cowl using the exact photographed Shipping files."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from prepare import game, release
from Workflow import acceptance, plan
from Workflow.builds import digest, load, write

OUT = LAB / "Automation/Evidence/NoseCowl752"
SATIN = OUT / "satin"
BASE = LAB / "Automation/Evidence/Exterior748/normal"
NORMAL = OUT / "normal"
BACKUP = OUT / "rollback-editor-748"
TESTED = LAB / "Builds/Wayfarer-NoseCowl752-Satin/Windows"
STAGE = LAB / "Builds/Wayfarer-Playable-752/Windows"
GUIDE = "开始游玩.txt"
HULL = "Content/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_Hull.uasset"
MATERIAL = "Content/Wayfarer/NoseCowl752/MI_C03_CowlSatin.uasset"
CAPTURES = ("front-before", "front-after", "rear-before", "rear-after")
CAPTURE_HASHES = {
    720: "ea92d18e441d077bebf534298315e8eb65518e2e5dd2a4d0823e4abcf54e1e4e",
    1080: "64d4acec3aabcda9c4fe83cd6ee0d9a0d2d0aef5a417ff4e0e231ebb52b699ec",
}


def checked_assets():
    assets = load(SATIN / "native-ready.json")
    assert assets["sourceFBX"] == digest(SATIN / "fbx/SM_C03_Hull.fbx")
    assert assets["files"] == plan.COWL_752
    native = load(SATIN / "reopen.json")
    assert native == load(SATIN / "import.json")
    old = load(OUT / "stock.json")["SM_C03_Hull"]
    hull = native["SM_C03_Hull"]
    geo = load(SATIN / "geometry.json")
    assert geo["fbxSHA256"] == assets["sourceFBX"] and geo["checkedMirror"] and geo["openBoundaryEqualsOriginal"]
    assert geo["extraScrews"] == geo["extraHoles"] == 0
    assert hull["collision"] == old["collision"] and hull["screens"] == old["screens"]
    assert hull["materials"][:-1] == old["materials"] and hull["materials"][-1][0] == "C03_CowlSatin"
    assert all(digest(SATIN / "native" / n) == h for n,h in assets["files"].items())
    additions = plan.cowl_bundle_752(LAB)
    assert all(digest(SATIN / "bundle" / Path(n).name) == h for n,h in additions.items())
    return additions


def replace_from(source, target, before, after):
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, prefix=target.name+".", suffix=".tmp", delete=False) as f:
        tmp = Path(f.name)
    try:
        shutil.copy2(source, tmp)
        assert digest(tmp) == after
        if before is None:
            os.rename(tmp, target)  # Windows rename refuses to overwrite an intervening new asset.
        else:
            assert digest(target) == before
            os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def adopt_editor():
    old = load(LAB/"Automation/Evidence/Surface514/native-exterior-r1/assets.json")["assets"][HULL]
    previous = {HULL:old, MATERIAL:None}
    backup = BACKUP / HULL
    if not backup.exists():
        assert digest(LAB/HULL) == old
        replace_from(LAB/HULL, backup, None, old)
    assert digest(backup) == old
    write(BACKUP/"paths.json", previous)
    changed = []
    try:
        # Put the private finish in place before the mesh that references it.
        for name in (MATERIAL,HULL):
            dest = LAB/name
            current = digest(dest) if dest.exists() else None
            expected = plan.COWL_752[name]
            if current == expected:
                continue
            assert current == previous[name], name
            replace_from(SATIN/"native"/name, dest, current, expected)
            changed.append(name)
        yield
    except BaseException:
        if not (NORMAL/"installed.json").exists():
            for name in reversed(changed):
                dest = LAB/name
                assert digest(dest) == plan.COWL_752[name]
                if previous[name] is None:
                    dest.unlink()
                else:
                    replace_from(BACKUP/name, dest, plan.COWL_752[name], previous[name])
        raise


def stage(previous, additions):
    paths = [*plan.COWL_752, *sorted(Path(__file__).parent.glob("*.py")), Path(plan.__file__),
             Path(acceptance.__file__), Path(release.playable.__file__), LAB/"Tools/Workflow/test_acceptance.py"]
    scope = plan.create(paths, task="MAIN752", publish=True, baseline=BASE/"static.json", baseline_runtime=True,
                        surfaces=2, scope_review="Approved screwless C-03 foredeck and its satin instance only. "
                        "Reuse the photographed MAIN748 ordinary executable, seed, and exact three-file content container.")
    assert scope["sourceHashes"] == previous["sourceHashes"] and not scope["sourceDelta"] and not scope["fullRegression"]
    write(NORMAL/"acceptance-plan.json", scope)
    write(NORMAL/"capture-plan.json", [dict(height=h,state=n) for h in CAPTURE_HASHES for n in CAPTURES])
    lock = acceptance.freeze(NORMAL,752)
    hashes = previous["hashes"] | additions
    assert not additions.keys() & previous["hashes"].keys()
    synthetic = TESTED/"WayfarerCandidate/Automation/Verification"
    inventory = {p.relative_to(TESTED).as_posix() for p in TESTED.rglob("*") if p.is_file() and not p.is_relative_to(synthetic)}
    assert inventory == hashes.keys()
    for rel,expected in hashes.items():
        source = TESTED/rel
        assert digest(source) == expected, rel
        if rel == GUIDE:
            raw = source.read_bytes()
            assert raw.count(b"MAIN748") == 1
            source = NORMAL/GUIDE
            updated = raw.replace(b"MAIN748",b"MAIN752")
            if not source.exists():
                source.write_bytes(updated)
            assert source.read_bytes() == updated
        dest = plan.project_path(STAGE/rel)
        if not dest.exists():
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.link(source,dest)
        assert os.path.samefile(source,dest) or digest(dest) == digest(source), rel
    assert {p.relative_to(STAGE).as_posix() for p in STAGE.rglob("*") if p.is_file()} == hashes.keys()
    hashes[GUIDE] = digest(NORMAL/GUIDE)
    write(NORMAL/"static.json",dict(previous,version=752,root=str(STAGE),exe=str(STAGE/game.exe),
                                    launcher=str(STAGE/"逐光.exe"),hashes=hashes))
    write(NORMAL/"plan.json",dict(version=752,testOnly=False,hostRestored=True,
          normalExecutableSHA=previous["hashes"][game.exe.as_posix()],acceptancePlanSHA256=lock["planSHA256"],
          cookManifestSHA256=digest(SATIN/"bundle/files.json"),previousBuildSHA256=digest(BASE/"static.json")))
    return scope,lock


def reuse_captures(scope,lock):
    binary = load(NORMAL/"plan.json")["normalExecutableSHA"]
    manifest = load(SATIN/"bundle/files.json")
    images = []
    for h,pin in CAPTURE_HASHES.items():
        folder = SATIN/"shipping/after"/str(h)/"door"
        assert digest(folder/"captures.json")==pin
        cap = load(folder/"captures.json")
        before = load(SATIN/"shipping/before"/str(h)/"door/captures.json")
        phase = load(folder/"phase-108.json")
        assert cap["ordinaryClient"] and cap["testOnlyContent"] and cap["clientSHA256"]==binary
        assert cap["loadedContentFiles"]==manifest and all(cap[k]==before[k] for k in ("seedSHA256","cameras","clientSHA256"))
        assert digest(folder/"phase-108.json")==cap["receiptSHA256"] and phase["passed"] and phase["actualPackagedClient"]
        assert phase["presentationMetrics"]["normalEntry"] and all(c["pass"] for c in phase["checks"])
        assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
        assert all(cap["safety"][k]==0 for k in ("windows","endpoints","exitCode"))
        names = {s["file"] for s in phase["presentationMetrics"]["samples"]}
        assert names == {n+".png" for n in CAPTURES} == {p.name for p in folder.glob("*.png")}
        receipt = NORMAL/f"client{h}.json"
        for n in CAPTURES:
            img = folder/(n+".png")
            image_hash = digest(img)
            if img.name in cap["images"]:
                assert cap["images"][img.name] == image_hash
            images.append(dict(height=h,state=n,path=str(img),sha256=image_hash,sourceReceipt=str(receipt)))
        write(receipt,dict(passed=True,normalEntry=True,testOnly=False,testOnlyContentAtCapture=True,
              note="The unchanged ordinary Shipping executable photographed the isolated content subsequently approved and promoted byte-for-byte.",
              sha256=binary,output=str(folder),pid=None,resolution=[h*16//9,h],osInput=False,nativeWindows=0,
              personalSaveAccessed=False,originalCaptureSHA256=pin,originalPhaseSHA256=cap["receiptSHA256"],cookedFiles=manifest))
    run=subprocess.run([sys.executable,"-B","-m","unittest","-v",
        "test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work",
        "test_acceptance.Routing.test_752_cowl_satin_identity",
        "test_acceptance.ReleaseGate.test_old_client"],cwd=LAB/"Tools/Workflow",capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    log = NORMAL/"workflow-tests.log"
    log.write_bytes(run.stdout+run.stderr)
    run.check_returncode()
    write(NORMAL/"workflow.json",dict(passed=True,inputHashes=scope["inputs"],logSHA256=digest(log)))
    write(NORMAL/"native.json",dict(passed=True,sourceHashes=scope["sourceHashes"],assetHashes=plan.COWL_752,
          originalReopen=str(SATIN/"reopen.json"),reopenSHA256=digest(SATIN/"reopen.json")))
    write(NORMAL/"visual-review.json",dict(passed=True,sha256=binary,images=images,playerReview="approved",
          selection="A, no exposed screws, final satin finish",comparison=str(SATIN/"review/nose-shipping.png")))
    checks = {}
    routes = {"workflow-tests":"workflow","focused-native":"native","normal-entry":"client720",
              "affected-client-720":"client720","affected-client-1080":"client1080"}
    for name in scope["requiredChecks"]:
        receipt=NORMAL/(routes[name]+".json")
        checks[name]=dict(receipt=str(receipt),sha256=digest(receipt),assertions=["/normalEntry" if name=="normal-entry" else "/passed"])
    write(NORMAL/"acceptance.json",dict(planSHA256=lock["planSHA256"],checks=checks,visualReview=str(NORMAL/"visual-review.json")))


def install(previous, shortcut):
    if not (NORMAL/"installed.json").exists():
        subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/planned_release.py"),"install","--version","752",
            "--evidence",str(NORMAL),"--previous-receipt",str(BASE/"installed.json")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    done = load(NORMAL/"installed.json")
    assert done["version"]==752 and done["installed"] and not done["personalSaveAccessed"]
    assert done["hashes"]==load(NORMAL/"static.json")["hashes"]
    assert all(digest(Path(done["rollback"])/n)==v for n,v in previous["hashes"].items())
    assert all(digest(Path(r["path"]))==r["sha256"] for r in shortcut["links"])
    assert Path(done["target"])/game.exe==Path(shortcut["executable"])
    for rel in [GUIDE,*plan.cowl_bundle_752(LAB),game.exe.as_posix()]:
        assert digest(Path(done["target"])/rel)==done["hashes"][rel]
    write(OUT/"desktop-installation.json",dict(task="MAIN752",version=752,links=shortcut["links"],
          executable=shortcut["executable"],executableSha256=digest(Path(shortcut["executable"])),
          desktopChanged=True,shortcutRewritten=False,personalSaveAccessed=False,
          programReceipt=str(NORMAL/"installed.json"),rollback=done["rollback"],editorAssetRollback=str(BACKUP/"paths.json")))
    subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/versions.py")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)


if __name__=="__main__":
    NORMAL.mkdir(parents=True,exist_ok=True)
    if (LAB/"Automation/stop-shipping-acceptance").exists():
        raise RuntimeError("User stop requested")
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",0)
    game.guard.idle(LAB)
    prior = load(BASE/"static.json")
    shortcut = load(BASE.parent/"desktop-installation.json")
    assert prior["version"]==shortcut["version"]==748 and prior["passed"] and not prior["testOnly"]
    assert load(BASE/"installed.json")["hashes"]==prior["hashes"]
    assert all(digest(Path(r["path"]))==r["sha256"] for r in shortcut["links"])
    assert (LAB/"Builds/Wayfarer-Playable-273/Windows"/GUIDE).read_bytes() == (Path(prior["root"])/GUIDE).read_bytes() or (NORMAL/"installed.json").is_file()
    additions = checked_assets()
    with adopt_editor():
        if not (NORMAL/"installed.json").exists():
            scope,lock=stage(prior,additions)
            reuse_captures(scope,lock)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",1)
        install(prior,shortcut)
    print("MAIN752 installed, MAIN748 desktop rollback verified.")
