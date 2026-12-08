"""Prepare a disposable Unreal project, native re-open, then cook just the 35 assets."""
import os
from pathlib import Path
import re
import shutil
import sys
from common import LAB,WORK,OUT,PACKAGE,ROOT,data,read,write,sha,check_inputs
sys.path[:0]=[str(LAB/"Tools/RockStation613"),str(LAB/"Tools")]
from candidate_review import game,observe_stop_request
from Workflow.resource_budget import reserve

def run():
    check_inputs()
    observe_stop_request()
    base=game.host
    for r in ["HostProject.uproject","Config/DefaultEngine.ini","Config/DefaultGame.ini"]:
        dst=WORK/r
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or sha(dst)!=sha(base/r):shutil.copy2(base/r,dst)
    binds=data("bindings")["instances"]
    queue=[binds["MI_TL26_Surface"]["parentSuggested"],binds["M_Glass_TwoSided"]["nativePath"]]
    copied={}
    while queue:
        name=queue.pop()
        if name in copied:continue
        r=Path("Content")/(name.removeprefix("/Game/")+".uasset")
        original=LAB/r
        if not original.is_file():continue
        dst=WORK/r
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or sha(dst)!=sha(original):shutil.copy2(original,dst)
        copied[name]=sha(original)
        queue.extend(t.decode() for t in set(re.findall(rb"/Game/[A-Za-z0-9_/-]+",original.read_bytes())))
    assert all(x in copied for x in (binds["MI_TL26_Surface"]["parentSuggested"],binds["M_Glass_TwoSided"]["nativePath"]))
    game.host=WORK
    game.project=str(WORK/"HostProject.uproject")
    game.guard.idle(WORK)
    for phase in ("import","reopen"):
        if (OUT/(phase+".json")).is_file():continue
        count=len(list(OUT.glob("editor-"+phase+"-*-safety.json")))+1
        label=f"editor-{phase}-{count}"
        env=dict(os.environ,WF_TL26_PHASE=phase,WF_TL26_SCRIPT=str(Path(__file__).resolve().parent),WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
        args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
        with reserve("texture"):game.run_tool(args,WORK,label,OUT,env)
        assert (OUT/(phase+".json")).is_file(),label
    assert read(OUT/"import.json")==read(OUT/"reopen.json")
    for name,digest in copied.items():
        r=Path("Content")/(name[6:]+".uasset")
        assert sha(LAB/r)==digest==sha(WORK/r),name
    write(OUT/"shared-inputs.json",copied)
    names=[ROOT+"/Meshes/"+k for k in data("assembly")["parts"]]
    names.append(ROOT+"/Materials/MI_TL26_Surface")
    names.extend(ROOT+"/Textures/"+k for k in data("bindings")["textures"])
    write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
    if not (OUT/"bundle/files.json").is_file():
        game.bundle(OUT,Path(names[0][6:]),"TL26SurveyP0Cook",assets_only=True,extra_assets=names[1:],container_name="zzzTL26Survey754_754_P")
    print("31 meshes, 3 textures and private MI loaded and reopened",flush=True)

if __name__=="__main__":run()
