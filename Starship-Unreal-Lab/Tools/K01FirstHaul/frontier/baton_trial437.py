"""T0074. Read the actual project tab in both ports. Only use disposable districts.
One UE observer per checkpoint. Do not count the synthetic setup as a flown route.
"""
from contextlib import closing,ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets
import sqlite3
import sys
import uuid
import time
sys.path[:0]=[str(Path(__file__).resolve().parents[3]/"Server"),str(Path(__file__).resolve().parents[2]/"SharedFreightLane")]
from test_baton import World, A,B,C,H,M,SHIFT,RATE
from arrivals_trial434 import Run, OUT, version
from watch_trial389 import Cockpit, flat
from private_room import service,invitation
from district_host import DistrictHost,Residents
from district_trial import SLOT,store
from commons_trial import seat,initial_renderer,Desk
from traffic_support import Contact
from room_entry import district_pilot
from origin_play350 import checkend


def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0074',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Viewer(Run):
    def check(self):
        if time.monotonic()>=getattr(self,"pause_at",0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.pause_at=time.monotonic()+.7
        Cockpit.check(self)


def enter_pad(proxy,k,lane):
    q=Contact()
    q.g=proxy;q.seq={};q.session={}
    q.connect(k);q.pose(k)
    q.act(k,"empty-from-haven","ballast_clear",serial=1)
    slot=q.pose(k,"",(0,0,-30))["clearance"]["approachSlot"]
    q.pose(k,"",(0,0,-100),transfer=True)
    x,y,z=lane.berths.fix(slot)
    grant=q.sample(k,x,y,z)
    assert grant.get("berth") in ("01","02"),grant
    assert q.sample(k,0,y,z)["locked"]
    b=grant["offsetZ"]
    assert q.sample(k,0,30,b)["descent"]
    assert q.sample(k,0,0,b,M)["phase"]=="docked"
    return q,grant["berth"]


def setup(stack,root,version,mode):
    w=World().start()
    stack.callback(w.doCleanups)
    if mode=="mill":
        # One odd delivery. The fifth unit is visible but not machinable yet.
        w.fly_empty(A,B)
        w.drill(A,1,7)
        w.ballast_home(A)
        w.fly_empty(C)
        assert w.haul(C)==5
        w.mill(A,4)
        w.stay(1,A)
        assert w.totals()[:3]==(5,5,4)
        w.ballast_home(B)
    # Reopening forgets the make-believe crews' live sessions but keeps the real ledger.
    w.restart()
    key=secrets.token_bytes(24)
    ip="127.0.0.1"
    rev="test-"+version
    where=stack.enter_context(service(DistrictHost(ip,Residents(w.g),key,rev)))
    invite=invitation(ip,where,key)
    peer,port,profile=stack.enter_context(district_pilot(root,rev,"ZG2-"+invite[4:],"1"))
    person=(profile/"lane-pilot.key").read_text("ascii")
    berth=None
    if mode=="stone":
        boat,berth=enter_pad(peer,person,w.g)
        boat.ship(person,"accept","mine_ore")
    return w,port,person,seat(berth)


def other_shifts(w):
    # The other three pilots keep working while a fourth watches in the game.
    w.fly_empty(B)
    assert w.pick(B,19)==19
    w.ballast_home(B)
    for n in (12,7):
        w.fly_empty(C)
        assert w.haul(C)==n
    for who,count in [(A,12),(A,2),(B,4),(A,1)]:
        w.stand(who)
        w.mill(who,count)
        w.stay((count+3)//4,who)
    assert w.totals()==(24,24,23,30,None)


def run(n,ticket,mode):
    authorized(ticket)
    assert n=="437" and mode in ("mill","stone")
    tag,h=version(n)
    label=mode+n+"-"+uuid.uuid4().hex[:6]
    print(label,h,flush=True)
    Viewer.ticket=ticket
    with TemporaryDirectory(dir=OUT,prefix="baton-test-")as tmp,ExitStack()as stack:
        w,port,person,save=setup(stack,Path(tmp).resolve(),tag,mode)
        authorized(ticket)
        c=Viewer(tag,label,label,720,4,timeout=160,joint_port=port)
        assert c.user.resolve()==c.user and c.user.parent==OUT/"profiles" and not any(c.user.iterdir())
        assert initial_renderer(c.user)
        p=c.user/SLOT
        p.parent.mkdir(exist_ok=True,parents=True)
        assert p.resolve()==p and not p.exists()
        store(p,save)
        k=c.user/"lane-pilot.key"
        with k.open("x",encoding="ascii")as f:f.write(person)
        stack.callback(k.unlink,missing_ok=True)
        info=dict(tag=tag,programme=h,mode=mode,observer=1,human=0,simulated_clock=True,seen={})
        authorized(ticket)
        with c:
            assert c.settings["programme"]==h and not c.settings["screenCaptured"] and not c.settings["osInput"]
            c.deferred["baton.json"]=info
            t=Desk(c)
            def read(name,pred,words=(),shot=False):
                until=time.monotonic()+15
                while True:
                    s=c.action("state","quay")
                    b=s.get("quay")or{}
                    a=b.get("baton")or{}
                    text=flat(s)
                    if a and pred(a) and all(x in text for x in words):break
                    if time.monotonic()>until:
                        raise AssertionError((name,a.get("mine"),a.get("picked"),text[-312:]))
                    t.pause(.23)
                info["seen"][name]=dict(work=a,words=text,port=b["port"],capacity=b["ore" if mode=="mill" else "parts"]["capacity"])
                if shot:t.photo(name)
                print(name,a["picked"],a["hauled"],a["milled"],a["mine"],flush=True)
                return a
            def advance(n):
                with w.g.lock:w.now+=n
            try:
                t.wait(lambda s:s["title"]and not s["cover"],"entry",69)
                t.pause(.9);t.press("继续游戏")
                t.wait(lambda s:s["started"]and not s["cover"]and s["sit"],"resume",38)
                t.pause(1.7)
                t.press("靠港")
                t.press("联营货栈")
                t.read(lambda b:b["port"]==(H if mode=="mill" else M) and b.get("baton"))
                t.click("共建",exact=True)
                t.click("原料架",exact=True)
                if mode=="mill":
                    read("wait",lambda a:a["hauled"]==5 and a["milled"]==4 and a.get("bench")==0,
                         ("还差1U","再到1U可开工"),True)
                    assert not any(x["text"].startswith("认领工位")for x in t.buttons())
                    authorized(ticket)
                    other_shifts(w)
                    root=read("slot",lambda a:a.get("bench")==1 and a["milled"]==23,
                              ("运矿","制件","合制1U","认领工位1U"),True)
                    assert root["mine"]["paid"]==0
                    t.click("认领工位")
                    read("working",lambda a:a.get("running")==1 and a["mine"]["paid"]==0,("让出工位",))
                    advance(SHIFT)
                    built=read("built",lambda a:a["online"] and a["milled"]==24,("已投用","已建成"),True)
                    assert built["mine"]==dict(mill=1,haul=0,pick=0,paid=RATE["mill"])
                    assert info["seen"]["built"]["capacity"]-info["seen"]["slot"]["capacity"]==12
                    with w.g.lock:
                        assert w.totals()[:4]==(24,24,24,0)
                else:
                    t.click("B03",exact=True)
                    start=read("survey",lambda a:a["picked"]==0,("钻位04","取芯"))
                    assert "haul" not in start
                    t.click("取芯")
                    active=read("sampling",lambda a:a["rigs"][1].get("held")=="mine",("取芯中",))
                    row,=active["rigs"][1]["cores"]
                    assert row["line"]==4 and "metal" not in row
                    advance(90)
                    offer=read("core",lambda a:a["picked"]==4 and "haul" in a,("留给原料架",),True)
                    assert offer["mine"]["paid"]==4*RATE["pick"] and offer["haul"]["units"]==4
                    t.click("留给原料架")
                    claimed=read("aboard",lambda a:a["coming"]==4,("让出认领",))
                    assert not claimed["hauled"] and not claimed["milled"] and not claimed["mine"]["haul"]
                c.drain()
            except Exception:
                authorized(ticket)
                t.photo("failure")
                raise
            finally:
                for name in list(c.deferred):
                    if name.startswith("state-"):del c.deferred[name]
        authorized(ticket)
        checkend(c)
        print("OK",label,flush=True)


if __name__=="__main__":run(*sys.argv[1:])
