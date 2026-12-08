"""Bake the near-nozzle hull locally and use the MAIN985 roof camera."""
import os
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01FlushRoof985 import client as baseline
from K01HullSkin948.client import stage
from K01Rail970.review import playable
from K01Spine983.client import mounted_parents, rooftop, out as spine

art, game = baseline.art, baseline.game
out = baseline.out.parent / here.name
base = Path(game.read(baseline.out / "selected-assets.json")["directory"])

def bake():
    row = game.read(out / "model/hatches.json")
    old = game.read(base / "recipe.json")["rows"][row["part"]]
    assert (row["baseSha256"], row["asset"]) == (old["sha256"], old["asset"])
    row["fbx"] = str(out / "model" / row["fbx"])
    return stage(prior=base, out=out, here=here, layer="z"*159+"RoofFair986_148_P",
                 ancestors=mounted_parents(base), packages=[row["asset"]],
                 dependencies=list(row["slotAssets"].values()),
                 extra_recipe={"rows":{row["part"]:row}}, native_script=spine/"native_import.py")

if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    art.use_host_shell()
    with art.background_scope(out, task="K01 fairing around the near fixed roof nozzle"):
        for mode in sys.argv[1:]:
            if mode == "stage":
                bake()
                continue
            dest = Path(game.read(out/"selected-assets.json")["directory"])
            if mode in ("720","1080"):
                rooftop(dest, int(mode), output=out, before_dir=baseline.out/"shipping"/base.name/mode)
            elif mode == "playable":
                playable(out=out, sel=dest, previous_out=baseline.out, prefix="K01-RoofFair986-")
            else:
                raise ValueError(mode)
