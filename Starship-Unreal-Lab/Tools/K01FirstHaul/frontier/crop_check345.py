"""T0040. Execute the selected C++ greenhouse, not a Python copy.

Small string/map adapters for isolated shelf inputs. Extract the exact crop,
repair and posting branches. Excludes other producers, aircraft, UI rendering
and unrelated ledger writes. Both old and new candidates must agree on stock.
"""
from pathlib import Path
import ctypes as ct
import hashlib
import json
import sys
import tempfile
from native import HERE,compile_kernel

PROLOGUE=r'''
#include <algorithm>
#include <cstdio>
#include <string>
#include <map>
#include <memory>
#include <cstring>
using int32=int;
#define TEXT(x) x
struct FString : std::string {
    using std::string::string;
    bool IsEmpty() const{return empty();}
    template<class... Args> static FString Printf(const char* format,Args... args){
        char text[512]={};
        std::snprintf(text,sizeof text,format,args...);
        return text;
    }
};
struct Fields;
using Map=std::shared_ptr<Fields>;
struct Fields {
    std::map<FString,Map> objects;
    std::map<FString,int> nums;
    std::map<FString,FString> words;
    void SetNumberField(const FString& name,int qty){nums[name]=qty;}
};
namespace FMath{using std::max;using std::min;
inline int Min(int a,int b){return min(a,b);}
inline int Max(int a,int b){return max(a,b);}
}
Map node(){return std::make_shared<Fields>();}
Map M(const Map& p,const char *k){auto it=p->objects.find(k);return it==p->objects.end()?node():it->second;}
bool Has(const Map& p,const char *k){return p->objects.count(k)!=0;}
int I(const Map& p,const char *k){auto it=p->nums.find(k);return it==p->nums.end()?0:it->second;}
int Count(const Map& p,const FString& k){return I(p,k.c_str());}
int Get(const Map& p,const char *k){return I(p,k);}
bool B(const Map& p,const char *k){return I(p,k)!=0;}
FString S(const Map& p,const char *k){auto it=p->words.find(k);return it==p->words.end()?FString{}:it->second;}
void Set(const Map& p,const char *k,int x){p->nums[k]=x;}
void Set(const Map& p,const char *k,const FString& x){p->words[k]=x;}
namespace WFRelayProject { bool Online(const Map&){return false;} }
namespace WFInterstellar {
    struct Corridor {bool Valid=false;};
    int SystemForPort(const FString&){return 0;}
    Corridor CorridorPlan(const FString&,const FString&){return {};}
}
'''

def fragment(blob, start, end):
    assert blob.count(start)==1,start
    a=blob.index(start)
    return blob[a:blob.index(end,a+len(start))]

def extract(path,old):
    src=path.read_text(encoding='utf-8-sig')
    # House 3 is separate from the district's surface farm.
    come=fragment(src,'bool AdvanceMarket(const Map& E,const FString& Port)','Map ProjectedMarket(')
    turn=fragment(src,'static void turn(const Map& E,int previous','// Inside WFEconomy')
    shift=fragment(src,'static bool shift(const Map& E,int requested)','        Restock(E);')
    hint=fragment(src,'FString PortWatch(const Map& D','Map Orders()')
    assert 'if(Has(E,"dispatch")&&Port==TEXT("meadow")&&In(Good,{"parts","food"}))continue;' in src
    assert 'const bool ready=' in turn and turn.rstrip().endswith('}')
    # Replace the empty ancillary yards/relay processing only. Their stock is independent.
    start=turn.index('if(!Has(E,"district")||timed)')
    body=turn[:start]+'(void)r;\n'+turn[turn.index('const bool ready='):].rstrip()
    # The extracted tail closes Dispatch too.
    pre=fragment(src,'int32 Remaining(const Map& E){','\n')
    pre+='\n'+fragment(src,'int32 Unreserved(const Map& E){','void EnableMarket(')
    pre+='\n'+fragment(src,'namespace Dispatch {','static const char* bin[]=')
    pre+='\n'+fragment(src,'static void charge(const Map& r,const char* k,int delta)','static bool receive(')
    if not old:
        pre+=fragment(src,'struct FBenchCrop345 {','// Digest the named inter-port service')
    branch=fragment(hint,'if(order==TEXT("greenhouse")','\n    return {};')
    if old:branch='const auto G=Dispatch::garden(E),R=Dispatch::farm(E);\n'+branch
    return '\n'.join([
        PROLOGUE,pre,body,
        fragment(src,'static void NurseryTrade(const Map& E,const Map& stock,','// Compact player-facing line'),
        'FString bulletin(const Map& E){const FString order="meadow_return";',
        branch,'return {};}',
        fragment(come,'bool AdvanceMarket(', '    if(!Has(E,"district")&&Has(E,"industrial_market"))'),
        fragment(come,'if(Has(E,"dispatch"))Dispatch::turn(', '\n'),'return true;}',
        'void tick(const Map& E,int requested){auto book=M(E,"district");Set(book,"shift",requested);',
        shift[shift.index('if(requested%3==0)'):],'}}',
        DRIVER])

