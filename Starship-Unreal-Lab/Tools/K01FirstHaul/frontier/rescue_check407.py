"""Replay T0037 from the selected production kernels. No editor, player profile or network.
Usage: python rescue_check407.py crossing407 <old-route.json> <new-route.json>
"""
import _ctypes, ctypes as c, hashlib, json, sys, tempfile
from pathlib import Path
from native import State,Activity,LIMIT,compile_kernel

ROOT=Path(__file__).resolve().parent
OUT=ROOT.parents[2]/'Automation/Evidence/K01FirstHaul'
def part(raw,a,b):
    i=raw.index(a);return raw[i:raw.index(b,i)]
def bins(e):
    h=e['stocks']['haven'];a=e['agriculture'];m=e['mining']
    return [h['ore'],h['parts'],h['food'],a['parts'],a['food'],m['supplies'],m['food'],m['ore']]
def state(e):
    b=e['district'];q=State(bins(e));q.shift=b['shift']
    q.short[:]=[b['low'].get(k,0)for k in ('haven','farm','mine')]
    for i,m in enumerate(q.moving):m.road,m.units=(b[k+str(i)]for k in ('road','load'))
    assert not e['agriculture']['booking'] and not e['mining']['booking'] and not e.get('charter')
    assert not b.get('transfer',{}).get('out')
    return q
