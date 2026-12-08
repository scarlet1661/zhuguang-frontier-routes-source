"""Assemble the corrected cooked stern and original cooked shoulders and roof into one provider."""
import os
from pathlib import Path
import shutil

from shell828_stage import ROOT, LAB, NAMES, RINGS, game, exterior, preview, chunk_table, background_scope, use_host_shell

FINAL=ROOT/"final"
NAME="z"*71+"K01FacetedShellFinal_828_P"


def entries(folder):
    files={}
    for row in (folder/"bundle/io.txt").read_text("utf8").splitlines():
        source,mount=row.strip('"').split('" "../../../HostProject/')
        assert mount not in files and Path(source).is_file()
        files[mount]=Path(source)
    return files


def merge():
    files=entries(ROOT)
    fit=entries(ROOT/"stern-fit")
    assert len(files)==12 and len(fit)==3 and fit.keys()<=files.keys()
    assert {k.rsplit(".",1)[0] for k in fit} == {"Content/"+NAMES["part_02484"][6:]}
    assert game.digest(files[next(k for k in fit if k.endswith(".uexp"))])!=game.digest(fit[next(k for k in fit if k.endswith(".uexp"))])
    original=next(iter(files.values()))
    cook_root=next(p for p in original.parents if p.name=="Windows")
    files.update(fit)
    inputs={p:game.digest(src) for p,src in files.items()}
    bundle=FINAL/"bundle"
    bundle.mkdir(parents=True,exist_ok=True)
    work=LAB/"Automation/Work/K01FacetedShell828Final"/"Windows"
    for rel,src in files.items():
        target=work/"HostProject"/rel
        target.parent.mkdir(exist_ok=True,parents=True)
        if not target.exists():
            os.link(src,target)
        assert game.digest(target)==inputs[rel]
    meta=work/"HostProject/Metadata"
    meta.mkdir(exist_ok=True)
    for name in ("scriptobjects.bin","packagestore.manifest"):
        src=cook_root/"HostProject/Metadata"/name
        if not (meta/name).exists():
            os.link(src,meta/name)
        assert game.digest(meta/name)==game.digest(src)
    manifest=bundle/"files.json"
    if not manifest.is_file():
        io=bundle/"io.txt"
        pak=bundle/"pak.txt"
        for listing,project in ((io,"HostProject"),(pak,"WayfarerCandidate")):
            listing.write_text("\n".join(f'"{work/"HostProject"/rel}" "../../../{project}/{rel}"' for rel in files)+"\n","utf8")
        commands=bundle/"commands.txt"
        commands.write_text(f'-Output="{bundle/(NAME+".utoc")}" -ContainerName={NAME} -ResponseFile="{io}"\n',"utf8")
        opts=["-unattended","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0"]
        tool=str(game.engine/"UnrealPak.exe")
        exterior.observe_stop_request()
        with exterior.reserve("cook"):
            game.run_tool([tool,game.project,"-CreateGlobalContainer="+str(bundle/"global.utoc"),"-CookedDirectory="+str(work),
                          "-Commands="+str(commands),"-ScriptObjects="+str(meta/"scriptobjects.bin"),
                          "-PackageStoreManifest="+str(meta/"packagestore.manifest"),*opts],game.host,"iostore",bundle)
            game.run_tool([tool,str(bundle/(NAME+".pak")),"-Create="+str(pak),*opts],game.host,"pak",bundle)
        game.write(manifest,{NAME+e:game.digest(bundle/(NAME+e)) for e in (".pak",".utoc",".ucas")})
    combined=chunk_table((bundle/(NAME+".utoc")).read_bytes())
    original_toc=next((ROOT/"bundle").glob("*_P.utoc"))
    assert {v for v in combined if v[-1]!=6}=={v for v in chunk_table(original_toc.read_bytes()) if v[-1]!=6}
    game.write(FINAL/"stage.json",dict(contentBase="MAIN826 + B827",retainedOutletManifest=game.digest(RINGS/"files.json"),
               native=game.read(ROOT/"native-ready.json")|game.read(ROOT/"stern-fit/native-ready.json"),
               packages=list(NAMES.values()),replacementInput=sorted(fit),cookedPartHashes=inputs,bundle=game.read(manifest),
               singleShellProvider=True,installed=False))
    preview(manifest,FINAL,RINGS,"MAIN826 + B827, consolidated shell828")


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    with background_scope(FINAL,task="K01 single-provider four-mesh container"):
        merge()
