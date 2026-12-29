"""T0080. The same 12 neighbour feeds, seen from an airborne holding point.
The docked time trial cannot prove a hail is actually visible from the ship.
"""
from lane_trial410 import (H,OUT,Path,uuid,TemporaryDirectory,ExitStack,gate,version,
    initial_renderer,running,district_pilot,heading_q,Convoy,SLOT,store,load,time,
    Pilot410,Visitor,json,math,sys,read_u,frames)
from commons_trial import move_in,M
from lamps_trial import sample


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
    flight=json.loads(checkpoint['payload'])['flight']
    code,info=b.handle('/v1/lane/join',dict(quay=1,hulls=1),key)
    assert code==200
    pose=dict(visible=True,frame=H,flight=flight,pos=[42e9,1201200000.,-9007500215.],
              speed=0.,q=heading_q(-180.)[1],stage="rendezvous",serial=1,vessel="kestrel_k01",
              legDown=False,apron=[0,0,0,0],approachRev=1,thrust=0.)
    code,value=b.handle('/v1/lane/position',dict(session=info["session"],seq=1,pose=pose),key)
    assert code==200,value.get('error')
    c=Pilot410(tag,label,label,720,12,timeout=185,joint_port=port)
    c.batch=batch
    assert c.user.resolve()==c.user and not any(c.user.iterdir()) and initial_renderer(c.user)
    dest=c.user/SLOT
    assert dest.resolve()==dest
    dest.parent.mkdir(parents=True,exist_ok=True)
    store(dest,checkpoint)
    token=c.user/'lane-pilot.key'
    with token.open('x',encoding='ascii')as stream:stream.write(key)
    stack.callback(token.unlink,missing_ok=True)
    t=Visitor(stack.enter_context(c))
    stack.callback(c.deferred.clear)
    t.wait(lambda a:not a['cover'] and a['title'],'entry',84)
    t.pause(.86);t.press('继续游戏')
    t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],'seated',32)
    t.pause(1.2)
    return lane,t


def fan(r=69.):
    return [(x,0.,-215.+r,-180.)for x in (-14.,14.)]+[
      (48.*i,y,54.,-180.)for i in (-2,-1,0,1,2)for y in (-34.,32.)]


def flyby(lane,t,batch):
    from native_movie import NativeMovie
    team=Convoy(lane)
    c=t.c
    # Record elapsed times and counts only, leaving request and reply intact.
    calls=[];base=lane._position
    def trace(pilot,owner,body,*,grouped=False):
        a=time.monotonic()
        response=base(pilot,owner,body,grouped=grouped)
        if body.get('pose',{}).get('flight',{}).get('pos')==[0,0,-215]:
            calls.append((a,time.monotonic()-a,response[0],len(response[1].get('peers',[]))))
        return response
    lane._position=trace
    def scene():
        q=c.action('state','quay')
        assert q['xyz']==[0,0,-215] and not q['move'] and sum(q['slot'])==12
        c.deferred.pop('state-%03d.json'%c.ask,None)
        return q
    def course(f):
        a=2.*math.pi*f
        near=[(sign*25.*math.cos(a),sign*7.+2.,-215.+69.+84.*math.sin(a)**2,-180.+sign*27.*math.sin(a))
              for sign in (-1.,1.)]
        far=[(i*36.,y,-41.-abs(i)*3.,-180.)for y in (-30.,33.) for i in range(-2,3)]
        return near+far
    tick=time.perf_counter()
    while True:
        team.send(course(0.));t.pause(.2)
        view=scene()['visiting']
        if view['lampStatus']==1 and view['shown']==12 and view['pass410']['minimum']==12 and view['pass410']['ticks']>0:break
        assert time.perf_counter()-tick<16,view
    for _ in range(5):
        team.send(course(0.));t.pause(.2)
    c.encoder=NativeMovie(c.target,12)
    c.live=True
    diary=[]
    photos={}
    try:
        for lap in range(3):
            gate(batch)
            t.pause(.26)
            state=scene()
            pulse=state['time']
            lo=read_u(c.vm,64)
            times=[];first=len(calls)
            start=time.perf_counter()
            for j in range(106):
                c.check()
                t.pause(max(.0,start+.08*j-time.perf_counter()))
                if j==105:break
                times.append(time.monotonic())
                team.send(course(j/105.),wave=j==0)
                if not lap and j in [0,6,16,27,39,52,67,78,91]:
                    photos['air'+str(j)]=c.lastFrame
            team.send(course(1.))
            span=frames(c,lo,read_u(c.vm,64))
            q=scene()
            check=q['visiting']['pass410']
            print('flyby',lap,span['n'],span['p95'],check,flush=True)
            responses=calls[first:]
            gaps=lambda samples:[round(b-a,5)for a,b in zip(samples,samples[1:])]
            diary.append(dict(lap=lap,clock=pulse,end=q['time'],span=span,counters=check,
                 poseGaps=gaps(times),uplinkGaps=gaps([a for a,_,_,_ in responses]),
                 replies=[[round(d*1000,3),code,n]for a,d,code,n in responses]))
            store(c.target/'air.json',diary)
    finally:
        lane._position=base
        c.live=False
    for name,frame in photos.items():c.save_frame(name,frame)
    with lane.lock:assert not lane.db.execute('SELECT count(*) FROM freight_receipts').fetchone()[0]


