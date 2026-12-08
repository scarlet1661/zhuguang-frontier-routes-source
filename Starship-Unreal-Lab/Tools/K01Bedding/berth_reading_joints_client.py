"""Compare revised wall junctions in the furnished B room with the same Shipping clients."""
from contextlib import ExitStack
import os
from pathlib import Path
import re
import shutil
import sys

from service_wall_client import STUDY, LAB, SEED, exterior, game
import berth_fold_a_client as folded
import berth_header_client as aisle

BASE = STUDY/"berth-reading-zone-b"
OUT = STUDY/"berth-reading-zone-b-joints"


def material_sources(bindings):
    # Precedence matches the B installation. Only load the selected shaders and their graph dependencies.
    dirs = [STUDY/"bedside-wall-b",STUDY/"bedside-wall-b-weave-r2",STUDY/"berth-postcard-c",
            STUDY/"berth-reading-lamp-c/reference-fit",BASE/"left/opal",STUDY/"berth-header-fabric-continuous"]
    index={}
    for place in dirs:
        for rel,sha in game.read(place/"native-ready.json").items():
            if Path(rel).name.startswith(("M_","MI_","T_")):
                package="/Game/"+Path(rel).with_suffix("").as_posix().removeprefix("Content/")
                index[package]=(place/"native"/rel,sha)
    selected={}
    pending=list(bindings)
    formal=set()
    while pending:
        name=pending.pop()
        if name in selected: continue
        if name not in index:
            formal.add(name)
            continue
        src,sha=index[name]
        assert game.digest(src)==sha,name
        selected[name]=src
        pending.extend(s.decode() for s in re.findall(rb"/Game/[A-Za-z0-9_/-]+",src.read_bytes()))
    assert all(n in selected or (LAB/exterior.relative(n)).is_file() for n in bindings),bindings-selected.keys()
    return selected,formal


def stage(package_name="K01BerthReadingJoints_806_P"):
    spec=game.read(OUT/"geometry.json")["assets"]
    names=[r["asset"] for r in spec.values()]
    bindings={r.get("bindings",{}).get(slot,"/Game/Wayfarer/Materials/Instances/MI_"+slot)
              for r in spec.values() for slot in r["slots"]}
    private,formal=material_sources(bindings)
    originals=exterior.dependencies(dict(enumerate([*names,*formal])))
    assert all(exterior.relative(n) in originals for n in names)
    inputs={p.name:game.digest(p) for p in [OUT/"geometry.json",*(OUT/"fbx").glob("*.fbx")]}
    assert {p.stem for p in (OUT/"fbx").glob("*.fbx")}=={Path(n).name for n in names}
    assert all(inputs[Path(r["asset"]).name+".fbx"]==r["sha256"] for r in spec.values())
    inputs.update({n:game.digest(p) for n,p in private.items()})
    prior=OUT/"superseded-shelf"
    prior_record=OUT/"previous-import.json"
    if prior_record.exists():
        prior=OUT/game.read(prior_record)["directory"]
    if (OUT/"bundle/files.json").is_file():
        if game.read(OUT/"input-hashes.json")==inputs:
            return
        old=game.read(OUT/"input-hashes.json")
        adjustable={Path(spec[tag]["asset"]).name+".fbx" for tag in spec}
        assert old.keys()==inputs.keys() and ({k for k in old if old[k]!=inputs[k]}-{"geometry.json"}) <= adjustable
        prior=OUT/("superseded-"+old["geometry.json"][:12])
        assert not prior.exists()
        prior.mkdir()
        game.write(prior_record,dict(directory=prior.name))
        for n in ("bundle","mounted","shipping","input-hashes.json","native-ready.json","native-import.json","native-reopen.json","native-stock.json"):
            src=(OUT/n).resolve()
            target=(prior/n).resolve()
            assert src.parent==OUT.resolve() and target.parent==prior.resolve() and not target.exists()
            src.rename(target)
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for name,source in private.items():
            rel=exterior.relative(name)
            target=game.host/rel
            assert rel not in originals and not target.exists(),target
            target.parent.mkdir(exist_ok=True,parents=True)
            stack.callback(target.unlink,missing_ok=True)
            shutil.copy2(source,target)
        receipt=OUT/"native-ready.json"
        if not receipt.exists():
            source_dir=OUT
            if prior.is_dir():
                previous=game.read(prior/"native-ready.json")
                old=game.read(prior/"input-hashes.json")
                changed={}
                source_dir=OUT/("changed-source-"+inputs["geometry.json"][:10])
                (source_dir/"fbx").mkdir(exist_ok=True,parents=True)
                for tag,row in spec.items():
                    fbx=Path(row["asset"]).name+".fbx"
                    rel=exterior.relative(row["asset"])
                    if old[fbx]==inputs[fbx]:
                        assert game.digest(OUT/"native"/rel)==previous[rel.as_posix()]
                        shutil.copy2(OUT/"native"/rel,game.host/rel)
                    else:
                        changed[tag]=row
                        shutil.copy2(OUT/"fbx"/fbx,source_dir/"fbx"/fbx)
                assert changed and len(changed)<len(spec)
                game.write(source_dir/"geometry.json",dict(assets=changed))
            for phase in ("import","reopen"):
                i=1
                while (OUT/f"{phase}-{i}.log").is_file(): i+=1
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(source_dir),WF_DECK_PHASE=phase,
                         WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                      "-script="+str(LAB/"Tools/CargoDeck753/native.py"),*game.guard.FLAGS]
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,f"{phase}-{i}",OUT,env)
            if prior.is_dir():
                for phase in ("import","reopen","stock"):
                    path=OUT/f"native-{phase}.json"
                    change=game.read(source_dir/path.name)
                    assert change.keys()==changed.keys()
                    game.write(path,game.read(prior/path.name)|change)
            assert game.read(OUT/"native-import.json")==game.read(OUT/"native-reopen.json")
            pins={}
            for name in names:
                rel=exterior.relative(name)
                target=OUT/"native"/rel
                target.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(game.host/rel,target)
                pins[rel.as_posix()]=game.digest(target)
            game.write(receipt,pins)
            game.write(OUT/"input-hashes.json",inputs)
        else:
            assert game.read(OUT/"input-hashes.json")==inputs
            for rel,sha in game.read(receipt).items():
                assert game.digest(OUT/"native"/rel)==sha
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        game.write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(names[0][6:]),"K01ReadingJoints-"+inputs["geometry.json"][:10],assets_only=True,
                    extra_assets=names[1:],container_name="z"*45+package_name)


