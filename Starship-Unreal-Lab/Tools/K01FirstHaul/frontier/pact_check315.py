"""Exercise selected Slate warehouse rows with synthetic dispatches and real district ticks.
Only the drawing primitives, successful unsigned quote and ledger adapter are test doubles.
No client, profile, or original sample is edited.
"""
from pathlib import Path
import ctypes as ct, _ctypes, json, sys, hashlib, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import compile_kernel
ROOT=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01FirstHaul'
SHIM=r'''#include <stdio.h>
#include <string>
#include <vector>
#define TEXT(x) x
struct FString:std::string{
 using std::string::string;
 FString(const std::string& x):std::string(x){}
 template<class... A>static FString Printf(const char* fmt,A... args){
    char temp[220];snprintf(temp,sizeof(temp),fmt,args...);return FString(temp);
 }
};
using namespace ZGCharter;
namespace Ch=ZGCharter;
namespace WFBenchColor { constexpr int Amber=1, Good=2; }
struct Item{ int op; Item* AsObject(){return this;} };
struct List:std::vector<Item*> { int Num()const{return (int)size();} };
List items;
List& A(int,const char*){return items;}
FString S(Item*,const char*){return TEXT("charter_order");}
int I(Item* item,const char*){return item->op;}
int I(int val,const char*){return val;}
struct Offer {int reason,at,rate;};
bool Has(Offer o,const char*){return o.reason!=0;}
int I(Offer o,const std::string& name){return name=="at"?o.at:o.rate;}
namespace WFEconomy {
 Offer CharterQuote(int shift,int,Terms,int,int){return {0,shift,100};}
}
std::string lines;
void Ruling(int,float){}
void choice(int,const char*,const FString&,Offer){}
void Kicker(int,const FString& text,int){lines+=text+"|";}
void Row298(int,const FString& k,const FString& v,int=0){lines+=k+" / "+v+"|";}
#ifdef _WIN32
#define ENTRY extern "C" __declspec(dllexport)
#else
#define ENTRY extern "C"
#endif
'''
MAIN=r'''
// Feed the selected warehouse block the same current-state fields as Slate.
void render(const Book& b,int at,int journal){
 const int Mid=0,e=0,d=at,CharterShip=0;
 lines.clear();
 PANEL
}
ENTRY int replay(int offset,int pause,int crew,int runs,int* dst,char* caption){
 State x;Activity a;Book b;x.Shift=offset;x.Qty[HubParts]=94;
 Terms p={Machinery,2,400,1,0,runs,crew};
 int delta=0,cash=6000;
 auto order=[&](int op,int stake){
    if(propose(b,x,op,p,stake,true,cash,delta)!=Clear)return false;
    cash+=delta;return true;
 };
 if(!order(Commission,5000))return 1;
 Item start{Commission},contract{Contract},stop{Pause},go{Resume},redo{Reassign};
 items.clear();items.push_back(&start);render(b,x.Shift,0);
 snprintf(caption,400,"%s",lines.c_str());caption+=400;
 if(!order(Contract,0))return 2;
 items.push_back(&contract);
 if(pause){if(!order(Pause,0))return 3;items.push_back(&stop);}
 int rate=0;
 for(int t=0;t<=21;t++){
    if(t){
        if(pause&&t==pause+1){if(!order(Resume,0))return 4;items.push_back(&go);}
        const int prev=b.Pledged;
        if(!advance(x,offset+t,a)||!step(x,a,b))return 5;
        if(b.Depart==x.Shift)rate=prev?b.Rate:0;
    }
    render(b,x.Shift,rate);
    for(int val:{x.Shift,b.Expiry,b.Run,b.Pledged,b.Depart,b.Delivered,b.Stop,b.Shipped,x.Held[MineParts],b.Mode,b.Until,
                 b.Served,b.Float,b.Turnover,b.Sold,b.Rate,b.Net,b.Pay,b.Freight,rate})*dst++=val;
    snprintf(caption,400,"%s",lines.c_str());caption+=400;
 }
 if(b.Mode==Home&&!b.Pledged){
     if(!order(Reassign,0))return 6;
     items.push_back(&redo);render(b,x.Shift,0);
     if(lines.find("已收")!=std::string::npos)return 7;
 }
 items.clear();return 0;
}
'''
FIELDS='shift expiry run left lastDepart lastPayment stop deliveredUnits held mode until served float turnover sold rate net wages freight flyingRate'.split()
def sliced(text,a,b):
    j=text.index(a)
    return text[j:text.index(b,j)]
