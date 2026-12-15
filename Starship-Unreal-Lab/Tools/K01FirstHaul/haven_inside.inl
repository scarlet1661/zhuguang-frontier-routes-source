// Haven, concourse 1. The pressure liner, occupied volumes and both
// stair mouldings use berth metres. The non-rotating floor datum is local Z.
// The window terminates at the real 45 degree return of the two piers.
struct HavenRoom:Arcade{
    using D=Daybreak;
    explicit HavenRoom(Metal& stock):Arcade(stock){}
    static constexpr double C=.70710678118654752440,hubX=-326.+290.*C,hubY=-88.+290.*C;
    static constexpr double aisle=1.93,drum=5.22,winG=g+96.*D::Rise;
    static constexpr double turn1=33.70,turn2=79.98,plateDepth=327.47;
    static constexpr double legLength=48.*D::Tread+3.*D::Break,halfRise=48.*D::Rise;
    static V3 southeast(){return {C,C,0.};}
    static V3 branch(){return {hubX,hubY,winG};}
    static V3 rot(V3 P){return {P.Y,-P.X,P.Z};}
    static V3 stairDatum(int leg){
        return V3(hubX,leg==1?turn1:turn2,leg==1?g:g+halfRise)-rot({-63.,p,f});
    }
    struct Line{
        V3 o,a,b;
        double length;
        int bays;
        V3 m(double d,double w=0.,double z=0.)const{return o+a*d+b*w+V3(0.,0.,z);}
    };
    struct RoomPlan{
        V3 o,a,b;double length,breadth,h;
        V3 m(double x,double y,double z)const{return o+a*x+b*y+V3(0.,0.,z);}
    };
    static RoomPlan lounge(int i){
        if(!i)return {{-120.,-4.5,g},{1.,0.,0.},{0.,1.,0.},22.,23.,4.92};
        const auto w=southeast();
        return {branch()+w*((plateDepth+350.54)*.5-290.),w,V3(-C,C,0.),350.54-plateDepth,51.30,5.66};
    }
    static Line route(int i){
        const V3 up(0,0,1),x(1,0,0),y(0,1,0);
        if(!i)return {{-D::stepAt(D::Steps),p,g},-x,-y,109.-D::stepAt(D::Steps),4};
        if(i==1)return {{hubX,7.,g},y,-x,turn1-7.,6};
        if(i==2)return {{hubX,turn1+legLength,g+halfRise},y,-x,turn2-turn1-legLength,6};
        if(i==3)return {{hubX,turn2+legLength,winG},y,-x,hubY-drum-turn2-legLength,3};
        return {branch()+southeast()*drum,southeast(),up^southeast(),plateDepth-290.-drum,7};
    }
    // All ports and wall segments come from one schedule. In particular
    // there is no collision plane spanning a door or a glazed opening.
    template<class F>static void boundaries(F apply){
        const V3 up(0,0,1);
        for(int i=0;i<2;i++){
            const auto r=lounge(i);
            const double h=r.length*.5,w=r.breadth*.5;
            for(double s:{-1.,1.}){
                auto along=[&](double a,double b){apply(i,r.m((a+b)*.5,s*w,0.),r.a,-r.b*s,b-a,r.h);};
                auto end=[&](double a,double b){apply(i,r.m(s*h,(a+b)*.5,0.),r.b,-r.a*s,b-a,r.h);};
                if(!i&&s>0.){
                    along(-h,hubX-r.o.X-aisle);along(hubX-r.o.X+aisle,h);
                    end(-w,p-r.o.Y-aisle);end(p-r.o.Y+aisle,w);
                }else{
                    along(-h,h);
                    if(!i)end(-w,w);
                    else if(s<0.){end(-w,-aisle);end(aisle,w);}
                }
            }
        }
        for(int j=0;j<8;j++){
            const double a=UE_PI*.25*j;
            const auto d=V3(FMath::Cos(a),FMath::Sin(a),0.),t=up^d;
            const double w=drum*(2.*C-1.);
            auto o=branch()+d*drum;
            if(j==1||j==6){
                for(double s:{-1.,1.})apply(2,o+t*(s*(w+aisle)*.5),t,-d,w-aisle,4.50);
            }else apply(2,o,t,-d,2.*w,4.50);
        }
    }
    void undercroft(){
        D link(W);link.linkDeck(0.,4,true,false,16.18,-95.13);
        // The freight interlock discharges below the walking floor.
        // Behind the safety screen are two infeed beds, not a fake view
        // into space. Their crossmembers rest on the hangar subfloor.
        panel(HardSteel,{-115.,0.,D::Floor},X,Y,Z,41.,32.,.82,.21);
        panel(Primer,{-99.35,0.,16.26},X,Y,-Z,101.1,33.8,.66,.19);
        for(double h:{-1.,1.}){
            auto closure=[&](double l,double r,double low,double high){
                panel(Edge,{(l+r)*.5,16.47*h,(low+high)*.5},X,Z,-Y*h,r-l,high-low,.91,.104);};
            if(h<0.)closure(-134.8,-94.8,-2.24,16.18);
            else{
                // The public transfer tube crosses this bulkhead on level 1.
                closure(-134.8,hubX-2.46,-2.24,16.18);
                closure(hubX+2.46,-94.8,-2.24,16.18);
                closure(hubX-2.46,hubX+2.46,-2.24,g-.49);
                closure(hubX-2.46,hubX+2.46,g+3.64,16.18);
            }
            panel(Primer,{-112.,h*8.2,2.954},Y,Z,X,16.38,9.038,.42,.12);
            for(int i=0;i<8;i++){
                double v=-53.-i*7.80;
                if(h<0.)panel(Edge,{v,0.,15.35},X,Y,-Z,1.15,33.3,1.2,.32);
                panel(Frost,{v,h*7.4,15.32},X,Y,-Z,.19,6.32,.24,.039);
            }
            for(double t:{-1.,1.}){
                auto beam=Y*(h*4.23+t*1.814);
                panel(Edge,V3(-81.,0.,D::Floor+.56)+beam,X,Z,Y*t,60.8,1.05,.244,.08);
                panel(Mark,V3(-81.,0.,D::Floor+1.104)+beam-X*.013-Y*(t*.104),X,Y,Z,60.5,.134,.044,.025,.009);
            }
            for(int j=0;j<68;j++){
                auto q=V3(-51.10-j*.885,h*4.23,D::Floor+.928);
                spun(j%9==0?Primer:HardSteel,q-Y*1.65,q+Y*1.65,.236,.236,10);
            }
        }
        for(double z:{.49,2.7,4.91,7.12})
            panel(Edge,{-111.819,0.,z},Y,Z,X,31.68,.122,.252,.041);
    }
    void stepRun(){
        D link(W);link.linkDeck(0.,3,false,false);stairs(3);
    }
    // Wall skins are backed by a continuous pressure plate. Wide belt
    // around the lamp housing, rebates, shoe, removable sloping cover.
    void wall(int id,V3 origin,V3 axis,V3 inside,double span,double height){
        if(id==0&&inside.X<-.99&&span>13.)return; // bulkhead and glazing drawn by overlooks()
        const int bays=int(span/3.24)+1;
        const double step=span/bays;
        if(!id&&inside.X>.99){panel(Edge,origin+Z*(height*.5),axis,Z,inside,span,height,.19,.02,.009);return;}
        if(span<.36){panel(Edge,origin+Z*(height*.5),axis,Z,inside,span,height,.31,.035,.01);return;}
        auto band=[&](int m,double h,double protr,double tall,double d){
            panel(m,origin+Z*h+inside*protr,axis,Z,inside,span,tall,d,.049,.017);};
        band(HardSteel,height*.5,-.061,height+.03,.266);
        band(Edge,.117,.087,.213,.196);
        band(Seal,.307,.054,.197,.136);
        band(Edge,.926,.133,.136,.229);
        band(Seal,1.064,.074,.161,.153);
        band(Primer,height-.15,.361,.316,.494);
        band(Seal,height-.56,.182,.68,.331);
        band(Edge,height-.986,.218,.194,.326);
        for(int i=0;i<bays;i++){
            auto c=origin+axis*((i+.5)*step-span*.5);
            auto skin=[&](int mat,double h,double width,double size,double off,double radius){
                panel(mat,c+Z*h+inside*off,axis,Z,inside,width,size,off+.109,radius,.016);};
            skin(Primer,.625,step-.037,.458,.07,.043);
            skin(Edge,(height+.05)*.5,step-.022,height-2.15,.021,.078);
            skin((i%5==2&&id==0)?Primer:Porcelain,(height+.02)*.5,step-.12,height-2.33,.061,.10);
            if(step>1.0){
                skin(HardSteel,height-1.57,step*.79,.302,.081,.052);
                const auto e=c+Z*(height-1.57)+inside*.103;
                for(int h=-1;h<2;h++)
                    panel(Edge,e+Z*(h*.089),axis,Z,inside,step*.77,.036,.046,.01,.003);
                if(i%2==0){
                    skin(Edge,height-.529,step-.26,.328,.249,.062);
                    skin(id?Lamp:Frost,height-.494,step-.384,.094,.271,.032);
                }
                if(i%3==1){
                    const auto v=c+axis*(step*.5)+inside*.211;
                    hull(Edge,v-Z*.207,v+Z*(height-1.204),axis,.394,.419,.326,.422,.20);
                    hull(Primer,v+Z*(height-1.43),v+Z*height+inside*1.38,axis,.361,.363,.641,.526,.18);
                    panel(HardSteel,v+inside*.239+Z*1.519,axis,Z,inside,.196,1.582,.083,.042,.019);
                    panel(Mark,v+inside*.246+Z*1.04,axis,Z,inside,.18,.071,.035,.013,.006);
                }
            }
        }
    }
    // Formed rail, recessed call strip on blind wall, raised laminates,
    // one supply header under the walkway. Slots are confined to real ducts.
    void passage(int i){
        const Line L=route(i);
        const double span=L.length/L.bays;
        auto m=[&](double d,double h,double z){return L.m(d,h,z);};
        panel(HardSteel,m(.5*L.length,0.,-.034),L.a,L.b,Z,L.length,4.52,.53,.017,.008);
        panel(HardSteel,m(.5*L.length,0.,3.57),L.a,L.b,-Z,L.length,4.69,.491,.031,.016);
        for(double s:{-1.,1.}){
            const auto in=-L.b*s;
            panel(Seal,m(.5*L.length,2.165*s,1.767),L.a,Z,in,L.length,3.88,.167,.018,.006);
            for(double h:{-.04,3.49}){
                auto e=m(0.,1.884*s,h);
                hull(Primer,e,e+L.a*L.length,L.b,.721,.726,.721,.726);
            }
            for(double h:{.331,.821,2.83}){
                auto o=m(.013,s*1.878,h);
                hull(h>2.?Edge:HardSteel,o,o+L.a*(L.length-.026),L.b,.213,.22,.213,.22,.21);
            }
            for(int j=0;j<L.bays;j++){
                const double x=(j+.5)*span;
                auto frame=[&](int mat,double height,double off,double tall,double len,double thick,double rad=.038){
                    panel(mat,m(x,off*s,height),L.a,Z,in,len,tall,thick,rad,FMath::Min(.017,rad*.38));};
                frame(Primer,.593,1.876,.517,span-.016,.344);
                frame(Primer,1.831,1.956,1.903,span-.022,.253,.152);
                frame(Edge,1.805,1.872,1.718,span-.166,.177,.187);
                frame(Porcelain,1.805,1.849,1.605,span-.261,.128,.156);
                frame(Seal,3.211,1.872,.503,span-.139,.326);
                frame(Edge,3.02,1.765,.216,span-.172,.223);
                frame(Primer,3.172,1.826,.212,span-.192,.161);
                if(j==0||j+1==L.bays)frame(Frost,.342,1.762,.032,.631,.128,.012);
                // The handrail brackets pass through the lining into
                // the pressure ribs. Leave the wall above it clear.
                for(double b:{-.27,.27}){
                    const auto start=m(x+b*span,s*1.675,.981);
                    rail(Edge,start,start-in*.27-Z*.218,.051);
                }
                auto foot=m(x-.5*span+.071,s*1.807,0.);
                hull(HardSteel,foot,foot+Z*2.62,L.a,.148,.216,.195,.221);
                hull(Primer,foot+Z*2.62,foot+in*.854+Z*3.62,L.a,.195,.219,.247,.321);
            }
            const auto hand=m(.121,s*1.671,.981);
            rail(Edge,hand,hand+L.a*(L.length-.242),.078);
            for(double k:{.121,L.length-.121}){
                const auto c=m(k,s*1.671,.981);
                rail(Edge,c,c-in*.26,.078);
            }
        }
        for(int j=0;j<L.bays;j++){
            const double a=(j+.5)*span;
            auto ceiling=[&](int mat,double w,double h,double width,double length){
                panel(mat,m(a,w,h),L.a,L.b,-Z,length,width,.267,.056,.013);};
            ceiling(Edge,0.,3.369,3.074,span-.016);
            ceiling(Primer,0.,3.341,1.832,span-.099);
            for(double s:{-1.,1.}){
                ceiling(HardSteel,s*1.248,3.303,.458,span-.2);
                ceiling(Lamp,s*1.248,3.293,.169,span-1.27);
            }

        }
    }
    // Damped removable deck tiles in the occupied zone. On the plan the
    // acoustic runner follows the actual turn. Nothing is laid on top of
    // it, so a clean-up cart never has to lift over a ridge.
    void walkingMat(){
        for(int i=0;i<5;i++){
            const auto L=route(i);
            const double step=L.length/(3*L.bays);
            for(int j=0;j<3*L.bays;j++){
                const double x=(j+.5)*step;
                panel(Primer,L.m(x),L.a,L.b,Z,step-.006,2.686,.081,.022,.003);
                for(double s:{-1.,1.}){
                    panel(Edge,L.m(x,1.638*s),L.a,L.b,Z,step-.006,.576,.081,.022,.004);
                }
            }
        }
        for(int side:{0,1}){
            const auto h=lounge(side);
            const double w=h.length*.5,b=h.breadth*.5;
            const double x=hubX-h.o.X,y=p-h.o.Y;
            // Columns align to the corridor, and perimeter strips to
            // the service access below. Each point belongs to one tile.
            const double runX[]={-w,x-1.343,x+1.343,w};
            const double runY[]={-b,y-1.343,y+1.343,b};
            const double endX[]={-w,w-4.04,w};
            const double endY[]={-b,-2.04,2.04,b};
            const double* row=side?endX:runX;
            const double* col=side?endY:runY;
            for(int i=0;i<(side?2:3);i++)for(int j=0;j<3;j++){
                const double lx=row[i+1]-row[i],ly=col[j+1]-col[j];
                const int nx=int(lx/1.89)+1,ny=int(ly/1.65)+1;
                const bool path=side?(j==1||i==1):((i>=1&&j==1)||(j>=1&&i==1));
                for(int u=0;u<nx;u++)for(int v=0;v<ny;v++){
                    auto c=h.m(row[i]+(u+.5)*lx/nx,col[j]+(v+.5)*ly/ny,0.);
                    panel(path?Primer:Edge,c,h.a,h.b,Z,lx/nx-.006,ly/ny-.006,.083,.019,.003);
                }
            }
        }
    }
    void rotunda(){
        const V3 o=branch();
        const double r=drum/.9238795325112867;
        Loop rim;
        for(int i=0;i<8;i++){
            const double a=UE_PI*.25*(i+.5);
            rim.Add((o+V3(r*FMath::Cos(a),r*FMath::Sin(a),0.))*100.);
        }
        W.Sections[Primer].cap(rim,Z,X);
        for(int i=0;i<rim.Num();i++)rim[i]+=Z*450.;
        W.Sections[HardSteel].cap(rim,-Z,X);
        auto lamp=o+Z*4.213;
        spun(Edge,lamp,lamp+Z*.33,3.9,4.012,32);
        spun(Lamp,lamp-Z*.056,lamp+Z*.017,3.35,3.35,32);
        spun(Seal,lamp-Z*.078,lamp-Z*.013,3.139,3.193,32);
        spun(Primer,lamp-Z*.10,lamp,2.713,2.713,32);
        for(int i=0;i<8;i++){
            auto q=rim[i]*.01;
            hull(Edge,q-Z*4.66,q,X,.412,.406,.651,.723,.251);
        }
    }
    // The glazing uses the same 5.2 m bays, ten panes, 45 degree bearing
    // and 25 m optical axis as the exterior. Only the clerestory and the
    // return liner hide the raw casting. No unlit plane behind the glass.
    // The east wall of the change hall is shared with the real goods tunnel.
    // Keep the pressure barrier and its posts on the structural grid. The
    // soffit and chest rail terminate in these posts, never in the glass.
    void overlooks(bool laminate){
        const auto h=lounge(0);
        const double width=h.breadth/6.;
        auto at=[&](double v,double z,double off){return h.m(h.length*.5-off,v,z);};
        const double bottom=.626,top=3.341;
        // Wall end abuts the pedestrian airlock, opposite the departures board.
        const double v0=-h.breadth*.5+2.*width;
        const double start=p+aisle-h.o.Y;
        if(!laminate){
            panel(Edge,at(.5*(v0+start),h.h*.5,0.),Y,Z,-X,v0-start,h.h,.265,.064,.016);
            for(int i=0;i<=4;++i){
                auto a=at(v0+width*i,0.,0.);
                hull(HardSteel,a,a+Z*h.h,Y,.301,.326,.301,.326,.21);
                if(!i||i==4)panel(Primer,a-X*.125+Z*(h.h*.5),Y,Z,-X,.352,h.h,.201,.028,.012);
            }
        }
        for(int j=0;j<4;++j){
            const double k=v0+(j+.5)*width;
            if(laminate){
                panel(Glass,at(k,(bottom+top)*.5,-.071),Y,Z,-X,width-.281,top-bottom+.046,.038,.065,.01);
                continue;
            }
            auto spandrelPanel=[&](int m,double z0,double z1,double inset,double depth,double w){
                panel(m,at(k,.5*(z1+z0),inset),Y,Z,-X,w,z1-z0,depth,.023,.007);
            };
            spandrelPanel(Primer,-.08,bottom,.0,.338,width-.24);
            spandrelPanel(Primer,top,h.h,.0,.326,width-.24);
            spandrelPanel(HardSteel,.04,.176,.158,.123,width-.33);
            for(double s:{-1.,1.}){
                double edge=s>0.?top:bottom;
                spandrelPanel(Seal,edge-.049,edge+.049,-.072,.125,width-.26);
                spandrelPanel(Edge,edge+.056*s-.078,edge+.056*s+.078,.081,.295,width-.289);
                auto j0=at(k+(width*.5-.17)*s,(bottom+top)*.5,-.058);
                panel(Seal,j0,Y,Z,-X,.083,top-bottom,.115,.027,.006);
            }
            // A rail guards the low sight line down into the roller bed.
            auto center=at(k,.984,.451);
            rail(Edge,center-Y*(width*.5),center+Y*(width*.5),.071);
            for(double s:{-1.,1.}){
                auto e=center+Y*(s*(width*.5-.361));
                rail(Edge,e,e+X*.402-Z*.456,.046);
            }
        }
    }
    void window(bool laminate){
        overlooks(laminate);
        V3 a=southeast(),b=Z^a;
        auto at=[&](double r,double t,double h){return branch()+a*(r-290.)+b*t+Z*h;};
        for(int j=-5;j<=5;j++){
            auto c=at(350.493,j*5.2,1.66);
            if(!laminate){
                panel(Primer,c,b,Z,-a,.88,4.997,2.28,.118,.042);
                panel(Edge,c-a*.136,b,Z,-a,.518,4.55,.194,.124,.033);
                panel(HardSteel,c-a*.152,b,Z,-a,.152,3.388,.042,.043,.013);
                for(double z:{.513,2.896}){
                    auto q=at(350.39,j*5.2,z);
                    hull(Primer,q,q-a*.823+Z*(z>2.?.961:-.531),b,.551,.371,.616,.182,.158);
                }
            }
            if(j==5)continue;
            const double t=(j+.5)*5.2;
            if(laminate){
                panel(Glass,at(353.511,t,1.66),b,Z,-a,4.453,3.29,.054,.131,.012);
                continue;
            }
            for(double h:{-1.,1.}){
                auto e=at(350.31,t,1.66+1.558*h);
                panel(Primer,e+a*1.98,b,a,-Z*h,4.53,4.041,.234,.14,.027);
                panel(Seal,e+a*3.056-Z*(h*.081),b,a,-Z*h,4.38,.48,.197,.092,.033);
                panel(Edge,e+a*3.099-Z*(h*.115),b,a,-Z*h,4.31,.175,.093,.051,.027);
                auto f0=at(350.628,t+2.141*h,1.66);
                panel(Edge,f0+a*1.816,a,Z,-b*h,3.678,3.266,.248,.146,.031);
                panel(HardSteel,f0+a*2.735-b*(h*.055),a,Z,-b*h,.45,3.288,.11,.05,.024);
                panel(Primer,f0+a*2.838-b*(h*.102),a,Z,-b*h,.143,3.24,.099,.06,.012);
            }
            panel(Primer,at(350.183,t,.323),b,Z,-a,4.99,.732,.86,.066,.028);
            panel(Edge,at(350.144,t,.711),b,a,Z,5.146,.92,.15,.118,.032);
            panel(HardSteel,at(350.456,t,4.453),b,Z,-a,5.33,2.47,1.3,.058,.023);
            panel(Primer,at(350.31,t,4.478),b,Z,-a,5.08,2.221,.234,.131,.041);
            panel(Edge,at(350.206,t,3.16),b,Z,-a,5.24,.246,1.114,.064,.02);
            panel(Seal,at(350.152,t,3.481),b,Z,-a,4.81,.26,.191,.046,.011);
            panel(Frost,at(350.123,t,3.481),b,Z,-a,4.52,.044,.072,.012,.006);
            // Reading the handrail in shadow from the entrance is the
            // primary distance cue. Feed the underside of the existing sill.
            panel(Lamp,at(350.151,t,.603),b,a,-Z,4.941,.068,.046,.026,.009);
            for(double s:{-1.,1.})rail(Edge,at(349.727,t+s*1.765,1.),at(350.284,t+s*1.765,.62),.056);
            rail(Edge,at(349.727,t-2.6,1.),at(349.727,t+2.6,1.),.086);
        }
    }
    // Both halls are workplaces, with distinct pressure ribs at the long
    // spans. A clear line under the girder leads back to the only open bay.
    void saloon(int side){
        auto h=lounge(side);
        double wid=h.length,depth=h.breadth;
        auto at=[&](double x,double y,double z){return h.m(x,y,z);};
        panel(HardSteel,h.o-Z*.019,h.a,h.b,Z,wid,depth,.708,.03,.015);
        panel(Seal,h.o+Z*h.h,h.a,h.b,-Z,wid,depth,.41,.023,.011);
        // The frames return into their foundations. No cantilevers over
        // a gangway without a sill and a visible tie through the soffit.
        const int bays=side?8:6;
        const double step=depth/bays;
        for(int j=0;j<bays;j++){
            double k=(j+.5)*step-depth*.5;
            auto soffit=[&](int paint,double x,double height,double length,double w,double thick){
                panel(paint,at(x,k,h.h-height),h.a,h.b,-Z,length,w,thick,.117,.021);};
            soffit(Primer,0.,.128,wid-.12,step-.114,.181);
            for(int u=-2;u<=2;u++){
                const double l=(wid-1.4)/5.;
                soffit(Edge,u*l,.244,l-.128,step-.362,.166);
                soffit(Porcelain,u*l,.278,l-.286,step-.562,.142);
            }
            for(double e:{-1.,1.}){
                const double x=e*(side?6.622:5.771);
                soffit(Seal,x,.479,1.276,step-.48,.241);
                soffit(Primer,x,.51,.973,step-.62,.164);
                soffit(j%4==1&&!side?Frost:Lamp,x,.529,.535,step-.79,.113);
            }
            if(j==0)continue;
            k-=step*.5;
            auto top=at(0.,k,h.h-.511);
            hull(HardSteel,top-h.a*(.5*wid),top+h.a*(.5*wid),h.b,.554,.826,.554,.826,.12);
            hull(Primer,top-h.a*(.5*wid)-Z*.361,top+h.a*(.5*wid)-Z*.361,h.b,.648,.227,.648,.227);
            for(double e:{-1.,1.}){
                const double x=e*(wid*.5-.32);
                V3 r=at(x,k,h.h-.732),s=at(x,k,3.273),z=at(x,k,-.14);
                if((side&&e>0.)||(!side&&e>0.&&FMath::Abs(k-4.5-p)<3.)||
                      (!side&&e<0.&&(FMath::Abs(k-4.5-p)<4.3||FMath::Abs(k-5.18)<3.8))||
                      (side&&FMath::Abs(k)<3.2))continue;
                hull(HardSteel,s,r-h.a*(e*3.01),h.b,.663,.772,.621,.526);
                hull(Edge,z,r,h.b,.742,.689,.649,.721,.13);
                hull(Primer,z,z+Z*.96,h.b,.97,.894,.77,.721,.22);
                panel(Edge,z-h.a*(e*.394)+Z*1.87,h.b,Z,-h.a*e,.527,2.22,.193,.061,.029);
                panel(HardSteel,z-h.a*(e*.412)+Z*1.87,h.b,Z,-h.a*e,.359,1.86,.08,.051,.017);
                panel(Frost,z-h.a*(e*.442)+Z*2.517,h.b,Z,-h.a*e,.123,.389,.101,.037,.016);
            }
        }
    }
    // One departures board, fed from the freight ledger. Cable
    // spine. The board is on the pressure bulkhead, never on a moving leaf.
    void desk(){
        V3 c(-130.24,p,g);
        auto fix=[&](int m,double x,double y,double z,double w,double h,double d,double r){
            panel(m,c+X*x+Y*y+Z*z,Y,Z,X,w,h,d,r,FMath::Min(r*.36,.025));};
        fix(HardSteel,.09,0.,2.88,7.396,3.883,1.07,.247);
        fix(Primer,.184,0.,2.89,7.289,3.65,1.003,.198);
        fix(Seal,.209,0.,2.64,6.84,2.11,.4,.092);
        fix(Glass,.223,0.,2.64,6.643,1.899,.201,.038);
        for(double t:{-1.,1.}){
            fix(Edge,.285,3.614*t,1.93,.238,3.966,.947,.056);
            fix(Lamp,.302,3.614*t,2.991,.057,1.28,.11,.023);
        }
        fix(HardSteel,1.055,0.,.437,6.76,.87,1.922,.063);
        fix(Primer,1.14,0.,.553,6.95,.694,.609,.149);
        for(int i=-2;i<=2;i++){
            fix(Edge,1.157,1.372*i,.591,1.358,.537,.136,.024);
            fix(Primer,1.164,1.372*i,.598,1.311,.513,.137,.051);
            fix(Seal,1.172,1.372*i,.763,.411,.05,.03,.019);
        }
        panel(Edge,c+X*.331+Z*.983,X,Y,Z,2.157,7.196,.124,.286,.026);
        panel(HardSteel,c+X*.331+Z*.997,X,Y,Z,2.119,7.151,.072,.268,.024);
        // The edge guard keeps items at the two ends from slipping
        // behind the shelf. The middle is a clear ledge for readers.
        for(double side:{-1.,1.})panel(Edge,c+X*.24+Y*(3.49*side)+Z*1.032,X,Z,Y*side,1.838,.17,.087,.065,.018);
    }
    void buildSpace(){
        undercroft();neck();stairs();
        for(int j=0;j<5;j++)passage(j);
        boundaries([&](int id,V3 pos,V3 u,V3 n,double len,double height){wall(id,pos,u,n,len,height);});
        rotunda();saloon(0);saloon(1);window(false);desk();
    }
    template<class F>static void benches(F apply){
        // Seat frames are imported in their original millimetre fits.
        V3 a=southeast(),b=V3(-C,C,0.);
        for(double t:{-1.,1.}){
            apply(branch()+a*54.34+b*(t*8.1),a,b,false);
            apply(branch()+a*48.21+b*(t*17.3),a,b,true);
        }
        apply({-114.63,-1.29,g},{1.,0.,0.},{0.,1.,0.},false);
    }
    static V3 kitBase(){return {-130.993,.68,g};}
    // The walls used for navigation, station fixtures and sweep checks
    // are derived here. A slope is the vector of actual ascent, not the
    // angle of a handrail. Every landing ends at a level walking surface.
    template<class F>static void deckBodies(F put){
        const V3 x(1.,0.,0.),y(0.,1.,0.),z(0.,0.,1.);
        for(int leg=0;leg<=2;++leg){
            const V3 along=leg?y:-x,across=z^along;
            const V3 start=leg?stairDatum(leg)+rot({-63.,p,f}):V3(-63.,p,f);
            const double run=16.*D::Tread,rise=16.*D::Rise;
            const double len=FMath::Sqrt(run*run+rise*rise);
            const V3 slope=(along*run+z*rise)/len,up=slope^across;
            for(int i=0;i<(leg?3:4);++i){
                auto origin=start+along*(i*(run+D::Break))+z*(i*rise);
                auto centre=origin+slope*(len*.5),end=origin+slope*len+along*(D::Break*.5);
                put(centre-up*.19,slope,{len*.5+.016,1.984,.19},0);
                put(end-z*.18,along,{D::Break*.5+.021,1.977,.18},0);
                for(double s:{-1.,1.}){
                    put(centre+across*(s*1.967)+z*1.187,slope,{.5*len+.617,.116,1.967},1);
                    put(end+across*(s*1.967)+z*1.27,along,{D::Break*.5+.08,.116,1.93},1);
                }
            }
        }
        for(int j=0;j<5;j++){
            auto l=route(j);
            put(l.m(l.length*.5,0.,-.18),l.a,{l.length*.5+.015,2.04,.18},0);
            for(double s:{-1.,1.})
                put(l.m(l.length*.5,s*1.921,1.683),l.a,{l.length*.5,.274,1.772},1);
        }
        for(int j:{0,1}){
            auto h=lounge(j);
            put(h.o-z*.19,h.a,{h.length*.5,h.breadth*.5,.19},0);
        }
        // Align the collision plane with the rail, including the end returns.
        put({-109.35,-.667,g+.732},x,{.139,7.67,.742},1);
        put(branch()-z*.19,x,{drum,drum,.19},0);
        boundaries([&](int id,V3 o,V3 axis,V3 inside,double span,double height){
            put(o+inside*.066+z*(height*.5),axis,{span*.5,.134,height*.5},1);});
        put(branch()+southeast()*59.84+z*2.76,southeast(),{.177,25.71,2.78},1);
        put({-130.296,p,g+.499},x,{1.465,3.647,.5},1);
        put({-130.094,p,g+2.428},x,{.244,3.755,1.603},1);
        put(kitBase()+V3(.40,0.,1.18),-y,{2.779,.44,1.18},1);
        benches([&](V3 o,V3 a,V3 b,bool desk){
            const double last=desk?3.3091:1.9584,hw=(last+3.3179)*.5;
            const V3 c=o+b*((last-3.3179)*.5);
            put(c-a*.19+z*.602,a,{.495,hw,.608},1);
            put(c+a*.31+z*.357,a,{.281,hw,.366},1);
        });
    }
    template<class F>static void illumination(F sample){
        Arcade::lighting([&](V3 o,V3 q,double cp,double r,bool warm){if(o.X>-93.)sample(o,q,cp,r,warm);});
        for(int i:{1,2}){
            for(int j=0;j<3;j++){
                auto centre=stairDatum(i)+rot({-D::stepAt(j*16)-2.52,p,f+(j*16+8)*D::Rise});
                sample(centre+V3(0.,0.,3.212),centre,189.,6.3,true);
            }
        }
        for(int i=0;i<5;i++){
            auto L=route(i);
            const int n=(L.bays+1)/2;
            for(int j=0;j<n;j++){
                auto o=L.m((j+.5)*L.length/n);
                // Aim from the two soffit strips into the opposite wash.
                // The centreline is matte, not a chain of white hotspots.
                const double side=(i+j)%2?1.:-1.;
                sample(o+V3(0.,0.,3.164)+L.b*(side*1.248),o-L.b*(side*.743),153.,7.33,i<2);
            }
        }
        sample(branch()+V3(0.,0.,3.873),branch(),471.,9.41,false);
        // A short task lamp under the counter canopy leaves the wall dark.
        sample({-129.31,-.28,10.83},{-130.28,.91,9.48},63.,3.41,true);
        // Two reflected task pools under the freight landing. No light
        // should be emitted by the glass or by the idle roller tracks.
        for(double s:{1.,-1.}){
            auto key=V3(-89.,7.4*s,15.231);
            sample(key,V3(-93.,3.91*s,-.371),1473.,23.16,false);
        }
        sample({-127.66,p,12.58},{-129.33,p,9.51},88.,6.55,true);
        for(int j:{0,1}){
            const auto h=lounge(j);
            const int count=j?5:4;
            for(double side:{-1.,1.})for(int i=0;i<count;i++){
                auto pt=h.m(side*(j?6.622:5.771),h.breadth*((i+.5)/count-.5),0.);
                const bool workbench=!j&&side<0.&&i>=2;
                sample(pt+V3(0.,0.,h.h-.643),pt+h.a*(side*.36),workbench?141.:(j?271.:265.),9.4,j||side<0.);
            }
        }
        auto e=southeast(),b=V3(-C,C,0.);
        for(double t:{-20.8,-10.4,0.,10.4,20.8}){
            auto o=branch()+e*59.+b*t;
            sample(o+V3(0.,0.,3.16),o-e*.63,64.,5.5,false);
        }
        for(double x:{-60.,-88.})sample({x,0.,15.12},{x,0.,0.},1613.,25.,false);
    }
};
