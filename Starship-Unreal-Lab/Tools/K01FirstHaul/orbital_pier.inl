// In metres in the station's docking frame. All galleries are closed shells.
// A ship enters in the -X direction. Width of a small bay is measured on U,
// height on V; the local up direction can differ by 150 degrees between docks.
struct OrbitPier{
    Metal& W;
    const V3 X{1.,0.,0.},Y{0.,1.,0.},Z{0.,0.,1.};
    explicit OrbitPier(Metal& In):W(In){}
    static V3 perp(V3 A,V3 B){return (B-A*(B|A)).GetSafeNormal();}
    V3 right(V3 A){
        return perp(A,FMath::Abs(A.Z)<.90?Z:Y);
    }
    void panel(int Mat,V3 Centre,V3 A,V3 B,V3 N,double Width,double H,double Depth,double Chamfer=.18,double Rolled=.045){
        W.place(Centre*100.,A,B,N);
        W.pad(Mat,0,0,Width*100.,H*100.,-100.*Depth,0.,Chamfer*100.,Rolled*100.);
    }
    // A convex octagon at an arbitrary angle, with tapered cover and folded edges.
    using Loop=TArray<V3,TInlineAllocator<16>>;
    Loop ribbon(V3 C,V3 A,V3 B,double H,double L,double K){
        double w=H*.5,h=L*.5,k=FMath::Min(K,FMath::Min(w,h)*.82);
        Loop P;
        auto add=[&](double u,double v){P.Add((C+A*u+B*v)*100.);};
        add(-w+k,-h);add(w-k,-h);add(w,-h+k);add(w,h-k);
        add(w-k,h);add(-w+k,h);add(-w,h-k);add(-w,-h+k);
        return P;
    }
    void join(int Mat,const Loop& A,const Loop& B,V3 Core,bool Inner=false){
        for(int i=0;i<A.Num();++i){
            int j=(i+1)%A.Num();
            W.Sections[Mat].quad(A[i],A[j],B[j],B[i],((A[i]+A[j])*.5-Core*100.)*(Inner?-1.:1.));
        }
    }
    void band(int Mat,const Loop& A,const Loop& B,V3 N){
        for(int i=0;i<A.Num();++i){
            int j=(i+1)%A.Num();W.Sections[Mat].quad(A[i],A[j],B[j],B[i],N);
        }
    }
    void hull(int Mat,V3 A,V3 B,V3 Tangent,double W0,double H0,double W1,double H1,double k=.19,int End=-1){
        V3 L=(B-A).GetSafeNormal(),U=perp(L,Tangent),V=L^U;
        auto P=ribbon(A,U,V,W0,H0,FMath::Min(W0,H0)*k),Q=ribbon(B,U,V,W1,H1,FMath::Min(W1,H1)*k);
        join(Mat,P,Q,A);
        W.Sections[Mat].cap(P,-L,U);W.Sections[End<0?Mat:End].cap(Q,L,U);
    }
    void brace(int Mat,V3 A,V3 B,double r){
        const auto L=(B-A).GetSafeNormal();
        const V3 U=right(L),V=L^U;
        Loop R,S;for(int j=0;j<4;++j){
            V3 d=(U*(j==0||j==3?-1.:1.)+V*(j<2?-1.:1.))*(r*.5);
            R.Add((A+d)*100.);S.Add((B+d)*100.);
        }
        join(Mat,R,S,A);W.Sections[Mat].cap(R,-L,U);W.Sections[Mat].cap(S,L,U);
    }
    // Short collars frame pressure modules. Only distant narrow braces are square.
    void spun(int Mat,V3 A,V3 B,double RA,double RB,int n=12,int Tip=-1){
        V3 D=(B-A).GetSafeNormal(),U=right(D),V=D^U;
        Loop P,Q;
        for(int j=0;j<n;++j){
            double a=(j+.5)*2.*UE_PI/n;
            V3 N=U*FMath::Cos(a)+V*FMath::Sin(a);
            P.Add((A+RA*N)*100.);Q.Add((B+RB*N)*100.);
        }
        join(Mat,P,Q,A);W.Sections[Mat].cap(P,-D,U);W.Sections[Tip<0?Mat:Tip].cap(Q,D,U);
    }
    // Housed conveyance and return service. Windows are in offset rooms,
    // tension rods terminate on the circumferential frame, not on the glass.
    void gallery(V3 A,V3 B,double r,int count,bool inhabited=true){
        const V3 L=(B-A).GetSafeNormal(),P=perp(L,FMath::Abs(L.X)<.96?X:Z),T=L^P;
        const double bay=V3::Distance(A,B)/count;
        spun(Seal,A,B,.75*r,.75*r,10);
        for(int j=0;j<count;++j){
            V3 a=A+L*(bay*j), b=a+L*bay, c=(a+b)*.5;
            spun(j%4==0?Primer:HardSteel,a+L*(.053*bay),b-L*(.053*bay),r*.82,r*.82,10);
            spun(Edge,a-.034*bay*L,a+.034*bay*L,.94*r,.94*r,10);
            for(double s:{-1.,1.}){
                const auto u=T*s;
                brace(Edge,a+u*(1.03*r),b+u*(1.03*r),.115*r);
                brace(HardSteel,a+u*(1.03*r),a+u*(.75*r),.18*r);
                if(r>4.)brace(Seal,a+u*(.85*r)-P*(.45*r),b+u*(1.03*r),.13*r);
            }
            if(inhabited){
                panel(Seal,c+P*(.805*r),L,T,P,bay*.75,r*.58,r*.21,.16);
                for(int k=-1;k<=1;k++)panel((j*3+k+1)%4==0?Glass:j%5==2?Lamp:Frost,
                    c+P*(.829*r)+L*(k*bay*.216),L,T,P,bay*.165,FMath::Min(r*.17,1.24),r*.065,.055,0.);
            }
        }
    }
    void carrier(V3 A,V3 B,double r,int n){
        V3 L=(B-A).GetSafeNormal(),H=right(L),D=L^H;
        const double length=(B-A).Size();
        for(double s:{-1.,1.})for(double t:{-1.,1.}){
            V3 O=(H*s+D*t)*r;
            brace(HardSteel,A+O,B+O,.27*r);
            brace(Edge,A+O*1.104,B+O*1.104,.078*r);
        }
        for(int j=0;j<n;j++){
            V3 P=A+L*(length*j/n),Q=P+L*(length/n);
            for(double s:{-1.,1.}){
                double k=(j%2==0?1.:-1.);
                brace(Edge,P+(H*s+D*k)*r,Q+(H*s-D*k)*r,.115*r);
                brace(Edge,P+(H*k+D*s)*r,Q+(-H*k+D*s)*r,.115*r);
                brace(HardSteel,P+(D+H*s)*r,P+(-D+H*s)*r,.21*r);
                brace(HardSteel,P+(H+D*s)*r,P+(-H+D*s)*r,.21*r);
            }
        }
        spun(HardSteel,A,B,.27*r,.27*r,8);
    }
    void cistern(V3 C,V3 D,double r,double span,int mat){
        V3 A=C-D*(span*.5),B=C+D*(span*.5);
        spun(mat,A,B,r,r,16);
        for(double s:{-1.,1.}){
            V3 N=D*s,cap=C+N*(span*.5);
            spun(Edge,cap-N*(r*.22),cap,r*1.05,r*1.05,16);
            spun(mat,cap,cap+N*(r*.39),r,.78*r,16);
            spun(mat,cap+N*(r*.39),cap+N*(r*.58),.78*r,.42*r,16);
            spun(Seal,cap+N*(r*.58),cap+N*(r*.66),.42*r,.42*r,12,Edge);
            spun(HardSteel,cap-N*(span*.28),cap-N*(span*.226),r*1.054,r*1.054,16);
        }
    }
    // Each berth is a hollow tunnel. The shutter and the room beyond it
    // are at different depths. Face points out into the berth's own approach.
    void bay(V3 Tail,V3 Face,V3 LocalUp,double s,int Index,bool Open){
        const V3 N=Face.GetSafeNormal(),V=perp(N,LocalUp),U=V^N;
        auto P=[&](double u,double v,double d){return Tail+(U*u+V*v+N*d)*s;};
        auto Outline=[&](double d,double w,double h,double k){return ribbon(P(0,0,d),U,V,w*s,h*s,k*s);};
        const double rear=Open?7.:87.6;
        auto bandAt=[&](double a,double b,double w,double h,double k,int m){
            auto R=Outline(a,w,h,k),Q=Outline(b,w,h,k);
            join(m,R,Q,P(0,0,a));
            auto inR=Outline(a,33,19,3.),inQ=Outline(b,33,19,3.);
            band(HardSteel,R,inR,-N);band(Edge,Q,inQ,N);
            join(Seal,inR,inQ,P(0,0,a),true);
        };
        auto A=Outline(0,42,29,7),B=Outline(17,52,36,9),C=Outline(84,52,36,9),D=Outline(95,48,31,7);
        W.Sections[HardSteel].cap(A,-N,U);join(Edge,A,B,Tail);join(Primer,B,C,P(0,0,17));join(HardSteel,C,D,P(0,0,84));
        auto mouth=Outline(95,32.,18.5,3.),back=Outline(rear,32.,18.5,3.);
        band(Edge,D,mouth,N);join(Seal,back,mouth,P(0,0,rear),true);
        W.Sections[HardSteel].cap(back,N,U);
        for(int j=0;j<6;j++){
            double depth=21.+j*11.;
            for(double sign:{-1.,1.}){
                V3 up=sign*V,rightVec=sign*U;
                panel((j+Index)%4==1?Primer:HardSteel,P(sign*26.35,0,depth),N,V,rightVec,10.7*s,15.*s,1.*s,1.*s);
                panel(j==0?Mark:Edge,P(sign*26.5,3.95,depth),N,V,rightVec,9.4*s,1.42*s,.3*s,.14*s);
                panel(j==3?Porcelain:Edge,P(0,sign*18.53,depth),N,U,up,10.68*s,32*s,1.12*s,.9*s);
                panel(Primer,P(0,sign*18.84,depth),N,U,up,9.98*s,28*s,.6*s,.9*s);
                for(double d:{-1.,1.})brace(HardSteel,P(d*12,sign*19.1,depth-5.5),P(d*12,sign*19.1,depth+5.5),s*.72);
                if(Open){
                    panel(Edge,P(15.85*sign,0,depth),N,V,-rightVec,9.2*s,11.5*s,.64*s,.4*s);
                    panel(HardSteel,P(15.47*sign,0,depth),N,V,-rightVec,8.75*s,10.4*s,.6*s,.35*s);
                    panel(j%4==2?Lamp:Frost,P(15.02*sign,4.,depth),N,V,-rightVec,7.1*s,.53*s,.56*s,.07*s);
                    panel(Edge,P(0,8.92*sign,depth),U,N,-up,23.1*s,10.38*s,.49*s);
                    if(sign>0)panel(Frost,P(0,8.31,depth),U,N,-up,15.8*s,.68*s,.72*s,.16*s);
                }
            }
        }
        // Deep paired air seal and a protective launch bell outside it.
        bandAt(85.7,88.9,52.6,36.6,9.,HardSteel);
        bandAt(94.98,97.1,49.,32.,7.,HardSteel);
        bandAt(97.13,97.65,40.,25.,5.,Primer);
        for(double sign:{-1.,1.}){
            const auto it=[&](int Mat,double u,double z,double d,double w,double h,double th,double chamfer=.15){
                panel(Mat,P(sign*u,z,d),U*sign,V,N,s*w,s*h,s*th,s*chamfer,.06*s);
            };
            // A set of independently recessed plates across the closed leaves.
            it(Seal,7.96,0,rear+.14,15.88,18.3,.24);
            for(int k=0;k<4;k++){
                const double z=-6.+4.*k;
                it(k==1?HardSteel:Primer,7.84,z,rear+.37,k==3||k==0?13.2:14.9,3.87,.35,.35);
                it(Edge,8.,z+1.4,rear+.52,12.2,.21,.24);
            }
            it(Mark,.34,0,rear+.79,.32,15.36,.85);
            it(HardSteel,18.22,0,98.15,2.97,18.9,.76,.68);
            it(Edge,18.22,0,98.4,1.56,16.7,.52);
            for(int n=0;n<3;n++)it(n==0?Mark:Open?Frost:Seal,18.22,-5+n*5.,98.58,.62,3.87,.31);
            it(Mark,20.84,0,97.52,1.94,14.53,.65,.33);
            it(Seal,18.24,11.27,97.81,5.8,4.42,.88,.83);
            it(Edge,18.24,11.27,98.18,4.7,3.54,.43,.45);
            it(Open?Frost:Lamp,18.24,11.27,98.62,2.47,.71,.68);
            it(HardSteel,9.52,-14.,97.42,17.33,2.86,.84);
            for(int n=0;n<4;n++)it(n==2?Primer:Edge,3.73+n*3.85,-14.,97.79,3.31,1.28,.63);
            it(Seal,11.,11.1,98.,6.3,1.34,.75);
            it(Frost,11.,11.1,98.18,4.1,.43,.39);
            // Outboard winches are set on both lower arrises, not across the opening.
            V3 rail=P(sign*18.6,-10.5,104.);
            hull(HardSteel,P(18.6*sign,-10.5,94),rail,U,3.6*s,4.8*s,2.1*s,2.5*s,.22);
            hull(Edge,rail,P(sign*18.6,-10.5,108),U,1.*s,1.6*s,.63*s,1.3*s,.16,Open?Frost:Mark);
        }
        panel(Seal,P(0,13.92,97.8),U,V,N,26*s,3.54*s,1.21*s,.45*s);
        for(int j=0;j<11;++j){
            int Lit=(Index*5+j*7)%13;
            panel(Lit<5?Glass:Lit<10?Frost:Lamp,P(-11.+2.2*j,13.98,98.02),U,V,N,1.88*s,1.17*s,.35*s,.09*s,0.);
        }
        for(int j:{0,1,2})bandAt(25.+j*23.,26.47+j*23.,54.37,39.45,9.7,HardSteel);
    }
    // The transfer drum has multiple decks, a separate gasket behind the
    // observation strip and a crown carrying the ventilation feeds.
    void hub(V3 C,V3 L,double r,double length,int levels){
        const auto A=C-L*(length*.5),B=C+L*(length*.5),U=right(L),V=L^U;
        const double h=length/levels;
        spun(Seal,A,B,.885*r,.885*r,24);
        for(int j=0;j<levels;++j){
            auto P=A+L*(j*h);
            spun(HardSteel,P,P+L*h*.08,r,r,24);
            spun(j%3==1?Primer:Edge,P+L*h*.08,P+L*h*.43,r,r*.954,24);
            spun(HardSteel,P+L*h*.43,P+L*h*.54,r*.954,r*.939,24);
            spun(Primer,P+L*h*.77,P+L*h*.98,r*.89,r*.98,24);
            for(int q=0;q<24;q++){
                const auto a=2.*UE_PI*q/24.;
                auto N=U*FMath::Cos(a)+V*FMath::Sin(a),T=L^N;
                V3 F=P+N*r*.892+L*h*.649;
                if(q%6==0){
                    panel(Seal,F+.14*r*N,T,L,N,r*.157,.97*h,r*.2,r*.023);
                    panel((j+q)%3==0?Mark:Primer,F+.16*r*N,T,L,N,r*.113,.76*h,.05*r);
                }else{
                    for(int l:{-1,0,1}){
                        int b=(q*23+j*9+l+8)%13;
                        panel(b<4?Glass:b<7?Lamp:Frost,F+T*(.072*r*l),T,L,N,.058*r,FMath::Min(.137*h,1.8),.058*r,.046,0.);
                    }
                }
            }
        }
        for(double k:{-1.,1.}){
            V3 end=C+L*(k*length*.5);
            spun(Edge,end,k*L*(.19*r)+end,.978*r,.79*r,24);
            spun(HardSteel,k*L*(.19*r)+end,k*L*(.34*r)+end,.792*r,.772*r,24);
            spun(Seal,k*L*(.34*r)+end,k*L*(.35*r)+end,.619*r,.618*r,24,Primer);
        }
    }
    void artery(V3 A,V3 B,double r,int n){
        V3 D=(B-A).GetSafeNormal(),U=right(D),V=D^U;
        double h=(A-B).Size()/n;
        gallery(A,B,r,n);
        for(int i:{-1,1}){
            auto Dir=U*i;
            spun(Edge,A+Dir*(1.43*r),B+Dir*(1.43*r),.21*r,.21*r,8);
            spun(HardSteel,A+Dir*(1.81*r),B+Dir*(1.81*r),.16*r,.16*r,8);
            for(int j=0;j<n;j++){
                V3 C=A+D*(j+.5)*h;
                hull((j+i)%5==0?Porcelain:Primer,C-D*(h*.48)+Dir*(1.07*r),C+D*(h*.48)+Dir*(1.07*r),U,.48*r,1.11*r,.47*r,1.04*r);
                brace(HardSteel,C-D*(.5*h)+Dir*(.66*r),C-D*(.5*h)+Dir*(2.07*r),r*.23);
                brace(Edge,C-D*(.5*h)+Dir*(1.8*r),C+D*(.5*h)+Dir*(1.11*r),r*.143);
                for(double sign:{-1.,1.})
                    brace(HardSteel,C-D*(.45*h)+Dir*1.12*r+V*.61*sign*r,C+D*(.45*h)+Dir*1.12*r+V*.61*sign*r,.13*r);
            }
        }
    }
    // An annulus is built from conical returns, so the bore stays open.
    void torus(V3 C,V3 N,double r,double span,double depth,int sections,int mat){
        V3 P=right(N),Q=N^P;
        auto shaft=[&](int j,double k,double d){
            double a=2.*UE_PI*j/sections;
            return (C+N*d+(P*FMath::Cos(a)+Q*FMath::Sin(a))*k)*100.;
        };
        for(int i=0;i<sections;i++){
            auto normal=shaft(i,1.,0.)-C*100.;
            double f=depth*.5;
            for(int k:{-1,1}){
                W.Sections[mat].quad(shaft(i,r,k*f),shaft(i+1,r,k*f),shaft(i+1,r+span,k*f),shaft(i,r+span,k*f),k*N);
                double d=k==1?r+span:r;
                W.Sections[HardSteel].quad(shaft(i,d,-f),shaft(i+1,d,-f),shaft(i+1,d,f),shaft(i,d,f),normal*k);
            }
        }
    }
    void skirt(V3 C,V3 N,double r){
        V3 P=right(N),Q=N^P;
        torus(C,N,r*.86,.15*r,7.2,56,Edge);
        torus(C+N*1.8,N,.821*r,.082*r,6.37,56,HardSteel);
        torus(C,N,1.043*r,.026*r,1.9,56,Primer);
        for(int j=0;j<14;j++){
            double a=j*2.*UE_PI/14;
            auto radial=P*FMath::Cos(a)+Q*FMath::Sin(a);
            auto T=N^radial;
            auto B=C+radial*r*.947+N*3.82;
            panel(Seal,B,T,radial,N,r*.364,r*.092,1.68,.4);
            for(int l=-2;l<=2;l++)panel((j*4+l+3)%7>4?Lamp:Glass,B+N*.154+T*l*r*.069,T,radial,N,r*.056,r*.051,.38,.09);
            brace(Primer,C+radial*(r*.71)-N*5.,C+radial*(r*1.066),r*.034);
        }
    }
    void cradle(V3 O,V3 A,V3 R,double s,int i,bool open){
        V3 L=A.GetSafeNormal(),V=perp(L,R),U=V^L;
        bay(O,L,V,s,i,open);
        for(double hand:{-1.,1.}){
            auto c=O+(U*14.3*hand-L*7.)*s;
            hull(HardSteel,c,O+U*16.*hand*s+L*16.*s,V,11.*s,9.*s,16.*s,13.*s,.27);
            cistern(O+U*hand*19.*s+L*1.5*s,L,3.86*s,13.4*s,Primer);
        }
    }
    void splice(V3 C,V3 axis,double radius){
        hub(C,axis,radius,radius*1.96,4);
        V3 T=right(axis);
        for(int j=0;j<4;j++){
            auto P=C+T*(j%2?-1.:1.)*radius*.84+(T^axis)*(j/2?-1.:1.)*.78*radius;
            cistern(P,axis,radius*.186,1.75*radius,j==1?Porcelain:Edge);
            for(double d:{-1.,1.})brace(HardSteel,C+axis*radius*.74*d,P+axis*radius*.74*d,.143*radius);
        }
    }
// This room is a protected volume. The transfer equipment behind it
    // plugs into four exterior posts instead of capping the cargo aperture.
    void backplane(){
        const V3 J{-77.,0.,9.};
        hull(Seal,J-X*5.,J+X*9.,Y,33.,25.,47.,30.,.23,HardSteel);
        hub(J-X*5.,X,17.,16.,2);
        for(double k:{-1.,1.}){
            const V3 H=Y*k;
            const V3 q=J+H*19.;
            // Ends on wpart 568/574, width 10 m; stop on the rear side.
            hull(HardSteel,q+X*4.,{-48.65,19.*k,8.},Y,9.7,19.,8.6,18.,.14,Primer);
            hull(Primer,q+X*6.+H*3.,{-52.,21.*k,8.},Y,6.7,16.,6.,13.,.26);
            for(double z:{-5.,5.}){
                brace(Edge,J+V3(6.,k*22.,z),{-51.,k*22.,8.+z},1.9);
                brace(Seal,J+V3(6.,k*23.,z),{-51.,k*23.,8.+z},.52);
            }
            for(int j=0;j<4;j++){
                const double xx=-56.-4.12*j;
                panel(j==0?Mark:HardSteel,{xx,k*23.98,9.},X,Z,H,.77,13.84,1.93,.12);
            }
            hull(HardSteel,{-70.,k*14.,21.},{-48.65,k*14.,19.},Y,9.,5.,14.,5.8,.18);
            // Ladder rack anchored to the underside, outside the cargo sweep.
            carrier({-69.,k*17.,-5.83},{-22.,k*17.,-5.81},2.06,5);
            hull(Primer,{-36.,k*17.,-5.34},{24.,k*17.,-5.43},Y,7.6,5.12,6.2,5.30,.21);
            for(int j=0;j<5;j++){
                const V3 pocket(-26.+j*11.,k*16.8,-8.27);
                panel(HardSteel,pocket,X,H,-Z,10.46,5.44,1.82,.59);
                panel(Primer,pocket-Z*.24,X,H,-Z,9.85,4.8,.33,.31);
            }
        }
    }
    // Structure A. Transfer spine with staggered crowns, not repeated floors.
    void spindle(){
        const V3 C{-134.,-88.,21.},D=V3(-.13,-.23,1.).GetSafeNormal();
        auto P=[&](double h){return C+D*h;};
        artery(P(-255),P(252),18.,25);
        splice(C,D,50.);
        artery({-78.,-10.,9.},C,11.,6);
        gallery({-80.,-9.,13.},P(67),6.5,7);
        gallery(P(19),{-91.,113.,35.},8.3,8);
        carrier(P(-137),{-75.,-17.,4.},4.42,10);
        const V3 U=perp(D,X),V=D^U;
        int count=0;
        for(double h:{-175.,-70.,67.,152.}){
            auto root=P(h);
            double a=FMath::DegreesToRadians(-34.+count*98.);
            hub(root,D,37.,39.,3);
            for(int i:{0,1}){
                double aa=a+i*UE_PI;
                auto N=FMath::Cos(aa)*U+FMath::Sin(aa)*V;
                auto t=(N*.91+U*.41+D*(i?.19:-.13)).GetSafeNormal();
                auto g=root+N*(54.+6.*i);
                gallery(root+N*22.,g,10.,3);
                brace(Edge,root+N*25+D*15,g+N*14.-D*7.,4.2);
                cradle(g,t,D,(count==1?.93:count==0?1.25:1.01),count*2+i,(count+i)%3!=2);
            }
            count++;
        }
        V3 down=P(-217);
        skirt(down,D,69);
        for(int j=0;j<6;j++){
            V3 t=U*FMath::Sin(j*UE_PI/3.)+V*FMath::Cos(j*UE_PI/3.);
            V3 k=down+t*48.-D*42.;
            carrier(down+t*28.,k,3.,4);
            cistern(k,D,12.45,70.,j%3?Primer:Porcelain);
            brace(Edge,down+t*48.-D*32.,down+t*65.,4.);
        }
        splice(P(224),D,27.);
        spun(Seal,P(234),P(287),19.,9.,12,Primer);
        for(int j=-1;j<=1;j++){
            V3 r=P(282.)+V*8.1*j;
            spun(Edge,r,r+D*(36.-11.*j*j),.93,.78,7,Lamp);
        }
        for(int i:{-1,1}){
            V3 E=P(210)+V*(111.*i);
            carrier(P(208),E,4.86,9);
            for(int j=0;j<4;j++){
                V3 r=E-V*(19.*i*j);
                hull(j==3?Primer:HardSteel,r+D*4,r+D*(43.-7.*j),U,3.72,17.68,2.6,15.,.09);
                for(int k=0;k<4;k++)brace(Edge,r+U*2+D*(7.+k*(10.-1.9*j))-V*8.,r+U*2+D*(7.+k*(10.-1.9*j))+V*8.,.38);
            }
        }
    }
    // B. A nearly closed, skewed transfer loop, open to the mast on the port side.
    // The selected bay rides on a separate crossfeed with an open sightline.
    void arc(){
        const V3 C{-169.,-18.,-23.},N=V3(1.,.46,-.32).GetSafeNormal(),R=perp(N,Y),T=N^R;
        auto radial=[&](double degrees){
            const double a=FMath::DegreesToRadians(degrees);
            return R*FMath::Cos(a)+T*FMath::Sin(a);
        };
        auto P=[&](double a,double radius,double d){return C+radial(a)*radius+N*d;};
        splice(C,N,47.);
        gallery(C,{-78.,0.,9.},14.,6);
        carrier(C+T*26,{-80.,-13.,14.},5.3,9);
        gallery(C,{-89.,121.,41.},8.61,8);
        torus(C+N*17.,N,51,8.,10.,52,Edge);
        torus(C+N*19.,N,61,2.,3.,52,HardSteel);
        for(int k=0;k<12;k++){
            brace(Primer,P(k*30.,40.,19.),P(k*30.,62.7,19.),4.);
        }
        for(int i=0;i<32;i++){
            const double a=33.+i*9.,b=a+9.;
            V3 outward=radial(a+4.5);
            V3 p=P(a,192.,0), q=P(b,192.,0);
            // Two separated closed lines. Loading galleries occupy the thick outer arc.
            gallery(p,q,13.4,2);
            brace(Edge,P(a,206.,-7.),P(b,206.,-7.),3.);
            brace(HardSteel,P(a,172.,8.),P(b,172.,8.),4.);
            brace(Primer,P(a,164.,-5.),P(b,164.,-5.),3.6);
            brace(Edge,P(a,164.,-5.),P(b,172.,8.),1.8);
            brace(HardSteel,P(a,164.,-5.),P(a,206.,-7.),3.1);
            if(i%2==0){
                hull(Edge,p-N*8.,p+N*15.,radial(a),26.,13.,34.,15.,.2,HardSteel);
                if(i%4==2){
                    double off=i%12==2?5.:-3.;
                    V3 S=P(a,193.,10.);
                    auto L=(N*.98+radial(a)*.36+T*off*.026).GetSafeNormal();
                    cradle(S,L,radial(a),i%8==6?1.21:.91,i,i%12!=6);
                }
            }
            if(i==0||i==7||i==15||i==22||i==31){
                V3 e=(p+q)*.5;
                artery(C+outward*33,e,9.9,7);
                carrier(P(a+4.5,44.,-28.),P(a+4.5,192.,-7.),4.,9);
                hub(e,outward,23.,32.,2);
            }else if(i%4==0){
                V3 J=(p+q)*.5;
                hull(HardSteel,J,J+outward*37.,N,22.,23.,13.,16.,.28);
                cistern(J+outward*42.,N,13.4,51.,Edge);
            }
        }
        for(int j:{-1,1}){
            double a=j==1?33.:321.;
            splice(P(a,192,1),N,26.);
            carrier(P(a,193.,-5.),{14.,168.,j*107.-14.},4.,6);
        }
    }
    // C. The three vaults are non-coplanar. The sparse side is the antenna side.
    void cluster(){
        const V3 C{-156.,-63.,-60.},L=V3(.52,.24,.83).GetSafeNormal();
        splice(C,L,58.);
        artery(C+30*L,{-78.,-12.,4.},12.3,6);
        carrier(C+Y*33.,{-78.,15.,-2.},5.,7);
        gallery(C,{-89.,119.,42.},9.,11);
        V3 Arms[]={{.18,-.72,.85},{-.46,.02,-.94},{.86,-.63,-.09},{-.69,.79,.68}};
        int i=0;
        for(auto ray:Arms){
            auto D=ray.GetSafeNormal(),U=perp(D,X),V=D^U;
            double length=i==0?275.:i==1?167.:i==2?194.:244.;
            V3 A=C+D*52.,J=C+D*(length*.64),B=C+D*length;
            artery(C+D*18.,B,13.,12);
            V3 branch=J+U*26.;
            splice(J,D,28.);hub(B,D,21.,29.,2);
            carrier(C+U*41.,branch,5.,7);
            for(int s:{-1,1}){
                auto root=J+D*(s>0?(length*.33):2.);
                double size=s==1?1.13:.87;
                auto arm=V*(s*36.)+U*14.;
                gallery(root,root+arm,9.,2);
                auto dir=(U+V*(s*.67)+D*.21).GetSafeNormal();
                cradle(root+arm,dir,D,size,i+3*s,s>0||i==1);
                brace(Edge,root+arm+dir*(27.*size)-D*9.,root-D*19.,4.5);
            }
            for(int s:{-1,1}){
                auto e=A+D*42.-U*16.+V*(s*11.);
                cistern(e,D,10.,53.,s==1?Porcelain:Primer);
                for(double d:{-19.,19.})brace(Seal,e+D*d,A+D*(d+42.),4.);
            }
            V3 end=B+D*16.;
            spun(HardSteel,end-D*8.,end+D*35.,13.,4.);
            spun(Edge,end+D*35.,end+D*58.,2.,1.,8,Frost);
            i++;
        }
        carrier(C+V3(-39.,0.,0.),C+V3(-228.,-38.,147.),6.,16);
        skirt(C+L*36.,L,68.);
        for(int k=0;k<6;k++){
            V3 A=right(L)*FMath::Cos(k*UE_PI/3.)+(L^right(L))*FMath::Sin(k*UE_PI/3.);
            brace(Edge,C+L*28.+A*49.,C+L*36.+A*67.,3.);
        }
    }
};
