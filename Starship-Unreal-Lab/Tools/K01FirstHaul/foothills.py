"""Isolated crop-port arrival. Use the pre-existing supply voyage without
moving the ship, changing contracts, teleporting, or opening the player's game.
Capture the descent and hand-over from stellar context to the surface in one pass."""
from visit_garden import Cockpit,OUT,ident,digest,open_save,SLOT,blake3
from pilot import Pilot
import sys,json,math,time

def marker(c,origin):
    d=json.loads(origin.read_bytes())['data']
    motion=d['flight']['stellar_transfer'];port=motion['destination']
    assert not d['flight']['dock'] and port in ('agri_surface','mine_surface') and motion['running']
    assert not any(c.user.iterdir()) and d['crew_view']['seated']
    body=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    envelope=dict(engine='unreal',version=d['state_schema'],payload=body,blake3=blake3(body.encode()).hexdigest())
    dst=c.user/SLOT
    assert dst.resolve().is_relative_to(c.user.resolve())
    dst.parent.mkdir(parents=True)
    with dst.open('x',encoding='utf-8') as f:json.dump(envelope,f,ensure_ascii=False)
    c.deferred['checkpoint.json']=dict(test='earlier live descent, isolated save',source=str(origin.relative_to(OUT)),hash=digest(origin),saved=digest(dst))
    return port,d

def view(t,port,keep,side=False):
    c=t.c
    s=c.latest
    assert not s['dock'] and s['sit'] and not s['outside']
    events=[]
    def snap(key):
        a=c.latest;r=a['scene']
        t.photo(key)
        events.append((key,a['qPhase'],round(a['qClock'],3),[round(q,3) for q in r['metres']],round(a['speed'],2),round(a['yaw'],1),r['local']))
        print(*events[-1],flush=True)
    old=None
    wall=time.monotonic()+224
    first=0.
    turns=[(5.,-29,-6),(9.,-52,-11),(12.,-24,-9),(15.,14,0),(19.,51,5),(21.,0,-8)]
    watch=[28.,34.,38.,40.,41.63,42.74,43.5,44.23,44.76]
    scopes=[(.28,'join'),(2.1,'rim'),(6.8,'low'),(11.8,'approach'),(16.8,'plateau'),(21.,'gate'),(24.,'sheds'),(27.5,'near'),(30.6,'flare')]
    while time.monotonic()<wall:
        s=c.latest
        ph=s['qPhase'];qt=s['qClock']
        if s['dock']:break
        if old!=(ph,s['leg']):
            print('entry',ph,s['leg'],qt,s['move'],flush=True)
            old=(ph,s['leg'])
        assert not s['navFail'] and s['save']!='failed'
        if ph=='orbital_arrive':
            while turns and qt>turns[0][0]+1.5:turns.pop(0)
            if turns and qt>=turns[0][0]-1.72:
                _,y,p=turns.pop(0)
                t.face(y,p,1.6)
                t.pause(.12);snap('look'+str(5-len(turns)))
            if watch and qt>=watch[0]:
                snap('descent'+str(round(100*watch.pop(0))))
        if ph=='inactive' and s['leg']=='arrive':
            if not first:first=s['time']
            elapsed=s['time']-first
            if scopes and elapsed>=scopes[0][0]:
                snap(scopes.pop(0)[1])
            if side and elapsed>=16 and not s['outside']:
                c.key('V');t.pause(.87);snap('onfinal')
        t.pause(.037)
    t.pause(.83)
    a=t.mark('landed')
    print(a['dock'],a['credits'],a['slot'],a['xyz'],flush=True)
    assert a['dock']==port and not a['move'] and not a['navFail'] and a['slot']==keep
    if a['outside']:
        c.key('V');t.pause(.73)
    for i,(y,p) in enumerate([(46,5),(66,-8),(10,-4),(-54,4),(-68,-10),(0,0)]):
        t.face(y,p,1.2);t.pause(.26);snap('land%d'%i)
    c.key('V');t.pause(.8);t.mark('exterior')
    c.deferred['ground.json']=dict(views=events,port=port,slots=keep)

def run(version,name,base='pasture123',ix='065'):
    c=Cockpit(version,ident(name),ident(name),1080,8,timeout=281)
    src=OUT/'tests'/ident(base)/('state-%03d.json'%int(ix))
    port,d=marker(c,src)
    with c:
        t=Pilot(c)
        a=open_save(t)
        assert a['qPhase']=='orbital_arrive' and not a['dock'] and a['sit']
        assert a['data']['flight']['stellar_transfer']['destination']==port
        if not a['move'] and not a['docking'] and not a['data']['flight']['stellar_transfer']['running']:
            c.key('C');t.pause(.28)
        view(t,port,a['slot'])
    assert json.loads((c.target/'end.json').read_bytes())['exit']==0
if __name__=='__main__':run(*sys.argv[1:])
