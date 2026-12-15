    // ZG-K01-FIRSTHAUL-PICKER-35. Members for struct Harvest:Arcade. Metres, Z up.
    // from = centre of the footprint on the floor. along / across = horizontal unit
    // bases supplied by the caller; nothing below assumes a world direction.
    // Aisle picker: push by the bar at the +along end, lock the two swivel castors,
    // board over the -along steps with the deck down (0.71), close the gate, raise.
    // Deck travel 0.71 .. 1.80; the guard top is 1.119 above the deck, 2.919 at most.
    static double low35(){return .71;}
    static double high35(){return 1.80;}
    // Crate seats on the truck, relative to from. k=0 picking cradle at the hand,
    // k=1 deck, k=2 stacked on k=1. The crate's long side lies on `across`:
    // call tote35(seat35(from,along,across,k,deck),across,along).
    V3 seat35(V3 from,V3 along,V3 across,int k,double deck=1.45){
        return from+along*.545+Z*(deck+(k==0?.78:k==1?0.:.25));
    }
    void castor35(V3 foot,V3 roll,V3 side,bool swivel){
        // foot is on the floor under the kingpin. A swivel castor trails by 32 mm.
        const V3 hub=foot-roll*(swivel?.032:0.)+Z*.08;
        spun(Seal,hub-side*.022,hub+side*.022,.08,.08,15);
        spun(Edge,hub-side*.027,hub+side*.027,.05,.05,10);
        rail(HardSteel,hub-side*.044,hub+side*.044,.014);
        for(double k:{-1.,1.})
            hull(HardSteel,hub+side*(.036*k)-Z*.015,hub+side*(.036*k)+Z*.105,roll,.055,.008,.075,.008);
        hull(HardSteel,hub-side*.045+Z*.111,hub+side*.045+Z*.111,roll,.075,.012,.075,.012);
        const V3 king=foot+Z*.197;
        if(swivel)spun(Edge,king,king+Z*.025,.042,.042,12);
        else hull(Edge,king,king+Z*.025,roll,.075,.07,.075,.07,.1);
        hull(HardSteel,king+Z*.025-side*.05,king+Z*.025+side*.05,roll,.10,.008,.10,.008);
        // Brake tread, shown pressed: the wheel and the swivel are both held.
        if(swivel)hull(Mark,hub-roll*.058+Z*.10,hub-roll*.118+Z*.07,side,.05,.008,.058,.008);
    }
    void tote35(V3 from,V3 along,V3 across){
        auto P=[&](double a,double c,double z){return from+along*a+across*c+Z*z;};
        for(double h:{-1.,1.}){
            // Hard skid ring. It drops 20 mm into the mouth of the crate below.
            hull(Edge,P(-.2725,h*.1625,.01),P(.2725,h*.1625,.01),across,.02,.02,.02,.02,.2);
            hull(Edge,P(h*.2625,-.1525,.01),P(h*.2625,.1525,.01),along,.02,.02,.02,.02,.2);
            hull(Porcelain,P(-.29,h*.184,.1435),P(.29,h*.184,.1435),across,.012,.223,.012,.223);
            hull(Porcelain,P(h*.284,-.178,.1435),P(h*.284,.178,.1435),along,.012,.223,.012,.223);
            // Rolled rim: the next crate's shoulder lands on this, pitch 0.25.
            hull(Edge,P(-.30,h*.188,.2575),P(.30,h*.188,.2575),across,.024,.025,.024,.025,.24);
            hull(Edge,P(h*.288,-.176,.2575),P(h*.288,.176,.2575),along,.024,.025,.024,.025,.24);
            // Grip: a ledge under the rim at each end and the finger pocket below it.
            hull(Edge,P(h*.289,-.08,.2325),P(h*.289,.08,.2325),along,.022,.025,.022,.025,.3);
            panel(Seal,P(h*.2905,0.,.185),across,Z,along*h,.15,.06,.004,.012,.003);
            for(double a:{-.19,0.,.19})
                hull(Porcelain,P(a,h*.194,.032),P(a,h*.194,.245),along,.02,.008,.02,.008);
            for(double c:{-.13,.13})
                hull(Porcelain,P(h*.294,c,.032),P(h*.294,c,.245),across,.02,.008,.02,.008);
            // Wipe-clean liner: mouth 0.552 x 0.352 clear inside.
            panel(Seal,P(0.,h*.176,.14),along,Z,across*(-h),.552,.20,.002,.014,.001);
            panel(Seal,P(h*.276,0.,.14),across,Z,along*(-h),.352,.20,.002,.014,.001);
        }
        hull(Porcelain,P(-.29,0.,.026),P(.29,0.,.026),across,.38,.012,.38,.012,.2);
        panel(Seal,P(0.,0.,.036),along,across,Z,.552,.352,.004,.02,.004);
    }
    void pick35(V3 from,V3 along,V3 across){lift35(from,along,across,1.45);}
    void lift35(V3 from,V3 along,V3 across,double deck){
        deck=FMath::Min(high35(),FMath::Max(low35(),deck));
        auto P=[&](double a,double c,double z){return from+along*a+across*c+Z*z;};
        // Two-stage scissor, 1.40 m between pins. One end of each stage is pinned at
        // -0.68, the other end rolls: on the side beam below, under the deck above.
        const double arm=1.40,low=.40,pin=deck-.115,rear=-.68;
        const double rise=(pin-low)*.5,slope=rise/arm;
        const double span=arm*FMath::Sqrt(1.-slope*slope),fore=rear+span;
        // Chassis: two side beams, three cross members, power pack inside the frame.
        for(double h:{-1.,1.}){
            hull(Primer,P(-.86,h*.36,.29),P(.86,h*.36,.29),across,.08,.12,.08,.12,.16);
            castor35(P(-.74,h*.36,0.),along,across,false);
            castor35(P(.74,h*.36,0.),along,across,true);
            for(double e:{-1.,1.}){
                // Corner rollers ride the bed legs if the truck is pushed off line.
                const V3 r=P(e*.86,h*.445,.29);
                spun(Seal,r-Z*.04,r+Z*.04,.035,.035,12);
                rail(HardSteel,r-Z*.05,r+Z*.062,.014);
                hull(HardSteel,P(e*.86,h*.39,.345),P(e*.86,h*.455,.345),along,.05,.012,.05,.012);
            }
            // Fixed lug, lower roller, its keeper and the two travel stops.
            hull(Edge,P(rear,h*.309,.33),P(rear,h*.309,.445),along,.09,.022,.06,.022);
            spun(Edge,P(fore,h*.345,low),P(fore,h*.385,low),.05,.05,14);
            hull(HardSteel,P(.42,h*.365,.4615),P(.815,h*.365,.4615),across,.05,.012,.05,.012);
            for(double a:{.42,.815})
                hull(HardSteel,P(a,h*.365,.35),P(a,h*.365,.4555),along,.02,.05,.02,.05,.12);
        }
        hull(Primer,P(-.82,-.32,.29),P(-.82,.32,.29),along,.07,.10,.07,.10,.16);
        hull(Primer,P(.82,-.32,.29),P(.82,.32,.29),along,.07,.10,.07,.10,.16);
        hull(Primer,P(-.18,-.32,.27),P(-.18,.32,.27),along,.07,.10,.07,.10,.16);
        spun(Primer,P(-.61,-.07,.285),P(-.33,-.07,.285),.075,.075,14,Edge);
        spun(Edge,P(-.56,.10,.285),P(-.40,.10,.285),.06,.06,12,HardSteel);
        hull(HardSteel,P(-.40,.10,.285),P(-.31,.10,.285),across,.09,.09,.09,.09,.14);
        hull(Primer,P(-.62,-.20,.215),P(-.28,-.20,.215),across,.03,.03,.03,.03);
        hull(Primer,P(-.62,.20,.215),P(-.28,.20,.215),across,.03,.03,.03,.03);
        hull(Primer,P(-.60,-.215,.215),P(-.60,.215,.215),along,.03,.03,.03,.03);
        hull(Primer,P(-.30,-.215,.215),P(-.30,.215,.215),along,.03,.03,.03,.03);
        for(double h:{-1.,1.})for(double a:{-.60,-.30})
            hull(Primer,P(a,h*.215,.215),P(a,h*.30,.26),along,.03,.02,.03,.02);
        // Lowering valve: pull to bring the deck down with the power off.
        rail(HardSteel,P(-.355,.145,.285),P(-.355,.235,.285),.012);
        spun(Edge,P(-.355,.235,.285),P(-.355,.255,.285),.02,.02,10);
        // Scissor leaves. Inner pair starts at the fixed lug, outer pair at the roller.
        const V3 scissorArm=along*span+Z*rise,back=Z*rise-along*span;
        const V3 dr=scissorArm*(1./arm),db=back*(1./arm);
        for(int stage=0;stage<2;stage++){
            const double z=low+stage*rise;
            for(double h:{-1.,1.}){
                const double in=h*(stage?.325:.28),out=h*(stage?.28:.325);
                hull(Edge,P(rear,in,z)-dr*.04,P(rear,in,z)+scissorArm+dr*.04,across,.035,.07,.035,.07,.22);
                hull(Edge,P(fore,out,z)-db*.04,P(fore,out,z)+back+db*.04,across,.035,.07,.035,.07,.22);
            }
            rail(HardSteel,P(rear+span*.5,-.351,z+rise*.5),P(rear+span*.5,.351,z+rise*.5),.03);
        }
        rail(HardSteel,P(rear,-.326,low),P(rear,.326,low),.03);
        rail(HardSteel,P(fore,-.393,low),P(fore,.393,low),.03);
        rail(HardSteel,P(rear,-.351,low+rise),P(rear,.351,low+rise),.03);
        rail(HardSteel,P(fore,-.351,low+rise),P(fore,.351,low+rise),.03);
        rail(HardSteel,P(rear,-.373,pin),P(rear,.373,pin),.03);
        rail(HardSteel,P(fore,-.306,pin),P(fore,.306,pin),.03);
        // Ram: trunnion on the middle cross member, rod eye on a tube 0.7 up the inner
        // leaves. Barrel 0.40; pin-to-pin lengths are in check/measure.json.
        const V3 base=P(-.18,0.,.335),eye=P(rear+span*.7,0.,low+rise*.7);
        const V3 thrust=(eye-base).GetSafeNormal();
        rail(HardSteel,P(rear+span*.7,-.2625,low+rise*.7),P(rear+span*.7,.2625,low+rise*.7),.04);
        for(double h:{-1.,1.})
            hull(Edge,P(-.18,h*.05,.31),P(-.18,h*.05,.375),along,.07,.016,.045,.016);
        rail(HardSteel,P(-.18,-.064,.335),P(-.18,.064,.335),.022);
        spun(Primer,base+thrust*.03,base+thrust*.40,.034,.034,14);
        spun(Seal,base+thrust*.40,base+thrust*.425,.038,.03,14);
        spun(HardSteel,base+thrust*.425,eye-thrust*.03,.017,.017,12);
        spun(Edge,eye-thrust*.045,eye+thrust*.03,.03,.03,10);
        rail(Seal,P(-.31,.10,.30),base+thrust*.07+across*.03,.018);
        // Deck: two under-rails over the leaves, end ties, plate, grip bars, kick plates.
        for(double h:{-1.,1.}){
            hull(Primer,P(-.78,h*.29,deck-.05),P(.78,h*.29,deck-.05),across,.16,.04,.16,.04,.2);
            hull(Edge,P(rear,h*.354,deck-.15),P(rear,h*.354,deck-.07),along,.06,.021,.09,.021);
            spun(Edge,P(fore,h*.2175,pin),P(fore,h*.2575,pin),.045,.045,14);
            hull(HardSteel,P(.425,h*.2375,deck-.1715),P(.79,h*.2375,deck-.1715),across,.05,.012,.05,.012);
            for(double a:{.425,.79})
                hull(HardSteel,P(a,h*.2375,deck-.1655),P(a,h*.2375,deck-.07),along,.02,.05,.02,.05,.12);
            hull(Porcelain,P(-.80,h*.394,deck+.05),P(.80,h*.394,deck+.05),across,.012,.10,.012,.10);
        }
        hull(Primer,P(-.775,-.37,deck-.05),P(-.775,.37,deck-.05),along,.05,.04,.05,.04,.2);
        hull(Primer,P(.775,-.37,deck-.05),P(.775,.37,deck-.05),along,.05,.04,.05,.04,.2);
        hull(HardSteel,P(-.80,0.,deck-.015),P(.80,0.,deck-.015),across,.80,.03,.80,.03,.25);
        hull(Porcelain,P(.794,-.388,deck+.05),P(.794,.388,deck+.05),along,.012,.10,.012,.10);
        for(int i=0;i<10;i++)
            hull(Seal,P(-.72+i*.11,-.35,deck+.002),P(-.72+i*.11,.35,deck+.002),along,.03,.004,.03,.004);
        // Guard 1.10 above the deck, mid rail at 0.56. The rack side is reached over
        // the top rail; it stays a rail, not a panel, so trays are seen through it.
        for(double h:{-1.,1.}){
            for(double a:{-.781,0.,.781})
                rail(Porcelain,P(a,h*.381,deck-.03),P(a,h*.381,deck+1.119),.038);
            rail(Porcelain,P(-.80,h*.381,deck+1.10),P(.80,h*.381,deck+1.10),.038);
            rail(Porcelain,P(-.781,h*.381,deck+.56),P(.781,h*.381,deck+.56),.03);
            // Cradle hangers between the mid and the top rail.
            for(double a:{.40,.69})
                rail(Primer,P(a,h*.381,deck+.56),P(a,h*.381,deck+1.10),.026);
        }
        rail(Porcelain,P(.781,-.381,deck+1.10),P(.781,.381,deck+1.10),.038);
        rail(Porcelain,P(.781,-.381,deck+.56),P(.781,.381,deck+.56),.03);
        // Self-closing gate at the steps. Opens inward only: the latch plate is its stop.
        for(double c:{-.33,.33})rail(Porcelain,P(-.781,c,deck+.50),P(-.781,c,deck+1.09),.03);
        for(double z:{.56,1.06})rail(Porcelain,P(-.781,-.33,deck+z),P(-.781,.33,deck+z),.03);
        for(double z:{.62,1.0})spun(Edge,P(-.781,-.366,deck+z-.03),P(-.781,-.366,deck+z+.03),.02,.02,10);
        hull(Edge,P(-.795,.381,deck+1.02),P(-.795,.325,deck+1.02),Z,.05,.008,.05,.008);
        // Picking cradle: two bearers and a spine, tabs outside the crate's skid ring.
        for(double a:{.40,.69}){
            hull(Primer,P(a,-.381,deck+.7675),P(a,.381,deck+.7675),along,.04,.025,.04,.025,.2);
            for(double h:{-1.,1.})
                hull(Edge,P(a,h*.285,deck+.78),P(a,h*.285,deck+.798),along,.04,.015,.04,.015);
        }
        hull(Primer,P(.345,0.,deck+.7675),P(.745,0.,deck+.7675),across,.03,.025,.03,.025,.2);
        for(double a:{.3633,.7267})
            hull(Edge,P(a,0.,deck+.78),P(a,0.,deck+.798),along,.012,.03,.012,.03);
        // Deck seat for the full crates below the cradle.
        for(double a:{.3625,.7275})
            hull(Edge,P(a,-.2,deck+.006),P(a,.2,deck+.006),along,.014,.012,.014,.012);
        for(double h:{-1.,1.})
            hull(Edge,P(.50,h*.2825,deck+.006),P(.59,h*.2825,deck+.006),across,.01,.012,.01,.012);
        // Control on the middle post, turned to the standing place: a sprung
        // up/down lever that only moves the deck while held, and one stop.
        hull(Primer,P(.075,.335,deck+.86),P(.075,.335,deck+1.0),along,.12,.07,.12,.05,.16);
        rail(HardSteel,P(.045,.335,deck+1.0),P(.045,.318,deck+1.06),.012);
        spun(Seal,P(.045,.318,deck+1.06),P(.045,.3128,deck+1.08),.014,.014,9);
        spun(Mark,P(.105,.30,deck+.95),P(.105,.282,deck+.95),.02,.02,12);
        rail(Seal,P(.03,.352,deck+.86),P(.03,.352,deck-.03),.016);
        // Two steps at the -along end; the third rise is the lowered deck (0.71).
        for(double c:{-.27,.27}){
            hull(Primer,P(-.87,c,.24),P(-.87,c,.47),along,.03,.03,.03,.03);
            hull(Primer,P(-.87,c,.44),P(-.96,c,.13),across,.012,.05,.012,.05);
        }
        for(int k=0;k<2;k++){
            const double a=k?-.89:-.95,z=k?.455:.23;
            hull(HardSteel,P(a,-.30,z-.0125),P(a,.30,z-.0125),along,.14,.025,.14,.025,.22);
            hull(Seal,P(a,-.27,z+.002),P(a,.27,z+.002),along,.10,.004,.10,.004);
        }
        // Push bar outside the deck end, clear of the guard at every height.
        for(double c:{-.25,.25}){
            hull(Primer,P(.855,c,.29),P(.92,c,.29),across,.04,.04,.04,.04);
            rail(Porcelain,P(.90,c,.29),P(.90,c,1.0),.034);
        }
        rail(Porcelain,P(.90,-.267,1.0),P(.90,.267,1.0),.034);
        spun(Seal,P(.90,-.18,1.0),P(.90,.18,1.0),.022,.022,10);
    }
    // The truck with its three crates in place.
    void crew35(V3 from,V3 along,V3 across,double deck=1.45){
        lift35(from,along,across,deck);
        for(int k=0;k<3;k++)tote35(seat35(from,along,across,k,deck),across,along);
    }