def mount(old=None):
    folded.OUT=OUT
    old=old or BASE/"mounted"
    active=game.read(old/"files.json")
    changed={Path(n).stem for n in game.read(OUT/"native-ready.json")}
    seen=set()
    covered=set()
    skip=set()
    add=[]
    for response in STUDY.rglob("io.txt"):
        candidate=response.parent
        manifest=candidate/"files.json"
        if candidate.is_relative_to(OUT) or not manifest.exists(): continue
        pkg=game.read(manifest)
        match=next((n for n,s in pkg.items() if n.endswith(".pak") and active.get(n)==s),None)
        if not match or len(pkg)!=3 or match in seen: continue
        seen.add(match)
        exports={Path(line.split('"')[3]).stem for line in response.read_text("utf8").splitlines()}
        removed=exports & changed
        if not removed: continue
        assert not covered.intersection(removed),(match,removed)
        covered.update(removed)
        skip.update(pkg)
        if exports-removed:
            add.append(folded.repack(candidate,removed,Path(match).stem.lstrip("z")))
    assert covered==changed,changed-covered
    add.append(OUT/"bundle")
    target=OUT/"mounted"
    target.mkdir(exist_ok=True)
    rows={}
    for folder,omit in [(old,skip)]+[(path,set()) for path in add]:
        for name,sha in game.read(folder/"files.json").items():
            if name in omit: continue
            assert name not in rows and game.digest(folder/name)==sha
            if not (target/name).exists(): os.link(folder/name,target/name)
            assert game.digest(target/name)==sha
            rows[name]=sha
    assert {p.name for p in target.iterdir() if p.suffix in (".pak",".utoc",".ucas")}==rows.keys()
    game.write(target/"files.json",rows)
    game.write(OUT/"mount-changes.json",dict(baseline=game.digest(old/"files.json"),replaced=sorted(covered),
                                             retainedBundles=[str(p) for p in add[:-1]]))


def details():
    ref=BASE/"shipping/detail-framed/1080"
    folder=OUT/"shipping/detail-framed/1080"
    obs=BASE/"detail-camera-framed/observer"
    build=game.read(obs/"build.json")
    binary=obs/build["binary"]
    previous=game.read(ref/"captures.json")
    assert build["hostRestored"] and build["sha256"]==game.digest(binary)==previous["clientSha256"]
    updates=game.read(OUT/"geometry.json")["assets"]
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        for row,old in zip(m["samples"],previous["samples"],strict=True):
            expected=dict(old)
            expected["partTriangles"]={tag:updates[tag]["triangles"] if tag in updates else count
                                       for tag,count in old["partTriangles"].items()}
            assert row==expected,(row,expected)
    overlay=OUT/"mounted"
    pins=dict(mount=game.digest(overlay/"files.json"),reference=game.digest(ref/"captures.json"),
              seed=game.digest(SEED),client=build["sha256"])
    if not (folder/"captures.json").is_file():
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=overlay,height=1080,
                     seed=SEED,base_version=786,fixed_step=True,expected_images=list(previous["images"]),distribution_check=check)
        game.write(folder/"inputs.json",pins)
    check(game.read(folder/"phase-110.json")["presentationMetrics"])
    result=game.read(folder/"captures.json")
    assert result["clientSha256"]==pins["client"] and game.read(folder/"inputs.json")==pins
    safe=game.read(folder/"client-safety.json")
    assert safe["windows"]==safe["endpoints"]==safe["exitCode"]==0
    for n,sha in result["images"].items():
        assert game.digest(folder/n)==sha and game.digest(ref/n)==previous["images"][n]
    return dict(before=str(ref),after=str(folder),images=result["images"])


def photos():
    aisle.OUT=OUT
    pairs={}
    for h in (720,1080):
        pairs[str(h)]=aisle.photo(h,False,BASE/"shipping")
        print("aisle",h,flush=True)
    pairs["details"]=details()
    game.write(OUT/"paired.json",dict(captures=pairs,desktopInstalled=False,rollback=str(BASE/"mounted")))
    # Only the superseded local run is disposable. The earlier B installation is the comparison baseline.
    for prior in OUT.glob("superseded-*"):
        assert prior.parent.resolve()==OUT.resolve() and (prior/"native-ready.json").is_file()
        for name in ("bundle","mounted","shipping"):
            target=(prior/name).resolve()
            assert target.parent==prior.resolve() and target.is_relative_to(OUT.resolve())
            if target.is_dir(): shutil.rmtree(target)


if __name__=="__main__":
    from galley_upper_client import use_host_shell
    from service_wall_b3_client import background_scope
    use_host_shell()
    with background_scope(OUT,task="K01 B reading zone joint comparison"):
        for action in ([stage,mount,photos] if len(sys.argv)==1 else [dict(stage=stage,mount=mount,photos=photos)[sys.argv[1]]]):
            action()
