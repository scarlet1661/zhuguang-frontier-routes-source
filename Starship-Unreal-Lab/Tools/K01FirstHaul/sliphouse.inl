// The lock, the customs gallery, the store door and the two heavy crane rails
// share one section. Metres. u runs forward. v is setback TOWARDS the hull
// centre, measured from the original pressure wall at +24 / -24 m, not from
// a decoration. h is height over the machined floor (-163.5 cm room-local).
struct SlipHouse:OrbitPier{
    V3 A; // inward normal
    double Hand;
    int Route;
    explicit SlipHouse(Metal& m,double side,int identity)
        :OrbitPier(m),A(Y*(-side)),Hand(side),Route(identity){}
    V3 p(double u,double v,double h)const{return V3(u,(24.-v)*Hand,h-1.635);}
    void front(double distance=0.){W.place(p(0.,distance,0.)*100.,X,Z,A);}
    void skin(int mat,double x,double h,double span,double height,double rear,double face,
              double cut=0.,double lip=0.,int ret=-1,double a=0.){
        W.pad(mat,x*100.,h*100.,span*100.,height*100.,rear*100.,face*100.,cut*100.,lip*100.,a,ret);
    }
    // A press-braked profile, cut to length. Each facet has the same tangents
    // throughout a run. Tops and undersides must be present, even well above
    // the pilot. Single-sided boxes over the flying lane are forbidden.
    struct Form{double v,h;int mat;};
    void fold(double u0,double u1,std::initializer_list<Form> list,int trim=-1){
        const Form* at=list.begin();
        const int n=int(list.size());
        double signedArea=0.;
        for(int i=0;i<n;i++){
            const auto& a=at[i];const auto& b=at[(i+1)%n];
            signedArea+=a.v*b.h-a.h*b.v;
        }
        Loop low,high;
        for(int i=0;i<n;i++){
            const auto& a=at[i];const auto& b=at[(i+1)%n];
            const V3 la=p(u0,a.v,a.h)*100.,lb=p(u0,b.v,b.h)*100.;
            const V3 ha=la+X*(100.*(u1-u0)),hb=lb+X*(100.*(u1-u0));
            V3 out=(A*(b.h-a.h)-Z*(b.v-a.v))*(signedArea>0.?1.:-1.);
            W.Sections[a.mat].quad(la,lb,hb,ha,out);
            low.Add(la);high.Add(ha);
        }
        if(trim>=0){
            W.Sections[trim].cap(low,-X,A);
            W.Sections[trim].cap(high,X,A);
        }
    }
    void shaft(int mat,V3 a,V3 b,double radius,int seg=9){spun(mat,a,b,radius,radius,seg);}
    void tube(int mat,double l,double r,double v,double h,double radius,int detail){
        shaft(mat,p(l,v,h),p(r,v,h),radius,detail);
    }
    void roof(double x,double r){
        // Rolled haunch over the gallery leads up to a pressure ceiling.
        // No false overhead in the clear central 28 m of the lock.
        fold(x,r,{{-.02,14.92,HardSteel},{.43,14.92,Edge},{.64,15.16,Primer},
                   {.64,16.06,Primer},{1.72,18.32,Primer},{3.99,20.33,Primer},
                   {6.37,21.61,HardSteel},{7.41,21.75,Seal},{7.41,23.6,Seal},
                   {-.02,23.6,Seal}});
        double s=r-x,t=.5*(r+x);
        for(int j=0;j<3;j++){
            const double a=t+(j-1)*s/3.;
            const V3 from=p(a,1.72,18.32),to=p(a,3.99,20.33);
            const V3 E=(to-from).GetSafeNormal();
            const V3 up=A*E.Z-Z*(E|A);
            panel(Edge,(from+to)*.5+up*.052,X,E,up,s/3.-.018,2.86,.064,.10,.021);
            panel(HardSteel,(from+to)*.5+up*.115,X,E,up,s/3.-.31,2.48,.085,.10,.054);
        }
        // A service duct, its closures and the baffle retaining the lamps.
        tube(Seal,x,r,6.22,21.14,.37,12);
        tube(Edge,x,r,6.34,21.075,.31,12);
        tube(Primer,x,r,5.59,20.72,.212,10);
        for(int k=0;k<4;k++){
            double u=x+(k+.5)*s/4.;
            tube(HardSteel,u-.058,u+.058,6.29,21.1,.414,12);
            tube(Edge,u-.06,u+.06,5.59,20.72,.255,10);
            hull(HardSteel,p(u,5.4,21.5),p(u,6.56,20.84),X,.155,.22,.155,.14);
        }
        fold(x,r,{{.81,15.62,HardSteel},{1.23,15.62,Edge},{1.46,15.85,HardSteel},
                  {1.46,16.12,Seal},{1.02,16.32,Primer},{.58,16.22,HardSteel}});
    }
    void bow(double u,bool bridge){
        // Each foot broadens towards the deck. The central one bears on
        // the beam over the door/sign. Two flanges follow the same bending
        // line from the plinth into the header. Room wall behind is uncut.
        const double start=bridge?11.11:0.;
        const double maxV=bridge?2.18:3.16;
        const Form wall[]={{0.,start,0},{maxV,start,0},{maxV,bridge?11.69:1.31,0},
                  {2.13,bridge?12.18:2.69,0},{2.13,13.06,0},{2.26,14.57,0},
                  {3.62,17.49,0},{5.98,19.53,0},{8.66,20.61,0},
                  {10.24,20.78,0},{10.24,23.29,0}};
        const double flange=bridge?.429:.58;
        auto edge=[&](int m,double lo,double hi,double gain){
            for(int i=1;i<10;i++){
                const auto& a=wall[i];const auto& b=wall[i+1];
                auto f=[&](double x,const Form& v){return p(x,v.v+gain,v.h)*100.;};
                V3 dir=A*(b.h-a.h)-Z*(b.v-a.v);
                W.Sections[m].quad(f(lo,a),f(lo,b),f(hi,b),f(hi,a),dir);
                if(i==9)continue;
                double lv=i>5?.5:0.;
                for(double lane:{lo,hi}){
                    V3 side=X*(lane==hi?1.:-1.);
                    auto back=[&](const Form& k){
                        if(m==Edge)return p(lane,k.v-.20,k.h)*100.;
                        if(m==Primer)return p(lane,k.v+.03,k.h)*100.;
                        return p(lane,k.v*.455,k.h+(k.h>14.?lv:0.))*100.;
                    };
                    W.Sections[m].quad(back(a),back(b),f(lane,b),f(lane,a),side);
                }
            }
        };
        edge(HardSteel,u-flange*.62,u+flange*.62,0.);
        edge(Edge,u-flange,u+flange,.054);
        edge(Primer,u-flange+.078,u+flange-.078,.113);
        front();
        if(!bridge){
            // Continuous foot dropped over the two gallery service lines.
            fold(u-.851,u+.851,{{.11,.003,Seal},{3.343,.003,Edge},{3.343,.211,Edge},
                 {3.248,.338,Primer},{3.104,1.472,Primer},{2.577,1.957,Primer},
                 {1.642,2.092,HardSteel},{.114,2.092,Seal}},Edge);
            for(double s:{-.61,.61}){
                shaft(HardSteel,p(u+s,2.971,1.291),p(u+s,3.163,1.291),.047,14);
                shaft(Edge,p(u+s,3.139,1.291),p(u+s,3.176,1.291),.03,6);
            }
            for(double t:{-1.,1.}){
                auto a=u+t*.705;
                shaft(Seal,p(a,1.783,1.946),p(a,1.783,13.21),.143,8);
                for(double z:{3.49,5.68,8.40,11.02,12.94}){
                    shaft(Edge,p(a,1.783,z-.077),p(a,1.783,z+.077),.172,9);
                    hull(Edge,p(a,1.785,z),p(u,1.773,z),Z,.142,.21,.142,.31);
                }
            }
            // Duty light under the inboard edge of the maintenance traverse.
            skin(HardSteel,u,4.869,.169,1.16,2.175,2.298,.037,.011);
            skin(Frost,u,4.882,.049,1.018,2.288,2.305,.016,.008);
        }
        // Each hoist rail is picked up from beside the web on a tapered knee.
        hull(Edge,p(u,1.35,14.111),p(u,5.21,11.979),X,2.*flange,.98,1.18,.391);
        hull(Primer,p(u,1.9,14.006),p(u,5.27,12.176),X,1.61*flange,.47,.938,.341);
        skin(HardSteel,u,11.91,1.25,.476,.18,5.604,.074,.045);
    }

// Gallery wall. Angled clerestory below the rail. The membrane and
    // sill meet the same posts, which carry the walk and its toe guard.
    void bridge(double lo,double hi,bool dispatch,int code){
        double span=hi-lo,u=(lo+hi)*.5;
        fold(lo,hi,{{.015,3.64,HardSteel},{1.07,3.64,HardSteel},{2.263,4.106,Primer},
                    {2.458,4.40,Primer},{2.458,5.16,HardSteel},{2.04,5.21,Seal},{.014,5.61,Seal}},HardSteel);
        fold(lo,hi,{{.016,6.973,HardSteel},{3.10,6.97,Edge},{3.23,7.093,Edge},
                    {3.23,7.54,Primer},{2.836,7.886,Primer},{.016,8.156,HardSteel}},HardSteel);
        fold(lo,hi,{{1.93,5.098,Glass},{2.203,5.09,Glass},{2.801,7.082,HardSteel},
                 {2.610,7.08,Seal}},HardSteel);
        front();
        skin(Edge,u,4.386,span,.183,2.36,2.49);
        skin(HardSteel,u,4.695,span-.05,.128,2.455,2.503);
        skin(Mark,u,4.728,span-.06,.062,2.472,2.525);
        skin(Primer,u,7.451,span-.088,.583,3.12,3.283,.066,.048);
        const V3 along=(A*.30+Z).GetSafeNormal(),out=(A-Z*.30).GetSafeNormal();
        const int count=FMath::Max(1,int(span/2.47+.5));
        const double pitch=span/count;
        for(int j=0;j<count;++j){
            double x=lo+(j+.5)*pitch;
            int cut=(code*17+j*5+Route*3)%17;
            V3 base=p(x,2.483,6.01);
            // Deep rubber bed and angled panes. A crash rail covers the lower
            // third and the opaque divider carries a task light internally.
            panel(Seal,base+out*.066,X,along,out,pitch-.05,1.971,.104,.153,.032);
            panel(Edge,base+out*.13,X,along,out,pitch-.183,1.82,.081,.126,.044);
            panel(HardSteel,base+out*.136,X,along,out,pitch-.235,1.76,.031,.107,.023);
            panel(Glass,base+out*.198,X,along,out,pitch-.365,1.57,.075,.119,.025);
            double pane=pitch*.5-.182;
            if(cut!=4&&cut!=12){
                // The shadow of the light shelf is structural. Only the
                // short recess underneath is emissive; not the whole window.
                int light=(cut%4==1||dispatch)?Frost:cut%4==0?Lamp:Edge;
                panel(light,base+out*.211+along*.432,X,along,out,pitch-.461,.148,.024,.028,.008);
                panel(Edge,base+out*.236+along*.32,X,along,out,pitch-.403,.056,.187,.01,.006);
                panel(HardSteel,base+out*.235-along*.602,X,along,out,pitch-.379,.19,.18,.021,.01);
                // Opaque mullion returns into the window bed.
                panel(Edge,base+out*.273+X*(pane*.663),along,X,out,1.538,.067,.113,.014,.009);
            }else{
                panel(Primer,base+out*.221,X,along,out,pitch-.321,1.629,.05,.097,.019);
                for(int f=0;f<5;f++)panel(HardSteel,base+out*.327-along*(.17-.134*f),
                    X,along,out,pitch-.564,.08,.122,.017,.014);
            }
            // Welded upper return and drip groove; end posts lap over the joint.
            panel(Primer,base+out*.361-X*pitch*.50,along,X,out,2.324,.138,.578,.041,.029);
            front();
            skin(HardSteel,x,7.197,pitch-.13,.113,3.229,3.304,.016,.009);
            skin(Primer,x,4.93,pitch-.093,.24,2.41,2.526,.044,.038);
        }
        // Cantilevered inspection walk below the windows.
        fold(lo,hi,{{1.01,3.742,Seal},{3.604,3.74,HardSteel},{4.206,3.92,Edge},
                 {4.206,4.15,HardSteel},{2.12,4.15,Seal},{1.01,4.15,Seal}},HardSteel);
        int bays=FMath::Max(2,int(span/1.873+.4));
        for(int j=0;j<=bays;j++){
            double ux=lo+j*(span/bays);
            if(j==bays)ux-=.045;
            else if(j==0)ux+=.045;
            hull(Edge,p(ux,4.094,3.90),p(ux,4.094,5.25),X,.067,.069,.067,.069,.085);
            if(j%2==0){
                hull(HardSteel,p(ux,1.172,2.738),p(ux,4.035,3.94),X,.24,.335,.24,.221);
                shaft(HardSteel,p(ux,4.094,4.083),p(ux,4.094,4.191),.071,16);
            }
        }
        for(double z:{4.693,5.25})tube(z>5.?HardSteel:Edge,lo,hi,4.101,z,z>5.?.042:.027,16);
    }
    // Shell on both flanks. Span only across the solid wall. Two half-decks
    // stop at the central lift, which is free to travel all the way to 8.765 m.
    void chase(double lo,double hi,int index){
        const double centre=.5*(lo+hi),length=hi-lo;
        front();
        skin(Seal,centre,7.403,length,14.94,.018,.176);
        skin(Primer,centre,13.543,length-.028,2.64,.16,.227,.064,.036);
        for(int j=0;j<3;j++){
            double u=centre+(j-1)*length/3.;
            skin(HardSteel,u,13.95,length/3.-.032,1.649,.19,.32,.124,.064);
            skin(Primer,u,14.1,length/3.-.238,1.154,.30,.42,.098,.058);
        }
        // Conductors in a protected tray. Index staggers the isolated sections.
        for(int k=0;k<4;k++){
            double x=(k+1.)/5.*length+lo;
            skin(Edge,x,9.941,.263,4.186,.17,.481,.021,.014);
            skin(HardSteel,x,10.412,.224,4.031,.478,.628,.035,.02);
        }
        for(int k:{-1,0,1}){
            const double h=9.31+k*.565;
            tube(k==0?Primer:HardSteel,lo-.27,hi+.27,.81,h,.238,10);
            for(int i=0;i<3;i++){
                double u=lo+length*(i+.5)/3.;
                tube(Edge,u-.065,u+.065,.81,h,.266,9);
            }
        }
        for(double sign:{-1.,1.}){
            double u=centre+sign*length*.393;
            hull(Edge,p(u,.21,11.652),p(centre+sign*length*.195,.424,8.126),Y,.24,.268,.24,.168);
            skin(Primer,u,10.7,.24,4.41,1.05,1.171,.035,.018);
            skin(HardSteel,u,9.35,.31,1.96,.38,1.235,.036,.03);
            skin(Mark,u,9.33,.198,.373,1.228,1.262);
        }
        // The block fore and aft of the high window is backed by the same form.
        bridge(lo,hi,Hand>0||index==2,index);
    }
    void rail(){
        // Twin rolled rails and upper race. Chain marks belong on the
        // underside of the rail, not on a broad wall texture.
        fold(-45.81,45.81,{{.681,11.673,Seal},{4.916,11.673,HardSteel},{5.003,11.891,Primer},
                  {5.00,12.51,Edge},{4.871,12.746,Primer},{1.46,12.74,Seal}},Edge);
        for(double v:{4.11,5.07}){
            fold(-45.7,45.7,{{v-.182,11.28,Edge},{v+.182,11.28,Edge},{v+.182,11.402,HardSteel},
                    {v-.182,11.402,HardSteel}},Edge);
            fold(-45.7,45.7,{{v-.054,11.397,Primer},{v+.054,11.397,Primer},{v+.054,11.711,Edge},
                    {v-.054,11.711,Edge}},HardSteel);
        }
        front();
        for(int j=-8;j<=8;j++){
            double x=j*5.33;
            skin(HardSteel,x,12.187,5.31,.61,4.88,5.053,.021,.009);
            skin(Edge,x,12.037,5.24,.117,5.038,5.098);
            if(j%2!=0)skin(Frost,x,12.354,4.292,.115,5.049,5.101);
            for(double v:{4.11,5.07}){
                hull(Edge,p(x,v,11.556),p(x,v,11.758),X,.239,.224,.312,.283);
            }
        }
    }

// Folded kick plate below the replenishment points. A blue reefer, a silver
    // canister and an ordinary return crate use the same locking saddle, so
    // support does not depend on a texture or a station-specific offset.
    void pod(double u,double v,double bed,int kind,int ink){
        double h=bed+1.156;
        front(v);
        skin(Seal,u,bed+.086,2.45,.168,-.85,1.074,.035,.018);
        skin(Edge,u,bed+.218,2.53,.137,-.84,1.14,.03,.022);
        for(double s:{-1.,1.})skin(Seal,u+.686*s,bed+.113,.341,.108,1.065,1.155,.021,.016);
        if(kind==1){
            for(double side:{-1.,1.}){
                V3 axis=p(u+side*.579,v,h);
                V3 b=axis-Z*.864,e=axis+Z*.964;
                spun(Primer,b,b+Z*.106,.424,.496,10);
                spun(Porcelain,b+Z*.106,e-Z*.178,.493,.493,12);
                spun(Edge,e-Z*.178,e,.493,.244,12);
                shaft(HardSteel,e,e+Z*.105,.143,9);
                shaft(Mark,b+Z*1.23,b+Z*1.34,.504,10);
            }
            for(double d:{.5,1.588})
                skin(Edge,u,bed+d,2.389,.088,.455,.603,.014,.012);
        }else{
            int mat=kind==2?Primer:ink;
            skin(mat,u,h+.079,2.352,1.898,-.851,1.043,.147,.087,Edge);
            skin(HardSteel,u,h+.19,2.046,1.33,1.03,1.069,.096,.022);
            for(double s:{-1.,1.}){
                skin(mat,u+.502*s,h+.185,.953,1.231,1.064,1.096,.048,.018);
                skin(HardSteel,u+.947*s,h+.058,.096,1.876,-.84,1.132,.021,.011);
                skin(Edge,u+.947*s,h-.58,.148,.209,1.107,1.156,.021,.014);
            }
            skin(kind==0?Mark:Edge,u,h+.416,1.874,.191,1.078,1.128);
            skin(Seal,u+.436,h-.091,.536,.279,1.091,1.137,.044,.011);
            skin(Porcelain,u+.436,h-.091,.409,.157,1.133,1.146);
        }
        skin(Edge,u,bed+2.28,2.58,.106,-1.027,1.143,.02,.016);
    }
    void store(double lo,double hi,int id){
        const double span=hi-lo,mid=(hi+lo)*.5;
        const double v=1.204;
        int stack=FMath::Max(1,int(span/3.28));
        double pitch=span/stack;
        // Inserts face the servicing corridor. There is enough clearance
        // over them for the knee beam and a removable retention comb.
        front();
        skin(HardSteel,mid,.18,span,.36,.0,2.698,.038,.029);
        skin(Primer,mid,.192,span-.12,.223,2.59,2.723,.032,.021);
        skin(Seal,mid,1.76,span,2.71,.04,.32,.04,.026);
        for(int j=0;j<=stack;j++){
            double x=lo+pitch*j;
            hull(HardSteel,p(x,.32,.23),p(x,2.635,.423),X,.146,.25,.239,.227);
            hull(Primer,p(x,2.544,.31),p(x,2.12,3.599),X,.155,.18,.155,.165);
            if(j==stack)break;
            x+=pitch*.5;
            int q=(id*5+j*3+Route)%7;
            if(q==5){
                skin(Edge,x,1.42,pitch-.21,2.237,.289,.37,.082,.026);
                skin(HardSteel,x,1.45,pitch-.45,1.918,.306,.419,.071,.031);
                for(int k=0;k<2;k++){
                    skin(Primer,x,.904+k*.42,pitch-.604,.18,.411,.502);
                    skin(Edge,x+pitch*(k?.21:-.21),.904+k*.42,.236,.216,.495,.535);
                }
            }else{
                int style=Route==1?(q==3?2:1):Route==2?(q%2==1?0:2):q%3;
                pod(x,v,.356,style,(q/2)%2?Porcelain:Primer);
            }
            front();
        }
        for(double end:{lo,hi}){
            skin(Edge,end,.472,.227,.935,.178,2.772,.041,.028);
            shaft(Edge,p(end,2.766,.669),p(end,2.791,.669),.041,6);
        }
    }
    // Repeated ship's lockers share a folded sill and a lipped cap. A
    // vertical gasket follows the catch edge; no overlaid symbols or bumpers.
    void ventCabinet(double u,double w,int seq){
        const double l=u-w*.5,r=u+w*.5;
        fold(l,r,{{.00,.002,HardSteel},{1.714,.002,Edge},{1.739,.131,Edge},
            {1.617,.264,HardSteel},{1.606,3.243,Seal},{1.512,3.414,Primer},
            {.113,3.419,HardSteel}},Edge);
        fold(l,r,{{1.441,3.288,Edge},{1.843,3.292,Edge},{1.818,3.369,Primer},
            {1.612,3.512,Primer},{1.415,3.508,Primer}},Edge);
        for(double q:{l+.043,r-.043}){
            hull(Edge,p(q,1.596,.02),p(q,1.596,3.338),X,.083,.435,.077,.411,.071);
            shaft(HardSteel,p(q,1.647,.215),p(q,1.87,.215),.022,12);
        }
        front();
        const int n=w>6.?7:5;
        const double gap=(w-.19)/n;
        for(int i=0;i<n;i++){
            const double x=l+.095+(i+.5)*gap,edge=i%2?-1.:1.;
            const bool fan=i==(seq%2==0?0:n-1);
            const double h=fan?2.486:3.262;
            skin(i==1&&!fan?Edge:Primer,x,(h+.249)*.5,gap-.013,h-.249,1.559,1.708,.023,.017);
            // The handle seats into the gap between the folded skins.
            double a=x+(gap*.5-.084)*edge;
            for(double z:{1.13,1.37}){
                shaft(HardSteel,p(a,1.692,z),p(a,1.757,z),.024,12);
                shaft(Edge,p(a,1.705,z),p(a,1.714,z),.033,12);
            }
            shaft(Edge,p(a,1.748,1.12),p(a,1.748,1.38),.016,12);
            for(double z:{.446,h-.211}){
                const double b=x-edge*(gap*.5-.029);
                shaft(Edge,p(b,1.704,z-.067),p(b,1.704,z+.067),.014,12);
            }
            if(fan){
                // Space behind the blades is left open down to the duct.
                const double b=x-.5*gap+.028,c=x+.5*gap-.028;
                for(int j=0;j<11;++j){
                    const double z=2.513+j*.068;
                    fold(b,c,{{1.594,z+.053,HardSteel},{1.729,z-.011,Edge},
                        {1.735,z-.003,Edge},{1.607,z+.066,HardSteel}},Edge);
                }
                front();
            }
        }
    }
    void jamb(double a,int index){
        front();
        int n=Route==1?2:3;
        const double s=2.18;
        skin(Seal,a,1.831,2.88,3.68,.0,.22);
        // Accumulators, carried on two horizontal yokes.
        const double v=2.22;
        skin(Primer,a,1.61,s+.21,3.19,.212,.94,.21,.12);
        skin(Edge,a,1.78,s,2.82,.904,1.02,.21,.082);
        for(int i=0;i<n;i++){
            double x=a+(i-(n-1)*.5)*(n==2?.919:.659);
            shaft(Edge,p(x,.84,1.38),p(x,1.20,1.38),.156,10);
            V3 c=p(x,v-.942,1.68);
            shaft(HardSteel,c-Z*.762,c+Z*.773,.227,12);
            shaft(Primer,c-Z*.379,c+Z*.468,.234,10);
            shaft(index==2?Mark:Porcelain,c+Z*.387,c+Z*.436,.243,10);
            shaft(Edge,c+Z*.62,c+Z*.703,.256,9);
            shaft(Edge,c-Z*.654,c-Z*.554,.256,9);
        }
        skin(Seal,a,.137,s+.658,.279,.446,2.104,.064,.04);
        skin(Edge,a,.52,s+.212,.788,.26,1.58,.105,.055);
        skin(HardSteel,a,2.73,s+.286,.551,.625,1.634,.087,.061);
        skin(Lamp,a,2.59,1.72,.066,1.613,1.655,.023,.018);
        for(double z:{1.1,2.13}){
            hull(Edge,p(a-1.122,1.689,z),p(a+1.122,1.689,z),Z,.097,.081,.097,.081);
            for(double end:{a-1.122,a+1.122})shaft(Edge,p(end,.905,z),p(end,1.71,z),.092,7);
        }
    }
    void registerDesk(){
        // A multi-sided cab built between the two floors. The original
        // location lettering is fixed to the full fascia, over the sill.
        fold(-4.91,4.91,{{.05,0.,Seal},{1.405,0.,HardSteel},{2.186,.46,Primer},
                   {2.186,3.30,Edge},{1.91,3.598,Seal},{.048,3.61,Seal}},HardSteel);
        front();
        skin(Seal,0,1.694,6.29,3.332,1.971,2.237,.25,.151);
        skin(Edge,0,1.62,5.681,3.16,2.131,2.319,.214,.071);
        for(double sign:{-1.,1.}){
            skin(Primer,1.33*sign,1.50,2.63,2.94,2.235,2.364,.165,.048);
            skin(HardSteel,1.336*sign,1.91,2.10,1.447,2.357,2.416,.194,.04);
            skin(Glass,1.336*sign,1.98,1.94,1.221,2.414,2.438,.116,.017);
            skin(Frost,1.336*sign,2.377,1.639,.119,2.435,2.463,.015,.007);
            skin(Mark,1.336*sign,1.041,2.568,.167,2.345,2.435,.016,.014);
            skin(Seal,sign*3.900,1.53,1.06,2.216,2.141,2.233,.22,.064);
            skin(Primer,sign*3.900,1.545,.915,2.08,2.209,2.285,.16,.056);
            skin(Edge,sign*3.900,1.872,.475,.705,2.27,2.339,.032,.014);
        }
        // Open cowl over the cable loom, with a mounting face for the sign.
        fold(-4.996,4.996,{{.00,3.29,Seal},{2.341,3.274,HardSteel},{3.168,3.631,Edge},
                   {3.386,4.19,Primer},{3.39,7.182,Primer},{2.601,8.08,HardSteel},
                   {1.678,8.294,Seal},{.01,8.271,Seal}},HardSteel);
        front();
        skin(Primer,0,5.605,9.801,3.34,3.18,3.5,.285,.115);
        skin(Edge,0,5.79,8.336,2.37,3.49,3.657,.166,.098);
        skin(Seal,0,5.836,8.096,2.195,3.649,3.704,.157,.059);
        for(double sign:{-1.,1.}){
            skin(Mark,sign*3.498,5.832,.263,1.145,3.655,3.742,.024,.019);
            hull(Edge,p(sign*4.74,2.362,3.624),p(sign*4.74,3.817,4.68),X,.362,.371,.268,.364);
            skin(HardSteel,4.74*sign,5.785,.304,2.494,3.27,3.931,.049,.024);
            skin(Frost,4.74*sign,5.85,.116,2.043,3.91,3.968,.023,.016);
        }
        skin(Edge,0,7.313,9.711,.331,3.132,3.963,.046,.025);
        skin(Seal,0,7.21,8.901,.156,3.902,4.062,.032,.016);
        skin(Lamp,0,7.23,6.42,.086,4.048,4.079,.021,.012);
        skin(Edge,0,3.793,7.063,.411,3.002,3.51,.042,.032);
        skin(Mark,0,3.83,6.851,.142,3.506,3.577,.021,.012);
    }

// Bridge above the lift, entirely in front of the travelling shutter.
    // Keep the apertures already aligned with the 2.62 m fork lanes.
    // Three support folds all use the same datum. The side rails of the
    // conveyor return into the bottom flange; the lift guides stay clear at
    // +/-2.57 m. The nose turns under the ceiling beam rather than carrying
    // a faceplate. v is toward the room; the roller gate runs behind v=0.
    void jambPost(double hand){
        const double x=3.842*hand;
        auto inside=[&](double w,double v,double h){return p(x+w*hand,v,h);};
        auto extrusion=[&](double u,double rear,double width,double r,
                            std::initializer_list<Form> outline,int finish){
            Loop bottom;
            for(auto s:outline){
                auto mid=inside(u,(rear+s.v)*.5,s.h);
                auto ring=ribbon(mid,X,A,width,s.v-rear,r);
                if(bottom.Num())join(s.mat,bottom,ring,inside(u,(rear+s.v)*.5,s.h));
                else W.Sections[finish].cap(ring,-Z,X);
                bottom=ring;
            }
            W.Sections[finish].cap(bottom,Z,X);
        };
        extrusion(0.,.027,2.10,.093,
            {{.98,.006,Seal},{.98,4.835,HardSteel},{1.087,5.094,HardSteel}},Seal);
        extrusion(.05,.883,1.711,.102,
            {{1.651,.018,Seal},{1.651,.126,Edge},{1.572,.229,Primer},{1.354,.603,Primer},
             {1.333,.702,Primer},{1.333,3.728,Primer},{1.356,3.867,Primer},
             {1.418,4.002,Primer},{2.577,5.186,Primer},{2.898,5.454,HardSteel}},Edge);
        for(double d:{-.841,.959}){
            extrusion(d,.744,.117,.021,
                {{1.661,.011,Edge},{1.664,.177,Edge},{1.429,.719,Edge},{1.429,3.851,Edge},
                 {1.526,4.013,Edge},{2.793,5.243,Edge}},HardSteel);
        }
        // A pair of bare guides inboard of the wall. Lower ends land on a
        // replaceable shoe, upper ends disappear into the underside of the lintel.
        for(double v:{.36,.818}){
            shaft(HardSteel,inside(-1.091,v,.096),inside(-1.091,v,5.061),.088,20);
            for(double z:{.148,1.719,3.402,4.871}){
                hull(Edge,inside(-1.071,v,z),inside(-.929,v,z),Z,.161,.209,.226,.262);
                shaft(Edge,inside(-1.091,v,z-.064),inside(-1.091,v,z+.064),.103,16);
            }
        }
        // A continuous stainless return catches the safety rails. Beyond
        // the return the face remains clear of ladders, plaques and signage.
        for(double z:{.415,.964}){
            shaft(Edge,inside(-.489,1.291,z),inside(-.489,2.337,z),.0415,16);
            shaft(HardSteel,inside(-.489,1.283,z),inside(-.489,1.545,z),.078,14);
            shaft(Edge,inside(-.489,1.308,z),inside(-.489,1.391,z),.117,20);
        }
        // Hinge-side inspection cover with a real latch and two pins,
        // separated from the girder by a narrow perimeter joint.
        front();
        const double axis=x+.044*hand;
        skin(Seal,axis,2.014,1.469,1.738,1.311,1.346,.036,.006);
        skin(Primer,axis,2.014,1.447,1.716,1.33,1.366,.031,.016);
        for(double h:{1.467,2.561}){
            auto a=inside(.738,1.373,h);
            shaft(Edge,a-Z*.103,a+Z*.103,.024,12);
            for(double d:{-.076,.076})shaft(HardSteel,a+Z*(d-.022),a+Z*(d+.022),.034,12);
        }
        const auto catchAt=inside(-.525,1.367,1.973);
        shaft(Seal,catchAt-A*.008,catchAt+A*.008,.072,18);
        shaft(Edge,catchAt+A*.007,catchAt+A*.023,.057,18);
        shaft(HardSteel,catchAt+A*.02,catchAt+A*.035,.022,6);
        // The source is concealed behind a turned return under the shoulder.
        fold(x-.764,x+.764,{{1.294,3.768,HardSteel},{1.624,3.793,HardSteel},
             {1.637,3.844,Primer},{1.433,3.943,Primer},{1.311,3.933,Seal}},Edge);
        hull(Frost,inside(-.626,1.529,3.777),inside(.626,1.529,3.777),A,.067,.029,.067,.029);
        hull(Edge,inside(.95,2.181,9.998),inside(-1.039,.358,11.224),X,.381,.274,.33,.372);
    }
    void warehouse(){
        fold(-5.24,5.24,{{.597,5.013,Seal},{1.99,5.013,HardSteel},{3.08,5.54,Edge},
               {3.08,6.29,Primer},{2.706,6.67,Primer},{2.592,10.404,Primer},
               {1.785,11.203,Seal},{.366,11.22,Seal}},HardSteel);
        for(double end:{-1.,1.})jambPost(end);
        front();
        // The service gallery shares a sill and two buried horizontal seals.
        // No bank of duplicate light boxes above the lift.
        skin(Edge,0,5.481,10.38,.143,2.768,3.093,.032,.014);
        skin(Seal,0,7.999,9.841,2.121,2.577,2.736,.103,.028);
        for(int i=-3;i<=3;i++){
            skin(Glass,i*1.372,8.018,1.332,2.003,2.728,2.757,.053,.013);
            if(i<3)skin(Edge,(i+.5)*1.372,8.012,.049,2.078,2.718,2.805,.009,.008);
        }
        skin(Edge,0,6.946,9.881,.144,2.551,2.947,.028,.023);
        skin(Edge,0,9.101,9.877,.11,2.549,2.851,.028,.008);
    }
    void upperLine(){
        // The bridge has its own bogie above each running surface. The low
        // return runs at least 42 cm in front of the warehouse cowl.
        double v=4.59;
        for(double x:{-1.948,1.948}){
            for(double y:{4.11,5.07}){
                shaft(Seal,p(x,y-.154,11.553),p(x,y+.154,11.553),.162,12);
                shaft(Edge,p(x,y-.187,11.553),p(x,y+.187,11.553),.116,10);
                for(double off:{-.21,.21})hull(HardSteel,p(x,y+off,11.59),p(x,y+off,11.016),X,.319,.112,.521,.117);
            }
            hull(Edge,p(x,3.766,10.993),p(x,5.517,10.993),X,.504,.316,.504,.216);
            hull(Primer,p(x,4.587,10.98),p(x,4.587,10.463),X,.82,1.263,.928,1.947);
        }
        front(v);
        skin(Primer,0,10.051,5.254,.931,-.982,1.105,.156,.062,Edge);
        skin(HardSteel,0,10.189,3.791,.523,1.038,1.206,.102,.049);
        skin(Seal,0,10.113,3.51,.269,1.17,1.231,.065,.029);
        for(double s:{-1.,1.}){
            skin(Lamp,1.07*s,10.11,1.141,.102,1.219,1.252,.035,.012);
            skin(Edge,s*2.349,9.275,.341,2.02,-.981,1.155,.066,.059);
            skin(Mark,s*2.349,9.173,.35,.367,1.097,1.221,.047,.034);
            skin(Seal,s*1.051,9.011,2.008,1.402,-.887,1.021,.077,.039);
            skin(Primer,s*1.051,9.011,1.897,1.298,.965,1.058,.097,.052);
            for(int j:{-1,0,1})skin(Edge,1.051*s+j*.498,9.137,.113,.921,1.039,1.114,.022,.017);
        }
        skin(HardSteel,0,8.389,5.34,.326,-1.254,1.213,.076,.03);
        // Underside is visible from the apron. Rolled skid trusses support
        // each end independently, even when the box is in shadow.
        W.place(p(0.,v,8.396)*100.,X,A,-Z);
        skin(Primer,0,0,4.637,1.944,.031,.214,.102,.067);
        for(double s:{-1.,1.}){
            skin(Edge,0,s*.738,4.906,.18,.14,.271,.04,.023);
            skin(Frost,0,s*.737,1.569,.065,.252,.283,.018,.015);
        }
    }
    void build(){
        rail();for(double u:{-36.,-18.,0.,18.,36.})bow(u,u==0.);
        for(double s:{-1.,1.}){
            auto scene=[&](double a,double b,int i){
                const double from=s>0?a:-b,to=s>0?b:-a;
                int deck=i+(s>0?3:0);
                roof(from,to);
                chase(from,to,deck);
                if(i==0){
                    ventCabinet(s*8.498,5.752,deck);
                    store(s>0?11.564:-17.171,s>0?17.171:-11.564,deck);
                }else if(i==1){
                    store(s>0?18.917:-31.46,s>0?31.46:-18.917,deck);
                    jamb(s*33.341,deck);
                }else{
                    ventCabinet(s*41.186,7.846,deck);
                }
            };
            scene(5.267,17.673,0);
            scene(18.312,35.665,1);
            scene(36.35,45.962,2);
            roof(s>0?0.:-5.267,s>0?5.267:0.);
        }
        if(Hand<0.)registerDesk();else warehouse();
    }
};
