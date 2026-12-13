// Two vacuum shutters cast from the same drawing. The shell, its sloped reveals,
// the glazing shoes on both sides and the drive stiles are generated from two
// loops. One moving support per leaf. Local Y measured from the parting line.
struct TerminalLight {
    Metal& M;
    Machined Shop;
    explicit TerminalLight(Metal& stock):M(stock),Shop(stock){}
    // 28 by 15.9 metre travelling screen. The 70 cm main section is the physical
    // shutter. No glass or machinery on the guide rails after the stroke.
    void build(int side,bool secondDisplay){
        constexpr int N=8;
        const V2 vent[N]={{124,161},{1097,161},{1266,300},{1266,967},
                          {1063,1170},{178,1170},{65,1057},{65,220}};
        const V2 border[N]={{10.,-159},{1378.,-159},{1399, -138},{1399,1395},
                            {1370,1424},{22,1424},{1.,1403},{1.,-150}};
        V2 shift[N];
        for(int i=0;i<N;i++){
            auto norm=[](V2 v){
                double r=FMath::Sqrt(v.X*v.X+v.Y*v.Y);
                return V2(v.Y/r,-v.X/r);
            };
            V2 a=norm(vent[i]-vent[(i+N-1)%N]),b=norm(vent[(i+1)%N]-vent[i]);
            double t=1./(1.+a.X*b.X+a.Y*b.Y);
            shift[i]=V2((a.X+b.X)*t,(a.Y+b.Y)*t);
        }
        // A folded light seal becomes a thick return where it meets the rim.
        // Do not use a set of independent pipes at the mitres.
        auto station=[&](int i,double o,double d){
            return M.pt({vent[i].X+o*shift[i].X,vent[i].Y+o*shift[i].Y},d);
        };
        for(int face:{1,-1}){
            M.place({4800.,0.,0.},V3(0.,side,0.),V3::UpVector,V3(-face,0.,0.));
            for(int i=0;i<N;i++){
                int j=(i+1)%N;
                auto Q=[&](double a,double b,double c,double d,int mat){
                    V2 r=vent[j]-vent[i];
                    V3 p=(M.U*(-r.Y)+M.V*r.X).GetSafeNormal();
                    const auto d0=station(i,a,b),d1=station(j,a,b);
                    const auto d2=station(j,c,d),d3=station(i,c,d);
                    M.Sections[mat].quad(d0,d1,d2,d3,M.N*(c-a)-p*(b-d));
                };
                Q(0.,.0,0.,7.,Seal);
                Q(0.,7.,1.3,9.1,Seal);
                Q(1.3,9.1,3.,9.1,HardSteel);
                Q(3.,9.1,3.,13.8,Seal);
                Q(3.,13.8,6.4,17.2,Edge);
                Q(6.4,17.2,10.,17.2,Primer);
                Q(10.,17.2,10.,20.,HardSteel);
                Q(10.,20.,18.4,38.5,Primer);
                Q(18.4,38.5,22.,41.2,Edge);
                Q(22.,41.2,27.,41.2,Porcelain);
                Q(27.,41.2,29.7,39.,Primer);
                Q(29.7,39.,32.,35.,HardSteel);
                auto a=station(i,32.,35.),b=station(j,32.,35.);
                V3 base=M.pt(border[i],35.),next=M.pt(border[j],35.);
                M.Sections[(i==0||i==4)?HardSteel:Primer].quad(a,b,next,base,M.N);
                V2 D=border[j]-border[i];
                M.Sections[HardSteel].quad(base,next,M.pt(border[j],0.),M.pt(border[i],0.),M.U*D.Y-M.V*D.X);
                if(face>0){
                    V3 C=M.pt({658.,650.},0.);
                    M.Sections[Glass].quad(C,station(i,0.,0.),station(j,0.,0.),C,M.N);
                }
            }
            // Narrow thermal breaks split each laminate into three replaceable
            // lights without putting a heavy post on the pilot's sight line.
            for(double u:{423.,861.}){
                M.pad(Seal,u,664.,15.6,1013.,.05,6.7,2.5,.65);
                M.pad(Edge,u,664.,8.7,1007.,6.63,9.6,1.35,.78);
                for(int k:{-1,1}){
                    double z=k<0?175.:1153.;
                    M.pad(HardSteel,u,z,32.,30.,6.55,10.6,4.,1.);
                    Shop.nut(u,z,10.5,3.7);
                }
            }
            // Hem, captive elevator shoe and teeth of the stowage track.
            M.pad(Seal,703.,-115.,1381.,74.,34.85,39.4,7.,1.3);
            M.pad(Edge,703.,-137.,1372.,20.,39.,44.3,3.,1.3);
            M.pad(Primer,703.,-107.,1372.,29.,39.,44.,2.,1.6);
            M.pad(Mark,703.,-107.,1355.,9.,43.7,44.4,2.,.24);
            for(int k=0;k<7;++k){
                auto u=130.+k*190.;
                M.pad(HardSteel,u,-110.,36.,67.,38.,47.,4.,1.7);
                for(double z:{-132.,-87.})Shop.nut(u,z,46.8,3.9);
            }
            M.pad(HardSteel,22.5,635.,41.,1556.,34.,40.,2.,1.);
            M.pad(Seal,9.,635.,12.,1550.,39.5,43.6,1.5,1.);
            M.pad(Mark,26.,638.,10.3,1546.,39.5,42.,1.,.6);
            for(int k=0;k<6;k++){
                const double z=4.+261.*k;
                const double w=k==0||k==5?58.:28.;
                M.pad(Seal,w*.5+3.,z,w,111.,39.,44.1,3.,1.);
                M.pad(Edge,w*.5+3.,z,w-4.,95.,43.9,49.,5.,1.45);
                M.pad(HardSteel,w*.5+3.,z,w-7.,67.,48.8,51.,1.,.8);
                for(double h:{-16.,0.,16.})M.pad(Mark,w*.5+3.,z+h,w-12.,8.,50.9,51.7,1.,.4,.26*side);
            }
            M.pad(Seal,1348,645.,94.,1509.,34.5,38.4,12.,2.);
            M.pad(Edge,1382.,643.,12.,1464.,37.9,49.,2.,1.);
            for(int k=0;k<6;k++){
                double z=50.+k*236.;
                M.pad(HardSteel,1338.,z,68.,228.,38.,43.3,9.,1.3);
                M.pad(Primer,1338.,z,58.,208.,42.,47.,5.3,1.6);
                M.pad(Seal,1338.,z,30.,134.,46.84,47.7,5.3,.5);
                if(k==1||k==4)M.pad(Frost,1338.,z,11.,103.,47.4,49.,4.5,.6);
                else for(int a=-2;a<=2;a++)M.pad(Edge,1338.,z+21.*a,24.,9.,47.3,50.,.8,.6);
            }
            // Upper winding and its two tie-downs; one removable tray per motor.
            M.pad(Seal,695,1304,1200,184,34.5,38.,16.,1.5);
            M.pad(Edge,695,1372,1157,23.,37.5,43.5,4.,1.25);
            for(int j=0;j<3;j++){
                double u=308.+387.*j;
                M.pad(Primer,u,1285.,381.,126.,37.8,45.,12.,1.5);
                M.pad(HardSteel,u,1285.,363.,101.,44.8,46.4,8.,1.4);
                for(int n:{-1,1}){
                    M.pad(Edge,u,1285.+22.*n,238.,17.,46.18,51.,7.,3.5);
                    for(double v:{-34.,34.})Shop.nut(u+n*163.,1285.+v,46.2,5.);
                }
            }
            for(int e:{-1,1}){
                double z=e<0?119.:1221.;
                Shop.spine(HardSteel,{1172.,z,0.},{1307.,z-123.*e,0.},58.,34.6,41.7);
                Shop.spine(Edge,{1176.,z,0.},{1307.,z-119.*e,0.},17.,41.2,46.1);
            }
            if(face>0&&(side<0||secondDisplay)){
                M.pad(Seal,680.,24.,991.,188.,34.7,42.,10.,2.);
                M.pad(Primer,680.,24.,965.,175.,41.8,50.3,8.,1.1);
                M.pad(HardSteel,680.,24.,930.,164.,50.2,53.,7.,1.);
                for(int k:{-1,1})for(int n:{-1,1})Shop.nut(680.+k*477.,24.+n*70.,50.,4.8);
            }else{
                for(int k=0;k<3;k++){
                    double u=290.+384.*k;
                    M.pad(Edge,u,26.,371.,162.,34.8,37.,7.,1.);
                    M.pad(Primer,u,26.,363.,152.,36.,39.,9.,1.4);
                    for(int n:{-1,1})M.pad(HardSteel,u,26.+31.*n,271.,16.,38.,43.,7.,3.);
                }
                if(face>0){
                    M.pad(Seal,677.,26.,344.,126.,42.,44.,11.,1.);
                    for(int k=-1;k<=1;k++)M.pad(Mark,677.+k*77.,26.,43.,91.,43.7,47.7,5.,1.5,.4);
                }
            }
        }
    }
};
