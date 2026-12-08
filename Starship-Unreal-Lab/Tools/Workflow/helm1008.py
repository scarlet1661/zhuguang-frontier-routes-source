"""Release the photographed K-01 flight deck on the ordinary 1002 program lineage."""
from pathlib import Path
import mmap

try:
    from . import acceptance, plan
    from .builds import digest, load, safe, write
except ImportError:
    import acceptance, plan
    from builds import digest, load, safe, write


BASE = Path("Automation/Evidence/TitleDeparture1002/normal")
DESKTOP = Path("Automation/Evidence/K01HelmDesktop")
PRODUCTION = DESKTOP / "production"
NORMAL = DESKTOP / "normal"
SELECTION = (PRODUCTION / "production-selection.json").as_posix()
EFFECTIVE = (PRODUCTION / "effective-host-inputs.json").as_posix()
SAVE_KEY = "WayfarerRuntime/Private/WayfarerSaveStore.cpp"
SAVE_SHA = "7749804e19a0210c346bb4378d4d160661572ff9413cbb4ca1462b83bd30e57f"
REVIEWED = Path("Automation/Evidence/K01HelmIntegration/craft-r7/playable/Windows")
PROGRAM = Path("Builds/Wayfarer-Playable-1008/Windows")
PAKS = "WayfarerCandidate/Content/Paks/K01HelmNative_999_P."
CABIN = "WayfarerCandidate/Content/Vessels/K01/"
FILES = {
    PAKS+"pak": "ae36ca4f588287fa8f28172c4072f6492148a97acd9c69f2471ffafc24e3c50a",
    PAKS+"utoc": "0db30dd421ed64c14720ea6d6142aeeed501be0e8b763fc5c29bfb58ff809100",
    PAKS+"ucas": "4104c1a30ec860371d4895d4dcac8251dad02bc2ecf20e249bf30229a17596a5",
    CABIN+"flightdeck.json": "2ae7fdefab45159f548b0ab48beb460eaf79886f2bd7fd164954d299f71f4b9b",
    CABIN+"Deep-Space-LICENSE.txt": "56a7efe152c6ab13f8cfcc5906dc8bc4b21393afbf7c6e315e5533db5a762f34",
}
BASE_STATIC_SHA = "58473838ad1b9c38d2518806965584326f330879e6e7bbbb5528ea79f94a2ff6"
TOOLS = ["Tools/K01HelmIntegration/desktop.py", "Tools/K01HelmIntegration/build_desktop.py", "Tools/Workflow/helm1008.py",
         "Tools/Workflow/plan.py", "Tools/Workflow/acceptance.py", "Tools/Flight275/playable.py"]
CAMERAS = [(720, "forward"), (720, "departed"), (1080, "pilot-workspace-clean")]


def release_files(root):
    files = {name: (safe(root/REVIEWED/name, root), sha) for name, sha in FILES.items()}
    for name, (source, sha) in files.items():
        acceptance.require(digest(source) == sha, "Photographed K-01 release input changed: "+name)
    return files


def selected_sources(root):
    baseline = root/BASE/"static.json"
    acceptance.require(digest(baseline) == BASE_STATIC_SHA, "K-01 release requires the accepted 1002 baseline")
    old = load(baseline)["sourceHashes"]
    selected = load(root/SELECTION)
    wanted, paths = selected["sourceHashes"], selected["sourcePaths"]
    changed = {key for key, sha in wanted.items() if sha != old.get(key)}
    acceptance.require(selected["baselineVersion"] == 1002 and selected["testOnly"] is False
                       and selected["baseSourceHashes"] == old and set(old) <= set(wanted)
                       and set(wanted) == set(paths) and set(selected["changedFiles"]) == changed,
                       "Production source selection is incomplete or references another 1002 build")
    private = ["WayfarerCabinPresentation.cpp", "WayfarerInstrument225.h",
               "WayfarerInterface225.cpp", "WayfarerKestrelHelm.cpp", "WayfarerKestrelDisplayFace.inl",
               "WayfarerPackageAudit.cpp", "HelmInstallAudit.inl"]
    public = ["WayfarerCabinPresentation.h", "WayfarerInterface225.h"]
    allowed = {"WayfarerRuntime/Private/"+n for n in private} | {"WayfarerRuntime/Public/"+n for n in public}
    acceptance.require(changed == allowed, "Unexpected K-01 production source set: "+str(changed ^ allowed))
    for key, rel in paths.items():
        source = safe(root/rel, root)
        acceptance.require((source.is_relative_to(root/plan.SOURCE) or source.is_relative_to(root/"Automation/Evidence"))
                           and source.as_posix().endswith("/"+key),
                           "Unexpected production source location: "+rel)
        acceptance.require(digest(source) == wanted[key], "Production source differs: "+key)
    audit = "WayfarerRuntime/Private/WayfarerPackageAudit.cpp"
    lines = safe(root/paths[audit],root).read_bytes().splitlines(keepends=True)
    include = b'#include "HelmInstallAudit.inl"'
    entry = (b'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("K01HelmInspect")))'
             b'{if(auto Result=KestrelHelmInstallation(R,*Person)){PresentationMetrics=Result;'
             b'Check(TEXT("K01 helm installation"),B(Result,"passed"));Finish(R);}return;}')
    clean = [line for line in lines if line.rstrip(b'\r\n') not in (include,entry)]
    original_audit = safe(root/selected["baseSourcePaths"][audit],root)
    acceptance.require(len(clean)+2 == len(lines) and digest(original_audit) == old[audit]
                       and b''.join(clean) == original_audit.read_bytes(),
                       "1002 audit entry changed outside the explicit K-01 inspection phase")
    effective_inputs(root,selected)
    return wanted, [paths[key] for key in sorted(changed)]


