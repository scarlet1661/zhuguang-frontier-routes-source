// Haven | orbital yard. Rigid terminal and shipyard in ship axes (metres).
struct Crown : Keel {
    explicit Crown(Metal& m):Keel(m){
        // Carry the existing suspended three-car shuttle directly under
        // the occupied gangway; datum shared with HighLine::at().
        const double a=8.5*tau()/12.;
        A=-X*FMath::Cos(a)-Y*FMath::Sin(a);
        B=X*FMath::Sin(a)-Y*FMath::Cos(a);V=Z;
        O={-78.,-79.,82.};
    }
    // The port is a modular pressure hub with four integral
    // pressure galleries. Keep the same axes for all twelve chambers.
    static constexpr int Works=4;
    const V3 Axial{0.,0.,1.};
    const V3 CentreLine{-326.,-88.,6.};
    V3 web(double a)const{return X*FMath::Cos(a)-Y*FMath::Sin(a);}
    V3 endNormal(double a)const{return -Y*FMath::Cos(a)-X*FMath::Sin(a);}
    V3 spin(V3 q,double a)const{
        return web(a)*q.X-endNormal(a)*q.Y+Z*q.Z;
    }
    V3 orbit(V3 point,double a)const{return CentreLine+spin(point-CentreLine,a);}
    V3 shipway(double a,double r,double t)const{return CentreLine+web(a)*r+Z*t;}
    // INSERT TERMINAL STACK
    // A quay runs on bulkheads, not stacked free objects. Use one C1
    // stringer for all deck edges. Each side has an inset service slot and
    // a passenger gallery below the insulating roof.
    struct FloorCut{double x,y,z,half,roof;};
    struct Land{double y,z;int face;};
    static double cat(double a,double b,double c,double d,double t){
        const double v=(c-a)*.5,w=(d-b)*.5;
        return b+t*(v+t*(3.*(c-b)-2.*v-w+t*(2.*(b-c)+v+w)));
    }
    void covered(std::initializer_list<FloorCut> table,int pieces,int kind){
        const int n=int(table.size())-1;
        const auto rails=table.begin();
        auto at=[&](double u,double y,double z){
            const double k=u*n/pieces;
            const int i=FMath::Min(n-1,FMath::Max(0,int(k)));
            auto v=[&](double FloorCut::*member){
                const double p=rails[i].*member,q=rails[i+1].*member;
                return cat(i==0?2.*p-q:rails[i-1].*member,p,q,i>=n-1?2.*q-p:rails[i+2].*member,k-i);};
            const double x=v(&FloorCut::x);
            // Horizontal bearing pads of the terminal sit at +69 exactly.
            const double fade=FMath::Min(1.,FMath::Max(0.,(x+16.)/30.));
            const double sill=13.*(1.-fade)+v(&FloorCut::roof)*fade;
            return V3(x,v(&FloorCut::y)+y*v(&FloorCut::half),v(&FloorCut::z)+z*(z<0.?sill:v(&FloorCut::roof)));
        };
        constexpr Land edge[]={{0.,-1.,HardSteel},{.55,-1.,Edge},{.75,-.86,Primer},{.93,-.61,HardSteel},
            {.93,-.48,Edge},{.85,-.40,Seal},{.85,-.25,Edge},{.955,-.19,HardSteel},
            {.955,.24,Edge},{1.,.29,Primer},{1.,.38,Edge},{.934,.42,Glass},
            {.934,.58,HardSteel},{1.,.625,Porcelain},{.97,.72,Primer},{.78,.93,Edge},
            {.61,1.,HardSteel},{.43,1.,Primer},{0.,1.,Primer}};
        constexpr int last=18;
        for(double side:{-1.,1.}){
            auto p=[&](double u,int k){return at(u,side*edge[k].y,edge[k].z);};
            for(int j=0;j<pieces;j++){
                for(int m=0;m<last;m++){
                    auto row=[&](double a,double b,int paint){
                        auto g=p(a,m),h=p(a,m+1),l=p(b,m),r=p(b,m+1);
                        const V3 guide=((h-g)^(l-g))*side;
                        W.Sections[paint].quad(g*100.,l*100.,r*100.,h*100.,guide);
                    };
                    if(m==11){
                        const int cnt=kind==2?3:4;
                        for(int h=0;h<cnt;h++){
                            const double a=j+double(h)/cnt,b=j+double(h+1)/cnt;
                            row(a,a+.045,HardSteel);
                            const int lit=(j*5+7*h+(side>0.?2:6))%15;
                            row(a+.045,b,lit<10?Glass:lit<13?Frost:Lamp);
                        }
                    }else row(j,j+1,m==14&&j%21==5?Mark:edge[m].face);
                }
                if(j%2)continue;
                // Both inspection covers and solar screen ribs key into
                // the side route, sharing their enclosing station section.
                auto cover=[&](double y,double z,double span,double rise,double lip,int mat){
                    constexpr double q[]={.009,.07,.93,.991};
                    const double v[]={y-.008,y+lip,y+lip,y-.008};
                    const double low=z-rise,top=z+rise;
                    for(int k=0;k<3;k++){
                        const double a=j+q[k]*span,b=j+q[k+1]*span;
                        auto g=at(a,side*v[k],low),h=at(a,side*v[k],top);
                        auto l=at(b,side*v[k+1],low),r=at(b,side*v[k+1],top);
                        W.Sections[k==1?mat:Edge].quad(g*100.,l*100.,r*100.,h*100.,((h-g)^(l-g))*side);
                        const double la=side*(y-.018);
                        for(int lift:{0,1}){
                            const auto t=lift?h:g,s=lift?r:l;
                            const auto e=at(a,la,lift?top:low),f=at(b,la,lift?top:low);
                            W.Sections[lift?Edge:HardSteel].quad(t*100.,s*100.,f*100.,e*100.,lift?Z:-Z);
                        }
                    }
                };
                cover(.955,.025,2.,.189,.036,(j%12==4)?Primer:(j%26==0&&kind==2)?Mark:Porcelain);
                cover(.85,-.326,2.,.035,.059,Edge);
                if(kind!=2)cover(.991,.024,2.,.027,.009,HardSteel);
            }
        }
        for(double cap:{0.,double(pieces)}){
            auto tip=at(cap,0.,0.);
            for(double s:{-1.,1.})for(int i=0;i<last;i++){
                V3 p=at(cap,edge[i].y*s,edge[i].z),q=at(cap,edge[i+1].y*s,edge[i+1].z);
                W.Sections[HardSteel].quad(p*100.,q*100.,tip*100.,p*100.,cap==0.?-X:X);
            }
        }
    }
    // A continuous throat from the warehouse to the carrier fairway.
    // These ramped corridors follow their own supporting cross sections.
    void customs(){
        for(int j=0;j<4;j++){
            auto r=web(j*UE_PI*.5), t=Z^r;
            auto q=[&](double d){return CentreLine+r*d;};
            loft(t,Z,{{q(159.),227.,69.,Primer},{q(212.),264.,68.,Edge},{q(242.),264.,51.,HardSteel}});
        }
    }
    // INSERT ORBITAL YARD
    void commonDecks(){transitDecks();works();supports();}
    void transitDecks(){
        // Closed traveller cover. HighLine below shares the two end stations.
        covered({{-48.,-79.,82.,20.,18.},{10.,-79.,82.,22.,17.},{65.,-79.,82.,18.,14.},
          {145.,-79.,82.,18.,14.},{225.,-79.,82.,18.,14.},{281.,-79.,82.,20.,16.},
          {318.,-79.,82.,24.,19.}},36,2);
        exchange();
    }
    void berthHouse(bool shut=false){
        // Repeat the whole pressure room at the pitch of the service fleet.
        // The original working sill is at X=48. Two enclosed spares get the
        // same rails, hinges, door leaves and jambs as the operating room.
        int begin[9];for(int j=0;j<9;++j)begin[j]=W.Sections[j].Vertex.Num();
        Daybreak block(W); block.terminal();
        for(int bay=-1;bay<=1;bay++){
            block.slip(bay);
            if(shut||bay<1){
                block.warehouse(bay);
                // Steel core of the reserve shutters inside the facing.
                // This skin shares the manual-flight triangle sweep.
                for(double sign:{-1.,1.}){
                    panel(HardSteel,Daybreak::socket(bay)+V3(48.025,sign*6.998,6.32),Y,Z,X,13.996,15.79,.07,.12,.015);
                    panel(HardSteel,Daybreak::socket(bay)+V3(-47.55,sign*6.998,6.32),Y,Z,-X,13.996,15.78,.06,.12,.015);
                }
            }
        }
        // The headwall of a bay has the same formed flange all the way to
        // its neighbour. This rail begins on the EXACT rim of that flange.
        for(double f:{-1.,1.}){
            auto lip=[&](double y,double x,double height){return V3(x,y,6.+height*f);};
            auto plate=[&](V3 p,V3 q,V3 r,V3 t,int m,V3 guide){
                W.Sections[m].quad(p*100.,q*100.,r*100.,t*100.,guide);};
            for(int i=-1;i<=1;i++){
                const double y=Daybreak::Pitch*i;
                for(int e:{-1,1}){
                    for(int k=0;k<Daybreak::Flutes;k++){
                        auto flange=[&](int j){return Daybreak::jamb(y+33.*e,e,j,23.1*f);};
                        auto p=flange(k),q=flange(k+1);
                        plate(p,q,lip(q.Y,52.6,25.6),lip(p.Y,52.6,25.6),Daybreak::courseFinish(k),X+Z*f);
                    }
                    for(double u:{0.,11.,22.}){
                        const double l=y+e*u,r=l+e*11.;
                        plate(lip(l,54.89,23.1),lip(r,54.89,23.1),lip(r,52.6,25.6),lip(l,52.6,25.6),Primer,X+Z*f);
                    }
                }
            }
            struct EdgeLine {double x,z;int m;};
            const EdgeLine hem[]={{52.6,25.6,Edge},{51.9,26.,Seal},{49.,26.,HardSteel},
                {49.,30.7,Edge},{50.,31.,Porcelain},{47.6,32.5,Primer},{33.,35.,Edge},
                {-52.,35.,Primer},{-59.,30.,HardSteel},{-59.,17.,Primer}};
            for(int j=0;j<9;j++){
                auto p=hem[j],q=hem[j+1];
                auto v=V3(q.z-p.z,0.,(p.x-q.x)*f);
                plate(lip(-132.,p.x,p.z),lip(132.,p.x,p.z),lip(132.,q.x,q.z),lip(-132.,q.x,q.z),p.m,v);
            }
            for(int i=-6;i<6;i++){
                const double y=(i+.5)*22.;
                auto socket=[&](int m,double x,double dy,double z,double u,double v,double d){
                    panel(m,lip(y+dy,x,z),Y,Z,X,u,v,d,.23,.06);};
                socket(Seal,49.38,0.,28.27,21.85,4.36,.72);
                if(f<0.){
                    socket(Primer,50.11,0.,28.27,21.42,3.62,.88);
                    socket(Edge,50.27,0.,28.51,17.,1.37,.57);
                }else{
                    socket(Glass,49.61,0.,28.17,20.63,3.42,.45);
                    for(int h=-3;h<=3;h++)socket((h+i+4)%5==0?Glass:i<0?Frost:Lamp,49.67,h*2.88,28.04,2.56,1.9,.16);
                }
            }
            // Structural cheek of the whole terminal. No cut faces under
            // the upper raceway, no hollow overlap between adjacent slips.
            double side=f;
            for(int k=0;k<2;k++){
                double t=k?-1.:1.;
                auto wall=[&](double x,double r,double z){return V3(x,r*side,6.+t*z);};
                for(int j=0;j<=9;j++){
                    EdgeLine p=j?hem[j-1]:EdgeLine{53.62,23.1,Edge};
                    auto q=hem[j];
                    auto end=[&](EdgeLine h){return wall(FMath::Min(38.,h.x),140.,FMath::Min(22.,h.z));};
                    auto a=wall(p.x,132.,p.z),b=wall(q.x,132.,q.z),c=end(q),d=end(p);
                    if((c-d).Size()<.001)plate(a,b,c,a,p.m,Y*side+Z*t);
                    else plate(a,b,c,d,p.m,Y*side+Z*t);
                }
            }
            // Return to the door jamb in two continuous rolled folds.
            auto a=V3(53.62,132.*side,6.),b=V3(38.,134.*side,6.);
            plate(a+Z*23.1,a-Z*23.1,b-Z*22.,b+Z*22.,Edge,Y*side+X);
            panel(HardSteel,b-X*48.5,X,Z,Y*side,97.,44.01,13.,.2);
        }
        backHall(shut);
        // Move every casting including the returns as a rigid assembly.
        // Keeping the occupied slip at its historic address leaves the
        // starboard quarter clear for arrivals from pre-rebuild saves.
        for(int j=0;j<9;++j){
            auto& v=W.Sections[j].Vertex;
            for(int i=begin[j];i<v.Num();++i)v[i].Y-=Daybreak::Pitch*100.;
        }
    }
    void backHall(bool sealed){
        // Rear transfer core; three warehouse leaves face the common rail.
        // The open middle bay is kept completely clear at player height.
        for(double f:{-1.,1.}){
            panel(Primer,V3(-19.,44.*f,6.),X,Z,f*Y,136.,49.,11.,2.);
            panel(HardSteel,V3(-53.,128.*f,6.),X,Z,f*Y,15.,44.,14.,1.);
        }
        if(sealed)panel(Primer,V3(-85.,0.,6.),Y,Z,-X,264.,50.,6.,4.);
        else{
            const double lower=Daybreak::Pitch-17.7,upper=Daybreak::Pitch+17.7;
            auto wall=[&](double a,double b,double bottom,double top){
                panel(Primer,V3(-85.,.5*(a+b),.5*(bottom+top)),Y,Z,-X,b-a,top-bottom,6.,.03,.012);
            };
            wall(-132.,lower,-19.,31.);wall(upper,132.,-19.,31.);
            wall(lower,upper,-19.,-2.64);wall(lower,upper,16.6,31.);
        }
        for(double f:{-1.,1.})panel(Edge,V3(-66.,0.,6.+25.*f),X,Y,Z*f,38.,264.,6.,1.);
    }
    void headstock(bool){
        // The porch of the suspended line is outside the terminal.
        // Closed stairs between the two floor heights straddle its track.
        hull(Primer,V3(-48.,-79.,66.2),V3(-12.,-79.,66.2),Y,14.,4.4,14.,4.4,.04);
        for(double s:{-1.,1.}){
            const auto a=V3(23.5,-79.+s*11.,54.6);
            const auto b=V3(44.2,a.Y,50.2);
            hull(Seal,a,b,Y,7.4,6.8,7.3,7.8,.21);
            hull(Primer,a+Z*3.3,b+Z*3.8,Y,8.,1.65,8.,1.6);
            for(int i=0;i<7;++i){
                auto q=a+(b-a)*((i+.5)/7.);
                auto v=(b-a).GetSafeNormal();
                for(double f:{-1.,1.})
                    panel(i==2||i==3?Frost:Glass,q+Y*(3.78*f),v,v^Y,Y*f,2.77,3.,.44,.25,.07);
            }
        }
    }
    void reserve(){
        berthHouse(true);
        for(int bay=-2;bay<=0;bay++){
            auto p=V3(-13.,Daybreak::Pitch*bay,41.);
            panel(Primer,p+Z*5.,X,Y,Z,75.,79.,6.,7.,2.9);
            for(double s:{-1.,1.}){
                auto e=p+Y*(s*25.)+Z*4.;
                hull(Edge,e-X*28.,e+X*28.,Y,16.,9.,16.,9.);
                panel(HardSteel,e+Z*4.6,X,Y,Z,51.,10.,3.,1.57,.78);
                for(int i=-5;i<=5;++i)hull(Primer,e+X*(i*4.35)+Y*4.5+Z*4.8,
                   e+X*(i*4.35)-Y*4.5+Z*4.8,X,3.3,1.7,3.3,1.7);
            }
        }
    }
    void build(){customs();station();commonDecks();berthHouse();}
};
