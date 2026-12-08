"""Run a test-only Shipping variant against the immutable MAIN333 cook."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
LAB = TOOLS.parent
OUT = LAB / "Automation/Evidence/Patrol334"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-COMBAT-08-patrol-rendezvous-v1/staging-p0"
EXPECTED = "7443bb4bf051a4d8630799da637a3b2fddb99ca0df10b7d40cf2850618fef851"
EXE = Path("WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe")
STATIC = LAB / "Automation/Evidence/Inset333/normal/static.json"
def read(p):
    return json.loads(p.read_bytes())
def write(p, obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),"utf8")
def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def verify():
    sums = ART/"SHA256SUMS.txt"
    assert sha(sums)==EXPECTED
    entries = {name:d for d,name in (line.split("  ",1) for line in sums.read_text("utf-8-sig").splitlines())}
    assert set(entries)|{sums.name}=={p.relative_to(ART).as_posix() for p in ART.rglob("*") if p.is_file()}
    assert len(entries)==55 and all(sha(ART/name)==d for name,d in entries.items())
    import importlib.util
    spec=importlib.util.spec_from_file_location("rv_sim334",ART/"source/rv_sim.py")
    sim=importlib.util.module_from_spec(spec);spec.loader.exec_module(sim)
    plan=sim.seq((sim.HIT,lambda d:(d.trim(True),d.command("dispatch"))),(sim.stage_is("Permission"),lambda d:None),(sim.at_t(sim.ARRIVAL_SHIPPING+.8),lambda d:d.command("authorize")))
    drill=sim.run(plan)
    trail=sim.summary(drill)
    refs=read(ART/"data/inputs.json")["inputs"]
    changed=[n for n,h in refs.items() if not (LAB.parent/n).is_file() or sha(LAB.parent/n)!=h]
    assert all(n.endswith("/Docs/ArtRequests.md") for n in changed)
    import math
    import numpy as np
    from PIL import Image
    poses=read(ART/"data/track-A.json")
    assert abs(trail["end"]-poses["shipping"]["arrival"])<.0001
    native=[]
    for name in refs:
        if name.endswith("phase-80.json"):
            frames=read(LAB.parent/name)["presentationMetrics"]["samples"]
            arrival=next(f for f in frames if f["frame"]=="arrival")
            assert abs(arrival["seconds"]-trail["end"])<.002
            native.append(dict(file=name,sha256=refs[name],arrival=arrival["seconds"]))
    assert len(native)==2
    baseline=[]
    for name,frame in read(ART/"data/compose.json")["installed"].items():
        if not name.startswith("enter-"):continue
        capture=LAB/frame["capture"]
        assert sha(capture)==frame["sha256"]
        with Image.open(capture) as im:
            predicted=frame["px"]["right"]
            x,y=map(round,predicted)
            pixels=np.asarray(im.crop((x-14,y-14,x+15,y+15)).convert("RGB"),dtype=float)
        luminance=pixels@np.array([.2126,.7152,.0722])
        assert luminance.max()>200 and np.median(luminance)<20
        ys,xs=np.where(luminance>=.9*luminance.max())
        centre=[round(xs.mean()+x-14,3),round(ys.mean()+y-14,3)]
        error=math.dist(centre,predicted)
        assert error<1.
        baseline.append(dict(sample=name,actualPeakCoreCentrePx=centre,projectionErrorPx=round(error,3),
                             capture=str(capture),sha=frame["sha256"]))
    for size in (720,1080):
        for view in ("seat","chase"):
            for event in ("far","near","enter"):
                for style in "ABC":
                    with Image.open(ART/f"player/{view}-{event}-{style}-{size}.png") as img:
                        assert img.size==(size*16//9,size)
    geometry=[]
    eye=np.array([-35.,-32.,15.5]);forward=np.array([1.8,0.,1.2])-eye
    forward/=np.linalg.norm(forward)
    right=np.cross([0.,0.,1.],forward);right/=np.linalg.norm(right)
    up=np.cross(forward,right)
    gate=np.asarray(poses["gate"]["centre"]);rad=poses["gate"]["radius"]
    offsets=np.asarray([[0.,-rad,2.76],[0.,rad,2.76],[0.,0.,rad+2.76]])
    for row in drill.samples:
        # The balanced track stays at zero yaw and pitch (inertial eye / focus for the stock view).
        assert abs(row["yaw"])+abs(row["pitch"])<1e-5
        vec=gate+offsets-np.asarray(row["hp"])-eye
        scale=(vec@forward)*math.tan(math.radians(32.))
        x=(vec@right)/scale;y=(vec@up)/scale*16./9.
        visible=(scale>0)&(np.abs(x)<=1)&(np.abs(y)<=1)
        geometry.append((row["t"],visible.tolist(),round(float(np.linalg.norm(gate-row["hp"])),2)))
    firstRight=next(row for row in geometry if row[1][1])
    coarse=next(row for row in geometry[::25] if row[1][1])
    assert abs(coarse[0]-45.02)<.001 and 0<=coarse[0]-firstRight[0]<.5
    write(OUT/"frozen.json",dict(sha256=EXPECTED,files=56,replayed=trail,changedInputSnapshots=changed,
        previousShipping=native,originalRightLampArrival=baseline,verifiedPlayerFrames=36,stockFirstRightSampleSeconds=firstRight[0],
        stockFirstRightCentreDistanceM=firstRight[2],authorStrideSeconds=.5,coarseSampleSeconds=coarse[0]))
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def edits(filename,raw):
    s=raw.decode("utf-8-sig").replace("\r\n","\n")
    if filename=="WayfarerFlightVisuals.h":
        s=once(s,"    bool Initialize();","""    int SampleStyle=0,SampleView=2;
    float SampleFov=64.f;
    int SampleLOD(int I) const {return BuoyLOD[I];}
    UStaticMeshComponent* SampleBuoy(int I) const {return BuoyLOD[I]<0?nullptr:Buoys[I*3+BuoyLOD[I]].Get();}
    double SampleGain=0.;
    bool Initialize();""")
        s=s.replace("BuoyIdentity[6]","BuoyIdentity[7]").replace("BuoyLOD[6]={","BuoyLOD[7]={INDEX_NONE,")
    elif filename=="WayfarerFlightVisuals.cpp":
        s=once(s,"I<6;++I)for(int L","I<7;++I)for(int L")
        s=once(s,"I<6;++I){\n        const bool Active","I<7;++I){\n        const bool Active")
        s=s.replace("Eye,View,64,double","Eye,View,SampleFov,double").replace("Eye,64,Viewport.X","Eye,SampleFov,Viewport.X")
        s=once(s,"auto C=Buoys[I*3+L];","auto C=Buoys[I*3+L];\n        const bool TestPatrol=SampleStyle>0 && S0.References[I].Id.StartsWith(TEXT(\"range/patrol/\"));")
        s=once(s,"WorldPerPixel,3.,14.","WorldPerPixel,TestPatrol?6.:3.,14.")
        s=once(s,'TEXT("Tint"),Tint);D->SetScalarParameterValue(TEXT("Intensity"),(Pulse?6.:1.)*Fade','TEXT("Tint"),TestPatrol&&SampleStyle>=2?FLinearColor::White:Tint);D->SetScalarParameterValue(TEXT("Intensity"),(TestPatrol?SampleGain:(Pulse?6.:1.))*Fade')
    elif filename=="WayfarerInterceptor317.inl":
        s=once(s,"const FVector Eye=P.Run.TwinDrive","FVector Eye=P.Run.TwinDrive")
        s=once(s,"PracticeCamera->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());\n        if(FlightVisuals&&FlightVisuals->Ready){","""FRotator View=(Focus-Eye).Rotation();
        if(FlightVisuals&&P.Run.TwinDrive.IsSet()){
            if(FlightVisuals->SampleView==0){Eye=FVector(725,0,187);View=FRotator::ZeroRotator;}
            if(FlightVisuals->SampleView==1){Eye=FVector(-4000,0,1100);View=FRotator(-9,0,0);}
            FlightVisuals->SampleFov=FlightVisuals->SampleView==0?76.f:64.f;
            PracticeCamera->GetCameraComponent()->SetFieldOfView(FlightVisuals->SampleFov);
        }
        PracticeCamera->SetActorLocationAndRotation(Eye,View);
        if(FlightVisuals&&FlightVisuals->Ready){""")
        s=once(s,"int W=1920,H=1080;","""if(P.Run.TwinDrive.IsSet()&&P.Field.Patrol.IsSet()){
                auto Result=P.Run.Result;
                FlightVisuals->SampleGain=FlightVisuals->SampleStyle==3?0.:
                    Result==WFPursuit::EResult::Patrol?6.:Result==WFPursuit::EResult::MissedGate?1.:
                    (FMath::Fmod(P.Elapsed,1.2)<.3?0.:6.);
                if(FlightVisuals->SampleStyle>=2){
                    WFFlightSpace::FReference Top;
                    Top.Id=TEXT("range/patrol/0/top");
                    Top.FromShipCm=Attitude.UnrotateVector((P.Field.Patrol.GetValue()+FVector(0,0,P.Field.PatrolRadius)-P.Run.Hauler.Position)*100.);
                    Lane.References.Add(MoveTemp(Top));
                }
            }
            int W=1920,H=1080;""")
    return s.encode("utf8")
def build(*, prepare=verify, audit=None, marker="sample real trajectory", edit_names=None, edit_source=edits):
    sys.path.insert(0,str(TOOLS/"World279"))
    import package
    from shipping import base,flight,HOST,SOURCE
    sys.path.insert(0,str(TOOLS))
    from Workflow.resource_budget import reserve
    prepare()
    original=read(LAB/"Automation/Evidence/World279-20261101/plan.json")
    package.native.idle(HOST)
    with reserve("build",timeout=120,three_action_compile=True):
        assert flight.hashes(HOST)==original["hostCode"]
        src=flight.hashes(LAB)
        target=HOST/SOURCE
        overrides={}
        fixture=audit or HERE/"PatrolAudit.inl"
        if edit_names is None:
            edit_names={"WayfarerFlightVisuals.cpp","WayfarerFlightVisuals.h","WayfarerInterceptor317.inl"}
        for name,val in src.items():
            src_path=LAB/SOURCE/name
            if src_path.name=="WayfarerPatch323Audit.inl":
                overrides[target/name]=fixture.read_bytes()
            elif src_path.name in edit_names:
                overrides[target/name]=edit_source(src_path.name,src_path.read_bytes())
            elif original["hostCode"].get(name)!=val:overrides[target/name]=src_path.read_bytes()
        old={p:p.read_bytes() if p.is_file() else None for p in overrides}
        binary=HOST/"Binaries/Win64"/EXE.name
        files=list(binary.parent.glob("WayfarerCandidate-Win64-Shipping.*"))
        buildargs=[str(base.ENGINE/"Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe"),str(base.ENGINE/"Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll"),"WayfarerCandidate","Win64","Shipping","-Project="+str(HOST/"WayfarerCandidate.uproject"),"-NoHotReload","-NoXGE","-NoUBA","-MaxParallelActions=3","-log="+str(OUT/"ubt.log")]
        with tempfile.TemporaryDirectory(prefix="wf-patrol334-restore-") as tmp:
            for p in files:shutil.copy2(p,Path(tmp)/p.name)
            try:
                for p,v in overrides.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
                result=package.native.hidden(buildargs,HOST,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT="1"),"ubt334",OUT)
                assert result==0,result
                base.manifest(binary)
                expected_marker = marker if isinstance(marker, bytes) else marker.encode("utf-16le")
                assert expected_marker in binary.read_bytes(), "Compiled audit marker missing"
                shutil.copy2(binary,OUT/EXE.name)
            finally:
                for p,v in old.items():
                    if v is None:p.unlink(missing_ok=True)
                    else:p.write_bytes(v)
                for p in files:shutil.copy2(Path(tmp)/p.name,p)
        assert flight.hashes(HOST)==original["hostCode"]
        write(OUT/"build.json",dict(testOnly=True,sha=sha(OUT/EXE.name),productionSources=src,hostRestored=True,installed=False))
def render(height, *, seed=None, expected_samples=24, logic_only=False, stopover=False, yard=False, processing_sale=False, sale_checkpoint=None, meadow_orders=False, order_choice=None):
    # Use the released cook, mounting whitelisted program files read-only by convention.
    # Only the audit binary, fixture and isolated user data are private to this run.
    import time
    sys.path.insert(0,str(TOOLS/"Playable273"))
    import verify as runner
    guard=runner.guard
    s=read(STATIC)
    root=Path(s["root"])
    if sale_checkpoint not in (None,"save","reload") or (sale_checkpoint and not processing_sale):
        raise ValueError("Unexpected sale checkpoint")
    phase=94 if meadow_orders else (92 if sale_checkpoint=="reload" else 91) if processing_sale else 80
    if meadow_orders:
        assert order_choice in ('meadow_return','relief') and seed and expected_samples==(6 if order_choice=='meadow_return' else 4)
        assert not any((stopover,yard,logic_only,processing_sale,sale_checkpoint))
        assert s['version']==354 and root==LAB/'Builds/Wayfarer-Playable-354/Windows'
    elif processing_sale:
        assert seed and not (stopover or yard or logic_only) and s["version"]==350
        assert root==LAB/"Builds/Wayfarer-Playable-350/Windows"
    else:
        assert root==LAB/"Builds/Wayfarer-Playable-333-r2/Windows"
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    exe_test=OUT/EXE.name
    assert sha(exe_test)==read(OUT/"build.json")["sha"]
    if logic_only and (seed is None or expected_samples!=0):
        raise ValueError("A logic-only run needs a saved campaign and must not count screenshots.")
    result=OUT/("cross-config" if logic_only else str(height))
    if meadow_orders:result=result/order_choice
    if sale_checkpoint=="reload":result=result/"reload"
    result.mkdir(parents=True,exist_ok=True)
    if not logic_only:runner.gate.low_load(result)
    with tempfile.TemporaryDirectory(prefix="Patrol334-test-",dir=LAB/"Builds") as tmp:
        clone=Path(tmp)
        assert clone.parent.resolve()==(LAB/"Builds").resolve()
        for name,digest in s["hashes"].items():
            rel=Path(name)
            assert not rel.is_absolute() and ".." not in rel.parts and not {"saved","playerdata","userdata"}&{p.lower() for p in rel.parts}
            if len(rel.parts)==1:continue
            a=root/rel;b=clone/rel;b.parent.mkdir(parents=True,exist_ok=True)
            assert sha(a)==digest
            if rel==EXE:shutil.copy2(exe_test,b)
            else:os.link(a,b)
        identifier=uuid.uuid4().hex
        fixture=clone/"WayfarerCandidate/Automation/Verification"/("save_package_"+identifier)
        config=fixture/"UserData/Saved/Config/Windows";config.mkdir(parents=True)
        if seed is not None:
            (fixture/("campaign-unreal.json" if processing_sale or meadow_orders else "audit-seed.json")).write_bytes(seed)
        (config/"Engine.ini").write_text("[SystemSettings]\nt.MaxFPS=30\n","utf8")
        args=[str(clone/EXE),"-WayfarerPackageAudit","-WayfarerAuditId="+identifier,f"-WayfarerAuditPhase={phase}","-UserDir="+str(fixture/"UserData"),"-RenderOffScreen","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal","-notraceserver","-windowed","-ForceRes",f"-ResX={height*16//9}",f"-ResY={height}"]
        if logic_only:args.extend(["-nullrhi","-WayfarerReturnCPU"])
        elif stopover:args.append("-WayfarerReturnStopover")
        if yard:args.append("-WayfarerYardPreview")
        if meadow_orders and order_choice=='relief':args.append('-WayfarerOrders355Relief')
        assert not guard.player_activity(guard.processes()),"Player active; deferred"
        stop=LAB/"Automation/stop-shipping-acceptance"
        assert not stop.exists(),"Stop requested"
        reader=guard.GpuLoad();start=last=time.monotonic();busy=None;peak=0
        try:
            with (result/"client.log").open("wb") as log:
                proc=subprocess.Popen(args,cwd=clone,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            try:
                while proc.poll() is None:
                    assert not stop.exists(),"Stop requested"
                    assert not guard.windows(proc.pid),"Unexpected native window"
                    assert guard.normal_token(guard.W.HANDLE(int(proc._handle)))
                    snap=guard.processes()
                    guard.require_no_authorization(snap,result/"authorization.json",proc.pid)
                    assert not guard.player_activity(snap,proc.pid),"Player active; deferred"
                    assert not guard.endpoints(proc.pid),"Unexpected network endpoint"
                    now=time.monotonic()
                    if now-last>=1:
                        val=reader.sample(proc.pid)["externalBusyPercent"];last=now;peak=max(peak,val)
                        busy=(now if busy is None else busy) if val>40 else None
                        assert busy is None or now-busy<15,"External GPU workload resumed"
                    assert now-start<240,"audit timeout"
                    time.sleep(.1)
                report=read(fixture/f"phase-{phase}.json")
                write(result/f"phase-{phase}.json",report)
                samples=report["presentationMetrics"]["samples"]
                # Retain captured evidence even if a later UI-exit assertion fails.
                # Passing receipts still require the complete original checks below.
                for row in samples:
                    f=fixture/row["file"];assert f.parent==fixture and f.stat().st_size>1024
                    shutil.copy2(f,result/f.name)
                assert proc.returncode==0 and report["passed"],report["checks"]
                assert report["actualPackagedClient"] and not report["personalSaveAccessed"] and not report["nativeWindow"]
                assert len(samples)==expected_samples
                if sale_checkpoint=="save":
                    shutil.copy2(fixture/"campaign-unreal.json",result/"post-sale-test-fixture.json")
                write(result/"measured.json",dict(testOnly=True,client=sha(exe_test),stock=s["hashes"][EXE.as_posix()],size=None if logic_only else height,samples=len(samples),externalPeak=peak,windows=0,
                    nullRHI=logic_only,seedSha256=hashlib.sha256(seed).hexdigest() if seed is not None else None))
            finally:
                if proc.poll() is None:proc.terminate();proc.wait(timeout=20)
                if not (result/"measured.json").is_file():
                    recent=sorted(fixture.glob("*.png"),key=lambda f:f.stat().st_mtime)
                    if recent:shutil.copy2(recent[-1],result/"last-diagnostic.png")
                    if processing_sale:
                        for name in ("rv-arrive.png", "rv-quote.png", "rv-sold.png"):
                            frame = fixture / name
                            if frame.is_file() and frame.stat().st_size > 1024:
                                shutil.copy2(frame, result / name)
        finally:reader.close()
if __name__=="__main__":
    op=sys.argv[1]
    try:
        if op=="verify":verify()
        elif op=="build":build()
        else:render(int(op))
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/(op+"-failure.log")).write_text(traceback.format_exc(),"utf8")
        raise
