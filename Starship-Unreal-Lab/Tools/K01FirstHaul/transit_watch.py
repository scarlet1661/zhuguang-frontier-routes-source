"""Observe aligned movement at range marks on the empty default leg. Never move the camera or set speeds."""
from pilot import Pilot,Cockpit,sys
def watch(t):
    c=t.c
    t.fresh();t.seat()
    c.key('C')
    t.wait(lambda s:s['move'] and not s['dock'],'undock',20)
    def x(s):
        return s['scene'].get('inBay',[0.])[0]*.01
    for d in (28,41,55,70,94):
        t.wait(lambda s:x(s)>=d,'outbound distance',20);t.photo('out%d'%d)
    s=t.wait(lambda a:a['qPhase']=='orbital_arrive','inbound',110)
    t0=s['time']
    for j in (*range(0,52),54,60,64,68,72,76):
        a=t.wait(lambda a:a['time']-t0>=j*.25,'arrival')
        t.photo('orbit%02d'%j)
    for d in (300,250,188,145):
        t.wait(lambda a:a['leg']=='arrive' and x(a)<d,'distance',20);t.photo('in%d'%d)
    t0=t.wait(lambda a:a['docking'],'turn',15)['time']
    for j in (*range(0,23),25,27,31,35,39,43,47,51,55,59,65):
        a=t.wait(lambda a:a['time']-t0>=j*.25 or a['dock']=='relay','berth')
        if a['dock']=='relay':break
        t.photo('pivot%02d'%j)
    a=t.wait(lambda a:a['dock']=='relay' and not a['move'],'stop',20)
    t.pause(1.)
    a=t.mark('moored')
    assert a['flightPort']=='relay' and a['credits']==0 and sum(a['slot'])==0
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,12) as c:watch(Pilot(c))
