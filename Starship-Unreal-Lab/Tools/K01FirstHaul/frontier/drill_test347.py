"""T0045: compare the instrument's quote with real debit, raw load and sale postings.
No graphic fixtures, time setters, game saves or service contacts.
"""
import ctypes as ct
import _ctypes
import hashlib
import json
import tempfile
from pathlib import Path
from native import compile_kernel
from prove_assay import (BRIDGE,Lot,Posting,source,HERE,READ,SHARE,HIRE,LOAD,
                         SELL,PICK,LICENSE)
OUT=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
REPORT=r'''
TEST int terms(Lot* x,int op,int s,int port,int now,int space,int cash,int busy,int equipped,int* out){
    auto config=ZGBus::evaluate(equipped?600:0,0,false);
    if(config.Problem!=ZGBus::Valid)return 0;
    auto q=FDrillBid347::Quote(*x,op,s,port,now,space,cash,busy!=0,config.has(ZGBus::Collector));
    int facts[]={q.Action,q.Units,q.Metal,q.Seconds,q.Advance,q.ShareBP,q.Sale,q.Net,
                 q.Room,q.CanOrder,config.Net,config.KW,config.WattsOut};
    for(int i=0;i<13;++i)out[i]=facts[i];
    return 1;
}
TEST int listfee(int s,int w,int line){return face(s,w,line).Fee;}
TEST int listcore(int s,int w,int line){return face(s,w,line).AssayValue;}
'''

def verify(lib):
    assert lib.size(0)==ct.sizeof(Lot) and lib.size(1)==ct.sizeof(Posting)
    count=refuse=limits=shifts=negative=0
    extrema={}
    board=[]
    def order(lot,op,cash=0,at=None,space=24,works=True):
        nonlocal count,refuse
        frozen=bytes(lot)
        d=Posting()
        if at is None:at=lot.ready
        assert bool(lib.run(ct.byref(lot),ct.byref(d),op,1,rock,at,space,cash))==works,(op,line,rock,at,cash)
        if not works:
            refuse+=1
            assert bytes(lot)==frozen
        else:
            count+=1
        return d
    for window in range(60):
        for rock,name in enumerate(('A07','B03','C00','E04')):
            for line in range(1,8):
                price=lib.listfee(rock,window,line)
                pulse=window*480
                lot=Lot()
                order(lot,line+19,at=pulse)
                order(lot,READ)
                original=bytes(lot)
                for mode,ops in [('all',(SHARE,HIRE,30)),('narrow',(PICK,LICENSE,31))]:
                    bids=[]
                    for i,op in enumerate(ops):
                        fitted=int(i==2)
                        room=22 if fitted else 24
                        pre=price if i==1 else 0
                        def get(space=room,cash=pre,busy=0,fit=fitted,at=lot.ready):
                            a=(ct.c_int*13)()
                            assert lib.terms(ct.byref(lot),op,rock,1,at,space,cash,busy,fit,a)==1 and bytes(lot)==original
                            return list(a)
                        t=get()
                        assert t[0]==op and t[8:10]==[1,1] and t[10:]==([22,7,6] if fitted else [24,0,0])
                        assert t[4]==pre and t[5]==(6500 if i==0 else 10000)
                        units=t[1]
                        assert get(units)==t and get(units-1)[8:10]==[0,0]
                        assert not get(fit=1-fitted)[9] and not get(busy=1)[9]
                        if i==1:
                            short=get(cash=price-1)
                            assert short[:9]==t[:9] and not short[9] and get(cash=price+1)==t
                            order(lot,op,price-1,works=False)
                            limits+=1
                        order(lot,op,pre,space=units-1,works=False)
                        row=Lot.from_buffer_copy(lot)
                        debit=order(row,op,pre,space=units)
                        assert row.units==t[1] and row.metal==t[2] and row.ready-lot.ready==t[3]
                        assert -debit.delta==row.cost==debit.fee==pre and row.share==t[5]
                        load=order(row,LOAD,space=units)
                        assert load.cargo==units and not load.delta and row.phase==5
                        at=row.ready
                        sale=order(row,SELL)
                        assert sale.delta==sale.sold==t[6] and sale.cargo==-units
                        assert debit.delta+load.delta+sale.delta==t[7] and row.transfer==units
                        assert lib.store(ct.byref(row),units,at)==1 and row.transfer==0
                        order(row,SELL,works=False)
                        if t[7]<0:negative+=1
                        # A later shift is a new price, never a guaranteed old offer.
                        later=get(at=pulse+120)
                        copy=Lot.from_buffer_copy(lot)
                        order(copy,op,pre,at=pulse+120)
                        order(copy,LOAD)
                        actual=order(copy,SELL)
                        assert actual.delta==later[6] and actual.delta-pre==later[7]
                        shifts+=int(t[7]!=later[7])
                        bids.append(dict(op=op,advance=pre,bps=t[5],sale=t[6],net=t[7],
                                         ledger=[debit.delta,load.delta,sale.delta],later=later[7]))
                    a,b,c=bids
                    assert a['sale']==b['sale']*65//100 and b['sale']==c['sale']
                    assert a['net']==a['sale'] and b['net']==c['net']-price
                    report=dict(site=name,slot=line,cycle=window,mode=mode,units=units,metal=t[2],
                                data=lib.listcore(rock,window,line),hire=price,quotes=bids)
                    if window==0:board.append(report)
                    for k,sign in [('small',-1),('large',1)]:
                        if k not in extrema or (t[2]-extrema[k]['metal'])*sign>0:extrema[k]=report
    assert limits==3360 and shifts>0
    return dict(comparisons=3*limits,shortByOne=limits,postings=count,refused=refuse,
                priceChanges=shifts,losses=negative,extrema=extrema,initial=board)

def run(version='347'):
    assert __debug__ and version.isdigit()
    pick=OUT/('crossing'+version+'-play')/'selection'
    kit=source()
    bus=(HERE/'power.h').read_text('utf8')
    rule=(HERE/'drill_bid347.inl').read_text('utf8')
    page=(pick/'WayfarerWorkbench298.inl').read_text('utf-8-sig')
    for tag in ('301','346',version):
        h=(OUT/('crossing'+tag+'-play')/'selection'/'WayfarerEconomy.h').read_text('utf-8-sig')
        assert kit.strip() in h and bus.strip() in h
    assert page.count(rule.strip())==1
    assert 'FDrillBid347::Quote(l,op,rock,place,at,free,cash,occupied,aboard)' in page
    assert 'CR298(bid.Net)' in page and 'bid.ShareBP/100,bid.Advance' in page
    with tempfile.TemporaryDirectory(prefix='ZG-Drill-') as td:
        root=Path(td)
        p=root/'compare.cpp'
        p.write_text('\n'.join((kit,bus,rule,BRIDGE,REPORT)),encoding='utf8')
        api=ct.CDLL(str(compile_kernel(root,p)))
        try:result=verify(api)
        finally:_ctypes.FreeLibrary(api._handle)
    result.update(version=version,page=hashlib.sha256(page.encode('utf8')).hexdigest())
    return result

if __name__=='__main__':
    import sys
    print(json.dumps(run(*sys.argv[1:]),ensure_ascii=False,separators=(',',':')))
