// Triangular service end. Leave the lower cross arm open to sight.
    void passage(double x0,double y0,double z0,double span,int dir){
        auto p=[&](double d,double z){return L(x0,y0+d,z0+z);};
        hull(Primer,p(-span*.5,0.),p(span*.5,0.),Z,.39,2.26,.39,2.26,.16);
        for(int i=-1;i<=1;i+=2){
            V3 b=X*i*1.02;
            brace(Edge,p(-span*.5,.63)+b,p(span*.5,.63)+b,.077);
            brace(Mark,p(-span*.5,1.38)+b,p(span*.5,1.38)+b,.099);
            for(int j=0;j<=8;j++){
                V3 t=p(span*(j*.125-.5),0.)+b;
                brace(HardSteel,t,t+Z*1.42,.126);
                if(i==dir&&j%4==0)panel(Lamp,t+X*.12*dir+Z*.245,Y,Z,X*dir,.49,.14,.21,.028,.014);
            }
        }
    }
    void cabBridge(double x, int side, double top){
        const double e=x+20.1*side;
        V3 N=X*side;
        const double z=(top+16.)*.5,lead=(top-16.)*.5;
        auto p=[&](double d,double w,double h){
            return L(e+d*side,w-.92,z+h);
        };
        // The transfer supervisor overlooks the approach, rather than a blank
        // cap. Set the sash behind a tapered hood and two storm shutters.
        hull(Primer,p(-1.,0,0),p(1.8,0,-.4),Y,29.1,lead*2.,24.7,lead*1.8,.244);
        hull(HardSteel,p(1.67,0,-.4),p(2.28,0,-.4),Y,24.84,lead*1.8,24.28,lead*1.77,.244);
        hull(Edge,p(2.12,0,-.4),p(3.41,0,-1.),Y,24.42,lead*1.777,22.6,lead*1.51,.223);
        hull(Primer,p(3.32,0,-1.),p(3.93,0,-.87),Y,22.78,lead*1.535,22.3,lead*1.48,.218);
        auto f=[&](int m,double d,double w,double h,double a,double b,double t,double k=.16){
            panel(m,p(d,w,h),Y,Z,N,a,b,t,k,FMath::Min(.041,.18*t));};
        f(HardSteel,4.138,0,-.62,21.66,6.21,1.18,.74);
        f(Seal,4.292,0,-.78,21.06,5.39,.41,.52);
        for(int j=-3;j<=3;j++){
            const double a=j*2.748;
            const V3 A=p(4.57,a,-.821);
            V3 normal=(N*3.37-Z*.53).GetSafeNormal(), up=(Z*3.37+N*.53).GetSafeNormal();
            panel(Edge,A,Y,up,normal,2.73,3.68,.95,.25,.11);
            panel(Seal,A+normal*.046,Y,up,normal,2.54,3.55,.2,.25,.048);
            panel(j==-1?Lamp:j==1||j==-2?Frost:Glass,A+normal*.109,Y,up,normal,2.32,3.15,.24,.18,.052);
            panel(HardSteel,A+normal*.17-up*.66,Y,up,normal,2.44,.051,.15,.012,.008);
            if(j<3)hull(Edge,p(4.36,a+1.381,-2.6),p(5.01,a+1.381,1.02),Y,.118,.82,.28,.5);
        }
        hull(Porcelain,p(3.,0,2.7),p(6.31,0,1.06),Y,20.41,2.66,21.51,.75,.33);
        f(Edge,6.56,0,1.133,21.84,.58,.8,.16);
        f(Mark,6.68,0,1.04,12.13,.21,.26,.062);
        f(HardSteel,4.629,0,-2.84,21.71,.91,1.4,.19);
        for(int d:{-1,1}){
            f(Primer,4.67,d*9.8,-.64,1.52,5.,1.46,.35);
            f(Edge,4.831,d*9.8,-.74,.76,4.83,1.81,.19);
            f(Seal,4.881,d*9.8,-.24,.52,2.12,.24);
            f(d<0?Mark:Frost,4.94,d*9.8,-.147,.23,1.515,.27,.11);
            // Slat guides from the sash to the power conduit.
            hull(HardSteel,p(3.75,9.75*d,.34),p(.0,9.75*d,lead*1.),Y,.56,1.36,1.74,1.7);
            hull(Porcelain,p(4.,9.75*d,.88),p(.29,9.75*d,lead*1.),Y,.47,1.14,1.14,1.25);
        }
        const double h=z-3.66;
        passage(e+3.86*side,-.92,h,21.,side);
        for(int j=-1;j<=1;j++){
            V3 c=p(3.85,j*4.31,-3.96);
            hull(Edge,c+N*.2,c-N*2.7-Z*2.43,Y,.64,.67,.87,.76);
            if(j!=0)f(Lamp,5.,j*7.,-2.88,2.74,.115,.61,.023);
        }
        if(side>0){
            // Deck access and its closed louvres below the watch floor.
            for(int j=-1;j<=1;j++){
                f(HardSteel,3.99,4.18*j,-5.61,3.99,2.31,.79);
                f(Seal,4.125,4.18*j,-5.6,3.83,1.94,.3);
                for(int n=0;n<4;n++)
                    f(n==0&&j==0?Mark:Edge,4.213,4.18*j,-5.1-.35*n,3.31,.232,.33,.064);
            }
            const double y=-5.1;
            spun(HardSteel,L(x+3.,y,top),L(x+3.,y,top+3.2),1.62,.96,16);
            spun(Edge,L(x+3.,y,top+3.),L(x+3.,y,top+14.5),.46,.18,10);
            for(int a=0;a<3;a++){
                double h0=top+4.5+3.4*a,w=6.8-1.44*a;
                V3 q=L(x+3.,y,h0);
                brace(Edge,q+Y*w,q-Y*w,.227);
                brace(HardSteel,q+Y*w*.84,q-Z*1.19,.144);
                brace(HardSteel,q-Y*w*.84,q-Z*1.19,.144);
                for(int sign:{-1,1}){
                    V3 t=q+Y*w*sign;
                    spun(HardSteel,t-Z*.39,t+Z*1.28,.34,.34,10);
                    spun(a==1?Frost:Edge,t+Z*.55,t+Z*1.28,.38,.38,10);
                }
            }
        }
    }
    void endReceiver(){
        // Removable pressure capsule mounted across the locking end frame.
        const V3 port=L(253.06,-25.,-5.);
        spun(Seal,port-X*1.01,port+X*.32,9.16,8.81,24);
        spun(Edge,port+X*.314,port+X*1.13,8.73,8.35,24);
        spun(HardSteel,port+X*1.121,port+X*1.61,8.15,7.89,24,Seal);
        hull(Primer,port+X*1.56,port+X*2.43,Y,12.21,10.19,11.8,9.94,.32);
        for(int i=0;i<12;i++){
            double a=i*UE_PI/6.;
            V3 r=Y*FMath::Cos(a)+Z*FMath::Sin(a),u=X^r;
            V3 t=port+r*7.48+X*1.81;
            panel(i%3==1?Mark:Edge,t,u,r,X,2.73,.81,1.12,.19,.065);
            panel(i%3==0?Lamp:HardSteel,t+X*.12,u,r,X,1.19,.31,.28,.063,.029);
        }
        for(int v:{-1,1}){
            panelX(Seal,255.6,-25.+v*2.07,-5.,3.98,7.88,1.36,.61);
            panelX(Primer,255.78,-25.+v*1.96,-5.,3.79,7.62,.56,.54);
            panelX(Edge,255.97,-25.+v*1.96,-5.,3.37,6.9,.46,.41);
            panelX(HardSteel,256.03,-25.+v*2.03,-5.4,2.94,.7,.28,.14);
            panelX(Glass,256.11,-25.+v*2.03,-5.38,2.75,.485,.27,.1);
            for(int k=0;k<3;k++)
                panelX(k==1?Mark:HardSteel,256.01,-25.+v*1.96,-6.82-.31*k,2.84,.21,.38,.07);
            for(int k=0;k<4;k++){
                double x=190.+14.*k;
                const V3 D=V3(54,14,-1.3).GetSafeNormal(),A=Z^D;
                V3 base=L(x,-39.+14.*(x-187.)/54.,-5.);
                V3 t=base+A*(13.82*v);
                panel(HardSteel,t,D,Z,A*v,13.52,10.41,1.9,.89,.19);
                panel(Primer,t+A*.26*v,D,Z,A*v,13.12,9.96,1.11,.78,.13);
                panel(Seal,t+A*.42*v,D,Z,A*v,10.72,5.71,.82,.61,.07);
                for(int j=0;j<6;++j)
                    panel(j==4&&k==0?Mark:Edge,t+D*(j*1.71-4.22)+A*.56*v,D,Z,A*v,1.33,4.82,.64,.14,.071);
            }
        }
        // A service spine to the pressure tanks. Thin vertical drops follow
        // their respective circular mounting bands, never end in vacuum.
        for(int k=0;k<3;k++){
            V3 a=L(142.-k*8.3,-36.+k*1.3,-15.4);
            V3 b=L(a.X,-36.+k*1.3,-31.81);
            spun(Edge,a,b,.68,.68);
            for(int j=1;j<=3;j++){
                V3 q=a-Z*j*4.;
                spun(HardSteel,q,q-Z*.83,.96,.96,12);
            }
            V3 q=L(140.9,-37.,-27.-k*5.);
            hull(HardSteel,q-Y*5.22,q+Y*5.22,Z,1.12,14.,1.12,14.);
        }
    }
    void apron(){
        // Thin sampling fender and lift-off crane. A centre passage under two
        // unequal locking arms. Nothing crosses the width of the freight door.
        const V3 anchor=L(224.,3.,-4.47);
        const V3 elbow=L(233.,17.,-5.31), head=L(242.,33.,-9.45);
        for(int s:{-1,1}){
            V3 side=X*s*6.39;
            const V3 A=anchor+side, B=elbow+side*.92,C=head+side*.75;
            hull(HardSteel,A,B,Z,5.93,6.11,5.93,5.91);
            hull(Primer,B,C,Z,5.71,5.69,3.62,4.23);
            hull(Edge,B-Z*2.25,C-Z*1.55,Z,.87,6.11,.87,4.38);
            hull(Primer,A+Y*4.-Z*7.1,C,Z,2.78,3.94,2.14,3.9);
            hull(HardSteel,A-Z*7.43,A+Z*1.18,X,6.54,8.91,6.21,7.46);
            spun(Edge,B-X*3.91,B+X*3.91,3.4,3.42,16);
            spun(Seal,B+X*3.89,B+X*4.33,2.17,2.17,16,Mark);
            spun(Edge,B+Z*1.72,C+Z*1.3,.69,.39,12);
        }
        hull(HardSteel,head-X*7.,head+X*7.,Z,4.92,4.81,4.92,4.81,.2);
        hull(Edge,head-Z*8.,head+Z*7.6,X,11.45,5.48,8.66,4.23,.22);
        hull(Primer,head+Z*6.9,head+Z*10.9,X,8.61,4.21,5.55,3.53,.166);
        const V3 tower=head+Z*10.;
        for(int d:{-1,1}){
            V3 seat=tower+X*d*1.88;
            const V3 tip=seat-X*d*.68-Y*2.74+Z*16.;
            hull(HardSteel,seat,tip,Y,1.86,2.07,.97,1.28);
            brace(Edge,seat-Y*1.18,tip+Y*.14,.48);
            for(int j=0;j<3;j++){
                V3 mid=seat+(tip-seat)*(.2+.265*j);
                hull(j==1?Mark:Primer,mid,mid+(tip-seat)*.13,Y,2.12,2.31,1.98,2.21);
            }
            spun(HardSteel,tip-X*.78,tip+X*.78,.82,.89,10);
            V3 back=tip-Y*9.-Z*1.9;
            V3 jaw=tip+Y*9.6+Z*2.5;
            hull(Primer,back,jaw,X,1.26,1.6,1.21,1.46,.14);
            hull(Edge,seat+Z*7.,back,Y,.78,.79,1.15,1.14);
            hull(Edge,seat+Z*10.,jaw,Y,.66,.56,.61,.51);
            brace(Mark,tip+X*.62*d,back+X*.62*d,.24);
            hull(HardSteel,jaw-Z*1.42,jaw+Z*1.,X,1.53,1.69,1.53,1.69);
            spun(Lamp,jaw+Z*1.,jaw+Z*1.75,.43,.38,8);
        }
        // A loading boot with a larger half-spool beneath it.
        V3 coupler=head+Y*2.06-Z*4.8;
        spun(Seal,coupler-Y*1.07,coupler+Y*1.11,4.37,4.16,24);
        spun(Edge,coupler+Y*1.06,coupler+Y*1.78,4.17,3.67,24);
        spun(HardSteel,coupler+Y*1.75,coupler+Y*2.28,3.56,3.63,24,Seal);
        for(int i=0;i<12;i++){
            const double a=i*UE_PI/6.;
            V3 n=X*FMath::Cos(a)+Z*FMath::Sin(a);
            V3 h=coupler+n*3.18+Y*2.39;
            panel(i%3==0?Mark:Edge,h,Y^n,n,Y,.94,.26,.57,.08,.04);
        }
    }
