"""Ship the lower return over the exact MAIN970 isolated mount and reuse its views."""
import os
import shutil
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Rail970 import client as prior

game,art,cap=prior.game,prior.art,prior.cap
out=prior.out.parent/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])
if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Recess the lower door-side rail edge on the isolated ship"):
        dest=prior.bake(out=out,base=base,here=here,layer="z"*144+"Rail971_133_P")
        for height in (1080,720):
            prior.capture(dest,height,out=out,plans=prior.out)

