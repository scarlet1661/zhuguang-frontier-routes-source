"""Install only the revised sheet and its private finish in the isolated client."""
import os
from pathlib import Path
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin950 import client as last
from K01HullSkin952.model import make

out=last.out.parent/here.name
if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    last.art.use_host_shell()
    with last.art.background_scope(out,task="Flatten the fixed starboard number panel on K-01"):
        changed=make()
        baseline=last.donor("K01HullSkin950")
        part="part_02484"
        expected=last.game.read(last.donor("K01HullSkin941")/"reopen.json")[part]
        assert changed["triangles"]==expected["triangles"]
        stage=last.previous.previous
        dest=stage.stage(prior=baseline,out=out,here=here,
            ancestors=tuple(last.donor(f"K01HullSkin{i}") for i in (949,948,947,946,941)),
            packages=[expected["asset"],*stage.packages],layer="z"*126+"K01HullSkin952_115_P",
            fresh_mesh=expected["asset"],extra_recipe=dict(fbx=changed["fbx"],sha256=changed["sha256"],
            expected=expected,meshImport=last.game.digest(last.here/"native.py")))
        base=last.previous.previous.previous.last.last.prev.base
        base.old.capture(dest,1080,output=out,reference=last.out/"shipping"/baseline.name)
        base.playable(dest,output=out,baseline=last.out,prefix="K01-HullSkin952-")
