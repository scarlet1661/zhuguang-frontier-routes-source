"""Overlay B3 private packages on the already cooked B2 inspection."""
import os
import shutil
import sys
from pathlib import Path
if __package__:
    from .scope import LAB, OUT, B2, P0, P0_HOST, HOST, prepare, read, write, sha
else:
    from scope import LAB, OUT, B2, P0, P0_HOST, HOST, prepare, read, write, sha
sys.path[:0]=[str(LAB/"Tools/RockStation613"),str(LAB/"Tools")]
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

def stage(output=OUT, baseline=B2, host=HOST, scope_dir=Path(__file__).resolve().parent,
          cook_name="TL26Batch03Cook", container="zzzzTL26Batch03_P", prepare_selection=prepare,
          *, inherited_geometry=None):
    observe_stop_request()
    if not (output/"selection.json").exists():
        prepare_selection()
    selection=read(output/"selection.json")
    p0=read(P0/"reopen.json")
    shared=set(read(P0/"shared-inputs.json"))|{p0["privateMI"],*p0["textures"].values()}
    files=[Path("HostProject.uproject"),Path("Config/DefaultEngine.ini"),Path("Config/DefaultGame.ini")]
    files.extend(Path("Content")/(name[6:]+".uasset") for name in shared)
    for rel in files:
        dst=host/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():shutil.copyfile(P0_HOST/rel,dst)
        assert sha(dst)==sha(P0_HOST/rel),rel
    game.host=host
    game.project=str(host/"HostProject.uproject")
    game.guard.idle(host)
    script=Path(__file__).resolve().parents[1]/"batch02/native_delta.py"
    for phase in ("import","reopen"):
        receipt=output/("native-"+phase+".json")
        if not receipt.exists():
            env=dict(os.environ,WF_TL26_BATCH_PHASE=phase,WF_TL26_BATCH_TOOLS=str(scope_dir),
                     WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
            cmd=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(script),*game.guard.FLAGS]
            serial=1+len(list(output.glob("editor-"+phase+"-*-safety.json")))
            with reserve("texture"):game.run_tool(cmd,host,f"editor-{phase}-{serial}",output,env)
        actual=read(receipt)
        assert all(actual[r["asset"]]["sourceSHA256"]==r["sha256"] for r in selection["imports"])
    assert read(output/"native-import.json")==read(output/"native-reopen.json")
    original=read(baseline/"after/native-geometry.json") if inherited_geometry is None else inherited_geometry
    delta=read(output/"native-delta.json")
    for state in ("before","after"):
        merged={name:delta[r["asset"]] if r["asset"] in delta else original[name] for name,r in selection[state].items()}
        assert all(len(merged[k]["indices"])==3*r["triangles"] for k,r in selection[state].items())
        write(output/state/"native-geometry.json",merged)
    assets=[r["asset"] for r in selection["imports"]]
    write(output/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
    if not (output/"bundle/files.json").exists():
        game.bundle(output,Path(assets[0][6:]),cook_name,assets_only=True,extra_assets=assets[1:],container_name=container)
    target=output/"mounted";target.mkdir(exist_ok=True)
    combined={}
    for src in (baseline/"mounted",output/"bundle"):
        for name,h in read(src/"files.json").items():
            assert Path(name).name==name and name not in combined and sha(src/name)==h
            if not (target/name).exists():os.link(src/name,target/name)
            assert sha(target/name)==h
            combined[name]=h
    write(target/"files.json",combined)
    print(cook_name,"re-opened and cooked",len(assets),"private assets",flush=True)

if __name__=="__main__":stage()
