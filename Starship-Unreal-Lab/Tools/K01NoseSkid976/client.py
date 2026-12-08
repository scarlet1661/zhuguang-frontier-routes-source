"""Build the single-mesh isolated overlay and compare the established boarding camera."""
import os
from pathlib import Path
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle975 import client as previous
from K01HullSkin948.client import stage

art,game,ev,wide=previous.art,previous.game,previous.ev,previous.wide
out=ev/here.name
base=Path(game.read(previous.out/"selected-assets.json")["directory"])
name="SM_K01_ForwardShell829"


def assemble():
    rows=game.read(out/"model/manifest.json")["parts"]
    row=rows[name]
    row["fbx"]=str(out/"model"/row["fbx"])
    mounted=game.read(base/"mounted/files.json")
    ancestors=[]
    for f in ev.glob("K01*/assets/*/bundle/files.json"):
        rank=next((len(k)-len(k.lstrip("z")) for k,v in game.read(f).items()
                   if k.endswith(".ucas") and mounted.get(k)==v),None)
        if rank is not None:
            ancestors.append((rank,f.parents[1]))
    roots=[p for _,p in sorted(ancestors,reverse=True)]
    native=out/"native_import.py"
    source=(ev/"K01LiftDeck958/native_import.py").read_text("utf8")
    guard='assert path=="/Game/Wayfarer/Meshes/"+name'
    assert source.count(guard)==1
    native.write_text(source.replace(guard,'assert name=="SM_K01_ForwardShell829" and path=="/Game/K01Windshield831/Meshes/"+name'),encoding="utf8")
    # The early windshield layer archived materials under its virtual root.
    donor=out/"legacy-materials"
    materials=donor/"native/Content/K01Windshield831/Materials"
    materials.mkdir(parents=True,exist_ok=True)
    historic=ev/"K01Windshield831/assets/2e27fa1a4817/native/Materials"
    for slot in ("K01_PressFrame","K01_WindowSeal"):
        filename="MI_"+slot+".uasset"
        shutil.copy2(historic/filename,materials/filename)
    return stage(prior=base,out=out,here=here,layer="z"*149+"NoseSkid976_138_P",
                 packages=[row["asset"]],ancestors=(*roots,donor),extra_recipe={"rows":rows},
                 native_script=native)


def capture(dest,height):
    folder=out/"shipping"/dest.name/str(height)
    if (folder/"captures.json").is_file():
        return
    reference=game.read(previous.out/"stern"/base.name/str(height)/"captures.json")
    row=game.read(out/"model/manifest.json")["parts"][name]
    def verify(report):
        assert report["passed"] and report["normalEntry"] and report["normalSessionUnchanged"]
        for s,r in zip(report["samples"],reference["samples"],strict=True):
            for key in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"):
                assert s[key]==r[key],key
            assert s["meshParts"]==dict(r["meshParts"],forward=dict(r["meshParts"]["forward"],triangles=row["triangles"]))
    os.environ[art.BASE_ONLY]="0"
    observer=wide.previous.out/"observer"
    game.capture("Distribution725",binary=observer/game.read(observer/"build.json")["binary"],folder=folder,
                 bundle_dir=dest/"mounted",height=height,seed=art.SEED,base_version=821,fixed_step=True,
                 expected_images=art.WIDE+([art.ROOF] if height==1080 else []),distribution_check=verify,
                 shipping_symbols=wide.previous.symbols)


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 integral graphite nose skid"):
        dest=assemble()
        for h in (1080,720):
            capture(dest,h)
        from K01Rail970.review import playable
        playable(out=out,sel=dest,previous_out=previous.out,prefix="K01-NoseSkid976-")
