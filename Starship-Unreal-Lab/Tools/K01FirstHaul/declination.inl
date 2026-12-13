// Outrigger at the two pivots. The load path comes into view on the
        // right, between the optical assembly and the dark lift.
        V3 yoke=pivot+Y*64.-Z*21.;
        span(toe,yoke,26.,26.,19.,19.,6);
        span(yoke,pivot,17.,15.,20.,22.,5);
        V3 pivotPoint=pivot-hinge*37.;
        const auto axle=(yoke-pivotPoint).GetSafeNormal();
        for(double k:{-1.,1.}){
            auto pad=yoke+X*(11.*k),footing=toe+Y*(10.*k);
            auto apex=pivotPoint+X*(5.*k);
            hull(Primer,pad,apex,Y,7.,8.,9.,8.);
            hull(Edge,pad,footing,Y,5.,6.6,5.,8.3);
            spun(HardSteel,footing,pad+Z*3.,2.16,2.16,12);
            spun(Mark,pad-axle*2.,apex,1.48,1.48,12);
        }
        spun(HardSteel,yoke-X*18.,yoke+X*18.,14.,14.,32);
        spun(Porcelain,yoke-X*18.,yoke-X*21.,12.97,12.57,32);
        spun(Primer,yoke-X*20.8,yoke-X*21.7,9.6,9.5,32);
        spun(Mark,yoke-X*21.2,yoke-X*22.2,6.97,6.75,24);
        for(int i=0;i<16;i++){
            double f=tau()*i/16.;
            V3 w=yoke+Y*(11.3*FMath::Cos(f))+Z*(11.3*FMath::Sin(f));
            spun(HardSteel,w-X*20.8,w-X*21.7,.7,.69,6);
        }
