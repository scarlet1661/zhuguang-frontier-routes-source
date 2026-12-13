// Folded side of the interchange. One load path curving up between
    // the two footings. The transfer car and the freight pipe both keep
    // their original datum. No second X-lattice across the outer lights.
    void arcade(){
        auto shape=[&](double t){
            const double f=t*2.-1.;
            return V3(33.+162.*t,66.+12.*t,21.4-49.5*f*f);
        };
        auto lateral=[&](double t){return (shape(t+.0001)-shape(t-.0001)).GetSafeNormal();};
        auto normal=[&](double t){return lateral(t)^Y;};
        auto web=[&](double t){return perp(lateral(t),Y);};
        auto edge=[&](double t,double h,double y){
            return shape(t)+web(t)*y+normal(t)*h;
        };
        auto section=[&](double t,double dh,double dw){
            const double belly=2.16*(1.-FMath::Sin(UE_PI*t));
            return ribbon(shape(t),web(t),normal(t),dw+belly,dh+belly,.48);
        };
        constexpr int count=34;
        for(int k=0;k<count;k++){
            const double f=k/double(count),g=(k+1)/double(count);
            join(k<4||k>=count-4?Primer:Edge,section(f,3.3,12.8),section(g,3.3,12.8),shape(f));
            for(double j:{-1.,1.}){
                auto a=edge(f,-1.3,j*6.3),b=edge(g,-1.3,j*6.3);
                hull(Primer,a-lateral(f)*.18,b+lateral(g)*.16,Y,1.36,2.52,1.36,2.52);
                a=edge(f,1.46,j*6.36);b=edge(g,1.46,j*6.36);
                spun(k>11&&k<21?Porcelain:HardSteel,a,b,.84,.84,10);
                if(k%4==0)spun(Edge,a-lateral(f)*.5,a+lateral(f)*.5,1.08,1.08,10);
                if(j<0&&k%3!=2){
                    const auto q=.5*(f+g);
                    auto n=-web(q),p=edge(q,.0,-6.55);
                    panel(HardSteel,p,lateral(q),normal(q),n,4.31,1.41,1.5,.19);
                    panel(k%5?Lamp:Frost,p+n*.22,lateral(q),normal(q),n,3.27,.57,.4,.1,.04);
                }
            }
            if(k==3||k==6||k==9||k==24||k==27||k==30){
                V3 p=shape(f);
                V3 dest(.94*p.X+8.,59.+15.*f,39.-3.*f);
                hull(HardSteel,p,dest,Y,5.7,2.44,5.29,2.03);
                hull(Edge,dest-Z*2.,dest+Z*2.,Y,13.,3.17,13.,4.89);
            }
        }
        for(double f:{0.,1.}){
            V3 p=shape(f);
            loft(X,Y,{{p-Z*4.,23.,21.,Primer},{p+Z*1.8,19.,19.,Edge},
                {p+Z*4.25,15.,17.,HardSteel}});
            hull(Edge,p,V3(p.X+(f>0?28.:-15.),p.Y,19.),Y,12.,8.,11.,9.5);
        }
        loft(X,Y,{{edge(.49,0.,0.),27.,16.,HardSteel},{V3(115.,65.,25.),36.,14.,Primer},
            {V3(116.,65.,31.),51.,13.,Edge},{V3(116.,65.,38.),72.,13.,Primer},{V3(116.,65.,42.),78.,14.,Edge}});
        galleryLine(V3(100.,58.6,29.3),V3(135.,58.6,29.3),Z,4.6,10,5);
        for(double h:{-1.,1.}){
            V3 p=V3(119.,64.+6.*h,21.);
            hull(Primer,p-X*28.,p+X*23.,Y,3.48,3.71,3.11,3.68);
            hull(Edge,p-X*24.,p+Z*18.-X*21.,Y,3.41,3.4,3.21,3.61);
        }
    }
