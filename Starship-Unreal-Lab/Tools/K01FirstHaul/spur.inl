// Farwatch interlock. The lighters are station plant. The fixed beam, its
// terminals and both watch rooms live in the same datum as the transfer ring.
// Coordinates in metres. The 11.00 m rail tread and 0.60 m service platforms
// come from the measured LIGHTER-08 wheel and pad datums.
struct ShipmentArm : OrbitPier{
    explicit ShipmentArm(Metal& Metalwork):OrbitPier(Metalwork){}
    static constexpr double way=-92.;
    static constexpr double stopA=68.;
    static constexpr double stopB=222.;
    V3 L(double x,double y,double z)const{return V3(x,y+way,z);}
    // A continuously varying, mitred pressure section rather than mitres
    // of overlapping slabs. Optional border to hold the rib flashing.
    struct Form{double x,y,z,w,h,k;};
    Loop ring(Form p){
        return ribbon(L(p.x,p.y,p.z),Y,Z,p.w,p.h,p.k);
    }
    void throat(int colour,Form a, Form b){
        join(colour,ring(a),ring(b),L(a.x,a.y,a.z));
    }
    // Long folded extrusions with a separate support surface.
    void runner(int m,double ax,double bx,double y,double z,double w,double h,double k=.09,int end=-1){
        hull(m,L(ax,y,z),L(bx,y,z),Y,w,h,w,h,k,end);
    }
    void panelY(int m,double x,double y,double z,double w,double h,double d,double b=.12,double lip=.028){
        panel(m,L(x,y,z),X,Z,Y,w,h,d,b,lip);
    }
    void panelX(int m,double x,double y,double z,double w,double h,double d,double b=.12,double lip=.03){
        panel(m,L(x,y,z),Y,Z,X,w,h,d,b,lip);
    }
    void archAt(double x,double width,double over,double depth, int mat){
        // Four knees. The station side remains open to the loading cradle.
        for(double hand:{-1.,1.}){
            const V3 b=L(x,hand*over,0.);
            hull(mat,b-Z*3.,b+Z*12.44,X,width,depth,width,depth,.21);
            hull(mat,b+Z*12.25,b-Y*hand*4.25+Z*16.61,X,width,depth,width,depth,.18);
            hull(Edge,b+Y*hand*.1+Z*15.,b+Y*hand*.1-Z*.42,X,width*.49,depth*.74,width*.28,depth*.8);
            hull(HardSteel,b-Z*3.07,b+Z*1.,X,width*1.38,depth*1.42,width,depth);
            const V3 shoe=b+Y*(depth*.455);
            panel(HardSteel,shoe+Z*6.23,X,Z,Y,width*.91,10.1,.52,.15);
            for(int k=0;k<4;k++){
                panel(k==2?Mark:Edge,shoe+Z*(2.82+2.24*k)+Y*.061,X,Z,Y,width*.65,1.96,.181,.1);
            }
            // Downcasting task luminaire in the return.
            const V3 u=Z+Y*hand;
            panel(HardSteel,b+Z*12.01-Y*hand*2.09,X,u.GetSafeNormal(),(Y*(-hand)+Z).GetSafeNormal(),width*.71,1.84,1.63,.09);
            panelY(hand>0?Frost:Lamp,x,over*hand+depth*.50,10.72,width*.49,.315,.15,.06,.021);
        }
        hull(mat,L(x,4.09-over,16.54),L(x,over-4.09,16.54),X,width,depth,width,depth,.26);
    }
    void galleryLight(double x,double y,double z,double w,int n,int phase){
        // Actual window depth, inner metal reveal and perimeter drip.
        panelY(HardSteel,x,y,z,w+.84,3.44,1.15,.39,.072);
        panelY(Seal,x,y+.045,z,w+.37,2.54,.15,.24);
        const double dx=w/n;
        for(int j=0;j<n;j++){
            const double a=x+(j+.5-.5*n)*dx;
            int mat=(j+phase)%9==1|| (j+phase)%11==4?Lamp:(j+phase)%4==0?Frost:Glass;
            panelY(mat,a,y+.13,z,dx-.121,1.76,.142,.16,.046);
            panelY(Edge,a,y+.159,z-.41,dx-.117,.058,.08,.01,.011);
            if(j<n-1)panelY(HardSteel,a+dx*.5,y+.281,z,.121,2.25,.38,.033,.024);
            if((j+phase)%5==1)panelY(Primer,a,y+.257,z+.61,dx-.052,.72,.212,.11);
        }
        runner(Edge,x-.5*w-.43,x+.5*w+.43,y+.12,z+1.17,.45,.24);
        runner(Primer,x-.5*w-.46,x+.5*w+.46,y+.05,z-1.1,.52,.31);
        for(int i=0;i<2;i++){
            double a=x+(i?1.:-1.)*(.5*w-.37);
            panelY(Mark,a,y+.09,z-1.42,.71,.13,.16,.023,.009);
        }
    }
    // A continuous, load-bearing trolley rail. The swept wheels pass below
    // the web shoes. The top drops into the two pressure-room bulkheads.
    void carryingWay(){
        runner(Edge,43.,247.,0.,10.92,2.32,.16,.014);
        runner(HardSteel,43.,247.,0.,12.43,.76,2.878,.08);
        runner(Edge,43.,247.,0.,13.91,3.71,.48,.09);
        runner(Primer,43.,247.,0.,14.65,3.19,1.12,.07);
        // Outboard insulated current duct with one copper contact strip.
        runner(Seal,43.,247.,1.905,14.45,.55,.88);
        runner(Mark,43.,247.,2.218,14.54,.13,.17);
        // Four chords. Clear triangle bays let the illuminated cargo
        // obscuring or revealing the far gallery give the observer parallax.
        constexpr double start=78.,span=10.31;
        for(int side:{-1,1}){
            runner(HardSteel,76.,216.,side*2.03,15.23,1.19,.64);
            runner(Primer,75.,217.,side*2.03,22.39,1.14,1.1);
            for(int j=0;j<13;j++){
                double x=start+span*j;
                double y=side*2.03;
                const V3 toe=L(x+.5*span,y,15.4),shoulder=L(x,y,22.17);
                for(int sign:{-1,1}){
                    V3 top=shoulder+X*(sign>0?span:0.);
                    V3 d=(top-toe).GetSafeNormal();
                    brace(HardSteel,toe,top,.81);
                    brace(Edge,toe+Y*side*.38,top+Y*side*.38,.24);
                    hull(Primer,toe, toe+d*1.23,Y,.88,1.12,.87,.88);
                }
                panel(Edge,shoulder+Y*side*.65,X,Z,Y*side,2.04,1.36,.46,.175);
                panel(j%3?Primer:Mark,toe+Y*side*.65,X,Z,Y*side,2.83,1.31,1.07,.21);
                if(side==1){
                    // service panels with visible plate thickness
                    panelY(j%3?HardSteel:Primer,x+.5*span,y+.38,14.37,span-.28,1.01,.42,.11);
                    panelY(Seal,x+1.1,y+.48,14.41,1.29,.45,.26,.08);
                    for(int l=0;l<3;l++)panelY(l==0?Lamp:Edge,x+.76+l*.32,y+.565,14.415,.133,.16,.21,.034);
                    if(j%3==1)panelY(Frost,x+7.3,y+.531,14.42,2.68,.17,.21,.04,.016);
                }
                if(side==1&&j%2==0){
                    hull(Edge,shoulder,shoulder-Y*4.06,X,.52,.48,.52,.48);
                }
            }
        }
        // Vacuum jacket and cable race. A second power loop runs along the
        // near edge; splits at each removable ten metre cassette.
        spun(HardSteel,L(74,-2.,23.45),L(216,-2.,23.45),.53,.53,12);
        spun(Edge,L(74,-.27,23.25),L(216,-.27,23.25),.33,.33,10);
        runner(Seal,74.,216.,1.91,23.33,1.43,.89);
        for(int j=0;j<13;j++){
            const double x=start+span*j;
            runner(j==0||j==12?Mark:Edge,x+.14,x+span-.14,1.901,23.72,1.415,.37);
            runner(Primer,x-.29,x+.29,0.,23.4,5.36,1.68);
            for(int k=0;k<4;k++){
                panelY(HardSteel,x+1.13+k*2.6,2.641,23.19,1.97,.41,.26,.06);
            }
        }
    }
    // The long, sunward shield hides a ribbon of lower-temperature stores
    // and anchors the moving half while the cold truss expands independently.
    void keel(){
        const Form root={14.,-30.,2.,42.,29.,6.6},neck={50.,-38.,-2.,34.,28.,6.5},
            offset={71.,-39.,-3.7,29.,25.,6.8},mid={187.,-39.,-3.7,29.,25.,6.8},
            nose={241.,-25.,-5.,28.,24.,6.9},cap={253.,-25.,-5.,23.,19.,5.3};
        throat(Primer,root,neck);throat(HardSteel,neck,offset);throat(Primer,offset,mid);
        throat(Primer,mid,nose);throat(Edge,nose,cap);
        W.Sections[HardSteel].cap(ring(cap),X,Y);
        W.Sections[HardSteel].cap(ring(root),-X,Y);
        // Shadow seam between upper long panels, stores behind the spine.
        for(int i=0;i<7;i++){
            double x=71.+(i+.5)*116./7.;
            panelY(HardSteel,x,-23.67,-3.7,16.58,12.2,1.72,.76);
            panelY(i%3?Porcelain:Primer,x,-23.17,-5.1,16.22,7.2,.831,.64);
            panelY(Seal,x,-22.93,-6.42,11.69,2.44,.441,.31);
            runner(Edge,x-8.3,x+8.3,-23.56,2.14,1.12,.87);
            for(int k=0;k<6;k++)panelY(k?Primer:Mark,x-4.45+1.76*k,-22.65,-6.44,1.41,1.82,.51,.18);
            for(int side:{-1,1}){
                V3 cut=(Y+Z*side).GetSafeNormal(),vs=cut^X;
                V3 v=L(x,-27.84,-3.7+9.01*side);
                panel(i%2?Primer:Edge,v+cut*.71,X,vs,cut,16.31,8.97,2.06,.43,.16);
                panel(HardSteel,v+cut*.962,X,vs,cut,10.72,2.35,.61,.25);
                for(int j=0;j<4;j++)panel(j?Edge:Mark,v+X*(-3.+j*2.1)+cut*1.189,X,vs,cut,1.94,1.63,.61,.17);
            }
            panel(i%2?Porcelain:Edge,L(x,-39,9.72),X,Y,Z,16.34,16.44,2.71,.67,.21);
            V3 inlet=L(x,-25.,-6.81);
            if(i==0||i==6){
                hull(HardSteel,inlet,L(x,0.,-5.07),X,14.,13.58,14.,8.27);
            }else{
                galleryLight(x,-23.15,-.15,14.5,6,i);
            }
        }
        // Two tension triangles down to an exchange sump. Clear the tug,
        // and create a sharp profile below the irregular main structure.
        V3 sump=L(133.,-37.,-42.);
        for(int side:{-1,1}){
            const V3 foot=L(130.+side*43.,-39.,-14.);
            V3 a=sump+X*side*14.;
            hull(Primer,foot,a,Y,18.,12.,13.,7.7,.26);
            for(int k:{-1,1}){
                carrier(foot+Y*9.*k,a+Y*6.*k,.884,4);
            }
        }
        spun(HardSteel,sump-X*22.,sump+X*22.,11.,11.,24);
        for(int i=-2;i<=2;i++){
            V3 a=sump+X*i*8.4;
            spun(i==0?Mark:Primer,a-X*4.,a+X*4.,11.53,11.53,24);
            spun(Edge,a-X*3.9,a-X*3.44,11.85,11.85,24);
        }
        for(int side:{-1,1}){
            V3 a=sump+X*side*22.;
            spun(Edge,a,a+X*side*4.,10.9,8.6,24,HardSteel);
            spun(Seal,a+X*side*3.95,a+X*side*5.21,6.84,6.54,24,Edge);
        }
        // End-on a deep return, fast subframes and two access lights.
        for(int i=0;i<3;i++){
            double size=17.-2.26*i;
            panelX(i%2?Edge:Seal,253.+i*.51,-25.,-5.,size+3.46,size,1.12,3.54);
        }
        for(int side:{-1,1}){
            panelX(Primer,254.42,-25.+side*4.82,-5.,6.67,11.81,.82,.86);
            panelX(Lamp,254.65,-25.+side*4.82,-6.61,2.,.41,.52,.12);
        }
    }
    // Pair of distinct transfer landings. Beside the carriage on the far end
    // is a watch floor cantilevered over the ram cases and the operators' stair.
    void bayhead(double x,int side){
        const double e=x+14.*side,inner=x-14.*side;
        V3 a=L(x,-9.6,-7.2);
        hull(HardSteel,a-Y*18.,a+Y*17.,X,46.,14.,34.,8.8,.18);
        runner(Primer,x-20.4,x+20.4,.0,-2.72,22.7,5.67,.24);
        runner(HardSteel,x-20.64,x+20.64,.0,.24,21.57,.57);
        for(int sign:{-1,1}){
            double y=6.51*sign;
            runner(Edge,x-19.2,x+19.2,y,.523,2.66,.173);
            for(int k=0;k<4;k++)
                runner(k%3?Seal:Mark,x-17.+8.8*k,x-8.5+8.8*k,y, .619,.22,.034);
        }
        // Five spring supports, a recessed service gallery at the back.
        panelY(Primer,x,-11.,8.,39.52,19.75,15.1,3.14,.21);
        panelY(Seal,x,-10.381,7.3,37.14,13.5,1.26,1.43);
        for(int j=-2;j<=2;++j){
            const double u=x+7.15*j;
            panelY(HardSteel,u,-9.75,7.6,6.78,13.47,1.31,.97);
            panelY(Edge,u,-9.16,9.18,6.51,9.45,1.2,.72);
            panelY(Seal,u,-8.91,8.81,3.72,6.22,.53,.44);
            for(int i=0;i<5;i++)panelY(i==4?Mark:Primer,u,-8.75,6.72+i,3.52,.74,.33,.15);
            panelY(Lamp,u,-8.79,2.97,3.21,.41,.99);
            hull(HardSteel,L(u,-10.,10.41),L(u,-19.,20.),X,4.3,3.6,5.9,6.3);
        }
        archAt(inner,2.6,10.76,2.5,Primer);
        archAt(e,3.6,10.76,2.5,Edge);
        // Three-seat observation room in a folded frame. Glazing is set behind
        // brows. A gap under the side balcony lets us see the lifting shoes.
        double top=side>0?38.3:32.2;
        double mid=(top+16.)*.5;
        runner(Primer,x-20.1,x+20.1,-.92,mid,29.3,top-16.,.24);
        for(int k=-1;k<=1;k++)runner(k>0?Edge:HardSteel,x-20.33,x+20.33,-1.,top+k*.69,20.1,.79);
        runner(HardSteel,x-19.25,x+19.25,12.17,mid,7.1,top-20.,.26);
        for(int j:{-1,1})galleryLight(x+j*8.46,15.94,mid-.09,15.81,7,j+side+6);
        for(int hand:{-1,1}){
            double u=x+18.65*hand;
            V3 knee=L(u,10.,15.43);
            hull(HardSteel,knee,knee+Y*5.71+Z*6.76,X,1.74,2.38,1.76,2.32);
            hull(side==1?Mark:Porcelain,knee+Y*1.66+Z*1.17,knee+Y*6.93+Z*7.31,X,1.19,1.1,1.97,1.12);
            panelY(Primer,u,16.287,mid,1.81,8.6,3.45,.36);
            panelY(Seal,u,16.527,mid,1.25,6.73,.524,.24);
            for(int j=0;j<3;j++)
                panelY(j==0?Lamp:j==2?Edge:Mark,u,16.69,mid+1.71*j-1.84,.46,1.47,.45,.13);
        }
        for(int sideZ:{-1,1}){
            const double z=mid+sideZ*2.37;
            runner(Porcelain,x-17.97,x+17.97,16.26,z,2.28,1.21,.26);
            for(int k=0;k<5;k++){
                const double q=x-14.+k*7.;
                panelY(Primer,q,16.85,z+sideZ*1.17,6.82,1.59,1.68,.29);
                panelY(Seal,q,16.939,z+sideZ*1.17,4.56,.24,.23,.085);
            }
        }
        runner(HardSteel,x-18.,x+18.,11.,16.,5.4,1.18);
        for(int j:{-1,1}){
            double u=x+7.6*j;
            panelY(Edge,u,12.92,15.15,12.8,1.121,3.9,.18);
            panelY(Frost,u,13.18,15.22,8.72,.22,.55,.07);
        }
        // Face numbers are physical inlaid glass enamel on the outer end cap,
        // sized to dwarf the personnel door directly beside them.
        if(side>0){
            panelX(HardSteel,x+20.7,-.72,mid,20.83,15.57,1.79,2.1);
            panelX(Primer,x+21.15,-.72,mid,19.83,13.67,.827,1.71);
            panelX(Seal,x+21.42,-.72,mid,16.23,10.26,.79,1.22);
            int marks[2]={0x77,0x6b}; // 0, 2
            for(int d=0;d<2;d++)for(int s=0;s<7;s++){
                if(!(marks[d]&(1<<s)))continue;
                const int sideY[7]={0,1,-1,0,1,-1,0};
                const int layer[7]={2,1,1,0,-1,-1,-2};
                double u=-.82+(d?3.4:-3.4)+sideY[s]*2.21;
                bool bar=sideY[s]==0;
                panelX(Porcelain,x+21.475,u,mid+layer[s]*1.83,bar?4.01:.72,bar?.72:2.92,.17,.28,.014);
            }
            panelX(Lamp,x+21.49,-.72,mid+5.52,11.39,.326,.51,.09);
        }
        for(int i=0;i<4;i++){
            const double u=x-12.33+i*8.1;
            runner(Edge,u-3.87,u+3.87,-1.,top+.66,17.74,1.61,.25);
            for(int k=0;k<6;k++)runner(Primer,u-2.21+k*.71,u-1.91+k*.71,-1.,top+1.62,11.74,.47);
        }
    }
    void apron(){
        // Cantilever from the active end to a service berth below the rail.
        // The ship's nominal centreline and both approach crowns stay unobstructed.
        V3 axis=L(219.,11.,-6.41),knee=L(235.,27.,-5.5),tip=L(249.,49.,-3.92);
        hull(Primer,axis,knee,Z,14.,24.,13.2,24.6,.25);
        hull(Primer,knee,tip,Z,13.21,24.81,9.2,15.34,.22);
        // Upper paired folded conduits turn with the pressure box.
        for(double y:{-7.2,-5.8,4.31}){
            const V3 start=L(218.+y,9.,-.31);
            V3 p=L(234.+y,28.,1.),q=L(247.+y*.53,49.,1.24);
            spun(Edge,start,p,1.,1.,10);
            spun(Edge,p,q,1.,.61,10);
            spun(Seal,p+(start-p)*.052,p+(q-p)*.069,1.42,1.36,10,Mark);
        }
        // Starboard lamp tower and service collar.
        hull(HardSteel,tip-Z*8.1,tip+Z*11.7,X,14.,12.,11.4,11.72);
        hull(Edge,tip+Z*11.61,tip+Z*15.,X,11.4,11.72,9.1,9.22);
        hull(Primer,tip+Z*14.72,tip+Z*32.,X,8.9,9.,5.6,5.4);
        for(int i=0;i<3;i++){
            V3 p=tip+Z*(14.+5.46*i);
            hull(i?HardSteel:Mark,p,p+Z*1.5,X,11.3-1.2*i,11.3-1.2*i,11.3-1.2*i,11.3-1.2*i,.211);
        }
        panelX(Seal,256.11,49.,-3.,7.64,14.,.99,.83);
        for(int k=0;k<6;k++)panelX(k==0?Mark:Edge,256.38,49.,-8.+2.04*k,6.7,1.63,.61,.21);
        for(int hand:{-1,1}){
            V3 q=tip+Z*19.09+X*hand*4.31;
            panel(HardSteel,q,Y,Z,X*hand,4.31,7.22,1.89,.68);
            panel(Frost,q+X*.16*hand,Y,Z,X*hand,1.81,4.11,.37,.625);
            for(int j=0;j<5;j++)panel(Edge,q+X*.29*hand+Z*(j-2)*.94,Y,Z,X*hand,3.31,.18,.47,.055);
        }
        double z=tip.Z+32.;
        V3 cap=V3(tip.X,tip.Y,z);
        spun(Edge,cap-Z*5.,cap+Z*9.,1.38,.71,16);
        spun(HardSteel,cap+Z*7.95,cap+Z*9.95,2.61,2.61,16);
        spun(Lamp,cap+Z*9.93,cap+Z*11.61,1.56,1.55,16,Frost);
        // The small inner counterweight anchors the extension to the lower head.
        hull(HardSteel,tip-Z*7.22,L(220.,-7.,-18.),Z,5.2,6.,9.2,11.42);
        hull(Edge,L(220.,-7.,-20.),L(220.,-7.,-.21),X,12.,11.,21.,13.);
    }
    void build(){
        keel();carryingWay();bayhead(stopA,-1);bayhead(stopB,1);apron();
    }
};
