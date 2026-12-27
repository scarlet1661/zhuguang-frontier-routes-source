"""Run the compiled rack placement function against every 4- and 8-seat fill.
Synthetic objects carry unit identifiers, not inferred ranks in a preview.
"""
import _ctypes
import ctypes as c
import hashlib
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from native import compile_kernel
from stock_check308 import PRE, OUT
HEADER=PRE[:PRE.index('struct Row {')]+r"""
struct Data{TArray<int> Values;FString role,kind;int id;};
using Map=const Data*;
FString S(Map value,const FString& key){
    if(key=="kind")return value->kind;
    if(key=="role")return value->role;
    if(key=="good")return FString(1,static_cast<char>('0'+value->id));
    return "";
}
struct Field{Map Data;};
Field V(Map a){return {a};}
bool Equal(Map a,Map b){return a->kind==b->kind&&a->role==b->role;}
struct FVector3f{
    double x,y,z;
    FVector3f(double a=0,double b=0,double d=0):x(a),y(b),z(d){}
};
struct FWayfarerCase{
    FVector3f Position,Size;
    FString Kind,Role,Good,ContentName,ContentGood,Code;
    int Units;
};
struct FWayfarerBay{
    int Index,Units=0;bool Upper;
    TArray<Map> Contents;TArray<FWayfarerCase> Cases;
};
struct FWayfarerCargo{
    static FWayfarerBay ProfileFor(const TArray<Map>&,int32,bool,bool);
};
"""
BRIDGE=r"""
extern "C" __declspec(dllexport) int placed(int m,int n,bool k,int mix,double* xyz){
    Data slots[8]={};TArray<Map> cells;
    for(int j=0;j<n;++j){
        Data& v=slots[j];int r=n-1-j;v.id=r;
        if(m & (1<<r)){
            v.Values.Add(r);
            v.role=(j<mix)?"contract":"trade";
            v.kind=(mix==4 && j<4)?"equipment":"supplies";
        }
        cells.Add(&v);
    }
    auto bay=FWayfarerCargo::ProfileFor(cells,n==4?4:0,n==4,k);
    for(const auto& box:bay.Cases){
        double* w=xyz+4*(box.Good[0]-'0');
        *w=box.Units;w[1]=box.Position.x;w[2]=box.Position.y;w[3]=box.Position.z;
    }
    return bay.Units;
}
"""
def profile(v):
    root=OUT/f'crossing{v}-play'
    path=root/'selection/WayfarerCargo.cpp'
    import json
    key='WayfarerRuntime/Private/WayfarerCargo.cpp'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads((OUT/f'ue59/crossing{v}-play-source.json').read_bytes())['playerInputs'][key]
    text=path.read_text(encoding='utf-8-sig')
    lo=text.index('FWayfarerBay FWayfarerCargo::ProfileFor(')
    return text[lo:text.index('TArray<FWayfarerBay> FWayfarerCargo::Plan(',lo)]
def run(v):
    with TemporaryDirectory(prefix='ZG-Skid-') as folder:
        p=Path(folder)/'skid.cpp'
        p.write_text(HEADER+profile(v)+BRIDGE,encoding='utf-8')
        dll=c.CDLL(str(compile_kernel(p.parent,p)))
        try:
            dll.placed.argtypes=[c.c_int,c.c_int,c.c_bool,c.c_int,c.POINTER(c.c_double)]
            dll.placed.restype=c.c_int
            def test(n,mask,rig=True,mix=0):
                a=(c.c_double*(4*n))()
                assert dll.placed(mask,n,rig,mix,a)==mask.bit_count()
                return {i:tuple(a[4*i:4*i+4])for i in range(n)if a[4*i]}
            anchor=test(4,1)[0]
            assert (anchor==test(4,15)[0])==(v>=309)
            legacy=[test(n,m,False) for n in (4,8) for m in range(1<<n)]
            legacy.extend(test(8,m,True,k) for m in (240,255) for k in (4,8))
            if v==308:return legacy
            floor=[(-.2875,.18,.2625),(.2875,.18,.2625),(-.2875,.18,-.2625),(.2875,.18,-.2625)]
            count=seats=0
            for n in (4,8):
                for mask in range(1<<n):
                    points=test(n,mask)
                    assert len(points)==len(set(points.values()))==mask.bit_count()
                    for i,(num,x,y,z) in points.items():
                        assert num==1
                        bottom=floor[i%4]
                        if v>=310 and n==4:bottom=(-bottom[0],bottom[1],bottom[2])
                        raised=i>=4 and (i-4) in points
                        assert math.dist((x,y,z),(bottom[0],.715 if raised else .18,bottom[2]))<.00001
                        if raised:assert math.dist(points[i-4][1:],bottom)<.00001
                        seats+=1
                    count+=1
            print('positions',count,seats,'seat 0 unchanged on refill',anchor)
            return legacy
        finally:_ctypes.FreeLibrary(dll._handle)
if __name__=='__main__':
    assert __debug__
    a=run(308);b=run(309)
    assert a==b==run(310)
    print(len(a),'unchanged custom / contract loads')
