// Power arrives by two independent slip rings. The rotary yoke and the
    // service deck are at different elevations, linked by the two cable chases.
    void station(){
        drum();
        for(int i=0;i<3;i++)umbilical(tau()*(.5+i*4)/12.,i);
        ring({{12.,149.,HardSteel},{25.,150.,Edge},{32.,167.,Porcelain},
              {37.,174.,HardSteel},{37.,187.,Edge},{29.,194.,Primer},
              {21.,195.,Seal},{18.,237.,Primer},{28.,248.,HardSteel},
              {30.,265.,Edge},{21.,277.,Primer},{17.,293.,HardSteel},
              {15.,304.,Primer},{9.,304.,Edge},{12.,149.,Seal}},72);
        landing(182.,37.,18,false);
        landing(252.,30.,14,true);
        gallerySector(30.,253.,0.,tau(),42,2,8);
        for(int i=0;i<12;i++){
            const double a=tau()*i/12.;
            auto d=radial(a),u=tangent(a);
            loft(u,d,{{pos(a,25.,189.),10.,12.,Edge},{pos(a,21.,202.),9.,8.,i%3?Primer:Porcelain},
                      {pos(a,21.,228.),7.,8.,HardSteel},{pos(a,26.,249.),12.,9.,Edge}});
            hull(HardSteel,pos(a,22.,224.),pos(a+.29,18.,205.),V,3.8,3.8,3.8,3.8);
        }
        for(double side:{-1.,1.}){
            // Local instantaneous sun reflected into the station datum.
            V3 r=radial(.938805)*side,u=tangent(.938805)*side;
            auto p=[&](double d,double k,double j){return O+V*(k+302.)+r*d+u*j;};
            for(int j:{-1,1}){
                loft(u,r,{{p(28.,-123.,j*8.),9.,17.,Primer},{p(36.,-103.,j*8.),9.,14.,Edge},
                         {p(62.,-38.,j*7.),6.,10.,Porcelain},{p(67.,0.,j*6.),11.,15.,HardSteel}});
                spun(Edge,p(30.,-109.,j*4.),p(50.,-7.,j*4.),1.95,1.95,9);
                hull(Edge,p(38.,-95.,j*6.),p(24.,-49.,j*7.),u,3.8,7.,6.,8.);
                hull(Primer,p(24.,-49.,j*7.),p(64.,-26.,j*7.),u,6.,8.,4.,4.);
            }
            // Through trunnion, race, actuators and external harness.
            spun(HardSteel,p(-.3,0.,0.),p(64.,0.,0.),12.,11.,16);
            for(int k=0;k<3;k++){
                double y=16.+19.*k;
                spun(k%2?Primer:Edge,p(y,0,0),p(y+8.,0.,0.),14.,14.,20);
                spun(k==2?Mark:HardSteel,p(y+1.8,0,0),p(y+4.,0.,0.),14.7,14.7,20);
            }
            spun(Seal,p(68.,0.,0.),p(346.,0.,0.),5.4,2.,10);
            for(int i=0;i<6;i++){
                double d=81.+i*46.;
                const double span=(i==5?38.:i==0?51.:63.);
                auto N=(u*side+V*.32919).GetSafeNormal();
                auto e=(V-u*(side*.32919)).GetSafeNormal();
                spun(Primer,p(d-5,0,0),p(d+1.,0,0),7.6,7.6,12);
                V3 q=p(d+.7,0.,0.);
                for(double s:{-1.,1.}){
                    V3 L=e*s;
                    hull(Edge,q,q+L*(span+9.),N,7.,5.2,2.,2.,.12);
                    hull(HardSteel,q-L*2.,q+L*(span+5.)+r*3.,N,1.8,1.8,.9,.9);
                    hull(Primer,q+L*6.,q+r*40.+L*6.,L,6.2,3.,4.,3.);
                    brace(Edge,q+L*(span+7.),q+L*(span+7.)+r*43.,.89);
                    // Independent cassettes; use the glass shader for the
                    // cell matrix on each face, a radiator on the reverse.
                    for(int j=0;j<4;j++)for(int c=0;c<2;c++){
                        auto w=q+L*(8.+span*(j+.5)/4.)+r*(11.7+c*20.97);
                        double width=20.3,h=span*.25-.72;
                        panel(HardSteel,w,r,L,N,width,h,1.45,.63,.08);
                        panel(Glass,w+N*.31,r,L,N,width-.76,h-1.,.37,.41,.04);
                        panel(j%2?Primer:Edge,w-N*1.48,r,L,-N,width-1.,h-.92,.24,.61,0.);
                    }
                }
            }
        }
    }
