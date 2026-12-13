"""Compare the visible port and instrument brow at real ranges and turn angles.
No camera transforms, pause, speed inputs, replay, debug camera or route warps.
"""
from pilot import Pilot,Cockpit
from gate_observation import test
import sys

def check(p,counter=False):
    c=p.c
    test(p,False)
    def snap(name):
        s=c.action('state')
        assert s['sit'] and not s['outside'] and not s['paused']
        a=s['scene']
        c.deferred.setdefault('wind.json',{})[name]={key:s[key] for key in
            ['frame','time','heading','speed','yaw','pitch','sound','scene']}
        p.photo(name)
    p.wait(lambda a:a['qPhase']=='cruise','cruise',64)
    p.face(0,-21,.8);p.pause(.53);snap('primary')
    p.face(0,8,.81);p.pause(.44);snap('high')
    p.face(0,0,.53);p.pause(.47)
    p.wait(lambda a:a['qPhase']=='exit','exit',37)
    for sec in (.32,.85,1.54):
        p.wait(lambda a:a['qClock']>=sec or a['qPhase']!='exit','edge',6)
        snap('sheath%d'%round(100*sec))
    p.wait(lambda a:a['qPhase']=='orbital_arrive','into sunlight',9)
    def dist(a):return a['scene'].get('inBay',[1e8])[0]*.01
    if counter:
        p.face(-19,-17,.54);p.pause(.44);snap('shade')
        p.face(12,8,.65);p.pause(.4);snap('horizon')
        p.face(0,0,.68);p.pause(.35)
    for r in (19000,10700,6500,2900,1720,970,765,540,385,300,240,193,150):
        p.wait(lambda a:0<dist(a)<=r,'closing to %dm'%r,36)
        snap('range%d'%r)
    p.wait(lambda a:a['docking'],'start turn',27);snap('turn180')
    if counter:p.face(15,-7,.86)
    for u in range(150,0,-10):
        p.wait(lambda a:a['docking'] and abs((a['heading']+180)%360-180)<=u,'angle %d'%u,10)
        snap('turn%d'%u)
    p.wait(lambda a:a['docking'] and abs((a['heading']+180)%360-180)<.15,'aligned',7)
    snap('turn0')
    if counter:p.face(-17,-9,1.4)
    for r in (81,72,63,56,49,42,36,30,25,21,17,13,10,7,4,2):
        p.wait(lambda a:dist(a)<=r,'sill %d'%r,14)
        snap('back%d'%r)
        if counter and r==42:p.face(1,0,.62)
    p.wait(lambda a:a['dock']=='relay'and not a['docking'] and not a['move'],'latch',20)
    p.pause(1.1)
    assert p.mark('aligned')['credits']==0
    snap('latch')
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,24) as c:check(Pilot(c),'--side' in sys.argv)
