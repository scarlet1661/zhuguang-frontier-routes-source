"""Reopen and photograph the unified K-01 nose in the existing isolated Shipping client."""
import os
from pathlib import Path
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01NoseReturn978 import client as last
from K01NoseFold977.client import art,assemble,capture,game
from K01Rail970.review import playable

out=last.out.parent/here.name
base=Path(game.read(last.out/"selected-assets.json")["directory"])

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Integral nose skin / original boarding viewpoint"):
        candidate=assemble(out=out,base=base,here=here,layer="z"*152+"NoseSkin979_141_P")
        for height in (1080,720):
            capture(candidate,height,out=out,base=base,reference_case=last.out)
        playable(out=out,sel=candidate,previous_out=last.out,prefix="K01-NoseSkin979-")
