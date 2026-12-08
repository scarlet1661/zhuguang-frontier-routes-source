"""Import only the private mesh overrides and mount them alongside the accepted P0 bundle."""
import os
from pathlib import Path
import shutil
import sys
from scope import LAB, OUT, P0, HOST, P0_HOST, ORIGINAL, read, write, sha, prepare
sys.path[:0]=[str(LAB/"Tools/RockStation613"),str(LAB/"Tools")]
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

def copy_input(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():shutil.copyfile(src,dst)
    assert sha(src)==sha(dst),(src,dst)

def stage():
    observe_stop_request()
    prepare()
    sel=read(OUT/"selection.json")
    for name in ("HostProject.uproject","Config/DefaultEngine.ini","Config/DefaultGame.ini"):
        copy_input(P0_HOST/name,HOST/name)
    baseinfo=read(P0/"reopen.json")
    names=set(read(P0/"shared-inputs.json"))|{baseinfo["privateMI"],*baseinfo["textures"].values()}
    for asset in names:
        rel=Path("Content")/(asset.removeprefix("/Game/")+".uasset")
        copy_input(P0_HOST/rel,HOST/rel)
    game.host=HOST
    game.project=str(HOST/"HostProject.uproject")
    game.guard.idle(HOST)
    for phase in ("import","reopen"):
        path=OUT/("native-"+phase+".json")
        if not path.is_file():
            script=Path(__file__).with_name("native_delta.py")
            env=dict(os.environ,WF_TL26_BATCH_PHASE=phase,WF_TL26_BATCH_TOOLS=str(script.parent),WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
            args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(script),*game.guard.FLAGS]
            n=len(list(OUT.glob("editor-"+phase+"-*-safety.json")))+1
            with reserve("texture"):game.run_tool(args,HOST,f"editor-{phase}-{n}",OUT,env)
        report=read(path)
        for row in sel["imports"]:assert report[row["asset"]]["sourceSHA256"]==row["sha256"]
    assert read(OUT/"native-import.json")==read(OUT/"native-reopen.json")
    delta=read(OUT/"native-delta.json");original=read(P0/"native-geometry.json")
    for state in ("before","after"):
        merged={k:delta[r["asset"]] if r["asset"] in delta else original[k] for k,r in sel[state].items()}
        assert all(len(merged[k]["indices"])==3*r["triangles"] for k,r in sel[state].items())
        write(OUT/state/"native-geometry.json",merged)
    names=[r["asset"] for r in sel["imports"]]
    write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
    if not (OUT/"bundle/files.json").is_file():
        game.bundle(OUT,Path(names[0][6:]),"TL26Batch02Cook",assets_only=True,extra_assets=names[1:],container_name="zzzzTL26Batch02_762_P")
    combined={}
    mounted=OUT/"mounted";mounted.mkdir(exist_ok=True)
    for src in (P0/"bundle",OUT/"bundle"):
        for n,h in read(src/"files.json").items():
            assert Path(n).name==n and n not in combined and sha(src/n)==h
            if not (mounted/n).exists():os.link(src/n,mounted/n)
            assert sha(mounted/n)==h
            combined[n]=h
    write(mounted/"files.json",combined)
    print("Cooked private overrides; reopened before/after triangles:",*[sum(r["triangles"] for r in sel[k].values()) for k in ("before","after")],flush=True)
if __name__=="__main__":stage()

