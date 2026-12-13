// The rear of the hanger is the freight side. Multiple bay shells
    // share one personnel deck, vent header and the lower reversing lift.
    void lockside(double a,int index){
        double left=a-.196,rightHand=a+.196;
        // Recesses at both lips respect the sleeve of each freight door.
        sweep({{399.,146.,Edge},{404.,140.,HardSteel},{450.,143.,Primer},{450.,161.,Edge},
               {413.,163.,HardSteel},{399.,156.,Edge},{399.,146.,Primer}},left,rightHand,23);
        gallerySector(398.,146.,left+.007,rightHand-.007,48,2,index,true);
        belt(Edge,406.,140.,6.,2.4,left,rightHand,24);
        belt(Primer,399.,155.,5.,2.,left,rightHand,24);
        sweep({{403.,98.,HardSteel},{441.,83.,Primer},{456.,73.,Edge},{462.,98.,HardSteel},
               {434.,107.,Primer},{403.,106.,Porcelain},{403.,98.,HardSteel}},left,rightHand,22);
        belt(HardSteel,404.,99.7,6.,4.45,left,rightHand,22);
        belt(Mark,400.7,100.,1.25,1.04,left,rightHand,22);
        // Expanded inspection lounge above the handling rail.
        sweep({{503.,93.,Edge},{536.,106.,HardSteel},{540.,113.,Primer},{539.,140.,Edge},
               {523.,154.,HardSteel},{503.,150.,Seal},{503.,93.,Seal}},left,rightHand,18);
        belt(Seal,539.,121.,4.,21.,left,rightHand,18);
        gallerySector(541.18,114.,left,rightHand,53,3,7+index);
        sweep({{513.,142.,HardSteel},{536.,138.,Primer},{548.,145.,Edge},{539.,153.,Porcelain},
               {517.,158.,Primer},{513.,142.,Edge}},left,rightHand,18);
        belt(Mark,536.9,108.,5.,1.8,left,rightHand,18);
        for(int j=-4;j<=4;j++){
            double k=a+j*.044;
            V3 t=tangent(k),r=radial(k);
            auto P=[&](double x,double z,double s=0.){return pos(k,x,z)+t*s;};
            loft(t,r,{{P(491.,83.),12.,9.,HardSteel},{P(537.,106.),7.,12.,j%2?Primer:Edge},
                        {P(543.,114.),5.,7.,j%2?Edge:Porcelain},{P(543.,140.),5.,7.,Edge},
                        {P(526.,158.),8.,12.,Primer}});
            // Tilt a vent cassette across the entire rear wall on this service pitch.
            V3 w=P(543.,132.);
            panel(Seal,w,t,V,r,16.,8.,6.,.98,.18);
            for(int n=-1;n<=1;n++)panel(Edge,w+V*double(n*2)+r*1.16,t,V,r,14.,1.4,1.28,.43,.07);
            if(j%2==0){
                auto d=P(422.,89.),q=P(431.,63.);
                hull(Edge,d,q,t,14.,13.,11.,7.);
                hull(Primer,P(406.,93.),P(404.,102.),t,13.,17.,14.,12.);
                panel(HardSteel,P(397.,100.),t,V,-r,11.2,6.2,3.6,.74,.14);
                panel(j%4?Frost:Lamp,P(396.6,100.4),t,V,-r,9.,1.47,.94,.17,.11);
            }
        }
        for(int j=0;j<4;j++){
            auto b=a+(j-1.5)*.118;
            auto r=radial(b),t=tangent(b);
            V3 tip=pos(b,409.,99.),crown=pos(b,409.,151.);
            // Every web starts and ends in the ring, leaving the flight aperture.
            loft(t,r,{{tip,13.2,18.,Edge},{pos(b,410.,109.),8.,14.,Primer},
                      {pos(b,412.,139.),6.,9.,j%2?Porcelain:Edge},{crown,12.,19.,HardSteel}});
            hull(HardSteel,tip+V*4.-r*8.,crown-r*7.,t,2.8,2.6,3.,2.);
            spun(Edge,tip+V*5.-r*7.,crown-r*6.,1.04,1.04,7);
        }
        for(double s:{-1.,1.}){
            const double b=a+s*.177;
            auto C=[&](double r,double z,double w=0.){return pos(b,r,z)+tangent(b)*s*w;};
            // Suspended elevators tie the under-deck rail to each end of the set.
            for(double w:{-6.,6.}){
                spun(HardSteel,C(432.,16.,w),C(432.,98.,w),4.07,4.07,9);
                spun(Edge,C(427.5,21.,w),C(427.5,97.,w),1.15,1.15,7);
            }
            int seed=int(index)%3;
            auto m=C(426.,48.+7.*seed);
            hull(Primer,m-V*8.,m+V*8.,tangent(b),16.,14.,18.,15.);
            panel(Seal,m-radial(b)*7.6,tangent(b),V,-radial(b),14.,11.,1.66,2.);
            panel(Frost,m-radial(b)*8.1+V*1.11,tangent(b),V,-radial(b),12.,2.1,1.1,.45,.11);
        }
    }
