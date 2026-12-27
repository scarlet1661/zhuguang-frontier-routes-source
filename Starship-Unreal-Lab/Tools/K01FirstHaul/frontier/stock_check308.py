"""Offline differential test. Compile TradeCells from the exact two game selections.
The adapter only supplies the array and field access API. Expected slots use a
separate ordered stack, with explicit debits and credits from the scenario."""
import _ctypes, ctypes as c, hashlib, json, random, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from native import compile_kernel
OUT=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01FirstHaul'
HASH={307:'ece755c95462e600c20681df78eaf4ee6b1e27e44864a16b1134cbb5d511cc6b',
      308:'d66456e3d80ca3ebf1b7c75c4fb15ae01f0f9aefffe0d04a2e5e105d560fd23e'}
GOODS=('water','food','medicine','ore','parts')
PRE=r"""
#include <string>
#include <vector>
#include <algorithm>
#include <initializer_list>
#define TEXT(A) A
const int INDEX_NONE=-1;
using int32=int;
struct FString: std::string{
    using std::string::string;
    bool IsEmpty()const{return empty();}
    void Empty(){clear();}
};
template<typename T>struct TArray:std::vector<T>{
    int Num()const{return int(this->size());}
    void Empty(){this->clear();}
    void SetNum(int n){this->resize(n);}
    void Add(const T&t){this->push_back(t);}
    int IndexOfByKey(const T&t)const{
        auto it=std::find(this->begin(),this->end(),t);
        return it==this->end()?INDEX_NONE:int(it-this->begin());
    }
};
struct Row {
    const char* kind;const char* good;int qty,input,out;
    const Row* AsObject()const{return this;}
};
FString S(const Row* r,FString k){return k=="kind"?r->kind:r->good;}
int I(const Row* r,FString k){return k=="input_units"?r->input:r->qty;}
bool B(const Row* r,FString){return r->out!=0;}
int I(int n,FString){return n;}
bool In(const FString& s,std::initializer_list<FString> a){return std::find(a.begin(),a.end(),s)!=a.end();}
namespace WFEconomy {
const std::vector<FString> keys={"water","food","medicine","ore","parts"};
int index(const FString& k){return int(std::find(keys.begin(),keys.end(),k)-keys.begin());}
}
struct Rack{
    const int* qty;
    std::vector<const Row*> rows;
    int GetObjectField(const FString& k)const{return qty[WFEconomy::index(k)];}
};
using Map=const Rack*;
Map M(Map e,FString){return e;}
namespace WFEconomy {const auto& Goods(Map){return keys;}}
const auto& A(Map e,FString){return e->rows;}
"""
POST=r"""
extern "C" __declspec(dllexport) void cells(const Row* rows,int n,const int* hold,int capacity,int* result){
    Rack r={hold,{}};
    for(int j=0;j<n;++j)r.rows.push_back(rows+j);
    const auto bins=TradeCells(&r,capacity);
    for(int j=0;j<capacity;++j)result[j]=WFEconomy::index(bins[j]);
}
"""
class Row(c.Structure):
    _fields_=[('kind',c.c_char_p),('good',c.c_char_p),('qty',c.c_int),('units',c.c_int),('out',c.c_int)]

def samples():
    seed=OUT/'tests/agency196-a7386f/company_save.json'
    assert hashlib.sha256(seed.read_bytes()).hexdigest()=='2297847ac99fbe13bc4b52d2b0a9bb7d6f92a7624a83a5e4c68367468a2702d4'
    base=json.loads(json.loads(seed.read_bytes())['payload'])['economy']
    assert not any(a['units'] for a in base['hold'].values())
    log=base['ledger']+[dict(kind='upgrade',key='hold',level=j) for j in [1,2]]
    assert sum(r['qty'] for r in log if r['kind']=='shipyard_supply')==40
    log.append(dict(kind='buy',good='parts',qty=1))
    yield "single",log.copy(),['parts']+['']*31
    log.append(dict(kind='buy',good='water',qty=31))
    yield "mixed",log.copy(),['parts']+['water']*31
    rng=random.Random(308)
    for width in (24,28,32):
        log=[];cells=['']*width
        # Include every supported non-market receipt. Only stock effects are
        # evaluated here. The client separately checks actual permissions.
        draws=[('buy','medicine',1),('buy','ore',4),('processing_start','ore',-4),
               ('processing_collect','parts',2),('buy','parts',9),
               ('shipyard_supply','parts',-6),('shipyard_return','parts',4),
               ('relay_install','parts',-4),('module_start','parts',-3),
               ('ship_fit','parts',-2),('assay_work','ore',3),('assay_work','ore',-3),
               ('assay_work','parts',2),('sell','parts',-2),('sell','medicine',-1)]
        for i in range(245):
            if i<len(draws):kind,good,delta=draws[i]
            else:
                free=cells.count('')
                if free and (free==width or rng.choice((0,1))):
                    kind,good,delta='buy',rng.choice(GOODS),rng.randint(1,min(free,7))
                else:
                    kind,good='sell',rng.choice([x for x in cells if x])
                    delta=-rng.randint(1,cells.count(good))
            entry={'kind':kind}
            if kind in ('buy','sell','assay_work'):entry.update(good=good,out=delta<0)
            entry['input_units' if kind in ('processing_start','module_start') else 'qty']=abs(delta)
            log.append(entry)
            indices=[i for i,g in enumerate(cells) if g==('' if delta>0 else good)]
            assert len(indices)>=abs(delta)
            for pos in (indices[:delta] if delta>0 else indices[delta:]):cells[pos]=good if delta>0 else ''
            yield f'{width}-{i}',log.copy(),cells.copy()

def run(version):
    path=OUT/f'crossing{version}-play/selection/WayfarerCargo.cpp'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH[version]
    code=path.read_text(encoding="utf-8-sig")
    start=code.index('TArray<FString> TradeCells(')
    end=code.index('Slots.SetNum(Count);return Slots;\n}',start)+len('Slots.SetNum(Count);return Slots;\n}')
    with TemporaryDirectory(prefix='ZGcargo308-') as d:
        folder=Path(d)
        file=folder/'probe.cpp'
        file.write_text(PRE+code[start:end]+'\n'+POST,encoding='utf-8')
        api=c.CDLL(str(compile_kernel(folder,file)))
        api.cells.argtypes=[c.POINTER(Row),c.c_int,c.POINTER(c.c_int),c.c_int,c.POINTER(c.c_int)]
        api.cells.restype=None
        count=0
        try:
            for name,events,expected in samples():
                rows=(Row*len(events))(*(Row(r['kind'].encode(),r.get('good','').encode(),r.get('qty',0),
                       r.get('input_units',0),int(r.get('out',False))) for r in events))
                have=(c.c_int*5)(*(expected.count(x) for x in GOODS))
                got=(c.c_int*len(expected))()
                api.cells(rows,len(rows),have,len(expected),got)
                actual=[(GOODS+('',))[n] for n in got]
                if version==307 and name=='mixed':
                    assert actual==['water']*31+['parts']
                    print('307 reproduced: existing part moved from cell 0 (05) to 31 (01)')
                    return
                assert actual==expected,(name,expected,actual)
                count+=1
            assert version==308 and count==737
            print('308 kept the part at 05. Verified',count,'packing states')
        finally:
            _ctypes.FreeLibrary(api._handle)

if __name__=='__main__':
    assert __debug__ and sys.platform=='win32'
    for v in (307,308):run(v)
