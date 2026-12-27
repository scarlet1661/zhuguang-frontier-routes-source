"""Compile the shipping UI solver and compare it with a separate full list of 512 possible racks for each hull."""
from pathlib import Path
import ctypes as ct, hashlib, itertools, json, tempfile, collections, sys, _ctypes, os, re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import compile_kernel
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'Automation/Evidence/K01FirstHaul'
BRIDGE=r'''
#ifdef _WIN32
#define TEST extern "C" __declspec(dllexport)
#else
#define TEST extern "C"
#endif
TEST int plans314(int base,int draft,int locked,int expansion,int cold,int owned,int reserve,int cash,int protectedMask,int* data){
 auto code=ZGBus::evaluate(draft,expansion,cold!=0,owned,reserve);
 data[0]=code.KW;data[1]=code.WattsOut;data[2]=code.Mass;data[3]=code.Net;data[4]=code.Problem;data[5]=code.Price;
 auto quotes=ZGFit314::suggest(base,draft,locked,expansion,cold!=0,owned,reserve,cash,[&](const ZGBus::Assembly& test){
   return (test.Mask&protectedMask)==protectedMask;
 });
 int offset=6;
 for(int j=0;j<quotes.Count;++j){
  auto p=quotes.Rows[j];
  data[offset++]=p.Rig.Hardware;data[offset++]=p.Rig.Price;data[offset++]=p.Rig.Net;data[offset++]=12-p.Rig.KW;
  data[offset++]=9-p.Rig.WattsOut;data[offset++]=p.Changes;data[offset++]=p.Touches;
 }
 return quotes.Count;
}
'''
# Independent acceptance table. A simulator enumerates full end states, while
# the player's page varies only the two unlocked positions.
PART=[(0,0,0,0,0),(8,5,310,0,465),(-10,3,260,0,375),(2,-9,140,0,420),
      (2,1,116,4,510),(6,3,135,0,425),(7,6,400,-2,640),(4,3,240,-2,445)]
RACK={100*a+10*b+c:(a,b,c)for a,b,c in itertools.product(range(8),repeat=3)}
SETS={i:set(row)-{0}for i,row in RACK.items()}
def diff(a,b):return sum(s!=t for s,t in zip(RACK[a],RACK[b]))
def table(hold,cold,owned,reserve):
    out={}
    for code,layout in RACK.items():
        parts=SETS[code]
        kw,heat,mass,space,_=map(sum,zip(*(PART[j] for j in layout)))
        net=24+hold*4+space-4*cold-reserve
        issue=(2 if len(parts)!=len(layout)-layout.count(0) else 6 if 7 in parts and cold else
               5 if (4 in parts and hold==2)or not 0<=net<=32 else 3 if kw>12 else 4 if heat>9 else 0)
        cost=sum(PART[j][4]for j in parts if not owned&(1<<j))
        out[code]=(kw,heat,mass,net,issue,cost)
    return out
def matrix(api,base,hold,cold,owned,reserve,cash,protected):
    raw=table(hold,cold,owned,reserve)
    assert not raw[base][4]
    eligible=[n for n,v in raw.items()if n!=base and not v[4] and v[5]<=cash and all(i in SETS[n] for i in range(1,8) if protected&(1<<i))]
    dist={n:diff(base,n)for n in eligible}
    tally=collections.Counter()
    checks=0;examples={}
    for draft,vals in RACK.items():
        for lock,want in enumerate(vals):
            data=(ct.c_int*20)()
            n=api.plans314(base,draft,lock,hold,cold,owned,reserve,cash,protected,data)
            assert tuple(data[:6])==raw[draft],(draft,hold,cold,raw[draft],data[:6])
            assert n in (0,1,2)
            if not lock:tally[data[4]]+=1
            best={}
            if draft not in eligible and draft!=base:
                for number in eligible:
                    if RACK[number][lock]!=want:continue
                    mask=frozenset(SETS[number])
                    key=diff(draft,number),dist[number],len(SETS[draft]-mask),raw[number][5],-raw[number][3],number
                    best[mask]=min(best.get(mask,key),key)
            ranks=sorted(best.values())
            shortlist=[r for r in ranks[:2]if r[:2]==ranks[0][:2]]
            expected=[]
            for changes,touches,lost,cost,negnet,rack in shortlist:
                kw,heat,_,net,issue,price=raw[rack]
                assert price==cost and not issue and net==-negnet and RACK[rack][lock]==want
                expected+=[rack,price,net,12-kw,9-heat,changes,touches]
            assert data[6:6+7*n]==expected,(base,draft,lock,expected,data[:6+7*n])
            if (draft,lock) in ((560,1),(561,2),(147,2),(147,0),(510,1),(550,1),(560,0),(476,2)):
                examples[f'{draft:03}/{lock}']=expected
            checks+=n
    valid={tuple(sorted(SETS[n])) for n,v in raw.items()if not v[4]}
    row=dict(hold=hold,insulated=cold,distinct=len(valid))
    row.update(dict(zip(('valid','unknown','duplicate','power','heat','space','redundant'),(tally[k]for k in range(7)))))
    return dict(state=[base,hold,cold,owned,reserve,cash,protected],counts=row,checked=1536,offers=checks,cases=examples)
