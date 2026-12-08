"""Show the upper mounting return in the same Shipping session as MAIN950."""
import os
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01HullSkin950 import client as last
from K01HullSkin951.model import make

out = last.out.parent / here.name

if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    last.art.use_host_shell()
    with last.art.background_scope(out, task="K-01 numbered side panel upper return"):
        changed = make()
        baseline = last.donor("K01HullSkin950")
        part = "part_02484"
        expected = last.game.read(last.donor("K01HullSkin941")/"reopen.json")[part]
        expected["triangles"] = changed["triangles"]
        donors = tuple(last.donor(f"K01HullSkin{n}") for n in (949,948,947,946,941))
        dest = last.previous.previous.stage(prior=baseline, out=out, here=here,
            ancestors=donors, packages=[expected["asset"]], layer="z"*125+"K01HullSkin951_114_P",
            native_script=last.here/"native.py", fresh_mesh=expected["asset"],
            extra_recipe=dict(fbx=changed["fbx"], sha256=changed["sha256"], expected=expected,
                              importMode="fresh-isolated"))
        base = last.previous.previous.previous.last.last.prev.base
        base.old.capture(dest, 1080, output=out, reference=last.out/"shipping"/baseline.name,
                         triangle_overrides={part:changed["triangles"]})
        base.playable(dest, output=out, baseline=last.out, prefix="K01-HullSkin951-")
