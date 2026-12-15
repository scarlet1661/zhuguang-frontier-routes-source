"""Measure blade penetration using the actual crop meshes in ship metres.
Excludes connected petioles, does not infer clearance from a screenshot.
"""
from bench_check import chamber_source,compile_dump,OUT,js,write,tag,cpp
import json,sys
PROBE=r"""
#include <vector>
#include <algorithm>
namespace CFold {
struct Face {V3 p[3],lo,hi;int head,leaf,x,y,z;};
static std::vector<Face> faces;
static int which=-1;
static FILE* report;
static inline double dot(V3 x,V3 y){return x.X*y.X+x.Y*y.Y+x.Z*y.Z;}
static bool edge(V3 x,V3 y,const Face& f){
    const V3 u=f.p[1]-f.p[0],v=f.p[2]-f.p[0],n=u^v;
    double a=dot(x-f.p[0],n),b=dot(y-f.p[0],n);
    if(a*b>=0.)return false;
    V3 q=x-f.p[0]+(y-x)*(a/(a-b));
    double alpha=dot(q^v,n),beta=dot(u^q,n);
    return alpha>0.&&beta>0.&&alpha+beta<dot(n,n);
}
static bool shared(int a, const Face& b){return a==b.x||a==b.y||a==b.z;}
struct Record {int which,leaf,section,start,end;};
static std::vector<Record> spans;
template<class S>void append(const S& part,const Record& span){
    int index=span.start;
    for(int i=index;i<span.end;i+=3){
        Face f;
        auto loc=[&](int j){const auto a=part.Vertex[part.Face[i+j]];return V3(float(a.X*.01),float(a.Y*.01),float(a.Z*.01));};
        for(int j=0;j<3;j++)f.p[j]=loc(j);
        auto a=f.p[0],b=f.p[1],c=f.p[2];
        f.lo=V3(std::min({a.X,b.X,c.X}),std::min({a.Y,b.Y,c.Y}),std::min({a.Z,b.Z,c.Z}));
        f.hi=V3(std::max({a.X,b.X,c.X}),std::max({a.Y,b.Y,c.Y}),std::max({a.Z,b.Z,c.Z}));
        f.head=span.which; f.leaf=span.leaf;f.x=part.Face[i]-part.Face[index];f.y=part.Face[i+1]-part.Face[index];f.z=part.Face[i+2]-part.Face[index];
        faces.push_back(f);
    }
}
// Keep branch ordering through the broad phase. Each group of at most
// 12 consecutive faces touches just one short strip of a single blade.
struct Bone {V3 lo,hi;size_t first,limit;};
static std::vector<Bone> bands;
static void lower(V3& p,const V3& q){p=V3(std::min(p.X,q.X),std::min(p.Y,q.Y),std::min(p.Z,q.Z));}
static void upper(V3& p,const V3& q){p=V3(std::max(p.X,q.X),std::max(p.Y,q.Y),std::max(p.Z,q.Z));}
template<class M>void measure(M& m,const char* name){
    size_t total=0;
    for(auto block:spans)total+=(block.end-block.start)/3;
    faces.reserve(total);bands.clear();
    for(auto block:spans){
        size_t base=faces.size();
        append(m.Sections[block.section],block);
        for(size_t i=base;i<faces.size();i+=12){
            Bone b{faces[i].lo,faces[i].hi,i,std::min(faces.size(),i+12)};
            for(size_t j=i+1;j<b.limit;j++){lower(b.lo,faces[j].lo);upper(b.hi,faces[j].hi);}
            bands.push_back(b);
        }
    }
    spans.clear();
    long long cuts[3]={};int first[4]={-1,-1,-1,-1};
    std::vector<int> perforated(which+1);
    std::sort(bands.begin(),bands.end(),[](const Bone& a,const Bone& b){return a.lo.X<b.lo.X;});
    for(size_t ii=0;ii<bands.size();++ii){
        auto& c=bands[ii];
        for(size_t jj=ii;jj<bands.size();++jj){
            auto& d=bands[jj];
            if(d.lo.X>c.hi.X)break;
            if(d.lo.Y>c.hi.Y||c.lo.Y>d.hi.Y||d.lo.Z>c.hi.Z||c.lo.Z>d.hi.Z)continue;
            for(size_t i=c.first;i<c.limit;i++)
            for(size_t j=ii==jj?i+1:d.first;j<d.limit;j++){
            auto& a=faces[i];
            auto& b=faces[j];
            if(a.lo.X>b.hi.X||b.lo.X>a.hi.X||b.lo.Y>a.hi.Y||a.lo.Y>b.hi.Y||b.lo.Z>a.hi.Z||a.lo.Z>b.hi.Z)continue;
            int category=a.head!=b.head?2:a.leaf!=b.leaf?1:0;
            if(!category&&(shared(a.x,b)||shared(a.y,b)||shared(a.z,b)))continue;
            for(int k=0;k<3;++k){
                if(edge(a.p[k],a.p[(k+1)%3],b)||edge(b.p[k],b.p[(k+1)%3],a)){
                    if(first[0]<0){first[0]=a.head;first[1]=a.leaf;first[2]=b.head;first[3]=b.leaf;}
                    if(cuts[category]<3)fprintf(report,"@%d %d %d %d %d %d %d\n",category,a.head,a.leaf,a.x,b.head,b.leaf,b.x);++cuts[category];perforated[a.head]=perforated[b.head]=1;break;
                }
            }
            }
        }
    }
    fprintf(report,"{\"batch\":\"%s\",\"heads\":%d,\"triangles\":%zu,\"self\":%lld,\"otherLeaf\":%lld,\"adjacent\":%lld,\"affected\":%lld,\"first\":[%d,%d,%d,%d]}\n",
        name,which+1,faces.size(),cuts[0],cuts[1],cuts[2],(long long)std::count(perforated.begin(),perforated.end(),1),first[0],first[1],first[2],first[3]);
    faces.clear();which=-1;
}
}
"""
def survey(new):
    src=chamber_source(new)
    m=src.index('    void headLeaf(')
    n=src.index('    Harvest* Picking=',m)
    item=src[m:n]
    assert item.count('const int start=sec.Vertex.Num();')==1
    item=item.replace('const int start=sec.Vertex.Num();','const int start=sec.Vertex.Num(),beginFace=sec.Face.Num();')
    item=item.replace('const int count=packed?', '++CFold::which;const int count=packed?')
    i=item.rindex('        }\n    }')
    item=item[:i]+'            CFold::spans.push_back({CFold::which,i,int(&sec-&W.Sections[0]),beginFace,sec.Face.Num()});\n'+item[i:]
    src=PROBE+src[:m]+item+src[n:]+"""
int main(){
    if(fopen_s(&CFold::report,"scan.bin","wb")!=0)return 1;
    {Metal m,pack;Harvest a(m),b(pack);a.Picking=&b;a.install();CFold::measure(pack,"packing");}
    {Metal m;Harvest a(m);a.living();CFold::measure(m,"beds");}
    return fclose(CFold::report);
}"""
    raw=compile_dump(src,True,seconds=186).splitlines()
    data=[json.loads(x)for x in raw if not x.startswith(b'@')]
    print(' '.join(x.decode().strip()for x in raw if x.startswith(b'@')))
    print('cups' if new else 'old',data,flush=True)
    assert len(data)==2 and data[0]['heads']==24 and (data[1]['heads']>5000 if new else data[1]['heads']==255)
    assert data[0]['triangles']>=70000 and data[1]['triangles']>=800000
    if not new:assert all(x['otherLeaf']>0 for x in data),'control did not detect the old overlaps'
    return dict(probe=tag(src,cpp()),counts=data)
if __name__=='__main__':
    d={'cups':survey(True)}
    if '--pair' in sys.argv:d['old']=survey(False)
    write(OUT/'lookout'/'leaf-field.json',js(d))
    assert not sum(x['affected']for x in d['cups']['counts'])
