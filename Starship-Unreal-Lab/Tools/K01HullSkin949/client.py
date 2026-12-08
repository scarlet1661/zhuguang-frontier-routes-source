"""Finish the straight section feeding the MAIN948 bend."""
from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin948 import client as previous

game,art=previous.game,previous.art
prior=Path(game.read(previous.out/"selected-assets.json")["directory"])
out=previous.out.parent/here.name

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Fair the straight run into the rolled upper shoulder"):
        dest=previous.stage(prior=prior,out=out,here=here,ancestors=(previous.prior,),
                            layer="z"*123+"K01HullSkin949_112_P")
        base=previous.previous.last.last.prev.base
        base.old.capture(dest,1080,output=out,reference=previous.out/"shipping"/prior.name)
        base.playable(dest,output=out,baseline=previous.out,prefix="K01-HullSkin949-")
