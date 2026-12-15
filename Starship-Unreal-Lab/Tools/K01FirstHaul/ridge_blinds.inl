    // Split thermal cover for the central pump circuit only, on the EXACT roof
    // left by the glazed batch.  Both dimensions of a cloth panel taper. Concertina
    // packing between guided edges accommodates the differing arch lengths.
    static constexpr double ThirdStart=.319, ThirdEnd=.634, ThirdRadius=15.6;
    static constexpr int ThirdCount=11;
    void covers(bool extended,bool packed){
        constexpr double Step=1.84/12.;
        auto at=[](int k){return ThirdStart+(ThirdEnd-ThirdStart)*k/ThirdCount;};
        auto R=[](double t){return ThirdRadius*(.79+.21*FMath::Sin((t-ThirdStart)*UE_PI/(ThirdEnd-ThirdStart)));};
        auto normalAt=[&](double t,double a){return normal(t)*FMath::Cos(a)+wide(t)*FMath::Sin(a);};
        auto skin=[&](double t,double a,double h){
            return root(t)+normal(t)*6.1+normalAt(t,a)*(R(t)+h);
        };
        // Shoes seat on each arch, not on the panes. A continuous track sits
        // above the 54 cm compression booms, with a receiver on the centreline.
        for(int k=0;k<=ThirdCount;k++){
            const double t=at(k);
            for(int j=-10;j<=10;j++){
                double a=j*Step;
                if(j%2==0)brace(HardSteel,skin(t,a,.08),skin(t,a,.576),.166);
                if(j<10)brace(Edge,skin(t,a,.566),skin(t,a+Step,.566),.207);
            }
        }
        for(int k=0;k<ThirdCount;k++){
            double t=at(k),q=at(k+1);
            brace(HardSteel,skin(t,0.,.571),skin(q,0.,.571),.29);
            for(double d:{-1.,1.}){
                const double e=d*Step*10.;
                const V3 A=skin(t,e,.566),B=skin(q,e,.566);
                auto P=[&](double v,double a,double h){
                    // Bilinear in the same two ribs as the glass. Do not
                    // resample the curve across a straight run of guide wire.
                    return skin(t,a,h)*(1.-v)+skin(q,a,h)*v;
                };
                V3 N=normalAt((t+q)*.5,e);
                hull(HardSteel,A,B,N,.53,.84,.53,.84,.16);
                hull(Primer,P(.024,e,.798),P(.976,e,.798),N,.31,.854,.31,.854,.21,Edge);
                const double edge=e-d*.356/(.5*(R(t)+R(q)));
                brace(Edge,P(.014,edge,.924),P(.986,edge,.924),.102);
                // The fifth bay carries the pump service gallery. Keep it glazed
                // so operators can see the aisle and the service light from the pier.
                if(k==4)continue;
                if(packed){
                    // The visible end folds nest under the lower lip of the cassette.
                    // The rest of the stack is behind the coaming. Keep the stay
                    // bar recognisable in both positions and short of both ribs.
                    const double gap=.5*(R(t)+R(q));
                    auto fold=[&](int j){return edge-d*(.038+.147*j)/gap;};
                    for(int j=0;j<4;j++){
                        const double a=fold(j),b=fold(j+1);
                        double h0=(j%2)?.63:.85,h1=(j%2)?.85:.63;
                        V3 u=P(.029,a,h0),v=P(.971,a,h0),w=P(.971,b,h1),x=P(.029,b,h1);
                        V3 n=((v-u)^(x-u)).GetSafeNormal();
                        if((n|N)<0.)n=-n;
                        patch(Glass,u,v,w,x,n);
                    }
                    brace(Glass,P(.019,fold(4),.799),P(.981,fold(4),.799),.213);
                }
                if(!extended)continue;
                // Folds and end rail are one solid-colour draw batch,
                // screened by the eave when furled. The ridge vents stay open.
                constexpr int folds=12;
                auto angle=[&](double z){return edge*(1.-z)+d*.019*z;};
                for(int f=0;f<folds;f++){
                    double a=angle(f/double(folds)),b=angle((f+1.)/folds);
                    for(int h=0;h<2;h++){
                        double a0=h?(a+b)*.5:a, a1=h?b:(a+b)*.5;
                        double h0=h?.471:.56,h1=h?.56:.471;
                        V3 u=P(.014,a0,h0),v=P(.986,a0,h0);
                        V3 w=P(.986,a1,h1),x=P(.014,a1,h1);
                        V3 n=((v-u)^(x-u)).GetSafeNormal();
                        if((n|normalAt(t,(a0+a1)*.5))<0.)n=-n;
                        patch(Mark,u,v,w,x,n);
                    }
                }
                brace(Mark,P(.012,angle(1.),.56),P(.988,angle(1.),.56),.213);
            }
        }
    }
