// A concourse in free fall, high above the industrial moorings.
// Four service trunks, one continuous inhabited ribbon and two vacuum rails.
// Long runs use the same flight datum. Measurements in port metres throughout.
struct DawnPort : OrbitPier {
    explicit DawnPort(Metal& Body):OrbitPier(Body){}
    const V3 C{514.,89.,-9.};
    const V3 Axis=V3(-.441,.119,.891).GetSafeNormal();
    const V3 North=perp(Axis,Y);
    const V3 West=Axis^North;
    V3 radial(double a)const{return North*FMath::Cos(a)+West*FMath::Sin(a);}
    void skin(int slot,V3 A,V3 B,V3 D,V3 E,V3 Normal){
        W.Sections[slot].quad(A*100.,B*100.,D*100.,E*100.,Normal);
    }
    // A continuous, folded pressure wall. Four usable decks on the outer
    // glazing, two insulated decks on the inner wall and a service race below.
    void habitat(){
        struct FRun{ double R,H; int Finish; };
        static const FRun Section[]={
            {183.,-10.,Primer},{184.,-12.,Edge},{189.,-12.8,Primer},{193.5,-12.8,HardSteel},
            {194.,-11.,Edge},{199.,-11.,Primer},{200.5,-12.1,HardSteel},{204.5,-12.1,Edge},
            {205.5,-11.,Primer},{207.,-7.,Porcelain},{207.,-5.9,HardSteel},{205.7,-5.7,Seal},
            {205.7,5.8,HardSteel},{207.5,6.1,Porcelain},{207.5,7.4,Primer},{205.,11.1,Porcelain},
            {201.,12.,HardSteel},{198.,12.,Primer},{197.,11.,Primer},{193.,11.,Edge},
            {193.,12.,HardSteel},{186.,12.,Edge},{184.,11.,Porcelain},{182.,6.,HardSteel},
            {182.,5.5,Seal},{183.,5.,Seal},{183.,-3.5,Edge},{181.,-3.5,Primer},{181.,-7.,HardSteel}
        };
        constexpr int rim=int(sizeof(Section)/sizeof(Section[0]));
        constexpr int n=192;
        constexpr double step=2.*UE_PI/n;
        for(int j=0;j<n;j++){
            double a=j*step;
            V3 U=radial(a),V=radial(a+step),R=radial(a+step*.5),T=Axis^R;
            auto P=[&](V3 Q,double r,double h){return C+Q*r+Axis*h;};
            for(int k=0;k<rim;k++){
                auto L=Section[k],H=Section[(k+1)%rim];
                V3 N=R*(H.H-L.H)-Axis*(H.R-L.R);
                int coat=L.Finish;
                if(j%32<3&&coat==Porcelain)coat=Mark;
                if(j%16==7&&coat==Primer)coat=HardSteel;
                skin(coat,P(U,L.R,L.H),P(V,L.R,L.H),P(V,H.R,H.H),P(U,H.R,H.H),N.GetSafeNormal());
            }
            // Spandrels, sun vanes and occupied rooms. There is no repeating
            // sign texture; the gaps are the actual isolation bulkheads.
            for(int side:{0,1}){
                double sign=side==0?1.:-1., r=side==0?205.93:182.73;
                int floors=side==0?3:2;
                V3 K=P(R,r,0.);
                for(int q=0;q<floors;q++){
                    double h=3.56*(q-(floors-1)*.5);
                    V3 A=K+Axis*h;
                    for(int l=-1;l<2;l++){
                        int id=(j*613+q*337+l*97+113*side+7207)%41;
                        if(id<5||(j/9)%5==3&&q==0)continue;
                        V3 O=A+T*(l*r*step*.309);
                        V3 e=T*(r*step*(id==7?.065:.135));
                        V3 f=Axis*(id%7==1?.32:.683);
                        skin(id<12?Glass:id%7==3||j/19%2&&q==1?Lamp:Frost,O-e-f,O+e-f,O+e+f,O-e+f,R*sign);
                    }
                    if(q==0||j%4!=1)brace(Edge,P(U,r,h-1.31),P(V,r,h-1.31),.48);
                }
                if(j%3==0){
                    V3 hinge=P(U,r+sign*.5,0.);
                    brace(HardSteel,hinge-Axis*6.,hinge+Axis*6.4,.85);
                    if(j%12==0)panel(Primer,hinge+U*(sign*1.48),T,Axis,U*sign,3.8,13.68,1.83,.62,.17);
                }
            }
            if(j%4==0){
                V3 R2=radial(a+step*2.),T2=Axis^R2;
                double h=(j%12==0?1.11:.625);
                V3 O=P(R2,191.5,12.3+h);
                // Segmented micrometeoroid roof, cap rail in the recess.
                panel(j%20==4?HardSteel:Primer,O,T2,R2,Axis,23.1,10.1,2.42,.818,.35);
                panel(Seal,O+Axis*.15,T2,R2,Axis,14.31,5.2,.47,.335,.061);
                for(int f=-2;f<=2;f++){
                    brace(Edge,O+Axis*.32+R2*2.6+T2*(f*2.9),O+Axis*.32-R2*2.6+T2*(f*2.9),.38);
                }
                panel(j%24==8?Mark:Porcelain,P(R2,197.,-13.91),T2,R2,-Axis,23.1,9.32,3.61,1.44,.432);
                brace(HardSteel,P(R2,195.,-14.35)-T2*9.78,P(R2,195.,-14.35)+T2*9.78,1.12);
            }
            if(j%8==0){
                V3 E=P(U,208.,0.);
                hull(Primer,E-Axis*8.4,E+Axis*8.3,U,5.,2.46,4.73,2.63);
                for(int sign:{-1,1}){
                    V3 D=P(U,201.,12.9*sign);
                    hull(Edge,D-U*17.,D+U*7.,T,1.87,2.3,1.43,1.92);
                    brace(HardSteel,D+U*6.9,E+U*2.4+Axis*(sign*6.4),1.95);
                }
            }
        }
        torus(C-Axis*6.,Axis,167.7,4.45,4.95,192,HardSteel);
        torus(C-Axis*3.45,Axis,167.9,3.77,.46,192,Porcelain);
        torus(C-Axis*8.45,Axis,166.,6.8,1.3,192,Primer);
        torus(C-Axis*7.58,Axis,167.1,.82,.693,192,Edge);
        torus(C+Axis*3.1,Axis,216.4,2.44,1.84,192,Primer);
        for(int j=0;j<48;j++){
            double a=j*UE_PI/24.;
            V3 U=radial(a);
            hull(HardSteel,C+U*166.4-Axis*5.7,C+U*185.-Axis*5.7,Axis,3.7,2.,7.2,3.41);
            hull(Edge,C+U*202.+Axis*3.1,C+U*219.4+Axis*3.1,Axis,5.3,1.94,1.9,1.32);
            V3 Bed=C+U*168.6-Axis*6.;
            brace(Edge,Bed,C+radial(a+.054)*184.-Axis*.3,.987);
            brace(Primer,Bed,C+radial(a-.054)*184.-Axis*.3,1.11);
        }
    }
    void sector(double a,int number){
        V3 D=radial(a),T=Axis^D;
        auto P=[&](double r,double u=0.,double z=0.){return C+D*r+T*u+Axis*z;};
        V3 A=P(22.),B=P(191.);
        gallery(A,B,5.,14);
        for(int d:{-1,1}){
            V3 lower=P(19.,d*9.,-37.),mid=P(80.,d*7.,-10.);
            hull(Primer,lower,mid,T,14.,12.,6.8,6.2,.22,Edge);
            hull(Mark,lower,lower+(mid-lower)*.124,T,14.13,12.34,13.27,11.55,.2);
            hull(HardSteel,mid,P(172.,d*7.,-6.),T,6.12,5.3,3.3,3.42);
            brace(Porcelain,P(29.,d*8.,24.),P(167.,d*9.,-.3),2.46);
            for(int j=0;j<9;j++){
                V3 k=P(74.+12.*j,d*6.3,-5.);
                brace(Edge,k-T*(d*2.5),k+Axis*6.36+T*d*1.82,1.51);
                if(j%2==0)brace(Edge,k,P(86.+12.*j,d*7.,5.),1.04);
            }
            hull(Edge,P(160.,d*5.),P(185.,d*11.),T,6.,7.,12.,10.);
        }
        hull(Primer,P(153.),P(182.),T,20.,14.,33.77,18.66,.134,Seal);
        V3 Gate=P(170.,0.,9.2);
        panel(Edge,Gate,T,D,Axis,20.,15.,5.,2.5,.653);
        panel(number==2?Mark:Porcelain,Gate+Axis*.873,T,D,Axis,18.72,11.83,1.1,1.88,.5);
        for(int l=-1;l<=1;l++)panel(Seal,Gate+Axis*1.32+T*(l*5.41),T,D,Axis,3.85,7.63,1.7,.53);
    }
    // Tapered shaft and active transfer floor. The observation deck is glazed
    // between the broad flanges instead of being drawn over an opaque drum.
    void lantern(){
        auto centre=[&](double v){return C+Axis*v;};
        auto drum=[&](int mat,double z,double end,double r,double s){
            spun(mat,centre(z),centre(end),r,s,56);
        };
        drum(Primer,-147.,-112.,13.1,20.1);drum(Edge,-113.,-72.,20.,21.);
        drum(Primer,-73.,-18.,20.,32.2);drum(HardSteel,-20.,81.,26.,19.);
        for(int i=0;i<6;i++){
            const double z=-99.+7.1*i;
            double r=22.+.898*i;
            drum(i==1?Mark:Primer,z,z+3.37,r,r+.27);
            drum(Edge,z+3.33,z+4.1,r+.48,r+.48);
        }
        hub(centre(-12.),Axis,42.,50.,4);
        torus(centre(-46.),Axis,17.,14.5,4.1,80,Porcelain);
        hub(centre(42.),Axis,28.,42.,4);
        drum(Edge,57.,71.,22.1,20.);
        drum(Seal,70.,89.,20.,20.);
        drum(Primer,84.,94.,24.,23.89);
        drum(Porcelain,94.,98.,21.6,14.98);drum(HardSteel,97.,101.,11.,10.);
        torus(centre(70.),Axis,18.,15.,2.6,64,Porcelain);
        torus(centre(83.),Axis,17.,15.,2.2,64,Primer);
        for(int k=0;k<64;k++){
            double a=k*UE_PI/32.;
            V3 R=radial(a),T=Axis^R;
            auto P=[&](double h,double r){return centre(h)+R*r;};
            skin(k%13==1?Frost:k%3?Glass:Seal,P(71.,27.8)-T*1.39,P(71.,27.8)+T*1.39,
              P(82.,24.97)+T*1.25,P(82.,24.97)-T*1.25,R);
            if(k%4==0)brace(Edge,P(71.,29.),P(82.,26.),1.14);
            if(k%8==0){
                hull(Edge,P(-115.,18.),P(-40.,30.),T,2.98,2.97,6.67,5.81,.21);
                hull(Primer,P(8.,30.),P(34.,27.),T,7.,10.,5.,5.);
                V3 B=P(94.,18.);
                spun(Edge,B,B+Axis*24.1,.54,.43,7);
                if(k%16==0){
                    V3 Mast=P(94.,13.3);
                    spun(Primer,Mast,Mast+Axis*43.,1.74,.912,8);
                    spun(Lamp,Mast+Axis*43.,Mast+Axis*45.,1.1,.92,8);
                    brace(HardSteel,B+Axis*22.,Mast+Axis*14.,.7);
                }
            }
        }
        spun(HardSteel,centre(100.),centre(154.),5.8,3.98,16);
        spun(Primer,centre(152.),centre(205.),2.98,1.36,10,Porcelain);
        for(int i=0;i<9;i++){
            V3 Q=centre(119.+5.35*i);
            spun(i%3?Primer:Mark,Q,Q+Axis*3.31,6.39,5.16,14);
        }
        for(int i=0;i<4;i++){
            V3 R=radial(UE_PI*(.25+i*.5));
            V3 anchor=centre(104.)+R*9.;
            brace(Edge,anchor,centre(143.)+R*3.98,.827);
            brace(Primer,anchor,centre(94.)+R*14.1,1.12);
        }
    }
    void city(){
        habitat();lantern();
        int k=0;
        for(double a:{-.74,.74,1.894,-1.894})sector(a,k++);
    }
    void build(){city();}
};
