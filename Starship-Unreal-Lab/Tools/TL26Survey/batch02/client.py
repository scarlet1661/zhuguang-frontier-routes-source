"""Fixed-camera ordinary Shipping A/B for TL-26. Assets, pilot and save are isolated."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid
from PIL import Image, ImageStat
from scope import LAB, OUT, P0, read, write, sha
sys.path.insert(0,str(LAB/"Tools/TL26Survey"))
import importlib.util

# The release tooling has its own module named shipping. The P0 observer was a script.
observer_spec=importlib.util.spec_from_file_location('tl26_p0_observer',Path(__file__).resolve().parents[1]/'shipping.py')
base=importlib.util.module_from_spec(observer_spec)
observer_spec.loader.exec_module(base)
views_spec=importlib.util.spec_from_file_location('tl26_batch_views',Path(__file__).with_name('views.py'))
batch_views=importlib.util.module_from_spec(views_spec)
views_spec.loader.exec_module(batch_views)
make=batch_views.make
game=base.game

def observer(align_ground=False):
    assetcpp=base.CPP; audit=base.AUDIT
    stock=read(base.BASE/"static.json")["sourceHashes"]
    fallback=read(LAB/"Automation/Evidence/InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    saved_robot=LAB/'Automation/Evidence/RobotDispatch754/source-752'
    pins={n:(LAB/fallback[n] if n in fallback else saved_robot/n) for n,h in stock.items() if sha(base.SOURCE/n)!=h}
    assert all(sha(v)==stock[k] for k,v in pins.items())
    # Start with the exact camera observer used for the approved P0 image exposures.
    baseline_sha=read(P0/"shipping/lighting-0.065/720/capture.json")["inputs"]["observer"]
    old=next(read(p) for p in P0.glob("observer-*/build.json") if read(p)["sha256"]==baseline_sha)
    for n in (assetcpp,audit):
        src=P0/"observer-source"/Path(n).name
        assert sha(src)==old["sourceHashes"][n],n
        pins[n]=src
    code=pins[assetcpp].read_text("utf-8")
    def edit(original,replacement):
        nonlocal code
        assert code.count(original)==1,original
        code=code.replace(original,replacement)
    if align_ground:
        # The Engine cube has a 50 cm half extent. At scale .3 its top is 15 cm above its centre.
        edit("FVector(0,0,Ground-16)","FVector(0,0,Ground-15)")
    edit("P.Camera->SetFieldOfView(76);",'P.Camera->SetFieldOfView(S->GetNumberField(TEXT("hfov")));')
    edit("Append(Images,Img);",'''Img->SetNumberField(TEXT("hfov"),P.Camera->FieldOfView);
        Img->SetArrayField(TEXT("measuredEye"),JsonVec(P.Camera->GetComponentLocation()-Origin));
        Img->SetArrayField(TEXT("forward"),JsonVec(P.Camera->GetForwardVector()));Append(Images,Img);''')
    edit('const FVector Lo=Vec(Q->GetArrayField(TEXT("oldMin")));','''bool ProbeOnly=false;
            if(Q->TryGetBoolField(TEXT("probeOnly"),ProbeOnly)&&ProbeOnly){
                const auto& Control=Q->GetArrayField(TEXT("control"));
                R->SetStringField(TEXT("candidateHit"),Before);
                R->SetStringField(TEXT("solidControlHit"),HitName(Vec(Control[0]->AsArray()),Vec(Control[1]->AsArray())));
                Append(Passage,R);continue;
            }
            const FVector Lo=Vec(Q->GetArrayField(TEXT("oldMin")));''')
    pinned=OUT/"observer-source"/Path(assetcpp).name
    pinned.parent.mkdir(parents=True,exist_ok=True)
    pinned.write_bytes(code.encode("utf8"));pins[assetcpp]=pinned
    selected=dict(stock,**{k:sha(p) for k,p in pins.items()})
    folder=OUT/("observer-"+sha(pinned)[:12])
    if not (folder/"build.json").is_file():
        base.observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"build-authorization.json",0)
        with base.reserve("build"):base.build(folder,752,isolated_sources=pins)
    receipt=read(folder/"build.json")
    assert receipt["hostRestored"] and receipt["sourceHashes"]==selected
    exe=folder/receipt["binary"];assert sha(exe)==receipt["sha256"]
    return exe

def capture(exe,state,height,*,bundle_dir=None,include_debug_symbols=True):
    import math
    stock=read(base.BASE/"static.json")
    assert stock["passed"] and stock["version"]==752 and not stock["testOnly"]
    bundle=bundle_dir if bundle_dir is not None else OUT/"mounted";sums=read(bundle/"files.json")
    plan=OUT/state/"inspection-plan.json";scene=read(plan)
    seed=LAB/"Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json"
    stamp=dict(binary=sha(exe),fixture=sha(seed),plan=sha(plan),mounted=sums)
    runtime_files=stock["hashes"]
    if not include_debug_symbols:
        runtime_files={name:h for name,h in runtime_files.items() if Path(name).suffix.lower()!=".pdb"}
        stamp["runtimeFiles"]=runtime_files
    folder=OUT/"shipping"/state/str(height);folder.mkdir(parents=True,exist_ok=True)
    if (folder/"capture.json").is_file():
        previous=read(folder/"capture.json")
        if previous["inputs"]==stamp and all(sha(folder/k)==v["sha256"] for k,v in previous["images"].items()):return
    base.observe_stop_request();game.guard.idle(game.host)
    tag=uuid.uuid4().hex;label="client-"+tag[:8]
    with tempfile.TemporaryDirectory(prefix="TL26-batch02-",dir=LAB/"Builds") as t:
        root=Path(t)
        for n,h in runtime_files.items():
            rel=Path(n);assert not rel.is_absolute() and not {"saved","playerdata","userdata",".."}&{j.lower() for j in rel.parts}
            f=Path(stock["root"])/rel;assert sha(f)==h
            dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True);os.link(exe if rel==game.exe else f,dest)
        for n,h in sums.items():
            assert Path(n).name==n and sha(bundle/n)==h
            os.link(bundle/n,root/"WayfarerCandidate/Content/Paks"/n)
        fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+tag)
        cfg=fixture/"UserData/Saved/Config/Windows";cfg.mkdir(parents=True)
        (cfg/"Engine.ini").write_text("[SystemSettings]\nt.MaxFPS=60\n",encoding="utf8")
        shutil.copyfile(seed,fixture/"crew-seed.json");shutil.copyfile(plan,fixture/"tl26-plan.json")
        args=[str(root/game.exe),"-WayfarerPackageAudit","-WayfarerAuditPhase=110","-WayfarerAuditId="+tag,"-WayfarerTL26Inspection",
              "-UserDir="+str(fixture/"UserData"),"-RenderOffScreen","-windowed","-ForceRes",f"-ResX={height*16//9}",f"-ResY={height}",
              "-UseFixedTimeStep","-FPS=60","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal","-notraceserver"]
        if state=="before" or height==1080:args.append("-WayfarerTL26PhotosOnly")
        try:game.run_tool(args,root,label,folder)
        finally:
            for f in fixture.iterdir():
                if f.suffix in (".json",".png") and f.name not in ("crew-seed.json","tl26-plan.json"):shutil.copy2(f,folder/f.name)
    phase=read(folder/"phase-110.json"); safe=read(folder/(label+"-safety.json"))
    assert phase["passed"] and phase["actualPackagedClient"] and phase["presentationMetrics"]["normalSessionUnchanged"],phase["checks"]
    assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput")) and safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    run=read(folder/"tl26-run.json")
    assert {m["id"]:m["triangles"] for m in run["meshes"]}=={m["id"]:m["triangles"] for m in scene["parts"]}
    images={}
    for expected,actual in zip(scene["shots"],run["images"],strict=True):
        name=actual["file"];assert name==expected["name"]+".png" and math.dist(expected["target"],actual["target"])<.003
        assert math.dist(actual["measuredEye"],expected["eye"])<.003 and abs(actual["hfov"]-expected["hfov"])<.0003
        delta=[b-a for a,b in zip(expected["eye"],expected["target"],strict=True)]
        assert math.dist(actual["forward"],[v/math.hypot(*delta) for v in delta])<.00001
        with Image.open(folder/name) as im:
            assert im.size==(height*16//9,height)
            stats=ImageStat.Stat(im.convert("L"))
            images[name]=dict(sha256=sha(folder/name),meanLuma=round(stats.mean[0],2),stdLuma=round(stats.stddev[0],2))
    write(folder/"capture.json",dict(inputs=stamp,images=images,safety=safe,ordinaryShipping=True,engineRun=sha(folder/"tl26-run.json")))
    print(state,height,len(images),"actual captures",flush=True)

if __name__=="__main__":
    action=sys.argv[1]
    if action=="build":print(observer(),flush=True)
    else:
        make()
        exe=observer()
        for state in (("after","before") if action=="all" else (action,)):
            assert state in ("before","after")
            for height in (720,1080):capture(exe,state,height)