DRIVER=r'''
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
static Map E;
extern "C" EXPORT int play(int op,int a,int b,int c,int d,int* values,char* hint){
    if(op==0){
        E=node();
        for(auto k:{"district","stocks","dispatch","frontier","market"})E->objects[k]=node();
        M(E,"district")->objects["transfer"]=node();
        M(E,"stocks")->objects["meadow"]=node();
        M(E,"dispatch")->objects["nursery"]=node();
        Set(M(E,"market"),"last_port","meadow");
        Set(M(E,"frontier"),"phase",c?"recovered":"shortage");
        Set(M(E,"frontier"),"delivered",c?8:0);
        Set(M(E,"district"),"aid_due",12);
        Set(Dispatch::farm(E),"food",a);
        Set(Dispatch::farm(E),"parts",b);
    }
    auto s=Dispatch::farm(E),g=Dispatch::garden(E),f=M(E,"frontier");
    if(Dispatch::location(E).IsEmpty())return -1;
    int step=0;
    if(op==1){
        auto bill=M(M(E,"district"),"transfer");
        Set(bill,"good",a?"parts":"food");Set(bill,"qty",b);Set(bill,"posted",c);
        Set(bill,"port",d?"haven":"meadow");
    }
    if(op==2)tick(E,I(M(E,"district"),"shift")+1);
    if(op==3)step=AdvanceMarket(E,a?"haven":"meadow")?1:0;
    if(op==4){
        const char* good=a?"parts":"food";
        Dispatch::charge(s,good,b);
        NurseryTrade(E,s,"meadow",good,b<0?-b:b,b<0);
    }
    int out[]={I(s,"parts"),I(s,"food"),I(g,"crop"),I(g,"harvest"),I(g,"sparesUsed"),I(g,"lost"),
        I(g,"customer"),I(g,"first"),I(f,"delivered"),I(f,"player_units"),I(f,"repair_cycle"),I(g,"reserve"),
        I(g,"trade"),I(g,"assist"),I(M(E,"district"),"shift"),I(M(E,"market"),"cycle"),
        S(f,"phase")=="recovered"?2:S(f,"phase")=="restoring"?1:0};
    std::copy(std::begin(out),std::end(out),values);
    auto text=bulletin(E);
    std::memcpy(hint,text.c_str(),text.size()+1);
    return step;
}
'''

