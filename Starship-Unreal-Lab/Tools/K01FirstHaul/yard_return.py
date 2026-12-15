"""The real final-return autosave from the first contract. No transaction or frame jumps."""
from flight_marker import Pilot,Cockpit,OUT,SLOT,digest,ident
import sys, json, math

def enabled(s,text):
    return any(q['on'] and q['text'].startswith(text) for q in s['menu'])

def run(version,tag,src):
    origin=OUT/'profiles'/ident(src)/(SLOT+'.bak')
    assert origin.resolve()==origin
    info=json.loads(origin.read_text('utf-8-sig'))
    phase=json.loads(info['handling'])
    assert phase['legs']==1 and phase['step']==3 and phase['left']==0 and phase['stored']==12
    sha=digest(origin)
    dest=OUT/'profiles'/ident(tag)
    assert not dest.exists()
    box=Cockpit(version,tag,tag,1080,24)
    target=box.user/SLOT
    assert target.resolve().is_relative_to(dest)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as f:f.write(origin.read_bytes())
    assert digest(target)==sha
    box.deferred['restore.json']=dict(source=src,sha256=sha,phase=phase)
    with box as c:
        t=Pilot(c)
        t.wait(lambda s:not s['cover'] and s['title'],'continue',65)
        t.press('继续游戏',.01)
        t.wait(lambda s:s['started'] and not s['title'] and not s['cover'],'resume',18)
        t.pause(.22)
        s=t.mark('resume')
        assert s['stage']=='settled' and s['sit'] and s['dock']=='relay'
        t.bill(s)
        if not enabled(s,'预览下一趟') and not enabled(s,'查看新订单'):t.press('作业',.15)
        a=t.mark('yard')
        if a['busy']:
            assert a['pending']==0 and not sum(a['slot'])
            assert not enabled(a,'空船启航') and not enabled(a,'核对委托')
            t.press('预览下一趟',.08)
            c.key('C')
            b=t.mark('stop')
            assert b['busy'] and not b['move'] and b['dock']=='relay' and b['credits']==1130
            assert not enabled(b,'空船启航') and not enabled(b,'核对委托')
            done=t.wait(lambda s:not s['busy'],'carrier release',24)
            f=t.mark('release')
            assert enabled(f,'空船启航') and enabled(f,'核对委托'),f['menu']
            assert f['stock']==t.volume and f['credits']==1130
            assert f['data']['economy']['dispatch']['last']['posted']==12 and not f['data']['economy']['dispatch']['ticket']
            t.bill(f)
            t.pause(.7)
            last=t.mark('vacant')
            assert last['monitor'] and not last['busy'] and not last['receivingFeed']
            print('release refresh',done.get('frame'),f['frame'],'feed',last['monitor'])
            t.press('核对委托')
            h=t.mark('terms')
            assert h['stage']=='available' and enabled(h,'接取委托') and not h['busy'] and h['credits']==a['credits'] and h['data']['serial']==a['data']['serial']+1
            assert len([q for q in h['data']['economy']['ledger'] if q['kind']=='contract'])==1
        else:
            print('RELOAD PARKED BEFORE CONTROL - inspect restore behavior')
        t.to_lift(False)
        t.face(-143,-9,1.05);t.pause(.63);t.mark('aft')
        t.face(164,-9,.75);t.pause(.69);t.mark('service')
        t.walk(-772,1,-10);t.face(180,-12);t.pause(.57)
        t.mark('stand')
        t.walk(-853,0,-10)
        t.face(-153,-23);t.pause(.52);t.mark('clamp')
        t.face(142,-19);t.pause(.52);t.mark('tap')
        t.face(180,22);t.pause(.5);t.mark('top')
        t.face(180,-40);t.go('W',.53);t.pause(.42);u=t.mark('reach')
        assert -910<u['at'][0]<-833,u['at']
        t.face(0,-10);t.pause(.56);t.mark('passage')
        t.walk(-482,0);t.pause(.38);t.mark('clear')
        assert u['at'][0]<-860
    assert sha==digest(origin)
if __name__=='__main__':run(*sys.argv[1:])
