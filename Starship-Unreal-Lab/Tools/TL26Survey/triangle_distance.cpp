// Minimum distance of two triangle soups, including segment/face crossings.
// Used only on the reopened TL-26 mesh descriptions.
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <vector>
using V = std::array<double,3>;
static V sub(V a,V b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
static V add(V a,V b,double t){return {a[0]+t*b[0],a[1]+t*b[1],a[2]+t*b[2]};}
static V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
static double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static double norm2(V x){return dot(x,x);}
static double unit(double t){return std::max(0.,std::min(1.,t));}
struct Tri {V p[3],lo,hi;};
static std::vector<Tri> triangles(const double* a,int n){
    std::vector<Tri> out(n);
    for(auto& t:out){
        for(V& v:t.p)for(double& value:v)value=*a++;
        for(int k=0;k<3;k++){
            t.lo[k]=std::min({t.p[0][k],t.p[1][k],t.p[2][k]});
            t.hi[k]=std::max({t.p[0][k],t.p[1][k],t.p[2][k]});
        }
    }
    return out;
}
static double edgeEdge(V a,V b,V c,V d){
    V u=sub(b,a),v=sub(d,c),r=sub(a,c);
    double A=dot(u,u),B=dot(u,v),C=dot(v,v),D=dot(u,r),E=dot(v,r);
    if(A<1e-18)return norm2(sub(a,add(c,v,C>1e-18?unit(E/C):0)));
    if(C<1e-18)return norm2(sub(add(a,u,unit(-D/A)),c));
    double den=A*C-B*B;
    double s=den>1e-14*A*C?unit((B*E-C*D)/den):0.;
    double t=(B*s+E)/C;
    if(t<0){t=0;s=unit(-D/A);} else if(t>1){t=1;s=unit((B-D)/A);}
    return norm2(sub(add(a,u,s),add(c,v,t)));
}
static bool through(V start,V end,const Tri& t){
    V e=sub(t.p[1],t.p[0]),f=sub(t.p[2],t.p[0]),dir=sub(end,start);
    V p=cross(dir,f),r=sub(start,t.p[0]);double det=dot(e,p);
    if(std::abs(det)<1e-13)return false;
    double u=dot(r,p)/det;if(u<0||u>1)return false;
    V q=cross(r,e);double v=dot(dir,q)/det,along=dot(f,q)/det;
    return v>=0&&u+v<=1&&along>=0&&along<=1;
}
static double faceDistance(V p,const Tri& t){
    V a=t.p[0],e=sub(t.p[1],a),f=sub(t.p[2],a),r=sub(p,a),n=cross(e,f);
    double area=dot(n,n);
    if(area<1e-18)return std::numeric_limits<double>::infinity();
    double u=dot(cross(r,f),n)/area,v=dot(cross(e,r),n)/area;
    if(u<0||v<0||u+v>1)return std::numeric_limits<double>::infinity();
    double h=dot(r,n);return h*h/area;
}
extern "C" __declspec(dllexport) double nearest(const double* av,int na,const double* bv,int nb,int* ia,int* ib){
    auto aa=triangles(av,na),bb=triangles(bv,nb);
    double best=std::numeric_limits<double>::infinity();*ia=*ib=-1;
    for(int i=0;i<na;i++)for(int j=0;j<nb;j++){
        const auto& a=aa[i];const auto& b=bb[j];double lower=0;
        for(int k=0;k<3;k++){double d=std::max({0.,a.lo[k]-b.hi[k],b.lo[k]-a.hi[k]});lower+=d*d;}
        if(lower>=best)continue;
        double d=best;
        for(int k=0;k<3;k++){
            int l=(k+1)%3;
            if(through(a.p[k],a.p[l],b)||through(b.p[k],b.p[l],a)){*ia=i;*ib=j;return 0.;}
            d=std::min({d,faceDistance(a.p[k],b),faceDistance(b.p[k],a)});
            for(int m=0;m<3;m++)d=std::min(d,edgeEdge(a.p[k],a.p[l],b.p[m],b.p[(m+1)%3]));
        }
        if(d<best){best=d;*ia=i;*ib=j;if(best<1e-18)return 0.;}
    }
    return std::sqrt(best);
}
