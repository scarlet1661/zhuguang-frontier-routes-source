"""Mount the three visual meshes onto MAIN956. Reuse its saved poses and exposure."""
from pathlib import Path
import sys
import shutil
import os

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck956 import client as previous

game=previous.game
prior_out=previous.out
out=prior_out.parent/here.name
base=Path(game.read(prior_out/"selected-assets.json")["directory"])

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    previous.art.use_host_shell()
    with previous.art.background_scope(out,task="K-01 lift platform perimeter and folded guard clearance"):
        folder=out/"model"
        rows={k:dict(v,fbx=str(folder/v["fbx"])) for k,v in game.read(folder/"manifest.json")["parts"].items()}
        builder=previous.mast.previous.prior
        dest=builder.builder.stage(prior=base,out=out,here=here,packages=[v["asset"] for v in rows.values()],
            native_script=builder.HERE/"native.py",extra_recipe={"rows":rows},layer="z"*132+"LiftDeck957_121_P")
        previous.mast.previous.playable(dest,output=out,baseline=prior_out,prefix="K01-LiftDeck957-")
        previous.out=out
        previous.before=prior_out/"shipping"/base.name
        for height in (1080,720):
            previous.capture(dest,height)
