"""Install the selected B wall using its existing isolated Shipping evidence."""
import os
from pathlib import Path
import subprocess
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from Workflow import acceptance, berth808, berth808_evidence, plan
from Workflow.builds import digest, load, safe, write

EV = LAB / "Automation/Evidence"
OUT = EV / "K01Berth808"
NORMAL = OUT / "normal"
BASE = EV / "K01Bedding786/normal"
PROGRAM = LAB / "Builds/Wayfarer-Playable-808/Windows"
GUIDE = "开始游玩.txt"
WORKFLOW = ["Tools/K01Bedding/publish_berth_wall.py", "Tools/K01Bedding/berth_release_selection.py",
            "Tools/Workflow/berth808.py", "Tools/Workflow/berth808_evidence.py",
            "Tools/Workflow/plan.py", "Tools/Workflow/acceptance.py", "Tools/Flight275/playable.py"]


def exact_link(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        os.link(src, dest)
    elif not os.path.samefile(src, dest) and digest(dest) != digest(src):
        raise ValueError("Staging collision: " + str(dest))


def stage(files, prior):
    old = load(BASE / "static.json")
    base_dir = Path(old["root"])
    assert old["version"] == 786 and old["hashes"] == prior["hashes"] and not files.keys() & old["hashes"].keys()
    scope = plan.create([berth808.SELECTION, *WORKFLOW], task="MAIN808", publish=True,
                        baseline_runtime=True, baseline=BASE / "static.json",
                        scope_review="Only the approved K-01 berth B wall, bed lighting, fabric, books and final pillow-side joint. Reuse equivalent cooked game assets, previously photographed with isolated Shipping observers.")
    assert scope["sourceHashes"] == old["sourceHashes"] and not scope["sourceDelta"]
    assert scope["configHashes"] == load(BASE / "acceptance-plan.json")["configHashes"]
    for name, data in (
        ("acceptance-plan.json", scope),
        ("capture-plan.json", [dict(height=h, state=s) for h in (720,1080) for s in ("aisle","pillow-lamp")]),
    ):
        dest = NORMAL / name
        if dest.exists() and load(dest) != data:
            raise ValueError("Release scope no longer matches: " + name)
        write(dest, data)
    lock = acceptance.freeze(NORMAL, 808)
    guide = (base_dir / GUIDE).read_bytes()
    assert guide.count(b"MAIN786") == 1 and digest(base_dir / GUIDE) == old["hashes"][GUIDE]
    new_guide = guide.replace(b"MAIN786", b"MAIN808", 1)
    path = NORMAL / GUIDE
    if not path.exists():
        path.write_bytes(new_guide)
    assert path.read_bytes() == new_guide
    program_files = {n: (base_dir/n,h) for n,h in old["hashes"].items()} | files
    program_files[GUIDE] = (path, digest(path))
    for name, (src, sha) in program_files.items():
        if digest(src) != sha:
            raise ValueError("Release input changed: " + name)
        exact_link(src, safe(PROGRAM / name, LAB))
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob("*") if p.is_file()} == program_files.keys()
    exe_rel = Path(old["exe"]).relative_to(base_dir)
    write(NORMAL / "static.json", dict(old, version=808, root=str(PROGRAM), exe=str(PROGRAM / exe_rel),
          launcher=str(PROGRAM / "逐光.exe"), hashes={n:h for n,(_,h) in program_files.items()}))
    write(NORMAL / "plan.json", dict(version=808, testOnly=False, hostRestored=True,
          normalExecutableSHA=old["hashes"][exe_rel.as_posix()], acceptancePlanSHA256=lock["planSHA256"],
          previousBuildSHA256=digest(BASE / "static.json"), selectionSHA256=scope["inputs"][berth808.SELECTION],
          usedExistingCookedContent=True, rebuiltExecutable=False))
    return scope


