    // ZG-K01-FIRSTHAUL-TRANSFER-38. Members for struct Harvest. Replaces racklift37.inl
    // whole: same lift37 interface, well, mast positions, port and guard lines.
    // Metres, Z up. Local axes of the well: X, side (depth from the rack front), Z.
    static int store37(){return -2;}   // floor whose spur leaves for the packing store
    static int crown37(){return 10;}   // floor that carries the drive

    // Vented stacking crate. Same local origin and envelope as tote35: `from` is the
    // centre of the footprint on the supporting surface, 0.60 along x 0.40 across,
    // 0.27 high. Four feet drop 20 mm into the mouth of the crate below, pitch 0.25.
    // Leaf load: clear inside 0.54 x 0.34, floor at 0.042, so 0.208 deep to the
    // underside of a crate stacked on top (z 0.25). A top or single crate may be
    // heaped to z 0.33. Keep heads inside the 0.54 x 0.34 mouth.
    // Stack limits here: 1 high through the landing port (0.42 clear above the
    // table), 2 high on the shuttle (top rim 0.52 above the rollers).
    void crate38(V3 from,V3 along,V3 across){
        auto P=[&](double a,double c,double z){return from+along*a+across*c+Z*z;};
        auto slat=[&](int m,V3 a,V3 b,V3 flat,double w,double h){hull(m,a,b,flat,w,h,w,h,.2);};
        for(double h:{-1.,1.}){
            for(double g:{-1.,1.}){
                // Foot and corner post.
                hull(Seal,P(h*.235,g*.14,0.),P(h*.235,g*.14,.032),along,.06,.06,.06,.06,.2);
                hull(Edge,P(h*.286,g*.186,.03),P(h*.286,g*.186,.246),along,.028,.028,.028,.028,.2);
            }
            // Long wall: closed band at the floor, three slats, open slots between.
            slat(Edge,P(-.27,h*.191,.05),P(.27,h*.191,.05),across,.014,.04);
            for(double z:{.098,.146,.194})
                slat(Edge,P(-.27,h*.191,z),P(.27,h*.191,z),across,.014,.03);
            // End wall: band, two slats, then the grip bar with a hand slot above it.
            slat(Edge,P(h*.291,-.17,.05),P(h*.291,.17,.05),along,.014,.04);
            for(double z:{.098,.146})
                slat(Edge,P(h*.291,-.17,z),P(h*.291,.17,z),along,.014,.03);
            slat(Seal,P(h*.287,-.11,.2),P(h*.287,.11,.2),along,.024,.026);
            // Rolled top rim, the seat for the next crate's shoulders.
            slat(Seal,P(-.3,h*.187,.2575),P(.3,h*.187,.2575),across,.026,.025);
            slat(Seal,P(h*.287,-.174,.2575),P(h*.287,.174,.2575),along,.026,.025);
        }
        // Floor.
        hull(Edge,P(-.285,0.,.036),P(.285,0.,.036),across,.37,.012,.37,.012,.1);
    }

    // Roller-top shuttle on the car's cross rails. at = point on the rail tops under
    // the shuttle centre. Its rollers are level with every landing table, so a crate
    // rolls across (0.31 m between roller centres) without being lifted. No forks.
    void shuttle38(V3 at,V3 side){
        auto P=[&](double x,double d,double z){return at+X*x+side*d+Z*z;};
        for(double s:{-1.,1.}){
            hull(Edge,P(s*.33,-.36,.085),P(s*.33,.36,.085),Z,.11,.05,.11,.05,.16);
            // Entry guides, flared toward the landing table.
            hull(HardSteel,P(s*.29,-.36,.19),P(s*.235,-.12,.19),Z,.07,.012,.07,.012,.2);
            hull(HardSteel,P(s*.235,-.12,.19),P(s*.235,.34,.19),Z,.07,.012,.07,.012,.2);
            for(double d:{-.27,.27})
                spun(Seal,P(s*.375,d,.05),P(s*.465,d,.05),.05,.05,10);
        }
        for(double d:{-.27,.27})
            spun(HardSteel,P(-.47,d,.05),P(.47,d,.05),.018,.018,6);
        for(int k=0;k<5;k++)
            spun(HardSteel,P(-.3,-.3+k*.15,.115),P(.3,-.3+k*.15,.115),.04,.04,8);
        // Roller drive under the bed and the stop at the rear end.
        hull(Primer,P(-.2,.12,.04),P(.2,.12,.04),Z,.07,.2,.07,.2,.16);
        hull(Mark,P(-.3,.385,.17),P(.3,.385,.17),Z,.06,.02,.06,.02,.2);
    }

    void lift37(V3 toe,V3 side,int levelIndex,bool landed){
        auto Q=[&](double x,double d,double z){return toe+X*x+side*d+Z*z;};
        auto bar=[&](int m,V3 a,V3 b,V3 flat,double w,double h){hull(m,a,b,flat,w,h,w,h,.16);};
        const bool pit=levelIndex==-2,head=levelIndex==crown37(),depot=levelIndex==store37();
        const double mastX=2.36,mastD=3.30,sole=pit?-.56:0.,cap=head?5.36:story;
        const double tableZ=.78,guardD=.875,port=.74;

        for(double s:{-1.,1.}){
            // Box mast, continuous through every floor. Machined guide on the inner
            // face, toothed lifting belt on the front face (rising strand outside,
            // return strand inside the box).
            hull(Primer,Q(s*mastX,mastD,sole),Q(s*mastX,mastD,cap),X,.30,.42,.30,.42,.12);
            bar(HardSteel,Q(s*(mastX-.175),mastD,sole+.05),Q(s*(mastX-.175),mastD,cap-.05),X,.05,.11);
            bar(Seal,Q(s*mastX,mastD-.225,sole+.3),Q(s*mastX,mastD-.225,cap-(head?.42:0.)),X,.12,.016);
            // Floor shoe: the mast hands its side load to this slab at every level.
            hull(Edge,Q(s*(mastX-.2),mastD,.045),Q(s*3.02,mastD,.045),Z,.09,.56,.09,.56,.2);
            // Rear arm of the storey ring.
            bar(Edge,Q(s*mastX,mastD+.21,2.42),Q(s*mastX,5.28,2.42),Z,.16,.14);
            // Side guard on the slab edge: two posts, hand and knee bars. Open bars,
            // so the masts and the shaft behind stay in view. The front post is also
            // the corner of the landing guard. The store floor opens +X for the spur.
            const bool open=depot&&s>0.;
            const double begin=open?1.9:guardD;
            bar(Edge,Q(s*2.66,begin,0.),Q(s*2.66,begin,1.16),X,.06,.06);
            bar(Edge,Q(s*2.66,5.3,0.),Q(s*2.66,5.3,1.16),X,.06,.06);
            bar(Edge,Q(s*2.66,begin,1.13),Q(s*2.66,5.3,1.13),Z,.05,.06);
            bar(Edge,Q(s*2.66,begin,.6),Q(s*2.66,5.3,.6),Z,.04,.05);
            bar(Edge,Q(s*2.66,begin,.09),Q(s*2.66,5.3,.09),Z,.14,.02);
            // Landing guard on the lip edge, open over the table.
            const double far=open?.98:2.66;
            bar(Edge,Q(s*port,guardD,0.),Q(s*port,guardD,1.5),X,.07,.07);
            bar(Edge,Q(s*port,guardD,1.13),Q(s*far,guardD,1.13),Z,.05,.06);
            bar(Edge,Q(s*port,guardD,.6),Q(s*far,guardD,.6),Z,.04,.05);
            // Table cheek on a knee from the lip edge, crate guide on top of it.
            bar(Edge,Q(s*.34,.93,tableZ-.075),Q(s*.34,1.76,tableZ-.075),Z,.11,.05);
            bar(Edge,Q(s*.34,.94,-.12),Q(s*.34,1.62,tableZ-.14),X,.05,.07);
            if(!open){
                hull(HardSteel,Q(s*.3,.96,tableZ+.035),Q(s*.235,1.2,tableZ+.035),Z,.07,.012,.07,.012,.2);
                hull(HardSteel,Q(s*.235,1.2,tableZ+.035),Q(s*.235,1.74,tableZ+.035),Z,.07,.012,.07,.012,.2);
            }
        }
        // Storey ring behind the car. A barred guard hangs from it in front of the
        // rear walk: hand, knee and toe bars on three hangers.
        bar(Edge,Q(-mastX-.08,5.28,2.42),Q(mastX+.08,5.28,2.42),Z,.16,.14);
        for(double x:{-2.3,0.,2.3})
            bar(Edge,Q(x,5.3,.05),Q(x,5.3,2.36),X,.06,.05);
        bar(Edge,Q(-2.3,5.3,1.13),Q(2.3,5.3,1.13),Z,.05,.06);
        bar(Edge,Q(-2.3,5.3,.6),Q(2.3,5.3,.6),Z,.04,.05);
        bar(Edge,Q(-2.3,5.3,.12),Q(2.3,5.3,.12),Z,.14,.02);
        // Hand-over port: head bar, six driven rollers, tie under the cheeks, a
        // stop at the operator end so a crate cannot roll back onto the walk.
        bar(Edge,Q(-port,guardD,1.47),Q(port,guardD,1.47),Z,.07,.07);
        for(int k=0;k<6;k++)
            spun(HardSteel,Q(-.3,1.0+k*.14,tableZ-.04),Q(.3,1.0+k*.14,tableZ-.04),.04,.04,8);
        bar(Edge,Q(-.34,1.7,tableZ-.13),Q(.34,1.7,tableZ-.13),Z,.05,.05);
        bar(Mark,Q(-.3,.945,tableZ+.03),Q(.3,.945,tableZ+.03),Z,.06,.02);

        if(depot){
            // Packing-store spur toward +X at the same roller height. A pusher on
            // the -X cheek shoves a crate sideways from the table onto the spur. The
            // caller continues the line from the stub end at X=3.40.
            for(double d:{1.08,1.62}){
                bar(Edge,Q(.42,d,tableZ-.075),Q(3.4,d,tableZ-.075),Z,.11,.05);
                bar(Edge,Q(3.0,d,0.),Q(3.0,d,tableZ-.13),X,.06,.06);
            }
            for(int k=0;k<12;k++)
                spun(HardSteel,Q(.55+k*.24,1.1,tableZ-.04),Q(.55+k*.24,1.6,tableZ-.04),.04,.04,8);
            spun(HardSteel,Q(-.78,1.35,tableZ+.1),Q(-.4,1.35,tableZ+.1),.035,.035,8);
            hull(Mark,Q(-.4,1.35,tableZ+.1),Q(-.37,1.35,tableZ+.1),Z,.16,.5,.16,.5,.1);
            bar(Edge,Q(-.74,1.35,tableZ-.13),Q(-.74,1.35,tableZ+.06),X,.08,.1);
            bar(Edge,Q(-.74,1.35,tableZ-.11),Q(-.36,1.35,tableZ-.11),Z,.05,.08);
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

        // ---- The car, parked at this floor. An open frame: nothing is plated, so
        // from the floors below you see its beams, the shuttle rails and the shaft.
        const double carX=1.92,front=1.9,rear=4.96,beam=.48;
        for(double s:{-1.,1.}){
            // Carriage on the mast: upright, guide rollers either side of the guide,
            // belt clamp.
            hull(Edge,Q(s*2.05,mastD,.3),Q(s*2.05,mastD,2.7),X,.14,.5,.14,.5,.14);
            for(double z:{.42,2.58})for(double d:{-.13,.13})
                spun(Seal,Q(s*2.12,mastD+d,z),Q(s*2.17,mastD+d,z),.07,.07,8);
            hull(Mark,Q(s*2.1,mastD-.225,2.2),Q(s*(mastX+.1),mastD-.245,2.2),Z,.2,.07,.2,.07,.2);
            // Side beam hung from the carriage: two ties above, a gusset below.
            bar(Edge,Q(s*carX,front,beam),Q(s*carX,rear,beam),Z,.18,.1);
            bar(HardSteel,Q(s*2.0,mastD-.2,2.5),Q(s*carX,front+.1,beam+.08),X,.05,.07);
            bar(HardSteel,Q(s*2.0,mastD+.2,2.5),Q(s*carX,rear-.1,beam+.08),X,.05,.07);
            hull(Edge,Q(s*1.98,mastD,.36),Q(s*1.98,mastD,.44),X,.2,1.0,.2,.5,.1);
            // Shuttle rail across the car, toward the landing table.
            bar(HardSteel,Q(s*.42,front,beam+.11),Q(s*.42,rear,beam+.11),Z,.06,.07);
            // Under-frame diagonal from the front corner to the centre of the rear beam.
            bar(HardSteel,Q(s*(carX-.1),front+.08,beam-.07),Q(s*.1,rear-.08,beam-.07),Z,.03,.07);
        }
        // Cross beams carry the two shuttle rails to the side beams.
        for(double d:{front,2.9,3.95,rear})
            bar(Edge,Q(-carX,d,beam),Q(carX,d,beam),Z,.14,.1);
        bar(Edge,Q(-2.05,mastD,2.66),Q(2.05,mastD,2.66),Z,.16,.2);
        // Rail stop at the landing end.
        bar(Mark,Q(-.5,front-.02,beam+.19),Q(.5,front-.02,beam+.19),Z,.08,.04);
        // Shuttle docked at the landing end. Remove this call and the two crates on
        // it if the caller places the shuttle.
        const double dock=2.31,railTop=beam+.145;
        shuttle38(Q(0.,dock,railTop),side);
        const double bed=railTop+.155;
        crate38(Q(0.,dock,bed),side,X);
        crate38(Q(0.,dock,bed+.25),side,X);
        // One crate waiting on the table, long side into the port, within reach.
        crate38(Q(0.,1.36,tableZ),side,X);
    }
