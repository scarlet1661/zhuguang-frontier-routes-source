// Daybreak, in metres. The origin is the SECOND slip, NOT the station
// origin. The docking rooms cut straight through the near pressure belt;
// their dimensions do not scale with the observatory.
struct Daybreak : OrbitPier {
    // In metres, the first three sills are on the landing chord.
    // All six docks ride the SAME pressure vessel section, including
    // the two rear ones. Pairs are handed via a rigid half turn, never
    // a negative scale. A bay address identifies both sector and hall.
    V3 O,U,V,N;
    static constexpr double Sill=54.46,Pitch=88.,Radius=1280.,Recess=16.;
    static constexpr int Districts=6,Webs=48,Seat=18;
    static constexpr double Sector=2.*UE_PI/Districts;
    explicit Daybreak(Metal& m):OrbitPier(m){
        U=Y;V=V3(-.506,0.,.86253).GetSafeNormal();
        N=U^V;O=V3(Sill+Recess-226.,0.,6.)+V*Radius;
    }
    static bool farFace(int k){return k==2||k==4;}
    V3 ray(double a)const{return U*FMath::Sin(a)-V*FMath::Cos(a);}
    V3 across(double t)const{return U*FMath::Cos(t)+V*FMath::Sin(t);}
    V3 twist(V3 p,double t)const{
        return across(t)*p.Y-ray(t)*(p|V)+N*(p|N);
    }
    struct Base{
        V3 centre,n,t,h;
        V3 delta(V3 p)const{return n*p.X+t*p.Y+h*p.Z;}
        V3 at(V3 p)const{return centre+delta(p);}
    };
    Base district(int k)const{
        const double a=Sector*k,f=farFace(k)?-1.:1.;
        return {O+ray(a)*Radius+twist(V3((226.-Sill-Recess)*f,0.,-6.),a),
                twist(X,a)*f,across(a)*f,twist(Z,a)};
    }
    static V3 socket(int i){return V3(0.,i*Pitch,0.);}
    void quad(int m,V3 a,V3 b,V3 c,V3 d,V3 n){
        W.Sections[m].quad(a*100.,b*100.,c*100.,d*100.,n);
    }
    // Continuous normals only in the direction of rolling. The break
    // between two differently inclined sheets stays a physical crease.
    void rolledFace(int m,V3 p,V3 q,V3 u,V3 v,V3 intended){
        auto& s=W.Sections[m];
        const int start=s.Normal.Num();
        quad(m,p,q,u,v,intended);
        if(s.Normal.Num()!=start+4)return;
        const auto flat=s.Normal[start];
        const auto d=(p+q)*.5-O;
        const auto cross=(d-N*(d|N)).GetSafeNormal();
        for(int j=start;j<start+4;j++){
            const auto w=s.Vertex[j]*.01-O;
            auto r=(w-N*(w|N)).GetSafeNormal();
            s.Normal[j]=(r*(flat|cross)+N*(flat|N)).GetSafeNormal();
        }
    }
    static double smooth(double t){
        t=FMath::Min(1.,FMath::Max(0.,t));return t*t*(3.-2.*t);
    }
    static V3 lerp(V3 a,V3 b,double t){return a+(b-a)*t;}
    // Parallel circles even above the working docks. A rigid entrance
    // chord is buried 16 m behind the machined leading edges. Only the
    // RETURNS inside the opening absorb the sagitta of the facade.
    struct Slice {
        V3 C,R,H;
        V3 at(double x,double z)const{
            const double h=z+(z<0.?-1.:1.)*12.6*Daybreak::smooth((118.-FMath::Abs(z))/87.)*Daybreak::smooth(FMath::Abs(z)/23.1);
            return C+R*(226.+x)+H*h;
        }
    };
    Slice cut(double t)const{return {O+ray(t)*Radius,twist(X,t),twist(Z,t)};}
    static V3 sweep(double y,double x,double z){return V3(Sill+x,y,6.+z);}
    static double line(double y){return FMath::Asin(y/Radius);}
    static double outer(int i){return line(132.)+(Sector*.5-line(132.))*double(i)/Webs;}
    // Coordinates on a single formed facade.  The 66 m flat in each bay
    // returns to a 22 m jamb shared by the neighbouring gates. Each end of
    // the building takes half of the same jamb. No applied column caps.
    static constexpr int Flutes=9,PressN=12;
    static double pressT(int row){return row/double(PressN);}
    // Match both halves of the same brake-formed cross section. The
    // shallow lands survive raking light as flat metal, not padded lips.
    static double knuckleRise(double t){
        return FMath::Min(1.,FMath::Max(0.,(t-.5)*2.4));
    }
    static double stationU(int i){
        constexpr double y[]={0.,1.05,2.3,4.15,5.67,6.49,7.76,8.21,9.04,11.};
        return y[i];
    }
    static V3 jamb(double y,int sign,int i,double z){
        constexpr double fold[]={0.,.085,.41,1.48,2.66,3.083,3.344,3.36,3.36,3.36};
        const double web=4.63*knuckleRise((FMath::Abs(z)-12.1)/11.)*(1.-smooth(stationU(i)/11.));
        return sweep(y+sign*stationU(i),fold[i]-4.2+web,z);
    }
    static int courseFinish(int s){
        return s<4?Primer:s<6?Edge:s==6?Primer:HardSteel;
    }
    // Quadratic toe of a pressure bay. Its tangent is vertical at the
    // bulkhead and horizontal at the outer rail. Do not split the shading
    // at each of the strips making up that bend.
    static V3 knuckle(V3 p,V3 q,V3 axis,double t){
        if(t==0.)return p;
        if(t==1.)return q;
        const V3 delta=q-p;
        return p+delta*(t*t)+axis*((delta|axis)*(2.*t*(1.-t)));
    }
    void filleted(int mat,V3 l,V3 r,V3 a,V3 b,V3 h,double t,double u,V3 out){
        auto& s=W.Sections[mat];
        const int start=s.Normal.Num();
        const auto i=knuckle(l,a,h,t),j=knuckle(r,b,h,t);
        const auto k=knuckle(r,b,h,u),m=knuckle(l,a,h,u);
        quad(mat,i,j,k,m,out);
        if(s.Normal.Num()!=start+4)return;
        for(int v=start;v<start+4;v++){
            auto p=s.Vertex[v]*.01;
            const bool low=p.Equals(i,.0001)||p.Equals(j,.0001);
            const double f=low?t:u;
            const V3 run=low?j-i:k-m;
            const V3 diff=(p.Equals(i,.0001)||p.Equals(m,.0001))?a-l:b-r;
            const V3 derivative=diff*f+h*((diff|h)*(1.-2.*f));
            const auto n=(derivative^run).GetSafeNormal();
            if((n|n)>.9)s.Normal[v]=(n|out)>0.?n:-n;
        }
    }
    static constexpr double folds[]={0.,.093,.18,.265,.344,.422,.5,.58,.666,.75,.83,.915,1.};
    static constexpr int Bend=12;
            struct Drum{double depth,width;int m;};
    static constexpr Drum drum[]={{-1157.,20.,HardSteel},{-1149.,26.,Edge},{-1042.,38.,Porcelain},
                 {-1040.,56.,Edge},{-1017.,58.,HardSteel},{-1004.,44.,Primer},{-969.,44.,Glass},
                 {-966.,61.,Edge},{-948.,67.,Porcelain},{-732.,67.,Primer},{-705.,91.,HardSteel},
                 {-700.,102.,Edge},{-653.,102.,Primer},{-608.,73.,Porcelain},{-470.,52.,Edge},{-455.,65.,Edge},{-394.,71.,HardSteel},
        {-354.,119.,Primer},{-320.,133.,Primer},{-305.,133.,Seal},{-264.,184.,Edge},
        {-205.,248.,Primer},{-194.,267.,Edge},{-149.,295.,HardSteel},{-128.,307.,Edge},
        {-61.,307.,Primer},{-46.,312.,Edge},{-35.,312.,HardSteel},{-32.,307.,HardSteel},
        {8.,307.,Primer},{21.,303.,Porcelain},{38.,303.,HardSteel},{71.,288.,Porcelain},
        {82.,267.,Edge},{82.,251.,Primer},{71.,246.,Seal},{62.,244.,Edge},
        {-16.,234.,Seal},{-29.,212.,HardSteel},{-41.,11.,Seal}};
    void bow(){
        // As a single box girder the arc carries four distinct structural
        // layers. Service alley, pressure decks, radiation hood, optical beam.
        // The two points at each end are the *actual* lips of the port bank.
        struct Flange{double x,z;int m;};
        Flange profile[]={
            {-4.2,-23.1,HardSteel},{-2.,-23.1,Edge},{0.,-24.9,Primer},{0.,-26.6,Primer},
            {-2.,-27.8,Edge},{-2.,-39.,HardSteel},{-3.5,-39.,Seal},{-3.5,-42.,Seal},
            {-2.,-42.,Edge},{-2.,-45.,Primer},{-9.,-52.,Primer},{-16.,-55.8,Edge},
            {-17.,-58.,HardSteel},{-21.,-58.,Seal},{-29.,-69.,HardSteel},{-37.,-69.,Seal},
            {-37.,-79.,Glass},{-29.,-80.,HardSteel},{-29.,-84.,Edge},{-38.,-93.,Porcelain},
            {-93.,-115.,Porcelain},{-129.,-119.,Primer},{-143.,-119.,Edge},{-143.,-114.,HardSteel},
            {-182.,-114.,Seal},{-182.,-119.,HardSteel},{-200.,-119.,Edge},{-254.,-126.,Primer},
            {-319.,-126.,Primer},{-373.,-112.,Porcelain},{-408.,-90.,Primer},{-427.,-64.,Edge},
            {-445.,-50.,HardSteel},{-445.,-29.,Glass},{-447.8,-23.1,Seal},{-447.8,23.1,HardSteel},
            {-445.,29.,Edge},{-435.,63.,Primer},{-409.,94.,Porcelain},{-357.,115.,Porcelain},
            {-269.,131.,Primer},{-245.,131.,Edge},{-245.,123.,HardSteel},{-185.,123.,Seal},
            {-185.,133.,HardSteel},{-162.,134.,Edge},{-121.,127.,Porcelain},{-75.,111.,Porcelain},
            {-53.,96.,Porcelain},{-51.,88.,Primer},{-54.,87.,Seal},{-54.,74.,Glass},
            {-42.,74.,Edge},{-40.,70.,HardSteel},{-40.,65.,Glass},{-26.,59.,Primer},
            {-10.,45.,Porcelain},{-6.,38.,Porcelain},{-6.,36.,Edge},{-3.,36.,Seal},
            {-3.,30.,Glass},{0.,30.,Edge},{0.,26.1,Primer},{-2.,23.1,Edge},{-4.2,23.1,Primer}
        };
        constexpr int m=sizeof(profile)/sizeof(profile[0]);
        // Fixed jamb positions are section boundaries, including the corner
        // joints at +-44. The remainder is laid in optical bench stations.
        auto strip=[&](int id,double l,double r,bool arch,int districtIndex,bool seat){
            const bool open=arch&&!farFace(districtIndex);
            const double azimuth=Sector*districtIndex;
            constexpr int wings=4;
            const bool wing=!arch&&FMath::Abs(.5*(l+r)-azimuth)<outer(wings);
            const bool aft=farFace(districtIndex);
            const Slice a=cut(l),b=cut(r);
            const V3 L=(b.C-a.C).GetSafeNormal();
            const V3 face=(a.R+b.R).GetSafeNormal(),H=(a.H+b.H).GetSafeNormal();
            auto p=[&](int j,const Slice& f){return f.at(profile[j].x,profile[j].z);};
            for(int j=0;j<m-1;j++){
                if((seat&&j>=37&&j<41)||(j==34&&(arch||wing)&&aft))continue;
                const int k=j+1;
                V3 v=p(j,a),w=p(j,b),y=p(k,b),z=p(k,a);
                V3 n=((z-v)^(w-v)).GetSafeNormal();
                // Deep continuous deck openings. The glazing occupies an
                // opening in the shell. Each return follows its own radial
                // frame so it meets the next bay without overhanging it.
                if(j==15||j==50||j==59){
                    const int bay=(id+1200)%120;
                    const bool operations=(bay<17||bay>=103);
                    const bool litDeck=j==59||(j==15&&operations)||(j==50&&!operations);
                    const bool shaft=(bay+3)%14<2;
                    
                    double span=(z-v).Size();
                    const double sill=FMath::Max(.06,FMath::Min(1.26/span,.33));
                    // The lower and upper armour bevel onto a shared,
                    // factory-width strip of observation glass.
                    auto node=[&](V3 top,V3 bottom,const Slice& f,int step){
                        double h=.5+(step<3?-sill:sill);
                        double sign=step<3?-1.:1.;
                        double inset=(step==2||step==3)?.68:(step==1||step==4)?.09:.0;
                        h+=(step==1||step==4)?.22*sign/span:0.;
                        return step==0?top:step==5?bottom:lerp(top,bottom,h)-f.R*inset;
                    };
                    for(int m0=0;m0<5;m0++){
                        auto p0=node(v,z,a,m0),p1=node(w,y,b,m0);
                        auto q0=node(v,z,a,m0+1),q1=node(w,y,b,m0+1);
                        if(m0==2&&litDeck&&!shaft){
                            for(int band=0;band<4;band++){
                                double l0=band==0?0.:band==1?.033:band==2?.493:.507;
                                double r0=band==0?.033:band==1?.493:band==2?.507:1.;
                                rolledFace(band%2?Glass:HardSteel,lerp(p0,p1,l0),lerp(p0,p1,r0),lerp(q0,q1,r0),lerp(q0,q1,l0),n);
                            }
                        }else{
                            rolledFace((m0==1||m0==3)?Edge:HardSteel,p0,p1,q1,q0,((q0-p0)^(p1-p0)).GetSafeNormal());
                        }
                    }
                    continue;
                }
                int mat=profile[k].m;
                const bool exposed=j==19||j==20||j==27||j==28||j==29||j==37||j==38||j==39||j==45||j==46||j==47||j==55;
                const bool spine=j==43||j==23||j==34;
                if(exposed&&((id+720)%120==16||(id+720)%120==103))mat=Mark;
                if(j==55&&((id+720+15)%120)<30)mat=Primer;
                if(exposed&&j<=39&&(id+400)%21<4&&mat==Porcelain)mat=Primer;
                rolledFace((exposed||spine)?HardSteel:mat,v,w,y,z,n);
                if(exposed||spine){
                    const double away=(spine?2.33:.78);
                    const auto side0=((z-v)^across(l)).GetSafeNormal()*away;
                    const auto side1=((y-w)^across(r)).GetSafeNormal()*away;
                    const bool seam=spine||(id+720)%6==0;
                    const double step=spine?.063:seam?.023:0.;
                    V3 e=lerp(v+side0,w+side1,step),f=w+side1;
                    V3 g=y+side1,h=lerp(z+side0,y+side1,step);
                    rolledFace(spine?((id+1120)%8<1?Primer:Edge):mat,e,f,g,h,n);
                    if(seam)quad(Edge,e,h,z,v,-L);
                    if(spine||(id+721)%6==0)quad(Primer,g,f,w,y,L);
                    quad(HardSteel,v,w,f,e,v-z);quad(Edge,z,y,g,h,z-v);
                }
            }
            // Machined service ledge. The two seams are parallel circles;
            // landings blend below it and never change its radius.
            auto bead=[&](double x0,double z0,double x1,double z1,int mat,V3 facing){
                rolledFace(mat,a.at(x0,z0),b.at(x0,z0),b.at(x1,z1),a.at(x1,z1),facing);
            };
            bead(-33.,-86.,-34.,-95.,Edge,face);
            bead(-34.,-95.,-48.,-101.,Primer,-H);
            bead(-48.,-101.,-53.,-98.,HardSteel,-face-H);
            // Entrance walls: the reveal spans the projected difference
            // in radius without altering a single vertex of the ring.
            if(arch){
                const auto pier=district(districtIndex);
                const double az=Sector*districtIndex;
                const double hand=farFace(districtIndex)?-1.:1.;
                const double lip=hand>0.?-4.2:-447.8;
                // The web at the back of the reveal is on a straight line.
                // The outer rim is circular. Absorb the difference entirely
                // in the returns. The 11 m arc chords already made above
                // are sampled linearly, so there is no daylight between lips.
                const int yl=int(Radius*FMath::Sin(l-az)*hand+(l>=az?.5:-.5)*hand);
                const int yr=int(Radius*FMath::Sin(r-az)*hand+(r>=az?.5:-.5)*hand);
                const int c=FMath::Min(yl,yr);
                const int step=(c+132)/11%8;
                const bool rib=step==0||step==7;
                const int inner=step==0?c+11:c;
                const int flank=step==0?-1:1;
                auto foot=[&](int i,double side){
                    const auto p=rib?jamb(inner,flank,i,23.1*side):sweep(i?yr:yl,.43,23.1*side);
                    return pier.at(p);
                };
                auto mouth=[&](int i,double side){
                    const double u=rib?(inner+flank*stationU(i)-yl)/double(yr-yl):double(i);
                    return lerp(a.at(lip,23.1*side),b.at(lip,23.1*side),u);
                };
                const int span=rib?Flutes:1;
                for(int j=0;j<Bend;++j){
                    const double t=folds[j],u=folds[j+1];
                    for(double side:{-1.,1.}){
                        for(int i=0;i<span;++i){
                            const int material=j>=10?(j==11?Edge:Primer):(rib&&i>=3?courseFinish(i):Primer);
                            filleted(material,foot(i,side),foot(i+1,side),mouth(i,side),mouth(i+1,side),
                                     pier.h,t,u,pier.n-pier.h*side);
                        }
                    }
                }
            }
            // The grooved returns do not end in a cap. Three shell frames
            // to either side adapt the last doorway web into the adjacent
            // freight gallery or the reverse face of the pressure ring.
            if(wing){
                const auto pier=district(districtIndex);
                const double end=(l+r)*.5>azimuth?1.:-1.;
                const double limit=azimuth+end*line(132.);
                const double hand=aft?-1.:1.,lip=aft?-447.8:-4.2;
                const auto adapt=[&](double phi,int side,int row){
                    const double d=FMath::Abs(phi-limit);
                    const double u=smooth(d/(outer(wings)-line(132.)));
                    const auto s=cut(phi);
                    const auto core=pier.at(jamb(end*hand*121.,int(end*hand),Flutes,side*23.1));
                    const auto foot=core+pier.t*(hand*end*Radius*d);
                    const auto q=s.at(lip,23.1*side);
                    if(row==Bend)return q;
                    const auto bend=knuckle(foot,q,pier.h,folds[row]);
                    if(u<1.e-9)return bend;
                    V3 goal;
                    if(!aft){
                        const double w=smooth((.479-FMath::Abs(phi-azimuth))/.318);
                        const auto landing=s.at(-12.-11.*w,side>0?10.:-12.);
                        if(row<=5)goal=lerp(landing,s.at(-6.-4.*w,side>0?11.7:-14.),row/5.);
                        else if(side>0&&row<=7)goal=lerp(s.at(-6.-4.*w,11.7),s.at(-8.-5.*w,13.5),(row-5)/2.);
                        else if(side>0&&row<=10)goal=lerp(s.at(-8.-5.*w,13.5),s.at(-8.-5.*w,21.),(row-7)/3.);
                        else if(side>0)goal=lerp(s.at(-8.-5.*w,21.),q,(row-10)/2.);
                        else if(row<=8)goal=lerp(s.at(-6.-4.*w,-14.),s.at(-5.-4.*w,-18.),(row-5)/3.);
                        else goal=lerp(s.at(-5.-4.*w,-18.),q,(row-8)/4.);
                    }else goal=lerp(s.at(lip,side*9.),q,folds[row]);
                    return lerp(bend,goal,u);
                };
                // The adjoining ring uses straight chords. Evaluate the extra
                // stations on those chords (not on a second, finer circle).
                constexpr int steps=12;
                constexpr double central[]={0.,11./46.2,1.-11./46.2,1.};
                const auto sample=[&](int j,int side,int row){
                    double phi=l+(r-l)*j/steps;
                    if(j==0||j==steps)return adapt(phi,side,row);
                    return adapt(phi,side,row)+(lerp(a.at(lip,23.1*side),b.at(lip,23.1*side),
                            double(j)/steps)-cut(phi).at(lip,23.1*side))*folds[row];
                };
                // Interpolate tangents, never average the side wall across
                // the deep crease of a service opening.
                auto dress=[&](int color,V3 out,int j,int i,auto point,auto along,auto up){
                    auto& mesh=W.Sections[color];
                    const int begin=mesh.Normal.Num();
                    const auto p=point(j,i),q=point(j+1,i),r1=point(j+1,i+1),s=point(j,i+1);
                    quad(color,p,q,r1,s,out);
                    if(mesh.Normal.Num()!=begin+4)return;
                    for(int v=begin;v<begin+4;v++){
                        const V3 x=mesh.Vertex[v]*.01;
                        int u=j+(x.Equals(q,.0001)||x.Equals(r1,.0001));
                        int w=i+(x.Equals(s,.0001)||x.Equals(r1,.0001));
                        const V3 normal=(along(u,w)^up(u,w)).GetSafeNormal();
                        if((normal|normal)>.9)mesh.Normal[v]=(normal|out)>0.?normal:-normal;
                    }
                };
                auto tangent=[&](int j,int side,int row){
                    double phi=l+(r-l)*j/steps;
                    if(FMath::Abs(phi-limit)<1.e-7)return across(limit)*folds[row]+pier.t*(hand*(1.-folds[row]));
                    return (adapt(phi+.00001,side,row)-adapt(phi-.00001,side,row)).GetSafeNormal();
                };
                for(int j=0;j<steps;j++){
                    if(aft){
                        for(int i=0;i<3;i++)dress(HardSteel,pier.n,j,i,
                          [&](int s,int h){return lerp(sample(s,-1,0),sample(s,1,0),central[h]);},
                          [&](int s,int h){return lerp(tangent(s,-1,0),tangent(s,1,0),central[h]);},
                          [&](int s,int){return sample(s,1,0)-sample(s,-1,0);});
                    }else{
                        // Elastic return of the freight gallery. Bend each real
                        // course into the cheek rather than butt the sills up
                        // against one dark cap. Terminal and shell share the
                        // same projected deck heights right through the turn.
                        struct Return{double z,offset;int paint;};
                        constexpr Return section[]={{-12.,0.,HardSteel},{-10.62,1.13,HardSteel},
                            {-10.27,.24,Edge},{-8.93,.24,Seal},{-7.9,2.,HardSteel},{1.93,2.,Primer},
                            {2.86,0.,HardSteel},{3.49,0.,HardSteel},{3.92,1.35,Seal},
                            {4.93,1.35,Edge},{5.22,-.02,Primer},{8.05,-.02,Glass},
                            {8.72,1.35,HardSteel},{9.08,1.35,Edge},{10.,0.,HardSteel}};
                        auto stripAt=[&](int s,int h){
                            auto phi=l+(r-l)*s/steps;
                            auto low=sample(s,-1,0),high=sample(s,1,0);
                            const auto f=cut(phi);
                            const auto bottom=f.at(0.,-12.);
                            const double phase=FMath::Abs(phi-limit)/(outer(wings)-line(132.));
                            const double rim=smooth(phase/.34);
                            double height=section[h].z;
                            if(h>=6&&h<=13)height=6.15+(height-6.15)*(.3+.7*rim);
                            if(h>=1&&h<=4)height=-9.43+(height+9.43)*(.36+.64*rim);
                            const double k=((f.at(0.,height)-bottom)|f.H)/((f.at(0.,10.)-bottom)|f.H);
                            // The gallery terminates in a rolled edge as tall
                            // as a deck, with flat land left for the seal at
                            // both ends. Keep both knuckles entirely fixed.
                            const double fade=smooth(phase/.36);
                            const double cutback=smooth((phase-.14)/.31)*(1.-smooth((phase-.45)/.33));
                            const double cap=smooth(FMath::Min(k,1.-k)*6.);
                            const double shoulder=.26*cutback*cap;
                            return lerp(low,high,k)+f.R*(fade*section[h].offset+shoulder);
                        };
                        const double t=FMath::Abs(l+(r-l)*(j+.5)/steps-limit)/(outer(wings)-line(132.));
                        for(int h=1;h<15;h++){
                            // Analytic tread across the run: no radial
                            // smoothing across the angle of a return.
                            int paint=t<.024?HardSteel:section[h].paint;
                            if(h==11)paint=t<.09?HardSteel:Primer;
                            if(t<.1&&(h==2||h==8||h==10))paint=HardSteel;
                            auto h0=stripAt(j,h-1),h1=stripAt(j+1,h-1),h2=stripAt(j+1,h),h3=stripAt(j,h);
                            auto up0=h3-h0,up1=h2-h1;
                            auto& mesh=W.Sections[paint];
                            const int start=mesh.Normal.Num();
                            quad(paint,h0,h1,h2,h3,pier.n);
                            if(mesh.Normal.Num()!=start+4)continue;
                            for(int v=start;v<start+4;v++){
                                const auto x=mesh.Vertex[v]*.01;
                                const bool right=x.Equals(h1,.0001)||x.Equals(h2,.0001);
                                const int w=(x.Equals(h0,.0001)||x.Equals(h1,.0001))?h-1:h;
                                const int u=j+int(right);
                                const auto leg=stripAt(u+1,w)-stripAt(u-1,w);
                                auto normal=(leg^(right?up1:up0)).GetSafeNormal();
                                if((normal|pier.n)<0.)normal=-normal;
                                if((normal|normal)>.9)mesh.Normal[v]=normal;
                            }
                        }
                    }
                    for(int side:{-1,1})for(int i=0;i<Bend;++i){
                        const double g=FMath::Abs(l+(r-l)*(j+.5)/steps-limit)/(outer(wings)-line(132.));
                        // Continue each face of the main deck through its
                        // terminal bend. No light strip cut off mid-panel.
                        int color=HardSteel;
                        if(g<.32)color=i>=9?(i==11?Edge:Primer):HardSteel;
                        else if(g<.56)color=i>=10?(i==11?Edge:Primer):i<=4?HardSteel:Primer;
                        else if(side>0)color=i<5?Seal:i<7||i>=10?Edge:HardSteel;
                        else color=i<5?Edge:i<8?Primer:HardSteel;
                        dress(color,pier.n-pier.h*side,j,i,
                          [&](int s,int h){return sample(s,side,h);},
                          [&](int s,int h){return tangent(s,side,h);},
                          [&](int s,int h){
                             const double z=FMath::Abs(l+(r-l)*s/steps-limit);
                             if(z<1.e-7){
                                 const double t=folds[h];
                                 const V3 delta=sample(s,side,Bend)-sample(s,side,0);
                                 return delta*t+pier.h*((delta|pier.h)*(1.-2.*t));
                             }
                             const bool crease=side<0?(h==5||h==8):(h==5||h==7||h==10);
                             if(crease&&z>(outer(wings)-line(132.))*.85)return sample(s,side,i+1)-sample(s,side,i);
                             return sample(s,side,FMath::Min(h+1,int(Bend)))-sample(s,side,FMath::Max(h-1,0));
                          });
                    }
                }
            }
            // External channel. Its beams are continuous through the cargo
            // opening. Other sectors carry service rooms, not sham slip doors.
            if(!open&&(!wing||aft)){
                // The same service road extends through and past the airlocks.
                // Kept inboard all along its length. In the port it becomes a
                // two-storey transfer arcade with a slit of shadow above it.
                const auto ramp=[&](double t){
                    return smooth((.479-FMath::Abs(t-districtIndex*Sector))/.318);
                };
                const double dl=ramp(l),dr=ramp(r);
                auto course=[&](int mat,double x,double h,double d,double z,double da,double dz,V3 n){
                    V3 p0=a.at(x+dl*da,h),q0=b.at(x+dr*da,h);
                    V3 p1=a.at(d+dl*dz,z),q1=b.at(d+dr*dz,z);
                    rolledFace(mat,p0,q0,q1,p1,n);
                };
                course(Edge,-4.2,23.1,-8.,21.,0.,-5.,face-H);
                course(HardSteel,-8.,21.,-8.,13.5,-5.,-5.,face);
                course(Edge,-8.,13.5,-6.,11.7,-5.,-4.,face+H);
                course(Seal,-6.,11.7,-12.,10.,-4.,-11.,face-H);
                // A continuous covered goods way with a watch floor above it.
                // The shear walls turn under a common coaming. No freestanding
                // rack rods, stripes or repeated emissive boxes outside it.
                const auto ends=FMath::Abs((r+l)*.5-azimuth);
                const bool service=ends<outer(wings+6)&&!aft;
                auto deck=[&](double u,double z,double depth){
                    auto va=a.at(-12.-11.*dl,z),vb=b.at(-12.-11.*dr,z);
                    return lerp(va+depth*a.R,vb+depth*b.R,u);
                };

                const double left=1.,right=1.;
                const double rise=1.35;
                auto fold=[&](int mat,double hi,double x,double lo,double y){
                    rolledFace(mat,deck(0.,hi,left*x),deck(1.,hi,right*x),deck(1.,lo,right*y),
                               deck(0.,lo,left*y),face);
                };
                fold(HardSteel,10.,0.,9.08,rise);fold(Edge,9.08,rise,8.72,rise);
                fold(HardSteel,8.72,rise,8.05,-.02);
                // The glass itself shares its perimeter with the two
                // extrusions. Expansion covers seat into the openings.
                if(service||id%17==0)fold(Primer,8.05,-.02,5.22,-.02);
                else{
                    constexpr double cuts[]={0.,.046,.49,.514,.954,1.};
                    for(int k=0;k<5;k++){
                        const auto cutL=cuts[k],q=cuts[k+1];
                        const int mat=(k%2)?Glass:HardSteel;
                        rolledFace(mat,deck(cutL,8.05,-.02),deck(q,8.05,-.02),
                                  deck(q,5.22,-.02),deck(cutL,5.22,-.02),face);
                    }
                    if((id+720)%13<4){
                        const auto g0=deck(.09,7.84,.031),g1=deck(.456,7.84,.031);
                        quad(Lamp,g0,g1,g1-H*.074,g0-H*.074,face);
                    }
                }
                fold(Primer,5.22,-.02,4.93,rise);fold(Edge,4.93,rise,3.92,rise);
                fold(Seal,3.92,rise,3.49,0.);
                fold(HardSteel,3.49,0.,2.86,0.);
                const int section=((id+720)%16)/4;
                fold(section==0?Primer:HardSteel,2.86,0.,1.93,2.);
                fold(section==0?Edge:Primer,1.93,2.,-7.9,2.);
                fold(HardSteel,-7.9,2.,-8.93,.24);
                fold(Seal,-8.93,.24,-10.27,.24);
                fold(Edge,-10.27,.24,-10.62,1.13);fold(HardSteel,-10.62,1.13,-12.,0.);
                course(Edge,-12.,-12.,-6.,-14.,-11.,-4.,face+H);
                course(Primer,-6.,-14.,-5.,-18.,-4.,-4.,face);
                course(HardSteel,-5.,-18.,-4.2,-23.1,-4.,0.,face);

            }
        };
        for(int k=0;k<Districts;k++){
            const double anchor=Sector*k;
            for(int i=-12;i<12;i++)
                strip(120*k+i,anchor+line(i*11.),anchor+line((i+1)*11.),true,k,false);
            for(int i=0;i<Webs;i++){
                const bool right=(k%2==1)&&i>=Webs-Seat;
                const bool left=(k%2==0)&&i>=Webs-Seat;
                strip(120*k-13-i,anchor-outer(i+1),anchor-outer(i),false,k,left);
                strip(120*k+12+i,anchor+outer(i),anchor+outer(i+1),false,k,right);
            }
        }
        // Paired shell bridges. For each of the three roots, grow the upper and
        // lower deck from the FULL 36 bays cut from the ring into exactly the
        // same 36 bays cut from the barrel. The void between them is functional.
        // Inboard of the light screens a moving transfer line would run here.
        for(int arm=0;arm<3;arm++){
            const double axis=(arm*2.+1.5)*Sector;
            const auto radial=ray(axis),lateral=across(axis);
            const bool transferWay=arm==2;
            constexpr int span=24,lo=10,hi=lo+span,total=hi+10;
            auto jig=[&](int k,int row,int index,int hand){
                const double a=k/double(Seat);
                const double phase=axis+(outer(Webs)-outer(Webs-k))*hand;
                const auto seat=cut(phase).at(profile[row+37].x,profile[row+37].z);
                const auto d=drum[row+21];
                const double w=(axis-UE_PI*.5)+k*hand*UE_PI/144.;
                const auto barrel=optic()+(U*FMath::Cos(w)+V*FMath::Sin(w))*d.width+N*d.depth;
                if(index==total)return barrel;
                if(!index)return seat;
                constexpr double depth[]={-1.,-.835,-.492,.795,1.};
                const double v=depth[row],r=transferWay?55.:33.;
                const double lip=row==0?3.3:row==4?4.5:0.;
                // Clipped structural arrises, two continuous recessed runways.
                const double trough=k<=2||k>=16?1.:k==3||k==15?.31:0.;
                const double edge=k==6||k==12?.76:0.;
                const double height=-38.+v*(r+trough*2.31+edge);
                const double t=(index-lo)/double(span);
                auto longitudinal=[&](double u){
                    const double inside=(transferWay?14.:58.)+(transferWay?5.:10.)*u;
                    double width=(transferWay?68.:39.)+(transferWay?8.:4.)*u;
                    return O+radial*(953.-506.*u)+lateral*(hand*(inside+lip+a*(width-2.*lip)))+N*height;
                };
                if(index>=lo&&index<=hi)return longitudinal(t);
                const bool back=index>hi;
                double z=back?(total-index)/double(total-hi):index/double(lo);
                auto face=back?barrel:seat,road=longitudinal(back?1.:0.);
                double length=(road-face)|radial;
                const auto tangent=longitudinal(back?1.:0.)-longitudinal(back?1.01:-.01);
                // The flare and its skin use the same cubic, with a straight
                // tangent on the rolling way. No projecting radial end covers.
                auto first=face+radial*(length*.39);
                auto last=road-tangent*(FMath::Abs(length)*.33/5.06);
                return face*((1.-z)*(1.-z)*(1.-z))+first*(3.*z*(1.-z)*(1.-z))
                       +last*(3.*z*z*(1.-z))+road*(z*z*z);
            };
            const double step=506./span;
            for(int h:{-1,1}){
                auto a=[&](int k,int row,int i){return jig(k,row,i,h);};
                // Each folded chine keeps its own break. Across the sweep
                // use a shared tangent on the two sides of every station.
                auto pressed=[&](int m,int i,V3 out,auto left,auto right){
                    auto &s=W.Sections[m];
                    int begin=s.Normal.Num();
                    auto p=left(i),q=left(i+1),r=right(i+1),e=right(i);
                    quad(m,p,q,r,e,out);
                    if(s.Normal.Num()!=begin+4)return;
                    for(int v=begin;v<begin+4;++v){
                        V3 x=s.Vertex[v]*.01;
                        int k=i+(x.Equals(q,.0001)||x.Equals(r,.0001));
                        const int lo0=k? k-1:k, hi0=k<total?k+1:k;
                        const auto chord=right(k)-left(k);
                        const auto dir=x.Equals(q,.0001)||x.Equals(p,.0001)?
                           left(hi0)-left(lo0):right(hi0)-right(lo0);
                        auto n=(chord^dir).GetSafeNormal();
                        if((n|n)>.85)s.Normal[v]=(n|out)>0.?n:-n;
                    }
                };
                for(int i=0;i<total;++i)for(int side:{-1,1}){
                    int k=side>0?Seat:0,j=side>0?4:0;
                    const bool in=i>=lo&&i<hi;
                    const V3 out=lateral*(side*h);
                    for(int q=0;q<4;q++){
                        const auto b=a(k,q,i),b1=a(k,q,i+1),c1=a(k,q+1,i+1),c=a(k,q+1,i);
                        int color=q==0?Edge:q==1?HardSteel:q==2?Primer:Porcelain;
                        if(!in||q!=2){
                            pressed(color,i,out,[&](int z){return a(k,q,z);},[&](int z){return a(k,q+1,z);});
                            continue;
                        }
                        // The four metre gallery is a setback in the deep
                        // load-carrying section; glazing is not a floating decal.
                        constexpr double bands[]={0.,.367,.433,.456,.54,.558,.68,1.};
                        for(int part=0;part<7;part++){
                            double u=bands[part],s=bands[part+1];
                            const auto push=[&](int y){return out*(y==2||y==5?-.18:y==3||y==4?-.83:0.);};
                            const auto p=lerp(b,c,u)+push(part),r0=lerp(b1,c1,u)+push(part);
                            const auto v=lerp(b,c,s)+push(part+1),t=lerp(b1,c1,s)+push(part+1);
                            if(part>=1&&part<=5){
                                if(i==lo)quad(Edge,p,v,v-push(part+1),p-push(part),radial);
                                if(i==hi-1)quad(Edge,r0,t,t-push(part+1),r0-push(part),-radial);
                            }
                            if(part!=3){
                                quad(part==2||part==4?Edge:part==1||part==5?HardSteel:color,p,r0,t,v,out);
                                continue;
                            }
                            for(int section=0;section<4;section++){
                                double g=section*.25,l=g+.23;
                                quad((i+section+h+arm)%7==0?Frost:Glass,lerp(p,r0,g),lerp(p,r0,l),lerp(v,t,l),lerp(v,t,g),out);
                                quad(HardSteel,lerp(p,r0,l),lerp(p,r0,g+.25),lerp(v,t,g+.25),lerp(v,t,l),out);
                            }
                        }
                    }
                    for(int n=0;n<Seat;n++){
                        const bool past=i>2&&i<total-3;
                        int color=n<3||n>=15?Edge:n==3||n==14?HardSteel:n==5||n==12?Primer:
                           n>=6&&n<12&&in?(i==lo+2||i==hi-3?Edge:HardSteel):past?Porcelain:Primer;
                        pressed(color,i,N*side,[&](int z){return a(n,j,z);},[&](int z){return a(n+1,j,z);});
                    }
                    if(!in)continue;
                    // Twin guideways sit against the actual trough, with clips
                    // tied to the splice every four panels.
                    for(int rib:{6,12}){
                        auto from=a(rib,j,i),to=a(rib,j,i+1);
                        auto top=N*side;
                        const double gauge=transferWay?2.7:1.53;
                        hull(HardSteel,from-top*.5,to-top*.5,lateral,gauge*1.75,1.89,gauge*1.75,1.89);
                        hull(Edge,from+top*.76,to+top*.76,lateral,gauge,.85,gauge,.85);
                    }
                    if((i-lo)%4==0){
                        hull(Primer,a(1,j,i),a(17,j,i),radial,3.3,5.1,3.3,5.1);
                    }
                }
            }
            // Triangular load paths terminate at integral box seats. Every
            // foot ties into both adjacent ribs and carries the next diagonal.
            const double z=-20.;
            auto key=[&](int r,int h){
                const double t=(r-lo)/double(span);
                const double y=(transferWay?14.:58.)+(transferWay?5.:10.)*t;
                return O+radial*(953.-step*(r-lo))+lateral*(h*y)+N*z;
            };
            for(int i=lo;i<=hi;i+=3){
                int side=((i-lo)/3)%2?1:-1;
                auto root=key(i,side);
                hull(Primer,root+N*12.+lateral*side,root-N*36.+lateral*side,radial,15.,14.,15.,14.);
                auto hinge=root-lateral*(side*4.);
                spun(HardSteel,hinge-N*9.,hinge+N*9.,7.,7.,16);
                spun(Edge,hinge+N*8.,hinge+N*10.,5.7,5.4,16);
                if(i==hi)break;
                auto toward=key(i+3,-side)+lateral*(side*4.);
                auto axis0=(toward-hinge).GetSafeNormal();
                hull(Edge,hinge,toward,N,7.,9.,7.,9.);
                hull(Primer,hinge+axis0*3.,hinge+axis0*13.,N,10.,11.2,7.1,9.2);
                hull(Primer,toward-axis0*3.,toward-axis0*13.,N,10.,11.2,7.1,9.2);
            }
        }
    }
    // The integrated light trap in mainLine is the sole sunshade.
    // Keep the outer pressure vessel circular from every azimuth.
    V3 optic()const{return O+N*107.;}
    void mainLine(){
        const V3 c=optic();
        auto r=[&](double a){return U*FMath::Cos(a)+V*FMath::Sin(a);};
        auto f=[&](double a,double w,double z){return c+N*z+r(a)*w;};
        // Six shared lips take the three pairs of pressure lines.
        const auto& rows=drum;
        for(int i=0;i<288;i++){
            double a=2.*UE_PI*i/288.,b=a+2.*UE_PI/288.;
            for(int j=1;j<int(sizeof(rows)/sizeof(rows[0]));j++){
                const int slot=(i+48)%96-48;
                if((slot>=-Seat&&slot<Seat&&j>=22&&j<=25)||j==33)continue;
                auto p=rows[j-1],q=rows[j];
                auto n=(q.depth-p.depth)*r(a)-N*(q.width-p.width);
                auto color=q.m;
                if(i%24==0&&j>13&&j<35)color=Edge;
                rolledFace(color,f(a,p.width,p.depth),f(b,p.width,p.depth),f(b,q.width,q.depth),f(a,q.width,q.depth),n);
            }
            if(i%24==0){
                // Meridional rails joining the cryostat and drum use the
                // barrel section itself. Stop at the open roots of the arms.
                const V3 tangent=N^r(a);
                for(int j=16;j<=30;++j){
                    if(j>=22&&j<=25&&i%96==0)continue;
                    const auto p=rows[j-1],q=rows[j];
                    V3 from=f(a,p.width,p.depth),to=f(a,q.width,q.depth);
                    hull(j==22||j==25?Edge:Primer,from,to,tangent,17.,14.,17.2,14.1,.25);
                }
            }
        }
        // The shade is an extension of the two drum edges at stations 32 and
        // 33. Vary the optical cut of the lip, keeping an unbroken cylinder
        // at the cold stop. Rolled ribs are part of the surface, not overlays.
        auto shade=[&](double a,double h,int face,double relief){
            const double edge=1.-FMath::Cos(a-.28);
            double v=face?1.:0.;
            const double z=82.-11.*v*(1.-smooth(h))+(72.+104.*edge*edge)*h;
            return f(a,267.+21.*v+76.*h*h+relief,z);
        };
        constexpr double stops[]={0.,.044,.19,.198,.325,.473,.481,.604,.756,.764,.923,.938,.979,1.};
        constexpr int rings=sizeof(stops)/sizeof(*stops)-1;
        for(int i=0;i<288;i++){
            const double a=i*UE_PI/144.,b=(i+1)*UE_PI/144.;
            const V3 out=r(.5*(a+b));
            for(int outside=0;outside<2;outside++){
                auto skin=[&](int at,int row){
                    const double d=stops[row];
                    const double omega=at*UE_PI/144.;
                    const bool hoop=row==2||row==5||row==8||row==11;
                    const bool rail=at%12==0;
                    double b1=outside?((rail?1.41:0.)+(hoop?1.:0.)):hoop?-2.4:0.;
                    if(row==rings)b1=0.;
                    return shade(omega,d,outside,b1*smooth(d*12.));
                };
                for(int j=0;j<rings;j++){
                    const bool raised=i%12==0||i%12==11;
                    const bool joint=j==2||j==5||j==8||j==11;
                    const int col=!outside?(joint?HardSteel:Seal):j>=12?Edge:j==0?Primer:joint?HardSteel:
                        raised?Primer:(i/12)%6==2?Primer:Porcelain;
                    auto& section=W.Sections[col];int begin=section.Normal.Num();
                    auto p=skin(i,j),q=skin(i+1,j),v=skin(i+1,j+1),e=skin(i,j+1);
                    V3 ref=outside?out:-out;
                    quad(col,p,q,v,e,ref);
                    if(section.Normal.Num()!=begin+4||joint)continue;
                    for(int t=begin;t<begin+4;t++){
                        auto x=section.Vertex[t]*.01;
                        const int at=i+(x.Equals(q,.0001)||x.Equals(v,.0001));
                        const int rk=j+(x.Equals(e,.0001)||x.Equals(v,.0001));
                        const double a0=at*UE_PI/144.,d=stops[rk];
                        auto der=shade(a0,d+.0001,outside,0.)-shade(a0,d-.0001,outside,0.);
                        auto sweep=shade(a0+.0001,d,outside,0.)-shade(a0-.0001,d,outside,0.);
                        if(outside&&raised)sweep=skin(i+1,rk)-skin(i,rk);
                        V3 n=(der^sweep).GetSafeNormal();
                        section.Normal[t]=(n|ref)>0.?n:-n;
                    }
                }
            }
            auto turn=[&](double angle,double j,double h){
                return lerp(shade(angle,1.,0,0.),shade(angle,1.,1,0.),j)+N*h;
            };
            constexpr double fold[][2]={{0.,0.},{.125,1.8},{.32,1.8},{.385,-.4},{.56,-.4},{.625,1.8},{.91,1.8},{1.,0.}};
            for(int j=1;j<8;j++){
                auto l=fold[j-1],s=fold[j];
                quad(j==4?Seal:j==6?Primer:Edge,turn(a,l[0],l[1]),turn(b,l[0],l[1]),
                     turn(b,s[0],s[1]),turn(a,s[0],s[1]),N);
            }
        }
        const double radius=25.31;
        auto dish=[&](double x,double y){return c+U*x+V*y+N*(-13.+(x*x+y*y)*.00124);};
        for(int j=-6;j<=6;j++)for(int k=-6;k<=6;k++){
            const double x=(k+j*.5)*radius*1.792,y=j*1.552*radius;
            if(x*x+y*y>209.*209.||(j==0&&k==0))continue;
            Loop corners,feet;
            for(int i=0;i<6;i++){
                double a=(i+.5)*UE_PI/3.;
                V3 p=dish(x+radius*FMath::Cos(a),y+radius*FMath::Sin(a));
                corners.Add(p*100.);feet.Add((p-N*4.)*100.);
            }
            W.Sections[Glass].cap(corners,(N-U*(x*.00248)-V*(y*.00248)).GetSafeNormal(),U);
            join(Edge,feet,corners,dish(x,y)-4.*N);
            spun(HardSteel,dish(x,y)-N*48.,dish(x,y)-N*3.4,4.7,4.9,8);
        }
        for(int k=0;k<3;k++){
            double a=k*2.*UE_PI/3.+.27;
            for(double h:{-1.,1.}){
                V3 base=f(a+h*.095,262.,81.),end=f(a+h*.24,23.,233.);
                spun(Primer,base-N*10.,base+N*17.,14.,11.,16);
                spun(Edge,base,end,4.2,2.66);
                spun(HardSteel,base+N*10.,end+N*10.,3.,2.2);
            }
        }
        spun(Edge,c+N*218.,c+N*249.,28.,33.,32);
        spun(Primer,c+N*249.,c+N*262.,33.,29.,32);
        spun(HardSteel,c+N*262.,c+N*273.,22.,21.,32);
        spun(Glass,c+N*273.,c+N*274.,17.,17.,32);
        // A forked cold plate reaches out from the cryostat. The long edges
        // of each radiator are the supply and return headers. Short cross-
        // manifolds and their two faces share the hinge stations.
        for(int p=0;p<2;p++){
            const double a=(p*3.+.05)*Sector;
            const V3 d=ray(a),t=across(a);
            auto at=[&](double x,double y,double z){return c+d*x+t*y+N*z;};
            // Continuous landing on the barrel, with inclined compression
            // struts returning to the two actual flanges.
            V3 hub=at(193.,0.,-680.);
            hull(Primer,at(85.,0.,-680.),hub,t,79.,42.,125.,53.,.22);
            for(double s:{-1.,1.}){
                const V3 lead=at(174.,s*43.,-680.);
                const V3 cold=at(38.,s*19.,-946.);
                const V3 warm=at(42.,s*19.,-477.);
                auto tie=[&](V3 from,V3 end){
                    auto axis=(end-from).GetSafeNormal();
                    hull(Edge,from,end,t,23.,27.,31.,36.,.25);
                    hull(HardSteel,from+axis*12.,from+axis*46.,t,27.,30.,24.,28.,.27);
                    hull(Primer,end-axis*46.,end-axis*11.,t,31.,35.,37.,40.,.18);
                };
                tie(cold,lead);tie(warm,lead);
                // A swept channel on each side of the feed spine.
                V3 pivot=at(209.,s*62.,-680.);
                hull(HardSteel,hub-d*18.+t*s*42.,pivot,t,36.,49.,47.,42.,.174);
                spun(Edge,pivot-N*27.,pivot+N*27.,25.,25.,36);
                spun(Primer,pivot+N*25.,pivot+N*29.,19.,18.,32);
                spun(HardSteel,pivot+N*28.,pivot+N*29.7,13.,13.,32);
                auto rail=[&](double u,double r){
                    const double breadth=(76.+44.*smooth(u/.14)-37.*smooth((u-.70)/.30));
                    const double delta=67.+30.*smooth(u/.19)+12.*u+9.*smooth((u-.75)/.25);
                    const double f=2.*r-1.;
                    return at(213.+696.*u,s*(delta+.5*f*breadth),-680.+s*(u*33.+f*breadth*.115));
                };
                auto up=(N-t*.23).GetSafeNormal();
                // The hinge joins the heat pipes directly, including the two
                // outside collecting lines. Lit side and dark side are real.
                for(double edge:{0.,1.}){
                    const V3 arm=rail(.021,edge);
                    hull(Primer,pivot,arm,N,19.,19.,14.,15.);
                    auto prev=rail(0.,edge);
                    for(int k=1;k<=24;k++){
                        auto q=rail(k/24.,edge);
                        hull(Edge,prev,q,up,11.,7.4,11.,7.4,.244);
                        hull(HardSteel,prev-up*5.5,q-up*5.5,up,3.6,5.,3.6,5.,.17);
                        if(k%4==0||k==1){
                            auto dir=(q-prev).GetSafeNormal();
                            hull(Primer,q-dir*5.2,q+dir*(k==24?1.:4.),up,14.,10.,14.,10.);
                        }
                        prev=q;
                    }
                }
                auto field=[&](double x,double y,double z){return rail(x,y)+up*z;};
                for(int i=0;i<=24;i++){
                    const double a0=i/24.,a1=(i+1)/24.;
                    const bool spar=i%4==0;
                    hull(spar?Primer:HardSteel,rail(a0,0.),rail(a0,1.),up,
                         spar?11.:7.,spar?7.3:2.4,spar?11.:7.,spar?7.3:2.4,.1);
                    if(i==24)break;
                    // The cassette is clamped into two rails. Its exposed
                    // leaves have a ceramic thermal coat and a recessed fin.
                    const double x0=a0+(spar?.004:.0014),x1=a1-((i+1)%4==0?.004:.0014);
                    for(int side:{-1,1}){
                        const V3 normal=up*side;
                        auto skin=[&](int m,double l,double r,double y0,double y1,double z0,double z1){
                            quad(m,field(l,y0,side*z0),field(r,y0,side*z1),
                                   field(r,y1,side*z1),field(l,y1,side*z0),normal);
                        };
                        skin(HardSteel,a0,a1,0.,1.,2.3,2.3);
                        for(int k=0;k<7;k++){
                            double y=k/7.,v=(k+1.)/7.;
                            double x=(x0+x1)*.5;
                            skin(i%4==0?Edge:HardSteel,x0,x0+.001,y,v,2.26,3.16);
                            skin(Glass,x0+.001,x,y,v,3.16,3.81);
                            skin(Glass,x,x1-.001,y,v,3.81,3.16);
                            skin(HardSteel,x1-.001,x1,y,v,3.16,2.26);
                        }
                    }
                }
            }
        }
        spun(HardSteel,c-N*1156.,c-N*1171.,23.,16.,42);
        spun(Glass,c-N*1170.,c-N*1172.,14.,14.,42);
    }
    void spine(){
        // The local skin is integral to the instrument belt. The only
        // metal added inside here is the floor of the shared transit road.
        for(int i=-12;i<12;i++){
            double y=i*11.;
            for(double sign:{-1.,1.}){
                const auto a=sweep(y,-92.,sign*28.),b=sweep(y+11.,-92.,sign*28.);
                hull(HardSteel,a,b,X,142.,7.,142.,7.);
            }
        }
    }
    // Real rear lock section. The outside gate and cargo apron keep the
    // same sill. Two tracks BELOW the passenger bridge remain clear.
    static constexpr double Floor=-1.63,Gallery=8.4;
    static constexpr int Steps=64;
    static constexpr double WalkY=-11.4,WalkFloor=Floor+.07,Tread=.315,Break=1.68,Rise=(Gallery-WalkFloor)/Steps;
    static double stepAt(int i){return 63.+i*Tread+(i/16)*Break;}
    static double stepTop(int i){return WalkFloor+(i+1)*Rise;}
    // A passenger stair joins the same sill and the same pressure liner
    // in either district. The pier decides which landings continue through.
    void linkDeck(double offset,int flights=4,bool fromBay=true,bool toBridge=true,double roofSeat=13.95,double tail=-94.6){
        auto deck=[&](int m,double x0,double x1,double y,double w,double z,double thick){
            panel(m,V3((x0+x1)*.5,y,z),X,Y,Z,x1-x0,w,thick,.035,.018);
        };
        auto post=[&](int m,double x,double y,double a,double b,double w,double d){
            hull(m,V3(x,y,a),V3(x,y,b),X,w,d,w,d,.095);
        };
        const double p=offset+WalkY;
        if(fromBay){
            const double y=offset;
            deck(Primer,-95.,-47.39,y,34.,Floor,.87);
            deck(HardSteel,-94.98,-47.97,y,15.2,Floor+.035,.24);
            for(double side:{-1.,1.}){
                double t=y+side*8.5;
                deck(Mark,-94.95,-47.96,t,.38,Floor+.04,.16);
                for(double x:{-92.,-79.,-65.,-51.}){
                    post(HardSteel,x,y+side*16.6,Floor-.68,15.,2.2,1.07);
                    post(Lamp,x,y+side*15.98,Floor+.48,1.8,.76,.22);
                }
                for(double x:{-88.,-66.,-52.}){
                    post(Edge,x,t,Floor-.1,Floor+1.08,.53,.53);
                    post(Mark,x,t,Floor+.65,Floor+.87,.56,.56);
                }
                panel(Edge,V3(.5*(tail-48.2),y+side*16.92,.5*(roofSeat-1.95)),X,Z,-Y*side,-48.2-tail,roofSeat+1.95,.91,.48,.09);
                for(int k=0;k<8;k++){
                    double m=-51.-5.5*k;
                    deck((k==2||k==5)?Lamp:Edge,m-2.,m+2.,t,.16,Floor+.07,.09);
                }
            }
            // Fixed public route; four flights fit between the double lobby
            // and the switchyard. There is no moving floor or camera cut.
            for(double z:{WalkFloor,Floor+3.76})deck(Edge,-63.,-49.3,p,4.72,z,.18);
            for(double e:{-2.2,2.2}){
                post(Primer,-56.15,p+e,Floor,Floor+3.68,13.76,.38);
                post(Frost,-56.15,p+e*.88,Floor+.13,Floor+.27,13.66,.11);
            }
        }
        {
            double end=0.;
            for(int step=0;step<16*flights;step++){
                const double x=stepAt(step),z=stepTop(step);
                end=x+Tread+(step%16==15?Break:0.);
                // One tread and toe cap. The landing and last tread form
                // one casting. Level starts exactly at the next flight.
                deck(HardSteel,-end,-x,p,3.94,z-.013,.197);
                deck(step%16==15?Primer:Edge,-end+.002,-x-.007,p,3.76,z,.071);
                deck(Seal,-x-.097,-x-.051,p,3.68,z+.001,.018);
                deck(step%16==0||step%16==15?Mark:Porcelain,-x-.041,-x-.016,p,3.63,z+.002,.016);
            }
            for(double h:{-1.,1.}){
                const double r=p+1.946*h;
                for(int f=0;f<flights;f++){
                    const auto a=V3(-stepAt(16*f),r,WalkFloor+16*f*Rise);
                    const auto b=a+V3(-16*Tread,0.,16*Rise);
                    const auto c=b-X*Break;
                    hull(Primer,a-Z*.19,b-Z*.19,Y,.179,.62,.179,.62);
                    hull(Primer,b-Z*.19,c-Z*.19,Y,.179,.62,.179,.62);
                    brace(Edge,a+Z*.251,b+Z*.251,.069);
                    brace(Edge,b+Z*.251,c+Z*.251,.069);
                    for(int j=0;j<=4;++j){
                        auto u=lerp(a,b,.25*j);
                        post(Edge,u.X,r,u.Z-.23,u.Z+.288,.086,.107);
                    }
                    post(HardSteel,c.X+.35,r,Floor,c.Z-.37,.4,.55);
                }
            }
            if(!toBridge)return;
            deck(Porcelain,-130.,-end,p,5.,Gallery,.7);
            deck(Primer,-129.89,-end-.11,p,2.82,Gallery+.035,.11);
            for(double h:{-1.,1.}){
                const double r=p+2.37*h;
                brace(Edge,V3(-129.9,r,Gallery+.135),V3(-end,r,Gallery+.135),.174);
                hull(HardSteel,V3(-130.,r,Gallery-.48),V3(-end,r,Gallery-.48),Y,.52,1.37,.52,1.37);
                for(double rx:{-126.,-94.})post(Edge,rx,r,Floor-.82,Gallery-.34,1.36,.58);
                for(int k=0;k<5;k++)deck(Mark,-128.6+7.51*k,-122.0+7.51*k,r,.054,Gallery+.05,.1);
            }
        }
    }
    void transfer(){
        auto deck=[&](int m,double x0,double x1,double y,double w,double z,double thick){
            panel(m,V3((x0+x1)*.5,y,z),X,Y,Z,x1-x0,w,thick,.035,.018);
        };
        auto post=[&](int m,double x,double y,double a,double b,double w,double d){
            hull(m,V3(x,y,a),V3(x,y,b),X,w,d,w,d,.095);
        };
        // Two recessed railheads, inside the shared pressure section. The
        // cupboard in front of each buffer is a maintenance recess. The
        // overhead yokes can clear an occupied car, even under a transfer.
        deck(Primer,-130.8,-94.,0.,270.8,17.83,1.);
        for(double side:{-1.,1.}){
            auto bulk=[&](int m,double x,double set,double h,double w,double z,double t,double r=.14){
                panel(m,V3(x,side*(134.9-set),h),X,Z,-Y*side,w,z,t,r,.043);
            };
            deck(HardSteel,-130.64,-94.62,side*133.478,3.16,Floor-.036,1.191);
            for(double x:{-94.88,-129.34})panel(Primer,V3(x,side*133.48,7.6),Y,Z,(x<-112.?X:-X),3.471,21.,1.244,.11,.06);
            bulk(HardSteel,-112.13,.19,7.81,35.92,20.43,1.44);
            for(double x:{-125.45,-112.,-98.55}){
                bulk(Primer,x,.63,7.43,4.17,17.44,.792,.238);
                for(double e:{-1.,1.})bulk(Edge,x+e*1.887,.846,7.46,.147,17.377,.319,.032);
                bulk(Seal,x,.756,2.71,2.674,7.371,.238,.179);
                bulk(HardSteel,x,.797,2.64,2.583,7.212,.177,.165);
                for(double e:{-1.,1.}){
                    bulk(Edge,x+e*1.263,.836,2.68,.079,7.135,.183,.022);
                    bulk(Lamp,x+e*1.263,.85,4.381,.037,.397,.061,.007);
                }
            }
            for(double x:{-118.,-106.}){
                bulk(Edge,x,1.073,4.81,7.351,12.997,1.04,.5);
                bulk(Seal,x,1.203,3.98,6.771,10.409,.492,.49);
                for(int i=0;i<8;i++)
                    bulk(i==2?Primer:HardSteel,x,1.353,.15+1.138*i,6.262,1.061,.392);
                bulk(Frost,x,1.389,7.892,3.96,.066,.088);
                for(double e:{-1.,1.}){
                    bulk(Primer,x+e*3.79,1.587,5.93,.904,14.75,1.041);
                    bulk(Porcelain,x+e*3.79,1.697,4.64,.483,9.343,.42);
                    // Rail-head stops and compressible buffers extend from a
                    // continuous bed. Over four clear metres remain beyond a parked car.
                    const V3 pad(x+e*2.52,side*132.662,Floor+.1);
                    hull(HardSteel,pad+Y*side*.68,pad-Y*side*.41+Z*.728,X,.744,1.096,.593,.76);
                    panel(Edge,pad-Y*side*.601+Z*.69,X,Z,-Y*side,.974,1.305,1.32,.18,.045);
                    panel(Seal,pad-Y*side*.734+Z*.734,X,Z,-Y*side,.829,.804,.227,.155,.036);
                    // Cabinet banks stood in for a wall at this point. A
                    // single continuous maintenance chase now bears the roof
                    // trimmers and the bus duct. Light is confined to the
                    // underside of the service return.
                    const double bay=side*120.15;
                    const auto run=V3(x+e*4.39,bay,2.017);
                    panel(HardSteel,run,Y,Z,-X*e,24.96,7.18,.184,.037,.014);
                    for(double h:{0.,1.}){
                        auto chord=run+Z*(h?3.442:-3.33)-X*e*.114;
                        hull(Edge,chord-Y*12.49,chord+Y*12.49,X,.351,.203,.351,.203,.094);
                    }
                    for(int k=0;k<=6;k++){
                        const V3 foot=run+Y*(4.15*(k-3))-X*e*.216;
                        hull(Primer,foot-Z*3.613,foot+Z*3.54,Y,.162,.31,.219,.409,.107);
                        hull(Edge,foot+Z*3.34,foot+Z*4.369+X*e*.08,Y,.225,.391,.147,.218);
                        if(k==6)break;
                        panel(Primer,foot+Y*2.075+X*e*.186,Y,Z,-X*e,4.009,6.471,.068,.037,.021);
                        // Three parallel return lines mounted on pipe clamps.
                        for(double h:{-.207,0.,.19}){
                            auto pipe=foot-X*e*.268+Z*(2.433+h);
                            const double r=h==0.?.092:.064;
                            spun(Edge,pipe,pipe+Y*4.15,r,r,12);
                            spun(HardSteel,pipe-Y*.075,pipe+Y*.075,r+.028,r+.028,12);
                        }
                        hull(HardSteel,foot+Z*2.33,foot+Z*2.33-X*e*.332,Y,.081,.889,.081,.813,.068);
                        if(k%2==1)continue;
                        const V3 tray=foot+Y*.126+Z*3.153-X*e*.179;
                        hull(Primer,tray,tray+Y*3.92,X,.465,.159,.465,.159,.123);
                        panel(Frost,tray+Y*1.96-Z*.084,X,Y,-Z,.093,3.177,.014,.016,.006);
                    }
                }
                // Powered heads and traveling yokes are fitted per active district.
            }
        }
        // Both side walls have interruptions for the cross-passages, sized
        // from the actual bays rather than being implied by a black void.
        for(int i=-12;i<12;i++){
            const double y=(i+.5)*11.;
            double local=FMath::Abs(y);
            if(local>44.)local=FMath::Abs(local-Pitch);
            if(local>17.){
                panel(HardSteel,V3(-94.83,y,7.78),Y,Z,-X,11.121,20.47,1.41,.024,.036);
            }
            panel(HardSteel,V3(-129.82,y,2.68),Y,Z,X,11.071,10.492,.938,.031,.011);
            for(double x:{-118.,-106.}){
                deck(Edge,x-3.56,x+3.56,y,11.,17.37,.73);
                deck(Frost,x-.309,x+.309,y,9.449,16.704,.156);
                for(double d:{-1.,1.})deck(Primer,x+2.55*d-.36,x+2.55*d+.36,y,11.,16.717,.609);
            }
        }
        deck(HardSteel,-130.,-95.,0.,264.,Floor,1.2);
        deck(Primer,-127.,-97.,0.,263.8,Floor+.035,.24);
        deck(Primer,-160.,-130.,0.,264.,Gallery,.71);
        for(double x:{-118.,-106.}){
            deck(HardSteel,x-4.1,x+4.1,0.,264.,Floor+.08,.24);
            for(double h:{-1.,1.}){
                deck(Edge,x+h*2.52-.16,x+h*2.52+.16,0.,264.,Floor+.14,.19);
                deck(Mark,x+h*4.5-.09,x+h*4.5+.09,0.,264.,Floor+.062,.19);
            }
        }
        for(int j=-12;j<12;j++){
            const double u=(j+.5)*11.;
            // Recess the bed below the continuous finished tread.
            deck(HardSteel,-159.9,-130.,u,10.996,Gallery+.017,.13);
            for(double x:{-157.7,-132.6}){
                post(Edge,x,u,Floor-4.,17.,1.25,1.85);
                deck(Edge,x-.26,x+.26,u,8.62,Gallery+.024,.08);
            }
            post(HardSteel,-128.,u-4.9,Floor-9.,Gallery-.48,1.56,1.24);
            hull(HardSteel,V3(-160.,u,Gallery-1.2),V3(-126.9,u,Gallery-1.2),Y,1.81,1.84,1.81,1.84);
        }
        for(int id=-1;id<=1;id++)linkDeck(socket(id).Y);
    }
    void warehouse(int id){
        const V3 b=socket(id);
        auto p=[&](double x,double y=0.,double z=6.){return b+V3(x,y,z);};
        auto ring=[&](double d,double w,double h,double k){return ribbon(p(d),Y,Z,w,h,k);};
        {
            auto a=ring(-49.,39.,25.,5.),q=ring(47.,39.,25.,5.);
            join(HardSteel,a,q,p(-49.),true);
            // Rear closure is the real pair of doors at -47.65. No
            // blind cap in the interchange when those doors withdraw.
            for(int k=0;k<10;k++)for(double h:{-1.,1.}){
                const double x=k*9.5-40.;
                panel(Edge,p(x,h*18.,6.),X,Z,-Y*h,1.2,18.,1.6,.32,.21);
                panel(k%3==0?Lamp:Edge,p(x,h*17.7,10.),X,Z,-Y*h,3.6,1.27,.56,.2,.08);
            }
            panel(Primer,p(-.4,0.,-1.65),X,Y,Z,94.,36.,1.8,.71);
            for(double h:{-1.,1.})panel(Mark,p(-.4,h*8.,-1.63),X,Y,Z,92.,.41,.04,.05);
        }
    }
    void slip(int id){
        // The throat itself is level. Above and below it, the eyebrows sweep
        // directly into the common sill and parapet on either side.
        auto origin=socket(id);
        auto station=[&](double y,double z,double x){
            return origin+V3(x,y,6.+z);
        };
        auto ring=[&](double x,double w,double h,double k){
            return ribbon(station(0.,0.,x),Y,Z,w,h,k);};
        auto shell=ring(-55.,63.,43.,6.);
        auto outer=ring(18.,64.,42.,7.);
        join(HardSteel,shell,outer,station(0.,0.,-55.));
        auto edge=ring(46.,59.,37.,6.);
        join(Edge,outer,edge,station(0.,0.,18.));
        // The rolled foot of the GateCasting ends 190 cm beyond its hem.
        // Offset the corner lines by their normals, not by a uniform-radius
        // octagon. Match both ground-plane returns even on the back piers.
        constexpr double d=190.,w=491.,h=710.,low=.45*w,base=199.;
        auto intersection=[&](double m,double n){
            return d*(FMath::Sqrt(m*m+n*n)-n)/m;};
        const double topU=1807.+intersection(h,w),topZ=1424.+intersection(w,h);
        const double bottomU=2298.-low+intersection(base,low);
        const double bottomZ=-97.6-intersection(low,base);
        Loop rim;
        for(int i=0;i<8;i++){
            double side=(i>0&&i<5)?1.:-1.;
            double y=i==0||i==1?bottomU:i==4||i==5?topU:2488.;
            double z=i==0||i==1?-486.6:i==4||i==5?2324.:i==2||i==7?bottomZ:topZ;
            rim.Add(origin*100.+V3(5026.,side*y,z));
        }
        const auto edgepoint=[&](int i){
            const double yh=(i>0&&i<5)?1.:-1.,up=(i>=3&&i<=6)?1.:-1.;
            const bool flat=(i==0||i==1||i==4||i==5);
            return sweep(Pitch*id+yh*(flat?22.:33.),-4.2,(flat?23.1:12.1)*up)*100.;
        };
        Loop rim2;
        for(int j=0;j<8;j++)rim2.Add(edgepoint(j));
        join(HardSteel,edge,rim2,station(0.,0.,46.));
        // A rectangular wall course maps both diagonal shoulders into the
        // deck girder above. Continue each bend into the adjoining pier,
        // without a second moulding or a flat triangle over the joint.
        for(int sign:{-1,1}){
            const int lo=sign>0?2:7,hi=sign>0?3:6;
            auto bed=sweep(Pitch*id+sign*33.,-4.2,-12.1)*100.;
            auto head=sweep(Pitch*id+sign*33.,-4.2,12.1)*100.;
            W.Sections[HardSteel].quad(rim[lo],rim[hi],head,bed,X);
            for(int top:{-1,1}){
                const int lead=top<0?(sign<0?0:1):(sign<0?5:4);
                const auto left=rim[lead],right=rim[top<0?lo:hi];
                auto profile=[&](int k,int row){
                    const double u=k*.5,t=pressT(row);
                    const auto apex=V3(5026.,Pitch*id*100.,left.Z);
                    const auto local=k<3?lerp(apex,left,u):(k==3?right:(top<0?bed:head));
                    const double out=k<=2?11.*k:33.;
                    const auto end=sweep(Pitch*id+sign*out,-4.2,23.1*top)*100.;
                    const auto shoulder=sweep(Pitch*id+sign*(k==3?28.:out),-4.2,17.6*top)*100.;
                    auto line=t<.5?lerp(local,shoulder,2.*t):lerp(shoulder,end,2.*t-1.);
                    return line+X*(463.*knuckleRise(t));
                };
                for(int meridian=1;meridian<=PressN;meridian++){
                    const int mat=meridian<=6?HardSteel:meridian==7?Edge:meridian==12?Primer:Porcelain;
                    auto& surface=W.Sections[mat];
                    auto draw=[&](int a,int b){
                        const auto p=profile(a,meridian-1),q=profile(b,meridian-1);
                        const auto v=profile(b,meridian),w=profile(a,meridian);
                        int first=surface.Normal.Num();
                        // The last two lines converge at the springing.
                        if(b==4&&meridian==PressN){surface.quad(p,q,v,p,X);return;}
                        surface.quad(p,q,v,w,X);
                        if(surface.Normal.Num()!=first+4)return;
                        for(int m=first;m<first+4;++m){
                            const auto x=surface.Vertex[m];
                            const int row=(x.Equals(p,.01)||x.Equals(q,.01))?meridian-1:meridian;
                            const int lane=(x.Equals(p,.01)||x.Equals(w,.01))?a:b;
                            auto lat=profile(b,row)-profile(a,row);
                            auto along=profile(lane,meridian)-profile(lane,meridian-1);
                            const auto normal=(lat^along).GetSafeNormal();
                            if((normal|normal)>.9)surface.Normal[m]=(normal|X)<0.?-normal:normal;
                        }
                    };
                    if(meridian==1){
                        auto a=profile(0,0),b=profile(2,0),m=profile(1,1);
                        surface.quad(a,b,profile(2,1),m,X);
                        surface.quad(a,m,profile(0,1),a,X);
                    }else{draw(0,1);draw(1,2);}
                    draw(2,3);draw(3,4);
                }
            }
        }
    }
    void lightDecks(){
        // Annular race supporting the segmented instruments, independent
        // of their insulated glass. Each bearing reaches the next corner.
        V3 c=optic();
        for(int i=0;i<72;i++){
            const double a=i*UE_PI/36.,b=a+UE_PI/36.;
            auto end=[&](double r){return c+(U*FMath::Cos(r)+V*FMath::Sin(r))*308.-N*33.;};
            hull(HardSteel,end(a),end(b),N,11.,18.,11.,18.);
        }
    }
    void headwork(){
        // Cryogenic support and angular readouts share the receiver's race.
        V3 c=optic();
        for(int i=0;i<72;i++){
            const double a=i*UE_PI/36.,b=a+UE_PI/36.;
            const V3 l=U*FMath::Cos(a)+V*FMath::Sin(a),r=U*FMath::Cos(b)+V*FMath::Sin(b);
            const V3 d=(l+r).GetSafeNormal(),t=N^d;
            // Sensor cassette over a 6.4 metre wide central race with
            // the aperture facing radially outwards.
            const V3 at=c+d*(308.*FMath::Cos(UE_PI/72.)+9.)-N*33.;
            panel(Edge,at,t,N,d,26.62,10.8,1.1,.76,.21);
            panel(Seal,at+d*.58,t,N,d,25.4,8.5,.44,.44,.14);
            for(int k=0;k<3;k++){
                const V3 p=at+d*.81+t*((k-1.)*8.4);
                panel(Glass,p,t,N,d,8.1,7.3,.41,.42,.09);
            }
        }
    }
    void terminal(){
        // These are full-height webs, not objects standing on the floor.
        // Both vertical edges and both ends use the exact landing vertices.
        for(int bay=-1;bay<=1;bay++)for(int d:{-1,1}){
            const double inner=Pitch*bay+33.*d;
            for(int j=0;j<Flutes;++j){
                auto face=[&](double a,double b,int mat){
                    auto& group=W.Sections[mat];
                    const int begin=group.Normal.Num();
                    auto p=[&](int u,double v){return jamb(inner,d,u,v);};
                    quad(mat,p(j,a),p(j+1,a),p(j+1,b),p(j,b),X);
                    for(int v=begin;v<group.Normal.Num();v++){
                        auto pt=group.Vertex[v]*.01;
                        const int k=FMath::Abs(pt.Y-p(j,a).Y)<.0001?j:j+1;
                        const double z=pt.Z-6.;
                        const auto along=p(k,b)-p(k,a);
                        auto lat=p(FMath::Min(int(Flutes),k+1),z)-p(FMath::Max(0,k-1),z);
                        if(k==0||k==Flutes)lat=Y;
                        const auto n=(lat^along).GetSafeNormal();
                        if((n|n)>.9)group.Normal[v]=(n|X)<0.?-n:n;
                    }
                };
                face(-12.1,12.1,j<4?HardSteel:courseFinish(j));
                for(int sign:{-1,1})for(int row=0;row<PressN;row++)
                    face(sign*(12.1+11.*pressT(row)),sign*(12.1+11.*pressT(row+1)),j<4?(row<6?HardSteel:row==6?Edge:row<11?Porcelain:Primer):courseFinish(j));

            }
        }
    }
    void instrument(){bow();mainLine();lightDecks();headwork();}
    void concourse(){spine();transfer();terminal();for(int i=-1;i<=1;i++)slip(i);}
    void port(int active){concourse();for(int i=-1;i<=1;i++)if(i!=active)warehouse(i);}
};
