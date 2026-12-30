"""Audit T0063 offline records. No process launch and no changes to gameplay or save files."""
import hashlib
import json
import sys
from pathlib import Path


def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def audit(folder):
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    def load(name):
        return json.loads((folder/(name+'.json')).read_text(encoding='utf-8-sig'))
    rows=load('matrix')['rows']
    wallets,arrivals=load('wallets'),load('arrival')
    phases=(0,9,51)
    strategies=('contract','merchant','on_site','charter','prospect','both','wrong_way')
    samples={(a['initial']['shift'],a['method']):a for a in rows}
    assert set(samples)=={(m,k) for m in phases for k in strategies} and len(rows)==len(wallets)==21
    for (m,k),r in samples.items():
        key=str(m)+'-'+k
        d=wallets[key]
        e=d['economy']
        a=r['initial']
        ledger=e['ledger']
        assert len(ledger)==r['final']['entries'] and fingerprint(d)==r['final']['id']
        assert e['district']['shift']==m+6
        assert a['credits']==r['opening']==5050 and d['credits']==r['final']['credits']
        assert a['dock']==r['final']['dock']=='haven'
        # Adjacent zero-cash district ticks are compacted by the ledger in place.
        original=arrivals[str(m)][0]['economy']['ledger']
        assert len(original)==a['entries'] and original[:-1]==ledger[:len(original)-1]
        prev,cur=original[-1],ledger[len(original)-1]
        if prev!=cur:
            assert prev['kind']=='district_shift' and prev['delta']==0 and prev['through']==m
            assert m<cur['through']<=m+6
            assert cur==dict(prev,through=cur['through'],count=prev['count']+cur['through']-m)
        assert sum(t['count'] for t in ledger if t['kind']=='district_shift')==m+6
        assert abs(r['final']['t']+r['segmentOffset']-a['t']-720)<.021
        assert abs(r['manualSec']+r['availableSec']-720)<.021 and 0<=r['availableSec']<=720
        delta=sum(t.get('delta',0) for t in ledger[a['entries']:])
        assert d['credits']-5050==r['cashChange']==delta
        assert [t['delta'] for t in ledger if t['kind']=='pump_buy']==[-120]
        assert all(not v.get('units') for v in e['hold'].values())
        assert all(v['net']==v.get('fee',0)+v.get('got',0)-v.get('paid',0) for v in r['legs'])
        assert all(v['lease']>0 and v['units']>0 for v in r['analysis'])
        player=sum(v['net'] for v in r['legs']+r['analysis'])
        assert player==r['personal']
        losses=sum(v['net']<0 for v in r['legs']+r['analysis'])
        company=e.get('charter',{})
        assert bool(company)==(k in ('charter','both'))
        private=company.get('state',{})
        pending=private['Bought']+private['Wages'] if private.get('Mode')==1 else 0
        earned=0
        for t in company.get('paid',[]):
            assert t['net']==t['take']-t['cost']-t['wage']
            earned+=t['net']
            losses+=int(t['net']<0)
        assert private.get('Net',0)==earned==r['enterprise']
        assert r['heldCost']==pending and r['fund']==private.get('Float',0)
        cash_equivalent=delta+private.get('Float',0)+pending
        assert cash_equivalent==player+earned-120==r['realized']
        assert cash_equivalent*5==r['netPerHour'] and r['losses']==losses
        assert r['roundsLost']==int(cash_equivalent<0)
    for m in phases:
        before={s:samples[m,s] for s in strategies}
        assert len({r['initial']['id'] for r in before.values()})==1
        assert len({before[s]['local']['state'] for s in ('contract','merchant','on_site')})==1
        assert before['contract']['realized']>0 and before['prospect']['realized']>0
        assert before['wrong_way']['realized']<0
        assert before['charter']['availableSec']==720 and before['charter']['personal']==0
        assert before['on_site']['realized']>=before['contract']['realized']
    assert {samples[m,'merchant']['realized']>samples[m,'contract']['realized'] for m in phases}=={True,False}
    assert {samples[m,'on_site']['local']['taken'] for m in phases}=={0,12}
    assert samples[0,'both']['heldCost']>0
    mature,old,ends=load('mature')
    def equity(d):
        return d['credits']+d['economy']['charter']['state']['Net']
    for mode in ('owner','away'):
        assert equity(ends[mode])-equity(old)==mature['gain'][mode]
        assert ends[mode]['economy']['district']['shift']==old['economy']['district']['shift']+6
    assert mature['company']['owner']==mature['company']['away'] and mature['gain']['owner']>mature['gain']['away']
    solo=load('noCapital')
    assert solo['start']['credits']==0 and 'charter' not in solo['end']['economy']
    assert solo['end']['credits']==solo['leg']['net']-120==1010
    cases,receipts=load('cases'),load('receipts')
    assert set(cases)==set(receipts)=={str(m)+port for m in phases for port in ('mine_surface','agri_surface','relay')}
    for key,case in cases.items():
        invoice=receipts[key]
        offer=case['option']
        assert invoice['before']==offer and not invoice['remote']
        assert offer['show']==(key not in ('51mine_surface','0agri_surface'))
        if not offer['show']:continue
        assert offer['q']==(4 if offer['port']=='relay' else 12)
        assert offer['g']==('food' if offer['port']=='agri_surface' else 'ore')
        assert invoice['units']==offer['q']<=offer['offer']['freeAfter']
        assert invoice['restored'] and not invoice['during'] and not invoice['loaded']
        assert case['start']['credits']-offer['cost']==invoice['paid']
        buys=[(t['good'],t['qty'],t['delta']) for t in invoice['ledger'] if t['kind']=='buy']
        assert buys==[(offer['g'],offer['q'],-offer['cost'])]
    return {m:{s:(samples[m,s]['netPerHour'],samples[m,s]['losses'],samples[m,s]['availableSec']) for s in strategies} for m in phases}


