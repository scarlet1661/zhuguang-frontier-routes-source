"""T0042. Execute the shipping watch branches with map adapters, no account writes.

The kernel selects only the BR-001/relay route. It runs the same stock,
contract charge, intake, watch-turn and UI projections, independently of the
Unreal checkout test. Other districts, global validation and the carrier's
physical path are outside this test.
"""
import _ctypes
import ctypes as ct
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from crop_check345 import PROLOGUE, fragment
from native import compile_kernel, HERE

ADAPTER=r'''
#include <cmath>
#include <initializer_list>
#include <vector>
namespace FMath {
int FloorToInt(double a){return (int)std::floor(a);}
int Min3(int a,int b,int c){return Min(a,Min(b,c));}
int Max3(int a,int b,int c){return Max(a,Max(b,c));}
}
namespace WFCatalog {
struct FContract {int Gross, Service, LossPercent, CompletionBonus;};
}
static bool In(const FString& s,std::initializer_list<const char*> items){
    for(auto k:items)if(k==s)return true;
    return false;
}
struct Prop {
    int n=0; const char* s=nullptr;
    Prop(int v):n(v){}
    Prop(const char* v):s(v){}
    Prop(const FString& v):s(v.c_str()){}
};
using Item=std::pair<const char*,Prop>;
Map Make(std::initializer_list<Item> fields={}){
    auto o=node();
    for(auto x:fields){
        if(x.second.s)Set(o,x.first,FString(x.second.s));
        else Set(o,x.first,x.second.n);
    }
    return o;
}
void Set(const Map& p,const char* key,Map m){p->objects[key]=m;}
bool Equal(int x,int y){return x==y;}
static std::vector<Map> logLines;
void Add(const Map&,const char*,Map row){logLines.push_back(row);}
'''
DRIVER=r'''
#ifdef _WIN32
#define EXPOSE __declspec(dllexport)
#else
#define EXPOSE
#endif
static Map D,E;
extern "C" EXPOSE int play(int op,int qty,int gross,int service,int *out,char *result){
    const FString id="BR-001";
    bool yes=false;
    if(op==0){
        logLines.clear();
        D=Make({{"stage","rendezvous"},{"order_key","relief"}});
        E=Make();
        Set(D,"economy",E);Set(D,"flight",Make({{"dock","relay"}}));
        Set(E,"market",Make({{"cycle",1},{"last_port","relay"}}));
        Set(E,"district",Make());
        Set(E,"stocks",Make());Set(M(E,"stocks"),"relay",Make({{"water",qty},{"food",qty},{"medicine",qty}}));
        Set(E,"dispatch",Make());
        auto ticket=Make({{"id","BR-001"},{"order","relief"},{"dest","relay"},{"total",12},{"terms",42}});
        Set(Dispatch::log(E),"ticket",ticket);
        Set(Dispatch::log(E),"observe",Make({{"water",0},{"food",0},{"medicine",0},{"consumed",3},{"complete",1}}));
    }
    if(op==1){
        auto row=Make({{"terms",42},{"id","BR-001"}});
        if(Dispatch::sign(E,row)){
            auto bill=ContractInvoice({gross,service,50,0},100,0);
            Set(D,"stage","settled");Set(bill,"id",id);Set(D,"receipt",bill);
            Set(row,"kind","contract");Set(row,"delta",I(bill,"net"));Add(E,"ledger",row);yes=true;
        }
    }
    if(op==2||op==6)yes=Dispatch::receive(E,op==2?id:FString("BR-002"),qty);
    if(op==3||op==7){
        for(int i=0;i<qty;++i){
            auto book=M(E,"district");const int step=I(book,"shift")+1; Set(book,"shift",step);
            if(step%3==0)Dispatch::turn(E,step/3-1,true,0,true);
        }
    }
    if(op==4)yes=AdvanceMarket(E,"relay");
    if(op==8)yes=check439(E,qty,1);
    if(op==9)yes=check439(E,qty,2);
    const auto r=Dispatch::watch(E),stock=M(M(E,"stocks"),"relay");
    const auto view=ReadRack438(D,op==5?FString("BR-002"):id);
    int money=0,entries=0,water=0,food=0,med=0;
    for(const auto& row:logLines){
        if(S(row,"kind")=="contract")++entries;
        money+=I(row,"delta");
        water+=I(row,"water");food+=I(row,"food");med+=I(row,"medicine");
    }
    int raw[]={I(r,"water"),I(r,"food"),I(r,"medicine"),Dispatch::shifts(E),I(r,"own"),I(r,"feeder"),
               I(r,"consumed"),I(r,"complete"),I(r,"short"),I(r,"shuttle"),I(stock,"water"),I(stock,"food"),I(stock,"medicine"),
               money,entries,water,food,med,view.Level[0],view.Level[1],view.Level[2],view.Posted,view.Shifts(),view.Valid?1:0,
               I(M(E,"district"),"shift"),room(E,"relief","relay")?1:0};
    std::copy(std::begin(raw),std::end(raw),out);
    const auto hint=view.Need();
    std::memcpy(result,hint.c_str(),hint.size()+1);
    return yes?1:0;
}
'''

