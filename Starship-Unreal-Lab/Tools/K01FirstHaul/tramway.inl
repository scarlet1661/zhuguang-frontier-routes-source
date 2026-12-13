// Cross-bay passenger line at Haven. The cars move on the underside of the
// existing radial bridge, in port metres, independent of player or camera time.
struct HighLine : Crown {
    V3 run,lateral;
    explicit HighLine(Metal& m):Crown(m){
        run=radial(8.5*tau()/12.); lateral=tangent(8.5*tau()/12.);
    }
    V3 at(double r,double y=0.,double h=0.)const{
        return O+run*r+lateral*y+V*h;
    }
    void viaduct(){
        // The guideway is outside the occupied bridge. Forks and redundant
        // tension links sit on the same frames as the window piers.
        loft(lateral,V,{{at(88.,0.,-22.),14.,8.,Edge},{at(123.,0.,-22.),10.,5.,HardSteel},
            {at(309.,0.,-22.),10.,5.,Primer},{at(393.,0.,-22.),14.,8.,Edge}});
        for(double s:{-1.,1.}){
            for(int i=0;i<=12;i++){
                double r=125.+i*16.;
                auto p=at(r,s*4.,-22.);
                auto q=at(r,s*11.,-12.);
                hull(Edge,p,q,run,2.,1.6,3.,2.);
                hull(HardSteel,p,at(r+13.,s*11.,-12.),V,1.,1.2,1.3,1.5);
            }
            const double d=2.66*s;
            hull(Seal,at(109.,d,-24.8),at(363.,d,-24.8),lateral,1.24,2.2,1.24,2.2);
            hull(Edge,at(109.,d,-25.96),at(363.,d,-25.96),lateral,1.69,.47,1.69,.47);
            for(int j=0;j<2;++j){
                double r=j?321.:151.;
                // Loading porches open toward the centre of the track.
                const V3 u=lateral*s;
                auto a=at(r,s*11.,-32.);
                loft(run,lateral,{{a-V*6.,52.,8.,Edge},{a-V*5.,57.,10.,HardSteel},
                      {a-V*4.,60.,10.,Primer},{a+V*7.,60.,10.,HardSteel},
                      {a+V*10.,63.,13.,Edge},{a+V*21.,56.,13.,Primer}});
                panel(Seal,a+u*5.25,run,V,u,51.,6.,.85,.86);
                for(int n=-4;n<=4;n++){
                    V3 b=a+u*5.48+run*(n*5.52);
                    panel(n%3?Glass:Lamp,b,run,V,u,5.31,3.6,.34,.28,.05);
                    panel(Mark,b+V*4.4,run,V,u,5.49,.73,1.,.14);
                }
                for(int n:{-1,1}){
                    auto b=a+run*(n*25.);
                    hull(Primer,b+V*17.,b+V*2.+u*4.7,run,4.1,2.,6.7,3.4);
                }
            }
        }
    }
    void coach(){
        // The origin is the centre bogie at the inner stop.
        auto p=[&](double a,double b,double c){return run*a+lateral*b+V*c;};
        for(int car=-1;car<=1;++car){
            const auto c=run*(car*16.45);
            auto end=[&](double n){return c+run*n;};
            loft(lateral,V,{{end(-8.02),7.1,6.8,HardSteel},{end(-7.21),8.8,8.2,Porcelain},
                              {end(7.21),8.8,8.2,Porcelain},{end(8.02),7.1,6.8,HardSteel}});
            if(car<1)spun(Seal,end(7.86),end(8.59),3.06,3.06,12);
            for(int side:{-1,1}){
                auto n=lateral*side;
                V3 centre=c+n*4.47;
                panel(Seal,centre+V*.28,run,V,n,14.79,3.68,1.,.6,.11);
                for(int i=0;i<4;i++){
                    const auto a=centre+run*(3.28*i-4.92)+V*.28+n*.14;
                    panel((car+i)%3?Lamp:Glass,a,run,V,n,2.94,2.03,.31,.29,.06);
                }
                panel(Mark,centre-V*1.81,run,V,n,14.56,.74,.32,.15,.065);
                panel(Edge,centre+V*2.38,run,V,n,13.1,.41,.62,.12,.08);
                V3 shoe=c+p(0.,2.66*side,4.39);
                hull(Seal,shoe-run*4.95,shoe+run*4.95,lateral,2.21,1.77,2.21,1.77);
                for(int h:{-1,1}){
                    auto motor=shoe+run*(h*3.98);
                    spun(Edge,motor-lateral*.8,motor+lateral*.8,.83,.83,12);
                }
            }
            if(car){
                const V3 face=run*car;
                panel(Glass,c+face*8.19+V*.41,lateral,V,face,5.86,3.36,.42,.69);
                for(int k:{-1,1})
                    panel(Frost,c+face*8.16+lateral*(k*2.4)-V*2.27,lateral,V,face,1.07,.73,.4);
            }
        }
    }
};
