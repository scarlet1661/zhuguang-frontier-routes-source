// Radiators. The forks straddle the insulated return line and allow
            // a clear path for the collector to be extracted along +A.
            const auto span=B*t;
            auto spindle=p(96.,-286.);
            for(double k:{-1.,1.}){
                auto h=p(96.,-286.,k*13.);
                const auto apex=h+V*21.;
                const auto toe=h-V*21.;
                loft(A,V,{{p(18.,-213.,k*15.),24.,32.,Primer},{p(42.,-229.,k*21.),15.,18.,Porcelain},
                         {apex,12.,12.,Edge},{h,13.,21.,HardSteel}});
                loft(A,V,{{p(18.,-362.,k*20.),22.,23.,Primer},{p(43.,-353.,k*19.),15.,16.,Porcelain},
                         {toe,12.,13.,Edge},{h,13.,21.,HardSteel}});
                auto top=p(148.,-257.,k*6.);
                auto base=p(148.,-281.,k*6.);
                hull(Primer,apex,top,A,15.,14.,10.,9.);
                hull(Edge,toe,base,A,13.,16.,10.,9.);
                hull(HardSteel,base,apex,V,7.,6.,7.,5.);
                // Welded collector manifolds follow the same slope as the panels.
                auto end=p(507.,-223.,k*2.);
                loft(A,V,{{top,11.,11.,Primer},{p(216.,-253.,k*6.),10.,9.,Edge},
                          {p(349.,-240.,k*4.),8.,7.,Primer},{end,4.,5.,Edge}});
                loft(A,V,{{base,11.,11.,HardSteel},{p(216.,-273.,k*6.),10.,9.,Edge},
                          {p(349.,-257.,k*4.),8.,7.,Primer},{end-V*10.,4.,5.,Edge}});
                V3 prev=base;
                for(int i=0;i<18;i++){
                    const double d=166.+i*19.6,z=-269.+(d-148.)*.111;
                    const auto node=p(d,z+(i%2?-1.:1.)*(12.-.017*(d-148.)),k*(6.-.011*(d-148.)));
                    hull(Edge,prev,node,A,3.2,3.6,3.3,3.7);
                    prev=node;
                }
                auto feed=p(19.,-281.,k*8.);
                auto feed2=p(70.,-292.,k*8.);
                spun(Primer,feed,feed2,4.3,4.3,14);
                spun(Mark,feed2-span*4.,feed2+span*4.,5.1,5.1,14);
                spun(Edge,feed2,h,4.,4.,12);
                spun(HardSteel,h,p(163.,-267.,k*6.),3.7,3.2,12);
                // Cover, backing flange, withdrawal cleats.
                V3 lid=spindle+A*(k*25.);
                spun(HardSteel,spindle,lid,27.,26.,24);
                spun(Edge,lid,lid+A*k*3.,26.3,24.2,24);
                spun(Seal,lid+A*k*3.,lid+A*k*4.,20.,20.,24);
                spun(Mark,lid+A*k*4.,lid+A*k*5.1,17.4,17.4,24);
                spun(Primer,lid+A*k*5.1,lid+A*k*7.,14.8,13.7,24,Edge);
                for(int m=0;m<6;m++){
                    double a=m*tau()/6.;
                    auto r=span*FMath::Sin(a)+V*FMath::Cos(a),q=lid+r*22.;
                    hull(Edge,q+A*k*1.3,q+A*k*4.4,r,5.,4.2,4.,4.);
                }
            }
            for(int j=0;j<5;j++){
                double d=176.+j*75.;
                double length=193.-j*9.;
                double deck=-267.+j*8.;
                V3 axis=(B*t+V*.097).GetSafeNormal(),n=(A-.44*V+.05*B*t).GetSafeNormal();
                V3 h=(axis^n)*t;
                n=(h^axis).GetSafeNormal()*t;
                V3 c=p(d,deck);
                spun(HardSteel,c-axis*22.,c+axis*22.,10.,10.,16);
                for(int k:{-1,1}){
                    V3 u=h*k;
                    hull(Edge,c,c+u*length,n,14.,12.,6.,6.);
                    spun(j%2?Edge:Primer,c+u*9.,c+u*25.,9.,7.,12);
                    for(int m=0;m<4;m++){
                        double l=length*.23;
                        auto v=c+u*(13.+(m+.5)*l);
                        panel(Edge,v+n*1.2,axis,u,n,70.,l-1.,2.4,.9,.19);
                        for(int q=0;q<4;q++){
                            auto fin=v+axis*((q-1.5)*16.9);
                            panel(Glass,fin+n*2.4,axis,u,n,16.,l-3.,4.8,.39,.13);
                        }
                        hull(Primer,v+axis*34.4-u*l*.5,v+axis*34.4+u*l*.5,n,3.8,1.46,3.8,1.46);
                    }
                }
            }
        }
    }
