"""Same 91 m synthetic 269 checkpoint in the shared sector, not a private room.
Break the lane after the hard approach lock. Two real protocol pilots challenge
the berth on restart. The original 269 private 24 m test remains separate.
"""
from contextlib import ExitStack,closing
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,math,sqlite3,sys,time,uuid
from through_trial import CrewClient,Desk,Market,M,SLOT,store,load,OUT,at_berth
from rack_play import PAD
from mixed_check import envelope
from district_host import running
import private_room as rooms

LAB=Path(__file__).resolve().parents[3]

def guard(ticket):
    with closing(sqlite3.connect((LAB/'Automation/HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0077',)]
    assert not (OUT.parents[1]/'stop-shipping').exists()


def arrive(stack,invite,rev,loaded):
    visitor=stack.enter_context(rooms.visiting(invite,rev,local=True,district=True))
    pilot=uuid.uuid4().hex
    visitor.hello(pilot)
    m=Market()
    m.g=visitor;m.seq={};m.session={}
    m.connect(pilot);m.pose(pilot)
    if loaded:
        for kind in ("accept","load"):m.ship(pilot,kind)
    else:
        m.act(pilot,"visit-stone","ballast_clear",serial=1)
    m.pose(pilot,"",(0,0,-30));m.pose(pilot,"",(0,0,-100),transfer=True)
    grant=m.drop(pilot,180,120)["clearance"]
    return visitor,pilot,grant


def run(number,ticket,mode):
    assert __debug__ and mode=="all" and int(number)>=398
    guard(ticket)
    files=lambda:{f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in (LAB/"Server").glob("*.py")}
    initial=files()
    version="crossing"+number
    rev="air-"+version
    name="shelter"+number+"-"+uuid.uuid4().hex[:6]
    print(name,flush=True)
    with TemporaryDirectory(dir=OUT,prefix="berths-")as tmp,ExitStack()as stack:
        host=stack.enter_context(ExitStack())
        def launch():
            guard(ticket)
            return host.enter_context(running(Path(tmp)/"world.sqlite","127.0.0.1",rev,local=True))
        lane,invite=launch()
        visitor,pilot,grant=arrive(stack,invite,rev,True)
        assert grant["phase"]=="assigned" and grant["berth"]=="02"
        port=stack.enter_context(rooms.pilot(visitor,pilot))
        c=CrewClient(version,name,name,720,3,timeout=185,joint_port=port)
        assert not any(c.user.iterdir()) and (c.user/SLOT).resolve()==c.user/SLOT
        (c.user/SLOT).parent.mkdir(parents=True)
        save=at_berth(False)
        state=json.loads(save["payload"])
        state["flight"]["pos"]=[PAD[0],PAD[1]+91.,PAD[2]]
        store(c.user/SLOT,envelope(save,state))
        key=c.user/"lane-pilot.key"
        key.write_text(pilot,"ascii");stack.callback(key.unlink,missing_ok=True)
        action=c.action
        def watch(*a,**kw):
            guard(ticket)
            return action(*a,**kw)
        c.action=watch
        t=Desk(stack.enter_context(c))
        t.wait(lambda b:not b['cover'] and b['title'],'entry',65)
        t.pause(.9);t.press("继续游戏")
        t.wait(lambda b:b['started'] and not b['cover'] and b['sit'],'helm',28)
        t.pause(1.1)
        frames=[];marks={}
        def frame():
            b=c.action("state")
            c.deferred.pop("state-%03d.json"%c.ask,None)
            assert b["stage"]=="rendezvous" and sum(b["slot"])==8 and b["credits"]==0
            s=dict(t=round(b["time"],4),link=visitor.link,dock=b["dock"],speed=round(b["speed"],3),
                   distance=round(math.dist(b["xyz"],PAD),4),note=b["nav"])
            frames.append(s)
            c.deferred["flight.json"]=dict(frames=frames,marks=marks)
            return s
        def until(pred,limit=23):
            end=time.monotonic()+limit
            while True:
                p=frame()
                if pred(p):return p
                assert time.monotonic()<end,p
                t.pause(.044)
        def mark(tag,pic=False):
            p=frame();marks[tag]=len(frames)-1
            print(tag,p["link"],p["distance"],p["speed"],p["note"][:23],flush=True)
            if pic:t.photo(tag)
            return p
        start=mark("initial")
        assert not start["dock"] and start["link"]=="UP" and abs(start["distance"]-91.)<.01
        c.key("C");until(lambda p:p["distance"]<75)
        begin=mark("begin")
        assert visitor.inspect_pad()["state"]=="final"
        host.close()
        away=until(lambda p:p["link"]=="DOWN")
        stop=until(lambda p:p["speed"]==0 and "悬停" in p["note"])
        assert not stop["dock"] and 60<stop["distance"]<=begin["distance"]
        assert abs(away["distance"]-stop["distance"])<1.6
        t.pause(1.3);hold=mark("outage",True)
        assert hold["link"]=="DOWN" and not hold["dock"] and hold["speed"]==0
        assert abs(stop["distance"]-hold["distance"])<.005
        lane,new=launch()
        with lane.lock:
            pose,=lane.db.execute("SELECT pose FROM pilots").fetchall()
            flight=json.loads(pose[0])["flight"]
            checkpoint=math.dist(flight["pos"],PAD)
            assert 60<checkpoint<93 and not flight.get("dock")
            assert lane.db.execute("SELECT count(*) FROM lane_descent").fetchone()==(0,)
        _,_,other=arrive(stack,new,rev,False)
        _,_,last=arrive(stack,new,rev,False)
        assert other["berth"]=="01" and last["phase"]=="approach" and last["queue"]==1
        assert visitor.reconnect("ZG2-"+new[4:])
        assert visitor.inspect_pad()["state"] in ("final","held")
        until(lambda p:p["link"]=="UP" and p["speed"]>.05)
        t.pause(.63)
        resumed=mark("resume",True)
        assert resumed["speed"]>.05 and not resumed["dock"]
        c.key("X")
        until(lambda p:p["speed"]==0)
        brake=mark("brake",True)
        assert not brake["dock"]
        t.pause(.65)
        assert abs(mark("stopped")["distance"]-brake["distance"])<.02
        c.key("C");until(lambda p:p["dock"],limit=52)
        t.pause(.7)
        land=mark("docked",True)
        assert land["dock"]==M and land["distance"]<1.
        with lane.lock:
            assert lane.db.execute("SELECT count(*),count(distinct berth) FROM lane_voyages "
                                   "WHERE phase in ('assigned','docked')").fetchone()==(2,2)
            assert lane.db.execute("SELECT phase,posted FROM quay_cargo").fetchall()==[("aboard",0)]
            assert not lane.db.execute("SELECT count(*) FROM freight_receipts").fetchone()[0]
            assert len(lane.sessions)==3
            assert lane.db.execute("SELECT phase,berth FROM lane_voyages WHERE voyage=?",
                                   (grant["voyage"],)).fetchall()==[('docked','02')]
        rewind=max(b["distance"]-a["distance"] for a,b in zip(frames,frames[1:]))
        assert rewind<.15,rewind
        assert not any(q["speed"]>0 and ("悬停" in q["note"] or "等待石脊" in q["note"]) for q in frames)
        assert "悬停" in hold["note"] and 0<=checkpoint-hold["distance"]<4
        guard(ticket);assert files()==initial
        c.deferred["air-check.json"]=dict(loopback=True,synthetic_start=True,client=True,berth="02",
            competitors=[other["berth"],last["phase"]],count=len(frames),maxBackward=rewind,oldServerPose=checkpoint,
            stopped=hold["distance"],held=8,credited=0,inputs=initial)
    end=load(OUT/'tests'/name/'end.json')
    assert not end["closeTimeout"] and not end["exception"] and end["exit"]==0,end
    print("shared rejoin",rewind,hold["distance"],flush=True)


if __name__=="__main__":run(*sys.argv[1:])
