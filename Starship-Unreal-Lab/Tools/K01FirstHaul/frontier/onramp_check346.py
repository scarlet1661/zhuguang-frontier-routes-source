"""Low-budget assay checks against selected player C++. Flight is excluded."""
import ctypes as ct
import _ctypes
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from native import compile_kernel
from prove_assay import (BRIDGE,Lot,Posting,source,HERE,READ,DATA,SHARE,HIRE,LOAD,
                         WASH,MILL,PACK,SELL,PICK,LICENSE)
OUT=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
TERMS=r'''
TEST int hire(int rock,int cycle,int trace){return face(rock,cycle,trace).Fee;}
TEST int report(int rock,int cycle,int trace){return face(rock,cycle,trace).AssayValue;}
'''

def verify(api):
    assert api.size(0)==ct.sizeof(Lot) and api.size(1)==ct.sizeof(Posting)
    ok=denied=0
    def step(lot,op,site,cash=0,valid=True,at=None):
        nonlocal ok,denied
        previous=bytes(lot)
        posting=Posting()
        if at is None:at=lot.ready
        assert bool(api.run(ct.byref(lot),ct.byref(posting),op,1,site,at,24,cash))==valid,(op,site,at,valid,cash)
        if valid:
            ok+=1
            assert cash+posting.delta>=0
        else:
            denied+=1
            assert bytes(lot)==previous
        return posting
    minfee=10**6
    revenue={k:[] for k in ('sale','raw','panned','mill','narrow')}
    for window in range(60):
        for rock in range(4):
            for trace in range(1,8):
                fresh=Lot()
                step(fresh,19+trace,rock,at=window*480)
                step(fresh,READ,rock)
                fee=api.hire(rock,window,trace)
                minfee=min(minfee,fee)
                step(fresh,HIRE,rock,fee-1,False)
                step(fresh,LICENSE,rock,0,False)
                rented=Lot.from_buffer_copy(fresh)
                assert step(rented,HIRE,rock,fee).delta==-fee
                sold=Lot.from_buffer_copy(fresh)
                bid=step(sold,DATA,rock).delta
                assert bid==api.report(rock,window,trace)>0
                revenue['sale'].append(bid)
                for action in (DATA,SHARE,HIRE,19+trace):step(sold,action,rock,bid,False)
                step(sold,19+trace,(rock+1)%4,bid)
                for op in (SHARE,PICK):
                    cut=Lot.from_buffer_copy(fresh)
                    assert not step(cut,op,rock).fee and cut.share==6500
                    assert step(cut,LOAD,rock).cargo==cut.units
                    step(cut,MILL,rock,12*cut.units-1,False)
                    for treatment in (0,WASH,MILL):
                        lot=Lot.from_buffer_copy(cut)
                        processing=0
                        if treatment:
                            cost=step(lot,treatment,rock,12*lot.units if treatment==MILL else 0)
                            processing=-cost.delta
                            assert processing==cost.fee==(12*lot.units if treatment==MILL else 0)
                            step(lot,PACK,rock)
                        paid=step(lot,SELL,rock)
                        assert paid.cargo==-lot.units and paid.sold==paid.delta and paid.sold>0
                        route=('narrow' if op==PICK else {0:'raw',WASH:'panned',MILL:'mill'}[treatment])
                        if op!=PICK or treatment==0:revenue[route].append(paid.delta-processing)
                        step(lot,SELL,rock,paid.sold,False)
                        assert api.store(ct.byref(lot),lot.units,lot.ready)
                        assert not api.store(ct.byref(lot),1,lot.ready)
                        step(lot,SELL,rock,paid.sold,False)
                        step(lot,19+trace,(rock+1)%4,paid.sold)
    assert minfee>=112
    return dict(success=ok,refused=denied,minimumHire=minfee,
        range={k:[len(v),min(v),max(v)] for k,v in revenue.items()},
        initial={name:[api.hire(i,0,4),api.report(i,0,4)] for i,name in enumerate(['A07','B03','C00','E04'])})

def run(version):
    assert __debug__ and version.isdigit()
    rule=source()
    header='WayfarerEconomy.h'
    for tag in ('301','345',version):
        path=OUT/f'crossing{tag}-play'/'selection'/header
        assert rule.strip() in path.read_text(encoding='utf-8-sig')
    with tempfile.TemporaryDirectory(prefix='ZG-Assay-') as td:
        p=Path(td)/'cases.cpp'
        p.write_text(rule+'\n'+BRIDGE+TERMS,encoding='utf-8')
        api=ct.CDLL(str(compile_kernel(Path(td),p)))
        try:r=verify(api)
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    r.update(tag=version,kernel=hashlib.sha256(rule.encode()).hexdigest())
    return r
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False))
