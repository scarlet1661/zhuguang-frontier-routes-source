"""T0026. Timed reservations on an isolated world. No desktop input or player profile."""
import sqlite3, sys, threading, time, uuid
from contextlib import ExitStack, closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"SharedFreightLane"))
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"Server"))
from relief_world import World,A,M
from joint_play import Desk, QuayTrial, ThreadingHTTPServer
from bay_trial306 import Cockpit, OUT, SLOT, load
from watch_trial389 import version, certified
from rig import now, store

def guard(ticket):
    if not __debug__:raise RuntimeError("Assertions required")
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[("T0026",)]
    assert not (OUT.parents[1]/"stop-shipping-acceptance").exists()

class Client(Cockpit):
    def check(self):
        if now()>=getattr(self,"renew",0):
            try:guard(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.renew=now()+.55
        super().check()

class District:
    """A shortage made by ordinary production shifts. Bind the same BR-001 in the server and private pilot save."""
    def __init__(self,stack,duration):
        self.duration=duration
        w=self.w=World()
        stack.callback(w.doCleanups)
        w.start()
        w.wait(62)
        offer=w.sign(A)["relief"]["haul"]
        w.call(A,"relief_haul",**w.quote(offer))
        self.item=w.look(A)["relief"]["freight"]
        assert self.item["job"]=="BR-001" and self.item["port"]==M and self.item["remaining"]==8
        w.ship(A,"load",*w.route(A))
        self.until=w.q.sql("SELECT epoch+(l.turn+11)*120 FROM quay_clock,relief_lot l WHERE l.pilot=? AND job='BR-001'",(w.id(A),)).fetchone()[0]
        # Pre-roll only the isolated server, before the client joins.
        w.now=self.until-self.duration
        w.look(A)
        self.respond=w.g.handle
        self.start=None
        self.out=False;self.expire=False
        self.joins=[]
        self.dropped=0
        self.server=stack.enter_context(ThreadingHTTPServer(("127.0.0.1",0),QuayTrial))
        self.server.seen=[];self.server.lose=None
        self.server.lane=w.g
        w.g.handle=self.handle
        thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        thread.start()
        stack.callback(thread.join,4)
        stack.callback(self.server.shutdown)

    def left(self):
        return self.duration-(now()-self.start if self.start else 0)

    def handle(self,path,body,credential):
        w=self.w
        with w.g.lock:
            assert credential==A
            if self.out:
                self.dropped+=1
                return 503,{"error":"offline"}
            if self.expire and path.endswith("position"):
                return 410,{"error":"rejoin"}
            if self.start is None:self.start=now()
            w.now=int(self.until-self.left())
            code,reply=self.respond(path,body,credential)
            if path.endswith("join") and code==200:
                self.expire=False
                self.joins.append([self.left(),reply.get("dueEnded") or reply.get("dueClock")])
            return code,reply

def start(t,mode):
    t.wait(lambda a:not a['cover'] and a['title'],"entry",85)
    t.pause(.7);t.press("继续游戏")
    t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],"seated",36)
    t.pause(1.3)
    assert not t.c.settings["osInput"] and not t.c.settings["screenCaptured"]

