#include <atomic>
#include <vector>
#include <thread>
#include <algorithm>
#include <numeric>
#include <cstdio>
#include <chrono>
#include <memory>

namespace Rake {
using Chart=QuayTiles::Rect;
struct Frame {
    V3 x,y,z,offset;
    Frame(bool rail){
        V3 u(1.,0.,0.),v(0.,1.,0.),w(0.,0.,1.);
        double a=QuayEuler[0]*UE_PI/180.,b=QuayEuler[1]*UE_PI/180.,c=QuayEuler[2]*UE_PI/180.;
        if(rail){
            x=(u*cos(b)+v*sin(b))*cos(a)+w*sin(a);
            y=(u*cos(b)+v*sin(b))*(sin(a)*sin(c))+(v*cos(b)-u*sin(b))*cos(c)-w*sin(c)*cos(a);
            z=x^y;
            V3 J(14,-122,2);
            offset=J-normal(J);
        }else{x=u;y=v;z=w;offset=V3(0,0,0);}
    }
    V3 normal(V3 a)const{return x*a.X+y*a.Y+z*a.Z;}
    V3 apply(V3 a)const{return offset+normal(a*.01);}
};

struct Face {
    V3 c,u,v,n;
    double w,h;
    Chart tile;
    int mat,group;
};
struct Triangle {V3 a,b,c;};
static std::vector<Triangle> tris;
static std::vector<Face> faces,lights;
static long long pixels=0;
static void insert(const Metal& mesh,int group,int first,int end,int density,const char* name){
    Frame f(group==1);
    // The two terminals never share a light field; keep the gap larger
    // than both structures and the finite trace radius combined.
    if(group>=2)f.offset=f.offset+V3(5500.,0.,0.);
    QuayTiles book(first,end,density);
    long long started=pixels;
    for(int k=0;k<Count;k++){
        const Batch& b=mesh.Sections[k];
        for(int j=0;j<b.Face.Num();j+=3){
            auto at=[&](int z){return f.apply(b.Vertex[b.Face[j+z]]);};
            tris.push_back({at(0),at(1),at(2)});
        }
        if(k==Glass)continue;
        for(int firstPt:b.Marks){
            V3 u=f.normal(b.Tangent[firstPt].T),n=f.normal(b.Normal[firstPt]),v=u^n;
            V2 half=b.SpanCm[firstPt],d=b.MidCm[firstPt];
            V3 c=f.apply(b.Vertex[firstPt])-u*(d.X*.01)-v*(d.Y*.01);
            if(k==Lamp || k==Frost){
                if(half.X>=5. && half.Y>=5. && half.X*half.Y>=90.){
                    lights.push_back({c,u,v,n,half.X*.01,half.Y*.01,{},k,group});
                }
                continue;
            }
            auto t=book.add(half.X,half.Y);
            pixels+=static_cast<long long>(t.W)*t.H;
            faces.push_back({c,u,v,n,half.X*.01,half.Y*.01,t,k,group});
        }
    }
    printf("{\"tag\":\"%s\",\"n\":%d,\"density\":%d,\"base\":%d,\"end\":%d,\"height\":%d,\"stamp\":%u,\"texels\":%lld}\n",name,book.n,density,first,end,book.Next,book.stamp,pixels-started);
}
static bool trace();
}
int main(int argc,char** argv){
    using namespace Rake;
    {
#ifdef FIRSTHAUL_SKY
        Metal M;ObserverCity city(M);city.build();
        insert(M,0,0,1550,57,"RelayEquipment");
    }{
        Metal M;ShipmentArm arm(M);arm.build();
        insert(M,1,1550,2260,297,"Mooring");
    }{
        Metal M;Crown wing(M);wing.customs();wing.station();wing.commonDecks();
        insert(M,2,2260,3528,49,"HavenDistrict");
    }{
        Metal M;Crown piers(M);piers.berthHouse();piers.headstock(false);
        insert(M,3,3528,4096,99,"HavenPiers");
#else
        Metal M;radiator(M);receivingBridge(M);relayCabin(M);TransferArc arc(M);arc.crest();
        insert(M,0,0,2500,126,"RelayEquipment");
    }{
        Metal M;ShipmentArm arm(M);arm.build();
        insert(M,1,2500,3460,297,"Mooring");
#endif
    }
    printf("triangles %zu  faces %zu  samples %lld\n",tris.size(),faces.size(),pixels);
    if(argc>1&&argv[1][0]=='c')return 0;
    return trace()?0:3;
}
namespace Rake {
#include "ao_bvh.h"
}
