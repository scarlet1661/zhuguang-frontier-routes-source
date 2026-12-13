"""Study different volumes on the actual flight path, then inspect from off axis.
The last four cameras deliberately never count toward the cockpit acceptance."""
from pilot import Cockpit,Pilot
import sys

def compare(v,n,idx,extended=False):
    c=Cockpit(v,n,n,1080,20)
    c.dock_profile=idx
    with c:
        t=Pilot(c)
        t.fresh();t.seat()
        c.key('C')
        t.wait(lambda a:a['qPhase']=='orbital_arrive','into sunlight',82)
        def dist(a):return a['scene'].get('inBay',[1e8])[0]*.01
        for r in (1720,1020,780,625,540,430,385,300,240,193,150):
            t.wait(lambda a:0<dist(a)<=r,'closing to %dm'%r,36)
            t.mark('range%d'%r)
        t.wait(lambda a:a['docking'],'start turn',28)
        t.mark('turn180')
        t.wait(lambda a:a['dock']=='relay' and not a['docking'] and not a['move'],'latch',49)
        t.pause(.63)
        t.mark('latch')
        for k in (('below','side','back','close')+(() if v in ('orbit66','orbit67') else ('eye','aside','pier'))+(("watch","craneway","after","roof","support","observer","skyline") if extended else ())+('pilot',)):
            c.action('overview',k)
            t.pause(.82 if k!='pilot' else .54)
            a=t.mark(k);print(k,a['scene']['eye'])
        assert c.latest['credits']==0
if __name__=='__main__':
    for layout in sys.argv[3]:
        compare(sys.argv[1],sys.argv[2]+layout,int(layout),'--geometry' in sys.argv[4:])
