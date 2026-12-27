"""Walk three signed mandates using the same settlement kernel as the real district.
Independent cost checks and case-by-case comparisons with re-opened UE receipts.
"""
from prove_charter import BRIDGE,Terms,Book
from native import State,Activity,ROADS,I,ct,HERE,compile_kernel
from pathlib import Path
import _ctypes,json,sys,hashlib,tempfile
def scenario(api,source,choices):
    e=json.loads(json.loads(source.read_text('utf8'))['payload'])['economy']
    d=e['district']
    h=e['stocks']['haven'];a=e['agriculture'];m=e['mining']
    x=State([h['ore'],h['parts'],h['food'],a['parts'],a['food'],m['supplies'],m['food'],m['ore']])
    x.shift=d['shift'];x.short[:]=[d['low'][k]for k in ('haven','farm','mine')]
    for i,f in enumerate(x.moving):f.road=d['road'+str(i)];f.units=d['load'+str(i)]
    b=Book();assert api.init(ct.byref(b))==ct.sizeof(Book)
    wallet=7247;out=[];events=[];missed=[]
    ref=ct.byref
    def change(op,amt=0,terms=None):
        nonlocal wallet
        t=terms or b.plan
        dc=I(0);net=b.net
        err=api.act(ref(b),ref(x),op,ref(t),amt,int(owned),wallet,ref(dc))
        assert not err,(x.shift,op,err)
        wallet+=dc.value
        events.append([x.shift,int(owned),b.plan.lane,op,dc.value,b.net-net])
    def step():
        before=b.run
        assert api.next(ref(b),ref(x),ref(Activity()))
        if b.active and not b.mode and b.run<b.plan.runs and not b.stop:
            missed.append((x.shift,api.hint(ref(b),ref(x))))
        if x.shift==b.delivered:
            assert b.sold-b.bought-b.wages==b.last
            out.append([x.shift,b.depart,int(owned),b.source,b.freight,b.bought,b.sold,b.wages,b.last])
        if before<b.run:assert b.wages==28+(0 if owned else 29)
    for i,(lane,units) in enumerate(choices):
        owned=i!=1
        terms=Terms(lane,units,400,1,0,12,0)
        if i==0:
            change(1,2700,Terms(lane,units,1,1,0,12,0))
            step();assert not b.run
            change(4,terms=terms);change(8);change(9,1);change(10);change(12)
            change(5,75);change(6,45)
        else:
            change(1,2700,terms)
        for j in range(130):
            step()
            if b.run==12 and not b.mode:break
        assert b.run==12 and not b.mode,(i,b.run,b.mode,x.shift,api.hint(ref(b),ref(x)))
        if i!=2:change(7)
    assert len(out)==36
    return dict(routes=choices,net=b.net,wallet=wallet,fund=b.fund,received=out,charges=events,stops=missed,shift=x.shift)
def test(source):
    assert __debug__ and hashlib.sha256(source.read_bytes()).hexdigest()=='682b68d454a34b62eb55711df6a845f0ceb3879c20ec7dca3f17cee3f82c9182'
    with tempfile.TemporaryDirectory(prefix='book363-')as tmp:
        src=Path(tmp)/'proof.cpp'
        src.write_text('\n'.join((HERE/n).read_text('utf8')for n in ('district.h','charter.h'))+BRIDGE,'utf8')
        api=ct.CDLL(str(compile_kernel(Path(tmp),src)))
        try:
            return scenario(api,source,[(4,2),(4,2),(2,2)])
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)

if __name__=='__main__':
    root=HERE.parents[2]/'Automation/Evidence/K01FirstHaul/tests'
    hist=test(root/'duty193-826e93/two.json')
    assert hist['shift']==232 and hist['net']==5154 and hist['wallet']+hist['fund']==7247+5154
    print(json.dumps(hist,ensure_ascii=False))
