    // The propagation hall is one pressure volume. Four lower-level service
    // flights and the distributor above are on the wet side of the glazed
    // walk. One bay occupies exactly two transport cradles.
    static constexpr int ArcBays=RangePort::WalkBays;
    static constexpr double cell=RangePort::WalkCell;
    static constexpr double threshold=RangePort::WalkBegin;
    static constexpr double wallLimit=RangePort::WalkHalf;
    static constexpr double story=5.84;
    static constexpr double bottom=-2.*story-.597;
    static constexpr double crownHeight=65.4;

    V3 lineAt(int i,double y,double h)const{
        return V3(threshold+i*cell,run+y,f+h);
    }
    // Upright new growth inside a lower whorl. Continuous ribs, curled
    // margins and taper share the corresponding 0..1 lamina UV in both
    // renderers. The remote shelves use one less curved sample, not planes.
    void canopyBlock(V3 base,double size,int seed,bool vertical){
        constexpr int stride=3;
        const int leaves=vertical?6:4,steps=vertical?4:3;
        double t0=seed*2.39996323;
        for(int j=0;j<leaves;++j){
            const double angle=t0+2.39996*j+.136*FMath::Sin(t0*2.3+j);
            const V3 axis=X*FMath::Cos(angle)+Y*FMath::Sin(angle),tangent=Z^axis;
            const double a=size*(.947+.102*FMath::Cos(seed*.173+j*2.8));
            const double age=1.-(j+.12)/double(leaves);
            const double erect=.395+.354*(1.-age);
            const double distance=.174+.384*age;
            const double blade=.137+.091*age;
            const double lean=FMath::Cos(angle*2.71);
            auto& sec=W.Sections[j>=leaves-2||((j+seed)%7==0)?Mark:Glass];
            int start=sec.Vertex.Num();
            for(int k=0;k<=steps;++k){
                const double u=double(k)/steps;
                const double wave=FMath::Sin(UE_PI*u);
                const double width=.061+.973*FMath::Sin(UE_PI*(.018+.934*u*(.453+.547*u)));
                const double curl=.204*age;
                const V3 mid=base+(axis*(distance*u*(.374+.626*u))
                        +tangent*(.063*lean*u*u)
                        +Z*(erect*u+wave*curl))*a;
                const V3 rib=axis*(distance*(.374+1.252*u))+tangent*(.126*lean*u)
                        +Z*(erect+UE_PI*FMath::Cos(UE_PI*u)*curl);
                for(int h=-1;h<=1;++h){
                    const double bow=(.304+.146*wave)*h-.173*lean*u;
                    const V3 side=tangent+Z*bow-axis*(.079*h);
                    const V3 v=(mid+side*(h*a*width*blade));
                    sec.Vertex.Add(v*100.);
                    sec.Normal.Add((rib^side).GetSafeNormal());
                    sec.Tangent.Emplace(side.GetSafeNormal(),true);
                    sec.UV.Emplace(.5*(1.+h),u);
                    if(k<steps&&h<1){
                        const int c=start+k*stride+h+1;
                        sec.Face.Append({c,c+1,c+stride+1});
                        sec.Face.Append({c,c+stride+1,c+stride});
                    }
                }
            }
        }
    }
    // Two side landings, one for each bay. The guard openings, render
    // floor and the walkable strips refer to the same four support sections.
    static int branchAt(double h){return h>0.?3:5;}
    static double crossHead(double h){return threshold+(branchAt(h)+.5)*cell;}
    static constexpr double venture=4.36,nose=1.848;
    template<class F>static void between(double h,double railStart,double railEnd,F draw){
        const double here=crossHead(h);
        draw(railStart,here-.25*cell);
        draw(here+.25*cell,railEnd);
    }
    // The end posts and the centre pier carry a two-bay collection apron.
    // Access is through the crop-side rail break. Passing the post on the
    // dry side, a person can see the lift shuttle without entering its chase.
    static double liftHead(double h){return crossHead(h)-h*cell;}
    void crossover(double h){
        const auto side=Y*h;
        const auto at=V3(crossHead(h),run,f);
        const auto head=V3(liftHead(h),run,f);
        const auto s0=at+side*nose;
        const auto s1=at+side*venture;
        const double reach=venture-nose;
        const double extent=cell*.25;
        V3 fitted[20];int anchors=0;
        auto sill=[&](V3 a,V3 b,bool faced){
            hull(Primer,a+Z*.143,b+Z*.143,Z,.285,.109,.285,.109);
            rail(Edge,a+Z*1.21,b+Z*1.21,.056);
            V3 d=(b-a).GetSafeNormal();
            for(auto p0:{a,b}){
                bool occupied=false;
                for(int k=0;k<anchors;k++)if((fitted[k]-p0).Size()<.035){occupied=true;break;}
                if(!occupied){
                    fitted[anchors++]=p0;
                    hull(Edge,p0,p0+Z*1.21,X,.098,.099,.071,.082);
                }
            }
            if(faced)panel(Glass,(a+b)*.5+Z*.69,d,Z,Z^d,(b-a).Size()-.079,.834,.024,.026,.006);
            else rail(Primer,a+Z*.627,b+Z*.627,.043);
        };
        auto lift=head+side*venture;
        auto mid=(s0+s1)*.5-X*(h*cell*.5);
        panel(Primer,mid,X,side,Z,cell*1.5+.018,reach+.012,.218,.024,.006);
        for(double dx:{extent,0.,-cell*.5,-cell,-cell-extent}){
            auto k=s0+X*(h*dx),n=k+side*reach;
            hull(Edge,k-Z*.235,n-Z*.235,X,.182,.262,.182,.262);
            hull(HardSteel,k-Z*.19,n-Z*.994,X,.133,.202,.169,.211);
        }
        sill(s0+X*(h*extent),s1+X*(h*extent),true);
        sill(lift-X*(h*extent)-side*reach,lift-X*(h*extent)-side*.281,true);
        // Picking bay and hoist: guard the lift behind the transfer rail.
        // Mount the rail 28 cm inside the uprights so the walkway is continuous.
        auto rim=s1-side*.281;
        auto pitch=X*h;
        for(double sign:{-1.,1.}){
            auto endOf=s1+X*(sign*(cell*.5-.366));
            auto edge=s1+X*(extent*sign);
            sill(edge,endOf,true);
            sill(endOf,endOf+side*1.473,false);
        }
        V3 lipStart=rim-pitch*(cell*.5-.366);
        V3 lipMid=rim-pitch*(cell-.25*cell);
        V3 lipEnd=rim-pitch*(cell*1.25);
        sill(lipStart,lipStart+side*.281,false);
        sill(lipStart,lipMid,true);
        sill(lipMid,lipEnd,true);
        for(double dx:{.5,.75,1.,1.25}){
            auto p0=rim-pitch*(cell*dx);
            hull(Edge,p0-Z*.085,p0+side*.32-Z*.17,X,.102,.115,.112,.12);
        }
        auto lintel=s1+side*1.382;
        hull(Edge,lintel-X*(cell*.5-.366),lintel+X*(cell*.5-.366),Z,.09,.122,.09,.122);
        for(int i=-6;i<=6;++i){
            auto tap=lintel+X*(i*.497)+Z*.049;
            panel(Seal,tap,X,Y,Z,.423,.074,.013,.008,.002);
        }
    }
    // One nominal 420 mm plant pitch. A lift-out plate closes each trough.
    // Wall, open top, retaining rim and growing plug meet in this section.
    // Hydroponic raft. Flat recycled sheet, turned socket (the liner clips
    // under the edge), black wet seal, then the compressible nursery plug.
    // Tangent of the sheet stays parallel to the tray on both sides of the
    // walkway, so the sheet texture does not turn a sector at a time.
    void growSocket(V3 at,V3 side,double dx,double dy,int id){
        constexpr int around=32;
        struct Turn {double radius,level,incline;};
        auto band=[&](int mat,Turn outside,Turn inside){
            auto& batch=W.Sections[mat];
            const int start=batch.Vertex.Num();
            const bool flip=((X^side)|Z)>0.;
            for(int n=0;n<around;++n){
                double t=n*2.*UE_PI/around;
                double ax=FMath::Cos(t),ay=FMath::Sin(t);
                V3 spoke=X*ax+side*ay;
                for(Turn ring:{outside,inside}){
                    auto radial=spoke*ring.radius;
                    if(ring.radius<0.){
                        double amount=FMath::Min(dx/FMath::Max(.0001,FMath::Abs(ax)),dy/FMath::Max(.0001,FMath::Abs(ay)));
                        radial=(n%8==4)?X*(ax>0.?dx:-dx)+side*(ay>0.?dy:-dy):spoke*amount;
                    }
                    auto vtx=at+radial+Z*ring.level;
                    auto N=Z*FMath::Cos(ring.incline)+spoke*FMath::Sin(ring.incline);
                    auto T=(X-N*(X|N)).GetSafeNormal();
                    batch.Vertex.Add(vtx*100.);batch.Normal.Add(N);
                    batch.UV.Emplace((vtx|X)/1.3,(vtx|Y)/1.3);
                    batch.Tangent.Emplace(T,false);
                }
                int a=start+2*n,b=start+2*((n+1)%around);
                if(flip)batch.Face.Append({a,a+1,b+1,a,b+1,b});
                else batch.Face.Append({a,b+1,a+1,a,b,b+1});
            }
        };
        // Compress the grommet into the countersunk raft. The catchment
        // shoulder is lower than the crown so rinsing water drains back.
        band(Porcelain,{-1.,0.,0.},{.088,-.001,-.022});
        band(Edge,{.088,-.001,.58},{.082,.003,.31});
        band(Edge,{.082,.003,.31},{.078,.0035,-.26});
        band(Seal,{.078,.0035,.39},{.073,.006,.27});
        band(Seal,{.073,.006,.27},{.066,.006,-.17});
        band(Seal,{.066,.006,-.17},{.062,.001,-1.18});
        band(Primer,{.062,.001,-.24},{.055,-.001,-.18});
        band(Seal,{.055,-.001,-.04},{.029,-.002,.09});
        band(Seal,{.029,-.002,.09},{.021,-.002,.05});
        spun(Seal,at-Z*.026,at-Z*.002,.027,.021,24);
        // Two inset handholds in each removable raft. Break the long seam
        // only where a worker actually gets fingers under a panel.
        if(id%4==1||id%4==2){
            const double toward=id%4==1?-1.:1.;
            auto eye=at+X*(toward*(dx-.041));
            hull(Edge,eye-side*.065+Z*.0004,eye+side*.065+Z*.0004,Z,.004,.031,.004,.031);
            hull(Seal,eye-side*.057+Z*.0029,eye+side*.057+Z*.0029,Z,.0017,.022,.0017,.022);
            hull(Edge,eye-side*.064+X*(toward*.008)+Z*.004,eye+side*.064+X*(toward*.008)+Z*.004,Z,.003,.009,.003,.009);
        }
    }
    static bool closeUp(int i,double h,int j,int lev){
        return j==0&&i==branchAt(h)&&lev<2;
    }
    V3 trayDatum(V3 bed,V3 side,int row){
        return bed+side*(.057+.413*row)+Z*.141;
    }
    void growTable(V3 bed,V3 side,double span,int count,bool prime){
        auto a=bed-X*(span*.5),b=bed+X*(span*.5);
        // Lower pan holds the return below the removable lids. A turned-up
        // rim retains condensate. The crop lane projects 14 cm over its bearer.
        hull(Primer,a+side*.763-Z*.061,b+side*.763-Z*.061,Z,.16,1.89,.16,1.89,.095);
        hull(Porcelain,a-side*.162+Z*.047,b-side*.162+Z*.047,Z,.207,.058,.207,.058,.114);
        hull(Edge,a-side*.181+Z*.142,b-side*.181+Z*.142,Z,.032,.069,.032,.069);
        hull(Edge,a+side*1.504+Z*.041,b+side*1.504+Z*.041,Z,.157,.05,.157,.05);
        hull(HardSteel,a+side*.674+Z*.026,b+side*.674+Z*.026,Z,.038,1.609,.038,1.609);
        auto step=span/count;
        for(int row=0;row<4;row++){
            auto axis=trayDatum(bed,side,row);
            auto left=axis-X*(span*.5),right=axis+X*(span*.5);
            if(!prime){
                hull(Primer,left-Z*.046,right-Z*.046,Z,.092,.383,.092,.383,.066);
            }else{
                hull(Primer,left-Z*.048-side*.184,right-Z*.048-side*.184,Z,.094,.019,.094,.019);
                hull(Primer,left-Z*.048+side*.184,right-Z*.048+side*.184,Z,.094,.019,.094,.019);
                for(int k=0;k<count;++k){
                    auto socket=left+X*((k+.5)*step);
                    growSocket(socket,side,.5*step-.003,.189,k);
                }
            }
            for(double t:{-1.,1.}){
                V3 flange=axis+X*(t*(span*.5-.032));
                hull(Edge,flange-side*.182,flange+side*.182,Z,.036,.064,.036,.064,.204);
            }
        }
        for(double dx:{-.5,.5}){
            auto cap=bed+X*(span*dx);
            hull(Porcelain,cap-side*.162+Z*.018,cap+side*1.69+Z*.018,Z,.238,.032,.238,.032,.083);
        }
    }
    // Older outer leaves spill over the lip, young folded leaves form
    // the heart. The blade starts as a narrow petiole at the plug; a roll
    // along the margin and a curled tip separate it from the one below.
    void headLeaf(V3 at,int id,double scale,bool tender){
        const int count=tender?10:16;
        const double salt=id*.727069;
        const double vigor=FMath::Sin(salt*8.672);
        spun(Glass,at-Z*.017,at+Z*(.062*scale),.021,.013,9);
        const V3 sway=(X*FMath::Sin(salt)+Y*FMath::Cos(salt))*(.021*scale);
        for(int i=0;i<count;i++){
            const double age=1.-(i+.36)/count;
            const double a=i*2.39996323+id*.844979;
            const double e=FMath::Cos(a*4.034),v=FMath::Sin(6.923*a+id);
            const double az=a+.256*v;
            const V3 dir=X*FMath::Cos(az)+Y*FMath::Sin(az);
            const V3 tangent=Z^dir;
            const double openness=age*age*(3.-2.*age);
            const double r=scale*(.041+.151*openness+.013*e);
            const double h=scale*(.202-.131*openness+.019*v+.017*vigor);
            const double girth=scale*(.061+.048*age+.018*e+.009*vigor);
            const double bowl=.31+.284*(1.-openness)+.116*v;
            V3 root=at+dir*(.012*openness)+Z*((1.-age)*.044*scale);
            const auto locus=[&](double t,double s){
                const double w=FMath::Sin(UE_PI*t);
                const double phase=t*(24.+4.*v)+salt+i*.713;
                const double flank=FMath::Abs(s);
                const double edge=flank*flank*flank;
                const double crown=FMath::Sin(UE_PI*(.008+.973*t*(.23+.77*t)));
                const double ridge=(.148+.877*crown);
                const double wave=FMath::Sin(phase+s*3.26);
                double width=girth*ridge*(1.+s*.091+edge*(.118*wave+.039*FMath::Cos(phase*2.28+s)));
                double rib=scale*(.006+.006*w)*s*s/(.064+s*s);
                double rise=h*t+(.024+.094*openness)*w*scale+rib;
                double lip=edge*(.007+.008*e)*scale*wave*ridge;
                rise+=width*(bowl*s*s+.153*s*t*v)+lip;
                return root+dir*(r*t*(.63+.37*t)+scale*(.026*flank*flank*w-.036*(1.-age)*t*t*t))
                    +tangent*(s*width+.036*t*t*scale*e)+Z*rise+sway*t;
            };
            auto& sec=W.Sections[(age<.382||(i+id)%11==3)?Mark:Glass];
            int start=sec.Vertex.Num();
            int rows=tender?8:12,cols=tender?6:8;
            for(int k=0;k<=rows;k++)for(int col=0;col<=cols;col++){
                double t=double(k)/rows,s=col*2./cols-1.;
                const auto p0=locus(t,s);
                auto tx=((locus(t,s+.00083)-locus(t,s-.00083))*600.).GetSafeNormal();
                auto ty=((locus(t+.00083,s)-locus(t-.00083,s))*600.).GetSafeNormal();
                sec.Vertex.Add(p0*100.);
                sec.Normal.Add((ty^tx).GetSafeNormal());sec.Tangent.Emplace(tx,true);
                sec.UV.Emplace(.5+.5*s,t);
                if(k<rows&&col<cols){
                    int n=start+k*(cols+1)+col;
                    sec.Face.Append({n,n+1,n+cols+2});sec.Face.Append({n,n+cols+2,n+cols+1});
                }
            }
        }
    }
    // Each riser is attached to a cross-frame. Paired feed/return branches
    // pass behind the aisle toe strip. The lamp also needs a hanger in a
    // dormant bay, even if that bay has been drained.
    void nutrientRack(V3 at,V3 side,int storey,int rows){
        const double reach=cell*.5-.468;
        const double lift=rows==3?1.489:2.121;
        const bool close=storey>=-1&&storey<=1;
        for(double end:{-1.,1.}){
            auto upright=at+X*(reach*end);
            auto attachment=at+X*(cell*.5*end);
            double service=end<0.?1.658:2.94;
            auto feet=upright+side*service;
            // Continuous run along the jamb keeps workers away from moving water.
            auto manifold=attachment+side*(end<0.?.49:.899);
            auto drop=feet-X*(end*.122)+side*(end<0.?.171:-.159);
            hull(HardSteel,upright+side*1.532+Z*.22,upright+side*3.281+Z*.22,X,.272,.26,.267,.223);
            hull(Edge,upright+side*3.077+Z*.143,upright+side*3.077+Z*5.62,X,.131,.179,.131,.179);
            auto haunch=upright+side*1.904+Z*5.36;
            hull(Edge,haunch,haunch+side*1.214,X,.142,.115,.142,.115);
            hull(Primer,haunch,haunch-side*.231-Z*.489,X,.13,.076,.122,.105);
            auto tap=manifold+Z*.368;
            auto first=drop+Z*.368;
            double cap=.954+(rows-1)*lift;
            spun(Edge,tap,first,.056,.056,8);
            spun(Edge,first,drop+Z*cap,.052,.052,8);
            if(close){
                spun(HardSteel,tap-Z*.097,tap+Z*.097,.162,.162,12);
                unionSeat(first+Z*.255,Z,.054,end<0.?Mark:Edge);
            }
            for(int i=0;i<rows;i++){
                auto rack=upright+Z*(.946+lift*i);
                auto seat=rack+side*1.57-Z*.207;
                auto emit=drop+Z*(.946+lift*i);
                hull(Edge,seat,seat+side*1.592,X,.14,.148,.146,.15);
                hull(Primer,seat+side*.614,seat+side*.308-Z*.458,X,.117,.136,.098,.126);
                auto clamp=rack+side*2.251+Z*(rows==3?1.295:1.819);
                hull(HardSteel,clamp-side*.35,clamp+side*.784,X,.137,.086,.159,.098);
                hull(Edge,clamp,clamp-Z*.169,X,.119,.171,.131,.169);
                spun(Edge,emit,emit+side*(end<0.?.583:-.449),.061,.061,8);
                if(close)spun(HardSteel,emit-Z*.11,emit+Z*.11,.077,.077,12);
            }
        }
    }
    // The dry footbridge runs with the service lines. Its ceiling is the
    // transmission floor of the solar arch. Removing that section in fields.inl
    // opens the correspondence between the actual range and the inspection walk.
    void inspectionBridge(bool greens){
        constexpr double width=1.848;
        constexpr double rackFront=4.36,limit=wallLimit;
        constexpr double tableLength=cell-.581;
        const double length=cell*ArcBays;
        const auto centre=lineAt(ArcBays/2,0,0);
        if(!greens){
            panel(HardSteel,centre+Z*bottom,X,Y,Z,length+.143,limit*2.,.442,.04,.01);
            // Ledges and two drops carry the bridge at each pair of bays.
            for(double h:{-1.,1.}){
                auto edge=centre+Y*(width*h);
                hull(HardSteel,edge-X*(length*.5)-Z*.286,edge+X*(length*.5)-Z*.286,Z,.606,.29,.606,.29);
                crossover(h);
                between(h,threshold,9.,[&](double lo,double hi){
                for(double z:{.156,1.15}){
                    auto c=edge+Z*z;
                    hull(Primer,c+X*(lo-centre.X),c+X*(hi-centre.X),Z,z<1.?.342:.099,.163,z<1.?.342:.099,.163);
                }
                auto hand=edge+Z*1.207-Y*(h*.127);
                rail(Edge,hand+X*(lo-centre.X),hand+X*(hi-centre.X),.066);
                });
                // Water mains leave the chase under the dry deck and turn up
                // inside the mains cupboard at the right bank.
                for(double k:{.0,.38}){
                    V3 source=edge+Y*h*(.164+k)-Z*.424;
                    spun(Edge,source-X*(length*.51),source+X*(length*.5),.136,.136,12);
                }
                for(int i=0;i<=ArcBays;++i){
                    auto supportAt=lineAt(i,h*width,0.);
                    hull(Edge,supportAt-Z*.477,supportAt+Z*1.204,X,.118,.151,.081,.131);
                    auto stem=supportAt+Y*h*.422-Z*.392;
                    hull(HardSteel,stem-Y*h*.44,stem+Y*h*.318,X,.144,.738,.144,.737);
                    hull(Primer,stem+Y*h*.29+Z*.287,supportAt+Y*h*(limit-width)+Z*.289,X,.211,.183,.211,.183);
                    if(i%2==0){
                        auto toe=supportAt+Y*h*(rackFront-width);
                        hull(Primer,toe-Z*3.72,supportAt-Z*.576,X,.31,.434,.253,.308);
                        hull(Edge,toe-Z*3.693,supportAt-Z*.628,X,.153,.42,.132,.36);
                        // Hooded work lights on the edge posts, hand height unobstructed.
                        hull(Edge,supportAt+Y*h*.051,supportAt+Y*h*.078+Z*3.175,X,.173,.187,.149,.198);
                        auto e=supportAt+Y*h*.075+Z*3.127;
                        hull(HardSteel,e,e-Y*h*.617,X,.234,.164,.196,.128);
                        panel(Frost,e-Y*h*.345-Z*.069,X,Y,-Z,.126,.432,.039,.019,.006);
                    }
                    if(i==ArcBays)continue;
                    for(int k=0;k<4;k++){
                        if(i==branchAt(h)&&(k==1||k==2))continue;
                        auto half=supportAt+X*(cell*(k+.5)*.25);
                        panel(Glass,half+Z*.704,X,Z,-h*Y,cell*.25-.043,.799,.033,.033,.006);
                        if(k==3)continue;
                        auto pivot=supportAt+X*(cell*(k+1)*.25);
                        hull(Edge,pivot+Z*.255,pivot+Z*1.16,X,.063,.085,.053,.072);
                        hull(Primer,pivot+Z*1.143,pivot+Z*1.182-Y*(h*.124),X,.05,.067,.041,.065);
                    }
                }
            }
            // Ring beam inside the fully glazed bay. The entry and picking
            // deck remain connected to the bridge without a step or a door.
            for(int i:{0,ArcBays}){
                const double s=i?1.:-1.;
                V3 start=lineAt(i,0.,0.);
                auto panelEnd=[&](double y0,double y1,double z0,double z1,int m){
                    panel(m,start+Z*((z0+z1)*.5)+Y*((y0+y1)*.5),Y,Z,-s*X,y1-y0,z1-z0,.31,.047,.017);
                };
                panelEnd(-limit,limit,bottom,-.044,HardSteel);
                panelEnd(-limit,limit,3.486,crownHeight,Primer);
                for(double t:{-1.,1.}){
                    panelEnd(t<0.?-limit:width,t<0.?-width:limit,-.079,3.56,Primer);
                    auto jamb=start+Y*(1.92*t);
                    hull(Edge,jamb,jamb+Z*3.602,Y,.284,.489,.348,.509);
                    hull(Edge,jamb+Z*3.288,jamb+Z*3.58-Y*t*.347,X,.444,.278,.412,.247);
                }
                hull(Edge,start+Z*3.562-Y*2.,start+Z*3.562+Y*2.,X,.503,.344,.503,.344);
                auto banner=start+Z*3.21-X*s*.26;
                panel(HardSteel,banner,Y,Z,-s*X,2.71,.192,.176,.069,.014);
                panel(Frost,banner-X*s*.092,Y,Z,-s*X,2.43,.084,.054,.031,.006);
                for(int j=1;j<11;j++){
                    const auto edge=start+Z*(story*j)-X*(s*.17);
                    hull(Edge,edge-Y*limit,edge+Y*limit,X,.305,.312,.305,.312);
                    for(double h:{-1.,1.})
                        hull(Primer,edge+Y*(h*limit),edge+Y*(h*(limit-1.95))+Z*1.255,X,.462,.372,.257,.331);
                }
            }
        }
        for(double h:{-1.,1.}){
            auto side=Y*h;
            auto skin=centre+side*limit+Z*((bottom+crownHeight)*.5);
            if(!greens){
                panel(Primer,skin,X,Z,-side,length+.284,crownHeight-bottom,.284,.134,.023);
                for(int i=0;i<=ArcBays;i++){
                    const V3 front=lineAt(i,h*rackFront,bottom);
                    const V3 back=lineAt(i,h*(limit-.36),bottom);
                    double rise=crownHeight-bottom;
                    if(i%2==0)hull(HardSteel,front,front+Z*rise,X,.389,.446,.321,.391);
                    else hull(Primer,front,front+Z*rise,X,.199,.238,.191,.236);
                    hull(HardSteel,back,back+Z*rise,X,.432,.527,.392,.513);
                    // The upper collector receives light across a clear span.
                    if(i%2==0){
                        auto toe=front+Z*(rise-1.077);
                        hull(Primer,toe,toe-side*rackFront,X,.336,.857,.315,.403);
                        hull(Edge,toe-Z*3.79,toe-side*3.04,X,.213,.371,.166,.187);
                    }
                    for(double dist:{.49,.899}){
                        auto riser=front+side*dist;
                        spun(Edge,riser,riser+Z*(rise-.27),.128,.128,10);
                    }
                    // Vertical cold-water feed is braced at each service landing.
                    for(int j=-2;j<11;j++){
                        auto foot=front+Z*(j*story-bottom);
                        hull(HardSteel,foot,foot+side*(limit-rackFront),X,.494,.593,.523,.748);
                        hull(Edge,foot-Z*1.424,foot+side*1.67-Z*.09,X,.292,.319,.262,.278);
                        if(i>0&&i<ArcBays&&j%3==0){
                            auto q=foot+side*1.12;
                            hull(Primer,q,q+Z*1.159,X,.526,.414,.257,.314);
                        }
                    }
                }
            }
            for(int j=-2;j<=10;++j){
                auto floor=centre+side*rackFront+Z*(j*story);
                if(!greens){
                    if(j==0)floor=floor-Z*.178;
                    hull(Edge,floor-X*(length*.5),floor+X*(length*.5),Z,.349,.314,.349,.314);
                    if(j==0)floor=floor+Z*.178;
                    // A 5.12 by 4.65 m opening, from the inner apron to the guide
                    // wall. The platform, not this slab, carries the load there.
                    const double hoistAt=(h>0.?2.5:6.5)*cell;
                    const double clearSpan=5.12;
                    double start=hoistAt-clearSpan*.5,end=hoistAt+clearSpan*.5;
                    auto slab=floor+side*((limit-rackFront)*.5);
                    panel(Primer,slab-X*((length-start)*.5),X,Y,Z,start+.034,limit-rackFront,.23,.045,.013);
                    panel(Primer,slab+X*(end*.5),X,Y,Z,length-end+.034,limit-rackFront,.23,.045,.013);
                    auto lip=floor+X*(hoistAt-length*.5);
                    panel(Edge,lip+side*.455,X,Y,Z,clearSpan,.913,.219,.04,.009);
                    panel(Primer,lip+side*5.896,X,Y,Z,clearSpan,.742,.219,.04,.009);
                    // Supply ducts occupy the rear of each module, never the catwalk.
                    const auto hose=floor+side*(limit-rackFront-.83)+Z*4.934;
                    spun(Edge,hose-X*(length*.5),hose+X*(length*.5),.314,.314,10);
                }
                // All the stacked tables leave a 1.35 m picking run on the inner lip.
                for(int i=0;i<ArcBays;i++){
                    auto centreline=lineAt(i,0.,j*story)+X*(cell*.5)+side*rackFront;
                    int seq=19+i*17+(j+2)*93+(h>0.?7:0);
                    if(!greens&&!(j==0&&(i==branchAt(h)||i==(h>0.?2:6)))){
                        auto sill=centreline-side*.015;
                        for(double z:{.586,1.16})
                            hull(Edge,sill+Z*z-X*cell*.5,sill+Z*z+X*cell*.5,Z,.064,.071,.064,.071);
                        for(int supportAt=-1;supportAt<=1;supportAt++){
                            V3 a=sill+X*(supportAt*cell*.25);
                            hull(Edge,a,a+Z*1.193,X,.062,.079,.057,.072);
                        }
                    }
                    const bool utilities=(i==2&&h>0.)||(i==6&&h<0.);
                    if(utilities){
                        if(!greens)lift37(centreline,side,j,j==(h<0.?0:1));
                        continue;
                    }
                    const bool dormant=(seq%11==1);
                    const int tiers=j>=3?2:3;
                    if(!greens)nutrientRack(centreline,side,j,tiers);
                    for(int level=0;level<tiers;level++){
                        V3 bed=centreline+side*1.66+Z*(.946+level*(tiers==3?1.489:2.121));
                        if(!greens){
                            auto start=bed-X*(tableLength*.5);
                            auto end=bed+X*(tableLength*.5);
                            if(closeUp(i,h,j,level))growTable(bed,side,tableLength,16,true);
                            else {
                                hull(Primer,start+side*.865,end+side*.865,Z,.265,1.811,.265,1.811,.089);
                                hull(Edge,start-Z*.018,end-Z*.018,Z,.127,.12,.127,.12);
                                for(double channel:{.268,.697,1.136}){
                                    auto q=side*channel+Z*.13;
                                    hull(Seal,start+q,end+q,Z,.029,.035,.029,.035);
                                }
                            }
                            hull(Primer,start+side*2.74,end+side*2.74,Z,.227,1.439,.227,1.439);
                            auto lamp=Z*(tiers==3?1.135:1.659)+side*.595;
                            hull(Edge,start+lamp,end+lamp,Z,.131,.643,.131,.643,.126);
                            if(!dormant){
                                hull(Frost,start+lamp-Z*.069,end+lamp-Z*.069,Z,.035,.411,.035,.411);
                            }
                            if(!level)for(double t:{-1.,1.}){
                                auto leg=centreline+X*t*(cell*.5-.51)+side*1.895;
                                hull(Edge,leg,leg+Z*5.419,X,.152,.233,.144,.216);
                            }
                        }else if(!dormant){
                            const bool near=closeUp(i,h,j,level);
                            int num=j>=3?10:16;
                            for(int plugNumber=0;plugNumber<num;plugNumber++){
                                // Use a different harvest cohort either side of each
                                // supply. A plug which has just been harvested keeps
                                // its seat. Patches of crop reach the canopy together.
                                auto point=bed+X*(tableLength*((plugNumber+.5)/num-.5));
                                int id=seq+437*level+plugNumber*33;
                                const double sunlit=FMath::Sin(seq*14.318+level*73.42);
                                double span=(tiers==2?.847:.592)*(.783+.243*sunlit+.10*FMath::Sin(id*23.668));
                                if(near){
                                    int block=plugNumber/5;
                                    for(int row=0;row<4;row++){
                                        auto root=trayDatum(point,side,row);
                                        int key=id+289*row;
                                        if(row<2){
                                            const bool tender=(block==0&&level==0&&h<0.)||(block==1&&h>0.&&level==1);
                                            double r=(tender?.598:1.065)+.052*row+.121*FMath::Sin(1.331*key)+.137*FMath::Cos(.571*seq+block);
                                            if((id+row*179)%53==29)continue;
                                            headLeaf(root+Z*.003,key,r,tender);
                                        }else{
                                            // The rear two sockets remain visible through the
                                            // foreground leaves. Share the exact blade and plug
                                            // profile, sampling it less often beyond the aisle.
                                            const bool fresh=(block+row+level)%4==1;
                                            const double rearScale=(fresh?.661:.962)+.102*FMath::Cos(8.973*key);
                                            headLeaf(root+Z*.003,key,rearScale,fresh,false,true);
                                        }
                                    }
                                }else{
                                    auto root=trayDatum(point,side,0)-Z*.006;
                                    canopyBlock(root,span,id,j>=-1&&j<=1);
                                    if(j<2)canopyBlock(root+side*.628,span*1.049,id+148,false);
                                }
                            }
                        }
                    }
                }
            }
        }
    }
