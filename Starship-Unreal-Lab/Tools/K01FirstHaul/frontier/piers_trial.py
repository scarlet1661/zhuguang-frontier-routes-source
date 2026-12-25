"""One UE seat in the centre, independent pilot sessions on both sides.
Use the real home standby save, a private district and real gateway. Short
synthetic approach samples test appearance and gate ownership, not a flight.
"""
from pathlib import Path
from contextlib import ExitStack,contextmanager
from tempfile import TemporaryDirectory
import json,sys,time,uuid,re
from lamps_trial import H,OUT,load,store,move_in,district_pilot,running,heading_q,cockpit,sample
from traffic_support import Contact
from through_trial import M
from port_replay import TRACK,approach,engine

FEATURES=dict(quay=1,hulls=1,exitRev=1,returnRev=1,fixRev=1,lampRev=1,pierRev=1)
JOIN="/v1/lane/join"
POSE="/v1/lane/position"

def enter(s,k,bay):
    code,r=s.handle(JOIN,FEATURES.copy(),k)
    assert code==200 and r.get("homePier")==bay,(code,r.get("error"),r.get("homePier"),bay)
    return r['session']

class Freight(Contact):
    def send(self,k,path,expect=200,**kw):
        if path=='position':
            pose=kw["pose"]
            pose.update(vessel="kestrel_k01",legDown=bool(pose["flight"]["dock"]))
        return super().send(k,path,expect,**kw)

def seat(p,k,lane,bay):
    # This pilot's ore must be a real, unpaid load before loading the UE seat.
    q=Freight();q.g=p;q.seq={k:0};q.session={k:enter(p,k,bay)}
    q.pose(k)
    q.act(k,"empty-from-haven","ballast_clear",serial=1)
    grant=q.pose(k,havenExit=dict(request=1))["havenExit"]
    assert grant['phase']=='granted'
    slot=q.pose(k,"",(0,0,-30),havenExit=dict(grant=grant['grant']))['clearance']['approachSlot']
    q.pose(k,"",(0,0,-100),transfer=True)
    x,y,z=lane.berths.fix(slot)
    landed=q.sample(k,x,y,z)
    assert landed['berth']=='01'
    assert q.sample(k,0,y,z)['locked']
    assert q.sample(k,0,30,landed['offsetZ'])['descent']
    assert q.sample(k,0,0,landed['offsetZ'],M)['phase']=='docked'
    q.ship(k,"accept","mine_ore");q.ship(k,"load","mine_ore")
    # Complete the ore departure before sampling the waiting point at Haven.
    # Otherwise the test carries a stale berth notice from the mine.
    q.sample(k,0,30,landed['offsetZ'])
    assert (q.sample(k,0,120,landed['offsetZ']) or {'phase':'released'})['phase']=='released'
    a=sample()
    start=json.loads(a["payload"])["flight"]
    pulse=report(p,k,enter(p,k,bay))
    pulse(start['pos'][2],stage='rendezvous')
    return a

def report(p,k,session):
    seq=0
    def fix(z,*,yaw=-180.,speed=0.,dock='',stage='available',wave=False,mode=None,thrust=0.):
        nonlocal seq
        seq+=1
        direction,q=heading_q(yaw)
        local=z is not None
        relative=[0,0,z] if local else [4200,-530,-4200]
        where=[42e9,1201200000.,-9007500000.+z] if local else [1.e10,1.e10,1.e10]
        f=dict(pos=relative,dock=dock,yaw=direction,pitch=0.)
        pose=dict(visible=not dock,frame=H if local else M,flight=f,pos=where,
                  speed=speed,q=q,stage=stage,serial=1,vessel="kestrel_k01",
                  legDown=bool(dock),apron=[0,0,0,0],approachRev=1)
        if not dock:pose['thrust']=thrust
        body=dict(session=session,seq=seq,pose=pose)
        if mode:body.update(havenReturn=mode)
        if wave:body['hail']=True
        status,res=p.handle(POSE,body,k)
        assert status==200,(status,res.get('error'))
        return res
    return fix

@contextmanager
def room(version):
    with TemporaryDirectory(dir=OUT,prefix="piers-") as td,ExitStack()as stack:
        root=Path(td).resolve();rev="test-"+version
        s,invite=stack.enter_context(running(root/"world.db","127.0.0.1",rev,local=True))
        def pilot(slot):
            proxy,port,prof=stack.enter_context(district_pilot(root,rev,"ZG2-"+invite[4:],str(slot)))
            return proxy,port,(prof/"lane-pilot.key").read_text("ascii")
        a,_,aKey=pilot(1)
        early=move_in(a,aKey,s,'02')
        enter(a,aKey,1)
        p,port,k=pilot(4)
        source=seat(p,k,s,2)
        c,_,cKey=pilot(3)
        left=report(a,aKey,enter(a,aKey,1))
        right=report(c,cKey,enter(c,cKey,3))
        for sign in (left,right):
            first=sign(None,mode='pin')
            assert first["havenReturn"]["locked"]
        assert len({v[0] for v in s.db.execute("SELECT slot FROM district_home_fix")})==2
        yield s,source,k,port,left,right,stack

