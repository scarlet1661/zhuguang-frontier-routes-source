"""Mount the isolated A1 shell over the D2 client and compare two fixed game cameras."""
import os
import shutil
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EV = LAB / "Automation/Evidence"
sys.path[:0] = [str(LAB/"Tools/Exterior748"), str(LAB/"Tools/K01Bedding")]
from outlet827_stage import game, exterior, use_host_shell, background_scope
from living_photo821 import observer_client
OUT = EV / "K01LowRidgeA1"
REVISION=os.environ.get("WF_K01_A1_REVISION","r1")
assert REVISION in ("r1","r2","r3","r3b","r3c","r3d")
SUFFIX="" if REVISION=="r1" else "-"+REVISION
CLIENT=OUT/("client"+SUFFIX)
D2 = EV / "K01ShoulderD2Client/da833598566f"
SHELL = EV / "K01FacetedShell828"
FIT = SHELL / "stern-fit"
PART = "part_02484"
ASSET = "/Game/Wayfarer/Inspection577/K01Stern/Meshes/" + PART
IMAGES = ["stern-whole.png", "haven-glass.png"]
SEED = EV / "Surface577/terminal-r10/shipping/720/crew-seed.json"


def observer():
    sys.path.insert(0, str(LAB/"Tools/K01ShoulderD2/client"))
    import stage as d2
    block = d2.source()
    # These are the exact emitted pixels used as the concept's starboard source.
    owner = LAB/"Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCanopy657Audit.inl"
    camera = "FVector(1266.192681,2310.751,515.187958)"
    target = "FVector(-87.6000028336739,42.01416347560257,123.39310599491)"
    rotation="FRotator(-8.435337,-120.825222,0)"
    original = owner.read_text("utf8")
    assert camera[7:-1] in original and rotation[9:-1] in original and "FieldOfView(76)" in original
    changes = {
        "Close?FVector(-2160,1270,1000):FullEye": "Close?"+camera+":FullEye",
        "Close?Ring:"+target: target,
        "const FRotator Rotation=(Aim-Eye).Rotation();":"const FRotator Rotation=Close?"+rotation+":(Aim-Eye).Rotation();",
        "Close?47.f:64.f": "Close?76.f:64.f",
        "stern-shoulder-roof.png": IMAGES[1],
    }
    for old,new in changes.items():
        assert block.count(old)==1,old
        block=block.replace(old,new)
    return observer_client(OUT/"observer-haven",block)


