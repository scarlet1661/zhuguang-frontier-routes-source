"""T0080. One offline cockpit, twelve synthetic K01s on the real local lane.
Frame timing uses the Unreal frame ring. Only the picture pass asks for pixels.
No physical inputs, camera overrides, clock changes or shared saves.
"""
from contextlib import ExitStack,closing
from pathlib import Path
from tempfile import TemporaryDirectory
import math,json,hashlib,sqlite3,sys,time,struct,uuid,statistics
from commons_trial import H,OUT,SLOT,load,store,seat,CrewClient,Desk,running,district_pilot,initial_renderer
from rig import read_u
from native_movie import NativeMovie
from haven_pass import Visitor
from port_replay import heading_q
from watch_trial389 import version
from gpu_load import GpuLoad

def gate(ticket):
    if not __debug__:raise RuntimeError("Assertions required")
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0080',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()



class Pilot410(CrewClient):
    def check(self):
        if time.monotonic()>getattr(self,"next_gate",0):
            try:gate(self.batch)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.next_gate=time.monotonic()+.5
        return super().check()


def setup(stack,root,tag,label,ticket,hz):
    rev='test-'+tag
    lane,invite=stack.enter_context(running(root/'authority.db','127.0.0.1',rev,local=True))
    _,port,home=stack.enter_context(district_pilot(root,rev,'ZG2-'+invite[4:],'1'))
    key=(home/'lane-pilot.key').read_text('ascii')
    c=Pilot410(tag,label,label,720,hz,timeout=390,joint_port=port)
    c.batch=ticket
    assert c.user==c.user.resolve() and not any(c.user.iterdir()) and initial_renderer(c.user)
    dest=c.user/SLOT
    dest.parent.mkdir(parents=True,exist_ok=True)
    assert dest.resolve()==dest
    store(dest,seat(None))
    token=c.user/'lane-pilot.key'
    with token.open('x',encoding='ascii') as stream:stream.write(key)
    stack.callback(token.unlink,missing_ok=True)
    t=Visitor(stack.enter_context(c))
    stack.callback(c.deferred.clear)
    t.wait(lambda a:not a['cover'] and a['title'],'entry',89)
    t.pause(.86)
    t.press('继续游戏')
    t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],'seated',36)
    t.pause(1.2)
    st=c.action('state','quay')
    assert st['dock']==H and st['sit'] and not st['move'] and st['visiting']['shown']==0
    return lane,t,st


