"""T0087 Two local Unreal processes, one loopback lane. No OS input or player files."""
import json, sys, uuid, sqlite3, time, threading, shutil
from pathlib import Path
from contextlib import closing, ExitStack, contextmanager
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from joint_play import Desk, QuayTrial, ThreadingHTTPServer, FreightLane
from bay_trial306 import Cockpit, OUT, SLOT, load
from origin_play350 import checkend
from isolate import store
from rig import now, put

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0087',)]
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
    """Read-only telemetry except for dropping a single pilot's transport."""
    def __init__(self, lane):
        self.started=now()
        self.forward=lane.handle
        self.keys={}
        self.connection={}
        self.block=set()
        self.events=[]
        self.lock=threading.RLock()

    def handle(self,path,body,credential):
        with self.lock:
            name=self.keys.setdefault(credential,"ab"[len(self.keys)] if len(self.keys)<2 else "?")
            if name in self.block:
                return 503,{"error":"trial-offline"}
            if self.connection.get(name)=="expire" and path.endswith("position"):
                return 410,{"error":"trial-rejoin"}
            code,reply=self.forward(path,body,credential)
            item={"pilot":name,"ms":int((now()-self.started)*1000),"code":code,"kind":path.rsplit("/",1)[-1]}
            if code==200 and item["kind"]=="join":
                self.connection[name]="ok"
            if code==200 and "helmSeat" in reply:
                r=reply["helmSeat"]
                # Keep only role, observable attitude and the input round trip.
                item.update(phase=r["phase"],steering=r.get("steering"),captain=r.get("captain"),
                            op=body["helmSeat"].get("act"),applied=r.get("controls"),
                            sent=body["helmSeat"].get("controls"),serial=reply["seq"],batch=r.get("batch"))
                if "gauge" in r:item["gauge"]=r["gauge"]
                if "eye" in r:item["eye"]=r["eye"]
                if "angle" in r:item["yaw"]=r["angle"]
                if "ship" in r:item["ship"]=r["ship"]
            if code!=200:item["error"]=reply.get("error")
            self.events.append(item)
            return code,reply


