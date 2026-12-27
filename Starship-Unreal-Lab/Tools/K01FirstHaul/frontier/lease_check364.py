"""Lease boundary regression. Rebuild the exact production kernels without the engine."""
from prove_charter import BRIDGE,Book,Terms
from native import ct,I,ROADS,LIMIT,State,Activity,compile_kernel,HERE
from limits_check362 import unit
import _ctypes,tempfile,sys,itertools,hashlib,json
from pathlib import Path
from ctypes import byref as ref
EXPORT=r'''
TEST void exit365(Book* b,State* x,int* result){
    auto v=ZGLease365::quoteExit(*x,*b,0);
    result[0]=v.Units;result[1]=v.Cost;result[2]=v.Block;
    result[3]=v.Available;result[4]=v.Wait;
}
TEST int sale364(Book* b,State* x,int op,Terms* t,int n,int own,int wallet,int* delta){
    return ZGLease364::commit(*b,*x,op,*t,n,own!=0,wallet,*delta);
}
TEST int preview364(const Book* b,const State* x,int* steps){
    auto a=ZGLease364::estimate(*x,*b);*steps=a.Steps;
    return a.Units;
}
'''
def clone(v):return type(v).from_buffer_copy(v)
def matrix(api):
    def attempt(b,s,op,amt=0,terms=None,wallet=0,old=False):
        before=(bytes(b),bytes(s));d=I(0)
        code=(api.act if old else api.sale364)(ref(b),ref(s),op,ref(terms or b.plan),amt,b.own,wallet,ref(d))
        if code:assert before==(bytes(b),bytes(s)) and not d.value
        return code,d.value
    def preview(b,s):
        before=(bytes(b),bytes(s));n=I(0)
        amount=api.preview364(ref(b),ref(s),ref(n))
        assert before==(bytes(b),bytes(s))
        return n.value,amount
    def case(lane,stored=8,fund=0,day=8,origin=0,dest=0,own=1):
        b=Book();assert api.init(ref(b))==ct.sizeof(Book)
        b.active=1;b.own=own;b.plan=Terms(lane,3,400,1,0,12,0)
        b.stored=stored;b.basis=(33*stored-2 if stored else 0)
        b.fund=fund;b.stop=1;b.end=8
        s=State(LIMIT);s.shift=day
        src,to=ROADS[lane];s.qty[src]-=origin;s.qty[to]-=dest
        return b,s
    def check_sale(b,s):
        src=ROADS[b.plan.lane][0];free=max(0,LIMIT[src]-s.qty[src]-s.held[src])
        qty=min(b.stored,free)
        assert qty>0
        take=sum(unit(s,src,s.qty[src]+k,False) for k in range(qty))
        basis=b.basis*qty//b.stored
        old=clone(b);front=clone(s)
        if qty<b.stored:assert attempt(b,s,10,0,old=True)==(6,0)
        assert attempt(b,s,10,qty if qty<b.stored else 0)==(0,0)
        assert b.stored==old.stored-qty and b.basis==old.basis-basis
        assert b.net-old.net==take-basis and b.fund==old.fund+take
        front.qty[src]+=qty
        assert bytes(front)==bytes(s) and old.end==b.end and b.serial==old.serial+1
        return qty
    n=partials=0
    for lane,day,stored,origin,dest,cash,own in itertools.product(range(5),(7,8,9),(0,1,3,8),(0,1,2,7,8),(0,8),(0,17,18,600),(0,1)):
        b,s=case(lane,stored,cash,day,origin,dest,own)
        c=clone(b)
        why=11 if day<8 else 7 if cash<18 else 0
        assert attempt(c,clone(s),8)==(why,0)
        if not why:assert c.end==day+8 and c.fund==cash-18 and c.net==-18 and c.stored==stored
        if day>=8:assert attempt(b,s,9,1)==(16,0)
        if stored:
            change=clone(b.plan);change.lane=(lane+1)%5
            assert attempt(b,s,4,terms=change)==(11,0)
            assert attempt(b,s,7)==(11,0)
            if origin:
                qty=check_sale(b,s)
                if qty<stored:
                    partials+=1
                    assert attempt(b,s,7)==(11,0)
                    assert attempt(b,s,10,qty)[0]!=0
            else:
                assert attempt(b,s,10)==(6,0)
                assert attempt(b,s,10,1)[0]!=0
        if not b.stored:
            owned=b.fund
            assert attempt(b,s,7)==(0,owned) and not b.fund and not b.active
        n+=1
    assert n==4800 and partials>0
    edges=[]
    for lane,day in itertools.product(range(5),range(8,20)):
        b,s=case(lane,day=day)
        before=clone(b);x=clone(s);wait,available=preview(b,s)
        first=0;paid=0
        for elapsed in range(1,250):
            assert api.next(ref(b),ref(s),ref(Activity()))
            assert b.end==8 and not b.run
            room=LIMIT[ROADS[lane][0]]-s.qty[ROADS[lane][0]]
            if room>0:
                count=check_sale(b,s)
                if not first:
                    first=elapsed
                    assert (first,count)==(wait,available)
                paid+=count
            if not b.stored:break
        assert paid==8 and b.basis==0 and b.fund-b.net==262
        gross=b.fund
        assert attempt(b,s,7)==(0,gross)
        for old in range(1,251):
            assert api.next(ref(before),ref(x),ref(Activity()))
            if not attempt(before,x,10,old=True)[0]:break
        edges.append(dict(lane=lane,day=day,old=old,first=first,last=elapsed,cash=gross))
    # An inbound reservation cannot be sold again even if the shelf looks vacant.
    b,s=case(2,origin=4);s.held[4]=3
    assert attempt(b,s,10,2)[0]!=0 and check_sale(b,s)==1 and b.stored==7
    assert attempt(b,s,10,1)[0]!=0 and attempt(b,s,10,-1)[0]!=0
    # On each side of expiry an existing non-paused profitable plan uses stock before buying.
    for day in (7,8,9):
        b,s=case(4,stored=3,fund=28,day=day,origin=32,dest=96)
        b.stop=0;old=clone(b)
        assert api.next(ref(b),ref(s),ref(Activity()))
        assert b.end==old.end and b.mode==1 and b.freight==3 and not b.stored and not b.basis
        assert b.bought==old.basis and b.wages==28 and b.fund==0
        assert attempt(b,s,7)==(10,0)
    # A one-unit sale is still subject to the combined float plus signed inbound ceiling.
    b,s=case(2,origin=1,fund=50000000)
    assert attempt(b,s,10,1)==(18,0)
    # Compare the existing all-at-once action byte-for-byte. A partial
    # intake must not release pledged space or settle the boat still at sea.
    mixed=compatible=0
    for lane,old_units,free,mode,pact in itertools.product(range(5),range(1,9),range(1,9),range(3),(0,3,6)):
        b,s=case(lane,stored=old_units,fund=440,day=11,origin=free,dest=10)
        b.mode=mode;b.until=12 if mode else 0
        b.pledged=pact
        if pact:b.rate=50;b.expiry=18
        if mode:
            b.run=1;b.depart=10;b.freight=3;b.bought=116;b.wages=28;b.sold=210;b.source=lane
        s.held[ROADS[lane][1]]=pact+(3 if mode==1 else 0)
        old=clone(b);x=clone(s)
        if free>=old_units:
            assert attempt(old,x,10,old=True)==(0,0)
            assert attempt(b,s,10)==(0,0)
            assert bytes(b)==bytes(old) and bytes(s)==bytes(x)
            compatible+=1
        else:
            outdated=clone(b.plan);outdated.cap=399
            assert attempt(b,s,10,free,terms=outdated)==(13,0)
            assert attempt(b,s,10,free+1)[0]!=0
            assert check_sale(b,s)==free
            for field in ('fund','net','serial','stored','basis'):setattr(old,field,getattr(b,field))
            assert bytes(old)==bytes(b)
            assert attempt(b,s,7)==(10 if mode or pact else 11,0)
            if mode==1:
                was=b.fund
                assert api.next(ref(b),ref(s),ref(Activity()))
                assert b.fund==was+210 and b.last==66 and b.mode==2 and b.pledged==pact
            mixed+=1
    assert mixed==1260 and compatible==1620
    previews=0;delays=[];blocked=0
    for lane,day,cash,origin in itertools.product(range(5),range(8,20),(0,17,18,40,124,2700),(0,4,8,23)):
        b,s=case(lane,stored=0,fund=cash,day=day,origin=origin)
        raw=bytes(b),bytes(s)
        values=(I*5)()
        api.exit365(ref(b),ref(s),ref(values))
        assert (bytes(b),bytes(s))==raw
        previews+=1
        stamp=attempt(b,s,8)[0]
        if not stamp:
            for maximum in range(8,0,-1):
                stamp=attempt(b,s,9,maximum)[0]
                if not stamp:break
        if stamp:
            assert list(values)==[0,0,stamp,0,0]
            blocked+=1
            continue
        assert list(values)[:3]==[maximum,cash-b.fund-18,0]
        while s.shift<day+8:assert api.next(ref(b),ref(s),ref(Activity()))
        assert b.end==day+8 and b.stored==maximum and b.basis==cash-b.fund-18
        for later in range(97):
            room=LIMIT[ROADS[lane][0]]-s.qty[ROADS[lane][0]]
            if room>0:break
            assert api.next(ref(b),ref(s),ref(Activity()))
        assert (min(maximum,room),later)==tuple(values[3:])
        delays.append(later)
    return dict(matrix=n,partial=partials,extremes=edges,previews=previews,compatibility=compatible,partialWithCommitments=mixed,unavailable=blocked,maxWait=max(delays))
def main():
    assert __debug__
    files=[HERE/f for f in ('district.h','charter.h','lease364.h','lease_preview365.h')]
    with tempfile.TemporaryDirectory(prefix='lease364-')as tmp:
        path=Path(tmp)/'proof.cpp'
        path.write_text('\n'.join(f.read_text('utf8') for f in files)+BRIDGE+EXPORT,'utf8')
        api=ct.CDLL(str(compile_kernel(Path(tmp),path)))
        try:r=matrix(api)
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    r['inputs']={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in files}
    print(json.dumps(r,ensure_ascii=False))
if __name__=='__main__':main()
