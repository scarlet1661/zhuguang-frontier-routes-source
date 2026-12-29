"""T0017 / cross-room berth changes. Compile the exact remap in the 403 player."""
import sys, struct, math, hashlib, json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from orbit_verify import compile_dump

def exercise(sel):
    raw=(sel/'WayfarerHangarSigns.cpp').read_text('utf-8-sig')
    tag='bool FollowYard(const AWayfarerWorld& Owner'
    assert raw.count(tag)==1
    a=raw.index('    const double landing=',raw.index(tag))
    snippet=raw[a:raw.index('    Where=Frame->',a)]
    src="""#include <cmath>
#include <cstdio>
struct FMath{static double Abs(double k){return fabs(k);}};
struct Pt{double X,Y,Z;};
struct Daybreak{static constexpr double Pitch=88.;};
struct A{
    static constexpr double aisle=1.93,drum=5.22,turn1=33.70,turn2=79.98,legLength=48.*.315+3.*1.68;
    static constexpr double hubX=-326.+290.*.70710678118654752440, hubY=-88.+290.*.70710678118654752440;
};
static bool adjust(Pt& At,int From,int To){
    if(From==To)return false;
"""+snippet+"""
    return true;
}
int main(){
    FILE* f;
    if(fopen_s(&f,"scan.bin","wb"))return 1;
    for(int s=0;s<3;++s)for(int t=0;t<3;++t){
        double end=100*(A::hubY+88.*s+60.);
        for(double y=3070.;y<end;y+=1.){
            Pt p={A::hubX*100.+110.,y,123.};
            adjust(p,s,t);
            Pt q=p;adjust(q,t,s);
            double row[]={p.X,p.Y,p.Z,q.Y};
            if(fwrite(row,sizeof(double),4,f)!=4)return 2;
        }
    }
    return fclose(f);
}
"""
    out=iter(struct.iter_unpack('4d',compile_dump(src,standalone=True)))
    worst=0;count=0;stairs=0;hall=0
    for s in range(3):
        for t in range(3):
            last=-1
            def boundaries(n):
                base=29000/math.sqrt(2)+8800*(n-1)
                begin=6256 if n else 7998
                return [3070,5386,begin,begin+2016,base-522,base+6000]
            orig=boundaries(s)
            dest=boundaries(t)
            for y in range(3070,math.ceil(orig[-1])):
                x,m,z,back=next(out)
                err=abs(y-back)
                assert abs(x-(29000/math.sqrt(2)-32600+110))<.001 and z==123
                assert err<.0001 and m>last and (s!=t or y==m)
                part=next(k for k in range(5)if y<orig[k+1])
                assert dest[part]-.0001<=m<=dest[part+1]+.0001
                if part==2:
                    assert abs((m-dest[2])-(y-orig[2]))<.0001
                    stairs+=1
                if part==4:
                    assert abs((m-8800*t)-(y-8800*s))<.0001
                    hall+=1
                last=m;count+=1;worst=max(worst,err)
    assert next(out,None) is None
    return dict(points=count,risers=stairs,public=hall,roundtrip_cm=worst,
                fragment=hashlib.sha256(snippet.encode()).hexdigest(),scope='native remap; local frame, not game physics')
if __name__=='__main__':
    print(json.dumps(exercise(Path(sys.argv[1]))))
