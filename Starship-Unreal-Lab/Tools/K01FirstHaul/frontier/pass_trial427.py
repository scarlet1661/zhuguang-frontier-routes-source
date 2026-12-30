"""T0088 Two local Unreal processes, one loopback lane. No OS input or player files."""
import json, sys, uuid, sqlite3, time, threading, shutil
from pathlib import Path
from contextlib import closing, ExitStack, contextmanager
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from joint_play import Desk, QuayTrial, ThreadingHTTPServer
from district_host import DistrictLane
from bay_trial306 import Cockpit, OUT, SLOT, load
from origin_play350 import checkend
from isolate import store
from rig import now, put

import math
def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0088',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Run(Cockpit):
    def check(self):
        if now()>=getattr(self,'gate_at',0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.gate_at=now()+.6
        super().check()


class LinkTrial:
    """Observe the local relay. No synthetic peers or edits to positions."""
    def __init__(self,lane):
        self.started=now()
        self.forward=lane.handle
        self.keys={}
        self.connection={}
        self.pier={}
        self.events=[]
        self.live={}
        self.lock=threading.RLock()

    def handle(self,path,body,credential):
        with self.lock:
            name=self.keys.setdefault(credential,"ab"[len(self.keys)] if len(self.keys)<2 else "?")
        code,reply=self.forward(path,body,credential)
        with self.lock:
            row=dict(pilot=name,ms=round(1000*(now()-self.started)),code=code,kind=path.rsplit("/",1)[-1])
            if code==200 and row["kind"]=="join":
                self.connection[name]="ok"
                self.pier[name]=row["pier"]=reply.get("homePier",1)
            if code==200 and row["kind"]=="position":
                pose=body["pose"]
                neighbors=reply.get("peers",[])
                x,y,z=pose["pos"]
                q=pose["q"]
                row.update(p=[x-42000000000-(self.pier[name]-1)*88,y-1201200000,z+9007500000],
                           speed=pose["speed"],frame=pose["frame"],dock=pose["flight"].get("dock",""),
                           yaw=math.degrees(2*math.atan2(q[2],q[3]))%360,count=len(neighbors),
                           age=neighbors[0].get("seenMs426") if neighbors else None)
                self.live[name]=row
            if code!=200:row["error"]=reply.get("error")
            self.events.append(row)
        return code,reply

def step(n,ticket,mode):
    assert mode=="pair"
    authorized(ticket)
    tag="crossing"+n
    run="pass"+n+"-"+uuid.uuid4().hex[:7]
    print(run,flush=True)
    pilots={}
    record={"build":tag,"run":run,"mode":"two local Unreal clients, automated input, loopback relay"}
    with TemporaryDirectory(dir=OUT,prefix="crew-pair-") as td,ExitStack() as services:
        server=services.enter_context(ThreadingHTTPServer(("127.0.0.1",0),QuayTrial))
        server.seen=[];server.lose=None
        lane=server.lane=DistrictLane(Path(td)/"basin.db")
        services.callback(lane.db.close)
        relay=LinkTrial(lane)
        lane.handle=relay.handle
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start();services.callback(thread.join,5);services.callback(server.shutdown)
        def pump():
            authorized(ticket)
            for p in pilots.values():p.c.check()

        def wait(predicate,label,limit=6):
            start=now()
            while now()-start<limit:
                pump()
                if predicate():return
                time.sleep(.08)
            raise AssertionError((label,relay.events[-4:]))


        @contextmanager
        def exit_together():
            # Drain the two capture queues before waiting for either renderer.
            stacks=[ExitStack(),ExitStack()]
            try:
                yield stacks
            finally:
                for pilot in pilots.values():
                    if pilot.c.p.poll() is None: put(pilot.c.vm,36,0)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    ends=[pool.submit(stack.close) for stack in stacks]
                    for done in ends:done.result()


        def require_capacity(required=38,limit=12):
            # Do not boot one ship into an indefinite resource wait. The standard
            # capture guards and per-process reservation are still mandatory.
            from Workflow.resource_budget import admit,sample as capacity
            until=now()+limit
            while True:
                pump()
                ram,commit=capacity()
                if admit('cook',ram,commit) and commit>=required*2**30:return
                if now()>until:raise TimeoutError(("pair deferred",ram,commit))
                time.sleep(.4)

        def start(stack,name):
            # Reserve in the ordinary engine harness. This extra screen only
            # avoids holding the first ship if there is no room for two.
            require_capacity(37 if name=="a" else 24, 25)
            pump()
            label=run+name
            c=Run(tag,label,label,720,5,timeout=525,joint_port=server.server_port)
            c.ticket=ticket
            assert not any(c.user.iterdir())
            dest=c.user/SLOT
            assert dest.resolve()==dest
            # Copy one empty, parked synthetic save per process. Identities start fresh.
            base=OUT/"profiles/co205-d6d3f8a"/SLOT
            state=json.loads(load(base)["payload"])
            assert "district" not in state["economy"] and base.resolve()==base
            assert state["crew_view"]["seated"] and state["credits"]==0 and not state.get("lane_order")
            assert state["flight"]["dock"]=="haven" and state["loaded"]==0
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(base,dest)
            stack.callback((c.user/"lane-pilot.key").unlink,missing_ok=True)
            t=Desk(stack.enter_context(c))
            stack.callback(c.deferred.clear)
            pilots[name]=t
            t.wait(lambda a:not a["cover"] and a["title"],"entry",126)
            t.pause(.7);t.press("继续游戏")
            t.wait(lambda a:a["started"] and not a["cover"] and a["sit"],"helm",30)
            wait(lambda:relay.connection.get(name)=="ok","login "+name,10)
            t.wait(lambda s:not s["title"] and not s["cover"] and s["sit"],"flight input",15)
            barrier=len(relay.events)
            wait(lambda:sum(v["pilot"]==name and v["kind"]=="position" and v["code"]==200
                            for v in relay.events[barrier:])>=12,"live quay "+name,15)
            print(name,"online",flush=True)
            return t


        record.update(keys=[],rows=[],marks={},photos={})
        def parallel(names,fn):
            pump()
            if len(names)==1:return [fn(names[0])]
            return list(both.map(fn,names))
        def ms():
            return round((now()-relay.started)*1000)
        def signal(names,op,key):
            record["keys"].append([ms(),names,op,key])
            return parallel(names,lambda n:pilots[n].c.action(op,key))
        def hold(names,key,duration):
            signal(names,"down",key)
            until=now()+duration
            while now()<until:
                pump()
                time.sleep(max(0,min(.1,until-now())))
            signal(names,"up",key)
        def brake(names):
            signal(names,"key","X")
            wait(lambda:all(relay.live[n]["speed"]<.05 for n in names),"stop "+names,13)
        def loc(n):
            return relay.live[n]["p"]
        def delta(axis):
            return loc("b")[axis]-loc("a")[axis]
        def snap(n):
            c=pilots[n].c
            begin=ms()
            s=c.action("state","quay")
            c.deferred.pop("state-%03d.json"%c.ask,None)
            v=s["visiting"]
            r={k:v[k] for k in ("home","difference427","time427","bodies427","mix427",
               "projection427","level","shown","lamp") if k in v}
            r.update(start=begin,finish=ms(),angle=s["heading"],time=s["time"],
                     external=s["outside"],yaw=s["yaw"],pitch=s["pitch"],seq=c.lastFrame[1])
            assert s["data"]["loaded"]==0 and s["credits"]==0
            return r
        def sample(leg):
            before=ms()
            views=parallel("ab",snap)
            record["rows"].append(dict(ms=before,leg=leg,views=views))
            return views
        def mark(leg):
            print(leg,ms(),[[round(y,1)for y in loc(n)]+[round(relay.live[n]["yaw"],2)]for n in "ab"],flush=True)
            record["marks"][leg]=ms()
        def photo(key):
            frames=[pilots[n].c.lastFrame for n in "ab"]
            record["photos"][key]=dict(ms=ms(),seq=[x[1] for x in frames],time=[x[0] for x in frames])
            for n,f in zip("ab",frames):
                pilots[n].c.save_frame(key,f)
        def turn(aim):
            # Normal steering, with heading feedback after key release.
            def error():
                return (aim-pilots["b"].c.latest["heading"]+180)%360-180
            for _ in range(7):
                deg=error()
                if abs(deg)<1.05:break
                hold("b","D" if deg>0 else "A",max(.004,abs(math.radians(deg))/.65-.032))
                end=ms()
                wait(lambda:relay.live["b"]["ms"]>end+210,"read stable course",10)
            assert abs(error())<2.4,(error(),relay.live["b"])
            assert abs((pilots["b"].c.latest["heading"]-relay.live["b"]["yaw"]+180)%360-180)<.3
            print("heading",round(pilots["b"].c.latest["heading"],2),flush=True)
        def depart(n):
            t=pilots[n]
            ack=t.c.key("C")
            record["keys"].append([ms(),n,"key","C",ack.get("message"),ack.get("title")])
            wait(lambda:n in relay.live and not relay.live[n]["dock"] and loc(n)[2]<-54,
                 "leave "+n,41)
            t.c.key("X")
            wait(lambda:relay.live[n]["speed"]<.04,"park "+n,15)

        def shoulder(n,right):
            # Use the player's orbit drag. Point the eye across the approach
            # because a dead-aft camera has its view blocked at the actual pass.
            c=pilots[n].c
            desired=math.radians(-112 if right else 112)
            for _ in range(3):
                arm=c.action("state","look302")["look302"]
                c.deferred.pop("state-%03d.json"%c.ask,None)
                if not arm["external"]:return
                x,y,z=arm["arm"]
                pan=(math.atan2(y,x)-desired+math.pi)%(2*math.pi)-math.pi
                pitch=.24-math.asin(min(1.,max(-1.,z)))
                if abs(pan)<.02 and abs(pitch)<.02:return
                c.action("look",x=min(48.,max(-48.,pan/.025)),y=pitch/.025)

        def meet(leg,remaining,far,stop,exterior):
            # Capture both actual cameras. Ship motion continues during each query.
            mark(leg)
            cutoffs=[(far,"far"),(450,"approach"),(246,"near"),(132,"edge"),
                     (47,"beam"),(-33,"astern"),(-190,"away")]
            if leg=="tail":cutoffs.append((-361,"passed"))
            switched=returned=False
            until=now()+58
            while now()<until:
                start=now()
                sample(leg)
                gap=remaining()
                if cutoffs and gap<=cutoffs[0][0]:
                    photo(leg+"-"+cutoffs.pop(0)[1])
                if not switched and gap<exterior:
                    signal("ab","key","V");switched=True
                    parallel("ab",lambda n:shoulder(n,n=="b" and leg!="nose"))
                # When overtaken, the slower pilot sees the vessel emerge in
                # front. It must not show through the hull before that point.
                if leg=="tail" and switched and not returned and gap<=-245:
                    signal("ab","key","V")
                    returned=True
                if gap<=-stop:break
                time.sleep(max(0,.128-(now()-start)))
            else:raise AssertionError((leg,relay.live))
            brake("ab")
            sample(leg+"-end")
            mark(leg+"-end")
            if switched and not returned:signal("ab","key","V")

        with exit_together() as (one,two),ThreadPoolExecutor(2) as both:
            try:
                a,b=start(one,"a"),start(two,"b")
                assert a.c.settings["programme"]==b.c.settings["programme"]
                record["piers"]=dict(relay.pier)
                assert len(set(relay.pier.values()))==2,relay.pier
                parallel("ab",depart)
                mark("left")
                hold("b","W",2.1)
                wait(lambda:delta(2)<-1620,"build separation",55)
                brake("b")
                turn(180)
                sample("ready")
                # Inbound/outbound, then turn to overtake, then rejoin at right angles.
                hold("ab","W",1.27)
                meet("nose",lambda:-delta(2),920,355,125)
                turn(0)
                signal("ab","down","W")
                time.sleep(.59);signal("a","up","W")
                a.pause(1.4);signal("b","up","W")
                meet("tail",lambda:delta(2),650,493,210)
                # System right is +X for a positive yaw in the shipping client.
                turn(270)
                distance=-delta(2)
                assert distance>510
                hold("b","W",2.)
                wait(lambda:abs(delta(0))>distance*1.08-125,"travel abeam",32)
                brake("b")
                side=-1 if delta(0)<0 else 1
                turn(90 if side<0 else 270)
                hold("a","SpaceBar",3.)
                wait(lambda:abs(delta(1))>35,"vertical spacing")
                hold("ab","W",2.0)
                # Glance through the windshields toward the crossing over the bow.
                parallel("ab",lambda n:pilots[n].c.action("look",x=(1 if n=="a" else -1)*side*12.,y=0.))
                meet("cross",lambda:(side*delta(0)-delta(2))*.5,590,300,152)
                assert all(e["code"]==200 for e in relay.events if e["kind"]=="position")
                assert {row["leg"]for row in record["rows"]} >= {"nose","tail","cross"}
                assert all(any(row["leg"]==leg and all(v["external"]==outside for v in row["views"])
                        for row in record["rows"]) for outside in (False,True) for leg in ("nose","tail","cross"))
                assert all(e["frame"]=="haven" for e in relay.events if "p" in e)
                assert set(relay.connection)=={"a","b"} and not server.seen
            except BaseException:
                authorized(ticket)
                for key,p in pilots.items():
                    if p.c.lastFrame[1]:p.c.save_frame("failure",p.c.lastFrame)
                raise
            finally:
                authorized(ticket)
                if pilots:
                    with relay.lock:
                        store(pilots["a"].c.target/"trial.json",{"observations":record,"events":relay.events[:]})
        for t in pilots.values():checkend(t.c)
        authorized(ticket)
        store(a.c.target/"paired.json",record)
        print("OK",run,len(record["rows"]),flush=True)

if __name__=="__main__":step(*sys.argv[1:])
