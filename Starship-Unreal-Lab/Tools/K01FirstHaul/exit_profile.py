"""Isolate admission cost for an ordinary fresh empty journey, without a recorder.
The final results still require a new loaded run through the same doorway."""
import sys
from pilot import Pilot,Cockpit
def main(v,n):
    c=Cockpit(v,n,n,1080,0,live=False,perf=True)
    with c:
        assert not c.settings['existing']
        t=Pilot(c)
        t.fresh()
        t.walk(574,-54)
        t.sit()
        a=t.mark('base',False)
        assert a['dock']=='haven' and a['sit'] and not sum(a['slot'])
        c.key('C')
        t.wait(lambda s:s['qPhase']=='orbital_arrive','real transit',95)
        t.pause(3.4)
        x=t.mark('phase',False)
        assert x['credits']==0 and x['qPhase']=='orbital_arrive'
        print(x['qClock'],x['qDuration'],x['to'])
if __name__=='__main__':main(*sys.argv[1:3])
