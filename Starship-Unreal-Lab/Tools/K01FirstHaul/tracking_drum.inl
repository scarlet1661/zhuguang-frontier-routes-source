// The short-baseline antenna hangs under the high transfer arch. Its
// trunnion passes through two cheeks on the arch, behind the face of
// the reflector. The hoop, backing ribs and feed share the same focus.
    void localArray(){
        const V3 orig=O,left=A,oldB=B,dir=V;
        const V3 cross=V3(106.,71.2,-1.7);
        V=V3(.883,-.316,.329).GetSafeNormal();
        B=perp(V,Y);A=B^V;
        O=cross+V*6.8;
        for(double s:{-1.,1.}){
            V3 centre=cross+B*(s*10.55);
            V3 pick(105.+s*3.7,71.22+s*6.9,21.25);
            hull(HardSteel,centre,pick,X,6.5,3.74,8.2,2.9,.19);
            hull(Edge,centre+X*3.,pick+X*8.,Y,2.31,2.21,1.72,2.22,.32);
            hull(Primer,centre-X*1.83,pick-X*9.,Y,3.64,2.66,3.36,2.3);
            spun(HardSteel,cross,cross+B*(s*13.1),3.61,3.67,24);
            const auto n=B*s;
            spun(Mark,centre+n*2.34,centre+n*2.8,3.34,3.2,24);
            spun(Edge,centre+n*2.8,centre+n*3.26,2.22,2.18,24);
            spun(Primer,centre+n*3.26,centre+n*3.71,1.31,1.31,16);
            for(int i=0;i<10;i++){
                V3 p=centre+n*2.8+V*(2.8*FMath::Sin(.2*i*UE_PI))+A*(2.8*FMath::Cos(.2*i*UE_PI));
                spun(HardSteel,p,p+n*.102,.138,.131,6);
            }
        }
        ring({{1.01,-9.4,HardSteel},{4.51,-8.97,Edge},{5.6,-8.24,Primer},{5.6,-6.7,Mark},
              {6.4,-5.1,Porcelain},{5.9,-3.05,Edge},{9.11,-.79,Primer},{15.98,2.26,Edge},
              {15.61,3.94,Seal},{12.37,2.31,Seal},{8.,.95,Seal},{4.,.01,Seal},
              {1.9,-.7,HardSteel},{1.4,-.3,Seal},{1.01,-9.4,HardSteel}},72);
        ring({{15.6,3.08,Edge},{16.26,2.61,Primer},{16.43,3.71,Mark},
              {16.14,4.53,Porcelain},{15.7,4.36,Edge},{15.6,3.08,Edge}},72);
        ring({{1.26,-.2,Seal},{2.53,-.4,Edge},{2.53,.41,Primer},
              {2.06,.46,Porcelain},{1.77,.36,Edge},{1.66,-.14,Seal},{1.26,-.2,Seal}},48);
        constexpr double focus=15.27;
        for(int i=0;i<24;i++){
            const double t=i*tau()/24.,end=(i+1)*tau()/24.;
            const V3 inner=pos(t,2.6,-6.7),mid=pos(t,7.96,-2.),heel=pos(t,16.,2.7);
            hull(HardSteel,inner,mid,tangent(t),1.5,1.76,1.23,1.5);
            hull(Edge,mid,heel,tangent(t),1.23,1.5,.47,.61);
            for(int j=0;j<4;j++){
                double r=2.57+3.28*j,q=r+3.239;
                int material=(i+2*j)%7==0?Edge:Porcelain;
#ifndef FIRSTHAUL_SKY
                auto& tile=W.Sections[material];
                int begin=tile.Vertex.Num();
#endif
                flange(material,q,.18+q*q/(4.*focus),r,.18+r*r/(4.*focus),t+.032/r,end-.032/r,3);
#ifndef FIRSTHAUL_SKY
                if(tile.Cold.IsEmpty())tile.Cold.Init(0,begin);
                tile.Cold.SetNumZeroed(tile.Vertex.Num());
                for(int idx=begin;idx<tile.Vertex.Num();idx++)tile.Cold[idx]=2;
#endif
            }
            if(i%4==1)belt(i==9?Lamp:Frost,16.25,4.01,.32,.25,t+.012,end-.012,4);
        }
        for(int j=0;j<3;j++){
            const double t=.21+tau()*j/3.;
            V3 feed=pos(t,.88,focus);
            for(double side:{-.139,.139}){
                V3 heel=pos(t+side,15.34,3.98);
                spun(Edge,heel,feed,.21,.14,9);
                hull(HardSteel,heel-V*.76,heel*.924+feed*.076,tangent(t+side),.79,.65,.36,.31);
            }
        }
        ring({{.08,focus-1.03,Edge},{1.11,focus-.9,Primer},{1.13,focus+.13,Mark},
              {1.03,focus+.8,Porcelain},{.69,focus+1.31,Edge},{.01,focus+1.31,Seal},
              {.08,focus-1.03,HardSteel}},24);
        O=orig;A=left;B=oldB;V=dir;
    }
