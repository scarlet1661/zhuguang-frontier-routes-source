"""Resume a real isolation save after the yard releases our cargo. Observe material handoff and actual next quotes."""
from flight_marker import Pilot,Cockpit,open_save,OUT,ident,SLOT,digest
from native_movie import NativeMovie
import sys

def run(version,name,source):
    origin=OUT/'profiles'/ident(source)/SLOT
    dest=OUT/'profiles'/ident(name)
    assert origin.resolve()==origin and not dest.exists()
    sha=digest(origin)
    box=Cockpit(version,name,name,1080,48,live=True,timeout=228)
    target=box.user/SLOT
    assert target.resolve().is_relative_to(dest)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as f:f.write(origin.read_bytes())
    assert digest(target)==sha
    box.deferred['restore.json']=dict(source=source,sha256=sha)
    box.encoder=NativeMovie(box.target,30)
    with box as c:
        t=Pilot(c)
        s=open_save(t)
        assert s['dock']=='haven' and s['sit'] and not s['busy'] and s['slot']==t.volume
        assert s['data']['economy']['dispatch']['ticket']['total']==12
        c.key('C')
        t.wait(lambda s:not s['dock'] and s['move'],'let go',18)
        t.wait(lambda s:s['qPhase']=='cruise','departure',32)
        t.wait(lambda s:s['qClock']>=2.6,'at pressure')
        t.mark('rise')
        t.wait(lambda s:s['qPhase']=='cruise' and s['qClock']>=9.6,'stable',20)
        t.face(26.,-12.,.79)
        t.mark('readout')
        t.face(0.,-8.,.84)
        t.wait(lambda s:s['qPhase']=='cruise' and s['qClock']>19.1,'brake',19)
        t.mark('brake')
        t.wait(lambda s:s['qPhase']=='exit' and s['qClock']>=.74,'exit',9)
        x=t.mark('resolve')
        t.wait(lambda s:s['qPhase']=='exit' and s['qClock']>=1.62,'leg')
        y=t.mark('toward')
        t.wait(lambda s:s['qPhase']=='orbital_arrive' and s['qClock']>=1.30,'end turn')
        z=t.mark('approach')
        assert 0<x['speed']<y['speed']<z['speed'],(x['speed'],y['speed'],z['speed'])
        assert x['qPhase']=='exit' and y['qPhase']=='exit' and z['qPhase']=='orbital_arrive'
        assert z['sound'][5:8]==[1,1,1],z['sound']
        for clock,label in [(5,'orbital'),(10.5,'bay'),(14.4,'sight'),(19.,'local')]:
            t.wait(lambda s:s['qPhase']=='orbital_arrive' and s['qClock']>=clock,label,12)
            t.mark(label)
        t.wait(lambda s:s['docking'],'docking',48)
        t.mark('berth')
        t.wait(lambda a:a['dock']=='relay' and a['flightPort']=='relay' and not a['docking'] and not a['move'],'berth',54)
        t.pause(1.34)
        x=t.mark('in-port')
        assert x['credits']==0 and x['slot']==t.volume
        t.press('交付并卸货')
        a=t.mark('paid')
        t.bill(a)
        t.pause(.93)
        t.press("预览下一趟")
        b=t.mark("while-empty")
        assert b['busy'] and b['credits']==a['credits'] and b['data']['serial']==a['data']['serial']
        print([q['text'] for q in b['menu'] if q['on']][:16])
        assert not any(q['on'] and q['text'].startswith(('接取委托','一键装货','查看新订单','核对委托')) for q in b['menu'])
        t.press("看卸货")
        t.pause(.4)
        live=t.mark('live')
        if int(version.removeprefix('crossing'))>=139:
            assert len([q for q in live['menu'] if q['on'] and '下一趟' in q['text']])==1
            t.press("预览下一趟")
        else:t.press("下一趟")
        t.wait(lambda s:s['carrying'] and s['phase']==3,'truck at work',21)
        c=t.mark("while-loaded")
        t.bill(c)
        assert c['data']['serial']==a['data']['serial'] and c['pending']>0
        d=next((q for q in c['menu'] if q['on'] and q['text'].startswith(('医疗专送','整批冷链','工程物资'))),None)
        if d:
            t.press(d['text'])
            x=t.mark('pencil')
            assert x['data']['order_key']==a['data']['order_key']
            t.bill(x)
        t.wait(lambda s:not s['busy'],'return empty',51)
        s=t.mark("returned")
        assert s['job']==a['job'] and s['credits']==a['credits'] and s['stock']==t.volume
        t.bill(s)
        assert any(y['on'] and y['text'].startswith('空船启航') for y in s['menu'])
        assert a['pending']==12 and a['credits']==1130
        assert s['data']['economy']['dispatch']['last']['posted']==12
        assert not s['data']['economy']['dispatch']['ticket']
        assert len([r for r in s['data']['economy']['ledger'] if r['kind']=='contract'])==1
        assert any(y['on'] and y['text'].startswith('核对委托') for y in s['menu'])
        t.press('核对委托')
        u=t.mark("opened")
        assert u['stage']=='available' and not u['busy'] and u['credits']==a['credits'] and u['data']['serial']==a['data']['serial']+1
        assert any(q['text'].startswith('接取委托') and q['on'] for q in u['menu'])
        assert len([q for q in u['data']['economy']['ledger'] if q['kind']=='contract'])==1
    assert digest(origin)==sha
if __name__=='__main__': run(*sys.argv[1:])
