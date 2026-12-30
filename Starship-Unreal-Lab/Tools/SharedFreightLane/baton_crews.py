"""One real district host and five protocol pilots on one machine. Every one of them is its own process.

Each pilot has its own identity and its own TLS connection over loopback, through the gateway code that ships.
No UE client, no second computer, no real person. The district clock runs faster than the wall clock.
One pilot is killed with cargo aboard, the host is killed once in the middle and once at the end.

usage: python baton_crews.py [speed] [report.json] [ticket]
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import multiprocessing as mp
import secrets
import sqlite3
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Server"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lane_berths import PAD
from private_room import Visitor,service,invitation

VERSION="baton-crews-118"
H,M="haven","mine_surface"
SHIFT,LEG=120,240


def serve(path,base,since,speed,pipe):
    from district_host import DistrictLane,DistrictHost,Residents
    lane=DistrictLane(path,clock=lambda:base+(time.time()-since)*speed)
    key=secrets.token_bytes(24)
    with service(DistrictHost("127.0.0.1",Residents(lane),key,VERSION)) as port:
        pipe.send((invitation("127.0.0.1",port,key),lane.world))
        pipe.recv()
    lane.db.close()


class Gone(Exception):pass


class Pilot:
    """What a client says on the wire, without a client. A heartbeat keeps the line open between actions."""
    def __init__(self,name,owner,pipe,speed):
        self.name,self.owner,self.pipe,self.speed=name,owner,pipe,speed
        self.lock=threading.RLock()
        self.serial=self.op=0
        self.port,self.z=H,0
        self.place=dict(dock=H,where=(0,0,0),frame=H)
        self.peer=None
        self.times=[]
        self.open(pipe.recv())
        threading.Thread(target=self.pulse,daemon=True).start()

    def open(self,door):
        invite,world=door
        if self.peer:self.peer.close()
        self.peer=Visitor(invite,VERSION,local=True,district=True)
        assert self.peer.hello()==world and self.peer.hello(self.owner)==world
        self.peer.before_play()
        self.seq=0
        self.session=self.post("join",{"quay":1})["session"]

    def post(self,path,body,expect=200):
        at=time.perf_counter()
        status,out=self.peer.handle("/v1/lane/"+path,body,self.owner)
        self.times.append(time.perf_counter()-at)
        if status==503 and out.get("error")=="private-offline" or status==410:raise Gone(path)
        if status!=expect:raise AssertionError((self.name,path,status,out))
        return out

    def say(self,path,expect=200,**kw):
        """The same request again after a lost line. Only the server's own bookkeeping keeps it from counting twice."""
        while True:
            with self.lock:
                try:
                    if path=="position":
                        self.seq+=1
                        kw.update(seq=self.seq,pose=self.pose())
                    return self.post(path,{"session":self.session,**kw},expect)
                except Gone:
                    self.pipe.send(("lost",self.name))
                    self.open(self.pipe.recv())
                    self.seq+=1
                    self.post("position",dict(session=self.session,seq=self.seq,pose=self.pose()))

    def pose(self):
        p=self.place
        f=dict(pos=list(p["where"]),dock=p["dock"],yaw=0,pitch=0)
        if p.get("transfer"):f["stellar_transfer"]={"running":True}
        return dict(frame=p["frame"],flight=f,pos=list(p["where"]),speed=0,q=[0,0,0,1],stage="available",
                    serial=max(1,self.serial),visible=not p["dock"] or p["dock"]==M)

    def pulse(self):
        while True:
            time.sleep(.25)
            if self.lock.acquire(timeout=.1):
                try:
                    self.seq+=1
                    self.post("position",dict(session=self.session,seq=self.seq,pose=self.pose()))
                except Gone:pass      # the next action reopens the line
                except AssertionError as e:self.pipe.send(("pulse",str(e)))
                finally:self.lock.release()

    def wait(self,seconds):time.sleep(seconds/self.speed)
    def at(self,dock,where=(0,0,0),frame=H,**kw):
        with self.lock:self.place=dict(dock=dock,where=where,frame=frame,**kw)
        return self.say("position")
    def pad(self,z,up,dock="",**kw):return self.at(dock,(PAD[0],PAD[1]+up,PAD[2]+z),M,**kw)
    def board(self):return self.say("position",board=True)["board"]
    def order(self,kind,**kw):
        """Carried by a position report, as the client does it."""
        self.op+=1
        while True:
            out=self.say("position",quayOrder=dict(port=self.port,op="crew-%s-%04d"%(self.name,self.op),kind=kind,**kw))
            if "quayAck" in out:break
        return out["quayAck"]
    def event(self,what,**kw):self.pipe.send((what,self.name,kw))

    def route(self):return dict(route="mine_supply" if self.port==H else "mine_ore",order="BR-%03d"%self.serial)
    def sign(self):
        self.serial+=1
        while True:
            self.say("position")
            # Both racks may be full or dry for a while. That is ordinary trade, not a fault.
            view=self.board()
            if min(view["free"],view["room"])>=(8 if self.port==H else 12):break
            self.wait(SHIFT/4)
        self.say("freight/accept",**self.route())
        return self.board()
    def leave(self,load=True):
        if load:self.say("freight/load",**self.route())
        if self.port==H:
            self.at("",(0,0,-30));self.at("",(0,0,-100),transfer=True)
        else:
            self.pad(self.z,120);self.pad(self.z,126,transfer=True);self.at("",(0,0,-130))
    def arrive(self):
        if self.port==M:
            self.port=H;self.at(H)
            return
        while True:
            c=self.pad(180,120)["clearance"]
            if c["phase"]=="assigned":break
            self.wait(10)
        self.z=c["offsetZ"]
        self.pad(self.z,30)
        assert self.pad(self.z,0,M)["clearance"]["phase"]=="docked"
        self.port=M
    def empty(self):
        """To the other port without cargo."""
        if self.port==H:
            self.serial+=1
            self.say("position")
            ack=self.order("ballast_clear",serial=self.serial)
            assert "error" not in ack,ack
        self.leave(False);self.wait(LEG);self.arrive()
    def deliver(self):
        return self.say("freight/deliver",route="mine_ore" if self.port==H else "mine_supply",order="BR-%03d"%self.serial)
    def land(self,ack,first,last):
        for n in range(first,last+1,4):
            got=self.say("position",landed=dict(receipt=ack["receiptId"],upto=n))
            assert got["landed"]==n
            self.wait(6)
    def claim(self,want):
        offer=want.get("baton",{}).get("haul")
        ack=self.order("baton_haul",job=offer["job"],units=offer["units"])
        assert "error" not in ack,ack
        return offer["units"]


