"""T0024. On the local test lane, inspect the actual dashboard on approach.
Synthetic half-laden return, no personal profile, no external connections.
Only the local reply is interrupted. Nothing drives the pose after resume.
"""
from contextlib import ExitStack,closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sqlite3,sys,threading,time,uuid
from commons_trial import H,OUT,SLOT,load,store,CrewClient,running,district_pilot,initial_renderer,move_in,M
from haven_pass import Visitor
from lamps_trial import sample
from port_replay import heading_q
from watch_trial389 import version,envelope


def gate(ticket):
    if not __debug__:raise RuntimeError("Assertions required")
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0024',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


class Pilot411(CrewClient):
    def check(self):
        if time.monotonic()>getattr(self,"next_gate",0):
            try:gate(self.batch)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.next_gate=time.monotonic()+.5
        return super().check()


def held(stack,root,tag,label,batch):
    rev='test-'+tag
    lane,invite=stack.enter_context(running(root/'lane.db','127.0.0.1',rev,local=True))
    def ship(i,pad):
        host,port,home=stack.enter_context(district_pilot(root,rev,'ZG2-'+invite[4:],i))
        key=(home/'lane-pilot.key').read_text('ascii')
        return host,port,key,move_in(host,key,lane,pad)
    _,_,first,lead=ship('1','02')
    b,port,key,rider=ship('4','01')
    for action in ('accept','load'):rider.ship(key,action,'mine_ore')
    # Keep the authority at the same phase as the airborne checkpoint.
    # A prior lamp-only fixture held the last assigned surface pad forever.
    for agent,pilot,z in [(lead,first,0),(rider,key,42)]:
        assert agent.sample(pilot,0,0,z)['launchReady']
        cleared=agent.sample(pilot,0,120,z)
        assert not cleared or cleared['phase']=='released'
        agent.pose(pilot,"",(4200,-530,-4200+z),M,transfer=True)
    with lane.lock:
        assert lane.db.execute("SELECT count(*) FROM lane_voyages WHERE phase='released'").fetchone()[0]==2
    checkpoint=sample()
    data=json.loads(checkpoint['payload'])
    flight=data['flight']
    flight['pos']=[0.,0.,-1320.]
    checkpoint=envelope(checkpoint,data)
    code,info=b.handle('/v1/lane/join',dict(quay=1,hulls=1),key)
    assert code==200
    pose=dict(visible=True,frame=H,flight=flight,pos=[42e9,1201200000.,-9007501320.],
              speed=0.,q=heading_q(-180.)[1],stage="rendezvous",serial=1,vessel="kestrel_k01",
              legDown=False,apron=[0,0,0,0],approachRev=1,thrust=0.)
    code,value=b.handle('/v1/lane/position',dict(session=info["session"],seq=1,pose=pose),key)
    assert code==200,value.get('error')
    c=Pilot411(tag,label,label,1080,10,timeout=185,joint_port=port)
    c.batch=batch
    assert c.user.resolve()==c.user and not any(c.user.iterdir()) and initial_renderer(c.user)
    dest=c.user/SLOT
    assert dest.resolve()==dest
    dest.parent.mkdir(parents=True,exist_ok=True)
    store(dest,checkpoint)
    token=c.user/'lane-pilot.key'
    with token.open('x',encoding='ascii')as stream:stream.write(key)
    stack.callback(token.unlink,missing_ok=True)
    # Match a lost or out-of-date berth acknowledgement. Never grant a permit.
    blackout=threading.Event()
    drops=[]
    original=b.handle
    def request(path,body,credential):
        if path=='/v1/lane/position' and blackout.is_set():
            drops.append(time.monotonic())
            return 503,{'error':'offline'}
        return original(path,body,credential)
    b.handle=request
    stack.callback(setattr,b,'handle',original)
    t=Visitor(stack.enter_context(c))
    stack.callback(c.deferred.clear)
    t.wait(lambda a:not a['cover'] and a['title'],'entry',84)
    t.pause(.86);t.press('继续游戏')
    t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],'seated',32)
    t.pause(1.2)
    return lane,t,blackout,drops


