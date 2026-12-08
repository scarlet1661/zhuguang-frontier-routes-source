"""Run ordinary freight navigation on two disposable profiles via the selected LAN interface."""
import argparse
from contextlib import ExitStack
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import uuid

import sys
from build import LAB, OUT, runtime
sys.path.insert(0,str(LAB/"Server"))
from entry_gateway import EntryHandler
from freight_lane import FreightLane


def read(path):
    try:
        return json.loads(path.read_bytes())
    except (FileNotFoundError, PermissionError, UnicodeDecodeError, json.JSONDecodeError):
        return {}


def run(host):
    runtime.prepare()
    spec=runtime.load(OUT/"isolated.json")
    exe,root=Path(spec["exe"]),Path(spec["root"])
    assert runtime.digest(exe)==spec["sha256"]
    folder=OUT/"voyages"/uuid.uuid4().hex[:12]
    folder.mkdir(parents=True)
    print(folder,flush=True)
    base=root/"WayfarerCandidate/Automation/Verification"
    base.mkdir(parents=True,exist_ok=True)
    clients={}
    connections=set()
    class Handler(EntryHandler):
        def log_message(self,*_): pass
        def do_POST(self):
            connections.add(self.client_address[0])
            super().do_POST()

    with runtime.background_scope(folder,task="Full cargo voyage"),runtime.acceptance_session(),runtime.reserve("texture"),ExitStack() as stack:
        temp=stack.enter_context(tempfile.TemporaryDirectory(dir=base))
        gateway=stack.enter_context(ThreadingHTTPServer((host,0),Handler))
        gateway.lane=FreightLane(Path(temp)/"session.sqlite")
        stack.callback(gateway.lane.db.close)
        thread=threading.Thread(target=gateway.serve_forever,daemon=True)
        thread.start();stack.callback(thread.join);stack.callback(gateway.shutdown)

        def launch(label):
            ident=uuid.uuid4().hex
            state=base/("save_package_"+ident)
            user=state/"UserData"
            config=user/"Saved/Config/Windows";config.mkdir(parents=True)
            (config/"Engine.ini").write_text("[SystemSettings]\nt.MaxFPS=30\n",encoding="ascii")
            evidence=folder/label;evidence.mkdir()
            (evidence/"observation-path.txt").write_text(str(state),encoding="utf-8")
            def collect():
                for p in state.iterdir():
                    if p.is_file() and (p.suffix in {".png",".jsonl"} or p.suffix==".json" and "campaign" not in p.name):
                        shutil.copy2(p,evidence/p.name)
                (user/"lane-pilot.key").unlink(missing_ok=True)
            stack.callback(collect)
            args=[str(exe),"-WayfarerSharedLane",f"-WayfarerGatewayHost={host}",f"-WayfarerGatewayPort={gateway.server_port}",
                  "-WayfarerPackageAudit","-WayfarerAuditPhase=69","-WayfarerAuditId="+ident,
                  "-WayfarerLaneVoyage","-UserDir="+str(user),"-RenderOffScreen","-windowed","-ForceRes","-ResX=1280","-ResY=720",
                  "-unattended","-nosplash","-nosound","-NoAudio","-NoCrashDialog","-NoEpicPortal","-notraceserver"]
            if label=="ore":args.append("-WayfarerLaneOre")
            log=stack.enter_context((evidence/"client.log").open("wb"))
            proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            def stop():
                if proc.poll() is None:proc.kill();proc.wait(timeout=20)
            stack.callback(stop)
            clients[label]=(proc,state)
            return state

        def wait(predicate):
            last={};advanced=time.monotonic()
            while True:
                if (runtime.LAB/"Automation/stop-shipping-acceptance").exists():raise RuntimeError("stopped")
                sig=last.copy()
                for name,(p,state) in clients.items():
                    receipt=read(state/"phase-69.json")
                    if receipt and not receipt["passed"]:raise RuntimeError((name,receipt["presentationMetrics"],receipt["checks"][-1]))
                    if p.poll() is not None and not receipt:raise RuntimeError((name,p.returncode))
                    d=read(state/"progress.json")
                    if d:
                        sig[name]=(d["step"],d["leg"],d["stage"],d["dock"],d["pos"],d["stellar"],d["frames"])
                if predicate():return
                if sig!=last:last=sig;advanced=time.monotonic()
                if time.monotonic()-advanced>100:raise RuntimeError(("flight stalled",sig))
                time.sleep(.12)

        ore=launch("ore")
        wait(lambda: read(ore/"loaded.json").get("leg")==1)
        (ore/"depart").touch()
        wait(lambda: (ore/"holding.json").is_file())
        supply=launch("supply")
        wait(lambda: (supply/"loaded.json").exists())
        (supply/"depart").touch()
        wait(lambda: read(supply/"progress.json").get("dock")=="mine_surface")
        (ore/"resume-route").touch()
        wait(lambda: all(read(s/"phase-69.json").get("passed") for _,s in clients.values()))
        results={k:read(s/"phase-69.json")["presentationMetrics"] for k,(_,s) in clients.items()}
        assert connections=={host} and all(r["frames"]>0 for r in results.values()),(connections,results)
        runtime.write(folder/"receipt.json",dict(executable=spec["sha256"],host=host,sourceAddresses=sorted(connections),
            prep=read(ore/"preparation.json"),voyages=results,computers=1,clients=2))
    return folder


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--host",required=True)
    print(run(parser.parse_args().host))
