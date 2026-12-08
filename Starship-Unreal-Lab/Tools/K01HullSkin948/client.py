"""Patch only the starboard number-panel shading in the MAIN947 isolated client."""
from contextlib import ExitStack
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01HullSkin947 import client as previous

game, art, exterior = previous.game, previous.art, previous.exterior
prior = Path(game.read(previous.out/"selected-assets.json")["directory"])
out = previous.out.parent/here.name
packages = ["/Game/K01HullSkin947/M_NumberedSide", "/Game/K01HullSkin947/MI_NumberedSide_Base0",
            "/Game/K01ShellMatch830/Materials/MI_K01_Starboard"]
layer = "z"*122+"K01HullSkin948_111_P"

def stage(*, prior=prior, out=out, here=here, layer=layer, ancestors=(), packages=packages,
          extra_recipe=None, native_script=None, fresh_mesh=None, dependencies=(), create_packages=()):
    native_script = native_script or here/"native.py"
    assert set(create_packages) <= set(packages)
    todo, files = [a for a in (*packages, *dependencies) if a not in create_packages], {}
    while todo:
        asset = todo.pop()
        if asset in files:
            continue
        rel = exterior.relative(asset)
        source = next((root/"native"/rel for root in (prior,*ancestors)
                       if (root/"native"/rel).is_file()),prior/"native"/rel)
        if not source.is_file():
            if asset.startswith("/Game/K01ShellMatch830/"):
                source = (previous.e/"K01ShellMatch830/assets/539f2259009c/native"/
                          asset.removeprefix("/Game/K01ShellMatch830/")).with_suffix(".uasset")
            elif asset.startswith("/Game/K01Cowl833/"):
                source = (previous.e/"K01Cowl833/assets/3b53afa9fb52/native"/
                          asset.removeprefix("/Game/K01Cowl833/")).with_suffix(".uasset")
            else:
                source = art.LAB/rel
        if source.with_suffix("").is_dir() or any((d/"native"/rel).with_suffix("").is_dir() for d in (prior,*ancestors)):
            continue
        assert source.is_file(), (asset, source)
        files[asset] = source
        todo.extend(ref.decode() for ref in set(re.findall(rb"/Game/[A-Za-z0-9_/-]+",source.read_bytes())))
    recipe = dict(packages=packages, baseline=game.digest(prior/"mounted/files.json"),
                  inputs={a:game.digest(p) for a,p in sorted(files.items())},
                  native=game.digest(native_script))
    if extra_recipe:
        recipe.update(extra_recipe)
    if create_packages:
        recipe["createPackages"] = list(create_packages)
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:12]
    dest = out/"assets"/key
    dest.mkdir(parents=True, exist_ok=True)
    game.write(dest/"recipe.json",recipe)
    if not (dest/"bundle/files.json").exists():
        exterior.OUT = dest
        stock = {exterior.relative(a):p for a,p in files.items() if p==art.LAB/exterior.relative(a)}
        with exterior.reserve("cook"), exterior.stage(stock), ExitStack() as stack:
            game.guard.idle(game.host)
            for asset in create_packages:
                path = game.host/exterior.relative(asset)
                assert not path.exists(), path
                for folder in reversed([d for d in path.parents if not d.exists()]):
                    folder.mkdir()
                    stack.callback(folder.rmdir)
                stack.callback(path.unlink, missing_ok=True)
            for asset, source in files.items():
                rel = exterior.relative(asset)
                if rel in stock:
                    continue
                path = game.host/rel
                assert not path.exists(),path
                for d in reversed([d for d in path.parents if not d.exists()]):
                    d.mkdir()
                    stack.callback(d.rmdir)
                if asset != fresh_mesh:
                    shutil.copy2(source,path)
                stack.callback(path.unlink, missing_ok=True)
            for phase in ("create","reopen"):
                env = dict(os.environ, WF_948_HOST=str(game.host), WF_948_PHASE=phase,
                           WF_948_OUT=str(dest), WAYFARER_COMMANDLET="1")
                game.run_tool([str(game.engine/"UnrealEditor-Cmd.exe"),game.project,
                               "-run=pythonscript","-script="+str(native_script),*game.guard.FLAGS],
                              game.host,phase,dest,env)
            assert game.read(dest/"create.json")==game.read(dest/"reopen.json")
            game.write(dest/"asset.json",dict(asset=packages[0],cookSinglePackageNoRefs=True))
            game.bundle(dest,Path(packages[0][6:]),here.name+"_"+key,assets_only=True,
                        extra_assets=packages[1:],container_name=layer)
            entries = {s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
                       for s in (dest/"bundle/io.txt").read_text().splitlines()}
            assert entries=={p[6:] for p in packages}
            for p in packages:
                rel = exterior.relative(p)
                archive = dest/"native"/rel
                archive.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,archive)
    art.packet(prior/"mounted",dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(prior),overlay=layer))
    return dest

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Numbered panel forward shoulder shading"):
        dest=stage()
        previous.last.last.prev.base.old.capture(dest,1080,output=out,reference=previous.out/"shipping"/prior.name)
        previous.last.last.prev.base.playable(dest,output=out,baseline=previous.out,prefix="K01-HullSkin948-")
