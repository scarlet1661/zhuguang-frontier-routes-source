"""Stage and photograph the isolated K-01 shelf and painted-ceiling star projector."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys

from wall_client import SEED, exterior, game, observe_stop_request, reserve

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB/"Automation/Evidence/K01BeddingStudy"
OUT = STUDY/"shelf-and-ceiling-a"
REF = STUDY/"berth-shelf-and-overhead-concepts/reference"
UNDERLAY = STUDY/"bedside-wall-b-weave-r2/mounted-bundles"
PRIVATE = "/Game/Wayfarer/K01BerthOptics/"


def editor(phase):
    env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_DECK_PHASE=phase, WF_VISUAL_STUDY_DIR=str(OUT),
               WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    for label, script in (("shelf", LAB/"Tools/CargoDeck753/native.py"),
                          ("optics", Path(__file__).with_name("berth_optics_native.py"))):
        if label == "shelf" and phase == "import":
            native_meshes = [exterior.relative(row["asset"]) for row in game.read(OUT/"geometry.json")["assets"].values()]
            pins = {p.name: game.digest(p) for p in (OUT/"fbx").glob("*.fbx")}
            pins["importer"] = game.digest(script)
            checkpoint = OUT/"shelf-saved.json"
            if checkpoint.exists():
                record = game.read(checkpoint)
                assert record["inputs"] == pins and record["nativeReport"] == game.digest(OUT/"native-import.json")
                for rel in native_meshes:
                    src = OUT/"native"/rel
                    assert game.digest(src) == record["files"][rel.as_posix()]
                    shutil.copy2(src,game.host/rel)
                continue
        attempt = 1
        while (OUT/f"{label}-{phase}-{attempt}.log").exists():
            attempt += 1
        args = [str(game.engine/"UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                "-script="+str(script), *game.guard.FLAGS]
        with reserve("texture"):
            game.run_tool(args, game.host, f"{label}-{phase}-{attempt}", OUT, env)
        if label == "shelf" and phase == "import":
            files = {}
            for rel in native_meshes:
                src, dest = game.host/rel, OUT/"native"/rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src,dest)
                files[rel.as_posix()] = game.digest(dest)
            game.write(checkpoint,dict(inputs=pins,files=files,nativeReport=game.digest(OUT/"native-import.json")))
    assert (OUT/("native-"+phase+".json")).is_file() and (OUT/("optics-"+phase+".json")).is_file()


def stage():
    exterior.OUT = OUT
    geo = game.read(OUT/"geometry.json")["assets"]
    optics = game.read(OUT/"optics.json")
    names = {part: row["asset"] for part, row in geo.items()}
    names["ceiling"] = optics["asset"]
    mats = {s: "/Game/Wayfarer/Materials/Instances/MI_"+s for row in geo.values() for s in row["slots"]}
    private = [PRIVATE+k for k in ("M_K01_BerthOptics", "MI_K01_BerthCeiling", "T_K01_BerthStarSlide")]
    paths = list(names.values()) + private
    inputs = {p.name: game.digest(p) for p in [*sorted((OUT/"fbx").glob("*.fbx")), OUT/"optics.json",
              OUT/"T_K01_BerthStarSlide.png", Path(__file__).with_name("berth_optics_native.py")]}
    if (OUT/"bundle/files.json").is_file():
        assert inputs == game.read(OUT/"imported-inputs.json")
        return
    game.guard.idle(game.host)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(), OUT/"authorization.json", 0)
    files = exterior.dependencies(names | mats)
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(files))
        for name in private:
            rel = exterior.relative(name)
            target = game.host/rel
            assert target.resolve().is_relative_to((game.host/"Content").resolve())
            assert not (LAB/rel).exists() and not target.exists(), target
            target.parent.mkdir(parents=True, exist_ok=True)
            stack.callback(target.unlink, missing_ok=True)
        ready = OUT/"native-ready.json"
        if ready.exists():
            assert inputs == game.read(OUT/"imported-inputs.json")
            for rel, checksum in game.read(ready).items():
                source = OUT/"native"/rel
                assert game.digest(source) == checksum
                shutil.copy2(source, game.host/rel)
        else:
            editor("import")
            editor("reopen")
            assert game.read(OUT/"native-import.json") == game.read(OUT/"native-reopen.json")
            assert game.read(OUT/"optics-import.json") == game.read(OUT/"optics-reopen.json")
            restored = {}
            for name in paths:
                rel = exterior.relative(name)
                dest = OUT/"native"/rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(game.host/rel, dest)
                restored[rel.as_posix()] = game.digest(dest)
            game.write(OUT/"imported-inputs.json", inputs)
            game.write(ready, restored)
        game.write(OUT/"asset.json", dict(asset=paths[0], cookSinglePackageNoRefs=True))
        game.bundle(OUT, Path(paths[0][6:]), "K01BerthOpticsACook", assets_only=True, extra_assets=paths[1:],
                    container_name="zzzzzzzzzzzzzzzzzzzzzzzzK01BerthOpticsA_787_P")


def mount():
    dest = OUT/"mounted"
    dest.mkdir(exist_ok=True)
    checks = {}
    for src in (UNDERLAY, OUT/"bundle"):
        rows = game.read(src/"files.json")
        for name, sha in rows.items():
            assert name not in checks and game.digest(src/name) == sha, name
            if not (dest/name).is_file():
                os.link(src/name, dest/name)
            assert game.digest(dest/name) == sha, name
            checks[name] = sha
    game.write(dest/"files.json", checks)
    return dest


def photos(height, baseline_only=False, upper_only=False, output=OUT, overlay=None, previous=None):
    before_aisle = REF/"assembled-786/shipping"/str(height)
    for label, observer, names in (
        ("ceiling", REF/"observer", ["pillow-up.png", "upper-from-aisle.png"]),
        ("aisle", STUDY/"bedside-wall-b/observer", ["aisle.png", "backrest-near.png"])):
        if upper_only and label != "ceiling":
            continue
        build = game.read(observer/"build.json")
        binary = observer/build["binary"]
        assert build["hostRestored"] and binary.is_file()
        records = []
        for version in (("before",) if baseline_only else ("before", "after")):
            before = version == "before"
            dest = output/"shipping"/label/version/str(height)
            baseline = OUT/"shipping"/label/"before"/str(height)
            if previous and (previous/"shipping"/label/"before"/str(height)/"captures.json").is_file():
                baseline = previous/"shipping"/label/"before"/str(height)
            if before and (baseline/"captures.json").is_file():
                dest = baseline
            if before and label == "aisle" and (before_aisle/"captures.json").is_file():
                dest = before_aisle
            def check(metrics):
                assert metrics["normalEntry"] and metrics["normalSessionUnchanged"] and metrics["wallComparison"]
                assert [row["file"] for row in metrics["samples"]] == names
                for row in metrics["samples"]:
                    assert row["partTriangles"]["part_00153"] == 15208 and row["fabric"] == "M_K01_WovenBolster"
            if not (dest/"captures.json").is_file():
                game.guard.guard.require_no_authorization(game.guard.guard.processes(), OUT/"camera-authorization.json", 0)
                game.capture("Distribution725", binary=binary, folder=dest, bundle_dir=(UNDERLAY if before else (overlay or mount())),
                             seed=SEED, base_version=786, height=height, fixed_step=True,
                             expected_images=names, distribution_check=check)
            record = game.read(dest/"captures.json")
            check(game.read(dest/"phase-110.json")["presentationMetrics"])
            assert record["testOnly"] and record["clientSha256"] == game.digest(binary)
            assert all(game.digest(dest/n) == h for n,h in record["images"].items())
            records.append((record,dest))
        if not baseline_only:
            first, last = records
            for a,b in zip(first[0]["samples"],last[0]["samples"],strict=True):
                assert all(a[k] == b[k] for k in ("file","cameraLocal","targetLocal","fov"))
            game.write(output/f"photos-{label}-{height}.json", {
                key: {"dir": str(folder), "images": record["images"]} for key,(record,folder)
                in zip(("before","after"), records, strict=True)})


if __name__ == "__main__":
    observe_stop_request()
    if sys.argv[1] == "stage":
        stage()
    else:
        photos(int(sys.argv[2]), baseline_only=sys.argv[1] == "baseline", upper_only=sys.argv[1] == "upper")
