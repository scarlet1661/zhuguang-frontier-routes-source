// This room is a protected volume. The transfer equipment behind it
    // plugs into four exterior posts instead of capping the cargo aperture.
    void backplane(){
        const V3 J{-77.,0.,9.};
        hull(Seal,J-X*5.,J+X*9.,Y,33.,25.,47.,30.,.23,HardSteel);
        hub(J-X*5.,X,17.,16.,2);
        for(double k:{-1.,1.}){
            const V3 H=Y*k;
            const V3 q=J+H*19.;
            // Ends on wpart 568/574, width 10 m; stop on the rear side.
            hull(HardSteel,q+X*4.,{-48.65,19.*k,8.},Y,9.7,19.,8.6,18.,.14,Primer);
            hull(Primer,q+X*6.+H*3.,{-52.,21.*k,8.},Y,6.7,16.,6.,13.,.26);
            for(double z:{-5.,5.}){
                brace(Edge,J+V3(6.,k*22.,z),{-51.,k*22.,8.+z},1.9);
                brace(Seal,J+V3(6.,k*23.,z),{-51.,k*23.,8.+z},.52);
            }
            for(int j=0;j<4;j++){
                const double xx=-56.-4.12*j;
                panel(j==0?Mark:HardSteel,{xx,k*23.98,9.},X,Z,H,.77,13.84,1.93,.12);
            }
            hull(HardSteel,{-70.,k*14.,21.},{-48.65,k*14.,19.},Y,9.,5.,14.,5.8,.18);
            // Ladder rack anchored to the underside, outside the cargo sweep.
            carrier({-67.,k*17.,-1.6},{-22.,k*17.,-5.8},2.06,5);
            hull(Primer,{-36.,k*17.,-4.86},{24.,k*17.,-5.22},Y,7.6,5.,6.2,5.2,.21);
            for(int j=0;j<5;j++){
                const V3 pocket(-26.+j*11.,k*16.8,-7.85);
                panel(HardSteel,pocket,X,H,-Z,10.46,5.44,1.82,.59);
                panel(Primer,pocket-Z*.24,X,H,-Z,9.85,4.8,.33,.31);
            }
        }
    }
