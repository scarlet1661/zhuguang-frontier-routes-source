"""First navigation to Shiji. From a recorded normal seat, no injected orbit.
Use the generated late orbital snapshot to check later material changes directly.
"""
from foothills import Cockpit,Pilot,ident,SLOT,OUT,digest,open_save,blake3,view
import json,sys

def sample(build,name):
    origin=OUT/'tests/seed126/state-122.json'
    payload=json.loads(origin.read_bytes())['data']
    assert payload['crew_view']['seated'] and payload['flight']['dock']=='haven'
    body=json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    c=Cockpit(build,ident(name),ident(name),1080,6,timeout=355)
    save=c.user/SLOT
    assert save.resolve().is_relative_to(c.user.resolve()) and not any(c.user.iterdir())
    save.parent.mkdir(parents=True,exist_ok=True)
    with save.open('x',encoding='utf8') as fp:
        json.dump(dict(engine='unreal',version=payload['state_schema'],payload=body,blake3=blake3(body.encode()).hexdigest()),fp,ensure_ascii=False)
    c.deferred['entry.json']=dict(origin=str(origin.relative_to(OUT)),sha256=digest(origin),saved=digest(save))
    with c:
        t=Pilot(c);s=open_save(t)
        assert s['dock']=='haven' and s['sit'] and s['stage']=='available'
        t.press('本港委托')
        t.press('石脊矿场备件补给')
        t.press('接取委托')
        a=t.mark('ordered',False)
        assert a['stage']=='loading' and a['data']['order_key']=='mine_supply'
        t.press('一键装货')
        t.wait(lambda s:s['busy'],'loading')
        t.wait(lambda s:not s['busy'],'ready',90)
        a=t.mark('stowed',False)
        assert sum(a['slot'])==8
        t.press('启航')
        t.wait(lambda s:s['move'] and not s['dock'],'undock',19)
        t.wait(lambda s:s['qPhase']=='orbital_arrive' or s['navFail'],'local context',143)
        s=t.mark('finalTrack',False)
        assert not s['navFail'] and s['qPhase']=='orbital_arrive'
        assert s['data']['flight']['stellar_transfer']['destination']=='mine_surface'
        view(t,'mine_surface',a['slot'])
        assert c.latest['credits']==a['credits']
    assert json.loads((c.target/'end.json').read_bytes())['exit']==0

if __name__=='__main__':sample(*sys.argv[1:3])
