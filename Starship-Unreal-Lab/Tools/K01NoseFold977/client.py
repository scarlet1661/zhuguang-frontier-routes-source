"""Isolate the revised nose folds on the selected MAIN976 mount."""
import os
from pathlib import Path
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01NoseSkid976 import client as old
from K01HullSkin948.client import stage

game,art,ev=old.game,old.art,old.ev
out=ev/here.name
base=Path(game.read(old.out/"selected-assets.json")["directory"])

def assemble(*,out=out,base=base,here=here,layer="z"*150+"NoseFold977_139_P"):
    rows=game.read(out/"model/manifest.json")["parts"]
    row=rows[old.name]
    assert row["baseSha256"]==game.read(base/"recipe.json")["rows"][old.name]["sha256"]
    row["fbx"]=str(out/"model"/row["fbx"])
    # Use points unique to the new fold at each side for the native reopen check.
    if "importWitnessesLocalCm" in row:
        row["orientationWitnessesLocalCm"]=row["importWitnessesLocalCm"]
    else:
        row["orientationWitnessesLocalCm"]=[v["worldAfter"][1] for v in row["sectionAt953"]]+row["orientationWitnessesLocalCm"][:1]
    mounted=game.read(base/"mounted/files.json")
    chain=[]
    for f in ev.glob("K01*/assets/*/bundle/files.json"):
        for k,v in game.read(f).items():
            if k.endswith(".ucas") and mounted.get(k)==v:
                chain.append((len(k)-len(k.lstrip("z")),f.parents[1]))
                break
    roots=[p for _,p in sorted(chain,reverse=True)]
    return stage(prior=base,out=out,here=here,layer=layer,
                 packages=[row["asset"]],ancestors=(*roots,old.out/"legacy-materials"),
                 extra_recipe={"rows":rows},native_script=old.out/"native_import.py")

def capture(dest,height,*,out=out,base=base,reference_case=old.out):
    shots=out/"shipping"/dest.name/str(height)
    if (shots/"captures.json").exists():
        return
    reference=game.read(reference_case/"shipping"/base.name/str(height)/"captures.json")
    def check(report):
        assert report["passed"] and report["normalEntry"] and report["normalSessionUnchanged"]
        for a,b in zip(reference["samples"],report["samples"],strict=True):
            for k in ("file","camera","rotation","fov","exposure","meshParts","vpWidth","vpHeight"):
                assert a[k]==b[k],k
    os.environ[art.BASE_ONLY]="0"
    obs=old.wide.previous.out/"observer"
    game.capture("Distribution725",binary=obs/game.read(obs/"build.json")["binary"],folder=shots,
                 bundle_dir=dest/"mounted",height=height,seed=art.SEED,base_version=821,fixed_step=True,
                 expected_images=[s["file"] for s in reference["samples"]],
                 distribution_check=check,shipping_symbols=old.wide.previous.symbols)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Wider integral nose fold, original boarding camera"):
        dest=assemble()
        for h in (1080,720):
            capture(dest,h)
        from K01Rail970.review import playable
        playable(out=out,sel=dest,previous_out=old.out,prefix="K01-NoseFold977-")
