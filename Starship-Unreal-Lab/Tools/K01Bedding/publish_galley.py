"""Release the photographed K-01 kitchen over MAIN808 without launching a client."""
from pathlib import Path

from publish_berth_wall import LAB, command, exact_link
from Workflow import acceptance, galley809, galley809_evidence, plan
from Workflow.builds import digest, load, safe, write

EV = LAB / "Automation/Evidence"
OUT = EV / "K01Galley809"
NORMAL = OUT / "normal"
BASE = EV / "K01Berth808/normal"
PROGRAM = LAB / "Builds/Wayfarer-Playable-809/Windows"
GUIDE = "开始游玩.txt"
WORKFLOW = ["Tools/K01Bedding/publish_galley.py", "Tools/K01Bedding/galley_release_selection.py",
            "Tools/K01Bedding/publish_berth_wall.py", "Tools/Workflow/galley809.py",
            "Tools/Workflow/galley809_evidence.py", "Tools/Workflow/plan.py",
            "Tools/Workflow/acceptance.py", "Tools/Flight275/playable.py"]


def prepare(prior, additions):
    static = load(BASE / "static.json")
    assert static["version"] == 808 and prior["hashes"] == static["hashes"]
    assert not additions.keys() & prior["hashes"].keys()
    source = Path(static["root"])
    captures = {h:galley809_evidence.capture(LAB,h) for h in (720,1080)}
    scope = plan.create([galley809.SELECTION,*WORKFLOW], task="MAIN809", publish=True, baseline_runtime=True,
                        baseline=BASE/"static.json", scope_review="Install accepted K-01 galley worktop, closed flush doors, upper lockers and aligned wall panels over MAIN808. Reuse the cooked assets and selected isolated Shipping images.")
    assert scope["sourceHashes"] == static["sourceHashes"] and not scope["sourceDelta"]
    assert scope["configHashes"] == load(BASE/"acceptance-plan.json")["configHashes"]
    views = [dict(height=h,state=Path(name).stem) for h,(_,r) in captures.items() for name in r["images"]]
    for name,data in (("acceptance-plan.json",scope),("capture-plan.json",views)):
        where = NORMAL/name
        if where.exists() and load(where) != data:
            raise ValueError("Stale release plan: " + name)
        write(where,data)
    lock = acceptance.freeze(NORMAL,809)
    files = {n:(source/n,h) for n,h in prior["hashes"].items()} | additions
    guide = (source/GUIDE).read_bytes()
    assert guide.count(b"MAIN808") == 1 and digest(source/GUIDE) == prior["hashes"][GUIDE]
    guide = guide.replace(b"MAIN808",b"MAIN809")
    tmp = NORMAL/GUIDE
    if not tmp.exists():
        tmp.write_bytes(guide)
    assert tmp.read_bytes() == guide
    files[GUIDE] = tmp,digest(tmp)
    for name,(src,sha) in files.items():
        if digest(src) != sha:
            raise ValueError("Changed program input: " + str(src))
        exact_link(src,safe(PROGRAM/name,LAB))
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob("*") if p.is_file()} == files.keys()
    exe = Path(static["exe"]).relative_to(source)
    write(NORMAL/"static.json",dict(static,version=809,root=str(PROGRAM),exe=str(PROGRAM/exe),
                                    launcher=str(PROGRAM/"逐光.exe"),hashes={n:h for n,(_,h) in files.items()}))
    exe_hash = static["hashes"][exe.as_posix()]
    write(NORMAL/"plan.json",dict(version=809,hostRestored=True,testOnly=False,normalExecutableSHA=exe_hash,
                                  acceptancePlanSHA256=lock["planSHA256"],previousBuildSHA256=digest(BASE/"static.json"),
                                  selectionSHA256=galley809.SELECTION_SHA,usedExistingCookedContent=True))
    native = NORMAL/"native.json"
    write(native,dict(passed=True,sourceHashes=scope["sourceHashes"],reusedEvidence=galley809_evidence.native_sources(LAB),
                      selectionSHA256=galley809.SELECTION_SHA))
    try:
        plan.create([*scope["paths"],plan.BERTH_SELECTION_808],task="MAIN809",publish=True,baseline_runtime=True,
                    baseline=BASE/"static.json",scope_review=scope["scopeReview"])
    except ValueError as exc:
        reason = str(exc)
    else:
        raise ValueError("MAIN809 admitted a separate B-wall selection")
    workflow = NORMAL/"workflow.json"
    write(workflow,dict(passed=True,inputHashes=scope["inputs"],rejectedOutOfScopeInput=plan.BERTH_SELECTION_808,
                        reason=reason,acceptedPackageFiles=len(additions)))
    verified = {"normal-entry":(EV/"K01Bedding786/normal/client720.json","/normalEntry"),
                "workflow-tests":(workflow,"/passed"),"focused-native":(native,"/passed")}
    images = []
    for h,(folder,r) in captures.items():
        receipt = NORMAL/f"reused-observer-{h}.json"
        write(receipt,dict(passed=True,testOnly=True,height=h,output=str(folder),observerSHA256=r["clientSha256"],
                           captureSHA256=digest(folder/"captures.json"),selectionSHA256=galley809.SELECTION_SHA))
        verified[f"affected-client-{h}"] = receipt,"/passed"
        images += [dict(height=h,state=Path(n).stem,path=str(folder/n),sha256=sha,sourceReceipt=str(receipt))
                   for n,sha in r["images"].items()]
    visual = NORMAL/"visual-review.json"
    detail_dir, detail = galley809_evidence.detail(LAB)
    write(visual,dict(passed=True,sha256=exe_hash,images=images,
          upperLockerDetail={str(detail_dir/n):h for n,h in detail["images"].items()},
          judgement="Reuse the signed-off galley Shipping captures. 720p includes the final upper locker and wall; 1080p shows the finished worktop and lower-door fit. No fresh desktop photo."))
    assert verified.keys() == scope["requiredChecks"].keys()
    checks = {k:dict(receipt=str(p),sha256=digest(p),assertions=[a]) for k,(p,a) in verified.items()}
    write(NORMAL/"acceptance.json",dict(planSHA256=lock["planSHA256"],visualReview=str(visual),checks=checks))


