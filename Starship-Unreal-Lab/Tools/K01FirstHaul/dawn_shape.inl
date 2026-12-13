// A harbour cut into one continuous load path. A single radius, clocking datum
// and pressurised deck section define the docking zone, transit line and civic core.
struct DawnShape : OrbitPier {
    struct Step {double r,z;int mat;};
    V3 A,B,V,O;
    int mode=0;
    explicit DawnShape(Metal& s,int alt=0):OrbitPier(s),mode(alt){
        double pitch=mode==1?.245:mode==2?.142:.181;
        A=X*FMath::Cos(pitch)+Z*FMath::Sin(pitch);
        B=Y;V=A^B;
        O=A*354.+V*(mode==1?29.:mode==2?51.:26.);
    }
    V3 radial(double angle)const{return B*FMath::Sin(angle)-A*FMath::Cos(angle);}
    V3 tangent(double angle)const{return B*FMath::Cos(angle)+A*FMath::Sin(angle);}
    V3 pos(double a,double r,double z)const{return O+radial(a)*r+V*z;}
    double tau()const{return UE_PI*2.;}
    void ring(std::initializer_list<Step> p,int n=192){
        sweep(p,0.,tau(),n,false);
    }
    void sweep(std::initializer_list<Step> p,double a,double b,int n,bool caps=true){
        for(int i=0;i<n;i++){
            double t=a+(b-a)*i/n,e=a+(b-a)*(i+1)/n;
            V3 r=radial((t+e)*.5);
            const Step* k=p.begin();
            for(const auto& j:p){
                if(&j==k)continue;
                V3 N=r*(j.z-k->z)+V*(k->r-j.r);
                W.Sections[k->mat].quad(pos(t,k->r,k->z)*100.,pos(e,k->r,k->z)*100.,
                    pos(e,j.r,j.z)*100.,pos(t,j.r,j.z)*100.,N);
                k=&j;
            }
        }
        if(caps)for(double z:{a,b}){
            Loop l;
            for(auto k=p.begin();k+1!=p.end();k++)l.Add(pos(z,k->r,k->z)*100.);
            W.Sections[HardSteel].cap(l,tangent(z)*(z==a?-1.:1.),V);
        }
    }
    // The pressure wall carries both occupied levels in one folded shell.
    void capitals(){
        ring({{43.,-54.,Edge},{66.,-44.,HardSteel},{69.,-28.,Edge},{86.,-18.,Primer},{86.,-8.,Seal},
              {83.,14.,Primer},{74.,32.,Primer},{56.,36.,HardSteel},{33.,32.,HardSteel},{33.,-50.,Edge},{43.,-54.,Edge}},108);
        ring({{10.,-57.,Edge},{36.,-57.,Primer},{46.,-49.,HardSteel},{48.,48.,Primer},{42.,54.,HardSteel},
              {41.,57.,Edge},{34.,62.,Seal},{27.,65.,Primer},{22.,93.,Primer},{16.,113.,Edge},{10.,113.,Seal},{10.,-57.,Edge}},96);
        ring({{41.,43.,HardSteel},{62.,44.,Edge},{68.,51.,Primer},{68.,56.,Seal},
              {63.,58.,Glass},{60.,68.,Porcelain},{49.,72.,Edge},{31.,72.,Seal},{31.,55.,Seal},{41.,43.,HardSteel}},96);
        ring({{16.,105.,Edge},{25.,107.,Porcelain},{28.,112.,Seal},{24.,116.,Glass},
            {23.,122.,Edge},{14.,124.,Primer},{15.,152.,Edge},{7.,158.,Seal},{7.,104.,Seal},{16.,105.,Edge}},64);
        if(mode==1){
            ring({{48.,-49.,Edge},{59.,-45.,Edge},{60.,64.,Edge},{69.,78.,Primer},{76.,88.,Primer},
                 {76.,98.,HardSteel},{54.,109.,Primer},{40.,116.,HardSteel},{34.,132.,Edge},{27.,169.,Edge},
                 {20.,185.,Seal},{12.,189.,HardSteel},{12.,-47.,Edge},{48.,-49.,Edge}},96);
        }
        for(int j=0;j<12;j++){
            double a=tau()*j/12.;
            auto top=pos(a,26.,106.);
            hull(Edge,pos(a,44.,61.),top,tangent(a),9.,13.,3.7,7.);
            if(j%2==0){
                V3 loc=pos(a,12.,140.);
                spun(Primer,loc,loc+V*35.,1.6,1.,9);
                spun(Frost,loc+V*35.,loc+V*36.46,1.,.61,8);
            }
        }
    }
    void rim(){
        ring({{297.,-1.,Edge},{315.,-4.,Primer},{352.,-4.,HardSteel},{353.,-10.,Edge},{391.,-10.,Primer},
            {403.,-2.,Seal},{403.,8.,Primer},{410.,12.,Porcelain},{410.,19.,Primer},{406.,22.,Seal},
            {404.,30.,Edge},{394.,37.,Primer},{386.,41.,Edge},{364.,41.,Primer},{361.,37.,HardSteel},
            {342.,37.,Edge},{334.,41.,Porcelain},{312.,40.,Edge},{303.,34.,Primer},{298.,26.,Seal},
            {298.,23.,Glass},{300.,22.,Glass},{300.,12.,HardSteel},{296.,10.,Primer},{296.,3.,Edge},{297.,-1.,Edge}});
        for(int j=0;j<16;j++){
            const double a=tau()*j/16.,m=tau()/32.;
            // Each wedge has exactly the same empty pressure lock as the player's.
            const double cut=(j==0?.142:.078);
            auto casing=[&](double lo,double hi,int n){
                sweep({{305.,-55.,Edge},{317.,-62.,HardSteel},{353.,-62.,Edge},{385.,-56.,Primer},
                  {399.,-45.,Edge},{399.,-10.,HardSteel},{387.,-1.,HardSteel},{314.,-1.,Primer},
                  {305.,-9.,Primer},{305.,-55.,Edge}},lo,hi,n);
            };
            casing(a-m,a-cut,j==0?2:4);
            casing(a+cut,a+m,j==0?2:4);
            sweep({{305.,-55.,Edge},{317.,-62.,HardSteel},{353.,-62.,Edge},{385.,-56.,Primer},
                  {379.,-52.,HardSteel},{308.,-52.,HardSteel},{305.,-55.,Edge}},a-cut,a+cut,j==0?8:5);
            sweep({{379.,-54.,Edge},{386.,-56.,Primer},{399.,-45.,Edge},{399.,-10.,HardSteel},
                   {388.,-3.,HardSteel},{379.,-3.,HardSteel},{379.,-54.,Edge}},a-cut,a+cut,j==0?9:5);
            sweep({{298.,-9.,Edge},{308.,-11.,Primer},{379.,-11.,HardSteel},{379.,1.,HardSteel},
                   {307.,4.,Primer},{298.,1.,Edge},{298.,-9.,Edge}},a-cut,a+cut,j==0?8:5);
            if(j>0){
                V3 N=-radial(a),U=tangent(a),C=pos(a,323.,-32.);
                panel(Seal,C,U,V,N,41.,34.,1.2,5.,.3);
                panel(Edge,C+N*1.3,U,V,N,36.,26.,2.,4.,.2);
                panel(j%3==1?Seal:HardSteel,C+N*1.6,U,V,N,32.,22.,.8,3.,.12);
                panel(Lamp,C+V*14.71+N*2.,U,V,N,16.,1.5,3.,.22);
            }
        }
    }
    void arm(double a,double height=0.,int j=0){
        auto q=[&](double r,double z){return pos(a,r,z+height);};
        V3 T=tangent(a);
        hull(Primer,q(52.,8.),q(112.,8.),T,57.,41.,46.,28.);
        hull(HardSteel,q(108.,8.),q(283.,8.),T,36.,24.,38.,30.);
        hull(Primer,q(251.,7.),q(319.,8.),T,40.,26.,76.,51.);
        for(double d:{-1.,1.}){
            hull(Edge,q(82.,4.)+T*24.*d,q(275.,4.)+T*24.*d,T,7.,18.,7.,19.);
            hull(Porcelain,q(99.,16.)+T*14.*d,q(267.,16.)+T*14.*d,T,6.,7.,7.,10.);
            hull(Primer,q(79.,18.)+T*18.*d,q(142.,18.)+T*18.*d,T,15.,24.,10.,12.);
        }
        for(int i=0;i<6;i++){
            auto c=q(128.+i*23.,4.);
            hull(i==3&&j%2?Mark:Edge,c-radial(a)*2.72,c+radial(a)*2.72,T,57.,34.,57.,34.);
        }
    }
    void catwalk(){
        ring({{250.,4.,HardSteel},{296.,2.,Edge},{296.,21.,HardSteel},{286.,26.,Primer},{284.,49.,Primer},
            {268.,64.,Edge},{244.,79.,HardSteel},{224.,80.,Glass},{214.,75.,Edge},{227.,65.,HardSteel},
            {255.,45.,Primer},{257.,18.,HardSteel},{250.,4.,Edge}});
    }
    void album(){
        rim();capitals();
        int n=mode==1?8:mode==2?3:4;
        for(int i=0;i<n;i++)arm(tau()*(i+.5)/n,0.,i);
        if(mode==1)catwalk();
        if(mode==2){
            ring({{151.,0.,HardSteel},{189.,0.,Edge},{196.,12.,Primer},{192.,21.,Glass},{188.,28.,Porcelain},
                {156.,28.,Primer},{148.,17.,HardSteel},{151.,0.,Edge}});
        }
    }
};
struct ArcOne:DawnShape{explicit ArcOne(Metal&m):DawnShape(m,0){} void build(){album();}};
struct ArcTwo:DawnShape{explicit ArcTwo(Metal&m):DawnShape(m,1){} void build(){album();}};
struct ArcThree:DawnShape{explicit ArcThree(Metal&m):DawnShape(m,2){} void build(){album();}};
