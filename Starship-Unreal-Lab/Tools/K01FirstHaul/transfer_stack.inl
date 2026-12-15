    // The berth blocks are independent cargo pressure zones. They seat on
    // the four axial trunks. The return gallery belongs to the berths.
    void pressureStack(){
        const V3 c=CentreLine;
        vessel(c-Z*239.,c+Z*171.,X,141.,3);
        for(double sign:{-1.,1.}){
            const auto f=Z*sign;
            auto mid=c+f*(sign>0.?142.:212.);
            yoke(mid-f*27.,mid+f*48.,151.);
        }
        for(int j=0;j<4;j++){
            const auto r=web(j*UE_PI*.5), t=Z^r;
            auto p=[&](double x,double y,double z){return c+r*x+t*y+Z*z;};
            // Cargo conveyors enter the wide end wall of the common
            // warehouse, the pressure locks are behind the narrow end.
            // Limit the lock radius to the space below the common collar.
            // The old bearing rail was visible outside the pressure skin.
            vessel(p(77.,0.,0.),p(208.,0.,0.),t,57.,3);
            yoke(p(139.,0.,0.),p(190.,0.,0.),59.);
            // A shallow structural spreader beds onto the rear wall before
            // the first row of removable roof panels. No strut eclipses a lid.
            loft(t,Z,{{p(141.,0.,30.),97.,65.,Edge,.26},
                      {p(211.,0.,21.),187.,31.,Primer,.21},
                      {p(269.,0.,18.),239.,29.,Edge,.17}});
            // Lower load paths follow the two terminal division walls.
            // The root is on the service bearing rather than on empty space.
            for(double f:{-1.,1.}){
                auto point=[&](double x,double y,double z){return p(x,y*f,z);};
                loft(t,Z,{{point(123.,23.,-245.),49.,63.,HardSteel,.32},
                          {point(171.,29.,-219.),59.,74.,Edge,.286},
                          {point(223.,34.,-176.),52.,67.,Primer,.303},
                          {point(289.,42.,-110.),37.,45.,Primer,.22},
                          {point(313.,44.,-91.),31.,23.,Edge,.15},
                          {point(324.,44.,-82.),22.,13.,HardSteel,.12}});
            }
            // Common side cheeks return into a service bundle carried
            // under the rear sill, not a second featureless hangar box.
            for(double f:{-1.,1.}){
                V3 q=p(261.,f*118.,-26.);
                auto d=r*14.;
                hull(HardSteel,q-d,q+r*70.,t,33.,23.,18.,20.);
                for(int u=0;u<3;++u){
                    auto v=q-Z*(8.*u)+t*(u==1?6.:-7.);
                    spun(u==1?Primer:Edge,v-r*37.,v+r*78.,5.8,5.8,12);
                    for(double x:{-28.,3.,55.,72.})spun(HardSteel,v+r*x,v+r*(x+4.),7.,7.,12);
                }
                for(double x:{245.,313.,338.}){
                    auto v=p(x,f*116.,-34.);
                    hull(Primer,v+Z*19.,v-Z*16.,r,9.,30.,9.,26.);
                }
            }
        }
        // One transfer gallery ties the four pressurised piers together.
        // Keep the seating ring around the neck watertight even between
        // each pair of shoes. The last course beds into the return gallery.
        profile({{123.,-217.,HardSteel},{156.,-217.,Edge},{181.,-206.,Primer},
            {196.,-187.,Edge},{199.,-184.,HardSteel},{199.,-180.,Edge},
            {226.,-162.,Primer},{291.,-101.,Edge},{302.,-96.,HardSteel},
            {314.,-96.,Primer},{327.,-89.,HardSteel},{329.,-49.,Primer},{301.,-39.,Edge},
            {239.,-31.,Primer},{221.,-8.,Edge},{124.,-5.,HardSteel}},168);
        gallery(347.,-78.,30.,56,false);
        for(int j=0;j<4;j++)pierCorner(j*UE_PI*.5);
        orbitalNode();
    }
    // Haven. Occupied volume follows the docking adapters. Unpressurised
    // spars, coolant loops and power blankets are a separate load path.
    void vessel(V3 a,V3 b,V3 guide,double r,int type){
        const auto h=(b-a).GetSafeNormal(),u=perp(h,guide),v=h^u;
        const double L=(b-a).Size(),cap=FMath::Min(.41*r,L*.185);
        const int n=40;
        auto radial=[&](double phi){return u*FMath::Cos(phi)+v*FMath::Sin(phi);};
        auto band=[&](double d,double e,double r0,double r1,int m){
            spun(m,a+h*d,a+h*e,r*r0,r*r1,n);
        };
        band(0.,cap*.23,.53,.72,HardSteel);
        band(cap*.23,cap*.77,.72,.946,Primer);
        band(cap*.77,cap,.946,.985,Edge);
        band(cap,L-cap,.985,.985,HardSteel);
        band(L-cap,L-cap*.77,.985,.946,Edge);
        band(L-cap*.77,L-cap*.23,.946,.72,Primer);
        band(L-cap*.23,L,.72,.53,HardSteel);
        const int rows=L>3.0*r?4:2;
        const double bay=(L-2.*cap)/rows;
        // Identical curved thermal-panel strips, split only by the ribs and
        // the service rails. Returns at the ends disappear under both hoops.
        auto strip=[&](int m,double d,double e,double phi,double psi,double rad){
            V3 i=radial(phi)*(rad*r),j=radial(psi)*(rad*r);
            W.Sections[m].quad((a+i+h*d)*100.,(a+j+h*d)*100.,(a+j+h*e)*100.,
                                (a+i+h*e)*100.,i+j);
        };
        for(int k=0;k<n;k++){
            double q=tau()*(k+.5)/n,p=tau()*(k+1.5)/n;
            for(int j=0;j<rows;j++){
                int style=type==2?Primer:(k+1)%10==0?Edge:Porcelain;
                if(type==3)style=(k%5==4||j==2)?Edge:Primer;
                auto z=cap+bay*j;
                strip(style,z+.006*r,z+bay-.006*r,q+.002,p-.002,.997);
                if(type==1&&k%10>1&&k%10<8&&j+1==rows){
                    double y=z+bay*.5;
                    strip(Seal,y-r*.046,y+r*.046,q+.001,p-.001,1.);
                    for(int i=0;i<3;i++){
                        double m=q+(p-q)*(.082+.303*i);
                        strip((k*13+i*7)%9<4?Glass:Lamp,y-r*.021,y+r*.021,m,m+.032,1.004);
                    }
                }
            }
        }
        for(int i=0;i<=rows;++i){
            double d=cap+bay*i;
            double w=(i==0||i==rows?.031:.012)*r;
            band(d-w,d-.52*w,.982,1.011,Primer);
            band(d-.52*w,d+w*.52,1.011,1.011,i==0&&type==3?Mark:Edge);
            band(d+.52*w,d+w,1.011,.982,Primer);
        }
        for(int j=0;j<4;++j){
            auto n0=radial(tau()*j*.25),t=h^n0;
            auto q=a+n0*r*.989;
            hull(HardSteel,q+h*cap*.74,q+h*(L-cap*.74),t,r*.204,r*.092,r*.204,r*.092);
            for(double s:{-.05,.05}){
                auto o=q+t*(s*r)+n0*(r*.039);
                spun(type==2?Edge:Primer,o+h*cap,o+h*(L-cap),r*.024,r*.024,8);
            }
            for(int i=0;i<=rows;++i){
                auto o=q+h*(cap+i*bay)+n0*(.077*r);
                panel(Edge,o,t,h,n0,r*.249,r*.059,r*.115,r*.015,r*.01);
            }
        }
    }
    // A short bolted vestibule at either end of a pressure vessel.
    void adapter(V3 c,V3 d,double r){
        auto h=d.GetSafeNormal();
        auto u=right(h),v=h^u;
        auto band=[&](double a,double b,double x,double y,int m,int cap=-1){
            spun(m,c+h*(a*r),c+h*(b*r),x*r,y*r,32,cap);
        };
        band(-.6,.42,.68,.68,HardSteel);
        band(-.37,-.24,.79,.81,Edge);
        band(-.30,.04,.73,.71,Primer);
        band(-.02,.26,.75,.75,Seal);
        band(.16,.39,.795,.795,Porcelain);
        band(.35,.45,.84,.82,Edge,HardSteel);
        band(.43,.464,.721,.70,Seal);
        band(.45,.48,.48,.48,Primer,HardSteel);
        for(int i=0;i<16;++i){
            double a=tau()*i/16.;
            auto p=u*FMath::Cos(a)+v*FMath::Sin(a);
            auto b=c+p*(r*.74);
            hull(i%4?Primer:Mark,b-h*r*.22,b+h*r*.325,p,r*.195,r*.14,r*.19,r*.16);
        }
    }
    void orbitalNode(){
        auto p=[&](double x,double y,double z){return CentreLine+X*x+Y*y+Z*z;};
        // Short radial transfer hub and the long service axis. External
        // couplings are oriented into unoccupied space in all three axes.
        vessel(p(0,0,134),p(0,0,482),X,166.,1);
        // A flared four-way node replaces the plain stem above the hall.
        profile({{273.,21.,Edge},{271.,43.,Primer},{267.,47.,Edge},{257.,48.,Primer},
                 {230.,56.,Primer},{208.,65.,Edge},{201.,68.,Primer},
                 {187.,77.,Primer},{175.,91.,Edge},{171.,99.,HardSteel},
                 {167.,103.,Porcelain},{163.,111.,Edge},{162.,116.,Primer},
                 {147.,120.,HardSteel},{143.,167.,Edge},{135.,191.,HardSteel}},144);
        adapter(p(0,0,493),Z,134.);
        vessel(p(0,0,527),p(0,0,863),Y,113.,0);
        adapter(p(0,0,865),Z,93.);
        for(double f:{-1.,1.}){
            // Short attached pressurised branches sharing the upper node.
            vessel(p(0,f*99,361),p(0,f*348,361),Z,97.,1);
            // These termini are sealed crew spaces. They have no docking
            // target; finish in a pressure dome instead of an open collar.
            auto dome=[&](double along,double R,double R1,double len,int m){
                spun(m,p(0,f*along,361),p(0,f*(along+len),361),R,R1,40);};
            dome(313.,93.,95.,5.,Edge);
            for(int j=0;j<9;j++){
                const double t0=UE_PI*j/18.,t1=UE_PI*(j+1)/18.;
                dome(318.+67.*FMath::Sin(t0),95.*FMath::Cos(t0),j==8?.08:95.*FMath::Cos(t1),
                     67.*(FMath::Sin(t1)-FMath::Sin(t0)),Primer);
            }
        }
        // The trunk at the lower node passes straight through the truss.
        vessel(p(0,0,-215),p(0,0,-527),Y,175.,3);
        adapter(p(0,0,-524),-Z,132.);
        vessel(p(0,0,-545),p(0,0,-933),X,126.,0);
        adapter(p(0,0,-929),-Z,89.);
        for(int k=0;k<4;++k){
            double q=tau()*(k+.5)*.25;
            auto h=web(q);
            V3 c=p(0,0,-550)+h*162.;
            vessel(c+Z*77.,c-Z*259.,Z^h,52.,2);
            for(int j=0;j<2;++j){
                auto v=c-Z*(43.+j*151.);
                hull(Edge,v-h*86.,v,Z,78.,54.,55.,63.);
                spun(Primer,v-Z*10.,v+Z*10.,56.,56.,28);
            }
        }
        // Science and cargo rows extend along the third axis. The end
        // nearest the original arrival line is a raised transfer car stop.
        vessel(p(-110,0,-371),p(-651,0,-371),Z,129.,1);
        adapter(p(-657,0,-371),-X,104.);
        vessel(p(-675,0,-371),p(-1074,0,-371),Z,96.,3);
        adapter(p(-1064,0,-371),-X,75.);
        vessel(p(-78,0,326),p(-459,0,326),Z,100.,0);
        adapter(p(-461,0,326),-X,71.);
        vessel(p(99,0,361),p(444,0,361),Z,90.,0);
        adapter(p(444,0,361),X,76.);
        vessel(p(458,0,361),p(708,0,361),Z,78.,1);
        adapter(p(711,0,361),X,61.);
        vessel(p(94,0,-314),p(534,0,-314),Z,112.,1);
        adapter(p(534,0,-314),X,86.);
        for(double f:{-1.,1.}){
            auto c=p(402.,f*128.,-314.);
            vessel(c-X*132.,c+X*165.,Z,52.,2);
            for(double t:{-70.,83.}){
                auto o=c+X*t;
                hull(Primer,o-Y*f*87.,o,Z,65.,56.,62.,55.);
                spun(Edge,o-X*10.,o+X*10.,55.,55.,24);
            }
        }
    }
    struct Section{double r,t;int finish;};
    void skin(std::initializer_list<Section> points,double a,double b,int count,bool ends=true){
        const auto k=points.begin();
        for(int i=0;i<count;i++){
            double u=a+(b-a)*i/count,v=a+(b-a)*(i+1)/count;
            for(auto h=k;h+1!=points.end();h++){
                auto one=shipway(u,h->r,h->t),two=shipway(v,h->r,h->t),
                    three=shipway(v,(h+1)->r,(h+1)->t),four=shipway(u,(h+1)->r,(h+1)->t);
                V3 N=((four-one)^(two-one)).GetSafeNormal();
                W.Sections[h->finish].quad(one*100.,two*100.,three*100.,four*100.,N);
            }
        }
        if(ends)for(double t:{a,b}){
            Loop l;for(auto h=k;h+1!=points.end();h++)l.Add(shipway(t,h->r,h->t)*100.);
            W.Sections[Edge].cap(l,endNormal(t)*(t==a?-1.:1.),web(t));
        }
    }
    void room(double r,double level,double w,double ht,double a,double b,int m,int steps=4){
        skin({{r,level,HardSteel},{r+w,level,m},{r+w,level+ht,HardSteel},
              {r,level+ht,m},{r,level,HardSteel}},a,b,steps);
    }
    void profile(std::initializer_list<Section> points,int n=144){
        skin(points,0.,tau(),n,false);
    }
    // In a building deck the two narrow galleries really sit behind the
    // drip edge; the parapet terminates in a short returned metal flange.
    void gallery(double radius,double h,double size,int cells,bool cold){
        const double r=radius,s=size,a=tau()/cells;
        profile({{r-28.,h-13.,HardSteel},{r-11.,h-11.,Primer},{r-2.,h-6.,Edge},
           {r,h-3.,Primer},{r,h+1.,Edge},{r-7.,h+1.,HardSteel},
           {r-7.,h+s-6.,Edge},{r,h+s-5.,Primer},{r,h+s,Porcelain},
           {r-5.,h+s+2.,Primer},{r-23.,h+s+5.,HardSteel}},cells*6);
        for(int i=0;i<cells;i++){
            double t=a*i;
            // Repeating pressure bulkheads are aligned with sealed modules.
            bool bulk=(i%7==1)||(cold&&i%4==0);
            auto u=t+.012*a,v=t+.98*a;
            if(bulk){
                skin({{r-7.,h,HardSteel},{r+1.,h+3.,Edge},{r+1.,h+s-6.,Primer},{r-6.,h+s,Primer},{r-6.,h,HardSteel}},u,v,7);
                for(int k=0;k<4;++k)
                    room(r+.6,h+6.+(s-14.)*k/4.,1.33,(s-14.)*.19,u+a*.116,v-a*.116,HardSteel,6);
            }else{
                skin({{r+.1,h-3.,Edge},{r+.1,h+1.,HardSteel},{r-6.,h+1.,Seal}},u,v,7,false);
                for(int k=0;k<2;k++){
                    auto s0=h+2.+k*(s-7.)/2.;
                    auto s1=s0+(s-9.)/2.;
                    for(int j=0;j<8;++j){
                        int x=(i*31+j*17+k*4+231)%23;
                        int m=x<(cold?14:9)?Glass:x<18?Frost:Lamp;
                        double lo=t+a*(j+.40)/8.5;
                        skin({{r-6.5,s0+1.35,m},{r-6.5,s1-.94,m}},lo,lo+a*.095,2,false);
                    }
                    room(r-7.,s1-.26,2.27,1.45,t,t+a,Edge,6);
                }
                room(r-7.,h-.6,9.3,s-2.,t,t+a*.057,Primer,1);
            }

        }
    }
    // The quay has real flat openings for the pressure doors. The four
    // full-depth corners project from the common load floor and return to
    // the hub. No single hangar is used to represent the entire station.
    void pierCorner(double a){
        V3 d=web(a-UE_PI*.25),t=Z^d;
        auto p=[&](double r,double u,double h){return CentreLine+d*r+t*u+Z*h;};
        loft(t,Z,{{p(190.,0.,0.),162.,89.,HardSteel},{p(262.,0.,0.),168.,89.,Primer},
            {p(290.,0.,0.),150.,83.,HardSteel},{p(335.,0.,0.),99.,79.,Primer},
            {p(351.,0.,0.),74.,64.,Edge}});
        turtle(d,t);glazedLanding(a);
        for(double s:{-1.,1.}){
            auto m=web(a+(s>0.?-UE_PI*.5:0.)),e=(Z^m)*(-s);
            auto q=[&](double r,double t1,double z){return CentreLine+m*r+e*t1+Z*z;};
            // Continuous returns under the side walls.
            shoulder(e,Z,{{q(216.,130.,0.),74.,83.,Edge},{q(278.,145.,0.),61.,78.,Primer},
                {q(328.,149.,0.),41.,63.,Edge},{q(350.,139.,0.),26.,37.,Primer},
                {q(365.,130.,0.),8.,33.,HardSteel}});
            for(double k:{-1.,1.}){
                shoulder(t,Z,{{p(243.,124.*s,34.*k),58.,25.,HardSteel},
                   {p(272.,111.*s,34.*k),57.,24.,Edge},{p(319.,61.*s,33.*k),39.,21.,Primer},
                   {p(343.,24.*s,31.*k),29.,16.,Primer}});
            }
        }
    }
    // Sheet seams bend over the entire shoulder instead of a group of
    // coplanar inlays. Every rib follows the actual octagonal loft. A top
    // inspection hatch is sized in service-bay units and seats on the skin.
    void shoulder(V3 u,V3 v,std::initializer_list<Frame> frames){
        struct Roll{Loop rim;V3 c;};
        auto outline=[&](const Frame& j){
            return Roll{ribbon(j.center,u,v,j.w,j.h,j.cham*FMath::Min(j.w,j.h)),j.center};};
        const auto* base=frames.begin();
        auto prev=outline(*base);
        const auto axial=((base+1)->center-base->center).GetSafeNormal();
        W.Sections[base->mat].cap(prev.rim,-axial,u);
        for(auto k=base+1;k!=frames.end();++k){
            auto curr=outline(*k);
            const int slices=k==base+1?4:k==base+2?3:k==base+3?2:1;
            for(int j=0;j<8;j++){
                const auto foot0=prev.rim[j]*.01,foot1=prev.rim[(j+1)%8]*.01;
                const auto C=curr.rim[j]*.01,D=curr.rim[(j+1)%8]*.01;
                const auto front=(foot1-foot0).GetSafeNormal();
                const auto guide=(foot0+foot1)*.5-prev.c;
                V3 normal=(front^(C-foot0)).GetSafeNormal();
                if((normal|guide)<0.)normal=-normal;
                auto F=[&](double lane,double f,double h=0.){
                    return foot0+(C-foot0)*f+((foot1-foot0)*(1.-f)+(D-C)*f)*lane+normal*h;};
                auto facet=[&](int m,double a,double b,double t0,double t1,double h0,double h1){
                    W.Sections[m].quad(F(a,t0,h0)*100.,F(b,t0,h0)*100.,
                        F(b,t1,h1)*100.,F(a,t1,h1)*100.,normal);};
                const double breadth=((D-C).Size()+(foot1-foot0).Size())*.5;
                int lanes=breadth>34.?3:breadth>12.?2:1;
                const double inset=FMath::Min(.04,.061/breadth);
                for(int lane=0;lane<lanes;++lane){
                    double L=double(lane)/lanes,R=double(lane+1)/lanes;
                    // Inset vertical joint, shadow line and return.
                    for(int s=0;s<slices;++s){
                        const double t0=double(s)/slices,t1=double(s+1)/slices;
                        double a=t0+.009/slices,b=t1-.009/slices;
                        const int paint=Primer;
                        const double l=L+inset, r=R-inset;
                        const double base0=s==0?0.:-.073,base1=(s+1==slices)?0.:-.073;
                        W.Sections[HardSteel].quad(F(L,t0,base0)*100.,F(R,t0,base0)*100.,F(r,a)*100.,F(l,a)*100.,normal);
                        facet(paint,l,r,a,b,0.,0.);
                        W.Sections[Edge].quad(F(l,b)*100.,F(r,b)*100.,F(R,t1,base1)*100.,F(L,t1,base1)*100.,normal);
                        W.Sections[Edge].quad(F(L,t0,base0)*100.,F(l,a)*100.,F(l,b)*100.,F(L,t1,base1)*100.,normal);
                        W.Sections[Edge].quad(F(r,a)*100.,F(R,t0,base0)*100.,F(R,t1,base1)*100.,F(r,b)*100.,normal);
                    }
                }
            }
            prev=curr;
        }
        W.Sections[Edge].cap(prev.rim,axial,u);
    }
    void glazedLanding(double a){
        const V3 d=web(a-UE_PI*.25),t=Z^d;
        auto p=[&](double r,double u,double h){return CentreLine+d*r+t*u+Z*h;};
        auto piece=[&](int m,double r,double y,double h,double w,double tall,double depth,double bevel){
            panel(m,p(r,y,h),t,Z,d,w,tall,depth,bevel,FMath::Min(.1,depth*.18));
        };
        for(double sign:{-1.,1.}){
            const double z=19.*sign;
            // The upper row is the public deck. Its structural brows,
            // aperture and viewing height share the internal sill datum.
            piece(Edge,353.,0.,z,60.,18.,5.,1.44);
            piece(Primer,354.,0.,z,59.23,17.2,3.,1.36);
            piece(HardSteel,354.35,0.,z,56.,11.,1.6,.92);
            piece(Seal,354.49,0.,z,54.,6.1,1.,.7);
            for(double k:{-1.,1.}){
                piece(Edge,354.77,0.,z+3.51*k,54.72,.91,1.8,.17);
                piece(Primer,355.28,0.,z+5.72*k,57.8,1.72,2.18,.26);
                for(int j=-3;j<=3;++j)piece(Edge,354.11,8.*j,z+7.602*k,.19,1.86,.27,.03);
            }
            for(int i=-5;i<=5;i++){
                const double b=i*5.2;
                piece(Edge,355.01,b,z,.81,6.66,2.83,.16);
                piece(Primer,355.17,b,z,.41,5.19,.68,.094);
            }
            for(int i=-5;i<5;i++){
                int finish=(i==0||i==-4||i==3)?Lamp:((i==2||i==-2)?Glass:Frost);
                // Never shade over the working windows with an opaque lamp.
                if(a!=0.||sign<0.)piece(finish,354.63,(i+.5)*5.2,z,4.24,3.24,.32,.21);
                for(double k:{-1.,1.}){
                    piece(k>0.?Edge:Primer,355.13,(i+.5)*5.2,z+k*2.01,4.58,.54,.92,.084);
                    piece(HardSteel,354.91,(i+.5)*5.2,z+k*1.722,4.42,.16,.56,.04);
                }
            }
        }
        // Coolant bank behind a fixed louvre. The rolled collar, folded blades
        // and grille share one chamber, between the upper and lower decks.
        piece(Edge,353.15,0.,0.,69.,18.,6.,2.03);
        piece(Seal,353.56,0.,0.,67.2,16.31,3.,1.47);
        for(double h:{-1.,1.}){
            piece(Primer,355.07,0.,h*8.48,64.,.85,3.2,.14);
            piece(HardSteel,355.54,h*33.,0.,2.5,14.26,4.7,.71);
            piece(Edge,355.9,h*33.,0.,1.33,11.74,1.14,.21);
        }
        // A recessed heat exchanger. All the blades have the same pivot
        // depth, socketed top and bottom into the two return rails.
        for(int i=-5;i<=5;i++){
            auto h=p(354.9,5.69*i,0.);
            V3 l=(d*.76-t*.65).GetSafeNormal(),u=Z^l;
            hull(HardSteel,h-Z*7.77,h+Z*7.77,l,5.54,1.13,5.54,1.13,.18);
            auto lip=h+l*2.66;
            hull(i==0?Primer:Edge,lip-Z*7.58,lip+Z*7.58,u,.96,.6,.96,.6,.21);
            for(double k:{-1.,1.})spun(Edge,h+Z*(k*6.8),h+Z*(k*8.3),1.34,1.34,10);
        }
    }
    // The upper pressure fairing runs from the four-way neck out to the
    // crown of the window. A stepped joint stays on the true ridge line.
    void turtle(V3 d,V3 t){
        auto o=[&](double x,double y,double z){return CentreLine+d*x+t*y+Z*z;};
        struct Rim {double r,w,h;};
        const Rim top[]={{195.,39.,66.},{215.,49.,61.35},{230.,55.,57.},
                        {245.,60.,53.1},{263.,64.,49.43},{290.,60.,46.52},
                        {314.,49.,43.},{335.,34.45,40.71},{348.,27.28,34.22}};
        auto a=top[0];
        for(int i=1;i!=9;i++){
            const auto b=top[i];
            auto at=[&](double u,double v,double s){
                double w=a.w+(b.w-a.w)*v;
                return o(a.r+(b.r-a.r)*v,w*u,a.h+(b.h-a.h)*v+s);};
            const double fit=FMath::Max(.006, .27/(b.r-a.r));
            for(int j=-3;j<3;j++){
                const int m=Primer;
                double l=j/3.,r=(j+1)/3.;
                // Shoulder fillet pan, clipped at its actual break lines.
                auto pan=[&](V3 a0,V3 b0,V3 a1,V3 b1,int material,V3 n){
                    W.Sections[material].quad(a0*100.,b0*100.,b1*100.,a1*100.,n);};
                auto l0=at(l,0.,-.3),l1=at(l,1.,-.3),r0=at(r,0.,-.3),r1=at(r,1.,-.3);
                auto p=at(l+.0027,fit,0.),q=at(r-.0027,fit,0.);
                auto x=at(l+.0027,1.-fit,0.),y=at(r-.0027,1.-fit,0.);
                pan(l0,r0,p,q,Edge,Z);pan(l1,r1,x,y,HardSteel,Z);
                pan(l0,l1,p,x,Edge,Z);pan(r0,r1,q,y,HardSteel,Z);
                pan(p,q,x,y,m,Z);
                if(j==-3||j==2){
                    const double k=j<0?-1.:1.;
                    auto v=at(k,0.,-.3),w=at(k,1.,-.3);
                    pan(v,w,at(1.08*k,0.,-17.2),at(1.08*k,1.,-17.2),Edge,t*k+Z);
                    auto lip0=at(k*.98,0.,.09),lip1=at(k*.98,1.,.09);
                    hull(Primer,lip0,lip1,t,1.92,1.24,1.92,1.24,.22);
                }
            }
            a=b;
        }
        for(double side:{-1.,1.}){
            V3 c=o(334.,side*38.,0.);
            auto finish=t*side;
            // Continuous jamb lining the real junction between the wing
            // and the narrow pressure core; no unbacked black triangle.
            loft(t,Z,{{c-d*22.+finish*9.,45.,69.,Edge,.094},
                       {c+finish*7.,24.,62.,Primer,.143},
                       {c+d*11.+finish*2.,11.,48.,Primer,.18},
                       {c+d*15.-finish*.6,5.,43.,Edge,.18}});
        }
        // Closure at the very front. Its underside is the window header.
        auto end=top[8];
        for(double side:{-1.,1.}){
            V3 b=o(348.,side*end.w,end.h-.3),a0=o(351.,side*24.8,31.91);
            W.Sections[Primer].quad(b*100.,a0*100.,o(351.,0.,31.91)*100.,o(348.,0.,end.h-.3)*100.,d+Z);
        }
    }
    // Occupied passage cuts. Work in the same handed frame as the berth.
    // A cast bulkhead may continue *around* the aperture. Clipping the
    // individual faces keeps the four radii, chamfers and curved exterior,
    // including any large face that spans the complete throat. The reveals
    // are provided by the pressure liner and are inset into these flanges.
    static void aperture(Batch& stock,V3 center,V3 half,V3 front,V3 across){
        const V3 up(0.,0.,1.);
        const V3 axis[3]={front,across,up};
        center*=100.;
        const double limit[3]={100.*half.X,100.*half.Y,100.*half.Z};
        TArray<int32> result;
        const int32 end=stock.Face.Num();
        for(int32 i=0;i<end;i+=3){
            const int a=stock.Face[i],b=stock.Face[i+1],c=stock.Face[i+2];
            V3 I[12]={stock.Vertex[a],stock.Vertex[b],stock.Vertex[c]};
            bool intact=false;
            for(int k=0;k<3;k++){
                const auto la=(I[0]-center)|axis[k],lb=(I[1]-center)|axis[k],lc=(I[2]-center)|axis[k];
                if((la<=-limit[k]&&lb<=-limit[k]&&lc<=-limit[k])||
                   (la>=limit[k]&&lb>=limit[k]&&lc>=limit[k])){intact=true;break;}
            }
            if(intact){result.Append({a,b,c});continue;}
            int n=3;
            const auto normal=stock.Normal[a];
            // Collect the pieces in the complement of the convex opening.
            // Do not emit a partial cut for a triangle that misses a corner.
            struct Part{int count;V3 point[12];};
            Part outside[6];
            for(int k=0;k<6;k++){
                auto& cut=outside[k];cut.count=0;
                if(n<3)continue;
                V3 remain[12];int nr=0;
                const V3 v=axis[k/2]*((k&1)?-1.:1.);
                V3 u=I[n-1];double f=((u-center)|v)-limit[k/2];
                for(int l=0;l<n;l++){
                    const V3 x=I[l];
                    const double h=((x-center)|v)-limit[k/2];
                    if((f<0.&&h>0.)||(f>0.&&h<0.)){
                        const auto hit=u+(x-u)*(f/(f-h));
                        cut.point[cut.count++]=hit;remain[nr++]=hit;
                    }
                    if(h>=0.)cut.point[cut.count++]=x;
                    if(h<=0.)remain[nr++]=x;
                    u=x;f=h;
                }
                n=nr;for(int m=0;m<n;m++)I[m]=remain[m];
            }
            if(n<3){result.Append({a,b,c});continue;}
            for(const auto& part:outside){
                if(part.count<3)continue;
                const auto x=part.point[0];
                for(int t=2;t<part.count;t++){
                    const auto p=part.point[t-1],q=part.point[t];
                    if(((p-x)^(q-x)).Size()>.001)stock.quad(x,p,q,x,normal);
                }
            }
        }
        for(int i=end;i<stock.Face.Num();++i)result.Add(stock.Face[i]);
        stock.Face=static_cast<TArray<int32>&&>(result);
    }
    void passage(){
        const V3 d=web(-UE_PI*.25),u=Z^d;
        auto hole=[&](V3 c,V3 h,V3 a,V3 b){
            for(int m=0;m<Count;m++)aperture(W.Sections[m],c,h,a,b);
        };
        // Freight throat under the bridge and an occupied transfer room
        // along the starboard arm. All apertures end inside their liners.
        // The 34 m conveyor hall is independent of the narrower lobby.
        // Terminate the bore within its deck, coaming and roof, just
        // before the aft airlock. Cutting only to x=-80 left the whole
        // end of the upper spreader hanging through the public sightline.
        hole({-92.,0.,7.20},{44.,16.72,9.07},X,Y);
        hole({-114.,-5.5,6.0},{34.,16.2,11.32},X,Y);
        hole({-121.,14.,11.4},{15.,22.,5.8},X,Y);
        hole({-121.,72.5,18.},{4.,45.0,12.35},X,Y);
        hole({-121.,117.,25.},{6.5,6.5,5.0},X,Y);
        hole(CentreLine+d*309.+Z*19.,{22.,4.8,4.25},d,u);
        hole(CentreLine+d*339.+Z*19.,{12.9,26.9,4.25},d,u);
        // Above the cargo deck the broad slot is a real sightline.
        hole(CentreLine+d*353.+Z*19.,{4.,25.73,1.72},d,u);
    }
    void station(){
        pressureStack();
        passage();
        // Captive, two-sided frames through the upper pier window.
        auto d=web(-UE_PI*.25),u=Z^d;
        for(int j=-4;j<=4;j++){
            auto q=CentreLine+d*355.+u*(j*5.2)+Z*19.;
            panel(Edge,q,u,Z,d,.81,3.47,3.41,.132,.053);
            panel(Primer,q+d*.16,u,Z,d,.41,3.47,.68,.092,.036);
        }
    }
