"""Resume at the real empty trolley landing and check the two presentations in one go."""
from flight_marker import Pilot, Cockpit, OUT, SLOT, digest, ident, open_save
import sys,json

def run(version,tag,src,skip=''):
    from crossing import iteration
    live_bill=iteration(version)>=150
    pending_fix=iteration(version)>=149
    origin=OUT/'profiles'/ident(src)/SLOT
    assert origin.resolve()==origin
    info=json.loads(json.loads(origin.read_text('utf-8-sig'))['payload'])
    assert info['stage']=='available' and info['serial']==2
    sha=digest(origin)
    dest=OUT/'profiles'/ident(tag)
    assert not dest.exists()
    c=Cockpit(version,tag,tag,720 if skip=='station' else 1080,10)
    target=c.user/SLOT
    assert target.resolve().is_relative_to(dest)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as f:f.write(origin.read_bytes())
    assert digest(target)==sha
    c.deferred['restore.json']=dict(source=src,sha256=sha)
    labels=c.deferred['text.json']={}
    def mark(name):
        q=t.mark(name)
        labels[name]=dict(words=q['words'],ready=[b['text'] for b in q['menu'] if b['on']])
        return q
    def buy(s):return [x for x in s['data']['economy']['ledger'] if x['kind']=='buy']
    def units(s):return s['data']['economy']['hold']['ore']['units']
    def has(s,prefix):return any(q['on'] and q['text'].startswith(prefix) for q in s['menu'])
    with c:
        t=Pilot(c)
        s=open_save(t)
        assert s['dock']=='relay' and s['stage']=='available' and not s['busy'] and s['credits']==1130 and not units(s)
        if skip!='market':
            assert not s['sit'] and abs(s['at'][0]+492)<24
            t.walk(-613,15)
            t.face(-143,-9,1.05);t.pause(.63);t.mark('aft')
            t.face(164,-9,.75);t.pause(.69);t.mark('service')
            t.walk(-772,1,-10);t.face(180,-12);t.pause(.57)
            a=mark('stand')
            t.walk(-853,0,-10)
            t.face(-153,-23);t.pause(.52);t.mark('clamp')
            t.face(142,-19);t.pause(.52);t.mark('tap')
            t.face(180,22);t.pause(.5);t.mark('top')
            t.face(180,-40);t.go('W',.53);t.pause(.42);u=t.mark('reach')
            assert -910<u['at'][0]<-833,u['at']
            t.face(0,-10);t.pause(.56);mark('passage')
            t.walk(-482,0);t.pause(.38);t.mark('clear')
            assert u['at'][0]<-860
        if not s['sit']:
            t.walk(-216,20);t.walk(572,-54);t.sit()
        if not has(c.action('state'),'接取委托'):
            if has(c.action('state'),'本港委托'):t.press('本港委托')
            else:t.press('靠港')
        if not has(c.action('state'),'接取委托'):t.press('委托    2')
        if has(c.action('state'),'边境补给'):t.press('边境补给')
        m=mark('terms')
        assert has(m,'查看买价') and '12 / 24 U' in m['words'] and str(m['words']).count('余舱')==1
        assert not any('本船累计送达' in x for x in m['words'])
        t.press('账本')
        statement=mark('ledger')
        if pending_fix:
            assert '最近结算' in statement['words'] and any('本船 12 U' in x for x in statement['words']),statement['words']
        if live_bill:
            assert '报酬' in statement['words'] and '-70 CR' in statement['words']
            assert any('结算单' in x for x in statement['words'])
        t.press('委托    2')
        t.press('温室循环泵补给')
        assert not has(mark('south'),'查看买价')
        t.press('工程物资')
        a=mark('quoted')
        assert has(a,'查看买价')
        t.press('查看买价')
        b=mark('parcel')
        assert b['credits']==a['credits']==m['credits'] and not units(b) and buy(a)==buy(b)
        if pending_fix:
            t.pause(1.09)
            held=mark('held')
            assert held['data']['quay_time']>b['data']['quay_time'] and has(held,'确认买入') and buy(held)==buy(b)
            assert '4 / 24 U'in a['words'] and not any('回程一起运'in x for x in a['words'])
            assert held['credits']==b['credits'] and '余 0 U' in held['words']
        t.press('确认')
        d=mark('owned')
        assert buy(d),labels['owned']
        order=buy(d)[-1]
        assert len(buy(d))==len(buy(a))+1 and units(d)==4 and order['qty']==4 and d['credits']==a['credits']+order['delta']
        t.press('返回委托')
        r=mark('combined')
        assert not has(r,'查看买价') and units(r)==4
        if live_bill:
            import re
            assert sum(len(re.findall(r'(?<!\d)4 U',word)) for word in d['words'])==1,d['words']
            assert '实付' in d['words'] and '186 CR' in d['words'] and d['busy']
            assert '搬运车归位后可接单' in r['words'] and not any('买入4 U' in word for word in r['words']),r['words']
            t.wait(lambda q:q['busy'] and sum(q['slot'])==4,'cargo landed, shuttle remains busy',47)
            departure=mark('latched')
            assert departure['busy'] and '搬运车归位后可接单' in departure['words']
        t.wait(lambda a:not a['busy'],'unload ore from trolley',48)
        t.pause(.25)
        m=mark('parked')
        assert has(m,'接取委托') and units(m)==sum(m['slot'])==4
        if pending_fix:
            assert '0 / 24 U' in m['words'] and not has(m,'查看买价') and len(buy(m))==1,m['words']
        if skip=='station':
            assert '已占用' in m['words'] and any('已装船' in word for word in m['words'])
            t.press('船员')
            crew=mark('crew')
            assert '到启明港签约' in crew['words'] and not has(crew,'雇佣')
            t.press('升级')
            t.press('隔热增强')
            cost=mark('insulation')
            assert has(cost,'核对报价') and '700 CR' in cost['words'] and not has(cost,'确认安装')
            t.press('核对报价')
            offer=mark('deduction')
            assert '安装后余额' in offer['words'] and '244 CR' in offer['words'] and offer['credits']==944
            t.press('取消报价')
            cancel=mark('withdrawn')
            assert has(cancel,'核对报价') and '安装后余额' not in cancel['words'] and cancel['credits']==944
            t.press('核对报价')
            t.press('确认安装')
            installed=mark('upgraded')
            assert installed['credits']==244 and len([v for v in installed['data']['economy']['ledger'] if v['kind']=='upgrade'])==1
            t.press('货舱扩容')
            short=mark('declined')
            assert not has(short,'核对报价') and '还缺 656 CR' in short['words'] and short['credits']==244,short['words']
            t.press('补给')
            stock=mark('supply')
            if has(stock,'购买 1 枚泵芯'):
                t.press('购买 1 枚泵芯')
                result=mark('in-stock')
                assert result['credits']==124
            t.press('账本')
            t.press('展开历史流水')
            mark('book')
            t.press('委托    2')
            t.press('工程物资')
        t.press('接取委托')
        end=mark('accepted')
        assert end['stage']=='loading' and end['data']['order_key']=='bulk' and units(end)==4
    assert sha==digest(origin)
if __name__=='__main__':run(*sys.argv[1:])
