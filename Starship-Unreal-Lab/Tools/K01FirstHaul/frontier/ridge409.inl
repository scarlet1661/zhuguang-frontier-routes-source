    // T0020. All distances in metres, in the *fixed* survey frame. The
    // flight datum, wheel boxes and the walkable collision floor stay put.
    void ridgeDeck(){
        constexpr double floorZ=-1.655;
        auto line=[&](int m,double a,double b,double x,double y,double w,double level=.014){
            const auto v=V3(x-a,y-b,0.);
            auto d=v.GetSafeNormal();
            const auto c=V3(.5*(a+x),.5*(b+y),floorZ+level);
            const auto l=d*(v.Size()*.5),s=(Z^d)*(w*.5);
            quad(m,c-s-l,c-s+l,c+s+l,c+s-l,Z);
        };
        // 02 has the authored broken gold outline. 01 is displaced by 42 m
        // along the axis, never scaled. Leave both stair and cargo cuts open.
        constexpr double aft=-13.58,nose=11.828;
        for(double x:{-42.,0.}){
            if(x<0.){
                for(double p:{aft,nose})line(Mark,x+p,-7.72,x+p,7.72,.30);
                for(double y:{-7.57,7.57}){
                    line(Mark,x+aft+.15,y,x-1.65,y,.30);
                    line(Mark,x+1.65,y,x+nose-.15,y,.30);
                }
            }
            // Hold-short returns on the unloaded flanks of the turn pad.
            // Recessed lenses mark the four corners in poor contrast. They
            // show the concrete limit, not a clearance or runway centreline.
            for(double s:{-1.,1.})for(double t:{-1.,1.}){
                double u=x+(s>0.?nose:aft)+s*.76,v=t*8.42;
                line(HardSteel,u-6.66*s,v,u+.48*s,v,.983,.010);
                line(Porcelain,u-5.82*s,v,u+.347*s,v,.681);
                line(HardSteel,u,v-.47*t,u,v-3.988*t,.981,.010);
                line(Porcelain,u,v-.337*t,u,v-3.44*t,.681);
                V3 shoe(u+s*1.045,v-.59*t,floorZ);
                course(HardSteel,shoe+Z*.016,.63,1.77,.034,.13);
                course(Seal,shoe+Z*.020,.41,1.51,.031,.10);
                for(double shift:{-.37,.37})
                    course(Lamp,shoe+Y*shift+Z*.027,.167,.55,.026,.049);
            }
        }
        // Two stair heads, one desk. Non-skid resin and expansion slots match
        // the poured apron joints. Nothing projects above the freight route.
        constexpr double centre=12.,start=-39.54;
        auto span=[&](double a,double b){
            line(Glass,a,centre,b,centre,1.63,.013);
            for(double v:{-1.,1.}){
                line(Porcelain,a,centre+v*.83,b,centre+v*.83,.102,.016);
                line(Seal,a,centre+v*.704,b,centre+v*.704,.039,.017);
            }
        };
        span(start,-1.83); span(1.83,3.);
        for(int j=0;j<7;++j){
            double u=-35.+j*5.;
            line(Seal,u,11.11,u,12.89,.05,.021);
            // Replaceable drainage grilles each side of the joint, out of
            // the centre of a boot or a trolley wheel.
            for(double side:{-1.,1.}){
                V3 lip(u+.41,centre+side*.654,floorZ);
                course(HardSteel,lip+Z*.020,.63,.193,.031,.027);
                for(int i=-2;i<=2;i++)
                    course(Seal,lip+X*(.11*i)+Z*.022,.060,.128,.008,.015);
                line(Lamp,u-.68,centre+side*.835,u-.28,centre+side*.835,.058,.021);
            }
        }
        // Five broad flush crossing bars span, but never conceal, the two
        // live roller marks on either side of the service vehicle lane.
        for(int j=-2;j<=2;++j)line(Porcelain,j*.43,11.28,j*.43,12.72,.214);
        for(double t:{-1.,1.}){
            line(Mark,t*1.51,11.05,t*1.51,12.95,.24);
            line(Seal,t*1.72,11.07,t*1.72,12.93,.11);
        }
        line(Glass,start,8.03,start,11.19,1.63,.013);
        line(Glass,start+.81,8.89,-36.16,8.89,1.61,.013);
        line(Porcelain,start-.83,8.03,start-.83,12.88,.106,.018);
        line(Porcelain,start+.83,9.69,start+.83,11.12,.105,.018);
        line(Porcelain,start+.78,9.69,-36.19,9.69,.105,.019);
        line(Porcelain,start-.78,8.08,-36.19,8.08,.105,.019);
        line(Mark,-36.23,8.11,-36.23,9.64,.14,.018);
        // The roof is carried by the kiosk's steel back, within the existing
        // 70 x 80 cm plinth. No invisible bollard in the visitor's path.
        const V3 d(5.2,12.,floorZ);
        for(double s:{-1.,1.}){
            auto leg=d+X*.219+Y*(s*.29);
            hull(HardSteel,leg+Z*1.9,leg+Z*2.75,Y,.123,.205,.104,.177,.024);
            hull(Primer,leg+Z*2.16,leg-X*.77+Y*(.47*s)+Z*2.70,Y,.095,.109,.06,.076);
            auto edge=d-X*.534+Y*(s*.86);
            hull(HardSteel,leg+Z*2.65,edge-X*.81+Z*2.716,Z,.12,.134,.093,.096);
        }
        auto hood=d-X*.528+Z*2.76;
        course(Seal,hood,2.24,2.83,.079,.251);
        course(Porcelain,hood+Z*.112,2.297,2.91,.139,.276);
        course(Edge,hood+Z*.128,1.92,2.57,.039,.183);
        V3 hem=hood-X*1.154;
        panel(HardSteel,hem+Z*.031,Y,Z,-X,2.277,.253,.159,.047,.018);
        panel(Lamp,hem-X*.008+Z*.035,Y,Z,-X,1.827,.135,.036,.024,.011);
        panel(Lamp,hood-X*.47-Z*.084,Y,X,-Z,1.586,.093,.042,.031,.009);
        // Segmented, drained instrument kerb on the long sides. Inset
        // photometric slots are a depth reference across the final flare.
        for(double side:{-1.,1.}){
            for(int j=0;j<9;++j){
                double y=(j-4)*5.;
                auto front=V3(side*70.024,y,floorZ);
                panel(Seal,front-X*(side*.197)+Z*1.48,Y,Z,X*(-side),4.991,.653,.146,.035,.017);
                panel(Primer,front-X*(side*.218)+Z*1.54,Y,Z,X*(-side),4.915,.421,.081,.043,.015);
                if(j%2==0){
                    panel(Edge,front-X*(side*.241)+Z*1.54,Y,Z,X*(-side),3.83,.309,.055,.052,.021);
                    for(double i:{-1.,1.})
                        panel(Lamp,front-X*(side*.258)+Z*1.54+Y*(.89*i),Y,Z,X*(-side),1.586,.161,.036,.047,.012);
                }
            }
            for(double lateral:{-1.,1.}){
                // Beam shutters face into the apron. The feet are clear of
                // both pressure gates, the delivery belt and the truck lane.
                const auto post=V3(70.56*side,30.7*lateral,grade);
                course(Edge,post+Z*.81,.793,1.57,.892,.098);
                hull(Primer,post+Z*.78,post+Z*5.92,Y,.867,.462,.332,.337,.057);
                hull(Mark,post+Z*4.22,post+Z*4.654,Y,.523,.431,.493,.412,.04);
                auto bar=post+Z*5.8;
                hull(HardSteel,bar-Y*2.525,bar+Y*2.525,Z,.396,.485,.396,.485,.052);
                for(double k:{-1.,1.}){
                    hull(Edge,bar-Z*1.13,bar+Y*(k*1.586),X,.17,.17,.096,.096,.019);
                    V3 normal=X*(-side)*.918-Z*.397;
                    V3 seat=bar+Y*(k*1.197)+normal*.466;
                    panel(Edge,seat,Y,Z*.918-X*(side*.397),normal,2.363,.861,.483,.096,.038);
                    panel(Seal,seat+normal*.025,Y,Z*.918-X*(side*.397),normal,2.19,.762,.124,.095,.029);
                    for(int a=-1;a<=1;++a)
                        panel(Lamp,seat+normal*.044+Y*(.667*a),Y,Z*.918-X*(side*.397),normal,.563,.46,.098,.052,.034);
                }
            }
        }
        // The cill follows the four existing sides. Pads and the outboard
        // battered toe both seat below -2.08. No rail over an airlock.
        for(double s:{-1.,1.}){
            for(int i=0;i<14;++i){
                V3 foot((i-6.5)*10.,s*60.535,grade);
                hull(Primer,foot-Z*.108,foot+Z*.394,X,9.985,.85,9.976,.575,.025);
                course(Edge,foot+Z*.421,9.989,.537,.084,.031);
            }
            for(int i=0;i<12;++i){
                V3 foot(s*70.535,(i-5.5)*10.,grade);
                if(s>0.&&(foot.Y<-40.||foot.Y>40.))continue;
                hull(Primer,foot-Z*.108,foot+Z*.394,Y,9.985,.85,9.976,.575,.025);
                course(Edge,foot+Z*.421,.537,9.989,.084,.031);
            }
        }
    }
    // Front service access to the existing twin hopper deck. Six reversible
    // flights over the crusher raft. 102 treads over 17.421 m, never a
    // ship-scale ladder. The run clears the shared conveyor at Y=-10.
    void ridgeGallery(){
        constexpr double plinth=.459,high=17.88,rise=(high-plinth)/6.;
        constexpr double y0=-17.74,y1=-22.50,centre=98.83;
        auto upright=[&](V3 a,double h){
            hull(HardSteel,a-Z*.04,a+Z*(h+.02),X,.108,.10,.081,.085,.013);
        };
        auto safe=[&](V3 a,V3 b,int n){
            for(int i=0;i<=n;i++) upright(a+(b-a)*(double(i)/n),1.1);
            tube(Mark,a+Z*1.10,b+Z*1.10,.028);
            tube(Edge,a+Z*.55,b+Z*.55,.021);
            hull(Primer,a+Z*.084,b+Z*.084,Z,.14,.047,.14,.047,.015);
        };
        for(double side:{-1.,1.})for(double y:{y0+.94,y1-.94}){
            auto foot=V3(centre+1.39*side,y,grade+plinth);
            course(HardSteel,foot+Z*.165,.635,.643,.193);
            hull(Edge,foot+Z*.158,foot+Z*(high-plinth-.13),X,.283,.262,.227,.237,.027);
            for(int n=0;n<3;++n){
                auto p=foot+Z*(2.*rise*n+.22);
                auto q=V3(centre+1.39*side,y< -20.?y0+.94:y1-.94,grade+plinth+2.*rise*(n+1)-.29);
                hull(Edge,p,q,X,.112,.147,.112,.147,.026);
            }
        }
        for(int n=0;n<=6;n++){
            const double sign=n%2==0?-1.:1.;
            double h=grade+plinth+n*rise,y=(n%2==0?y0:y1);
            if(n){
                V3 p(centre,y-.622*sign,h);
                course(HardSteel,p,3.014,1.28,.19,.057);
                hull(Primer,p-X*1.38-Z*.235,p+X*1.38-Z*.235,Y,.305,.251,.305,.251,.04);
                for(double side:{-1.,1.})
                    safe(V3(centre+1.453*side,y,h),V3(centre+1.453*side,y-sign*1.19,h),1);
                if(n<6)safe(p-Y*(sign*.57)-X*1.44,p-Y*(sign*.57)+X*1.44,2);
            }
            if(n==6)break;
            V3 start(centre+sign*.683,y,h);
            V3 end=start+Y*(4.76*sign)+Z*rise;
            for(double side:{-1.,1.}){
                auto a=start+X*(side*.613), b=end+X*(side*.613);
                hull(Edge,a+Z*.039,b-Z*.075,X,.112,.192,.112,.192,.02);
                safe(a+Z*.098,b+Z*.098,4);
            }
            for(int j=1;j<=17;j++){
                auto tread=start+Y*(.28*sign*(j-.5))+Z*(rise*j/17.);
                course(Edge,tread,1.219,.289,.073,.021);
                course(Porcelain,tread-Y*(.109*sign)+Z*.005,1.165,.047,.056,.009);
            }
        }
        // The front service deck meets the existing -X edge at 98.565.
        const double west=96.97,east=98.60;
        V3 floor(97.79,-5.16,grade+high);
        course(HardSteel,floor,1.644,22.73,.236,.044);
        auto at=[&](double x,double y){return V3(x,y,grade+high);};
        safe(at(west,-16.54),at(west,6.15),14);
        safe(at(west,6.15),at(east,6.15),1);
        for(double y:{-14.,-5.,4.}){
            auto leg=V3(97.606,y,grade+plinth);
            course(Primer,leg+Z*.31,1.39,1.38,.393);
            hull(Edge,leg+Z*.294,at(97.606,y)-Z*.226,X,.59,.617,.341,.348,.065);
            hull(HardSteel,at(97.606,y)-Z*2.498,at(99.9,y)-Z*.414,Y,.351,.39,.21,.276);
        }
        // Three lower treads join the road edge to the raft at its real height.
        for(int k=1;k<=3;++k)
            course(Edge,V3(96.4-(3.5-k)*.31,y0+.48,grade+k*(plinth/3.)),.32,1.46,.193,.026);
        course(HardSteel,at(98.82,-16.32)+Z*.006,3.042,.41,.191,.05);
        safe(at(100.28,-16.54),at(100.28,-16.14),1);
        // Recess the plinth into the graded shoulder under the yard, outside
        // the fence. The toe follows existing sampled heights on the -Y side.
        for(int i=0;i<17;i++){
            const double x=36.+8.*i;
            const double head=ridgeCap(i);
            V3 toe(x,-157.5,grade);
            hull(Primer,toe-Z*.3,toe+Z*head,X,7.982,3.7,7.956,1.78,.11);
            course(Edge,toe+Z*(head+.11),7.968,1.98,.193,.075);
            hull(Edge,toe+Y*1.93-Z*.16,toe+Y*.96+Z*(head-.025),X,.48,.67,.39,.448,.074);
        }
    }
    static double ridgeCap(int i){
        constexpr double bench[]={.52,.52,.51,.50,.48,.47,.46,.45,.46,.52,.64,.79,.95,1.11,1.26,1.39,1.52,1.64};
        return FMath::Max(bench[i],bench[i+1])-grade+.16;
    }
    // Only solid works receive collision. The embedded strips are flush.
    // Retain the original walking floor, apron trigger and stair exclusion.
    template<class F>static void ridgeBodies(F emit){
        emit(V3(4.672,12.,1.094),V3(1.1485,1.455,.194));
        emit(V3(5.419,12.,.608),V3(.087,.391,.398));
        for(double s:{-1.,1.})for(double y:{-30.7,30.7}){
            emit(V3(s*70.56,y,grade+2.88),V3(.399,.774,2.546));
            emit(V3(s*70.34,y,grade+5.70),V3(.486,2.525,.51));
        }
        emit(V3(95.93,-17.26,grade+.23),V3(.47,.73,.23));
        for(int i=0;i<17;++i){
            const auto h=ridgeCap(i)+.11;
            emit(V3(36.+i*8.,-157.5,grade+h*.5),V3(3.991,1.85,h*.5));
        }
    }
