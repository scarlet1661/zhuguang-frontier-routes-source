"""Compare receiving cells from the saved seat and a head turn. Do not set a
stage or synthesize a flight. Source campaigns belong to the isolation lab."""
import sys
from flight_marker import ident,OUT,SLOT,digest,Cockpit,Pilot,open_save

def run(v,tag,original):
    c=Cockpit(v,ident(tag),tag,1080,15)
    if original!='fresh':
        src=OUT/'profiles'/ident(original)/SLOT
        h=digest(src);f=c.user/SLOT
        assert src.resolve()==src and f.resolve().is_relative_to(OUT/'profiles'/tag)
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb') as a:a.write(src.read_bytes())
        assert digest(f)==h
        c.deferred['restore.json']=dict(source=original,sha256=h)
    with c:
        t=Pilot(c)
        if original=='fresh':t.fresh();t.seat()
        else:open_save(t)
        a=c.action('state')
        assert a['dock'] and a['sit'] and not a['outside'] and not a['move']
        t.pause(1.02)
        t.mark('fore')
        for yaw,pitch,label in ((-32,2,'left'),(33,2,'right'),(0,0,'centre')):
            t.face(yaw,pitch)
            t.pause(.65)
            t.mark(label)
        b=c.action('state')
        assert a['dock']==b['dock'] and a['slot']==b['slot'] and b['credits']==a['credits']
    if original!='fresh':assert digest(src)==h

if __name__=='__main__':run(*sys.argv[1:4])
