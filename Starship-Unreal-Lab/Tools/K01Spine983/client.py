"""Cook the two cumulative packages and use existing Shipping cameras on the same save copy."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01AnnularCore982 import client as previous
from K01HullSkin948.client import stage
from K01Rail970.review import playable
art,game=previous.art,previous.game
ev=previous.ev
out=ev/here.name
base=Path(game.read(previous.out/"selected-assets.json")["directory"])
reference=previous.out/"shipping"/base.name/"1080"
def bake():
    rows={}
    for src in ("hatches","rail"):
        row=game.read(out/"model"/(src+".json"))
        row["fbx"]=str(out/"model"/row["fbx"])
        rows[row["part"]]=row
    allowed={"part_02484":"/Game/K01Cowl834/Meshes/part_02484",
             "batch_013_part_02507":"/Game/Wayfarer/Meshes/batch_013_part_02507"}
    assert {k:v["asset"] for k,v in rows.items()}==allowed
    template=(ev/"K01LiftDeck958/native_import.py").read_text("utf8")
    guard='assert path=="/Game/Wayfarer/Meshes/"+name'
    assert template.count(guard)==1
    native=out/"native_import.py"
    native.write_bytes(template.replace(guard,"assert path=="+repr(allowed)+"[name]").encode())
    donors=mounted_parents(base)
    latest=next(p for p in donors if (p/"native/Content/K01Cowl834/Meshes/part_02484.uasset").is_file())
    assert rows["part_02484"]["baseSha256"]==game.read(latest/"recipe.json")["sha256"]
    deps=sorted({p for row in rows.values() for p in row["slotAssets"].values()})
    return stage(prior=base,out=out,here=here,layer="z"*156+"Spine983_145_P",ancestors=donors,
        packages=list(allowed.values()),dependencies=deps,extra_recipe={"rows":rows},native_script=native)

def mounted_parents(mount):
    mounted=game.read(mount/"mounted/files.json")
    parents=[]
    for listing in ev.glob("K01*/assets/*/bundle/files.json"):
        for name,sha in game.read(listing).items():
            if name.endswith(".ucas") and mounted.get(name)==sha:
                parents.append((len(name)-len(name.lstrip("z")),listing.parents[1]))
                break
    return [p for _,p in sorted(parents,reverse=True)]

def rooftop(mount,height=1080,*,output=out,before_dir=reference,hull_info=None):
    dest=output/"shipping"/mount.name/str(height)
    obs=previous.previous.wide.previous.out/"observer"
    before=next(s for s in game.read(before_dir/"captures.json")["samples"] if s["file"]=="roof-service.png")
    assert game.digest(before_dir/before["file"])
    def verify(metric):
        assert metric["normalEntry"] and metric["normalSessionUnchanged"] and metric["passed"]
        s,=metric["samples"]
        assert all(s[k]==before[k] for k in ("file","rotation","fov","exposure","camera"))
        assert (s["vpWidth"],s["vpHeight"])==(height*16//9,height)
        mesh=s["meshParts"]["part_02484"]; info=hull_info if hull_info is not None else game.read(output/"model/hatches.json")
        assert mesh["triangles"]==info["triangles"] and mesh["materials"]==before["meshParts"]["part_02484"]["materials"]
    os.environ["WF_K01_SHOULDER836_CLOSE_ONLY"]="1"
    if not (dest/"phase-110.json").is_file():
        game.capture("Distribution725",binary=obs/game.read(obs/"build.json")["binary"],bundle_dir=mount/"mounted",
            height=height,folder=dest,seed=art.SEED,base_version=821,fixed_step=True,expected_images=[before["file"]],
            distribution_check=verify,shipping_symbols=previous.previous.wide.previous.symbols)
    phase=game.read(dest/"phase-110.json");verify(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    assert game.digest(dest/"crew-seed.json")==game.digest(art.SEED)

def landing(mount):
    folder=out/"landing"/mount.name
    if (folder/"capture_summary.json").is_file():return
    # Recorded fixed standing point of the roof ladder plus the character's stock eye offset.
    config=out/"landing-view.json"
    game.write(config,dict(eye=[260,-295,494.9],aim=[149,20,331],fov=76,height=1080,
                           poses=[dict(extension=1.,file="ground.png")]))
    subprocess.run([sys.executable,"-X","utf8",str(ev/"K01LiftDeck960/capture.py"),"capture",
                    "--obs",str(ev/"K01LiftDeck965/observer"),"--mount",str(mount/"mounted"),
                    "--config",str(config),"--out",str(folder)],check=True)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K01 roof spine covers and paired ivory pressed panels"):
        for mode in sys.argv[1:]:
            if mode=="stage":bake();continue
            if mode=="landing-before":landing(base);continue
            dest=Path(game.read(out/"selected-assets.json")["directory"])
            if mode=="roof":rooftop(dest)
            elif mode=="roof720":rooftop(dest,720)
            elif mode=="landing":landing(dest)
            elif mode=="playable":playable(out=out,sel=dest,previous_out=previous.out,prefix="K01-Spine983-")
            else:raise ValueError(mode)
