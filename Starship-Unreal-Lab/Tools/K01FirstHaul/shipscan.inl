#include <vector>
#include <algorithm>
#include <cstdio>
#include <cmath>
struct SheetTri { float coord[3][3],slot,part; };
struct Photo{float depth=-5000; unsigned char slot=0,part=0,ao=255,face=0;};
struct Grad{float dx=0,dy=0;};
FILE* Film;
std::vector<SheetTri> Blueprints;
static void render(int U,int V,int W,int sense,int X0,int Y0,int X1,int Y1,double factor,int occlude) {
    const int w=int(X1*factor+.5),h=int(Y1*factor+.5);
    std::vector<Photo> pics(w*h);
    std::vector<Grad> angles(w*h);
    for (const auto& o:Blueprints) {
        double x[3],y[3],z[3];
        for(int i=0;i<3;i++) {
            x[i]=(o.coord[i][U]-X0)*factor-.5;
            y[i]=(Y0-o.coord[i][V])*factor-.5;
            z[i]=sense*o.coord[i][W];
        }
        int xa=std::max(0,int(ceil(std::min({x[0],x[1],x[2]}))));
        int xb=std::min(w-1,int(floor(std::max({x[0],x[1],x[2]}))));
        int ya=std::max(0,int(ceil(std::min({y[0],y[1],y[2]}))));
        int yb=std::min(h-1,int(floor(std::max({y[0],y[1],y[2]}))));
        if(xa>xb || ya>yb) continue;
        double dx=x[1]-x[0],dy=y[1]-y[0],ex=x[2]-x[0],ey=y[2]-y[0];
        double det=dx*ey-dy*ex;
        if(std::abs(det)<1.e-12)continue;
        double dz=z[1]-z[0],ez=z[2]-z[0];
        double gx=(dz*ey-ez*dy)/det*factor,gy=(ez*dx-dz*ex)/det*factor;
        double facing=1/sqrt(1+gx*gx+gy*gy);
        for(int v=ya;v<=yb;++v)for(int u=xa;u<=xb;++u){
            double s=((u-x[0])*ey-(v-y[0])*ex)/det;
            double t=((v-y[0])*dx-(u-x[0])*dy)/det;
            if(s<-.0000001||t<-.0000001||s+t>1.0000001)continue;
            auto& r=pics[u+v*w];
            double inv=z[0]+s*dz+t*ez;
            if(inv<r.depth)continue;
            r.depth=float(inv);r.slot=(unsigned char)o.slot;r.part=(unsigned char)o.part;r.face=(unsigned char)(255*facing+.5);
            angles[u+v*w]={float(gx),float(gy)};
        }
    }
    if(occlude){
        struct Offset {int u,v;float x,y;};
        Offset tap[12][7];
        for(int i=0;i<12;++i)for(int j=0;j<7;++j){
            const double theta=(i+.27*j)*6.283185307/12;
            double r=std::max(1.,1.1*factor)*pow(1.97,j);
            int du=int(round(r*cos(theta))),dv=int(round(r*sin(theta)));
            tap[i][j]={du,dv,float(du/factor),float(dv/factor)};
        }
        const float radius2=68*68;
        for(int v=0;v<h;v++)for(int u=0;u<w;u++){
            auto& pix=pics[u+v*w];
            if(!pix.slot)continue;
            const auto angle=angles[u+v*w];
            float f=pix.face/255.f;
            float occlusion=0;
            for(auto& taps:tap){
                float horizon=0;
                for(auto& t:taps){
                    int x=u+t.u,y=v+t.v;
                    if(x<0||x>=w||y<0||y>=h)continue;
                    const float dz=pics[x+y*w].depth-pix.depth;
                    float up=(dz-angle.dx*t.x-angle.dy*t.y)*f-.23f;
                    if(up<=0)continue;
                    float dist=t.x*t.x+t.y*t.y+dz*dz;
                    horizon=std::max(horizon,up*radius2/((radius2+dist)*sqrtf(dist+.1f)));
                }
                occlusion+=horizon*horizon;
            }
            pix.ao=(unsigned char)std::clamp(255.f*(1-occlusion/12.f),0.f,255.f);
        }
    }
    fwrite(pics.data(),sizeof(Photo),pics.size(),Film);
}
int main(){
    FILE* in=fopen("@PATH@","rb");
    Blueprints.resize(@NF@);
    if(!in || fread(Blueprints.data(),sizeof(SheetTri),@NF@,in)!=@NF@)return 4;
    fclose(in);
    Film=fopen("scan.bin","wb");
@CALLS@
    fclose(Film);
    return 0;
}
