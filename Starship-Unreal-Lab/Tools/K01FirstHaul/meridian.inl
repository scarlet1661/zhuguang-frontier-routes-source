// Meridian. The telescope, condenser stacks, shield and cargo hub all
// land on different webs of the same long optical bench. Metres.
struct ObserverCity:Keel{
    explicit ObserverCity(Metal& m):Keel(m){
        V=(Z*.841+Y*.46+X*.137).GetSafeNormal();
        A=perp(V,X);B=V^A;
        O=-X*192.+Y*9.+Z*4.;
    }
    void mainAxis(){
        // The long vacuum tube passes through the gravity-free transfer decks.
        ring({{18.,-475.,Primer},{29.,-467.,HardSteel},{33.,-431.,Primer},
            {33.,-287.,Edge},{54.,-265.,Primer},{55.,-167.,Porcelain},
            {75.,-95.,Edge},{98.,-65.,Primer},{104.,39.,HardSteel},{84.,119.,Porcelain},
            {46.,193.,Primer},{37.,416.,HardSteel},{44.,490.,Edge},{30.,503.,Seal},
            {29.,236.,Seal},{10.,-456.,Edge},{18.,-475.,Edge}},92);
        for(int j=0;j<5;j++){
            double z=219.+j*43.;
            ring({{39.,z-5.,Edge},{59.,z-3.,Porcelain},{60.,z+5.,Primer},{52.,z+17.,Seal},
                   {40.,z+18.,Seal},{39.,z-5.,Edge}},88);
            for(int i=0;i<6;i++){
                double a=(i+.5)*tau()/6.;
                hull(HardSteel,pos(a,53.,z+1.),pos(a,53.,z+45.),tangent(a),11.,11.,11.,12.);
            }
        }
        // The segmented primary and a knife-edge shade. Only the rear side
        // bears on the spider. The central forward cone remains open.
        ring({{42.,399.,HardSteel},{68.,409.,Edge},{103.,451.,Porcelain},
              {149.,477.,Edge},{154.,490.,Primer},{152.,492.,Glass},
              {64.,458.,Primer},{43.,451.,Edge},{42.,399.,Edge}},108);
        for(int i=0;i<18;i++){
            double a=(i+.5)*tau()/18.,m=UE_PI/18.-.008;
            sweep({{128.,476.,HardSteel},{142.,494.,Glass},{236.,530.,Edge},{249.,526.,Primer},
                  {230.,506.,Porcelain},{168.,474.,Edge},{128.,476.,HardSteel}},a-m,a+m,5);
            sweep({{63.,451.,HardSteel},{62.,462.,Glass},{137.,493.,Glass},
                  {149.,501.,Edge},{151.,482.,Primer},{63.,451.,Edge}},a-m,a+m,8);
            loft(tangent(a),radial(a),{{pos(a,45.,349.),9.,13.,Edge},{pos(a,82.,442.),12.,18.,Primer},
                {pos(a,145.,480.),17.,21.,Primer},{pos(a,151.,493.),13.,11.,HardSteel}});
        }
        for(int i=0;i<3;i++){
            double a=(i+.5)*tau()/3.;
            hull(Primer,pos(a,149.,493.),pos(a,25.,640.),tangent(a),9.,9.,5.,5.);
        }
        ring({{9.,631.,HardSteel},{30.,630.,Edge},{36.,638.,Porcelain},{31.,652.,Edge},{10.,661.,Glass},{9.,631.,Seal}},48);
        for(double h:{-119.,-79.,-34.,21.,77.,106.}){
            ring({{67.,h-18.,Primer},{112.,h-11.,Edge},{120.,h,Glass},
                {119.,h+11.,Porcelain},{99.,h+14.,Edge},{67.,h+15.,HardSteel},{67.,h-18.,HardSteel}},112);
        }
        for(int i=0;i<8;i++){
            double a=(i+.5)*tau()/8.;
            loft(tangent(a),radial(a),{{pos(a,35.,-388.),16.,11.,Edge},{pos(a,48.,-257.),21.,14.,Primer},
                {pos(a,74.,-120.),26.,39.,Edge},{pos(a,106.,-55.),36.,29.,HardSteel},
                {pos(a,101.,91.),35.,27.,Edge},{pos(a,42.,210.),17.,14.,Primer}});
        }
    }
    void wing(){
        // Thermal bank. It is always edge-on to the primary.
        for(double t:{-1.,1.}){
            auto p=[&](double d,double h,double s=0.){return O+V*h+B*d*t+A*s;};
            loft(V,A,{{p(40.,-280.),133.,87.,Edge},{p(104.,-271.),117.,71.,Primer},
                  {p(162.,-267.),43.,42.,Porcelain},{p(348.,-249.),12.,19.,Primer},
                  {p(507.,-226.),7.,11.,Edge}});
            for(int j=0;j<5;j++){
                double d=176.+j*75.;
                double length=193.-j*9.;
                double deck=-267.+j*8.;
                V3 axis=(B*t+V*.097).GetSafeNormal(),n=(A-.44*V+.05*B*t).GetSafeNormal();
                V3 h=(axis^n)*t;
                V3 c=p(d,deck);
                for(int k:{-1,1}){
                    V3 u=h*k;
                    hull(Edge,c,c+u*length,n,14.,12.,6.,6.);
                    for(int m=0;m<4;m++){
                        double l=length*.23;
                        auto v=c+u*(13.+(m+.5)*l);
                        panel(Edge,v,axis,u,n,70.,l-1.,3.,.9,.19);
                        for(int q=0;q<4;q++)
                            panel(Glass,v+axis*((q-1.5)*16.9)+n*1.8,axis,u,n,16.,l-3.,7.,.19,0.);
                    }
                }
            }
        }
    }
// An elliptical transit balcony winds continuously around the whole
    // dock head. The operating throat is on the lowest public level.
    void hubCity(){
        // The inclined circular core resolves into a level working floor at
        // the shipping diaphragm. The top and the floor land on different decks.
        loft(Y,Z,{{V3(-209.,-2.,25.),171.,163.,HardSteel},{V3(-150.,2.,19.),194.,162.,Edge},
              {V3(-112.,1.,16.),187.,148.,Primer},{V3(-72.,0.,9.),132.,96.,HardSteel},
              {V3(-56.,0.,7.),90.,73.,Primer}});
        loft(Y,Z,{{V3(-183.,31.,109.),87.,42.,Edge},{V3(-127.,40.,98.),86.,43.,Primer},
             {V3(-91.,12.,81.),84.,37.,Edge},{V3(-54.,6.,62.),77.,26.,HardSteel},
             {V3(-6.,0.,41.),64.,23.,Edge}});
        for(double t:{-1.,1.}){
            // Conduits bonded to the back of the rising traffic control gallery.
            auto c=[&](double x,double y,double z){return V3(x,t*y,z);};
            for(int i=0;i<3;i++){
                double y=19.+i*6.;
                spun(i==2?HardSteel:Edge,c(-162.,y+16.,118.),c(-97.,y,95.),2.3,2.3,10);
                spun(Edge,c(-97.,y,95.),c(-51.,y,72.),2.3,2.3,10);
                spun(i==0?Mark:Primer,c(-51.,y,72.),c(-6.,y,51.),2.4,2.4,10);
            }
            loft(X,Z,{{c(-7.,24.,43.),67.,25.,HardSteel},{c(-17.,54.,56.),79.,35.,Primer},
                {c(-48.,98.,52.),91.,23.,Porcelain},{c(-72.,136.,22.),74.,25.,Edge},
                {c(-113.,166.,11.),57.,35.,Primer},{c(-144.,182.,7.),33.,34.,HardSteel}});
            loft(X,Z,{{c(-4.,22.,-21.),75.,16.,Edge},{c(-10.,63.,-29.),95.,21.,Primer},
                {c(-32.,112.,-45.),93.,21.,Porcelain},{c(-52.,138.,-43.),75.,19.,Edge},
                {c(-116.,165.,-22.),61.,21.,HardSteel}});
            // The aft arch, leaning against the lower structural belt.
            for(double sign:{-1.,1.}){
                auto m=[&](double x,double y,double z){return c(x,y,z)+X*sign*19.;};
                loft(X,Y,{{m(-138.,72.,-147.),19.,19.,Primer},{m(-118.,77.,-99.),21.,27.,HardSteel},
                      {m(-88.,94.,-62.),21.,20.,Edge},{m(-33.,107.,-40.),25.,17.,Primer}});
                hull(Primer,m(-95.,80.,-61.),m(-33.,57.,-24.),Y,19.,12.,19.,11.);
            }
            // Side locks and return bridges follow a common fan. The lifted
            // connecting ribs go behind the lock instead of across its aperture.
            const V3 d=(X+Y*t*.49).GetSafeNormal(),side=Z^d;
            V3 back=c(-119.,139.,-6.);
            bay(back,d,Z,.972,t<0?5:4,t>0.);
            loft(Z,side,{{back-d*80.,27.,39.,HardSteel},{back-d*28.,41.,43.,Primer},
                {back+d*7.,37.,42.,HardSteel}});
            hull(Edge,c(-163.,64.,23.),back,Z,41.,48.,38.,29.);
            hull(Primer,c(-161.,54.,11.),c(-111.,141.,22.),Z,21.,20.,41.,36.);
            V3 node=back+d*68.;
            loft(side,d,{{node-Z*40.,32.,35.,HardSteel},{node-Z*29.,46.,49.,Edge},{node-Z*14.,51.,62.,Primer}});
            hull(Edge,c(-91.,141.,-44.),node-Z*26.,Z,19.,18.,23.,23.);
            hull(Primer,c(-112.,136.,24.),node+Z*12.,Z,22.,19.,11.,27.);
            for(int j=0;j<4;j++){
                V3 q=back+d*(22.+18.*j)+Z*14.;
                hull(HardSteel,q,q+Z*9.,side,46.,18.,41.,18.);
                panel(j==2?Mark:Edge,q+Z*9.63,side,d,Z,38.,15.,1.7,2.1,.3);
            }
        }
        // The receiving arm actually ends at x14 y-122 z2. Its lower and
        // upper pads land in the stepped port-side tower.
        auto rail=[&](double x,double y,double z){return V3(x,-y,z);};
        loft(Y,Z,{{rail(-142.,99.,5.),92.,97.,HardSteel},{rail(-92.,94.,7.),106.,86.,Primer},
              {rail(-29.,93.,13.),91.,71.,HardSteel},{rail(2.,96.,13.),72.,59.,Edge}});
        loft(Y,Z,{{rail(-66.,129.,-2.),65.,61.,Edge},{rail(-22.,124.,2.),65.,61.,Primer},
            {rail(9.,122.,2.),56.,46.,HardSteel},{rail(19.,122.,2.),41.,33.,Edge}});
        for(int i=0;i<4;i++){
            double x=-59.+i*18.;
            auto p=rail(x,108.,40.);
            hull(HardSteel,p-Z*18.,p+Z*10.,X,17.,63.,17.,48.);
            hull(i==2?Mark:Porcelain,p+Z*8.,p+Z*13.,X,16.,48.,14.,42.);
            for(int j=0;j<6;j++){
                V3 a=p+Y*(j*6.-15.);
                panel(Edge,a+Z*13.23,X,Y,Z,12.,4.57,1.6,.42,.12);
            }
        }
        for(int j=0;j<3;j++){
            V3 a=rail(5.,113.,31.+j*6.);
            galleryLine(a-Y*17.,a+Y*14.,Z,5.2,8,j+3);
        }
        // Clear the warehouse bridge on the opposite shoulder. Both berth
        // operators can see cargo leaving their respective capture areas.
        bay(V3(-95.,74.,9.),(X+.062*Y).GetSafeNormal(),Z,1.01,3,false);
        loft(X,Y,{{V3(-16.,79.,-32.),81.,56.,Primer},{V3(-34.,77.,-5.),98.,49.,Edge},
                      {V3(-42.,78.,18.),79.,38.,HardSteel}});
        loft(X,Y,{{V3(-42.,75.,16.),88.,52.,HardSteel},{V3(-42.,75.,32.),94.,57.,Edge},
                    {V3(-37.,75.,50.),79.,51.,Primer}});
        for(int j=0;j<3;j++){
            V3 a(4.,72.,33.+j*6.);
            galleryLine(a-Y*19.,a+Y*23.,Z,5.2,11,j);
        }
        // A lift well takes the upper bridge down to the warehouse.
        for(double s:{-1.,1.}){
            auto p=[&](double d,double z){return V3(d,48.*s,z);};
            loft(X,Y,{{p(1.,-26.),36.,15.,Primer},{p(18.,-12.),24.,18.,HardSteel},
                    {p(20.,23.),21.,16.,Edge},{p(3.,47.),27.,17.,Primer}});
            for(int k=0;k<6;k++){
                auto q=p(27.,-10.+7.*k);
                hull(HardSteel,q-X*4.,q+X*7.,Y,13.,6.91,10.,5.);
                panel(k==5?Mark:Edge,q+X*7.3,Y,Z,X,8.84,4.45,.6,.8,.12);
                for(int j:{-1,1})panel(k>2?Glass:Frost,q+X*7.47+Z*1.01*j,Y,Z,X,5.21,.63,.33,.11,0.);
            }
        }
        loft(X,Z,{{V3(3.,-63.,-25.),86.,19.,HardSteel},{V3(0.,-24.,-21.),91.,16.,Primer},
                   {V3(0.,24.,-21.),91.,16.,Porcelain},{V3(1.,59.,-25.),82.,22.,HardSteel}});
        headstock(true);
    }
    void azimuth(){
        const double h=177.;
        ring({{193.,h-5.,Primer},{212.,h-15.,Edge},{262.,h-14.,Primer},{270.,h-3.,HardSteel},
             {266.,h+8.,Porcelain},{257.,h+14.,Edge},{218.,h+13.,Seal},{206.,h+7.,Edge},{193.,h-5.,Edge}},168);
        ring({{246.,h-52.,Edge},{252.,h-53.,HardSteel},{269.,h-49.,Porcelain},
             {268.,h-42.,Primer},{260.,h-38.,HardSteel},{246.,h-44.,Edge},{246.,h-52.,Edge}},168);
        for(int i=0;i<6;i++){
            const double a=(i+.5)*tau()/6.;
            auto c=[&](double r,double v,double j=0.){return pos(a,r,v)+tangent(a)*j;};
            auto u=tangent(a);
            loft(u,V,{{c(54.,99.),40.,57.,Primer},{c(97.,115.),27.,27.,HardSteel},
                 {c(159.,159.),18.,19.,Edge},{c(194.,175.),35.,25.,Primer},{c(226.,178.),37.,22.,Edge}});
            for(double s:{-1.,1.}){
                loft(u,V,{{c(45.,242.,12.*s),13.,19.,Edge},{c(115.,211.,20.*s),7.,9.,Primer},
                    {c(206.,178.,43.*s),16.,16.,HardSteel}});
                loft(u,V,{{c(68.,22.,13.*s),26.,31.,Edge},{c(115.,48.,26.*s),18.,23.,Primer},
                    {c(169.,61.,38.*s),11.,13.,HardSteel},{c(245.,131.,42.*s),22.,13.,Edge}});
                // Around lock 01 the upper flange is the roof of a single long room.
            }
        }
        for(int j=0;j<24;j++){
            const double b=j*tau()/24.,w=.127;
            V3 u=tangent(b),d=radial(b);
            loft(u,d,{{pos(b,264.,118.),25.,22.,Edge},{pos(b,261.,135.),24.,27.,Primer},
                 {pos(b,240.,162.),16.,31.,Edge},{pos(b,236.,184.),17.,33.,HardSteel},{pos(b,230.,196.),10.,15.,Edge}});
            if(j%6!=2&&j%6!=3){
                sweep({{219.,161.,Primer},{219.,139.,HardSteel},{238.,113.,Primer},
                    {267.,112.,Edge},{278.,123.,Porcelain},{274.,135.,Glass},
                    {273.,158.,HardSteel},{265.,169.,Primer},{219.,161.,Seal}},b-w,b+w,7);
                sweep({{216.,166.,Primer},{201.,190.,Porcelain},{210.,198.,Edge},
                      {264.,198.,Primer},{283.,182.,Edge},{281.,163.,Primer},
                      {260.,160.,Edge},{216.,166.,Seal}},b-w,b+w,7);
            }
        }
    }
    // The elevation drives share the outside of the tube. The inner
    // wall stays smooth. Each tie descends into an actual bearing shoe.
    void spider(){
        ring({{31.,-519.,Edge},{38.,-497.,Primer},{36.,-443.,Edge},{25.,-438.,Seal},
            {22.,-511.,Seal},{31.,-519.,Edge}},72);
        for(double z:{-453.,-478.,-499.,-514.}){
            belt(Primer,36.,z,7.,5.,0.,tau(),64,false);
        }
        for(int n=0;n<12;n++){
            double a=tau()*(n+.5)/12.;
            auto r=radial(a),u=tangent(a);
            auto p=[&](double d,double h,double x=0.){return pos(a,d,h)+u*x;};
            // Polished track runs inside two staggered forks.
            loft(u,V,{{p(52.,386.),13.,37.,Edge},{p(83.,408.),12.,35.,Primer},
               {p(132.,450.),10.,21.,Primer},{p(226.,507.),13.,15.,Edge}});
            for(double t:{-1.,1.}){
                V3 p0=p(71.,394.,t*3.),p1=p(200.,496.,t*6.);
                spun(Edge,p0,p1,2.2,1.8,10);
                spun(HardSteel,p(63.,397.,t*4.),p(143.,476.,t*27.),1.6,1.8,9);
                spun(HardSteel,p(140.,462.,t*5.),p(204.,494.,t*42.),2.2,1.8,9);
                if(n%2==0){
                    hull(Edge,p(32.,-131.,15.*t),p(59.,-214.,15.*t),r,17.,19.,13.,13.,.32);
                    hull(Primer,p(59.,-196.,t*15.),p(66.,-249.,t*12.),u,14.,15.,14.,12.,.28);
                }
            }
            // Outer cast spar and its circumferential box header.
            loft(u,V,{{p(103.,427.),9.,17.,Primer},{p(188.,477.),9.,15.,Edge},
                    {p(223.,501.),15.,11.,HardSteel},{p(242.,524.),11.,10.,Primer}});
            for(int j=0;j<6;j++){
                double h=240.+j*28.;
                V3 q=p(49.,h,-4.);
                hull(Seal,q,q+r*4.,V,11.,8.,11.,8.);
                hull(j==4?Mark:Edge,q+r*2.,q+r*6.,V,9.,6.,9.,6.);
            }
            // Ablative ribs pull the service duct down behind the secondary mirror.
            loft(u,r,{{p(32.,-449.),6.,11.,Edge},{p(42.,-430.),7.,14.,Primer},
                {p(48.,-385.),8.,14.,HardSteel},{p(50.,-267.),15.,17.,Edge}});
            for(int j=0;j<7;j++){
                V3 q=p(52.,-393.+j*18.);
                hull((n+j)%7==5?Mark:Edge,q-r*4.,q+r,tangent(a),9.,16.,8.,15.);
            }
        }
        for(auto z:{-430.,-398.,-354.,-311.,-279.,-261.}){
            belt(Edge,z<=-398?40.:49.,z,10.,6.,0.,tau(),72,false);
        }
        for(int i=0;i<3;i++){
            double a=tau()*(i+.5)/3.;
            auto d=radial(a),u=tangent(a);
            for(double t:{-1.,1.}){
                auto start=pos(a,201.,507.)+u*18.*t;
                auto end=pos(a,25.,640.)+u*6.*t;
                spun(Edge,start,end,2.4,1.4,8);
                for(int j=0;j<5;j++){
                    double n=.1+j*.19;
                    V3 center=start+(end-start)*n;
                    hull(Primer,center,pos(a,149.-n*120.,493.+n*147.),u,1.6,2.1,2.,2.2);
                }
            }
            panel(Mark,pos(a,35.,641.),u,V,d,12.,6.,3.);
        }
        for(int i=0;i<36;i++){
            double a=tau()*i/36.,b=tau()*(i+1)/36.;
            sweep({{225.,511.,Primer},{231.,504.,Edge},{245.,506.,Porcelain},
              {255.,515.,Primer},{255.,523.,Edge},{244.,528.,HardSteel},{225.,511.,Edge}},a+.001,b-.001,5);
            strip((i%3)?HardSteel:Lamp,255.4,519.,3.,a+.012,b-.012,4);
            auto p=[&](double r,double h){return pos(a,r,h);};
            hull(Edge,p(98.,443.),p(158.,467.),tangent(a),4.,10.,5.,11.);
            hull(HardSteel,p(158.,467.),p(229.,509.),tangent(a),5.,11.,6.,10.);
        }
        belt(Seal,185.,485.,7.,11.,0.,tau(),144,false);
        belt(Primer,182.,481.,9.,6.,0.,tau(),144,false);
    }
    // Stowage, thermal routing and exposed quadrant maintenance galleries.
    void streets(){
        const double h=177.;
        for(int j=0;j<24;j++){
            const double a=j*tau()/24.;
            for(double s:{-1.,1.}){
                V3 u=tangent(a)*s,r=radial(a);
                auto p=[&](double d,double z,double m=0.){return pos(a,d,z)+u*m;};
                if(j%6==2||j%6==3){
                    // The elevator spine is visible through the pair of open sectors.
                    loft(tangent(a),r,{{p(265.,119.,4.),6.,8.,Primer},{p(274.,155.,8.),4.,7.,Edge},
                         {p(267.,181.,24.),7.,6.,Edge}});
                    hull(Edge,p(253.,133.,34.),p(241.,171.,4.),r,3.,5.,3.,6.);
                    continue;
                }
                loft(tangent(a),r,{{p(257.,107.,25.),5.,15.,HardSteel},{p(274.,121.,30.),5.,12.,Primer},
                        {p(274.,168.,30.),6.,14.,HardSteel},{p(263.,182.,27.),6.,15.,Primer}});
                auto C=p(262.,132.,23.);
                spun(Edge,C-V*12.,C+V*42.,5.,5.,10);
                hull(Edge,p(256.,114.,16.),p(276.,136.,25.),r,16.,8.,10.,8.);
                for(int q=0;q<3;q++){
                    V3 w=p(232.,200.,6.+q*9.);
                    hull(q==0?Edge:Primer,w-V*3.,w+V*4.,r,23.,8.,20.,7.);
                    panel(Seal,w+V*4.4,r,u,V,14.,5.,1.,.55,0.);
                }
            }
            if(j%6==2||j%6==3)continue;
            double low=a-.1,hi=a+.1;
            for(int n=0;n<3;n++){
                double z=138.+n*7.6;
                belt(Seal,274.,z,2.,7.,low,hi,6);
                belt(Edge,275.,z+3.,3.,1.9,low,hi,6);
                for(int k=0;k<16;k++){
                    double v=low+.0125*k;
                    int seed=(k*13+n*3+j*17+j*n)%43;
                    strip(seed<18?Glass:seed<26?Lamp:seed<38?Frost:Seal,
                          275.4,z,3.,v+.00064,v+.01183,1);
                }
            }
            sweep({{269.,163.,HardSteel},{277.,161.,Primer},{285.,166.,Edge},
                  {285.,182.,(j%6==1)?Mark:HardSteel},{279.,188.,Porcelain},
                  {272.,189.,Edge},{269.,163.,HardSteel}},low,hi,6);
            for(int k=0;k<9;k++){
                double b=low+k*.022;
                belt(Edge,285.,174.,5.,10.,b,b+.018,1);
            }
            if(j%3==0)strip(Frost,286.,182.5,2.2,low,hi,6);
            // Under the eaves, scale is legible all the way down to individual
            // deck levels. Bays on the dark side are not all occupied.
            for(int k=-2;k<=2;k++){
                double x=a+k*.043;
                sweep({{221.,144.,Edge},{239.,114.,Edge},{264.,111.,Primer},{259.,101.,k==2?Edge:Porcelain},
                      {235.,103.,Primer},{218.,131.,Edge},{221.,144.,Edge}},x-.018,x+.018,2);
                panel(HardSteel,pos(x,247.,101.),tangent(x),radial(x),-V,7.,15.,6.,1.1);
            }
        }
        for(int j=0;j<64;j++){
            double a=j*tau()/64.,b=a+.091;
            // Compression rings and the window reveals on the central tower.
            for(double z:{-119.,-79.,-34.,21.,77.,106.}){
                double offset=0.;
                if(z<-100.||z>90.)offset=1.;
                strip(Seal,120.3,z+5.,9.,a,b,4);
                for(int k=0;k<3;k++){
                    double v=a+.03*k;
                    strip((j*13+k)%11>=7?Glass:offset>.5?Lamp:Frost,120.65,z+4.5,3.8,v+.002,v+.028,1);
                }
                strip(Edge,120.2,z+10.,2.,a,b,3);
            }
        }
    }
    void science(){O=O+V*49.;mainAxis();azimuth();spider();streets();O=O-V*49.;}
    void build(){science();wing();hubCity();}
};
