// Farwatch. A transfer arc with its floor perpendicular to the local radius.
// Geometry is evaluated in the real berth basis (metres). The same section is
// shared by the inner rail, open bays, set-back shutters and transfer corridor.
// Only the outer cap at a terminal station is sealed; the galleries are continuous.
struct TransferArc : OrbitPier{
    const double radius=246.;
    V3 centre, N,U,T;
    explicit TransferArc(Metal& m):OrbitPier(m){
        U=V3(-.58,.24,.778).GetSafeNormal();
        T=perp(U,{.21,-.96,.25});
        N=U^T;
        centre=V3(-16.,-60.,6.)+U*radius;
    }
    static double rad(double a){return a*(UE_PI/180.);}
    double degrees(double m)const{return m*(180./UE_PI)/radius;}
    V3 tangent(double a)const{return T*FMath::Cos(rad(a))+U*FMath::Sin(rad(a));}
    V3 outward(double a)const{return T*FMath::Sin(rad(a))-U*FMath::Cos(rad(a));}
    V3 P(double a,double v,double d)const{return centre+outward(a)*(radius+v)+N*d;}
    // v = across the decks, d = axial/front distance. Both measured from
    // the same reference rail. An entire circular slot has two adjacent courses.
    void skin(int m,double a,double b,double v,double d,double w,double f){
        V3 Q=outward((a+b)*.5)*(d-f)+N*(w-v);
        W.Sections[m].quad(P(a,v,d)*100.,P(b,v,d)*100.,P(b,w,f)*100.,P(a,w,f)*100.,Q);
    }
    void sill(int m,double a,double v,double d,double w,double f,double dir){
        W.Sections[m].quad(P(a,v,d)*100.,P(a,w,d)*100.,P(a,w,f)*100.,P(a,v,f)*100.,tangent(a)*dir);
    }
    void flange(int m,double a,double b,double v,double w,double d,double f){
        skin(m,a,b,v,d,v,f);
        skin(m,a,b,v,f,w,f);
        skin(m,a,b,w,f,w,d);
    }
    void insert(int m,double a,double b,double v,double w,double d,double f){
        flange(m,a,b,v,w,d,f);
        sill(m,a,v,d,w,f,-1.);
        sill(m,b,v,d,w,f,1.);
    }
    // Twelve continuous longitudinal folds in the main hull section.
    // Deep overhangs and the negative space under the pressure hull cast real shadows.
    void wrap(double a,double b,int j){
        skin(HardSteel,a,b,-21.,44.,-21.,31.);
        skin(Primer,a,b,-24.,48.,-21.,44.);
        skin(Edge,a,b,-26.,48.,-24.,48.);
        skin(HardSteel,a,b,-28.,44.6,-26.,48.);
        skin(HardSteel,a,b,-36.,44.,-28.,44.6);
        skin(Primer,a,b,-42.,35.,-36.,44.);
        skin(HardSteel,a,b,-42.,-34.,-42.,35.);
        skin(Edge,a,b,-32.,-50.,-42.,-34.);
        skin(HardSteel,a,b,17.,-50.,-32.,-50.);
        skin(Primer,a,b,35.,-42.,17.,-50.);
        skin(HardSteel,a,b,45.,-24.,35.,-42.);
        skin(Seal,a,b,45.,6.,45.,-24.);
        skin(Primer,a,b,39.,33.,45.,6.);
        skin(HardSteel,a,b,32.,39.,39.,33.);
        skin(Primer,a,b,22.,39.,32.,39.);
        skin(HardSteel,a,b,21.,31.,22.,39.);
        // Recessed undercroft. The opposing return surfaces cross the same seam.
        flange(HardSteel,a,b,20.89,24.,38.6,43.);
        flange(Edge,a,b,21.1,21.8,42.7,44.);
        flange(Edge,a,b,-21.3,-20.6,31.,42.);
        flange(HardSteel,a,b,30.,32.,38.,41.);
        // Observation gallery and service niches sunk under a continuous eave.
        double u=a+(b-a)*.029,t=b-(b-a)*.029;
        insert(j%7==0?Edge:Primer,u,t,-34.9,-29.,44.6,44.9);
        for(int window=0;window<4;window++){
            const double k=a+(window+.55)*(b-a)*.25;
            const double span=(b-a)*.093;
            const int lit=(11*j+window*5)%19;
            panel(lit<3?Lamp:lit<8?Frost:Glass,P(k,-32.36,45.24),tangent(k),-outward(k),N,
                   1.71,1.53,.54,.06,0.);
            if(j%4==1&&window==0)insert(Mark,k-span,k+span,-30.26,-29.73,44.92,45.31);
        }
        // Heat rejection and the outside transport guide. Pipe hangers are
        // fixed at section divisions. Window height never scales with the ring.
        for(double r:{-19.,-11.,-3.}){
            brace(r< -12.?Edge:Primer,P(a,46.,r),P(b,46.,r),2.68);
        }
        if(j%3==0){
            hull(HardSteel,P(a,44.,-26.),P(a,47.,9.),tangent(a),2.7,7.4,2.7,6.7);
            panel(Edge,P(a,50.1,-7.),N,tangent(a),outward(a),26.7,2.87,2.1,.3);
        }
        hull(j%4?Primer:Porcelain,P(u,41.,18.),P(t,41.,18.),N,20.7,4.3,20.7,4.3,.125);
        // Separate inboard transfer channel, tall offset flood vanes.
        panel(j%4==1?Primer:HardSteel,P((a+b)*.5,-43.,1.),N,tangent((a+b)*.5),
              -outward((a+b)*.5),62.,(b-a)*3.46,2.3,1.1);
        for(double z:{-22.,18.}){
            brace(Edge,P(a,-44.,z),P(b,-44.,z),2.63);
            if(j%3==0)panel(j%2?Lamp:Frost,P(a,-45.38,z),N,tangent(a),-outward(a),.63,4.84,.59,.16,0.);
        }
        // Rear trunk bay. Pulses of colour only at the load transfer hatches.
        panel(HardSteel,P(a,-4.,-50.74),tangent(a),outward(a),-N,(b-a)*4.17,36.,1.,1.2);
        panel(j%9==0?Mark:Primer,P(a,-1.,-51.48),tangent(a),outward(a),-N,(b-a)*4.,23.,.9,.5);
        for(double r:{-23.,11.})brace(Edge,P(a,r,-52.),P(b,r,-52.),4.83);
        if(j%2==0)panel(j%6==0?Lamp:Glass,P(a,-2.,-52.75),tangent(a),outward(a),-N,7.1,1.51,1.57,.17);
    }
    void berthing(double a,int idx,bool open,double span){
        // The round back of each freight room is cut into the termination
        // of the cargo track. The same plane closes the inner and outer hull.
        const double roof=-10.44,deck=10.77;
        const double x=a-2.*span,y=a+2.*span;
        const double stop=open?-32.:25.;
        for(int i=0;i<4;i++){
            const double u=x+span*i,b=u+span;
            skin(Primer,u,b,-21.,31.,roof,31.);
            skin(Seal,u,b,roof,31.,roof,stop);
            skin(HardSteel,u,b,roof,stop,deck,stop);
            skin(Edge,u,b,deck,stop,deck,31.);
            skin(Primer,u,b,deck,31.,21.,31.);
            flange(Edge,u,b,roof-1.,roof,31.,35.);
            flange(HardSteel,u,b,deck,deck+2.11,31.,36.);
            flange(Edge,u,b,deck-.12,deck+.16,31.,36.3);
            flange(Primer,u,b,-19.42,-15.06,31.,34.);
            flange(Seal,u,b,-18.67,-15.45,34.,34.12);
            for(int w=0;w<4;w++){
                const double f=u+span*(w+.5)/4.;
                panel((i*9+w+idx)%11<4?Lamp:Glass,P(f,-16.95,34.24),tangent(f),outward(f),N,
                      1.64,1.74,.42,.08);
            }
            if(open){
                for(int j=0;j<6;j++){
                    double dz=-27.+j*10.;
                    flange(HardSteel,u,b,roof,roof+.63,dz,dz+1.42);
                    if(i==1||i==2)panel(Frost,P((u+b)*.5,roof+.86,dz+.57),tangent((u+b)*.5),
                      N,outward((u+b)*.5),8.2,.64,.41,.04,.018);
                    panel(j%3?HardSteel:Seal,P((u+b)*.5,deck-.11,dz+.77),tangent((u+b)*.5),
                      N,-outward((u+b)*.5),span*4.39,9.9,.26,.1);
                }
            }
            // Segmented pressure shutter at the end of the pocket.
            for(int j=0;j<4;j++){
                const double v=roof+.12+j*5.18;
                insert((j+idx)%5==0?Primer:HardSteel,u+.023,b-.023,v,v+5.08,stop-.12,stop+.47);
                insert(Edge,u+.076,b-.076,v+4.61,v+4.84,stop+.32,stop+.57);
            }
            insert(HardSteel,u+.02,b-.02,14.,18.,30.72,33.);
            if(i==0||i==3)insert(Mark,u+.032,b-.032,14.,15.,32.99,33.21);
        }
        for(double dir:{-1.,1.}){
            double side=a+dir*span*2.;
            V3 S=tangent(side)*dir;
            sill(HardSteel,side,roof,stop,deck,31.,-dir);
            auto guide=[&](int m,double u,double v,double d,double w,double h,double l){
                panel(m,P(side,v,d)+S*u,S,outward(side),N,w,h,l,.14,.055);
            };
            guide(Edge,.9,.18,36.,2.55,23.,5.29);
            guide(HardSteel,.98,.12,36.26,1.8,22.38,.67);
            guide(open?Frost:Mark,1.1,-.31,36.54,.57,14.,.36);
            for(double d:{-1.,1.}){
                V3 foot=P(side,11.*d,31.);
                hull(Primer,foot,foot+N*6.4-S*1.4,S,7.,6.,4.,3.2,.28);
            }
            // Hold-back bar, unpowered stop lamps; no player instruction marks.
            brace(HardSteel,P(a,.24,stop)+S*.41-outward(a)*10.,
                    P(a,.24,stop)+S*.41+outward(a)*10.,.94);
            if(open){
                for(int k=0;k<6;k++){
                    double depth=-27.+k*10.;
                    panel(Primer,P(side,.2,depth)-S*.24,N,outward(side),-S,9.41,14.,.94,.34);
                    panel(k%3==0?Lamp:Edge,P(side,-3.,depth)-S*.6,N,outward(side),-S,7.65,.62,.73,.1);
                }
                brace(HardSteel,P(side,9.,27.)-S*4.,P(side,9.,-29.)-S*4.,1.2);
                brace(Edge,P(side,9.71,27.)-S*4.,P(side,9.71,-29.)-S*4.,.43);
            }
        }
    }
    void bank(double a,int idx,bool freight){
        const double span=2.2;
        const bool open=(idx%3)!=0;
        if(freight)berthing(a,idx,open,span);
        for(int j=-3;j<3;j++){
            int J=idx*6+j+3;
            double u=a+j*span,b=u+span,t=(u+b)*.5;
            wrap(u,b,J);
            if(freight&&j>=-2&&j<2)continue;
            skin(HardSteel,u,b,-21.,31.,21.,31.);
            if(freight){
                // Deep dividing noses hide the shared door rails between adjacent docks.
                V3 v=outward(t),q=P(t,0.,0.);
                hull(HardSteel,q+N*30.,q+N*43.,tangent(t),8.66,42.,6.9,34.,.23);
                panel(j%2?Primer:Edge,q+N*43.21,tangent(t),v,N,5.84,27.,.45,.74);
                for(int k=0;k<6;k++)
                    panel(k==0&&open?Lamp:HardSteel,P(t,-10.+4.*k,43.47),tangent(t),v,N,4.93,.68,.33,.12);
            }else{
                double l=(j==-3||j==2)?38.:35.;
                // Warm glazed maintenance bays interrupt the cooler freight cycle.
                insert(J%5==0?Edge:Primer,u+.03,b-.03,-20.,18.9,30.84,l);
                if(j==-3||j==2){
                    insert(HardSteel,u+.07,b-.07,-18.,16.,l-.32,l+.24);
                    insert(Primer,u+.12,b-.12,-15.,13.,l+.1,l+1.6);
                }else{
                    for(int k=-1;k<=1;k++){
                        const double v=k*11.-1.;
                        insert(Seal,u+.03,b-.03,v-2.4,v+2.7,l-.21,l+.13);
                        for(int s=0;s<4;s++){
                            const double p=u+(s+.5)*.25*span;
                            const int n=(J*13+k*6+s*7)%21;
                            panel(n<6?Lamp:n<11?Frost:Glass,P(p,v,l+.19),tangent(p),outward(p),N,
                                  1.88,2.57,.4,.09,.035);
                        }
                        insert(Edge,u+.02,b-.02,v-4.19,v-3.7,l-.14,l+2.58);
                    }
                }
            }
        }
    }
    // Vierendeel service span on the inner rim. Work cars run between a pair
    // of counter-rails. One structural break is occupied by the mast terminal.
    void running(double a,int j){
        constexpr double s=2.2;
        const double b=a+s,u=a+s*.5;
        auto R=outward(a);
        for(double d:{-15.,10.}){
            brace(HardSteel,P(a,-59.,d),P(b,-59.,d),3.9);
            brace(Edge,P(a,-62.,d),P(b,-62.,d),2.5);
            if(j%3==0){
                hull(Primer,P(a,-42.,d),P(a,-60.,d),tangent(a),5.,7.,3.8,5.);
                brace(Edge,P(a,-60.,d),P(a+2.*s,-42.,d),1.98);
            }
        }
        if(j%3==0)brace(Primer,P(a,-59.,12.),P(a,-59.,-17.),2.3);
        skin(HardSteel,a,b,-59.,9.,-59.,-14.);
        if(j%11<3){
            panel(Seal,P(u,-61.,-2.),N,tangent(u),-outward(u),21.,6.93,2.5,.47);
            panel(Primer,P(u,-61.24,-2.),N,tangent(u),-outward(u),18.,6.25,1.,.47);
            if(j%11==0)
                panel(Frost,P(u,-61.48,-5.),N,tangent(u),-outward(u),.82,4.11,.29,.08);
        }
        if(j%9==4){
            V3 dir=tangent(a);
            hull(HardSteel,P(a,-60.,10.),P(a,-67.,19.),dir,5.,8.,4.,5.);
            brace(Edge,P(a,-66.,20.),P(a,-61.,28.),1.3);
            panel(Lamp,P(a,-61.,28.6),dir,R,N,2.45,.81,.73,.12,.06);
        }
    }
    void endBaffle(double a,double hand){
        for(int j=0;j<3;j++){
            double v=j*24.-34.;
            sill(Primer,a,v,-37.,v+24.,29.,hand);
        }
        V3 D=tangent(a)*hand,Q=P(a,0.,0.),R=outward(a);
        hull(HardSteel,Q-D*2.,Q+D*8.,N,94.,84.,87.,72.,.27,Edge);
        hull(Primer,Q+D*7.,Q+D*12.,N,83.,69.,79.,62.,.21,HardSteel);
        for(int i=-2;i<=2;i++){
            V3 mid=Q+D*12.+N*(i*12.);
            panel(i==1?Porcelain:Primer,mid+D*.79,N,R,D,11.73,50.,1.71,1.91);
            for(int j=-1;j<2;j++)panel(Edge,mid+D*1.27+R*j*12.,N,R,D,9.11,9.,.76,.98);
        }
        V3 q=P(a,-42.,0.);
        hull(HardSteel,q+D*1.,P(a,-62.,0.),N,44.,11.,38.,9.);
    }
    // The axial terminal is not a wheel spoke. It houses the protected
    // comms relay. Feedthroughs and shadow gaps separate occupied decks.
    void relayDrum(){
        V3 H=centre-N*29.;
        hub(H,N,40.,115.,6);
        torus(H+N*45.,N,47.,5.9,12.,52,Edge);
        torus(H+N*51.,N,49.,3.,4.,52,Primer);
        torus(H-N*46.,N,44.,8.,11.,52,Primer);
        for(int j=0;j<10;j++){
            V3 K=outward(j*36.);
            V3 P0=H+K*35.+N*51.,P1=H+K*49.+N*51.;
            hull(Primer,P0,P1,N,15.,11.,9.,6.,.21);
            if(j%2==0)brace(Edge,H+K*37.-N*29.,P1,3.91);
        }
        const V3 head=H+N*63.;
        spun(HardSteel,head-N*8.,head+N*24.,29.,21.,32);
        for(int i=0;i<4;i++){
            V3 q=head+N*(i*6.);
            const double radiusHere=30.-i*1.38;
            spun(i%2?Primer:Edge,q,q+N*4.,radiusHere,radiusHere-.52,36);
        }
        spun(Seal,head+N*24.,head+N*32.,19.,16.8,40);
        torus(head+N*31.,N,16.8,2.,3.,40,Edge);
        spun(HardSteel,head+N*32.,head+N*33.,14.,14.,40);
        spun(Glass,head+N*33.,head+N*34.,10.,9.8,40);
        for(double angle:{64.,122.,223.6}){
            V3 R=outward(angle),q=P(angle,-52.,-9.);
            V3 p=H+R*32.;
            V3 D=(q-p).GetSafeNormal(),cross=tangent(angle);
            V3 ortho=D^cross;
            artery(p,q,13.4,10);
            carrier(p-cross*19.,q-cross*5.,5.2,10);
            carrier(p+cross*19.,q+cross*5.,5.2,10);
            for(int k=0;k<5;k++){
                V3 u=p+D*k*(q-p).Size()*.2;
                brace(Edge,u-cross*17.,u+cross*17.,3.7);
            }
            hull(Primer,q-D*14.,q+D*14.,ortho,31.,15.,43.,36.);
        }
        // Exchange at the real service module. Avoid the line of sight of
        // the front transponders. The rake clears the engine-side exit.
        V3 g(-96.,121.,40.);
        artery(H+N*5.,g,7.5,8);
        hub(g-X*15.,X,17.,29.,3);
    }
    void transit(){
        // Load spreaders at the sprung end. The back of the dock is deliberately
        // empty so a manually flown ship can also depart through the inner gate.
        V3 head=P(2.2,0.,-5.);
        V3 axis=(head-V3(0.,-25.,9.)).GetSafeNormal();
        // A ruled transition from the horizontal loading hall to the radius.
        // Section width grows smoothly into the cheek of the arched tube.
        auto quay=[&](double f){
            V3 m=V3(-3.,-25.1,7.)*(1.-f)+head*f;
            V3 u=(X*(1.-f)+N*f).GetSafeNormal(),v=perp(u,Z*(1.-f)-outward(2.2)*f);
            double phase=f*f*(3.-2.*f);
            return ribbon(m,u,v,83.+phase*6.,31.+phase*44.,6.9+phase*11.);
        };
        auto l=quay(0.);
        W.Sections[HardSteel].cap(l,-axis,X);
        for(int j=0;j<12;j++){
            auto q=quay((j+1.)/12.);
            join((j%5==0)?HardSteel:j%3?Primer:Edge,l,q,
                  V3(-3.,-25.1,7.)*(1.-j/12.)+head*(j/12.));
            l=q;
        }
        W.Sections[HardSteel].cap(l,axis,N);
        // Loading deck cheek. Structural ribs frame the return.
        V3 end{36.6,-37.,7.};
        V3 link=P(4.,3.,43.);
        auto A=(link-end).GetSafeNormal(),V=perp(A,Z),D=A^V;
        if((D|X)<0.)D=-D;
        hull(HardSteel,end,link,V,28.,14.1,36.,24.,.19);
        for(int j=0;j<5;j++){
            double t=(j+.5)/5.;
            V3 a=end+(link-end)*t+D*(6.9+t*5.33);
            panel(Primer,a,A,V,D,(link-end).Size()*.198,20.+t*11.,1.27,.56);
            for(int k:{-1,1}){
                panel(Seal,a+D*.69+V*(5.*k),A,V,D,(link-end).Size()*.194,3.,1.52,.11);
                for(int i:{-1,1}){
                    V3 h=a+D*.91+V*(5.*k)+A*i*(link-end).Size()*.046;
                    panel((j+i+k)%3?Glass:Lamp,h,A,V,D,(link-end).Size()*.084,1.59,.38,.12,.035);
                }
            }
            for(double z:{-8.4,8.4})panel(Edge,a+D*2.17+V*z,A,V,D,(link-end).Size()*.204,.76,2.68,.18);
        }
        // The second terminal receives power and traffic from the mast and
        // service module. Nothing is routed through the open mouths.
        V3 R=P(292.6,0.,-1.);
        V3 foot{15.,170.,2.};
        hub(foot-Z*7.,Z,17.,39.,4);
        artery(R,foot,12.9,10);
        carrier(R+Z*14.,foot+Z*15.,4.68,10);
        V3 j{-96.,121.,40.};
        hull(Primer,R,j,Y,24.,28.,19.,15.,.19);
        artery(j,{-48.,104.,15.5},9.,4);
        gallery({-50.,103.,17.}, {-6.,78.,2.},8.,6);
        // Tapered truss below the pressure rooms.
        V3 a{15.,170.,-15.},b{15.,170.,-157.};
        for(int i=0;i<10;i++){
            double h=i*.1;
            V3 P0=a+(b-a)*h,P1=P0+(b-a)*.1;
            double w=16.-9.*h;
            for(int j0=0;j0<4;j0++){
                const auto t=j0*UE_PI*.5,s=t+UE_PI*.5;
                V3 n=X*FMath::Cos(t)+Y*FMath::Sin(t),r=X*FMath::Cos(s)+Y*FMath::Sin(s);
                brace(HardSteel,P0+n*w,P1+n*(w-.9),1.44);
                brace(Edge,P0+n*w,P0+r*w,.84);
                brace(Primer,P0+n*w,P1+r*(w-.9),.91);
            }
        }
    }
    void crest(){
        constexpr double start=2.2;
        constexpr double span=13.2;
        constexpr int blocks=22;
        int phase=0;
        for(int i=0;i<blocks;i++){
            const double a=start+i*span;
            bool on=(i<4||i==5||i==6||i==9||i==11||i==12||i==15||i==18||i==20);
            bank(a+span*.5,i,on);
            for(int j=0;j<6;j++)running(a+j*2.2,phase++);
        }
        endBaffle(start,-1.);
        endBaffle(start+blocks*span,1.);
        relayDrum();
        transit();
    }
};
