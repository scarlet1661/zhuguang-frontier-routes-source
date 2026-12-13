// Both the shipping mesh builder and the offline light integrator traverse
// the very same emitted sheets. Axes are measured on a rolled face, not a
// projection of the observer. A byte triplet identifies the first texel in
// a 4096-wide chart; byte four selects its two (up to 96 px) extents.
// Charts have no overlapping mip island or geometric seam across the fan.
struct QuayTiles {
    struct Rect {
        unsigned char R=255,G=255,B=255,A=255;
        int X=0,Y=0,W=0,H=0;
    };
    static int edge(int i){
        const int sizes[15]={1,2,3,4,5,6,8,11,15,21,28,38,52,72,96};
        return sizes[i];
    }
    int Base,Height,Density;
    int X[15]={},Y[15]={},Next=0;
    unsigned int stamp=2166136261u;
    int n=0;
    bool valid=true;
    QuayTiles(int First,int Limit,int Density100):Base(First),Height(Limit-First),Density(Density100){}
    int steps(double half) const {
        int lmm=int(half*20.+.500003);
        int texels=1+(lmm*Density+50000)/100000;
        for(int i=0;i<14;i++)if(edge(i)>=texels)return i;
        return 14;
    }
    Rect add(double u,double v){
        int a=steps(u),b=steps(v);
        int w=edge(a),h=edge(b);
        if(!X[b]||X[b]+w>4096){X[b]=0;Y[b]=Next;Next+=h;}
        int x=X[b],y=Y[b]+Base;X[b]+=w;
        if(Next>Height){valid=false;return {};}
        Rect out;
        out.X=x;out.Y=y;out.W=w;out.H=h;
        out.R=static_cast<unsigned char>(x&255);
        out.G=static_cast<unsigned char>(y&255);
        out.B=static_cast<unsigned char>((x>>8)|((y>>8)<<4));
        out.A=static_cast<unsigned char>(1+a+15*b);
        stamp=(stamp^static_cast<unsigned int>(x+(y<<12)))*16777619u;
        stamp=(stamp^out.A)*16777619u;
        ++n;
        return out;
    }
};
