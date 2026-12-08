"""Stage the four approved Kestrel shell parts on the isolated B827 content."""
import os
from pathlib import Path
import shutil
import sys

if __name__=="__main__" and sys.argv[1]=="playable-fit":
    os.environ["WF_K01_SHELL828_STERN_FIT"]="1"
from shell828_assets import LAB, ROOT, OUT, GROUPS, NAMES, FIT
from outlet827_stage import game, exterior, pinned, snapshot, prepare_playable, use_host_shell, background_scope, chunk_table
from service_wall_b3_client import packet

EV = ROOT.parent
BASE = EV/"K01Breakfast826/normal/static.json"
RINGS = EV/"K01HullOutlet827/bundle"
CONTAINER = "z"*72+"K01FacetedShellSternFit_828_P" if FIT else "z"*71+"K01FacetedShell_828_P"
CONTENT_BASE = "MAIN826 + B827 + shell828" if FIT else "MAIN826 + B827"
COMMAND = Path(__file__).with_name("shell828_native.py")


def editor(phase):
    index=1
    while (OUT/f"{phase}-{index}.log").exists():
        index+=1
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(COMMAND),*game.guard.FLAGS]
    env=dict(os.environ,WF_EXTERIOR_LAB=str(LAB),WF_EXTERIOR_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(args,game.host,f"{phase}-{index}",OUT,env)
    return game.read(OUT/(phase+".json"))


def stock():
    files = exterior.dependencies(NAMES)
    existing = game.read(EV/"Exterior748/native-ready.json") | game.read(EV/"Surface577/production-stern-install.json")["files"]
    sources = {}
    for key,asset in NAMES.items():
        rel=exterior.relative(asset)
        if FIT:
            files[rel]=ROOT/"native"/rel
            existing[rel.as_posix()]=game.read(ROOT/"native-ready.json")[rel.as_posix()]
        sha=game.digest(files[rel])
        if rel.as_posix() in existing:
            assert sha==existing[rel.as_posix()]
        sources[key]=dict(asset=asset,sha256=sha)
    evidence = dict(base826=game.digest(BASE),outlets827=game.digest(RINGS/"files.json"),meshes=sources,
                    dependencies={r.as_posix():game.digest(p) for r,p in files.items()})
    if not (OUT/"stock.json").is_file():
        if FIT:
            for source,target in (("reopen.json","stock.json"),("reopen-sections.json","stock-sections.json")):
                proven=game.read(ROOT/source)
                game.write(OUT/target,{k:proven[k] for k in NAMES})
        else:
            exterior.observe_stop_request()
            game.guard.idle(game.host)
            exterior.OUT=OUT
            with exterior.stage(files):
                editor("stock")
        game.write(OUT/"stock-inputs.json",evidence)
    assert game.read(OUT/"stock-inputs.json")==evidence
    return files


def stage():
    files=stock()
    base=game.read(OUT/"stock.json")
    restored=game.read(OUT/"stock-sections.json")
    origins={r["id"]:r["origin"] for r in game.read(LAB/"SourceData/import-manifest.json")["parts"]}
    parts={}
    (OUT/"fbx").mkdir(exist_ok=True)
    for group,keys in GROUPS.items():
        folder=ROOT/group
        rows=game.read(folder/"geometry.json")["parts"]
        assert set(rows)==set(keys)
        for key,row in rows.items():
            path=NAMES[key]
            assert row["asset"]==path and all(abs(v-w)<.005 for v,w in zip(row["pivot"],origins[key],strict=True)),(key,row)
            assert set(row["slots"])=={r[0] for r in base[key]["materials"]}
            fbx=folder/"fbx"/(Path(path).name+".fbx")
            if not fbx.exists():
                fbx=folder/"fbx"/(key+".fbx")
            assert game.digest(fbx)==row["sha256"]
            shutil.copy2(fbx,OUT/"fbx"/(key+".fbx"))
            parts[key]=row
    game.write(OUT/"geometry.json",dict(parts=parts))
    pins=dict(geometry=game.digest(OUT/"geometry.json"),stock=game.digest(OUT/"stock-inputs.json"),
              importer=game.digest(COMMAND),baseImporter=game.digest(COMMAND.with_name("native.py")))
    saved=pinned(OUT,pins)
    manifest=OUT/"bundle/files.json"
    paths=list(NAMES.values())
    if not manifest.is_file():
        exterior.OUT=OUT
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with exterior.stage(files):
            if saved:
                for path in paths:
                    rel=exterior.relative(path)
                    shutil.copy2(OUT/"native"/rel,game.host/rel)
            else:
                first=editor("import")
                reopen=editor("reopen")
                assert first==reopen
                sections=game.read(OUT/"reopen-sections.json")
                fbx_sections=game.read(OUT/"fbx-sections.json")
                assert sections==game.read(OUT/"import-sections.json")
                for key,row in parts.items():
                    assert set(sections[key])==set(restored[key]),(key,sections[key],restored[key])
                    if "sectionTrianglesBySlot" in row:
                        assert dict(zip(fbx_sections[key],reopen[key]["lods"][0]["triangles"],strict=True))==row["sectionTrianglesBySlot"],key
                snapshot(paths,OUT,pins)
            game.write(OUT/"asset.json",dict(asset=paths[0],cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(paths[0][6:]),"K01FacetedShell828-"+game.digest(OUT/"native-ready.json")[:12],
                        assets_only=True,extra_assets=paths[1:],container_name=CONTAINER)
    contents=game.read(manifest)
    assert set(contents)=={CONTAINER+s for s in (".pak",".ucas",".utoc")}
    assert all(game.digest(manifest.parent/name)==sha for name,sha in contents.items())
    io=(manifest.parent/"io.txt").read_text("utf8").splitlines()
    packaged={line.split(' "../../../HostProject/Content/')[1].strip('"').rsplit(".",1)[0] for line in io}
    assert packaged=={p[6:] for p in paths}
    toc=(manifest.parent/(CONTAINER+".utoc")).read_bytes()
    chunks=chunk_table(toc)
    assert sum(c[-1]==1 for c in chunks)==len(paths) and all(c[-1] in (1,2,6) for c in chunks)
    game.write(OUT/"stage.json",dict(contentBase=CONTENT_BASE,retainedOutletManifest=game.digest(RINGS/"files.json"),
               native=game.read(OUT/"native-ready.json"),packages=sorted(packaged),bundle=contents,installed=False))
    return manifest


def playable():
    manifest=stage()
    preview(manifest,OUT,ROOT/"mounted" if FIT else RINGS,CONTENT_BASE)


def preview(manifest,output,baseline,description):
    both=packet(baseline,manifest.parent,output/"mounted")
    base=game.read(BASE)
    prepare_playable(Path(base["exe"]),output=output,build_name="K01-Faceted-Shell-"+game.digest(manifest)[:8],
                     release_manifest=BASE,overlay=both)
    data=game.read(output/"playable.json")
    launcher=Path(base["root"])/"逐光.exe"
    target=Path(data["workingDirectory"])/launcher.name
    if not target.exists():
        shutil.copy2(launcher,target)
    prior=game.read(EV/"K01HullOutlet827/playable.json")
    assert game.digest(target)==prior["launcherSha256"]==base["hashes"][launcher.name] and not prior["launcherUsesDesktopProfile"]
    save=target.parent/"WayfarerCandidate/PlayerData/campaign-unreal.json"
    assert save==Path(data["isolatedSave"]) and save.resolve(strict=True)==save and save.stat().st_nlink==1
    game.write(output/"playable.json",dict(data,launcher=str(target),launcherSha256=game.digest(target),
               launcherUsesDesktopProfile=False,launcherUserDir=str(save.parent/"Engine"),contentBase=description))
    print(target,flush=True)


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    OUT.mkdir(exist_ok=True,parents=True)
    with background_scope(OUT,task="K01 faceted shell isolated native and package"):
        {"stock":stock,"stage":stage,"playable":playable,"playable-fit":playable}[sys.argv[1]]()
