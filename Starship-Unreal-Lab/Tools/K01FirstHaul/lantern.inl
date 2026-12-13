// Three routes enter the belt through a forked springer. Each carries a
    // double elevator bank from the freight floor up to the solar bus.
    void gallerySector(double r,double h,double a,double b,int count,int levels,int key,bool inward=false){
        const double k=inward?-1.:1.,u=(b-a)/count,top=h+4.06*levels;
        flange(Edge,r-2.2*k,h-.85,r+.34*k,h-.01,a,b,count);
        flange(Seal,r,inward?top:h,r,inward?h:top,a,b,count);
        flange(Primer,r+.56*k,top,r-2.4*k,top+1.5,a,b,count);
        for(int row=0;row<levels;row++){
            const double z=h+row*4.06;
            belt(row==0?Edge:HardSteel,r,z,.89,.57,a,b,count,false);
            for(int i=0;i<count;i++){
                double left=a+i*u+.042*u,right0=left+u*.91;
                const int tint=(key*217+row*61+i*11+i*i/5)%31;
                int col=tint<16?Glass:tint<23?Frost:Lamp;
                if(i%8==0)strip(Edge,r+k*.58,z+2.02,3.21,inward?right0:left,inward?left:right0,1);
                else{
                    strip(col,r+k*.39,z+2.22,1.65,inward?right0:left,inward?left:right0,1);
                    strip(HardSteel,r+k*.25,z+1.,.56,inward?right0:left,inward?left:right0,1);
                }
            }
        }
        belt(Edge,r+.11*k,top,1.53,1.,a,b,count,false);
    }
    void landing(double h,double base,int cnt,bool lower){
        // Gaps between the housings expose the two roll races.
        const double step=tau()/cnt;
        belt(HardSteel,base-1.35,h,5.1,12.,0.,tau(),cnt*4,false);
        belt(Seal,base+.15,h,4.11,7.1,0.,tau(),cnt*4,false);
        for(double j:{-1.,1.})belt(Edge,base+1.,h+4.73*j,4.52,1.73,0.,tau(),cnt*4,false);
        for(int i=0;i<cnt;i++){
            const double a=(i+.04)*step,b=(i+.96)*step;
            const int coat=((i+1)%8==0)?Mark:(lower||i%4==1)?Primer:Porcelain;
            sweep({{base-1.,h-4.5,Primer},{base+3.,h-4.5,Edge},{base+5.,h-2.,coat},
                   {base+5.,h+2.,Edge},{base+3.,h+4.5,Edge},{base-1.,h+4.5,Seal},{base-1.,h-4.5,Seal}},a,b,3);
            strip(Seal,base+5.1,h,1.52,a+.15*step,b-.15*step,3);
            if(i%3!=1)strip(i%6?Glass:Lamp,base+5.23,h,.79,a+.18*step,b-.5*step,3);
        }
    }
    void drum(){
        ring({{12.,-190.,Seal},{27.,-190.,HardSteel},{32.,-185.,Edge},
              {32.,-165.,Primer},{24.,-156.,Edge},{22.,-92.,HardSteel},
              {26.,-87.,Edge},{26.,-52.,Primer},{19.,-44.,Edge},{17.,80.,HardSteel},
              {14.,184.,Seal},{11.,184.,HardSteel},{12.,-190.,Seal}},72);
        ring({{21.,-86.,Edge},{45.,-86.,Primer},{53.,-77.,HardSteel},{52.,-57.,Edge},
              {57.,-49.,Primer},{41.,-42.,HardSteel},{22.,-42.,Edge},{21.,-86.,HardSteel}},96);
        landing(-177.,32.,16,true);
        landing(-74.,53.,24,true);
        for(int j=0;j<12;j++){
            double a=tau()*(j+.5)/12.;
            auto n=radial(a),u=tangent(a);
            auto C=[&](double r,double z){return pos(a,r,z);};
            loft(u,n,{{C(29.,-172.),10.,8.,Edge},{C(32.,-154.),16.,8.,Primer},
                    {C(43.,-101.),16.,8.,j%3?HardSteel:Edge},{C(50.,-84.),20.,8.,Edge},{C(47.,-77.),23.,11.,HardSteel}});
            auto m=C(32.,-144.),k=C(40.,-95.);
            spun(HardSteel,m-n*4.,k-n*5.,6.2,7.34,10);
            for(double t:{-1.,1.}){
                auto x=m+u*(t*5.38)+n*5.,y=k+u*(t*5.38)+n*6.;
                spun(Edge,x,y,1.7,1.7,7);
                spun(Primer,x-(y-x)*.13,x+(y-x)*.026,2.28,2.28,7);
                spun(Primer,y-(y-x)*.026,y+(y-x)*.14,2.28,2.28,7);
            }
            loft(u,n,{{C(36.,-149.),13.,8.,j%4==0?Mark:Porcelain},
                   {C(46.,-97.),13.,8.,Primer},{C(45.,-92.),11.,7.,Edge}});
        }
        belt(HardSteel,51.,-54.,6.,12.,0.,tau(),96,false);
        gallerySector(54.,-67.,0.,tau(),88,3,18);
        ring({{21.,-47.,Primer},{56.,-47.,Edge},{72.,-31.,HardSteel},{74.,-23.,Primer},
              {73.,12.,HardSteel},{68.,18.,Primer},{53.,24.,HardSteel},{19.,24.,Seal},{21.,-47.,Seal}},108);
        landing(-28.,74.,36,true);
        landing(15.,71.,36,false);
        for(int i=0;i<3;i++){
            double c=tau()*(.5+4.*i)/12.,step=tau()/3.;
            auto n=radial(c),u=tangent(c);
            double x=c+.34,y=c+step-.34;
            sweep({{68.,-22.,Seal},{79.,-22.,Primer},{83.,-16.,Edge},{83.,6.,HardSteel},
                   {78.,11.,Primer},{67.,11.,Seal},{68.,-22.,Seal}},x,y,24);
            gallerySector(83.2,-13.,x+.024,y-.024,30,4,7*i+1);
            for(int j=0;j<=7;j++){
                double a=x+(y-x)*j/7.;
                auto t=tangent(a),r=radial(a);
                loft(t,r,{{pos(a,73.,-28.),6.,8.,Primer},{pos(a,84.,-16.),4.,6.,j%2?Edge:Porcelain},
                           {pos(a,84.,4.),4.,5.,Edge},{pos(a,72.,15.),6.,8.,HardSteel}});
            }
            for(double sign:{-1.,1.}){
                auto L=[&](double r,double z,double k){return O+n*r+V*z+u*(k*sign);};
                loft(u,n,{{L(46.,-67.,17.),16.,16.,Edge},{L(79.,-37.,19.),12.,15.,HardSteel},
                           {L(85.,-24.,22.),14.,17.,Primer},{L(85.,11.,22.),15.,18.,Edge},
                           {L(74.,29.,18.),15.,17.,HardSteel},{L(56.,50.,16.),16.,17.,Primer},
                           {L(54.,69.,16.),12.,20.,HardSteel},{L(59.,69.8,12.),13.,16.,Primer}});
                loft(u,n,{{L(40.,68.,25.),15.,22.,Edge},{L(39.,89.,25.),9.,10.,Porcelain},
                           {L(23.,144.,18.),7.,10.,Primer},{L(22.,162.,16.),10.,15.,HardSteel},
                           {L(28.,173.,14.),11.,21.,Edge}});
                auto p=L(37.,82.,19.),q=L(24.,151.,13.);
                spun(HardSteel,p,q,4.,4.,9);
                spun(Mark,p+(q-p)*.78,p+(q-p)*.84,4.33,4.33,9);
                hull(Edge,L(25.,83.,-16.),L(25.,152.,16.),n,3.2,4.,3.2,4.);
            }
            // Open gaps above and below a separate viewing deck.
            const double lo=c-.34,hi=c+.34;
            sweep({{25.,52.,HardSteel},{52.,49.,Edge},{67.,51.,Primer},{73.,57.,Edge},
                   {69.,66.,Primer},{53.,70.,HardSteel},{23.,60.,Seal},{25.,52.,Primer}},lo-.33,hi+.33,22);
            gallerySector(71.,56.2,lo-.311,hi+.311,27,2,9+i);
            sweep({{59.,65.,HardSteel},{68.,63.1,Primer},{76.,64.8,Porcelain},{73.,68.,Edge},
                  {65.,71.,HardSteel},{59.,65.,Primer}},lo-.34,hi+.34,24);
            loft(u,n,{{pos(c,34.,13.),33.,22.,Primer},{pos(c,34.,28.),23.,17.,Edge},
                  {pos(c,34.,48.),23.,17.,HardSteel},{pos(c,34.,55.),31.,22.,Edge}});
            for(double r:{31.,38.}){
                spun(Edge,pos(c+.44,r,20.),pos(c+.44,r,54.),1.68,1.68,8);
                spun(Edge,pos(c-.44,r,20.),pos(c-.44,r,54.),1.68,1.68,8);
            }
            galleryLine(pos(c+.51,61.,60.),pos(c+step-.51,61.,60.),V,7.,10,i);
        }
        belt(Primer,23.,39.,10.,37.,0.,tau(),72,false);
        gallerySector(28.3,29.,0.,tau(),57,4,10);
        for(double z:{88.,130.,161.})landing(z,z>150.?25.:16.,12,true);
    }
