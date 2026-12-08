"""Apply the lid-only material revision to the selected MAIN944 Shipping mount."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin944 import client as prev, seam

art,game,exterior = prev.art,prev.game,prev.exterior
out = prev.out.parent/here.name
prior = Path(game.read(prev.out/"selected-assets.json")["directory"])
layer = "z"*119+"K01HullSkin945_108_P"


def lid_recipe(prior,out):
    filename = seam.MASK+".png"
    with exterior.reserve("texture"):
        seam.paint(prior,out,stamps=seam.vent_seam)
        old = np.asarray(Image.open(prior/filename))
        new = np.asarray(Image.open(out/filename))
        y,x = np.nonzero(np.any(new!=old,axis=2))
        side_x = -1260+(x+.5)*1130/2048
        side_z = -60+(y+.5)*440/1024
        assert len(x)>0 and side_x.min()>=seam.lid_start and side_x.max()<=seam.lid_end
        assert side_z.min()>200 and side_z.max()<214
    baseline = game.read(prior/"recipe.json")
    before = {k:baseline[k] for k in ("reach","height")}
    assert before==seam.shader()
    return dict(before=before,after=seam.shader(False),editedTexels=len(x))


def stage(*,out=out,prior=prior,author=here,layer=layer,prepare=lid_recipe):
    out.mkdir(exist_ok=True,parents=True)
    filename = seam.MASK+".png"
    source = prior/"native/Content/K01HullSkin941"
    recipe = prepare(prior,out)
    recipe.update(png=game.digest(out/filename),base=game.digest(prior/"mounted/files.json"),
                  importer=game.digest(author/"native.py"))
    key = hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest = out/"assets"/key
    dest.mkdir(parents=True,exist_ok=True)
    game.write(dest/"recipe.json",recipe)
    shutil.copy2(out/filename,dest/filename)
    root = prev.base.old.root
    assets = [root+"M_K01_ShoulderSkin",root+seam.MASK,*(root+p.stem for p in sorted(source.glob("MI*.uasset")))]
    if not (dest/"bundle/files.json").is_file():
        deps = game.read(out.parent/"K01Cowl834/assets/1b938bf40934/recipe.json")["dependencies"]
        files = {Path(k):art.LAB/k for k in deps}
        assert all(game.digest(p)==deps[k.as_posix()] for k,p in files.items())
        files.update(exterior.dependencies({prev.base.old.previous.parent:prev.base.old.previous.parent}))
        exterior.OUT = dest
        with exterior.reserve("cook"), exterior.stage(files):
            game.guard.idle(game.host)
            private = game.host/"Content/K01HullSkin941"
            assert not private.exists(),private
            shutil.copytree(source,private)
            try:
                for phase in ("create","reopen"):
                    env = dict(os.environ,WF_SEAM_DEST=str(dest),WF_SEAM_HOST=str(game.host),
                               WF_SEAM_PHASE=phase,WAYFARER_COMMANDLET="1")
                    cmd = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                           "-script="+str(author/"native.py"),*game.guard.FLAGS]
                    game.run_tool(cmd,game.host,phase,dest,env)
                assert game.read(dest/"create.json")==game.read(dest/"reopen.json")
                game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(assets[0][6:]),out.name+"_"+key,assets_only=True,
                            extra_assets=assets[1:],container_name=layer)
            finally:
                dst = dest/("native/Content/K01HullSkin941" if (dest/"bundle/files.json").is_file()
                            else "partial-"+uuid.uuid4().hex[:8])
                dst.parent.mkdir(exist_ok=True,parents=True)
                private.rename(dst)
    entries = {s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
               for s in (dest/"bundle/io.txt").read_text().splitlines()}
    assert entries=={a[6:] for a in assets}
    art.packet(prior/"mounted",dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(prior),overlay=layer))
    return dest


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="MAIN945 inspection cover upper edge"):
        dest = stage()
        prev.base.old.capture(dest,1080,output=out,reference=prev.out/"shipping"/prior.name)
        prev.base.playable(dest,output=out,baseline=prev.out,prefix="K01-HullSkin945-")
