"""Overlay only the hull carrying the pair of roof hatches on the accepted MAIN983 mount."""
import os
from pathlib import Path
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Spine983 import client as prior
from K01HullSkin948.client import stage
from K01Rail970.review import playable

art,game=prior.art,prior.game
out=prior.ev/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])
def bake():
    row=game.read(out/"model/hatches.json")
    row["fbx"]=str(out/"model"/row["fbx"])
    old=game.read(base/"recipe.json")["rows"][row["part"]]
    assert old["asset"]==row["asset"] and old["sha256"]==row["baseSha256"]
    return stage(prior=base,out=out,here=here,layer="z"*157+"RoofFold984_146_P",
                 ancestors=prior.mounted_parents(base),packages=[row["asset"]],dependencies=list(row["slotAssets"].values()),
                 extra_recipe={"rows":{row["part"]:row}},native_script=prior.out/"native_import.py")
if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K01 paired ivory roof folds; original roof camera"):
        for mode in sys.argv[1:]:
            if mode=="stage":bake();continue
            dest=Path(game.read(out/"selected-assets.json")["directory"])
            if mode in ("720","1080"):
                prior.rooftop(dest,int(mode),output=out,before_dir=prior.out/"shipping"/base.name/mode)
            elif mode=="playable":
                playable(out=out,sel=dest,previous_out=prior.out,prefix="K01-RoofFold984-")
            else:raise ValueError(mode)