def effective_inputs(root,selection):
    proof = load(root/EFFECTIVE)
    raw = safe(root/selection["sourcePaths"][SAVE_KEY],root).read_bytes()
    include = b'#include "WayfarerSaveStore.h"'
    target = b'FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")'
    host = PRODUCTION/"effective-source"/SAVE_KEY
    expected = raw.replace(include,include+b'\n#include "Misc/CommandLine.h"').replace(target,
               b'(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDesktopProfile"))?'+target
               +b':FPaths::ProjectDir()/TEXT("PlayerData/campaign-unreal.json"))')
    actual_hashes = {**selection["sourceHashes"],SAVE_KEY:SAVE_SHA}
    acceptance.require(raw.count(include)==raw.count(target)==1 and safe(root/host,root).read_bytes()==expected
                       and digest(root/host)==proof["effectiveSaveSHA256"]==SAVE_SHA
                       and proof["sourceHashes"]==actual_hashes
                       and proof["sourcePaths"]=={**selection["sourcePaths"],SAVE_KEY:host.as_posix()}
                       and proof["ordinarySaveSelector"]=="WayfarerDesktopProfile"
                       and proof["saveRoutingSource"]=="Tools/UI298/release.py",
                       "Shipping host save selector differs from the established desktop or portable path")
    return actual_hashes


def freeze_plan(root, captures):
    out = root/NORMAL
    _, changed = selected_sources(root)
    acceptance.require(sorted((c["height"],c["state"]) for c in captures) == sorted(CAMERAS),
                       "The K-01 release needs the driver, departure and full panel views")
    p = plan.create([SELECTION, EFFECTIVE, *changed, *TOOLS], task="MAIN1008", publish=True, root=root,
                    baseline=BASE/"static.json", scope_review="K-01 only: original user view, flight deck mounting, screen routing, entry and departure on the ordinary Shipping executable.")
    for name, value in (("acceptance-plan.json",p), ("capture-plan.json",captures)):
        dest = out/name
        if dest.exists():
            acceptance.require(load(dest) == value, "Frozen K-01 release scope changed: "+name)
        else:
            write(dest, value)
    return acceptance.freeze(out,1008,root)


def verify_program(root, static, build):
    base = load(root/BASE/"static.json")
    package = root/PROGRAM
    acceptance.require(Path(static["root"]) == package and static.get("passed") is True and static["testOnly"] is False,
                       "Expected the complete staged normal K-01 desktop release")
    exe = Path(base["exe"]).relative_to(base["root"])
    pdb = exe.with_suffix(".pdb")
    source = root/PRODUCTION
    compiled = load(source/"build.json")
    selection = load(root/SELECTION)
    acceptance.require(compiled.get("ordinarySources") is True and compiled.get("hostRestored") is True
                       and compiled["testOnly"] is False and compiled["baseContent"]==1002 and compiled["binary"] == exe.name
                       and build["buildSHA256"] == digest(source/"build.json")
                       and compiled["selectionSHA256"]==digest(root/SELECTION)
                       and compiled["effectiveHostInputSHA256"]==digest(root/EFFECTIVE)
                       and compiled["effectiveSourceHashes"]==effective_inputs(root,selection)
                       and compiled["sourceHashes"] == static["sourceHashes"] == selection["sourceHashes"],
                       "Missing ordinary production compiler/source evidence")
    actual = static["hashes"]
    original = base["hashes"]
    added = {k: actual[k] for k in actual.keys()-original.keys()}
    changed = {k for k in original if original[k] != actual.get(k)}
    acceptance.require(Path(static["exe"]) == package/exe and added == FILES
                       and changed == {exe.as_posix(),pdb.as_posix()} and not original.keys()-actual.keys(),
                       "Unreviewed change to desktop contents or wrong staged executable")
    acceptance.require(build["normalExecutableSHA"] == compiled["sha256"] == actual[exe.as_posix()]
                       and compiled["sha256"] != digest(root/REVIEWED/exe),
                       "Expected the new ordinary executable, independent of the inspection build")
    for rel in (exe,pdb):
        acceptance.require(digest(source/rel.name) == digest(package/rel) == actual[rel.as_posix()],
                           "Staged program/symbols differ from the production compiler output")
    with (package/exe).open("rb") as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as binary:
        for literal in ("WayfarerDesktopProfile","WayfarerRuntime/campaign-unreal.json","PlayerData/campaign-unreal.json"):
            acceptance.require(binary.find((literal+"\0").encode("utf-16le"))>=0,
                               "Ordinary executable missing compiled save selector: "+literal)
    for name, (_, sha) in release_files(root).items():
        acceptance.require(digest(safe(package/name,root)) == sha, "Staged cabin file changed: "+name)


