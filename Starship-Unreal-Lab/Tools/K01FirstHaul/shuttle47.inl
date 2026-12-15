    // ZG-K01-FIRSTHAUL-SHUTTLE-47. Members for struct Harvest. Replaces transfer38.inl
    // whole: same names, lift37 interface, well, mast positions, port, roller height
    // and guard lines. Metres, Z up. Local axes of the well: X, side (depth from the
    // rack front), Z.
    //
    // Three kinds of member, told apart by section and finish:
    //   guard      round galvanised tube (HardSteel) on flat feet, flat toe board
    //   structure  painted box and flat sections (Primer masts, Edge frames), plates
    //   machinery  rollers, tracks and shafts (HardSteel), belts and tyres (Seal)
    static int store37(){return -2;}   // floor whose spur leaves for the packing store
    static int crown37(){return 10;}   // floor that carries the drive

    // Vented stacking crate, unchanged from TRANSFER-38 except the loop name
    // (cornerSide, was g). `from` is the centre of the footprint on the supporting
    // surface, 0.60 along x 0.40 across, 0.27 high. Four feet drop 20 mm into the
    // mouth of the crate below, pitch 0.25. Clear inside 0.54 x 0.34, floor at 0.042.
    // 1 high through the landing port, 2 high on the shuttle and on the car lane.
    void crate38(V3 from,V3 along,V3 across){
        auto P=[&](double a,double c,double z){return from+along*a+across*c+Z*z;};
        auto slat=[&](int m,V3 a,V3 b,V3 flat,double w,double h){hull(m,a,b,flat,w,h,w,h,.2);};
        for(double h:{-1.,1.}){
            for(double cornerSide:{-1.,1.}){
                // Foot and corner post.
                hull(Seal,P(h*.235,cornerSide*.14,0.),P(h*.235,cornerSide*.14,.032),along,.06,.06,.06,.06,.2);
                hull(Edge,P(h*.286,cornerSide*.186,.03),P(h*.286,cornerSide*.186,.246),along,.028,.028,.028,.028,.2);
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

    // Powered transfer head at the landing end of the car. at = point on the rail
    // tops under its centre. Roller tops level with the landing table in front and
    // the car lane behind, so a crate rolls through in either direction. Open at
    // both ends: the stops are on the table (front) and at the lane end (rear).
    void shuttle38(V3 at,V3 side){
        auto P=[&](double x,double d,double z){return at+X*x+side*d+Z*z;};
        for(double s:{-1.,1.}){
            hull(Edge,P(s*.33,-.36,.085),P(s*.33,.36,.085),Z,.11,.05,.11,.05,.16);
            // Entry guides, flared toward the landing table.
            hull(HardSteel,P(s*.29,-.36,.19),P(s*.235,-.12,.19),Z,.07,.012,.07,.012,.2);
            hull(HardSteel,P(s*.235,-.12,.19),P(s*.235,.36,.19),Z,.07,.012,.07,.012,.2);
            for(double d:{-.27,.27}){
                // Tyre on the rail head, steel flange inside the rail.
                spun(Seal,P(s*.395,d,.05),P(s*.465,d,.05),.05,.05,10);
                spun(HardSteel,P(s*.375,d,.05),P(s*.39,d,.05),.064,.064,10);
            }
            // Buffer toward the rail stop.
            spun(Seal,P(s*.33,-.4,.085),P(s*.33,-.36,.085),.03,.03,6);
        }
        for(double d:{-.27,.27})
            spun(HardSteel,P(-.47,d,.05),P(.47,d,.05),.018,.018,6);
        for(int k=0;k<5;k++)
            spun(HardSteel,P(-.3,-.3+k*.15,.115),P(.3,-.3+k*.15,.115),.04,.04,8);
        // Roller drive under the bed.
        hull(Primer,P(-.2,.12,.04),P(.2,.12,.04),Z,.07,.2,.07,.2,.16);
    }

    void lift37(V3 toe,V3 side,int levelIndex,bool landed){
        auto Q=[&](double x,double d,double z){return toe+X*x+side*d+Z*z;};
        auto bar=[&](int m,V3 a,V3 b,V3 flat,double w,double h){hull(m,a,b,flat,w,h,w,h,.16);};
        auto plate=[&](int m,V3 a,V3 b,V3 flat,double w,double h){hull(m,a,b,flat,w,h,w,h,.06);};
        auto tube=[&](V3 a,V3 b,double r,int n){spun(HardSteel,a,b,r,r,n);};
        auto stud=[&](V3 at,V3 axis){spun(HardSteel,at,at+axis*.016,.014,.014,6);};
        const bool pit=levelIndex==-2,head=levelIndex==crown37(),depot=levelIndex==store37();
        const double mastX=2.36,mastD=3.30,sole=pit?-.56:0.,cap=head?5.36:story;
        const double tableZ=.78,guardD=.875,port=.74;
        const double hand=1.13,knee=.6;

        for(double s:{-1.,1.}){
            // Box mast, continuous through every floor. Toothed lifting belt on the
            // front face (rising strand outside, return strand inside the box).
            hull(Primer,Q(s*mastX,mastD,sole),Q(s*mastX,mastD,cap),X,.30,.42,.30,.42,.12);
            bar(Seal,Q(s*mastX,mastD-.225,sole+.3),Q(s*mastX,mastD-.225,cap-(head?.42:0.)),X,.12,.016);
            // Closed guide track on the inner face: wear strip on the mast, two
            // shoulders, two return lips. The carriage roller runs inside and only
            // its axle passes the 0.07 slot, so the car cannot leave the mast.
            plate(HardSteel,Q(s*(mastX-.156),mastD,sole+.05),Q(s*(mastX-.156),mastD,cap-.05),X,.012,.1);
            for(double e:{-1.,1.}){
                plate(Edge,Q(s*(mastX-.195),mastD+e*.073,sole+.05),Q(s*(mastX-.195),mastD+e*.073,cap-.05),X,.09,.016);
                plate(Edge,Q(s*(mastX-.233),mastD+e*.058,sole+.05),Q(s*(mastX-.233),mastD+e*.058,cap-.05),X,.014,.046);
            }
            // Floor shoe: the mast hands its side load to the slab at every level
            // through this plate, two gussets and two anchors.
            hull(Edge,Q(s*(mastX-.2),mastD,.045),Q(s*3.02,mastD,.045),Z,.09,.56,.09,.56,.2);
            for(double e:{-1.,1.}){
                hull(Primer,Q(s*(mastX+.3),mastD+e*.17,.09),Q(s*(mastX+.17),mastD+e*.17,.52),X,.3,.014,.04,.014,.06);
                stud(Q(s*2.93,mastD+e*.22,.09),Z);
            }
            // Level switch for this floor on the mast, read by a vane on the carriage.
            if(s>0.)plate(Seal,Q(s*(mastX-.19),mastD+.13,.26),Q(s*(mastX-.19),mastD+.13,.38),X,.08,.05);
            // Rear arm of the storey ring.
            bar(Edge,Q(s*mastX,mastD+.21,2.42),Q(s*mastX,5.28,2.42),Z,.16,.14);
            // Side guard on the slab edge. The store floor opens +X for the spur.
            const bool open=depot&&s>0.;
            const double begin=open?1.9:guardD;
            for(double d:{begin,2.9,5.3}){
                if(d<begin)continue;
                tube(Q(s*2.66,d,.012),Q(s*2.66,d,hand),.024,6);
                if(d==begin)plate(Edge,Q(s*2.66,d,0.),Q(s*2.66,d,.012),X,.14,.07);
            }
            tube(Q(s*2.66,begin,hand),Q(s*2.66,5.3,hand),.021,8);
            tube(Q(s*2.66,begin,knee),Q(s*2.66,5.3,knee),.016,6);
            plate(Edge,Q(s*2.66,begin,.09),Q(s*2.66,5.3,.09),Z,.14,.012);
            // Landing guard on the lip edge. The hand rail rises over the port.
            const double far=open?.98:2.66;
            tube(Q(s*port,guardD,.012),Q(s*port,guardD,1.47),.027,6);
            plate(Edge,Q(s*port,guardD,0.),Q(s*port,guardD,.012),X,.14,.07);
            tube(Q(s*port,guardD,hand),Q(s*far,guardD,hand),.021,8);
            tube(Q(s*port,guardD,knee),Q(s*far,guardD,knee),.016,6);
            plate(Edge,Q(s*port,guardD,.09),Q(s*far,guardD,.09),Z,.14,.012);
            // Table side frame: closed cheek over the roller ends, a leg down the
            // anchor plate and a strut back to its foot. Crate guide on top.
            bar(Edge,Q(s*.34,.93,tableZ-.085),Q(s*.34,1.76,tableZ-.085),Z,.13,.05);
            bar(Edge,Q(s*.34,.965,-.2),Q(s*.34,.965,tableZ-.15),X,.05,.06);
            bar(Edge,Q(s*.34,.99,-.16),Q(s*.34,1.66,tableZ-.17),X,.05,.07);
            if(!open){
                hull(HardSteel,Q(s*.3,.96,tableZ+.035),Q(s*.235,1.2,tableZ+.035),Z,.07,.012,.07,.012,.2);
                hull(HardSteel,Q(s*.235,1.2,tableZ+.035),Q(s*.235,1.74,tableZ+.035),Z,.07,.012,.07,.012,.2);
            }
        }
        // Storey ring behind the car. A guard hangs from it in front of the rear
        // walk: flat hangers, round hand and knee rails, toe board.
        bar(Edge,Q(-mastX-.08,5.28,2.42),Q(mastX+.08,5.28,2.42),Z,.16,.14);
        for(double x:{-2.3,0.,2.3})
            plate(Edge,Q(x,5.3,.05),Q(x,5.3,2.36),X,.06,.02);
        tube(Q(-2.3,5.27,hand),Q(2.3,5.27,hand),.021,8);
        tube(Q(-2.3,5.27,knee),Q(2.3,5.27,knee),.016,6);
        plate(Edge,Q(-2.3,5.3,.12),Q(2.3,5.3,.12),Z,.14,.012);
        // Hand-over port. The table hangs from one anchor plate on the face of the
        // lip slab: that plate and its two studs are the support of the table.
        tube(Q(-port,guardD,1.47),Q(port,guardD,1.47),.021,8);
        plate(Edge,Q(-.46,.926,-.105),Q(.46,.926,-.105),Z,.2,.022);
        for(double x:{-.2,.2})stud(Q(x,.937,-.07),side);
        for(int k=0;k<6;k++)
            spun(HardSteel,Q(-.3,1.0+k*.14,tableZ-.04),Q(.3,1.0+k*.14,tableZ-.04),.04,.04,8);
        bar(Edge,Q(-.34,1.7,tableZ-.13),Q(.34,1.7,tableZ-.13),Z,.05,.05);
        // Stop at the operator end so a crate cannot roll back onto the walk.
        bar(Mark,Q(-.3,.945,tableZ+.03),Q(.3,.945,tableZ+.03),Z,.06,.02);
        // Roller drive: geared motor slung under the table, chain case outside the
        // +X cheek. Reached from the walk by kneeling at the port, 0.6 from the guard.
        hull(Primer,Q(-.06,1.48,tableZ-.25),Q(.2,1.48,tableZ-.25),Z,.15,.16,.15,.16,.14);
        spun(Primer,Q(-.26,1.48,tableZ-.25),Q(-.06,1.48,tableZ-.25),.07,.07,10);
        spun(HardSteel,Q(.2,1.48,tableZ-.25),Q(.37,1.48,tableZ-.25),.018,.018,6);
        plate(Seal,Q(.385,1.48,tableZ-.3),Q(.385,1.48,tableZ-.1),X,.03,.1);
        plate(Seal,Q(.385,.98,tableZ-.06),Q(.385,1.72,tableZ-.06),Z,.1,.03);

        if(depot){
            // Packing-store spur toward +X at the same roller height. A pusher on
            // the -X cheek shoves a crate sideways from the table onto the spur. The
            // caller continues the line from the stub end at X=3.40.
            for(double d:{1.08,1.62}){
                bar(Edge,Q(.42,d,tableZ-.085),Q(3.4,d,tableZ-.085),Z,.13,.05);
                bar(Edge,Q(3.0,d,.012),Q(3.0,d,tableZ-.15),X,.06,.06);
                plate(Edge,Q(3.0,d,0.),Q(3.0,d,.012),X,.16,.12);
            }
            for(int k=0;k<12;k++)
                spun(HardSteel,Q(.55+k*.24,1.1,tableZ-.04),Q(.55+k*.24,1.6,tableZ-.04),.04,.04,8);
            spun(HardSteel,Q(-.78,1.35,tableZ+.1),Q(-.4,1.35,tableZ+.1),.035,.035,8);
            hull(Mark,Q(-.4,1.35,tableZ+.1),Q(-.37,1.35,tableZ+.1),Z,.16,.5,.16,.5,.1);
            bar(Edge,Q(-.74,1.35,tableZ-.13),Q(-.74,1.35,tableZ+.06),X,.08,.1);
            bar(Edge,Q(-.74,1.35,tableZ-.11),Q(-.36,1.35,tableZ-.11),Z,.05,.08);
        }
        if(pit){
            // Pit: mast base plates on four anchors, belt return pulleys with their
            // take-up frames, two car buffers on a cross sleeper.
            for(double s:{-1.,1.}){
                plate(Edge,Q(s*mastX,mastD,-.56),Q(s*mastX,mastD,-.53),X,.5,.62);
                for(double e:{-1.,1.})for(double u:{-1.,1.})
                    stud(Q(s*mastX+u*.2,mastD+e*.26,-.53),Z);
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
            // Service deck 1.13 below the shaft line, above the highest car position.
            // Front bearer bolted to the mast backs, rear bearer on two posts off the
            // rear arms. Reached by a ladder standing on the +X floor slab.
            const double deck=3.93,front=3.58,back=4.95;
            bar(Edge,Q(-mastX,front,deck-.08),Q(mastX,front,deck-.08),Z,.12,.1);
            bar(Edge,Q(-mastX,back,deck-.08),Q(mastX,back,deck-.08),Z,.12,.1);
            for(double s:{-1.,1.})
                bar(Edge,Q(s*mastX,back,2.49),Q(s*mastX,back,deck-.14),X,.1,.1);
            for(int k=0;k<10;k++)
                plate(HardSteel,Q(-1.71+k*.38,front-.05,deck-.012),Q(-1.71+k*.38,back+.05,deck-.012),Z,.024,.36);
            // Deck guard. Open only at the ladder landing on the +X side.
            for(double x:{-1.9,1.9})for(double d:{front,back})
                tube(Q(x,d,deck-.14),Q(x,d,deck+1.1),.024,8);
            for(double z:{deck+1.1,deck+.55}){
                const double r=z>deck+1.?.021:.016;const int n=z>deck+1.?8:6;
                tube(Q(-1.9,front,z),Q(1.9,front,z),r,n);
                tube(Q(-1.9,back,z),Q(1.9,back,z),r,n);
                tube(Q(-1.9,front,z),Q(-1.9,back,z),r,n);
            }
            // Landing from the ladder to the deck, and the ladder itself.
            for(double d:{4.02,4.3,4.58})
                plate(HardSteel,Q(1.9,d,deck-.012),Q(2.72,d,deck-.012),Z,.024,.26);
            bar(Edge,Q(2.0,3.86,deck-.06),Q(2.74,3.86,deck-.06),Z,.08,.05);
            bar(Edge,Q(2.0,4.74,deck-.06),Q(2.74,4.74,deck-.06),Z,.08,.05);
            for(double d:{4.08,4.52}){
                tube(Q(2.86,d,.012),Q(2.86,d,deck+1.1),.02,8);
                plate(Edge,Q(2.86,d,0.),Q(2.86,d,.012),X,.12,.1);
                bar(Edge,Q(2.74,d,deck-.06),Q(2.86,d,deck-.06),Z,.05,.04);
            }
            for(int k=1;k<=14;k++)
                tube(Q(2.86,4.08,k*.28),Q(2.86,4.52,k*.28),.014,6);
        }
        if(!landed)return;

        // ---- The car, parked at this floor. An open frame: nothing is plated, so
        // from the floors below you see its beams, the lane and the shaft.
        const double carX=1.92,front=1.9,rear=4.96,beam=.48;
        for(double s:{-1.,1.}){
            // Carriage on the mast: upright, two rollers inside the guide track on
            // stub axles, belt clamp, level vane.
            hull(Edge,Q(s*2.05,mastD,.3),Q(s*2.05,mastD,2.7),X,.14,.5,.14,.5,.14);
            for(double z:{.5,2.5}){
                spun(Seal,Q(s*(mastX-.222),mastD,z),Q(s*(mastX-.166),mastD,z),.058,.058,10);
                spun(HardSteel,Q(s*2.1,mastD,z),Q(s*(mastX-.22),mastD,z),.024,.024,6);
            }
            hull(Mark,Q(s*2.1,mastD-.225,2.2),Q(s*(mastX+.1),mastD-.245,2.2),Z,.2,.07,.2,.07,.2);
            if(s>0.)plate(HardSteel,Q(s*2.1,mastD+.2,.32),Q(s*(mastX-.2),mastD+.2,.32),Z,.1,.008);
            // Side beam hung from the carriage: two ties above, a gusset below.
            bar(Edge,Q(s*carX,front,beam),Q(s*carX,rear,beam),Z,.18,.1);
            bar(HardSteel,Q(s*2.0,mastD-.2,2.5),Q(s*carX,front+.1,beam+.08),X,.05,.07);
            bar(HardSteel,Q(s*2.0,mastD+.2,2.5),Q(s*carX,rear-.1,beam+.08),X,.05,.07);
            hull(Edge,Q(s*1.98,mastD,.36),Q(s*1.98,mastD,.44),X,.2,1.0,.2,.5,.1);
            // Rail across the car: carries the transfer head and the lane behind it.
            bar(HardSteel,Q(s*.42,front,beam+.11),Q(s*.42,rear,beam+.11),Z,.06,.07);
            // Under-frame diagonal from the front corner to the centre of the rear beam.
            bar(HardSteel,Q(s*(carX-.1),front+.08,beam-.07),Q(s*.1,rear-.08,beam-.07),Z,.03,.07);
        }
        // Cross beams carry the two rails to the side beams.
        for(double d:{front,2.9,3.95,rear})
            bar(Edge,Q(-carX,d,beam),Q(carX,d,beam),Z,.14,.1);
        bar(Edge,Q(-2.05,mastD,2.66),Q(2.05,mastD,2.66),Z,.16,.2);
        // Rail stop at the landing end.
        bar(Mark,Q(-.5,front-.02,beam+.19),Q(.5,front-.02,beam+.19),Z,.08,.04);
        const double dock=2.31,railTop=beam+.145;
        // Accumulation lane behind the transfer head: 14 rollers at the same height,
        // closed cheeks on four saddles, guides, a rubber end stop. Holds three
        // stacks of two, so one trip clears six crates plus the two on the head.
        for(double s:{-1.,1.}){
            bar(Edge,Q(s*.33,2.74,railTop+.085),Q(s*.33,4.9,railTop+.085),Z,.11,.05);
            for(double d:{2.82,3.5,4.16,4.82})
                bar(Edge,Q(s*.3,d,railTop+.015),Q(s*.45,d,railTop+.015),Z,.03,.06);
            plate(HardSteel,Q(s*.235,2.72,railTop+.19),Q(s*.235,4.88,railTop+.19),Z,.07,.012);
        }
        for(int k=0;k<14;k++)
            spun(HardSteel,Q(-.3,2.82+k*.155,railTop+.115),Q(.3,2.82+k*.155,railTop+.115),.04,.04,8);
        bar(Seal,Q(-.3,4.92,railTop+.2),Q(.3,4.92,railTop+.2),Z,.09,.03);
        // Transfer head docked at the landing end. Remove this call and the two
        // crates on it if the caller places the head.
        shuttle38(Q(0.,dock,railTop),side);
        const double bed=railTop+.155;
        crate38(Q(0.,dock,bed),side,X);
        crate38(Q(0.,dock,bed+.25),side,X);
        // One crate waiting on the table, long side into the port, within reach.
        crate38(Q(0.,1.36,tableZ),side,X);
    }
