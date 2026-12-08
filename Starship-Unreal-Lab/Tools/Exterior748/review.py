"""Run the three original gameplay cameras against the same ordinary executable and saves."""
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path
from prepare import LAB, OUT, game, observe_stop_request

BASE=LAB/"Automation/Evidence/InterfaceCopy747r2/normal"
PROGRAM=LAB/"Builds/Wayfarer-Review-748/Windows"
CAMERAS={
    "radiator":("SternSurface577","Surface577/terminal-r10/shipping/720/crew-seed.json",("stern-rear-after",)),
    "shoulder":("Canopy657","Access698/normal/shipping/720/haven/crew-seed.json",("haven-glass",)),
    "door":("Surface514","Surface514/terminal/shipping/720/crew-seed.json",("front-after","rear-after")),
}

def stage(root,variant,final=False):
    static=game.read(BASE/"static.json")
    assert static["passed"] and not static["testOnly"] and static["version"]==747
    src=Path(static["root"]).resolve()
    assert root.resolve().is_relative_to((LAB/"Builds").resolve()) and root.resolve()!=src
    for n,h in static["hashes"].items():
        rel=Path(n)
        assert not rel.is_absolute() and ".." not in rel.parts and not {"saved","playerdata","userdata"}&{p.lower() for p in rel.parts}
        target=root/rel
        assert game.digest(src/rel)==h,n
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():os.link(src/rel,target)
        else:assert game.digest(target)==h,n
    if variant:
        bundle=OUT/("face-fit/bundle" if final else "bundle")
        additions=game.read(bundle/"files.json")
        for name,h in additions.items():
            assert Path(name).name==name and game.digest(bundle/name)==h
            dest=root/"WayfarerCandidate/Content/Paks"/name
            if not dest.exists():shutil.copy2(bundle/name,dest)
            assert game.digest(dest)==h
    return static

def capture(root,static,variant,section,height,final=False):
    group="final" if final else ("after" if variant else "before")
    dest=OUT/"shipping"/group/str(height)/section
    dest.mkdir(parents=True,exist_ok=True)
    observer,seed,images=CAMERAS[section]
    seed=LAB/"Automation/Evidence"/seed
    if (dest/"captures.json").exists():
        r=game.read(dest/"captures.json")
        assert r["seedSHA256"]==game.digest(seed) and all(game.digest(dest/n)==h for n,h in r["images"].items())
        return
    observe_stop_request()
    tag=uuid.uuid4().hex
    fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+tag)
    userdir=fixture/"UserData"
    config=userdir/"Saved/Config/Windows"
    config.mkdir(parents=True)
    (config/"Engine.ini").write_bytes(b"[SystemSettings]\nt.MaxFPS=30\n")
    shutil.copyfile(seed,fixture/"crew-seed.json")
    args=[str(root/game.exe),"-WayfarerPackageAudit","-WayfarerAuditId="+tag,"-WayfarerAuditPhase=108",
          "-Wayfarer"+observer,"-UserDir="+str(userdir),"-RenderOffScreen","-windowed","-ForceRes",
          f"-ResX={height*16//9}",f"-ResY={height}","-UseFixedTimeStep","-FPS=60","-unattended",
          "-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal","-notraceserver"]
    if section=="shoulder":args.append("-WayfarerServiceLamp692")
    label="client"
    if (dest/(label+".log")).exists():label="client-"+tag[:6]
    try:
        game.run_tool(args,root,label,dest)
    finally:
        for p in fixture.iterdir():
            if p.is_file() and p.suffix in (".png",".json"):shutil.copy2(p,dest/p.name)
    phase=game.read(dest/"phase-108.json")
    assert phase["passed"] and phase["actualPackagedClient"] and all(c["pass"] for c in phase["checks"]),phase["checks"]
    assert not any(phase[k] for k in ("nativeWindow","personalSaveAccessed","osInput"))
    d=phase["presentationMetrics"]
    assert d["passed"] and d["normalEntry"]
    rows={s["file"]:s for s in d["samples"]}
    record={n+".png":game.digest(dest/(n+".png")) for n in images}
    cams={}
    for n in record:
        s=rows[n]
        cams[n]={k:s[k] for k in ("eye","camera","rotation","fov","exposure") if k in s}
        assert ("eye" in cams[n] or "camera" in cams[n]) and "rotation" in cams[n],list(s)
    proof=dict(ordinaryClient=True,testOnlyContent=variant and not final,clientSHA256=static["hashes"][game.exe.as_posix()],
               seedSHA256=game.digest(seed),cameras=cams,images=record,
               receiptSHA256=game.digest(dest/"phase-108.json"),safety=game.read(dest/(label+"-safety.json")))
    assert proof["safety"]["exitCode"]==proof["safety"]["windows"]==proof["safety"]["endpoints"]==0
    if variant:
        bundle=OUT/("face-fit/bundle" if final else "bundle")
        proof["loadedContentFiles"]=game.read(bundle/"files.json")
        baseline=game.read(OUT/"shipping/before"/str(height)/section/"captures.json")
        assert all(proof[k]==baseline[k] for k in ("clientSHA256","seedSHA256","cameras")),section
    game.write(dest/"captures.json",proof)
    print(group,section,height,list(record),flush=True)

def main(group,only):
    def run(root,variant,final=False):
        static=stage(root,variant,final)
        for height in (720,1080):
            for name in CAMERAS:
                if not only or name in only:capture(root,static,variant,name,height,final)
    if group=="before":
        with tempfile.TemporaryDirectory(prefix="Exterior748-base-",dir=LAB/"Builds") as t:run(Path(t),False)
    elif group=="after":run(PROGRAM,True)
    elif group=="final":run(LAB/"Builds/Wayfarer-Exterior748-Acceptance/Windows",True,True)
    else:raise ValueError(group)

if __name__=="__main__":main(sys.argv[1],sys.argv[2:])