COLUMNS="parts food crop harvest used skipped eaten first delivered personal fitted out sold aid shift portCycle state".split()
def exercise(call,old):
    def play(op=0,a=0,b=0,c=0,d=0):
        out=(ct.c_int*len(COLUMNS))()
        words=ct.create_string_buffer(512)
        moved=call(op,a,b,c,d,out,words)
        assert moved in (0,1)
        return dict(zip(COLUMNS,out),message=words.value.decode('utf8'),changed=moved)
    edges=[]
    for filters in (0,1):
        for free in (3,4,10):
            # One meal of 2 U is consumed before a regular harvest.
            initial=32-free
            play(0,initial,filters,1)
            for t in (1,2):
                a=play(2)
                assert (a['shift'],a['food'],a['parts'],a['crop'])==(t,initial,filters,0)
            r=play(2)
            expected={(1,4):4,(1,10):10}.get((filters,free),0)
            assert (r['harvest'],r['food'],r['used'],r['parts'],r['eaten'],r['skipped'])==(
                expected,30-free+expected,int(bool(expected)),filters-int(bool(expected)),2,int(not expected)),r
            edges.append(dict(filters=filters,space=free,posted=r))
    cases={}
    for name,food,filters,transfer,word in (
        ('clear',20,1,(), '暂无急需'),('four',26,1,(), '能装 4 U'),
        ('three',27,1,(), '运走食品 1 U'),('both',27,0,(), '再补工程配件 1 U'),
        ('parts',20,0,(), '缺滤材'),('reserved',24,1,(0,5,2,0),'在途占 3 U'),
        ('foreign',24,1,(0,5,2,1),'能装 6 U'),('posted',24,1,(0,5,5,0),'能装 6 U'),
        ('waiting',16,0,(1,4,2,0),'工程配件 2 U 待入库')):
        v=play(0,food,filters,1)
        if transfer:v=play(1,*transfer)
        if not old:assert word in v['message'],(v,word)
        cases[name]=v['message']
    # Every possible one-pallet reservation and pre-meal stock. Also
    # enforce that the label reads only unposted units, not signed quantity.
    census=[]
    for parts in (0,1,2):
        for stock in range(31):
            for due in range(min(8,30-stock)+1):
                play(0,stock,parts,1)
                before=play(1,0,8,8-due,0)
                room=30-stock-due
                if not old:
                    text=before['message']
                    if room<4:assert f"运走食品 {4-room} U" in text,text
                    elif not parts:assert '缺滤材' in text,text
                    elif room<10:assert f"运走食品 {10-room} U" in text,text
                    else:assert "暂无急需" in text,text
                for _ in range(3):v=play(2)
                after=room+min(stock,2)
                crop=(min(10,after) if parts and after>=4 else 0)
                assert (v['crop'],v['used'],v['food'],v['skipped'])==(crop,int(crop>0),30-due-after+crop,int(not crop))
                census.append([parts,stock,due,v['crop'],v['used'],v['food'],v['skipped']])
    if old:assert '快满' in cases['four'] and '在途' not in cases['reserved']
    # No stale prediction becomes real production before actual receipt.
    play(0,16,0,1);play(1,1,4,2,0)
    for _ in range(3):pending=play(2)
    assert (pending['parts'],pending['harvest'],pending['used'])==(0,0,0)
    play(0,8,0,0)
    flow=[]
    def step(label,*args):
        entry=play(*args)
        if entry['state']==2:
            assert entry['food']==8+entry['harvest']-entry['eaten']-entry['out']
            assert entry['parts']==entry['sold']-6-entry['used']
            assert 0<=entry['food']<=30 and entry['parts']>=0
            assert entry['personal']==entry['delivered']==8 and entry['aid']==0 and entry['fitted']==0
        flow.append(dict(event=label,**entry))
        return entry
    def unchanged(prior,port):
        again=step("同港重靠",3,port)
        assert not again['changed'] and all(again[k]==prior[k] for k in COLUMNS),again
    delivered=step('送泵',4,1,8)
    assert (delivered['parts'],delivered['state'],delivered['delivered'])==(2,1,8)
    unchanged(delivered,0)
    opened=step('停靠启明',3,1)
    assert (opened['state'],opened['harvest'],opened['parts'],opened['first'])==(2,10,1,1)
    unchanged(opened,1)
    arrived=step('回访麦穗',3,0)
    assert (arrived['harvest'],arrived['first'],arrived['portCycle'])==(10,1,2)
    previous=arrived
    for shift in range(1,37):
        if shift==7:
            step('补滤材',4,1,2)
            previous=step('食品 5 U 待入库',1,0,5,0,0)
        if shift==10:
            step('食品到货',1,0,5,5,0)
            step('食品入库',4,0,5)
            previous=step('带走食品',4,0,-7)
        if shift in (16,25,31):
            step('补滤材',4,1,2)
            previous=step('带走食品',4,0,-10)
        now=step('生产班',2)
        unchanged(now,0)
        assert now['shift']==shift and now['first']==1
        incoming=5 if 7<=shift<=9 else 0
        assert now['food']+incoming<=30
        if shift%3:
            assert all(previous[k]==now[k] for k in COLUMNS if k!='shift')
        else:
            free=30-incoming-max(0,previous['food']-2)
            amount=now['harvest']-previous['harvest']
            assert amount==now['crop'] and 0<=amount<=free
            assert amount==(min(free,10) if previous['parts'] and free>=4 else 0)
            assert previous['parts']-now['parts']==int(amount>0)
            assert now['skipped']-previous['skipped']==int(not amount)
        if shift==6:assert (now['parts'],now['harvest'],now['skipped'])==(0,20,1)
        if shift==9:assert (now['parts'],now['harvest'],now['skipped'])==(2,20,2)
        if shift==12:assert (now['parts'],now['harvest'],now['skipped'])==(1,30,2)
        previous=now
    return dict(boundaries=edges,labels=cases,ledger=flow,cases=len(census),
        quantities=hashlib.sha256(json.dumps(census).encode()).hexdigest())

def run(root):
    import _ctypes
    result={}
    for tag in ('crossing344','crossing345'):
        selected=root/(tag+'-play')/'selection'
        path=selected/'WayfarerEconomy.cpp'
        old=tag=='crossing344'
        source=extract(path,old)
        with tempfile.TemporaryDirectory(prefix='tray345-') as tmp:
            path_cpp=Path(tmp)/'harvest.cpp'
            path_cpp.write_text(source,encoding='utf8')
            api=ct.CDLL(str(compile_kernel(Path(tmp),path_cpp)))
            try:
                api.play.argtypes=[ct.c_int]*5+[ct.POINTER(ct.c_int),ct.c_char_p]
                api.play.restype=ct.c_int
                data=exercise(api.play,old)
                assert data==exercise(api.play,old)
            finally:
                if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
                else:_ctypes.dlclose(api._handle)
        result[tag]=dict(data,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    a,b=result.values()
    assert a['quantities']==b['quantities'] and a['cases']==b['cases']==729
    assert [{k:v for k,v in row.items() if k!='message'} for row in a['ledger']]==[
        {k:v for k,v in row.items() if k!='message'} for row in b['ledger']]
    assert all([e['posted'][k] for k in COLUMNS]==[g['posted'][k] for k in COLUMNS]
               for e,g in zip(a['boundaries'],b['boundaries'],strict=True))
    return result

if __name__=='__main__':
    assert __debug__ and not sys.argv[2:]
    evidence=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
    report=run(evidence)
    last=report['crossing345']
    print(last['labels'])
    print(last['ledger'][-1])
    if sys.argv[1:]==['--record']:
        with (evidence/'tests/green345-t0040/ledger.json').open('x',encoding='utf8') as f:
            json.dump(report,f,ensure_ascii=False,indent=1)
