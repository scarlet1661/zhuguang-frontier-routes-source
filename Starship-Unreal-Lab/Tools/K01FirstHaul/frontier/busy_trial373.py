"""T0071. Only the existing pre-pin isolated return is resumed.
A human-operated ship is never joined. The second pilot occupies a real
approach on this private loopback service using the public protocol.
"""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,sys,time,uuid
from through_trial import CrewClient,Desk,M,SLOT,OUT,load,store
from district_host import running
from room_entry import district_pilot, initial_renderer
from private_room import surrogate
from liftoff_trial import move_in
from origin_play350 import checkend

H='haven'
def trial(version):
    assert __debug__ and version in ('crossing373','crossing374')
    start=OUT/'profiles/liftoff274-29b5e5'/SLOT
    assert start.resolve()==start
    original=start.read_bytes()
    digest=hashlib.sha256(original).hexdigest()
    assert digest=='573579333d36181de59fd6c7a84d937d79cf1f332033e96e72d6c9ae939cf0be'
    disk=json.loads(load(start)['payload'])
    assert disk['flight']['dock']=='' and not disk['flight'].get('stellar_transfer') and disk['lane_order']=='BR-001'
    run="gates"+version[8:]+"-"+uuid.uuid4().hex[:6]
    print(run,flush=True)
    with TemporaryDirectory(dir=OUT,prefix='gate-') as td,ExitStack() as stack:
        root=Path(td).resolve();rev='test-'+version
        lane,invite=stack.enter_context(running(root/"authority.db","127.0.0.1",rev,local=True))
        def pilot(slot):
            pr,p,prof=stack.enter_context(district_pilot(root,rev,"ZG2-"+invite[4:],str(slot)))
            return pr,p,(prof/"lane-pilot.key").read_text("ascii")
        a,_,other=pilot(1)
        q=move_in(a,other,lane,"02")
        b,port,k=pilot(4)
        this=move_in(b,k,lane,"01")
        this.ship(k,"accept","mine_ore")
        this.ship(k,"load","mine_ore")
        ident=hashlib.sha256(lane.actor(surrogate(k,lane.world)).encode("ascii")).hexdigest()
        assert q.sample(other,0,0,0)["launchReady"]
        assert (q.sample(other,0,120,0) or {'phase':'released'})['phase']=='released'
        s,join=a.handle("/v1/lane/join",dict(quay=1,exitRev=1,returnRev=1,hulls=1),other)
        assert s==200
        seq=0
        def lead(z=None,x=0,dock=''):
            nonlocal seq
            seq+=1
            pos=[x,0,z] if z!=None else [4200,-530,-4200]
            frame=H if z!=None else M
            f=dict(pos=pos,dock=dock,yaw=0,pitch=0)
            pose=dict(visible=not dock,frame=frame,flight=f,pos=pos,speed=0,
                      q=[0,0,0,1],stage="available",serial=1,vessel="kestrel_k01",
                      legDown=bool(dock),apron=[0,0,0,0],approachRev=1)
            status,reply=a.handle("/v1/lane/position",dict(session=join["session"],seq=seq,pose=pose,havenReturn="auto"),other)
            assert status==200
            return reply.get('havenReturn')
        c=CrewClient(version,run,run,720,4,timeout=160,joint_port=port)
        assert not any(c.user.iterdir()) and initial_renderer(c.user)
        target=c.user/SLOT
        assert target.resolve()==target
        target.parent.mkdir(parents=True)
        target.write_bytes(original)
        token=c.user/"lane-pilot.key"
        token.write_text(k,"ascii")
        stack.callback(token.unlink,missing_ok=True)
        arm=Desk(stack.enter_context(c))
        stack.callback(c.deferred.clear)
        events=[]
        def phase():
            with lane.lock:
                v=lane.sessions.get(ident,{})
                f=(v.get('pose')or{}).get('flight',{})
                route=((f.get('stellar_transfer')or{}).get('path')or{}).get('source')or{}
                t=lane.exit.filing(ident,True) or {}
                return dict(pier=v.get('pier'),plan=v.get("planRev"),slot=t.get('slot'),locked=t.get('locked'),
                            arrival=route.get('arrival_fix'),pos=f.get('pos'),sales=lane.db.execute("SELECT count(*) FROM freight_receipts").fetchone()[0])
        def mark(name):
            arm.pause(.18)
            s=c.action("state","quay")
            r=dict(name=name,at=s['time'],server=phase(),dock=s['dock'],units=sum(s['slot']),credits=s['credits'],
                    stage=s['stage'],to=s['to'],words=s.get('words'),options=[i['text']for i in arm.buttons()])
            events.append(r)
            store(c.target/"gates.json",dict(source=digest,rows=events))
            arm.photo(name)
            print(name,r['server'],r['options'][:6],flush=True)
            return r
        def until(test,lifetime=9):
            until=time.monotonic()+lifetime
            while time.monotonic()<until:
                if test():return
                arm.pause(.13)
            raise AssertionError(phase())
        try:
            arm.wait(lambda s:not s["cover"] and s["title"],"entry",70)
            arm.pause(.95);arm.press("继续游戏")
            arm.wait(lambda s:s["started"] and not s["cover"] and s["sit"],"seat",28)
            until(lambda:phase()['slot'] and phase()['plan']==1)
            o=phase()
            assert o['pier']==1 and o['locked']==False
            row=lead()['slot']
            assert lead(lane.exit.fix(row)[2],lane.exit.fix(row)[0])['phase']=='final'
            assert lead(-165)['phase']=='final'
            until(lambda:any(x['text'].startswith("改降") for x in arm.buttons()))
            offer=mark("offer")
            assert offer['stage']=="rendezvous" and offer['units']==12
            arm.click("改降 02")
            until(lambda:phase()['pier']==2)
            swapped=mark("changed")
            targetFix=swapped['server']['slot']
            assert targetFix and targetFix!=o['slot']
            with lane.lock:
                assert not lane.db.execute("SELECT 1 FROM district_home_fix WHERE slot=?",(o['slot'],)).fetchone()
                assert lane.exit.next_fix(1)==o['slot']
            lead(0,dock=H)
            assert not any(x.startswith('改降') for x in swapped['options'])
            if version=='crossing374':
                assert any(v.startswith("导航接管") for v in offer['options'])
                assert any(v.startswith("导航接管") for v in swapped['options'])
                assert any(w=="已改降启明 02"for w in swapped['words'])
                assert not c.latest["move"]
                arm.click("导航接管")
            elif not c.latest["move"]:c.key("C")
            until(lambda:phase()['locked'] and phase()['arrival'],35)
            pin=mark('pin')
            assert pin['server']['slot']==pin['server']['arrival']==targetFix
            assert pin['server']['pier']==2
            for r in events:
                assert (r['credits'],r['units'],r['stage'],r['to'])==(0,12,'rendezvous',H)
                assert not r['server']['sales']
        except BaseException:
            if c.p.poll() is None:mark('failure')
            raise
    checkend(c)
    now=json.loads(load(target)['payload'])
    assert now['flight']['stellar_transfer']['path']['source']['arrival_fix']==targetFix
    assert now['lane_order']=='BR-001' and start.read_bytes()==original and not token.exists()
    print("gate changed, previous shelf free, new route saved",flush=True)
if __name__=='__main__':trial(*sys.argv[1:])