def run(n,ticket,mode):
    guard(ticket)
    assert mode in ("shared","local","expiry")
    tag,stamp=version(n)
    label="time"+n+"-"+mode+"-"+uuid.uuid4().hex[:6]
    print(label,flush=True)
    online=mode!="local"
    expiry=mode=="expiry"
    report=dict(tag=tag,source=stamp,profile=label,mode=mode,steps={})
    with ExitStack() as stack:
        lane=District(stack,37 if expiry else 165) if online else None
        c=Client(tag,label,label,720,4,timeout=220,joint_port=lane.server.server_port if online else None)
        c.ticket=ticket
        assert not any(c.user.iterdir()) and c.user.parent==OUT/'profiles'
        if online:
            raw=certified(OUT/"profiles/cargo393-368a771"/SLOT,
                          "9805e577632237d78fddc7fbaea015327393d26a36020a446f91db8d6253095f")
            key=c.user/"lane-pilot.key"
            key.write_text(A,"ascii");stack.callback(key.unlink,missing_ok=True)
        else:
            raw=certified(OUT/"tests/brake424-t0026/single424.json",
                          "adbe9c223a18a7c457c411ab8b54e36bb943cd23f752f7d0232013780459c3a0")
        dest=c.user/SLOT
        assert dest.resolve()==dest
        dest.parent.mkdir(exist_ok=True,parents=True)
        store(dest,raw)
        guard(ticket)
        def mark(name,shot=False):
            guard(ticket)
            s=c.action("state")
            d=s["data"]
            value={k:s.get(k)for k in ("time","flightPort","dock","stage","credits","xyz","speed","heading","paused","message","move","panel","leg","qPhase","slot")}
            value.update(readout=[p for p in s.get("words",[]) if any(w in p for w in ("留位","计时","重连","暂停","末班","减速","运费不变","待核对")) or (":" in p and len(p)<10)],
                         elapsed=d.get("district_elapsed"),buttons=[x["text"]for x in s["menu"]if x["on"]][:10],order=d.get("order_key"))
            if online:value["due"]=round(lane.left(),3)
            else:
                e=d["economy"]
                value["due"]=(e["charter"]["state"]["Expiry"]-e["district"]["shift"])*120-value["elapsed"]
            report["steps"][name]=value
            print(name,round(value["due"],2),value["speed"],value["readout"][:7],value["panel"],flush=True)
            if shot:t.photo(name)
            return value
        t=Desk(stack.enter_context(c));c.deferred["clock.json"]=report
        try:
            start(t,mode)
            a=mark("start")
            if online:
                assert lane.joins and lane.joins[0][1]["job"]=="BR-001" and a["slot"] and sum(a["slot"])==8
                c.key("C")
                t.wait(lambda s:not s["flightPort"] and s["speed"]>2 and max(abs(x)for x in s["xyz"])>35,"moving",36)
                mark("moving")
                c.key("X")
                t.wait(lambda s:s["speed"]<.03 and not s["move"],"brake",19)
            t.pause(2.4)
            mark("brake" if online else "berthed",online)
            t.pause(2.55)
            mark("still")
            c.key("M");t.pause(.86)
            mark("map",True)
            t.pause(2.35)
            mark("map2")
            c.key("M");t.pause(.61)
            c.key("Escape");t.pause(.86)
            mark("menu",True)
            t.pause(3.15)
            mark("menu2")
            c.key("Escape");t.pause(.72)
            mark("back")
            if online:
                if expiry:
                    assert lane.left()>1.5
                    while lane.left()>5.0:c.check();time.sleep(.08)
                lane.out=True
                t.pause(6.85 if expiry else 5.05)
                mark("lost",True)
                lane.expire=True;lane.out=False
                end=now()+12
                while len(lane.joins)<2 and now()<end:
                    c.check();time.sleep(.065)
                assert len(lane.joins)==2 and lane.dropped
                t.pause(1.35)
                mark("rejoined",True)
                report.update(joins=lane.joins,dropped=lane.dropped)
                with lane.w.g.lock:
                    report["ledger"]=list(lane.w.q.sql("SELECT l.job,l.turn,l.phase,l.landed,c.phase,c.posted FROM relief_lot l JOIN quay_cargo c ON c.pilot=l.pilot AND c.job=l.job WHERE l.pilot=?",(lane.w.id(A),)).fetchone())
                if expiry:
                    assert lane.joins[-1][1]["seconds"]==0
                    c.key("Escape");t.pause(.68);mark("notice-menu",True)
                    c.key("Escape");t.pause(.68)
                    mark("after-menu")
                    for j in range(14):c.check();time.sleep(.55)
            t.pause(1.2)
            mark("final")
            c.deferred={k:v for k,v in c.deferred.items()if k=="clock.json"}
        except Exception:
            guard(ticket)
            if c.p.poll() is None:t.photo("failure")
            raise
    print("exit",c.p.returncode,flush=True)
    assert c.p.returncode==0

if __name__=="__main__":run(*sys.argv[1:])
