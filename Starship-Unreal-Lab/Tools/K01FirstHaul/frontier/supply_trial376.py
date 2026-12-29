"""T0036. Offscreen player actions at the original agricultural checkpoint."""
from slot_trial333 import version, Dealer, Cockpit, OUT, SLOT, digest, load, enabled, store
from pathlib import Path
import sys, uuid, json, time, re, sqlite3, contextlib
src=OUT/'profiles/pasture123'/SLOT
pin='1355692a12518190f17759ee42eeaf03749a60e805d5e04b0aa986d47f7f64ee'

def live(ticket):
    if not ticket:return
    db=OUT.parents[1]/'HarborDesk/desk.sqlite3'
    with contextlib.closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=2)) as con:
        assert con.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert con.execute("SELECT id FROM tasks WHERE state='W'").fetchone()==('T0036',)
def reconcile(steps):
    """Cross a meal shift without mistaking net inventory for a delivery."""
    if 'cancel' in steps:
        before=steps['offer']
        for k in ('quote','cancel','reprice'):
            for f in ('farm','hub','credits','slot','ledger'):
                assert steps[k][f]==before[f],(k,f)
        buys=[e for e in steps['aboard']['ledger'] if e['kind']=='buy' and e.get('good')=='food']
        assert len(buys)==1 and buys[0]['qty']==4 and buys[0]['port']=='agri_surface'
        assert before['farm']-steps['paid']['farm']==4
        assert buys[0]['delta']==steps['aboard']['credits']-before['credits']<0
        assert steps['aboard']['credits']==steps['arrival']['credits']
        assert sum(steps['aboard']['slot'])==sum(steps['arrival']['slot'])==4
    q,unloaded,out=steps['sell'],steps['unloading'],steps['settled']
    sales=[x for x in out['ledger'] if x['kind']=='sell' and x.get('good')=='food']
    assert len(sales)==1 and sales[0]['qty']==4 and sales[0]['port']=='haven'
    assert sales[0]['delta']==out['credits']-q['credits']>0
    assert unloaded['credits']==out['credits'] and unloaded['busy']
    assert sum(q['slot'])==4 and not sum(out['slot']) and not out['busy']
    rack=[x for x in out['ledger'] if x['kind']=='trade_rack' and x.get('port')=='haven' and x.get('good')=='food']
    assert len(rack)==1 and rack[0]['from']==0 and rack[0]['to']==4 and rack[0]['delta']==0
    assert out['ledger'].index(sales[0])<out['ledger'].index(rack[0])
    a,b=q['board'],out['board']
    assert b['sold'].get('food',0)-a['sold'].get('food',0)==4
    shifts=b['shift']-a['shift']
    assert shifts in (0,1)
    # For a single boundary only previously assigned loads can land. Road 3 is farm→hub.
    inbound=sum(a['load'+i] for i in ('0','1') if a['road'+i]==3) if shifts else 0
    eaten=b['dining'].get('haven',0)-a['dining'].get('haven',0)
    assert eaten>=0 and (shifts or not eaten)
    assert q['hub']+inbound+4-eaten==out['hub']
    return dict(stockBefore=q['hub'],inbound=inbound,player=4,eaten=eaten,stockAfter=out['hub'],
                shifts=shifts,received=sales[0]['delta'],cost=sales[0]['cost'],balance=out['credits'])

