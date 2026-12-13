// The high-side terminal, on the route from the civic ring down to the refit docks.
// All lengths are in metres. The first 124 metres of the port arm end in a splice
// shared with the author of the open drydock. The corridor never crosses a fairway.
struct DawnMoorings : DawnPort {
    explicit DawnMoorings(Metal& Body):DawnPort(Body){}
    const V3 Float{193.,133.,-44.};
    const V3 Atrium{156.,196.,71.};
    const V3 Altar{8.,74.,-15.};
    // Tied off at the pilot's berth, slotted for the light rails at y +/- 28.
    void roots(int d){
        V3 Out=Y*d, O=Out*23.;
        auto at=[&](double u,double v,double w){return O+X*u+Out*v+Z*w;};
        for(double dir:{-1.,1.}){
            double x=dir*29.+2.;
            hull(HardSteel,at(x,0.,0.),at(x,6.,0.),X,22.,15.,20.,12.);
            hull(Edge,at(x,5.,0.),at(x,17.,0.),X,19.,13.,11.7,9.2,.24,Seal);
            panel(Primer,at(x,11.,5.61),X,Out,Z,12.,8.,1.67,1.13,.21);
            for(double side:{-1.,1.}){
                V3 A=at(x+7.5*side,4.,0.),B=at(5.+dir*9.+2.5*side,51.,-14.);
                carrier(A,B,1.35,6);
                V3 Top=at(x+8.*side,3.,6.);
                spun(Primer,Top,B+X*2.*side,1.36,.72,10);
                brace(Edge,Top,at(x+7.14*side,8.,2.),1.12);
            }
            gallery(at(x,16.,0.),at(7.+dir*9.,51.,-14.),3.32,6);
            brace(Primer,at(x,4.,-5.5),at(7.+dir*11.,51.,-19.),1.76);
        }
        V3 a=at(6.,51.,-15.);
        hull(HardSteel,a-19.*X,a+19.*X,Out,24.,22.,24.,22.);
        for(int i=0;i<5;i++){
            V3 b=a-X*(14.-7.*i);
            hull(i==2?Mark:Primer,b-3.2*X,b+3.2*X,Out,25.,23.,25.,23.,.17);
            if(i!=2)cistern(b+Z*12.,Out,2.94,14.2,i==1?Edge:Porcelain);
        }
        carrier(a+X*16.,at(58.,58.,-12.),4.42,6);
        V3 pivot=at(61.,60.,-11.);
        hub(pivot,Z,13.4,27.7,3);
        gallery(a-X*14.,a-X*65.,6.2,7);
        V3 after=a-X*81.;
        spun(Edge,after-X*15.,after+X*18.,12.,12.,12);
        hull(Primer,after-X*24.,after+X*13.,Out,27.,31.,33.,29.);
        hub(after-X*20.,X,14.,22.,3);
        // The offset is intentional. Rolling stock comes in under the pilot's berth.
        V3 Keel=V3(-42.,0.,-32.);
        artery(after,Keel,6.18,9);
        carrier(after-Z*8.,Keel-Z*9.,2.76,8);
        if(d<0){
            V3 Dock{124.,-86.,0.};
            carrier(pivot-X*3.-Z*4.,Dock-X*3.-Z*2.1,4.2,7);
            gallery(pivot+Z*6.,Dock-X*4.+Z*3.,3.34,8);
            hull(HardSteel,Dock-X*12.,Dock-X*4.,Y,15.,12.,19.4,15.4);
            hull(Primer,Dock-X*4.,Dock-X*1.2,Y,19.4,15.4,18.5,14.6);
            hull(Edge,Dock-X*1.2,Dock,Y,18.,14.,18.,14.,2./14.);
        }else{
            V3 Lower=Float-Z*4.;
            artery(pivot,Float,6.6,13);
            carrier(pivot-Y*9.-Z*3.,Lower-Y*12.,2.88,11);
            carrier(pivot+Y*8.-Z*3.,Lower+Y*12.,2.88,11);
            carrier(pivot+Z*7.,Atrium-Y*8.-X*22.-Z*19.,3.75,12);
            gallery(pivot+Z*10.,Atrium-Y*10.-X*17.-Z*14.,4.53,17);
        }
    }
    void viaduct(){
        V3 H=C-Axis*128.;
        V3 A=Float;
        V3 D=(H-A).GetSafeNormal(), U=perp(D,Y), V=D^U;
        double run=V3::Distance(A,H);
        hub(H,Axis,22.5,31.,3);
        hub(A,Z,21.4,39.,4);
        artery(A,H,8.3,29);
        for(double s:{-1.,1.}){
            carrier(A+U*s*12.,H+U*s*12.,3.6,28);
            for(int i=0;i<14;i++){
                V3 Q=A+D*(run*(i+.53)/14.);
                V3 Outer=Q+U*s*15.;
                hull(HardSteel,Q,Outer,V,20.,6.7,12.05,5.25);
                if(i%3==1){
                    cistern(Outer+U*s*4.39,D,4.6,17.6,i==1?Mark:Porcelain);
                    brace(Edge,Outer+V*5.,Outer-V*5.,2.49);
                }else{
                    panel(Primer,Outer+U*s*2.,D,V,U*s,7.45,10.41,2.94,.619,.256);
                    panel((i+int(s))%4==1?Lamp:Edge,Outer+U*s*2.365,D,V,U*s,5.92,2.3,.59);
                }
            }
        }
        V3 Foot=A+Z*14.,Cap=Atrium-Z*23.;
        carrier(Foot+X*10.,Cap+X*15.,4.7,9);
        carrier(Foot-X*10.,Cap-X*15.,4.7,9);
        gallery(Foot,Cap,8.4,12);
        const V3 Mast=(Cap-Foot).GetSafeNormal();
        for(int i=0;i<5;i++){
            V3 collar=Foot+(Cap-Foot)*((i+.4)/5.);
            hull(i==3?Mark:HardSteel,collar-Mast*2.7,collar+Mast*2.7,X,35.,22.,32.4,21.9,.195,Edge);
            for(double s:{-1.,1.})brace(Edge,collar+X*s*12.-Y*9.,collar+X*s*12.+Y*9.,1.63);
        }
        V3 Aft=V3(-43.,0.,-32.);
        hull(Edge,Aft+Z*11.,Aft-Z*11.,Y,27.,29.,36.,38.);
        hub(Aft-Z*16.,Z,19.,29.,3);
        // Counter-mass: the reservoir farm lives below the workshops and their truss.
        V3 Water=Aft-X*54.-Z*98.;
        gallery(Aft-Z*30.,Water+Z*13.,6.2,8,false);
        hub(Water,(Aft-Water).GetSafeNormal(),26.,23.,2);
        for(int i=0;i<8;i++){
            double t=i*UE_PI*.25;
            V3 R=X*FMath::Cos(t)+Y*FMath::Sin(t);
            V3 P=Water+R*39.;
            hull(Primer,Water+R*14.,P,Z,14.,12.,9.,9.);
            cistern(P,Z,10.34,53.9,i%2?Primer:Edge);
            brace(Edge,P+Z*14.,Aft-Z*21.,1.9);
            spun(Seal,P-Z*33.,P-Z*37.,4.,3.,9);
            spun(Primer,P-Z*37.,Water-Z*19.,2.13,2.13,8);
        }
    }
    // A broad, continuous glazed arc. Storey lines wrap around the outside of the
    // change of level. Pairs of inclined ribs connect the galleries at every joint.
    void balcony(){
        const V3 O=Atrium+V3(12.,-138.,-40.);
        auto radialArm=[&](double a){return X*FMath::Sin(a)+Y*(FMath::Cos(a)*.845)+Z*(FMath::Cos(a)*.535);};
        const V3 N=V3(0.,-.535,.845).GetSafeNormal();
        auto at=[&](double a,double r,double h){return O+r*radialArm(a)+N*h;};
        const double delta=2.18/40.;
        for(int i=0;i<40;i++){
            double a=-1.09+delta*i,b=a+delta,m=(a+b)*.5;
            V3 R=radialArm(m), T=(radialArm(b)-radialArm(a)).GetSafeNormal();
            auto strip=[&](int mat,double r1,double h1,double r2,double h2,V3 normal){
                skin(mat,at(a,r1,h1),at(b,r1,h1),at(b,r2,h2),at(a,r2,h2),normal);
            };
            strip(HardSteel,165.,0.,169.,-6.,-R-N);
            strip(Primer,169.,-6.,183.,-6.,-N);
            strip(Edge,183.,-6.,189.,0.,R-N);
            strip(Primer,189.,0.,189.,18.,R);
            strip(Porcelain,189.,18.,181.,24.,R+N);
            strip(Edge,181.,24.,167.,24.,N);
            strip(Primer,167.,24.,159.,19.,N-R);
            strip(i%11==3?Mark:Primer,159.,19.,159.,16.9,-R);
            strip(Seal,159.,16.9,164.9,15.5,-R-N*3.);
            strip(HardSteel,164.9,15.5,164.9,6.45,-R);
            strip(Edge,164.9,6.45,160.,6.45,N);
            strip(i%5==2?Porcelain:Primer,160.,6.45,160.,4.,-R);
            strip(Edge,160.,4.,165.,0.,-R-N);
            for(int tier=0;tier<2;tier++){
                double y=8.+4.15*tier;
                V3 P=at(m,164.20,y);
                for(int h=-1;h<2;h++){
                    const int light=(i*3+tier+h+4)%19;
                    panel(light==1||light==5?Lamp:light<9?Glass:light==11?Seal:Frost,
                          P+T*h*2.84,T,N,-R,2.65,1.91,1.26,.147,0.);
                }
                hull(Edge,at(a,163.5,y+1.56),at(b,163.5,y+1.56),N,.6,2.27,.6,2.27);
            }
            V3 Foot=at(a,159.,4.9),Top=at(a,158.,17.25);
            brace(Edge,Foot,Top,.86);
            if(i%4==0){
                hull(HardSteel,Foot+R*6.-N*6.,Foot-R*4.,T,4.1,4.7,3.61,4.78);
                hull(Primer,Foot-R*4.-N*.41,Top-R*3.,T,3.35,4.,2.74,3.75,.18);
                hull(Edge,Top-R*3.,Top+R*9.+N*5.,T,3.52,4.51,3.49,4.69);
                panel(Mark,Foot-R*6.5+N*2.7,T,N,-R,2.63,5.1,1.39,.27);
                brace(Edge,at(a,184.,23.),at(a,169.,-.4),2.1);
                panel(Edge,at(m,173.,25.),T,R,N,8.9,13.15,1.85,.72,.19);
            }else {
                brace(HardSteel,at(a,164.,3.),at(b,165.,-1.),1.23);
                panel(HardSteel,at(m,172.,24.27),T,R,N,8.4,10.92,.59,.4);
            }
            if(i%2==0)spun(Edge,at(a,171.,-6.06),at(b+delta,171.,-6.06),1.,1.,8);
        }
        for(double s:{-1.,1.}){
            V3 T=at(1.09*s,174.,10.);
            hull(HardSteel,T-s*X*6.,T+s*X*5.,N,32.,34.,28.,32.);
            hull(Edge,T+s*X*4.6,T+s*X*8.,N,29.,32.,26.,26.,.22,Seal);
            spun(Primer,T+N*15.,T+N*25.,11.,7.34,14);
            spun(Edge,T+N*24.,T+N*44.,2.41,1.87,11);
            spun(Lamp,T+N*44.,T+N*45.,1.84,1.69,11);
        }
        // Keep the clear sky between the inhabited curve and the quay sides.
        carrier(at(.78,182.,1.),Float,4.9,14);
        gallery(at(.78,171.,-5.),Float+Y*6.,5.86,15);
        carrier(at(-.84,178.,-5.),Altar+Z*6.,4.9,12);
        gallery(at(-.84,170.,-4.),Altar+X*6.,5.52,12);
        for(double a:{-.06,.06}){
            hull(Edge,at(a,179.,0.),Atrium+X*(a*60.),X,11.,20.,16.,29.);
        }
    }
    void spindle(){
        hub(Atrium,Z,30.,48.72,5);
        spun(Primer,Atrium+Z*24.,Atrium+Z*47.,22.,17.,21);
        torus(Atrium+Z*38.,Z,12.,8.,3.8,36,Mark);
        V3 east=V3(275.,161.,31.);
        V3 west=V3(48.,140.,42.);
        V3 remote=V3(269.,218.,158.);
        V3 r=(east-Atrium).GetSafeNormal();
        gallery(Atrium+r*12.,east,10.,10);
        carrier(Atrium+Z*11.,east+Z*11.,4.45,11);
        carrier(Atrium-Z*11.,east-Z*11.,5.3,10);
        gallery(Atrium,west,8.5,11);
        carrier(west-Z*12.,Atrium-Z*11.,3.69,9);
        carrier(west+Z*13.,Atrium+Z*11.,4.3,9);
        // The heavier berths face the transfer curve on two different levels.
        auto berth=[&](int n,V3 root,V3 nose,V3 up,double k,bool open){
            V3 N=nose.GetSafeNormal(),top=perp(N,up),U=top^N;
            V3 heel=root-N*8.;
            hull(HardSteel,heel-N*5.,root+N*4.,U,31.*k,23.*k,43.*k,29.*k);
            hull(Edge,heel-N*6.,heel-N*5.,U,21.*k,18.*k,25.*k,19.*k);
            for(double sign:{-1.,1.}){
                V3 wall=root+U*22.*sign*k;
                carrier(heel+sign*U*12.*k,wall+sign*U*6.*k+N*31.*k,1.72*k,4);
                cistern(wall+U*6.4*sign*k+N*33.*k,N,3.22*k,24.5*k,n==1?Primer:Edge);
                brace(Edge,wall+N*31.*k,wall+N*32.*k+U*7.5*sign*k,2.52*k);
            }
            bay(root,N,top,k,n,open);
        };
        berth(0,east,V3(-.61,-.791,-.022),V3(.218,.03,.98),1.08,false);
        berth(1,west,V3(.28,-.88,.376),V3(.13,.07,.99),.838,true);
        // A smaller depot hangs beyond the central hall.
        V3 cusp=Atrium+Z*23.+X*9.;
        gallery(cusp,remote,4.6,16);
        carrier(cusp+X*6.,remote+X*6.,3.9,10);
        hub(remote,Y,17.,32.,3);
        for(int i=0;i<3;i++){
            V3 p=remote+V3(2.*i,3.*i-4.,(i-1)*10.74);
            V3 Q=p+V3(-14.,-11.,0.);
            V3 T=p+V3(43.,7.,0.);
            hull(Primer,Q,T,Y,14.,9.35,13.,9.35,.23);
            hull(Edge,T-X,T+4.*X,Y,14.,8.86,12.,7.95,.27,i==1?Mark:Seal);
            for(int x=0;x<6;x++){
                V3 v=Q+V3(6.+9.*x,9.*x*.313-6.46,0.);
                hull((x+i)%3?Edge:Porcelain,v-X*4.2-Y*1.28,v+X*4.23+Y*1.35,Z,7.11,3.44,7.11,3.44);
            }
        }
    }
    void build(){roots(-1);roots(1);viaduct();spindle();balcony();}
};