def trial(version):
    assert re.fullmatch('crossing[0-9]+',version)
    n="piers"+version[8:]+"-"+uuid.uuid4().hex[:6]
    print(n,flush=True)
    with room(version)as (s,source,k,port,left,right,stack):
        t=cockpit(stack,version,n,port,k,source); c=t.c
        events=[]
        def watch():
            q=c.action("state","quay")
            assert q["xyz"]==[0,0,-215] and sum(q["slot"])==12 and q["stage"]=="rendezvous", (q["xyz"],q["stage"])
            return q["visiting"]
        def photo(label):
            v=watch();events.append(dict(name=label,**v))
            print(label,{i:v.get(i)for i in ('home','sister1','sister2','request1','request2','shown')},flush=True)
            t.photo(label)
            store(c.target/"pass.json",events)
            if int(version[8:])>=300:
                # Check visible hardware, not the intended phase in the network packet.
                lamps=[v['lens1'],v['lens2'],v['lens3']]
                assert v['heads']==3 and all(0<=n<8 for n in lamps),(label,lamps)
                assert lamps[1]==4,(label,'pilot at the stop has no inward permission',lamps)
                if label in ('quiet','settled'):assert lamps==[0,4,0],(label,lamps)
                if label=='port':assert lamps==[1,4,0],(label,lamps)
                if label=='parallel':assert lamps==[1,4,1],(label,lamps)
                if label=='one-left':assert lamps==[0,4,1],(label,lamps)
            return v
        try:
            end=time.monotonic()+15
            while True:
                v=watch()
                if v['home']==2 and 'sister2'in v:break
                assert time.monotonic()<end,v
                t.pause(.25)
            assert v['hasPiers']
            if int(version[8:])>=298:
                assert abs(v['galleryY']-88.)<.005 and abs(v['apronY'])<.005,v
                assert v['edgeParts']==268,v
            t.pause(.68)
            rest=photo('quiet')
            assert rest["sister1"]==rest["sister2"]==0. and rest["shown"]==0,rest
            # Real serverside filing. The server does not receive a request
            # for an animation, door number, time, or an opening fraction.
            fired=[False]*2
            stop=[False]*2
            marks=set()
            then=time.monotonic()
            def update(sign,i,age):
                if age<0 or stop[i]:return
                if age>=TRACK[-1][0]:
                    cmd=sign(0.,dock=H,yaw=0.,mode='auto')
                    assert cmd["pierFlow"][i*2]=="idle"
                    stop[i]=True
                    return
                z,speed,yaw=approach(age)
                reply=sign(z,speed=speed,yaw=yaw,thrust=engine(age),mode="auto")
                assert reply["havenReturn"]["phase"]=="final"
                assert reply["pierFlow"][i*2]=="in"
                assert reply["pierFlow"][1]=="idle"
                fired[i]=True
            log=[]
            while True:
                age=time.monotonic()-then
                # Test the merge and the turn at normal recorded speed.
                # Both pilots join from the recorded position at 146.43 m.
                update(left,0,age);update(right,1,age-3.8)
                v=watch()
                assert v["home"]==2
                p,q=v["sister1"],v["sister2"]
                log.append([round(age,3),p,q,v['request1'],v['request2'],v['shown']])
                assert 0<=p<=1 and 0<=q<=1
                def once(label):
                    if label not in marks:
                        marks.add(label)
                        photo(label)
                if .23<=p<=.79 and not q and not stop[0]:once("half")
                if p>.99 and q==0 and age>=2.9 and not fired[1]:once("port")
                if 1.18<age<1.88:once("inward")
                if 4.84<age<5.59:once("turn")
                if 6.92<age<7.54:once("astern")
                if p>.99 and q>.99 and v['shown']==2 and age>7.8:once("parallel")
                if 14.18<age<14.94:once("brake")
                if p>.99 and q>.99 and 11.34<age<11.94:once("sill")
                if p==0 and q>.99 and not stop[1]:once("one-left")
                if all(stop) and age>TRACK[-1][0]+4.6 and p==q==0 and not v['shown']:
                    once('settled');break
                assert age<TRACK[-1][0]+12,log[-6:]
                t.pause(.045)
            assert marks=={'half','port','inward','turn','astern','parallel','brake','sill','one-left','settled'},marks
            assert all(max(a[1+i] for a in log)==1 for i in (0,1))
            for i in (1,2):
                first=next(j for j,a in enumerate(log) if a[i]==1)
                assert all(a[i]<=b[i]+.002 for a,b in zip(log[:first],log[1:first+1]))
                assert all(a[i]>=b[i]-.002 for a,b in zip(log[first:],log[first+1:]))
            with s.lock:
                assert not s.db.execute('SELECT count(*) FROM freight_receipts').fetchone()[0]
                assert s.db.execute("SELECT count(*) FROM quay_cargo WHERE phase='aboard'").fetchone()[0]==1
            store(c.target/'motion.json',log)
        except BaseException:
            if c.p.poll() is None:t.photo("failure")
            if 'log'in locals():store(c.target/'motion.json',log)
            raise
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['closeTimeout'] and not end['exception']
    store(c.target/'checked.json',dict(ue=1,protocol=2,centre=2,load=12,credits=0,marked=sorted(marks),trajectory="home284"))
if __name__=="__main__":trial(sys.argv[1])
