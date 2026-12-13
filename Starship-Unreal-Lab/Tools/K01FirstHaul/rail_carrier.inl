// A station-owned transfer pod. Inboard y=18.23, rear y=19.81.
    // It hangs on the pair of cheek plates at the lifting points. A 3 m
    // offset keeps it off the input path below the sign and the courier.
    void transitBin(){
        front();
        for(double corner:{-1.,1.}){
            double x=corner*1.871;
            for(double v:{4.37,5.572}){
                double q=v-.144;
                hull(Edge,p(x,q,8.39),p(x,v,7.871),X,.246,.137,.146,.134);
                hull(HardSteel,p(x+.211*corner,q+.013,8.326),p(x+.09*corner,v,7.771),X,.133,.128,.094,.137);
                hull(HardSteel,p(x-.231*corner,q-.015,8.326),p(x-.09*corner,v,7.771),X,.142,.141,.079,.137);
                shaft(Edge,p(x,v-.138,7.871),p(x,v+.11,7.871),.141,14);
                shaft(Mark,p(x,v+.112,7.871),p(x,v+.13,7.871),.078,12);
                skin(Edge,x,7.742,.304,.153,v-.142,v+.142,.033,.026);
            }
        }
        skin(HardSteel,0,6.876,4.414,1.729,4.193,5.721,.176,.094);
        skin(Primer,0,6.932,4.241,1.4,4.167,5.748,.141,.082,HardSteel);
        skin(Edge,0,6.201,4.552,.223,4.181,5.805,.049,.035);
        skin(Seal,0,6.163,3.506,.091,5.792,5.846,.014,.013);
        skin(Lamp,0,6.151,2.988,.051,5.841,5.85,.012,.002);
        for(double x:{-1.906,1.906}){
            skin(Edge,x,6.911,.276,1.758,4.152,5.767,.055,.027);
            skin(Mark,x,7.529,.274,.361,4.132,5.789,.026,.014);
            skin(Mark,x,6.415,.274,.257,4.132,5.789,.026,.021);
            skin(Seal,x,6.934,.184,.615,5.762,5.793,.047,.01);
            skin(Edge,x,6.975,.092,.407,5.788,5.817,.021,.008);
        }
        for(double s:{-1.,1.}){
            double x=s*.888;
            skin(Seal,x,6.922,1.643,.998,5.74,5.765,.078,.012);
            skin(Route==2?Glass:Primer,x,6.922,1.578,.932,5.75,5.797,.076,.018);
            for(int j=-2;j<=2;++j)skin(Route==2?Edge:HardSteel,x+j*.243,6.989,.079,.569,5.785,5.821,.023,.006);
            skin(Route==1?Frost:Mark,x,6.569,1.587,.089,5.752,5.827,.008,.012);
        }
        W.place(p(0.,4.98,6.201)*100.,X,A,-Z);
        for(double end:{-1.,1.}){
            skin(Seal,end*1.872,0,.32,1.201,.088,.206,.061,.029);
            skin(Edge,end*1.872,0,.221,1.039,.191,.235,.028,.011);
            skin(Seal,end*.81,0,1.368,1.21,.164,.25,.074,.022);
            skin(HardSteel,end*.81,0,1.234,1.068,.244,.302,.046,.024);
            skin(Lamp,end*.81,-.347,.937,.107,.292,.328,.024,.012);
        }
    }
    // The bonded supplies apron is 10 x 4 m. Preserve its physics hull
    // and renew the two plain solids on it, up to the front of the office.
    void bonded(){
        fold(-12.,-2.,{{2.12,.00,Seal},{4.882,.00,Edge},{5.02,.22,Seal},{5.02,1.169,Edge},
            {4.893,1.388,HardSteel},{4.878,1.484,Primer},{2.1,1.484,Seal}},Edge);
        front();
        for(double x:{-11.,-9.,-7.,-5.,-3.}){
            skin(HardSteel,x,.767,1.88,.972,5.,5.085,.087,.031);
            skin(Edge,x,.746,1.681,.80,5.07,5.119,.068,.021);
            skin(Seal,x,.716,1.445,.564,5.109,5.141,.046,.013);
            for(int j=-2;j<=2;j++)skin(Edge,x+j*.251,.702,.099,.402,5.12,5.171,.022,.012);
            skin(Mark,x,1.319,1.51,.114,4.906,5.103,.012,.016);
        }
        for(double x:{-10.,-4.}){
            skin(Seal,x,2.201,2.347,1.528,2.388,4.194,.135,.05);
            skin(Primer,x,2.347,2.262,1.374,2.312,4.221,.124,.062);
            skin(Edge,x,3.064,2.381,.228,2.324,4.311,.051,.045);
            skin(HardSteel,x,2.433,1.684,.835,4.194,4.239,.096,.017);
            skin(Porcelain,x,2.427,1.55,.762,4.228,4.277,.056,.017);
            skin(Mark,x,2.194,1.496,.116,4.27,4.293,.011,.007);
            skin(Seal,x,2.54,.616,.221,4.27,4.319,.042,.012);
            skin(Edge,x,2.552,.436,.067,4.303,4.348,.016,.009);
            for(double edge:{-1.,1.}){
                skin(HardSteel,x+.991*edge,2.289,.165,1.658,2.349,4.268,.043,.049);
                skin(Edge,x+.991*edge,2.509,.14,.296,4.224,4.325,.031,.016);
                skin(Mark,x+.991*edge,1.782,.162,.174,4.223,4.329,.023,.02);
                W.place(p(x+1.1*edge,3.31,2.331)*100.,A,Z,X*edge);
                skin(Edge,0.,.0,1.57,.92,.01,.062,.065,.021);
                skin(HardSteel,0.,.0,1.382,.776,.04,.09,.026,.019);
                for(double t:{-.35,0.,.35})skin(Primer,t,0.,.203,.65,.072,.123,.054,.014);
                front();
            }
        }
        for(int j=0;j<6;++j){
            double x=-8.125+j*.45;
            shaft(Edge,p(x,2.88,1.518),p(x,4.648,1.518),.067,10);
        }
        for(double y:{2.612,4.739}){
            skin(HardSteel,-7.,1.503,3.676,.116,y-.079,y+.079,.024,.016);
        }
    }
    void shutter(){
        W.place(V3(0,2429.,0),X,Z,-Y);
        // back of the original 12 cm leaf is retained. Stock in this
        // face ends at Y2420. Slots at X +-260 remain unobstructed.
        W.pad(Seal,0,81,519.,485.,-.2,3.,4.,.7);
        for(int i=0;i<4;++i){
            double z=-101.+121.*i;
            W.pad(HardSteel,0,z,512.,116.,2.8,4.25,7.,.6);
            W.pad(Route==2?Primer:Edge,0,z,505.,108.,3.94,5.98,5.,.74);
            for(double s:{-1.,1.}){
                double x=129.*s;
                W.pad(Seal,x,z,208.,76.,5.89,6.46,8.,.19);
                W.pad(Primer,x,z,200.,69.,6.35,7.33,6.,.41);
                W.pad(Edge,x,z+21.,181.,7.,7.2,8.,2.,.15);
                W.pad(HardSteel,x,z+17.,167.,4.,7.7,8.3,1.5,.11);
                W.pad(Seal,232.*s,z,19.,107.,5.6,7.,3.,.4);
                W.pad(Edge,232.*s,z,9.,96.,6.7,8.,1.,.2);
                W.pad(Mark,232.*s,z-23.,12.,32.,7.9,8.3,1.,.12);
            }
            W.pad(Edge,0,z,35.,110.,5.9,7.89,5.,.5);
            W.pad(HardSteel,0,z,17.,64.,7.7,8.34,4.,.14);
            W.pad(i==0?Mark:Seal,0,z-6.,9.,24.,8.33,8.63,1.,.11);
        }
        W.pad(Seal,0,-155.,513.,13.,2.,8.67,2.,1.);
        for(int r:{-1,1}){
            W.pad(Mark,r*126.,22.,174.,16.,7.27,8.5,3.,.36);
            for(int j=-2;j<3;j++)W.pad(Seal,r*135.+j*30.,22.,16.,16.,8.42,8.72,.4,.10,7.);
        }
    }
