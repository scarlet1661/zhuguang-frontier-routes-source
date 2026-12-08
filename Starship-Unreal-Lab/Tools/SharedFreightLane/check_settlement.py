"""Drop an actual post-commit HTTP response, restart that Shipping pilot and compare both ledgers."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import uuid

from build import LAB, OUT, runtime
from voyage import read

sys.path.insert(0, str(LAB / "Server"))
from entry_gateway import EntryHandler
from freight_lane import FreightLane
from Workflow.resource_budget import sample, admit


@contextmanager
def client_slot():
    # A parked Blender frame keeps its scene allocated. Let it finish when its
    # allocations would prevent either client from starting.
    while True:
        if (LAB/"Automation/stop-shipping-acceptance").exists():
            raise RuntimeError("acceptance stopped")
        if admit("texture", *sample()):
            with runtime.acceptance_session():
                if admit("texture", *sample()):
                    with runtime.reserve("texture"):
                        yield
                        return
        time.sleep(1)


def run(berths=False, spec=None, output=None, drop_after_docking=False):
    runtime.prepare()
    project = runtime.EV/"LaneBerths" if berths else OUT
    if spec is None:
        spec = runtime.load(project / "isolated.json")
    root, exe = Path(spec["root"]), Path(spec["exe"])
    assert runtime.digest(exe) == spec["sha256"]
    if berths:
        for name in ("lane_berths.py","freight_lane.py","lane_order_api.py","entry_gateway.py","freight_receipts.py"):
            assert runtime.digest(root/"server"/name)==runtime.digest(LAB/"Server"/name)
    evidence = output or project / ("arrivals" if berths else "settlements") / uuid.uuid4().hex[:12]
    evidence.mkdir(parents=True)
    print(evidence, flush=True)
    dropped, reconnect = threading.Event(), threading.Event()
    pilots = {name: uuid.uuid4().hex for name in ("A","B")}
    snapshots, processes, fixtures = [], {}, {}
    database = evidence / "lane.sqlite"

    class Fault(EntryHandler):
        def log_message(self,*_):
            pass

        def reply(self, status, body):
            if self.path.startswith("/v1/lane/freight/"):
                a = self.headers.get("X-Wayfarer-Pilot") == pilots["A"]
                lost = (not berths or drop_after_docking) and a and self.path.endswith("/deliver") and status == 200 and not reconnect.is_set()
                snapshots.append(dict(pilot="A" if a else "B", endpoint=self.path, status=status, response=body,
                                      dropped=lost, seconds=round(time.monotonic()-started,3)))
                if lost:
                    self.close_connection = True
                    dropped.set()
                    return
            super().reply(status,body)

    started = time.monotonic()
    with runtime.background_scope(evidence,task="Isolated freight settlement"), client_slot(), ExitStack() as stack:
        server = stack.enter_context(ThreadingHTTPServer(("127.0.0.1",0),Fault))
        server.lane = FreightLane(database)
        stack.callback(server.lane.db.close)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        stack.callback(thread.join)
        stack.callback(server.shutdown)
        def stop(proc):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=30)
        def launch(name, again=False):
            if not again:
                path=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+uuid.uuid4().hex)
                path.mkdir(parents=True,exist_ok=False)
                fixtures[name]=path
                user=path/"UserData"
                config=user/"Saved/Config/Windows"
                config.mkdir(parents=True)
                (config/"Engine.ini").write_text("[SystemSettings]\nt.MaxFPS=30\n",encoding="ascii")
                (user/"lane-pilot.key").write_text(pilots[name],encoding="ascii")
                def archive():
                    dest=evidence/name
                    dest.mkdir(exist_ok=True)
                    for p in path.iterdir():
                        if p.suffix in (".json",".png") and "campaign" not in p.name:
                            shutil.copyfile(p,dest/p.name)
                    (user/"lane-pilot.key").unlink(missing_ok=True)
                stack.callback(archive)
            path=fixtures[name]
            args=[str(exe),"-WayfarerSharedLane",f"-WayfarerGatewayPort={server.server_port}","-WayfarerPackageAudit",
                  "-WayfarerAuditPhase=69","-WayfarerAuditId="+path.name.removeprefix("save_package_"),
                  "-WayfarerLaneSettlement","-RenderOffScreen","-windowed","-ForceRes","-ResX=1280","-ResY=720",
                  "-unattended","-nosplash","-NoAudio","-NoCrashDialog","-NoEpicPortal","-notraceserver"]
            if again: args.append("-WayfarerLaneRejoin")
            if berths and not (again and drop_after_docking):
                args.append("-WayfarerLaneBerths")
            log=stack.enter_context((evidence/(name+("-restart" if again else "")+".log")).open("wb"))
            command=subprocess.list2cmdline(args)+' -UserDir="'+str(path/"UserData")+'"'
            p=subprocess.Popen(command,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                               creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            processes[name]=p
            stack.callback(stop,p)
        def until(condition, description, timeout=220):
            end=time.monotonic()+timeout
            while not condition():
                if (LAB/"Automation/stop-shipping-acceptance").exists():raise RuntimeError("acceptance stopped")
                for name,p in processes.items():
                    report=read(fixtures[name]/"phase-69.json")
                    if report and not report.get("passed"):raise RuntimeError((name,report.get("checks",[])[-1:],report.get("presentationMetrics")))
                    if p.poll() is not None and not report:raise RuntimeError((name,p.returncode,description))
                if time.monotonic()>end:raise TimeoutError((description, snapshots[-5:]))
                time.sleep(.10)
        def sql():
            with sqlite3.connect(database) as conn:
                return conn.execute("SELECT o.pilot_id,o.order_id,o.status,r.receipt_id,r.reward FROM freight_orders o "
                                    "LEFT JOIN freight_receipts r USING(pilot_id,order_id) ORDER BY o.pilot_id").fetchall()
        try:
            launch("A")
            if berths:
                launch("B")
                until(lambda:all(read(p/"loaded.json") for p in fixtures.values()),"two loaded pilots")
                for p in fixtures.values(): (p/"depart").touch()
                until(lambda:all(read(p/"assigned.json") for p in fixtures.values()),"two concurrent approaches")
                assigned={n:read(p/"assigned.json")["clearance"] for n,p in fixtures.items()}
                assert {v["berth"] for v in assigned.values()}=={"01","02"}
                assert len({v["voyage"] for v in assigned.values()})==2
                from urllib.request import urlopen,Request
                from urllib.error import HTTPError
                pilot=sha256(pilots["A"].encode()).hexdigest()
                session=server.lane.sessions[pilot]["session"]
                request=Request(f"http://127.0.0.1:{server.server_port}/v1/lane/freight/deliver",
                    json.dumps(dict(order="BR-001",route="mine_supply",session=session)).encode(),
                    headers={"Content-Type":"application/json","X-Wayfarer-Pilot":pilots["A"]})
                try:
                    urlopen(request,timeout=4)
                    raise AssertionError("early arrival was paid")
                except HTTPError as err:
                    assert err.code==409 and json.load(err)["error"]=="berth-not-confirmed"
                for p in fixtures.values(): (p/"land").touch()
                until(lambda:all(read(p/"berthed.json") and (p/"berth.png").is_file() for p in fixtures.values()),"both physically berthed")
                docked={n:read(p/"berthed.json") for n,p in fixtures.items()}
                visual={n:read(p/"adjacent.json")["metres"] for n,p in fixtures.items()}
                assert all(abs(m-42.)<=.15 for m in visual.values())
                for name,v in assigned.items():
                    f=docked[name]
                    assert f["clearance"]["voyage"]==v["voyage"] and f["port"]=="mine_surface"
                    assert f["position"]==f"X=4200.000 Y=-650.000 Z={-4200+v['offsetZ']:.3f}"
                if drop_after_docking:
                    (fixtures["A"]/"unload").touch()
                    until(dropped.is_set, "A delivery committed without receipt")
                    until(lambda:read(fixtures["A"]/"requested.json"), "A saved pending delivery")
                    pending=read(fixtures["A"]/"requested.json")
                    assert pending["cargoUnits"]==8 and pending["paid"]==0
                stop(processes.pop("A"))
                (fixtures["B"]/"unload").touch()
                until(lambda:read(fixtures["B"]/"phase-69.json"),"B completed while A offline")
                reconnect.set()
                launch("A",True)
                until(lambda:read(fixtures["A"]/"reconnected.json"),"A restored berth and voyage")
                again=read(fixtures["A"]/"reconnected.json")
                assert again["position"]==docked["A"]["position"]
                if not drop_after_docking:
                    assert again["clearance"]==docked["A"]["clearance"]
                (fixtures["A"]/"unload").touch()
                until(lambda:read(fixtures["A"]/"phase-69.json"),"A delivered after reconnect")
                for proc in processes.values():assert proc.wait(timeout=35)==0
                assert len(sql())==2 and len({r[3] for r in sql()})==2
                with sqlite3.connect(database) as conn:
                    heights=dict(conn.execute("SELECT voyage,height FROM lane_descent"))
                assert set(heights)=={v["voyage"] for v in assigned.values()} and all(0<h<=60 for h in heights.values())
                for p in fixtures.values():
                    result=read(p/"settled.json")
                    assert result["contractEntries"]==result["paid"]==1 and result["cargoUnits"]==0
                    assert result["credits"]-read(p/"opening.json")["credits"]==1540
                loss={}
                if drop_after_docking:
                    replays=[r for r in snapshots if r["pilot"]=="A" and r["status"]==200 and r["endpoint"].endswith("/deliver")]
                    assert replays[0]["dropped"] and not replays[-1]["dropped"] and len(replays)>=2
                    assert replays[0]["response"]==replays[-1]["response"]
                    assert any(r["pilot"]=="B" and r["status"]==200 and r["endpoint"].endswith("/deliver") and
                               replays[0]["seconds"] <=r["seconds"]<=replays[-1]["seconds"] for r in snapshots)
                    assert read(fixtures["A"]/"settled.json")["clearance"]["voyage"]==assigned["A"]["voyage"]
                    loss=dict(lostCommittedReceipt=replays[0]["response"],replayedReceipt=replays[-1]["response"],netPerPilot=1540)
                runtime.write(evidence/"receipt.json",dict(executable=spec["sha256"],physicalPCs=1,clients=2,
                    inbound=assigned,physicalDock=docked,reconnected=again,earlyDeliveryHTTP=409,
                    descentHeights=heights,peerActorMetres=visual,paidWhileAOffline="B",serverReceipts=2,**loss))
                return evidence
            until(lambda:bool(read(fixtures["A"]/"loaded.json")),"A departed with cargo")
            launch("B")
            until(dropped.is_set,"A server commit")
            a=fixtures["A"]
            until(lambda:bool(read(a/"requested.json")),"persisted delivery intent")
            stop(processes.pop("A"))
            first=next(x["response"] for x in snapshots if x["dropped"])
            assert sum(row[3]==first["receiptId"] for row in sql())==1
            until(lambda:bool(read(fixtures["B"]/"phase-69.json")),"B normal independent delivery")
            reconnect.set()
            launch("A",True)
            until(lambda:bool(read(a/"phase-69.json")),"A restart and replay")
            for p in processes.values():assert p.wait(timeout=35)==0
            rows=sql()
            assert len(rows)==2 and len({r[3] for r in rows})==2
            result={}
            for name,path in fixtures.items():
                begin,loaded,arrived,pending,end=(read(path/(n+".json")) for n in ("opening","loaded","arrived","requested","settled"))
                assert begin["cargoUnits"]==0 and loaded["cargoUnits"]==arrived["cargoUnits"]==pending["cargoUnits"]==8
                assert begin["credits"]==pending["credits"] and pending["paid"]==pending["contractEntries"]==0
                assert end["cargoUnits"]==0 and end["paid"]==end["contractEntries"]==1 and not end["pending"]
                pilot=sha256(pilots[name].encode()).hexdigest()
                assert (pilot,"BR-001","delivered",end["receipt"]["server_id"],1540) in rows
                assert end["credits"]-begin["credits"]==end["receipt"]["net"]==1540
                assert end["port"]=="mine_surface" and (path/"delivered.png").is_file()
                result[name]=dict(atClick=pending,settled=end)
            replay=[e for e in snapshots if e["pilot"]=="A" and e["endpoint"].endswith("/deliver") and e["status"]==200]
            assert len(replay)>=2 and replay[0]["dropped"] and not replay[-1]["dropped"] and replay[-1]["response"]==first
            assert read(a/"reconnected.json")["pending"]["operation"]=="deliver"
            assert any(e["pilot"]=="B" and e["status"]==200 and e["endpoint"].endswith("/deliver") and
                       replay[0]["seconds"]<=e["seconds"]<=replay[-1]["seconds"] for e in snapshots)
            runtime.write(evidence/"receipt.json",dict(executable=spec["sha256"],physicalPCs=1,pilots=2,
                          launchCount=3,serverReceipts=len(rows),pilotsByName=result,firstReceipt=first["receiptId"]))
        finally:
            runtime.write(evidence/"events.json",snapshots)
    return evidence


if __name__=="__main__":
    run("--berths" in sys.argv)
