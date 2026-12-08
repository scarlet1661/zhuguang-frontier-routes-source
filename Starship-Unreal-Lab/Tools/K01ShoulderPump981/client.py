"""Overlay just the boarding-side shoulder on the accepted MAIN980 isolated mount."""
from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01BoardingGrip980 import client as grip
from K01HullSkin948.client import stage
from K01NoseSkid976.client import wide
from K01Rail970.review import playable

game,art=grip.game,grip.art
ev=grip.out.parent
out=ev/here.name
base=Path(game.read(grip.out/"selected-assets.json")["directory"])
key="part_02488"
baseline_shots=grip.prior.out/"shipping"/Path(game.read(grip.prior.out/"selected-assets.json")["directory"]).name

def assemble():
    row=game.read(out/"model/manifest.json")["parts"][key]
    row["fbx"]=str(out/"model"/row["fbx"])
    mounted=game.read(base/"mounted/files.json")
    chain=[]
    for listing in ev.glob("K01*/assets/*/bundle/files.json"):
        for name,sha in game.read(listing).items():
            if name.endswith(".ucas") and mounted.get(name)==sha:
                chain.append((len(name)-len(name.lstrip("z")),listing.parents[1]))
                break
    parents=[p for _,p in sorted(chain,reverse=True)]
    src=next(game.read(p/"recipe.json")["rows"][key] for p in parents 
             if key in game.read(p/"recipe.json").get("rows",{}))
    assert row["baseSha256"]==src["sha256"] and row["asset"]==src["asset"]
    return stage(prior=base,out=out,here=here,layer="z"*154+"Pump981_143_P",
                 ancestors=parents,packages=[row["asset"]],extra_recipe={"rows":{key:row}},
                 native_script=ev/"K01Belly968/native_import.py")

def capture(dest,height):
    folder=out/"shipping"/dest.name/str(height)
    if (folder/"captures.json").exists():
        return
    ref=game.read(baseline_shots/str(height)/"captures.json")
    row=game.read(out/"model/manifest.json")["parts"][key]
    helm=game.read(base/"recipe.json")["rows"]["SM_K01_ForwardShell829"]["triangles"]
    def verify(report):
        assert report["passed"] and report["normalEntry"] and report["normalSessionUnchanged"]
        for sample,original in zip(report["samples"],ref["samples"],strict=True):
            for field in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"):
                assert sample[field]==original[field],field
            expected=dict(original["meshParts"])
            expected[key]=dict(expected[key],triangles=row["triangles"])
            expected["forward"]=dict(expected["forward"],triangles=helm)
            assert sample["meshParts"]==expected
    os.environ[art.BASE_ONLY]="0"
    obs=wide.previous.out/"observer"
    game.capture("Distribution725",binary=obs/game.read(obs/"build.json")["binary"],folder=folder,
                 bundle_dir=dest/"mounted",height=height,seed=art.SEED,base_version=821,fixed_step=True,
                 expected_images=[s["file"] for s in ref["samples"]],distribution_check=verify,
                 shipping_symbols=wide.previous.symbols)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Mounted B pump and original K-01 boarding camera"):
        dest=assemble()
        for height in (1080,720):
            capture(dest,height)
        playable(out=out,sel=dest,previous_out=grip.out,prefix="K01-ShoulderPump981-")
