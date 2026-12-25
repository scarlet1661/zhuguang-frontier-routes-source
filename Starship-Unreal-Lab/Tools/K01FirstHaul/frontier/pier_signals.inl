// ZG-FRONTIER-HARBOUR-67. Pier signal hardware of the three Haven freight
// gates. Bay-local centimetres: +X out of the gate, slip datum at the origin,
// the same frame as Sister66. Seen from outside, screen right is -Y, so every
// face is laid out with Across = -Y and nothing reads mirrored.
//
// One door carries a pair of hooded signal boxes on the two free wall panels
// above the octagon shoulders (wall plane x 5026, |y| 2450..3290,
// z 1790..2330, measured on the 297 facade). A box holds the painted door
// number and one lamp cluster: outbound arrow, inbound arrow, hold bar.
// Finish slots are used as plain part lists here:
//   Seal case, HardSteel bracket and visor,
//   Frost numeral, Glass own-door underline, Lamp inbound arrow,
//   Edge outbound arrow, Mark hold bar.
struct Signal67{
    Metal& M;
    static constexpr double Wall=5026.,Reach=2870.,Rise=2060.,Pier=5362.,Face=46.,Proud=49.;
    explicit Signal67(Metal& Steel):M(Steel){}
    void bar(int Mat,V2 A,V2 B,double Thick,double Z0,double Top){
        const V2 D=B-A;
        M.pad(Mat,(A.X+B.X)*.5,(A.Y+B.Y)*.5,D.Size()+Thick*.62,Thick,Z0,Top,Thick*.27,0.,FMath::Atan2(D.Y,D.X));
    }
    // Routed stencil numerals, 3.7 m tall, 0.44 m stroke. Only 1, 2 and 3
    // exist on this quay. The 2 keeps its diagonal and the 3 its full right
    // stem so they stay apart at a dozen pixels.
    void numeral(int Door,double x,double y){
        const double t=44.,w=74.,h=165.;
        auto Stroke=[&](double x0,double y0,double x1,double y1){bar(Frost,V2(x+x0,y+y0),V2(x+x1,y+y1),t,Face,Proud);};
        if(Door==1){Stroke(14.,-h,14.,h);Stroke(14.,h,-56.,h-66.);}
        else if(Door==2){Stroke(-w,h,w,h);Stroke(w,h,w,46.);Stroke(w,46.,-w,-h);Stroke(-w,-h,w,-h);}
        else{Stroke(-w,h,w,h);Stroke(w,h,w,-h);Stroke(-20.,0.,w,0.);Stroke(-w,-h,w,-h);}
    }
    // A single arrowhead aperture. Toward is +1 when it points along +u.
    void chevron(int Mat,double u,double v,double Toward){
        const double a=50.,h=122.;
        bar(Mat,V2(u+Toward*a,v),V2(u-Toward*a,v+h),38.,Face,Proud);
        bar(Mat,V2(u+Toward*a,v),V2(u-Toward*a,v-h),38.,Face,Proud);
    }
    // Side is +1 for the box at +Y (screen left of the gate), -1 at -Y.
    // Across is -Y, so the gate lies toward +u for the +Y box.
    void head(int Door,double Side){
        M.place(V3(Wall,Side*Reach,Rise),V3(0.,-1.,0.),V3::ZAxisVector,V3::XAxisVector);
        const double g=Side;                 // u direction that leads to the gate
        const double ub=-g*206.,ul=g*186.;   // number case outboard, lamp case inboard
        // Two wall rails on eight stand-offs carry both cases.
        for(double v:{-196.,196.})M.pad(HardSteel,0.,v,780.,14.,0.,10.,3.);
        for(double u:{-340.,-110.,110.,340.})for(double v:{-196.,196.})M.pad(HardSteel,u,v,30.,30.,0.,12.,6.);
        M.pad(Seal,ub,0.,340.,480.,10.,Face,18.,5.,0.,HardSteel);
        M.pad(Seal,ul,0.,400.,480.,10.,Face,18.,5.,0.,HardSteel);
        numeral(Door,ub,24.);
        M.pad(Glass,ub,-212.,236.,24.,Face,Proud,6.);
        chevron(Edge,ul-g*100.,66.,-g);
        chevron(Lamp,ul+g*100.,66.,g);
        M.pad(Mark,ul,-176.,310.,48.,Face,Proud,11.);
        // One visor over the pair, end cheeks, a fin between the two arrow
        // apertures and a shelf over the hold bar, so a lit lens does not
        // wash its neighbour or the wall.
        M.pad(HardSteel,0.,250.,796.,14.,6.,118.,4.);
        for(double u:{-394.,394.})M.pad(HardSteel,u,170.,8.,150.,6.,92.,3.);
        M.pad(HardSteel,ul,66.,8.,300.,Face,84.,2.);
        M.pad(HardSteel,ul,-120.,380.,6.,Face,70.,2.);
        // Junction box under the number case, feed along the lower rail.
        M.pad(HardSteel,ub,-254.,90.,24.,0.,26.,6.);
        M.pad(HardSteel,0.,-214.,400.,9.,2.,9.,3.);
    }
    void door(int Door){head(Door,1.);head(Door,-1.);}
    // Marker on the pier face between two gates, at the bay boundary
    // (bay-local y -4400 of the lower-numbered door). A blade standing 0.7 m
    // off the pier: one lens on its nose for the approach, one on each flank
    // for a pilot already at a threshold beside it. All three are Lamp.
    void post(){
        M.place(V3(Pier,-4400.,700.),V3(0.,-1.,0.),V3::ZAxisVector,V3::XAxisVector);
        M.pad(HardSteel,0.,0.,150.,700.,0.,8.,6.);
        M.pad(Seal,0.,0.,112.,640.,8.,70.,14.,4.,0.,HardSteel);
        M.pad(Lamp,0.,0.,60.,560.,70.,73.,12.);
        for(double u:{-57.5,57.5})M.pad(Lamp,u,0.,3.,560.,22.,62.,1.);
        M.pad(HardSteel,0.,334.,150.,12.,0.,104.,3.);
        M.pad(HardSteel,0.,-352.,9.,64.,2.,11.,3.);
    }
};
