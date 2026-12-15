"""Resume a real isolation save IN transit. Verify view switches, pause and the exit."""
from flight_marker import Pilot,Cockpit,open_save,OUT,ident,SLOT,digest
from native_movie import NativeMovie
import sys

def run(version,name,source):
    origin=OUT/'profiles'/ident(source)/SLOT
    dest=OUT/'profiles'/ident(name)
    assert origin.resolve()==origin and not dest.exists()
    sha=digest(origin)
    box=Cockpit(version,name,name,1080,48,live=True,timeout=130)
    target=box.user/SLOT
    assert target.resolve().is_relative_to(dest)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as f:f.write(origin.read_bytes())
    assert digest(target)==sha
    box.deferred['restore.json']=dict(source=source,sha256=sha)
    box.encoder=NativeMovie(box.target,30)
    with box as c:
        t=Pilot(c)
        s=open_save(t)
        assert s['sit'] and s['qPhase']=='cruise' and s['sound'][5]==0
        assert s['dock']=='' and s['pending']==0 and sum(s['slot'])==12
        if not s['move'] and s['held']:c.key('C')
        def mark(sec,label):
            t.wait(lambda a:a['qPhase']=='cruise' and a['qClock']>=sec,label,10)
            v=t.mark(label)
            p=v['passage']
            assert 0<p[0]<=1 and 0<p[1]<1 and 0<p[2]<=1 and v['sound'][5]==0
            return v
        start=mark(5,'gate')
        t.face(0,-21.,.49)
        mark(7,'through')
        t.face(0,-8.,.72)
        s=mark(10.56,'pressure')
        c.key('Escape')
        t.wait(lambda x:x['paused'],'menu')
        a=c.action('state')
        t.pause(.59)
        b=c.action('state')
        assert b['passage']==a['passage'] and a['qClock']==b['qClock']
        c.key('Escape')
        t.wait(lambda x:not x['paused'],'resume')
        t.face(-36.,-11.,.88)
        mark(12.6,'shoulder')
        t.face(0,-8.,.89)
        c.key('V')
        t.wait(lambda a:a['outside'],'wide')
        mark(14.65,'external')
        c.key('V')
        t.wait(lambda a:not a['outside'],'eye')
        e=mark(18.3,'late')
        assert start['passage'][2]<s['passage'][2] and e['passage'][2]<s['passage'][2]
        t.wait(lambda a:a['qPhase']=='exit' and a['qClock']>.73,'exit',7)
        t.mark('resolve')
        t.wait(lambda a:a['qPhase']=='orbital_arrive' and a['qClock']>1.3,'turn',8)
        a=t.mark('approach')
        assert a['sound'][5:8]==[0,1,1] and a['passage']==[0]*5
        assert a['scene']['inertialStars'] and a['slot']==s['slot'] and a['credits']==s['credits']
    assert digest(origin)==sha
if __name__=='__main__':run(*sys.argv[1:])
