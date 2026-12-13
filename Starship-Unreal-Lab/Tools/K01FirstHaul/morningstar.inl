// Morningstar. The customs house, traction elevators and a train that can
// circle the entire port share one cambered meridian. Metres in berth space.
struct Crown : Keel {
    explicit Crown(Metal& m):Keel(m){
        double yaw=.362,pitch=.379;
        A=(X*FMath::Cos(yaw)+Y*FMath::Sin(yaw))*FMath::Cos(pitch)+Z*FMath::Sin(pitch);
        B=-X*FMath::Sin(yaw)+Y*FMath::Cos(yaw);V=A^B;
        O=A*484.-V*138.;
    }
// The railway crosses the civic decks on only two bridges. The upper
// and lower load booms leave the horizon visible from the concourse.
    void umbilical(double a,int i){
        auto radialIn=radial(a),u=tangent(a);
        auto P=[&](double d,double h,double s=0.){return O+radialIn*d+V*h+u*s;};
        loft(u,V,{{P(63.,-3.),63.,37.,Edge},{P(110.,-4.),43.,31.,Porcelain},
             {P(161.,-5.),31.,18.,Primer},{P(319.,-8.),29.,17.,Edge},
             {P(374.,-6.),37.,24.,Primer},{P(434.,-2.),86.,32.,HardSteel}});
        for(double t:{-1.,1.}){
            auto k=[&](double d,double h,double j){return P(d,h,t*j);};
            loft(u,V,{{k(50.,-66.,13.),17.,22.,HardSteel},{k(80.,-60.,14.),17.,18.,Edge},
                      {k(120.,-32.,16.),10.,9.,Primer},{k(200.,-11.,11.),7.,5.,Edge}});
            loft(u,V,{{k(67.,65.,14.),19.,25.,Edge},{k(87.,54.,13.),18.,20.,Primer},
                       {k(141.,14.,13.),10.,10.,HardSteel},{k(205.,-3.,11.),10.,7.,Edge}});
            loft(u,V,{{k(250.,-7.,11.),8.,4.,Edge},{k(332.,9.,15.),9.,9.,HardSteel},
                      {k(405.,50.,23.),14.,15.,Primer},{k(451.,60.,37.),36.,17.,Edge}});
            // The paired cold booms narrow to tension chords at midspan.
            if(i!=2){
                loft(u,V,{{k(40.,172.,10.),21.,26.,Primer},{k(80.,165.,14.),18.,16.,Edge},
                          {k(131.,151.,18.),7.,8.,HardSteel},{k(358.,65.,61.),6.,8.,Edge},
                          {k(440.,9.,82.),21.,18.,HardSteel}});
            }
            for(int j=0;j<11;j++){
                double d=152.+j*16.;
                V3 out=u*t;
                panel(Seal,k(d,-5.,15.86),radialIn,V,out,15.4,8.,3.5,1.6);
                for(int e:{0,1})panel((j+e+i)%5==0?Glass:e==0?Lamp:Frost,k(d+e*6.7-3.3,-5.,16.1),radialIn,V,out,6.3,1.4,1.,.24,0.);
                hull(Edge,k(d-7.,-18.,14.),k(d-7.,4.,14.),radialIn,1.3,3.,2.,4.);
            }
        }
        loft(u,V,{{P(77.,9.),21.,19.,HardSteel},{P(121.,5.),15.,14.,Porcelain},{P(380.,3.),15.,12.,Edge},{P(427.,5.),20.,18.,HardSteel}});
        for(double j:{-1.,1.}){
            spun(Edge,P(79.,13.,j*6.),P(420.,10.,j*6.),1.5,1.5,8);
            spun(Glass,P(86.,14.,j*4.),P(414.,11.,j*4.),1.,1.,8);
        }
    }
    void station(){
        ring({{33.,-166.,HardSteel},{37.,-158.,Primer},{41.,-127.,Seal},{41.,-85.,HardSteel},
              {55.,-79.,Edge},{59.,-67.,Primer},{59.,-41.,HardSteel},{77.,-28.,Primer},
              {81.,-16.,Edge},{82.,17.,HardSteel},{78.,24.,Primer},{68.,37.,Edge},
              {66.,71.,Porcelain},{59.,75.,HardSteel},{54.,84.,Edge},{46.,136.,HardSteel},
              {41.,177.,Primer},{33.,220.,HardSteel},{30.,236.,HardSteel},{25.,236.,Seal},
              {24.,-160.,Edge},{33.,-166.,HardSteel}},96);
        ring({{41.,142.,HardSteel},{48.,146.,Primer},{51.,164.,Edge},{48.,180.,Porcelain},{42.,182.,Edge},
              {40.,187.,Seal},{35.,184.,Edge},{41.,142.,Seal}},96);
        // Compression split, transit break, roll seals and three passenger floors.
        for(double h:{-79.,-62.,-39.,-32.,31.,69.,80.,135.,191.}){
            double r=h<-70?56.:h<-40?60.:h<0?65.:h<36?75.:h<72?67.:h<100?58.:h<140?47.:40.;
            belt(Primer,r,h,7.,5.,0.,tau(),72,false);
        }
        for(int i=0;i<3;++i){
            double d=43.+i*8.;
            belt(Seal,66.7,d,4.,6.,0.,tau(),96,false);
            for(int a=0;a<96;a++)if(a%12!=0){
                double at=tau()/96.;
                strip((a*5+i*7)%11<4?Glass:i==2?Lamp:Frost,69.1,d,2.65,(a+.08)*at,(a+.9)*at,1);
            }
            belt(Porcelain,66.9,d+3.1,7.2,1.3,0.,tau(),96,false);
        }
        for(int a=0;a<16;a++){
            double left=tau()*(a+.05)/16.,rightHalf=tau()*(a+.95)/16.;
            sweep({{44.,141.,Primer},{53.,85.,Edge},{58.,82.,HardSteel},{59.,90.,Primer},
                  {55.,121.,Porcelain},{50.,138.,HardSteel},{44.,141.,HardSteel}},left,rightHalf,6);
            sweep({{81.,-18.,HardSteel},{84.,-15.,Edge},{86.,9.,Primer},{84.,16.,Edge},{81.,18.,Seal},{81.,-18.,HardSteel}},
                  left,rightHalf,6);
        }
        for(int i=0;i<3;i++)umbilical(tau()*(.5+i*4)/12.,i);
        // The large axis carries a pair of complementary broad solar rafts,
        // aligned on the same gimbal as the bus behind the hub.
        for(double t:{-1.,1.}){
            V3 r=radial(2.03)*t,u=tangent(2.03);
            auto p=[&](double d,double k,double j){return O+V*(k+302.)+r*d+u*j;};
            for(int j:{-1,1})hull(HardSteel,p(28.,-107.,j*6.),p(64.,0.,j*6.),u,14.,17.,10.,12.);
            hull(Edge,p(53.,0.,0.),p(346.,0.,0.),u,13.,15.,2.,4.);
            for(int a=0;a<6;++a){
                double d=82.+a*46.;
                double span=(a==5?41.:a==0?54.:63.);
                for(double sign:{-1.,1.}){
                    auto L=(u+.78*V).GetSafeNormal()*sign,H=(V-.78*u).GetSafeNormal();
                    auto q=p(d,0.,0.);
                    hull(HardSteel,q,q+L*(span+6.),H,6.,12.,2.,5.,.13);
                    for(int k=0;k<3;++k){
                        auto w=q+L*(9.+span*(k+.5)/3.);
                        panel(HardSteel,w,r,L,H,44.,span/3.-.63,2.,.7);
                        for(int row:{-1,1}){
                            auto c=w+H*1.15+r*(row*10.7);
                            panel(Glass,c,r,L,H,20.7,span/3.-1.6,4.4,.36,0.);
                        }
                    }
                }
            }
        }
    }
    void customs(){
        // Two traffic levels. Both run continuously behind the same lift shoes.
        ring({{414.,-26.,HardSteel},{447.,-26.,Edge},{464.,-21.,Primer},
              {476.,-6.,Porcelain},{475.,1.,Edge},{464.,9.,HardSteel},
              {461.,19.,Edge},{448.,28.,Primer},{416.,24.,HardSteel},
              {403.,10.,Glass},{403.,2.,Primer},{397.,-4.,Edge},{414.,-26.,Seal}},216);
        ring({{465.,20.,HardSteel},{481.,21.,Primer},{489.,28.,Porcelain},{488.,32.,Edge},{466.,35.,HardSteel},{465.,20.,Edge}},216);
        for(int n=0;n<24;++n){
            double b=(n+.5)*tau()/24.;
            loft(tangent(b),radial(b),{{pos(b,458.,-1.),21.,19.,Edge},{pos(b,468.,19.),17.,17.,Primer},{pos(b,479.,27.),14.,14.,HardSteel}});
        }
        for(int i:{0,1,4,5,8,9}){
            double a=i*tau()/12.;
            if(i)for(double t:{-1.,1.}){
                double b=a+.187*t;
                V3 u=tangent(b),v=radial(b);
                auto p=[&](double d,double z){return O+v*d+V*z;};
                loft(u,v,{{p(437.,6.),68.,42.,Edge},{p(445.,28.),52.,36.,Primer},
                          {p(460.,56.),36.,29.,Primer},{p(464.,85.),32.,34.,Edge},
                          {p(470.,120.),26.,39.,HardSteel},{p(480.,142.),20.,52.,Primer},
                          {p(490.,167.),7.,35.,Primer}});
            }
            if(i){
                sweep({{446.,145.,HardSteel},{511.,145.,Edge},{530.,155.,Primer},{518.,163.,Porcelain},
                       {477.,169.,Primer},{451.,167.,Edge},{425.,155.,Primer},{446.,145.,Primer}},a-.199,a+.199,14);
                sweep({{435.,71.,HardSteel},{492.,86.,Primer},{512.,96.,Edge},{512.,107.,HardSteel},
                       {427.,107.,Edge},{427.,102.,Edge},{435.,71.,Seal}},a-.199,a+.199,14);
            }else{
                sweep({{448.,197.,Primer},{519.,197.,Primer},{510.,211.,Edge},
                       {458.,209.,HardSteel},{448.,197.,Edge}},a-.207,a+.207,14);
                sweep({{427.,47.,HardSteel},{464.,52.,Edge},{502.,61.,Primer},{424.,60.,Edge},{427.,47.,Seal}},a-.208,a+.208,14);
            }
        }
        for(int n=1;n<3;++n){
            double b=(n*4.+.5)*tau()/12.;
            sweep({{463.,116.,HardSteel},{488.,107.,Edge},{503.,116.,Primer},{504.,136.,Porcelain},{478.,174.,Edge},
                   {463.,159.,Seal},{463.,116.,Seal}},b-.136,b+.136,10);
        }
    }
    // A district contains three freight locks. Their side webs are also the
    // landing gear of the travelling intake. The rail winds under all districts.
    void commonDecks(){
        const double circle=tau();
        belt(Seal,405.,-14.,5.,4.,0.,circle,216,false);
        belt(Edge,398.,-6.,3.,3.,0.,circle,216,false);
        belt(HardSteel,402.,4.,4.,10.,0.,circle,216,false);
        belt(Mark,466.,-17.,2.7,3.,0.,circle,216,false);
        belt(Seal,475.,-1.,4.,5.,0.,circle,216,false);
        for(double r:{423.,441.}){
            belt(Seal,r,-25.,6.,7.,0.,circle,216,false);
            belt(Edge,r,-29.,1.4,1.6,0.,circle,216,false);
        }
        // Twin track with raised sill. Only real trains can occupy this swept path.
        for(double h:{1.,9.})belt(Primer,392.,h,5.,1.25,0.,circle,216,false);
        for(int a=0;a<108;a++){
            double c=a*circle/108.,d=(a+.5)*circle/108.;
            auto R=radial(c),T=tangent(c);
            loft(T,R,{{pos(c,406.,-17.),5.3,13.,Edge},{pos(c,397.,-7.),5.3,7.,HardSteel},
                 {pos(c,392.,-1.),5.,6.,Primer},{pos(c,392.,12.),4.,6.,Edge},
                 {pos(c,408.,15.),5.,8.,Edge}});
            // Half-buried lift run, replaceable paired shells, inner ring of offices.
            double x=c+.003,y=c+circle/108.-.003;
            sweep({{407.,-16.,Primer},{415.,-24.,Edge},{424.,-28.,HardSteel},
                 {416.,-18.,Primer},{402.,1.,Primer},{397.,-2.,Edge},{407.,-16.,Primer}},x,y,3);
            sweep({{468.,-14.,HardSteel},{480.,-2.,a%9==0?Mark:Edge},{480.,.7,Edge},{468.,12.,Primer},
                   {460.,11.,Primer},{468.,-14.,HardSteel}},x,y,3);
            // Unsealed intervals between service panels reveal the belt.
            if(a%6!=0)sweep({{403.,11.,Edge},{415.,27.,a%6==1?Edge:Porcelain},{434.,30.,Primer},
                   {449.,30.,HardSteel},{446.,22.,Primer},{424.,19.,Edge},{403.,11.,Edge}},x,y,3);
            else{
                loft(T,R,{{pos(c+.022,429.,20.),23.,30.,Edge},{pos(c+.022,429.,29.),21.,28.,Seal},
                        {pos(c+.022,426.,35.),15.,19.,Primer}});
            }
            for(int j=0;j<5;j++){
                double from=c+.002+j*.0108,to=from+.009;
                for(int deck:{0,1}){
                    int mat=((j*13+a*5+7*deck)%17);
                    strip(mat<6?Frost:mat<9?Lamp:Glass,399.5,3.+deck*4.,2.,to,from,1);
                    strip(mat<10?Glass:mat<15?Lamp:Frost,480.35,-.3+deck*2.9,1.2,from,to,1);
                }
            }
            if(a%3==0){
                loft(tangent(d),radial(d),{{pos(d,463.,14.),8.,12.,HardSteel},{pos(d,474.,29.),5.,17.,Edge},
                                      {pos(d,478.,37.),4.3,8.,Primer}});
                strip(Lamp,488.7,30.,3.,c+.006,c+.043,2);
            }
        }
        galleryChords();
    }
    void galleryChords(){
        for(int i:{0,1,4,5,8,9}){
            double a=i*tau()/12.;
            if(i)for(double t:{-1.,1.}){
                double b=a+.187*t;
                V3 u=tangent(b),v=radial(b);
                auto p=[&](double d,double z){return O+v*d+V*z;};
                // The liner curves into the root. An uninterrupted core carries
                // both the lift cars and the canted feed line to the ship shoulders.
                loft(u,v,{{p(422.,0.),56.,23.,HardSteel},{p(431.,29.),46.,23.,Porcelain},
                          {p(443.,53.),29.,17.,Primer},{p(451.,87.),22.,16.,Porcelain},
                          {p(448.,119.),21.,16.,Primer},{p(454.,152.),18.,17.,HardSteel}});
                for(double k:{-1.,1.}){
                    spun(Edge,p(407.,19.)+k*6.*u,p(421.,60.)+k*6.*u,1.6,1.6,8);
                    spun(Edge,p(421.,60.)+k*6.*u,p(445.,122.)+k*6.*u,1.6,1.6,8);
                }
                loft(u,v,{{p(407.,9.),21.,19.,HardSteel},{p(423.,47.),22.,18.,Edge},
                         {p(440.,74.),22.,15.,Primer},{p(444.,91.),15.,12.,HardSteel}});
                loft(u,v,{{p(483.,38.),17.,12.,Edge},{p(490.,87.),19.,12.,HardSteel},
                      {p(493.,131.),14.,14.,Primer},{p(494.,158.),16.,17.,Edge}});
                for(double h:{44.,54.,64.,74.,84.,94.,104.,114.,124.,134.}){
                    auto C=p(488.+(h-44.)*.115,h);
                    hull(HardSteel,C-v*22.,C+v*7.,u,22.,6.,18.,4.,.18);
                    hull(h>130.?Lamp:Edge,C+v*6.,C+v*8.,u,11.,1.5,11.,1.5,.25);
                }
                loft(u,v,{{p(425.,92.),32.,42.,Primer},{p(423.,106.),26.,39.,HardSteel},
                        {p(421.,137.),19.,23.,Edge},{p(424.,155.),25.,36.,HardSteel}});
            }
            if(!i)continue;
            for(int j=-1;j<=1;j++){
                double b=a+j*.118;
                auto pivot=pos(b,511.,126.1),forward=-radial(b),side=tangent(b);
                bay(pivot,forward,V,.893,i*3+j,(j+i)%3!=0);
                for(double k:{-1.,1.}){
                    V3 c=pivot+side*k*23.2;
                    loft(side,forward,{{c-V*23.,12.,85.,HardSteel},{c-V*9.,8.,89.,Primer},
                            {c+V*5.,7.,85.,Edge},{c+V*20.,9.,89.,HardSteel}});
                    hull(Edge,c+forward*97.-V*15.,c+forward*97.+V*15.,side,3.,6.,3.,6.);
                }
                // Conveyor on the outside face and underside trunnions.
                auto p=[&](double r,double h){return pos(b,r,h);};
                loft(side,forward,{{p(502.,93.),39.,19.,Primer},{p(506.,104.),42.,28.,HardSteel},
                           {p(509.,116.),34.,26.,Edge},{p(509.,145.),28.,18.,Primer}});
                for(int j2=0;j2<4;j2++){
                    double z=116.+6.*j2;
                    hull(Seal,p(517.,z),p(522.,z),side,27.,4.,22.,4.,.27,Edge);
                }
            }
            // Canopy corrugation is derived from the real quadrants.
            for(int c=-4;c<=4;c++){
                double b=a+c*.0413,x=b-.0197,y=b+.0197;
                sweep({{427.,156.,Edge},{449.,170.,Primer},{481.,172.,c==0?Mark:Porcelain},
                    {507.,168.,Primer},{526.,161.,HardSteel},{519.,156.,Edge},{481.,163.,Edge},{456.,164.,Edge},
                    {427.,156.,Edge}},x,y,3);
                strip(c%4==0?Lamp:Glass,424.,155.8,2.,y,x,2);
                if(c%2==0){
                    V3 c1=pos(b,470.,172.);
                    panel(Primer,c1+V*1.75,tangent(b),radial(b),V,14.,25.,8.,2.);
                    for(int h=-2;h<=2;h++)panel(HardSteel,c1+V*2.45+radial(b)*3.4*h,tangent(b),radial(b),V,12.,2.7,1.65,.33,.12);
                }
            }
            sweep({{423.,97.,HardSteel},{424.,81.,Edge},{452.,58.,HardSteel},{459.,60.,Primer},
                {465.,76.,Primer},{438.,105.,HardSteel},{423.,97.,Seal}},a-.181,a+.181,16);
            for(double t:{-1.,1.}){
                V3 u=tangent(a),r=radial(a);
                loft(u,r,{{pos(a,444.,10.)+u*t*51.,22.,42.,Primer},{pos(a,448.,65.)+u*t*26.,24.,31.,HardSteel},
                        {pos(a,460.,98.)+u*t*18.,34.,39.,Edge}});
            }
        }
    }
    // Berth zero is horizontal in the vehicle frame. A split diagrid transfers
    // its load into the canted deck. The room and both guidance sweeps are voids.
    void berthHouse(){
        for(double t:{-1.,1.}){
            double rise=t>0.?22.:-7.,step=t>0.?85.:-84.;
            const V3 tail(-62.,step,rise);
            const auto d=(X+t*.038*Y+.035*Z).GetSafeNormal();
            bay(tail,d,Z,1.11,t>0.?5:2,t>0.);
            // Two faces descend with the individual combs. A real gallery passes
            // between the main room and each of its outer neighbours.
            V3 cap=tail+d*61.;
            auto at=[&](double x,double y,double z){return V3(x,t*y,z);};
            loft(X,Y,{{at(-3.,33.,-9.),92.,14.,HardSteel},
                 {at(-3.,32.,-2.),95.,12.,Primer},{at(-2.,32.,20.),96.,12.,HardSteel},
                 {at(-5.,36.,28.),99.,16.,Edge},{at(-6.,42.,34.),99.,18.,Primer}});
            loft(X,Y,{{cap-.7*X-Z*24.,103.,59.,Primer},{cap+.6*X-Z*15.,112.,54.,HardSteel},
                 {cap+.6*X-Z*10.,102.,48.,Primer}});
            // Bridge to each seat of the terminal. Blind ends meet the header
            // behind the pressure chambers rather than projecting into the apron.
            auto node=V3(-35.,100.*t,rise-28.);
            loft(X,Z,{{V3(-67.,0.,5.),19.,33.,Edge},{V3(-67.,31.*t,rise*.2),19.,36.,Primer},
               {V3(-63.,69.*t,rise),24.,38.,HardSteel},{V3(-64.,89.*t,rise),25.,42.,Primer}});
            auto outer=cap+t*Y*22.;
            hull(HardSteel,node,outer-Z*16.,X,30.,18.,31.,19.);
            hull(Edge,node-Z*16.,V3(-42.,62.*t,rise-17.),X,44.,24.,32.,18.);
            for(int n:{-1,1}){
                V3 sill(-16.+n*22.,39.*t,-14.);
                auto root=pos(.103*t,445.,5.)+tangent(.103*t)*7.*n;
                V3 turn(32.+n*16.,31.*t,-52.);
                loft(X,Y,{{root,33.,31.,Edge},{turn,23.,22.,Primer},
                            {sill,29.,19.,HardSteel},{sill+Z*8.,31.,23.,Edge}});
                auto high=outer+X*(n*19.)+Z*19.+Y*t*2.;
                auto foot=pos(.148*t,452.,26.)+X*20.*n;
                hull(Primer,foot,outer+X*(n*21.)-Z*15.,Y,15.,19.,16.,14.);
                V3 eyebrow=pos(t*.161,479.+n*18.,208.);
                hull(Edge,eyebrow,high,Y,10.,12.,18.,13.);
            }
            for(int j:{0,1,2,3,4}){
                auto p=cap-43.*X+18.*j*X+Z*18.;
                V3 q=p+Z*6.;
                hull(Edge,p,q,Y,54.,15.,50.,13.);
                panel(j==2?Mark:Porcelain,q+Z*1.4,X,Y,Z,13.,46.,2.,1.5);
            }
        }
        // Dockside roof rounds the corner, leaving a 7 m high continuous gallery.
        for(int i=0;i<16;i++){
            double a=(i-8.)*.025+.00047,b=a+.024;
            sweep({{439.,197.,Edge},{439.,203.,Primer},{456.,214.,i%5==0?Edge:Porcelain},
                {505.,216.,Primer},{521.,205.,HardSteel},{521.,197.,Edge},
                {490.,204.,HardSteel},{450.,198.,Seal},{439.,197.,Seal}},a,b,3);
        }
        // The doorway has the same pitch as the ordinary service room.
        // Its side galleries stay beyond the 68 m launch envelope.
        for(double s:{-1.,1.}){
            auto p=[&](double y,double x,double z){return V3(x,s*y,z);};
            loft(Y,Z,{{p(39.,-43.,14.),14.,26.,Primer},{p(42.,32.,16.),10.,26.,Edge},
                     {p(40.,50.,17.),9.,23.,HardSteel},{p(41.,61.,16.),7.,15.,Edge}});
            loft(Y,X,{{p(42.,36.,14.),14.,20.,Primer},{p(42.,34.,30.),10.,18.,Edge},
                       {p(33.,23.,38.),15.,22.,Primer},{p(35.,0.,49.),18.,27.,HardSteel}});
            for(int j=0;j<7;j++){
                auto v=p(41.,55.,10.+2.*j);
                hull(j==6?Mark:Edge,v,v+X*8.,Y,6.,1.71,5.,1.64,.26,j==1||j==2?Lamp:Glass);
            }
            hull(HardSteel,p(44.,51.,-4.),p(73.,40.,s>0.?5.:-22.),X,12.,5.,15.,9.);
            hull(Primer,p(46.,50.,27.),p(58.,40.,s>0.?44.:13.),X,10.,5.4,16.,9.);
        }
        loft(X,Z,{{V3(4.,-52.,34.),72.,17.,Edge},{V3(4.,-28.,34.),78.,15.,Primer},
                   {V3(4.,15.,37.),77.,15.,Edge},{V3(7.,70.,48.),91.,15.,HardSteel}});
        loft(X,Z,{{V3(-6.,-82.,-37.),91.,18.,HardSteel},{V3(-4.,-42.,-22.),98.,13.,Primer},
                   {V3(-4.,42.,-22.),98.,13.,HardSteel},{V3(-5.,78.,-.5),87.,18.,Edge}});
    }
    void build(){customs();station();commonDecks();berthHouse();headstock(false);}

};
