"""Import and mount the private cargo-lift parts above the selected two-flight stair."""
from pathlib import Path
import os
import sys
import shutil

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Access954 import client as previous

art, game=previous.art,previous.game
out=previous.out.parent/here.name
base=Path(game.read(previous.out/"selected-assets.json")["directory"])
rows=game.read(out/"model/manifest.json")["parts"]


def stage():
    meshes={k:dict(v,fbx=str(out/"model"/v["fbx"])) for k,v in rows.items()}
    return previous.prior.builder.stage(prior=base,out=out,here=here,packages=[v["asset"] for v in rows.values()],
        native_script=previous.prior.HERE/"native.py",extra_recipe={"rows":meshes},layer="z"*129+"Mast955_118_P")


def stage_guard(dest):
    work=out/"guard-assets"
    folder=out/"guards"
    meshes={k:dict(v,fbx=str(folder/v["fbx"])) for k,v in game.read(folder/"manifest.json")["parts"].items()}
    final=previous.prior.builder.stage(prior=dest,out=work,here=here,packages=[r["asset"] for r in meshes.values()],
        native_script=previous.prior.HERE/"native.py",extra_recipe={"rows":meshes},layer="z"*130+"Mast955Guard_119_P")
    game.write(out/"selected-assets.json",game.read(work/"selected-assets.json"))
    return final


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 cargo lift mast bearings, sleeves and platform saddles"):
        dest=stage()
        if (out/"guards/manifest.json").exists():
            dest=stage_guard(dest)
        print(dest,flush=True)
        previous.playable(dest,output=out,baseline=previous.out,prefix="K01-Mast955-")
