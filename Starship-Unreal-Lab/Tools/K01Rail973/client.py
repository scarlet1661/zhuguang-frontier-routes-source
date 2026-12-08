"""Capture the rail-to-skin fairing over the mounted MAIN972 isolated baseline."""
import os
import shutil
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Rail970 import client as runner
from K01Rail972 import client as prior
game,art=runner.game,runner.art
out=prior.out.parent/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Graduated lower rub rail to hull. Isolated Shipping"):
        dest=runner.bake(out=out,base=base,here=here,layer="z"*146+"Rail973_135_P")
        for height in (1080,720):
            runner.capture(dest,height,out=out,plans=prior.out)

