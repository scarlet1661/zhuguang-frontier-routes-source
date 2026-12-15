// Station rooms use ship-forward X, the transfer runs to starboard +Y.
// The last turntable is 17.5 m from centre. The track continues behind
// the lift gate at 24 m, to 3 individually forkable beds (25.5/27.5/29.5).
struct ScaleHouse: OrbitPier{
    explicit ScaleHouse(Metal& p):OrbitPier(p){}
    static constexpr double BaseZ=-1.635,Home=17.50;
    void top(int m,double x,double y,double z,double dx,double dy,double h,double bevel=.018){
        panel(m,V3(x,y,BaseZ+z),X,Y,Z,dx,dy,h,bevel,FMath::Min(.009,h*.24));
    }
    void line(double d){
        const double x=1.85*d;
        // Webs and replaceable bearing trays. The original shutter is
        // kept clear; a pallet straddles the threshold from both ends.
        for(int piece=0;piece<2;piece++){
            const double a=piece?24.5:16.68,b=piece?30.26:24.12,mid=(a+b)*.5;
            for(int side:{-1,1}){
                double q=x+side*.611;
                top(HardSteel,q,mid,.096,.163,b-a,.095);
                top(Primer,q,mid,.253,.081,b-a-.023,.165);
                top(Edge,q,mid,.274,.09,b-a-.042,.031);
                for(int i=0;i<7;i++){
                    double row=a+.19+(b-a-.38)*i/6.;
                    top(Edge,q,row,.043,.27,.235,.041);
                    top(Seal,q+side*.095,row,.049,.038,.059,.012);
                    top(Seal,q,row,.126,.127,.142,.081);
                }
            }
            top(Seal,x,mid,.167,1.16,b-a-.11,.048);
            // Cross rollers seat under pallet runners. Leave two open
            // channels on each pickup bed, parallel to the tine stroke.
            for(int i=0;i<38;i++){
                double t=a+.137+i*.201;
                if(t>b-.067)break;
                bool shoe=false;
                for(double k:{Home,25.5,27.5,29.5})if(FMath::Abs(t-k)<.86)shoe=true;
                if(shoe)continue;
                hull(Edge,V3(x-.591,t,BaseZ+.258),V3(x+.591,t,BaseZ+.258),Y,.124,.124,.124,.124,.293);
                for(int side:{-1,1})top(HardSteel,x+side*.614,t,.288,.112,.119,.087);
            }
        }
        for(double k:{Home,25.5,27.5,29.5}){
            top(Primer,x,k,.197,1.19,1.58,.08,.041);
            for(double s:{-.49,0.,.49}){
                top(HardSteel,x,k+s,.253,1.23,.246,.077);
                for(double ds:{-.06,.06})
                    hull(Edge,V3(x-.589,k+s+ds,BaseZ+.267),V3(x+.589,k+s+ds,BaseZ+.267),Y,.106,.106,.106,.106,.293);
            }
            for(int side:{-1,1}){
                top(Seal,x+.609*side,k,.275,.082,1.546,.179);
                for(double e:{-.61,.61}){
                    top(Edge,x+.609*side,k+e,.296,.097,.289,.093);
                    spun(HardSteel,{x+.609*side,k+e,BaseZ+.296},{x+.609*side,k+e,BaseZ+.301},.023,.023,6);
                }
            }
        }
        // A pallet finally seats against two replaceable bumpers, clear
        // of the fork and both wheels. The inboard faces are 562 mm from
        // the origin; runner and band together reach 540 mm. Inbound tines
        // place the pallet vertically and lift clear before turning.
        for(double h:{-1.,1.}){
            const double end=x+h*.43;
            top(HardSteel,end,16.735,.354,.302,.437,.289,.067);
            top(Primer,end,16.742,.394,.26,.363,.196,.061);
            auto A=V3(end,16.837,BaseZ+.337);
            panel(HardSteel,A,X,Z,Y,.238,.172,.148,.044,.009);
            panel(Seal,A+Y*.101,X,Z,Y,.184,.147,.106,.041,.008);
            for(double k:{-1.,1.}){
                V3 bolt=V3(end+k*.079,16.615,BaseZ+.39);
                spun(Edge,bolt,bolt+Z*.012,.025,.019,8);
                spun(Seal,bolt+Z*.012,bolt+Z*.014,.011,.011,6);
            }
        }
        top(Primer,x,16.695,.299,1.328,.244,.277,.052);
        panel(Seal,{x,16.568,BaseZ+.16},X,Z,-Y,1.142,.154,.021,.022,.005);
        for(double f:{-1.,1.})
            panel(Edge,{x+.445*f,16.546,BaseZ+.16},X,Z,-Y,.157,.124,.023,.02,.006);
        // A bent tube returns into its landing at the jamb. Stanchions
        // bolt through a single flange. Only the two end shoes are marked.
        const double w=d*3.353;
        for(int i=0;i<5;i++){
            const V3 p(w,16.44+i*1.31,BaseZ);
            spun(Edge,p+Z*.005,p+Z*.037,.128,.121,18);
            spun(HardSteel,p+Z*.035,p+Z*.117,.077,.053,16);
            for(double j:{-1.,1.}){
                const V3 base=p+Y*(j*.093)+Z*.036;
                spun(HardSteel,base,base+Z*.013,.016,.016,6);
            }
            spun(Edge,p+Z*.091,p+Z*.957,.043,.043,14);
            for(double z:{.415,.964}){
                auto a=p+Z*z;
                spun(HardSteel,a-Y*(i==0?.04:.055),a+Y*.056,.049,.049,14);
            }
        }
        for(double h:{.415,.964})spun(Edge,{w,16.407,BaseZ+h},{w,21.68,BaseZ+h},.0415,.0415,16);
        // Load is indicated at one weighed head, no ornamental light pods.
        auto foot=V3(d*2.977,Home+.43,BaseZ);
        // Gauge bolts to a common foot with the outboard guard. Keep the
        // optical axes on station and a full strip of daylight on the rail.
        top(Edge,d*3.149,Home+.43,.062,.585,.484,.062,.079);
        for(double z:{.507,1.472}){
            V3 b=foot+Z*z;
            hull(HardSteel,b,b+X*(d*.376),Y,.129,.104,.129,.104);
        }
        columnGuard(foot+X*(d*.376));
        hull(Primer,foot+Z*.082,foot+Z*2.66,Y,.249,.118,.233,.118,.14,Edge);
        spun(Edge,foot+Z*2.599,foot+Z*2.702,.113,.054,14);
        top(Primer,foot.X,foot.Y,.176,.291,.388,.176);
        // The load cell feeds the head through a flexible channel.
        auto stem=foot+X*(d*.069);
        spun(Seal,stem+Z*.103,stem+Z*2.631,.023,.023,10);
        for(double z:{.174,.539,1.834,2.522}){
            spun(HardSteel,stem+Z*z,stem+Z*(z+.027),.032,.032,12);
        }
        threshold(x);
        head(d);
    }
    void threshold(double x){
        // Only the flush contact strip crosses the pressure door. Leave
        // the whole sweep y=24.20..24.41 clear above the recessed sill;
        // paired drive rollers at either side carry a 1.6 m tray across.
        top(HardSteel,x,24.309,.006,1.557,.768,.029,.018);
        top(Primer,x,24.314,.009,1.482,.262,.016,.016);
        for(double y:{24.227,24.399})top(Edge,x,y,.012,1.47,.042,.011,.008);
        for(double s:{-1.,1.}){
            const double end=s<0?24.120:24.500;
            const double y=end+s*.031;
            const V3 mid(x,y,BaseZ+.251);
            spun(HardSteel,mid-X*.709,mid+X*.709,.039,.039,16);
            for(double f:{-1.,1.}){
                const V3 axis=mid+X*(.617*f);
                const double q=axis.X;
                top(Primer,q,y+s*.041,.24,.189,.245,.206,.018);
                top(Edge,q,y+s*.033,.064,.213,.216,.055,.014);
                spun(Primer,axis-X*.078,axis+X*.078,.063,.063,16);
                spun(Edge,axis+X*(.074*f),axis+X*(.093*f),.045,.041,16);
                spun(Seal,axis+X*(.092*f),axis+X*(.11*f),.019,.019,6);
                for(double a:{.104,.332})
                    spun(Edge,mid+X*(a*f),mid+X*((a+.21)*f),.069,.069,20);
                top(Seal,q,y+s*.079,.267,.077,.073,.086,.012);
            }
            top(HardSteel,x,y+s*.046,.172,1.17,.161,.087,.024);
        }
    }
    static V3 dial(double d){return {d*2.977,17.754,BaseZ+1.914};}
    void head(double d){
        const V3 a=dial(d);
        for(double off:{-.072,.072}){
            spun(Edge,a+Z*off+Y*.047,a+Z*off+Y*.199,.024,.024,12);
            for(double b:{-.183,.183}){
                spun(HardSteel,a+Z*off+X*b+Y*.021,a+Z*off+X*b-Y*.007,.008,.008,8);
            }
        }
        panel(HardSteel,a,X,Z,-Y,.418,.244,.091,.029,.011);
        panel(Glass,a-Y*.004,X,Z,-Y,.323,.196,.008,.013,.004);
        hull(Edge,a-X*.214-Y*.012+Z*.111,a+X*.214-Y*.012+Z*.111,Y,.139,.015,.139,.015,.173);
        // Displayed in manifest units. Never derive a mass from volume.
        for(double s:{-.038,.038})
            panel(Frost,a+V3(s-.076,-.0053,-.016),X,Z,-Y,.012,.085,.002,.002,.0004);
        panel(Frost,a+V3(-.076,-.0053,-.058),X,Z,-Y,.078,.011,.002,.001,.0004);
    }
    void display(int units){
        constexpr unsigned char code[]={63,6,91,79,102,109,125,7,127};
        auto digit=[&](int n,double x,double z,double u,double h){
            if(code[units]&(1<<n))panel(Frost,{.069+x,-.0054,z},X,Z,-Y,u,h,.002,.003,.0003);
        };
        digit(0,0,.067,.074,.013);digit(3,0,-.067,.074,.013);digit(6,0,0.,.074,.013);
        digit(1,-.04,.033,.014,.058);digit(2,-.04,-.033,.014,.058);
        digit(4,.04,-.033,.014,.058);digit(5,.04,.033,.014,.058);
    }
    void columnGuard(V3 b){
        columnJoint(b);hull(Primer,b+Z*.048,b+Z*1.61,X,.123,.153,.115,.127);
        hull(Edge,b+Z*1.57,b+Z*1.64,X,.125,.139,.105,.12);
    }
    void columnJoint(V3 b){
        top(HardSteel,b.X,b.Y,.099,.19,.216,.068);
        for(double h:{-1.,1.})top(Edge,b.X,b.Y+h*.078,.113,.036,.036,.031);
    }
    void depot(){
        for(double d:{-1.,1.}){
            line(d);
            for(int i=0;i<4;i++){
                double y=17.18+1.88*i;
                top(HardSteel,1.934*d,y,.002,2.13,1.872,.024,.061);
                top(Primer,2.784*d,y,.004,.368,1.735,.01);
                for(double s:{-1.,1.})top(Seal,2.784*d,y+.73*s,.006,.195,.023,.006,.007);
                top(Edge,d*.945,y,.006,.088,1.832,.015);
            }
            // A ribbed pressure liner continues to the rear cabinet, with
            // a skirting section and a recessed utility channel above.
            for(int h=0;h<8;h++){
                const double k=24.877+h*.732;
                panel(Primer,V3(d*2.705,k,.661),Y,Z,-X*d,.724,4.371,.142,.017,.008);
            }
            for(double z:{-.974,2.466}){
                panel(Edge,V3(d*2.647,27.435,z),Y,Z,-X*d,5.746,.115,.151,.026,.019);
            }
            for(double h:{1.833,1.961}){
                spun(Edge,{d*2.645,24.521,h},{d*2.645,30.371,h},.053,.053,18);
                for(int b=0;b<3;++b){
                    double t=25.29+2.193*b;
                    spun(HardSteel,{d*2.645,t,h},{d*2.645,t+.075,h},.067,.067,16);
                    top(Edge,d*2.705,t+.039,h-BaseZ+.035,.096,.084,.07);
                }
            }
            top(HardSteel,d*1.85,30.34,.47,1.41,.138,.465,.016);
            top(Seal,d*1.85,30.265,.431,1.316,.06,.128,.011);
        }
        panel(HardSteel,V3(0.,30.411,.743),X,Z,-Y,5.701,4.72,.061,.055,.016);
        for(int i=-2;i<=2;i++)
            panel(Primer,V3(i*1.068,30.365,.746),X,Z,-Y,1.059,4.326,.069,.021,.011);
        for(double h:{-.791,.737,2.574}){
            panel(Edge,V3(0.,30.304,h),X,Z,-Y,5.391,.098,.113,.007,.006);
            if(h>2.)panel(Frost,V3(0.,30.284,h-.022),X,Z,-Y,4.841,.026,.031,.004,.003);
        }
        top(Primer,0.,27.407,4.706,5.72,5.87,.13);
        for(double row:{25.5,27.5,29.5}){
            top(HardSteel,0.,row,4.592,5.42,.281,.264);
            top(Frost,0.,row,4.351,3.762,.171,.034);
        }
    }
};
