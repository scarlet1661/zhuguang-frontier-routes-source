// Sections grow from the center of the railway out to the compression
    // shoes. No separate boxes running through the keyway.
    void umbilical(double a,int route){
        const V3 d=radial(a),u=tangent(a);
        auto P=[&](double r,double z,double w=0.){return O+d*r+V*z+u*w;};
        loft(u,V,{{P(61.,-6.),51.,29.,HardSteel},{P(82.,-6.),48.,29.,Edge},
                 {P(96.,-6.),45.,25.,Primer},{P(138.,-6.),31.,16.,HardSteel},
                 {P(163.,-6.),25.,12.,Seal},{P(327.,-6.),25.,12.,HardSteel},
                 {P(368.,-6.),30.,19.,Edge},{P(405.,-4.),72.,29.,HardSteel},
                 {P(431.,-3.),82.,26.,Primer}});
        // Concourse glass between mullions, under the upper service rail.
        for(double side:{-1.,1.}){
            const V3 out=u*side;
            auto C=[&](double r,double z,double w){return P(r,z,w*side);};
            loft(u,V,{{C(45.,-67.,12.),17.,17.,HardSteel},{C(58.,-61.,13.),14.,14.,Edge},
                     {C(92.,-35.,15.),11.,11.,Primer},{C(157.,-14.,12.),8.,7.,Porcelain},
                     {C(188.,-13.,12.),7.,5.,HardSteel}});
            // Bridge haunch and underhung relief line.
            loft(u,V,{{C(49.,54.,11.),18.,23.,Primer},{C(76.,37.,16.),14.,16.,Porcelain},
                     {C(114.,18.,17.),11.,12.,Edge},{C(152.,9.,15.),7.,9.,Primer},
                     {C(202.,3.5,14.),5.,6.,Edge},{C(302.,3.5,14.),5.,6.,Primer},
                     {C(357.,17.,20.),8.,9.,Porcelain},{C(418.,43.,47.),16.,16.,Edge},
                     {C(451.,61.,50.),31.,19.,HardSteel}});
            V3 begin=C(141.,-5.,13.),end=C(340.,-5.,13.);
            if(((d^V)|out)<0.)galleryLine(end,begin,V,7.5,42,53+route);
            else galleryLine(begin,end,V,7.5,42,route);
            // Keep a void in the web, with a real triangular shear brace.
            loft(u,V,{{C(228.,-13.,13.),6.,4.,HardSteel},{C(315.,-16.,13.),6.,5.,Primer},
                     {C(367.,-25.,21.),7.,9.,Porcelain},{C(412.,-18.,47.),13.,15.,Primer},
                     {C(437.,-4.,51.),22.,19.,HardSteel}});
            for(double m:{-1.,1.}){
                V3 root=C(101.,-12.,17.+m*1.7),tip=C(387.,-12.,12.+m*1.7);
                spun(m>0.?Primer:Edge,root,tip,1.3,1.3,7);
                for(int j=0;j<=8;j++){
                    auto w=root+(tip-root)*(.055+j*.106);
                    spun(HardSteel,w,w+d*3.,1.62,1.62,7);
                }
            }
            for(int i=0;i<12;i++){
                double r=148.+i*16.;
                hull(i%5==0?Porcelain:Primer,C(r,-14.,15.7),C(r,3.,15.7),d,1.9,2.1,1.9,2.1);
                hull(HardSteel,C(r,-10.,15.),C(r,-11.,12.),V,3.,2.6,2.8,2.6);
            }
            for(int i=0;i<4;i++){
                double r=99.+i*13.2;
                const V3 p=C(r,-20.-.28*(136.-r),15.),q=C(r,-8.,15.);
                hull(Edge,p,q,d,2.,2.8,4.,3.);
                V3 m=C(r,29.-.24*(r-99.),15.);
                brace(HardSteel,q,m,2.);
            }
            // Forked rolling duct. Shear goes into the rim terminal at both ends.
            if(route!=2){
                V3 root=C(34.,162.,12.),elbow=C(79.,151.,13.),tip=C(400.,56.,68.);
                loft(u,V,{{root,14.,22.,HardSteel},{elbow,11.,11.,Primer},{C(115.,140.,18.),6.,6.,Porcelain},
                         {C(344.,72.,56.),6.,6.,Edge},{tip,13.,12.,Primer},{C(444.,17.,85.),19.,22.,HardSteel}});
                hull(Edge,elbow-V*11.,C(117.,126.,20.),u,5.,5.,2.3,4.);
                hull(HardSteel,C(117.,126.,20.),C(350.,61.,57.),u,2.3,4.,3.,4.);
                hull(Edge,C(350.,61.,57.),C(410.,33.,73.),u,3.,4.,6.,9.);
                auto web=[&](int j){
                    const double f=j/14.;
                    return (j%2==0)?C(115.,140.,18.)*(1.-f)+C(344.,72.,56.)*f:
                              C(117.,126.,20.)*(1.-f)+C(350.,61.,57.)*f;
                };
                for(int j=0;j<14;j++){
                    auto p=web(j),q=web(j+1);
                    brace(j==4||j==9?Mark:Edge,p,q,1.93);
                    if(j%2==0){
                        loft(u,V,{{p-d*1.74,6.8,7.,Edge},{p-d*.86,7.5,8.,Primer},
                                  {p+d*.86,7.5,8.,Edge},{p+d*1.74,6.8,7.,Edge}});
                    }
                }
            }
        }
        for(int j=0;j<9;j++){
            const double r=148.+22.*j;
            hull(Primer,P(r,1.),P(r+21.34,1.),u,22.,3.8,22.,3.8);
            for(double side:{-1.,1.}){
                auto c=P(r+11.,3.15,side*7.);
                panel(j==0||j==8?Mark:Edge,c,d,u,V,17.,6.2,1.38,.92,.25);
                hull(HardSteel,c-V*.22+u*side*4.,c-V*9.+u*side*4.,d,2.,7.,3.,7.);
            }
        }
        for(int j:{-1,1}){
            auto C=[&](double r,double w,double h){return P(r,h,w*j);};
            hull(Edge,C(81.,4.,1.62),C(428.,4.,1.62),V,4.,3.1,4.,3.1);
            hull(HardSteel,C(82.,4.,3.82),C(416.,4.,3.82),u,1.34,1.45,1.34,1.45);
        }
    }
