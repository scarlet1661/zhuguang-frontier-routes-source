"""Real offer and wait selector. The replay step uses in-memory session copies,
never the profile in use. Restrict the UI check to the isolated test save.
"""
from slot_trial333 import version,WATER,Dealer,Cockpit,OUT,digest,load,board,ledger,enabled,store,flat
from bay_trial306 import attach
from origin_play350 import checkend
import sys,uuid,math

def checks(replays):
    assert replays['same'] and len(replays)==19
    for i in range(3):
        for j in range(3):
            for fail in range(2):
                row=replays[f'{i}{j}{fail}']
                assert row.get('ok'),(i,j,fail,row)
                assert row['warm']==(.18,.09,.108)[i] and row['capacity']==row['actual_space']==[24,20,22][i]
                assert row['safe']==int(4/row['warm']) and row['chance']==40
                assert all(row[p]>0 for p in ('launch','final','quantum_and_approach'))
                assert row['seconds']==math.ceil(row['launch']+row['final']+row['quantum_and_approach'])+(60 if j==2 else 0)
                q=row['sale']
                cash=row['after']-row['before']
                assert row['purchase']['qty']==q['qty']==4 and row['purchase']['quality']==100
                assert row['low']<=row['actual']+1e-6 and row['actual']<=row['high']==100
                assert row['min']<=cash<=row['max'] and cash==q['total']
                assert row['receipt']['delta']==cash and row['receipt']['kind']=='sell'
                assert row['receipt']['good']=='medicine' and row['receipt']['qty']==4
                if not fail:assert row['actual']==100 and cash==row['max']
                else:
                    assert row['thermal']['event']!='none' and row['actual']<100
                    # Closed form of the right-hand thermal sum, not the implementation loop.
                    n=round(20*(row['seconds']-row['thermal']['trigger_at']))+1
                    dy=row['warm']*.05
                    first=math.floor(4/dy)
                    last=min(n,math.floor(18/dy))
                    loss=(((first+1+last)*dy*.5-4)*max(last-first,0)+max(0,n-last)*14)*.004
                    assert abs(row['actual']-max(0,100-loss))<.011,(row['actual'],loss)
    for j in range(3):
        base,chill,kit=(replays[f'{i}{j}1'] for i in range(3))
        assert chill['actual']>=kit['actual']>=base['actual']
        assert chill['sale']['total']>=kit['sale']['total']>=base['sale']['total']
        assert len({r['purchase']['total'] for r in (base,chill,kit)})==1
    assert replays['001']['seconds']!=replays['011']['seconds']
    assert replays['011']['seconds']+60==replays['021']['seconds']

def trial(n):
    assert __debug__
    v,same=version(n)
    key='chill'+n+'-'+uuid.uuid4().hex[:6]
    print('profile',key,flush=True)
    c=Cockpit(v,key,key,720,4,timeout=160)
    attach(c)
    rec={'source':same,'seed':WATER[1],'steps':{}}
    with c:
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        c.deferred['trace355.json']=rec
        t=Dealer(c); board(c,t)
        first=c.action('state')
        def at(name,photo=False):
            t.pause(.2)
            s=c.action('state')
            assert s['dock']=='haven' and s['sit'] and ledger(s)==ledger(first)
            rec['steps'][name]={'buttons':enabled(s),'words':s['words'],'ledger':ledger(s)}
            if photo:t.photo(name)
            print(name,flat(s)[-109:],flush=True)
            return s
        matrix=c.action('state','cold355')['cold355']
        c.deferred['matrix355.json']=matrix
        print('replays',[(k,a.get('failed',a.get('actual'))) for k,a in matrix.items() if k!='same'],flush=True)
        t.press('药品')
        for _ in range(3):c.key('Right');t.pause(.15)
        t.press('买入')
        q=at('offer',True)
        t.press('冷链估价')
        ontime=at('time',True)
        t.press('+60')
        delayed=at('late',True)
        t.press('+120')
        later=at('later')
        t.press('准点')
        repeated=at('again')
        t.press('返回交易')
        back=at('back')
        t.press('取消报价')
        at('cancel')
    checkend(c)
    checks(matrix)
    assert all(any(v.startswith('确认买入') for v in enabled(a)) for a in (q,back))
    assert all('确认买入' not in enabled(a) and '返回交易' in enabled(a) for a in (ontime,delayed,later))
    assert '试装4U' in flat(q) and '试装4U' in flat(back)
    for name in ('time','late','later','again'):
        a=rec['steps'][name]
        compact=''.join(''.join(a['words']).split())
        assert '冷链20U'in compact and '通用24U'in compact
        assert all(w in compact for w in ('22秒内转运','44秒内转运','品质','正常到港','4U','当前最多损失'))
        assert any('秒'in b for b in a['buttons'])
    assert flat(ontime)!=flat(delayed) and flat(ontime)==flat(repeated)
    assert load(c.target/'matrix355.json')==matrix
    print('passed',key,flush=True)
if __name__=='__main__':trial(*sys.argv[1:])
