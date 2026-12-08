"""Install the selected upper curtain folds from the photographed content bundle."""
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from prepare import game, observe_stop_request, release
from NoseCowl752.publish import replace_from
from Workflow import acceptance, plan
from Workflow.builds import digest, load, write

ROOT = LAB / "Automation/Evidence/BunkCurtain755"
NORMAL = ROOT / "normal"
ART = LAB / "Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall"
BASE = LAB / "Automation/Evidence/RobotDispatch754/normal"
PROGRAM = LAB / "Builds/Wayfarer-Playable-755/Windows"
GUIDE = "开始游玩.txt"
OLD_MESHES = {
    "Content/Wayfarer/Meshes/batch_001_part_00160.uasset": "11f617bec94de9946a36f7634665acf824b816112ee4d659be9bbfe46e39f6bc",
    "Content/Wayfarer/Meshes/batch_001_part_00161.uasset": "ade11fb6d4bccecde7da3acb26a08b5b680f95f4f4f04ea30023de0bd9d4b74b",
}


def approved_assets():
    approved = load(ART / "review/receipt.json")
    assert digest(ART / "review/receipt.json") == "96a773711ae776e80bbf0f6970a5a4e441143ae7cdcbfdab972d0f93371a65fb"
    assert approved["native"] == load(ART / "native-ready.json") == plan.CURTAIN_755
    assert load(ART / "native-reopen.json") == load(ART / "native-import.json")
    assert approved["fit"]["unsewnBodySelfIntersections"] == approved["fit"]["bedTriangleIntersections"] == 0
    assert approved["overlay"] == load(ART / "bundle/files.json")
    for name, sha in approved["native"].items():
        assert digest(ART / "native" / name) == sha, name
    additions = plan.curtain_bundle_755(LAB)
    for name, sha in additions.items():
        assert digest(ART / "bundle" / Path(name).name) == sha, name
    return additions


@contextmanager
def adopt_editor():
    backup = ROOT / "rollback-editor-754"
    models = plan.CURTAIN_755
    original = {name: OLD_MESHES.get(name) for name in models}
    # Textures before material, material before both static meshes.
    order = sorted(models, key=lambda n: 2 if n in OLD_MESHES else int(Path(n).stem.startswith("M_")))
    changed = []
    try:
        for name in order:
            src, dest = ART / "native" / name, LAB / name
            old, after = original[name], models[name]
            current = digest(dest) if dest.exists() else None
            if old is not None:
                saved = backup / name
                if not saved.exists():
                    assert current == old, name
                    replace_from(dest, saved, None, old)
                assert digest(saved) == old, name
            if current == after:
                continue
            assert current == old, name
            replace_from(src, dest, old, after)
            changed.append(name)
        write(backup / "paths.json", original)
        yield
    except BaseException:
        if not (NORMAL / "installed.json").exists():
            for name in reversed(changed):
                dest = LAB / name
                assert digest(dest) == models[name], name
                if original[name] is None:
                    dest.unlink()
                else:
                    replace_from(backup / name, dest, models[name], original[name])
        raise