def selected(folder):
    cpp=(folder/'WayfarerEconomy.cpp').read_text(encoding='utf-8-sig')
    ui=(folder/'WayfarerWorkbench298.inl').read_text(encoding='utf-8-sig')
    src=lambda a,b:fragment(cpp,a,b)
    detect=src('static bool room(const Map& E,','// 113. General freight')
    receive=src('static bool receive(const Map& E,const FString& id','// Port 3 uses')
    turn=src('static void turn(const Map& E,int previous','// Inside WFEconomy')
    market=src('bool AdvanceMarket(const Map& E,const FString& Port)','    const int AidBefore=')
    post=src('static bool sign(const Map& E,','static bool receive(')
    assert 'if(!Equal(Get(T,"terms")' in post
    new='static int offset439(' in cpp
    extra='bool check439(const Map&,int,int){return false;}'
    ops=DRIVER
    if new:
        assert 'if(!shift(E,x,trail363,line363,posted439))return false;' in cpp
        assert 'if(!District::shift(E,t,nullptr,0,posted439))return false;' in cpp
        assert 'if(posted439)Set(posted,"watch_posted",posted439);' in cpp
        assert '&&!Has(prior,"watch_posted")' in cpp
        assert '||Has(last,"watch_posted")||' in cpp
        extra=src('static int offset439(','static bool shift(const Map& E,int requested,')
        extra+='''bool check439(const Map& E,int stamp,int n){
            int t=I(M(E,"district"),"shift")+1;
            const auto item=Make({{"watch_posted",stamp}}),expected=Make();
            '''+src('int posted439=0;\n    if(Has(item,"watch_posted"))','    if(carried)Set(expected,"rescue"')+'''
            return I(item,"watch_posted")==I(expected,"watch_posted");
        }'''
        ops=ops.replace('step/3-1,true,0,true);','step/3-1,true,0,true,op==7?0:offset439(E,step));')
    return '\n'.join([
        PROLOGUE.replace('return p->objects.count(k)!=0;', 'return p->objects.count(k)||p->nums.count(k)||p->words.count(k);'),
        ADAPTER,
        src('Map ContractInvoice(const WFCatalog::FContract&','\n}\n}')+'\n}',
        src('namespace Dispatch {','static bool supports('),
        'static bool sign(const Map& E,const Map& entry){const auto T=ticket(E);',
        post[post.index('if(!Equal(Get(T,"terms")'):],
        receive[:receive.index('    if(Has(E,"district")')],
        receive[receive.index('if(port==TEXT("relay")&&order==TEXT("relief"))'):receive.index('}else if(order==TEXT("greenhouse"))')],
        '}else return false;',
        receive[receive.index('    Set(T,"posted",cumulative);'):],
        turn[:turn.index('        for(auto& named:')], '(void)g;(void)s;(void)farmWasOpen;(void)aid;\n}}}}',
        'using namespace Dispatch;',
        'bool room(const Map& E,const FString& order,const FString& dest){',
        fragment(detect,'if(dest==TEXT("relay")','    return quantity('),'return false;}',
        market,'return true;}',
        fragment(ui,'struct FWatchRack438 {','FWatchRack438 LiveRack438()const'),
        extra,ops])

COLUMNS='water food kits shifts own feeder consumed complete short shuttle depotW depotF depotK net bills W F K showW showF showK posted staffed valid shift room'.split()
def run(root,gen,checks):
    sample=root/'tests/safe174-2/state-004.json'
    assert hashlib.sha256(sample.read_bytes()).hexdigest()=='3856046715982b06edd4409beeca0801005fa72c14af9969628b37bf39f2655d'
    snapshot=json.loads(sample.read_text(encoding='utf-8-sig'))['data']
    s=snapshot['economy']['dispatch']
    assert [s['observe'][k]for k in ('water','food','medicine','consumed','complete')]==[0,0,0,3,1]
    assert s['ticket']['total']==12 and s['ticket']['id']=='BR-001' and s['ticket']['terms']==snapshot['contract_terms']
    terms=s['ticket']['terms']
    assert (terms['gross'],terms['service'],terms['loss_percent'])==(1200,70,50)
    folder=root/f'crossing{gen}-play/selection'
    kernel=selected(folder)
    with tempfile.TemporaryDirectory(prefix='relay438-')as temp:
        path=Path(temp)/'relay.cpp'
        path.write_text(kernel,encoding='utf-8')
        api=ct.CDLL(str(compile_kernel(path.parent,path)))
        try:
            api.play.argtypes=[ct.c_int]*4+[ct.POINTER(ct.c_int),ct.c_char_p]
            api.play.restype=ct.c_int
            def play(op,qty=0):
                cells=(ct.c_int*len(COLUMNS))()
                data=ct.create_string_buffer(256)
                passed=api.play(op,qty,terms['gross'],terms['service'],cells,data)
                return bool(passed),dict(zip(COLUMNS,cells),hint=data.value.decode('utf8'))
            res=checks(play)
        finally:
            (_ctypes.FreeLibrary if sys.platform=='win32' else _ctypes.dlclose)(api._handle)
    return dict(edition=gen,inputs=terms,extract=hashlib.sha256(kernel.encode()).hexdigest(),**res)
