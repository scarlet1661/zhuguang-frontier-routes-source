// A harbour cut into one continuous load path. A single radius, clocking datum
// and pressurised deck section define the docking zone, transit line and civic core.
struct Keel : OrbitPier {
    struct Step {double r,z;int mat;};
    V3 A,B,V,O;
    explicit Keel(Metal& m):OrbitPier(m),A(X),B(Y),V(Z),O(0.,0.,0.){}
    V3 radial(double angle)const{return B*FMath::Sin(angle)-A*FMath::Cos(angle);}
    V3 tangent(double angle)const{return B*FMath::Cos(angle)+A*FMath::Sin(angle);}
    V3 pos(double a,double r,double z)const{return O+radial(a)*r+V*z;}
    double tau()const{return UE_PI*2.;}
    void ring(std::initializer_list<Step> p,int n=192){
        sweep(p,0.,tau(),n,false);
    }
    void sweep(std::initializer_list<Step> p,double a,double b,int n,bool caps=true){
        double area=0.;
        if(p.size()>2)for(auto k=p.begin();k+1!=p.end();++k)area+=k->r*(k+1)->z-k->z*(k+1)->r;
        const double winding=area<0.?-1.:1.;
        for(int i=0;i<n;i++){
            double t=a+(b-a)*i/n,e=a+(b-a)*(i+1)/n;
            V3 r=radial((t+e)*.5);
            const Step* k=p.begin();
            for(const auto& j:p){
                if(&j==k)continue;
                V3 N=r*(j.z-k->z)+V*(k->r-j.r);
                W.Sections[k->mat].quad(pos(t,k->r,k->z)*100.,pos(e,k->r,k->z)*100.,
                    pos(e,j.r,j.z)*100.,pos(t,j.r,j.z)*100.,N*winding);
                k=&j;
            }
        }
        if(caps)for(double z:{a,b}){
            Loop l;
            for(auto k=p.begin();k+1!=p.end();k++)l.Add(pos(z,k->r,k->z)*100.);
            W.Sections[HardSteel].cap(l,tangent(z)*(z==a?-1.:1.),V);
        }
    }
    // Long castings have different sections at their webs, springers and soles.
    // Each section stays in the shipyard datum so branches can share a bulkhead.
    struct Frame { V3 center; double w,h; int mat; double cham=.19; };
    void loft(V3 u,V3 v,std::initializer_list<Frame> p){
        const Frame* k=p.begin();
        auto outline=[&](const Frame& j){return ribbon(j.center,u,v,j.w,j.h,j.cham*FMath::Min(j.w,j.h));};
        auto last=outline(*k);
        V3 N=(u^v).GetSafeNormal();
        if((N|((k+1)->center-k->center))<0.)N=-N;
        W.Sections[k->mat].cap(last,-N,u);
        for(const auto& j:p){
            if(&j==k)continue;
            auto cur=outline(j);
            join(k->mat,last,cur,k->center);
            k=&j;last=cur;
        }
        W.Sections[k->mat].cap(last,N,u);
    }
    // Flush window ribbons and ribs are part of the curved deck, never chords.
    void strip(int mat,double r,double z,double h,double a,double b,int n){
        if(a>b)h=-h;
        sweep({{r,z-h*.5,mat},{r,z+h*.5,mat}},a,b,n,false);
    }
    void flange(int mat,double r,double z,double r2,double z2,double a,double b,int n){
        sweep({{r,z,mat},{r2,z2,mat}},a,b,n,false);
    }
    void belt(int mat,double r,double z,double w,double h,double a,double b,int n,bool caps=true){
        sweep({{r-w*.5,z-h*.5,HardSteel},{r+w*.5,z-h*.5,mat},{r+w*.5,z+h*.5,mat},{r-w*.5,z+h*.5,Edge},{r-w*.5,z-h*.5,Edge}},a,b,n,caps);
    }
    // A load corridor always has an arrival/departure clearance of 68 m
    // once past the pressure gate. The commercial side is on its own saddle.
    void headstock(bool relay){
        const double top=41.;
        for(double s:{-1.,1.}){
            auto p=[&](double x,double y,double h){return V3(x,y*s,h);};
            // Jambs carry the roof and act as cable wells.
            loft(X,Y,{{p(9.,35.,-17.),68.,17.,HardSteel},{p(4.,35.,-8.),75.,19.,Edge},
                 {p(1.,33.,-1.),78.,15.,Primer},{p(1.,34.,24.),85.,15.,HardSteel},
                 {p(1.,32.,29.),85.,19.,Edge},{p(5.,26.,34.),72.,19.,Primer}});
            auto c=p(37.,41.,6.);
            loft(Y,Z,{{c-X*10.,14.,36.,Edge},{c+X*8.,13.,36.,Primer},
               {c+X*15.,6.,31.,HardSteel},{c+X*17.,6.,26.,Edge}});
            for(int k:{0,1}){
                auto o=p(54.1,41.,k?-1.:12.6);
                panel(Seal,o,Y,Z,X,4.9,10.7,2.,.5);
                panel(Primer,o+X*.43,Y,Z,X,4.4,9.8,.75,.46);
                for(int j=0;j<4;j++){
                    auto q=o+Z*(j*2.13-3.05)+X*.65;
                    panel(k&&j==0?Mark:HardSteel,q,Y,Z,X,3.68,1.85,.6,.36);
                    panel(j==0&&!k?Frost:j==1&&!k?Lamp:Edge,q+X*.22,Y,Z,X,2.69,.55,.43,.21,.03);
                }
            }
            // The roof and floor use the same folded flashing, but the arch
            // over the left and right stairs is not an inverted copy of the deck.
            for(int z:{-1,1}){
                const auto q=p(39.,33.,z>0?29.9:-16.);
                const auto r=p(41.,26.,z>0?35.6:-18.);
                hull(Edge,q,r,X,5.,6.,5.,4.,.22);
                hull(Primer,p(39.,26.,z>0?31.:-16.),p(43.,36.,z>0?25.:-9.),X,6.,6.,4.,3.,.21);
                hull(HardSteel,q,r+Z*(z*3.),X,3.,4.,4.,7.);
            }
        }
        // Upper control gallery and vacuum buffer behind the brow.
        loft(Y,Z,{{V3(-15.,0.,top+4.),77.,24.,HardSteel},{V3(31.,0.,top+3.),76.,20.,Primer},
                {V3(51.,0.,top+3.),71.,11.,Edge},{V3(57.,0.,top+3.),65.,10.,HardSteel}});
        auto p=[&](double x,double z,double w,double h,int m){
            panel(m,V3(x,0.,z),Y,Z,X,w,h,3.5,FMath::Min(w,h)*.26,.16);
        };
        p(55.,top+7.,72.,2.7,Primer);
        p(56.42,top+7.,68.,1.46,relay?Mark:Porcelain);
        p(56.7,top+3.,64.,6.1,Seal);
        for(int i=-13;i<=13;++i){
            V3 c(57.25,2.29*i,top+2.55);
            panel(HardSteel,c,Y,Z,X,2.24,5.7,1.7,.35,.12);
            panel(Glass,c+X*.21,Y,Z,X,1.85,3.6,.54,.19,0.);
            if(i%3)panel(i%2==0?Frost:Lamp,c+X*.24+Z*.55,Y,Z,X,1.64,.78,.27,.14,0.);
            if(i%6==0)panel(Edge,c+X*.58,Y,Z,X,.55,7.18,1.21,.22,.066);
        }
        p(57.8,top-.43,62.,1.24,Edge);
        p(56.8,top-2.8,60.,2.9,HardSteel);
        for(int i=-5;i<=5;i++){
            const auto p0=V3(54.9,i*5.,top-2.6);
            hull(i?Primer:Mark,p0,p0+X*3.89,Y,4.93,3.,4.55,2.6);
        }
        // Two overhung beams run back into the port along the side not across the lane.
        for(double sign:{-1.,1.}){
            auto C=V3(0,sign*31.,41.);
            hull(HardSteel,C-X*31.,C+X*17.,Y,11.,19.,9.,16.);
            hull(Edge,C+X*17.,C+X*54.,Y,9.,16.,7.,11.);
            for(int j=0;j<6;j++){
                auto base=C+X*(28.+j*4.55);
                hull(Edge,base,base+Z*11.,Y,7.9,4.5,7.1,3.9);
            }
        }
    }
    // Partitioned view deck, built outward from the pressure-shell datum.
    void galleryLine(V3 start,V3 end,V3 up,double height,int count,int section){
        const V3 across=(end-start).GetSafeNormal();
        up=perp(across,up);
        const V3 out=(across^up).GetSafeNormal(),mid=(start+end)*.5;
        double width=V3::Distance(start,end),pitch=width/count;
        panel(Seal,mid+out*.35,across,up,out,width,height,3.,.35,.06);
        for(double t:{-1.,1.})hull(Edge,start+up*(t*height*.48),end+up*(t*height*.48),out,2.,.84,2.,.84,.22);
        for(int i=0;i<count;i++){
            V3 center=start+across*((i+.5)*pitch)+out*.46;
            int seed=(i*39+section*73)%19;
            panel(Glass,center,across,up,out,pitch*.89,height*.71,1.4,.35,.043);
            if(seed<11){
                panel(seed>5?Frost:Lamp,center+up*(.134*height)+out*.093,across,up,out,pitch*.79,height*.22,.83,.24,.013);
                panel(seed==0?Frost:Primer,center-up*(.21*height)+out*.1,across,up,out,pitch*.64,height*.094,.51,.077,0.);
            }
            if((i+section)%5==0)hull(Primer,center-up*(height*.54),center+up*(height*.57),out,1.4,.77,1.7,.71);
        }
    }
};
