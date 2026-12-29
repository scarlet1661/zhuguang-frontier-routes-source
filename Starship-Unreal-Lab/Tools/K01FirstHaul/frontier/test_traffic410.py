"""T0080. Exercise actual 410 C++ decisions at different render cadences.
No Unreal process, stock or live account. The scalar represents one independent
axis of UE's double vector. Tests the selected client input, not a re-fit curve.
"""
from pathlib import Path
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_verify import compile_dump

HEADER=r"""
#include <cmath>
#include <cassert>
#include <cstdio>
#include <algorithm>
using int32=int;
using uint64=unsigned long long;
using FVector=double;
uint64 GFrameCounter=0;
struct FMath {
    static double Clamp(double v,double lo,double hi){return std::clamp(v,lo,hi);}
    static double Exp(double a){return std::exp(a);}
};
struct FPeer {bool Fresh=false;FVector Filtered=0,Position=0,Stage410=0;};
"""
HARNESS=r"""
int main(){
    FILE* o=fopen("scan.bin","wb");
    assert(o);
    // These cuts exercise the two different return thresholds at each level.
    for(int i=0;i<500;++i){
        double j=std::sin(i*1.76);
        assert(FBand::Skin(0,122+7*j)==0&&FBand::Skin(1,122+7*j)==1);
        assert(FBand::Skin(1,365+14*j)==1&&FBand::Skin(2,365+14*j)==2);
        assert(FBand::Detail(true,160+9*j)&&!FBand::Detail(false,160+9*j));
    }
    for(int target : {0,1}){
        int promoted=0,retired=0;
        for(int f=0;f<6;++f){
            ++GFrameCounter;
            int up=0,down=0;
            for(int i=0;i<12;++i){
                if(promoted<12&&Rise410.Allow(target+1,target,target?343.:110.)){++up;++promoted;}
                if(retired<12&&Retire301.Take()){++down;++retired;}
            }
            assert(up==(f<4?3:0)&&down==2);
            for(int i=0;i<12;++i){
                assert(Rise410.Allow(-1,target,112.));
                assert(Rise410.Allow(2,0,114.));
                assert(Rise410.Allow(target+1,target,target?259.:90.));
            }
        }
        assert(promoted==12&&retired==12);
    }
    for(int hz : {24,60,90,120}){
        for(int gap : {0,1}){
            FPeer p,local;
            const double e=std::exp(-30./hz);
            // Two absolute additions round at 42 billion metres. Bound their
            // accumulated error in each stage rather than rounding the input.
            const double ulp=std::nextafter(42.e9,43.e9)-42.e9;
            const double bound=ulp*.5*(1./(1.-e)+e*(30./hz)/((1.-e)*(1.-e)));
            p.Fresh=true;
            p.Position=42.e9;p.Stage410=-123.;p.Filtered=-900.75;
            Present410(p,1./hz);
            assert(p.Filtered==p.Position&&p.Stage410==p.Position);
            p.Fresh=false;
            const double dt=1./hz;
            double old=p.Position,oldTop=0,top=0,behind=0,next=.12;
            for(int i=1;i<=hz*6;++i){
                double t=i*dt;
                if(t+1.e-9>=next){
                    p.Position=42.e9+65.*next;
                    next+=gap&&std::abs(next-1.2)<.0001?.39:.12;
                }
                const double from=p.Filtered;
                Present410(p,dt);
                local.Position=p.Position-42.e9;
                Present410(local,dt);
                assert(std::abs((p.Filtered-42.e9)-local.Filtered)<=bound+1.e-8);
                const double before=old;
                old+=(p.Position-old)*(1.-std::exp(-18.*dt));
                assert(p.Filtered>=from-1.e-5&&p.Filtered<=p.Position+.00001);
                oldTop=std::max(oldTop,(old-before)/dt);
                top=std::max(top,(p.Filtered-from)/dt);
                behind=std::max(behind,p.Position-p.Filtered);
            }
            assert(top<oldTop);
            double oldMark=p.Filtered;
            Present410(p,0.);
            assert(std::abs(oldMark-p.Filtered)<1.e-5);
            for(int i=0;i<hz;++i){Present410(p,dt);Present410(local,dt);}
            assert(std::abs(local.Filtered-local.Position)<2.e-5);
            const double settled=std::abs(p.Filtered-p.Position);
            assert(settled<=bound+1.e-8);
            p.Fresh=true;p.Position=-9007500000.;
            Present410(p,dt);
            assert(p.Filtered==p.Position&&p.Stage410==p.Position);
            fprintf(o,"%d %d %.4f %.4f %.4f %.8f\n",hz,gap,oldTop,top,behind,settled);
        }
    }
    fclose(o);
}
"""

def exercise(path):
    source=path.read_text('utf-8-sig')
    def section(a,b):
        assert source.count(a)==source.count(b)==1,(a,b)
        return source[source.index(a):source.index(b)]
    block=section('struct FBand {','// The far pilot')+section('struct FRetire301 {','static bool Ready(FKit&')
    assert (ROOT/'frontier/traffic_pace410.inl').read_text('utf-8-sig').strip() in block
    assert 'Traffic64::Present410(P,Delta);' in source and '!Rise410.Allow(Kit.Level,Wanted301,Metres)' in source
    lines=compile_dump(HEADER+block+HARNESS,standalone=True).decode('ascii').splitlines()
    assert len(lines)==8
    return dict(active=hashlib.sha256(path.read_bytes()).hexdigest(),retire=2,rise=3,
                deadBandSamples=500,motion=[dict(zip(('hz','delayed','oldMaxMps','newMaxMps','peakLagM','settledM'),map(float,row.split())))for row in lines])

if __name__=='__main__':
    print(json.dumps(exercise(Path(sys.argv[1]).resolve())))
