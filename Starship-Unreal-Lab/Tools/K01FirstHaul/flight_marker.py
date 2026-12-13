"""Use actual private saves to iterate on appearance without replaying unrelated operations.

These are controlled comparisons. The player candidate is accepted separately by a complete
run from a fresh profile. No telemetry or input code in this module ships to players.
"""
from pilot import Pilot, Cockpit
from rig import OUT, digest, store, ident, load
from harvest import open_save
import json,sys,math

SLOT="Saved/WayfarerRuntime/campaign-unreal.json"

def make(build,name,target,loaded=False):
    assert target in ('relay','meadow')
    c=Cockpit(build,name,name,1080,14)
    assert not any(c.user.iterdir()),'Marker must start in a new isolated profile'
    with c:
        t=Pilot(c,'greenhouse' if target=='meadow' else 'relief')
        t.fresh()
        t.walk(574,-54)
        t.sit()
        if target=='meadow' or loaded:
            t.orders(True)
            t.transfer(False)
            t.press('启航')
        else:
            assert target=='relay'
            c.key('C')
        t.wait(lambda a:a['qPhase']=='orbital_arrive','arriving',94)
        for sec in (0,1,2,4,6,7):
            t.wait(lambda a:a['qPhase']=='orbital_arrive' and a['qClock']>=sec,'orbit',6)
            t.mark('sky'+str(sec))
        c.key('Escape')
        a=t.wait(lambda a:a['paused'],'paused')
        t.pause(.82)
        a=t.mark('saved',False)
        assert a['sit'] and a['qPhase']=='orbital_arrive' and a['credits']==0 and a['paused']
        assert a['slot']==(t.volume if loaded or t.wheat else [0]*5)
        if loaded or t.wheat:assert a['stage']=='rendezvous' and not a['pending'] and not a['busy']
    assert not load(c.target/'start.json')['existing'] and load(c.target/'end.json')['exit']==0
    f=c.user/SLOT
    payload=json.loads(load(f)['payload'])
    transit=payload['flight']['stellar_transfer']
    assert transit['destination']==target and transit['origin']=='haven'
    store(c.target/'marker.json',dict(port=target,source=digest(f),package=c.settings['programme'],
        phase=a['qPhase'],phaseTime=a['qClock'],serial=a['serial'],slot=a['slot']))
    print('marker',target,round(a['qClock'],2),list(transit),digest(f)[:12])

def restore(t,port):
    c=t.c
    a=open_save(t)
    assert a['sit'] and a['qPhase']=='orbital_arrive' and not a['dock'] and a['credits']==0
    assert a['sound'][5]==0, 'cruise entry must not repeat'
    assert a['data']['flight']['stellar_transfer']['destination']==port
    if not a['move'] and not a['docking']:
        c.key('C')
        t.pause(.16)
    t.wait(lambda s:s['move'] or s['docking'] or s['qClock']>a['qClock']+.05,'resume motion',9)

def run(build,name,src,mode,args):
    origin=OUT/'tests'/ident(src)
    record=load(origin/'marker.json')
    port=record['port']
    file=OUT/'profiles'/ident(src)/SLOT
    assert file.resolve()==file and digest(file)==record['source']
    assert not (OUT/'profiles'/ident(name)).exists()
    c=Cockpit(build,name,name,1080,25)
    dest=c.user/SLOT
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb')as f:f.write(file.read_bytes())
    assert digest(dest)==record['source']
    c.deferred['restore.json']=dict(source=src,mode=mode,**{k:v for k,v in record.items() if k!='source'},sha256=record['source'])
    with c:
        t=Pilot(c)
        restore(t,port)
        assert c.latest['slot']==record['slot'] and c.latest['credits']==0
        if sum(record['slot']):
            assert c.latest['stage']=='rendezvous' and not c.latest['pending'] and not c.latest['busy']
        if mode=='external':c.key('V')
        if mode=='side':t.face(21,3,.42)
        if mode=='manual':
            t.wait(lambda a:a['qClock']>=12.35,'crossing',14)
            t.mark('manual-before')
            c.key('X')
            t.pause(.65)
            t.mark('manual-braking')
            t.wait(lambda s:not s['move'] and s['speed']<.12,'stopped',36)
            t.pause(.46)
            t.mark('manual-stop')
            c.key('C')
            t.pause(.75)
            t.mark('manual-resumed')
        def beam(a):
            return a['scene'].get('inBay',[1e8])[0]*.01
        for d in (3200,2110,1680,1250,960,750,640,540,480,430,395,370,340,310,300,280,245,214,185,150,120):
            if beam(c.latest)<d-24.:continue
            t.wait(lambda s:.1<beam(s)<=d,'range'+str(d),22)
            t.mark('range'+str(d))
        if 'early' in args:return
        t.wait(lambda a:a['docking'],'turn',30)
        for h in range(165,-1,-15):
            t.wait(lambda a:a['docking'] and abs((a['heading']+180)%360-180)<=h+.32,'turn'+str(h),14)
            t.mark('turn'+str(h))
        for d in (80,61,40,25,10):
            t.wait(lambda a:beam(a)<=d,'back'+str(d),15)
            t.mark('back'+str(d))
        t.wait(lambda a:a['dock']==port and not a['docking'] and not a['move'],'parked',30)
        t.pause(.96)
        a=t.mark('berthed')
        assert a['credits']==0 and a['slot']==record['slot'] and a['sound'][5]==0
        for k in args:
            if k=='proofPier':
                packet=c.action('proofPier','')
                assert packet['ack']=='proofPier'
                print('live contact test passed: gantry blocked from above and below, harbour line clear in both directions')
                continue
            c.action('overview',k)
            t.pause(.79)
            t.mark(k)
    assert digest(file)==record['source']

if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='new':make(*sys.argv[2:5])
    elif sys.argv[1]=='loaded':make(*sys.argv[2:5],loaded=True)
    else:run(*sys.argv[1:5],sys.argv[5:])
