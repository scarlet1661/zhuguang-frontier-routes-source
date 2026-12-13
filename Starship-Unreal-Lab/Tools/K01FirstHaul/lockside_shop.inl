// A replacement for the last gallery bay, not a frontage placed over it.
// The two square shoulders lie between frames 36 and 46 on the same 24 m
// pressure wall. The forward clearway for the moving gantry begins v=4.15.
// Clear floor below the crane; solid sides stay inside the original guard.
struct Lockside : SlipHouse {
    explicit Lockside(Metal& m,double side,int id):SlipHouse(m,side,id){}
    const double Orgin=41.123;
    void column(double k){
        const double x=Orgin+k*4.505;
        front();
        skin(Seal,x,5.44,.506,10.88,.08,3.01,.064,.04);
        skin(HardSteel,x,5.47,.458,10.86,2.936,3.321,.076,.064);
        skin(Edge,x,5.45,.321,9.934,3.272,3.393,.072,.036);
        skin(Seal,x,6.317,.161,6.982,3.354,3.414,.022,.009);
        skin(Primer,x,1.219,.614,2.41,.14,3.36,.132,.071);
        for(double z:{.25,2.24,7.65,9.98}){
            skin(Edge,x,z,.505,.14,3.324,3.418,.018,.012);
            skin(z<1?Lamp:Mark,x,z+.055,.39,.053,3.411,3.443,.006,.005);
        }
        hull(HardSteel,p(x,2.948,8.615),p(x-k*1.439,2.942,10.073),A,.43,.326,.52,.198);
        hull(Edge,p(x,3.168,8.643),p(x-k*1.412,3.165,10.063),A,.082,.136,.088,.139);
    }
    void block(){
        front();
        skin(Seal,Orgin,7.448,9.607,14.91,.013,.204);
        column(1.);column(-1.);
        fold(36.84,45.406,{{.184,.0,HardSteel},{3.16,.0,Seal},{3.335,.244,HardSteel},
            {3.335,.737,Primer},{3.18,.86,Edge},{.165,.86,Seal}},HardSteel);
        front();
        for(int j=-2;j<=2;++j){
            double x=Orgin+j*1.637;
            skin(Seal,x,.479,1.572,.325,3.321,3.359,.052,.01);
            skin(HardSteel,x,.507,1.461,.212,3.333,3.384,.028,.014);
            skin(j==0?Mark:Edge,x,.422,.72,.048,3.37,3.401);
            for(int k:{-1,1})skin(Edge,x+k*.641,.513,.074,.106,3.37,3.41,.017,.01);
        }
        // Roll over the extraction manifold. Daylight and working lights are
        // housed under this piece, below the travelling crane's fixed way.
        fold(36.873,45.371,{{.184,10.103,HardSteel},{2.99,10.103,Seal},{3.381,10.327,Primer},
            {3.381,10.871,Primer},{2.82,11.169,HardSteel},{.16,11.169,HardSteel}},HardSteel);
        for(int j=-1;j<=1;++j){
            front();
            skin(Primer,Orgin+j*2.749,10.57,2.695,.52,3.315,3.402,.051,.028);
            skin(Seal,Orgin+j*2.749,10.532,2.477,.268,3.389,3.423,.028,.009);
            for(int i=-2;i<=2;i++)
                skin(Edge,Orgin+j*2.749+i*.473,10.544,.416,.158,3.416,3.469,.025,.018);
        }
        for(double k:{-1.,1.}){
            double x=Orgin+k*2.036;
            W.place(p(x,2.581,10.12)*100.,X,A,-Z);
            skin(Edge,0,0,3.525,.97,.0,.116,.081,.044);
            skin(Seal,0,0,3.39,.849,.084,.161,.08,.034);
            for(double v:{-.228,.228})skin(Frost,0,v,3.252,.27,.153,.174,.06,.009);
        }
        // Four conduit runs meet risers on the adjacent pressure frame.
        for(int j=0;j<4;j++)tube(j==2?Edge:Primer,36.23,45.93,1.761,12.14+j*.411,.163,12);
        for(int j=0;j<5;j++){
            double x=37.+j*2.118;
            front();skin(HardSteel,x,12.509,.21,2.465,.184,1.591,.041,.025);
            skin(Edge,x,12.677,.122,2.281,1.574,2.027,.043,.019);
        }
        // The captured rollers guide a floor grate across the width of the cell.
        for(double v:{1.01,2.977}){
            hull(HardSteel,p(36.89,v,.921),p(45.356,v,.921),Z,.134,.212,.134,.212);
        }
    }
    // The ring is supported in two trunnions, and the centre of its
    // rear casting keys into the cradle. The second jig holds a bare cage.
    void trunnion(){
        const double r=Hand<0?3.583:3.088;
        const V3 N=(A-X*.327+Z*(Hand<0?.046:-.059)).GetSafeNormal();
        const V3 U=perp(N,X);
        const V3 V=perp(N,perp(U,Z));
        const V3 C=p(Orgin,1.656,5.287);
        auto P=[&](double angle,double ratio,double dist){
            return C+r*ratio*(U*FMath::Cos(angle)+V*FMath::Sin(angle))+N*dist;
        };
        for(int k:{-1,1}){
            const V3 H=C+U*(r+.104)*k;
            const V3 Foot=V3(H.X,H.Y,-.636);
            const V3 Step=Foot-U*(.625*k);
            hull(Edge,Foot-U*(k*.22),H-U*(k*.061),A,.528,.692,.316,.277,.18);
            hull(HardSteel,Step,Foot+Z*1.853,A,.441,.517,.335,.25,.21);
            hull(Primer,Foot-X*.686,Foot+X*.574,A,.604,.303,.537,.303);
            shaft(Seal,H-U*(k*.246),H+U*(k*.289),.422,24);
            shaft(Edge,H+U*(k*.25),H+U*(k*.375),.337,22);
            shaft(Mark,H+U*(k*.329),H+U*(k*.396),.205,22);
        }
        torus(C,N,r-.238,.29,.358,64,Edge);
        torus(C+N*.214,N,r-.14,.119,.172,64,Porcelain);
        torus(C-N*.222,N,r-.129,.112,.148,64,HardSteel);
        auto depth=[](double a){return -.571+.866*a*a;};
        const int divisions=Hand<0.?32:20;
        for(int j=0;j<divisions;++j){
            const double a=(2.*UE_PI*j)/divisions,b=a+2.*UE_PI/divisions;
            double slip=.006;
            V3 t=U*(-FMath::Sin(a))+V*FMath::Cos(a);
            V3 R=P(a,.148,-.562);
            hull(Edge,R,P(a,.967,.098),t,.081,.18,.171,.216,.104);
            if(Hand<0.){
                // Radial leaves turn into a depressed centre. Each trapezoid
                // returns at its outside edge, revealing the depth of the rim.
                for(int k=0;k<4;++k){
                    double v=.177+k*.188,w=v+.1865;
                    V3 p0=P(a+slip,v,depth(v)),p1=P(b-slip,v,depth(v)),
                       p2=P(b-slip,w,depth(w)),p3=P(a+slip,w,depth(w));
                    const int finish=(j+3*k)%23==0?Edge:Porcelain;
                    W.Sections[finish].quad(p0*100.,p1*100.,p2*100.,p3*100.,N);
                    W.Sections[HardSteel].quad(p0*100.,p3*100.,(p3-N*.083)*100.,(p0-N*.083)*100.,-t);
                }
            }else if((j%2)==0)shaft(Primer,P(a,.3,-.30),P(b,.91,.095),.081,9);
            if(j%4==1)hull(Mark,P(a,.983,.312),P(b,.983,.312),N,.114,.137,.114,.137);
        }
        if(Hand>0.){
            torus(C-N*.216,N,r*.617,.113,.209,40,Porcelain);
            torus(C-N*.354,N,r*.344,.231,.204,32,Mark);
        }
        spun(HardSteel,C-N*.68,C-N*.291,.716,.824,36);
        torus(C-N*.216,N,.54,.214,.237,36,Edge);
        spun(Seal,C-N*.291,C-N*.114,.533,.521,32);
        if(Hand<0.){
            const V3 target=C+N*1.36;
            for(int i=0;i<3;i++){
                const double a=2.*UE_PI*(i+.25)/3.;
                shaft(HardSteel,P(a,.921,.237),target,.066,10);
            }
            shaft(Edge,target-N*.252,target+N*.109,.244,16);
            shaft(Mark,target+N*.101,target+N*.152,.211,16);
        }
        for(int j:{-1,1}){
            front();
            double x=Orgin+j*2.152;
            skin(Primer,x,9.632,3.99,.813,.19,2.017,.11,.061);
            skin(Seal,x,9.641,3.829,.603,1.98,2.066,.072,.031);
            for(int k=-3;k<=3;++k){
                double z=x+k*.484;
                skin(Edge,z,9.67,.443,.48,2.056,2.104,.039,.015);
                skin(HardSteel,z,9.685,.395,.36,2.099,2.16,.024,.017);
                skin((k+j)%3?Frost:Lamp,z,9.56,.238,.044,2.155,2.177);
            }
        }
    }

// A pressure-tight nursery and buffer tank. The pump circuit serves only the
    // right-hand rack. Other bays keep the same healthy crop and work lamps.
    void sprig(V3 root,int seed){
        double height=.61+.134*(seed%5);
        for(int k=0;k<6;k++){
            const double a=k*2.39996+seed*.631;
            const V3 D=X*FMath::Cos(a)+A*FMath::Sin(a),B=Z^D;
            const double r=.22+.066*(k%3);
            const double h=height*(k%2?.677:.514)+k*.016;
            V3 m=root+D*(r*.22)+Z*h*.33,n=root+D*(r*.59)+Z*(h*(k%2?.87:1.075));
            V3 tip=root+D*r+Z*(h*(k%2?1.169:.88));
            const int col=(seed+k)%4==0?Mark:Glass;
            const double w=k%2?.066:.109;
            for(int flank:{-1,1}){
                V3 c=B*double(flank);
                V3 a0=root+c*.011;
                V3 a1=m+c*w*.621-Z*.009,a2=n+c*w-Z*.042,a3=tip+c*.005;
                const V3 normal=(Z*.385-D+.56*c).GetSafeNormal();
                auto leaf=[&](V3 b0,V3 b1,V3 b2,V3 b3){
                    W.Sections[col].quad(b0*100.,b1*100.,b2*100.,b3*100.,normal);
                    W.Sections[col].quad(b0*100.,b1*100.,b2*100.,b3*100.,-normal);
                };
                leaf(root,m,a1,a0);leaf(m,n,a2,a1);leaf(n,tip,a3,a2);
            }
        }
    }
    void glasshouse(){
        // Three stacked grow lights echo the curved nursery glazing outside.
        for(int i=0;i<3;i++){
            const double u=Orgin-2.62+2.62*i;
            front();
            skin(HardSteel,u,5.36,2.563,8.946,.165,.369,.136,.024);
            for(int k=0;k<4;k++){
                const double h=1.03+2.164*k;
                skin(Seal,u,h+1.139,2.505,1.976,.364,.412,.107,.024);
                skin(Glass,u,h+1.273,2.241,1.376,.406,.424,.053,.014);
                skin(Edge,u,h+.153,2.549,.401,.351,2.638,.094,.078);
                skin(Porcelain,u,h+.217,2.446,.251,2.601,2.711,.066,.043);
                skin(Seal,u,h+.193,2.313,.092,2.7,2.729,.024,.014);
                skin(Mark,u,h+.187,.72,.052,2.728,2.753,.006,.004);
                skin(HardSteel,u,h+1.976,2.445,.17,.38,2.603,.023,.02);
                skin(Frost,u,h+1.879,2.341,.091,.61,2.613,.022,.011);
                for(int j=0;j<7;j++){
                    double x=u-1.003+j*.332;
                    for(int r=0;r<2;r++)
                        sprig(p(x,1.231+r*.886,h+.329),j*17+r*7+i*83+k*197+int(Hand+1));
                }
                front();
            }
        }
        for(int j=0;j<=3;j++){
            double u=Orgin-3.93+2.62*j;
            shaft(HardSteel,p(u,2.721,.86),p(u,2.721,10.111),.107,10);
            for(int k=0;k<4;k++){
                const double h=1.097+2.164*k;
                shaft(Edge,p(u,2.721,h),p(u,2.721,h+.193),.148,10);
                shaft(Primer,p(u,2.66,h+.1),p(u,1.875,h+.1),.086,10);
            }
        }
        // The two downpipes are fastened to the sill shoe, then return to
        // the manifold through the rear of the cabinet.
        for(int j:{-1,1}){
            const double u=Orgin+3.958*j;
            for(double d:{.0,.213}){
                V3 b=p(u,3.014+d,.83),t=p(u,3.014+d,9.516-d);
                shaft(d>.1?Edge:Primer,b,t,.106,16);
                shaft(HardSteel,t,t-X*(j*3.918),.115,12);
                for(double h:{1.417,3.654,5.612,8.048}){
                    front();
                    skin(Edge,u,h,.256,.119,2.57,3.365,.021,.016);
                    skin(j>0?Lamp:HardSteel,u,h,.125,.069,3.348,3.394,.014,.002);
                }
            }
        }
        front();
        skin(Seal,Orgin,9.683,6.96,.713,.18,2.52,.079,.051);
        for(int i=-5;i<=5;i++){
            double x=Orgin+i*.597;
            skin(Edge,x,9.695,.557,.515,2.506,2.598,.036,.019);
            skin(HardSteel,x,9.675,.502,.43,2.56,2.639,.028,.012);
            skin(Frost,x,9.716,.369,.219,2.637,2.663,.047,.007);
        }
        tube(Edge,37.123,45.128,3.082,.987,.114,12);
    }
    void exchange(){
        // Haven is a transhipment house. The upper bridge straddles a pair
        // of short sea-container cassettes. The other half has a stair,
        // not a row of fake door panels. It leads up to the passenger bridge.
        front();
        const double m=Orgin;
        if(Hand>0.)
            fold(36.851,45.378,{{.189,4.79,HardSteel},{1.623,4.79,Primer},
                {1.85,5.042,Edge},{1.85,5.547,Mark},{1.68,5.684,HardSteel},{.178,5.68,Seal}},HardSteel);
        else fold(36.851,45.378,{{.189,4.79,HardSteel},{2.78,4.79,Primer},
            {3.31,5.104,Edge},{3.31,5.547,Mark},{3.18,5.684,HardSteel},{.178,5.68,Seal}},HardSteel);
        skin(HardSteel,m,7.356,8.452,3.409,.186,.549,.1,.08);
        for(int i=-2;i<=2;i++){
            double u=m+1.562*i;
            skin(Glass,u,7.251,1.53,2.369,.523,.58,.141,.012);
            skin(Frost,u,8.396,1.364,.098,.572,.614,.031,.018);
            skin(Porcelain,u,6.162,1.473,.606,.43,.71,.021,.014);
            // Two rows of waiting seats, supported on paired beams.
            for(int j=0;j<2;j++){
                double x=u-.351+.706*j;
                skin(HardSteel,x,6.034,.248,.946,1.066,1.374,.027,.021);
                skin(Primer,x,6.233,.637,.147,.921,1.788,.067,.059);
                skin(i==2?Mark:Porcelain,x,6.521,.62,.658,.902,1.198,.084,.047);
                skin(Edge,x,6.814,.662,.088,.851,1.242,.024,.01);
            }
        }
        for(int j=0;j<=5;j++){
            double sill=Hand>0.?1.714:2.915;
            double u=m-3.899+j*1.56;
            hull(Edge,p(u,sill,5.496),p(u,3.294,8.984),X,.095,.091,.193,.168);
        }
        for(double h:{5.853,6.658,8.882})tube(h>7.?HardSteel:Mark,m-4.,m+4.,h>7.?3.274:Hand<0.?3.039:1.866,h,.054,9);
        skin(Primer,m,9.418,8.345,1.254,.211,3.123,.17,.063);
        skin(Seal,m,9.52,7.865,.438,3.118,3.166,.072,.024);
        for(int i=-3;i<=3;i++)skin(Lamp,m+1.072*i,9.498,.98,.169,3.164,3.203,.044,.009);
        if(Hand<0.){
            for(int j=-1;j<=1;j++){
                double u=m+j*2.688;
                const double h=2.673;
                skin(HardSteel,u,h,2.537,3.293,.237,2.875,.182,.094);
                skin(Primer,u,h,2.421,3.119,2.804,3.003,.116,.062);
                skin(j?Mark:Porcelain,u,h,2.198,2.491,2.926,3.069,.079,.025);
                for(int k=-2;k<=2;k++)skin(j?Edge:Primer,u+.404*k,h,.089,2.148,3.052,3.12,.023,.014);
                for(int k:{-1,1})skin(HardSteel,u+k*.837,h,.107,3.166,3.086,3.169,.034,.013);
            }
        }else{
            const double pitch=.294,step=.185;
            for(int k=0;k<=24;k++){
                double u=m-3.55+k*pitch,h=1.06+k*step;
                skin(Edge,u,h,.337,.094,2.002,3.138,.019,.009);
                skin(k%4==0?Lamp:Mark,u,h,.263,.039,3.124,3.163,.011,.006);
                if(k%3==0)shaft(Edge,p(u,3.113,h),p(u,3.113,h+1.079),.041,8);
            }
            for(double v:{2.056,3.074}){
                hull(HardSteel,p(m-3.63,v,.944),p(m+3.603,v,5.44),A,.186,.146,.155,.177);
                shaft(Mark,p(m-3.559,v,2.137),p(m+3.65,v,6.679),.048,8);
                if(v<2.1)for(int k=0;k<=24;k+=3){
                    double u=m-3.55+k*pitch;
                    shaft(Edge,p(u,v,.94+k*step),p(u,v,2.139+k*step),.041,8);
                }
            }
            front();
            skin(Edge,m+3.984,5.462,.802,.294,1.661,3.251,.055,.021);
            skin(Mark,m+3.974,5.524,.729,.106,3.246,3.292,.021,.009);
            hull(HardSteel,p(m+3.196,.391,3.4),p(m+4.002,3.151,5.42),X,.285,.229,.227,.23);
        }
    }

void equip(){
        block();
        if(Route==0)exchange();
        else if(Route==1)trunnion();
        else glasshouse();
    }
};
