// The accessible crop level shares its deck and station frame with the berth.
// Positions are in metres. Mesh, worker clearances and walkable floor stations
// use the same centre-lines. No change of level or scene at either threshold.
struct Harvest:Arcade {
    explicit Harvest(Metal& m):Arcade(m){}
    static constexpr double cross=-74.5,run=-165.,inside=-62.25;
    // Edge of the folded shell, table intervals, row pitch and light centres.
    template<class Fn> static void tables(Fn emit){
        for(int n=0;n<7;n++){
            const double y=-13.86+n*2.46;
            if(n!=1)emit(-71.13,-64.42,y,n);
            if(n>2)emit(-81.55,-77.08,y,14+n);
        }
        for(int n=0;n<7;n++)if(n!=3){
            emit(10.45,16.72,run+(n-3)*2.67,22+n);
            emit(19.65,25.52,run+(n-3)*2.67,34+n);
        }
    }
    template<class Fn> static void bodies(Fn box){
        auto vol=[&](double a,double b,double c,double d,double low,double hi){
            box(V3((a+b)*.5,(c+d)*.5,(low+hi)*.5),V3((b-a)*.5,(d-c)*.5,(hi-low)*.5));
        };
        auto floorAt=[&](double a,double b,double c,double d){
            vol(a,b,c,d,f-.478,f);};
        auto wall=[&](double a,double b,double c,double d){
            vol(a,b,c,d,f-.09,f+3.92);};
        box({-48.66,0.,Daybreak::Floor-.274},{.97,14.71,.273});
        box({-49.55,-14.07,Daybreak::Floor+.74},{.29,.721,.96});
        floorAt(-63.19,-49.31,p-2.16,p+2.16);
        for(double s:{-1.,1.}){
            box({-49.20,s*14.40,Daybreak::Floor+.81},{.58,.35,.88});
            box({-56.12,p+s*2.,f+1.68},{6.977,.163,1.962});
            for(double x:{hatch,inside})
                box({x,p+1.491*s,f+1.252},{.199,.555,1.382});
        }
        floorAt(-82.5,-63.,-17.4,6.);
        wall(-82.63,-82.38,-17.4,6.);
        wall(-82.5,-63.,5.85,6.12);
        wall(-63.16,-62.94,-17.4,p-1.86);
        wall(-63.16,-62.94,p+1.86,6.);
        wall(-82.5,cross-1.87,-17.54,-17.24);
        wall(cross+1.87,-63.,-17.54,-17.24);
        // Pump pack against the end of the wet process aisle.
        wall(-82.44,-79.19,-16.95,-5.37);
        // Transverse line and return past the diaphragm. Clear of lower beds.
        floorAt(cross-2.,cross+2.,run-2.,-17.35);
        floorAt(cross+1.94,9.13,run-2.,run+2.);
        wall(cross-2.18,cross-1.68,run-2.,-17.36);
        wall(cross+1.68,cross+2.14,run+1.68,-17.36);
        for(double sign:{-1.,1.}){
            const double x0=crossHead(sign);
            auto sideWall=[&](double a,double b,double close,double far){
                wall(a,b,run+sign*(sign>0.?close:far),run+sign*(sign>0.?far:close));};
            between(sign,sign>0.?cross+1.68:cross-2.,9.06,[&](double a,double b){sideWall(a,b,1.68,2.16);});
            const double v=.25*cell,u=.5*cell-.366;
            floorAt(x0-v,x0+v,run+sign*(sign>0.?1.656:venture+.14),run+sign*(sign>0.?venture+.14:1.656));
            floorAt(x0-u,x0+u,run+sign*(sign>0.?venture:venture+1.49),run+sign*(sign>0.?venture+1.49:venture));
            // Continue the dry walkway up to the narrow face of the lift.
            // Keep the support column outside the swept capsule.
            const double left=liftHead(sign)-v*sign;
            const double right=x0-v*sign;
            const double f1=sign>0.?left:right;
            const double f2=sign>0.?right:left;
            floorAt(f1-.015,f2+.015,run+sign*(sign>0.?1.656:venture),run+sign*(sign>0.?venture:1.656));
            sideWall(left-.065,left+.065,1.762,venture-.159);
            sideWall(f1,f2,venture-.368,venture+.11);
            for(double end:{-1.,1.}){
                double x=x0+v*end;
                if(end==sign)sideWall(x-.065,x+.065,1.762,venture+.12);
                double m=x0+u*end;
                sideWall(m-.087,m+.087,venture-.15,venture+1.59);
            }
            sideWall(x0-u,x0-v,venture-.13,venture+.069);
            sideWall(x0+v,x0+u,venture-.13,venture+.069);
            sideWall(x0-u,x0+u,venture+1.414,venture+1.67);
        }
        floorAt(9.,27.51,-175.4,-154.6);
        const auto at=trolley();
        vol(at.X-1.020,at.X+.922,at.Y-.479,at.Y+.479,at.Z,at.Z+2.569);
        wall(8.88,9.16,-175.4,run-1.85);
        wall(8.88,9.16,run+1.85,-154.6);
        wall(9.,27.51,-175.5,-175.25);
        wall(9.,27.51,-154.75,-154.51);
        wall(27.11,27.65,-175.4,-154.6);
        tables([&](double a,double b,double y,int id){
            vol(a-.053,b+.054,y-.647,y+.647,f-.04,f+(id>=22?4.196:2.38));
        });
    }
    void wing(double x,double a,double b,double h,double sign){
        const auto c=V3(x,(a+b)*.5,f);
        panel(Primer,c+Z*h*.5,Y,Z,sign*X,b-a,h,.16,.032,.009);
        for(int j=0;j<int((b-a)/1.65);++j){
            auto at=c+Y*(a+.95+1.65*j-c.Y);
            panel(Porcelain,at+X*(.068*sign)+Z*1.46,Y,Z,sign*X,1.61,2.15,.134,.093,.019);
            panel(HardSteel,at+Z*3.39+X*(.033*sign),Y,Z,sign*X,1.62,.574,.082,.045,.009);
        }
        for(double t:{.33,2.67,3.9})
            hull(Edge,V3(x+.081*sign,a,f+t),V3(x+.081*sign,b,f+t),X,.091,.167,.091,.167,.21);
    }
    void wallSide(double y,double a,double b,double sign){
        V3 c{(a+b)*.5,y,f};
        panel(Primer,c+Z*2.565,X,Z,sign*Y,b-a,5.13,.17,.032,.008);
        for(double h:{.36,2.81,3.95})rail(Edge,{a,y+.097*sign,f+h},{b,y+.097*sign,f+h},.13);
        int count=int((b-a)/2.26);
        for(int i=0;i<count;i++){
            const double pitch=(b-a)/count;
            const auto at=c+X*(pitch*(i+.5)-.5*(b-a));
            panel(Porcelain,at+Y*(.06*sign)+Z*1.59,X,Z,sign*Y,pitch-.021,2.325,.091,.112,.018);
            panel(Seal,at+Y*(.018*sign)+Z*3.39,X,Z,sign*Y,pitch-.021,.91,.063,.12,.011);
            for(double t:{-.191,0.,.191})
                panel(HardSteel,at+Y*(.075*sign)+Z*(3.39+t),X,Z,sign*Y,pitch-.119,.126,.077,.019,.011);
        }
    }
    void runner(double a,double b,double c,double d){
        panel(HardSteel,{(a+b)*.5,(c+d)*.5,f-.009},X,Y,Z,b-a,d-c,.393,.02,.004);
        int n=1+int((b-a)/2.88),m=1+int((d-c)/2.88);
        const double dx=(b-a)/n,dy=(d-c)/m;
        for(int i=0;i<n;++i)for(int j=0;j<m;++j){
            const V3 at{a+(i+.5)*dx,c+(j+.5)*dy,f};
            panel(Primer,at,X,Y,Z,dx-.012,dy-.012,.035,.045,.005);
        }
    }
    // The curved production ceiling springs off the side collectors, never
    // through the utility tier above the outer skin. All ribs share one arc.
    static double arch(double y){
        const double a=(y-run)/10.4;
        return f+4.93+2.131*(1.-a*a);
    }
    void vault(double a,double b){
        constexpr int panels=16;
        for(int i=0;i<panels;i++){
            const double left=run-10.4+1.3*i,right=left+1.3;
            V3 l{a,left,arch(left)},r{a,right,arch(right)};
            V3 dir=(r-l).GetSafeNormal(),face=dir^X;
            V3 mid=(l+r)*.5;
            V3 half=X*((b-a)*.5);
            // Closed vapour barrier backed by an insulated ceiling. The outer
            // edge terminates at a clear pressure face above the harvest deck.
            panel(Primer,mid+half-face*.047,X,dir,face,b-a,(r-l).Size()+.059,.16,.017,.006);
            panel(Porcelain,mid+half,X,dir,face,b-a-.117,(r-l).Size()-.017,.081,.056,.009);
            for(int h=0;h<=5;h++){
                V3 delta=X*(.16+h*(b-a-.32)/5.);
                hull(Edge,l+delta+Z*.054,r+delta+Z*.054,X,.234,.306,.236,.306,.121);
                hull(Primer,l+delta-Z*.119,r+delta-Z*.119,X,.283,.068,.283,.068,.1);
                if(i==0||i==panels-1){
                    V3 post=(i==0?l:r)+delta+Y*(i==0?.126:-.126);
                    hull(Edge,post-Z*4.9,post,Y,.198,.217,.293,.268);
                }
            }
            for(auto pos:{a,b}){
                V3 plug=X*(pos-a);
                W.Sections[pos==a?Primer:Glass].quad((l+plug)*100.,(r+plug)*100.,
                    V3(pos,right,f+4.22)*100.,V3(pos,left,f+4.22)*100.,X*(pos==a?1.:-1.));
            }
            // A light trough on each shoulder leaves the central roof quiet.
            if(i==4||i==11){
                auto centre=mid+face*.25;
                hull(HardSteel,centre,centre+half*2.,dir,.479,.23,.479,.23,.16);
                panel(Frost,centre+half+face*.126,X,dir,face,b-a-.094,.173,.038,.024,.005);
                for(int j=0;j<=5;j++){
                    auto hook=centre+X*(.16+j*(b-a-.32)/5.);
                    rail(Edge,hook,hook-face*.309,.085);
                }
            }
        }
        for(double y:{run-10.38,run+10.38}){
            V3 e{a,y,f+4.76};
            hull(Primer,e,e+X*(b-a),Y,.478,.476,.478,.476);
        }
        // The jamb is inside the previous light opening. Air never vents
        // into the dead space below the glazing.
        for(double x:{a,b}){
            hull(Edge,{x,run-10.4,f+4.249},{x,run+10.4,f+4.249},X,.27,.189,.27,.189);
        }
    }
    static constexpr int Grown=22;
    static double levelPitch(){return 1.147;}
    void production(double a,double b,double y){
        double len=b-a;
        const V3 floor((a+b)*.5,y,f);
        // Full-depth upright, knee and toe at both ends. A grow shelf
        // carries the feed trough above, and the reflector for the row below.
        for(double x:{a+.089,b-.089}){
            for(double h:{-1.,1.}){
                V3 leg{x,y+h*.519,f};
                hull(Edge,leg+Z*.693,leg+Z*4.104,Y,.093,.072,.093,.072);
                panel(Primer,leg+Z*4.19,X,Y,Z,.151,.147,.186,.018,.005);
            }
            for(int j=1;j<=2;j++){
                auto at=V3(x,y,f)+Z*(.767+j*levelPitch());
                hull(Edge,at-Y*.554,at+Y*.554,X,.148,.114,.148,.114);
                for(double h:{-1.,1.}){
                    auto knee=at+Y*(h*.516)-Z*.286;
                    hull(Edge,knee,knee-Y*(h*.261)+Z*.277,X,.087,.074,.084,.069);
                }
            }
        }
        for(int j=1;j<=2;j++){
            auto deck=floor+Z*(.936+j*levelPitch());
            panel(Primer,deck,X,Y,Z,len-.077,1.093,.126,.049,.006);
            for(double h:{-1.,1.}){
                auto jamb=deck+Y*(.586*h);
                panel(Porcelain,jamb-Z*.056,X,Z,Y*h,len,.202,.079,.043,.012);
                auto feed=V3(b-.207,y+.317*h,deck.Z-.036);
                spun(Edge,feed,feed-X*.289,.043,.043,14);
                spun(Seal,feed-X*.085,feed-X*.113,.059,.059,13);
                auto trayLight=deck-Z*.243+Y*(.295*h);
                hull(Edge,trayLight-X*(len*.485),trayLight+X*(len*.485),Y,.233,.092,.233,.092);
                panel(Frost,trayLight-Z*.048,X,Y,-Z,len-.29,.184,.023,.026,.005);
            }
        }
        // Open top tier under the supply lines. This frame ties the drop pipe
        // to the light channel instead of holding it above a leaf.
        for(double x:{a+.09,b-.09})hull(Primer,{x,y-.578,f+4.014},{x,y+.578,f+4.014},X,.156,.166,.156,.166);
        for(double h:{-1.,1.}){
            auto top=floor+Z*4.018+Y*(h*.482);
            hull(Porcelain,top-X*(len*.5),top+X*(len*.5),Y,.178,.156,.178,.156);
            panel(Frost,top-Z*.079,X,Y,-Z,len-.39,.115,.032,.018,.004);
        }
    }
    void passage(){
        neck();
        for(double h:{-1.,1.})for(double k:{-1.,1.}){
            auto a=V3(inside+k*.174,p+h*1.495,f+1.36);
            panel(HardSteel,a,Y,Z,k*X,1.096,2.73,.095,.036,.009);
            panel(Primer,a+X*(k*.04),Y,Z,k*X,.884,2.57,.067,.109,.015);
            panel(Edge,a+X*(k*.026)-Y*(h*.51),Y,Z,k*X,.119,2.714,.099,.026,.007);
            panel(Seal,a+X*(k*.062)-Y*(h*.176),Y,Z,k*X,.173,.555,.074,.033,.011);
            panel(Frost,a+X*(k*.071)-Y*(h*.176)+Z*.17,Y,Z,k*X,.069,.067,.039,.016,.004);
        }
        lid(HardSteel,{inside,p,f+2.611},.478,4.15,1.04);
        lid(Lamp,{inside,p,f+2.568},.238,1.78,.077);
        panel(Edge,{-48.66,0.,Daybreak::Floor},X,Y,Z,1.961,29.36,.55,.02,.005);
        runner(-63.,-49.31,p-2.14,p+2.14);
        runner(-82.5,-63.,-17.4,6.);
        runner(9.,27.52,-175.4,-154.6);
        // Transverse spine. Narrow drainage gutters run outside the walking strip.
        runner(cross-2.,cross+2.,run-2.,-17.4);
        runner(cross+2.,9.,run-2.,run+2.);
        wing(-82.5,-17.4,6.,5.1,1.);
        wing(-63.,p+1.89,6.,5.1,-1.);wing(-63.,-17.4,p-1.89,5.1,-1.);
        wallSide(6.,-82.5,-63.,-1.);
        wallSide(-17.4,-82.5,cross-1.89,1.);wallSide(-17.4,cross+1.89,-63.,1.);
        wing(9.,-175.4,run-1.88,5.1,1.);wing(9.,run+1.88,-154.6,5.1,1.);
        wallSide(-175.4,9.,27.44,1.);wallSide(-154.6,9.,27.44,-1.);
        for(auto end:{V3(-63.,p,f),V3(9.,run,f)}){
            lid(Primer,end+Z*3.36,.412,4.36,1.81);
            for(double s:{-1.,1.})column(Edge,end.X,end.Y+s*1.9,f,f+3.45,.24,.135);
        }
        for(int j=0;j<2;j++){
            const double lo=j?9.:-82.5,hi=j?27.55:-63.;
            const double l=j?-175.4:-17.4,r=j?-154.6:6.;
            if(j==1){vault(lo,hi);continue;}
            lid(HardSteel,{(lo+hi)*.5,(l+r)*.5,f+5.075},hi-lo,r-l,.286);
            const int n=5;
            for(int k=0;k<=n;k++){
                const double t=lo+.24+(hi-lo-.48)*k/n;
                hull(Primer,{t,l,f+4.79},{t,r,f+4.79},X,.244,.571,.244,.571);
                for(double side:{-1.,1.}){
                    if(j==0&&side<0.&&FMath::Abs(t-cross)<2.01)continue;
                    column(Edge,t,(side>0.?r-.192:l+.192),f,f+4.8,.241,.242);
                }
            }
            for(double y=l+.86;y<r;y+=3.54){
                spun(Edge,{lo,y,f+4.92},{hi,y,f+4.92},.112,.112);
                lid(Porcelain,{(lo+hi)*.5,y+.59,f+4.866},hi-lo,1.,.218);
            }
        }
        for(double s:{-1.,1.})column(Edge,cross+1.951*s,-17.208,f,f+4.785,.236,.239);
        hull(Primer,{cross-2.127,-17.208,f+4.63},{cross+2.127,-17.208,f+4.63},Y,.32,.444,.32,.444);
        // Guard at the clerestory. Continue the plenum to the curved greenhouse
        // glazing, keeping the air return slot on the non-walkable side.
        for(int i=0;i<=12;++i)column(Primer,27.19,-175.4+20.8*i/12.,f,f+1.12,.096,.109);
        for(double h:{.26,.67,1.12})rail(Edge,{27.19,-175.4,f+h},{27.19,-154.6,f+h},.078);
        panel(Primer,{30.854,run,f-.068},X,Y,Z,6.891,20.85,.22,.047,.008);
        for(int i=0;i<10;++i)
            rail(HardSteel,{27.55,-174.+2.*i,f+.27},{32.28,-174.+2.*i,f+.27},.217);
    }

