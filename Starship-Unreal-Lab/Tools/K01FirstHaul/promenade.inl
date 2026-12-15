// The dock shell and the public room use the same frame as the moving ship.
// The common deck, gangway, risers, posts and ramp arrive on the district.
// Fit out just the connected room. Nothing here alters the ship envelope.
struct Arcade:OrbitPier {
    explicit Arcade(Metal& w):OrbitPier(w){}
    static constexpr double p=Daybreak::WalkY,g=Daybreak::Gallery,f=Daybreak::WalkFloor;
    static constexpr double hatch=-56.1, shutter=.99, course=22.;
    static constexpr double roof=15.92;
    // Two captive shuttles use straight track, never a jump from end to end.
    // Tank exchange is utility traffic, independent of the player's freight.
    struct Run {double car,tank,carry,low,high;};
    static Run work(int track,double seconds){
        // Absolute dock time. Neither pausing nor changing view can fire a reset.
        const double cycle=seconds+(track?128.:0.);
        const double u=cycle-int(cycle/256.)*256.;
        const double t=u>128.?256.-u:u;
        const double forward=Daybreak::smooth((t-13.)/38.);
        const double back=Daybreak::smooth((t-68.)/40.);
        const double start=Daybreak::smooth((t-4.)/4.);
        const double stop=Daybreak::smooth((t-56.)/4.);
        // Hold the car still while the bottom hooks unload. Only the yoke
        // moves between release and departure. The same sequence in reverse
        // picks up the vessel at the other end.
        return {-119.3+238.6*(forward-back),-119.3+238.6*forward,
            2.48*(1.-start+stop),
            2.48*(1.-start+Daybreak::smooth((t-8.75)/4.)),
            2.48*(1.-Daybreak::smooth((t-51.25)/4.)+stop)};
    }
    static V3 truckAnchor(int track,int part,Run run,double& stretch){
        const int end=part>=5;
        double y=end?119.3:-119.3,z=Daybreak::Floor+.14;
        stretch=1.;
        if(part==0)y=run.car;
        else if(part==1){y=run.tank;z+=run.carry;}
        else{
            const double lift=end?run.high:run.low;
            if((part-2)%3==1)z+=lift;
            if((part-2)%3==2){
                stretch=(10.75-lift)/8.27;
                z+=16.08*(1.-stretch);
            }
        }
        return V3(track?-118.:-106.,y,z);
    }
    // Rolled-edge folded pans: outer face, finished length, backing thickness.
    void lid(int m,V3 c,double width,double depth,double thick){
        panel(m,c,X,Y,-Z,width,depth,thick,FMath::Min(.084,thick*.40),FMath::Min(.013,thick*.08));
    }
    void column(int m,double x,double y,double a,double b,double w,double d){
        hull(m,{x,y,a},{x,y,b},X,w,d,w,d,.13);
    }
    void rail(int m,V3 a,V3 b,double w=.052){
        spun(m,a,b,w*.5,w*.5,9);
    }
    // This grating stands up once the outer bay has sealed. It separates
    // the apron from the unstaffed freight conveyors behind the lock.
    void grate(){
        const double x=-49.79,base=Daybreak::Floor,left=-9.32,right=14.76;
        for(int k=0;k<12;k++){
            const double a=left+(right-left)*k/12.,b=left+(right-left)*(k+1)/12.;
            const V3 q{x,(a+b)*.5,base};
            column(Edge,x,a,base-.17,base+1.42,.164,.146);
            panel(Primer,q+Z*.25,Y,Z,X,b-a-.108,.5,.185,.046,.019);
            for(int t=0;t<6;t++){
                const V3 pos=q+Y*((t-2.5)*.301);
                hull(HardSteel,pos+Z*.44,pos+Z*1.35,Y,.09,.074,.09,.074);
            }
            hull(Edge,{x,a,base+1.385},{x,b,base+1.385},X,.164,.15,.164,.15);
            panel(Mark,q+V3(.01,0.,1.376),Y,Z,X,.79,.067,.057,.012,.004);
        }
        column(Edge,x,right,base-.17,base+1.42,.164,.146);
    }
    void leaf(double h){
        V3 centre{hatch,p+h*.472,f+1.308};
        panel(Primer,centre+X*.048,Y,Z,X,.944,2.612,.096,.025,.011);
        for(double k:{-1.,1.}){
            V3 a=centre+X*(k*.058);
            panel(Porcelain,a,Y,Z,k*X,.832,2.337,.024,.066,.009);
            panel(HardSteel,a+k*X*.019+Z*.25,Y,Z,k*X,.58,.984,.032,.119,.008);
            panel(Glass,a+k*X*.026+Z*.25,Y,Z,k*X,.518,.918,.018,.109,.004);
            panel(Edge,a+k*X*.027-Z*.886,Y,Z,k*X,.781,.38,.037,.025,.004);
            panel(Frost,a+k*X*.04-Y*(.379*h)+Z*.31,Y,Z,k*X,.031,1.167,.027,.009,.004);
        }
    }
    void neck(){
        for(double h:{-1.,1.}){
            // The freight guard disappears below the apron when ships
            // move. Retain fixed side rails right up to both gate pockets.
            const V3 footPlate{-49.20,14.399*h,Daybreak::Floor};
            panel(HardSteel,footPlate+Z*.094,X,Y,Z,1.168,.69,.204,.095,.02);
            for(double t:{-.467,.467}){
                const auto base=footPlate+X*t;
                hull(Edge,base+Z*.173,base+Z*1.598,Y,.119,.103,.083,.094,.153);
            }
            for(double height:{.73,1.602})
                rail(Edge,footPlate-X*.51+Z*height,footPlate+X*.51+Z*height,.093);
            panel(Primer,footPlate+Z*.461,X,Z,-h*Y,.873,.53,.09,.079,.016);
            // Lamp recess, bumper and return at both ends of the access lock.
            const V3 foot{-56.15,p+h*2.01,f};
            for(int k=0;k<6;++k){
                const V3 b=foot+X*(2.272*(k-2.5));
                panel(Porcelain,b+Z*1.687-Y*(h*.027),X,Z,-h*Y,2.256,3.25,.135,.104,.019);
                panel(Primer,b+Z*.42-Y*(h*.072),X,Z,-h*Y,2.255,.69,.137,.054,.014);
                panel(Seal,b+Z*2.99-Y*(h*.078),X,Z,-h*Y,2.17,.247,.144,.031,.009);
                panel(k==2?Lamp:Frost,b+Z*2.99-Y*(h*.086),X,Z,-h*Y,1.12,.036,.063,.025,.009);
                const V3 railFoot=b-Y*(h*.193)+Z*.94;
                rail(Edge,railFoot-X*1.135,railFoot+X*1.135,.063);
                for(double j:{-.78,.78}){
                    const auto leg=railFoot+X*j;
                    rail(HardSteel,leg,leg+Y*(h*.199)-Z*.089,.067);
                }
            }
            // Head and jamb pockets leave a 1.89 m clear sliding door.
            for(double k:{-1.,1.}){
                auto a=V3(hatch+k*.174,p+h*1.495,f+1.36);
                panel(HardSteel,a,Y,Z,k*X,1.096,2.73,.095,.036,.009);
                panel(Primer,a+X*(k*.04),Y,Z,k*X,.884,2.57,.067,.109,.015);
                panel(Edge,a+X*(k*.026)-Y*(h*.51),Y,Z,k*X,.119,2.714,.099,.026,.007);
                panel(Seal,a+X*(k*.062)-Y*(h*.176),Y,Z,k*X,.173,.555,.074,.033,.011);
                panel(Frost,a+X*(k*.071)-Y*(h*.176)+Z*.17,Y,Z,k*X,.069,.067,.039,.016,.004);
            }
            // Sill lighting leads to the break in the freight barrier.
            for(int k=0;k<9;k++){
                double x=-49.12+k*3.69;
                panel(Edge,{x,p+1.63*h,Daybreak::Floor+.012},X,Y,Z,3.665,.23,.037,.04,.01);
                panel(k%3?Mark:Lamp,{x,p+1.63*h,Daybreak::Floor+.019},X,Y,Z,3.41,.057,.018,.014,.003);
            }
            const V3 pier{-49.28,p+2.1*h,Daybreak::Floor};
            hull(Primer,pier,pier+Z*3.69,Y,.455,.51,.455,.51);
            panel(Edge,pier+X*.24+Z*1.75,Y,Z,X,.305,3.38,.267,.054,.026);
            panel(Frost,pier+X*.255+Z*1.94,Y,Z,X,.072,.419,.14,.024,.012);
        }
        lid(Primer,{-49.4,p,f+3.25},1.06,4.61,.459);
        lid(Frost,{-49.21,p,f+3.219},.181,3.157,.064);
        lid(HardSteel,{hatch,p,f+2.611},.478,4.15,1.04);
        lid(Lamp,{hatch,p,f+2.568},.238,1.78,.077);
        for(double x:{-61.79,-59.52,-57.25,-54.98,-52.71,-50.44}){
            lid(Primer,{x,p,f+3.389},2.253,4.13,.247);
            for(double h:{-1.,1.}){
                lid(Edge,{x,p+h*1.54,f+3.27},2.211,.511,.233);
                lid(Lamp,{x,p+h*1.54,f+3.251},1.61,.052,.061);
            }
        }
    }
    void stairs(int flights=4){
        // Standard 315 going, 155.6 rise. The underside of the structural
        // handrail throws a grazing light onto the tread and its toe line.
        for(int j=0;j<flights;++j){
            auto a=V3(-Daybreak::stepAt(16*j),p,f+16*j*Daybreak::Rise);
            auto b=a+V3(-16*Daybreak::Tread,0.,16*Daybreak::Rise);
            const V3 c=b-X*Daybreak::Break;
            const V3 along=(b-a).GetSafeNormal(),above=(Y^along).GetSafeNormal();
            for(double h:{-1.,1.}){
                const V3 in=Y*(-h);
                auto wall=[&](V3 u,V3 v,int pieces,bool flat){
                    const V3 s=u-in*2.163,t=v-in*2.163,dir=(t-s).GetSafeNormal();
                    const double width=(t-s).Size()/pieces;
                    hull(HardSteel,s+Z*1.68,t+Z*1.68,Y,.283,4.263,.283,4.263,.038);
                    auto fillet=[&](int m,double hh,double off,double thick,double hh2){
                        auto r=s+in*off+Z*hh,d=t+in*off+Z*hh;
                        hull(m,r,d,Y,thick,hh2,thick,hh2,.119);
                    };
                    fillet(Primer,.437,.173,.094,.77);
                    fillet(Porcelain,2.531,.171,.088,.578);
                    fillet(Edge,2.903,.205,.16,.227);
                    fillet(Seal,1.125,.186,.047,.691);
                    fillet(Edge,.752,.264,.171,.124);
                    fillet(HardSteel,1.247,.217,.134,.088);
                    for(int i=0;i<pieces;i++){
                        const auto o=s+dir*((i+.5)*width);
                        auto bed=[&](int m,double z,double d,double zspan,double dw,double thick,double n=.014){
                            auto start=o+Z*z+in*d;
                            hull(m,start-dir*(width*.5-dw),start+dir*(width*.5-dw),Y,thick,zspan,thick,zspan,n);
                        };
                        bed(Edge,1.777,.165,1.071,.006,.104,.041);
                        bed(j%2==1?Porcelain:Primer,1.749,.217,.986,.021,.055,.056);
                        bed(Primer,.399,.229,.557,.014,.069,.081);
                        bed(Edge,2.435,.195,.107,.021,.116);
                        bed(Primer,2.619,.215,.226,.017,.073);
                        if(flat){
                            // The service strip opens at the level landing.
                            // Locking turn, split and a ventilated toe kick.
                            auto offset=o+Z*1.77;
                            panel(Edge,offset+in*.267,X,Z,in,width-.063,1.071,.134,.073,.014);
                            panel(Porcelain,offset+in*.284,X,Z,in,width-.139,1.008,.041,.061,.006);
                            panel(Seal,offset+in*.292-Z*.066,X,Z,in,.99,.483,.031,.071,.004);
                            for(int n=-2;n<=2;n++)
                                panel(Edge,offset+in*.32-Z*(.066+.081*n),X,Z,in,.904,.067,.067,.015,.01);
                            panel(Mark,offset+in*.293+Z*.331,X,Z,in,.861,.045,.017,.014,.004);
                            for(double e:{-1.,1.}){
                                auto rim=offset+X*(.666*e)+in*.29;
                                panel(Edge,rim,X,Z,in,.114,.488,.087,.029,.012);
                                rail(Edge,rim+in*.053-Z*.092,rim+in*.053+Z*.092,.036);
                                for(double z:{-.093,.093})rail(HardSteel,rim+Z*z,rim+in*.058+Z*z,.032);
                            }
                        }
                        const auto shoe=o+in*.232+Z*.977;
                        // Two cast bosses sit between each tread stringer
                        // and the turned handrail, including the half landings.
                        rail(Edge,shoe-in*.037,shoe+in*.066,.134);
                        rail(Primer,shoe+in*.066,shoe+in*.198,.048);
                        rail(Edge,shoe+in*.198,shoe+in*.198+Z*.065,.048);
                        for(double z:{.153,.607}){
                            auto l=o+in*.27+Z*z-dir*(width*.5-.106);
                            rail(Edge,l-in*.014,l+in*.005,.034);
                        }
                        const auto lampTop=o+Z*.744+in*.308;
                        hull(Lamp,lampTop-dir*(width*.5-.087),lampTop+dir*(width*.5-.087),Y,.046,.033,.046,.033,.13);
                    }
                    V3 q=s+in*.43+Z*1.031;
                    rail(Edge,q,q+(t-s),.055);
                    rail(Seal,q+dir*.156,q+(t-s)-dir*.156,.062);
                    for(int edge:{0,1}){
                        auto pt=q+(t-s)*edge;
                        rail(Porcelain,pt-dir*.029,pt+dir*.028,.071);
                    }
                };
                wall(a,b,3,false);wall(b,c,1,true);
                const V3 l=a+Z*3.337+Y*(h*1.693);
                hull(Primer,l,l+(b-a),Y,.697,.522,.697,.522,.156);
                hull(Primer,l+(b-a),l+(c-a),Y,.697,.522,.697,.522,.156);
                const V3 d=Y*h*1.923+Z*1.646;
                hull(Edge,b+d-Z*1.59,b+d+Z*1.521,X,.123,.144,.179,.198,.24);
                hull(Edge,c+d-Z*1.59,c+d+Z*1.521,X,.119,.161,.147,.239,.23);
                // The flat landing cap catches the station's cool ceiling light.
                panel(Porcelain,c+d+in*.125+Z*.794,X,Z,in,.149,.696,.212,.037,.021);
                for(int k=0;k<16;k++){
                    int step=16*j+k;
                    V3 e(-Daybreak::stepAt(step),p+h*1.641,Daybreak::stepTop(step));
                    panel(HardSteel,e-X*.142+Z*.003,X,Y,Z,.227,.25,.027,.022,.004);
                    panel((k==0||k==15)?Lamp:Edge,e-X*.126+Z*.005,X,Y,Z,.026,.182,.012,.011,.002);
                }
            }
            hull(Edge,a+Z*3.716,b+Z*3.716,Y,3.166,.562,3.166,.562);
            lid(Primer,(c+b)*.5+Z*3.37,Daybreak::Break+.147,4.16,.477);
            lid(Edge,(c+b)*.5+Z*3.305,1.266,3.056,.223);
            lid(Seal,(c+b)*.5+Z*3.279,1.222,2.011,.11);
            for(double x:{-.471,.471})
                lid(Lamp,(c+b)*.5+Z*3.261+X*x,.093,1.928,.111);
            for(int l=0;l<4;l++){
                auto center=a+(b-a)*((l+.5)*.25)+Z*3.449;
                panel(HardSteel,center,along,Y,-above,1.397,2.868,.13,.061,.019);
                panel(Porcelain,center-above*.033,along,Y,-above,1.378,2.733,.085,.078,.013);
                if(l==1){
                    panel(Edge,center-above*.081,along,Y,-above,.152,1.263,.12,.048,.013);
                    panel(Frost,center-above*.092,along,Y,-above,.047,1.189,.076,.018,.005);
                }
            }
        }
    }
    // Separate safety glass batch. Mullions and cap rails share the exact
    // anchor spacing. No opaque panel is hidden under the glazing.
    void guardLites(){
        constexpr int count=7;
        const double start=Daybreak::stepAt(Daybreak::Steps),span=(130.-start)/count;
        for(int i=0;i<count;i++)for(double sign:{-1.,1.})
            for(int j=0;j<3;j++){
                const V3 at(-start-(i+(j+.5)/3.)*span,p+2.307*sign,g+.632);
                panel(Glass,at,X,Z,Y*sign,span/3.-(j==1?.012:.131),.868,.019,.011,.003);
            }
    }
    void bridge(){
        // The central half of the bridge exposes both goods tracks. Each
        // haunch takes two panels, with ducts in the hollow and cable tray above.
        constexpr int count=7;
        const double start=Daybreak::stepAt(Daybreak::Steps),span=(130.-start)/count;
        for(int i=0;i<=count;i++){
            const double x=-start-i*span;
            auto at=[&](double dy,double h){return V3(x,p+dy,g+h);};
            for(double s:{-1.,1.}){
                const V3 foot=at(s*2.274,0.),knee=at(s*2.272,2.583),ridge=at(s*1.69,3.197);
                hull(Primer,foot,knee,X,.173,.163,.237,.197,.223);
                hull(Primer,knee,ridge,X,.245,.223,.217,.19,.158);
                hull(Edge,ridge,at(0.,3.197),X,.226,.212,.196,.245,.089);
                hull(Edge,knee-Y*(s*.084)-Z*.087,ridge-Y*(s*.038)-Z*.091,X,.122,.082,.133,.122,.114);
                column(HardSteel,x,p+s*2.274,g+.004,g+.422,.327,.294);
                column(Edge,x,p+s*2.274,g+.348,g+.424,.34,.309);
                rail(Edge,at(s*2.216,1.116),at(s*2.331,1.116),.086);
                for(double h:{-1.,1.})for(double z:{.197,.303}){
                    auto t=at(s*2.141,z)+X*(h*.094);
                    rail(Edge,t-Y*s*.029,t+Y*s*.031,.061);
                }
                if(i==count)continue;
                const V3 c=at(0.,0.)-X*(span*.5);
                panel(HardSteel,c+Y*(s*2.5)-Z*.216,X,Z,-Y*s,span,.66,.174,.095,.021);
                panel(Primer,c+Y*(s*2.189)+Z*.135,X,Z,-Y*s,span-.232,.218,.178,.048,.016);
                panel(Seal,c+Y*(s*2.198)+Z*.21,X,Z,-Y*s,span-.235,.032,.176,.012,.005);
                rail(Edge,at(s*2.298,1.116),at(s*2.298,1.116)-X*span,.043);
                rail(HardSteel,at(s*2.297,1.087),at(s*2.297,1.087)-X*span,.019);
                for(int j=1;j<=2;j++){
                    V3 q=c+Y*(s*2.298)+X*((j-1.5)*span/3.);
                    for(double z:{.215,1.079}){
                        panel(Edge,q+Z*z-X*.004-Y*(s*.034),X,Z,-Y*s,.116,.049,.066,.011,.006);
                    }
                    rail(Edge,q+X*.063+Z*1.116,q-X*.063+Z*1.116,.055);
                }
                // Cover the lighting service run with a continuous folded
                // skirt. Only the ends of the bridge have a threshold lamp.
                auto shoe=c+Y*(s*2.168)+Z*.162;
                panel(Primer,shoe,X,Z,-Y*s,span-.223,.127,.092,.009,.005);
                panel(Edge,shoe-Z*.049-Y*(s*.013),X,Z,-Y*s,span-.249,.021,.052,.005,.004);
                if(i==0||i==count-1){
                    auto edge=shoe+X*((i?-.42:.42)*span)-Y*(s*.014);
                    panel(Seal,edge,X,Z,-Y*s,.341,.087,.055,.018,.007);
                    panel(Lamp,edge-Y*(s*.009),X,Z,-Y*s,.212,.027,.019,.007,.003);
                }
                rail(Primer,at(s*1.89,3.151),at(s*1.89,3.151)-X*span,.126);
                rail(Edge,at(s*2.012,3.084),at(s*2.012,3.084)-X*span,.091);
                if(s<0)continue;
                lid(HardSteel,c+Z*3.165,span+.013,3.461,.357);
                for(double h:{-1.,1.}){
                    lid(Primer,c+Z*3.119+Y*(h*.91),span-.195,1.557,.171);
                    lid(Seal,c+Z*3.082+Y*(h*1.191),span-.24,.143,.079);
                    for(int j=-1;j<=1;j++){
                        auto u=c+Z*3.071+Y*(h*1.191)+X*(j*.307*span);
                        lid((j==0||(i==0&&j>0)||(i==count-1&&j<0))?Lamp:Edge,u,span*.293,.053,.065);
                        lid(Edge,u-Y*(h*.513),span*.301,.849,.112);
                        lid(Primer,u-Y*(h*.513)-Z*.013,span*.282,.799,.099);
                    }
                }
                for(int j=0;j<=4;j++){
                    double x0=span*(j-2.)/5.;
                    for(double h:{-1.,1.}){
                        auto p0=c+X*x0+Y*(h*.965)+Z*.042;
                        panel(HardSteel,p0,X,Y,Z,span*.2-.012,1.887,.068,.019,.006);
                        panel(Primer,p0+Z*.004,X,Y,Z,span*.2-.038,1.846,.051,.032,.004);
                        panel(Seal,p0+Y*(h*.767)+Z*.005,X,Y,Z,span*.2-.067,.276,.043,.037,.004);
                        for(double k:{-.089,0.,.089})
                            panel(Edge,p0+Y*(h*.764+k)+Z*.007,X,Y,Z,span*.2-.081,.061,.018,.011,.005);
                    }
                }
                panel(Edge,c+Z*.049,X,Y,Z,span-.012,.117,.108,.023,.005);
                for(double h:{-1.,1.}){
                    panel(Porcelain,c+Y*(h*1.469)+Z*.052,X,Y,Z,span-.019,.052,.066,.016,.003);
                    panel(Edge,c+Y*(h*2.019)+Z*.049,X,Y,Z,span-.044,.209,.109,.025,.009);
                }
            }
        }
        // One rolled fire collar terminates the tram crossing on either
        // landing. Keep the 4.00 m clearway open from both directions.
        for(double x:{-start,-130.}){
            const V3 base(x,p,g);
            auto cut=[&](double q,double half,double h,double n){
                for(double s:{-1.,1.}){
                    auto u=base+Y*s*half;
                    hull(Primer,u+Z*.025,u+Z*(h-.395),X,q,n,q,n,.223);
                    auto shoulder=u+Z*(h-.395);
                    hull(Primer,shoulder,shoulder-Y*s*.421+Z*.395,X,q,n,q,n,.082);
                    hull(Primer,shoulder-Y*s*.421+Z*.395,base+Z*h,X,q,n,q,n,.075);
                    column(Edge,u.X,u.Y,g+.023,g+.415,q+.082,n+.037);
                    column(HardSteel,u.X,u.Y,g+.387,g+.445,q+.094,n+.045);
                }
            };
            cut(.693,2.171,2.956,.217);
            for(double fwd:{-1.,1.}){
                const V3 frame=base+X*(fwd*.363);
                for(double s:{-1.,1.}){
                    auto origin=frame+Y*s*2.169;
                    auto mid=origin+Z*2.528;
                    hull(Edge,origin+Z*.441,mid,X,.063,.119,.063,.119,.196);
                    hull(Edge,mid,mid-Y*s*.423+Z*.417,X,.063,.119,.063,.119,.194);
                    if(s*fwd<0.)continue;
                    auto latch=origin+Z*1.119;
                    panel(HardSteel,latch+X*fwd*.052,Y,Z,X*fwd,.162,.657,.109,.019,.015);
                    panel(Edge,latch+X*fwd*.065,Y,Z,X*fwd,.132,.605,.047,.023,.013);
                    panel(Seal,latch+X*fwd*.073,Y,Z,X*fwd,.077,.435,.016,.029,.003);
                    for(double h:{-.19,.19}){
                        auto foot=latch+Z*h+X*fwd*.072;
                        rail(Primer,foot,foot+X*(fwd*.088),.046);
                    }
                    rail(Primer,latch+X*(fwd*.16)+Z*.197,latch+X*(fwd*.16)-Z*.197,.039);
                }
                panel(Primer,frame+Z*2.816,Y,Z,X*fwd,3.511,.431,.776,.127,.038);
                panel(HardSteel,frame+X*(fwd*.016)+Z*2.851,Y,Z,X*fwd,2.316,.361,.091,.029,.019);
                panel(Edge,frame+X*(fwd*.027)+Z*2.851,Y,Z,X*fwd,2.269,.334,.048,.025,.006);
                panel(Seal,frame+X*(fwd*.039)+Z*2.851,Y,Z,X*fwd,2.223,.301,.021,.021,.002);
            }
            lid(Edge,base+Z*2.541,.961,3.21,.117);
            lid(Lamp,base+Z*2.527,.081,2.916,.073);
            for(double d:{-1.,1.})
                panel(Edge,base+X*(d*.278)+Z*.057,X,Y,Z,.23,4.201,.014,.007,.002);
        }
        // Outside the covered walkway, close the cargo space, leaving a
        // full-height opening along both tracks and one to each ship.
        for(int i=-4;i<=4;i++){
            const double y=p+8.82*i;
            // Car lights and their frame are on the continuous warehouse roof.
            if(i>2||i< -1){
                panel(Edge,{-94.62,y,7.6},Y,Z,-X,8.801,20.,.74,.19,.09);
                for(int k=-1;k<2;k++)
                    panel(Primer,{-94.82,y+k*2.88,5.13},Y,Z,-X,2.773,12.34,.46,.087,.038);
            }
            // Side openings stop at the glazed deck. Align stiffeners with
            // the cross beams so neither end of the concourse opens to space.
            if(i!=0){
                panel(HardSteel,{-129.938,y,12.47},Y,Z,X,8.888,10.862,1.17,.027,.009);
                panel(Primer,{-129.73,y,11.021},Y,Z,X,8.786,6.555,.553,.325,.071);
                for(double z:{8.93,13.341})panel(Edge,{-129.49,y,z},Y,Z,X,8.832,.132,.521,.039,.013);
            }
            if(i> -2&&i<3){
                panel(Primer,{-94.89,y,15.857},Y,Z,-X,8.888,4.835,.982,.12,.026);
                if(i==-1)panel(HardSteel,{-94.77,y,6.35},Y,Z,-X,9.066,15.99,1.181,.059,.021);
            }
            panel(Primer,{-129.48,y,2.73},Y,Z,X,8.81,9.79,.68,.091,.062);
            for(int d:{-1,1}){
                const V3 a{-129.16,y+d*1.91,3.37};
                panel(HardSteel,a,Y,Z,X,3.751,7.631,.77,.491,.083);
                for(int h=0;h<6;h++)
                    panel(Edge,a+X*.064+Z*(h*.683-2.427),Y,Z,X,3.104,.618,.194,.082,.032);
            }
        }
    }

// Deep reveals carry the utilities between frame bays. Only the inspection
// catches and soft trims sit proud at hand level.
    // Keep a single clear, level crossing. The service island faces
    // arriving traffic and ties back to the roof, never a roof on a roof.
    static constexpr double benchX=-140.4;
    void booths(){
        const V3 O(-145.,p,g);
        auto face=[&](int m,V3 a,double w,double h,double d,double bevel=.07){
            panel(m,a,Y,Z,X,w,h,d,bevel,FMath::Min(d*.22,.014));
        };
        for(double side:{-1.,1.}){
            const V3 c(benchX,p+side*6.15,g+.05);
            auto beam=c-X*1.25;
            for(double h:{-1.,1.}){
                auto col=beam+Y*(h*3.548);
                const V3 up=col-X*.133+Z*2.29;
                const V3 cleat=col-X*.74+Z*2.767;
                const V3 head=col-X*1.83+Z*5.919;
                hull(Primer,col-Z*.035,up,Y,.197,.344,.219,.294,.147);
                hull(Edge,up,cleat,Y,.223,.296,.192,.28,.176);
                hull(HardSteel,cleat,head,Y,.143,.188,.274,.319,.122);
                hull(Primer,head-Z*.556,head+Z*1.08,Y,.224,.338,.399,.619,.14);
                hull(Edge,up+Z*.056,up+X*.682+Z*.341,Y,.211,.261,.154,.188);
                rail(Edge,col+X*.163+Z*.232,up+X*.205-Z*.084,.099);
                face(HardSteel,col+V3(.173,0.,.283),.296,.599,.484,.04);
                for(double off:{.157,.378})
                    rail(Edge,col+V3(.165,0.,off),col+V3(.191,0.,off),.071);
                column(Edge,col.X,col.Y,col.Z-.016,col.Z+.128,.744,.431);
                panel(Seal,col+Z*.028,X,Y,Z,.844,.547,.052,.101,.013);
                auto jamb=up+V3(.201,0.,-.436);
                face(Edge,jamb,.105,.308,.229,.013);
            }
            // One extruded track ties the hangers together. The underside of
            // the forward flange is the reading light for the whole bench.
            const auto root=beam+V3(-.102,0.,2.271);
            hull(Edge,root-Y*3.593,root+Y*3.593,X,.293,.261,.293,.261);
            const auto cove=beam+V3(.434,0.,2.569);
            hull(Primer,cove-Y*3.631,cove+Y*3.631,X,.188,.202,.188,.202,.21);
            hull(Edge,cove-Y*3.605+Z*.069,cove+Y*3.605+Z*.069,X,.314,.053,.314,.053);
            for(double t:{-1.,1.}){
                auto a=cove+Y*(1.621*t)-Z*.102;
                lid(Seal,a,.148,3.241,.031);
                lid(Lamp,a-Z*.007,.052,3.185,.012);
            }
            // Slotted backs carry power, a tray for dispatch tags and an
            // open view to the concourse. Keep the aisle above seated eye height.
            for(int j=-3;j<=3;++j){
                const auto u=beam+Y*(.977*j);
                face(Primer,u+X*.142+Z*.474,.972,.947,.304,.016);
                panel(Edge,u-X*.177+Z*.511,Y,Z,-X,.967,.827,.024,.014,.004);
                for(double h:{-1.,1.}){
                    auto t=u+Y*(h*.371);
                    rail(Edge,t+Z*.92,t+V3(-.052,0.,1.189),.041);
                }
                panel(Porcelain,u+V3(-.054,0.,1.21),X,Y,Z,.382,.963,.075,.033,.012);
                if(j%3==0)rail(Edge,u+Z*1.202,u+V3(-.106,0.,2.331),.089);
            }
            // Lockers continue to the ends of the hall, with an
            // accessible bench-height stainless packing shelf in the bay.
            const V3 base=O+V3(-11.815,side*15.102,.05);
            for(int k=-4;k<=4;k++){
                const V3 u=base+Y*(k*.869);
                face(HardSteel,u+Z*1.69,.872,3.424,1.651);
                // One folded locker door, a latch and a clean gasket line.
                // Luggage goes in the lower two rows. The return above is
                // the duct for the wash light, beyond a passenger's reach.
                face(Primer,u+X*.039+Z*2.76,.868,.927,.111,.012);
                for(double z:{.641,1.692}){
                    face(Primer,u+X*.121+Z*z,.855,1.041,.137,.013);
                    face(Seal,u+V3(.125,-.333,z+.113),.093,.202,.021,.023);
                    auto grip=u+V3(.169,-.333,z+.113);
                    rail(Edge,grip-Z*.073,grip+Z*.073,.023);
                    for(double s:{-1.,1.})
                        rail(HardSteel,grip+Z*(s*.069),grip+Z*(s*.069)-X*.066,.023);
                }
            }
            lid(Edge,base+V3(.09,0.,3.255),1.362,8.079,.442);
            lid(Frost,base+V3(.358,0.,3.202),.202,7.634,.108);
            for(double h:{-1.,1.})column(Edge,base.X,base.Y+h*4.056,g,g+3.771,.588,.342);
        }
    }
    void overlook(){
        const V3 o(-145.,p,g);
        // Fold down the free ends of the branching ceiling ribs into a
        // longitudinal lintel. The inboard columns tie it into the cill.
        for(double d:{-1.,1.}){
            auto start=o+X*(13.53*d)+Z*3.626;
            auto edge=[&](int mat,double x,double z,double a,double b){
                V3 v=start+X*(x*d)+Z*z;hull(mat,v-Y*22.4,v+Y*22.4,X,a,b,a,b);
            };
            edge(Primer,.044,.09,.894,.755);
            edge(Edge,-.43,-.179,.198,.275);
            edge(Lamp,-.509,-.25,.031,.054);
            for(int k=-3;k<=0;k++){
                auto a=V3(-145.+12.55*d,(k+.5)*11.,g+.049);
                auto b=a+Z*3.61;
                column(Primer,a.X,a.Y,g+.021,g+.592,1.989,2.59);
                column(Edge,a.X,a.Y,g+.149,g+.319,2.077,2.643);
                column(Seal,a.X,a.Y,g+.558,g+.646,1.73,2.226);
                hull(HardSteel,a+Z*.56,b,X,1.55,2.178,1.761,2.351,.239);
                hull(Primer,b-Z*.411,b+Z*1.851,X,1.711,2.147,3.092,3.724,.173);
                for(double h:{-1.,1.}){
                    V3 v=a+Y*(h*.594)-X*(d*.787);
                    hull(Edge,v+Z*.578,v+Z*3.35-X*(d*.081),X,.185,.219,.237,.233,.19);
                    // End the lining in the cill rather than concealing
                    // the face of the pier with a stack of backlit plates.
                    const V3 r=a+Y*(h*1.094);
                    hull(Edge,r+Z*.64,r+Z*3.423,Y,.146,.593,.238,.658);
                }
                // Floor-facing downlight at the springing of the pier.
                const auto task=b-X*(d*1.193)-Z*.246;
                lid(Edge,task,.66,1.162,.146);
                lid(Frost,task-Z*.009,.087,.844,.017);
            }
        }
    }
    void floorFinish(){
        const V3 o(-145.,p,g);
        // Structural floor sits 33 mm below all removable panels. The
        // central course doubles as a wireway, with blue glazed inserts.
        constexpr double across=30./16.,seg=44./20.;
        for(int row=0;row<20;row++){
            for(int col=0;col<16;col++){
                const int i=col<8?7-col:col-8, j=row<10?9-row:row-10;
                const V3 v=o+Y*(seg*(row-9.5))+X*(across*(col-7.5))+Z*.05;
                const bool aisle=(j==0 || i==0), rest=(i==2&&col>=8&&j>0&&j<5);
                if(rest){
                    // Each seat foundation occupies four tiles. Mill the
                    // socket with the surrounding floor and trim all edges
                    // square to its neighbours, down to both corner joints.
                    panel(HardSteel,v-Z*.009,X,Y,Z,across-.007,seg-.008,.071,.047,.003);
                    panel(Edge,v-Z*.005,X,Y,Z,across-.049,seg-.038,.016,.026,.002);
                    panel(Primer,v,X,Y,Z,across-.067,seg-.057,.017,.024,.003);
                    for(double sign:{-1.,1.}){
                        auto trim=v+X*(sign*(across*.5-.081));
                        panel(Edge,trim+Z*.002,X,Y,Z,.061,seg-.106,.023,.018,.002);
                        for(double dock:{-.947,.947})
                            panel(HardSteel,trim+Y*dock+Z*.003,X,Y,Z,.029,.069,.012,.012,.002);
                    }
                }else panel(i==7?HardSteel:aisle?Primer:Porcelain,v,X,Y,Z,across-.007,seg-.008,.071,.047,.003);
                if(j==0||i==0){
                    const double s=(j==0?(row==10):(col==8))?1.:-1.;
                    const V3 A=j==0?X:Y,B=j==0?Y:X;
                    const double w=j==0?across:seg,d=j==0?seg:across;
                    const V3 u=v+B*(s*(d*.5-.126));
                    if(i||j){
                        panel(Seal,u+Z*.001,A,B,Z,w-.012,.157,.021,.019,.002);
                        panel(Mark,u+Z*.002,A,B,Z,w-.024,.066,.011,.016,.002);
                        panel(Edge,u+B*(s*.047)+Z*.003,A,B,Z,w-.024,.014,.013,.004,.001);
                    }
                    // Grouped transverse treads at the bridge and crossings.
                    if((j==0&&(i==6||i==1))||(i==0&&j==1))
                    for(int k=-2;k<=2;k++){
                        const V3 strip=v+A*(k*.091);
                        panel(Edge,strip+Z*.001,A,B,Z,.042,d-.813,.016,.01,.002);
                    }
                }
                if(i==1&&j>0&&j%2==0){
                    auto q=v+X*(col<8?.412:-.412);
                    panel(Edge,q+Z*.001,X,Y,Z,.803,1.834,.016,.056,.005);
                    panel(HardSteel,q+Z*.002,X,Y,Z,.782,1.799,.011,.044,.003);
                    panel(Primer,q+Z*.003,X,Y,Z,.746,1.745,.012,.035,.004);
                    for(double h:{-1.,1.}){
                        panel(Seal,q+Y*(h*.682)+Z*.004,X,Y,Z,.261,.099,.012,.029,.003);
                        panel(Edge,q+Y*(h*.692)+Z*.005,X,Y,Z,.209,.029,.007,.007,.002);
                    }
                }
            }
        }
    }
    // The turnback map and clock run along the upper shoulder. The central
    // window is the actual inventory notice in game, lit by the case.
    void serviceDesk(){
        const V3 m(-158.45,p,g+.05);
        for(double h:{-1.,1.}){
            auto base=m+Y*(h*5.452);
            for(int k=-1;k<=1;k++){
                const V3 v=base+Y*(k*1.942*h),a=v+V3(1.587,0.,.204);
                panel(Seal,a,Y,Z,X,1.946,.401,1.936,.044,.012);
                panel(Primer,a+Z*.382,Y,Z,X,1.925,.746,1.962,.075,.026);
                panel(Edge,a+Z*.681+X*.156,Y,Z,X,1.915,.113,.266,.031,.011);
                panel(Porcelain,v+V3(.844,0.,.997),X,Y,Z,2.082,1.928,.105,.074,.026);
                for(double n:{-1.,1.}){
                    panel(HardSteel,a+V3(.038,n*.464,.207),Y,Z,X,.892,.546,.091,.042,.009);
                    panel(Edge,a+V3(.064,n*.464,.217),Y,Z,X,.799,.481,.083,.033,.011);
                    panel(Seal,a+V3(.078,n*.464,.355),Y,Z,X,.337,.052,.061,.018,.006);
                }
                // Ticket return mouth. The PVD edge belongs to the full
                // folded counter rather than a floating flat display.
                auto box=v+V3(.572,0.,1.648);
                panel(HardSteel,box,Y,Z,X,1.891,1.331,1.131,.174,.034);
                panel(Edge,box+X*.083,Y,Z,X,1.751,1.219,.133,.094,.025);
                panel(Primer,box+X*.129+Z*.081,Y,Z,X,1.633,.866,.199,.069,.016);
                panel(Seal,box+X*.19-Z*.272,Y,Z,X,1.485,.278,.217,.089,.017);
                panel(Glass,box+X*.162+Z*.125,Y,Z,X,.817,.469,.133,.064,.013);
                panel(k?Edge:Mark,box+X*.21+Z*.081+Y*.609,Y,Z,X,.149,.211,.151,.031,.012);
                panel(Edge,box+V3(.23,0.,-.363),X,Y,Z,.462,1.354,.061,.018,.013);
                panel(Seal,box+V3(.134,0.,.518),Y,Z,X,1.312,.063,.087,.023,.006);
                for(int s=0;s<5;s++)panel(Primer,box+V3(.178,-.501+s*.228,.516),Y,Z,X,.199,.039,.082,.012,.006);
                lid(Primer,v+V3(.44,0.,2.844),1.856,1.946,.469);
                lid(Lamp,v+V3(.941,0.,2.809),.089,1.851,.214);
            }
            auto post=m+Y*(h*2.381);
            hull(Primer,post+X*.626,post+X*.077+Z*1.284,Y,.414,.832,.363,.542,.212);
            panel(Mark,post+V3(.254,0.,2.731),Y,Z,X,.877,.117,.391,.034,.007);
        }
    }
    void gallery(){
        const V3 O{-145.,p,g};
        // A ribbon of top light picks out the circulation axis. The two
        // thick service spines carry recessed shelves, ducts and signs.
        for(int k=-4;k<=4;k++){
            const V3 s=O+Y*(4.95*k);
            lid(HardSteel,s+Z*(roof-g),30.01,4.949,1.57);
            lid(Edge,s+Z*6.871,5.694,4.936,.847);
            for(double h:{-1.,1.}){
                const V3 u=s+X*(h*2.47);
                lid(Primer,u+Z*6.387,.623,4.952,1.07);
                lid(Lamp,u+Z*6.359,.077,3.619,.088);
                panel(Primer,s+V3(14.515*h,0.,6.16),Y,Z,-X*h,4.94,2.75,1.037,.174,.032);
                const V3 a=s+X*(h*3.6)+Z*6.85,b=s+X*(h*10.7)+Z*5.43;
                hull(Primer,a,b,Y,4.937,.809,4.937,.897,.076);
                for(double d:{-1.,1.}){
                    const V3 r=a+Y*(d*2.26)-Z*.461,t=b+Y*(d*2.26)-Z*.46;
                    hull(Edge,r,t,Y,.187,.237,.187,.236);
                    hull(Porcelain,t,s+V3(h*13.801,d*2.26,3.449),Y,.279,.449,.279,.248);
                }
                lid(Porcelain,s+X*(h*12.3)+Z*4.872,4.729,4.94,.91);
                lid(Seal,s+X*(h*9.21)+Z*4.967,.75,4.942,.9);
                lid(k%3?Lamp:Frost,s+X*(h*9.21)+Z*4.942,.163,3.15,.24);
            }
            for(int i=0;i<3;i++){
                lid(i==1?Primer:Porcelain,s+X*((i-1)*1.391)+Z*6.753,1.357,4.807,.269);
            }
            const auto w=s-X*13.986;
            panel(HardSteel,w+Z*2.74,Y,Z,X,4.96,5.89,1.11,.12,.051);
            for(double h:{-1.,1.}){
                const auto panelAt=w+Y*(h*1.231)+Z*2.46;
                panel(Porcelain,panelAt+X*.073,Y,Z,X,2.407,4.628,.217,.146,.046);
                panel(Edge,panelAt+X*.14-Z*1.757,Y,Z,X,2.36,.88,.152,.116,.031);
                panel(Primer,panelAt+X*.191-Z*1.761,Y,Z,X,2.234,.67,.097,.082,.019);
            }
            if(k==0)continue;
            const V3 v=s+X*14.56;
            column(Edge,v.X,v.Y-2.376,g,g+4.893,.314,.214);
            column(Primer,v.X,v.Y-2.376,g+.047,g+1.17,.473,.297);
            for(double z:{.232,.63,1.096}){
                const auto a=v-X*.191+Z*z;
                hull(z<.4?Primer:Edge,a-Y*2.487,a+Y*2.487,X,z<.4?.21:.084,z<.4?.4:.078,z<.4?.21:.084,z<.4?.4:.078);
            }
            panel(HardSteel,v+Z*4.178,Y,Z,-X,4.96,1.49,.965,.02,.01);
            panel(Edge,v+Z*3.533-X*.38,Y,Z,-X,4.846,.235,1.042,.047,.022);
            panel(Lamp,v+Z*3.533-X*.408,Y,Z,-X,3.801,.083,.207,.027,.009);
        }
        // Forward station-services display on two rigid jambs.
        for(double h:{-1.,1.}){
            V3 point=O+Y*(h*2.174)-X*13.59;
            column(Primer,point.X,point.Y,g+.049,g+4.922,.703,.328);
            panel(Lamp,point+X*.338+Z*2.51,Y,Z,X,.123,3.149,.117,.034,.013);
        }
        panel(Edge,O+V3(-13.532,0.,2.246),Y,Z,X,4.179,2.048,.59,.228,.014);
        panel(Glass,O+V3(-13.49,0.,2.246),Y,Z,X,3.958,1.908,.093,.18,.017);
        // Closed cross-passage pressure doors mark the edge of this
        // pressure zone; the corridor axes stay open in the shared shell.
        for(double h:{-1.,1.}){
            V3 a=O+Y*(course*h);
            panel(HardSteel,a+Z*3.94,X,Z,-Y*h,29.03,8.09,.685,.025,.009);
            for(int k=-2;k<=2;k++){
                auto q=a+X*(5.612*k)-Y*(h*.22);
                panel(Primer,q+Z*2.782,X,Z,-Y*h,5.579,5.554,.376,.198,.071);
                for(double d:{-1.,1.}){
                    auto r=q+X*(d*1.354)-Y*(h*.061)+Z*1.948;
                    panel(k?Edge:HardSteel,r,X,Z,-Y*h,2.58,3.819,.271,.154,.037);
                    panel(k?Primer:Porcelain,r-Y*(h*.091)+Z*.291,X,Z,-Y*h,2.44,3.054,.143,.141,.021);
                    if(!k)panel(Glass,r-Y*(h*.131)+Z*.025,X,Z,-Y*h,1.927,.44,.111,.049,.015);
                }
            }
        }
        // Balcony guard ends rake into the bridge uprights.
        for(double h:{-1.,1.})rail(Edge,O+V3(14.38,h*2.47,1.085),O+V3(15.07,h*2.32,.973),.093);
    }
    template<typename L>static void lighting(L light){
        for(double x:{-52.61,-60.21})light({x,p,1.49},{x,p,f},97.,6.82,true);
        for(int j=0;j<4;j++){
            const V3 centre(-Daybreak::stepAt(16*j)-2.52,p,f+(16*j+8)*Daybreak::Rise);
            light(centre+V3(0,0,3.201),centre,203.,6.17,true);
        }
        light({-91.098,p,g+2.49},{-87.51,p,g+.091},151.,6.1,true);
        light({-129.95,p,g+2.461},{-134.29,p,g+.03},168.,8.031,true);
        for(double x:{-96.,-108.,-120.,-131.})light({x,p,g+2.944},{x,p,g},265.,10.51,true);
        for(double x:{-106.,-118.})for(double t:{-17.,6.})light({x,p+t,11.61},{x,p+t+5.,Daybreak::Floor},1001.,25.,false);
        for(double x:{-106.,-118.}){
            light({x,p-21.,7.68},{x,p-32.,2.041},942.,16.407,true);
            light({x,p-7.,7.514},{x,p-17.22,.44},442.,16.407,false);
        }
        for(double x:{-153.9,-138.6})for(double t:{-15.,-4.89,4.89,15.})
            light({x,p+t,g+4.821},{x-1.09,p+t,g},x> -144.?224.:156.,12.04,x> -144.);
        for(double t:{-6.15,6.15})light({-156.826,p+t,g+2.58},{-157.606,p+t,g+.871},64.,5.122,true);
        for(double t:{-6.15,6.15})
            light({-139.721,p+t+2.613,g+1.855},{-140.509,p+t+2.613,g+.42},25.,3.5,true);
        for(double t:{-6.15,6.15}){
            light({-139.673,p+t,g+2.45},{-140.14,p+t,g+.51},56.,5.14,true);
            light({-155.85,p+t*(15.1/6.15),g+3.15},{-156.81,p+t*(15.1/6.15),g+.71},90.,6.53,false);
        }
        light({-148.,p,g+5.96},{-145.,p,g},186.,12.,true);
        light({-154.5,p,g+4.19},{-158.8,p,g+2.28},116.,9.,false);
    }
    void build(){neck();stairs();bridge();gallery();booths();overlook();serviceDesk();}
};
