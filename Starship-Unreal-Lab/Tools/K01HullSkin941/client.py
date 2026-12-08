"""Build the material overlay against mounted MAIN940 assets and capture the two established views."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Boarding843 import client as old
from K01HullSkin941.atlas import make

art,game,exterior=old.art,old.game,old.exterior
e=old.evidence
out=e/here.name
prior=e/"K01VentDetail940"
base=Path(game.read(prior/"selected-assets.json")["directory"])/"mounted"
prior_client=game.read(prior/"playable.json")
symbols=Path(prior_client["executable"]).with_suffix(".pdb")
root="/Game/K01HullSkin941/"
parent="/Game/Wayfarer/Materials/M_Industrial"
layer="z"*111+"K01HullSkin941_104_P"


def stage():
    out.mkdir(exist_ok=True,parents=True)
    png=make(out)
    sources={"part_02484":e/"K01VentBay936/assets/dd9cae88af11",
             **{p:e/"K01RubRail887/assets/251a6bd8f66f" for p in ("part_02487","part_02488")}}
    donor_roots={"K01ShellMatch830":e/"K01ShellMatch830/assets/539f2259009c/native",
                 "K01Cowl833":e/"K01Cowl833/assets/3b53afa9fb52/native",
                 "K01Windshield831":e/"K01Windshield831/assets/2e27fa1a4817/native"}
    depot=game.read(e/"K01Cowl834/assets/1b938bf40934/recipe.json")["dependencies"]
    deps={Path(p):art.LAB/p for p in depot}
    assert all(game.digest(v)==depot[k.as_posix()] for k,v in deps.items())
    deps.update(exterior.dependencies({parent:parent}))
    donors={}
    meshes={}
    rows={}
    for part,source in sources.items():
        rec=game.read(source/"recipe.json")
        r=rec["rows"][part]
        owner=r["asset"].split("/")[2]
        meshes[r["asset"]]=source/"native"/owner/(part+".uasset")
        overrides={k:root+"MI_"+part+"_"+k for k in r["slots"] if k in ("K01_Ivory","K01_Sage","K01_PanelPaint","K01_SageFrame")}
        rows[part]=dict(asset=r["asset"],pivot=r["pivotCm"],slots=r["slots"],triangles=r["triangles"],
                        materials=r["slotAssets"],overrides=overrides,source=game.digest(meshes[r["asset"]]))
        for asset,h in rec["donors"].items():
            owner,rel=asset[6:].split("/",1)
            if owner in donor_roots:
                f=(donor_roots[owner]/rel).with_suffix(".uasset")
                assert game.digest(f)==h,f
                donors[asset]=f
        for a in r["slotAssets"].values():
            if a not in donors:
                deps.update(exterior.dependencies({a:a}))
    recipe=dict(meshes=rows,parent=parent,png=str(png),atlasSHA=game.digest(png),nativeSHA=game.digest(here/"native.py"),
                baseSHA=game.digest(base/"files.json"))
    key=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest=out/"assets"/key
    dest.mkdir(exist_ok=True,parents=True)
    pinned_atlas=dest/png.name
    if not pinned_atlas.exists():
        shutil.copy2(png,pinned_atlas)
    assert game.digest(pinned_atlas)==recipe["atlasSHA"]
    recipe["png"]=str(pinned_atlas)
    game.write(dest/"recipe.json",recipe)
    assets=list(meshes)+[root+"T_K01_ShoulderSkin_Masks",root+"M_K01_ShoulderSkin"]+[v for r in rows.values() for v in r["overrides"].values()]
    if not (dest/"bundle/files.json").exists():
        exterior.OUT=dest
        with exterior.reserve("cook"), ExitStack() as cleanup:
            game.guard.idle(game.host)
            cleanup.enter_context(exterior.stage(deps))
            private=game.host/"Content/K01HullSkin941"
            assert not private.exists(),private
            for asset,src in (donors|meshes).items():
                target=game.host/exterior.relative(asset)
                assert not target.exists(),target
                missing=[p for p in target.parents if not p.exists()]
                for d in reversed(missing):
                    d.mkdir()
                    cleanup.callback(d.rmdir)
                shutil.copy2(src,target)
                cleanup.callback(target.unlink,missing_ok=True)
            try:
                for phase in ("create","reopen"):
                    env=dict(os.environ, WF_SKIN941=str(dest),WF_SKIN941_HOST=str(game.host),WF_SKIN941_PHASE=phase,
                             WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                    cmd=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(here/"native.py"),*game.guard.FLAGS]
                    game.run_tool(cmd,game.host,phase,dest,env)
                    assert (dest/(phase+".json")).is_file(),phase
                assert game.read(dest/"reopen.json")==game.read(dest/"create.json")
                game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(assets[0][6:]),"K01HullSkin941_"+key,assets_only=True,extra_assets=assets[1:],container_name=layer)
                for asset in meshes:
                    f=game.host/exterior.relative(asset)
                    dest_mesh=dest/"native"/exterior.relative(asset)
                    dest_mesh.parent.mkdir(exist_ok=True,parents=True)
                    shutil.copy2(f,dest_mesh)
            finally:
                if private.exists():
                    target=dest/("native/Content/K01HullSkin941" if (dest/"bundle/files.json").exists() else "partial-"+str(os.getpid()))
                    target.parent.mkdir(exist_ok=True,parents=True)
                    private.rename(target)
    entries={s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0] for s in (dest/"bundle/io.txt").read_text().splitlines()}
    assert entries=={a[6:] for a in assets}
    art.packet(base,dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(base),overlay=layer))
    return dest


def shoot(label,mount,height=720):
    folder=out/"shipping-current"/label/str(height)
    observer=out/"observer"/game.read(out/"observer/build.json")["binary"]
    ref=(e/"K01RailFace892/shipping/after-a2deae347165" if label=="before" else out/"shipping-current/before")/str(height)/"captures.json"
    prev=game.read(ref)
    names=art.WIDE+([art.ROOF] if height==1080 else [])
    def verify(metric):
        assert metric["passed"] and metric["normalEntry"] and metric["normalSessionUnchanged"]
        assert [s["file"] for s in metric["samples"]]==names
        for s,p in zip(metric["samples"],prev["samples"]):
            assert all(s[k]==p[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight"))
            if label!="before":
                recipe=game.read(mount.parent/"recipe.json")["meshes"]
                for k,a in s["meshParts"].items():
                    b=p["meshParts"][k]
                    assert {f:v for f,v in a.items() if f!="materials"}=={f:v for f,v in b.items() if f!="materials"},k
                    expected=dict(b["materials"])
                    for slot,asset in recipe.get(k,{}).get("overrides",{}).items():
                        expected[slot]=asset+"."+asset.rsplit("/",1)[-1]
                    assert a["materials"]==expected,k
    os.environ[art.BASE_ONLY]="0"
    if not (folder/"captures.json").exists():
        game.capture("Distribution725",binary=observer,folder=folder,bundle_dir=mount,seed=art.SEED,base_version=821,
                     height=height,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=symbols)
        game.write(folder/"inputs.json",dict(mount=game.digest(mount/"files.json"),seed=game.digest(art.SEED)))
    assert game.read(folder/"inputs.json")["mount"]==game.digest(mount/"files.json")
    verify(game.read(folder/"phase-110.json")["presentationMetrics"])


def playable(dest):
    exe=Path(prior_client["executable"])
    art.prepare_playable(exe,output=out,build_name="K01-HullSkin941-"+dest.name,
                         release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",shipping_symbols=symbols)
    info=game.read(out/"playable.json")
    launch=Path(info["workingDirectory"])/"逐光.exe"
    if not launch.exists():
        shutil.copy2(prior_client["launcher"],launch)
    assert game.digest(launch)==game.digest(Path(prior_client["launcher"]))
    game.write(out/"playable.json",dict(info,launcher=str(launch),installedOnDesktop=False))


if __name__=="__main__":
    if sh:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",sh)
    art.use_host_shell()
    with art.background_scope(out,task="K01 hull paint at fixed boarding and stern cameras"):
        for op in sys.argv[1:]:
            if op=="observer":
                from K01HullSkin941.observer import build
                build()
            elif op in ("before","before1080"):
                shoot("before",base,1080 if op.endswith("1080") else 720)
            elif op=="stage":
                print(stage(),flush=True)
            else:
                dest=Path(game.read(out/"selected-assets.json")["directory"])
                if op in ("after","after1080"):
                    shoot("after-"+dest.name,dest/"mounted",1080 if op.endswith("1080") else 720)
                elif op=="playable":
                    playable(dest)
                else:
                    raise ValueError(op)
