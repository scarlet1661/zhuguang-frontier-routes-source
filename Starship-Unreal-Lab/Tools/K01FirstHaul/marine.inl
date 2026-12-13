// Native offline field for agri_world. One revolution is 37,699 km.
// The atlas defines phase and synoptic coverage. Spherical domain warps
// and ridged cumuliform fronts supply the scales unresolved by that atlas.
#include <cmath>
#include <vector>
#include <cstdint>
#include <thread>
#include <algorithm>
#include <cstdio>
using namespace std;
using byte8=uint8_t;
struct v {float x,y,z;
    v operator+(v b)const{return {x+b.x,y+b.y,z+b.z};}
    v operator*(float t)const{return {x*t,y*t,z*t};}
};
constexpr int nx=8192,ny=4096,ax=2048,ay=1024;
constexpr float pi=3.141592653589793238f;
vector<byte8> cover(ax*ay),out(nx*ny*3);
constexpr unsigned mix(unsigned a){
    a ^= a>>16;a*=0x7feb352dU;a^=a>>15;a*=0x846ca68bU;a^=a>>16;return a;
}
float value(unsigned x,unsigned y,unsigned z){
    return int(mix(x*67753u+y*35745613u+z*999631u))*(1.f/2147483648.f);
}
inline float L(float a,float b,float k){return a+(b-a)*k;}
inline float curve(float f){return f*f*(3-2*f);}
inline float sat(float v){return min(1.f,max(0.f,v));}
inline float ease(float x,float lo,float hi){return curve(sat((x-lo)/(hi-lo)));}
float n(v p) {
    int x=int(floorf(p.x)),y=int(floorf(p.y)),z=int(floorf(p.z));
    float u=curve(p.x-x),w=curve(p.y-y),s=curve(p.z-z);
    auto plane=[&](int k){return L(L(value(x,y,k),value(x+1,y,k),u),L(value(x,y+1,k),value(x+1,y+1,k),u),w);};
    return L(plane(z),plane(z+1),s);
}
float recurrent(v p,int layers,float fall=.55f){
    float h=0,g=1;
    for(int i=0;i<layers;i++){
        h+=g*n(p);
        p=v{-.8f*p.y-.6f*p.z, .8f*p.x+.36f*p.y-.48f*p.z,.6f*p.x-.48f*p.y+.64f*p.z}*2.081f+v{87.31f,2.73f,21.9f};
        g*=fall;
    }return h;
}
float source(float s,float t){
    float x=s*ax-.5f,y=min(ay-1.001f,max(0.f,t*ay-.5f));int i=int(floorf(x)),j=int(y);
    auto P=[&](int r){return L(cover[r*ax+(i&(ax-1))],cover[r*ax+((i+1)&(ax-1))],x-i);};
    return L(P(j),P(j+1),y-j)/255.f;
}
void row(int id){
    for(int y=id;y<ny;y+=6){
        float t=(y+.5f)/ny,lat=pi*t,slat=sinf(lat),clat=cosf(lat);
        for(int x=0;x<nx;x++){
            float s=(x+.5f)/nx,phi=2*pi*(s-.5f),sp=sinf(phi),cp=cosf(phi);
            v p{slat*cp,clat,-sp*slat},e{-sp,0,-cp},f{clat*cp,-slat,-clat*sp};
            // Coriolis-driven shear varies with latitude. All fields wrap on the globe.
            v q=p+e*(.018f*sinf(clat*16.f)*slat);
            float a=recurrent(q*44.f+v{4,5,1},4,.53f);
            float b=recurrent(q*59.f+v{0,9,8},4,.48f);
            float u=n(q*18.f+v{19,23,11})*.014f+a*.006f;
            float d=n(q*22.f+v{2,17,4})*.008f+b*.004f;
            float m=source(s+u*.16f,t+d*.32f);
            v r=q+(e*u+f*d)*slat;
            float front=recurrent(r*20.f+v{5.87f,23.34f,16.23f},4);
            float wave=recurrent(r*121.f,4,.65f);
            float detail=recurrent(p*612.f+v{3,9,1},2,.68f);
            float turbid=.35f*wave+.16f*detail+.23f*b;
            float cells=1.f-abs(n(r*265.f+v{103,73,11})+.245f*detail);
            float pump=ease(front+.48f*a+.29f*b,.22f,1.02f);
            float pressure=m*.975f+.34f*pump+.048f*a+.091f*front+.032f;
            float cover1=ease(pressure+.26f*turbid+.089f*cells,.104f,.699f);
            float breaks=ease(turbid+.34f*cells,-.44f,.67f);
            float low=sat(cover1*(.295f+.6f*breaks)+.055f*ease(wave+.75f*detail,.63f,1.29f));
            low*=ease(slat,.01f,.1f);
            // Thin cirrus, advected along fronts; broad holes between groups.
            float fibre=recurrent(v{r.x*67,r.y*356,r.z*72}+v{6.01f,3.3f,.6f},3,.62f);
            float high=sat((.35f+fibre*.65f)*(m*.75f+max(.0f,front-.05f)*.39f+.06f))*.78f;
            float rock=recurrent(p*51.f+v{9.1f,5.3f,13.7f},6,.716f);
            int k=(y*nx+x)*3;
            out[k]=byte8(.5f+255.f*low);out[k+1]=byte8(.5f+255.f*high);
            out[k+2]=byte8(.5f+255.f*sat(.5f+.234f*rock+.042f*detail));
        }
    }
}
int main(){
    FILE* i=fopen("world01.bin","rb");if(!i||fread(cover.data(),1,cover.size(),i)!=cover.size())return 1;fclose(i);
    thread group[6];for(int k=0;k<6;k++)group[k]=thread(row,k);for(auto &g:group)g.join();
    FILE* o=fopen("cloudfield.bin","wb");if(!o||fwrite(out.data(),1,out.size(),o)!=out.size())return 2;
    return fclose(o);
}