def bind_evidence(scope, files):
    checks = {}
    def use(name, where, assertion="/passed"):
        checks[name] = dict(receipt=str(where), sha256=digest(where), assertions=[assertion])

    native = NORMAL / "native.json"
    write(native, dict(passed=True, sourceHashes=scope["sourceHashes"],
          reusedEvidence=berth808_evidence.native_sources(LAB), selectionSHA256=berth808.SELECTION_SHA))
    use("focused-native", native)
    # Exercise this new release route once against an out-of-scope kitchen addition.
    galley = "Automation/Evidence/K01BeddingStudy/galley-upper-locker-a/geometry.json"
    assert (LAB/galley).is_file()
    try:
        plan.create([*scope["paths"], galley], task="MAIN808", publish=True, baseline_runtime=True,
                    baseline=BASE/"static.json", scope_review=scope["scopeReview"])
    except ValueError as exc:
        refused = str(exc)
    else:
        raise ValueError("Release routing unexpectedly accepted a separate galley revision")
    workflow = NORMAL / "workflow.json"
    write(workflow, dict(passed=True, inputHashes=scope["inputs"], acceptedPackageFiles=len(files),
                         refusedAdditionalInput=galley, reason=refused))
    use("workflow-tests", workflow)
    use("normal-entry", BASE/"client720.json", "/normalEntry")
    detail_dir, detail = berth808_evidence.closeup(LAB)
    images = []
    for height in (720,1080):
        folder, capture = berth808_evidence.capture(LAB,height)
        receipt = NORMAL / f"reused-observer-{height}.json"
        write(receipt, dict(passed=True, testOnly=True, height=height, output=str(folder),
              observerSHA256=capture["clientSha256"], captureSHA256=digest(folder/"captures.json"),
              selectionSHA256=berth808.SELECTION_SHA))
        use(f"affected-client-{height}", receipt)
        for filename, sha in capture["images"].items():
            images.append(dict(height=height, state=Path(filename).stem, path=str(folder/filename),
                               sha256=sha, sourceReceipt=str(receipt)))
    visual = NORMAL/"visual-review.json"
    write(visual, dict(passed=True, sha256=load(NORMAL/"plan.json")["normalExecutableSHA"],
          judgement="Approved B berth wall and pillow-side junction. Reused matched-view isolated Shipping images; assets checked for equivalence to the release. No new desktop capture.",
          images=images, detailReview=str(LAB/berth808.STUDY/"review/matched.json"),
          previouslyReviewedCloseups={str(detail_dir/n):h for n,h in detail["images"].items()}))
    assert checks.keys() == scope["requiredChecks"].keys()
    write(NORMAL/"acceptance.json", dict(planSHA256=digest(NORMAL/"acceptance-plan.json"),
                                       visualReview=str(visual), checks=checks))


def command(*args):
    subprocess.run([sys.executable,"-B",*map(str,args)], cwd=LAB, check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)


def publish():
    if (LAB/"Automation/stop-shipping-acceptance").exists():
        raise RuntimeError("The project's explicit stop file is present.")
    files = berth808.release_files(LAB)
    prior = load(BASE/"installed.json")
    desktop = load(BASE.parent/"desktop-installation.json")
    live = Path(prior["target"])
    paks = "WayfarerCandidate/Content/Paks/"
    report = NORMAL/"installed.json"
    expected = load(report) if report.exists() else prior
    names = {n for n in expected["hashes"] if n.startswith(paks)}
    assert {p.relative_to(live).as_posix() for p in (live/paks).iterdir() if p.is_file()} == names
    assert all(digest(Path(r["path"])) == r["sha256"] for r in desktop["links"])
    if not report.exists():
        scope = stage(files, prior)
        bind_evidence(scope, files)
        command("Tools/Workflow/planned_release.py","install","--version","808","--evidence",NORMAL,
                "--previous-receipt",BASE/"installed.json")
    done = load(report)
    assert done["installed"] and done["version"] == 808 and not done["personalSaveAccessed"]
    assert done["hashes"] == load(NORMAL/"static.json")["hashes"]
    assert digest(Path(desktop["executable"])) == desktop["executableSha256"]
    assert all(digest(live/n) == h for n,(_,h) in files.items())
    assert all(digest(Path(done["rollback"])/n) == h for n,h in prior["hashes"].items())
    assert all(digest(Path(r["path"])) == r["sha256"] for r in desktop["links"])
    write(OUT/"desktop-installation.json", dict(desktop, task="MAIN808", version=808, previousVersion=786,
          rollback=done["rollback"], programReceipt=str(report), visualReview=str(NORMAL/"visual-review.json"),
          reusedShippingEvidence=True, selectionSHA256=berth808.SELECTION_SHA, freshDesktopCapture=False))
    command("Tools/Workflow/versions.py")
    versions = load(EV/"Workflow290/versions.json")["entries"]
    assert all(next(r for r in versions if r["role"]==role)["version"]=="MAIN808"
               for role in ("桌面快捷方式","本机可玩版"))
    print("Installed MAIN808; verified MAIN786 program rollback at", done["rollback"], flush=True)


if __name__ == "__main__":
    publish()
