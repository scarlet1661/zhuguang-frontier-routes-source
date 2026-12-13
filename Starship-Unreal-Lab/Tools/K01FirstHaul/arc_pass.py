"""Run in the synthetic off-screen session; stop in the light and rejoin from the flight controls."""
from pilot import Pilot,Cockpit,sys
import gate_observation
def field(t):
    c=t.c
    def clock(phase,sec,timeout=30):
        return t.wait(lambda a:a['qPhase']==phase and a['qClock']>=sec,phase,timeout)
    clock('charge',.07)
    t.photo('ring')
    clock('cruise',1.1)
    start=t.mark('pass')
    for i in [2.,2.5,3.,3.5,4.]:
        clock('cruise',i);t.photo('pass'+str(int(i*10)))
    t.face(-32,-18,.67);t.pause(.42);t.mark('portshade')
    t.face(28,-18,1.15);t.pause(.29);t.mark('stbdshade')
    t.face(0,-20,.59);t.pause(.43);t.mark('down')
    t.face(0,0,.48);t.pause(.22)
    c.key('V');t.pause(1.26);assert t.mark('shell')['outside']
    c.key('V');t.pause(.48);back=t.mark('through-windshield')
    assert not back['outside'] and back['sound']==start['sound']
    c.key('Escape');t.pause(.7)
    u=t.mark('paused')
    assert u['paused']
    t.pause(.81)
    assert u['qClock']==c.latest['qClock']
    c.key('Escape');t.pause(.7)
    ret=t.mark('release')
    assert not ret['paused'] and ret['sound']==start['sound']
    clock('cruise',17.0)
    t.photo('last')
    for i in [0.,.4,.8,1.2,1.6]:
        clock('exit',i);t.photo('out-%d'%round(i*10))
    clock('orbital_arrive',.32);t.mark('beyond')
    for dist in (800,410,297,226,168):
        a=t.wait(lambda a:0<a['scene'].get('inBay',[1e8])[0]*.01<=dist,'inbound',36)
        t.photo('relay-%d'%dist)
    t.wait(lambda a:a['docking'],'turn',20)
    for i in range(17):
        t.pause(.83);t.photo('aft-%d'%i)
    t.wait(lambda a:a['dock']=='relay' and not a['move'],'land',25)
    t.pause(.58)
    s=t.mark('at-berth')
    assert s['credits']==0 and sum(s['slot'])==0 and s['flightPort']=='relay'
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,10) as c:
        t=Pilot(c)
        gate_observation.test(t,False)
        field(t)
