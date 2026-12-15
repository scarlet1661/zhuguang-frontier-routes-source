// Surface ports, metres above the existing local tangent. Approach is -X.
// Retain the 162 apron, service desk and guides. The continuous catchment,
// switching yards and security fence replace the old horizon proxy batch.
struct Lowlands:OrbitPier {
    explicit Lowlands(Metal& m):OrbitPier(m){}
    static constexpr double grade=-2.08;
    enum Type {PLOT_KINDS};
    struct Plot{Type kind;double x,y,b,d,h;};
    enum Line {Path_lorry,Path_glass,Path_belt,Path_conveyor};
    struct Link{Line kind;double w,x,y,b,d;};
    template<class P,class L>static void layout(bool quarry,P plot,L road){
        if(quarry){
            const Plot parcels[]={
PLOTS_OF_SHIJI
            };
            const Link paths[]={
PATHS_OF_SHIJI
            };
            for(const auto& lot:parcels)plot(lot);
            for(const auto& line:paths)road(line);
        }else{
            const Plot parcels[]={
PLOTS_OF_QINGHE
            };
            const Link paths[]={
PATHS_OF_QINGHE
            };
            for(const auto& lot:parcels)plot(lot);
            for(const auto& line:paths)road(line);
        }
    }
    void quad(int slot,V3 a,V3 b,V3 c,V3 d,V3 normal){
        // Reorient the three unique corners before Batch::quad sees a
        // triangular cap; swapping B and D there duplicates A on back faces.
        if(d.Equals(a,.000001)&&((((c-a)^(b-a))|normal)<0.))Swap(b,c);
        W.Sections[slot].quad(a*100.,b*100.,c*100.,d*100.,normal);
    }
    // Stepped foundation sinks below the surveyed 3 cm range of road elevations.
    void course(int m,V3 top,double w,double h,double z,double cut=.12){
        panel(m,top,X,Y,Z,w,h,z,cut,FMath::Min(.048,z*.19));
    }
    void tube(int m,V3 a,V3 b,double r){spun(m,a,b,r,r,10);}
    // Continuous barrel vault, eave thrust beam, exterior condensate drains.
    void greenhouse(const Plot& lot){
        const double hw=(lot.d-lot.y)*.5-.21,L=lot.b-lot.x-.62;
        V3 c{lot.x+.31,(lot.d+lot.y)*.5,grade};
        const double sill=1.06,shoulder=3.49;
        course(Edge,c+X*(L*.5)+Z*sill,L+.28,hw*2.+.39,sill+.44);
        auto bar=[&](int m,V3 a,V3 b){hull(m,a,b,X,.175,.178,.175,.178,.17);};
        auto arc=[&](int t,double x){
            double a=t*(UE_PI/16.);
            return c+X*x-Y*(hw*FMath::Cos(a))+Z*(shoulder+(lot.h-shoulder-.16)*FMath::Sin(a));
        };
        for(double h:{-1.,1.}){
            V3 at=c+Y*(h*hw);
            panel(Glass,at+X*(.5*L)+Z*2.23,X,Z,Y*h,L,2.52,.101,.045,.008);
            hull(Edge,at+Z*shoulder,at+X*L+Z*shoulder,Y,.345,.254,.345,.254);
            tube(Primer,at+Z*1.299,at+Z*1.299+X*L,.132);
        }
        for(int j=0;j<16;++j){
            V3 a=arc(j,0.),b=arc(j+1,0.);
            auto n=((a-b)^X).GetSafeNormal();if(n.Z<0.)n=n*-1.;
            quad(j==7||j==8?Primer:Glass,a,b,b+X*L,a+X*L,n);
            if(j==4||j==8||j==12)tube(j==8?Edge:Porcelain,b,b+X*L,.071);
            for(double u:{0.,L}){
                auto point=c+X*u+Z*shoulder;
                quad(Glass,arc(j,u),arc(j+1,u),point,arc(j,u),X*(u<1.?-1.:1.));
            }
        }
        for(int k=0;k<=15;++k){
            const double x=L*k/15.;
            for(int j=0;j<16;++j)bar(Porcelain,arc(j,x),arc(j+1,x));
            for(double h:{-1.,1.}){
                auto at=c+X*x+Y*(h*hw);
                bar(Primer,at+Z*sill,at+Z*shoulder);
            }
        }
        for(double h:{-1.,1.}){
            V3 end=c+X*(h>0.?L:0.);
            panel(Primer,end+Z*2.024,Y,Z,X*h,hw*2.,3.17,.17,.061,.014);
            panel(Seal,end+Z*1.902+X*(.067*h),Y,Z,X*h,3.381,3.13,.228,.175,.039);
            panel(HardSteel,end+Z*1.878+X*(.098*h),Y,Z,X*h,2.95,2.974,.114,.115,.014);
            course(Porcelain,end+Z*3.64,.55,3.78,.201);
        }
    }
    // An insulated receiving shed. Its ridge spans the short direction.
    // Cold-store dock hoods are on the road at y=45; other façades remain solid.
    // Only the two standing interfaces on the north face interrupt the
    // rails. They are locked to the live exclusion fence, never a fake exit.
    void fence(bool mine){
        const double deck=-1.655;
        auto section=[&](V3 start,V3 end,V3 face){
            auto axis=(end-start).GetSafeNormal();
            const auto length=(end-start).Size();
            const int n=1+int(length/4.85);
            panel(Edge,(start+end)*.5+Z*.24,axis,face,Z,length,.381,.29,.043,.016);
            for(double h:{.61,1.11,1.924}){
                const double r=h>1.5?.053:.031;
                tube(Edge,start+Z*h,end+Z*h,r);
            }
            for(int i=0;i<=n;i++){
                auto pad=start+axis*(length*i/n);
                course(Seal,pad+Z*.13,.371,.372,.229,.045);
                hull(HardSteel,pad+Z*.09,pad+Z*1.94,axis,.12,.235,.08,.102,.18);
            }
        };
        const V3 sw(-70.,-60.,deck),ne(70.,60.,deck),nw(70.,-60.,deck),se(-70.,60.,deck);
        // Recessed corner datum marks on the actual rim, outside door travel.
        for(int i:{-1,1})for(int j:{-1,1}){
            auto unitAt=V3(70.221*i,19.5*j,deck+1.914);
            panel(Seal,unitAt,Y,Z,X*-1.,1.411,.34,.491,.084,.061);
            panel(Lamp,unitAt-X*.071,Y,Z,X*-1.,1.063,.127,.183,.046,.019);
        }
        section(sw,se,X*-1.);section(sw,nw,Y*-1.);section(se,ne,Y);
        auto gate=[&](double a,double b,bool human){
            const double middle=70.008,span=b-a;
            auto center=V3(middle,(a+b)*.5,deck);
            const double high=human?2.72:2.;
            const int leaves=human?1:2;
            for(int i=0;i<leaves;i++){
                double w=span/leaves-.074;
                auto mid=center+Y*((i-(leaves-1)*.5)*w);
                panel(HardSteel,mid+Z*(high*.5+.017),Y,Z,X*-1.,w-.037,high,.197,.091,.025);
                panel(Primer,mid+Z*(high*.51)-X*.042,Y,Z,X*-1.,w-.269,high-.247,.158,.081,.015);
                if(human){
                    panel(Seal,mid+Z*1.726-X*.085,Y,Z,X*-1.,w-.51,.627,.112,.094,.022);
                    panel(Glass,mid+Z*1.722-X*.121,Y,Z,X*-1.,w-.71,.441,.113,.098,.026);
                }else{
                    for(double h:{.35,1.64}){
                        auto rail=mid+Z*h-X*.126;
                        hull(Edge,rail-Y*(w*.47),rail+Y*(w*.47),Z,.111,.13,.111,.13);
                    }
                }
            }
            for(double turn:{-1.,1.}){
                auto v=center+Y*(turn*span*.5);
                hull(Edge,v-Z*.112,v+Z*(high+.06),Y,.424,.442,.3,.38,.14);
                hull(Mark,v+Z*(high-.21),v+Z*(high+.032),Y,.366,.413,.368,.411);
            }
        };
        const double center=mine?42.:45.;
        V3 last=nw;
        if(mine){
            section(last,V3(70.,-51.432,deck),X);
            gate(-51.432,-48.568,true);last=V3(70.,-48.568,deck);
        }
        section(last,V3(70.,center-3.612,deck),X);
        gate(center-3.612,center+3.612,false);
        double entry=mine?52.:55.;
        section(V3(70.,center+3.612,deck),V3(70.,entry-1.445,deck),X);
        gate(entry-1.445,entry+1.445,true);
        section(V3(70.,entry+1.445,deck),ne,X);
    }
    // Slender grain silos on a sealed floor. The bucket elevator discharges
    // down the pitched spouts, clear of the truck route through the tower.
    // Actual loading side: recessed horizontal transfer throat, access
    // gantry and scupper connected to both side columns.
    void receiver(V3 foot,double half,double top){
        auto face=foot-X*.164;
        panel(Seal,face+Z*(top*.385),Y,Z,X*-1.,2*half-.588,top*.724,.431,.393,.115);
        panel(HardSteel,face+Z*(top*.394)-X*.045,Y,Z,X*-1.,2*half-1.242,top*.591,.166,.376,.086);
        double clear=half-.75;
        for(double h:{.3,.515}){
            auto beam=face-X*.174+Z*(top*h);
            hull(Edge,beam-Y*clear,beam+Y*clear,Z,.184,.29,.17,.29);
        }
        for(double side:{-1.,1.}){
            auto col=face+Y*(side*(half-.52))-X*.181;
            hull(Primer,col+Z*.322,col+Z*(top-.266),Y,.63,.6,.42,.48);
            hull(Mark,col+Z*.508,col+Z*1.335,Y,.79,.76,.78,.76,.141);
            hull(Edge,col+Z*(top*.45),col+Z*(top*.742)-X*1.53,Y,.27,.3,.23,.29);
        }
        auto cap=face-X*.776+Z*(top*.773);
        course(Edge,cap,2.14,2.*half+.05,.35,.18);
        panel(HardSteel,face+Z*(top*.88),Y,Z,X*-1.,half*1.824,top*.16,.473,.238,.071);
        for(int i=0;i<4;++i){
            auto pane=face-X*.073+Z*(top*.88)+Y*(half*(i-1.5)*.422);
            panel(Glass,pane,Y,Z,X*-1.,half*.386,top*.126,.214,.127,.036);
        }
    }
    void elevator(){
        V3 center{121.5,-7.,grade};
        course(Edge,center+Z*.681,49.98,50.67,.98,1.87);
        for(int j=0;j<2;j++){
            V3 column=center+Y*(j==0?-15.9:1.44);
            for(int i=-1;i<=1;i++){
                auto spout=column+X*(i*15.613);
                for(int k=0;k<8;k++){
                    double h=4.48+2.31*k;
                    spun(Porcelain,spout+Z*h,spout+Z*(h+2.324),6.81,6.81,28);
                    spun(Edge,spout+Z*(h-.05),spout+Z*(h+.13),6.919,6.919,28);
                }
                spun(Edge,spout+Z*22.926,spout+Z*26.39,6.936,.925,28);
                spun(HardSteel,spout+Z*26.37,spout+Z*27.,.79,.79,20);
                spun(Seal,spout+Z*2.46,spout+Z*4.51,2.684,6.782,24);
                spun(Primer,spout+Z*.416,spout+Z*2.76,3.,3.,16);
                for(int k=0;k<10;k++){
                    double t=UE_PI*(k*.2+.1);
                    auto v=Y*FMath::Sin(t)+X*FMath::Cos(t),u=Z^v;
                    auto p=spout+v*6.6;
                    hull(HardSteel,p+Z*.562,p+Z*4.788,u,.571,.67,.47,.557,.1);
                    hull(Edge,p+Z*4.511,p+Z*22.98,u,.162,.614,.187,.614,.15);
                }
                auto joint=spout+Z*27.;
                auto neck=center+Z*32.79+Y*13.3;
                spun(Primer,neck,joint,.423,.32,12);
            }
        }
        auto cap=center+Y*14.713;
        course(HardSteel,cap+Z*32.19,6.871,5.25,31.82,.489);
        for(double a:{-1.,1.})for(double b:{-1.,1.}){
            auto chord=cap+X*(a*3.39)+Y*(b*2.49);
            hull(Edge,chord+Z*.58,chord+Z*32.,Y,.813,.84,.68,.65,.16);
            for(double h:{5.,10.,15.,20.,25.}){
                auto lip=chord+Z*h;
                hull(Primer,lip,lip-X*(a*6.78)+Z*4.942,Y,.257,.255,.25,.251);
            }
        }
        course(Edge,cap+Z*31.88,9.84,8.6,.57,.74);
        course(Primer,cap+Z*34.13,8.91,7.87,2.63,.57);
        course(Porcelain,cap+Z*34.5,9.18,8.13,.424,.57);
        // Secondary feed from the enclosed personnel lock and a loading throat.
        auto by=V3(124.,17.,grade);
        course(Primer,by+Z*9.76,10.57,13.07,9.47,.74);
        course(Edge,by+Z*9.99,10.81,13.35,.318,.78);
        course(Seal,V3(110.,18.,grade+6.22),11.11,11.71,5.85,.43);
        for(double side:{-1.,1.}){
            V3 at=by+Y*(side*6.38);panel(Glass,at+Y*(side*.229)+Z*7.6,X,Z,Y*side,9.43,1.57,.23,.121,.04);
        }
        receiver(V3(104.43,18.,grade),5.81,6.22);
        receiver(V3(118.7,17.,grade),6.43,9.72);
        auto xfer=V3(110.,18.,grade+5.784);
        hull(HardSteel,xfer+Y*.1,cap+Z*13.14,X,2.17,1.68,2.17,1.68);
        auto x0=V3(110.,23.873,grade);
        panel(HardSteel,x0+Z*2.72,X,Z,Y,7.83,5.46,.197,.235,.043);
        for(double side:{-1.,1.}){
            auto edge=x0+X*(3.98*side);
            hull(Edge,edge,edge+Z*5.76,X,.335,.364,.34,.37);
        }
    }

