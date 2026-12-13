// The service hall between frames 18 and 36. All stations use the same
// haunches, two side walls, pressure datum and suspended crane clearance.
// The open section in between is cut to the equipment envelope of each quay.
struct PierWorks:Lockside {
    explicit PierWorks(Metal& metal,double side,int station):Lockside(metal,side,station){}
    static constexpr double bay=26.971;
    void stringer(double x,double z,double u,double h,double v,double r,int mat){
        hull(mat,p(x,v,z),p(u,v,h),A,r,r*1.61,r,r*1.61,.139);
    }
    void carrier(){
        front();
        skin(Seal,bay,7.437,17.291,14.86,.039,.272,.123,.032);
        for(int i=-3;i<=3;i++){
            const double x=bay+2.453*i;
            skin(HardSteel,x,5.232,2.421,10.3,.213,.356,.101,.028);
            skin(Primer,x,5.28,2.214,9.984,.343,.399,.18,.019);
            skin(Seal,x,5.31,1.999,9.253,.38,.444,.175,.02);
            skin(Edge,x,9.142,1.968,.064,.436,.484);
            for(double u:{x-.86,x+.86})
                skin(HardSteel,u,5.442,.078,7.262,.435,.49,.01,.009);
        }
        // Rolled terminal and continuous shoulder above the interaction zone.
        fold(18.375,35.625,{{.259,9.831,Seal},{2.183,9.831,Edge},{3.22,10.17,Primer},
            {3.384,10.81,Primer},{2.87,11.129,HardSteel},{.259,11.134,HardSteel}},Edge);
        front();
        for(double u:{18.72,35.28}){
            skin(Seal,u,5.04,.76,10.08,.261,3.09,.144,.072);
            skin(Edge,u,5.376,.622,9.231,3.068,3.174,.07,.026);
            skin(Primer,u,1.094,.784,2.185,2.464,3.347,.202,.065);
            skin(HardSteel,u,5.937,.32,6.983,3.148,3.261,.057,.034);
            skin(Mark,u,6.042,.169,6.412,3.25,3.277,.033,.012);
        }
        for(int j=-2;j<=2;j++){
            double u=bay+j*3.1;
            skin(Edge,u,9.838,2.927,.224,.451,2.786,.09,.04);
            skin(Seal,u,9.811,2.766,.169,2.76,2.83,.043,.014);
            skin(Frost,u,9.813,2.297,.071,2.823,2.856,.021,.011);
            skin(Seal,u,10.492,2.751,.275,3.102,3.331,.072,.033);
            skin(Primer,u,10.482,2.358,.181,3.302,3.346,.027,.011);
            for(double h:{12.067,12.523,13.287}){
                hull(Edge,p(u,.23,h),p(u,1.869,h),X,.174,.406,.155,.366);
            }
        }
        for(double h:{12.158,12.627,13.383})tube(h<13?Edge:Primer,18.36,35.72,1.547,h,.163,12);
    }
    void stairs(){
        // Two half-flights, a real landing, canted glass at the waiting room
        // and a shared well for checked freight below the second flight.
        const double tread=.319,rise=.173,base=.194;
        const double high=base+32*rise;
        const double start=19.39,half=start+16*tread,land=half+1.928,end=land+16*tread;
        front();
        fold(19.123,34.891,{{.32,5.289,Seal},{1.17,5.289,Edge},{1.39,5.391,Mark},
           {1.39,high,Primer},{.321,high,HardSteel}},Edge);
        skin(HardSteel,26.976,7.597,15.848,3.834,.314,.573,.183,.094);
        for(int j=0;j<9;j++){
            double x=20.073+1.713*j;
            skin(Glass,x,7.71,1.627,2.927,.56,.637,.139,.031);
            skin(Porcelain,x,6.28,1.686,.419,.616,.78,.076,.023);
            skin(Frost,x,8.924,1.482,.127,.621,.74,.041,.01);
            skin(Mark,x,6.965,1.638,.146,.623,.66,.029,.009);
            hull(Edge,p(x-.813,1.289,5.635),p(x-.813,.836,9.333),X,.082,.115,.133,.166);
        }
        skin(Primer,33.223,2.859,3.402,5.673,.465,2.843,.14,.035);
        skin(Seal,33.226,high,3.471,.495,1.274,3.12,.144,.046);
        for(int j:{-1,1}){
            double x=33.224+j*.699;
            skin(Seal,x,2.626,1.288,4.317,2.824,2.941,.148,.053);
            skin(HardSteel,x,2.69,1.117,4.102,2.938,2.971,.163,.014);
            skin(Mark,x,2.474,1.093,.937,2.945,3.007,.009,.016);
            skin(Porcelain,x,2.819,1.091,.134,3.,3.034,.007,.008);
            skin(Glass,x,3.347,.792,.491,2.968,3.016,.124,.011);
        }
        skin(Lamp,33.219,4.98,2.185,.142,2.84,2.929,.048,.024);
        for(int k=0;k<2;k++){
            double x=k?land:start,z=k?base+16*rise:base;
            for(double v:{1.509,2.983}){
                stringer(x,z-.126,x+16*tread,z+16*rise-.126,v,.242,HardSteel);
                stringer(x,z-.129,x+16*tread,z+16*rise-.129,v+.118,.093,Mark);
                for(double dz:{.646,1.103})
                    shaft(dz>1.?Porcelain:Edge,p(x,v,z+dz),p(x+16*tread,v,z+16*rise+dz),.05,9);
                for(int j=0;j<=16;j+=4)
                    shaft(Edge,p(x+j*tread,v,z+j*rise-.163),p(x+j*tread,v,z+j*rise+1.133),.045,9);
            }
            for(int j=0;j<16;j++){
                double u=x+tread*j;
                skin(Primer,u+.166,z+.012+rise*j,tread+.004,.079,1.504,3.044,.023,.015);
                skin(j%4?Porcelain:Mark,u+.016,z+.024+rise*j,.044,.058,1.539,3.051,.01,.009);
            }
        }
        skin(Mark,19.234,.105,.391,.207,1.422,3.061,.031,.012);
        skin(Mark,(half+land)*.5,base+16*rise-.113,1.961,.28,1.39,3.123,.055,.029);
        skin(Mark,(end+34.79)*.5,high-.113,34.83-end,.31,1.386,3.123,.071,.029);
        for(double v:{1.52,2.981}){
            hull(Edge,p(25.44,v,.00),p(25.44,v,base+16*rise),X,.298,.363,.183,.216);
            for(double d:{.646,1.103}){
                tube(Porcelain,half,land,v,base+16*rise+d,.047,9);
                if(v>2.)tube(Porcelain,end,34.81,v,high+d,.047,9);
            }
        }
        for(double u:{31.88,33.29,34.786})shaft(Edge,p(u,2.981,high-.139),p(u,2.981,high+1.116),.046,10);
        for(double u:{28.,30.3}){
            skin(HardSteel,u,1.412,2.175,2.812,.462,2.852,.182,.048);
            skin(Mark,u,1.435,2.017,2.521,2.821,2.931,.084,.029);
            for(int k=-2;k<=2;k++)skin(Edge,u+.356*k,1.473,.058,2.16,2.919,2.986,.021,.012);
        }
    }

// A passive alignment bench. The middle reflector is worked from a dry
    // cradle. The other side is a rib skeleton waiting for its silver face.
    void reflector(double x,double r,int order){
        V3 N=(A-X*(.162+.039*Hand)+Z*.087).GetSafeNormal(),U=perp(N,X),V=perp(N,perp(U,Z));
        V3 C=p(x,1.817,5.234);
        // Dished panels, viewed almost along their own plane from the gate.
        // The hollow behind the primary is supported on a common drum.
        auto shell=[&](double a,double t,double d){
            return C+(U*FMath::Cos(a)+V*FMath::Sin(a))*r*t+N*(.798*t*t-.382+d);
        };
        torus(C+N*.418,N,r,.162,.241,64,Edge);
        torus(C+N*.284,N,r-.121,.142,.265,64,Mark);
        torus(C+N*.302,N,r-.03,.045,.333,64,Porcelain);
        torus(C-N*.55,N,.811,.212,.376,36,Primer);
        for(int k=0;k<24;k++){
            constexpr double span=UE_PI*2./24.;
            const double a=k*span;
            const bool mounted=order==0||k%6>1;
            for(int j=0;j<5;j++){
                const double f=.187+j*.1626,g=f+.1626;
                if(mounted){
                    const double nu=.0032/g;
                    const V3 normal=(N-(U*FMath::Cos(a+span*.5)+V*FMath::Sin(a+span*.5))*(1.596*(f+g)*.5/r)).GetSafeNormal();
                    const V3 b=shell(a+nu,f,.0),c=shell(a+span-nu,f,.0),d=shell(a+span-nu,g,.0),e=shell(a+nu,g,.0);
                    W.Sections[j==4&&k%6==2?Edge:Porcelain].quad(b*100.,c*100.,d*100.,e*100.,normal);
                    W.Sections[Primer].quad(b*100.,c*100.,d*100.,e*100.,-normal);
                }
                if(j==1||j==3)
                    shaft(HardSteel,shell(a,g,-.14),shell(a+span,g,-.14),.057,7);
                if(j&&k%2==0)
                    hull(Edge,shell(a,f,-.129),shell(a,g,-.129),N,.204,.08,.189,.078);
                if(j==0)
                    hull(Edge,C-N*.608+(shell(a,f,.0)-C)*.51,shell(a,g,-.129),N,.196,.107,.21,.107);
            }
        }
        shaft(HardSteel,C-N*1.347,C-N*.252,.913,32);
        shaft(Edge,C-N*.265,C+N*.044,.676,24);
        const V3 receiver=C+N*(order==0?1.081:.895);
        for(int k=0;k<3;k++){
            double a=k*(UE_PI*2./3.)+.193;
            V3 hub=receiver+.232*(U*FMath::Cos(a)+V*FMath::Sin(a));
            for(double sign:{-1.,1.}){
                V3 tie=shell(a+.309*sign,.962,.0);
                shaft(HardSteel,tie,hub,.065,10);
                shaft(Mark,tie,FMath::Lerp(tie,hub,.157),.079,11);
            }
        }
        shaft(HardSteel,receiver-N*.238,receiver+N*.086,.493,24);
        shaft(Mark,receiver+N*.068,receiver+N*.232,.395,24);
        shaft(Seal,receiver+N*.212,receiver+N*.239,.305,24);
        torus(receiver+N*.246,N,.176,.047,.038,20,Lamp);
        for(double sign:{-1.,1.}){
            V3 head=p(x+sign*(r+.32),1.603,5.26);
            V3 foot=p(x+sign*(r+.32),1.704,.491);
            hull(Primer,foot,head,A,1.75,1.011,1.103,.428);
            hull(Edge,foot+Z*.324,p(x+sign*1.176,1.659,4.557),A,.501,.345,.313,.282);
            shaft(HardSteel,head+X*(sign*.318),C+U*(sign*(r-.193))+N*.398,.232,16);
            shaft(Seal,head-A*.337,head+A*.726,.561,20);
            shaft(Edge,head+A*.71,head+A*.942,.473,20);
            shaft(Mark,head+A*.926,head+A*.961,.246,18);
        }
        front();
        skin(Primer,x,.304,2*r+1.582,.617,.37,3.009,.203,.091);
        skin(Seal,x,.32,2*r+1.109,.251,2.98,3.062,.059,.021);
        for(int i=-3;i<=3;i++)
            skin(i?Edge:Lamp,x+i*.827,.298,.652,.079,3.051,3.098,.023,.01);
    }
    void workbench(){
        // Two paired bays share the crane. Relieve the smaller cell for the
        // technician's cabinet at the separation frame.
        reflector(23.357,3.252,0);
        reflector(31.396,2.406,1);
        front();
        skin(Edge,27.827,4.976,.563,9.792,.316,1.196,.093,.051);
        for(double s:{19.361,27.814,34.564}){
            skin(Primer,s,8.984,.574,1.466,.383,2.966,.101,.038);
            skin(Seal,s,8.897,.41,.962,2.943,3.025,.054,.018);
            skin(Lamp,s,8.814,.182,.695,3.006,3.051,.027,.012);
        }
        for(int k=0;k<3;k++){
            double z=.811+k*.343;
            tube(Edge,28.21,34.676,1.136,z,.139,12);
            for(double s:{28.587,30.453,32.409,34.309})
                hull(HardSteel,p(s,1.136,.579),p(s,1.136,1.734),X,.071,.472,.084,.471);
        }
    }
    void reservoir(double u){
        const V3 b=p(u,1.716,.66);
        for(int k:{-1,1}){
            double x=u+k*.68;
            hull(Edge,p(x,1.74,.0),p(x,1.74,1.418),X,.491,1.323,.294,.945);
            shaft(Edge,p(x,1.64,8.437),p(x,1.64,9.87),.088,10);
        }
        spun(HardSteel,b,b+Z*.64,.671,1.205,32);
        shaft(Edge,b+Z*.622,b+Z*7.029,1.205,32);
        spun(Primer,b+Z*7.018,b+Z*7.826,1.205,.446,32);
        shaft(Edge,b+Z*7.803,b+Z*8.912,.325,16);
        for(double z:{.754,2.817,4.856,6.846}){
            shaft(Primer,b+Z*(z-.142),b+Z*(z+.105),1.263,36);
            shaft(Seal,b+Z*(z+.089),b+Z*(z+.156),1.251,36);
        }
        shaft(HardSteel,b+A*1.195+Z*1.03,b+A*1.195+Z*6.591,.126,12);
        shaft(Frost,b+A*1.268+Z*1.236,b+A*1.268+Z*6.34,.086,12);
    }
    void farm(){
        // Two 2.4 m nutrient tanks flank a curved three-storey plant cabinet.
        // Keep the neutral access lighting on even when house 3 has no pump.
        reservoir(20.665);reservoir(33.41);
        tube(Edge,20.65,33.422,1.707,9.436,.213,16);
        for(double v:{.71,1.68}){
            tube(HardSteel,21.69,32.345,v,.257,.146,12);
            for(double u:{22.334,26.892,31.573})
                shaft(Edge,p(u,v,.248),p(u,v,9.436),.102,10);
        }
        for(int i=0;i<3;i++){
            const double x=23.891+3.104*i;
            front();
            skin(Primer,x,4.81,3.082,9.316,.437,.515,.124,.021);
            for(int j=0;j<3;j++){
                double z=.675+j*2.914;
                skin(Seal,x,z+1.357,2.939,2.695,.482,.592,.136,.023);
                skin(Glass,x,z+1.461,2.804,2.319,.581,.612,.137,.015);
                fold(x-1.506,x+1.506,{{.601,z-.162,HardSteel},{2.537,z-.162,HardSteel},
                    {2.832,z+.173,Primer},{2.839,z+.364,Porcelain},{.599,z+.365,Edge}},Primer);
                front();
                skin(Edge,x,z+.194,2.783,.153,2.806,2.899,.025,.019);
                skin(Seal,x,z+2.508,2.955,.218,.493,2.198,.059,.027);
                skin(Frost,x,z+2.386,2.836,.103,.722,2.17,.047,.009);
                for(int k=0;k<6;++k){
                    V3 root=p(x-1.158+k*.459,2.041+.069*(j%2),z+.337);
                    sprig(root,13*i+8*k+5*j);
                    sprig(root-A*.808,51+(13*i+8*k+5*j)%4);
                }
            }
        }
        for(int j=0;j<4;j++){
            double u=22.339+j*3.104;
            V3 prev=p(u,1.412,.154);
            for(int k=0;k<=15;++k){
                double a=UE_PI*(k/15.);
                V3 cur=p(u,1.563+1.618*FMath::Sin(a),4.715-4.398*FMath::Cos(a));
                hull(Edge,prev,cur,X,.149,.151,.149,.151);
                prev=cur;
            }
            shaft(Edge,prev,p(u,1.695,9.414),.131,11);
            shaft(Edge,p(u,1.626,.165),p(u,1.626,.659),.144,8);
        }
        front();
        for(double u:{22.157,31.821})
            skin(Porcelain,u,4.861,.295,9.67,.565,1.742,.114,.023);
    }
    void refit(){
        carrier();
        if(Route==0)stairs();
        else if(Route==1)workbench();
        else farm();
    }
};
