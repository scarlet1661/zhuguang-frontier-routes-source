    // ZG-K01-FIRSTHAUL-RECLAIM-36. Method for struct Lowlands:OrbitPier. Metres.
    // Enclosed ore stockyard. Tip hall on the lorry lane, side hopper, climbing belt
    // along the south eave to a head tower, gable bridge to the ridge tripper, portal
    // shed over the pile, reclaim belt out of the west gable to the sealed port at
    // local (-32.7, 14, 6.64). Dirty air from the tip and the first transfer goes to
    // one filter house. Local envelope x[-33,33] y[-29,29] z[-.45,21].
    void stock36(V3 foot,V3 along,V3 across){
        auto P=[&](double u,double v,double w){return foot+along*u+across*v+Z*w;};
        auto pad36=[&](int m,double u,double v,double top,double du,double dv,double deep,double cut){
            panel(m,P(u,v,top),along,across,Z,du,dv,deep,cut,FMath::Min(.048,deep*.19));
        };
        // Enclosed belt, same section as the yard's covered transfers (3.4 x 1.47).
        auto beltway=[&](V3 a,V3 b){
            const V3 axis=(b-a).GetSafeNormal(),side=(Z^axis).GetSafeNormal(),lift=axis^side;
            const double reach=(b-a).Size();
            hull(Primer,a,b,side,3.09,1.47,3.09,1.47,.19);
            for(double sgn:{-1.,1.}){
                hull(sgn<0.?HardSteel:Edge,a+lift*(sgn*.751),b+lift*(sgn*.751),side,3.4,.254,3.4,.254,.185);
                hull(Mark,a+side*(sgn*1.585),b+side*(sgn*1.585),side,.09,.24,.09,.24);
            }
            const int n=1+int(reach/9.);
            for(int j=0;j<=n;j++){
                const V3 at=a+axis*(.104+(reach-.208)*j/n);
                hull(Edge,at-axis*.104,at+axis*.104,side,3.42,1.91,3.42,1.91,.155);
            }
        };
        // Two-leg bent under a belt whose centre is `high` above the footing level.
        auto trestle=[&](V3 under,V3 axis,double high){
            const V3 side=(Z^axis).GetSafeNormal();
            for(double sgn:{-1.,1.}){
                const V3 low=under+side*(sgn*2.25);
                panel(Edge,low+Z*.3,axis,side,Z,1.3,1.3,.75,.12,.048);
                hull(HardSteel,low+Z*.25,under+side*(sgn*1.25)+Z*(high-.9),axis,.5,.45,.36,.33,.11);
            }
            hull(HardSteel,under-side*1.55+Z*(high*.55),under+side*1.55+Z*(high*.55),axis,.24,.3,.24,.3);
            hull(Edge,under-side*1.6+Z*(high-.95),under+side*1.6+Z*(high-.95),axis,.5,.3,.5,.3);
        };

        // ---- Portal shed over the pile. Ridge along `along` at v=2. ----
        const double west=-8.,east=27.,mid=(west+east)*.5,len=east-west;
        const double ridgeV=2.,half=21.,eave=6.,crown=18.5;
        const double pitch=FMath::Sqrt(half*half+(crown-eave)*(crown-eave));
        for(double s:{-1.,1.}){
            const V3 tilt=(Z*half+across*(s*(crown-eave))).GetSafeNormal();
            const V3 fall=(across*(s*half)-Z*(crown-eave)).GetSafeNormal();
            panel(Primer,P(mid,ridgeV,crown)+fall*(pitch*.5),along,fall,tilt,len,pitch,.2,.07,.017);
            for(double t:{.27,.52,.77}){
                const V3 line=P(mid,ridgeV,crown)+fall*(pitch*t)+tilt*.12;
                hull(HardSteel,line-along*(len*.5),line+along*(len*.5),tilt,.24,.22,.24,.22);
            }
            // Push wall the pile leans on, cladding above it, eave beam.
            panel(HardSteel,P(mid,ridgeV+s*half,1.5),along,Z,across*s,len,3.6,.55,.2,.05);
            panel(Edge,P(mid,ridgeV+s*(half-.18),4.55),along,Z,across*s,len,2.9,.3,.12,.03);
            hull(HardSteel,P(west,ridgeV+s*(half+.05),eave+.02),P(east,ridgeV+s*(half+.05),eave+.02),Z,.3,.36,.3,.36);
            // Exposed portal frames: tapered leg outside the wall, rafter above the skin.
            for(int k=0;k<6;k++){
                const double u=west+.45+(len-.9)*k/5.;
                pad36(Edge,u,ridgeV+s*(half+.75),.3,1.7,2.3,.75,.14);
                hull(Edge,P(u,ridgeV+s*(half+.72),.25),P(u,ridgeV+s*(half+.42),eave+.85),along,.46,.85,.46,1.55,.12);
                hull(Edge,P(u,ridgeV+s*(half+.1),eave+.95),P(u,ridgeV+s*2.3,crown-.6),along,.46,1.35,.46,.7,.14);
                // Push-wall buttress under each frame.
                hull(HardSteel,P(u,ridgeV+s*(half+.3),.0),P(u,ridgeV+s*(half+.3),3.3),along,.9,.6,.7,.3,.1);
            }
        }
        // Ridge housing for the tripper belt: this is where the ore enters the pile.
        hull(Primer,P(west,ridgeV,17.9),P(east,ridgeV,17.9),across,4.2,3.,4.2,3.,.12);
        hull(Edge,P(west-.2,ridgeV,19.52),P(east+.2,ridgeV,19.52),across,4.9,.24,4.9,.24,.3);
        for(int k=0;k<6;k++){
            const double u=west+.45+(len-.9)*k/5.;
            hull(Edge,P(u-.16,ridgeV,17.9),P(u+.16,ridgeV,17.9),across,4.44,3.24,4.44,3.24,.12);
        }
        // Gables: wind posts and girts outside the sheet.
        for(double s:{-1.,1.}){
            const double u=s<0.?west:east;
            const V3 out=along*s;
            panel(HardSteel,P(u,ridgeV,1.5),across,Z,out,2.*half,3.6,.55,.2,.05);
            panel(Edge,P(u-s*.18,ridgeV,4.55),across,Z,out,2.*half-.4,2.9,.3,.12,.03);
            for(double h:{-1.,1.})
                quad(Edge,P(u-s*.18,ridgeV,eave),P(u-s*.18,ridgeV+h*half,eave),P(u-s*.18,ridgeV,crown),P(u-s*.18,ridgeV,eave),out);
            for(double v:{-12.,-3.4,8.,18.}){
                const double top=crown-(crown-eave)*FMath::Abs(v-ridgeV)/half-.3;
                hull(Edge,P(u+s*.05,v,.2),P(u+s*.05,v,top),across,.34,.42,.3,.3,.14);
            }
            hull(HardSteel,P(u+s*.03,ridgeV-half+.4,eave),P(u+s*.03,ridgeV+half-.4,eave),Z,.3,.3,.3,.3);
            hull(HardSteel,P(u+s*.03,ridgeV-10.,11.9),P(u+s*.03,ridgeV+10.,11.9),Z,.24,.24,.24,.24);
        }
        // West gable: loader and scraper maintenance door on the cross yard, crew door.
        const double door=-7.7;
        panel(Seal,P(west-.02,door,2.95),across,Z,along*-1.,6.6,5.6,.5,.2,.04);
        panel(HardSteel,P(west-.09,door,2.85),across,Z,along*-1.,5.9,5.3,.12,.09,.024);
        hull(Edge,P(west-.2,door-3.4,5.75),P(west-.2,door+3.4,5.75),Z,.26,.42,.26,.42);
        for(int k=1;k<4;k++)
            hull(Edge,P(west-.12,door-2.8,.3+k*1.3),P(west-.12,door+2.8,.3+k*1.3),Z,.09,.07,.09,.07);
        for(double v:{-3.25,3.25})
            hull(Mark,P(west-.3,door+v,.2),P(west-.3,door+v,1.5),across,.34,.34,.34,.34,.14);
        panel(Seal,P(west-.02,5.6,1.35),across,Z,along*-1.,1.3,2.5,.3,.1,.03);
        panel(HardSteel,P(west-.07,5.6,1.3),across,Z,along*-1.,1.,2.2,.1,.06,.02);

        // ---- Tip hall on the lane (u=-18, 7 m road), door on the south face. ----
        const double lane=-18.;
        pad36(Edge,lane,-27.95,.119,7.,2.1,.37,.41);
        pad36(Edge,lane,-18.,.15,9.4,18.4,.6,.3);
        for(double s:{-1.,1.}){
            const V3 tilt=(Z*4.5+along*(s*1.4)).GetSafeNormal(),fall=(along*(s*4.5)-Z*1.4).GetSafeNormal();
            panel(Primer,P(lane,-18.,9.6)+fall*2.36,across,fall,tilt,18.2,4.72,.18,.07,.017);
            for(int k=0;k<4;k++){
                const double v=-26.7+k*5.8;
                hull(Edge,P(lane+s*4.62,v,.2),P(lane+s*4.62,v,8.55),across,.36,.5,.36,.8,.13);
                hull(Edge,P(lane+s*4.5,v,8.6),P(lane+s*.2,v,9.95),across,.36,.7,.36,.45,.14);
            }
            hull(HardSteel,P(lane+s*4.55,-27.,8.22),P(lane+s*4.55,-9.,8.22),Z,.26,.3,.26,.3);
            // South face: jambs, guard posts, gable.
            panel(Primer,P(lane+s*3.8,-27.,4.1),along,Z,across*-1.,1.4,8.2,.3,.1,.03);
            hull(Mark,P(lane+s*3.35,-27.35,.2),P(lane+s*3.35,-27.35,1.5),along,.36,.36,.36,.36,.14);
            quad(Primer,P(lane,-27.,8.2),P(lane+s*4.5,-27.,8.2),P(lane,-27.,9.6),P(lane,-27.,8.2),across*-1.);
            quad(Primer,P(lane,-9.,8.2),P(lane+s*4.5,-9.,8.2),P(lane,-9.,9.6),P(lane,-9.,8.2),across);
        }
        panel(Primer,P(lane,-27.,7.5),along,Z,across*-1.,6.2,1.4,.3,.1,.03);
        // Sectional door leaf, shown closed. Remove this panel and its four slats to open it.
        panel(HardSteel,P(lane,-26.8,3.4),along,Z,across*-1.,6.2,6.8,.14,.09,.024);
        for(int k=1;k<5;k++)
            hull(Edge,P(lane-3.,-26.86,.2+k*1.3),P(lane+3.,-26.86,.2+k*1.3),Z,.09,.07,.09,.07);
        hull(Edge,P(lane-3.2,-27.12,6.85),P(lane+3.2,-27.12,6.85),Z,.26,.42,.26,.42);
        panel(Primer,P(lane,-9.,4.1),along,Z,across,9.,8.2,.3,.12,.03);
        panel(Primer,P(lane-4.5,-18.,4.1),across,Z,along*-1.,18.,8.2,.3,.12,.03);
        panel(Primer,P(lane+4.5,-18.,7.25),across,Z,along,18.,1.9,.3,.1,.03);
        hull(Edge,P(lane,-27.05,9.9),P(lane,-8.95,9.9),Z,.26,.5,.26,.5,.24);
        // Tip marshal's window and the crew door, both on the service-lane side.
        panel(Seal,P(lane-4.52,-15.,5.6),across,Z,along*-1.,4.4,1.5,.2,.12,.03);
        panel(Glass,P(lane-4.58,-15.,5.6),across,Z,along*-1.,4.,1.1,.1,.06,.02);
        panel(Seal,P(lane-4.52,-11.,1.45),across,Z,along*-1.,1.3,2.5,.2,.1,.03);
        panel(HardSteel,P(lane-4.58,-11.,1.4),across,Z,along*-1.,1.,2.2,.1,.06,.02);
        // Side hopper annex: the lorry tips east over the kerb into the grizzly,
        // the feeder below runs south to the first transfer.
        quad(Primer,P(-13.5,-22.5,6.3),P(-13.5,-11.,6.3),P(-9.,-11.,4.6),P(-9.,-22.5,4.6),Z+along*.38);
        panel(Edge,P(-9.,-16.75,2.3),across,Z,along,11.5,4.6,.3,.14,.03);
        quad(Edge,P(-13.5,-11.,0.),P(-9.,-11.,0.),P(-9.,-11.,4.6),P(-13.5,-11.,6.3),across);
        for(double v:{-21.5,-16.75,-12.})
            hull(HardSteel,P(-8.78,v,.0),P(-8.78,v,4.5),across,.4,.6,.4,.3,.12);
        for(double v:{-19.1,-14.4}){
            // Grizzly clean-out hatches with a step under each.
            panel(Seal,P(-8.98,v,1.7),across,Z,along,2.2,1.6,.2,.12,.03);
            panel(HardSteel,P(-8.93,v,1.7),across,Z,along,1.9,1.3,.1,.07,.02);
            hull(Edge,P(-8.3,v-1.1,.55),P(-8.3,v+1.1,.55),along,.8,.1,.8,.1,.2);
        }
        // First transfer, where the belt starts its climb.
        const double beltV=-25.;
        pad36(Edge,-11.1,beltV,.3,5.2,5.6,.75,.2);
        hull(Primer,P(-11.1,beltV,.25),P(-11.1,beltV,5.5),along,4.6,5.,4.2,4.4,.07);
        hull(Edge,P(-11.1,beltV,5.5),P(-11.1,beltV,5.8),along,4.6,4.8,4.2,4.4,.2);
        panel(Seal,P(-11.1,beltV-2.52,1.45),along,Z,across*-1.,1.3,2.5,.2,.1,.03);

        // ---- Climbing belt (18 degrees), head tower, gable bridge. ----
        const double tailU=-9.,tailZ=3.7,headU=26.6,headZ=15.2;
        beltway(P(tailU,beltV,tailZ),P(headU,beltV,headZ));
        for(double u:{-1.,8.,17.})
            trestle(P(u,beltV,0.),along,tailZ+(u-tailU)*(headZ-tailZ)/(headU-tailU));
        const double tw=29.5;
        for(double a:{-1.,1.})for(double b:{-1.,1.}){
            pad36(Edge,tw+a*2.5,beltV+b*2.5,.3,1.3,1.3,.75,.12);
            hull(HardSteel,P(tw+a*2.5,beltV+b*2.5,.25),P(tw+a*2.5,beltV+b*2.5,13.3),along,.5,.5,.42,.42,.12);
        }
        for(int k=0;k<2;k++){
            const double z0=.6+k*6.3,z1=z0+6.1;
            for(double b:{-1.,1.}){
                hull(Edge,P(tw-2.5,beltV+b*2.5,z0),P(tw+2.5,beltV+b*2.5,z1),across,.2,.22,.2,.22);
                hull(Edge,P(tw+2.5,beltV+b*2.5,z0),P(tw-2.5,beltV+b*2.5,z1),across,.2,.22,.2,.22);
                hull(HardSteel,P(tw-2.5,beltV+b*2.5,z1+.1),P(tw+2.5,beltV+b*2.5,z1+.1),Z,.28,.3,.28,.3);
                hull(HardSteel,P(tw+b*2.5,beltV-2.5,z1+.1),P(tw+b*2.5,beltV+2.5,z1+.1),Z,.28,.3,.28,.3);
            }
            hull(Edge,P(tw+2.5,beltV-2.5,z0),P(tw+2.5,beltV+2.5,z1),along,.2,.22,.2,.22);
        }
        // Stair inside the frame to the head house floor.
        for(int k=0;k<3;k++){
            const double v=beltV+(k%2?1.4:-1.4),za=.35+k*4.25,zb=za+4.25;
            const double ua=k%2?tw+1.7:tw-1.7,ub=k%2?tw-1.7:tw+1.7;
            hull(Edge,P(ua,v,za),P(ub,v,zb),across,1.,.14,1.,.14,.2);
            tube(HardSteel,P(ua,v-.5,za+1.),P(ub,v-.5,zb+1.),.03);
            pad36(HardSteel,ub+(k%2?-.45:.45),beltV,zb+.02,1.3,3.8,.12,.1);
        }
        hull(Primer,P(tw,beltV,13.3),P(tw,beltV,18.6),along,6.,6.,6.,6.,.06);
        hull(Edge,P(tw,beltV,18.6),P(tw,beltV,18.95),along,6.4,6.4,5.6,5.6,.12);
        hull(Edge,P(tw,beltV,13.05),P(tw,beltV,13.35),along,6.3,6.3,6.3,6.3,.1);
        panel(Glass,P(tw-3.03,beltV,16.9),across,Z,along*-1.,3.4,.9,.12,.08,.02);
        beltway(P(tw,beltV+3.1,14.7),P(tw,ridgeV-3.1,17.9));
        // Ridge transfer house on two legs of its own, tied back to the gable.
        hull(Primer,P(tw,ridgeV,15.7),P(tw,ridgeV,20.2),along,5.,6.,5.,6.,.07);
        hull(Edge,P(tw,ridgeV,20.2),P(tw,ridgeV,20.5),along,5.4,6.4,4.6,5.6,.14);
        hull(Edge,P(tw,ridgeV,15.45),P(tw,ridgeV,15.75),along,5.3,6.3,5.3,6.3,.1);
        for(double b:{-1.,1.}){
            pad36(Edge,tw+2.1,ridgeV+b*2.6,.3,1.4,1.4,.75,.12);
            hull(HardSteel,P(tw+2.1,ridgeV+b*2.6,.25),P(tw+2.1,ridgeV+b*2.6,15.5),along,.55,.55,.42,.42,.12);
            hull(Edge,P(tw+2.1,ridgeV+b*2.6,11.9),P(east+.2,ridgeV+b*2.6,15.3),across,.22,.26,.22,.26);
        }
        hull(Edge,P(tw+2.1,ridgeV-2.6,1.),P(tw+2.1,ridgeV+2.6,8.),along,.2,.22,.2,.22);
        hull(Edge,P(tw+2.1,ridgeV+2.6,8.),P(tw+2.1,ridgeV-2.6,15.),along,.2,.22,.2,.22);

        // ---- Reclaim belt (11 degrees) out of the west gable to the sealed port. ----
        pad36(Edge,-9.7,14.,.3,3.8,5.2,.75,.2);
        hull(Primer,P(-9.7,14.,.25),P(-9.7,14.,4.5),along,3.4,4.8,3.,4.4,.08);
        hull(Edge,P(-9.7,14.,4.5),P(-9.7,14.,4.75),along,3.2,4.6,2.8,4.2,.2);
        const V3 knee=P(-29.7,14.,6.64);
        beltway(P(-11.3,14.,3.15),knee);
        beltway(knee,P(-32.7,14.,6.64));
        trestle(P(-15.,14.,0.),along*-1.,3.85);
        trestle(P(-22.6,14.,0.),along*-1.,5.29);

        // ---- Filter house, north of the loader route across the yard. ----
        const double fu=-18.,fv=5.;
        for(double a:{-1.,1.})for(double b:{-1.,0.,1.}){
            pad36(Edge,fu+a*2.6,fv+b*3.5,.3,1.,1.,.75,.1);
            hull(HardSteel,P(fu+a*2.6,fv+b*3.5,.25),P(fu+a*2.6,fv+b*3.5,5.7),along,.36,.36,.3,.3,.12);
        }
        for(double a:{-1.,1.}){
            hull(Edge,P(fu+a*2.6,fv-3.5,.5),P(fu+a*2.6,fv,5.3),along,.16,.18,.16,.18);
            hull(Edge,P(fu+a*2.6,fv+3.5,.5),P(fu+a*2.6,fv,5.3),along,.16,.18,.16,.18);
        }
        hull(Primer,P(fu,fv,5.6),P(fu,fv,10.6),along,6.,8.,6.,8.,.05);
        for(double z:{5.7,8.1,10.5})
            hull(Edge,P(fu,fv,z-.1),P(fu,fv,z+.1),along,6.18,8.18,6.18,8.18,.05);
        hull(Porcelain,P(fu,fv,10.6),P(fu,fv,11.45),along,5.6,7.6,5.6,7.6,.06);
        for(double b:{-1.,1.}){
            // Dust falls through a valve into a sealed bin that is swapped from the yard.
            hull(HardSteel,P(fu,fv+b*2.,5.6),P(fu,fv+b*2.,2.9),along,5.6,3.8,.7,.7,.04);
            spun(Edge,P(fu-.45,fv+b*2.,2.65),P(fu+.45,fv+b*2.,2.65),.32,.32,12);
            hull(Seal,P(fu,fv+b*2.,2.35),P(fu,fv+b*2.,1.75),along,.5,.5,.9,.9,.1);
            hull(HardSteel,P(fu,fv+b*2.,.3),P(fu,fv+b*2.,1.75),along,1.5,1.5,1.7,1.7,.12);
            hull(Edge,P(fu,fv+b*2.,1.75),P(fu,fv+b*2.,1.85),along,1.8,1.8,1.8,1.8,.12);
            for(int k=0;k<2;k++)
                pad36(Seal,fu+(k?1.3:-1.3),fv+b*2.,11.53,1.5,2.2,.08,.12);
            tube(Edge,P(fu-2.8,fv+b*3.8,12.5),P(fu+2.8,fv+b*3.8,12.5),.03);
            tube(Edge,P(fu+b*2.8,fv-3.8,12.5),P(fu+b*2.8,fv+3.8,12.5),.03);
            for(double a:{-1.,0.,1.})
                tube(Edge,P(fu+a*2.8,fv+b*3.8,11.4),P(fu+a*2.8,fv+b*3.8,12.5),.03);
        }
        // Pulse-air header along the lid, ladder on the south face.
        tube(HardSteel,P(fu+2.3,fv-3.4,11.75),P(fu+2.3,fv+3.4,11.75),.16);
        for(double a:{-.28,.28})
            hull(Edge,P(fu+1.8+a,fv-4.12,.3),P(fu+1.8+a,fv-4.12,12.4),along,.06,.08,.06,.08);
        for(int k=0;k<12;k++)
            hull(HardSteel,P(fu+1.52,fv-4.12,1.+k),P(fu+2.08,fv-4.12,1.+k),Z,.04,.04,.04,.04);
        // Hood on the tip hall ridge and its duct to the dirty side.
        hull(Edge,P(lane,-15.,9.9),P(lane,-15.,10.7),along,2.6,3.4,1.3,1.3,.12);
        tube(HardSteel,P(lane,-15.,10.6),P(lane,-15.,11.7),.6);
        spun(HardSteel,P(lane,-15.,11.6),P(lane,fv-3.8,8.6),.6,.6,12);
        hull(HardSteel,P(lane-.5,-9.,9.6),P(lane-.5,-9.,10.1),along,.16,.2,.16,.2);
        hull(HardSteel,P(lane+.5,-9.,9.6),P(lane+.5,-9.,10.1),along,.16,.2,.16,.2);
        // Second pick-up on the first transfer, bracketed to the gable above the door head.
        tube(HardSteel,P(-9.6,beltV+1.2,5.7),P(-9.6,beltV+1.2,7.4),.38);
        tube(HardSteel,P(-9.6,beltV+1.2,7.2),P(-9.6,3.,7.2),.38);
        tube(HardSteel,P(-9.6,3.,7.2),P(fu+2.8,3.,7.2),.38);
        for(double v:{-12.,-3.4,2.})
            hull(Edge,P(west-.1,v,6.72),P(-10.,v,6.72),across,.2,.16,.2,.16);
        // Clean side on the west face: fan on a skid, stack tied back to the casing.
        tube(HardSteel,P(fu-2.9,fv,10.),P(fu-5.4,fv,10.),.5);
        tube(HardSteel,P(fu-5.4,fv,10.4),P(fu-5.4,fv,2.6),.5);
        pad36(Edge,fu-6.1,fv+.3,.3,4.4,4.2,.75,.16);
        spun(Primer,P(fu-5.4,fv-.5,1.6),P(fu-5.4,fv+.5,1.6),1.25,1.25,16);
        spun(Edge,P(fu-5.4,fv+.5,1.6),P(fu-5.4,fv+1.9,1.6),.45,.45,12);
        hull(HardSteel,P(fu-5.4,fv+.6,.3),P(fu-5.4,fv+1.8,.3),along,1.1,.1,1.1,.1);
        spun(HardSteel,P(fu-7.2,fv,.3),P(fu-7.2,fv,15.2),.55,.55,14);
        spun(Edge,P(fu-7.2,fv,15.2),P(fu-7.2,fv,15.6),.62,.62,14);
        for(double z:{5.2,10.2})spun(Edge,P(fu-7.2,fv,z),P(fu-7.2,fv,z+.2),.62,.62,14);
        hull(HardSteel,P(fu-6.1,fv,.9),P(fu-7.2,fv,1.3),across,.9,.9,.9,.9,.12);
        for(double b:{-1.,1.})
            hull(Edge,P(fu-6.75,fv+b*.4,10.3),P(fu-3.,fv+b*2.6,10.4),Z,.14,.14,.14,.14);
    }
