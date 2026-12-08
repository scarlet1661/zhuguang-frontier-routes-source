"""Promote the photographed K-01 soft goods onto the released sliding-door ship."""
import os
from pathlib import Path
import subprocess
import sys

from wall_client import game, observe_stop_request, LAB, SEED
from Workflow import acceptance, plan
from Workflow.builds import digest, load, write

EV = LAB / "Automation/Evidence"
BASE = EV / "K01Bunk782/normal"
OUT = EV / "K01Bedding786"
NORMAL = OUT / "normal"
PROGRAM = LAB / "Builds/Wayfarer-Playable-786/Windows"
ART = LAB / plan.BEDDING_ART_786
GUIDE = "开始游玩.txt"
STATES = ("closed", "right-open", "aisle")
WORKFLOW = ("Tools/K01Bedding/publish_bedding.py", "Tools/Workflow/plan.py",
            "Tools/Workflow/acceptance.py", "Tools/Flight275/playable.py",
            "Tools/RockStation613/playable_study.py")


def stage():
    prior = load(BASE / "static.json")
    assert load(BASE / "installed.json")["hashes"] == prior["hashes"]
    assets, packages = plan.bedding_art_786(LAB)
    review = load(ART / "blanket-relaxed/review-bundle/files.json")
    for name, (source, sha) in packages.items():
        assert review[Path(name).name] == digest(source) == sha, name
    for source, sha in assets.values():
        assert digest(source) == sha, source

    scope = plan.create([*[p for p,h in assets.values()], *WORKFLOW], task="MAIN786",
                        publish=True, baseline_runtime=True, baseline=BASE / "static.json",
                        scope_review="Restore the accepted B pillow, relaxed wool blanket and their mattress in the released K-01 berth. Preserve the higher-priority MAIN782 sliding cupboard. Use the ordinary unchanged executable.")
    assert scope["sourceHashes"] == prior["sourceHashes"] and not scope["sourceDelta"]
    assert scope["configHashes"] == load(BASE / "acceptance-plan.json")["configHashes"]
    assert set(scope["requiredChecks"]) == {"focused-native", "workflow-tests", "normal-entry",
                                           "affected-client-720", "affected-client-1080"}
    NORMAL.mkdir(parents=True, exist_ok=True)
    for name, data in (("acceptance-plan.json", scope),
                       ("capture-plan.json", [dict(height=h,state=s) for h in (720,1080) for s in STATES])):
        path = NORMAL / name
        if path.exists():
            assert load(path) == data, path
        else:
            write(path, data)
    lock = acceptance.freeze(NORMAL, 786)
    base_program = Path(prior["root"])
    assert not packages.keys() & prior["hashes"].keys()
    sources = {n:(base_program/n,h) for n,h in prior["hashes"].items()} | packages
    old_guide = (base_program / GUIDE).read_bytes()
    assert old_guide.count(b"MAIN782") == 1 and digest(base_program / GUIDE) == prior["hashes"][GUIDE]
    new_guide = old_guide.replace(b"MAIN782", b"MAIN786", 1)
    guide_path = NORMAL / GUIDE
    if not guide_path.exists():
        guide_path.write_bytes(new_guide)
    assert guide_path.read_bytes() == new_guide
    sources[GUIDE] = (guide_path, digest(guide_path))
    for name, (source, sha) in sources.items():
        dst = plan.project_path(PROGRAM / name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        assert digest(source) == sha, source
        if not dst.exists():
            os.link(source, dst)
        assert os.path.samefile(source, dst) or digest(dst) == sha, dst
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob("*") if p.is_file()} == sources.keys()
    hashes = {n:h for n,(_,h) in sources.items()}
    write(NORMAL/"static.json", dict(prior,version=786,root=str(PROGRAM),exe=str(PROGRAM/game.exe),
                                     launcher=str(PROGRAM/"逐光.exe"),hashes=hashes))
    write(NORMAL/"plan.json", dict(version=786,hostRestored=True,testOnly=False,
                                   acceptancePlanSHA256=lock["planSHA256"],normalExecutableSHA=hashes[game.exe.as_posix()],
                                   previousBuildSHA256=digest(BASE/"static.json"),
                                   reusedPackages={n:h for n,(_,h) in packages.items()}))
    print("Bedding program staged:", len(assets), "effective assets,", len(packages), "packaged files.", flush=True)


