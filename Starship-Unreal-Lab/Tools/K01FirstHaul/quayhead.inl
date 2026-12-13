// The two terminals share a service caisson. A cargo shunt and the crews'
    // return passage go round the same shell as the pressure vessel. In plan
    // each of the eleven arches curves away from the lock as it takes the side
    // loads into the other quays. Face distances are from the actual dock datum.
    void caissonFrame(double web,double depth,double r0,double r1,int coat){
        auto section=[&](double x,double h){
            Loop v;
            // Four tangent runs and two kinks on each shoulder. The inner
            // edge picks up the return at the ends of the jacket's collars.
            auto add=[&](double y,double z,double dy,double dz){
                v.Add(100.*V3(x,y+h*dy,z+h*dz));
            };
            for(double f:{1.,-1.}){
                auto put=[&](double y,double z,double dy,double dz){add(y*f,7.9+z*f,dy*f,dz*f);};
                put(-20.,19.45,-.22,1.);
                put(20.,19.45,.22,1.);
                put(23.,18.26,.51,.9);
                put(26.8,13.72,.86,.58);
                put(28.,9.25,1.,.24);
                put(28.,-9.25,1.,-.24);
                put(26.8,-13.72,.86,-.58);
                put(23.,-18.26,.51,-.9);
            }
            return v;
        };
        V3 c(web,0.,7.9);
        auto a=section(web,r0),b=section(web-depth,r0);
        auto d=section(web,r1-.41),e=section(web-depth,r1),g=section(web-.5,r1);
        join(HardSteel,a,b,c,true);band(coat,a,d,X);band(HardSteel,b,e,-X);
        join(Edge,e,g,c);join(coat,g,d,c);
    }
    // Two occupied levels in the bow. An actual floor behind the glazing,
    // 1.65 m daylight openings, shared stanchions, a roof and a storm visor.
    void controlRun(V3 from,V3 to,int count,int seed,bool upper){
        V3 u=(to-from).GetSafeNormal(),v=Z,n=u^Z;
        const double len=V3::Distance(from,to),pitch=len/count;
        const V3 mid=(from+to)*.5;
        panel(Seal,mid-n*.14,u,v,n,len+1.48,6.84,7.1,.74,.11);
        for(int level=0;level<2;level++){
            V3 c=mid+Z*(-1.64+3.25*level)+n*(level?.19:0.);
            panel(HardSteel,c,u,v,n,len+.47,2.98,1.11,.31,.08);
            for(int j=0;j<count;j++){
                V3 p=c+u*((j+.5)*pitch-.5*len)+n*.08;
                int room=(j*3+level*31+seed+j/5*5)%29;
                panel(Glass,p,u,v,n,pitch*.86,1.79,.37,.153,0.);
                if((room<12||room>25)&&j%7!=0){
                    // The spill from a ceiling fitting, not a whole luminous room.
                    double stripe=room<4?.51:.23;
                    panel(room<5?Lamp:Frost,p+n*.051+Z*(.79-.5*stripe),u,v,n,pitch*.76,stripe,.17,.051,0.);
                    if(room<7)panel(Edge,p+n*.06-Z*.46,u,v,n,pitch*.81,.41,.16,.04,0.);
                }
            }
        }
        for(int k:{-1,0,1}){
            V3 row=mid+v*(3.17*k)+n*(k>0?.72:.39);
            panel(k==1&&upper?Porcelain:Edge,row,u,v,n,len+1.39,k?.96:.51,4.2,.19,.07);
            if(k==1||(upper&&k==-1))panel(Primer,row+n*.123,u,v,n,len+.88,.36,.36,.115,.054);
        }
        for(int j=0;j<=count;j+=4){
            V3 p=from+u*(j*pitch);
            hull(Primer,p-Z*3.64+n*.11,p+Z*3.55+n*.46,u,.46,1.14,.64,1.84);
        }
    }
    // External service spine: two lines inside a web, with removable shields
    // bridging the nodes of a continuous box truss. Ends terminate in a saddle.
    void towWay(V3 beg,V3 fin,double deep,double high,int bays,int scheme){
        const V3 u=(fin-beg).GetSafeNormal(),n=perp(u,X),v=(n^u).GetSafeNormal();
        const double len=V3::Distance(beg,fin),inc=len/bays;
        auto at=[&](double t,double z,double d){return beg+u*(t*inc)+v*z*high+n*d*deep;};
        hull(HardSteel,at(-.16,0.,-.21),at(bays+.16,0.,-.21),n,.68*deep,high*.95,.68*deep,high*.95,.108);
        for(double row:{-1.,1.}){
            V3 p0=at(-.09,.43*row,.23),p1=at(bays+.09,.43*row,.23);
            hull(Edge,p0,p1,n,deep*.54,high*.18,deep*.54,high*.18);
            hull(Primer,at(-.08,.44*row,.495),at(bays+.08,.44*row,.495),n,.37,.67,.37,.67);
            spun(row==1.?Edge:scheme==0?Mark:Primer,at(-.08,.164*row,.21),
                at(bays+.08,.164*row,.21),.50,.50,8);
        }
        for(int j=0;j<bays;j++){
            V3 start=at(j,0.,.319);
            hull(Edge,start-v*(.43*high),start+v*(.43*high),n,deep*.344,1.14,deep*.344,1.14);
            if((j+scheme)%4<2){
                V3 cover=at(j+.5,0.,.505);
                panel((j+scheme)%4?Primer:Edge,cover,u,v,n,inc-.39,.702*high,.26*deep,.871,.09);
                panel(HardSteel,cover+n*.064-v*(.155*high),u,v,n,inc*.72,.15*high,.37,.3,.06);
                if((scheme+j)%8==0)panel(Lamp,cover+n*.115-v*(.14*high),u,v,n,inc*.54,.21,.19,.06,0.);
            }else{
                double side=j%2?1.:-1.;
                hull(Primer,at(j,.36*side,.43),at(j+1,-.36*side,.43),n,1.45,1.12,1.45,1.12);
            }
        }
    }


    // Flanks of the relay: the optical mast lands on the lift bed. The lower
    // section is open, so the return track can be seen through the legs. The
    // port is a high-bay freight terminal; starboard is a service outpost.
    void abutments(double side){
        const bool freight=side<0.;
        auto c=[&](double x,double y,double z){return V3(x,side*y,z);};
        double front=freight?12.:9.;
        // Two piers, not a single solid between the adjacent hangars.
        for(int j=0;j<2;j++){
            const double y=j?104.:56.;
            const V3 low=c(15.-j*14.,y,-31.-j*6.);
            const V3 peak=c(12.-j*20.,y,40.+j*6.);
            auto axis=(peak-low).GetSafeNormal(),to=perp(axis,X);
            hull(HardSteel,low,peak,Y,16.,21.,16.,33.,.21);
            for(double rail:{-1.,1.}){
                const V3 bracket=Y*rail*6.51;
                hull(Edge,low+bracket+X*7.,peak+bracket+X*7.,Y,2.61,14.,2.64,22.);
                hull(Primer,low+bracket+X*14.,peak+bracket+X*18.,Y,1.31,1.41,1.31,1.56);
            }
            for(int k=0;k<10;k++){
                double fraction=(k+.48)/10.;
                V3 deck=low+(peak-low)*fraction+to*(10.91+6.*fraction);
                panel(Edge,deck,Y,axis,to,10.81,6.21,2.91,.72,.1);
                panel(HardSteel,deck+to*.113,Y,axis,to,8.93,4.88,.53,.61,.13);
                for(int w=-2;w<3;w++){
                    V3 l=deck+to*.291+Y*(w*1.65);
                    panel(k%5==0?Mark:Primer,l,Y,axis,to,1.53,4.02,.49,.27,.029);
                }
                panel(k%4==0?Lamp:Glass,deck+to*.416+axis*1.47,Y,axis,to,7.92,.29,.41,.14,.03);
            }
        }
        // Anticipate the glazed gallery's entire thickness at its termination.
        auto link=[&](double h,int pattern){
            V3 p=c(front+2.,59.,h),q=c(front+2.,101.,h);
            controlRun(side<0?q:p,side<0?p:q,24,pattern,false);
            hull(HardSteel,c(-97.,79.,h),c(front-5.,79.,h),Y,38.,8.,46.,7.7);
        };
        if(freight){
            for(int j=0;j<3;j++)link(20.+j*7.26,j*4);
            // Swept yoke on both sides of the captive arm. The actual nose
            // of the carrier is located at (14,-122,2); leave the rail open.
            auto core=c(14.,122.,2.);
            loft(Y,Z,{{core-X*102.,54.,51.,HardSteel},{core-X*42.,43.,46.,Primer},
                        {core-X*3.4,42.,35.,HardSteel},{core+X*4.,41.,32.,Edge}});
            for(double h:{-1.,1.}){
                towWay(c(-36.,145.,2.+h*22.),c(12.,122.,2.+h*17.),13.,8.,6,1);
                hull(HardSteel,core+Z*16.*h-X*35.,core+Z*16.*h+X*5.,Z,8.,42.,6.,38.);
                for(int i=-2;i<=2;i++){
                    V3 mount=core+X*5.6+Z*17.*h+Y*7.*i;
                    panel(i?Primer:Mark,mount,Y,Z,X,6.76,3.9,4.,.7,.1);
                    panel(HardSteel,mount+X*.23,Y,Z,X,5.918,1.24,.63,.26);
                }
            }
            // Open belt line and horizontally stacked freight racks.
            for(int i=0;i<3;i++){
                V3 q=c(front,80.,-11.9+10.1*i);
                hull(Edge,q-X*11.-Y*21.-Z*4.5,q-X*11.+Y*21.-Z*4.5,X,33.,1.6,33.,1.6);
                panel(Seal,q-X*19.,Y,Z,X,42.,10.2,34.,.07,0.);
                for(int k=0;k<6;k++){
                    V3 u=q+Y*(6.6*k-16.5);
                    hull(Primer,u-Y*3.19-Z*4.6,u-Y*3.19+Z*5.,Y,.58,4.44,.58,4.44,.14);
                    int kind=(i*7+k*3)%11;
                    if(kind==1||kind==7)continue;
                    V3 box=u+X*(.29*kind-1.11);
                    panel(kind<3?Mark:kind<7?Primer:Edge,box,Y,Z,X,5.71,7.19,19.,.31,.08);
                    for(double d:{-1.,1.}){
                        auto door=box+Y*d*1.36+X*.07;
                        panel(HardSteel,door,Y,Z,X,2.56,6.43,.72,.25);
                        panel(Edge,door+X*.17,Y,Z,X,2.26,6.05,.56,.22);
                        hull(Primer,door+X*.29+Z*3.,door+X*.29-Z*3.,X,.34,.14,.34,.14);
                    }
                }
            }
            towWay(c(4.,55.,-21.),c(6.,108.,-26.),15.,10.,6,2);
        }else{
            // Starboard launches have their own open throat. Carry the
            // personnel decks above it and install the winches below it.
            link(32.,4);link(39.26,9);
            towWay(c(9.,55.,-17.),c(0.,106.,-23.),11.,11.,6,1);
            towWay(c(-14.,55.,-26.),c(-18.,111.,-33.),15.,13.,7,0);
        }
        hull(HardSteel,c(-74.,79.,43.),c(front-5.,79.,42.5),Y,58.,9.,46.,7.2);
        for(int j=0;j<6;j++){
            auto p=c(front-9.-j*14.,80.,46.);
            hull(Edge,p-Z*3.,p+Z*1.,X,14.,54.,13.,48.,.09,j%4==0?Edge:Primer);
        }
        for(double x:{-10.,-43.}){
            towWay(c(x,39.,35.),c(x-19.,103.,44.),14.,14.,7,1);
            towWay(c(x,41.,-18.),c(x-17.,105.,-37.),16.,15.,7,3);
        }
        towWay(c(-39.,103.,44.),c(-94.,166.,16.),22.,14.,8,1);
        towWay(c(-35.,103.,-36.),c(-118.,168.,-22.),18.,16.,10,2);
        // Pair of radiused access ramps where the front trusses meet each pier.
        for(double h:{-1.,1.}){
            auto foot=c(27.,105.,-34.);
            V3 top=c(10.,103.,51.);
            auto p=c(4.,111.,-34.)+Z*h*3.;
            hull(Primer,foot+Z*h*3.,p,Y,12.,3.7,13.,4.2);
            hull(Edge,p,p+Z*13.-X*13.,Y,14.,8.,14.,6.);
            hull(HardSteel,top+Z*h*3.,top+Z*h*3.-X*31.,Y,12.,3.7,18.,4.2);
        }
    }

    void headstock(bool relay){
        // Quarter kilometre of structure either side is taken through the
        // dock by two pressure drums, leaving the jacket's radial keys visible.
        caissonFrame(35.,68.,.61,9.,HardSteel);
        caissonFrame(-32.6,4.1,.09,12.15,Primer);
        for(int i=0;i<6;i++){
            double x=29.-11.59*i;
            caissonFrame(x,3.45,8.3,12.61,i%3==0?Primer:Edge);
            caissonFrame(x-6.7,.88,8.,10.25,HardSteel);
        }
        caissonFrame(41.9,9.,.06,11.14,HardSteel);
        caissonFrame(43.12,1.86,6.89,11.82,Edge);
        caissonFrame(44.99,2.12,1.62,7.7,Primer);
        caissonFrame(45.39,.98,.12,1.85,Edge);
        caissonFrame(45.48,.88,6.86,7.7,relay?Mark:Porcelain);
        // The overhanging bridge is narrow in section. Only the glass and
        // split visor project beyond x=48. Lower deck is cut back for backing.
        for(double side:{-1.,1.}){
            auto p=[&](double x,double y,double z){return V3(x,y*side,z);};
            auto ledge=[&](V3 a,V3 b,int num,int seed,bool high){
                controlRun(side>0?a:b,side>0?b:a,num,seed,high);
            };
            ledge(p(52.,20.,36.),p(42.5,39.,36.),12,14,true);
            ledge(p(46.,22.,-15.2),p(36.,39.,-15.2),12,0,false);
            // Cheek spines with doors on the machine side, visible shaft,
            // four stops and a continuous hand-over into the overhead ring.
            loft(X,Y,{{p(-1.,39.,-20.),59.,11.,HardSteel},
                      {p(4.,39.,-9.),75.,9.,Edge},{p(3.,39.,24.),74.,9.,HardSteel},
                      {p(-1.,39.,36.),69.,10.,Primer}});
            const double offset=side>0.?3.5:-2.5;
            for(double t:{-1.,1.}){
                auto bearing=p(44.,40.5+3.8*t,7.);
                hull(Edge,bearing-Z*22.,bearing+Z*21.,Y,1.91,7.,1.91,7.);
                hull(Primer,bearing-Z*21.+X*3.58,bearing+Z*20.+X*3.58,Y,.87,1.2,.87,1.2);
                spun(HardSteel,p(44.,40.5+2.58*t,-14.),p(44.,40.5+2.58*t,31.),.55,.55,10);
            }
            for(int j=0;j<6;j++){
                auto a=p(43.76,40.5,-10.+j*7.);
                panel(Seal,a,Y,Z,X,6.97,7.06,4.1,.42);
                panel(j==5?Mark:Edge,a+X*.31,Y,Z,X,4.58,1.08,.74,.16);
                hull(Primer,a+Y*3.75-Z*3.56+X*2.41,a-Y*3.75-Z*3.56+X*2.41,Z,.66,3.84,.66,3.84);
                if(j<4)panel(Frost,a+X*.407,Y,Z,X,3.25,.23,.42,.07,0.);
            }
            const V3 car=p(49.,40.5,6.+offset);
            panel(HardSteel,car,Y,Z,X,7.12,13.79,4.7,1.16,.26);
            for(int k=0;k<3;k++){
                V3 q=car+Z*(4.22*k-4.22)+X*.33;
                panel(k==1?Edge:Primer,q,Y,Z,X,6.88,4.11,.96,.56,.12);
                panel(Seal,q+X*.074,Y,Z,X,5.4,2.38,.32,.35);
                for(double t:{-1.,1.}){
                    V3 win=q+X*.19+Y*t*1.24;
                    panel(Glass,win,Y,Z,X,2.16,1.94,.42,.23,.054);
                    if(k)panel(k==1?Lamp:Frost,win+Z*.64+X*.05,Y,Z,X,2.01,.36,.24,.06,0.);
                }
            }
            // The over-door destination is the only continuously lit elevation.
            // Strips are on the approach lamps' iron web, never on the glass.
            const V3 middle=p(46.51,29.71,8.35);
            panel(HardSteel,middle,Y,Z,X,4.94,20.17,3.15,.88,.18);
            for(int j=0;j<4;j++){
                V3 mount=middle+X*.44+Z*(j*4.7-7.05);
                panel(Edge,mount,Y,Z,X,4.76,4.41,1.2,.46,.07);
                panel(Seal,mount+X*.22,Y,Z,X,2.63,3.67,.95,.49);
                for(double h:{-1.,1.})panel(j||h>0?Frost:Lamp,mount+X*.32+Y*(.551*h),Y,Z,X,.72,3.08,.66,.14,.04);
            }
            // Braced walkways transfer into the radial ribs rather than
            // disappearing under the pressure jacket.
            for(int j=0;j<6;j++){
                V3 root=p(24.-11.59*j,34.,-16.3);
                hull(Edge,root,root+Z*42.,X,4.11,14.,4.11,13.);
                hull(HardSteel,root+Z*39.,root+Z*49.3-Y*12.*side,X,4.21,7.,5.84,9.);
                hull(Edge,root+Z*2.,root-Z*7.1-Y*11.*side,X,4.21,7.,5.14,9.);
            }
            if(relay){
                towWay(p(35.,36.,-18.),p(27.,105.,-34.),16.,13.,7,0);
                towWay(p(29.,35.,38.),p(10.,103.,51.),11.,10.,7,2);
            }else{
                towWay(p(35.,35.,-18.),p(25.,90.,side>0?-5.:-36.),15.,12.,7,2);
                towWay(p(32.,34.,33.),p(12.,88.,side>0?47.:19.),13.,10.,6,1);
            }
        }
        controlRun(V3(52.,-20.,36.),V3(52.,20.,36.),24,0,true);
        controlRun(V3(46.,-22.,-15.2),V3(46.,22.,-15.2),24,7,false);
        // A pleated top plate, leaving a genuine shadow over the control deck.
        for(double side:{-1.,1.}){
            for(int j=0;j<5;j++){
                double y=(j+.5)*6.54*side;
                auto p=[&](double x,double z){return V3(x,y,z);};
                loft(Y,Z,{{p(-23.,34.5),6.29,8.,HardSteel},{p(19.,39.),6.45,6.5,Edge},
                            {p(41.,40.1),6.42,4.75,Primer},{p(54.78-FMath::Max(0.,FMath::Abs(y)-19.)*.51,40.1),6.34,1.13,Edge}});
                auto abutment=p(46.3,-20.18);
                hull(j==0||j==4?Mark:Edge,abutment-X*48.,abutment,Y,6.48,6.82,6.39,2.4);
                panel(HardSteel,abutment+X*.29,Y,Z,X,5.77,1.51,.66,.37);
            }
        }
        for(double sign:{-1.,1.}){
            double h=sign>0?29.7:-12.69;
            V3 jamb(47.33,0.,h);
            panel(Seal,jamb,Y,Z,X,40.8,3.76,7.,.89);
            for(int j=-5;j<=5;j++){
                auto q=jamb+Y*j*3.57+X*.21;
                panel(Edge,q,Y,Z,X,3.48,3.11,.74,.48);
                panel(Primer,q+X*.19-Z*sign*.76,Y,Z,X,3.03,1.08,.78,.2);
                panel(sign>0?Frost:Lamp,q+X*.26+Z*sign*.54,Y,Z,X,2.71,sign>0?.67:.27,.56,.114,.02);
            }
        }
    }