def run(n,batch,mode):
    assert mode=='manual'
    gate(batch)
    tag,pin=version(n)
    name='stopping'+n+'-'+uuid.uuid4().hex[:6]
    print(name,pin,flush=True)
    with TemporaryDirectory(dir=OUT,prefix='halt-test-') as td,ExitStack() as stack:
        lane,t,mute,drops=held(stack,Path(td).resolve(),tag,name,batch)
        c=t.c
        readings=[]
        path=c.target/'stop.json'
        def mark(stage):
            s=c.action('state')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            point={k:s[k] for k in ('time','xyz','dock','heading','move','speed','docking','slot','modeName','navFail')}
            with lane.lock:
                permits=sorted(x[0] for x in lane.db.execute('SELECT phase FROM district_haven'))
            point.update(stage=stage,drops=len(drops),permits=permits)
            readings.append(point)
            print(stage,round(s['xyz'][2],2),round(s['speed'],2),s['modeName'],len(drops),sum(s['slot']),flush=True)
            store(path,readings)
            assert s['sit'] and not s['dock'] and not s['move'] and not s['docking'] and sum(s['slot'])==12
            return point
        def press(sec):
            down=c.action('down','W')
            try:c.wait(lambda s:s['time']>=down['time']+sec,10,'throttle')
            finally:c.action('up','W')
        try:
            a=mark('start')
            assert a['xyz'][2]==-1320 and not a['speed']
            mute.set()
            t.pause(3.6)
            assert drops
            press(1.63)
            c.wait(lambda s:s['xyz'][2]>-790.,16,'coast')
            coast=mark('coast')
            c.image('coast',coast['time']+.05)
            assert 91<coast['speed']<113
            # Ranges are relative to the 72 m sill. Take a frame one third
            # of the way through the driver's one-second response interval.
            v=coast['speed']
            first=72+v*v*1.12/32+v
            c.wait(lambda s:-s['xyz'][2]<first-v*.24,8,'advice')
            hint=mark('hint')
            c.image('hint',hint['time']+.03)
            key=c.key('X')
            mark('braking')
            c.wait(lambda s:s['speed']<.02,14,'stopped by X')
            stop=mark('stopped')
            dist=stop['xyz'][2]-key['xyz'][2]
            # The ack arrives on the first decelerating frame.
            estimated=key['speed']**2*1.12/40
            assert stop['xyz'][2]<-72 and abs(dist-estimated)<.10*estimated,(dist,estimated)
            c.action('down','W')
            try:
                c.wait(lambda s:s['speed']>4.,5,'moving again')
                c.wait(lambda s:s['xyz'][2]>-74 and s['speed']<.1,16,'stopped by port')
                t.pause(.35)
                final=mark('guard')
                c.image('guard',final['time']+.04)
            finally:c.action('up','W')
            closest=max(s['xyz'][2] for s in c.metrics if s.get('sit') and s.get('started') and 'xyz' in s)
            summary=dict(motion=dist,estimated=estimated,key={k:key[k] for k in ('time','xyz','speed')},
                         closest=closest,deny=len(drops),points=readings)
            store(path,summary)
            assert -73.<closest<=-72 and final['speed']<.2 and not final['dock'] and drops
            with lane.lock:assert not lane.db.execute('SELECT COUNT(*) FROM freight_receipts').fetchone()[0]
        except BaseException:
            if c.lastFrame[1]:c.save_frame('failure',c.lastFrame)
            raise
        finally:mute.clear()
    gate(batch)
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout']
    assert end['requested']==end['ack']>0 and end['videoFrames']>0
    print(name,dist,estimated,closest,end['ack'],flush=True)


if __name__=='__main__':run(*sys.argv[1:])
