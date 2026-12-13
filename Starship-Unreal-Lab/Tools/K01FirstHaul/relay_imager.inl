// A second receiving head at the end of the observatory's long baseline.
    // Leave a continuous beam path out into space. The two elevation journals
    // take the weight through the back cone; no strut crosses the reflector.
    void outboardReceiver(){
        const V3 center(544.,118.,-9.);
        const V3 axis=V3(-.86,.182,.467).GetSafeNormal();
        const V3 hinge=(Z^axis).GetSafeNormal(),elev=axis^hinge;
        const V3 pivot=center-axis*42.;
        // Rooted at the pressure station of the forward passenger transfer.
        // A lower return chord picks up the bearing from below. Both chords
        // terminate on the shoulders of each machined bent.
        const V3 foot(224.,77.,39.);
        const V3 a(269.,98.,-16.),b(321.,122.,-106.),c(415.,126.,-147.);
        const V3 toe=pivot-Z*112.;
        auto span=[&](V3 p,V3 q,double w0,double h0,double w1,double h1,int n){
            const V3 t=(q-p).GetSafeNormal(),s=perp(t,Y),u=t^s;
            auto pt=[&](double l,double y,double z){
                return p+(q-p)*l+(w0+(w1-w0)*l)*y*s+(h0+(h1-h0)*l)*z*u;
            };
            hull(HardSteel,p-t*2.,q+t*2.,s,w0*.61,h0*.67,w1*.61,h1*.67,.27);
            for(double y:{-1.,1.}){
                for(double z:{-.415,.415}){
                    hull(z>0?Primer:Edge,pt(0.,y*.405,z)-t*.8,pt(1.,y*.405,z)+t*.8,s,w0*.205,h0*.22,w1*.205,h1*.22);
                    if(z>.0)spun(Porcelain,pt(0.,y*.42,.51),pt(1.,y*.42,.51),.54,.67,8);
                }
                for(int l=0;l<n;l++){
                    const double lo=double(l)/n,hi=double(l+1)/n,mid=(lo+hi)*.5;
                    auto web=[&](double f,double v){return pt(f,.393*y,.387*v);};
                    hull(Edge,web(lo,-1.),web(mid,1.),s,1.18,1.4,1.7,1.64);
                    hull(Edge,web(mid,1.),web(hi,-1.),s,1.7,1.6,1.22,1.42);
                    if(l%2==0)hull(HardSteel,web(lo,-1.),web(lo,1.),s,2.,2.2,2.,2.45);
                    if(y<0.){
                        const V3 face=web(mid,-1.)-s*2.38;
                        panel(HardSteel,face,t,u,-s,8.,1.93,2.,.21,.08);
                        panel(l%3?Frost:Lamp,face-s*.096,t,u,-s,6.4,.74,.51,.13);
                    }
                }
            }
            for(int k=0;k<n;k++){
                double f=(k+.5)/n,dx=(q-p).Size()/n-.62;
                const V3 h=pt(f,0.,.37);
                panel(k%7==1?Mark:Porcelain,h,t,s,u,dx,.705*(w0+(w1-w0)*f),2.3,.57,.18);
            }
        };
        span(foot,a,15.,17.,22.,13.,4);
        span(a,b,22.,13.,28.,23.,6);
        span(b,c,28.,23.,31.,19.,5);
        span(c,toe,31.,19.,26.,26.,9);
        // A coolant return is carried by the inner edge of the curved
        // support. A high chord returning onto the lower lift base gives
        // the outrigger two independent bearings.
        const V3 landing(221.,74.,-19.);
        for(double j:{-1.,1.}){
            auto joint=[&](V3 p,double f){return p+Y*(j*f);};
            V3 p=joint(landing,6.2),k=joint(a,8.1),m=joint(b,10.3),t=joint(c,11.3);
            auto bend=joint(V3(276.,104.,-82.),9.2);
            hull(Edge,p,bend,Y,11.,14.,6.,8.4);
            hull(Primer,bend,m,Y,6.,8.4,9.6,10.);
            hull(HardSteel,bend,k,Y,7.19,8.13,4.4,5.);
            hull(Primer,k,t,Y,4.36,5.,5.,6.34);
            hull(Edge,m*.47+t*.53,k*.24+t*.76,Y,3.82,3.11,3.83,3.75);
            spun(Porcelain,bend-X*3.,bend+X*3.,6.1,6.1,12);
            for(int i=0;i<3;i++){
                V3 z=Z*(4.+i*1.96);
                spun(i==1?Primer:Edge,p+z,k+z,.81,.82,10);
                spun(i==1?Primer:Edge,k+z,t+z,.82,.83,10);
                spun(i==1?Primer:Edge,t+z,joint(toe,8.)+z,.83,.84,10);
            }
        }
        span(toe,pivot,26.,26.,14.,12.,7);
        auto knuckle=[&](V3 p,double r){
            spun(HardSteel,p-Y*(r+.7),p+Y*(r+.7),r,r,16);
            for(double s:{-1.,1.}){
                V3 y=Y*s;
                spun(Edge,p+y*r,p+y*(r+3.),r*.93,r*.85,16);
                spun(Porcelain,p+y*(r+2.8),p+y*(r+4.),r*.715,r*.70,16);
                spun(HardSteel,p+y*(r+3.85),p+y*(r+4.52),r*.58,r*.50,16);
                spun(Mark,p+y*(r+4.4),p+y*(r+4.84),r*.31,r*.31,16,Edge);
            }
        };
        knuckle(a,11.6);knuckle(b,15.4);knuckle(c,15.6);knuckle(toe,17.2);
        // Split base for the outboard angular drive. The apex lies aft of
        // the back surface even at full span. The trunnion is a single shaft.
        spun(Primer,pivot-hinge*42.,pivot+hinge*42.,10.5,10.5,24);
        for(double s:{-1.,1.}){
            const V3 u=hinge*s,q=pivot+u*32.;
            loft(X,Y,{{toe+u*9.,23.,12.,Edge},{toe+Z*21.+u*17.,20.,14.,Primer},
                       {q-Z*27.,12.,10.,Edge},{q+Z*4.,24.,11.,HardSteel}});
            spun(Edge,q-u*8.,q+u*7.,15.4,15.4,24,HardSteel);
            spun(Mark,q+u*7.,q+u*10.,13.1,11.5,24);
            spun(Primer,q+u*10.,q+u*13.,10.22,9.36,24,Edge);
            spun(HardSteel,q+u*13.,q+u*14.7,7.,6.8,24);
            for(int j=0;j<4;j++){
                const V3 p=toe+u*14.3+X*(j*3.5-5.);
                spun(j==2?Mark:Edge,p,p+Z*26.+u*7.,1.27,1.03,10);
            }
        }
        // Fixed centre, polished track and removable backing sectors.
        const V3 wasA=A,wasB=B,wasV=V,wasO=O;
        O=center;V=axis;A=elev;B=hinge;
        auto skin=[](double r){return r*r/(4.*91.);};
        ring({{7.,-51.,Edge},{21.,-51.,HardSteel},{28.,-37.,Primer},{28.,-27.,Mark},
              {31.,-24.,Edge},{34.,-12.,HardSteel},{28.,-5.,Porcelain},{15.,2.,Seal},
              {12.,1.9,HardSteel},{11.,-21.,Edge},{7.,-21.,Seal},{7.,-51.,Seal}},64);
        ring({{24.,-36.,Primer},{30.,-35.,Primer},{30.,-29.,Edge},{26.,-29.,Primer},{24.,-36.,Primer}},64);
        ring({{13.5,.62,Seal},{13.5,-3.7,HardSteel},{45.,-.8,Edge},{71.,9.,Primer},
              {94.8,21.8,Edge},{95.,24.81,Seal},{76.,15.66,Seal},{57.,8.75,Seal},
              {38.,3.74,Seal},{19.,.75,Seal},{13.5,.62,Seal}},108);
        ring({{94.,25.8,Edge},{94.5,21.,Primer},{97.,19.,HardSteel},{98.,24.84,Porcelain},
              {96.,26.75,Porcelain},{94.,25.8,Edge}},108);
        // Pressed aluminium facets. Manufactured gaps bounded in metres,
        // including the much smaller petals in the shadow of the feed.
        constexpr int slices=36;
        for(int i=0;i<slices;i++){
            const double x=i*tau()/slices,y=(i+1)*tau()/slices,mid=(x+y)*.5;
            for(int j=0;j<7;j++){
                double r=14.+j*11.52,q=r+11.3;
                double f=x+.123/r,g=y-.123/r;
                const int mat=((i*31+j*23)%37==1||j==0)?Edge:Porcelain;
                const auto a0=r,a1=q;
                const double l=skin(r)+.70,h=skin(q)+.70;
                // The front sheet opens towards +V. The keel uses -A cosine.
                flange(mat,a1,h,a0,l,f,g,3);
                flange(Primer,a0,l,a0,l-.76,f,g,3);
                flange(Edge,a1,h-.77,a1,h,f,g,3);
            }
            auto belly=[&](double t,double r,double z){return pos(t,r,skin(r)-z);};
            V3 low=belly(x,22.,27.),up=belly(x,55.,16.),end=belly(x,96.,4.9);
            hull(i%6?Primer:Mark,low,up,tangent(x),3.35,5.24,2.16,3.6);
            hull(Primer,up,end,tangent(x),2.16,3.62,1.32,2.53);
            brace(Edge,up,belly(x,39.,4.),1.64);
            brace(Edge,up,belly(x,75.,5.),1.39);
            brace(HardSteel,up,belly(y,55.,16.),1.66);
            if(!(i%3)){
                belt(Edge,97.54,23.,3.42,4.43,x+.008,y-.008,3);
                belt(i%6?Lamp:Frost,97.17,25.96,.91,1.55,x+.023,y-.023,3);
                hull(HardSteel,belly(mid,55.,15.),belly(mid,55.,3.1),radial(mid),1.,1.3,1.1,1.11);
            }
        }
        // Bipod stays carry the feed and a coaxial waveguide back to the
        // inner ring. The phase centre is at 91 m from the vertex.
        for(int i=0;i<3;i++){
            const double x=i*tau()/3.+.61;
            const V3 head=pos(x,6.,88.3);
            for(double y:{-1.,1.}){
                const double angle=x+y*.106;
                V3 p=pos(angle,88.,skin(88.)+.43);
                hull(HardSteel,p-V*1.4,p+V*3.2,tangent(angle),5.,6.,2.64,3.5);
                spun(Edge,p+V*2.8,head,1.21,.69,10);
                spun(HardSteel,p+V*2.86,head*.53+p*.47,1.47,1.1,10);
            }
            spun(Primer,head-V,head+V*10.,1.44,1.22,10);
        }
        ring({{.24,77.,HardSteel},{5.,78.,Mark},{6.33,83.,Edge},{7.3,88.,Primer},
              {7.,94.,Mark},{6.23,95.,Edge},{5.2,98.,Porcelain},{3.94,98.,Seal},{2.,90.,Seal},{.24,90.,Seal},{.24,77.,Seal}},36);
        ring({{6.61,87.4,Lamp},{7.64,87.4,Lamp},{7.64,89.,Lamp},{6.61,89.,HardSteel},{6.61,87.4,Edge}},36);
        spun(Edge,center+axis*89.,center+axis*94.,1.5,.85,12,Frost);
        A=wasA;B=wasB;O=wasO;V=wasV;
    }
