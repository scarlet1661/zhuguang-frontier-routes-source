"""Mount the single flush-roof mesh above MAIN984; photograph the same roof camera."""
import os
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01RoofFold984 import client as previous

game, art = previous.game, previous.art
out = previous.out.parent / here.name
base = Path(game.read(previous.out / "selected-assets.json")["directory"])

def bake():
    row = game.read(out / "model/hatches.json")
    old = game.read(base / "recipe.json")["rows"][row["part"]]
    assert (row["baseSha256"], row["asset"]) == (old["sha256"], old["asset"])
    row["fbx"] = str(out / "model" / row["fbx"])
    return previous.stage(prior=base, out=out, here=here, layer="z"*158+"FlushRoof985_147_P",
        ancestors=previous.prior.mounted_parents(base), packages=[row["asset"]],
        dependencies=list(row["slotAssets"].values()), extra_recipe={"rows":{row["part"]:row}},
        native_script=previous.prior.out/"native_import.py")

if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    art.use_host_shell()
    with art.background_scope(out, task="Flush K-01 roof doors on the original 984 roof camera"):
        for mode in sys.argv[1:]:
            if mode == "stage":
                bake()
                continue
            dest = Path(game.read(out/"selected-assets.json")["directory"])
            if mode in ("720","1080"):
                previous.prior.rooftop(dest, int(mode), output=out, before_dir=previous.out/"shipping"/base.name/mode)
            elif mode == "playable":
                previous.playable(out=out, sel=dest, previous_out=previous.out, prefix="K01-FlushRoof985-")
            else:
                raise ValueError(mode)