def grid(d):
    return [(32.*(j%4-1.5),28.*(j//4-1),-float(d),0)for j in range(12)]


def circle(d):
    # Same optical range to all twelve neighbours. Never change scale.
    return [(x,y, -7.25-math.sqrt(d*d-x*x-(y-1.87)**2),0)for x,y,_,_ in grid(0)]


def mix(a,b,t):
    return a+(b-a)*(.5-.5*math.cos(math.pi*t))


def positions(route,t):
    if route=='fixed':return circle(122)
    if route=='approach':return circle(mix(438,92,t))
    if route=='cross':
        return [(x+mix(-188,188,t),y,-88.,90)for x,y,_,_ in grid(0)]
    if route=='weave':
        # Both real transitions and reversals INSIDE each dead band.
        n,p=math.modf(t*4.)
        lo,hi=((102,180),(180,102),(102,180),(180,102),(102,102))[int(p)]
        return circle(mix(lo,hi,n))
    if route=='edge':
        return circle(122.+5.*math.sin(8.*math.pi*t))
    if route=='turn':return circle(135.+38.*math.cos(4.*math.pi*t))
    if route=='far':
        return circle(364.-42.*math.cos(4.*math.pi*t))
    raise AssertionError(route)


class Convoy:
    def __init__(self,lane):
        self.post=lane.handle
        self.batch=[]
        self.seq=0
        self.times=[]
        for _ in range(12):
            pilot=uuid.uuid4().hex
            code,body=self.post('/v1/lane/join',dict(quay=1,hulls=1,lampRev=1),pilot)
            assert code==200 and body['hulls']==body['lampRev']==1
            self.batch.append((pilot,body['session']))

    def send(self,points,wave=False):
        self.seq+=1
        assert len(points)==len(self.batch)
        start=time.perf_counter()
        for (x,y,z,ang),(pilot,sid) in zip(points,self.batch):
            yaw,q=heading_q(ang)
            pose=dict(visible=True,frame=H,flight=dict(pos=[x,y,z],dock="",yaw=yaw,pitch=0),
                      pos=[42e9+x,1201200000.+y,-9007500000.+z],speed=0.,
                      q=q,stage='available',serial=1,vessel='kestrel_k01',
                      legDown=False,apron=[0,0,0,0],approachRev=1,thrust=0.)
            msg=dict(session=sid,seq=self.seq,pose=pose)
            if wave and (pilot,sid) in self.batch[:2]:msg['hail']=True
            status,res=self.post('/v1/lane/position',msg,pilot)
            if 'hail' in msg:assert res.get('lampReadyMs')==8000,status
            assert status==200,(status,res.get('error'))
        self.times.append(time.perf_counter()-start)


def percent(d,f):
    return sorted(d)[math.ceil(len(d)*f)-1]


def frames(c,lo,hi):
    assert 0<hi-lo<16384,(lo,hi)
    data=[]
    for i in range(lo+1,hi+1):
        row=524288+(i%16384)*32
        assert read_u(c.vm,row+24)==i
        ms=struct.unpack_from('<d',c.vm,row+8)[0]*1000
        data.append(round(ms,3))
    return dict(first=lo+1,n=len(data),median=statistics.median(data),p95=percent(data,.95),
                p99=percent(data,.99),maximum=max(data),over50=sum(t>50 for t in data),bins=data)


def run(n,ticket,mode):
    assert mode in ['prefit','bare','film']
    gate(ticket)
    tag,pin=version(n)
    hz={'prefit':0,'bare':0,'film':12}[mode]
    name='pass'+n+'-'+mode+'-'+uuid.uuid4().hex[:6]
    print(name,pin,flush=True)
    begin=time.monotonic()
    diary=[]
    with TemporaryDirectory(dir=OUT,prefix='traffic-') as td,ExitStack() as stack:
        lane,t,start=setup(stack,Path(td).resolve(),tag,name,ticket,hz)
        c=t.c
        boot=time.monotonic()-begin
        gpu=GpuLoad()
        stack.callback(gpu.close)
        team=Convoy(lane)
        if hz:
            c.encoder=NativeMovie(c.target,hz)
            c.live=True
            stack.callback(setattr,c,'live',False)
        pics={}
        def count():return read_u(c.vm,64)
        def visit():
            s=c.action('state','quay')['visiting']
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return {k:s[k] for k in ('shown','nearCount','middleCount','farCount','detail','boundLights','pooled','cachedLights','heavy','simplified','lastGC','pass410') if k in s}
        def settle(points,initial=False):
            timeout=time.monotonic()+18
            start=time.monotonic()
            acquired=None
            while time.monotonic()<timeout:
                team.send(points)
                t.pause(.19)
                w=visit()
                if w['shown']==w['boundLights']==12:
                    if acquired is None:acquired=time.monotonic()-start
                    if time.monotonic()-start>(1.7 if initial else .79):
                        w['allVisibleBy']=round(acquired,3)
                        return w
            raise AssertionError(w)
        def g():
            d=gpu.sample(c.pid)
            return [d['ownedBusyPercent'],d['externalBusyPercent']]
        def log(key,entry):
            val=[entry['n'],entry['p95'],entry['maximum'],entry['over50']]
            print(key,*val,flush=True)
            diary.append(dict(key=key,**entry))
            store(c.target/'traffic.json',diary)
        g()
        gate(ticket)
        a=count();first=settle(grid(700),True)
        log('first12',dict(**frames(c,a,count()),after=first,gpu=g()))
        if mode!='prefit':
            gate(ticket)
            timeout=time.monotonic()+4.
            while time.monotonic()<timeout:
                team.send(grid(6200))
                t.pause(.17)
                clear=visit()
                if clear['shown']==0 and clear['pooled']==clear['cachedLights']==4:break
            else:raise AssertionError('convoy did not exit the interest area')
            a=count();warm=settle(grid(700),True)
            log('return12',dict(**frames(c,a,count()),before=clear,after=warm,gpu=g()))
        for name0,distance,expect in [('mid',250,1),('near',94,0),('retire',250,1),('far',700,2)]:
            a=count()
            team.send(grid(distance))
            t.pause(.80)
            stat=frames(c,a,count())
            after=visit()
            assert [after[k]for k in ('nearCount','middleCount','farCount')]==[12 if i==expect else 0 for i in range(3)],after
            log(name0,dict(**stat,gpu=g(),after=after))
        loops=1 if mode=='prefit' else 3
        for lap in range(loops):
            for route in ('fixed','approach','cross','weave','edge','far','turn'):
                gate(ticket)
                before=settle(positions(route,0))
                if mode!='prefit':
                    assert before.pop('pass410')['actors']==12,before
                t0=time.perf_counter()
                head=0.
                shot=0
                samples=([.24,.5,.72,.89] if route in ('turn','cross') else [.48,.94])
                a=count()
                dt=8.0
                tick=0.
                seen=[]
                top=0.
                def until(deadline):
                    while True:
                        c.check()
                        now=time.perf_counter()-t0
                        if now>dt+2.:raise TimeoutError((route,lap,now))
                        if now>=deadline:return now
                        time.sleep(min(.009,deadline-now))
                # A wake-up even 1 us early may not advance beyond the last packet.
                for step in range(100):
                    now=until(tick)
                    top=max(top,now-(seen[-1]if seen else 0.))
                    seen.append(now)
                    phase=step/100.
                    team.send(positions(route,phase))
                    if route=='turn' and not step%2:
                        yaw=43.*math.sin(2.*math.pi*phase)
                        c.action('look',x=(yaw-head)/2.2,y=0.)
                        head=yaw
                    if hz and not lap and shot<len(samples) and phase>=samples[shot]:
                        pics[route+str(shot)]=c.lastFrame
                        shot+=1
                    tick=max((step+1)*.08,now+.018)
                now=until(dt)
                data=frames(c,a,count())
                team.send(positions(route,1))
                after=visit()
                assert before['shown']==after['shown']==after['boundLights']==12,after
                log(route+str(lap),dict(**data,gpu=g(),before=before,after=after,
                    packets=len(seen),maxInterval=round(top,4),durationS=round(now,3)))
                if route=='turn':
                    t.face(start['yaw'],start['pitch'],.46)
                if mode!='prefit':
                    p=after['pass410']
                    print(route,p['actors'],p['ticks'],p['blank'],p['unlit'],p['wrongMesh'],p['repeat'],p['pointStep'],p['maxAngle'],flush=True)
                    assert p['ticks']>=20 and p['actors']==12,after
                gate(ticket)
        if hz:
            c.live=False
            for k,frame in pics.items():c.save_frame(k,frame)
        out=c.action('state','quay')
        for key in ('dock','stage','credits','slot','xyz'):assert start[key]==out[key],key
        with lane.lock:assert lane.db.execute('SELECT count(*) FROM freight_receipts').fetchone()[0]==0
        report=dict(boot=round(boot,3),hz=hz,pilots=12,movie=bool(hz),screens=list(pics),session=name,programme=pin,
          entryRevision=tag,submit12P95ms=round(1000*percent(team.times,.95),3))
        gate(ticket)
    gate(ticket)
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout']
    assert end['requested']==end['ack']>0 and (end['videoFrames']>0)==(hz>0)
    report.update(ack=end['ack'],observed=end['videoFrames'],skipped=end['skipped'])
    store(c.target/'traffic-ok.json',report)
    print(name,report,flush=True)

if __name__=='__main__':run(*sys.argv[1:])