def surveyor(p):
    p.empty()
    face=p.board()["baton"]
    # An ordinary survey: read the strongest return first is not possible here, so simply bore from the middle outwards.
    for line in (4,3,5,2,6,1,7):
        for site in (1,2,0,3):
            view=p.board()["baton"]
            if view["picked"]>=view["need"]:break
            ack=p.order("baton_drill",site=site,line=line)
            assert "error" not in ack,ack
            p.wait(ack["seconds"]+2)
        view=p.board()["baton"]
        p.event("picked",units=view["picked"],own=view["mine"]["pick"])
        if view["picked"]>=view["need"]:break

def loser(p):
    """Lands 4 of 12 U. Then the parent kills this process."""
    p.empty()
    while p.board()["baton"]["picked"]<12:p.wait(5)
    units=p.claim(p.sign())
    p.leave();p.wait(LEG);p.arrive()
    ack=p.deliver();p.land(ack,4,4)
    p.event("half",units=units,receipt=ack["receiptId"])
    time.sleep(600)

def fourth(p):
    go=p.pipe.recv()
    while True:
        p.empty()
        while True:
            view=p.board()["baton"]
            if view["online"] or view["hauled"]>=view["need"]:return
            if view["picked"]-view["hauled"]-view["coming"]>0:break
            p.wait(SHIFT/2)
        view=p.sign()
        p.event("claimed",units=p.claim(view))
        p.leave();p.wait(LEG);p.arrive()
        ack=p.deliver();p.land(ack,4,12)
        p.event("landed",hauled=p.board()["baton"]["hauled"])