def run(tag):
    assert re.fullmatch('crossing[0-9]{3,4}',tag) and sys.flags.optimize==0
    sel=BASE/(tag+'-play')/'selection'
    test=Path(__file__).resolve().parent
    plan=(test/'fit_plan314.inl').read_text('utf8')
    assert (sel/'WayfarerClientHUD.cpp').read_text('utf-8-sig').count(plan.strip())==1
    bench=(sel/'WayfarerWorkbench298.inl').read_text('utf-8-sig')
    assert bench.count((test/'fit_cards314.inl').read_text('utf8').strip())==1
    asm=(sel/'WayfarerEconomy.h').read_text('utf-8-sig')
    pos=asm.index('#ifndef ZG_SHIPBOARD_BUS_1')
    bus=asm[pos:asm.index('#endif',pos)+6]+'\n'
    before=json.loads((BASE/'tests/audit301-20261226/probe.json').read_text('utf8'))
    h=hashlib.sha256(bus.encode()).hexdigest()
    assert h==before['sha256']['ZG_SHIPBOARD_BUS_1']
    assert bus in (test/'power.h').read_text('utf-8-sig')
    reports=[]
    with tempfile.TemporaryDirectory(dir=BASE/'tests')as td:
        p=Path(td)/'plan.cpp'
        p.write_text(bus+plan+BRIDGE,encoding='utf8')
        api=ct.CDLL(str(compile_kernel(Path(td),p)))
        try:
            for hold,cold in itertools.product(range(3),range(2)):
                reports.append(matrix(api,0,hold,cold,0,0,4647,0))
            assert [r['counts']for r in reports]==before['power']
            for aux in [(0,0,0,0,0,0,0),(500,0,0,32,0,500,32),(570,1,0,160,4,965,0),
                    (243,0,1,28,0,1400,0),(100,2,1,2,4,700,0),(10,2,0,2,0,0,0),
                    (0,0,0,0,4,374,0),(0,0,0,0,4,375,0),(0,0,0,0,0,4647,256)]:
                # Simulate a blanket rejection separately from the protected-analysis constraint.
                if aux[-1]==256:
                    buff=(ct.c_int*20)()
                    assert all(api.plans314(0,n,0,0,0,0,0,4647,256,buff)==0 for n in RACK)
                else:reports.append(matrix(api,*aux))
        finally:
            if os.name=='nt':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    out=BASE/'tests'/('fit'+tag[8:]+'-matrix')
    out.mkdir(exist_ok=True)
    proof=dict(tag=tag,source=h,baseRacks=3072,locks=sum(x['checked']for x in reports),recommendations=sum(x['offers']for x in reports),refusals=512,reports=reports)
    print({k:v for k,v in proof.items()if k!='reports'})
    print([r['counts']['distinct']for r in reports[:6]],reports[0]['cases'])
    (out/'verified.json').write_text(json.dumps(proof,indent=2),encoding='utf8')
if __name__=='__main__':run(sys.argv[1])
