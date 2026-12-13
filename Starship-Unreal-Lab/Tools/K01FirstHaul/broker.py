"""Exercise the optional first investment on an actual private return trip."""
from flight_marker import Pilot,Cockpit,digest,OUT,ident,SLOT,open_save
import sys
def run(v,tag,source,part='full'):
    from crossing import iteration
    direct=iteration(v)>=118
    box=Cockpit(v,ident(tag),tag,int(sys.argv[5]) if len(sys.argv)>5 else 1080,10)
    src=OUT/'profiles'/ident(source)/SLOT
    h=digest(src);f=box.user/SLOT
    assert src.resolve()==src and f.resolve().is_relative_to(OUT/'profiles'/tag)
    f.parent.mkdir(parents=True,exist_ok=True)
    with f.open('xb') as a:a.write(src.read_bytes())
    assert digest(f)==h
    box.deferred['restore.json']=dict(source=source,sha256=h,part=part)
    def ledger(s):return [x for x in s['data']['economy']['ledger'] if x['delta']]
    def ore(s):return s['data']['economy']['hold']['ore']['units']
    def active(s,q):return any(x['on'] and x['text'].startswith(q) for x in s['menu'])
    def inspect(s):print([q['text'] for q in s['menu'] if q['on']][:21],flush=True)
    with box:
        t=Pilot(box)
        a=open_save(t);inspect(a)
        assert a['sit']
        if part in ('full','bid'):
            assert a['dock']=='relay' and a['stage']=='available' and not a['busy'] and not ore(a)
            t.press('本港委托')
            b=t.mark('featured');inspect(b)
            t.press('温室循环泵补给')
            assert not active(t.mark('different-port'),'查看买价')
            t.press('工程物资')
            z=t.mark('four-left');inspect(z)
            t.press('查看买价')
            c=t.mark('offer');inspect(c)
            assert a['credits']==c['credits'] and ledger(a)==ledger(c)
            t.press('返回委托')
            assert t.mark('back')['data']['serial']==a['data']['serial']
            t.press('查看买价')
            t.press('确认')
            d=t.mark('bought');inspect(d)
            entry=ledger(d)[-1]
            assert ore(d)==4 and entry['qty']==4 and entry['kind']=='buy' and entry['good']=='ore' and d['credits']==a['credits']+entry['delta']
            assert d['data']['economy']['stocks']['relay']['ore']==a['data']['economy']['stocks']['relay']['ore']-4
            t.press('返回委托')
            y=t.mark('sold-out')
            assert not active(y,'查看买价')
            if y['busy']:
                t.press('接取委托')
                z=t.mark('waiting')
                assert z['stage']=='available' and ore(z)==4 and z['credits']==d['credits'] and ledger(z)==ledger(d)
                if v!='crossing116':
                    assert '已付款' in str(z['words']) and '接单' in str(z['words'])
                    t.wait(lambda u:u['carrying'] and u['cart'][0]<12,'in transit',24)
                    t.mark('window')
                t.wait(lambda x:not x['busy'],'mineral trolley back',57)
                z=t.mark('mineral-ready');inspect(z)
                if direct:
                    assert '搬运中，可先挑' not in str(z['words'])
                    t.pause(.40)
                    ok=t.mark('parked')
                    assert not ok['busy'] and active(ok,'接取委托') and '搬运车归位后才' not in str(ok['words'])
            t.press('接取委托')
            x=t.mark('accepted');inspect(x)
            assert x['data']['order_key']=='bulk' and x['stage']=='loading' and ore(x)==4
            if part=='bid':return
        if part in ('full','ship'):
            t.press('一键装货')
            t.wait(lambda x:not x['busy'] and x['pending']==0,'load',93)
            if direct:
                t.mark('lift-home')
                t.pause(.45)
            x=t.mark('aboard');inspect(x)
            assert x['stage']=='rendezvous' and sum(x['slot'])==24 and ore(x)==4
            if v!='crossing116':
                t.press('看左舷',1.02)
                p=t.mark('port')
                assert p['slot']==x['slot'] and active(p,'看前排')
                if direct:assert '自营 4 U' in str(p['words'])
                t.press('看前排',.95)
                p=t.mark('bow')
                assert p['slot']==x['slot'] and active(p,'看左舷')
            t.press('航行')
            t.fly('haven')
            t.press('交付并卸货')
            t.wait(lambda x:not x['busy'] and x['pending']==0,'unload',102)
            if direct:t.pause(.54)
            x=t.mark('home');inspect(x)
            assert ore(x)==4 and sum(x['slot'])==4 and x['stage']=='settled'
            if direct:
                assert '自营 4 U' in str(x['words'])
                t.press('查看矿料卖价')
                q=t.mark('direct-quote')
                assert q['stage']=='settled' and q['data']==x['data'] and q['slot']==x['slot']
                assert active(q,'确认卖出') and active(q,'返回交货单')
                t.press('返回交货单')
                u=t.mark('close-quote')
                assert u['data']==x['data'] and u['slot']==x['slot']
                t.press('查看矿料卖价')
            else:t.press('查看新订单')
        if v=='crossing116':
            if part=='sell':t.press('靠港')
            t.press('交易    1')
            e=t.mark('goods');inspect(e)
            t.press('矿料')
            t.press('卖出')
        elif not direct or part=='sell':
            if part=='sell':t.press('本港委托')
            t.mark('unload-quote')
            t.press('查看卖价')
        t.mark('sale')
        t.press('确认')
        b=t.mark('cleared')
        t.wait(lambda x:not x['busy'],'sale complete',75)
        empty=t.mark('empty');assert not sum(empty['slot']) and ore(empty)==0
        rows=ledger(b)
        assert [x['kind'] for x in rows]==['contract','buy','contract','sell']
        assert rows[-1]['qty']==4 and ore(b)==0 and rows[-1]['good']=='ore'
        assert b['credits']==sum(x['delta'] for x in rows)
        assert rows[-1]['profit']==rows[-1]['delta']+rows[1]['delta']
        print([(x['kind'],x['delta']) for x in rows],'margin',rows[-1]['profit'])
        if direct and part!='sell':
            assert empty['stage']=='settled' and b['stage']=='settled'
            t.press('返回交货单')
            u=t.mark('both-paid')
            assert not active(u,'查看矿料卖价') and u['credits']==b['credits'] and ore(u)==0
            t.press('查看新订单')
            m=t.mark('again')
            assert m['stage']=='available' and m['credits']==u['credits'] and ledger(m)==rows
        box.deferred['ore.json']=dict(ledger=rows,credits=b['credits'])
    assert digest(src)==h
if __name__=='__main__':run(*sys.argv[1:5])
