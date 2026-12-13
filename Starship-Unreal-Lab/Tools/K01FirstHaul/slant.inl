// Illumination for the navigation folio. Units match the operational diagram
// (metres); cast occlusion into the full pier, not just the visible surfaces.
static Vec times(Vec a,Vec b) {return {a.x*b.x,a.y*b.y,a.z*b.z};}
static float clamp1(float v){return std::clamp(v,0.f,1.f);}
static float cityRand(unsigned j){
    j^=j>>16;j*=0x7feb352d;j^=j>>15;j*=0x846ca68b;j^=j>>16;
    return float(j&0x00ffffff)/16777216.f;
}
static Vec portrait(Vec p,Vec d,Vec light,Vec planet,Vec zenith,unsigned seed,bool& opaque){
    static const Vec colour[]={
        {.012f,.018f,.022f},{.055f,.068f,.082f},{.184f,.239f,.275f},{.739f,.658f,.506f},
        {.228f,.27f,.329f},{.95f,.295f,.032f},{.036f,.109f,.179f},{3.68f,1.96f,.558f},{1.77f,3.77f,5.13f}};
    float h=4200.f;
    const int i=first(p,d,h);
    opaque=i>=0;
    if(!opaque)return {0,0,0};
    const auto& t=leaf[i];Vec n=t.u.cross(t.v).unit();
    if(n.dot(d)>0.f)n=n*(-1.f);
    int k=slot[surface[i].id];
    Vec c=colour[k];
    if(k==Lamp||k==Frost)return c;
    Vec x=p+d*h+n*.018f;
    Vec b=n.cross(fabsf(n.x)>.7f?Vec(0,1,0):Vec(1,0,0)).unit();
    Vec u=n.cross(b);
    float sky=0.f,ground=0.f;
    const float jitter=cityRand(seed)*6.2831853f;
    for(int r=0;r<8;++r){
        const float y=r*.1213f+.076f,a=r*2.39996323f+jitter;
        Vec w=n*sqrtf(1.f-y)+(b*cosf(a)+u*sinf(a))*sqrtf(y);
        float occ=hit(x,w,131.f)?.04f:1.f;
        if(occ<.2f&&!hit(x,w,3.55f))occ=.32f;
        sky+=occ;
        ground+=occ*clamp1(.37f+1.35f*w.dot(planet));
    }
    sky*=.125f;ground*=.125f;
    const bool roof=k==3;
    const bool glass=k==Glass;
    // Ash panels and the stainless backing have distinct joint and edge pitch.
    const float width=roof?5.86f:3.18f;
    int axis=fabsf(n.x)>fabsf(n.y)?0:1;
    if(fabsf(n.z)>fabsf(n.at(axis)))axis=2;
    const float a=x.at((axis+1)%3)/width,b0=x.at((axis+2)%3)/width;
    auto seam=[](float p0){return fabsf(p0-roundf(p0));};
    float cell=cityRand(unsigned(int(floorf(a))*4271+int(floorf(b0))*779));
    float paint=(.84f+.25f*cell);
    paint*=.71f+.29f*clamp1(std::min(seam(a),seam(b0))*31.f);
    float catches=.47f*clamp1(1.f-fabsf(seam(b0)-.046f)*44.f);
    if(!glass)c=c*paint;
    const float cosine=clamp1(n.dot(light));
    float key=(cosine>0&&!hit(x,light,2550.f))?cosine:0.f;
    Vec normalReflect=d-n*(2.f*n.dot(d));
    float frost=clamp1(1.f+n.dot(d));
    float fr=frost*frost*frost;
    float incident=clamp1(normalReflect.dot(light));
    float sunStrip=clamp1(.15f+normalReflect.dot(planet));
    float mirror=clamp1(.6f+.4f*n.dot(zenith));
    float gloss=glass?.76f:k==2?.33f:roof?.11f:.173f;
    Vec bounce=Vec(.458f,.663f,1.005f)*((.15f+.26f*mirror)*sky)+
               Vec(.247f,.65f,1.15f)*(.48f*ground);
    Vec result=times(c,bounce)+c*.006f;
    result=result+times(c,Vec(1.39f,.83f,.355f))*(key*1.85f);
    if((fr>.24f||glass||sunStrip>.49f)&&!hit(x,normalReflect,62.f)){
        result=result+Vec(.161f,.339f,.718f)*((.165f*gloss+fr*.33f)*sunStrip);
        float gleam=powf(incident,glass?142.f:46.f);
        result=result+Vec(1.5f,.89f,.351f)*((1.f+fr*2.7f)*gleam*gloss*8.f);
    }
    if(k==Glass)result=result+Vec(.024f,.034f,.061f)*(sky+.12f);
    result=result+Vec(.429f,.48f,.611f)*((.11f*fr+.029f*catches)*sky);
    if(key>0.f&&cosine<.42f)result=result+Vec(1.f,.633f,.289f)*(gloss*fr*1.8f);
    return result;
}
static void plate(FILE* out,Vec O,Vec look,Vec right,Vec sun,float slope,int w,int samples,int bottom){
    const Vec up=look.cross(right).unit();
    const Vec planet=(look*.34f-up*.869f+right*.38f).unit();
    int h=w*9/16;
    std::vector<unsigned char> rgba(4*w*h);
    auto tone=[](float a){
        a=fmaxf(0.f,a);float t=(a*(1.534f*a+.188f))/(a*(1.438f*a+.844f)+.168f);
        return static_cast<unsigned char>(255.f*clamp1(powf(t,1.f/2.18f))+.5f);
    };
    std::atomic<int> index{0};
    auto job=[&](){
        for(;;){
            int y=index++;if(y>=h)return;
            for(int x=0;x<w;x++){
                Vec l(0,0,0);int visible=0;
                for(int j=0;j<samples;j++)for(int i=0;i<samples;i++){
                    float px=(x+(i+.5f)/samples-.5f*w)*(2.f*slope/w);
                    float py=(y+(j+.5f)/samples-.5f*h)*(2.f*slope/w);
                    bool solid=false;
                    Vec value=portrait(O,(look+right*px-up*py).unit(),sun,planet,up,((y*w+x)*samples+j)*samples+i,solid);
                    if(solid){++visible;l=l+value;}
                }
                if(!visible)continue;
                int dst=4*(y*w+x);
                l=l*(1.f/visible);
                rgba[dst]=tone(l.x);rgba[dst+1]=tone(l.y);rgba[dst+2]=tone(l.z);
                rgba[dst+3]=static_cast<unsigned char>(255.f*visible/(samples*samples)+.5f);
            }
        }
    };
    std::vector<std::thread> workers;
    for(int k=0;k<8;k++)workers.emplace_back(job);
    for(auto& w:workers)w.join();
    fwrite(rgba.data(),1,rgba.size(),out);
}
