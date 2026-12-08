"""Build a posed ship and walk the production pilot in a private copy of the normal Shipping client."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid
from common import LAB,OUT,sha,read,write
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
from prepare import game,observe_stop_request,reserve
from beacon_distance671 import build

BASE=LAB/"Automation/Evidence/NoseCowl752/normal"
SOURCE=LAB/"Plugins/WayfarerRuntime/Source"
CPP="WayfarerRuntime/Private/WayfarerPackageAudit.cpp"
AUDIT="WayfarerRuntime/Private/WayfarerAssets382Audit.inl"
ENTRY="""
    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerTL26Inspection"))){
        static FTL26Inspection Rig;
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("TL26 normal session entry")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
            if(!Need(Rig.Initialize(Pilot,Directory),TEXT("private TL26 assembly and material bindings")))return Result(false);
            ActionsDone=true;return {};
        }
        if(!Rig.Tick(Pilot))return {};
        return Result(true);
    }
"""

def observer():
    saved=read(BASE/"static.json")["sourceHashes"]
    fallback=read(LAB/"Automation/Evidence/InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    pins={n:LAB/fallback[n] for n,h in saved.items() if sha(SOURCE/n)!=h}
    assert all(sha(path)==saved[n] for n,path in pins.items())
    for n,anchor,addition in ((CPP,"using namespace WFData;",Path(__file__).with_name("inspection.h").read_text("utf8")),(AUDIT,'#include "WayfarerPumpCore737Audit.inl"',ENTRY)):
        src=pins.get(n,SOURCE/n).read_text("utf8")
        assert src.count(anchor)==1,n
        out=OUT/"observer-source"/Path(n).name
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(src.replace(anchor,addition+"\n"+anchor).encode("utf8"))
        pins[n]=out
    hashes=dict(saved,**{n:sha(p) for n,p in pins.items()})
    folder=OUT/("observer-"+sha(pins[CPP])[:8]+"-"+sha(pins[AUDIT])[:8])
    if not (folder/"build.json").is_file():
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"build-authorization.json",0)
        with reserve("build"):build(folder,752,isolated_sources=pins)
    receipt=read(folder/"build.json")
    assert receipt["hostRestored"] and receipt["sourceHashes"]==hashes
    exe=folder/receipt["binary"]
    assert sha(exe)==receipt["sha256"];return exe

def capture(height,light_scale=None):
    from PIL import Image,ImageStat
    assert height in (720,1080)
    observe_stop_request()
    binary=observer();stock=read(BASE/"static.json")
    assert stock["passed"] and stock["version"]==752 and not stock["testOnly"]
    deck=read(OUT/"bundle/files.json");plan=OUT/"inspection-plan.json";seed=LAB/"Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json"
    if light_scale is not None:
        assert 0<light_scale<=1 and (OUT/"shipping/720/capture.json").is_file()
        variant="lighting-"+format(light_scale,".3f")
        lighting_plan=OUT/variant/"plan.json";doc=read(plan);doc["inspectionLightScale"]=light_scale
        write(lighting_plan,doc);plan=lighting_plan
    folder=(OUT/"shipping" if light_scale is None else OUT/"shipping"/variant)/str(height)
    folder.mkdir(parents=True,exist_ok=True)
    stamp=dict(observer=sha(binary),fixture=sha(seed),plan=sha(plan),bundle=deck)
    if (folder/"capture.json").exists():
        old=read(folder/"capture.json")
        if old["inputs"]==stamp and all(sha(folder/n)==v["sha256"] for n,v in old["images"].items()):return
    if height==1080:assert (OUT/"shipping/720/capture.json").is_file()
    game.guard.idle(game.host)
    tag=uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="TL26-isolated-",dir=LAB/"Builds") as tmp:
        root=Path(tmp)
        for n,h in stock["hashes"].items():
            rel=Path(n)
            assert not rel.is_absolute() and not {"saved","playerdata","userdata",".."}&set(s.lower() for s in rel.parts)
            src=Path(stock["root"])/rel;assert sha(src)==h
            dst=root/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(binary if rel==game.exe else src,dst)
        for n,h in deck.items():
            src=OUT/"bundle"/n;assert Path(n).name==n and sha(src)==h
            os.link(src,root/"WayfarerCandidate/Content/Paks"/n)
        fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+tag)
        cfg=fixture/"UserData/Saved/Config/Windows";cfg.mkdir(parents=True)
        (cfg/"Engine.ini").write_text("[SystemSettings]\nt.MaxFPS=60\n","utf8")
        shutil.copyfile(seed,fixture/"crew-seed.json");shutil.copyfile(plan,fixture/"tl26-plan.json")
        args=[str(root/game.exe),"-WayfarerPackageAudit","-WayfarerAuditPhase=110","-WayfarerAuditId="+tag,"-WayfarerTL26Inspection",
              "-UserDir="+str(fixture/"UserData"),"-RenderOffScreen","-windowed","-ForceRes",f"-ResX={height*16//9}",f"-ResY={height}",
              "-UseFixedTimeStep","-FPS=60","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal","-notraceserver"]
        if height==1080 or light_scale is not None:args.append("-WayfarerTL26PhotosOnly")
        label="client-"+tag[:7]
        try:game.run_tool(args,root,label,folder)
        finally:
            for f in fixture.iterdir():
                if f.suffix in (".json",".png") and f.name not in ("crew-seed.json","tl26-plan.json"):shutil.copy2(f,folder/f.name)
    phase=read(folder/"phase-110.json")
    assert phase["passed"] and phase["actualPackagedClient"] and phase["presentationMetrics"]["normalSessionUnchanged"],phase["checks"]
    assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safety=read(folder/(label+"-safety.json"));assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    run=read(folder/"tl26-run.json")
    assert len(run["meshes"])==31 and [i["file"] for i in run["images"]]==[s["name"]+".png" for s in read(plan)["shots"]]
    images={}
    for row in run["images"]:
        n=row["file"]
        with Image.open(folder/n) as im:
            assert im.size==(height*16//9,height)
            dev=ImageStat.Stat(im.convert("L")).stddev[0]
            assert dev>3,(n,dev)
        images[n]=dict(sha256=sha(folder/n),lumaStd=dev)
    write(folder/"capture.json",dict(inputs=stamp,images=images,safety=safety,engineRun=sha(folder/"tl26-run.json"),desktopInstalled=False))
    print(height,[(r["route"],r["walked"]) for r in run.get("routes",[])],list(images),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="build":print(observer(),flush=True)
    else:capture(int(sys.argv[1]),float(sys.argv[2]) if len(sys.argv)>2 else None)
