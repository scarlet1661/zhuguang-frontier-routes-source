// The machined aperture is swept in the plane of the gate, in centimetres.
// Each successive contour owns the exact vertices of the previous return.
// Width and depth vary with the mounting, not with the pilot's distance.
struct GateCasting{
    Metal& M;
    Machined F;
    bool Outside;
    GateCasting(Metal& A,bool Ext):M(A),F(A),Outside(Ext){}
    V3 p(V3 r) const{return M.pt({r.X,r.Y},r.Z);}
    void patch(int m,V3 a,V3 b,V3 c,V3 d,V3 n){
        M.Sections[m].quad(p(a),p(b),p(c),p(d),n);
    }
    void sheet(int m,double a,double b,double l,double t,double z){
        patch(m,{a,l,z},{b,l,z},{b,t,z},{a,t,z},M.N);
    }
    // A folded sheet, beginning at the centre of the head and continuing
    // across the canted shoulder, the straight cheek and the lower turn.
    struct Course{
        double top, half, sideTop, foot, sideFoot, bevel, depth;
        V3 point(int i)const{
            switch(i){
                case 0:return {0.,top,depth};
                case 1:return {half-bevel,top,depth};
                case 2:return {half,sideTop,depth};
                case 3:return {half,sideFoot,depth};
                case 4:return {half-.45*bevel,foot,depth};
                default:return {0.,foot,depth};
            }
        }
    };
    void course(Course a,Course b,int m,bool base=true,int slope=-1){
        for(int i=0;i<(base?5:3);++i){
            V3 u=a.point(i),v=a.point(i+1),w=b.point(i+1),q=b.point(i);
            const V3 rad=M.U*(u.Y-v.Y)+M.V*(v.X-u.X);
            V3 n=rad.GetSafeNormal()*(a.depth-b.depth)+M.N*((b.half-a.half)+(b.top-a.top));
            patch(i==1&&slope>=0?slope:m,u,v,w,q,n);
        }
    }
    void throat(){
        const double r=Outside?1.:.435;
        const double bottom=Outside?-163.6:-162.8;
        const Course rail{1434.,1403.,1429.,bottom,bottom+3.,5.,-.53};
        const Course lock{1434.,1403.,1429.,bottom,bottom+3.,5.,r*51.};
        const Course trim{1446.,1415.,1425.,bottom-(Outside?10.:0.),bottom+6.,21.,r*67.};
        const Course bevel{1453.,1422.,1419.,bottom-(Outside?15.:0.),bottom+10.,34.,r*67.};
        const Course slot{1456.,1425.,1419.,bottom-(Outside?18.:0.),bottom+14.,37.,r*49.};
        const Course heel{1479.,1448.,1409.,bottom-(Outside?28.:0.),bottom+22.,70.,r*49.};
        const Course jamb{1488.,1457.,1407.,bottom-(Outside?36.:0.),bottom+26.,81.,r*121.};
        const Course toe{1512.,1481.,1400.,bottom-(Outside?47.:0.),bottom+32.,112.,r*145.};
        const Course outer{1531.,1500.,1393.,bottom-(Outside?56.:0.),bottom+39.,138.,r*145.};
        const Course rim{1597.,1566.,1366.,bottom-(Outside?85.:0.),bottom+53.,231.,r*213.};
        const Course key{1610.,1579.,1360.,bottom-(Outside?91.:0.),bottom+56.,250.,r*217.};
        const Course land{1631.,1600.,1351.,bottom-(Outside?95.:0.),bottom+60.,280.,r*217.};
        course(rail,lock,HardSteel,Outside);course(lock,trim,Edge,Outside);
        course(trim,bevel,Primer,Outside);course(bevel,slot,HardSteel,Outside);
        course(slot,heel,Seal,Outside);course(heel,jamb,HardSteel,Outside);
        course(jamb,toe,Edge,Outside);course(toe,outer,HardSteel,Outside,Primer);
        course(outer,rim,Primer,Outside);course(rim,key,Edge,Outside);
        course(key,land,HardSteel,Outside);
        // Recessed fibre conduit runs through the vertical track between guides.
        V3 a=p({1436.,-105.,r*53.8}),b=p({1436.,1389.,r*53.8});
        F.rod(Edge,a,b,7.35,10);
        for(int j=0;j<9;j++){
            double v=-89.+j*169.;
            M.pad(HardSteel,1436.,v,23.,11.,r*48.1,r*72.,1.8,1.1);
            if(j==0||j==3||j==7)
                M.pad(j==3?Lamp:Frost,1436.,v+66.,10.,105.,r*55.,r*63.+4.45,1.4,.91);
        }
        if(Outside){
            M.pad(Seal,746.,-235.,1421.,22.,165.,213.,1.,1.);
            for(int i=0;i<6;i++){
                M.pad(Edge,162.+222.*i,-235.,211.,16.,206.,216.,2.,1.);
                M.pad(i<2?Frost:Lamp,162.+222.*i,-235.,176.,7.,215.,217.,1.,.4);
            }
        }
    }
    // The feeder gets an actual void in the skin. A folded wall returns into
    // the plenum on each side. The fins have a sloped top and bent trailing lip.
    void plenum(double x,double y,double width,double height,double z,double depth){
        const double hw=width*.5,hh=height*.5;
        const double a=x-hw,b=x+hw,l=y-hh,t=y+hh;
        const double d=z-depth;
        sheet(Seal,a,b,l,t,d);
        auto seal=[&](double u,double v,double w,double h,double v2,double g,double k,double o,int m){
            patch(m,{u,v,z},{w,h,z},{w+v2,h+g,k},{u+v2,v+g,k},M.U*((h-v)*o)+M.V*((u-w)*o)+M.N);
        };
        // Counterclockwise, normals into the well.
        seal(a,l,b,l,0,11.,d,-1.,HardSteel);
        seal(b,l,b,t,-12.,0,d,-1.,HardSteel);
        seal(b,t,a,t,0,-11.,d,-1.,Edge);
        seal(a,t,a,l,12.,0,d,-1.,HardSteel);
        for(double sign:{-1.,1.}){
            double u=x+sign*(hw-22.);
            F.rod(Edge,p({u,l+6.,d+16.}),p({u,t-6.,d+16.}),12.);
        }
        const double span=(height-38.)/13.;
        for(int i=0;i<13;i++){
            const double v=l+19.+i*span;
            double back=d+depth*.37;
            double h=FMath::Min(25.,.54*span);
            double l0=a+4.,r0=b-4.;
            patch(i%3==0?Edge:Primer,{l0,v,z-6.},{r0,v,z-6.},{r0,v+h,back},{l0,v+h,back},M.V+M.N);
            patch(HardSteel,{l0,v-4.,z-6.},{r0,v-4.,z-6.},{r0,v+h-4.,back},{l0,v+h-4.,back},-M.V-M.N);
            patch(Edge,{l0,v-4.,z-6.},{r0,v-4.,z-6.},{r0,v,z-6.},{l0,v,z-6.},M.N);
        }
        for(double t0:{-.25,.25}){
            M.pad(HardSteel,x+width*t0,y,6.3,height-4.,d,z-4.,.64,.46);
        }
    }
    void cheek(){
        const double r=Outside?1.:.435;
        const double d=217.*r;
        const double bottom=Outside?-163.6:-162.8;
        const Course land{1631.,1600.,1351.,bottom-(Outside?95.:0.),bottom+60.,280.,d};
        const Course hem{2134.,2298.,1424.,bottom-(Outside?133.:0.),bottom+66.,491.,d};
        // No exposed edge frame here. Only the cutout interrupts the folded cheek.
        for(int j:{0,1,3,4}){
            if(!Outside&&j>=3)continue;
            patch(j==1||j==3?Primer:HardSteel,land.point(j),land.point(j+1),hem.point(j+1),hem.point(j),M.N);
        }
        constexpr double u=1600.,v=2298.;
        const double low=bottom+60.;
        const double width=SidePort()?322.:374.,h=484.;
        const double x=1817.,z=862.,a=x-.5*width,b=x+.5*width,l=z-h*.5,t=z+h*.5;
        patch(Primer,land.point(3),hem.point(3),{v,l,d},{u,l,d},M.N);
        patch(Primer,{u,t,d},{v,t,d},hem.point(2),land.point(2),M.N);
        sheet(Primer,u,a,l,t,d);
        sheet(Primer,b,v,l,t,d);
        plenum(x,z,width,h,d,Outside?156.:89.);
        // Service chase occupies the outer edge. Open intervals between straps
        // show paired, unequal supply and return pipes with swaged couplings.
        const double duct=2148.;
        M.pad(Seal,duct,661.,196.,1328,d-.23,d+.84,2.,.38);
        for(int i:{-1,1}){
            double U=duct+i*31.6,rad=i==1?23.4:15.7;
            double Z=d+rad+.43;
            V3 near=p({U,71.,Z}),far=p({U,1246.,Z});
            F.rod(i>0?HardSteel:Edge,near,far,rad,14);
            for(double k:{1.,-1.}){
                V3 B=k>0?far:near;
                V3 mid=B+M.V*(32.*k)-M.N*16.;
                F.rod(Edge,B,mid,rad,14);
                F.rod(Primer,mid,B+M.V*(k*66.)-M.N*(rad+17.),rad,14);
                F.rod(Primer,B-M.V*(k*15.),B+M.V*k*4.,rad+4.,14);
            }
            for(double y:{383.,956.}){
                V3 B=p({U,y,Z});
                F.rod(Primer,B-M.V*9.,B+M.V*9.,rad+2.,14);
                F.rod(i>0?Mark:HardSteel,B-M.V*4.,B+M.V*5.,rad+2.4,14);
            }
        }
        for(int i=0;i<4;++i){
            const double y=173.+i*319.;
            for(double k:{-1.,1.})M.pad(Edge,duct+72.*k,y,16.,32.,d+.22,d+51.,2.,1.);
            M.pad(HardSteel,duct,y,167.,21.3,d+47.,d+57.,3.41,1.3);
            for(double k:{-1.,1.})F.nut(duct+72.*k,y,d+56.8,5.4);
        }
        for(double m:{2042.,2248.}){
            M.pad(Primer,m,662.,16.,1350.,d-.13,d+59.,3.,1.2);
            M.pad(Edge,m,662.,9.,1342.,d+58.8,d+61.,2.,.8);
        }
        // Recessed fittings in one flush equipment hatch rather than stacked
        // indicator plates. The access hinge is on the outboard edge.
        M.pad(Seal,1817.,277.,389.,518.,d-.3,d+1.2,16.,.53);
        M.pad(Primer,1817.,277.,383.,512.,d+.93,d+3.6,14.,1.6);
        for(double y:{101.,445.}){
            F.rod(Edge,p({2006.,y-32.,d+5.}),p({2006.,y+32.,d+5.}),6.7);
            for(double k:{-1.,1.}){
                M.pad(HardSteel,1988.,y+k*18.,34.,19.,d+3.2,d+7.,1.9,.58);
                F.nut(1981.,y+k*18.,d+6.86,4.2);
                F.nut(1643.,y+k*28.,d+3.55,4.1);
            }
            M.pad(Seal,1667.,y+30.,29.,94.,d+3.48,d+4.09,8.,.38);
            M.pad(Edge,1672.,y+30.,11.,74.,d+4.,d+8.,2.,.74);
        }
        for(int i:{0,1})M.pad(i?HardSteel:Mark,1816.,328.+19.*i,363.,i?5.8:17.,d+3.4,d+3.94,.74,.21);
        if(!Outside){
            sheet(Edge,1600.,2298.,-162.8,low+7.,d);
            const Course out{2193.,2366.,1458.,-162.8,-100.,539.,34.};
            course(hem,out,HardSteel,false);
            const Course root{2194.,2368.,1458.,-162.8,-100.,539.,-.48};
            course(out,root,Seal,false);
            return;
        }
        const Course fold{2159.,2323.,1434.,-310.,-98.,506.,211.};
        const Course bend{2205.,2358.,1444.,-346.,-99.,527.,178.};
        const Course bevel{2372.,2660.,1644.,-462.,-72.,636.,147.};
        const Course chine{2530.,3070.,1713.,-689.,-32.,801.,91.};
        const Course root{2631.,3320.,1761.,-766.,22.,899.,16.};
        course(hem,fold,Primer);course(fold,bend,Primer);
        course(bend,bevel,Primer);course(bevel,chine,Primer);
        course(chine,root,Edge);
        const Course aft{2654.,3370.,1758.,-844.,32.,935.,-598.};
        course(root,aft,HardSteel);
        // Transfer to the existing exterior walls, behind the plane of the sheets.
        const Course mount{2306.,2441.,1830.,-281.,-144.,600.,-1102.};
        course(aft,mount,HardSteel);
    }
    bool SidePort()const{return M.U.Y<0.;}
    void head(){
        const double d=Outside?217.:94.395;
        // The identification is printed on the same lintel as the windows.
        // Slim glazing strip, vertical mullions, and a hood running round the turn.
        const double y=Outside?1849.:1851.;
        double start=Outside?817.:9.;
        M.pad(Seal,(start+1482.)*.5,y,1482.-start,157.,d-.2,d+1.6,3.,.6);
        int n=Outside?6:13;
        double pitch=(1474.-start)/n;
        for(int i=0;i<n;++i){
            double u=start+pitch*(i+.5);
            M.pad(Glass,u,y,pitch-6.5,145.,d+1.38,d+2.61,1.45,.44);
            M.pad(i%5==2?Lamp:Edge,u,y+42.,pitch-12.,i%5==2?6.3:2.13,d+2.48,d+2.95,.52,.1);
            M.pad(Primer,u+pitch*.5,y,7.,155.,d+1.,d+16.,1.,.9);
        }
        M.pad(HardSteel,(start+1486.)*.5,y,1485.-start,6.3,d+2.7,d+18.,.73,.43);
        for(double k:{-1.,1.}){
            double H=y+87.*k;
            M.pad(Primer,(start+1494.)*.5,H,1493.-start,14.,d-.32,d+(k>0?65.:24.),1.,.7);
            M.pad(Edge,(start+1491.)*.5,H+6.*k,1490.-start,3.81,d+2.,d+(k>0?65.14:24.17),.83,.6);
        }
        // Wind screen above the opening and truss shoes spanning the diagonal.
        for(double k:{0.,1.}){
            double u=1475.+297.*k;
            F.spine(HardSteel,{u,1920.,0.},{u+277.,1585.,0.},47.,d-.09,d+31.);
            F.spine(Edge,{u,1920.,0.},{u+277.,1585.,0.},7.5,d+30.8,d+34.);
        }
        M.pad(HardSteel,816.,2027.,1632.,32.,d-.21,d+69.,2.,1.);
        M.pad(Edge,818.,2046.,1636.,11.,d-.12,d+74.,2.,1.);
        M.pad(Seal,812.,2003.,1622.,16.,d+.1,d+7.53,2.,.51);
        for(int i=0;i<12;i++){
            const double U=63.+i*135.;
            M.pad(Edge,U,2044.,14.,79.,d+.08,d+43.,1.,.76);
            if(i<4||i==11)M.pad(Outside?Frost:Lamp,U,1997.,116.,9.,d+4.93,d+9.04,1.,.73);
        }
        // Recess and two different bearing seats. Keep the inboard lamp body
        // behind its emitting plane (x=4614); leave the cone fully exposed.
        double a=Outside?1.:.435;
        for(double u:{116.,568.,1022.}){
            M.pad(Seal,u,1472.,171.,14.,56.*a,70.*a,1.4,.51);
            M.pad(Edge,u,1472.,147.,7.,68.*a,73.*a,1.21,.36);
        }
        M.pad(HardSteel,1513.,494.,61.,139.,135.*a,Outside?181.:110.,3.,1.);
        M.pad(Seal,1513.,494.,52.,124.,Outside?180.:109.,Outside?187.:111.,2.,.76);
        for(int j:{-1,0,1})M.pad(j?Frost:Lamp,1513.,494.+j*36.,29.,28.,Outside?186.:110.,Outside?189.:113.,3.,.53);
    }
};
static void frame(Metal& M,int Axis,int Side,bool Outer){
    const double X=Axis*(Outer?4870.:4730.);
    M.place({X,0,0},{0.,double(Side),0.},V3::UpVector,V3(Axis*(Outer?1.:-1.),0,0));
    GateCasting casting(M,Outer);
    casting.throat();casting.cheek();casting.head();
}
// Travelling ways are below deck level. The exposed portion is a pair of steel
// wear strips and a wiper. Leave the centre line flush for wheeled equipment.
static void track(Metal& M,int End){
    M.place({End*4687.,0.,-163.},V3::YAxisVector,V3::XAxisVector,V3::UpVector);
    M.pad(HardSteel,0,0,4457,79,-.8,.45,7);
    M.pad(Seal,0,0,4380,25,.31,.66,6);
    for(double t:{-7.,7.})M.pad(Edge,0,t,4289,5.,.62,.91,1.);
}
