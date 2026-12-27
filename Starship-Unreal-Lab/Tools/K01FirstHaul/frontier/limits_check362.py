"""Replay quote and proposed remedies against an independent marginal-cost calculation."""
import json,random,tempfile,ctypes as ct,_ctypes,sys,hashlib
from pathlib import Path
from prove_charter import BRIDGE,Terms,Book
from native import HERE,State,Activity,ROADS,LIMIT,I,compile_kernel
EXPORT=r"""
using namespace ZGLimits362;
TEST void gaps362(const State* s,const Book* b,int* a){
    const auto v=inspect(*s,*b);
    a[0]=v.First; a[1]=v.Count; a[2]=v.Required; a[3]=v.Profit;
    for(int i=0;i<v.Count;i++)a[4+v.Gaps[i].Code]=v.Gaps[i].N;
}
TEST void what362(const State* s,const Book* b,int op,int wallet,int amount,int* a){
    const auto r=op==0?waitOne(*s,*b):op==-1?smallerLoad(*s,*b,wallet):tryOrder(*s,*b,op,amount,wallet);
    a[0]=r.Code;a[1]=r.After.First;a[2]=r.After.Count;a[3]=r.N;a[4]=r.Returned;a[5]=r.Departed;a[6]=r.Stopped;
}
"""
def unit(s,i,before,buy):
    after=max(0,before-int(buy))
    target=(16,24,26,8,16,10,8,18)[i]
    urge=5*(s.short[0]if i==2 else s.short[2]if i==6 else s.short[1]if i==4 else 0)
    if (i==5 and after<2) or (i==3 and after==0) or (i==0 and after<4):urge=15
    factor=min(175,max(65,100+int(45*(target-min(2*target,after))/target)+urge))
    raw=(110,75,48,145,38,149,104,45)[i]*factor//100
    return (raw*120+99)//100 if buy and i<=2 else raw

