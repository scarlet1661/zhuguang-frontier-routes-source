    // ZG-K01-FIRSTHAUL-RACKLIFT-37. Members for struct Harvest. Metres, Z up.
    // Crate lift in the rack well. toe = bay centreline on the rack front at this
    // floor, side = unit vector into the rack. One call draws one storey, 0..story
    // above toe. Local axes: X, side (depth from the front edge), Z.
    // Stays inside |X| <= 3.43 and depth 0..5.4. People stay on the 0..0.91 lip.
    static int store37(){return -2;}   // floor whose spur leaves for the packing store
    static int crown37(){return 10;}   // floor that carries the drive
    void lift37(V3 toe,V3 side,int levelIndex,bool landed){
        auto Q=[&](double x,double d,double z){return toe+X*x+side*d+Z*z;};
        auto bar=[&](int m,V3 a,V3 b,V3 flat,double w,double h){hull(m,a,b,flat,w,h,w,h,.16);};
        const bool pit=levelIndex==-2,head=levelIndex==crown37(),depot=levelIndex==store37();
        const double mastX=2.36,mastD=3.30,sole=pit?-.56:0.,cap=head?5.36:story;
        const double tableZ=.78,guardD=.875,port=.74;

        for(double s:{-1.,1.}){
            // Box mast, continuous through every floor. The machined guide is on its
            // inner face, the toothed lifting belt on its front face (rising strand
            // outside, return strand inside the box).
            hull(Primer,Q(s*mastX,mastD,sole),Q(s*mastX,mastD,cap),X,.30,.42,.30,.42,.12);
            bar(HardSteel,Q(s*(mastX-.175),mastD,sole+.05),Q(s*(mastX-.175),mastD,cap-.05),X,.05,.11);
            bar(Seal,Q(s*mastX,mastD-.225,sole+.3),Q(s*mastX,mastD-.225,cap-(head?.42:0.)),X,.12,.016);
            // Floor shoe: the mast hands its side load to this slab at every level.
            hull(Edge,Q(s*(mastX-.2),mastD,.045),Q(s*3.02,mastD,.045),Z,.09,.56,.09,.56,.2);
            // Rear arm of the storey ring.
            bar(Edge,Q(s*mastX,mastD+.21,2.42),Q(s*mastX,5.28,2.42),Z,.16,.14);
            // Side guard on the slab edge. Its front post is also the corner of the
            // landing guard. On the store floor the +X side opens for the spur.
            const bool open=depot&&s>0.;
            bar(Edge,Q(s*2.66,open?1.9:guardD,0.),Q(s*2.66,open?1.9:guardD,1.16),X,.06,.06);
            bar(Edge,Q(s*2.66,5.3,0.),Q(s*2.66,5.3,1.16),X,.06,.06);
            bar(Edge,Q(s*2.66,open?1.9:guardD,1.13),Q(s*2.66,5.3,1.13),Z,.05,.06);
            hull(Porcelain,Q(s*2.66,open?1.96:1.02,.6),Q(s*2.66,5.24,.6),Z,.94,.02,.94,.02,.03);
            // Landing guard on the lip edge, open over the table.
            bar(Edge,Q(s*port,guardD,0.),Q(s*port,guardD,1.5),X,.07,.07);
            if(!open)bar(Edge,Q(s*port,guardD,1.13),Q(s*2.66,guardD,1.13),Z,.05,.06);
            else bar(Edge,Q(s*port,guardD,1.13),Q(s*.98,guardD,1.13),Z,.05,.06);
            // Table cheeks cantilever from the lip edge on a knee each.
            bar(HardSteel,Q(s*.56,.93,tableZ-.07),Q(s*.56,1.72,tableZ-.07),Z,.10,.05);
            bar(Edge,Q(s*.56,.94,-.12),Q(s*.56,1.62,tableZ-.13),X,.05,.07);
        }
        // Storey ring behind the car and the rear screen that hangs from it. The
        // screen keeps the rear walk out of the well and gives the car a pale backdrop.
        bar(Edge,Q(-mastX-.08,5.28,2.42),Q(mastX+.08,5.28,2.42),Z,.16,.14);
        hull(Porcelain,Q(-2.3,5.3,1.25),Q(2.3,5.3,1.25),Z,2.2,.02,2.2,.02,.02);
        // Hand-over port: head bar, four rollers, a stop at the operator end so a
        // crate cannot roll back onto the walk.
        bar(Edge,Q(-port,guardD,1.47),Q(port,guardD,1.47),Z,.07,.07);
        for(int k=0;k<4;k++)
            spun(HardSteel,Q(-.5,1.05+k*.2,tableZ-.04),Q(.5,1.05+k*.2,tableZ-.04),.04,.04,8);
        bar(Mark,Q(-.5,.955,tableZ+.03),Q(.5,.955,tableZ+.03),Z,.06,.02);

        if(depot){
            // Packing-store spur: the same roller height carried out over the slab
            // toward +X. The caller continues the line from the stub end at X=3.40.
            for(double d:{1.08,1.62}){
                bar(HardSteel,Q(.62,d,tableZ-.07),Q(3.4,d,tableZ-.07),Z,.10,.05);
                bar(Edge,Q(3.0,d,0.),Q(3.0,d,tableZ-.12),X,.06,.06);
            }
            for(int k=0;k<9;k++)
                spun(HardSteel,Q(.78+k*.3,1.1,tableZ-.04),Q(.78+k*.3,1.6,tableZ-.04),.04,.04,8);
        }
        if(pit){
            // Pit: belt return pulleys with their take-up frames, two car buffers.
            for(double s:{-1.,1.}){
                spun(Edge,Q(s*(mastX-.09),mastD-.225,-.2),Q(s*(mastX+.09),mastD-.225,-.2),.2,.2,14);
                bar(Mark,Q(s*mastX,mastD-.42,-.5),Q(s*mastX,mastD-.42,.1),X,.26,.04);
                spun(Seal,Q(s*1.2,3.4,-.56),Q(s*1.2,3.4,-.08),.11,.11,10);
            }
            bar(Edge,Q(-mastX,mastD,-.5),Q(mastX,mastD,-.5),Z,.12,.3);
        }
        if(head){
            // Drive: head beam on the mast tops, one motor and gearbox, a line shaft
            // to both belt pulleys so the two sides cannot run out of step.
            hull(Edge,Q(-mastX-.2,mastD,5.5),Q(mastX+.2,mastD,5.5),Z,.28,.5,.28,.5,.14);
            for(double s:{-1.,1.}){
                spun(Edge,Q(s*(mastX-.1),mastD-.225,5.06),Q(s*(mastX+.1),mastD-.225,5.06),.26,.26,16);
                spun(Seal,Q(s*(mastX-.07),mastD-.225,5.06),Q(s*(mastX+.07),mastD-.225,5.06),.275,.275,16);
                hull(Mark,Q(s*(mastX-.2),mastD-.33,5.3),Q(s*(mastX+.2),mastD-.33,5.3),Z,.06,.52,.06,.52,.2);
                bar(Edge,Q(s*(mastX-.24),mastD-.225,4.9),Q(s*(mastX-.24),mastD-.225,5.36),X,.05,.2);
            }
            spun(HardSteel,Q(-mastX,mastD-.225,5.06),Q(mastX,mastD-.225,5.06),.045,.045,10);
            hull(Primer,Q(-.25,mastD-.225,5.06),Q(.3,mastD-.225,5.06),Z,.5,.46,.5,.46,.14);
            spun(Primer,Q(.3,mastD-.225,5.06),Q(.95,mastD-.225,5.06),.2,.2,14);
            spun(Edge,Q(.95,mastD-.225,5.06),Q(1.05,mastD-.225,5.06),.14,.14,12);
            for(double x:{-.2,.25})
                bar(Edge,Q(x,mastD-.225,5.29),Q(x,mastD-.06,5.37),X,.08,.06);
            for(double x:{-1.5,1.5})
                hull(Edge,Q(x,mastD-.225,4.98),Q(x,mastD-.1,5.4),X,.12,.16,.12,.1,.2);
            // Maintenance beam for the motor, reached from this floor's rear walk.
            bar(Edge,Q(0.,mastD+.25,5.5),Q(0.,5.0,5.5),Z,.14,.12);
        }
        if(!landed)return;

        // ---- The car, parked at this floor. Its shuttle deck matches the tables. ----
        const double carX=1.92,front=1.86,rear=4.96,beam=.5;
        for(double s:{-1.,1.}){
            // Carriage on the mast: upright, guide rollers either side of the guide,
            // belt clamp.
            hull(Primer,Q(s*2.05,mastD,.3),Q(s*2.05,mastD,2.7),X,.14,.5,.14,.5,.14);
            for(double z:{.42,2.58})for(double d:{-.13,.13})
                spun(Seal,Q(s*2.12,mastD+d,z),Q(s*2.17,mastD+d,z),.07,.07,8);
            hull(Mark,Q(s*2.1,mastD-.225,2.2),Q(s*(mastX+.1),mastD-.245,2.2),Z,.2,.07,.2,.07,.2);
            // Deck side beam hung from the carriage by two ties.
            bar(Edge,Q(s*carX,front,beam),Q(s*carX,rear,beam),Z,.16,.1);
            bar(HardSteel,Q(s*2.0,mastD-.2,2.5),Q(s*carX,front+.1,beam+.06),X,.05,.07);
            bar(HardSteel,Q(s*2.0,mastD+.2,2.5),Q(s*carX,rear-.1,beam+.06),X,.05,.07);
            // Shuttle rail across the car, toward the landing table.
            bar(HardSteel,Q(s*.42,front,beam+.09),Q(s*.42,rear,beam+.09),Z,.06,.07);
        }
        for(double d:{front,3.4,rear})
            bar(Edge,Q(-carX,d,beam),Q(carX,d,beam),Z,.16,.1);
        bar(Primer,Q(-2.05,mastD,2.66),Q(2.05,mastD,2.66),Z,.16,.2);
        hull(Porcelain,Q(-carX+.1,3.4,beam-.03),Q(carX-.1,3.4,beam-.03),Z,.03,3.0,.03,3.0,.02);
        // Transfer shuttle, docked at the front stop beside the landing table.
        const double dock=2.42;
        hull(Primer,Q(-.6,dock,.69),Q(.6,dock,.69),Z,.1,1.0,.1,1.0,.14);
        for(double d:{-.36,.36})
            spun(Seal,Q(-.47,dock+d,.635),Q(.47,dock+d,.635),.055,.055,8);
        hull(Mark,Q(.34,dock+.62,.7),Q(.6,dock+.62,.7),Z,.14,.2,.14,.2,.16);
        // Two telescopic forks reach under a crate on the table and draw it aboard.
        for(double x:{-.2,.2})
            bar(HardSteel,Q(x,dock-.56,.755),Q(x,dock+.4,.755),Z,.03,.12);
        bar(Mark,Q(-.6,front-.02,beam+.14),Q(.6,front-.02,beam+.14),Z,.1,.04);
        // One crate aboard, one waiting on the table within reach of the port.
        tote35(Q(0.,dock,.772),X,side);
        tote35(Q(0.,1.36,tableZ),X,side);
    }
