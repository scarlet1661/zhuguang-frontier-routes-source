// Offline near-field integrator. Compact, two-sided triangle queries. Input
// coordinates are metres in the berth, so light cannot move with the ship.
struct Vec{
    float x,y,z;
    Vec()=default;
    Vec(V3 p):x(float(p.X)),y(float(p.Y)),z(float(p.Z)){}
    Vec(float a,float b,float c):x(a),y(b),z(c){}
    float at(int a)const{return a==0?x:a==1?y:z;}
    Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(float a)const{return {x*a,y*a,z*a};}
    float dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
    Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    Vec unit()const{return *this*(1.f/sqrtf(std::max(1.e-13f,dot(*this))));}
    Vec inv()const{return {1.f/(x==0.f?1.e-12f:x),1.f/(y==0.f?1.e-12f:y),1.f/(z==0.f?1.e-12f:z)};}
    Vec low(Vec b)const{return {std::min(x,b.x),std::min(y,b.y),std::min(z,b.z)};}
    Vec high(Vec b)const{return {std::max(x,b.x),std::max(y,b.y),std::max(z,b.z)};}
};
struct Box{
    Vec a{1.e9f,1.e9f,1.e9f},b{-1.e9f,-1.e9f,-1.e9f};
    void grow(Vec x){a=a.low(x);b=b.high(x);}
    void take(const Box& p){a=a.low(p.a);b=b.high(p.b);}
    float area()const{
        Vec d=b-a;return d.x*d.y+d.y*d.z+d.x*d.z;
    }
    bool enters(Vec o,Vec r,float far)const{
        const float X=(a.x-o.x)*r.x,x=(b.x-o.x)*r.x;
        const float Y=(a.y-o.y)*r.y,y=(b.y-o.y)*r.y;
        const float Z=(a.z-o.z)*r.z,z=(b.z-o.z)*r.z;
        const float l=std::max(std::max(std::min(x,X),std::min(y,Y)),std::max(std::min(z,Z),.0f));
        const float h=std::min(std::min(std::max(x,X),std::max(y,Y)),std::min(std::max(z,Z),far));
        return h>=l;
    }
};
struct Facet { Vec a,u,v; };
struct Object {Box bounds;Vec c;int id;};
struct Split {int l,r,from,to,axis;Box bounds;};
std::vector<Object> surface;
std::vector<Split> branch;
std::vector<Facet> leaf;
static int build(int start,int stop){
    int index=int(branch.size());
    branch.emplace_back();
    Box b,c;
    for(int i=start;i<stop;i++){b.take(surface[i].bounds);c.grow(surface[i].c);}
    branch[index]={0,0,start,stop,0,b};
    if(stop-start<=5)return index;
    int axis=-1;float best=1.e34f,x=0;
    for(int d=0;d<3;d++){
        float lo=c.a.at(d),range=c.b.at(d)-lo;
        if(range<.001f)continue;
        const int n=12;
        struct Slice{Box volume;int count=0;};
        Slice bands[n],rhs[n],lhs;
        for(int i=start;i<stop;i++){
            int cell=int((surface[i].c.at(d)-lo)*n/range);
            auto& s=bands[std::clamp(cell,0,n-1)];s.volume.take(surface[i].bounds);s.count++;
        }
        Slice other;
        for(int i=n-1;i>=0;i--){
            other.volume.take(bands[i].volume);other.count+=bands[i].count;
            rhs[i]=other;
        }
        for(int i=0;i<n-1;i++){
            lhs.volume.take(bands[i].volume);lhs.count+=bands[i].count;
            if(!lhs.count||!rhs[i+1].count)continue;
            float score=lhs.count*lhs.volume.area()+rhs[i+1].count*rhs[i+1].volume.area();
            if(score<best){best=score;axis=d;x=lo+(i+1)*range/n;}
        }
    }
    if(axis<0)return index;
    int mid=int(std::partition(surface.begin()+start,surface.begin()+stop,[&](const auto& a){return a.c.at(axis)<x;})-surface.begin());
    if(mid==start||mid==stop)return index;
    int near=build(start,mid),far=build(mid,stop);
    branch[index]={near,far,0,0,axis,b};return index;
}
static bool hit(Vec o,Vec d,float limit) {
    const Vec r=d.inv();int stack[112];int active=1;stack[0]=0;
    while(active){
        auto& b=branch[stack[--active]];
        if(!b.bounds.enters(o,r,limit))continue;
        if(b.l){
            bool up=d.at(b.axis)>0;
            stack[active++]=up?b.r:b.l;
            stack[active++]=up?b.l:b.r;
            if(active>=111)std::abort();
        }else{
            for(int i=b.from;i<b.to;i++){
                auto& tri=leaf[i];
                auto a=d.cross(tri.v);
                float det=tri.u.dot(a);
                if(std::abs(det)<1.e-9f)continue;
                auto b0=o-tri.a;
                float inv=1.f/det,u=b0.dot(a)*inv;
                if(u<0.f||u>1.f)continue;
                auto q=b0.cross(tri.u);
                float v=d.dot(q)*inv;
                if(v<0.f||v+u>1.f)continue;
                float t=tri.v.dot(q)*inv;
                if(t>.00015f&&t<limit)return true;
            }
        }
    }
    return false;
}
static void prepare(){
    surface.reserve(tris.size());branch.reserve(tris.size());leaf.reserve(tris.size());
    for(const Triangle& t:tris){
        Box b;b.grow(t.a);b.grow(t.b);b.grow(t.c);
        surface.push_back({b,(b.a+b.b)*.5f,int(surface.size())});
    }
    build(0,int(surface.size()));
    for(auto& e:surface){auto& t=tris[e.id];leaf.push_back({t.a,t.b-t.a,t.c-t.a});}
}
struct Emitter {Vec c,n;float area,fall;bool warm;};
static std::vector<Emitter> lum;
static unsigned char rgba[4096*4096*3];
static unsigned char byte(float x){return static_cast<unsigned char>(std::clamp(255.f*x+.5f,0.f,255.f));}
static constexpr int samples=16;
static Vec localDirection[samples];
static float reach[samples];
static void shade(const Face& f,std::vector<const Emitter*>& nearby){
    Vec n=f.n,u=f.u,v=f.v,p=f.c;
    auto& t=f.tile;
    nearby.clear();
    const float r=float(sqrt(f.w*f.w+f.h*f.h));
    if(f.group!=0 || f.mat!=Seal){
        for(auto& e:lum){
            Vec dist=e.c-p;
            if(dist.dot(n)<.002f || dist.dot(dist)>(r+e.fall)*(r+e.fall))continue;
            if(dist.dot(e.n)>r)continue;
            nearby.push_back(&e);
        }
    }
    Vec dir[samples];for(int i=0;i<samples;i++){
        Vec d=localDirection[i];dir[i]=u*d.x+v*d.y+n*d.z;
    }
    const float dx=t.W==1?0.f:float(f.w*2./(t.W-1)),dy=t.H==1?0.f:float(f.h*2./(t.H-1));
    Vec q=p-u*(dx*(t.W-1)*.5f)-v*(dy*(t.H-1)*.5f);
    const float rad=std::min(.058f,.008f+std::min(dx,dy)*.12f);
    for(int j=0;j<t.H;j++)for(int i=0;i<t.W;i++){
        Vec x=q+u*(i*dx)+v*(j*dy);
        if(t.W>1){if(i==0)x=x+u*std::min(dx*.12f,.121f);if(i==t.W-1)x=x-u*std::min(dx*.12f,.121f);}
        if(t.H>1){if(j==0)x=x+v*std::min(dy*.12f,.121f);if(j==t.H-1)x=x-v*std::min(dy*.12f,.121f);}
        x=x+n*rad;
        int open=0;
        for(int k=0;k<samples;k++)open+=!hit(x,dir[k],reach[k]);
        float warm=0,cool=0;
        for(const Emitter* le:nearby){
            Vec ray=le->c-x;float d2=ray.dot(ray);
            if(d2>le->fall*le->fall||d2<=.0002f)continue;
            float d=sqrtf(d2);ray=ray*(1.f/d);
            float L=std::max(.0f,ray.dot(n))*std::max(.0f,-ray.dot(le->n));
            float w=L*le->area/(le->area+2.91f*d2);
            if(w>.00015f&&!hit(x,ray,d-.053f)){if(le->warm)warm+=w;else cool+=w;}
        }
        int offset=3*((t.Y+j)*4096+t.X+i);
        rgba[offset]=byte(float(open)/samples);
        rgba[offset+1]=byte(sqrtf(warm*2.f));
        rgba[offset+2]=byte(sqrtf(cool*2.f));
    }
    // Mild reconstruction of the low-frequency irradiance over each single
    // physical patch. Never sample a neighbour on a different machined piece.
    if(t.W*t.H>5){
        unsigned char filtered[96*96];
        for(int j=0;j<t.H;j++)for(int i=0;i<t.W;i++){
            int w=0,c=0;
            for(int y=std::max(j-1,0);y<=std::min(j+1,t.H-1);y++)
            for(int x=std::max(i-1,0);x<=std::min(i+1,t.W-1);x++){
                int a=1+(y==j)+(x==i)+int(y==j&&x==i)*6;
                c+=a*rgba[3*((t.Y+y)*4096+t.X+x)];w+=a;
            }
            filtered[j*t.W+i]=static_cast<unsigned char>((c+w/2)/w);
        }
        for(int j=0;j<t.H;j++)for(int i=0;i<t.W;i++)rgba[3*((t.Y+j)*4096+t.X+i)]=filtered[j*t.W+i];
    }
}
static bool trace(){
    prepare();
    for(auto& l:lights){
        float area=float(4.*l.w*l.h);
        if(area>=.05f)lum.push_back({Vec(l.c)+Vec(l.n)*.019f,l.n,std::min(area,24.f),std::min(21.f,2.f+sqrtf(area)*6.f),l.mat==Lamp});
    }
    for(int k=0;k<samples;k++){
        float a=(k+.5f)/samples,b=k*2.39996323f;
        localDirection[k]={cosf(b)*sqrtf(a),sinf(b)*sqrtf(a),sqrtf(1.f-a)};
        const float r[]={1.3f,17.f,.52f,4.2f,26.f,2.3f,7.4f,.91f};
        reach[k]=r[k%8];
    }
    int workers=std::min(16u,std::max(1u,std::thread::hardware_concurrency()*3/4));
    printf("rays  %lld  lamps %zu  BVH %zu  threads %d\n",pixels*samples,lum.size(),branch.size(),workers);
    for(auto& f:faces)if(!f.tile.W||!f.tile.H)return false;
    std::atomic<int> cursor(0);
    std::vector<std::thread> pool;
    for(int k=0;k<workers;k++)pool.emplace_back([&](){
        std::vector<const Emitter*> lamps;
        while(true){
            int b=cursor.fetch_add(2);
            if(b>=int(faces.size()))break;
            shade(faces[b],lamps);
            if(b+1<faces.size())shade(faces[b+1],lamps);
        }
    });
    for(auto& t:pool)t.join();
    FILE* out=nullptr;
    if(fopen_s(&out,"flux.rgb","wb"))return false;
    if(fwrite(rgba,1,sizeof(rgba),out)!=sizeof(rgba))return false;
    return !fclose(out);
}