def shoot(state, height=1080):
    binary=observer()
    overlay=D2/"mounted"
    if state=="after":
        overlay=combined_overlay()
    dest=OUT/"photography"/(state if state=="before" else state+SUFFIX+"-verified")/str(height)
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        assert [row["file"] for row in m["samples"]]==IMAGES
        expected=game.read((FIT/"reopen.json") if state=="before" else (CLIENT/"reopen.json"))
        for row,fov in zip(m["samples"],(64,76),strict=True):
            assert row["fov"]==fov and row["external"]
            hull=row["meshParts"][PART]
            assert hull["mesh"]==ASSET+"."+PART and hull["collision"]==0
            assert hull["triangles"]==sum(expected[PART]["lods"][0]["triangles"]),hull
            for id in ("part_02478","part_02479"):
                assert row["meshParts"][id]["mesh"].startswith("/Game/K01ShoulderD2/")
    if not (dest/"captures.json").exists():
        game.capture("Distribution725",binary=binary,folder=dest,bundle_dir=overlay,seed=SEED,height=height,
                     base_version=821,fixed_step=True,expected_images=IMAGES,distribution_check=check)
    phase=game.read(dest/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safety=game.read(dest/"client-safety.json")
    assert safety["exitCode"]==safety["endpoints"]==safety["windows"]==0
    if state=="after":
        before=game.read(OUT/"photography/before"/str(height)/"captures.json")
        after=game.read(dest/"captures.json")
        previous={"r3":"r2","r3b":"r3","r3c":"r3b","r3d":"r3c"}.get(REVISION)
        if previous:
            prior=game.read(OUT/("photography/after-"+previous+"-verified")/str(height)/"captures.json")
            assert after["clientSha256"]==prior["clientSha256"]==before["clientSha256"]
            for old,new in zip(prior["samples"],after["samples"],strict=True):
                assert all(old[k]==new[k] for k in ("file","camera","rotation","fov","exposure"))
        for a,b in zip(before["samples"],after["samples"],strict=True):
            assert {k:v for k,v in a.items() if k!="meshParts"}=={k:v for k,v in b.items() if k!="meshParts"}
            assert a["meshParts"].keys()==b["meshParts"].keys()
            for key in a["meshParts"]:
                old,new=a["meshParts"][key],b["meshParts"][key]
                assert (all(v==new[k] for k,v in old.items() if k!="triangles") if key==PART else old==new)
    print(dest,flush=True)


def combined_overlay():
    """Keep the proven 828 container's identity and replace only the hull package within it."""
    from shell828_merge import entries, chunk_table
    old=SHELL/"final"
    output=CLIENT/"single-provider"
    output.mkdir(parents=True,exist_ok=True)
    files=entries(old)
    updated=entries(CLIENT)
    assert set(updated)<set(files) and len(updated)==3
    assert all(p.rsplit(".",1)[0]=="Content/"+ASSET[6:] for p in updated)
    assert len(files)==12
    original=old/"bundle"
    old_manifest=game.read(original/"files.json")
    name=next(k[:-5] for k in old_manifest if k.endswith(".utoc"))
    cert=output/"files.json"
    if not cert.is_file():
        sources=files|updated
        baseline=game.read(old/"stage.json")["cookedPartHashes"]
        assert all(game.digest(path)==baseline[rel] for rel,path in files.items())
        # The package store manifest contains all four original packages; their
        # names and the six original material references stay identical.
        saved=LAB/"Automation/Work/K01FacetedShell828Final/Windows"
        meta=saved/"HostProject/Metadata"
        cooked=LAB/"Automation/Work"/("K01A1Provider"+REVISION.upper())/"Windows"
        for rel,src in sources.items():
            dst=cooked/"HostProject"/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            if not dst.exists():
                os.link(src,dst)
            assert game.digest(src)==game.digest(dst)
        for filename in ("scriptobjects.bin","packagestore.manifest"):
            dst=cooked/"HostProject/Metadata"/filename
            dst.parent.mkdir(parents=True,exist_ok=True)
            if not dst.exists():
                os.link(meta/filename,dst)
            assert game.digest(dst)==game.digest(meta/filename)
        for label,project in (("io","HostProject"),("pak","WayfarerCandidate")):
            paths=[f'"{cooked/"HostProject"/rel}" "../../../{project}/{rel}"' for rel in sources]
            (output/(label+".txt")).write_text("\n".join(paths)+"\n","utf8")
        (output/"commands.txt").write_text(f'-Output="{output/(name+".utoc")}" -ContainerName={name} -ResponseFile="{output/"io.txt"}"\n',"utf8")
        flags=["-unattended","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0"]
        tool=str(game.engine/"UnrealPak.exe")
        with exterior.reserve("cook"):
            args=[tool,game.project,"-CreateGlobalContainer="+str(output/"global.utoc"),"-CookedDirectory="+str(cooked),
                  "-Commands="+str(output/"commands.txt"),"-ScriptObjects="+str(meta/"scriptobjects.bin"),
                  "-PackageStoreManifest="+str(meta/"packagestore.manifest"),*flags]
            game.run_tool(args,game.host,"single-io",output)
            game.run_tool([tool,str(output/(name+".pak")),"-Create="+str(output/"pak.txt"),*flags],game.host,"single-pak",output)
        old_toc=chunk_table((original/(name+".utoc")).read_bytes())
        new_toc=chunk_table((output/(name+".utoc")).read_bytes())
        assert {c for c in old_toc if c[-1]!=6}=={c for c in new_toc if c[-1]!=6}
        game.write(cert,{n:game.digest(output/n) for n in old_manifest})
    target=OUT/("single-mounted"+SUFFIX)
    target.mkdir(exist_ok=True)
    base=game.read(D2/"mounted/files.json")
    assert all(base[n]==h for n,h in old_manifest.items())
    manifest=base|game.read(cert)
    for n,h in manifest.items():
        source=(output if n in old_manifest else D2/"mounted")/n
        if not (target/n).exists():
            os.link(source,target/n)
        assert game.digest(target/n)==h
    game.write(target/"files.json",manifest)
    return target


def stage():
    model=OUT/("model"+SUFFIX)
    dest=CLIENT
    dest.mkdir(parents=True,exist_ok=True)
    partfile=model/"fbx"/(PART+".fbx")
    stamp=game.digest(partfile)
    pins=dest/"inputs.json"
    if pins.is_file():
        assert game.read(pins)["fbx"]==stamp,"Changed FBX needs its own isolated output directory"
    game.write(pins,dict(fbx=stamp,baseline=game.digest(FIT/"reopen.json")))
    geom=game.read(model/"geometry.json")
    metrics=geom.get("parts",geom).get(PART,geom)
    assert "triangles" in metrics and "boundsLocalCm" in metrics
    game.write(dest/"geometry.json",dict(parts={PART:metrics}))
    (dest/"fbx").mkdir(exist_ok=True)
    shutil.copy2(partfile,dest/"fbx"/(PART+".fbx"))
    shutil.copy2(FIT/"reopen.json",dest/"stock.json")
    shutil.copy2(FIT/"reopen-sections.json",dest/"stock-sections.json")
    files=exterior.dependencies({PART:ASSET})
    rel=exterior.relative(ASSET)
    files[rel]=FIT/"native"/rel
    assert game.digest(files[rel])==game.read(FIT/"native-ready.json")[rel.as_posix()]
    exterior.OUT=dest
    game.guard.idle(game.host)
    name="z"*73+"K01LowRidgeA1"+REVISION.upper()+"_P"
    with exterior.stage(files):
        if not (dest/"bundle/files.json").is_file():
            # Always reimport in a pristine copy of the authenticated 828 asset.
            for phase in ("import","reopen"):
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                      "-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
                env=dict(os.environ,WF_EXTERIOR_LAB=str(LAB),WF_EXTERIOR_PHASE=phase,WF_A1_CLIENT=str(dest),
                         WF_K01_SHELL828_STERN_FIT="1",WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,phase,dest,env)
                assert (dest/(phase+".json")).is_file()
            assert game.read(dest/"reopen.json")==game.read(dest/"import.json")
            assert game.read(dest/"reopen-sections.json")==game.read(dest/"import-sections.json")
            assert sorted(game.read(dest/"reopen-sections.json")[PART])==sorted(x[0] for x in game.read(FIT/"reopen.json")[PART]["materials"])
            game.write(dest/"asset.json",dict(asset=ASSET,cookSinglePackageNoRefs=True))
            game.bundle(dest,Path(ASSET[6:]),"K01A1Cook_"+stamp[:9],assets_only=True,container_name=name)
    print(dest/"bundle/files.json",flush=True)


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    OUT.mkdir(parents=True,exist_ok=True)
    with background_scope(OUT,task="A1 two-camera projection-locked comparison"):
        action=sys.argv[1]
        if action=="stage":
            stage()
        elif action=="stage-and-shoot":
            stage()
            shoot("after")
        elif action=="observer":
            print(observer(),flush=True)
        else:
            assert action in ("before","after")
            shoot(action)
