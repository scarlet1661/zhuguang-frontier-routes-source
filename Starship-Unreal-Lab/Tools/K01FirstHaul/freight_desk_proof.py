"""Short offscreen checkpoint for the navigation hierarchy and physical freight counters."""
import sys
from flight_marker import Pilot,Cockpit,open_save,OUT,ident,SLOT,digest

def run(tag,name,load):
    profile=OUT/'profiles'/ident(name)
    assert profile.resolve()==profile and not profile.exists()
    original=OUT/'profiles'/ident(load)/SLOT
    assert original.resolve()==original
    box=Cockpit(tag,name,name,720,4,timeout=128)
    source=digest(original)
    target=box.user/SLOT
    assert target.resolve().is_relative_to(profile)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as writer:writer.write(original.read_bytes())
    assert digest(target)==source
    box.deferred['restore.json']=dict(source=load,sha256=source)
    with box as c:
        t=Pilot(c)
        a=open_save(t)
        assert a['sit'] and a['stage']=='available' and a['dock']=='haven' and not sum(a['slot'])
        t.press('航线与船务');t.mark('chart')
        c.key('Escape');t.pause(.53)
        t.press('本港委托');t.mark('jobs')
        t.press('接取委托')
        a=t.mark('accepted')
        assert a['stage']=='loading' and a['data']['order_key']=='relief'
        t.press('一键装货')
        t.wait(lambda s:s['busy'] and not s['sending'],'first fork')
        coords=[]
        def verify(point,pending,units,busy):
            x=t.mark(point)
            assert x['busy']==busy and x['dock']=='haven' and not x['move']
            assert x['pending']==pending and sum(x['slot'])==units and not x['credits']
            action=[(i['x'],i['y']) for i in x['menu'] if i['on'] and i['text'].startswith('启航')]
            assert len(action)==1
            coords.append(action[0])
        t.pause(.7);c.key('C');t.pause(.56)
        verify('forks',12,0,True)
        t.wait(lambda x:x['truckUnits']>0 and x['carrying'] and x['pending']==12,'grip',24)
        t.pause(.77);t.mark('onboard')
        t.wait(lambda x:x['pending']==4,'second',41)
        t.pause(.69)
        verify('secure',4,8,True)
        t.wait(lambda x:x['pending']==0 and x['returning'],'parking',48)
        t.pause(.2);t.mark('trip')
        c.key('C');t.pause(.53)
        verify('homeward',0,12,True)
        t.wait(lambda x:not x['busy'],'stowed',26)
        t.pause(.45);verify('stowed',0,12,False)
        assert len(set(coords))==1,coords
        t.press('F1航行')
        a=t.mark('seat')
        assert a['sit'] and not a['busy'] and a['dock']=='haven' and not a['move']
        c.deferred['desk.json']=dict(C=coords,held=a['slot'],berth=a['dock'])
    assert digest(original)==source
if __name__=='__main__':run(*sys.argv[1:])