def expected(s,b):
    if b.mode or b.run>=b.plan.runs:return 0,0,{}
    p=b.plan
    i,j=ROADS[p.lane]
    incoming=sum(h.units for h in s.moving if h.units and ROADS[h.road][1]==j)
    available=max(0,s.qty[i]-(4 if p.lane<3 else 6))
    receiving=max(0,LIMIT[j]-s.qty[j]-s.held[j]-incoming)
    from_store=min(p.units,b.stored)
    count=p.units-from_store
    purchase=[unit(s,i,s.qty[i]-k,True)for k in range(count)]
    selling=[b.rate if b.pledged else unit(s,j,s.qty[j]+s.held[j]+incoming+k,False)for k in range(p.units)]
    needed=sum(purchase)+20+(24 if p.crew else 8)+(0 if b.own else 29)
    profit=sum(selling)-needed-(b.basis*from_store//b.stored if from_store else 0)
    needs={5:count-available,6:0 if b.pledged else p.units-receiving,2:max(purchase,default=0)-p.cap,
           3:p.floor-min(selling),4:p.margin-profit,7:needed-b.fund,
           18:max(b.fund,b.turnover,b.net)+sum(selling)-50_000_000}
    return needed,profit,{k:v for k,v in needs.items()if v>0}

def prove(api):
    ptr=ct.byref
    report={}
    def fresh():
        b=Book()
        assert api.init(ptr(b))==ct.sizeof(Book)
        b.active=b.own=1
        b.fund=2000
        b.plan=Terms(0,4,400,1,0,4,0)
        return State(),b
    def run(s,b,scenario=None):
        origin=bytes(s),bytes(b)
        a=(I*30)()
        api.gaps362(ptr(s),ptr(b),a)
        need,profit,want=expected(s,b)
        got={i:a[4+i]for i in range(1,22)if a[4+i]}
        assert [a[1],a[2],a[3],got]==[len(want),need,profit,want],(a[:4],got,need,profit,want)
        assert a[0]==api.hint(ptr(b),ptr(s))
        if not b.stop and not b.mode and b.run<b.plan.runs:assert a[0]==next(iter(want),0)
        def option(op,amount=0,wallet=30000):
            dest=(I*7)()
            api.what362(ptr(s),ptr(b),op,wallet,amount,dest)
            assert (bytes(s),bytes(b))==origin
            return dest[:]
        def actual(op,amount=0,wallet=30000):
            x=State.from_buffer_copy(s);v=Book.from_buffer_copy(b);delta=I(0)
            if op==0:
                flow=Activity()
                assert api.next(ptr(v),ptr(x),ptr(flow))
                code=0
            else:
                p=Terms.from_buffer_copy(v.plan)
                if op==4:p.units=amount
                code=api.act(ptr(v),ptr(x),op,ptr(p),amount if op==5 else 0,v.own,wallet,ptr(delta))
            return code,(api.hint(ptr(v),ptr(x)),len(expected(x,v)[2]),v.fund-b.fund,int(b.run<v.run),v.stop)
        opts={}
        if b.mode or b.run>=b.plan.runs:
            assert not a[1] and option(0)[0] and option(-1)[0]
        else:
            entries=[(0,0,30000)]
            if 7 in want:entries.extend([(5,want[7],30000),(5,want[7],want[7]-1)])
            if b.stored:entries.append((10,0,30000))
            if b.stop:entries.append((3,0,30000))
            for op,n,wallet in entries:
                r=option(op,n,wallet)
                code,(hint,count,refill,sent,paused)=actual(op,n,wallet)
                assert r[0]==code,(op,r,code)
                if code:continue
                assert (r[1],r[2],r[5],r[6])==(hint,count,sent,paused),(op,r,hint,count,sent,paused)
                if op:assert r[4]==refill
                opts[str(op)]=dict(reason=hint,deficits=count,departed=sent,paused=paused,delta=refill)
            if not b.pledged and b.plan.units>1:
                least=option(-1)
                fits=[n for n in range(1,b.plan.units)if (load:=actual(4,n))[0]==0 and load[1][0]==0]
                if fits:assert least[3]==max(fits) and least[0]==least[1]==0
                else:assert least[0]!=0 or least[1]!=0
                opts['payload']=least
            if b.pledged:assert option(-1)[0]==10
        assert (bytes(s),bytes(b))==origin
        if scenario:
            report[scenario]=dict(first=a[0],needed=need,profit=profit,gaps=got,preview=opts,
                route=b.plan.lane,units=b.plan.units,cash=b.fund,stock=b.stored,mode=b.mode,stop=b.stop,
                signed=b.pledged,inventory=s.qty[:],reserved=s.held[:],inbound=[(k.road,k.units)for k in s.moving])
        return got
    s,b=fresh()
    amount=expected(s,b)[0];b.fund=amount-1
    assert run(s,b,'cash')=={7:1}
    b.fund+=1
    assert run(s,b,'funded')=={}
    s,b=fresh()
    b.plan=Terms(4,6,400,160,0,5,0)
    s.qty[0]=89;s.qty[7]=30;s.held[0]=1
    s.moving[0].road=4;s.moving[0].units=2
    gaps=run(s,b,'bid_and_space')
    assert gaps[6]==2 and gaps[3]>0
    s.qty[0]-=2
    assert run(s,b,'space_fixed').get(3,0)>0 and 6 not in report['space_fixed']['gaps']
    b.stop=1;b.fund=0
    assert run(s,b,'paused')[7]>0 and report['paused']['preview']['5']['paused']
    b.mode=1;b.until=2;b.run=1;b.sold=300;b.freight=6;s.held[0]+=6;s.qty[0]-=6
    assert run(s,b,'in_transit')=={} and report['in_transit']['first']==10
    s,b=fresh();b.stored=6;b.basis=703;b.fund=27
    assert run(s,b,'stored')[7]==1 and report['stored']['needed']==28
    s,b=fresh();b.pledged=12;b.rate=136;b.expiry=12;s.held[5]=12;s.qty[5]=4
    assert not run(s,b,'pledged')
    s,b=fresh();b.fund=49999999
    assert run(s,b,'ceiling')[18]>0
    s,b=fresh();b.plan=Terms(0,8,1,390,799,5,1);s.qty[1]=5;s.qty[5]=15;b.fund=1
    assert len(run(s,b,'all_six'))==6
    rng=random.Random(362)
    count=0
    for lane in range(5):
        for units in range(1,9):
            for case in range(150):
                s,b=fresh()
                s.shift=case
                b.plan=Terms(lane,units,rng.randint(1,250),rng.randint(1,220),rng.randint(0,165),5,case%2)
                b.fund=rng.randint(0,780);b.own=rng.randint(0,1);b.stop=int(case%7==0)
                b.stored=rng.randint(0,8);b.basis=rng.randint(1,220)*b.stored
                for i,limit in enumerate(LIMIT):s.qty[i]=rng.randint(0,limit)
                for k in range(3):s.short[k]=rng.randint(0,6)
                goal=ROADS[lane][1];room=LIMIT[goal]-s.qty[goal]
                s.held[goal]=rng.randint(0,room)
                inbound=rng.randint(0,min(6,room-s.held[goal]))
                if inbound:s.moving[0].road=lane;s.moving[0].units=inbound
                if case%10==0 and s.held[goal]>=units:
                    b.pledged=units;b.rate=127;b.expiry=s.shift+5
                run(s,b);count+=1
    return dict(cases=report,fuzz=count)
def main():
    if not __debug__:raise RuntimeError('test assertions disabled')
    files=[HERE/k for k in ('district.h','charter.h','limits362.h')]
    code='\n'.join(f.read_text('utf8') for f in files)
    with tempfile.TemporaryDirectory(prefix='route362-')as tmp:
        path=Path(tmp)/'proof.cpp';path.write_text(code+BRIDGE+EXPORT,'utf8')
        api=ct.CDLL(str(compile_kernel(Path(tmp),path)))
        try:results=prove(api)
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    results['inputs']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    print(json.dumps(results,ensure_ascii=False))
if __name__=='__main__':main()
