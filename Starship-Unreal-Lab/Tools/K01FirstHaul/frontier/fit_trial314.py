"""Exercise the actual ship outfit page. Only copies the known 4,647 CR synthetic station checkpoint."""
import sys,re,uuid,json
from bay_trial306 import Dealer,Cockpit,OUT,attach,board

def fit(version):
    assert re.fullmatch('crossing[0-9]{3,4}',version)
    folder='refit'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(folder,flush=True)
    sim=Cockpit(version,folder,folder,720,3,timeout=143)
    attach(sim)
    with sim as c:
        t=Dealer(c)
        board(c,t)
        def pull():return c.action('state')
        def buttons(a):return [d['text']for d in a['menu']if d['on']]
        def click(title):
            t.press(title,.25);return pull()
        def shot(tag):
            t.pause(.46);t.photo(tag)
        def ledger(a):
            return [(r['rack'],r['delta'],r['added']) for r in a['data']['economy']['ledger'] if r['kind']=='ship_bus']
        a=click('船装')
        print('menu',buttons(a)[-13:],flush=True)
        assert a['sit'] and a['dock']=='haven' and not ledger(a) and a['credits']==4647
        click('分析仪');click('B ');two=click('采集头')
        shot('pair')
        assert '购买并安装' not in buttons(two) and not ledger(two)
        click('C ');three=click('推力调节')
        shot('full')
        assert '购买并安装' not in buttons(three) and not ledger(three)
        print('over',buttons(three)[-7:],three['words'][-12:],flush=True)
        if version=='crossing310':return
        exercise(c,t,three,pull,click,shot,ledger,buttons)

    verify_disk(folder)

def verify_disk(folder):
    import hashlib
    from bay_trial306 import certified,load,SLOT
    assert re.fullmatch(r'refit[0-9]{3,4}-[0-9a-f]{6}',folder)
    root=OUT/'tests'/folder
    user=OUT/'profiles'/folder
    assert load(root/'end.json')['exit']==0 and load(root/'start.json')['user']==str(user)
    path=user/SLOT
    assert path.resolve()==path and path.is_relative_to(OUT/'profiles')
    def ledger(a):
        return [(r['rack'],r['delta'],r['added']) for r in a['data']['economy']['ledger'] if r['kind']=='ship_bus']
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    disk=json.loads(certified(path,digest)['payload'])
    assert ledger({'data':disk})==[(47,-955,144),(107,-465,2),(47,0,0)] and disk['credits']==3227
    installs=[z for z in disk['economy']['rigs'].values() if isinstance(z,dict) and 'rack'in z]
    assert len(installs)==1 and installs[0]['rack']==47 and installs[0]['owned']==146
    print('disk',digest,installs[0],disk['credits'],flush=True)
    return dict(sha=digest,installed=installs[0],credits=disk['credits'])

def exercise(c,t,three,pull,click,shot,ledger,buttons):
    cases={}
    def remember(label,a):
        cases[label]=dict(words=a['words'],actions=buttons(a),credits=a['credits'],rows=ledger(a))
        print(label,[(s[:68])for s in buttons(a)if s.startswith(('试配','购买','撤销','确认'))],ledger(a),flush=True)
    def idle(a):
        assert a['credits']==4647 and not ledger(a)
    def find(a,prefix):
        found=[s for s in buttons(a) if s.startswith(prefix)]
        assert len(found)==1,(prefix,buttons(a))
        return found[0]
    def has(a,values):
        v=' '.join(a['words']+buttons(a)).replace(' ','')
        for x in values:
            assert x.replace(' ','')in v,(x,v[-438:])
    def count(a,n):
        assert len([s for s in buttons(a) if s.startswith('试配')])==n,buttons(a)
        assert '购买并安装' not in buttons(a) and '确认换装' not in buttons(a)
    remember('full',three)
    count(three,1);has(three,['供电不足','散热不足','-9 kW','-5 kW','最少调整 2 槽','465 CR','净载 24 U'])
    idle(three)
    one=click('试配 1');idle(one);find(one,'购买并安装')
    has(one,['A 空位','B 空位'])
    has(one,['推力调节','465 CR'])
    undone=click('撤销试配')
    idle(undone);count(undone,1);has(undone,['-9 kW','-5 kW'])
    click('恢复现装');click('A ');click('分析仪');click('B ');dupe=click('分析仪')
    idle(dupe);count(dupe,1)
    has(dupe,['只能装一件','425 CR']);remember('duplicate',dupe)
    click('恢复现装')
    click('A ');click('推力调节');click('B ');click('叠载架');click('C ');tie=click('保冷机')
    idle(tie);remember('two',tie)
    count(tie,2)
    has(tie,['最少调整 1 槽','新购 910 CR','新购 955 CR','净载 22 U','净载 26 U',
        '供电余量 0 kW','散热余量 1 kW','供电余量 6 kW','散热余量 5 kW'])
    shot('two')
    a=click('试配 1');remember('first',a);idle(a)
    assert '购买并安装'in buttons(a)
    has(a,['910 CR','22 U','0 kW','+1 kW'])
    click('撤销试配');b=click('试配 2')
    remember('second',b);idle(b);has(b,['955 CR','26 U','+6 kW','+5 kW'])
    shot('selected')
    z=click('恢复现装');idle(z)
    assert '购买并安装'not in buttons(z) and '撤销试配'not in buttons(z)
    click('A ');click('推力调节');click('B ');click('叠载架');click('C ');click('保冷机')
    b=click('试配 2');idle(b)
    installed=click('购买并安装');t.pause(.7);installed=pull()
    remember('fitted',installed)
    assert ledger(installed)==[(47,-955,144)] and installed['credits']==3692 and not installed['save']
    assert '购买并安装'not in buttons(installed) and '撤销试配'not in buttons(installed)
    shot('fitted')
    click('A ');hold=click('推力调节');remember('owned',hold)
    # A chosen here, so at least one of the two paid pieces must be disconnected.
    assert ledger(hold)==[(47,-955,144)] and hold['credits']==3692
    count(hold,2);has(hold,['新购 465 CR']);shot('owned')
    click('B ');click('卸下');hand=click('购买并安装');t.pause(.55);hand=pull()
    assert hand['credits']==3227 and ledger(hand)==[(47,-955,144),(107,-465,2)]
    click('A ');click('卸下');click('B ');free=click('叠载架')
    assert '确认换装'in buttons(free)
    click('确认换装');t.pause(.59);again=pull()
    assert again['credits']==3227 and ledger(again)==[(47,-955,144),(107,-465,2),(47,0,0)]
    remember('refitted',again)
    c.deferred['fit.json']=dict(tag=c.version,checks=cases,ledger=ledger(again),remaining=again['credits'],
        changedManually=True,trialUndo=True,noDebitBeforeInstall=True,freeReturn=True)

if __name__=='__main__':fit(sys.argv[1])
