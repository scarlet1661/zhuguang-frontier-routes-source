"""Compare the actual presentation code against the old filter on two recorded public lanes.
Run on an offline pair capture. No editor, server or live profile is opened."""
from pathlib import Path
import bisect, json, math, sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from orbit_verify import compile_dump

SPEC={"nose":(54,62),"tail":(46,53),"cross":(72,80)}
def relative(stamp,rows,ts,j):
    i=bisect.bisect_left(ts,stamp)
    assert 0<i<len(ts)
    a,b=rows[i-1:i+1]
    return [x+(y-x)*((stamp-a[0])/(b[0]-a[0])) for x,y in zip(a[j+1][:3],b[j+1][:3])]

HARNESS=r"""
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <cassert>
using int32=int;
struct FVector {
    double x=0.,y=0.,z=0.;
    static const FVector ZeroVector;
    FVector operator-(FVector v) const{return {x-v.x,y-v.y,z-v.z};}
    FVector operator+(FVector v) const{return {x+v.x,y+v.y,z+v.z};}
    FVector operator*(double k) const{return {x*k,y*k,z*k};}
    double SizeSquared() const{return x*x+y*y+z*z;}
};
const FVector FVector::ZeroVector={};
struct FMath {
    static double Min(double a,double b){return std::min(a,b);}
    static double Max(double a,double b){return std::max(a,b);}
    static double Clamp(double v,double a,double b){return std::clamp(v,a,b);}
    static double Square(double x){return x*x;}
    static double Exp(double x){return std::exp(x);}
};
struct FPeer {bool Fresh=true;FVector Filtered,Position,Stage410;};
"""
RUN=r"""
int main(){
    using namespace Passage426;
    Track test;
    FVector q;
    for(int i=0;i<32;i++)test.Push(i*.125,{i*4.,0.,0.});
    assert(test.Count==7&&!test.Sample(4.,q)&&!test.Sample(0.,q));
    assert(test.Sample(3.1875,q)&&std::abs(q.x-102.)<1.e-6);
    test.Push(4.,{1.e8,0.,0.});
    assert(test.Count==1);
    test.Push(4.01,{1.e8,0.,0.});assert(test.Count==1);
    test.Push(4.55,{1.e8,0.,0.});assert(test.Count==1);
    FILE* out=fopen("scan.bin","wb"),*in=fopen("@input@", "r");
    assert(in&&out);
    int code;
    Track own;
    Contact lane;
    FPeer peer;
    double time,dt;
    FVector p;
    while(fscanf(in,"%d%lf%lf%lf%lf%lf",&code,&time,&p.x,&p.y,&p.z,&dt)==6){
        if(code==0){own.Clear();lane.Clear();peer=FPeer{};}
        if(code==1)own.Push(time,p);
        if(code==2){peer.Position=p;lane.Other.Push(time,p);}
        if(code==3){
            Present410(peer,dt);peer.Fresh=false;
            const auto old=peer.Filtered-p;
            const auto next=lane.View(own,p,old,time,dt);
            const double row[]={old.x,old.y,old.z,next.x,next.y,next.z,lane.Blend};
            fwrite(row,sizeof(row),1,out);
        }
    }
    fclose(out);fclose(in);
}"""

def readback(path,root,hz=50,lag=.06):
    import struct
    src=path.read_text('utf8')
    raw=(Path(__file__).parent/'traffic_clock426.inl').read_text('utf8').strip()
    if "constexpr double Delay=.32;" in src or "constexpr double Delay=.40;" in src:
        raw=raw.replace("constexpr double Delay=.28;","constexpr double Delay=.32;")
    if "constexpr double Delay=.40;" in src:
        from sight426 import held_source
        raw=held_source(raw,(Path(__file__).parent/'sight_hold428.inl').read_text('utf8').strip())
    assert raw in src and 'Passing426.View' in src
    old=src[src.index('static void Present410('):src.index('static bool Ready(FKit&')]
    with tempfile.TemporaryDirectory(prefix='Passing426-') as temp:
        inp=Path(temp)/'contact.txt'
        with inp.open('w',encoding='ascii') as out:
            for name,(lo,hi) in SPEC.items():
                d=json.loads((root/(name+'-aligned426.json')).read_text('utf8'))
                ts=[r[0] for r in d['positions']]
                for j,lane in enumerate(d['network']):
                    print('0 0 0 0 0 0',file=out)
                    idx=bisect.bisect_left([u[0] for u in lane],lo-1.8)
                    anchor=(42e9+88*(j+1),12012e5,-90075e5)
                    for i in range((hi-lo+1)*hz):
                        at=lo-1+i/hz
                        while idx<len(lane) and lane[idx][0]+lag<=at:
                            tx,p,q,v,peer,ms=lane[idx]
                            assert peer and ms is not None and 0<=ms<=420,(name,j,tx,ms)
                            print(1,tx,*p,0,file=out)
                            print(2,tx-ms*.001,*peer,0,file=out)
                            idx+=1
                        p=relative(at,d['positions'],ts,j)
                        print(3,at,*(x+y for x,y in zip(p,anchor)),1/hz,file=out)
        binary=compile_dump(HARNESS+raw+'\n'+old+RUN.replace('@input@',inp.as_posix()),standalone=True)
    stream=struct.iter_unpack('7d',binary)
    result={}
    for name,(lo,hi) in SPEC.items():
        both=[[next(stream)for _ in range((hi-lo+1)*hz)][hz:] for j in range(2)]
        assert all(z[-1]==1 for p in both for z in p)
        def comparison(start):
            pos=[[row[start:start+3] for row in p]for p in both]
            err=[math.hypot(*(x+y for x,y in zip(a,b)))for a,b in zip(*pos)]
            cpa=[]
            for p in pos:
                values=[math.hypot(*v)for v in p]
                near=min(range(len(values)),key=values.__getitem__)
                cpa.append([round(lo+near/hz,4),round(values[near],4)])
            return dict(closest=cpa,average_metres=round(sum(err)/len(err),4),peak_metres=round(max(err),4))
        before=comparison(0);after=comparison(3)
        result[name]=dict(before=before,after=after)
    assert next(stream,None) is None
    return result

def verify(path,root):
    results={}
    for hz,latency in [(30,.06),(50,.06),(90,.06),(60,.04),(50,.075)]:
        record=readback(path,root,hz,latency)
        for test,both in record.items():
            a=both['after']
            b=both['before']
            assert b['peak_metres']>6 and a['peak_metres']<.08,(test,both)
            assert abs(a['closest'][0][0]-a['closest'][1][0])<.01
            assert abs(a['closest'][0][1]-a['closest'][1][1])<.03
        results[f'{hz}hz-{int(latency*1000)}ms']=record
    return results

if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2])),indent=1))
