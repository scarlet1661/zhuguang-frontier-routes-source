"""Fixed isolated loading ONLY. Walk, look and sit through the normal controls."""
from pilot import Pilot,Cockpit
import sys
from isolate import OUT,store

def inspect(t):
    t.fresh()
    c=t.c
    t.walk(135,4)
    t.walk(566,-56)
    t.sit()
    observations=dict(kind='isolated visual packing only',source='empty session with transient Cargo.Sync of a clone',directions={})
    c.deferred['sightline.json']=observations
    for n,u in [('clear',0),('full',24)]:
        before=c.action('state')
        c.action('sightload','24' if u else 'empty')
        t.pause(.45)
        a=c.action('state')
        assert not a['busy'] and a['sit'] and sum(a['slot'])==u and a['credits']==0
        assert a['data']['economy']==before['data']['economy'] and a['stage']=='available'
        obs=observations['directions'][n]=dict(slots=a['slot'],cases=a['cases'],legs={})
        def pose(key,angle,pitch=-7):
            t.face(angle,pitch);t.pause(.26)
            st=t.mark(n+'-'+key)
            assert sum(st['slot'])==u and st['data']['economy']==before['data']['economy']
            obs['legs'][key]=dict(eye=st['scene']['eye'],yaw=st['yaw'],pitch=st['pitch'])
        c.key('E');t.wait(lambda s:not s['sit'],'stand')
        t.pause(1.23)
        pose('helm-return',178,-5)
        t.walk(134,-5)
        pose('table-aft',-179,-4)
        t.walk(-201,4)
        pose('hatch',179,-9)
        t.walk(-375,3)
        pose('aft-door',179,-12)
        pose('port',-105,-14)
        pose('starboard',84,-16)
        t.walk(-612,15)
        pose('toward-chair',0.,-9)
        pose('tool-rail',127,-7)
        pose('inward',1.,2)
        t.walk(-237,12)
        pose('habitat',0,-7)
        t.walk(151,-2)
        pose('fore',0,-7)
        t.walk(574,-53)
        t.sit()
    c.action('sightload','empty')
    t.pause(.45)
    end=t.mark('restored')
    assert not any(end['slot']) and end['credits']==0 and end['stage']=='available'
    assert not sum(f['units'] for f in end['data']['economy']['hold'].values())
    observations['restored']=True

if __name__=='__main__':
    tag=sys.argv[1]
    v=sys.argv[2] if len(sys.argv)>2 else 'weight56'
    with Cockpit(v,tag,tag,1080,14) as c:inspect(Pilot(c))