def hour_audit(folder):
    """Separate turnover, capital, delivered margin and imputed hourly rates."""
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    def read(k):return json.loads((folder/(k+'.json')).read_text(encoding='utf-8-sig'))
    hour=read('hour')
    starts=read('arrival')
    assert len(hour)==15
    cases={(v['shift'],v['mode']):v for v in hour}
    assert set(cases)=={(p,k) for p in (0,9,51) for k in ('charter','contract','merchant','on_site','both')}
    out=[]
    for (phase,kind),v in cases.items():
        start=starts[str(phase)][0]
        end=v['final']
        e=end['economy']
        paid=e.get('charter',{}).get('paid',[])
        ledger=e['ledger']
        assert start['credits']==5050 and start['flight']['dock']==end['flight']['dock']=='haven'
        assert e['district']['shift']==phase+30
        assert [t['delta'] for t in ledger if t['kind']=='pump_buy']==[-120]
        assert start['credits']+sum(q['delta'] for q in ledger)==end['credits']
        assert not any(z.get('units') for z in e['hold'].values())
        assert v['deliveries']==len(paid)<16
        assert v['company']==sum(r['take']-r['wage']-r['cost'] for r in paid)
        book=e.get('charter',{}).get('state',{})
        assert bool(book)==(kind in ('charter','both'))
        assert book.get('Net',0)==v['company']
        pending=book['Bought']+book['Wages'] if book.get('Mode')==1 else 0
        assert pending==v['inFlight']
        legs=v['legs']
        assert len(legs)==v['rounds']*2 and bool(legs)==(kind!='charter')
        assert v['returns']==sum(z.get('units',0)>0 for z in legs)
        assert v['losses']==sum(z['net']<0 for z in legs+paid)
        for i,z in enumerate(legs):
            assert z['to']==('haven' if i%2 else 'mine_surface')
            assert z['net']==z.get('fee',0)+z['got']-z.get('paid',0)
            if z.get('order'):assert z['order']=='relief' and z['fee']==z['offered']
            if z.get('units'):
                assert z['sold']=={'ore':z['units']}
                assert kind in ('both','on_site','merchant')
                if kind!='merchant':assert z['suggested'] and z['units']==12
        assert v['net']==sum(z['net'] for z in legs)+v['company']-120
        assert v['net']==end['credits']-start['credits']+book.get('Float',0)+pending
        assert abs(3600-v['unscheduled']-sum(z[k] for z in legs for k in ('load','fly','unload','wait')))<.01
        assert 0<=v['unscheduled']<=3600
        out.append({k:a for k,a in v.items() if k not in ('final','legs')})
    for m in (0,9,51):
        assert cases[m,'contract']['net']>cases[m,'charter']['net']
        assert cases[m,'both']['net']>cases[m,'charter']['net']
        assert cases[m,'on_site']['net']>=cases[m,'contract']['net']
    return out


if __name__=='__main__':
    root=Path(sys.argv[1])
    print(audit(root))
    print(hour_audit(root))