def stage(prior, additions):
    filenames = ("Tools/BunkCurtain755/publish.py", "Tools/Workflow/plan.py", "Tools/Workflow/acceptance.py",
                 "Tools/Workflow/test_acceptance.py", "Tools/Flight275/playable.py")
    scope = plan.create([*plan.CURTAIN_755, *filenames], task="MAIN755", publish=True, surfaces=2,
                        baseline_runtime=True, baseline=BASE / "static.json",
                        scope_review="Use the approved K-01 cloth and web, canvas material and two maps. Keep the MAIN754 runtime and its existing content. The independently photographed floor is outside this manifest.")
    assert scope["sourceHashes"] == prior["sourceHashes"] and not scope["sourceDelta"] and not scope["fullRegression"]
    write(NORMAL / "acceptance-plan.json", scope)
    states = [(h,n) for h in (720,1080) for n in ("aisle","bedside")]
    states.extend([(720,"entry-aisle"),(720,"entry-service")])
    write(NORMAL / "capture-plan.json", [dict(height=h,state=n) for h,n in states])
    lock = acceptance.freeze(NORMAL, 755)
    assert not additions.keys() & prior["hashes"].keys()
    hashes = prior["hashes"] | additions
    for name, expected in hashes.items():
        src = (ART / "bundle" / Path(name).name) if name in additions else (Path(prior["root"]) / name)
        assert digest(src) == expected, name
        if name == GUIDE:
            raw = src.read_bytes()
            assert b"MAIN754" in raw
            src = NORMAL / GUIDE
            content = raw.replace(b"MAIN754", b"MAIN755", 1)
            if not src.exists():
                src.write_bytes(content)
            assert src.read_bytes() == content
            hashes[name] = digest(src)
        dest = plan.project_path(PROGRAM / name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            os.link(src, dest)
        assert os.path.samefile(src, dest) or digest(dest) == hashes[name], name
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob("*") if p.is_file()} == hashes.keys()
    write(NORMAL / "static.json", dict(prior,version=755,root=str(PROGRAM),exe=str(PROGRAM/game.exe),
          launcher=str(PROGRAM/"逐光.exe"),hashes=hashes))
    write(NORMAL / "plan.json", dict(version=755,hostRestored=True,testOnly=False,
          normalExecutableSHA=hashes[game.exe.as_posix()],acceptancePlanSHA256=lock["planSHA256"],
          cookManifestSHA256=digest(ART/"bundle/files.json"),previousBuildSHA256=digest(BASE/"static.json")))
    return scope, lock


