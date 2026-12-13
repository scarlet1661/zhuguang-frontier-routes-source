// Pressure hall sections are specified in metres, in the same local frame
// as the switch rail. Keep Y 24..31 clear at the freight transfer trunk.
struct DockJacket:OrbitPier{
    explicit DockJacket(Metal& m):OrbitPier(m){}
    const V3 ctr{0,0,7.65};
    Loop rib(double x,double increase){
        Loop p;
        auto add=[&](double y,double z,double a,double b){
            p.Add(V3(x,y+increase*a,z+increase*b)*100.);
        };
        add(-18.5,23.87,-.42,1.);add(18.5,23.87,.42,1.);
        add(25.73,18.14,1.,.51);add(25.73,-3.12,1.,-.33);
        add(20.07,-6.52,.41,-1.);add(-20.07,-6.52,-.41,-1.);
        add(-25.73,-3.12,-1.,-.33);add(-25.73,18.14,-1.,.51);
        return p;
    }
    void collar(double x,double w,double out){
        // Unequal flanges welded to the web of each ring. The outboard edge of the
        // bottom presses into the plate surrounding both coolant channels.
        auto h=rib(x-w*.51,-.68);
        auto walk=[&](double off,double y,int m,int dir){
            auto t=rib(x+off*w,y);
            if(dir)band(m,h,t,X*dir);
            else join(m,h,t,ctr+X*x);
            h=t;
        };
        walk(-.51,1.1,Primer,-1);
        walk(-.32,1.34,Edge,0);
        walk(-.32,1.75,HardSteel,-1);
        walk(-.20,1.77,HardSteel,0);
        walk(-.20,out,HardSteel,-1);
        walk(-.27,out,Edge,0);
        walk(-.27,out+.25,Edge,-1);
        walk(.31,out+.25,Primer,0);
        walk(.31,out,Edge,1);
        walk(.18,out,Edge,0);
        walk(.18,1.75,HardSteel,1);
        walk(.43,1.75,HardSteel,0);
        walk(.43,1.26,Edge,1);
        walk(.53,.87,Primer,0);
        walk(.53,-.68,Primer,1);
    }
    void deck(double l,double r,int slot){
        auto A=rib(l,.0),B=rib(r,.0);
        for(int i=0;i<8;i++){
            int j=(i+1)%8;
            if(i==2&&slot==2){
                for(double t:{-1.,1.}){
                    double x=t>0.?r:l;
                    W.Sections[HardSteel].quad(V3(t*351.,2573.,-312.),V3(x*100.,2573.,-312.),V3(x*100.,2573.,1814.),V3(t*351.,2573.,1814.),Y);
                }
                W.Sections[HardSteel].quad(V3(-351.,2573.,507.),V3(351.,2573.,507.),V3(351.,2573.,1814.),V3(-351.,2573.,1814.),Y);
            }else{
                W.Sections[HardSteel].quad(A[i],A[j],B[j],B[i],(A[i]+A[j])*.5-(ctr+X*l)*100.);
            }
        }
        // Each plank lies in the plane of the fold, not in a common box.
        for(int i=0;i<8;i++){
            int next=(i+1)%8;
            V3 a=A[i]*.01,b=A[next]*.01;
            V3 t=(b-a).GetSafeNormal();
            V3 n=X^t;
            if((n|(a-ctr))<0.)n=-n;
            double span=(a-b).Size();
            const int strips=i==0?8:i==4?6:i==2||i==6?5:2;
            double cw=span/strips,w=(r-l)/4.;
            for(int j=0;j<strips;j++){
                V3 datum=a+t*cw*(j+.5);
                int col=(i%2==1||i==0)?Primer:HardSteel;
                if(i==2&&slot==2&&j>=3)continue;
                for(int f=0;f<4;f++){
                    double h=col==HardSteel?.18:.28;
                    auto o=datum+X*w*(f+.5)+n*h;
                    panel(col,o,X,t,n,w-.05,cw-.056,h+.17,.052,.033);
                }
            }
            if(i==2||i==6){
                V3 power=a+t*cw*.94;
                for(int j:{0,1}){
                    V3 u=power+t*(.63*j)+n*.54;
                    spun(j?Primer:Edge,u,u+X*(r-l),.24,.24,10);
                    spun(HardSteel,u+X*2.06,u+X*2.40,.332,.332,10);
                }
                for(int j:{0,1,2,3}){
                    V3 q=power+X*w*(j+.28)+t*.31+n;
                    panel(Edge,q,X,t,n,.28,1.38,1.14,.064,.035);
                    panel(HardSteel,q+n*.095,X,t,n,.16,1.21,.21,.035,.013);
                }
            }
        }
        // Three clear pedestrian deck levels, continuous around the corner.
        // In the two centre spans the freight airlock occupies the lower decks.
        for(int hand:{1,-1}){
            V3 n=Y*hand;
            for(int k=0;k<3;k++){
                if(hand>0&&k==0&&(slot==2||slot==3))continue;
                double elev=4.41+k*3.36;
                V3 u=V3(l,0.,elev)+n*26.21;
                double len=r-l;
                panel(Seal,u+X*len*.5,X,Z,n,len,2.66,.51,.15);
                for(int i=0;i<10;i++){
                    double p0=(i+.5)*len*.1;
                    auto mid=u+X*p0+n*.083;
                    panel((slot==4&&k==1)?Primer:Glass,mid,X,Z,n,len*.1-.09,1.76,.164,.062,.02);
                    if((i+2*slot+3*k)%5==0)
                        panel(k==2?Lamp:Frost,mid+Z*.67+n*.067,X,Z,n,len*.1-.35,.083,.08,.01,.01);
                    if(i%3==1)
                        panel(Edge,mid+X*(len*.05)+n*.185,X,Z,n,.17,2.37,.36,.02);
                }
                panel(Primer,u+Z*1.21+X*len*.5+n*.51,X,Z,n,len,.27,1.32,.036);
            }
        }
    }