def run(n,batch,mode):
    gate(batch)
    assert mode in ('pair','air')
    tag,pin=version(n)
    name=('lights'if mode=='pair'else'flyby')+n+'-'+uuid.uuid4().hex[:6]
    print(name,pin,flush=True)
    record=[]
    with TemporaryDirectory(dir=OUT,prefix='lamp-test-') as td,ExitStack() as stack:
        lane,t=held(stack,Path(td).resolve(),tag,name,batch)
        if mode=='air':
            flyby(lane,t,batch)
            return
        team=Convoy(lane)
        c=t.c
        def state():
            s=c.action('state','quay')
            assert s['xyz']==[0,0,-215]and sum(s['slot'])==12 and not s['move']
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return s
        stop=time.monotonic()+17
        while True:
            team.send(fan());t.pause(.19)
            start=state()
            w=start['visiting']
            if w['shown']==12 and w['lampStatus']==1 and w['pass410']['minimum']==12 and w['pass410']['ticks']>0:break
            assert time.monotonic()<stop,w
        for lap in range(3):
            gate(batch)
            for _ in range(5):team.send(fan());t.pause(.2)
            ordinary=c.lastFrame
            st=state()
            tick=st['time']
            poses={}
            lo=read_u(c.vm,64)
            team.send(fan(),wave=True)
            begin=time.monotonic()
            while time.monotonic()-begin<2.28:
                c.check()
                team.send(fan())
                t.pause(.037)
                f=c.lastFrame
                for tag0,center in (('signala',.40),('signalb',1.235),('dim',2.06)):
                    gap=abs(f[0]-tick-center)
                    if gap<poses.get(tag0,(.23,))[0]:poses[tag0]=(gap,f)
            span=frames(c,lo,read_u(c.vm,64));end=state()
            print(lap,sorted(poses),end['visiting']['pass410'],flush=True)
            item=dict(lap=lap,frame=span,visible=end['visiting']['pass410'],photos={})
            for key,f in [('ordinary',ordinary)]+[(k,v[1])for k,v in poses.items()]:
                p=c.save_frame(key+str(lap),f)
                item['photos'][p.stem]=round(f[0]-tick,3)
            assert len(poses)==3
            # Keep the scene alive during cooldown. Both targets cross the
            # near boundary twice, with their idle lenses still present.
            while (a:=time.monotonic()-begin)<8.25:
                c.check()
                bump=min(1.,max(0.,(a-2.32)/5.4))
                team.send(fan(69.+95.*math.sin(math.pi*bump)**2))
                t.pause(.064)
            item['change']=state()['visiting']['pass410']
            record.append(item)
            store(c.target/'pair.json',record)
        with lane.lock:assert not lane.db.execute('SELECT COUNT(*) FROM freight_receipts').fetchone()[0]
    gate(batch)
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout']
    assert end['requested']==end['ack']>0 and end['videoFrames']>0
    print(name,len(record),end['ack'],flush=True)

if __name__=='__main__':run(*sys.argv[1:])