def test(n,ticket='',height='720',source=''):
    assert __debug__ and re.fullmatch(r'\d{3}',n) and height in ('720','1080')
    live(ticket)
    v,stamp=version(n)
    name='market'+n+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    original=src
    code=pin
    if source:
        assert re.fullmatch('market'+n+'-[0-9a-f]{6}',source)
        original=OUT/'profiles'/source/SLOT
        code=digest(original)
    assert original.resolve()==original and digest(original)==code
    c=Cockpit(v,name,name,int(height),5,timeout=550)
    dest=c.user/SLOT
    assert not any(c.user.iterdir()) and dest.resolve()==dest and c.user.parent==OUT/'profiles'
    dest.parent.mkdir(parents=True)
    with dest.open('xb')as out:out.write(original.read_bytes())
    assert digest(dest)==code and dest.stat().st_nlink==1
    rec=dict(profile=name,game=stamp,seed=code,steps={},legs=[])
    with c:
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        c.deferred['trade.json']=rec
        t=Dealer(c)
        def state():
            s=c.action('state')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return s
        def view(label,photo=False):
            t.pause(.29);s=state();d=s['data'];e=d['economy'];b=e.get('district',{})
            row={k:s[k]for k in ('dock','time','to','slot','busy','credits','stage','message','words')}
            row.update(buttons=enabled(s),shift=b.get('shift'),clock=d.get('district_elapsed'),
                       board=b,hold=e.get('hold'),farm=e['agriculture']['food'],hub=e['stocks']['haven']['food'],
                       ledger=e['ledger'][-6:])
            rec['steps'][label]=row
            print(label,row['dock'],row['to'],row['stage'],row['shift'],row['clock'],row['farm'],row['hub'],row['credits'],str(row['slot']),flush=True)
            if photo:t.photo(label)
            return s
        def can(k):return [x for x in enabled(state())if x.startswith(k)]
        def act(*options):
            live(ticket)
            for k in options:
                found=can(k)
                if len(found)==1:
                    t.press(found[0],.48);return
            raise ValueError((options,enabled(state())))
        def market():
            if not can('交易'):act('F2靠港')
            act('交易');act('食品')
        def plan():
            def target(order):
                if not can('异地机会'):
                    if not can('委托2'):act('F2靠港')
                    act('委托2','委托 ')
                act('异地机会')
                act(order)
                act('查看航线')
                act('设为目的地')
                t.pause(.47)
                act('返回   Esc')
            if 'district' not in state()['data']['economy'] and state()['to']=='haven':
                # Schema 9 starts its local economy on the next committed course,
                # not simply by opening the previous receipt.
                target('石脊矿料外运')
            if state()['to']!='haven':target('青禾地表补给')
            assert state()['to']=='haven'
        def transit():
            live(ticket)
            if not can('F1航行') and can('返回'):act('返回')
            if can('F1航行'):act('F1航行')
            c.key('C')
            t.wait(lambda z:z['move'] and not z['dock'],'departure',18)
            seen=set();end=time.monotonic()+210
            while time.monotonic()<end:
                live(ticket);s=c.latest
                key=(s['leg'],s['qPhase'],s['docking'],s['dock'])
                if key not in seen:
                    rec['legs'].append([s['time'],*key]);seen.add(key)
                    print('leg',rec['legs'][-1],flush=True)
                if s['dock']=='haven':break
                assert not s.get('navFail') and s.get('save')!='failed'
                t.pause(.61)
            t.pause(1.1)
            assert c.latest['dock']=='haven'
        try:
            t.wait(lambda z:z['title'] and not z['cover'],'entry',48)
            t.pause(.76);act('继续游戏')
            t.wait(lambda z:z['started'] and not z['cover'],'resume',43);t.pause(1.7)
            initial=view('opened')
            assert initial['sit'] and initial['dock'] in ('agri_surface','haven')
            if initial['dock']=='agri_surface':
                if initial['stage']=='settled':
                    if not can('查看新订单') and not can('下一趟'):act('F3作业','F1航行')
                    act('查看新订单','下一趟')
                plan()
                if not sum(c.latest['slot']) and not c.latest['busy']:
                    market()
                    s=view('offer')
                    assert 'district' in s['data']['economy'] and s['credits']>=240
                    for _ in range(3):c.key('Right');t.pause(.26)
                    act('买入')
                    q=view('quote',True)
                    assert '4U'in ''.join(''.join(q['words']).split()) and q['credits']==s['credits'] and not q['busy']
                    act('取消报价')
                    a=view('cancel')
                    assert a['credits']==s['credits'] and not a['busy'] and not sum(a['slot'])
                    act('买入')
                    q=view('reprice')
                    assert '4U'in ''.join(''.join(q['words']).split())
                    act('确认买入')
                    t.wait(lambda z:z['busy'],'loading',8)
                    view('paid')
                if c.latest['busy']:t.wait(lambda z:not z['busy'],'cart',82)
                done=view('aboard')
                assert sum(done['slot'])==4 and done['data']['economy']['hold']['food']['units']==4
                transit()
            dock=view('arrival')
            assert dock['dock']=='haven' and sum(dock['slot'])==4
            assert dock['data']['economy']['hold']['food']['units']==4
            market()
            # Both buying and selling may be available. Only choose the actual carried 4 U.
            stock=view('counter')
            qty=[int(q.split()[0]) for q in stock['words'] if re.fullmatch(r'[0-9]+ U',q)]
            if can('最多'):act('最多')
            elif qty and 1<=qty[-1]<=4:
                for _ in range(4-qty[-1]):live(ticket);c.key('Right');t.pause(.28)
            act('卖出')
            bid=view('sell',True)
            assert '4U'in ''.join(''.join(bid['words']).split()) and bid['credits']==dock['credits']
            act('确认卖出')
            t.wait(lambda z:z['busy'],'unloading',8)
            view('unloading')
            t.wait(lambda z:not z['busy'],'sold',85)
            finish=view('settled')
            assert not sum(finish['slot']) and finish['credits']>dock['credits'] and not finish['busy']
            rec['balance']=reconcile(rec['steps'])
            assert digest(src)==pin and digest(original)==code
        except BaseException:
            s=view('failure',True)
            print(enabled(s)[:36],s['words'][-17:],s['message'],flush=True)
            raise
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and end['requested']==end['ack'] and end['normalWindowChecks']>0
    live(ticket)
    print('OK',name,flush=True)
if __name__=='__main__':test(*sys.argv[1:])