    // Traverse through the ship lock web and the dry return to the main crop room.
    // The open bore is 3.34 m. The lower return carries the three nutrient mains.
    // A propagation bank behind the pressure glazing. The glass to the
    // passage is the viewing side; service connections enter from the rear.
    static int gallery(bool bend,int i,double h){
        if(bend){
            if(h<0.)return i>=1&&i<=4?1:i>=7&&i<=11?4:i>=14&&i<=17?2:0;
            if(i==2||i==8||i==14)return 3;
            if(i==4||i==5||i==12)return 2;
            if(i==10||i==16)return 1;
            return 0;
        }
        return h>0.?(i==1?3:0):(i==2?2:0);
    }
    // A full-depth propagation cell along the transfer spine. The inspection
    // walk is on the dry side of the glazing. This head of the line is for
    // staff and machines, not a second player doorway.
    void well(V3 centre,V3 dir,V3 in,double w,bool contents){
        const V3 out=-in;
        if(!contents){
            panel(Primer,centre+Z*.328,dir,Z,in,w,.664,.218,.039,.013);
            panel(HardSteel,centre+Z*3.417,dir,Z,in,w,.453,.394,.027,.008);
            panel(Glass,centre+Z*1.936+in*.012,dir,Z,in,w-.078,2.642,.028,.016,.004);
            for(double z:{.637,3.228}){
                const auto q=centre+Z*z;
                hull(Edge,q-dir*w*.5,q+dir*w*.5,Z,.092,.282,.092,.282);
                hull(Primer,q-dir*w*.5+in*.098,q+dir*w*.5+in*.098,Z,.064,.185,.064,.185);
            }
            for(double t:{-1.,1.}){
                V3 jamb=centre+dir*(t*(w*.5-.09));
                hull(Edge,jamb,jamb+Z*3.59,dir,.172,.398,.172,.289);
                hull(Primer,jamb+Z*3.349,jamb+out*1.859+Z*5.008,dir,.168,.31,.168,.321);
                hull(Primer,jamb+out*1.859+Z*5.008,jamb+out*13.14+Z*5.008,dir,.168,.321,.168,.321);
            }
            for(double t:{-.25,0.,.25}){
                auto jamb=centre+dir*(w*t);
                hull(HardSteel,jamb+Z*.648,jamb+Z*3.22,dir,.062,.096,.062,.096);
            }
            panel(Primer,centre+out*6.61,dir,out,Z,w,13.22,.22,.005,.001);
            panel(Seal,centre+out*13.13+Z*2.5,dir,Z,in,w,5.08,.235,.016,.006);
            panel(Primer,centre+out*6.59+Z*5.121,dir,out,-Z,w,13.19,.22,.012,.003);
            panel(Seal,centre+Z*4.357,dir,Z,in,w,1.597,.178,.007,.002);
            for(double depth:{.283,12.83}){
                auto o=centre+out*depth;
                rail(Edge,o-dir*.5*w+Z*.413,o+dir*.5*w+Z*.413,.136);
            }
        }
        for(int level=0;level<4;level++){
            for(int i=0;i<3;i++){
                auto front=centre+out*1.776+dir*((i-1)*2.526)+Z*(.796+level*1.121);
                auto rear=front+out*10.796;
                if(!contents){
                    hull(Primer,front,rear,dir,1.368,.197,1.368,.197,.211);
                    hull(Porcelain,front-in*.015-dir*.667,rear-dir*.667,Z,.23,.073,.23,.073);
                    hull(Porcelain,front-in*.015+dir*.667,rear+dir*.667,Z,.23,.073,.23,.073);
                    for(double h:{-.392,.392}){
                        auto lamp=front+dir*h+Z*.861;
                        hull(Edge,lamp,lamp+out*10.796,dir,.283,.131,.283,.131);
                        panel(Frost,lamp+out*5.421-Z*.066,dir,out,-Z,.237,10.706,.028,.018,.003);
                    }
                    continue;
                }
                // The near end is visible obliquely, the rear edge falls behind
                // the neighbouring rack. Pitch increases for mature heads.
                for(int j=0;j<9;++j){
                    auto root=front+out*(.295+j*1.061)+Z*.106;
                    for(double offset:{-.292,.288}){
                        int key=int(19.*FMath::Abs(centre.Y)+level*436+i*121+j*5+offset*23.);
                        double growth=.91+.271*FMath::Cos(.713*key);
                    if(j<3)rosette(root+dir*offset,key,growth,false);
                    else canopyBlock(root+dir*offset,.32*growth,key,true);
                    }
                }
            }
        }
        if(contents)return;
        for(double t:{-2.526,0.,2.526})for(double dx:{1.776,5.373,8.972,12.573})
            for(double edge:{-.603,.603}){
                auto base=centre+dir*(t+edge)+out*dx;
                hull(Primer,base,base+Z*5.141,dir,.098,.131,.098,.131);
            }
    }
    void cabinet(int type,V3 centre,V3 dir,V3 in,double w,bool contents){
        if(type==4){well(centre,dir,in,w,contents);return;}
        if(!contents){
            // Sealed solid kick below, window in compression against a fixed
            // closing post. No empty hole leading to the station exterior.
            panel(HardSteel,centre+Z*.493,dir,Z,in,w,.996,.224,.01,.003);
            panel(Porcelain,centre+Z*.574+in*.08,dir,Z,in,w-.018,.702,.178,.066,.012);
            panel(HardSteel,centre+Z*3.177,dir,Z,in,w,.84,.221,.019,.004);
            panel(Glass,centre+Z*1.889+in*.012,dir,Z,in,w-.082,1.933,.031,.016,.004);
            for(double z:{.973,2.782}){
                auto q=centre+Z*z;
                panel(Seal,q+in*.037,dir,Z,in,w-.061,.127,.154,.012,.003);
                hull(Edge,q-dir*(w*.5),q+dir*(w*.5),Z,.084,.262,.084,.262);
            }
            int panes=3;
            for(int i=0;i<=panes;++i){
                V3 bit=centre+dir*((double(i)/panes-.5)*(w-.145));
                hull(Primer,bit,bit+Z*3.44,dir,.132,.294,.162,.302);
                hull(Seal,bit+Z*.931,bit+Z*2.87,dir,.19,.072,.19,.072);
            }
            auto back=centre-in*2.286;
            panel(Seal,back+Z*1.832,dir,Z,in,w,3.746,.214,.024,.005);
            for(double h:{-1.,1.}){
                auto plate=centre-in*1.19+dir*(h*(w*.5-.069))+Z*1.831;
                panel(Primer,plate, in,Z,-dir*h,2.318,3.762,.117,.067,.009);
            }
            for(double z:{.58,3.215}){
                auto q=centre+Z*z-in*1.208;
                panel(Primer,q,dir,in,z<1.?Z:-Z,w,2.327,.19,.064,.011);
            }
        }
        if(type==3){
            if(contents)return;
            // Parallel supply and return mains leave the verticals via elbows.
            for(double k:{-1.,1.}){
                V3 q=centre+dir*(k*w*.253)-in*1.013;
                spun(Edge,q+Z*.587,q+Z*3.12,.238,.238,22);
                for(double z:{.894,1.314,2.54,2.965}){
                    unionSeat(q+Z*z,Z,.215,z==1.314?Mark:Primer);
                    if(z>.91)hull(HardSteel,q+Z*z,q+Z*z-in*1.306,dir,.268,.086,.262,.106);
                }
                auto stub=q+Z*(k<0.?1.579:2.212);
                spun(Edge,stub,stub+dir*(k*.376),.107,.107,16);
                elbow(stub+dir*(k*.372),dir*k,-in,.193,.107);
                spun(Edge,stub+dir*(k*.565)-in*.19,stub+dir*(k*.565)-in*1.329,.107,.107,16);
                auto bypass=stub+dir*(k*.565)-in*.527;
                unionSeat(bypass,in,.125);
                hull(Primer,q+in*.181+Z*1.875,q+in*.434+Z*1.875,Z,.169,.166,.219,.251);
                panel(Mark,q+in*.448+Z*1.875,dir,Z,in,.269,.063,.033,.017,.003);
            }
            auto box=centre+Z*1.891-in*1.421;
            panel(Primer,box,dir,Z,in,1.657,1.563,.931,.125,.014);
            panel(Edge,box+in*.045,dir,Z,in,1.524,1.438,.117,.148,.016);
            for(double s:{-.31,.31}){
                auto nozzle=box+dir*s;
                spun(Edge,nozzle+Z*.773,nozzle+Z*1.361,.079,.079,18);
                unionSeat(nozzle+Z*1.122,Z,.076);
            }
            return;
        }
        int levels=type==1?3:2;
        double span=w-1.093;
        for(int level=0;level<levels;level++){
            double height=type==1?1.+level*.559:1.036+level*.791;
            V3 rack=centre+Z*height-in*1.053;
            if(!contents){
                panel(Primer,rack,dir,in,Z,span,1.238,.171,.056,.011);
                hull(Porcelain,rack+in*.591-dir*(span*.5),rack+in*.591+dir*(span*.5),Z,.121,.103,.121,.103);
                auto canopy=rack+Z*(type==1?.459:.727);
                hull(Edge,canopy-dir*(span*.5),canopy+dir*(span*.5),Z,.109,.917,.109,.917);
                panel(Frost,canopy-Z*.054,dir,in,-Z,span-.132,.684,.044,.022,.005);
                for(double t:{-1.,1.}){
                    V3 tap=rack+dir*(span*.481*t);
                    spun(Edge,tap-in*.538-Z*.045,tap-in*.973-Z*.045,.062,.062,10);
                }
                continue;
            }
            int n=int((span-.16)/(type==1?.408:.491));
            for(int j=0;j<n;j++){
                auto crown=rack+dir*((span-.219)*((j+.5)/n-.5));
                for(double row:{-.261,.253}){
                    int key=int(21543.+j*7+level*305+FMath::Abs(crown.X*19.+crown.Y*23.+row*71.));
                    rosette(crown+in*row,key,(type==1?.509:.963)+.129*FMath::Cos(4.771*key),false);
                }
            }
        }
        if(!contents)for(double j:{-1.,1.}){
            auto end=centre+dir*(span*.481*j);
            for(double s:{.457,1.476,2.011}){
                auto post=end-in*s;
                spun(s>1.9?Edge:Primer,post+Z*.572,post+Z*3.259,s>1.9?.093:.051,s>1.9?.093:.051,12);
            }
        }
    }
    // The two propagation windows widen at the crown of the transfer.
    // Utility pipes retain their direction through the change in ceiling height.
    void radiatorPass(){
        const double pitch=149.6/19.;
        const double a=-17.4-7*pitch,b=a-5*pitch;
        auto vertex=[&](double u,double y){return V3(cross+u*2.01,y,f+3.593+1.619*(1.-u*u));};
        for(int i=0;i<12;i++){
            double u=i/6.-1.,v=(i+1)/6.-1.;
            auto low=vertex(u,a),high=vertex(v,a),other=vertex(v,b),last=vertex(u,b);
            auto dir=(high-low).GetSafeNormal();
            auto down=Y^dir;
            V3 c=(low+other)*.5;
            panel(i<2||i>=10?Edge:Porcelain,c,dir,Y,down,(high-low).Size()+.016,a-b,.104,.024,.006);
            for(int j=0;j<=5;j++){
                auto d=Y*(.065+j*(a-b-.13)/5.);
                hull(Primer,low-d,high-d,Y,.236,.269,.236,.269);
                hull(Edge,low-d+down*.142,high-d+down*.142,Y,.184,.061,.184,.061);
            }
            for(double y:{a,b}){
                V3 arcStart=vertex(u,y),q=vertex(v,y);
                W.Sections[Primer].quad(arcStart*100.,q*100.,V3(q.X,y,f+3.35)*100.,V3(arcStart.X,y,f+3.35)*100.,y==a?-Y:Y);
            }
        }
        for(double h:{-1.,1.}){
            auto heel=V3(cross+h*1.75,a,f+3.458);
            hull(Edge,heel,heel+Y*(b-a),X,.348,.424,.348,.424);
            for(int k=0;k<5;k++){
                auto u=heel-Y*(pitch*(k+.5))-X*(h*.177);
                panel(Frost,u+Z*.203,X,Y,Z,.116,pitch-.489,.048,.018,.008);
            }
        }
        // Tee each pair into a short service cabinet before crossing the dry
        // aisle. Keep the returns on separate stations so the small branch
        // passes under, never through, its neighbour. The unions can come out
        // through the hatch on the dry side without dropping the main.
        for(int i:{2,8,14}){
            double tc=-17.4-pitch*(i+.5);
            for(int k=0;k<2;k++){
                const double sign=k?1.:-1.;
                V3 main(cross+1.347-k*.339,tc-sign*.253*pitch,f+2.979);
                auto tee=main-Z*.186;
                spun(Edge,main,tee,.072,.072,16);
                unionSeat(main-Y*.222,Y,.114);
                unionSeat(main+Y*.222,Y,.114);
                V3 lateral=tee-Z*.135;
                spun(Edge,tee,lateral,.072,.072,16);
                const bool high=i==8;
                V3 take(cross-(high?2.73:3.988),lateral.Y,lateral.Z);
                V3 tap(cross+2.99,lateral.Y,lateral.Z);
                // Sleeve lands in the window head, never in the glass.
                const auto seat=V3(cross-1.49,lateral.Y,lateral.Z);
                const double rise=high?.673:.417;
                spun(Edge,seat+X*.12,tap,.07,.07,16);
                elbow(seat+X*.12,-X,Z,.132,.07);
                spun(Edge,seat-X*.012+Z*.132,seat-X*.012+Z*(rise-.132),.07,.07,16);
                elbow(seat-X*.012+Z*(rise-.132),Z,-X,.132,.07);
                take=take+Z*rise;
                spun(Edge,seat-X*.144+Z*rise,take,.07,.07,16);
                if(high){
                    const auto foot=take-Z*(2.658+rise-.419);
                    spun(Edge,foot,take,.068,.068,16);
                    spun(Edge,foot,foot-X*.564,.08,.08,16);
                    unionSeat(foot+Z*.573,Z,.067);
                }else{
                    const auto port=V3(take.X,tc-sign*.481*(pitch-1.093),take.Z);
                    spun(Edge,take,port,.082,.082,16);
                    unionSeat(port+Y*.253*sign,Y,.079);
                }
                spun(Primer,lateral+Z*.118,lateral-Z*.098,.101,.101,16);
                for(double x:{-.694,.696,1.597}){
                    V3 at(cross+x,lateral.Y,lateral.Z);
                    unionSeat(at,X,.069);
                    if(x<1.)continue;
                    auto atop=at+Z*.383;
                    hull(Primer,atop,atop+X*(x<0.?-.442:.35),Y,.091,.107,.091,.107);
                    hull(Edge,at+Z*.096,atop,Y,.084,.072,.084,.072);
                }
                const auto socket=V3(cross-1.883,take.Y,take.Z);
                spun(HardSteel,socket+X*.117,socket-X*.13,.159,.16,18);
                unionSeat(tap-X*.158,X,.072,Mark);
            }
        }
        for(int k=0;k<2;k++){
            auto start=V3(cross+1.347-.339*k,-17.27,f+2.979);
            auto last=V3(start.X,run+1.736+k*.247,start.Z);
            spun(Edge,start,last,.115,.115,16);
            for(int i=0;i<19;++i){
                auto band=start-Y*((i+.586)*pitch);
                auto bar=band+Z*.197;
                unionSeat(band,Y,.117);
                hull(Primer,bar,bar+X*(.432+.339*k),Y,.127,.109,.127,.109);
            }
            // The trunks disappear into the footer of the first pier,
            // then reappear below the deck lip under the open bridge.
            elbow(last,-Y,X,.372,.115);
            auto r=last-Y*.372+X*.372;
            auto feed=V3(threshold-.518,r.Y,r.Z);
            spun(Edge,r,feed,.115,.115,16);
            elbow(feed,X,-Z,.272,.115);
            auto end=feed+X*.272-Z*.272;
            auto below=V3(end.X,end.Y,f-.501-k*.237);
            spun(Edge,end,below,.115,.115,14);
            auto join=V3(end.X,run+1.848+.164+k*.38,below.Z);
            spun(Edge,below,join,.115,.115,14);
            spun(Edge,join,{join.X,join.Y,f-.392},.12,.12,14);
            spun(Edge,join,V3(join.X,run-1.848-.164-k*.38,join.Z),.119,.119,14);
        }
    }
    // Include the upper levels in the same two material batches as the racks.
    // FIRSTHAUL_LIGHTWELL
    void sideGreens(){
        for(int turn=0;turn<2;turn++){
            const bool bend=turn==0;
            const int n=bend?19:11;
            V3 a=bend?V3(cross,-17.4,f):V3(cross+2.,run,f);
            V3 dir=bend?-Y:X,side=bend?X:Y;
            double w=bend?149.6/n:81.5/n;
            for(int i=0;i<n;i++)for(double h:{-1.,1.}){
                if(!bend&&i>=11-ArcBays)continue;
                int type=gallery(bend,i,h);
                if(type>0&&type!=3)
                    cabinet(type,a+dir*((i+.5)*w)+side*(1.977*h),dir,side*(-h),w,true);
            }
        }
    }
    void duct(V3 a,V3 b,V3 side,int n){
        const V3 dir=(b-a).GetSafeNormal();
        const double pitch=(b-a).Size()/n;
        const int bend=dir.Y<-.5?1:0;
        for(int i=0;i<n;i++){
            const V3 at=a+dir*((i+.5)*pitch);
            if(!bend&&i>=11-ArcBays)break;
            bool rising=bend&&i>=7&&i<=11;
            if(!rising){
                panel(Primer,at+Z*3.59,dir,side,-Z,pitch,4.19,.216,.019,.005);
                panel(Seal,at+Z*3.43,dir,side,-Z,pitch,.64,.169,.012,.004);
            }
            for(double h:{-1.,1.}){
                V3 inner=side*(-h);
                const bool broken=h>0.&&(bend&&i==n-1);
                const double trim=broken?4.:0.;
                const V3 centre=at+side*(1.977*h)+dir*(trim*(bend?-.5:.5));
                const double w=pitch-trim;
                const int type=gallery(bend!=0,i,h);
                if(type){
                    cabinet(type,centre,dir,inner,w,false);
                    if(type==4)continue;
                    auto crown=centre+Z*3.225+inner*.142;
                    hull(Edge,crown-dir*w*.5,crown+dir*w*.5,(inner+Z).GetSafeNormal(),.55,.473,.55,.473);
                    continue;
                }
                panel(HardSteel,centre+Z*1.79,dir,Z,inner,w,3.63,.209,.018,.004);
                panel(Primer,centre+Z*.64+inner*.084,dir,Z,inner,w,1.25,.192,.094,.009);
                panel(Porcelain,centre+Z*2.27+inner*.08,dir,Z,inner,w-.025,1.845,.117,.134,.013);
                for(double z:{.14,1.11,2.98}){
                    V3 atLine=centre+inner*.112+Z*z;
                    hull(Edge,atLine-dir*w*.5,atLine+dir*w*.5,Z,.068,.089,.068,.089);
                }
                auto top=centre+Z*3.24+inner*.15;
                hull(Primer,top-dir*w*.5,top+dir*w*.5,(inner+Z).GetSafeNormal(),.62,.46,.62,.46);
                panel(Frost,top-Z*.109+inner*.261,dir,(inner+Z).GetSafeNormal(),(inner-Z).GetSafeNormal(),
                    w*.64,.082,.064,.011,.003);
                auto kerb=centre+inner*.174+Z*.118;
                hull(HardSteel,kerb-dir*w*.5,kerb+dir*w*.5,Z,.172,.186,.172,.186);
                int count=int(w/2.11);
                for(int t=0;t<count;t++){
                    const V3 frame=centre+dir*(w*((.5+t)/count-.5));
                    hull(HardSteel,frame,frame+Z*3.4,dir,.126,.365,.15,.37);
                    if(t==0){
                        // The frame stands in the raised kerb.
                        panel(Seal,frame+inner*.06+Z*1.55+dir*.32,dir,Z,inner,.276,.404,.11,.032,.005);
                    }
                }
            }
            if(rising)continue;
            const V3 atRib=at-dir*(pitch*.5)+Z*3.394;
            hull(Edge,atRib-side*1.957,atRib+side*1.957,dir,.19,.256,.19,.256);
            // End of the descending spine is at an open junction.
            if(!bend||i<n-1){
                auto q=at+Z*3.414;
                panel(Lamp,q,dir,side,-Z,1.64,.259,.049,.046,.006);
            }
        }
    }
    void transfer(){
        // Pressure bulkheads terminate the production run at the risers.
        for(int i:{7,12}){
            auto face=V3(cross-8.61,-17.4-i*149.6/19.,f+2.58);
            panel(HardSteel,face,X,Z,(i==7?-Y:Y),13.32,5.19,.243,.032,.005);
        }
        // L: close the outer wall of the bend; leave the other two sides open.
        duct({cross,-17.4,f},{cross,run-2.,f},X,19);
        // The transverse flight owns the whole corner ceiling, not two roofs.
        duct({cross+2.,run,f},{9.,run,f},Y,11);
        panel(HardSteel,{cross,run-2.,f+1.78},X,Z,Y,4.,3.59,.155,.015,.004);
        // End the main pipe against the return bulkhead at the turn.
    }
    void tray(double a,double b,double y,int id){
        const double x=(a+b)*.5,len=b-a;
        const V3 datum{x,y,f};
        const int count=id<14?4:3;
        for(int j=0;j<=count;j++){
            const double t=a+.101+(len-.202)*j/count;
            for(double h:{-1.,1.}){
                auto foot=V3(t,y+h*.481,f);
                panel(Edge,foot+Z*.047,X,Y,Z,.186,.183,.057,.031,.008);
                column(HardSteel,t,y+h*.481,f+.038,f+.79,.096,.079);
                if(id<22&&(j==0||j==count)){
                    column(Edge,t,y+h*.481,f+.767,f+2.335,.083,.067);
                    column(Primer,t,y+h*.481,f+2.24,f+2.338,.124,.082);
                }
                auto knee=foot+Z*.342;
                hull(Edge,knee,knee+Z*.292-Y*(.27*h),X,.063,.054,.063,.054);
            }
            hull(Primer,{t,y-.568,f+.702},{t,y+.568,f+.702},X,.124,.15,.124,.15);
        }
        for(double h:{-1.,1.}){
            V3 base=datum+Y*(h*.581);
            panel(Porcelain,base+Z*.856,X,Z,Y*h,len,.216,.096,.043,.011);
            rail(Edge,{a,y+.586*h,f+.976},{b,y+.586*h,f+.976},.042);
            // Substrate feed manifold underneath the tray; return is larger.
            const double z=f+(h>0.?.42:.53);
            rail(h>0.?Edge:Primer,{a+.1,y+.317*h,z},{b-.17,y+.317*h,z},h>0.?.094:.137);
            rail(Edge,{a+.1,y+.317*h,f+.738},{a+.1,y+.317*h,z},.084);
            rail(Edge,{b-.17,y+.317*h,f+.705},{b-.17,y+.317*h,z},.081);
            // Reflector lips return over the optical surface.
            if(id>=Grown)continue;
            auto top=datum+Z*2.318+Y*(h*.425);
            hull(Porcelain,top-X*(len*.5),top+X*(len*.5),Y,.213,.101,.213,.101);
            lid(Frost,top-Z*.055,len-.139,.154,.034);
        }
        for(double t:{a+.10,b-.10}){
            if(id<Grown)hull(Primer,{t,y-.552,f+2.31},{t,y+.552,f+2.31},X,.108,.094,.108,.094);
            panel(Porcelain,{t,y,f+.87},X,Y,Z,.18,1.115,.139,.042,.008);
        }
        panel(Seal,datum+Z*.83,X,Y,Z,len-.064,1.131,.072,.084,.009);
        for(int j=-1;j<=1;j++)
            panel(Primer,datum+Z*.936+Y*(j*.351),X,Y,Z,len-.079,.328,.123,.063,.009);
        if(id>=Grown)production(a,b,y);
        // A narrow grate on the wet side. Drip, return and inspection access.
        panel(HardSteel,datum+Y*.728+Z*.007,X,Y,Z,len,.151,.121,.029,.003);
        for(double k:{.683,.773})rail(Edge,{a,y+k,f+.004},{b,y+k,f+.004},.015);
    }
    // The vein runs continuously from the plug to the tip. Each lamina has
    // shared vertices, a real two-sided shader and its own vein coordinates.
    void rosette(V3 root,int id,double growth,bool fine){
        const int count=fine?12:7;
        const double variety=FMath::Sin(.476*id);
        for(int i=0;i<count;++i){
            const double age=1.-i/double(count);
            const double angle=2.39997*i+id*.682+.134*FMath::Sin(id*7.664+i*4.3);
            const V3 x=X*FMath::Cos(angle)+Y*FMath::Sin(angle);
            const V3 y=Z^x;
            const double height=(.107+(1.-age)*.145+.028*FMath::Cos(id*.321+2.47*i))*growth;
            const double reach=(.058+.151*age+.026*FMath::Sin(id*3.571-i))*growth;
            const double width=(.058+.026*age+.012*variety)*growth;
            const double bent=.25*FMath::Sin(id*.33+i*3.89);
            const double ridge=.35+.19*FMath::Sin(i*.712+variety);
            auto locus=[&](double s,double t){
                const double wave=FMath::Sin(UE_PI*t);
                const double crest=FMath::Sin(UE_PI*(.022+.957*t*(.582+.418*t)));
                const double roll=FMath::Sin(t*18.+angle*.81)*.078;
                const double d=width*(.109+crest)*s*(1.+s*.079+roll*s*s);
                const double lift=height*t+wave*(.036+.047*age)*growth-.027*growth*age*t*t;
                return root+x*(reach*t*(.377+.623*t)+.017*growth*s*s*wave)
                    +y*(d+bent*.071*growth*t*t)+Z*(lift+d*(s*ridge+bent*t)+.005*growth*wave*s*s*FMath::Sin(24.*t+id+s));
            };
            const int rows=fine?9:4,cols=fine?6:3,stride=cols+1;
            auto& sec=W.Sections[(i>=count-3||((i+id)%7==0))?Mark:Glass];
            const int base=sec.Vertex.Num();
            for(int k=0;k<=rows;k++)for(int u=0;u<=cols;u++){
                const double s=2.*u/cols-1.,t=double(k)/rows;
                // Differentiate in metres per UV unit. A raw millistep at
                // the petiole is smaller than the safe-normal threshold.
                const auto tan=((locus(s+.001,t)-locus(s-.001,t))*500.).GetSafeNormal();
                const auto along=((locus(s,t+.001)-locus(s,t-.001))*500.).GetSafeNormal();
                auto norm=(along^tan).GetSafeNormal();
                sec.Vertex.Add(locus(s,t)*100.);
                sec.Tangent.Emplace(tan,true);sec.Normal.Add(norm);sec.UV.Emplace(.5+.5*s,t);
                if(k<rows&&u<cols){
                    int a=base+k*stride+u;
                    sec.Face.Append({a,a+1,a+stride+1});sec.Face.Append({a,a+stride+1,a+stride});
                }
            }
        }
    }
    void living(){
        sideGreens();inspectionBridge(true);
        tables([&](double a,double b,double y,int id){
            // Fore and end rows are reachable at eye distance. Neighbouring
            // trays hold young seedlings in plugs at half the mature density.
            const bool nearRow=id<3||id==24||id==26||id==36||id==38;
            const int n=int((b-a)/(nearRow?.386:.541));
            for(int i=0;i<n;i++)for(int k=-1;k<=1;k++){
                double x=a+(i+.5)*(b-a)/n;
                const int key=id*91+i*3+k+7;
                double mass=(id<22?(nearRow?.471:.396):(nearRow?1.248:1.097))+.109*FMath::Sin(key*6.571);
                const V3 seat{x,y+.351*k,f+.936};
                if(nearRow){
                    spun(HardSteel,seat-Z*.011,seat+Z*.021,.072,.083,14,Seal);
                    spun(Edge,seat+Z*.021,seat+Z*.028,.083,.079,14,Seal);
                    spun(Seal,seat+Z*.026,seat+Z*.031,.063,.062,14);
                }
                rosette(seat+Z*(nearRow?.031:.001),key,mass,nearRow);
                if(id>=Grown)for(int layer=1;layer<=2;layer++){
                    int varietyKey=key+layer*719;
                    const double growth=layer==1?mass*1.084:mass*.799;
                    V3 plug=seat+Z*levelPitch()*layer;
                    if(nearRow&&layer==1){
                        spun(Seal,plug-Z*.005,plug+Z*.021,.084,.093,12,Seal);
                        plug+=Z*.021;
                    }
                    rosette(plug,varietyKey,growth,nearRow&&layer==1&&k==0);
                }else if(nearRow){
                    for(double h:{-1.,1.}){
                        V3 tiny=seat+Y*(h*.121)+X*(.172*h);
                        if(tiny.X<a+.087||tiny.X>b-.087)continue;
                        spun(Seal,tiny-Z*.008,tiny+Z*.016,.043,.046,9);
                        rosette(tiny+Z*.016,key+int(h)*93,mass*.514,false);
                    }
                }
            }
        });
    }
    // Fixed hydraulic connections. The sealed pipe union stays with the skid;
    // neither signing nor collecting the shipment can move it.
    void unionSeat(V3 at,V3 axis,double r,int slot=Edge){
        spun(slot,at-axis*.054,at+axis*.054,r*1.516,r*1.516,24);
        spun(HardSteel,at-axis*.007,at+axis*.007,r*1.558,r*1.558,24);
        for(double i:{-1.,1.})spun(Primer,at+axis*(i*.075),at+axis*(i*.097),r*1.134,r*1.134,20);
    }
    // A quarter-turn pipe. Start tangent a, finish tangent b.
    void elbow(V3 a0,V3 a,V3 b,double radius,double tube){
        V3 prev=a0;
        for(int i=1;i<=9;i++){
            double angle=i*(.5*UE_PI/9.);
            auto next=a0+a*(radius*FMath::Sin(angle))+b*(radius*(1.-FMath::Cos(angle)));
            V3 move=(next-prev).GetSafeNormal();
            spun(Edge,prev-move*.004,next+move*.004,tube,tube,14);
            prev=next;
        }
    }
    // The face of the skid must stay behind the service curb at X + .97.
    // Both levers live outside the free diameter of the removable flanges.
    static V3 controls(){return V3(-79.646,p+1.077,f+1.824);}
    static V3 suction(){return V3(-79.946,p-1.733,f+.897);}
    static V3 outlet(){return V3(-79.946,p-.591,f+1.955);}
    static V3 manometer(){return V3(-79.463,p-.591,f+2.589);}
    void spindle(V3 port,V3 axis,double r){
        unionSeat(port,axis,r,Primer);
        spun(Edge,port+X*r,port+X*.318,.065,.087,18);
        spun(Primer,port+X*.299,port+X*.352,.107,.107,16);
        spun(HardSteel,port+X*.334,port+X*.414,.052,.052,12);
    }
    void positions(bool running){
        // In-line means open, transverse isolates a sealed or unbolted pump.
        for(int k=0;k<2;k++){
            const auto centre=(k?outlet():suction())+X*.395;
            const auto dir=k?(running?Z:Y):(running?Y:Z);
            hull(Edge,centre-dir*.069,centre+dir*.29,X,.046,.084,.041,.057);
            hull(Mark,centre+dir*.157,centre+dir*.411,X,.056,.074,.062,.071);
            spun(Seal,centre+X*.021,centre+X*.053,.045,.046,6);
        }
        // This is a process indicator, not a calibrated pressure simulation.
        auto axis=manometer()+X*.009;
        V3 index=running?(-Y*.418+Z*.908):(Y*.807-Z*.59);
        hull(HardSteel,axis-index*.037,axis+index*.123,X,.007,.017,.005,.005);
        spun(Mark,axis,axis+X*.009,.021,.021,12);
    }
    void indicator(){
        auto centre=manometer();
        spun(Edge,centre-X*.522,centre-X*.099,.031,.033,14);
        spun(Primer,centre-X*.229,centre-X*.188,.061,.061,8);
        spun(HardSteel,centre-X*.112,centre-X*.013,.162,.179,36);
        spun(Edge,centre-X*.047,centre,.183,.18,36);
        spun(Porcelain,centre-X*.001,centre+X*.003,.152,.152,36);
        for(int i=-10;i<=10;i++){
            const double phi=i*(UE_PI*.069);
            const auto radial=Z*FMath::Cos(phi)+Y*FMath::Sin(phi);
            const auto origin=centre+X*.005;
            hull(i<-6?Mark:Seal,origin+radial*(i%5?.128:.104),origin+radial*.144,X,.003,.009,.003,.009);
        }
        // Separate cast starter body and signal insert. Supply enters the back.
        const auto terminal=controls();
        V3 post=terminal-X*.231;
        for(double h:{-.132,.132}){
            auto end=post+Y*h;
            hull(HardSteel,end,end-X*1.603,Y,.063,.22,.104,.248);
        }
        panel(Primer,terminal,Y,Z,X,.697,.427,.272,.063,.015);
        panel(Edge,terminal+X*.014,Y,Z,X,.658,.393,.04,.047,.009);
        panel(Seal,terminal+X*.027+Z*.036,Y,Z,X,.577,.248,.024,.028,.005);
        for(double h:{-.282,.282})for(double k:{-.144,.144}){
            auto end=terminal+Z*k+Y*h;
            spun(HardSteel,end+X*.007,end+X*.024,.017,.017,8);
        }
        spun(Seal,post,post-X*1.635,.042,.042,10);
        auto gland=terminal-X*.104+Y*.128-Z*.209;
        spun(HardSteel,gland,gland-Z*.089,.047,.045,12);
    }
    void power(double shift){
        auto top=controls()-X*.104+Y*.128-Z*.277;
        auto socket=V3(-79.695,p+.502+shift,f+1.145);
        panel(Primer,socket+Z*.075,X,Y,Z,.277,.267,.237,.032,.006);
        spun(Edge,socket+Y*.132,socket+Y*.191,.048,.048,12);
        // Service loop is slack before alignment, never left floating in space.
        auto end=socket+Y*.183;
        auto a=top,b=top-Z*(.461+.78*shift),c=end+Y*(.349-.38*shift);
        auto prev=a;
        for(int i=1;i<=18;i++){
            const double t=i/18.,u=1.-t;
            auto next=a*(u*u*u)+b*(3.*u*u*t)+c*(3.*u*t*t)+end*(t*t*t);
            auto dir=(next-prev).GetSafeNormal();
            spun(Seal,prev-dir*.002,next+dir*.002,.026,.026,9);
            prev=next;
        }
    }
    void exchanger(){
        const V3 at{-80.16,p,f};
        panel(HardSteel,at-X*.39+Z*.16,X,Y,Z,2.48,11.315,.234,.076,.012);
        panel(Primer,at-X*1.378+Z*1.992,Y,Z,X,11.14,3.71,.245,.136,.021);
        for(double t:{-4.92,-2.22,1.71,4.92}){
            auto foot=at-X*1.251+Y*t;
            hull(Edge,foot,foot+Z*4.702,Y,.218,.214,.2,.187);
            hull(Primer,foot+Z*4.617,foot+Z*4.617+X*1.084,Y,.196,.176,.154,.169);
        }
        hull(Edge,at-X*.184-Y*5.05+Z*4.619,at-X*.184+Y*5.05+Z*4.619,X,.164,.151,.164,.151);
        // Buffer vessel and the two narrower return strainers.
        for(int k=0;k<3;k++){
            V3 c=at+Y*(k==0?-3.25:k==1?2.51:3.527)-X*.255;
            double r=k==0?.79:.377,top=k==0?2.96:2.646;
            spun(Edge,c+Z*.16,c+Z*.35,r*.73,r*.73,26);
            spun(Primer,c+Z*.335,c+Z*.614,r*.64,r,32);
            spun(k==0?Porcelain:Primer,c+Z*.61,c+Z*top,r,r,32);
            for(int j=0;j<6;j++){
                double a=j*(UE_PI/14.),b=a+UE_PI/14.;
                spun(Edge,c+Z*(top+.43*r*FMath::Sin(a)),c+Z*(top+.43*r*FMath::Sin(b)),r*FMath::Cos(a),r*FMath::Cos(b),32);
            }
            for(double z:{.737,top-.205}){
                spun(HardSteel,c+Z*z,c+Z*(z+.112),r+.032,r+.032,26);
                spun(Edge,c+Z*(z+.024),c+Z*(z+.097),r+.045,r+.045,26);
                for(double t:{-1.,1.}){
                    auto pin=c+Y*(r*t)+Z*(z+.043);
                    hull(Primer,pin,pin-X*1.13,Z,.142,.124,.133,.133);
                }
            }
            // Vent and isolation cocks terminate the liquid sight glass.
            V3 shaft=c+X*(r+.112);
            double nearZ=1.029,farZ=top-.482;
            spun(Seal,shaft+Z*nearZ,shaft+Z*farZ,.045,.045,14);
            for(double h:{-1.,1.})spun(Primer,shaft+Z*nearZ+Y*(h*.068),shaft+Z*farZ+Y*(h*.068),.013,.013,8);
            auto gauge=shaft+X*.044;
            spun(Porcelain,gauge+Z*nearZ,gauge+Z*farZ,.019,.019,10);
            spun(Mark,gauge+Z*nearZ,gauge+Z*(nearZ+(farZ-nearZ)*(.577-k*.098)),.023,.023,10);
            for(double z:{nearZ,farZ}){
                spun(Edge,shaft+Z*z-X*.21,shaft+Z*z+X*.064,.079,.079,16);
                spun(HardSteel,shaft+Z*z+X*.061,shaft+Z*z+X*.079,.046,.046,8);
            }
            double y=junction(k);
            V3 n=c+Z*3.713;
            spun(Edge,c+Z*(top+.264*r),n,.102,.102,18);
            spun(Edge,n,at+Y*y-X*.255+Z*3.713,.103,.103,18);
            unionSeat(n-Z*.217,Z,.108);

        }
        // Ceiling return to the two wet tables. Carried by short trapeze rods.
        for(double s:{-1.,1.}){
            V3 joint=at+Y*(4.369*s)-X*.255;
            spun(Edge,joint+Z*.158,joint+Z*3.987,.124,.124,18);
            for(double z:{.37,1.47,3.38})unionSeat(joint+Z*z,Z,.121);
            elbow(joint+Z*3.987,Z,X,.236,.124);
            V3 a=joint+X*.236+Z*4.223;
            rail(Edge,a,V3(-63.638-(s>0.?.405:0.),a.Y,a.Z),.218);
            for(double u:{.48,3.06,5.98,8.96,12.03,15.13}){
                auto base=a+X*u;
                rail(Edge,base,base+Z*.741,.052);
                spun(HardSteel,base-X*.067,base+X*.067,.139,.139,12);
            }
            V3 strainer=at+Y*(4.369*s)-X*.255+Z*.248;
            spun(Edge,strainer-Z*.324,strainer,.124,.124,16);
        }
        // Bolted mounting rails, fixed suction and interchangeable delivery riser.
        for(double dx:{-.051,.58}){
            auto beam=at+X*dx+Z*.239;
            hull(Edge,beam-Y*1.84,beam+Y*1.796,X,.188,.178,.188,.178);
            for(double dy:{-1.48,-.746,.39,1.209}){
                V3 lock=beam+Y*dy;
                spun(HardSteel,lock+Z*.084,lock+Z*.143,.042,.043,6);
            }
        }
        V3 inlet=at+Y*(-1.023)+X*.214+Z*.897;
        spun(Edge,inlet-Y*1.852,inlet,.149,.149,24);
        unionSeat(inlet-Y*1.479,Y,.149);
        spindle(suction(),Y,.146);spindle(outlet(),Z,.109);indicator();
        V3 rise=at+X*.214+Z*1.464-Y*.591;
        spun(Edge,rise,rise+Z*1.632,.104,.104,18);
        unionSeat(rise+Z*1.281,Z,.104);
        elbow(rise+Z*1.631,Z,Y,.323,.104);
        spun(Edge,rise+Y*.323+Z*1.954,rise+Y*2.284+Z*1.954,.104,.104,18);
        V3 down=rise+Y*2.284+Z*1.954;
        elbow(down,Y,-Z,.128,.104);
        auto drop=down+Y*.128-Z*.128;
        const V3 foot=at+X*.525+Y*1.821+Z*.939;
        auto shoulder=V3(drop.X,drop.Y,foot.Z+.311);
        spun(Edge,drop,shoulder,.104,.104,18);
        unionSeat(drop-Z*.456,Z,.104);
        elbow(shoulder,-Z,X,.311,.104);
        // Vertical return joins a branched header outside the front faces of
        // both filter bowls. Both branches turn back into a flanged spigot.
        auto toe=foot+Y*.002;
        spun(Edge,toe-Y*.087,toe+Y*1.706,.103,.103,18);
        for(double h:{2.51,3.527}){
            V3 tee=foot+Y*(h-1.821);
            spun(HardSteel,tee-Y*.138,tee+Y*(h>3.?.069:.134),.121,.121,16);
            spun(Edge,tee,tee-X*.522,.096,.113,16);
            unionSeat(tee-X*.297,X,.102);
        }
        spun(Primer,toe-Y*.112,toe-Y*.081,.114,.114,12);
        // A rigid saddle on the slab, below the distribution header.
        auto columnAt=foot+Y*1.189;
        spun(HardSteel,columnAt-Z*.833,columnAt-Z*.084,.056,.057,12);
        spun(Edge,columnAt-Z*.794,columnAt-Z*.708,.132,.097,16);
    }
    static double junction(int k){return k==0?-4.369:4.369;}
    void replaceable(int phase){
        const V3 at{-80.16,p,f};
        V3 pump=at+X*.214+Z*.897-Y*.591;
        V3 inlet=pump-Y*.432;
        V3 feed=pump+Z*.567;
        positions(phase==2);
        if(phase==0){
            for(int i:{0,1}){
                V3 point=i?feed:inlet;
                V3 axis=i?-Z:Y;
                spun(Mark,point-axis*.058,point+axis*.038,.227,.229,20);
                spun(HardSteel,point+axis*.036,point+axis*.059,.156,.156,20);
            }
            return;
        }
        double offset=phase==1?.254:0.;
        power(offset);
        auto d=Y*offset;
        pump+=d;inlet+=d;feed+=d;
        spun(Edge,inlet,pump-Y*.123,.148,.202,24);
        spun(Primer,pump-Y*.141,pump+Y*.224,.399,.396,32);
        spun(HardSteel,pump-Y*.17,pump-Y*.126,.414,.413,32);
        spun(Primer,pump+Z*.14,feed,.148,.102,22);
        for(double h:{-.23,.214}){
            auto shoe=pump+Y*h-Z*.474;
            panel(Edge,shoe,X,Y,Z,.881,.17,.105,.042,.011);
            for(double i:{-1.,1.}){
                auto toe=shoe+X*i*.291;
                hull(Primer,toe,toe-X*i*.136+Z*.223,X,.122,.086,.111,.086);
            }
        }
        // A rigid motor and shaft guard on the far side of the volute.
        V3 axle=pump+Y*.289;
        spun(Edge,axle-Y*.119,axle+Y*.612,.156,.156,24);
        spun(Mark,axle+Y*.071,axle+Y*.411,.214,.214,24);
        V3 motor=axle+Y*.43;
        spun(HardSteel,motor,motor+Y*.923,.31,.309,24);
        for(int k=0;k<24;k++){
            double a=k*UE_PI/12.;
            V3 radius=X*FMath::Cos(a)+Z*FMath::Sin(a);
            auto fin=motor+radius*.314;
            hull(Edge,fin+Y*.053,fin+Y*.784,radius,.067,.024,.062,.024);
        }
        spun(Primer,motor+Y*.809,motor+Y*.931,.346,.346,24);
        spun(HardSteel,motor+Y*.929,motor+Y*.989,.316,.276,24);
        for(double s:{-.234,.238}){
            auto railAt=motor+Y*.42+X*s;
            hull(Edge,railAt-Z*.181,railAt-Z*.605,X,.119,.18,.186,.278);
        }
        if(phase==2){
            unionSeat(inlet,Y,.153,Primer);unionSeat(feed,Z,.109,Primer);
        }else{
            // Both coupling covers are in place until the next market cycle.
            for(int i:{0,1}){
                V3 point=i?feed-d:inlet-d;
                V3 axis=i?-Z:Y;
                spun(Mark,point-axis*.038,point+axis*.052,.187,.187,20);
            }
        }
    }
    // Low-pressure feed branches drop directly inside the end leg of each rack.
    // The A/B returns cross the spine in the service trench below the sole.
    void irrigation(){
        const V3 supply{-63.638,p-4.369,f+4.223};
        const V3 reflux{-63.638,p+4.369,f+4.223};
        for(int k:{0,1}){
            auto take=k?reflux:supply;
            const double offset=k?-.405:0.;
            V3 elbowTip=take+X*offset;
            rail(Edge,elbowTip,elbowTip+Y*(4.7-take.Y),.171);
            elbow(elbowTip+Y*(4.698-take.Y),Y,-Z,.223,.082);
            rail(Edge,{elbowTip.X,4.921,f+4.01},{elbowTip.X,4.921,f-.187},.165);
            V3 returnPost{-81.98+offset*.637,4.666-.456*k,f+4.223};
            rail(Edge,elbowTip+Y*(returnPost.Y-take.Y),returnPost,.121);
            rail(Edge,returnPost,{returnPost.X,p+6.04,f+4.223},.121);
            rail(Edge,{returnPost.X,p+6.04,f+4.223},{returnPost.X,p+6.04,f-.189},.121);
            // Bulkhead fittings at the wet deck and the below-floor service mains.
            {
                double bulkhead=-16.767+.481*k;
                V3 riser{k==0?cross-2.39:cross+2.39,bulkhead,f+2.386};
                rail(Edge,riser,riser-Y*(17.425+bulkhead),.104);
                rail(Edge,riser,riser+Z*1.837,.102);
                unionSeat(riser+Z*.307,Z,.066);
                rail(Edge,riser+Z*1.837,{-63.638+offset,bulkhead,f+4.223},.103);
                if(k==1)rail(Edge,{-63.638+offset,bulkhead,f+4.223},elbowTip,.103);
                else rail(Edge,{-63.638+offset,bulkhead,f+4.223},elbowTip,.132);
            }
            V3 station{26.01+.297*k,-174.925,f+4.06};
            rail(Edge,station,station+Y*19.839,.163);
            rail(Edge,station,station-Z*4.24,.163);
            unionSeat(station-Z*1.183,Z,.092);
            rail(Edge,station+Y*19.839,station+Y*19.839-Z*4.24,.163);
            for(double h:{-.751,.751}){
                auto rack=station+Y*9.93+Y*9.93*h;
                rail(Edge,rack,V3(rack.X,rack.Y,arch(rack.Y)),.049);
            }
        }
        tables([&](double a,double b,double y,int id){
            for(int k:{0,1}){
                const double sign=k?1.:-1.;
                const bool west=id>=14&&id<22;
                double x=west?a+.156:b-.207;
                double line=id>=22?26.01+.297*k:west?-81.98-.258*k:-63.638-.405*k;
                double ceiling=id>=22?4.06:4.223;
                V3 head{x,y+.317*sign,f+ceiling};
                if(id<34)rail(Edge,{line,head.Y,head.Z},head,.05);
                if(id>=22&&b<19.){
                    // First trunk continues over both tables. The far table
                    // taps the line above the same row, clear of its lights.
                    rail(Edge,head,V3(head.X,head.Y,arch(head.Y)),.048);
                }
                V3 leg=head-Z*(ceiling-(k?.42:.53));
                // The canopy service chase is outside the LED diffuser.
                rail(k?Edge:Primer,head,leg,.061);
                for(double z:{1.156,2.793}){
                    auto q=leg+Z*(z-(k?.42:.53));
                    spun(Edge,q-Z*.058,q+Z*.058,.049,.049,12);
                    if(z<1.21)spun(Primer,q,q+Y*(.167*sign),.047,.047,12);
                }
                rail(Edge,leg,{west?a+.10:b-.17,leg.Y,leg.Z},.082);
            }
        });
    }
    static V3 trolley(){return V3(15.573,run-1.5*2.67,f);}
    void install(){
        crew35(trolley(),X,Y);
        passage();transfer();exchanger();irrigation();radiatorPass();inspectionBridge(false);
        tables([&](double a,double b,double y,int id){tray(a,b,y,id);});
    }
};