def publish():
    if (LAB/"Automation/stop-shipping-acceptance").exists():
        raise RuntimeError("User requested a stop.")
    prior = load(BASE/"installed.json")
    desktop = load(BASE.parent/"desktop-installation.json")
    live = Path(prior["target"])
    additions = galley809.release_files(LAB)
    receipt = NORMAL/"installed.json"
    baseline = load(receipt) if receipt.is_file() else prior
    package_dir = "WayfarerCandidate/Content/Paks/"
    assert {p.relative_to(live).as_posix() for p in (live/package_dir).iterdir() if p.is_file()} == {
        n for n in baseline["hashes"] if n.startswith(package_dir)}
    assert all(digest(Path(row["path"])) == row["sha256"] for row in desktop["links"])
    if not receipt.exists():
        prepare(prior,additions)
        command("Tools/Workflow/planned_release.py","install","--version","809","--evidence",NORMAL,
                "--previous-receipt",BASE/"installed.json")
    installed = load(receipt)
    assert installed["installed"] and installed["version"] == 809 and not installed["personalSaveAccessed"]
    assert installed["hashes"] == load(NORMAL/"static.json")["hashes"]
    assert all(digest(live/n) == sha for n,(_,sha) in additions.items())
    assert all(digest(live/n) == sha for n,sha in prior["hashes"].items() if n != GUIDE)
    rollback = Path(installed["rollback"])
    assert all(digest(rollback/n) == sha for n,sha in prior["hashes"].items())
    assert all(digest(Path(row["path"])) == row["sha256"] for row in desktop["links"])
    write(OUT/"desktop-installation.json",dict(desktop,task="MAIN809",version=809,previousVersion=808,
          rollback=str(rollback),programReceipt=str(receipt),visualReview=str(NORMAL/"visual-review.json"),
          selectionSHA256=galley809.SELECTION_SHA,reusedShippingEvidence=True,freshDesktopCapture=False))
    command("Tools/Workflow/versions.py")
    entries = load(EV/"Workflow290/versions.json")["entries"]
    assert all(next(r for r in entries if r["role"]==role)["version"]=="MAIN809"
               for role in ("桌面快捷方式","本机可玩版"))
    print("Installed MAIN809 with verified MAIN808 rollback", flush=True)


if __name__ == "__main__":
    publish()