def paths(play,modern):
    c=0
    inputs=0
    chronicle={}
    def event(op,qty=0,success=False,legacy=False):
        nonlocal c,inputs
        yes,x=play(op,qty)
        assert yes==success,(op,qty,x)
        inputs+=1
        if op==5:
            assert not x['valid'] and not x['posted'] and not x['hint']
            return x
        assert x['valid'] and x['net']==1130*x['bills'] and x['bills'] in (0,1)
        assert x['own']==x['posted']==x['W']+x['F']+x['K']
        assert x['shifts']==x['staffed']==min(x['water'],x['food'],x['kits'])
        assert x['consumed']==x['complete']*3
        assert x['feeder']%3==0
        if modern and not legacy:assert x['shuttle']>=0,x
        assert x['room']==int(max(x['water'],x['food'],x['kits'])<=2)
        for i,k in enumerate(('W','F','K')):
            q=x[('water','food','kits')[i]]
            assert q==x['show'+k]==1+x[k]+x['feeder']//3-x['complete'] and 0<=q<=6
            assert x['depot'+k]==start-x['feeder']//3>=0
            assert x[k]==max(0,min(x['posted']-i*4,4))
        c+=1
        return x

    start=8
    for branch in ('none','partial','complete','other_first'):
        trail=chronicle[branch]=[]
        def record(op,qty=0,success=False):
            v=event(op,qty,success)
            trail.append(v)
            return v
        a=record(0,start)
        assert event(2,8)==a
        if branch=='none':
            assert not a['shifts'] and not a['net']
            assert event(4)==a
            continue
        if branch=='other_first':
            earlier=record(3,9)
            assert not earlier['bills'] and not earlier['posted'] and earlier['feeder']==6 and earlier['shifts']==2
        billed=record(1,0,True)
        assert billed['net']==1130 and billed['posted']==0
        assert event(1)==billed
        assert event(2,12)==billed and event(6,8)==billed and event(2,5)==billed and event(4)==billed
        p=record(2,8,True)
        assert p['posted']==8 and p['shifts']==billed['shifts'] and '等药包' in p['hint']
        assert event(2,8)==event(2,4)==event(2,16)==event(4)==p
        if branch=='partial':continue
        full=record(2,12,True)
        assert full['shifts']==billed['shifts']+4 and full['feeder']==billed['feeder']
        assert not full['room'] and full['hint']=='暂缓收货'
        assert event(2,12)==event(4)==event(1)==full
        event(5)
        used=record(3,3)
        assert used['shifts']==full['shifts']-1
        enough=record(3,3*(used['shifts']-2))
        assert enough['room'] and enough['hint']=='可再收  12 U'
        assert event(4)==enough

    # A partial truck coinciding with the scheduled boat. Earlier ledgers
    # must still reconstruct byte-for-byte with their original rule.
    for k in (4,8):
        event(0,start)
        event(1,0,True)
        event(2,k,True)
        event(3,8)
        if modern:
            event(8,k,True)
            event(8,12-k)
            event(9,k)
        prior=event(7,1,legacy=True)
        assert prior['shuttle']==-6 and prior['feeder']==0 and prior['depotK']==8
        event(0,start)
        event(1,0,True)
        event(2,k,True)
        present=event(3,9,legacy=not modern)
        after=event(2,12,True,legacy=not modern)
        chronicle['between'+str(k)]=[prior,present,after]
        if modern:
            assert (present['shuttle'],present['feeder'],present['depotK'])==(6,6,6)
            assert present['posted']==k and after['posted']==12 and after['shifts']==6 and after['net']==1130
        else:assert present==prior and after['shifts']==4
    for start in (0,1,2,8):
        for posted in (0,4,8,12):
            event(0,start)
            event(1,0,True)
            if posted:event(2,min(8,posted),True)
            if posted==12:event(2,12,True)
            for j in range(12):
                now=event(3,3)
                assert now['own']==posted
            if posted<8:event(2,8,True)
            if posted<12:event(2,12,True)
            assert event(4)['own']==12
    return dict(states=c,events=inputs,timelines=chronicle)

def compare(root,version=439):
    result={}
    for n in (438,version):
        result[str(n)]=run(root,n,lambda f:paths(f,n>438))
    past,updated=result.values()
    for key in ('none','partial','complete','other_first'):
        assert past['timelines'][key]==updated['timelines'][key]
    for key in ('between4','between8'):
        assert past['timelines'][key][0]==updated['timelines'][key][0]
    return result

if __name__=='__main__':
    assert __debug__
    print(json.dumps(compare(HERE.parents[2]/'Automation/Evidence/K01FirstHaul'),ensure_ascii=False))