def photograph(height):
    target = NORMAL / "shipping" / str(height)
    if not (target/"captures.json").exists():
        game.guard.guard.require_no_authorization(game.guard.guard.processes(), OUT/"capture-authorization.json", 0)
        game.capture("BunkDoors782", folder=target, height=height, base_version=786,
                     base_content_only=True, fixed_step=True, seed=SEED)
    raw = load(target/"phase-110.json")
    frames = load(target/"captures.json")
    previous = load(BASE/"shipping"/str(height)/"captures.json")
    safety = load(target/"client-safety.json")
    assert raw["passed"] and raw["actualPackagedClient"] and not frames["testOnly"]
    state = raw["presentationMetrics"]
    assert state["normalEntry"] and state["normalSessionUnchanged"] and state["bothDoorsReturned"]
    assert frames["clientSha256"] == previous["clientSha256"] == digest(PROGRAM/game.exe)
    assert frames["samples"] == previous["samples"] and frames["images"]["aisle.png"] != previous["images"]["aisle.png"]
    assert all(digest(target/n) == h for n,h in frames["images"].items())
    assert not any(raw[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    write(NORMAL/f"client{height}.json", dict(passed=True,sha256=frames["clientSha256"],pid=None,
          output=str(target),resolution=[height*16//9,height],normalEntry=True,personalSaveAccessed=False,
          osInput=False,nativeWindows=0,testOnly=False,phaseSHA=digest(target/"phase-110.json"),
          photosSHA=digest(target/"captures.json"),sourceSeed=digest(SEED)))
    print("Ordinary Shipping", height, frames["images"]["aisle.png"], flush=True)


def install(judgement):
    assert judgement.strip()
    scope = load(NORMAL/"acceptance-plan.json")
    prior = load(BASE/"installed.json")
    assets, packages = plan.bedding_art_786(LAB)
    native = {}
    for name in plan.BEDDING_MANIFESTS_786:
        folder = ART/name
        reopened = load(folder/"native-reopen.json")
        assert reopened == load(folder/"native-import.json")
        native[name] = digest(folder/"native-reopen.json")
    for folder, prefix in (("pillow-b-finish","cotton"),("blanket-wool-finish","weave")):
        assert load(ART/folder/(prefix+"-import.json")) == load(ART/folder/(prefix+"-reopen.json"))
    write(NORMAL/"native.json", dict(passed=True,sourceHashes=scope["sourceHashes"],reopenSHA=native,
          effectiveAssets={n:h for n,(_,h) in assets.items()},newProgramFiles={n:h for n,(_,h) in packages.items()}))
    test = subprocess.run([sys.executable,"-B","-m","unittest","-v",
                           "test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work",
                           "test_acceptance.ReleaseGate.test_old_client"], cwd=LAB/"Tools/Workflow",
                          capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    log = NORMAL/"workflow-tests.log"
    log.write_bytes(test.stdout+test.stderr)
    test.check_returncode()
    write(NORMAL/"workflow.json",dict(passed=True,inputHashes=scope["inputs"],logSHA256=digest(log)))
    checks = {"focused-native":NORMAL/"native.json","workflow-tests":NORMAL/"workflow.json",
              "normal-entry":NORMAL/"client720.json"}
    images = []
    for height in (720,1080):
        path = NORMAL/f"client{height}.json"
        checks[f"affected-client-{height}"] = path
        run = load(path)
        folder = Path(run["output"])
        assert digest(folder/"captures.json") == run["photosSHA"] and digest(folder/"phase-110.json") == run["phaseSHA"]
        for name, sha in load(folder/"captures.json")["images"].items():
            images.append(dict(height=height,state=Path(name).stem,path=str(folder/name),sha256=sha,sourceReceipt=str(path)))
    visual = NORMAL/"visual-review.json"
    write(visual,dict(passed=True,sha256=digest(PROGRAM/game.exe),judgement=judgement,images=images))
    write(NORMAL/"acceptance.json",dict(planSHA256=digest(NORMAL/"acceptance-plan.json"),visualReview=str(visual),
          checks={k:dict(receipt=str(p),sha256=digest(p),assertions=["/normalEntry" if k=="normal-entry" else "/passed"])
                  for k,p in checks.items()}))
    game.guard.idle(game.host)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"install-authorization.json",0)
    if not (NORMAL/"installed.json").exists():
        subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/planned_release.py"),"install","--version","786",
                        "--evidence",str(NORMAL),"--previous-receipt",str(BASE/"installed.json")],
                       check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    installed = load(NORMAL/"installed.json")
    desk = load(BASE.parent/"desktop-installation.json")
    live = Path(installed["target"])
    assert installed["installed"] and not installed["personalSaveAccessed"] and installed["hashes"]==load(NORMAL/"static.json")["hashes"]
    assert live/game.exe==Path(desk["executable"]) and digest(live/game.exe)==desk["executableSha256"]
    assert all(digest(Path(row["path"]))==row["sha256"] for row in desk["links"])
    assert all(digest(live/n)==h for n,(_,h) in packages.items())
    assert all(digest(Path(installed["rollback"])/n)==h for n,h in prior["hashes"].items())
    write(OUT/"desktop-installation.json",dict(desk,task="MAIN786",version=786,previousVersion=782,
          rollback=installed["rollback"],programReceipt=str(NORMAL/"installed.json"),visualReview=str(visual)))
    subprocess.run([sys.executable,"-B",str(LAB/"Tools/Workflow/versions.py")],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print("Desktop MAIN786 verified.",flush=True)


if __name__ == "__main__":
    observe_stop_request()
    if sys.argv[1] == "stage":
        stage()
    elif sys.argv[1] == "photo":
        for h in (720,1080):
            photograph(h)
    elif sys.argv[1] == "install":
        install(sys.argv[2])
    else:
        raise SystemExit("Use stage, photo or install.")
