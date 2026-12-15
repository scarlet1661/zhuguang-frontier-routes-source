"""Replay the two original economy snapshots from the same actual approach.
Requires blake3 in Automation/Work/K01FirstHaulBlake-testpkg. No access
to installed profiles. This is a paired view test, never playtime evidence."""
from flight_marker import Pilot,Cockpit,SLOT,OUT,open_save,ident,digest
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Automation/Work/K01FirstHaulBlake-testpkg'))
from blake3 import blake3

def same_view(version,run,ix,controls=False,retreat=0):
    phase={71:'shortage',146:'recovered'}[ix]
    name=ident(run+'-'+phase)
    origin=OUT/'tests/seed126'/f'state-{ix:03}.json'
    assert origin.resolve()==origin
    data=json.loads(origin.read_bytes())['data']
    assert data['economy']['frontier']['phase']==phase
    assert data['flight']['pos']==[-4800,0,-3300] and data['flight']['scene_context']=='meadow'
    assert data['crew_view']['seated'] and data['state_schema']==9
    if retreat:
        assert ix==71 and 850<=retreat<=4800 and not controls
        data['flight']['pos'][2]=-3000-retreat
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    envelope=dict(engine='unreal',version=9,payload=payload,blake3=blake3(payload.encode()).hexdigest())
    assert not (OUT/'profiles'/name).exists()
    c=Cockpit(version,name,name,1080,9,timeout=58)
    path=c.user/SLOT
    assert path.resolve().is_relative_to(c.user.resolve()) and not any(c.user.iterdir())
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8') as dst:json.dump(envelope,dst,ensure_ascii=False)
    c.deferred['checkpoint.json']=dict(original=origin.name,sourceHash=digest(origin),testHash=digest(path),mode='synthetic-standoff' if retreat else 'view-only',rangeM=retreat or 300)
    with c:
        t=Pilot(c,'greenhouse')
        a=open_save(t)
        assert a['sit'] and not a['dock'] and not a['move']
        assert a['data']['economy']['frontier']==data['economy']['frontier'] and a['slot']==([8,0,0,0,0] if ix==71 else [0]*5)
        harvest=version.startswith('crossing') and int(version[8:])>=159
        def house(s):
            return next((g for g in s['scene'].get('district',{}).get('groups',[]) if g['id']=='meadow'),{})
        if harvest:
            t.wait(lambda s:house(s).get('near') and house(s).get('ready'),'farm',10)
        else:
            t.wait(lambda s:s['scene'].get('district',{}).get('visible',0)>0,'district',10)
        t.pause(.72)
        s=t.mark('front')
        print(s['scene']['inBay'],s['range'])
        if harvest:
            row=house(s);print('crop',row,flush=True)
            assert row['charted']>=2 and row['stale']==0 and row['visible']==row['pieces']==row['contacts']==0
            assert row['casings']==row['shownCastings']==15 and row['insulationPose']==(1 if ix==71 else 2)
            assert s['data']['flight']['pos']==data['flight']['pos']
        for tag,yaw,pitch in ([('canopy',0,8),('coldside',-15,5)] if retreat else [('roof',0,22),('right',30,3),('gallery',41,9)]):
            t.face(yaw,pitch,.6);t.pause(.76)
            p=t.mark(tag)
            assert p['data']['economy']['frontier']==data['economy']['frontier']
        if controls:
            # While looking at the side instrument use normal hand-flight
            # controls, then centre the view and apply the brake.
            t.face(30,-10,.44); t.pause(.5)
            t.mark('bearings')
            t.go('Right',.35);t.pause(.56)
            t.mark('bearing-changed')
            t.face(0,-15,.6); t.pause(.36)
            t.go('W',.73);t.pause(.19)
            a=t.mark('headway')
            c.key('X')
            t.pause(.27); t.mark('braking')
            t.pause(1.52); t.mark('stopped')
            assert a['speed']>0
        return s['scene']['inBay'],s['yaw'],s['pitch'],s['at']
if __name__=='__main__':
    args=sys.argv[1:3]
    if '--horizon' in sys.argv:
        same_view(*args,71,retreat=1680)
        sys.exit(0)
    if '--manual' in sys.argv:
        same_view(*args,71,True)
        sys.exit(0)
    old=same_view(*args,71,'--both' in sys.argv)
    new=same_view(*args,146)
    assert old==new,(old,new)
    print('matched',old)