    // Longitudinal lower and upper beams; taper the upper chords into
    // the bearing at the root of the transfer arcade. Neither crosses the pier.
    void longerons(int side){
        V3 u=Y*side;
        V3 dock=Z*14.31+u*28.73;
        for(int i=0;i<2;i++){
            V3 a=i?dock:Z*(-5.43)+u*24.02;
            auto start=a-X*46.68, end=a+X*42.8;
            hull(HardSteel,start,end,Z,3.88,4.74,4.10,6.1,.17);
            for(double d:{-1.,1.}){
                auto edge=a+Z*(d*1.93)+u*2.4;
                hull(Edge,edge-X*46.,edge+X*43.+u*.51,Z,.38,1.08,.41,1.09,.15);
            }
            for(int j=0;j<18;j++){
                auto q=a+X*(-44.5+5.*j)+u*(2.52+.04*j);
                panel(Primer,q,X,Z,u,4.93,2.86,.49,.27,.09);
                if(j%6==4){
                    panel(HardSteel,q+u*.2,X,Z,u,2.65,.87,.47,.1);
                    panel(Mark,q+u*.21,X,Z,u,2.29,.24,.17,.03);
                }
            }
            V3 root=a-X*24.;
            V3 p=i?V3(-11.,-50.,18.):V3(-11.,-53.,-9.);
            if(side>0)p=i?V3(-7.,49.,10.):V3(-6.,51.,-7.);
            hull(HardSteel,root,p,Z,4.1,9.7,5.5,14.2,.21);
            hull(Primer,a+X*21.,p,Z,4.36,7.4,5.8,9.,.17);
            hull(Primer,a-X*43.,p,Z,4.12,4.74,4.36,8.1,.18);
            for(int j:{-1,1}){
                V3 r=p+X*(j*5.)+Z*(i?2.05:-2.05);
                auto tip=a+X*(j*28.-10.)+Z*(i?1.8:-1.8);
                hull(Edge,tip,r,Z,.94,1.34,.86,1.40,.11);
            }
        }
    }
    void hall(){
        constexpr double r[]={-43.74,-29.34,-12.74,6.46,22.67,39.68};
        for(int j=0;j<6;j++){
            double x=r[j],w=(j==5||j==0)?4.6:2.5;
            collar(x,w,(j==5||j==0)?2.92:2.36);
            if(j<5)deck(x,r[j+1],j);
            for(int k:{-1,1}){
                auto u=Y*k;
                const auto h=u*27.91+X*x;
                for(double a:{14.28,-4.76}){
                    // Shear keys on each intersection are paired across the column.
                    const V3 base=h+Z*a;
                    panel(HardSteel,base+u*1.95,X,Z,u,w+1.16,5.57,2.95,.57,.18);
                    for(double d:{1.,-1.}){
                        panel(Primer,base+u*2.31+Z*(d*1.75),X,Z,u,w+.71,1.47,.61,.164);
                        for(double e:{1.,-1.}){
                            V3 f=base+Z*(d*1.75)+X*(e*w*.31)+u*2.28;
                            spun(Edge,f,f+u*.25,.222,.209,8);
                        }
                    }
                    panel(Seal,base+u*2.,X,Z,u,w+.65,1.37,.5,.13);
                    panel(Mark,base+u*2.04,X,Z,u,w-.45,.18,.13,.036);
                }
                V3 ledge=u*27.61+X*x+Z*19.;
                for(int i:{-1,1}){
                    V3 p=ledge+X*(i*.61);
                    hull(HardSteel,p,u*21.+X*(x+i*.61)+Z*24.41,X,.61,.83,.66,1.08);
                }
            }
        }
        for(int k:{-1,1})longerons(k);
    }
};
