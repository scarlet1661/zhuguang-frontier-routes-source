"""Run only the fixed mine phase of the private signed-off Shipping archive."""
import ctypes
import datetime
import subprocess
import sys
import time
import uuid
from pathlib import Path
import shutil

from package import OUT, E, LAB, guard, read, write, sha
from verify_player_package import manifest
from PIL import Image


def players(processes, own=None):
    return guard.player_activity(processes, own) or [
        pid for pid,name in processes.items() if pid!=own and name.lower() in
        ("wayfarer.exe","wayfarer-win64-shipping.exe","逐光.exe","wayfarerlab-win64-shipping.exe","wayfarercandidate-win64-shipping.exe")]


def capture(height, evidence=OUT, task="MAIN283", label="mine283"):
    assert height in (720,1080) and guard.normal_token(guard.kernel.GetCurrentProcess())
    candidate = read(evidence/"candidate.json")
    build = Path(candidate["build"])
    static = read(build/"static.json")
    root, exe = Path(static["root"]), Path(static["exe"])
    assert root == Path(candidate["archive"])/"Windows" and Path(candidate["archive"]).parent==LAB/"Builds"
    assert exe == root/"WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    assert candidate["task"]==task and candidate["testOnly"] and static["testOnly"] and static["passed"] and all(sha(root/k)==v for k,v in static["hashes"].items())
    manifest(exe)
    run_id=uuid.uuid4().hex
    out=E/"ShippingAcceptance"/(datetime.datetime.now().strftime("%Y%m%d-%H%M%S")+"-"+label+"-"+str(height)+"-"+run_id[:8])
    out.mkdir()
    fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+run_id)
    state=dict(task=task,archive=str(root),out=str(out),resolution=[height*16//9,height],
               fixture=str(fixture),pid=None,started=False,passed=False)
    meter=guard.GpuLoad()
    proc=None
    stop=LAB/"Automation/stop-shipping-acceptance"
    try:
        deadline=time.monotonic()+90
        idle=None
        while True:
            ps=guard.processes();guard.require_no_authorization(ps,out/"authorization.json")
            sample=meter.sample();now=time.monotonic()
            busy=players(ps)
            if busy or stop.exists() or now>deadline:
                state.update(deferred=True,players=busy,external=sample["externalBusyPercent"]);return
            if sample["externalBusyPercent"]<=15:
                if idle is None:idle=now
                if now-idle>=20:break
            else:idle=None
            time.sleep(1)
        fixture.mkdir(parents=True)
        started=datetime.datetime.now().astimezone().isoformat()
        guard.security_events(started,exe,out/"security-before.json")
        args=[str(exe),"-WayfarerPackageAudit","-WayfarerAuditId="+run_id,"-WayfarerAuditPhase=37","-UserDir="+str(fixture/"UserData"),
              "-RenderOffScreen","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal",
              "-notraceserver","-windowed","-ForceRes",f"-ResX={height*16//9}",f"-ResY={height}"]
        ctypes.windll.kernel32.SetErrorMode(0x8003)
        with (out/"game.log").open("wb") as log:
            proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
            state.update(pid=proc.pid,started=True);write(out/"status.json",state)
            begin=last=time.monotonic();busy_since=None
            while proc.poll() is None:
                ps=guard.processes();guard.require_no_authorization(ps,out/"authorization.json",proc.pid)
                assert not players(ps,proc.pid) and not stop.exists(),"Player returned or stop requested"
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and not guard.windows(proc.pid) and not guard.endpoints(proc.pid)
                now=time.monotonic()
                if now-last>=1:
                    sample=meter.sample(proc.pid);last=now
                    busy_since=(now if busy_since is None else busy_since) if sample["externalBusyPercent"]>40 else None
                    assert busy_since is None or now-busy_since<15,"External GPU activity returned"
                assert now-begin<600,"Fixed phase timed out"
                time.sleep(.10)
        guard.security_events(started,exe,out/"security-after.json")
        security=read(out/"security-after.json")
        assert security["readable"] and security["uacEventCount"]==0 and not security["firewallEvents"]
        report=read(fixture/"phase-37.json");write(out/"phase-37.json",report)
        for row in report.get("presentationMetrics",{}).get("images",[]):
            name=row["file"];assert Path(name).name==name and name.startswith(label+"-") and name.endswith(".png")
            if (fixture/name).exists():
                with Image.open(fixture/name) as img:assert img.size==tuple(state["resolution"])
                shutil.copy2(fixture/name,out/name)
        assert proc.returncode==0 and report["passed"],[c for c in report["checks"] if not c["pass"]]
        assert report["actualPackagedClient"] and not report["nativeWindow"] and not report["personalSaveAccessed"]
        state.update(passed=True,actualGameViewport=True)
    except BaseException as ex:
        state["error"]=str(ex)
        raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        meter.close();state["pid"]=None
        write(out/"status.json",state);write(evidence/f"shipping-{height}.json",state)
        print(state,flush=True)


if __name__=="__main__":
    capture(int(sys.argv[1]))