def step(n,ticket,mode):
    assert mode=="pair"
    authorized(ticket)
    tag="crossing"+n
    run="helm"+n+"-"+uuid.uuid4().hex[:7]
    print(run,flush=True)
    pilots={}
    record={"build":tag,"run":run,"mode":"two local Unreal clients, automated input, loopback relay"}
    with TemporaryDirectory(dir=OUT,prefix="crew-pair-") as td,ExitStack() as services:
        server=services.enter_context(ThreadingHTTPServer(("127.0.0.1",0),QuayTrial))
        server.seen=[];server.lose=None
        lane=server.lane=FreightLane(Path(td)/"basin.db",joint=True)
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

        def role(name,phase,controls=False):
            last=next((v for v in reversed(relay.events) if v["pilot"]==name and "phase" in v),{})
            return last.get("phase")==phase and (not controls or any(last.get("applied") or []))

        def link(phase):
            wait(lambda:role("a",phase) and role("b",phase),phase)
            print(phase,flush=True)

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

        def start(stack,name):
            pump()
            label=run+name
            c=Run(tag,label,label,720,5,timeout=318,joint_port=server.server_port)
            c.ticket=ticket
            assert not any(c.user.iterdir())
            dest=c.user/SLOT
            assert dest.resolve()==dest
            base=OUT/"profiles"/("press320-5d7d12" if name=="a" else "co205-d6d3f8a")/SLOT
            # Unmodified result of the preceding offscreen cart return, when available.
            settled=OUT/"profiles/helm420-a6eaeeda"/SLOT
            if name=="a" and settled.is_file():
                assert load(settled)["payload"]==load(base)["payload"] and "handling" not in load(settled)
                base=settled
            state=json.loads(load(base)["payload"])
            assert "district" not in state["economy"] and base.resolve()==base
            assert state["crew_view"]["seated"] and state["credits"]==0 and not state.get("lane_order")
            assert state["flight"]["dock"]=="haven" and state["loaded"]==(3 if name=="a" else 0)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(base,dest)
            stack.callback((c.user/"lane-pilot.key").unlink,missing_ok=True)
            t=Desk(stack.enter_context(c))
            stack.callback(c.deferred.clear)
            pilots[name]=t
            t.wait(lambda a:not a["cover"] and a["title"],"entry",86)
            t.pause(.7);t.press("继续游戏")
            t.wait(lambda a:a["started"] and not a["cover"] and a["sit"],"helm",30)
            wait(lambda:relay.connection.get(name)=="ok","login "+name,10)
            t.pause(.95)
            print(name,"online",flush=True)
            return t

        def rejoin(p):
            begin=len(relay.events)
            relay.block.add(p)
            time.sleep(2.6)
            relay.connection[p]="expire";relay.block.remove(p)
            wait(lambda:relay.connection[p]=="ok","rejoin "+p,11)
            with lane.lock:assert not lane.seat.pairs
            assert [v["pilot"] for v in relay.events[begin:] if v["kind"]=="join"]==[p]
            print("reconnected",p,flush=True)

        def sample(t,key):
            state=t.c.action("state")
            row={k:state[k] for k in ("flightPort","stage","credits","speed","heading","xyz","sit","move","message")}
            row.update({k:state[k] for k in ("slot","mode","modeName","gear","retract")})
            row["actions"]=[b["text"] for b in state["menu"] if b["on"]][:14]
            record[key]=row
            row["loaded"]=state["data"]["loaded"]
            row["secured"]=state["data"]["secured"]
            assert row["credits"]==0 and row["loaded"]==(3 if t is pilots["a"] else 0)
            if t is pilots["a"]:assert row["secured"] and row["slot"]==[8,4,0,0,0]
            else:assert not any(row["slot"])
            return row

        def degrees(lhs,rhs):
            return abs((lhs["heading"]-rhs["heading"]+180)%360-180)

        def launch(t,key,min_distance):
            # Command C returns before ramp stow; require motion, not a flag change.
            t.c.key("C")
            t.wait(lambda s:not s["flightPort"] and s["speed"]>2 and
                   max(abs(x) for x in s["xyz"])>min_distance,key+" clear of ramp",35)
            sample(t,key+"-moving")
            t.c.key("X")
            t.wait(lambda s:s["speed"]<.03 and not s["move"],key+" stopped",15)
            sample(t,key+"-stop")

        with exit_together() as (one,two):
            try:
                a,b=start(one,"a"),start(two,"b")
                assert a.c.settings["programme"]==b.c.settings["programme"]
                a.wait(lambda s:not s["busy"] and s["slot"]==[8,4,0,0,0],"cart parked, cargo secured",85)
                sample(a,"initial");sample(b,"other")
                a.press("同船");a.press("开放我的副驾")
                b.press("同船");b.press("加入")
                link("request");a.press("同意上船")
                link("crew")
                b.wait(lambda s:s["modeName"]=="船主操纵","visitor display",8)
                a.photo("owner");b.photo("aboard")
                b.press("收起",delay=.2)
                a.press("收起同船",delay=.2)
                b.c.key("C")
                assert sample(b,"refuse")["flightPort"]=="haven"
                launch(a,"outbound",36)
                a.press("同船");a.press("交给副驾")
                link("pilot")
                # Control is not armed until the actual guest sends centered axes.
                wait(lambda:any(e.get("sent")==[0]*6 and e.get("steering") and e["pilot"]=="b"
                                for e in relay.events),"guest controls centered",9)
                b.wait(lambda s:s["modeName"]=="副驾操纵" and s["mode"]=="manual","pilot display",8)
                b.photo("at-wheel")
                initial=sample(a,"grant")
                a.c.action("down","D")
                a.pause(.42);a.c.action("up","D")
                blocked=sample(a,"ignored")
                assert degrees(blocked,initial)<.02,(initial,blocked)
                b.c.action("down","A")
                wait(lambda:role("a","pilot",True),"pilot input at owner")
                a.pause(.64)
                turn=sample(a,"turn");sight=sample(b,"sight")
                assert sight["flightPort"]=="haven" and not turn["flightPort"]
                assert degrees(turn,blocked)>.1,(turn,blocked)
                # The guest is still holding the turn when the captain brakes.
                requesting=len(relay.events)
                a.c.key("X")
                link("crew")
                cut=len(relay.events)
                b.pause(.48);b.c.action("up","A")
                stop=sample(a,"revoke")
                a.pause(.6)
                final=sample(a,"held")
                assert degrees(stop,final)<.04,(stop,final)
                assert not any(row.get("applied") for row in relay.events[cut:])
                assert any(r.get("phase")=="crew" and r["pilot"]=="b" and not r["steering"]
                           for r in relay.events[requesting:])
                b.wait(lambda s:s["modeName"]=="船主操纵" and degrees(s,final)<.08,
                       "confirm the guest has seen revocation",8)
                passenger=sample(b,"instruments")
                assert degrees(passenger,final)<.08,(passenger,final)
                assert passenger["flightPort"]=="haven" and passenger["mode"]=="manual"
                gauges=[q for q in relay.events if q.get("gauge")]
                assert gauges and all(q["pilot"]=="b" and not q["captain"] and
                    q["gauge"]==[8,8,4,8,0,0,0,8,0,0] for q in gauges),gauges[-1:]
                record["matchedMeters"]=len(gauges)
                b.photo("revoked");a.photo("restored")
                a.press("交给副驾")
                link("pilot")
                b.wait(lambda s:s["modeName"]=="副驾操纵","second grant delivered",8)
                rejoin("b")
                b.wait(lambda s:s["flightPort"]=="haven" and s["mode"]=="docked","own cockpit restored",12)
                assert sample(b,"returned")["flightPort"]=="haven"
                rejoin("a")
                a.pause(.8)
                launch(b,"independent",5)
                for t,label in [(a,"solo-a"),(b,"solo-b")]:
                    prior=sample(t,label+"-start")
                    t.c.action("down","D");t.pause(.57);t.c.action("up","D")
                    current=sample(t,label)
                    assert not current["flightPort"] and degrees(prior,current)>.1
                a.photo("alone");b.photo("alone")
                with lane.lock:
                    assert not lane.seat.pairs
                    assert not lane.db.execute("select count(*) from freight_receipts").fetchone()[0]
                assert not server.seen and set(relay.connection)=={"a","b"}
                remote=[r for r in relay.events if r.get("phase")=="pilot" and r.get("applied") and any(r["applied"])]
                assert remote
                for item in remote:
                    assert item["captain"] and not item["steering"] and item["pilot"]=="a"
                    assert any(other.get("serial")==item["batch"] and other["pilot"]=="b"
                               and other.get("sent")==item["applied"] and other.get("ship")==item["ship"]
                               for other in relay.events)
                record["applied"]=len(remote)
                record["pairShipCount"]=len({x["ship"] for x in relay.events if "ship" in x})
                assert record["pairShipCount"]==1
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
        print("OK",run,record["applied"],flush=True)


if __name__=="__main__":step(*sys.argv[1:])
