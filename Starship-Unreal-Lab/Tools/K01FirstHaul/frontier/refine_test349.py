"""Decision test on identical cut-and-loaded lots. Only local sales: no flight fee or invented wage."""
import ctypes as ct
import _ctypes
import collections
import hashlib
import json
import tempfile
from pathlib import Path
from native import compile_kernel
from prove_assay import BRIDGE,Lot,Posting,source,HERE,READ,SHARE,HIRE,LOAD,WASH,MILL,PACK,SELL
OUT=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
REPORT=r'''
TEST int offer(const Lot* lot,int method,int start,int then,int* out){
    const auto q=FRefine349::Preview(*lot,method==Mill,lot->Rock,Belt,start,24-lot->Units);
    if(!q.Wait)return 0;
    int facts[]={q.Wait,q.Fee,q.Packed.Metal,q.Profit(then),q.NextShift(then),
                 net(q.Packed,Belt,then)-q.Packed.Cost};
    for(int i=0;i<6;++i)out[i]=facts[i];
    return 1;
}
'''
def run(version='349'):
    assert __debug__ and version.isdigit()
    rule=(HERE/'mill_offer349.inl').read_text('utf8')
    kit=source()
    folder=OUT/('crossing'+version+'-play')/'selection'
    page=(folder/'WayfarerWorkbench298.inl').read_text('utf-8-sig')
    for tag in ('301','348',version):
        header=(OUT/('crossing'+tag+'-play')/'selection'/'WayfarerEconomy.h').read_text('utf-8-sig')
        assert kit.strip() in header
    assert page.count(rule.strip())==1 and 'quote.Profit(WFEconomy::ProspectTime(' in page
    assert 'cash>=mill.Fee' in page and '按本班价估算' not in page
    old=(OUT/'crossing348-play/selection/WayfarerWorkbench298.inl').read_text('utf-8-sig')
    assert 'p.Phase=SA::Ingot;' in old and 'SA::net(p,place,at)-p.Cost' in old
    with tempfile.TemporaryDirectory(prefix='ZG-Wash-') as td:
        d=Path(td)
        p=d/'compare.cpp'
        p.write_text('\n'.join((kit,rule,BRIDGE,REPORT)),encoding='utf8')
        api=ct.CDLL(str(compile_kernel(d,p)))
        try:result=verify(api)
        finally:_ctypes.FreeLibrary(api._handle)
    result.update(version=version,page=hashlib.sha256(page.encode('utf8')).hexdigest())
    return result

