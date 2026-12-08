"""Use the accepted 979 mount and the original boarding-door Shipping camera."""
from pathlib import Path
import os
import sys
import shutil
import subprocess

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01NoseSkin979 import client as prior
from K01DoorLeaf974 import client as leaf

game,art=prior.game,prior.art
ev=prior.out.parent
out=ev/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])

def capture(dest):
    cfg=leaf.out/"entry-1080.json"
    shots=out/"shipping"/dest.name/"entry/1080"
    if not (shots/"capture_summary.json").is_file():
        subprocess.run([sys.executable,"-X","utf8",str(ev/"K01LiftDeck960/capture.py"),"capture",
                        "--obs",str(leaf.obs),"--mount",str(dest/"mounted"),"--config",str(cfg),"--out",str(shots)],check=True)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 boarding grip, fixed right jamb, original stair eye"):
        dest=prior.assemble(out=out,base=base,here=here,layer="z"*153+"BoardingGrip980_142_P")
        capture(dest)
        prior.playable(out=out,sel=dest,previous_out=prior.out,prefix="K01-BoardingGrip980-")
