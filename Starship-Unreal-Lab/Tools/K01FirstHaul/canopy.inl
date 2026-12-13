// Longitudinal pressure galleries at the other end of the agricultural station.
// A single spined truss feeds the crop windows and the return line to the pier.
// Dimensions in station metres. Scarf joints and service collars share a datum.
struct WFCultivationArc : OrbitPier {
    explicit WFCultivationArc(Metal& Layers):OrbitPier(Layers){}
    void patch(int mat,V3 a,V3 b,V3 c,V3 d,V3 n){
        W.Sections[mat].quad(a*100.,b*100.,c*100.,d*100.,n);
    }
    // Spine swings past the far side of the dock. Its section is not aligned
    // to ship-up. Individual glazed houses are normal to the local bent.
    V3 root(double t){
        double a=(t-.778)*.87;
        return V3(165.+244.*FMath::Sin(a),-118.+247.*(1.-FMath::Cos(a)),-8.+54.*t-38.*(t-.68)*(t-.68));
    }
    V3 along(double t){return (root(t+.001)-root(t-.001)).GetSafeNormal();}
    V3 wide(double t){
        const V3 tangent=along(t);
        return perp(tangent,V3(.06,1.,-.82-.56*t));
    }
    V3 normal(double t){return along(t)^wide(t);}
    void house(int number,double lo,double hi,double radius,int count,int active){
        // Continuous tubes carried on saddle beams. The spine is visible between
        // modules and extends through every thrust bulkhead.
        auto side=[&](double t){return wide(t);};
        auto up=[&](double t){return normal(t);};
        const double size=radius;
        auto point=[&](double t,double h,double w){return root(t)+up(t)*h+side(t)*w;};
        auto axis=[&](double t){return point(t,6.1,0.);};
        auto radiusAt=[&](double t){return size*(.79+.21*FMath::Sin((t-lo)*UE_PI/(hi-lo)));};
        auto N=[&](double t,double angle){return up(t)*FMath::Cos(angle)+side(t)*FMath::Sin(angle);};
        auto shell=[&](double t,double a,double offset){
            return axis(t)+N(t,a)*(radiusAt(t)+offset);
        };
        constexpr int Arches=24;
        constexpr double Sweep=1.84;
        constexpr double step=2.*Sweep/Arches;
        auto frame=[&](double t,double width,bool main){
            for(int j=0;j<Arches;j++){
                double a=-Sweep+step*j;
                const V3 A=shell(t,a,.08),B=shell(t,a+step,.08);
                brace(main?Porcelain:Edge,A,B,width);
                if(main){
                    const V3 I=shell(t,a,-.81),J=shell(t,a+step,-.81);
                    brace(Primer,I,J,.23);
                    if(j%2==0)brace(HardSteel,A,J,.15);
                    else brace(HardSteel,I,B,.15);
                }
            }
        };
        for(int k=0;k<=count;k++){
            const double t=lo+(hi-lo)*k/count;
            bool main=k==0||k==count||k%4==0;
            frame(t,main?.54:.21,main);
            const V3 H=up(t),U=side(t),D=along(t);
            const double r=radiusAt(t);
            const V3 C=axis(t);
            const V3 deck=C-H*(.273*r);
            hull(main?Porcelain:Primer,deck-U*r,deck+U*r,H,.77,.92,.77,.92,.14);
            for(double d:{-1.,1.}){
                // Galvanised drainage gutters are seated directly on each bent.
                const V3 saddle=deck+U*(d*.96*r);
                if(main){
                    hull(Edge,saddle+H*.4,root(t)+U*(d*2.65)-H*4.,D,.72,.62,1.38,1.03,.14);
                    hull(Primer,saddle-U*(d*.33),root(t)+U*(d*3.)+H*.29,D,1.67,.84,1.31,1.95,.085);
                    panel(HardSteel,saddle+U*d,D,H,U*d,3.3,2.1,2.6,.22);
                    panel(Edge,saddle+U*(d*1.13),D,H,U*d,2.69,1.46,.21,.21);
                    panel(Seal,saddle+U*(d*1.21),D,H,U*d,2.14,.94,.16,.1);
                    panel(active,saddle+U*(d*1.26),D,H,U*d,1.84,.24,.11,.08,.031);
                }
            }
            if(k==0||k==count){
                // Segmented pressure caps, maintenance service doors and skylights.
                V3 out=D*(k==0?-1.:1.);
                for(int j=0;j<Arches;j++){
                    double a=-Sweep+j*step;
                    const V3 outer=shell(t,a,0.),outerB=shell(t,a+step,0.);
                    const V3 inner=deck+N(t,a)*1.52,innerB=deck+N(t,a+step)*1.52;
                    patch(j%6==0?Primer:Glass,outer,outerB,innerB,inner,out);
                    if(j%2==0)brace(Edge,outer+out*.11,inner+out*.11,.205);
                    if(j%3==0)brace(Porcelain,outer+out*.33,outerB+out*.33,.48);
                }
                V3 joint=deck+H*.64;
                spun(HardSteel,joint-out*.92,joint+out*.75,2.8,2.4,20,Porcelain);
                spun(Edge,joint+out*.63,joint+out*1.16,1.86,1.73,20,Seal);
                panel(Primer,joint+out*1.2,U,H,out,1.94,2.56,.16,.24);
                panel(active,joint+out*1.29+H*.72,U,H,out,1.46,.31,.12,.08,.02);
            }
            if(k==count)break;
            const double q=lo+(hi-lo)*(k+1)/count;
            auto axisQ=axis(q);
            auto Hq=up(q),Uq=side(q);
            const double rq=radiusAt(q);
            auto floorQ=axisQ-Hq*(rq*.273);
            const V3 tangent=(floorQ-deck).GetSafeNormal();
            for(int j=0;j<Arches;j++){
                const double a=-Sweep+j*step;
                const V3 A=shell(t,a,0.),B=shell(t,a+step,0.),P=shell(q,a,0.),Q=shell(q,a+step,0.);
                // Thermal sheathing over narrow arc segments, leaving a thin
                // transparent edge and enough of the beds visible behind it.
                bool foil=j<2||j>21||(j>=6&&j<10&&number==1&&k>4)||(j>16&&number==0&&k<2);
                patch(foil?(k%3==1?Edge:Primer):Glass,A,B,Q,P,N(t,a+step*.5));
                if(j%3==0||j==Arches-1)brace(foil?HardSteel:Porcelain,A,P,.219);
                if(j==Arches-1)brace(HardSteel,B,Q,.251);
                // The third range sits over the middle service locks. Its cooling
                // circuit drives an electrochromic roof. Alternating carrier
                // strips remain exposed regardless of shade position.
                if(number==1&&j>=2&&j<22&&k!=4&&!foil){
                    const V3 a1=shell(t,a,-.436), b1=shell(t,a+step,-.436);
                    const V3 a2=shell(q,a,-.436), b2=shell(q,a+step,-.436);
                    if(j%4!=1)patch(Mark,a1,b1,b2,a2,N(t,a+step*.5));
                    if(j==2||j==6||j==10||j==14||j==18){
                        brace(Edge,a1,a2,.14);
                        if(k%4==0)brace(Porcelain,a1,a1+N(t,a)*.485,.219);
                    }
                }
                if(!foil&&(j==4||j==14))brace(Edge,(A+B)*.5+N(t,a)*.11,(P+Q)*.5+N(q,a)*.11,.123);
            }
            // A warm aisle between staggered planting terraces. Pipe rack below.
            patch(Seal,deck-U*r,deck+U*r,floorQ+Uq*rq,floorQ-Uq*rq,H);
            for(double d:{-1.,1.}){
                const V3 A=deck+U*(d*r),B=floorQ+Uq*(d*rq);
                brace(HardSteel,A,B,1.39);
                brace(Edge,A+H*.55+U*(d*.21),B+Hq*.55+Uq*(d*.21),.47);
                brace(Primer,A-H*1.39,B-Hq*1.39,1.98);
                brace(Edge,A-H*2.44,B-Hq*2.44,.32);
                spun(Porcelain,A-H*2.34+U*(d*1.09),B-Hq*2.34+Uq*(d*1.09),.403,.403,10);
                V3 feed=root(t)+U*(3.25*d)-H*2.,feedQ=root(q)+Uq*(3.25*d)-Hq*2.;
                spun(Edge,feed,feedQ,1.01,1.01,12);
                spun(Edge,feed-tangent*.21,feed+tangent*.23,1.163,1.163,12);
                patch(Primer,A-H*2.19,B-Hq*2.19,feedQ,feed,(-H+U*d).GetSafeNormal());
                for(int row=0;row<4;row++){
                    const double delta=.164+.201*row;
                    const double slope=.108+.075*(3-row);
                    const V3 bed=deck+U*(r*d*delta)+H*(r*slope);
                    const V3 tail=floorQ+Uq*(rq*d*delta)+Hq*(rq*slope);
                    const double width=r*.165;
                    // Shallow perspective break between racks; illuminate the
                    // growing face from above, leave the frames and drains dark.
                    hull(Edge,bed,tail,U,width,.75,width,.75,.14);
                    spun(Primer,bed-U*(width*.5)+H*.38,tail-Uq*(width*.5)+Hq*.38,.084,.084,6);
                    V3 top=bed+H*.38,end=tail+Hq*.38;
                    V3 strip=(tail-bed)*.031;
                    if((k+number+row)%5!=0){
                        patch(Seal,top-U*(width*.49)+strip,top+U*(width*.49)+strip,
                              end+Uq*(width*.49)-strip,end-Uq*(width*.49)-strip,H);
                    }
                    for(int l=0;l<5;l++){
                        double v=(l+.5)/5.;
                        const V3 node=top*(1.-v)+end*v+U*(l%2==0?.292:-.292);
                        // Empty planting slots, low nursery rows and intermittent mature rosettes.
                        if((k+number+row)%5==0){
                            hull(Seal,node-tangent*.62,node+tangent*.62,U,width*.83,.33,width*.83,.33,.09);
                            continue;
                        }
                        V3 D0=perp(tangent,U);
                        V3 K=tangent^D0;
                        const double mature=(row+number)%3==0?1.29:1.03;
                        const int phase=11*l+7*k+3*row+number;
                        const double scale=mature*(1.+.21*FMath::Sin(phase*3.));
                        for(int branch=0;branch<7;branch++){
                            double a=phase*1.31+2.4*branch;
                            V3 sideShoot=D0*FMath::Cos(a)+tangent*FMath::Sin(a);
                            V3 spread=(K^sideShoot)*(.30+.058*(phase%3));
                            V3 start=node+K*.015;
                            V3 knuckle=node+sideShoot*(.215+.028*branch)+K*(.33*scale);
                            V3 leaf=knuckle+sideShoot*(.265+.052*branch)+K*((.828-.142*branch)*scale);
                            patch((branch+phase)%3==1?Primer:active,start,knuckle-spread,leaf,knuckle+spread,(K-sideShoot*.47).GetSafeNormal());
                            patch(branch==1?active:Primer,start,knuckle+spread,leaf,knuckle-spread,(sideShoot*.47-K).GetSafeNormal());
                        }
                    }
                    brace(Edge,bed+H*.33,tail+Hq*.33,.11);
                    if(row==0||row==2){
                        brace(HardSteel,top+H*(r*.406),end+Hq*(rq*.406),.43);
                        brace(active,top+H*(r*.406-.237),end+Hq*(rq*.406-.237),.134);
                        brace(Primer,top+H*(r*.406),top-H,.17);
                    }
                }
            }
        }
    }
    void span(double lo,double hi,int stations){
        for(int k=0;k<stations;k++){
            const double t=lo+(hi-lo)*k/stations,q=lo+(hi-lo)*(k+1)/stations;
            V3 A=root(t),B=root(q),T=along(t);
            spun(HardSteel,A-T*.38,B+T*.38,2.91,2.91,16);
            spun(Porcelain,A-T*.42,A+T*.49,3.71,3.71,16,Edge);
            for(double d:{-1.,1.}){
                V3 r=wide(t)*d*4.2-normal(t)*4.3,s=wide(q)*d*4.2-normal(q)*4.3;
                brace(Primer,A+r,B+s,.91);
                brace(Edge,A+r,B,.59);
                brace(Edge,A+r,A,1.08);
                spun(Edge,A+r-normal(t)*1.12,B+s-normal(q)*1.12,.41,.41,10);
            }
        }
    }
    void build(){
        // Two-tier tie into the outer lower stringer of the 48 m pressure room.
        const V3 A{-18.,-23.,-.6},B{29.,-23.,-.6};
        const V3 dock{6.,-50.,-8.5};
        gallery(A,dock,3.85,5);
        gallery(B,dock,2.69,5,false);
        for(V3 rootPort:{A,B}){
            hull(Primer,rootPort+Y*.18,rootPort-Y*4.,X,11.3,8.2,8.1,6.7,.12,Edge);
            carrier(rootPort-Y*1.9,root(0.),2.34,5);
        }
        gallery(root(0.),dock,3.29,6,false);
        V3 heel=root(.006),beam=along(.006);
        hub(heel,beam,7.46,10.6,2);
        V3 deck=dock-Z*6.;
        for(double d:{-1.,1.}){
            V3 knee=heel-beam*2.+wide(.006)*(d*5.);
            carrier(knee,deck+X*(d*5.),1.05,5);
            spun(Porcelain,knee,deck+X*(d*5.),1.32,1.32,12);
        }
        hub(dock,Z,9.2,15.42,3);
        for(int i:{0,1}){
            const V3 D=dock+X*(10.-23.*i)-Y*4.-Z*6.;
            cistern(D,Z,i?4.12:3.68,17.,Porcelain);
            spun(HardSteel,dock-Z*4.,D-Z*4.,2.6,2.6);
            gallery(D-Z*7.,root(.019),1.91,4,false);
        }
        span(0.,1.04,25);
        house(0,.018,.298,12.71,10,Lamp);
        house(1,.319,.634,15.6,11,Frost);
        house(2,.665,.969,13.56,10,Lamp);
        // Crosshead at the pressurised end, plus hinged arms for the
        // sunlight collectors at the two clear joints.
        const V3 tip=root(1.035),N=along(1.035),U=wide(1.035),K=normal(1.035);
        hub(tip,N,9.38,15.3,3);
        gallery(tip+N*5.,tip+N*22.,2.8,4,true);
        spun(Primer,tip+N*21.9,tip+N*27.,4.46,3.26,20);
        spun(Seal,tip+N*26.9,tip+N*28.,2.49,2.49,20,HardSteel);
        for(double sign:{-1.,1.}){
            cistern(tip+U*(sign*9.1),N,2.51,14.,Edge);
            carrier(tip+U*(sign*7.),tip+U*(sign*16.)+K*9.,1.15,3);
            cistern(tip+U*(sign*16.)+K*9.,N,2.16,12.,Porcelain);
        }
        for(double t:{.309,.650}){
            V3 L=along(t),D=normal(t),R=wide(t);
            V3 J=root(t);
            // Mast carrying the two water radiators on continuous pivots.
            V3 top=J+D*(t>.5?47.:34.)-R*13.;
            carrier(J-D*1.6,top,1.236,9);
            spun(Primer,top-L*4.,top+L*4.,1.88,1.88,16);
            for(double sign:{-1.,1.}){
                V3 direction=(L*sign-R*.313+D*.185).GetSafeNormal();
                V3 up=perp(direction,D+R*.47);
                V3 normal0=direction^up;
                V3 P=top+L*(sign*3.);
                const int length=t>.5?7:5;
                spun(HardSteel,P,P+direction*(5.38*length+2),.74,.74,10,Edge);
                for(int j=0;j<length;j++){
                    V3 C=P+direction*(4.95+5.38*j);
                    for(int side:{-1,1}){
                        V3 limb=C+up*(side*4.26);
                        hull(Edge,limb-direction*2.54,limb+direction*2.54,up,7.94,.49,7.94,.49,.24,HardSteel);
                        for(int d:{-1,1}){
                            V3 ref=limb+normal0*(d*.27);
                            panel(Seal,ref,direction,up,normal0*d,4.74,7.46,.1,.132,.034);
                            for(int k=-2;k<=2;k++)panel(HardSteel,ref+up*(k*1.43)+normal0*(d*.062),
                                direction,up,normal0*d,4.43,1.31,.107,.067,.022);
                        }
                    }
                    spun(Porcelain,C+direction*2.37,C+direction*2.79,.91,.91,12);
                }
            }
        }
    }
};
