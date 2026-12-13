// Editorial geometry proof: front and reverse views in linear light.
// In-memory output only. Uses the same station-space acceleration structure as the bake.
static std::vector<int> slot;
static int first(Vec p,Vec d,float& limit) {
    int queue[112],n=1,index=-1;queue[0]=0;
    Vec inv=d.inv();
    while(n){
        auto& b=branch[queue[--n]];
        if(!b.bounds.enters(p,inv,limit))continue;
        if(b.l){
            if(n>109)std::abort();
            bool plus=d.at(b.axis)>0;
            queue[n++]=plus?b.r:b.l;
            queue[n++]=plus?b.l:b.r;
            continue;
        }
        for(int i=b.from;i<b.to;++i){
            const auto& t=leaf[i];auto a=d.cross(t.v);
            float det=t.u.dot(a);
            if(fabsf(det)<1.e-9f)continue;
            auto z=p-t.a;
            float c=1.f/det,u=z.dot(a)*c;
            if(u<0.f||u>1.f)continue;
            auto q=z.cross(t.u);float v=d.dot(q)*c;
            if(v<0.f||v+u>1.f)continue;
            float s=t.v.dot(q)*c;
            if(s>.12f&&s<limit){limit=s;index=i;}
        }
    }
    return index;
}
static void stock(Metal& M){
    for(int k=0;k<Count;k++){
        const auto& s=M.Sections[k];
        auto pt=[&](int n){return s.Vertex[s.Face[n]]*.01;};
        for(int j=0;j<s.Face.Num();j+=3){
            tris.push_back({pt(j),pt(j+1),pt(j+2)});
            slot.push_back(k);
        }
    }
}
static Vec bright(Vec p,Vec d,Vec light){
    static Vec colour[9]={
        Vec(.013f,.020f,.029f),Vec(.064f,.079f,.101f),Vec(.239f,.288f,.333f),Vec(.729f,.674f,.554f),
        Vec(.307f,.362f,.408f),Vec(.95f,.31f,.042f),Vec(.057f,.15f,.23f),Vec(2.f,1.2f,.412f),Vec(.577f,1.08f,1.42f)};
    float h=4000.f;int i=first(p,d,h);
    if(i<0)return Vec(.002f,.004f,.009f);
    auto& t=leaf[i];Vec n=t.u.cross(t.v).unit();
    n=n.dot(d)>0.f?n*(-1.f):n;
    int k=slot[surface[i].id];
    auto c=colour[k];if(k==Lamp||k==Frost)return c;
    Vec x=p+d*h+n*.007f;
    float direct=std::max(0.f,n.dot(light));
    if(direct>0.f&&hit(x,light,2100.f))direct=0;
    Vec b=n.cross(fabsf(n.x)>.7f?Vec(0,1,0):Vec(1,0,0)).unit();
    Vec u=n.cross(b);
    float f=0;
    for(int s=0;s<4;s++){
        Vec w=n*.72f+(s&1?b:u)*(s<2?.692f:-.692f);
        f+=hit(x,w,s==1?3.8f:12.f)?.24f:1.f;
    }
    f*=.25f;
    float sky=.236f+.097f*n.z;
    float fres=std::pow(1.f+n.dot(d),3.f)*.064f;
    Vec ambient=Vec(c.x*.96f,c.y,c.z*1.14f)*(sky*f);
    return ambient+c*direct+Vec(.84f,.87f,1.f)*(f*fres);
}
static void shoot(FILE* out,Vec O,Vec look,Vec right,Vec sun,float slope,int w,int samples){
    Vec up=look.cross(right).unit();
    int h=w*9/16;
    std::vector<unsigned char> rgb(3*w*h);
    auto byte=[](float a){return static_cast<unsigned char>(std::clamp(255.f*sqrtf(std::max(0.f,a))+.5f,0.f,255.f));};
    std::atomic<int> v{0};
    auto job=[&](){
        for(;;){
            int y=v++;if(y>=h)return;
            for(int x=0;x<w;x++){
                Vec l(0,0,0);
                for(int j=0;j<samples;j++)for(int i=0;i<samples;i++){
                    float px=(x+(i+.5f)/samples-.5f*w)*(2.f*slope/w);
                    float py=(y+(j+.5f)/samples-.5f*h)*(2.f*slope/w);
                    l=l+bright(O,(look+right*px-up*py).unit(),sun);
                }
                l=l*(1.f/(samples*samples));int dst=3*(y*w+x);
                rgb[dst]=byte(l.x);rgb[dst+1]=byte(l.y);rgb[dst+2]=byte(l.z);
            }
        }
    };
    std::vector<std::thread> workers;
    for(int k=0;k<8;k++)workers.emplace_back(job);
    for(auto& w:workers)w.join();
    fwrite(rgb.data(),1,rgb.size(),out);
}
