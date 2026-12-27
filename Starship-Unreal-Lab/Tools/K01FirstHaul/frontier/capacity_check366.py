"""Compare 16 real market shifts from identical forks. No time, profile, or render harness."""
from native import ct,I,ROADS,LIMIT,State,Activity,compile_kernel,HERE
from prove_charter import BRIDGE,Book,Terms
from ctypes import byref as ptr
import _ctypes,sys,json,itertools,tempfile,hashlib
from pathlib import Path

ENGINE=r'''
TEST int next366(Book* b,State* x,Activity* a,int site,int* row){
    const int extra=b->Extra;
    if(!advance(*x,x->Shift+1,*a))return 0;
    const Activity baseline=*a;
    auto measured=ZGCapacity366::beforeStep(*x,*b);
    if(!step(*x,*a,*b)||!ZGCapacity366::finish(measured,baseline,*a,*b,extra))return 0;
    auto v=measured.Line[site];
    row[0]=v.At;row[1]=baseline.Made[site];row[2]=v.Primary;row[3]=v.Space;
    row[4]=v.Meals;row[5]=v.Shortage;row[6]=v.Potential;row[7]=v.Made;
    return 1;
}
TEST void project367(const Book* b,const State* x,int site,int buy,int* out){
    auto p=ZGCapacity367::predict(*x,*b,site,buy!=0,[](State&,Activity&){});
    out[0]=p.Valid;out[1]=p.Total;out[2]=p.Overtime;out[3]=p.First.At;out[4]=p.First.Made;
}
TEST int estimate366(const Book* b,const State* x,int site,int* t){
    auto f=ZGCapacity366::forecast(*x,*b,site,true);
    *t=f.At;return f.Made;
}
'''
def clone(x):return type(x).from_buffer_copy(x)
def check(api):
    def setup(site,inventory,capital=2700):
        b=Book();assert api.init(ptr(b))==ct.sizeof(Book)
        b.active=b.own=b.stop=1
        b.plan=Terms(2*site,3,400,1,0,12,0);b.fund=capital
        return b,State(inventory)
    def order(b,x,op,why,plan=None):
        before=bytes(b),bytes(x)
        delta=I()
        reason=api.act(ptr(b),ptr(x),op,ptr(plan or b.plan),0,b.own,0,ptr(delta))
        assert reason==why and not delta.value,(reason,why)
        if why:assert before==(bytes(b),bytes(x))
    def turn(b,x,site):
        normal=clone(b);shadow=clone(x);independent=Activity()
        assert api.next(ptr(normal),ptr(shadow),ptr(independent))
        report=(I*8)();a=Activity()
        assert api.next366(ptr(b),ptr(x),ptr(a),site,ptr(report))
        assert bytes(shadow)==bytes(x) and bytes(normal)==bytes(b) and bytes(a)==bytes(independent)
        day,regular,available,room,food,short,feasible,made=report
        size=(4,4,6)[site];need=(4,1,2)[site]
        due=day%4==0
        expected=due and available>=need and room>=size and (site!=0 or short<2) and (site!=2 or food>=1)
        assert feasible==(size if expected else 0)
        assert made==(feasible if b.built&(1<<site) else 0) and a.made[site]==regular+made
        return list(report)
    def quote(b,x,site):
        before=bytes(b),bytes(x)
        when=I()
        available=api.estimate366(ptr(b),ptr(x),site,ptr(when))
        assert before==(bytes(b),bytes(x))
        return when.value,available
    def projected(b,x,site,buy):
        before=bytes(b),bytes(x);claims=(I*5)()
        api.project367(ptr(b),ptr(x),site,buy,ptr(claims))
        assert before==(bytes(b),bytes(x))
        return list(claims)
    normal=(72,8,48,14,1,16,16,1)
    examples=[]
    for site,(name,initial) in itertools.product(range(3),[('normal',normal),('dry',(0,)*8),('full',LIMIT)]):
        a,x=setup(site,initial); b,y=clone(a),clone(x)
        t,forecast=quote(b,y,site)
        assert t==4
        no_plant=projected(b,y,site,0);expanded=projected(b,y,site,1)
        order(b,y,12,0)
        assert bytes(x)==bytes(y) and (b.fund,b.net,b.built,b.serial)==(2060,-640,1<<site,1)
        order(b,y,12,17)
        rows=[];boost=0
        for i in range(1,17):
            no=turn(a,x,site)
            yes=turn(b,y,site)
            assert no[0]==yes[0]==i
            if i==4:assert yes[-1]==forecast
            if i%4==0 and name=='dry':assert yes[2]<(4,1,2)[site]
            if i%4==0 and name=='full':assert yes[3]<(4,4,6)[site],(site,i,yes)
            assert not a.extra and a.fund==2700 and not a.net
            assert b.fund==2060 and b.net==-640 and not b.turnover and not b.shipped
            boost+=yes[-1];assert b.extra==boost
            rows.append([i,no[1],yes[1],*yes[2:]])
        assert bool(boost)==(name=='normal'),(site,name,boost,rows[3::4])
        assert expanded==[1,sum(u[2]+u[-1] for u in rows),boost,4,forecast]
        assert no_plant==[1,sum(u[1]for u in rows),0,4,0]
        examples.append(dict(site=site,supply=name,initial=initial,rows=rows,bonus=boost,
                             before=sum(q[1]for q in rows),after=sum(q[2]+q[-1]for q in rows),fund=b.fund,net=b.net))
    # A just-arrived carrier can supply the missing ore. Forecast must agree even though
    # regular production already ran earlier in this shift.
    b,x=setup(0,(0,32,48,0,8,0,0,0));b.plan=Terms(4,4,400,1,0,12,0)
    b.mode=1;b.until=4;b.depart=2;b.run=1;b.source=4;b.freight=4;b.bought=120;b.sold=400;b.wages=28
    b.built=1;x.shift=3;x.held[0]=4
    just=turn(b,x,0);assert just[1]==0 and just[2]==4 and just[-1]==4 and b.fund==3100
    b,x=setup(0,normal)
    for dest in (0,1,2,0,2):
        old=b.fund
        order(b,x,4,0,Terms(2*dest,3,400,1,0,12,0))
        order(b,x,2,0)
        order(b,x,12,17 if old==780 else 0)
        order(b,x,12,17)
    assert (b.fund,b.net,b.built)==(780,-1920,7)
    b,x=setup(0,normal,639)
    order(b,x,12,7);assert quote(b,x,0)==(0,0)
    # Same current rows, with reservations and every availability threshold.
    boundaries=0
    for site,amount,slots,food,short in itertools.product(range(3),range(9),range(10),range(3),range(4)):
        b,x=setup(site,(18,20,7,0,0,0,8,0))
        x.shift=3;b.built=1<<site
        raw=(0,3,5)[site];out=(1,4,7)[site]
        x.qty[raw]=amount
        x.qty[out]=LIMIT[out]-slots
        x.qty[6]=food;x.short[0]=short
        if site==0 and short:x.qty[2]=0
        turn(b,x,site)
        boundaries+=1
    return dict(rows=['day','without','baseWith','input','room','food','hunger','potential','made'],
                cases=examples,arrival=just,thresholds=boundaries,receipts=0)
def main():
    assert __debug__
    files=[HERE/f for f in ('district.h','charter.h','capacity366.h','capacity367.h')]
    with tempfile.TemporaryDirectory(prefix='line366-')as path:
        src=Path(path)/'probe.cpp'
        src.write_text('\n'.join(p.read_text('utf8') for p in files)+BRIDGE+ENGINE,'utf8')
        api=ct.CDLL(str(compile_kernel(Path(path),src)))
        try:result=check(api)
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    result['source']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in files}
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
