"""Run only the immutable MAIN272 candidate; keep the normal client and its saves separate."""
import datetime
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
sys.dont_write_bytecode = True
from shipping import LAB, OUT, E, paths, read, write, sha, guard
from verify_player_package import manifest

def low_load(output):
    # Longer release waits retain the same load threshold and continuous idle interval.
    timeout=max(100,min(600,int(os.environ.get('WAYFARER_GPU_WAIT_SECONDS','100'))))
    reader=guard.GpuLoad()
    samples=[]
    since=None
    try:
        start=time.monotonic()
        while time.monotonic()-start < timeout:
            guard.require_no_authorization(guard.processes(), output/"authorization.json")
            if guard.player_activity(guard.processes()) or (LAB/"Automation/stop-shipping-acceptance").exists():
                raise RuntimeError("Player active or stop requested; no client launched")
            time.sleep(1)
            now=time.monotonic()
            sample=reader.sample()
            samples.append(sample)
            since=(since if since is not None else now) if sample["externalBusyPercent"]<=15 else None
            if since is not None and now-since>=20:
                return
        raise RuntimeError("GPU did not stay at or below 15% for 20 seconds")
    finally:
        reader.close()
        write(output/"gate.json",{"samples":samples,"continuousLowSeconds":time.monotonic()-since if since else 0})

def run(size):
    assert size in (720,1080) and guard.normal_token(guard.kernel.GetCurrentProcess())
    host, candidate=paths()
    static=read(OUT/"static.json");root=Path(static["root"]);exe=Path(static["exe"])
    assert root==candidate/"Windows" and exe==root/"WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    assert static["passed"] and static["testOnly"] and all(sha(root/r)==h for r,h in static["hashes"].items())
    manifest(exe)
    identifier=uuid.uuid4().hex; stamp=datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    output=E/"ShippingAcceptance"/(stamp+"-arrival272-"+str(size)+"-"+identifier[:8])
    fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+identifier)
    fixture.mkdir(parents=True);output.mkdir(parents=True)
    state={"task":"MAIN272","resolution":[size*16//9,size],"output":str(output),"candidate":str(candidate),"fixture":str(fixture),
           "passed":False,"state":"preflight","personalSaveAccessed":False,"desktopUpdated":False,"phases":[],"pid":None}
    def record():
        write(output/"status.json",state);write(OUT/f"shipping-{size}.json",state)
    record()
    proc=None;reader=None;observations=[]
    try:
        low_load(output)
        started=datetime.datetime.now().astimezone().isoformat()
        guard.security_events(started,exe,output/"security-before.json")
        reader=guard.GpuLoad()
        for phase in (33,34):
            if (LAB/"Automation/stop-shipping-acceptance").exists() or guard.player_activity(guard.processes()):
                raise RuntimeError("Player active or stop requested")
            args=[str(exe),"-WayfarerPackageAudit","-WayfarerAuditId="+identifier,"-WayfarerAuditPhase="+str(phase),
                  "-UserDir="+str(fixture/"UserData"),"-RenderOffScreen","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen",
                  "-NoCrashDialog","-NoEpicPortal","-notraceserver","-windowed","-ForceRes",f"-ResX={size*16//9}",f"-ResY={size}"]
            old=guard.kernel.SetErrorMode(0x8003)
            try:
                with (output/f"phase-{phase}.log").open("wb") as log:
                    proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                                          creationflags=subprocess.CREATE_NO_WINDOW)
            finally:guard.kernel.SetErrorMode(old)
            state.update(pid=proc.pid,phase=phase,state="running");record()
            print("Shipping",size,phase,proc.pid,str(output),flush=True)
            start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (LAB/"Automation/stop-shipping-acceptance").exists()
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                snap=guard.processes();guard.require_no_authorization(snap,output/f"authorization-{phase}.json",proc.pid)
                if guard.player_activity(snap,proc.pid):raise RuntimeError("Player became active; defer")
                assert not guard.endpoints(proc.pid),"Unexpected network endpoint"
                now=time.monotonic()
                if now-last>=1:
                    observation=reader.sample(proc.pid);observations.append(observation);last=now
                    busy=(busy if busy is not None else now) if observation["externalBusyPercent"]>40 else None
                    if busy is not None and now-busy>=15:raise RuntimeError("External GPU load returned")
                assert now-start<360,"Client timed out"
                time.sleep(.05)
            report=read(fixture/f"phase-{phase}.json")
            write(output/f"phase-{phase}.json",report)
            assert proc.returncode==0 and report["passed"],report["checks"][-6:]
            metrics=report["presentationMetrics"]
            assert report["actualPackagedClient"] and not report["personalSaveAccessed"] and not report["nativeWindow"]
            assert len(metrics["images"])==(10 if phase==33 else 1) and metrics["actualPlayerViewport"]
            for entry in metrics["images"]:
                import shutil
                from PIL import Image
                name=entry["file"];assert Path(name).name==name
                with Image.open(fixture/name) as im:assert im.size==tuple(state["resolution"])
                shutil.copy2(fixture/name,output/name)
            state["phases"].append(phase);state["pid"]=None;record()
        guard.security_events(started,exe,output/"security-after.json")
        state.update(passed=True,state="captured",visualReviewPending=True)
    except BaseException as error:
        state.update(state="stopped",error=str(error))
        raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if reader:reader.close()
        write(output/"observations.json",observations)
        state.update(pid=None);record()

if __name__=="__main__":
    assert len(sys.argv)==2
    run(int(sys.argv[1]))
