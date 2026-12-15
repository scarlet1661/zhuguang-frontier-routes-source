"""Normal service buttons at the real ends of a private first trip.
No time control, no modifications to a source or the player's profile."""
from flight_marker import Pilot,Cockpit,digest,OUT,ident,SLOT,open_save
import sys

def run(v,tag,source):
    box=Cockpit(v,ident(tag),tag,1080,12)
    if source!='fresh':
        src=OUT/'profiles'/ident(source)/SLOT
        h=digest(src);f=box.user/SLOT
        assert src.resolve()==src and f.resolve().is_relative_to(OUT/'profiles'/tag)
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb') as a:a.write(src.read_bytes())
        assert digest(f)==h
        box.deferred['restore.json']=dict(source=source,sha256=h)
    with box:
        t=Pilot(box)
        if source=='fresh':
            t.fresh();t.seat();t.press('本港委托')
            a=t.mark('jobs')
            assert a['stage']=='available' and a['data']['order_key']=='relief'
            t.press("温室循环泵补给")
            b=t.mark("pump")
            assert a['data']['serial']==b['data']['serial'] and not b['busy'] and b['credits']==a['credits']
            t.press("边境补给")
            t.press('接取委托')
            b=t.mark('held')
            assert b['stage']=='loading' and b['data']['order_key']=='relief'
            return
        open_save(t)
        assert box.action('state')['dock']=='relay'
        t.press('交付并卸货')
        a=t.mark('paid')
        t.bill(a)
        t.pause(.93)
        t.press("预览下一趟")
        b=t.mark("while-empty")
        assert b['busy'] and b['credits']==a['credits'] and b['data']['serial']==a['data']['serial']
        print([q['text'] for q in b['menu'] if q['on']][:16])
        assert not any(q['on'] and q['text'].startswith(('接取委托','一键装货','查看新订单','核对委托','空船启航')) for q in b['menu'])
        t.press("看卸货")
        t.pause(.4)
        live=t.mark('live')
        if int(v.removeprefix('crossing'))>=139:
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
        if int(v.removeprefix('crossing'))>=146:
            assert any(q['text'].startswith('空船启航') and q['on'] for q in s['menu'])
            t.press('核对委托')
        else:t.press('查看新订单')
        u=t.mark("opened")
        assert u['stage']=='available' and not u['busy'] and u['credits']==a['credits'] and u['data']['serial']==a['data']['serial']+1
        assert any(q['text'].startswith('接取委托') and q['on'] for q in u['menu'])
        assert len([q for q in u['data']['economy']['ledger'] if q['kind']=='contract'])==1
    if source!='fresh':assert digest(src)==h

if __name__=='__main__':run(*sys.argv[1:4])
