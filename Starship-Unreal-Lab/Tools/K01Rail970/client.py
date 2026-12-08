"""Mount the revised rubbing strake above the existing MAIN969 isolated client."""
import os
import shutil
import subprocess
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Join969 import client as previous
from K01HullSkin948.client import stage

game, art, cap = previous.game, previous.art, previous.cap
out = previous.out.parent / here.name
base = Path(game.read(previous.out/"selected-assets.json")["directory"])

def bake(*, out=out, base=base, here=here, layer="z"*143+"Rail970_132_P"):
    rows = game.read(out/"model/manifest.json")["parts"]
    row = rows["part_02488"]
    assert len(rows)==1 and row["baseSha256"]==game.read(base/"recipe.json")["rows"]["part_02488"]["sha256"]
    row["fbx"] = str(out/"model"/row["fbx"])
    mounted = game.read(base/"mounted/files.json")
    chain = []
    for path in out.parent.glob("K01*/assets/*/bundle/files.json"):
        for name, digest in game.read(path).items():
            if name.endswith(".ucas") and mounted.get(name)==digest:
                chain.append((len(name)-len(name.lstrip("z")),path.parents[1]))
                break
    return stage(prior=base, out=out, here=here, layer=layer,
                 ancestors=tuple(p for _,p in sorted(chain,reverse=True)), packages=[row["asset"]],
                 extra_recipe={"rows":rows}, native_script=previous.prior.out/"native_import.py")

def capture(dest,height,*,out=out,plans=previous.out):
    shots = out/"shipping"/dest.name/str(height)
    if (shots/"capture_summary.json").is_file():
        return
    config = game.read(plans/f"plan-{height}.json")
    config["poses"] = config["poses"][:2]
    plan = out/f"plan-{height}.json"
    game.write(plan,config)
    subprocess.run([sys.executable,"-X","utf8",str(out.parent/"K01LiftDeck960/capture.py"),
                    "capture","--obs",str(cap.obs),"--mount",str(dest/"mounted"),
                    "--config",str(plan),"--out",str(shots)],check=True)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Door-side rub rail end. Isolated client"):
        dest = bake()
        for height in (1080,720):
            capture(dest,height)

