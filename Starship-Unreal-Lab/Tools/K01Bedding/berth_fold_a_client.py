"""Import the folded berth shelf and capture it on the furnished postcard cabin."""
from contextlib import ExitStack
from pathlib import Path
import os
import runpy
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "berth-shelf-fold-a"
OPTICS = STUDY / "shelf-and-ceiling-a"
FOCUS = OPTICS / "projection-focus"
PRIOR = STUDY / "berth-postcard-c"
MASTER = "/Game/Wayfarer/K01BerthOptics/M_K01_BerthOptics"
SLIDE = "/Game/Wayfarer/K01BerthOptics/T_K01_BerthStarSlide"


def editor():
    phase = os.environ["WF_DECK_PHASE"]
    sys.path.insert(0,str(Path(__file__).parent))
    from berth_fold_a_optics import update
    update(OUT, phase)
    runpy.run_path(str(LAB / "Tools/CargoDeck753/native.py"), run_name="__main__")


def stage():
    from service_wall_client import exterior, game
    geo = game.read(OUT / "geometry.json")["assets"]
    meshes = [r["asset"] for r in geo.values()]
    native_assets = meshes + [MASTER]
    shaders = {s:r.get("bindings",{}).get(s,"/Game/Wayfarer/Materials/Instances/MI_"+s)
               for r in geo.values() for s in r["slots"]}
    inputs = {p.name:game.digest(p) for p in [
        *sorted((OUT/"fbx").glob("*.fbx")), OUT/"geometry.json",
        LAB/"Tools/CargoDeck753/native.py", Path(__file__).with_name("berth_fold_a_optics.py"),
        FOCUS/"native-ready.json"]}
    if (OUT/"bundle/files.json").is_file():
        assert game.read(OUT/"input-hashes.json") == inputs
        return
    originals = exterior.dependencies(dict(enumerate(meshes+list(shaders.values())+[game.read(OPTICS/"optics.json")["asset"]])))
    assert all(exterior.relative(n) in originals for n in meshes)
    exterior.OUT = OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for n in [MASTER,SLIDE]:
            r = exterior.relative(n)
            assert game.digest(FOCUS/"native"/r) == game.read(FOCUS/"native-ready.json")[r.as_posix()]
            target = game.host/r
            assert not target.exists() and not (LAB/r).exists()
            target.parent.mkdir(exist_ok=True,parents=True)
            stack.callback(target.unlink, missing_ok=True)
            shutil.copy2(FOCUS/"native"/r,target)
        ready = OUT/"native-ready.json"
        if not ready.exists():
            for phase in ("import","reopen"):
                env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_VISUAL_STUDY_DIR=str(OUT),
                           WF_DECK_PHASE=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
                seq = 1
                while (OUT/f"shelf-{phase}-{seq}.log").exists():
                    seq += 1
                with exterior.reserve("texture"):
                    game.run_tool([str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                                   "-script="+str(Path(__file__)),*game.guard.FLAGS],game.host,f"shelf-{phase}-{seq}",OUT,env)
            for prefix in ("native","relocated-optics"):
                assert game.read(OUT/(prefix+"-import.json")) == game.read(OUT/(prefix+"-reopen.json"))
            hashes = {}
            for n in native_assets:
                r = exterior.relative(n)
                target = OUT/"native"/r
                target.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(game.host/r,target)
                hashes[r.as_posix()] = game.digest(target)
            game.write(OUT/"input-hashes.json",inputs)
            game.write(ready,hashes)
        else:
            assert game.read(OUT/"input-hashes.json") == inputs
            for r,sha in game.read(ready).items():
                assert game.digest(OUT/"native"/r) == sha
                shutil.copy2(OUT/"native"/r,game.host/r)
        game.write(OUT/"asset.json",dict(asset=meshes[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(meshes[0][6:]),"K01BerthFoldACook",assets_only=True,
                    extra_assets=native_assets[1:],container_name="z"*40+"K01BerthFoldA_800_P")


def repack(source, keep_out, label):
    """Retain all other exports from the earlier container with their original cooked bytes."""
    from service_wall_client import exterior, game
    original = game.read(source/"files.json")
    target = OUT/("retained-"+label)
    target.mkdir(parents=True,exist_ok=True)
    record = {}
    for kind in ("pak","io"):
        lines = (source/(kind+".txt")).read_text("utf-8").splitlines()
        filtered = [line for line in lines if Path(line.split('"')[3]).stem not in keep_out]
        assert 0 < len(filtered) < len(lines), (source,kind)
        record[kind] = filtered
    old_name, = (p for p in original if p.endswith(".pak"))
    root, revision, patch = Path(old_name).stem.rsplit("_",2)
    new_name = root+"RetainedA_"+("788" if label=="focus" else revision)+"_"+patch
    if (target/"files.json").is_file():
        assert game.read(target/"responses.json")==record
        return target
    for kind,lines in record.items():
        assert all(Path(line.split('"')[1]).is_file() for line in lines)
        (target/(kind+".txt")).write_text("\n".join(lines)+"\n",encoding="utf8")
    cooked = next(p for p in Path(record["io"][0].split('"')[1]).parents if p.name=="Windows")
    meta = cooked/"HostProject/Metadata"
    commands = target/"commands.txt"
    commands.write_text(f'-Output="{target/(new_name+".utoc")}" -ContainerName={new_name} -ResponseFile="{target/"io.txt"}"\n',encoding="utf8")
    opts = ["-unattended","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0"]
    tool = str(game.engine/"UnrealPak.exe")
    with exterior.reserve("cook"):
        game.run_tool([tool,game.project,"-CreateGlobalContainer="+str(target/"global.utoc"),
                       "-CookedDirectory="+str(cooked),"-Commands="+str(commands),
                       "-ScriptObjects="+str(meta/"scriptobjects.bin"),"-PackageStoreManifest="+str(meta/"packagestore.manifest"),
                       *opts],game.host,"iostore",target)
        game.run_tool([tool,str(target/(new_name+".pak")),"-Create="+str(target/"pak.txt"),*opts],game.host,"pak",target)
    game.write(target/"responses.json",record)
    game.write(target/"files.json",{new_name+e:game.digest(target/(new_name+e)) for e in (".pak",".utoc",".ucas")})
    return target


def mount():
    from service_wall_client import game
    base = PRIOR/"mounted"
    exclude = {Path(r["asset"]).name for r in game.read(OUT/"geometry.json")["assets"].values()} | {Path(MASTER).name}
    skip = set()
    held = []
    base_files = game.read(base/"files.json")
    for label,source in [("wall",STUDY/"bedside-wall-b/bundle"),("shelf",OPTICS/"bundle"),("focus",FOCUS/"bundle")]:
        for name,sha in game.read(source/"files.json").items():
            alias = name.replace("_787_P.","_788_P.") if label=="focus" else name
            assert base_files[alias] == sha
            skip.add(alias)
        # The final focused slide supersedes the earlier version at the same package path.
        removed = exclude | ({Path(SLIDE).name} if label=="shelf" else set())
        held.append(repack(source,removed,label))
    directory = OUT/"mounted"
    directory.mkdir(exist_ok=True)
    rows = {}
    for folder,remove in [(base,skip),*((f,set()) for f in held+[OUT/"bundle"])]:
        for name,sha in game.read(folder/"files.json").items():
            if name in remove:
                continue
            assert name not in rows and game.digest(folder/name)==sha
            dest=directory/name
            if not dest.exists():
                os.link(folder/name,dest)
            assert game.digest(dest)==sha
            rows[name]=sha
    game.write(directory/"files.json",rows)
    return directory


def corrected_mount():
    from service_wall_client import game, stage_meshes
    correction=OUT/"fixture-correction"
    stage_meshes(correction,"K01ShelfMountCorrectionCook","z"*41+"K01ShelfFixtureCorrection_801_P")
    exclude={Path(r["asset"]).name for r in game.read(correction/"geometry.json")["assets"].values()}
    base=OUT/"mounted"
    files=game.read(base/"files.json")
    changed=[]
    skip=set()
    # The old wall plates may also have been carried forward by the galley or lamp revisions.
    for label,source in [("seat",STUDY/"berth-reading-lamp-c/wall-seat/bundle"),
                         ("galley",STUDY/"living-service-wall-b/a1-flush-panels/bundle"),
                         ("bend",STUDY/"living-service-wall-b/b3-long-sweep/bundle"),
                         ("trim",STUDY/"living-service-wall-b/r2-stock-face/bundle"),
                         ("first",OUT/"bundle")]:
        stems={Path(line.split('"')[3]).stem for line in (source/"io.txt").read_text("utf8").splitlines()}
        if not stems.intersection(exclude):
            continue
        for name,sha in game.read(source/"files.json").items():
            assert files[name]==sha
            skip.add(name)
        if stems-exclude:
            changed.append(repack(source,exclude,"r2-"+label))
    target=OUT/"mounted-r2"
    target.mkdir(exist_ok=True)
    merged={}
    for folder,remove in [(base,skip),*((p,set()) for p in changed+[correction/"bundle"])]:
        for name,sha in game.read(folder/"files.json").items():
            if name in remove:
                continue
            assert name not in merged and game.digest(folder/name)==sha
            if not (target/name).exists():
                os.link(folder/name,target/name)
            assert game.digest(target/name)==sha
            merged[name]=sha
    game.write(target/"files.json",merged)
    return target


def retain_wall_revisions():
    removals={"batch_012_part_02371","batch_012_part_02374"}
    for label,sub in [("galley","a1-flush-panels"),("bend","b3-long-sweep"),("trim","r2-stock-face")]:
        repack(STUDY/"living-service-wall-b"/sub/"bundle",removals,"r2-"+label)


def photograph(height,upper,overlay,corrected=False):
    from service_wall_client import exterior,game,SEED
    observer=(STUDY/"berth-shelf-and-overhead-concepts/reference/observer" if upper
              else STUDY/"berth-reading-lamp-c/observer")
    previous=(FOCUS/"final/shipping/ceiling/after" if upper else PRIOR/"shipping")/str(height)
    shipping=OUT/("shipping-r2" if corrected else "shipping")
    target=(shipping/"upper" if upper else shipping)/str(height)
    ref=game.read(previous/"captures.json")
    build=game.read(observer/"build.json")
    binary=observer/build["binary"]
    assert build["hostRestored"] and build["sha256"]==game.digest(binary)==ref["clientSha256"]
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for row,old in zip(metrics["samples"],ref["samples"],strict=True):
            for key in old:
                if key!="partTriangles" or not upper:
                    assert row[key]==old[key],(key,row,old)
            if upper:
                assert row["partTriangles"]["part_00155"]==game.read(OUT/"geometry.json")["assets"]["part_00155"]["triangles"]
                assert all(v==row["partTriangles"][k] for k,v in old["partTriangles"].items() if k!="part_00155")
    pins=dict(mount=game.digest(overlay/"files.json"),reference=game.digest(previous/"captures.json"),
              seed=game.digest(SEED),client=build["sha256"])
    if not (target/"captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=binary,folder=target,bundle_dir=overlay,height=height,
                     seed=SEED,base_version=786,fixed_step=True,expected_images=list(ref["images"]),distribution_check=check)
        game.write(target/"shelf-inputs.json",pins)
    assert game.read(target/"shelf-inputs.json")==pins
    result=game.read(target/"captures.json")
    safety=game.read(target/"client-safety.json")
    assert safety["windows"]==safety["endpoints"]==safety["exitCode"]==0
    for n,sha in result["images"].items():
        assert game.digest(target/n)==sha and game.digest(previous/n)==ref["images"][n]
    return dict(before=str(previous),after=str(target),images=result["images"])


def main():
    from galley_upper_client import use_host_shell
    from service_wall_client import game
    from service_wall_b3_client import background_scope
    OUT.mkdir(exist_ok=True,parents=True)
    use_host_shell()
    action=sys.argv[1] if len(sys.argv)>1 else "review"
    with background_scope(OUT,task="K01 folded berth shelf"):
        if action=="retain-walls":
            retain_wall_revisions()
        if action=="retain":
            previous_names={"batch_001_part_00155","batch_014_part_02638","batch_014_part_02639",
                            Path(MASTER).name, *("batch_006_part_"+str(n).zfill(5) for n in range(1307,1311))}
            for label,source in [("wall",STUDY/"bedside-wall-b/bundle"),("shelf",OPTICS/"bundle"),("focus",FOCUS/"bundle")]:
                removed=previous_names | ({Path(SLIDE).name} if label=="shelf" else set())
                print(repack(source,removed,label),flush=True)
        if action in ("stage","review"):
            stage()
        if action in ("mount","review"):
            mount()
        if action in ("correct","correct-stage"):
            corrected_mount()
        if action in ("photos","review","correct","correct-photo"):
            corrected=action.startswith("correct")
            pairs={}
            for h,upper in ((720,False),(720,True),(1080,False)):
                key=("upper-" if upper else "berth-")+str(h)
                pairs[key]=photograph(h,upper,OUT/("mounted-r2" if corrected else "mounted"),corrected)
                print(key,pairs[key],flush=True)
            game.write(OUT/("paired-r2.json" if corrected else "paired.json"),
                       dict(captures=pairs,desktopInstalled=False,rollback=str(PRIOR/"mounted")))


if __name__=="__main__":
    if os.environ.get("WF_DECK_PHASE"):
        editor()
    else:
        main()