def verify(lib):
    assert lib.size(0)==ct.sizeof(Lot) and lib.size(1)==ct.sizeof(Posting)
    def act(x,op,t,cash=0,valid=True):
        b=bytes(x)
        post=Posting()
        assert bool(lib.run(ct.byref(x),ct.byref(post),op,1,rock,t,24 if op in (LOAD,HIRE,SHARE) else 24-x.units,cash))==valid
        if not valid:assert b==bytes(x)
        return post
    wins=collections.Counter()
    bands=collections.Counter()
    missing=changes=flips=compared=0
    examples={}
    largest=deadline=None
    def stamp(base,phase,elapsed):
        # Phase 1 is the ore bid, 2 and 3 are concentrate bids. Compare
        # alternative starts at the same port, with the same physical lot.
        t=base//120
        return (t+(phase-1-t)%5)*120+elapsed
    for window in range(60):
        for rock,site in enumerate(('A07','B03','C00','E04')):
            for line in range(1,8):
                sourceLot=Lot()
                act(sourceLot,19+line,window*480)
                act(sourceLot,READ,sourceLot.ready)
                for plan in (SHARE,HIRE):
                    ore=Lot.from_buffer_copy(sourceLot)
                    initial=400
                    cut=act(ore,plan,sourceLot.ready,initial)
                    assert cut.delta==-ore.cost and (ore.cost==0)==(plan==SHARE)
                    balance=initial+cut.delta
                    load=act(ore,LOAD,ore.ready,balance)
                    assert load.cargo==ore.units and ore.phase==5 and not load.delta
                    band='low' if ore.gangue<1500 else 'medium' if ore.gangue<3000 else 'high'
                    frozen=bytes(ore)
                    def run_case(phase,elapsed):
                        nonlocal missing,changes,flips,compared
                        t=stamp(ore.ready,phase,elapsed)
                        assert t>=ore.ready
                        routes={}
                        for label,op in (('raw',SELL),('wash',WASH),('mill',MILL)):
                            x=Lot.from_buffer_copy(ore)
                            fee=wait=0
                            after=balance
                            if op!=SELL:
                                view=(ct.c_int*6)()
                                # The widget may have been built before a new quote crosses a shift.
                                assert lib.offer(ct.byref(ore),op,t-elapsed+45,t,view) and bytes(ore)==frozen
                                wait,fee,metal,net,cross,old=view
                                assert fee==(12*ore.units if op==MILL else 0)
                                assert wait==(4+ore.units if op==MILL else 5+2*ore.units+ore.gangue//400)
                                assert cross==int(elapsed+wait>=120)
                                if op==MILL:
                                    act(x,op,t,fee-1,False)
                                    missing+=1
                                work=act(x,op,t,fee)
                                assert work.delta==-fee and x.ready==t+wait and work.fee==fee
                                after+=work.delta
                                assert x.cost==ore.cost+fee and x.metal==metal
                                act(x,PACK,x.ready-1,after,False)
                                seal=act(x,PACK,x.ready,after)
                                assert x.phase==7 and not seal.delta
                            assert x.metal+x.lost==ore.metal+ore.lost
                            sale=act(x,SELL,t+wait,after)
                            assert sale.delta==sale.sold>0 and sale.cargo==-ore.units
                            assert x.transfer==ore.units and sale.material==x.metal
                            assert lib.store(ct.byref(x),x.transfer,t+wait)==1 and x.transfer==0
                            act(x,SELL,t+wait,after+sale.delta,False)
                            final=after+sale.delta
                            if op==SELL:old=net=final-initial
                            else:assert net==final-initial
                            routes[label]=dict(wait=wait,fee=fee,freight=0,metal=x.metal,loss=x.lost-ore.lost,
                                               localSale=sale.delta,finish=t+wait,old=old,net=net,final=final)
                            compared+=1
                            changes+=old!=net
                        assert bytes(ore)==frozen
                        def winner(key):
                            ranks=sorted(routes,key=lambda k:-routes[k][key])
                            return ranks[0] if routes[ranks[0]][key]!=routes[ranks[1]][key] else 'tie'
                        best=winner('net')
                        flips+=best!=winner('old')
                        bands[band]+=1
                        wins[best]+=1
                        return dict(site=site,window=window,line=line,share=ore.share,band=band,residue=ore.gangue,
                            start=t,phase=phase,units=ore.units,metal=ore.metal,initial=initial,cut=ore.cost,
                            balance=balance,routes=routes,best=best,previous=winner('old'))
                    a=run_case(1,55)
                    b=run_case(2,55)
                    c=run_case(1,120-(4+ore.units))
                    d=run_case(3,120-(4+ore.units)-1)
                    if plan==HIRE and a['best']=='raw' and b['best']==('wash' if band=='low' else 'mill'):
                        if band not in examples:examples[band]=[a,b]
                    def difference(row):
                        return max(abs(z['net']-z['old']) for z in row['routes'].values())
                    for x in (c,d):
                        if x['best']!=x['previous'] and (not largest or difference(x)>difference(largest)):
                            largest=x
                    if deadline is None and d['best']=='mill' and d['previous']=='wash':
                        deadline=d
    assert min(wins[k] for k in ['raw','wash','mill'])>0
    assert set(examples)=={'low','medium','high'} and largest and deadline and flips
    assert compared==40320 and missing==13440 and sum(bands.values())==missing
    return dict(sales=compared,lots=3360,orders=missing,cashRefusals=missing,wins=wins,bands=bands,
                changedPrices=changes,changedFirst=flips,examples=examples,edge=largest,deadline=deadline,
                units='metal and loss in 0.0001 U, residue and share in bp, CR, regional seconds')
if __name__=='__main__':
    import sys
    print(json.dumps(run(*sys.argv[1:]),ensure_ascii=False))
