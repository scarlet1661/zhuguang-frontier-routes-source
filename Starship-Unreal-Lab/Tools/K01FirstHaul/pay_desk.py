"""Resume from a signed paid ticket. Spend on insulation and one pump."""
from flight_marker import Pilot, Cockpit, OUT, SLOT, digest, ident, open_save
import sys,json

def run(version,tag,src):
    origin=OUT/'profiles'/ident(src)/SLOT
    assert origin.resolve()==origin
    info=json.loads(json.loads(origin.read_text('utf-8-sig'))['payload'])
    assert info['stage']=='available' and info['serial']==2
    sha=digest(origin)
    dest=OUT/'profiles'/ident(tag)
    assert not dest.exists()
    c=Cockpit(version,tag,tag,720,5)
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
        if not s['sit']:
            t.walk(-216,20);t.walk(572,-54);t.sit()
        if not has(c.action('state'),'接取委托'):
            if has(c.action('state'),'本港委托'):t.press('本港委托')
            else:t.press('靠港')
        if not has(c.action('state'),'接取委托'):t.press('委托    2')
        def history(name):
            t.press('账本')
            if has(c.action('state'),'展开历史流水'):t.press('展开历史流水')
            return mark(name)
        a=history('lines')
        t.press('升级')
        t.press('隔热增强')
        mark('insulation')
        t.press('核对报价')
        d=mark('deduction')
        t.press('确认安装')
        r=mark('upgraded')
        assert r['credits']==430 and len([v for v in r['data']['economy']['ledger'] if v['kind']=='upgrade'])==1
        t.press('货舱扩容')
        f=mark('declined')
        t.press('补给')
        mark('supply')
        from exceptions import failed,twice,saved
        assert target==saved(c)
        def unchanged(p):
            assert p['credits']==430 and p['data']['economy']==f['data']['economy']
        t.press('选购抢修包')
        k=mark('kit')
        unchanged(k)
        t.press('返回报价')
        unchanged(c.action('state'))
        t.press('选购泵芯')
        unchanged(mark('core'))
        t.press('升级')
        t.press('补给')
        w=mark('abandoned')
        unchanged(w)
        assert has(w,'选购泵芯') and not has(w,'确认购买')
        t.press('选购泵芯')
        assert failed(t,'确认购买','core')=='确认购买'
        v=mark('hold')
        unchanged(v)
        once=twice(t,'确认购买','retry')
        assert once['credits']==310 and len([x for x in once['data']['economy']['ledger'] if x['kind']=='pump_buy'])==1
        assert not has(once,'选购泵芯') and not has(once,'确认购买')
        m=mark('in-stock')
        b=history('book')
        t.press('补给')
        t.press('选购抢修包')
        h=mark('kit-quote')
        assert h['credits']==310 and '118 CR' in h['words']
        assert failed(t,'确认购买','kit')=='确认购买'
        g=twice(t,'确认购买','kit-paid')
        assert g['credits']==192 and has(g,'选购抢修包') and not has(g,'确认购买')
        assert len([x for x in g['data']['economy']['ledger'] if x['kind']=='kit_buy'])==1
        t.press('选购抢修包')
        t.press('确认购买')
        packed=mark('fully-stocked')
        assert not has(packed,'选购') and not has(packed,'确认购买')
        assert packed['data']['economy']['repair_kits']==2 and packed['data']['economy']['pump_cores']==1
        final=history('final')
        t.pause(.31)
    readback=json.loads(json.loads(target.read_text('utf-8-sig'))['payload'])
    assert readback['economy']==final['data']['economy'] and readback['credits']==final['credits']
    assert {'净收支','-820 CR','上次结算后','-700 CR','-120 CR'}<=set(b['words'])
    assert set(['312 CR','118 CR'])<=set(k['words']) and {'310 CR','120 CR'}<=set(labels['core']['words'])
    assert {'已满','泵芯已入柜    −120 CR'}<=set(m['words']),m['words']
    assert sha==digest(origin)
    for k in (a,b):
        assert not {'BR-001','售货损益','已实现'}.intersection(k['words']),k['words']
    assert m['credits']==310==b['credits'] and not any('随船泵芯已备齐' in x for x in m['words'])
    assert not has(f,'核对报价') and '还缺 470 CR' in f['words'] and not any('已安装' in x for x in f['words'])
    assert '430 CR' in d['words'] and d['credits']==1130
    assert has(r,'查看下一级') and {'实付','已安装','700 CR'}<=set(r['words']),r['words']
if __name__=='__main__':run(*sys.argv[1:])