def evidence(scope, lock, prior):
    ordinary = prior["hashes"][game.exe.as_posix()]
    folder = NORMAL / "shipping/720"
    run = load(folder / "program-content.json")
    assert run["executable"] == ordinary and run["cookedFiles"] == load(ART / "bundle/files.json")
    assert run["clientSHA256"] == digest(folder/"captures.json") and run["phaseSHA256"] == digest(folder/"phase-110.json")
    cap = load(folder/"captures.json")
    phase = load(folder/"phase-110.json")
    safe = load(folder/"client-safety.json")
    assert cap["clientSha256"] == ordinary and phase["passed"] and phase["presentationMetrics"]["normalEntry"]
    assert phase["presentationMetrics"]["normalSessionUnchanged"]
    assert all(not phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    assert all(safe[k]==0 for k in ("exitCode","windows","endpoints"))
    assert set(cap["images"]) == {"aisle.png","service.png"}
    normal_entry = NORMAL/"entry720.json"
    write(normal_entry,dict(passed=True,normalEntry=True,testOnly=False,testOnlyContentAtCapture=True,sha256=ordinary,
          output=str(folder),pid=None,resolution=[1280,720],osInput=False,nativeWindows=0,personalSaveAccessed=False,
          packageIdentity=str(folder/"program-content.json"),seedSHA256=run["seedSHA256"]))
    images = []
    def append_image(height, state, image, expected, receipt):
        assert digest(image) == expected, image
        images.append(dict(height=height,state=state,path=str(image),sha256=expected,sourceReceipt=str(receipt)))
    for name, sha in cap["images"].items():
        append_image(720, "entry-"+Path(name).stem, folder/name, sha, normal_entry)
    receipts = {"normal-entry":normal_entry, "focused-native":NORMAL/"native.json", "workflow-tests":NORMAL/"workflow.json"}
    review = load(ART/"review/receipt.json")
    for h in (720,1080):
        folder = ART/"shipping/after"/str(h)
        cap = load(folder/"captures.json")
        assert cap["testOnly"] and cap["clientSha256"] == review["observerSHA256"]
        assert set(cap["images"]) == {"aisle.png","bedside.png"}
        receipt = NORMAL/f"curtain-observer-{h}.json"
        for name, sha in cap["images"].items():
            assert sha == review["frames"][f"{h}/{name}"]["afterSHA256"]
            append_image(h, Path(name).stem, folder/name, sha, receipt)
        safety = load(folder/"client-safety.json")
        assert all(safety[k]==0 for k in ("exitCode","windows","endpoints"))
        write(receipt,dict(passed=True,testOnly=True,output=str(folder),height=h,observerSHA256=cap["clientSha256"],
              modelReviewSHA256=digest(ART/"review/receipt.json"),captureSHA256=digest(folder/"captures.json")))
        receipts[f"affected-client-{h}"] = receipt
    write(receipts["focused-native"],dict(passed=True,sourceHashes=scope["sourceHashes"],files=plan.CURTAIN_755,
          clothReopen=str(ART/"native-reopen.json"),unchangedBeltSHA256=load(ART/"native-ready.json")[list(OLD_MESHES)[1]]))
    test = subprocess.run([sys.executable,"-B","-m","unittest","-v",
           "test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work",
           "test_acceptance.Routing.test_755_upper_curtain_identity","test_acceptance.ReleaseGate.test_old_client"],
           cwd=LAB/"Tools/Workflow",capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    log = NORMAL/"workflow-tests.log"
    log.write_bytes(test.stdout+test.stderr)
    test.check_returncode()
    write(receipts["workflow-tests"],dict(passed=True,inputHashes=scope["inputs"],logSHA256=digest(log)))
    assert receipts.keys() == scope["requiredChecks"].keys()
    checks = {name:dict(receipt=str(p),sha256=digest(p),
                        assertions=["/normalEntry" if name=="normal-entry" else "/passed"]) for name,p in receipts.items()}
    visual = NORMAL/"visual-review.json"
    write(visual,dict(passed=True,sha256=ordinary,images=images,playerReview="upper-fall selected",
          selectedReview=str(ART/"review/receipt.json"),normalEntry=str(normal_entry)))
    write(NORMAL/"acceptance.json",dict(planSHA256=lock["planSHA256"],checks=checks,visualReview=str(visual)))


def publish():
    observe_stop_request()
    NORMAL.mkdir(parents=True, exist_ok=True)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",0)
    game.guard.idle(LAB)
    prior = load(BASE/"static.json")
    old = load(BASE/"installed.json")
    shortcut = load(BASE.parent/"desktop-installation.json")
    assert prior["version"] == old["version"] == shortcut["version"] == 754
    assert prior["hashes"] == old["hashes"] and old["installed"]
    assert all(digest(Path(r["path"]))==r["sha256"] for r in shortcut["links"])
    additions = approved_assets()
    with adopt_editor():
        if not (NORMAL/"installed.json").exists():
            scope, lock = stage(prior, additions)
            evidence(scope, lock, prior)
            observe_stop_request()
            game.guard.guard.require_no_authorization(game.guard.guard.processes(),NORMAL/"authorization.json",1)
            subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/planned_release.py"),"install",
                            "--version","755","--evidence",str(NORMAL),"--previous-receipt",str(BASE/"installed.json")],
                           check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        done = load(NORMAL/"installed.json")
        live = Path(done["target"])
        assert done["version"] == 755 and done["installed"] and not done["personalSaveAccessed"]
        assert done["hashes"] == load(NORMAL/"static.json")["hashes"]
        assert all(digest(live/n)==h for n,h in done["hashes"].items())
        assert all(digest(Path(done["rollback"])/n)==h for n,h in old["hashes"].items())
        assert live/game.exe == Path(shortcut["executable"]) and digest(live/game.exe)==shortcut["executableSha256"]
        assert all(digest(Path(r["path"]))==r["sha256"] for r in shortcut["links"])
        write(ROOT/"desktop-installation.json",dict(task="MAIN755",version=755,installed=True,desktopChanged=True,
              executable=shortcut["executable"],executableSha256=shortcut["executableSha256"],links=shortcut["links"],
              shortcutRewritten=False,personalSaveAccessed=False,previousVersion=754,rollback=done["rollback"],
              editorAssetRollback=str(ROOT/"rollback-editor-754/paths.json"),floorRevisionInDesktop=False,
              acceptedViews=str(ART/"review/receipt.json"),normalEntry=str(NORMAL/"entry720.json"),
              programReceipt=str(NORMAL/"installed.json")))
    subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/versions.py")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print("MAIN755 installed; the MAIN754 rollback and existing desktop shortcuts match.")


if __name__ == "__main__":
    publish()

