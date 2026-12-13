// Freight comes off the two transfer decks and passes through a
    // pressure lock below each passenger quadrant. A liner can approach
    // from either side of the shell without sharing the radial car path.
    void bondedStores(){
        const double bay=tau()/36.;
        for(int i=0;i<3;i++){
            const double stationAngle=(.5+4.*i)*tau()/12.;
            const double lo=stationAngle-bay*3.45,hi=stationAngle+bay*3.45;
            // The transport loop ends in rising return slides at the old
            // outer apron. Stay clear of the axially hung passenger line.
            sweep({{449.,-124.,Edge},{467.,-136.,HardSteel},{513.,-136.,Primer},
                   {526.,-124.,Porcelain},{526.,-114.,Edge},{504.,-107.,HardSteel},
                   {450.,-112.,Primer},{449.,-124.,Edge}},lo,hi,48);
            for(double s:{-1.,1.}){
                belt(Edge,467.+s*11.,-111.5,2.6,3.,lo,hi,48);
                belt(Primer,484.+s*15.,-137.,5.,3.,lo,hi,48);
            }
            // Stationary office bands in the inside wall of the gantry.
            for(int j=-3;j<=3;j++){
                double k=stationAngle+bay*j;
                auto t=tangent(k),r=radial(k);
                const double left=k-bay*.405,right0=k+bay*.405;
                gallerySector(448.9,-123.8,left,right0,14,2,31+j,true);
                sweep({{467.,-136.,Seal},{477.,-148.,Edge},{503.,-148.,(j==-3||j==3)?Mark:Primer},
                       {509.,-143.,HardSteel},{513.,-134.,Edge},{467.,-136.,Primer}},left,right0,7);
                // One complete undercarriage. Cross members divide bays at
                // a real handling pitch instead of an isolated hanger.
                auto F=[&](double u,double z,double w=0.){return pos(k,u,z)+t*w;};
                loft(t,r,{{F(470.,-123.),20.,37.,HardSteel},{F(474.,-104.),11.,21.,Porcelain},
                     {F(467.,-78.),8.,14.,Edge},{F(431.,-36.),11.,15.,HardSteel},{F(423.,-16.),21.,26.,Primer}});
                if(j%2!=0){
                    // Folded conveyor crosses exactly at a rack division.
                    loft(t,r,{{F(508.,-122.),31.,24.,Primer},{F(505.,-105.),23.,17.,Edge},
                         {F(494.,-71.),21.,14.,Primer},{F(483.,-42.),21.,14.,Porcelain},
                         {F(474.,-20.),28.,16.,HardSteel},{F(450.,11.),44.,33.,Primer}});
                    for(double q:{-1.,1.}){
                        V3 p=F(507.,-110.,q*10.),m=F(483.,-44.,q*10.);
                        spun(Edge,p,m,2.,2.,8);
                        spun(Mark,p+(m-p)*.62,p+(m-p)*.74,2.37,2.37,8);
                    }
                    for(int k2=0;k2<5;k2++){
                        auto pt=F(480.+k2*4.,-38.-12.*k2);
                        hull(HardSteel,pt-r*49.,pt,r^t,3.,11.,5.,15.);
                    }
                }
                // A continuous crane rail dips with its load, lit on one
                // edge only. Pallet racks are clear of the cross transfer.
                for(double side:{-1.,1.}){
                    hull(Edge,F(440.,-41.,side*29.),F(476.,-112.,side*29.),t,6.3,11.,5.,8.);
                    hull(HardSteel,F(479.,-115.,side*27.),F(489.,-51.,side*27.),t,3.8,6.,4.,7.);
                    hull(Primer,F(439.,-39.,side*29.),F(488.,-45.,side*27.),t,5.9,11.,6.,11.);
                    if(j%2==0){
                        double w=side*17.;
                        for(int deck=0;deck<(j+3*i>0?3:2);deck++){
                            int code=(j+6*i+deck+5+(side>0.?3:1))%8;
                            double z=-106.+deck*10.61;
                            V3 c=F(486.,z,w);
                            hull(code==1?Mark:code<4?Primer:Porcelain,c-r*21.,c+r*19.,t,15.5,10.53,15.5,10.53,.13,HardSteel);
                            for(double h:{-1.,1.})panel(h>0.?Edge:Seal,c+r*19.24+t*h*3.5,t,V,r,6.2,7.8,.38,.62);
                        }
                    }
                }
                if(j%2!=0)hull(Edge,F(442.,-34.,-31.),F(460.,-87.,0.),r,6.,8.,8.,6.);
            }
            // Capstones turn into the original upper road on a tangent.
            for(double q:{-1.,1.}){
                // Chamfered saddle; every chord runs between two actual crossheads.
                V3 a=pos(stationAngle+q*bay*3.4,482.,-118.);
                V3 b=pos(stationAngle+q*bay*3.62,479.,-102.);
                V3 c=pos(stationAngle+q*bay*4.06,456.,-42.);
                V3 z=pos(stationAngle+q*bay*4.35,441.,-16.);
                auto rr=radial(stationAngle+q*bay*3.89);
                hull(Primer,a,b,rr,67.,24.,46.,24.);
                hull(Porcelain,b,c,rr,46.,24.,32.,18.);
                hull(Edge,c,z,rr,32.,18.,47.,24.);
                hull(HardSteel,a-rr*27.,z-rr*13.,rr,11.,8.,9.,10.);
            }
            belt(HardSteel,445.,-35.,19.,8.,lo,hi,54);
            belt(Edge,485.,-44.,9.,6.,lo,hi,54);
            belt(Glass,490.,-44.,1.5,2.,lo,hi,54);
            for(int j=0;j<23;j++){
                const double step=(hi-lo)/23.;
                const double a=lo+step*j,b=a+step*.963;
                sweep({{429.,-34.,HardSteel},{442.,-49.,Edge},{485.,-49.,HardSteel},{497.,-42.,Primer},
                       {492.,-38.,j%8==2?Mark:Porcelain},{459.,-26.,Edge},{429.,-34.,Seal}},a,b,3);
                strip(j%3==1?Lamp:Glass,446.,-46.,1.16,b-.005,a+.005,2);
            }
        }
    }
