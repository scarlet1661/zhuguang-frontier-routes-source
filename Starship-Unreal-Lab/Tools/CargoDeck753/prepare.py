"""Stage only the visual assets for the two K-01 access covers and nearby tread."""
import os
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
RIBS_R2=sys.argv[1:]==["ribs-r2"]
OUT=LAB/"Automation/Evidence/K01CargoDeckStudy"/("ribs-r2" if RIBS_R2 else "sample")
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior

game=exterior.game

def run_editor(phase, output):
    attempt=1
    while (output/f"deck-{phase}-{attempt}-safety.json").exists() or (output/f"deck-{phase}-{attempt}.log").exists():
        attempt+=1
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
          "-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
    env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    env["WF_VISUAL_STUDY_DIR"]=str(output)
    with exterior.reserve("texture"):
        game.run_tool(args,game.host,f"deck-{phase}-{attempt}",output,env)
    assert (output/f"native-{phase}.json").is_file(),phase

def stage_meshes(output, cook_name, container):
    exterior.OUT=output
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    assets=game.read(output/"geometry.json")["assets"]
    names={p:r["asset"] for p,r in assets.items()}
    rels=[exterior.relative(n) for n in names.values()]
    materials={s:"/Game/Wayfarer/Materials/Instances/MI_"+s for r in assets.values() for s in r["slots"]}
    files=exterior.dependencies({**names,**materials})
    assert all(r in files for r in rels)
    inputs={p:game.digest(output/"fbx"/(Path(n).name+".fbx")) for p,n in names.items()}
    if (output/"bundle/files.json").exists():
        assert game.read(output/"imported-inputs.json")==inputs
        return
    with exterior.stage(files):
        if not (output/"native-ready.json").exists():
            saved=output/"native-saved.json"
            if saved.is_file():
                checkpoint=game.read(saved)
                assert checkpoint["inputs"]==inputs and checkpoint["importHash"]==game.digest(output/"native-import.json")
                for r in rels:
                    target=output/"native"/r
                    assert game.digest(target)==checkpoint["files"][r.as_posix()]
                    shutil.copy2(target,game.host/r)
            else:
                run_editor("import",output)
                for r in rels:
                    target=output/"native"/r
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/r,target)
                game.write(saved,dict(inputs=inputs,files={r.as_posix():game.digest(output/"native"/r) for r in rels},
                                      importHash=game.digest(output/"native-import.json")))
            run_editor("reopen",output)
            assert game.read(output/"native-reopen.json")==game.read(output/"native-import.json")
            game.write(output/"native-ready.json",{r.as_posix():game.digest(output/"native"/r) for r in rels})
            game.write(output/"imported-inputs.json",inputs)
        else:
            assert game.read(output/"imported-inputs.json")==inputs
            for r in rels:
                assert game.read(output/"native-ready.json")[r.as_posix()]==game.digest(output/"native"/r)
                shutil.copy2(output/"native"/r,game.host/r)
        paths=list(names.values())
        game.write(output/"asset.json",dict(asset=paths[0],cookSinglePackageNoRefs=True))
        game.bundle(output,Path(paths[0][6:]),cook_name,assets_only=True,
                    extra_assets=paths[1:],container_name=container)

def cook():
    if RIBS_R2:
        stage_meshes(OUT,"K01CargoDeck753RibsCook","zzzzzzK01CargoDeck753Ribs_754_P")
    else:
        stage_meshes(OUT,"K01CargoDeck753Cook","zzzzzzK01CargoDeck753_753_P")

if __name__=="__main__":cook()
