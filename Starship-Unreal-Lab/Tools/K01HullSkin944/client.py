"""Keep MAIN943 mounted, replacing its side seam in the isolated Shipping client."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid
from contextlib import ExitStack

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin943 import client as base
from K01HullSkin944 import seam

game, art, exterior = base.game, base.art, base.exterior
out = base.out.parent/here.name
prior = Path(game.read(base.out/"selected-assets.json")["directory"])
native = prior/"native/Content/K01HullSkin941"
material_src = base.prior/"native/Content/K01HullSkin941"
reference = base.out/"shipping"/prior.name
layer = "z"*117+"K01HullSkin944_107_P"
aft = out.parent/"K01AftPorts924"
cheek_source = Path(game.read(aft/"selected-assets.json")["directory"])
cheek_recipe = game.read(cheek_source/"recipe.json")


def stage():
    out.mkdir(parents=True,exist_ok=True)
    with exterior.reserve("texture"):
        seam.paint(prior,out)
    mask_file = out/(seam.MASK+".png")
    inputs = {p.name:game.digest(p) for folder in (material_src,native) for p in folder.glob("*.uasset")}
    rows = cheek_recipe["rows"]
    recipe = dict(**seam.shader(),png=game.digest(mask_file),base=game.digest(prior/"mounted/files.json"),cheeks=rows,
                  native=inputs,importer=game.digest(here/"native.py"))
    key = hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest = out/"assets"/key
    dest.mkdir(parents=True,exist_ok=True)
    game.write(dest/"recipe.json",recipe)
    shutil.copy2(mask_file,dest/mask_file.name)
    root = base.old.root
    assets = [root+"M_K01_ShoulderSkin",root+seam.MASK,
              *(root+p.stem for p in sorted(material_src.glob("MI*.uasset"))),
              *(r["asset"] for r in rows.values()),*(root+"MI_"+p+"_Seam" for p in rows)]
    if not (dest/"bundle/files.json").is_file():
        deps = game.read(base.old.previous.e/"K01Cowl834/assets/1b938bf40934/recipe.json")["dependencies"]
        files = {Path(rel):art.LAB/rel for rel in deps}
        assert all(game.digest(p)==deps[k.as_posix()] for k,p in files.items())
        files.update(exterior.dependencies({base.old.previous.parent:base.old.previous.parent}))
        donors = {}
        donor_roots = {"K01ShellMatch830":"K01ShellMatch830/assets/539f2259009c",
                       "K01Cowl833":"K01Cowl833/assets/3b53afa9fb52"}
        for asset,digest in cheek_recipe["donors"].items():
            owner,rel = asset[6:].split("/",1)
            src = (out.parent/donor_roots[owner]/"native"/rel).with_suffix(".uasset")
            assert game.digest(src)==digest
            donors[asset] = src
        for part,r in rows.items():
            donors[r["asset"]] = cheek_source/"native/K01Cowl834"/(part+".uasset")
            for asset in r["slotAssets"].values():
                if asset not in donors:
                    files.update(exterior.dependencies({asset:asset}))
        exterior.OUT = dest
        with exterior.reserve("cook"), exterior.stage(files), ExitStack() as cleanup:
            game.guard.idle(game.host)
            for asset,src in donors.items():
                target = game.host/exterior.relative(asset)
                assert not target.exists(),target
                missing = [d for d in target.parents if not d.exists()]
                for d in reversed(missing):
                    d.mkdir()
                    cleanup.callback(d.rmdir)
                shutil.copy2(src,target)
                cleanup.callback(target.unlink,missing_ok=True)
            private = game.host/"Content/K01HullSkin941"
            assert not private.exists(),private
            shutil.copytree(material_src,private)
            try:
                for p in native.glob("*.uasset"):
                    shutil.copy2(p,private/p.name)
                for phase in ("create","reopen"):
                    env = dict(os.environ,WF_SEAM_DEST=str(dest),WF_SEAM_HOST=str(game.host),
                               WF_SEAM_PHASE=phase,WAYFARER_COMMANDLET="1")
                    cmd = [str(game.engine/"UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                           "-script="+str(here/"native.py"),*game.guard.FLAGS]
                    game.run_tool(cmd,game.host,phase,dest,env)
                    assert (dest/(phase+".json")).is_file()
                assert game.read(dest/"create.json")==game.read(dest/"reopen.json")
                game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(assets[0][6:]),"K01HullSkin944_"+key,assets_only=True,
                            extra_assets=assets[1:],container_name=layer)
                for r in rows.values():
                    rel = exterior.relative(r["asset"])
                    saved = dest/"native"/rel
                    saved.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/rel,saved)
            finally:
                dst = dest/("native/Content/K01HullSkin941" if (dest/"bundle/files.json").is_file()
                            else "partial-"+uuid.uuid4().hex[:8])
                dst.parent.mkdir(exist_ok=True,parents=True)
                private.rename(dst)
    entries = {s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
               for s in (dest/"bundle/io.txt").read_text().splitlines()}
    assert entries=={path[6:] for path in assets}
    art.packet(prior/"mounted",dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(prior),overlay=layer))
    return dest


if __name__=="__main__":
    if sys.argv[1:]==["playable"]:
        dest = Path(game.read(out/"selected-assets.json")["directory"])
        base.playable(dest,output=out,baseline=base.out,prefix="K01-HullSkin944-")
        sys.exit(0)
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="MAIN944 louvre seam and separate inspection lid"):
        dest = stage()
        override = {}
        for part in cheek_recipe["rows"]:
            mi = "MI_"+part+"_Seam"
            override[part] = {"K01_SageFrame":base.old.root+mi+"."+mi}
        base.old.capture(dest,1080,output=out,reference=reference,material_overrides=override)