def source(tag):
    folder=ROOT/(tag+'-play')/'selection'
    def read(name):return (folder/('Wayfarer'+name)).read_text('utf-8-sig')
    code=''
    for f,guard in [('Economy.cpp','ZG_DISTRICT_1'),('Economy.h','ZG_CHARTER_1')]:
        block=sliced(read(f),'#ifndef '+guard,'#endif')+'#endif\n'
        assert '#include' not in block
        code+=block
    wb=read('Workbench298.inl')
    assert '未结清则停航' not in wb and '12 班内发完' not in wb
    table=sliced(wb,'struct FPact315 {','static FString BoatState298(')
    panel=sliced(wb,'int signed315=0;', 'const int plant=Ch::origin')
    assert panel.endswith('        ') and panel.count('Ruling(Mid,10.f);')==1
    return code+SHIM+table+MAIN.replace('PANEL',panel)
def one(api,offset,pause,crew,runs):
    buf=(ct.c_int*(22*len(FIELDS)))()
    text=ct.create_string_buffer(23*400)
    err=api.replay(offset,pause,crew,runs,buf,text)
    assert err==0,err
    def label(i):return text.raw[400*i:400*(i+1)].split(b'\0')[0].decode('utf8')
    end=offset+12
    due=f'最迟第 {end} 班发出'
    assert label(0)==due+'  ·  逾期停航|',label(0)
    shifts=[]
    for tick in range(22):
        state=dict(zip(FIELDS,buf[tick*len(FIELDS):(tick+1)*len(FIELDS)],strict=True))
        day=tick+offset
        screen=label(tick+1)
        assert state['expiry']==end and state['shift']==day
        assert due in screen and str(state['rate'])+' CR / U' in screen
        trips=[r for r in shifts+[state] if r['lastDepart']==r['shift'] and r['run'] and r['shift']<=end][:3]
        eta=[r['shift']+2-crew for r in trips]
        waiting=(6-2*len(trips)) if day<=end else 0
        released=(6-2*len(trips)) if day>end else 0
        received=2*sum(t<=day for t in eta)
        flying=2*len(trips)-received
        assert state['left']==waiting
        assert state['held']==waiting+(2 if state['mode']==1 else 0)
        assert f'待发 {waiting} U / 已收 {received} U|' in screen,(day,screen)
        assert ('预计' in screen)==('在途' in screen)==bool(flying)
        if flying:assert f'在途 {flying} U / 预计第 {eta[-1]} 班到账|' in screen
        assert ('解除' in screen)==bool(released)
        if released:assert f'已解除 {released} U 预留' in screen and state['stop']
        if waiting:assert f'当前第 {day} 班  ·  逾期停航' in screen
        if runs==3:
            assert received==state['deliveredUnits'] and state['turnover']==received*state['rate']
        state.update(ui=screen)
        shifts.append(state)
    return dict(pause=pause,start=offset,crew=crew,runs=runs,before=label(0),shifts=shifts)
def prove(tag):
    code=source(tag)
    with tempfile.TemporaryDirectory(prefix='ZG-warehouse-')as folder:
        src=Path(folder)/'warehouse.cpp';src.write_text(code,encoding='utf8')
        api=ct.CDLL(str(compile_kernel(Path(folder),src)))
        try:
            outcomes=[one(api,*case)for case in [(0,5,0,3),(0,6,0,3),(0,8,0,3),(0,0,1,3),(44,5,1,3),(0,0,0,6),(92,6,0,3),(0,11,0,3)]]
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    yes,no=outcomes[:2]
    assert yes['shifts'][12]['lastDepart']==12 and yes['shifts'][14]['lastPayment']==14 and yes['shifts'][14]['deliveredUnits']==6
    assert no['shifts'][13]['stop']==1 and no['shifts'][13]['held']==0 and no['shifts'][13]['deliveredUnits']==4
    assert any('已解除' in r['ui'] and '在途' in r['ui']for v in outcomes for r in v['shifts'])
    assert any(r['run']>3 and r['mode']==1 and '在途' not in r['ui']for r in outcomes[5]['shifts'])
    check=dict(version=tag,sha256=hashlib.sha256(code.encode()).hexdigest(),sequences=outcomes)
    stored=ROOT/'tests'/('pact'+tag[8:]+'-rows')/'proof.json'
    stored.parent.mkdir(exist_ok=True)
    if stored.exists():assert check==json.loads(stored.read_bytes())
    else:stored.write_text(json.dumps(check,ensure_ascii=False,indent=1),encoding='utf8')
    print(stored.name,8*22,'shift rows, 8 quotes, origin, zero, late, fast, last-in-flight, extra sales and new mandate')
if __name__=='__main__':
    assert sys.argv[1][8:].isdigit() and sys.argv[1].startswith('crossing')
    prove(sys.argv[1])
