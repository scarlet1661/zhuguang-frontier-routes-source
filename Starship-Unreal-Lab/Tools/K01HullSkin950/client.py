"""Reimport the local body fillet with the accepted MAIN949 material bindings."""
import sys
import os
import shutil
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin949 import client as previous
from K01HullSkin950.model import make

game,art=previous.game,previous.art
out=previous.out.parent/here.name
prior=Path(game.read(previous.out/"selected-assets.json")["directory"])
donor=lambda case: Path(game.read(previous.out.parent/case/"selected-assets.json")["directory"])

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Fair the K-01 boarding jamb into its side skin"):
        checked=make()
        donor941=donor("K01HullSkin941")
        expected=game.read(donor941/"reopen.json")["part_02484"]
        snapshots=tuple(donor(f"K01HullSkin{n}") for n in (948,947,946,941))
        dest=previous.previous.stage(prior=prior,out=out,here=here,ancestors=snapshots,
            layer="z"*124+"K01HullSkin950_113_P",packages=[expected["asset"]],
            extra_recipe=dict(fbx=checked["fbx"],sha256=checked["sha256"],expected=expected))
        base=previous.previous.previous.last.last.prev.base
        base.old.capture(dest,1080,output=out,reference=previous.out/"shipping"/prior.name)
        base.playable(dest,output=out,baseline=previous.out,prefix="K01-HullSkin950-")
