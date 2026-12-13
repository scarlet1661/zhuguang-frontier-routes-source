// Inner end of the control cabin. The return wheels and cable trays on the
// rail side use the same real rail centre, not the centre of the watch room.
    void innerGuide(double x,int side,double top){
        const V3 n=-X*side;
        V3 o=L(x-side*20.1,0.,23.46);
        auto cap=[&](int m,double d,double u,double z,double width,double height,double t){
            panel(m,o+n*d+Y*u+Z*z,Y,Z,n,width,height,t,FMath::Min(width,height)*.117,.053);};
        cap(HardSteel,.41,-.92,1.,26.22,10.41,1.55);
        cap(Edge,.69,-.69,1.32,25.9,9.51,1.52);
        cap(Seal,1.,0.,-.74,9.37,6.86,1.54);
        cap(HardSteel,1.19,0.,-.27,7.71,6.61,1.);
        for(double d:{-1.,1.}){
            cap(Primer,.91,d*8.94,1.09,7.61,7.98,1.24);
            cap(HardSteel,1.,d*9.11,1.38,6.47,7.21,.44);
            cap(Seal,1.21,d*9.11,2.31,5.55,4.42,.56);
            for(int j=0;j<5;j++)
                cap(Edge,1.54,d*9.11,.58+.81*j,5.44,.37,.87);
            cap(d>0.?Lamp:Frost,1.26,d*9.11,-1.24,4.21,.33,.59);
            V3 a=o+n*2.32+Y*4.84*d-Z*.45;
            hull(HardSteel,a-Y*1.04,a+Y*1.04,Z,5.84,6.74,5.84,6.74);
            spun(Edge,a-Y*d*.83,a+Y*d*1.44,2.51,2.65,18);
            spun(Seal,a+Y*d*1.39,a+Y*d*1.72,2.16,2.16,18);
            spun(Mark,a+Y*d*1.63,a+Y*d*1.93,1.81,1.81,18,Primer);
            spun(Edge,a+Y*d*1.79,a+Y*d*2.29,1.11,1.19,12);
            auto bolt=a+Y*d*2.48;
            hull(Primer,bolt+n*.03-Z*.82,bolt-n*6.1-Z*3.42,Y,.83,1.51,.76,1.5);
            cap(Edge,.076,d*10.,-4.24,3.7,3.41,.73);
        }
        double h=top-23.46;
        cap(Primer,1.54,-.32,6.18,22.84,.94,2.6);
        cap(side>0?Porcelain:Mark,1.69,-.32,6.28,21.66,.35,.45);
        if(h>10.){
            cap(HardSteel,.51,-.92,9.,21.62,4.26,.91);
            for(int j=-4;j<=4;j++)cap(j==0||j==2?Lamp:Glass,.68,j*2.22-.89,9.,1.96,1.48,.72);
        }
        // A light on either side of the inbound load, not a bright canopy.
        for(double d:{-1.,1.}){
            auto shoe=o-Z*7.28+Y*8.22*d;
            hull(Edge,shoe-n*4.,shoe+n*1.79,Y,5.25,1.76,4.26,1.18);
            panel(Frost,shoe+n*1.866,Y,Z,n,3.09,.26,.41,.09,.018);
        }
    }
