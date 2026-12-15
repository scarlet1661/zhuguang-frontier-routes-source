    // Lit inspection floors, recessed into the wall instead of floating
    // pin lights. The sill and header share an extrusion and column pitch.
    void mess(V3 p,V3 u,V3 v,V3 n,double width,int bays,int seed){
        panel(Seal,p,u,v,n,width,11.,3.7,1.55,.34);
        const double step=(width-3.)/bays;
        for(int i=0;i<bays;++i){
            auto g=p+u*(step*(i+.5-.5*bays));
            int banding=(i*7+seed*5+1389)%19;
            panel(banding<8?Glass:banding<12?Lamp:Frost,g+n*.36,u,v,n,step-.84,4.12,1.,.41,.08);
        }
        for(double j:{-1.,1.})
            panel(Edge,p+v*(j*4.65)+n*.52,u,v,n,width-2.3,1.4,1.72,.32,.19);
    }
    // Each flight blanket is tensioned on a folding spar. The two thin
    // blankets share their drive but not a continuous slab of cabin skin.
    void blanket(V3 hinge,V3 axis,int group){
        const auto u=Y;
        const auto v=axis.GetSafeNormal();
        const auto n=(u^v).GetSafeNormal();
        auto p=[&](double y,double z,double h=0.){return hinge+u*y+v*z+n*h;};
        double root=142.,end=group==2?714.:1082.,half=99.,c=119.;
        hull(Edge,p(0.,36.),p(0.,end+4.),u,12.,11.,6.,6.);
        for(double s:{-1.,1.}){
            spun(HardSteel,p(5.*s,64.),p(5.*s,end+3.),3.61,2.1,8);
            hull(Primer,p(0,54.),p(167.*s,root-1.),n,14.,19.,15.,11.);
            hull(Primer,p(0,root-5.),p(227.*s,root-5.),n,21.,11.,12.,9.);
            hull(Edge,p(0,end+5.),p(223.*s,end+5.),n,11.,10.,9.,6.);
            auto mid=c*s;
            // Conductive strips, hinge returns and independent strings.
            // Two surfaces are required; no light-emitting station glazing.
            for(double k:{-1.,1.}){
                auto y=mid+(half+1.)*k;
                hull(Edge,p(y,root-4.),p(y,end+6.),u,4.5,6.,3.4,4.);
            }
            for(int row=0;row<22;++row){
                const double step=(end-root)/22.;
                double z=root+row*step;
                const double deep=1.83;
                auto skinTile=[&](int m,double x0,double x1,double z0,double z1,double k){
                    auto pt=[&](double x,double q){return p(mid+x,q,k);};
                    W.Sections[m].quad(pt(x0,z0)*100.,pt(x1,z0)*100.,pt(x1,z1)*100.,pt(x0,z1)*100.,n*(k>0.?1.:-1.));
                };
                for(double k:{-1.,1.}){
                    skinTile(HardSteel,-half-.23,half+.23,z,z+step,k*1.6);
                    for(int x=0;x<4;++x){
                        double lo=-half+x*49.5;
                        skinTile(Glass,lo+1.,lo+48.5,z+1.35,z+step-1.35,k*deep);
                        // The return side carries the wide ribbons to the power
                        // converters. Leave individual folding seams dark.
                        const bool back=(n|X)*k<0.;
                        skinTile(back?Primer:Mark,lo+.2,lo+(back?2.3:1.),z+1.35,z+step-1.35,k*(deep+.03));
                        if(back){
                            skinTile(Edge,lo+24.22,lo+25.37,z+1.35,z+step-1.35,k*(deep+.035));
                            if(!(row%4))skinTile(Mark,lo+2.3,lo+48.5,z+2.,z+3.4,k*(deep+.04));
                        }
                    }
                }
                if(row%5==0)hull(Edge,p(mid-half-1.,z),p(mid+half+1.,z),n,5.,2.65,5.,2.65);
            }
            auto drum=p(mid,root-12.);
            spun(Primer,drum-u*103.,drum+u*103.,9.,9.,12);
            spun(Edge,drum-u*92.,drum-u*73.,11.,11.,12);
            spun(Edge,drum+u*73.,drum+u*92.,11.,11.,12);
        }
    }
    void beam(V3 a,V3 b,V3 guide,double r,int count){
        const auto h=(b-a).GetSafeNormal(),u=perp(h,guide),v=h^u;
        const double step=(b-a).Size()/count;
        auto p=[&](double t,double q){return a+h*(step*t)+u*(r*FMath::Cos(q))+v*(r*FMath::Sin(q));};
        for(int side=0;side<6;++side){
            double q=(side+.5)*tau()/6.,w=q+tau()/6.;
            hull(Edge,p(0,q),p(count,q),u,r*.126,r*.124,r*.126,r*.124);
            for(int i=0;i<=count;i++){
                auto x=p(i,q),y=p(i,w);
                hull(Primer,x,y,h,r*.097,r*.107,r*.097,r*.107);
                if(i<count){
                    auto d=p(i+1,(i+side)%2?q:w);
                    hull(i%4?Edge:Porcelain,(i+side)%2?y:x,d,u,r*.077,r*.077,r*.077,r*.077);
                }
            }
        }
        // Covered maintenance track plus supply and return manifolds.
        hull(HardSteel,a,b,u,.94*r,.84*r,.94*r,.84*r);
        for(double i:{-1.,1.}){
            V3 x=u*(r*.22*i)+v*(r*.475);
            spun(Primer,a+x,b+x,r*.114,r*.114,10);
            auto tram=u*(r*.28*i)-v*(r*.465);
            hull(Edge,a+tram,b+tram,u,r*.125,r*.161,r*.125,r*.161);
        }
        for(int i=0;i<count;i++){
            auto c=a+h*(step*(i+.5));
            for(double j:{-1.,1.}){
                auto d=c+u*(r*.512*j);
                panel(i%5==3?Edge:Primer,d,h,v,u*j,step*.92,r*.72,r*.14,r*.075,r*.027);
            }
        }
    }
    void yoke(V3 a,V3 b,double r){
        auto t=(b-a).GetSafeNormal(),x=perp(t,X),z=t^x;
        auto p=[&](double u){return a+(b-a)*u;};
        spun(HardSteel,a,b,r*.73,r*.73,32);
        spun(Primer,p(0.),p(.2),r*.83,r,32);
        spun(Edge,p(.2),p(.31),r,r*1.01,32);
        spun(Seal,p(.31),p(.70),r*.89,r*.89,32);
        spun(Primer,p(.7),p(.81),r*1.01,r,32);
        spun(Edge,p(.81),b,r,r*.83,32);
        for(int i=0;i<14;++i){
            double w=tau()*i/14.;
            auto n=x*FMath::Cos(w)+z*FMath::Sin(w);
            hull(i%7==0?Mark:Primer,p(.14)+n*.965*r,p(.47)+n*.965*r,n,r*.15,r*.188,r*.15,r*.17);
            hull(Edge,p(.56)+n*.93*r,p(.82)+n*.93*r,n,r*.081,r*.238,r*.081,r*.26);
        }
    }
    void works(){
        forePower();
        // A single common datum, including wiring, radiators, traversing
        // equipment and the two solar bearings on each half.
        for(double s:{-1.,1.}){
            auto t=Y*s;
            auto point=[&](double d){return CentreLine+X*(-128.)+t*d-Z*384.;};
            beam(point(0.),point(983.),X,91.,12);
            yoke(point(919.),point(1038.),109.);
            beam(point(1011.),point(1934.),X,57.,13);
            for(int j=0;j<2;++j){
                double d=1236.+j*514.;
                V3 c=point(d);
                yoke(c-t*79.,c+t*79.,76.);
                auto v=(Z*.897-X*.442).GetSafeNormal();
                for(double k:{-1.,1.}){
                    spun(HardSteel,c+v*48.*k,c+v*109.*k,35.,25.,20);
                    spun(Primer,c+v*97.*k,c+v*133.*k,26.,31.,20);
                    blanket(c,v*k,j);
                }
            }
            auto c=point(1941.);
            spun(Primer,c-t*23.,c+t*25.,59.,54.,24,Edge);
            spun(Edge,c+t*12.,c+t*44.,39.,29.,24,Seal);
        }
    }
    // Metallic heat exchangers on gimbals. Supply and return pipes run
    // along the spar and turn onto the outside of the blade.
    void radiatorBed(V3 pivot,V3 axis,V3 width,double L,double spanM,int count){
        auto v=axis.GetSafeNormal(),u=perp(v,width),n=v^u;
        auto p=[&](double h,double w,double d=0.){return pivot+v*h+u*w+n*d;};
        spun(Primer,p(0,-spanM*.44),p(0,spanM*.44),9.,9.,16);
        for(double f:{-1.,1.}){
            double w=f*spanM*.33;
            spun(Edge,p(0.,w),p(L,w),4.,4.,12);
            hull(Primer,p(4.,0.),p(39.,w),n,11.,17.,9.,14.);
        }
        for(int j=0;j<count;j++){
            double step=(L-24.)/count;
            auto c=p(24.+step*(j+.5),0.);
            hull(Edge,c-u*spanM*.5,c+u*spanM*.5,v,step-2.5,5.,step-2.5,5.,.17);
            for(double sign:{-1.,1.}){
                auto h=n*sign;
                auto s=c+h*3.;
                panel(Porcelain,s,u,v,h,spanM-6.,step-5.,3.3,1.,.21);
                for(int k:{-1,1}){
                    auto q=s+u*(spanM*k*.352);
                    hull(Edge,q-v*(step*.49),q+v*(step*.49),u,2.,1.,2.,1.);
                }
            }
        }
    }
    void supports(){
        for(double s:{-1.,1.}){
            auto side=Y*s;
            auto p=[&](double y,double x,double z){return CentreLine+side*y+X*x+Z*z;};
            // The lower truss is locked to the central freight node at four
            // hard points. Separate air and coolant trunks leave the joint.
            auto shoulder=p(258.,-128.,-384.);
            loft(X,Z,{{p(55.,-93.,-352.),234.,226.,HardSteel},
                       {p(222.,-116.,-374.),197.,187.,Edge},{shoulder,196.,168.,Primer},
                       {p(356.,-128.,-384.),153.,149.,HardSteel}});
            yoke(p(301.,-128.,-384.),p(384.,-128.,-384.),103.);
            for(int j=0;j<3;++j){
                auto q=p(478.+j*157.,-128.,-384.);
                hull(Primer,q-X*153.,q+X*170.,Y,89.,88.,74.,65.);
                for(double d:{-1.,1.}){
                    auto v=(X*d-Z*.41).GetSafeNormal();
                    auto base=q+X*(d>0.?163.:-151.);
                    radiatorBed(base,v,Y,547.,134.,9);
                }
            }
            yoke(p(797.,-128.,-384.),p(887.,-128.,-384.),99.);
        }
    }
    // A second, smaller array powers the transfer line and the service
    // dock. The line runs under the pressure bay; flying straight out is
    // always an option. All motion envelopes use the actual local axes.
    static V3 bench(){return V3(1170.,336.,-89.);}
    void forePower(){
        const auto root=V3(1170.,-88.,-178.);
        V3 lab(882.,-88.,-216.);
        V3 main=CentreLine+X*542.-Z*314.;
        auto joint=V3(392.,-88.,-278.);
        vessel(main,joint,Y,80.,3);
        beam(joint,lab,Y,79.,8);
        vessel(lab-X*49.,root+X*128.,Y,96.,0);
        adapter(lab-X*51.,-X,71.);
        adapter(root+X*124.,X,73.);
        for(double f:{-1.,1.}){
            auto side=Y*f;
            auto pos=[&](double t){return root+side*t;};
            // Dockyard service and storage, accessible through vestibules.
            V3 walk=lab+side*134.;
            vessel(walk-X*113.,walk+X*158.,Z,52.,2);
            for(double d:{-58.,103.}){
                auto c=walk+X*d;
                hull(Primer,c-side*99.,c,Z,69.,63.,58.,62.);
                spun(Edge,c-X*8.,c+X*8.,55.,55.,32);
            }
            // A pair of saddle radiators draws heat from each freight
            // locker. Outlets, bearings and both ends share one datum.
            for(double x:{-53.,87.}){
                auto c=walk+X*x;
                auto g=c+side*81.-Z*11.;
                auto t=(side-Z*.5).GetSafeNormal();
                spun(HardSteel,c+side*29.,g,24.,19.,16);
                for(double k:{-1.,1.}){
                    auto m=X*(k*23.);
                    spun(Primer,c+side*42.+m,g+m,5.,4.,10);
                    spun(Edge,g+m,g+m+t*42.,4.,4.,10);
                }
                radiatorBed(g,t,X,275.,96.,6);
            }
            beam(pos(40.),pos(634.),X,62.,10);
            loft(X,Z,{{pos(39.),178.,156.,Edge},{pos(142.),148.,129.,Primer},{pos(206.),114.,89.,HardSteel}});
            // Paired transport rails and their saddle plates.
            for(double e:{-1.,1.}){
                auto c=pos(424.)+Z*89.+X*(e*16.);
                for(int j=-3;j<=3;j++){
                    auto q=c+Y*(j*27.);
                    hull(Edge,q-Z*43.+X*e*18.,q-Z*4.,Y,16.,15.,16.,12.);
                }
                hull(Primer,c-Z*4.-Y*93.,c-Z*4.+Y*93.,X,5.4,8.,5.4,8.,.024);
                for(double k:{-1.,1.}){
                    V3 d=c+Y*(k*90.);
                    panel(Mark,d+Z*6.,X,Y,Z,8.,5.,13.,1.,.23);
                }
            }
            auto tip=pos(791.);
            yoke(pos(551.),pos(654.),71.);
            beam(pos(643.),pos(935.),X,41.,6);
            yoke(tip-side*54.,tip+side*54.,58.);
            auto v=(Z*.945-X*.327).GetSafeNormal();
            for(double k:{-1.,1.}){
                spun(Edge,tip+v*37.*k,tip+v*97.*k,22.,18.,20);
                spun(Primer,tip+v*86.*k,tip+v*129.*k,15.,25.,20);
                blanket(tip,v*k,2);
            }
            spun(Edge,pos(914.),pos(973.),46.,30.,24,HardSteel);
            if(f<0.) {
                auto deck=pos(424.)+Z*91.;
                hull(Primer,deck-Y*87.,deck+Y*87.,X,44.,9.,44.,9.);
                auto c=deck+Z*43.;
                for(double k:{-1.,1.}){
                    auto d=c+Y*(k*43.);
                    spun(Edge,d-Z*41.,d-Z*16.,17.,28.,20);
                    spun(Seal,d-Z*23.,d-Z*4.,23.,24.,20);
                    auto axis=(-X+Z*.32-Y*(k*.4)).GetSafeNormal();
                    dish(d,axis,36.);
                }
            }
        }
    }
    void dish(V3 base,V3 L,double r){
        auto u=right(L),v=L^u;
        spun(Primer,base-L*(r*.47),base+L*(r*.1),r*.26,r*.19,20);
        for(int i=0;i<8;i++){
            double x=i/8.,y=(i+1.)/8.;
            V3 a=base+L*((x*x*.3)*r),b=base+L*((y*y*.3)*r);
            for(int j=0;j<40;j++){
                double p=tau()*j/40.,s=tau()*(j+1)/40.;
                auto d0=u*FMath::Cos(p)+v*FMath::Sin(p);
                auto d1=u*FMath::Cos(s)+v*FMath::Sin(s);
                auto edge=L*r*.041;
                auto k=a+d0*(.2+x*r),m=a+d1*(.2+x*r),n=b+d1*(.2+y*r),o=b+d0*(.2+y*r);
                W.Sections[Porcelain].quad(k*100.,m*100.,n*100.,o*100.,L);
                W.Sections[Edge].quad((k-edge)*100.,(m-edge)*100.,(n-edge)*100.,(o-edge)*100.,-L);
                if(i==7)W.Sections[Primer].quad(o*100.,n*100.,(n-edge)*100.,(o-edge)*100.,d0+d1);
            }
        }
        auto focus=base+L*(r*.87);
        for(int i=0;i<3;i++){
            double p=tau()*i/3.;
            auto d=u*FMath::Cos(p)+v*FMath::Sin(p);
            spun(Edge,base+d*(r*.88)+L*(r*.21),focus,1.2,.77,6);
        }
        spun(HardSteel,focus-L*4.,focus+L*3.,3.2,1.8,12);
    }
    void exchange(){
        // The head of the crew transfer line is a horizontal service
        // node. The inbound tube terminates in a collar; docking ports
        // follow three axes with an open approach on the far side.
        const auto c=V3(317.,-79.,82.);
        auto throat=c-X*36.;
        vessel(throat,c+X*70.,Y,33.,1);
        yoke(throat-X*6.,throat+X*15.,36.);
        adapter(c+X*68.,X,27.);
        for(double s:{-1.,1.}){
            const auto v=Y*s;
            vessel(c+v*19.,c+v*68.,Z,21.,2);
            adapter(c+v*67.,v,16.);
            auto wall=c+v*25.-Z*23.;
            hull(Primer,wall-X*48.,wall+X*4.+Z*3.,Y,16.,18.,22.,24.);
            spun(Edge,wall-X*39.-Z*5.,wall+X*3.,4.,4.,12);
        }
        // Sealed transfer riser, from the bay to a real radial flange on
        // the upper capsule. Keep the hose returns on the shielded side.
        const auto saddle=V3(317.,-88.,367.);
        spun(HardSteel,saddle-Z*54.,saddle-Z*91.,51.,46.,32);
        spun(Edge,saddle-Z*88.,saddle-Z*98.,47.,47.,32);
        auto intake=saddle-Z*96.;
        auto vent=c+Z*24.;
        auto u=(intake-vent).GetSafeNormal();
        vessel(vent,intake,X,36.,0);
        yoke(vent-u*4.,vent+u*22.,39.);
        yoke(intake-u*22.,intake+u*5.,40.);
        for(double side:{1.,-1.}){
            auto x=X*38.+Y*(9.*side);
            spun(Edge,vent+x,intake+x,4.,4.,12);
            for(int k=0;k<5;k++){
                auto point=vent+x+(intake-vent)*(.1+k*.2);
                hull(Primer,point-X*11.,point+X*5.,Y,12.,8.,12.,8.);
            }
        }
    }
