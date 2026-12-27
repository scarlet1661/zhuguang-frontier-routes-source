"""T0044. From the signed zero-credit arrival only. No field or clock setters."""
import hashlib
import json
import re
import shutil
import sys
import uuid
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load
BASE='0e0279033e676068670acb3972d745eaba60680bda2195b1d2a2fce801bde8a3'

def economy(s):return s['data']['economy']
def lot(s):return economy(s).get('assay',{})
def active(s):return [i['text'] for i in s['menu'] if i['on']]
def has(s,label):return any(b.startswith(label) for b in active(s))

def trial(tag,route):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag) and route in ('data','share')
    key='earn'+tag[8:]+'-'+uuid.uuid4().hex[:6]+route[0]
    print(key,flush=True)
    origin=OUT/'tests'/'desk189-e84d1c'/'prospector.json'
    assert origin.resolve()==origin and hashlib.sha256(origin.read_bytes()).hexdigest()==BASE
    payload=json.loads(load(origin)['payload'])
    assert payload['credits']==0 and payload['stage']=='available' and 'rigs' not in payload['economy']
    assert all(r['delta']==0 for r in payload['economy']['ledger'])
    assert all(not h['units'] for h in payload['economy']['hold'].values())
    run=Cockpit(tag,key,key,720,3,timeout=315)
    target=run.user/SLOT
    assert not any(run.user.iterdir()) and target.resolve()==target and target.is_relative_to(run.user)
    target.parent.mkdir(parents=True)
    shutil.copyfile(origin,target)
    with run as c:
        pilot=Dealer(c)
        log=[]
        def state():return c.action('state')
        def record(name,pic=False):
            s=state()
            e=economy(s)
            assert s['dock']=='belt_mine' and s['stage']=='available' and not s['save'],s['message']
            assert 'rigs' not in e and not e.get('legacy_paid')
            assert s['credits']==sum(x['delta'] for x in e['ledger'])
            assert s['credits']>=0
            trace=dict(name=name,balance=s['credits'],phase=lot(s).get('phase',0),
                       batch=lot(s).get('batch'),ore=e['hold']['ore']['units'],due=lot(s).get('due',0),
                       buttons=active(s),words=s['words'],busy=s['busy'],ack=s.get('ack',0))
            log.append(trace)
            if pic:pilot.photo(name.lower())
            print(name,trace['balance'],trace['phase'],trace['ore'],trace['due'],flush=True)
            return s
        def act(label,name,pic=False,timeout=15):
            pilot.wait(lambda x:has(x,label),label,timeout)
            pilot.press(label,.67)
            return record(name,pic)
        def drill(site,first=False):
            before=act(site,'probe-'+site,first)
            assert has(before,'取芯') and not has(before,'调取样芯'),active(before)
            if first:
                assert before['credits']==0
                assert '借用探针' in before['words'],before['words']
            started=act('取芯','drill-'+site)
            assert started['credits']==before['credits']
            slot=site[0].lower()
            core=economy(started)['survey_tray'][slot]
            assert not core['read'] and not core['spent'] and core['trace']==4
            result=act('分析样芯','terms-'+site,first,28)
            assert result['credits']==before['credits'] and lot(result)['phase']==2
            assert lot(result)['line']==4 and lot(result)['rock']==('A07','B03','C00','E04').index(site)
            assert has(result,'卖断资料及采权') and has(result,'分成开采')
            if first:
                assert '免租' in ' '.join(active(result)) and not has(result,'租机自采')
            return result
        def paid_lease(site):
            quote=drill(site)
            assert has(quote,'租机自采') and '免租' not in ' '.join(active(quote))
            cost,=[int(re.search(r'(\d+)\s*CR',b).group(1))for b in active(quote)if b.startswith('租机自采')]
            started=act('租机自采','reinvest',True)
            assert cost==lot(started)['cost'] and cost>0
            assert (lot(started)['phase'],started['credits'])==(3,quote['credits']-cost)
            return started
        board(c,pilot)
        arrival=record("arrival")
        assert arrival['sit'] and not arrival['credits'] and not arrival['busy']
        assert economy(arrival)['ledger'][:len(payload['economy']['ledger'])]==payload['economy']['ledger']
        act('勘探采掘','desk')
        if route=='data':
            for i,site in enumerate(('B03','C00','A07')):
                offered=drill(site,i==0)
                receipt=act('卖断资料及采权','rights-'+site,not i)
                value=receipt['credits']-offered['credits']
                assert value>0 and not receipt['busy']
                assert economy(receipt)['survey_tray'][site[0].lower()]['spent']
                assert lot(receipt)['phase']==0 and not has(receipt,'卖断资料及采权')
                again=act(site,'used-'+site)
                assert not any(has(again,k)for k in ('取芯','调取样芯','分析样芯','卖断资料及采权','分成开采'))
                assert again['credits']==receipt['credits']
            last=paid_lease('E04')
        else:
            drill('B03',True)
            cut=act('分成开采','share',True)
            assert lot(cut)['phase']==3 and lot(cut)['share']==6500 and not cut['credits']
            brought=act('装入货舱','on-fork',False,50)
            count=lot(brought)['units']
            assert count>0 and brought['busy'] and lot(brought)['phase']==5
            pilot.wait(lambda s:not s['busy'],'to ship',80)
            pilot.pause(.6)
            work=record('loaded',True)
            assert economy(work)['hold']['ore']['units']==count and not has(work,'委托精炼')
            washed=act('自行分选','wash')
            assert not washed['credits'] and not lot(washed)['cost']
            packed=act('复核并封箱','refined',True,60)
            assert lot(packed)['phase']==7 and not packed['credits'] and lot(packed)['metal']<=lot(cut)['metal']
            paid=act('本港交售','selling',True)
            assert paid['credits']>0 and lot(paid)['due']==count and paid['busy']
            assert not has(paid,'本港交售')
            pilot.wait(lambda s:not s['busy'],'to warehouse',85)
            pilot.pause(.7)
            posted=record('posted',True)
            assert not lot(posted)['due'] and not economy(posted)['hold']['ore']['units']
            assert posted['credits']==paid['credits']
            last=paid_lease('C00')
        journal=economy(last)['ledger']
        receipts=[r for r in journal if r['kind']=='assay_work']
        assert all(r['kind']=='assay_work' for r in journal if r['delta'])
        assert len({r['batch'] for r in receipts if r['delta']>0})==(3 if route=='data' else 1)
        assert [r['op'] for r in receipts]==([3,3,3,5] if route=='data' else [4,6,7,9,10,5])
        c.deferred['earn.json']=dict(steps=log,original=BASE,ledger=journal,route=route,assay=lot(last))
    end=load(run.target/'end.json')
    assert end['exit']==0 and end['ack']==end['requested'] and not end['closeTimeout']
    print(key,route,'ok',flush=True)
if __name__=='__main__':trial(*sys.argv[1:])
