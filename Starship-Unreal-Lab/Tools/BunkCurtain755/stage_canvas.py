"""Cook the revised cloth, its private material and the approved unchanged A web."""
from contextlib import ExitStack
from pathlib import Path
import os
import shutil
import sys


LAB=Path(__file__).resolve().parents[2]
ROOT=LAB/"Automation/Evidence/K01BunkCurtainStudy/strap-a"
variant=sys.argv[1] if len(sys.argv)>1 else "drape-r2"
assert variant in ("drape-r2","mid-tie","upper-fall")
UPPER=variant=="upper-fall"
REUSE_MATERIAL=variant!="drape-r2"
SOURCE=ROOT/("mid-tie" if UPPER else "drape-r2")
OUT=ROOT/variant
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior
game=exterior.game


def editor(phase):
    number=1
    while (OUT/f"canvas-{phase}-{number}-safety.json").exists() or (OUT/f"canvas-{phase}-{number}.log").exists():
        number+=1
    script=LAB/"Tools/CargoDeck753/native.py" if REUSE_MATERIAL else Path(__file__).with_name("canvas_native.py")
    cmd=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
         "-script="+str(script),*game.guard.FLAGS]
    env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,WF_VISUAL_STUDY_DIR=str(OUT),
             WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    if UPPER:
        env["WF_VISUAL_STUDY_PART"]="part_00160"
    with exterior.reserve("texture"):
        game.run_tool(cmd,game.host,f"canvas-{phase}-{number}",OUT,env)
    assert (OUT/f"native-{phase}.json").is_file()
    if not REUSE_MATERIAL:
        assert (OUT/f"material-{phase}.json").is_file()


def build():
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    assets=game.read(OUT/"geometry.json")["assets"]
    names={k:g["asset"] for k,g in assets.items()}
    materials={s:"/Game/Wayfarer/Materials/Instances/MI_"+s for g in assets.values() for s in g["slots"]}
    files=exterior.dependencies({**names,**materials})
    private=["/Game/Wayfarer/BunkCurtain755/"+n for n in
             ("M_K01_BerthCanvas","T_K01_BerthCanvas_BC","T_K01_BerthCanvas_N")]
    packages=[*names.values(),*private]
    rels=[exterior.relative(p) for p in packages]
    inputs={p.relative_to(OUT).as_posix():game.digest(p) for d in ("fbx","textures") for p in (OUT/d).glob("*")}
    assert all(exterior.relative(n) in files for n in names.values())
    reused=list(private)
    if UPPER:
        strap=names["part_00161"]
        strap_rel=exterior.relative(strap)
        files[strap_rel]=SOURCE/"native"/strap_rel
        reused.append(strap)
    if REUSE_MATERIAL:
        assert len(inputs)==(1 if UPPER else 2)
        accepted=game.read(SOURCE/"native-ready.json")
        for p in reused:
            rel=exterior.relative(p)
            inputs[p]=game.digest(SOURCE/"native"/rel)
            assert inputs[p]==accepted[rel.as_posix()]
    else:
        assert len(inputs)==4
    if (OUT/"bundle/files.json").exists():
        assert game.read(OUT/"imported-inputs.json")==inputs
        return
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(files))
        for pak in private:
            rel=exterior.relative(pak)
            f=game.host/rel
            assert not (LAB/rel).exists() and f.resolve().is_relative_to((game.host/"Content").resolve())
            f.parent.mkdir(parents=True,exist_ok=True)
            backup=OUT/"host-hold"/rel
            assert not backup.exists()
            if f.exists():
                backup.parent.mkdir(parents=True,exist_ok=True)
                os.replace(f,backup)
                stack.callback(os.replace,backup,f)
            else:
                stack.callback(f.unlink,missing_ok=True)
            if REUSE_MATERIAL:
                shutil.copy2(SOURCE/"native"/rel,f)
        if not (OUT/"native-ready.json").is_file():
            editor("import")
            editor("reopen")
            assert game.read(OUT/"native-reopen.json")==game.read(OUT/"native-import.json")
            if REUSE_MATERIAL:
                assert all(game.digest(game.host/exterior.relative(p))==inputs[p] for p in reused)
            else:
                assert game.read(OUT/"material-reopen.json")==game.read(OUT/"material-import.json")
            for rel in rels:
                dst=OUT/"native"/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dst)
            game.write(OUT/"imported-inputs.json",inputs)
            game.write(OUT/"native-ready.json",{r.as_posix():game.digest(OUT/"native"/r) for r in rels})
        else:
            assert inputs==game.read(OUT/"imported-inputs.json")
            for rel in rels:
                assert game.digest(OUT/"native"/rel)==game.read(OUT/"native-ready.json")[rel.as_posix()]
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        game.write(OUT/"asset.json",dict(asset=packages[0],cookSinglePackageNoRefs=True))
        tag="K01BunkCurtain755"+{"mid-tie":"MidTie","upper-fall":"UpperFall","drape-r2":"DrapeR2"}[variant]
        game.bundle(OUT,Path(packages[0][6:]),tag+"Cook",assets_only=True,
                    extra_assets=packages[1:],container_name="zzzzzzz"+tag+"_755_P")


if __name__=="__main__":
    build()
