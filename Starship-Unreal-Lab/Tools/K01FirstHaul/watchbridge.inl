// Farwatch's parallel-facing locks share a sealed customs link over
    // the throat. Outbound passengers see the actual berth and both
    // freight arrivals from the south gallery. The return rail hangs below.
    void fairlead(){
        auto C=[&](double y){return V3(222.,y,38.5+y*.066);};
        auto up=(Z-Y*.066).GetSafeNormal(),line=(Y+Z*.066).GetSafeNormal();
        for(double side:{-1.,1.}){
            const bool w=side<0.;
            V3 low(16.,side*56.,36.),rise(47.,side*58.,46.);
            V3 reach(99.,side*65.,48.),ahead(159.,side*72.,43.);
            V3 stop=C(side*74.);
            // Beam returns into the lift at the bay division. A separate
            // diagonal chord takes the bending load below the transfer floor.
            loft(Y,Z,{{low,25.,13.,HardSteel},{rise,18.,13.,Primer},{reach,11.,11.,Edge},
                      {ahead,12.,10.,Primer},{stop,21.,14.,HardSteel},{stop+X*13.,18.,11.,Edge}});
            for(double s:{-1.,1.}){
                auto a=Y*(s*5.3);
                auto heel=low+a-Z*24.;
                V3 q=V3(128.,side*62.,17.)+a;
                V3 head=stop+a*.89;
                loft(Y,Z,{{heel,8.,13.,Edge},{heel+X*17.,6.,7.,Porcelain},
                         {q,3.,4.,Edge},{q+X*51.+Z*5.,4.,6.,Primer},
                         {head-Z*6.,7.,9.,HardSteel},{head+X*5.,7.,12.,Primer}});
                hull(Primer,heel+X*15.,reach+a-Z*2.,Y,5.3,6.,4.,3.6);
                hull(Edge,q,rise+a,X,5.2,5.,5.,4.);
                hull(Primer,q,ahead+a,Y,3.,4.,4.,4.);
                hull(Edge,q+X*48.+Z*4.,ahead+a,Y,3.4,4.,3.3,4.);
                auto sag=rise+a;
                for(auto point:{reach+a,ahead+a,head}){
                    spun(HardSteel,sag+Z*5.,point+Z*5.,1.24,1.24,7);
                    spun(Porcelain,sag+Z*5.54,point+Z*5.54,.88,.88,7);
                    sag=point;
                }
                for(int j=0;j<7;j++){
                    double f=.065+j*.14;
                    V3 A0=heel+(q-heel)*f;
                    V3 A1=rise+(reach-rise)*f+a;
                    hull(HardSteel,A0,A1,X,1.77,2.,2.1,2.);
                    if(j%2!=0)hull(Primer,A0,A1-X*9.,Y,1.23,1.65,1.16,1.74);
                }
            }
            // Lift landing, outer observation tower and pressure envelope.
            auto r=stop+X*3.;
            loft(X,Y,{{r-Z*17.,13.,21.,Edge},{r-Z*14.,29.,23.,HardSteel},
                      {r-Z*6.,33.,32.,Primer},{r+Z*5.,35.,32.,Edge},
                      {r+Z*11.,31.,26.,HardSteel},{r+Z*12.,24.,24.,Primer}});
            for(int k=0;k<2;k++){
                V3 p=r+Z*(k*5.3-3.1);
                galleryLine(p+Y*12.-X*17.,p-Y*12.-X*17.,Z,5.2,12,(k+1)*(w?7:3));
                galleryLine(p-Y*12.+X*17.,p+Y*12.+X*17.,Z,5.2,12,(k+1)*(w?1:6));
                hull(k?Edge:Mark,p+Y*13.-X*17.4-Z*2.6,p-Y*13.-X*17.4-Z*2.6,X,1.3,1.2,1.3,1.2);
            }
            for(int j:{-1,1}){
                auto n=r+X*(j*7.)+Y*side*11.;
                hull(Primer,n,n+Z*16.,Y,4.,7.,4.,5.);
                spun(Edge,n+Z*14.,n+Z*(22.+j*6.),1.43,.92,8);
                spun(Frost,n+Z*(22.+j*6.),n+Z*(23.+j*6.),.81,.81,8);
            }
            // The lift is a through gallery, never an unbacked room.
            auto r1=rise-Y*side*7.,r2=reach-Y*side*5.;
            auto r3=ahead-Y*side*5.,r4=stop-Y*side*8.;
            for(auto p:{r2,r3,r4}){
                if(w)galleryLine(p,r1,Z,6.,12,7);
                else galleryLine(r1,p,Z,6.,12,3);
                r1=p;
            }
        }
        // Passenger transfer through the middle. Room edges are fitted to
        // the chords. The steel rail and its stop blocks share the same datum.
        loft(X,up,{{C(-76.),21.,14.,Edge},{C(-49.),13.,9.,HardSteel},
                 {C(-29.),10.,7.,Seal},{C(44.),10.,7.,Primer},
                 {C(63.),21.,12.,Edge},{C(74.),25.,14.,HardSteel}});
        for(double j:{-1.,1.}){
            auto a=C(-53.)+X*5.1*j,b=C(53.)+X*5.1*j;
            if(j>0.)galleryLine(a,b,up,6.6,49,2);
            else galleryLine(b,a,up,6.6,49,8);
            hull(Edge,a+up*3.25,b+up*3.25,X,3.33,2.05,3.33,2.05);
            hull(HardSteel,a-up*3.4,b-up*3.4,X,3.71,1.75,3.71,1.75);
            hull(Primer,C(-72.)+X*3.8*j-up*6.,C(72.)+X*3.8*j-up*6.,X,2.44,3.27,2.44,3.27);
            hull(Edge,C(-71.)+X*3.8*j-up*7.8,C(71.)+X*3.8*j-up*7.8,X,3.32,1.4,3.32,1.4);
            for(int k=-6;k<=6;k++){
                V3 center=C(k*8.)+X*j*5.3;
                hull(k%3?HardSteel:Primer,center-up*3.9,center+up*4.4,X,2.,.75,1.8,.75);
                if(k%3==0)panel(k?Lamp:Frost,center-up*6.1,line,up,X*j,5.95,.69,2.6,.12,.054);
            }
        }
        for(double h:{-1.,1.}){
            V3 start=C(h*73.)+up*11.,mid=C(h*28.)+up*7.;
            hull(Porcelain,start,mid,X,7.,5.,4.8,2.);
            hull(Edge,mid,C(0.)+up*4.1,X,4.8,2.,4.8,2.);
            for(int i=1;i<=5;i++){
                V3 p=C(h*(28.+6.*i))+up*7.5;
                hull(Edge,p-up*4.,p+up*1.6,X,2.94,1.05,2.94,1.72);
            }
        }
    }
