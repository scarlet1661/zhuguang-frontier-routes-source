"""Prove mesh ownership through arrival, engagement and retrieval in a lab twin."""
from flight_marker import Pilot,Cockpit,sys,open_save
from rig import OUT,load
def inspect(t, label, pos, test):
    t.wait(test,label,27)
    a=t.mark(label,False)
    trays=a['palletRoots']
    matches=[box for box in trays if box['active'] and (pos is None or abs(box['at'][0]-pos[0])<.51 and abs(box['at'][1]-pos[1])<.51)]
    t.c.deferred.setdefault('moves.json',{})[label]={k:a.get(k) for k in ('pawl0','pawl1','clamped','takeUp','cart','palletRoots','slot','stock','pending','time')}
    assert len(matches)==1,(label,matches,trays)
    return matches[0]['root'],matches[0]['collision']

def incoming(build,name,route='relief'):
    with Cockpit(build,name,name,1080,24) as c:
        t=Pilot(c,route);t.fresh()
        t.walk(574,-54);t.sit()
        t.orders(True)
        t.press('一键装货')
        root=inspect(t,'store',(185.,2750.),lambda a:a['busy'] and not a['freight'])
        c.deferred['moves.json']['0']=root
        t.to_lift(False)
        t.face(-36,-27)
        t.pause(.24);t.mark('hold')
        t.wait(lambda a:a['cartVisible'] and a['freight'] and a['cart'][0]<.1 and a['cart'][2]<-2.55,'cart',16)
        a=t.mark('fork',False)
        assert root in [(v['root'],v['collision'])for v in a['palletRoots'] if v['active']]
        t.photo('fork')
        t.wait(lambda a:abs(a['payload'][0])>=1.42,'shift',4)
        t.photo('shift')
        t.wait(lambda a:a['takeUp'],'spot',4)
        t.photo('land')
        t.wait(lambda a:a['pawl0']>.32,'locking')
        t.photo('securing')
        mounted=inspect(t,'contact',(-380.,-222.),lambda a:a['clamped']==1 and not a['takeUp'])
        t.photo('contact')
        assert mounted==root,(root,mounted)
        t.pause(1.4);t.mark('runner')
        t.face(-144,-4);t.pause(.3);t.mark('rear')
        t.face(0,-2);t.pause(.45);t.mark('entry')
        t.face(36,-26);t.pause(.3);t.mark('second-rail')
        if route=='relief':
            root2=inspect(t,'store2',(-185.,2750.),lambda a:a['pending']==4)
            t.wait(lambda a:a['takeUp'],'tray2',39)
            t.photo('landing2')
            assert inspect(t,'contact2',(-380.,222.),lambda a:a['clamped']==3)==root2
            t.pause(.52);t.photo('locked2')
        t.wait(lambda a:not a['busy'],'returned',18)
        t.face(12,-14)
        last=t.mark('loaded')
        assert sum(last['slot'])==(12 if route=='relief' else 8) and last['credits']==0
if __name__=='__main__':
    incoming(*sys.argv[1:])
