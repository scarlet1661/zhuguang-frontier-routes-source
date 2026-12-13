"""Side visit to the existing planet through the local orders menu, using the normal descent."""
from pilot import Pilot, Cockpit, sys, now

def visit(t):
    c=t.c
    t.fresh();t.walk(574,-54);t.sit()
    t.press('本港委托')
    print('offers',[b['text'] for b in t.buttons()][:25],flush=True)
    t.press('青禾地表补给')
    t.mark('supply');t.press('接取委托')
    a=t.mark('accepted')
    assert a['stage']=='loading' and a['data']['order_key']=='surface_supply'
    t.press('一键装货')
    t.wait(lambda s:s['busy'],'loading')
    t.wait(lambda s:not s['busy'],'ready',70)
    s=t.mark('stowed')
    assert sum(s['slot'])==8
    c.key('C')
    start=t.wait(lambda s:s['move'] and not s['dock'],'undock',18)['time']
    seen=set();next_shot=0;end=now()+280;idx=0;descent=None
    while now()<end:
        s=c.latest
        key=(s['leg'],s['qPhase'],s['docking'],s['dock'],s['scene'].get('basis'))
        sec=s['time']-start
        if key not in seen:
            print(round(sec,2),key,s['message'],s['xyz'],flush=True)
            seen.add(key);next_shot=sec
        if s['dock']=='agri_surface':break
        assert not s['navFail'] and not s['save']=='failed'
        if sec>=next_shot:
            t.photo('sky%03d'%round(sec*2))
            next_shot=sec+(.78 if s['qPhase']=='orbital_arrive' or s['docking'] else 3)
        if descent is None and s['qPhase']=='orbital_arrive':descent=sec
        if descent is not None and idx<6 and sec-descent>(3.,6.,9.,12.,15.,19.)[idx]:
            y,p=[(-29,-6),(-52,-11),(-24,-9),(14,0),(51,5),(0,-9)][idx]
            t.face(y,p,1.6);t.pause(.12);t.mark('turn%d'%idx);idx+=1
        t.pause(.08)
    t.pause(1.3)
    a=t.mark('down')
    assert a['dock']=='agri_surface'
    for i,(y,p) in enumerate([(46,5),(66,-8),(10,-4),(-54,4),(-68,-10),(0,0)]):
        t.face(y,p,1.2);t.pause(.26);t.photo('land%d'%i)
    c.key('V');t.pause(.7);t.mark('exterior')
    c.key('V');t.pause(.5)
    t.press('交付并卸货')
    a=t.mark('paid');assert a['credits']>0
    t.wait(lambda s:not s['busy'],'complete',60)
    a=t.mark('after')
    assert sum(a['slot'])==0 and sum(a['stock'])==8
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,6) as c:visit(Pilot(c))
