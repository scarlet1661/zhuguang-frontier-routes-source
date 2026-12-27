"""Cross-check native quote low/high bounds against production's thermal step.
UE receipts still own session admission, prices, money and persistence.
"""
import ctypes as ct, itertools,json,hashlib,re,sys,tempfile
from pathlib import Path
from native import compile_kernel
here=Path(__file__).resolve().parent
lab=here.parents[2]
def fragment(src,begin,end):
    assert src.count(begin)==1
    return begin+src.split(begin,1)[1].split(end,1)[0]

def check():
    assert __debug__
    rate,heat,plug=(f.read_text('utf-8')for f in (here/'cold_rate355.h',here/'cold355.h',
        lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerColdChain.cpp'))
    actual=fragment(plug,'double Damage=FMath::Max(0.,N(V,"temperature")',';').replace('N(V,"temperature")','temp')
    assert 'Broken(D)?22:4' in plug and '->' not in actual
    actual_rate=fragment(plug,'double WarmRate(int32 Grade)','\ndouble ')
    actual_rate=actual_rate.split('Map RiskSnapshot',1)[0]
    mod=fragment(rate,'inline double ConfigurationRate','inline int BaseSpace')
    shapes=fragment(heat,'struct FPrice','inline FLot Inspect')
    prediction=fragment(heat,'inline FPrice Estimate','    if(p.Fits&&lot.Ahead')
    cpp=r'''
#include <algorithm>
#include <cmath>
#include "power.h"
using int32=int;
namespace FMath {
using std::max;
template<class T>T Max(T x,T y){return x>y?x:y;}
template<class T>T Min(T x,T y){return x<y?x:y;}
template<class T>T Clamp(T x,T a,T b){return x<a?a:x>b?b:x;}
}
using Map=int;
using FString=int;
namespace WFCold {
'''+actual_rate+'\n}\n'+mod+shapes+prediction+r'''
    return p;
}
#ifdef _WIN32
#define LIB __declspec(dllexport)
#else
#define LIB
#endif
extern "C" LIB void query(int g,int mode,int sec,int kind,double initial,double* a){
  FLot l{};l.Temperature=4;l.Initial=initial;l.Qty=4;l.Space=24;
  l.Grade=g;l.Broken=(kind==2);l.Chance=kind==0?0:l.Broken?100:40;
  auto p=Estimate(l,sec,mode==1||mode==3,mode>=2);
  a[0]=p.Low;a[1]=p.High;a[2]=p.Safe;a[3]=p.Rate;a[4]=p.Space;
}
extern "C" LIB double expose(double rate,int sec,double alarm,double initial,int hz){
  double temp=4,q=initial;
  for(int i=0;i<sec*hz;++i){
    const double Delta=1./hz;
    if(i+1>=alarm*hz)temp=std::min(22.,temp+rate*Delta);
    '''+actual+r''';
    q=std::max(0.,q-Damage);
  }
  return q;
}
'''
    count=cases=0
    with tempfile.TemporaryDirectory(prefix='thermal355-') as work:
        root=Path(work)
        (root/'power.h').write_bytes((here/'power.h').read_bytes())
        src=root/'probe.cpp';src.write_text(cpp,encoding='utf8')
        handle=ct.CDLL(str(compile_kernel(root,src)))
        try:
            I,D=ct.c_int,ct.c_double
            handle.query.argtypes=[I,I,I,I,D,ct.POINTER(D)];handle.query.restype=None
            handle.expose.argtypes=[D,I,D,D,I];handle.expose.restype=D
            for grade,mode,seconds,kind,quality in itertools.product(range(3),range(4),
                    (13,14,15,22,33,44,49,53,59,61,68,80,86,100,121,148,181,250,360),(0,1,2),(100.,73.75,9.9)):
                out=(D*5)()
                handle.query(grade,mode,seconds,kind,quality,out)
                low,high,safe,rate,space=out
                r=[.18,.12,.08][grade]*[1,.5,.6,.5][mode]
                assert rate==r and 0<=low<=high==quality and safe==int(4/r+1e-8)
                assert space==[24,20,22,20][mode]
                cases+=1
                for alarm in ([1000]if not kind else [0]if kind==2 else [14,18,22,1000]):
                    for hz in (10,20,30,60):
                        measured=handle.expose(r,seconds,alarm,quality,hz)
                        assert low-1e-6<=measured<=high+1e-6,(grade,mode,seconds,kind,quality,alarm,hz,low,high,measured)
                        count+=1
        finally:
            import _ctypes
            if sys.platform=='win32':_ctypes.FreeLibrary(handle._handle)
            else:_ctypes.dlclose(handle._handle)
    return dict(estimates=cases,profiles=count,probe=hashlib.sha256(cpp.encode()).hexdigest(),
                note='Thermal kernel only. No manual intervention or backup. 10, 20, 30 and 60 Hz.')
if __name__=='__main__':print(json.dumps(check()))
