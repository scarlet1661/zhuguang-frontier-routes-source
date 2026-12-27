"""Reconcile both on-screen core previews with the production command and its posting."""
import _ctypes
import ctypes as ct
import hashlib
import json
import tempfile
from pathlib import Path
from drill_test347 import (OUT,HERE,Lot,Posting,BRIDGE,source,compile_kernel,
                            READ,SHARE,HIRE,PICK,LICENSE,LOAD,SELL)
BIND=r"""
TEST int forecast(Lot* p,int op,int* out,int free,int cash,int occupied,int installed){
    auto s=FDrillBid347::Quote(*p,op,p->Rock,Belt,p->Ready,free,cash,occupied!=0,installed!=0);
    int a[]={s.Units,s.Metal,s.Discarded,s.Seconds,s.Advance,s.Net,s.Room,s.CanOrder};
    for(int i=0;i<8;++i)out[i]=a[i];
    return s.Action;
}
TEST int body(int site,int frame,int trace,int* out){
    const auto b=face(site,frame,trace);
    out[0]=b.Units;out[1]=b.Grade;out[2]=b.Fee;
    return b.Units*b.Grade;
}
"""
def run(v='348'):
    assert __debug__ and v.isdigit()
    def pick(n,leaf):
        return (OUT/f'crossing{n}-play/selection'/leaf).read_text('utf-8-sig')
    page=pick(v,'WayfarerWorkbench298.inl')
    old=pick('347','WayfarerWorkbench298.inl')
    rule=source()
    cue=(HERE/'sample_cut348.inl').read_text('utf8').strip()
    assert cue in page and cue not in old and '弃去金属' not in old and '弃去金属' not in pick(301,'WayfarerWorkbench298.inl')
    assert all(rule.strip() in pick(n,'WayfarerEconomy.h') for n in ('301','347',v))
    fragment=page[page.index('struct FDrillBid347 {'):page.index('void Prospect298(')]
    for pattern in ('amount(bid.Metal)','amount(bid.Discarded)','bid.Seconds','bid.Units','column(whole,false);','column(picked,true);'):
        assert pattern in cue
    with tempfile.TemporaryDirectory(prefix='ZG-Cut-') as td:
        p=Path(td)/'cutcheck.cpp'
        p.write_text('\n'.join((rule,fragment,BRIDGE,BIND)),encoding='utf8')
        api=ct.CDLL(str(compile_kernel(p.parent,p)))
        try:r=verify(api)
        finally:_ctypes.FreeLibrary(api._handle)
    r.update(source=hashlib.sha256(page.encode('utf8')).hexdigest(),tag=v)
    return r

def verify(lib):
    assert lib.size(0)==ct.sizeof(Lot) and lib.size(1)==ct.sizeof(Posting)
    cases=accepted=failed=kept=0
    batch={}
    census={'odd':0,'even':0}
    def place(row,code,capacity=24,cash=0,valid=True,when=None):
        d=Posting()
        prev=bytes(row)
        result=lib.run(ct.byref(row),ct.byref(d),code,1,rock,row.ready if when is None else when,capacity,cash)
        assert bool(result)==valid,(code,capacity,cash,trace,window,rock)
        if not valid:
            assert bytes(row)==prev and d.delta==d.fee==d.cargo==0
        return d
    for window in range(60):
        for rock,site in enumerate(('A07','B03','C00','E04')):
            for trace in range(1,8):
                lot=Lot()
                place(lot,19+trace,when=window*480)
                place(lot,READ)
                assert lot.phase==2
                start=bytes(lot)
                fixture=(ct.c_int*3)()
                quantity=lib.body(rock,window,trace,fixture)
                units,grade,price=fixture
                assert quantity==units*grade
                half=(units+1)//2
                sizes=(units,half,half-1)
                assert sizes[0]>sizes[1]>sizes[2]>=0
                census['odd' if units%2 else 'even']+=1
                checks=[]
                for room in sizes:
                    choices=[]
                    for full,compact in ((SHARE,PICK),(HIRE,LICENSE),(30,31)):
                        cuts=[]
                        for mode,op in enumerate((full,compact)):
                            fitted=int(full==30)
                            advance=price if full==HIRE else 0
                            facts=(ct.c_int*8)()
                            def quote(occupied):
                                assert lib.forecast(ct.byref(lot),op,facts,room,advance,occupied,fitted)==op
                                assert start==bytes(lot)
                                return list(facts)
                            assert quote(1)[-2:]==[0,0]
                            size,metal,lost,seconds,cost,net,space,can=quote(0)
                            assert size==(half if mode else units) and cost==advance
                            assert (room>=size)==bool(space)==bool(can)
                            assert metal+lost==quantity and 0<metal<=quantity and lost>=0
                            if mode==0:assert not lost
                            else:assert seconds==cuts[0]['time']+5
                            row=Lot.from_buffer_copy(lot)
                            charge=place(row,op,room,advance,bool(can))
                            cases+=1
                            if can:
                                accepted+=1
                                if mode and not lost:kept+=1
                                assert row.lost==lost and row.metal==metal and row.units==size
                                assert row.ready-lot.ready==seconds and charge.delta==-advance and charge.fee==cost
                                movement=place(row,LOAD,room)
                                assert movement.cargo==size and movement.material==metal and row.lost==lost
                                sale=place(row,SELL,room)
                                assert sale.delta+charge.delta==net
                            else:
                                failed+=1
                                assert row.phase==2 and row.cost==0 and row.number==lot.number and not charge.delta
                            cuts.append(dict(units=size,metal=metal,lost=lost,time=seconds,allowed=can,fee=-charge.delta,net=net))
                        choices.append(cuts)
                    assert [b['allowed'] for b in choices[1]]==[int(room>=units),int(room>=half)]
                    checks.append(dict(space=room,options=choices))
                if window==0 and trace==4:batch[site]=dict(units=units,total=quantity,checks=checks)
    assert cases==30240 and accepted==failed==15120 and min(census.values())>0
    return dict(census=census,accepted=accepted,refused=failed,cases=cases,zeroDiscard=kept,batch=batch)
if __name__=='__main__':
    import sys
    print(json.dumps(run(*sys.argv[1:]),ensure_ascii=False))