def run(build,old,new):
    assert __debug__ and build.startswith('crossing') and build[8:].isdigit()
    loc=OUT/(build+'-play')
    f=loc/'selection/WayfarerEconomy.cpp';raw=f.read_text('utf-8-sig')
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    base=OUT/'crossing406-play/selection/WayfarerEconomy.cpp'
    rules=part(raw,'#ifndef ZG_DISTRICT_1','#endif')+'#endif\n'
    assert rules in base.read_text('utf-8-sig') and rules in (ROOT/'district.h').read_text('utf8')
    h=part(raw,'#ifndef ZG_RESCUE_1','#endif')+'#endif\n'
    assert h.strip()==(ROOT/'rescue407.h').read_text('utf8').strip()
    # Supply an integer shelf to the exact two production limits. No JSON support in this DLL.
    amounts=part(raw,'    const int parts=FMath::Min3(ZGRescue::Parts','    return parts+food>0')
    text=rules+h+(ROOT/'district_bridge.cpp').read_text('utf8').replace('#include "district.h"','')
    text+=r'''
struct FMath{static int Min3(int p,int q,int r){return smaller(p,smaller(q,r));}};
static int I(const int* shelf,const char* k){return shelf[k[0]=='f'];}
DISTRICT_EXPORT int manifest(const State* s,int* shelf){
    if(!s||!shelf||!sound(*s)||!ZGRescue::due(*s))return 0;
    const auto& x=*s;
''' +amounts+'''
    return parts*100+food;
}
'''
    x,y=[json.loads(p.read_bytes()) for p in (old,new)]
    assert x['valid'] and y['valid'] and x['rows']==y['rows'] and x['doom']==y['doom']
    assert len(x['rows'])==45 and x['rows'][0]['bins']==list(State().qty)
    assert bins(x['state']['economy'])==[0]*8
    report=dict(build=build,compiled=digest(f),region=hashlib.sha256(rules.encode()).hexdigest(),
                before=digest(old),after=digest(new),cases={})
    with tempfile.TemporaryDirectory(prefix='region407-') as td:
        src=Path(td)/'compare.cpp';src.write_text(text,'utf8')
        api=c.CDLL(str(compile_kernel(Path(td),src)))
        try:
            def step(q):
                a=Activity()
                assert api.region_step(q.shift+1,c.byref(q),c.byref(a))
                return list(a.made)
            def from_shelf(q,p,f):
                z=(c.c_int*2)(p,f)
                return divmod(api.manifest(c.byref(q),z),100)
            def replay_route():
                q=State()
                b=x['doom'];e=b['economy']
                cash=0;goods={};trace=[]
                for event in e['ledger']:
                    k=event['kind'];cash+=event['delta']
                    assert cash>=0
                    if k=='district_shift':
                        assert event['through']==q.shift+event['count']
                        for _ in range(event['count']):
                            step(q)
                            assert from_shelf(q,24,16)==(0,0)
                    if k in ('buy','sell'):
                        good,n=event['good'],event['qty']
                        goods[good]=goods.get(good,0)+(n if k=='buy' else -n)
                        assert n>0 and goods[good]>=0 and sum(goods.values())<=24
                        if k=='buy':
                            i={('haven','parts'):1,('haven','ore'):0,('haven','food'):2,('mine_surface','ore'):7}[event['port'],good]
                            assert q.qty[i]>=n
                            q.qty[i]-=n
                        else:assert event['port']=='relay'
                        trace.append([q.shift,cash,list(q.qty)])
                assert cash==b['credits']==570 and all(u==e['hold'][s]['units']for s,u in goods.items())
                assert bytes(q)==bytes(state(e)),(list(q.qty),bins(e),q.shift)
                return dict(steps=len(x['rows']),entries=len(e['ledger']),shift=q.shift,stock=list(q.qty),wallet=cash,exchanges=trace)
            report['reached']=replay_route()
            # The donor follows Restock/Focus every third shift. Compare its debits separately
            # from station consumption. Ledger/save validation runs in the isolated UE client.
            def path(q,live,relay,steps,detail=False):
                first=None;sum3=[0,0,0];tail=0;lots=[];records=[]
                parts,food=relay
                def drift(v,to):return v+max(-8,min(8,to-v))
                for ix in range(steps):
                    made=step(q);turn=q.shift
                    if sum(made) and first is None:first=ix+1
                    sum3=[u+v for u,v in zip(sum3,made)]
                    if ix>=steps-30:tail+=sum(made)
                    if not turn%3:
                        parts=drift(parts,24)
                        food=max(0,drift(food,16)-(6 if turn//3%4==1 else 0))
                    if live and turn%6==0:
                        a,b=from_shelf(q,parts,food)
                        if a or b:
                            sub=[parts,food];pre=list(q.qty)[5:7]
                            parts-=a;food-=b;q.qty[5]+=a;q.qty[6]+=b
                            assert min(parts,food)>=0 and a+pre[0]<=16 and b+pre[1]<=16
                            lots.append(dict(shift=turn,sent=[a,b],relay=[sub,[parts,food]],mine=[pre,list(q.qty)[5:7]]))
                    if detail and (ix<16 or ix%50==49):
                        records.append([turn,list(q.qty),made,sum3[:],sum(e.units for e in q.moving)])
                return dict(first=first,total=sum3,tail=tail,lots=lots,stock=list(q.qty),log=records)
            for scenario,start in [('farm',[16,24,26,0,0,10,8,18]),('full',LIMIT),('zero',[0]*8),('both-empty',[0]*8)]:
                first=[];normal=[];tail=[]
                for offset in range(300):
                    q=State(start);q.shift=offset
                    donor=[0,0] if scenario=='both-empty' else [24,16]
                    u,v=[path(State.from_buffer_copy(q),live,donor,300)for live in (False,True)]
                    if scenario in ('full','farm'):
                        assert u==v and not u['lots'] and u['first']<=4
                    else:
                        assert not any(u['total']) and u['first'] is None and not any(u['stock'])
                        assert len(v['lots'])==1 and v['lots'][0]['sent']==[4,2] and v['first']<=7
                    assert all(v['total']) and v['tail']>0
                    first.append(v['first']);normal.append(u['first'] or 0);tail.append(v['tail'])
                report['cases'][scenario]=dict(phases=len(first),maxWait=max(first),oldMax=max(normal)or None,minimumLast30=min(tail))
            for key in ('doom','state'):
                e=x[key]['economy'];d=e['stocks']['relay'];donor=[d['parts'],d['food']]
                u,v=[path(state(e),live,donor,600,True)for live in (False,True)]
                assert not any(u['stock']) and not u['tail'] and v['tail']>0 and all(v['total'])
                assert len(v['lots'])==1 and v['lots'][0]['sent']==[4,2]
                if key=='doom':
                    for j,r in enumerate((u,v)):
                        original=(x,y)[j]
                        assert r['stock']==bins(original['state']['economy'])
                        assert [row[1]for row in r['log'] if row[0]%50==40]==[k[1]for k in original['after']]
                report[key]=[u,v]
            # Actual donor, partial right to receive, no erasure of reserved slots.
            q=State([0]*8);q.shift=6
            assert from_shelf(q,0,0)==(0,0) and from_shelf(q,3,1)==(3,1)
            q.held[5]=15;q.held[6]=16
            assert from_shelf(q,24,16)==(1,0)
            q.held[5]=q.held[6]=0;q.moving[0].road=1;q.moving[0].units=3
            assert from_shelf(q,24,16)==(0,0)
            r=State([0]*8);r.shift=640;r.short[:]=[6,6,6]
            assert not any(step(r)) and not any(r.qty) and list(r.short)==[6,6,6] and not any(f.units for f in r.moving)
            report['idle641']=True
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    return report
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])),ensure_ascii=False))