def verify_camera_run(root, client, height):
    output = acceptance.evidence(client["output"],root)
    raw = acceptance.evidence(client["receipt"],root)
    acceptance.require(raw == output/"phase-108.json", "Wrong original K-01 camera receipt")
    result, mount = load(raw), load(output/"installation.json")
    metrics = result["presentationMetrics"]
    rows = {s["view"]:s for s in metrics["samples"]}
    states = {s for h,s in CAMERAS if h == height}
    acceptance.require(result["actualPackagedClient"] and result["passed"] and result["checks"]
                       and all(c["pass"] for c in result["checks"]) and not result["personalSaveAccessed"]
                       and not result["osInput"] and not result["nativeWindow"] and client["helmActive"]
                       and metrics["modules"] == 41 and metrics["missing"] == []
                       and set(rows) == states == set(client["screenshots"])
                       and mount["client"] == client["sha256"] and mount["package"] == "native-r7-finish"
                       and mount["geometry"] == "8135f441c826cb1f41b34a308fc1413b543cb98370d76b0075bbbeee694e23eb"
                       and {s+".png" for s in states} == set(mount["views"]),
                       "Incomplete or mismatched native player capture")
    for state in states:
        image = safe(output/client["screenshots"][state],output)
        acceptance.require(image == output/(state+".png") and digest(image) == mount["views"][image.name],
                           "K-01 screenshot differs from the capture process: "+state)
    if height == 720:
        acceptance.require(rows["forward"]["dock"]=="outer_hub" and not rows["forward"]["cruise"]
                           and rows["departed"]["seated"] and rows["departed"]["cruise"]
                           and not rows["departed"]["dock"] and client["departed"],
                           "K-01 ordinary flight handoff was not observed")


def finish_receipts(root, judgement):
    """Called after the owner has reviewed both original-resolution Shipping runs."""
    out = root/NORMAL
    scope, captures = acceptance.validate_plan(out,1008,root)
    lock = acceptance.freeze(out,1008,root)
    static, build = load(out/"static.json"), load(out/"plan.json")
    verify_program(root,static,build)
    acceptance.require(bool(judgement.strip()), "Missing visual assessment of the three Shipping frames")
    exe_sha = build["normalExecutableSHA"]
    checks, images = {}, []
    def bind(name,file,*assertions):
        checks[name] = {"receipt":str(file),"sha256":digest(file),"assertions":["/"+a for a in assertions]}
    for height in (720,1080):
        receipt = out/f"client{height}.json"
        client = load(receipt)
        expected = [row["state"] for row in captures if row["height"] == height]
        acceptance.require(client["passed"] and client["helmActive"] and client["sha256"] == exe_sha
                           and set(client["screenshots"]) == set(expected), "K-01 flight deck screenshots missing")
        bind(f"affected-client-{height}",receipt,"helmActive")
        output = acceptance.evidence(client["output"],root)
        for state in expected:
            image = safe(output/client["screenshots"][state],output)
            images.append({"height":height,"state":state,"path":str(image),"sha256":digest(image),
                           "sourceReceipt":str(receipt)})
    bind("normal-entry",out/"client720.json","normalEntry")
    bind("flight-handoff",out/"client720.json","departed")
    # The source list, compiler output and package deltas have just been read back.
    write(out/"workflow.json",dict(passed=True,reviewedFileSet=True,inputHashes=scope["inputs"]))
    bind("workflow-tests",out/"workflow.json","reviewedFileSet")
    write(out/"native.json",dict(passed=True,productionBuildMatches=True,sourceHashes=scope["sourceHashes"],
                                 buildSHA256=build["buildSHA256"]))
    bind("focused-native",out/"native.json","productionBuildMatches")
    acceptance.require(checks.keys() == scope["requiredChecks"].keys(), "Incomplete scoped K-01 release checks")
    visual = out/"visual-review.json"
    write(visual,dict(passed=True,sha256=exe_sha,images=images,judgement=judgement))
    write(out/"acceptance.json",dict(planSHA256=lock["planSHA256"],visualReview=str(visual),checks=checks))
    proof = acceptance.verify(out,1008,root)
    write(out/"acceptance-verified.json", proof)
    return proof
