"""Mount the fixed seat alone on MAIN966 and use its unchanged camera and mechanism."""
import os,sys,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Belly966 import client as previous
from K01HullSkin948.client import stage

art,game=previous.art,previous.game
out=previous.out.parent/here.name
base=Path(game.read(previous.out/"selected-assets.json")["directory"])

def capture(dest):
    previous.out=out
    for mode in ("close","open","detail"):
        previous.record(dest,mode)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K01 belly hatch fixed saddle isolated Shipping"):
        mode=sys.argv[1]
        if mode=="stage":
            rows={k:dict(r,fbx=str(out/"model"/r["fbx"])) for k,r in game.read(out/"model/manifest.json")["parts"].items()}
            stage(prior=base,out=out,here=here,layer="z"*140+"Belly967_129_P",
                  packages=[r["asset"] for r in rows.values()],extra_recipe={"rows":rows},
                  native_script=out.parent/"K01LiftDeck958/native_import.py")
        elif mode=="film":
            capture(Path(game.read(out/"selected-assets.json")["directory"]))
