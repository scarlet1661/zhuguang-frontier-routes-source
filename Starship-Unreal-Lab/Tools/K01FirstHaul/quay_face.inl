// Pressure-bay cladding. Each quad joins two real sections of the
    // casting. Stepped seams have a dark bed, edge return and rolled lip.
    void plating(V3 a,V3 b,V3 c,V3 d,V3 n,int m,int num,double rise,double gap=3.3){
        auto point=[&](double t,double g,double w){
            V3 v=a*(1.-t)+b*t, u=d*(1.-t)+c*t;
            return v*(1.-g)+u*g+w*V3(0.,0.,1.);
        };
        patch(Seal,a,b,c,d,n);
        const double s=FMath::Max(2.,FMath::Min((b-a).Size(),(c-d).Size()));
        const double w=FMath::Max(2.,FMath::Min((d-a).Size(),(c-b).Size()));
        const double lip=FMath::Min(gap*.81,rise*.67);
        for(int j=0;j<num;j++){
            auto bed=[&](int edge,double shrink,double h){
                double t=(edge==0||edge==3)?double(j)/num+shrink/s:double(j+1)/num-shrink/s;
                return point(t,(edge<2?shrink/w:1.-shrink/w),h);
            };
            // At a seam a fastened side returns down to the gasket bed.
            for(int k=0;k<4;k++){
                int k2=(k+1)%4;
                V3 x=bed(k,gap*.5,.0),y=bed(k2,gap*.5,.0);
                V3 u=bed(k,gap*.5,rise-lip),v=bed(k2,gap*.5,rise-lip);
                V3 dir=(p(x)+p(y))*.5-p(point((j+.5)/num,.5,0.));
                patch(HardSteel,x,y,v,u,dir);
                patch(m==Porcelain?Primer:Edge,u,v,bed(k2,gap*.5+lip,rise),bed(k,gap*.5+lip,rise),dir.GetSafeNormal()+n.GetSafeNormal());
            }
            patch(m,bed(0,gap*.5+lip,rise),bed(1,gap*.5+lip,rise),
                  bed(2,gap*.5+lip,rise),bed(3,gap*.5+lip,rise),n);
        }
    }
    void roll(Course a,Course b,int c,int flank,int knee,int base,int roof,double raise){
        for(int j=0;j<5;++j){
            int m=j==0?roof:(j==1?knee:(j==2?flank:(j==3?c:base)));
            V3 q=a.point(j),v=a.point(j+1),x=b.point(j+1),y=b.point(j);
            int count=j==0?6:j==1?4:j==2?6:j==3?1:6;
            plating(q,v,x,y,M.N,m,count,raise);
        }
    }
    // Port-side pilot house. Faceted pressure window follows the lip above
    // the observation gallery, with two cab lights behind a separate sun screen.
    void stationWatch(){
        // The observation deck projects beyond its supporting airlock.
        auto wrap=[&](int m,double h0,double h1,double k0,double k1,int segs){
            for(int i=0;i<4;i++){
                auto q=[&](int j,double w,double z){
                    const double e[]{1621.,1813.,2404.,3048.,3225.};
                    const double f[]{179.,456.,466.,406.,77.};
                    return V3(e[j],z,FMath::Max(19.,f[j]+w));
                };
                V3 a=q(i,k0,h0),b=q(i+1,k0,h0),c=q(i+1,k1,h1),d=q(i,k1,h1);
                if(segs<1){
                    patch(m,a,b,c,d,M.N+M.V*(k0-k1)*(.01));
                }else{
                    plating(a,b,c,d,M.N,m,(i==0||i==3)?1:segs,5.4,3.4);
                }
            }
        };
        // The lower ledge and window mullions step around both ends.
        wrap(HardSteel,734.,857.,-273.,-5.,0);
        wrap(Edge,857.,871.,-5.,1.,0);
        wrap(Primer,871.,949.,1.,15.,3);
        wrap(Seal,949.,974.,15.,-14.,0);
        wrap(Glass,974.,1135.,-14.,-43.,0);
        wrap(HardSteel,1135.,1161.,-43.,51.,0);
        wrap(Edge,1161.,1172.,51.,56.,0);
        wrap(Primer,1172.,1287.,56.,-16.,2);
        wrap(HardSteel,1287.,1323.,-16.,-292.,0);
        const double e[]{1621.,1813.,2404.,3048.,3225.};
        const double f[]{179.,456.,466.,406.,77.};
        for(int j=0;j<4;j++){
            int n=(j==1||j==2)?5:2;
            for(int k=0;k<n;k++){
                double t=double(k)/n;
                const double u=e[j]*(1.-t)+e[j+1]*t;
                const double z=f[j]*(1.-t)+f[j+1]*t;
                V3 A=p({u,949.,z+18.}),B=p({u,1155.,z-15.});
                F.rod(k?HardSteel:Edge,A,B,k?7.4:11.3,8);
                double w=(e[j+1]-e[j])/n, v=(f[j+1]-f[j])/n;
                auto glass=[&](double l,double h,double h0,double h1,int m){
                    auto g=[&](double s,double y){
                        return V3(u+w*s,y,z+v*s-13.-(y-974.)*29./161.);
                    };
                    patch(m,g(l,h0),g(h,h0),g(h,h1),g(l,h1),M.N);
                };
                glass(.08,.92,1018.,1024.,HardSteel);
                if((k==2&&j==1)||(k==0&&j==2))glass(.37,.79,1094.,1107.,Lamp);
                if(!k||k==3)glass(.15,.73,996.,1008.,Frost);
            }
        }
        // Two bulkheads divide the quarters. Inspection hatches are underneath.
        for(double u:{1813.,2399.,3035.}){
            double at=u>2600.?398.:451.;
            F.rod(Edge,p({u,531.,142.}),p({u,857.,at-7.}),18.3,10);
            M.pad(HardSteel,u,710.,69.,316.,109.,238.,9.,4.);
        }
        // Airlock on the narrow walkway beside the moving track.
        M.pad(HardSteel,1896.,294.,567.,832.,213.3,269.,63.,7.);
        M.pad(Seal,1900.,303.,474.,773.,264.,279.,56.,9.);
        for(int j=0;j<3;j++){
            M.pad(Primer,1912.,394.+92.*j,414.,89.,275.,291.,4.,2.1);
        }
        M.pad(Edge,1900.,129.,215.,341.,272.,305.,41.,13.);
        M.pad(HardSteel,1900.,117.,175.,316.,302.,310.,21.,4.);
        M.pad(Seal,1900.,81.,134.,242.,309.,313.,19.,3.);
        M.pad(Primer,1900.,80.,120.,226.,312.,316.,13.,2.);
        M.pad(Glass,1900.,126.,72.,53.,315.,318.,6.,1.);
        M.pad(Edge,1860.,73.,8.,31.,315.,323.,1.,.6);
        M.pad(Lamp,1900.,233.,115.,9.,310.,318.,1.,.5);
        M.pad(Mark,1899.,-40.,151.,8.,313.,319.,1.,.68);
        F.rod(HardSteel,p({1654.,327.,322.}),p({1654.,675.,322.}),8.,8);
        for(int i=0;i<3;i++){
            double v=356.+149.*i;
            F.rod(Edge,p({1654.,v,266.}),p({1654.,v,322.}),7.,8);
        }
        M.pad(HardSteel,2461.,-58.,1713.,31.,69.,486.,6.,2.);
        M.pad(Edge,2461.,-48.,1714.,17.,478.,498.,3.,1.);
        for(double u:{1680.,2220.,2650.,3208.}){
            V3 a=p({u,-214.,122.}),b=p({u,-69.,456.});
            F.rod(Edge,a,b,12.,8);
        }
        // One metre top rail, knee rail, toe board. Return into a landing at port.
        for(int j=0;j<=11;j++){
            double u=1616.+153.*j;
            F.rod(Edge,p({u,-58.,473.}),p({u,67.,473.}),4.,8);
            if(j==0||j==11){
                for(double v:{12.,67.})F.rod(Edge,p({u,v,473.}),p({u,v,j?90.:269.}),4.,8);
            }
        }
        for(double v:{12.,67.})
            F.rod(v>30.?Mark:Edge,p({1614.,v,473.}),p({3301.,v,473.}),4.,8);
        // Fine seams in the recess define the real floor spacing.
        for(int j:{0,1,2}){
            M.pad(Edge,2417.,233.+93.*j,534.,31.,157.,248.,6.,3.);
            M.pad(HardSteel,2417.,241.+93.*j,486.,9.,243.,250.,.92,.41);
        }
    }
    // Extruded webs are continuous from the docking truss into the main
    // joists. The outboard web interrupts a darker service recess.
    void mountBoom(){
        for(int j=0;j<2;j++){
            double u=2634.+272.*j;
            M.pad(HardSteel,u,258.,87.,952.,76.,246.,23.,10.);
            M.pad(Primer,u,217.,44.,833.,221.,265.,8.,5.);
            for(int i=0;i<7;i++){
                double v=239.+121.*i;
                M.pad(HardSteel,u,v,54.,53.,64.,198.,8.,3.);
                if(i<4)F.nut(u,v,262.,4.1);
            }
        }
        // The rail shoe, gusset and bearing pin are at the three actual
        // elevations of the upper chord, heel and kneebrace.
        for(double v:{-126.,274.,567.}){
            M.pad(HardSteel,2770.,v,323.,191.,68.,279.,21.,9.);
            M.pad(Edge,2770.,v,296.,153.,260.,298.,21.,7.);
            M.pad(Seal,2770.,v,191.,134.,297.,306.,13.,3.);
            for(int j:{-1,1}){
                double u=2770.+112.*j;
                M.pad(Primer,u,v,54.,158.,280.,336.,11.,4.);
                F.rod(Edge,p({u,v,332.}),p({u,v,356.}),20.,12);
                F.nut(u,v,354.,9.6);
            }
        }
    }
    void freightBed(){
        // The hoses enter the heel manifold and branch into the plant room.
        M.pad(Seal,2546.,1089.,463.,699.,112.,211.,18.,4.);
        for(int i=0;i<3;i++){
            double u=2394.+152.*i;
            double y=1294.-87.*i;
            int finish=i==2?HardSteel:Edge;
            const double radius=i==1?26.:16.;
            auto k=[&](double a,double b){return p({a,b,249.});};
            auto bend=[&](double start,double end,double angle,double a0,double a1){
                auto arc=[&](double u0){
                    return k(start+angle*FMath::Cos(u0),end+angle*FMath::Sin(u0));
                };
                V3 old=arc(a0);
                for(int j=1;j<=7;j++){
                    V3 f=arc(a0+(a1-a0)*(j/7.));
                    V3 dir=(f-old).GetSafeNormal();
                    F.rod(finish,old-dir*3.4,f+dir*3.4,radius,12);
                    old=f;
                }
            };
            V3 B=k(3080.,y);
            F.rod(finish,k(u,721.),k(u,y-65.),radius,12);
            bend(u+65.,y-65.,65.,UE_PI,.5*UE_PI);
            F.rod(finish,k(u+65.,y),B,radius,12);
            F.rod(Primer,k(u,710.),k(u,794.),radius+7.,12);
            F.rod(finish,B,B-M.N*213.,radius,12);
            F.rod(HardSteel,B-M.N*171.,B-M.N*46.,radius+7.,12);
            for(double f:{2737.,3025.}){
                F.rod(Primer,k(f-37.,y),k(f+23.,y),radius+5.,12);
                F.rod(i==1?Mark:Edge,k(f-9.,y),k(f+6.,y),radius+6.,12);
            }
        }
        M.pad(HardSteel,2492.,716.,473.,124.,76.,289.,19.,7.);
        M.pad(Primer,2492.,721.,432.,99.,274.,292.,14.,4.);
        for(int j=0;j<=7;j++){
            double t=2270.+j*55.;
            M.pad(Edge,t,709.,26.,64.,281.,301.,3.,1.);
        }
        // Hose saddle goes to the pressure bay, supported by the longitudinal.
        M.pad(Edge,2895.,1190.,69.,640.,4.,216.,6.,2.);
        M.pad(HardSteel,2895.,1185.,54.,501.,209.,299.,9.,6.);
        M.pad(Primer,2895.,1191.,29.,472.,286.,304.,4.,2.);
        for(int j:{0,1,2,3}){
            F.nut(2895.,1005.+89.*j,302.,5.1);
        }
        for(double u:{2385.,2503.}){
            F.rod(Primer,p({u,-246.,233.}),p({u,662.,233.}),26.,16);
            V3 A=p({u,-246.,233.});
            for(int j=1;j<=9;j++){
                double a=j*UE_PI/18.;
                V3 q=p({u,-246.-91.*FMath::Sin(a),142.+91.*FMath::Cos(a)});
                V3 e=(q-A).GetSafeNormal();
                F.rod(Primer,A-e*2.4,q+e*2.4,26.,16);
                A=q;
            }
            F.rod(Edge,A,A-M.N*109.,26.,14);
            F.rod(HardSteel,A-M.N*1.3,A-M.N*62.,37.,12);
            F.rod(Edge,p({u,-206.,233.}),p({u,-228.,233.}),32.,14);
            F.rod(Edge,p({u,569.,233.}),p({u,588.,233.}),31.,14);
            for(int j=0;j<3;j++){
                double h=43.+j*233.;
                M.pad(Edge,u,h,87.,54.,122.,269.,8.,4.);
                M.pad(HardSteel,u,h,78.,44.,257.,276.,7.,3.);
            }
        }
    }
    void apron(Course hem){
        // Longitudinal bearing rests against the old pressure wall. The face
        // plate is interrupted by a recessed expansion joint above the crown.
        const Course fold{2159.,2323.,1434.,-310.,-98.,506.,211.};
        const Course bend{2205.,2358.,1444.,-346.,-99.,527.,178.};
        const Course seat{2222.,2370.,1457.,-366.,-98.,532.,134.};
        const Course fillet{2286.,2481.,1541.,-399.,-87.,563.,130.};
        const Course splay{2365.,2602.,1613.,-452.,-77.,598.,151.};
        const Course bevel{2372.,2660.,1644.,-462.,-72.,636.,147.};
        const Course chine{2530.,3070.,1713.,-689.,-32.,801.,91.};
        const Course root{2631.,3320.,1761.,-766.,22.,899.,16.};
        course(hem,fold,HardSteel);course(fold,bend,Edge);course(bend,seat,HardSteel);
        course(seat,fillet,Seal);course(fillet,splay,HardSteel);
        course(splay,bevel,Primer);
        roll(bevel,chine,HardSteel,HardSteel,HardSteel,HardSteel,Primer,7.3);
        roll(chine,root,Primer,Primer,Primer,HardSteel,Primer,8.8);
        const Course aft{2654.,3370.,1758.,-844.,32.,935.,-598.};
        course(root,aft,HardSteel);
        const Course mount{2306.,2441.,1830.,-281.,-144.,600.,-1102.};
        course(aft,mount,HardSteel);
        for(int j=0;j<7;j++){
            double u=196.+279.*j;
            M.pad(Edge,u,2329.,188.,19.,151.,163.,2.,1.);
            M.pad(HardSteel,u,2246.,43.,124.,129.,172.,4.,1.);
            M.pad(Primer,u,2247.,33.,111.,168.,179.,2.,1.);
        }
        for(int j=0;j<5;j++){
            double u=166.+365.*j;
            M.pad(Seal,u,-555.,296.,51.,126.,133.,7.,1.);
            M.pad(HardSteel,u,-558.,280.,37.,129.,138.,3.,1.);
            M.pad(Edge,u,-552.,258.,6.,136.,139.,.61,.32);
        }
        mountBoom();
        if(SidePort())freightBed();
        else stationWatch();
    }
