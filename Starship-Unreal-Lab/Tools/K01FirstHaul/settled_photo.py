"""Inspect the two sides of the field quay, from an already berthed test save.
Only look and exterior toggle are allowed. Keep the actual crop stock, ship and sun.
"""
from visit_garden import Cockpit,OUT,ident,digest,open_save,SLOT,blake3
from pilot import Pilot
import sys,json,math,time

def marker(c,origin):
    d=json.loads(origin.read_bytes())['data']
    port=d['flight']['dock']
    assert port=='agri_surface' and not (d['flight'].get('stellar_transfer') or {}).get('running',False)
    assert not any(c.user.iterdir()) and d['crew_view']['seated']
    body=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    envelope=dict(engine='unreal',version=d['state_schema'],payload=body,blake3=blake3(body.encode()).hexdigest())
    dst=c.user/SLOT
    assert dst.resolve().is_relative_to(c.user.resolve())
    dst.parent.mkdir(parents=True)
    with dst.open('x',encoding='utf-8') as f:json.dump(envelope,f,ensure_ascii=False)
    c.deferred['checkpoint.json']=dict(test='after live descent, isolated save',source=str(origin.relative_to(OUT)),hash=digest(origin),saved=digest(dst))
    return port,d

def run(version,name):
    src=OUT/'tests/field165/state-386.json'
    unchanged=digest(src)
    witness=json.loads(src.read_bytes())
    c=Cockpit(version,ident(name),ident(name),1080,6,timeout=92)
    port,d=marker(c,src)
    with c:
        t=Pilot(c)
        a=open_save(t)
        assert a['dock']==port and not a['move'] and a['sit'] and not a['outside']
        def same(s):
            assert s['dock']==port and not s['move'] and s['slot']==witness['slot'] and s['credits']==witness['credits']
            for k in ('market','stocks','frontier','ledger'):
                assert s['data']['economy'][k]==d['economy'][k],k
        same(a)
        for i,y,p in [(5,0,0),(0,46,5),(1,66,-8),(3,-54,4),(4,-68,-10)]:
            t.face(y,p,1.2)
            t.pause(.31)
            same(t.mark('land%d'%i))
        t.face(0,0,1.2);t.pause(.26)
        c.key('V');t.pause(.82);b=t.mark('exterior')
        same(b)
        assert b['outside']
    assert json.loads((c.target/'end.json').read_bytes())['exit']==0
    assert digest(src)==unchanged
if __name__=='__main__':run(*sys.argv[1:])