    // Receiving apron of the mine. A tripper feeds the storage crescent,
    // the inner gravity bin can discharge into the inboard freight lock.
    void breaker(){
        auto pos=V3(129.,2.,grade);
        course(Edge,pos+Z*.459,65.193,57.35,.789,2.55);
        auto center=V3(140.,-6.,grade+.44);
        for(double sign:{-1.,1.}){
            auto bank=center+X*(sign*20.64);
            hull(HardSteel,bank-Y*18.,bank+Y*16.,Z,3.1,.833,3.1,.833,.12);
        }
        // Benched aggregate in a lined bin: asymmetric lobes under the two drops.
        for(int j=0;j<2;j++){
            V3 target=center+X*(j==0?-7.31:6.88)+Y*(j==0?-.822:2.83);
            double lift=j==0?9.17:12.76;
            int stone=j==0?HardSteel:Primer;
            auto at=[&](int n,int k){
                double q=k*(UE_PI/18.);
                double u=n/10.,s=FMath::Sin(q*4.+u*3.3)+FMath::Cos(q*13.+u*6.63);
                double r=(1.-u*.971)*(1.+.058*s);
                return target+X*(FMath::Cos(q)*r*11.63+u*1.518)+Y*(FMath::Sin(q)*r*14.1)+Z*(u*lift+s*.148-.19);
            };
            for(int k=0;k<36;k++){
                for(int n=0;n<10;n++){
                    auto a=at(n,k),b=at(n,k+1),d=at(n+1,k);
                    auto N=((b-a)^(d-a)).GetSafeNormal();
                    quad(stone,a,b,at(n+1,k+1),d,N.Z<0.?N*-1.:N);
                }
                auto apex=target+X*1.518+Z*(lift+.026);
                quad(stone,at(10,k),at(10,k+1),apex,at(10,k),Z);
            }
        }
        auto base=V3(108.,-5.,grade);
        course(HardSteel,base+Z*1.26,18.78,22.78,1.106,1.146);
        for(double s:{-1.,1.}){
            auto beam=base+Y*(s*9.);
            for(double k:{-1.,1.}){
                auto col=beam+X*(k*7.6);
                hull(Primer,col+Z*1.21,col+Z*18.9-X*k*2.46,X,1.135,1.26,.94,.992,.18);
                hull(Edge,col+Z*2.12,col+Z*16.13-X*k*11.9,X,.521,.549,.56,.581,.16);
                for(double h:{7.6,15.92})
                    hull(HardSteel,col+Z*h-X*k*2.,col+Z*h-X*k*2.-Y*s*14.,Z,.731,.917,.731,.917);
            }
        }
        course(Edge,base+Z*17.88,18.87,22.23,.837,.71);
        course(Mark,base+Z*23.06,14.794,19.16,5.314,1.271);
        course(HardSteel,base+Z*23.31,15.24,19.67,.38,.541);
        for(double sy:{-1.,1.}){
            V3 hopper=base+Y*(sy*5.);
            spun(HardSteel,hopper+Z*6.5,hopper+Z*10.826,1.36,4.72,16);
            spun(Edge,hopper+Z*10.76,hopper+Z*17.7,4.73,4.71,16);
            for(double z:{11.051,16.724})spun(Mark,hopper+Z*(z-.223),hopper+Z*z,4.837,4.837,16);
            auto cone=hopper+Z*23.24;
            spun(Primer,cone,cone+Z*4.7,4.54,2.58,20);
            spun(Edge,cone+Z*4.54,cone+Z*5.03,2.8,2.8,20);
        }
        auto feed=base+Y*1.7+Z*21.29;
        auto bridge=V3(153.,-3.3,grade+21.29);
        hull(HardSteel,feed,bridge,Y,3.4,1.03,3.4,1.03);
        for(double s:{-1.,1.}){
            for(double h:{-1.23,1.2}){
                auto q=Y*(s*1.854)+Z*h;
                hull(Mark,feed+q,bridge+q,Z,.311,.239,.311,.239);
            }
            for(int j=0;j<15;++j){
                auto corner=feed+X*(j*3.)+Y*(s*1.858);
                auto rise=Z*(j%2==1?1.16:-1.16);
                hull(Edge,corner+rise,corner+X*3.-rise,Y,.201,.228,.201,.228);
            }
            auto b=bridge+Y*(s*11.8)-X*1.53-Z*20.85;
            hull(Primer,b,bridge+Y*(s*1.51),X,1.24,1.446,.78,.84,.17);
        }
        for(int k=0;k<2;k++){
            auto chute=bridge-X*(k==0?5.13:19.44);
            hull(Edge,chute-Z*1.74,chute-Z*7.23,Y,3.33,3.79,2.12,2.17,.15);
            hull(HardSteel,chute-Z*1.78,chute-Z*.297,Y,4.256,4.382,4.21,4.344,.21);
        }
        receiver(V3(103.6,21.,grade),9.97,10.63);
        auto spout=base+Z*7.+Y*6.875;
        auto lock=V3(111.,21.,grade+7.);
        course(Primer,lock+Z*3.6,14.75,20.,10.35,1.051);
        course(Edge,lock+Z*3.96,15.,20.26,.47,.935);
        panel(Seal,lock+Y*10.-Z*3.57,X,Z,Y,8.97,6.77,.54,.39,.09);
        hull(Edge,lock,spout,X,3.21,2.79,3.21,2.79,.151);
        hull(Primer,V3(147.,7.,grade+15.2),V3(147.,7.,grade+6.25),X,4.17,4.11,3.76,3.72,.076);
        hull(Edge,V3(147.,7.,grade+15.15),V3(146.,-3.3,grade+20.94),X,3.045,3.045,3.021,3.021,.159);
    }
    // Collection aisles terminate in real insulated doors. South and west
    // façades face offloading craft, short sides face the service yards.
    void landing(const Plot& lot,V3 c,V3 A,V3 B,double L,double R,double lip,bool shipped){
        const bool mineral=lot.kind==Plot_screen||lot.kind==Plot_stock||lot.kind==Plot_head;
        const double zBay=FMath::Min(4.3,lip-1.25);
        for(double sign:{-1.,1.}){
            auto out=A*sign;
            auto end=c+out*(L-.058);
            const int n=R>14.?2:1;
            for(int j=0;j<n;j++){
                auto foot=end+B*((j-(n-1)*.5)*R);
                double h=shipped?zBay-.3:zBay;
                panel(Seal,foot+Z*(h*.5+.3),B,Z,out,4.73,h+.41,.52,.185,.036);
                panel(HardSteel,foot+out*.07+Z*(h*.5+.3),B,Z,out,4.17,h+.18,.117,.083,.024);
                // Lifted protective track, top flashing and load-bearing cheeks.
                auto lintel=foot+Z*(h+.51);
                hull(Edge,lintel-B*2.42,lintel+B*2.42,Z,.247,.411,.247,.411);
                for(double k:{-1.,1.}){
                    auto support=foot+B*(k*2.155)+out*.162;
                    hull(Primer,support+Z*.427,support+Z*(h+.562),B,.231,.29,.231,.269);
                }
                for(int p=1;p<4;p++){
                    auto line=foot+Z*(.34+h*p*.25)+out*.089;
                    hull(Edge,line-B*2.06,line+B*2.06,Z,.086,.07,.086,.07);
                }
            }
            if(lip>6.38){
                auto band=end+Z*(lip-1.1);
                panel(HardSteel,band,B,Z,out,2.*R-.85,1.47,.57,.178,.049);
                int panes=1+int(R/2.74);
                for(int k=0;k<panes;k++){
                    auto frame=band+B*((k+.5-.5*panes)*(2.*R-1.055)/panes)+out*.084;
                    panel(Glass,frame,B,Z,out,(2.*R-.93)/panes-.311,1.092,.207,.054,.022);
                }
            }
            // The mineral sheds carry side reaction through a continuous
            // stepped gantry, with a clear working width under the roof.
            if(mineral){
                for(double h:{5.39,10.06}){
                    auto span=end+Z*h;
                    hull(HardSteel,span-B*(R-.22),span+B*(R-.22),Z,.39,.557,.39,.557);
                    for(double s:{-1.,1.}){
                        auto foot=end+B*(s*(R-.79));
                        hull(Edge,foot+Z*h,foot+Z*(h+3.126)-B*(s*4.46),A,.413,.32,.413,.32);
                    }
                }
            }
        }
        // The raised spine is supported off the roof trusses. Screens and
        // storage vents exhaust above the ridge, not out onto the receiving lane.
        double run=L*1.39;
        auto at=c+Z*(lot.h-.165);
        if(lot.kind==Plot_sort||lot.kind==Plot_locker)return;
        double high=mineral?1.114:.662,depth=FMath::Min(R*.43,3.98);
        panel(Edge,at+Z*high,A,B,Z,run,depth,high+.77,.39,.063);
        panel(quarryWarm(lot)?Primer:Porcelain,at+Z*(high+.213),A,B,Z,run+.41,depth+.35,.24,.36,.061);
        int spans=1+int(run/4.16);
        for(double s:{-1.,1.}){
            for(int j=0;j<spans;j++){
                auto slat=at+A*((j+.5-.5*spans)*run/spans)+B*(s*(depth*.5+.045));
                panel(HardSteel,slat+Z*(high*.5),A,Z,B*s,run/spans-.32,high*.817,.124,.08,.026);
            }
            for(int j=0;j<=spans;j+=2){
                auto foot=at+A*((j-.5*spans)*(run-.46)/spans)+B*(s*(depth*.5+.12));
                hull(Primer,foot+Z*high,foot+B*s*.593-Z*.812,A,.197,.22,.197,.22);
            }
        }
    }
    static bool quarryWarm(const Plot& b){
        return b.kind==Plot_head||b.kind==Plot_screen||b.kind==Plot_stock;
    }
    // The upstream transfer floor carries the ore bins and a closed hoist.
    void headworks(const Plot& b){
        V3 mid{(b.b+b.x)*.5,(b.d+b.y)*.5,grade};
        double span=(b.d-b.y)*.5,half=(b.b-b.x)*.5;
        course(HardSteel,mid+Z*.72,2*half-.21,2*span-.21,1.09,.62);
        course(Primer,mid+Z*10.6,2*half-2.6,2*span-3.6,10.19,1.66);
        course(Edge,mid+Z*11.27,2*half-.52,2*span-.8,1.38,1.25);
        for(double sy:{-1.,1.}){
            auto bin=mid+Y*(sy*9.895);
            spun(Seal,bin+Z*9.97,bin+Z*16.4,2.25,7.371,28);
            spun(Primer,bin+Z*16.4,bin+Z*23.01,7.37,7.37,28);
            for(double h:{16.54,19.42,22.814})
                spun(Edge,bin+Z*(h-.23),bin+Z*(h+.216),7.53,7.53,28);
            spun(HardSteel,bin+Z*23.,bin+Z*27.,7.41,2.3,28);
            for(double sx:{-1.,1.}){
                auto pier=bin+X*(sx*10.6);
                hull(HardSteel,pier+Z*10.9,pier+Z*28.36,X,1.58,1.76,1.25,1.34);
                hull(Edge,pier+Z*10.9+X*sx*3.1,pier+Z*21.93,X,1.36,1.28,.973,1.03);
                for(double h:{15.6,21.45,26.2}){
                    course(Edge,pier-X*(sx*2.29)+Z*h,6.15,3.55,.61);
                }
            }
            course(Edge,bin+Z*28.43,23.39,5.3,1.722,.57);
            panel(Seal,mid+Y*(sy*(span-1.637))+Z*4.38,X,Z,Y*sy,12.87,8.26,.702,.75,.13);
            for(int j=-2;j<=2;j++){
                auto blade=mid+Y*(sy*(span-1.473))+Z*4.36+X*(j*2.43);
                panel(HardSteel,blade,X,Z,Y*sy,2.247,7.52,.458,.29,.07);
            }
        }
        for(double s:{-1.,1.}){
            auto w=mid+X*(s*10.6);
            hull(Edge,w-Y*12.+Z*21.68,w+Y*12.+Z*21.68,X,2.17,.676,2.17,.676);
            hull(HardSteel,w-Y*9.8+Z*11.17,w+Y*9.8+Z*21.58,X,.61,.61,.61,.61);
            hull(HardSteel,w+Y*9.8+Z*11.17,w-Y*9.8+Z*21.58,X,.61,.61,.61,.61);
        }
        course(Primer,mid+Z*31.74,8.27,30.5,3.667,1.535);
        course(Edge,mid+Z*32.,8.57,30.77,.297,1.718);
    }
    void storage(const Plot& lot,bool quarry){
        const bool shipped=lot.kind==Plot_cold||lot.kind==Plot_sort;
        const bool longY=(lot.d-lot.y)>(lot.b-lot.x);
        const auto A=longY?Y:X,B=longY?X:Y;
        const double L=(longY?lot.d-lot.y:lot.b-lot.x)*.5-.24;
        const double R=(longY?lot.b-lot.x:lot.d-lot.y)*.5-.23;
        const double rise=FMath::Min(lot.h*.146,R*.162);
        const double lip=lot.h-rise-.174;
        const int wall=lot.kind==Plot_screen?Mark:lot.kind==Plot_stock?Edge:Primer;
        const V3 c{(lot.x+lot.b)*.5,(lot.y+lot.d)*.5,grade};
        course(Edge,c+Z*.692,lot.b-lot.x-.047,lot.d-lot.y-.047,.99,.222);
        course(wall,c+Z*(lip+.03),lot.b-lot.x-.691,lot.d-lot.y-.694,lip-.37,.482);
        for(double sign:{-1.,1.}){
            const V3 line=c+Z*(lot.h-.14);
            const auto up=(Z*R+B*(sign*rise)).GetSafeNormal();
            const auto out=(sign*R*B-Z*rise).GetSafeNormal();
            const double span=FMath::Sqrt(R*R+rise*rise);
            panel(quarry?Primer:Porcelain,line+out*(span*.5),A,out,up,L*2.,span,.201,.07,.017);
            if(sign>0.)hull(Edge,line-A*L,line+A*L,B,.26,.14,.26,.14);
            auto eave=line+out*span-Z*.05;
            hull(HardSteel,eave-A*L,eave+A*L,Z,.297,.237,.297,.237);
            for(double h:{-1.,1.}){
                auto cap=line+A*(h*(L-.181));
                quad(wall,cap,cap+out*span,cap-Z*rise,cap,h*A);
            }
            int n=1+int(2.*L/8.34);
            for(int j=0;j<=n;++j){
                auto truss=A*((2.*L-.56)*(double(j)/n-.5));
                hull(Edge,line+truss,eave+truss,A,.16,.17,.16,.17);
                if(j%2)continue;
                auto foot=c+truss+B*(sign*(R-.093));
                hull(HardSteel,foot+Z*.646,foot+Z*lip,B,.21,.402,.21,.402);
            }
            auto band=c+B*(sign*(R-.056))+Z*(lip-.947);
            panel(HardSteel,band,A,Z,B*sign,2.*L-.19,1.18,.228,.183,.046);
            for(int j=0;j<n;j++){
                const V3 row=band+A*((j+.5)*2.*L/n-L)+B*(sign*.027);
                panel(Glass,row,A,Z,B*sign,L*2./n-.529,.854,.062,.089,.012);
            }
        }
        if(shipped){
            // Shaded loading pockets, projected only over the receiving slab.
            const int n=lot.kind==Plot_sort?2:3;
            for(int j=0;j<n;j++){
                const auto base=c+Y*(R-.028)+X*((j-(n-1)*.5)*8.31);
                panel(Seal,base+Z*2.39,X,Z,Y,5.758,4.49,.819,.369,.083);
                panel(Edge,base+Z*2.41+Y*.049,X,Z,Y,4.829,4.19,.107,.211,.044);
                for(double k:{-.5,.5}){
                    hull(Mark,base+X*(k*5.067)+Z*.33,base+X*(k*5.067)+Z*2.1,X,.302,.26,.302,.26);
                }
            }
        }
        landing(lot,c,A,B,L,R,lip,shipped);
    }
    void silo(const Plot& lot){
        const bool grain=lot.kind==Plot_ore||lot.kind==Plot_cell;
        const double w=lot.b-lot.x,d=lot.d-lot.y;
        const V3 c{(lot.x+lot.b)*.5,(lot.y+lot.d)*.5,grade};
        const int n=lot.kind==Plot_cell?4:grain?2:(w>d?1:2);
        const double r=FMath::Min(w*.414,d*.42/n),top=lot.h;
        course(HardSteel,c+Z*.34,w-.171,d-.171,.79,.51);
        for(int j=0;j<n;j++){
            auto axis=c+Y*((j-(n-1)*.5)*d/n);
            spun(Edge,axis+Z*.3,axis+Z*1.15,r+.23,r,32);
            spun(lot.kind==Plot_cell?Porcelain:grain?Primer:Porcelain,axis+Z*1.14,axis+Z*(top-1.05),r,r,32);
            spun(Edge,axis+Z*(top-1.05),axis+Z*(top-.297),r,.287*r,32);
            spun(HardSteel,axis+Z*(top-.299),axis+Z*top,r*.189,r*.189,16);
            for(double h:{1.36,top-1.12})
                spun(Edge,axis+Z*(h-.114),axis+Z*(h+.074),r+.092,r+.092,32);
        }
        if(lot.kind==Plot_ore&&lot.x==233.){
            // Bring both ends of the external belt into the *same* shrouded
            // two-way distributor, then divert the stream into each cell.
            auto hub=c+Z*6.64;
            const double reach=lot.y>140.?12.793:2.355;
            hull(Primer,hub-X*12.27,hub+X*reach,Y,3.09,1.47,3.09,1.47,.19);
            for(double sign:{-1.,1.}){
                auto rim=hub+Z*(.751*sign);
                hull(sign<0.?HardSteel:Edge,rim-X*12.27,rim+X*reach,Y,3.4,.254,3.4,.254,.185);
                hull(Mark,hub+Y*sign*.559,hub+Y*sign*2.371-Z*1.149,X,1.537,.944,1.238,.691,.164);
                hull(HardSteel,c+X*(sign*2.175)+Z*.309,hub+X*(sign*2.175)-Z*.865,Y,.617,.484,.544,.419);
            }
            course(Edge,hub+Z*1.145,4.91,3.317,.57,.167);
        }
        auto start=c-Y*(d*.411)+Z*(top-.233);
        auto finish=c+Y*(d*.411)+Z*(top-.233);
        hull(HardSteel,start,finish,X,.792,.258,.792,.258);
        for(double t:{-.32,.32})tube(Edge,start+X*t,finish+X*t,.093);
    }
EXCHANGE_36
    void base(bool mine,const Plot& b){
        if(mine&&b.kind==Plot_lift){stock36(V3(315.,145.,grade),X,Y);return;}
        if(b.kind==Plot_crusher){breaker();return;}
        if(b.kind==Plot_grain){elevator();return;}
        if(b.kind==Plot_head){headworks(b);return;}
        if(b.kind==Plot_house){greenhouse(b);return;}
        if(b.kind==Plot_ore||b.kind==Plot_tank||b.kind==Plot_cell){silo(b);return;}
        if(b.kind!=Plot_lift){storage(b,mine);return;}
        // Hardstand for future expansion: no beacon, lock or assignment.
        const double dx=b.b-b.x,dy=b.d-b.y;
        const auto c=V3((b.x+b.b)*.5,(b.y+b.d)*.5,grade);
        course(HardSteel,c+Z*(b.h-.05),dx,dy,b.h+.42,.668);
        for(int j=0;j<4;j++)for(int k=0;k<3;k++)
            course(Edge,c+X*((j-1.5)*dx*.25)+Y*((k-1)*dy/3.)+Z*b.h,dx*.25-.066,dy/3.-.066,.129,.083);
    }
    // The freight lane and enclosed personnel bridge pass at different levels.
    // A support on the centreline of any street would block service traffic.
    static bool clearPost(bool mine,V3 c){
        bool good=true;
        layout(mine,[](const Plot&){},[&](const Link& b){
            if(b.kind!=Path_lorry)return;
            V3 start(b.x,b.y,0.),d=V3(b.b,b.d,0.)-start;
            auto v=V3(c.X,c.Y,0.)-start;
            double t=FMath::Max(0.,FMath::Min(1.,(d|v)/(d|d)));
            if((v-d*t).Size()<b.w*.5+1.78)good=false;
        });
        return good;
    }
    void link(const Link& a,bool mine){
        auto begin=V3(a.x,a.y,grade),end=V3(a.b,a.d,grade);
        auto axis=(end-begin).GetSafeNormal(),side=Z^axis;
        const double len=(end-begin).Size();
        if(a.kind==Path_lorry){
            // Full-width joints; where routes meet keep top surfaces separate.
            double top=(FMath::Abs(axis.X)>.999?.119:FMath::Abs(axis.Y)>.999?.144:.169);
            panel(Frost,(begin+end)*.5+Z*top,axis,side,Z,len+1.115,a.w,.368,.412,.035);
            for(double sign:{-1.,1.}){
                auto shoulder=side*(sign*(a.w*.5-.19))+Z*top;
                hull(HardSteel,begin+shoulder+axis*.61,end+shoulder-axis*.61,side,.23,.063,.23,.063);
            }
            return;
        }
        bool belt=a.kind!=Path_glass;
        // Covered ore transfer crosses the truck lane above its 4.8 m envelope.
        double h=belt?6.64:6.58;
        if(!belt&&a.x<71.){
            // A sealed, two-level passenger lock on its own plinth.
            V3 station=begin+X*3.82;
            course(Edge,station+Z*.64,6.92,6.68,1.15,.742);
            course(Primer,station+Z*8.77,6.37,6.38,8.37,.861);
            course(Porcelain,station+Z*9.07,6.71,6.69,.35,.934);
            panel(Seal,station-X*3.29+Z*2.16,Y,Z,X*-1.,3.874,3.395,.396,.37,.091);
            panel(Edge,station-X*3.37+Z*2.15,Y,Z,X*-1.,3.319,3.021,.292,.207,.034);
            panel(Glass,station-X*3.32+Z*h,Y,Z,X*-1.,4.73,1.734,.461,.278,.067);
        }
        auto track=begin+Z*h,tail=end+Z*h;
        hull(belt?Primer:Glass,track,tail,side,a.w-.31,belt?1.47:2.96,a.w-.31,belt?1.47:2.96,.19);
        for(double sign:{-1.,1.}){
            auto r=Z*(sign*(belt?.751:1.472));
            hull(sign<0?HardSteel:Edge,track+r,tail+r,side,a.w,.254,a.w,.254,.185);
        }
        int n=1+int(len/(belt?10.5:6.1));
        for(int j=0;j<=n;j++){
            auto low=begin+axis*(len*j/n),at=low+Z*h;
            if((j!=0&&j!=n)&&clearPost(mine,low)&&(belt||j%2==1)){
                // No legs at the crossing joints on the receiving road.
                for(double sign:{-1.,1.}){
                    auto foot=low+side*(sign*.934);
                    course(Edge,foot+Z*.478,1.41,1.49,.659);
                    hull(HardSteel,foot+Z*.332,foot+Z*(h-(belt?.88:1.55)),axis,.87,.715,.624,.535,.11);
                }
            }
            hull(Edge,at-axis*.104,at+axis*.104,side,a.w+.02,belt?1.91:3.225,a.w+.02,belt?1.91:3.225,.155);

        }
    }
    // Replace six airborne survey markers with grounded optical units at the
    // same horizontal stations. Lenses face the inbound leg; paired centres
    // give true scale even when the ship has pitched forward.
    template<class F>static void stakes(bool mine,F accept){
        if(mine){
STAKES_SHIJI
        }else{
STAKES_QINGHE
        }
    }
    void runway(bool mine){
        stakes(mine,[&](V3 t){
            course(Edge,t+Z*.12,.98,1.38,.542,.161);
            hull(HardSteel,t+Z*.113,t+Z*1.33,Y,.289,.273,.167,.217);
            spun(Mark,t+Z*.28,t+Z*.528,.216,.211,12);
            const auto bar=t+Z*1.244;
            panel(Seal,bar,Y,Z,X*-1.,1.93,.419,.391,.108,.032);
            for(int k:{-1,0,1}){
                auto lens=bar+Y*(.592*k)-X*.063;
                panel(Edge,lens,Y,Z,X*-1.,.533,.313,.187,.091,.027);
                panel(Lamp,lens-X*.064,Y,Z,X*-1.,.367,.169,.113,.061,.012);
            }
        });
    }
    void build(bool mine){
        runway(mine);
        layout(mine,[&](const Plot& t){base(mine,t);},[&](const Link& t){link(t,mine);});
    }
    template<class F>static void solid(bool mine,F emit){
        stakes(mine,[&](V3 p){emit(p+V3(0.,0.,.746),V3(.49,.973,.746));});
        layout(mine,[&](const Plot& t){
            const double mound=(t.kind==Plot_crusher||t.kind==Plot_grain||t.kind==Plot_cell||t.kind==Plot_head||t.kind==Plot_lift||t.kind==Plot_house||t.kind==Plot_tank||t.kind==Plot_ore||t.kind==Plot_sort||t.kind==Plot_locker)?0.:(quarryWarm(t)?1.18:.724);
            emit(V3((t.b+t.x)*.5,(t.d+t.y)*.5,grade+(t.h+mound)*.5),V3((t.b-t.x)*.5,(t.d-t.y)*.5,(t.h+mound)*.5));},
            [&](const Link& a){
                if(a.kind==Path_lorry)return;
                double half=a.w*.5+.012;
                auto c=V3((a.x+a.b)*.5,(a.y+a.d)*.5,grade+(a.kind!=Path_glass?6.64:6.58));
                V3 ext(FMath::Max(half,FMath::Abs(a.b-a.x)*.5),FMath::Max(half,FMath::Abs(a.d-a.y)*.5),a.kind!=Path_glass?.96:1.62);
                emit(c,ext);
                if(a.kind==Path_glass&&a.x<71.)
                    emit(V3(a.x+3.82,a.y,grade+4.535),V3(3.46,3.35,4.535));
                V3 d=V3(a.b-a.x,a.d-a.y,0.);
                const int n=1+int(d.Size()/(a.kind!=Path_glass?10.5:6.1));
                for(int j=1;j<n;j++){
                    auto low=V3(a.x,a.y,grade)+d*(double(j)/n);
                    if(clearPost(mine,low)&&(a.kind!=Path_glass||j%2==1)){
                        const V3 extents(0.,0.,2.86);
                        emit(low+extents,extents+V3(1.65,1.65,0.));
                    }
                }
            });
    }
};
