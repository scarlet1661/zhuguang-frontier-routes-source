"""Normal empty departure. Brake inside a lit berth, inspect in both directions, then re-engage."""
from pilot import Pilot, Cockpit, sys
def test(t,end_to_end):
    c=t.c
    t.fresh();t.seat()
    c.key('C')
    t.wait(lambda s:s['move'] and not s['dock'],'clear')
    x=lambda s: s['scene'].get('inBay',[0])[0]
    t.wait(lambda s:x(s)>1280,'move into the light',18)
    c.key('X')
    stopped=t.wait(lambda s:not s['move'] and s['speed']<.03,'coast to a stop',15)
    t.pause(.72)
    state=t.mark('dead-stop')
    assert 1280<x(state)<4000
    t.face(-29,-6,.72);t.pause(.3);t.mark('left')
    t.face(34,-14,1.12);t.pause(.27);t.mark('right')
    t.face(0.,0.,.74);t.pause(.32);again=t.mark('back-in-seat')
    assert abs(x(again)-x(state))<.3
    c.key('Escape');t.pause(.7)
    if not c.latest['paused']:c.key('Escape');t.pause(.3)
    assert t.mark('hold')['paused']
    c.key('Escape');t.pause(.59)
    after=t.mark('resume')
    assert not after['paused'] and abs(x(after)-x(state))<.5
    if after['sound']!=state['sound']:raise RuntimeError('repeated sound in place')
    c.key('V');t.pause(.65);assert t.mark('outside')['outside']
    c.key('V');t.pause(.64);reset=t.mark('helm')
    assert not reset['outside'] and abs(x(reset)-x(state))<.5
    c.key('C');t.wait(lambda a:a['move'],'re-engage')
    for j,m in enumerate((2100,2550,2910,3420,3950,4550,5100,5960,6880,8500)):
        t.wait(lambda s:x(s)>m,'gate position')
        t.photo('post-%d'%j)
    t.wait(lambda a:a['qPhase']=='orbital_depart','outbound')
    t.pause(.49)
    t.mark('sun')
    if end_to_end:
        t.fly('relay',prefix='turn-',underway=True)
    t.pause(.42)

if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,int(sys.argv[3]),12) as c:test(Pilot(c),'--whole' in sys.argv)