def fitter(p):
    while True:
        view=p.board()["baton"]
        if view["online"]:break
        if view["bench"] and not any(c["stage"]=="mill" for c in view["claims"]):
            ack=p.order("baton_mill",units=view["bench"])
            assert "error" not in ack,ack
        p.wait(SHIFT/4)
    p.event("opened",milled=view["milled"])

def outsider(p):
    for _ in range(3):
        for _ in range(2):
            p.sign();p.leave();p.wait(LEG);p.arrive()
            ack=p.deliver();p.land(ack,4,ack["units"])
            p.event("trip",port=p.port,net=ack["net"],units=ack["units"])

ROLES=dict(A=surveyor,B=loser,C=fitter,D=fourth,E=outsider)

def fly(name,owner,pipe,speed):
    try:
        p=Pilot(name,owner,pipe,speed)
        ROLES[name](p)
        view=p.board()
        s=sorted(p.times)
        p.event("done",view=view["baton"],requests=len(s),p50=round(s[len(s)//2]*1000,1),p95=round(s[int(len(s)*.95)]*1000,1))
        while True:time.sleep(1)      # stays on the line until told to go
    except EOFError:pass
    except BaseException as e:
        try:pipe.send(("fault",name,dict(error=repr(e)[:400])))
        except OSError:pass


def guard(ticket):
    if ticket is None:return
    from contextlib import closing
    location=(ROOT/"Automation/HarborDesk/desk.sqlite3").as_uri()+"?mode=ro"
    with closing(sqlite3.connect(location,uri=True,timeout=2)) as db:
        active=db.execute("SELECT 1 FROM dispatch WHERE id=? AND phase='running' AND active=1",(ticket,)).fetchone()
        if (not active or db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()!=[("T0074",)]
                or (ROOT/"Automation/stop-shipping-acceptance").exists()):
            raise SystemExit("project exercise paused")


def main(speed=20,out=None,ticket=None):
    guard(ticket)
    if out and Path(out).exists():raise FileExistsError(out)
    ctx=mp.get_context("spawn")
    from relief_world import World
    from baton import RATE,EXTRA
    log=[];wall=time.time()
    with TemporaryDirectory(prefix="baton-crews-") as folder:
        path=Path(folder)/"world.sqlite"
        w=World().start();w.look(w.crew[3])
        base=w.now
        caps={r[0]:r[1] for r in w.q.sql("SELECT port||'/'||good,capacity FROM port_markets")}
        target=sqlite3.connect(path);w.g.db.backup(target);target.close();w.doCleanups()
        since=time.time()
        def boot():
            guard(ticket)
            here,there=ctx.Pipe()
            host=ctx.Process(target=serve,args=(str(path),base,since,speed,there));host.start();there.close()
            try:
                if not here.poll(30):raise TimeoutError("host start")
                return host,here,here.recv()
            except BaseException:
                host.kill();host.join()
                raise
        host,door,invite=boot()
        note=lambda text,**kw:(log.append(dict(second=round(time.time()-since,1),shift=round((time.time()-since)*speed/SHIFT,1),what=text,**kw)),
                               print(json.dumps(log[-1],ensure_ascii=False),flush=True))
        crews={};pipes={}
        for name in ROLES:
            here,there=ctx.Pipe();pipes[name]=here
            crews[name]=ctx.Process(target=fly,args=(name,secrets.token_hex(16),there,speed));crews[name].start();there.close()
            here.send(invite)
        note("started",pids={k:p.pid for k,p in crews.items()},host=host.pid)
        done={};killed=False;rebooted=False;faults=[];net=[];limit=time.time()+420
        try:
            next_check=0.0
            while len(done)<4 and time.time()<limit and not faults:
                if time.monotonic()>=next_check:
                    guard(ticket);next_check=time.monotonic()+1
                for name,pipe in pipes.items():
                    if name=="B" and killed or not pipe.poll(.02):continue
                    msg=pipe.recv()
                    if msg[0]=="lost":pipe.send(invite);note("line reopened",pilot=name);continue
                    if msg[0]=="pulse":faults.append(msg);continue
                    what,_,info=msg
                    if what=="fault":faults.append(msg);note("fault",pilot=name,**info);continue
                    note(what,pilot=name,**{k:v for k,v in info.items() if k!="view"})
                    if what=="trip":net.append(info["net"])
                    if what=="half":
                        crews["B"].kill();crews["B"].join();killed=True
                        note("pilot process killed",pilot="B",code=crews["B"].exitcode,aboard=12-4)
                        pipes["D"].send("go")
                    if what=="done":done[name]=info
                    if what=="landed" and not rebooted:
                        # No shutdown, no checkpoint. Whatever was committed has to be there.
                        host.kill();host.join();rebooted=True
                        note("host process killed",code=host.exitcode)
                        host,door,invite=boot()
                        note("host started again",host=host.pid)
        finally:
            if sys.exc_info()[0] is not None:
                host.kill();host.join()
            for p in crews.values():p.kill()
            for p in crews.values():p.join()
        host.kill();host.join();note("host process killed after the end")
        host,door,(code,world)=boot()
        door.send("stop");host.join(10)
        db=sqlite3.connect(path)
        project=dict(zip(("need","face","picked","hauled","milled","budget","opened"),db.execute(
            "SELECT need,face,picked,hauled,milled,budget,opened FROM baton_project").fetchone()))
        work=[dict(zip(("stage","pilots","units","paid","rows"),r)) for r in db.execute(
            "SELECT stage,count(DISTINCT pilot),sum(units),sum(paid),count(*) FROM baton_work GROUP BY stage")]
        people=db.execute("SELECT count(DISTINCT pilot) FROM baton_work").fetchone()[0]
        after={r[0]:r[1] for r in db.execute("SELECT port||'/'||good,capacity FROM port_markets")}
        open_claims=db.execute("SELECT count(*) FROM baton_claim WHERE phase IN ('open','late')").fetchone()[0]
        healthy=db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
        haul=[r for r in db.execute("SELECT pilot,sum(units) FROM baton_work WHERE stage='haul' GROUP BY pilot ORDER BY 2")]
        db.close()
        checks={
            "one pilot was killed with cargo aboard":killed,
            "the host was killed once while pilots were flying":rebooted,
            "every stage reached 24 U exactly":(project["picked"],project["hauled"],project["milled"])==(24,24,24),
            "paid once for every unit":project["budget"]==0 and sum(r["paid"] for r in work)==24*sum(RATE.values()),
            "opened once, both racks grew once":project["opened"] is not None and
                {k:after[k]-caps[k] for k in after if after[k]!=caps[k]}=={H+"/ore":EXTRA,M+"/parts":EXTRA},
            "four different pilots did the work":people==4,
            "the killed pilot keeps the 4 U that were landed":[u for _,u in haul]==[4,20],
            "the outsider flew six ordinary trips at full pay":net==[1540,1827]*3,
            "nothing is left open":open_claims==0,
            "database intact after two kills":healthy,
            "no faults":not faults,
        }
        report=dict(kind="same machine, separate processes, protocol pilots, no UE client",speed=speed,processes=6,
                    wallSeconds=round(time.time()-wall,1),checks=checks,project=project,work=work,
                    latency={k:{f:v[f] for f in ("requests","p50","p95")} for k,v in done.items()},faults=faults,log=log)
        guard(ticket)
        if out:Path(out).write_text(json.dumps(report,indent=1,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(dict(checks=checks,project=project,work=work,latency=report["latency"]),indent=1,ensure_ascii=False))
        return 0 if all(checks.values()) else 1


if __name__=="__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv)>1 else 20,sys.argv[2] if len(sys.argv)>2 else None,sys.argv[3] if len(sys.argv)>3 else None))
